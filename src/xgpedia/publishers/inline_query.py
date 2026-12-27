"""حالت جستجوی سریع Inline Query تلگرام (`@XGPedia_bot <عبارت>` — پیشنهاد ۵، v0.99.22).

پاسخ‌دهی ۱۰۰٪ آفلاین و آنی (زیر ۵۰ میلی‌ثانیه) از روی پایگاه دادهٔ محلی SQLite
(`fixtures` + `fixture_statistics`)، فرهنگ رسمی باشگاه‌ها (`config/glossary_fa.json`،
`config/team_venues.json`، `config/team_identities.json`) و دایره‌المعارف فارسی
(`config/football_encyclopedia_fa.json`) بدون هیچ تماس شبکه و بدون عدد ساختگی (`null ≠ 0`).
"""
from __future__ import annotations

import hashlib
import html
import json
import sqlite3
from pathlib import Path
from typing import Any

from src.xgpedia.config import ROOT


def _short_id(prefix: str, key: str) -> str:
    """تولید شناسهٔ یکتای ایمن ≤ ۶۴ بایت برای InlineQueryResultArticle."""
    h = hashlib.sha1(key.encode("utf-8", errors="ignore"), usedforsecurity=False).hexdigest()[:16]
    return f"{prefix}_{h}"[:60]


def _load_json(path: Path) -> Any:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _load_club_catalog(root: Path = ROOT) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """بارگذاری یکپارچهٔ ۱۵۱ باشگاه از glossary_fa + team_venues + team_identities."""
    gl = _load_json(root / "config" / "glossary_fa.json")
    tv = _load_json(root / "config" / "team_venues.json")
    ti = _load_json(root / "config" / "team_identities.json")

    venues_map = tv.get("teams") if isinstance(tv, dict) and isinstance(tv.get("teams"), dict) else {}
    ident_map = ti.get("teams") if isinstance(ti, dict) and isinstance(ti.get("teams"), dict) else {}

    clubs: list[dict[str, Any]] = []
    en_to_fa: dict[str, str] = {}
    for tm in (gl.get("teams") or []):
        if not isinstance(tm, dict):
            continue
        name_en = str(tm.get("name_en") or "").strip()
        name_fa = str(tm.get("name_fa") or name_en).strip()
        code = str(tm.get("id") or "").strip().upper()
        nick = str(tm.get("nickname_fa") or "").strip()
        aliases = [str(a).strip() for a in (tm.get("aliases") or []) if a]
        if name_en:
            en_to_fa[name_en.lower()] = name_fa
        if code:
            en_to_fa[code.lower()] = name_fa

        v_obj = venues_map.get(name_en) if isinstance(venues_map, dict) else None
        stadium_fa = str((v_obj or {}).get("stadium_fa") or "").strip() if isinstance(v_obj, dict) else ""
        id_obj = ident_map.get(name_en) if isinstance(ident_map, dict) else None
        primary_col = ""
        if isinstance(id_obj, dict) and isinstance(id_obj.get("colors"), dict):
            primary_col = str(id_obj["colors"].get("primary") or "").strip()

        clubs.append({
            "code": code,
            "name_en": name_en,
            "name_fa": name_fa,
            "nickname_fa": nick,
            "aliases": aliases,
            "stadium_fa": stadium_fa,
            "primary_color": primary_col,
        })
    return clubs, en_to_fa


def _query_db_matches(
    query: str,
    en_to_fa: dict[str, str],
    *,
    db_path: Path | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """جستجوی مسابقات اخیر/پیش‌رو در SQLite همراه با xG واقعی (در صورت ثبت)."""
    if db_path is None:
        from src.xgpedia.core.sqlite_util import active_db_path
        db_path = active_db_path()
    if not db_path or not Path(db_path).exists():
        return []

    q_low = query.strip().lower()
    is_today_q = q_low in ("", "امروز", "today", "بازی", "مسابقات", "matches")
    out: list[dict[str, Any]] = []
    try:
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                """
                SELECT fixture_id, competition, kickoff_utc, home_team, away_team, status
                FROM fixtures
                ORDER BY kickoff_utc DESC
                LIMIT 120
                """
            ).fetchall()
            matched_rows = []
            for r in rows:
                h_en = str(r["home_team"] or "")
                a_en = str(r["away_team"] or "")
                comp = str(r["competition"] or "")
                h_fa = en_to_fa.get(h_en.lower(), h_en)
                a_fa = en_to_fa.get(a_en.lower(), a_en)
                blob = f"{h_en} {a_en} {h_fa} {a_fa} {comp}".lower()
                if is_today_q or q_low in blob:
                    matched_rows.append((r, h_fa, a_fa))
                if len(matched_rows) >= limit:
                    break

            for r, h_fa, a_fa in matched_rows:
                fid = str(r["fixture_id"])
                xg_rows = conn.execute(
                    """
                    SELECT team_name, value
                    FROM fixture_statistics
                    WHERE fixture_id = ? AND metric = 'expected_goals'
                    """,
                    (fid,),
                ).fetchall()
                xg_map = {str(xr["team_name"]).lower(): xr["value"] for xr in xg_rows if xr["value"] is not None}
                h_xg = xg_map.get(str(r["home_team"] or "").lower())
                a_xg = xg_map.get(str(r["away_team"] or "").lower())
                out.append({
                    "fixture_id": fid,
                    "competition": str(r["competition"] or ""),
                    "kickoff_utc": str(r["kickoff_utc"] or "")[:16].replace("T", " "),
                    "home_fa": h_fa,
                    "away_fa": a_fa,
                    "status": str(r["status"] or ""),
                    "home_xg": float(h_xg) if h_xg is not None else None,
                    "away_xg": float(a_xg) if a_xg is not None else None,
                })
        finally:
            conn.close()
    except Exception:
        return []
    return out


def _search_encyclopedia(query: str, *, root: Path = ROOT, limit: int = 3) -> list[dict[str, str]]:
    """جستجوی سریع در دایره‌المعارف فارسی فوتبال (`config/football_encyclopedia_fa.json`)."""
    q_low = query.strip().lower()
    if len(q_low) < 2:
        return []
    enc = _load_json(root / "config" / "football_encyclopedia_fa.json")
    if not isinstance(enc, dict):
        return []
    hits: list[dict[str, str]] = []
    for section, label_fa in (("players", "بازیکن"), ("clubs", "باشگاه"), ("terms", "اصطلاح فوتبالی")):
        sec_map = enc.get(section)
        if not isinstance(sec_map, dict):
            continue
        for k, v in sec_map.items():
            ks = str(k).strip()
            vs = str(v).strip()
            if q_low in ks.lower() or q_low in vs.lower():
                hits.append({"kind": label_fa, "en": ks, "fa": vs})
                if len(hits) >= limit:
                    return hits
    return hits


def build_inline_search_results(
    query: str,
    *,
    limit: int = 10,
    root: Path = ROOT,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """ساخت لیست نتایج آمادهٔ ارسال برای `@XGPedia_bot <query>` (کاملاً آفلاین و سریع)."""
    q = (query or "").strip()
    q_low = q.lower()
    cap = max(1, min(int(limit), 50))
    clubs, en_to_fa = _load_club_catalog(root)
    results: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    def _add(item: dict[str, Any]) -> None:
        if len(results) >= cap or item["id"] in seen_ids:
            return
        seen_ids.add(item["id"])
        results.append(item)

    # ۱) مسابقات ثبت‌شده در دیتابیس محلی
    matches = _query_db_matches(q, en_to_fa, db_path=db_path, limit=min(5, cap))
    for m in matches:
        if m["home_xg"] is not None and m["away_xg"] is not None:
            xg_line = f"\n📊 <b>امید گل (xG):</b> {m['home_xg']:.2f} — {m['away_xg']:.2f}"
        else:
            xg_line = "\n📊 <b>امید گل (xG):</b> —"
        msg = (
            f"⚽ <b>{html.escape(m['home_fa'])} 🆚 {html.escape(m['away_fa'])}</b>\n"
            f"🏆 {html.escape(m['competition'])}\n"
            f"🕒 {html.escape(m['kickoff_utc'])} UTC | وضعیت: {html.escape(m['status'] or '—')}"
            f"{xg_line}\n\n"
            "📡 \u200e@XGPedia"
        )
        desc = f"{m['competition']} • {m['kickoff_utc']}"
        if m["home_xg"] is not None and m["away_xg"] is not None:
            desc += f" • xG {m['home_xg']:.2f}-{m['away_xg']:.2f}"
        _add({
            "id": _short_id("fx", m["fixture_id"]),
            "title": f"⚽ {m['home_fa']} 🆚 {m['away_fa']}",
            "description": desc[:120],
            "message_text": msg,
        })

    # ۲) جستجوی باشگاه‌ها (نام فارسی، انگلیسی، کد ۳حرفی، لقب یا نام مستعار)
    if q_low and q_low not in ("امروز", "today"):
        for c in clubs:
            blob = " ".join([
                c["code"], c["name_en"], c["name_fa"], c["nickname_fa"], *c["aliases"]
            ]).lower()
            if q_low in blob:
                parts = [f"🏟 <b>{html.escape(c['name_fa'])}</b> ({html.escape(c['name_en'])})"]
                if c["code"]:
                    parts.append(f"🔖 <b>کد رسمی:</b> <code>{html.escape(c['code'])}</code>")
                if c["nickname_fa"]:
                    parts.append(f"✨ <b>لقب:</b> {html.escape(c['nickname_fa'])}")
                if c["stadium_fa"]:
                    parts.append(f"🏟 <b>ورزشگاه خانگی:</b> {html.escape(c['stadium_fa'])}")
                parts.append("\n📡 \u200e@XGPedia")
                desc = f"{c['code']} • {c['stadium_fa'] or c['name_en']}"
                _add({
                    "id": _short_id("clb", c["code"] or c["name_en"]),
                    "title": f"🏟 {c['name_fa']} ({c['code'] or c['name_en']})",
                    "description": desc[:120],
                    "message_text": "\n".join(parts),
                })
                if len(results) >= cap:
                    break

    # ۳) دایره‌المعارف فارسی فوتبال (بازیکنان/اصطلاحات)
    if q_low and len(results) < cap:
        for hit in _search_encyclopedia(q, root=root, limit=3):
            msg = (
                f"📘 <b>{html.escape(hit['fa'])}</b> ({html.escape(hit['kind'])})\n"
                f"🔤 معادل انگلیسی: <code>{html.escape(hit['en'])}</code>\n\n"
                "📡 \u200e@XGPedia"
            )
            _add({
                "id": _short_id("enc", f"{hit['kind']}:{hit['en']}"),
                "title": f"📘 {hit['fa']} — {hit['en']}",
                "description": f"دایره‌المعارف فوتبال فارسی ({hit['kind']})",
                "message_text": msg,
            })

    # ۴) کارت راهنمای سریع وقتی کوئری خالی است یا نتیجه‌ای یافت نشد
    if not results:
        guide_title = "🔍 جستجوی سریع XGPedia" if not q else f"🔍 نتیجه‌ای برای «{q}» پیدا نشد"
        guide_desc = "نام تیم (مثلاً آرسنال، رئال، ARS) یا «امروز» را تایپ کنید"
        guide_msg = (
            "⚽ <b>جستجوی سریع XGPedia در چت‌ها</b>\n"
            "برای ارسال فوری کارت اطلاعات باشگاه، ورزشگاه یا بازی‌های ثبت‌شده، نام تیم را پس از "
            "<code>\u200e@XGPedia_bot</code> بنویسید (مثلاً <code>آرسنال</code> یا <code>Arsenal</code>).\n\n"
            "📡 \u200e@XGPedia"
        )
        _add({
            "id": _short_id("help", q or "empty"),
            "title": guide_title[:80],
            "description": guide_desc,
            "message_text": guide_msg,
        })

    return results
