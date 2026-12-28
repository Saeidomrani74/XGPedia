"""تله‌متری زنده و فهرست جامع قابلیت‌های واقعی XGPedia (`v0.93.0`).

این ماژول به‌صورت خودکار و ماندگار در SQLite (`capability_telemetry`) ثبت می‌کند که کدام:
  1. **ماژول / کارت (`module`)** — ۲۶ خانوادهٔ کارت + ۷ ماژول داخلی
  2. **سازندهٔ کپشن / لحن (`caption`)** — ۱۰ سازندهٔ کپشن کارت + ۴ لحن تحریریه
  3. **اندپوینت / پرووایدر داده (`endpoint`)** — ۵۱ پرووایدر و ۱۰۶ اندپوینت خارجی
در اجرای واقعی با دیتای زنده موفق بوده‌اند (`live_ok`)، روی پریست/کش افتاده‌اند (`fallback`)،
یا خطا داده‌اند (`failed` با متن خطای پاک‌سازی‌شده از توکن‌ها).
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
import threading
from typing import Any

from src.xgpedia.config import ROOT
from src.xgpedia.core.redact import redact_secrets
from src.xgpedia.core.sqlite_util import active_db_path as _active_db_path
from src.xgpedia.core.atomic_io import write_text_atomic

_LOCK = threading.Lock()
_INITIALIZED_DBS: set[tuple[str, int, int, int]] = set()
_URL_RX = re.compile(r"https://[a-zA-Z0-9._-]+(?:/[a-zA-Z0-9._/{}-]*)*")

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS capability_telemetry (
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'untested',
    live_ok_count INTEGER NOT NULL DEFAULT 0,
    fallback_count INTEGER NOT NULL DEFAULT 0,
    fail_count INTEGER NOT NULL DEFAULT 0,
    last_source TEXT NOT NULL DEFAULT '',
    last_error TEXT NOT NULL DEFAULT '',
    last_ok_at TEXT NOT NULL DEFAULT '',
    last_fail_at TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (kind, name)
);
"""


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    p = _active_db_path(db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p), timeout=10.0)
    conn.execute("PRAGMA busy_timeout = 10000")
    st = p.stat() if p.exists() else None
    key = (str(p.resolve()), st.st_dev, st.st_ino, st.st_ctime_ns) if st else (str(p.resolve()), 0, 0, 0)
    if key not in _INITIALIZED_DBS:
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("PRAGMA synchronous = NORMAL")
        except sqlite3.DatabaseError:
            pass
        conn.execute(_SCHEMA_SQL)
        st2 = p.stat() if p.exists() else None
        if st2:
            resolved = str(p.resolve())
            # یک ورودی برای هر فایل: در لینوکس ctime با هر نوشتن عوض می‌شود
            _INITIALIZED_DBS.difference_update({k for k in _INITIALIZED_DBS if k[0] == resolved})
            _INITIALIZED_DBS.add((resolved, st2.st_dev, st2.st_ino, st2.st_ctime_ns))
    return conn



_MOD_TAG_RX = re.compile(r'<[^>]+\bclass="[^"]*\b(?:xm|xe)\b[^"]*"[^>]*>', re.I)
_DATA_MOD_RX = re.compile(r'data-mod="([^"]+)"', re.I)
_MOD_TITLE_RX = re.compile(r'class="[^"]*\b(?:mh-title|mt|tt-bt|otd-mod-title)\b[^"]*"[^>]*>([^<]+)<', re.I)


def extract_rendered_card_modules(body_html: str) -> list[str]:
    """استخراج خودکار نام تک‌تک ماژول‌های رندرشده در بدنهٔ HTML یک کارت (`.xm`/`.xe` و `.mh-title`)."""
    html_s = str(body_html or "")
    if not html_s:
        return []
    mods: list[str] = []
    seen: set[str] = set()

    def _add(name: str) -> None:
        clean = " ".join(name.split()).strip()[:36]
        if clean and clean not in seen:
            seen.add(clean)
            mods.append(clean)

    for mm in _MOD_TAG_RX.finditer(html_s):
        tag = mm.group(0)
        dm = _DATA_MOD_RX.search(tag)
        if dm:
            _add(dm.group(1))
            continue
        snippet = html_s[mm.start(): mm.start() + 650]
        tm = _MOD_TITLE_RX.search(snippet)
        if tm:
            _add(tm.group(1))
        else:
            _add(f"module_{len(mods) + 1}")

    # اگر کارتی به‌جای .xm/.xe از هدرهای .mh-title مستقیم استفاده کرده باشد
    if not mods:
        for tm in _MOD_TITLE_RX.finditer(html_s):
            _add(tm.group(1))
    return mods


def discover_card_modules_catalog() -> dict[str, list[str]]:
    """استخراج کاتالوگ تک‌تک زیرماژول‌های هر ۲۶ کارت از روی `design_masters/*.html`."""
    dm_dir = ROOT / "design_masters"
    catalog: dict[str, list[str]] = {}
    if not dm_dir.exists():
        return catalog
    for p in sorted(dm_dir.glob("*.html")):
        if p.name == "index.html":
            continue
        raw = p.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r'<script id="xg-showcase-data" type="application/json">(.*?)</script>', raw, re.S)
        if not m:
            continue
        try:
            data = json.loads(m.group(1).replace("<\\/", "</"))
        except Exception:
            continue
        mods_union: list[str] = []
        seen: set[str] = set()
        for v in (data.get("variants") or [])[:6]:
            for mn in extract_rendered_card_modules(str(v.get("html") or "")):
                if mn not in seen:
                    seen.add(mn)
                    mods_union.append(mn)
        catalog[p.stem] = mods_union
    return catalog


def record_card_render_modules(
    card_id: str,
    body_html: str,
    *,
    is_sample: bool = False,
    db_path: Path | None = None,
) -> list[str]:
    """ثبت خودکار کارت و تک‌تک زیرماژول‌های رندرشده درون آن در `capability_telemetry`."""
    cid = str(card_id or "").strip()
    if not cid:
        return []
    outcome = "fallback" if is_sample else "live_ok"
    mods = extract_rendered_card_modules(body_html)
    events = [("module", cid, outcome)]
    events += [("card_module", f"{cid}::{m_name}", outcome) for m_name in mods]
    _record_events(events, db_path=db_path)
    return mods


def discover_capability_inventory() -> dict[str, Any]:
    """شمارش و فهرست‌برداری زنده از کل ماژول‌ها، سازنده‌های کپشن و اندپوینت‌های موجود در سورس‌کد."""
    from src.xgpedia.editorial.narrative import EDITORIAL_TONES
    from src.xgpedia.render.visual_qa import ALL_DESIGN_SYSTEM_CARDS

    cards = sorted(ALL_DESIGN_SYSTEM_CARDS)
    inner_mods = sorted(
        p.stem
        for p in (ROOT / "src" / "xgpedia" / "render" / "card_kit" / "modules").glob("*.py")
        if p.name != "__init__.py"
    )
    editorial_mods = sorted(
        p.stem
        for p in (ROOT / "src" / "xgpedia" / "editorial").glob("*.py")
        if p.name != "__init__.py"
    )

    # سازنده‌های کپشن کارت‌ها
    caption_builders: list[str] = ["studio_engine:build_card_caption"]
    for p in sorted((ROOT / "src" / "xgpedia" / "render" / "card_kit").glob("*_card.py")):
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"^def (build_\w*caption\w*)\(", txt, re.M):
            caption_builders.append(f"{p.stem}:{m.group(1)}")
    tones = sorted(EDITORIAL_TONES.keys())

    # پرووایدرها و اندپوینت‌های یکتا
    prov_dir = ROOT / "src" / "xgpedia" / "providers"
    providers: list[str] = []
    endpoints_by_provider: dict[str, list[str]] = {}
    all_urls: set[str] = set()
    for p in sorted(prov_dir.glob("*.py")):
        if p.name in ("__init__.py", "base.py"):
            continue
        providers.append(p.stem)
        txt = p.read_text(encoding="utf-8", errors="ignore")
        urls = sorted(set(_URL_RX.findall(txt)))
        if urls:
            endpoints_by_provider[p.stem] = urls
            all_urls.update(urls)

    card_modules = discover_card_modules_catalog()
    total_card_submodules = sum(len(v) for v in card_modules.values())
    return {
        "cards": cards,
        "card_modules": card_modules,
        "inner_modules": inner_mods,
        "editorial_modules": editorial_mods,
        "caption_builders": sorted(set(caption_builders)),
        "editorial_tones": tones,
        "providers": providers,
        "endpoints_by_provider": endpoints_by_provider,
        "unique_endpoints": sorted(all_urls),
        "counts": {
            "card_families": len(cards),
            "card_submodules": total_card_submodules,
            "inner_modules": len(inner_mods),
            "editorial_modules": len(editorial_mods),
            "caption_builders": len(set(caption_builders)),
            "editorial_tones": len(tones),
            "providers": len(providers),
            "network_providers": len(endpoints_by_provider),
            "unique_endpoints": len(all_urls),
        },
    }


def record_capability(
    kind: str,
    name: str,
    outcome: str = "live_ok",
    *,
    source: str = "",
    error: str = "",
    db_path: Path | None = None,
) -> None:
    """ثبت یک رویداد واقعی (`live_ok` | `fallback` | `failed`) در جدول `capability_telemetry`."""
    _record_events([(kind, name, outcome)], source=source, error=error, db_path=db_path)


def _record_events(
    events: list[tuple[str, str, str]],
    *,
    source: str = "",
    error: str = "",
    db_path: Path | None = None,
) -> None:
    """ثبت چند رویداد `(kind, name, outcome)` با یک اتصال و یک commit."""
    valid: list[tuple[str, str, str]] = []
    for kind, name, outcome in events:
        k = str(kind or "").strip().lower()
        nm = str(name or "").strip()
        oc = str(outcome or "live_ok").strip().lower()
        if k not in ("module", "card_module", "caption", "endpoint") or not nm:
            continue
        valid.append((k, nm, oc if oc in ("live_ok", "fallback", "failed") else "live_ok"))
    if not valid:
        return

    safe_err = redact_secrets(str(error or ""))[:240]
    safe_src = str(source or "")[:120]

    try:
        with _LOCK:
            conn = _connect(db_path)
            try:
                for k, nm, oc in valid:
                    _upsert_event(conn, k, nm, oc, safe_src, safe_err)
                conn.commit()
            finally:
                conn.close()
    except Exception:
        return  # تله‌متری هرگز نباید جریان اصلی رندر یا ربات را متوقف کند


def _upsert_event(conn: sqlite3.Connection, k: str, nm: str, oc: str, safe_src: str, safe_err: str) -> None:
    now_iso = datetime.now(timezone.utc).isoformat()
    row = conn.execute(
        "SELECT live_ok_count, fallback_count, fail_count, last_ok_at, last_fail_at "
        "FROM capability_telemetry WHERE kind=? AND name=?",
        (k, nm),
    ).fetchone()
    ok_c, fb_c, fl_c, last_ok, last_fail = (
        (int(row[0]), int(row[1]), int(row[2]), str(row[3]), str(row[4]))
        if row
        else (0, 0, 0, "", "")
    )
    if oc == "live_ok":
        ok_c += 1
        last_ok = now_iso
        status = "live_ok"
    elif oc == "fallback":
        fb_c += 1
        status = "live_ok" if ok_c > 0 else "fallback"
    else:
        fl_c += 1
        last_fail = now_iso
        status = "failed" if ok_c == 0 else "live_ok"

    conn.execute(
        """
        INSERT INTO capability_telemetry
          (kind, name, status, live_ok_count, fallback_count, fail_count,
           last_source, last_error, last_ok_at, last_fail_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(kind, name) DO UPDATE SET
          status=excluded.status,
          live_ok_count=excluded.live_ok_count,
          fallback_count=excluded.fallback_count,
          fail_count=excluded.fail_count,
          last_source=CASE WHEN excluded.last_source != '' THEN excluded.last_source ELSE capability_telemetry.last_source END,
          last_error=CASE WHEN excluded.last_error != '' THEN excluded.last_error ELSE capability_telemetry.last_error END,
          last_ok_at=excluded.last_ok_at,
          last_fail_at=excluded.last_fail_at,
          updated_at=excluded.updated_at
        """,
        (k, nm, status, ok_c, fb_c, fl_c, safe_src, safe_err, last_ok, last_fail, now_iso),
    )


def load_telemetry_rows(db_path: Path | None = None) -> list[dict[str, Any]]:
    """خواندن تمام رکوردهای ثبت‌شدهٔ تله‌متری از SQLite."""
    p = _active_db_path(db_path)
    if not p.exists():
        return []
    try:
        conn = _connect(db_path)
        try:
            cur = conn.execute(
                "SELECT kind, name, status, live_ok_count, fallback_count, fail_count, "
                "last_source, last_error, last_ok_at, last_fail_at, updated_at "
                "FROM capability_telemetry ORDER BY kind, name"
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]
        finally:
            conn.close()
    except Exception:
        return []


def build_capability_report(db_path: Path | None = None) -> dict[str, Any]:
    """ادغام فهرست استاتیک کل پروژه با آمار زندهٔ تست‌شده در SQLite."""
    inv = discover_capability_inventory()
    rows = load_telemetry_rows(db_path)
    by_kind: dict[str, list[dict[str, Any]]] = {"module": [], "card_module": [], "caption": [], "endpoint": []}
    for r in rows:
        by_kind.setdefault(r["kind"], []).append(r)

    summary: dict[str, dict[str, int]] = {}
    totals_map = {
        "module": inv["counts"]["card_families"] + inv["counts"]["inner_modules"],
        "card_module": inv["counts"]["card_submodules"],
        "caption": inv["counts"]["caption_builders"] + inv["counts"]["editorial_tones"],
        "endpoint": inv["counts"]["unique_endpoints"],
    }
    for k in ("module", "card_module", "caption", "endpoint"):
        items = by_kind.get(k) or []
        ok_n = sum(1 for x in items if x["live_ok_count"] > 0)
        fl_n = sum(1 for x in items if x["live_ok_count"] == 0 and x["fail_count"] > 0)
        # بدون شمارش دوگانه: آیتم دارای هم fallback و هم fail فقط در failing شمرده می‌شود
        fb_n = sum(1 for x in items if x["live_ok_count"] == 0 and x["fail_count"] == 0 and x["fallback_count"] > 0)
        deg_n = sum(
            1 for x in items
            if x["live_ok_count"] > 0 and x["fail_count"] > 0
            and str(x.get("last_fail_at") or "") > str(x.get("last_ok_at") or "")
        )
        tot = max(totals_map[k], len(items))
        summary[k] = {
            "total": tot,
            "live_ok": ok_n,
            "degraded": deg_n,
            "fallback_only": fb_n,
            "failing": fl_n,
            "untested": max(0, tot - ok_n - fb_n - fl_n),
        }

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "inventory_counts": inv["counts"],
        "card_modules_catalog": inv["card_modules"],
        "summary": summary,
        "telemetry": by_kind,
    }


def format_capability_report_text(rep: dict[str, Any], *, detail: bool = False) -> str:
    """قالب‌بندی خوانای فارسی گزارش برای ترمینال و ربات تلگرام."""
    c = rep["inventory_counts"]
    s = rep["summary"]
    lines = [
        "📊 گزارش جامع قابلیت‌ها و تله‌متری زندهٔ XGPedia",
        f"• ماژول‌ها و کارت‌ها: {c['card_families']} خانوادهٔ کارت + {c['inner_modules']} ماژول داخلی "
        f"(تست زنده موفق: {s['module']['live_ok']} | فالبک: {s['module']['fallback_only']} | خطا: {s['module']['failing']} | تست‌نشده: {s['module']['untested']})",
        f"• زیرماژول‌های داخلی هر ۲۶ کارت: {c.get('card_submodules', 0)} زیرماژول "
        f"(تست زنده موفق: {s['card_module']['live_ok']} | فالبک: {s['card_module']['fallback_only']} | تست‌نشده: {s['card_module']['untested']})",
        f"• کپشن‌ها و لحن‌ها: {c['caption_builders']} سازندهٔ کپشن + {c['editorial_tones']} لحن تحریریه "
        f"(تست زنده موفق: {s['caption']['live_ok']} | خطا: {s['caption']['failing']} | تست‌نشده: {s['caption']['untested']})",
        f"• اندپوینت‌ها و پرووایدرها: {c['providers']} پرووایدر / {c['unique_endpoints']} اندپوینت یکتا "
        f"(تست زنده موفق: {s['endpoint']['live_ok']} | خطا: {s['endpoint']['failing']} | تست‌نشده: {s['endpoint']['untested']})",
    ]
    failing = [
        r for k in ("endpoint", "module", "caption") for r in (rep["telemetry"].get(k) or [])
        if r["fail_count"] > 0 and r["live_ok_count"] == 0
    ]
    if failing:
        lines.append("\n⚠️ موارد نیازمند بررسی/جایگزینی (دارای خطا بدون موفقیت زنده):")
        for r in failing[:12]:
            lines.append(f"  - [{r['kind']}] {r['name']} (خطا×{r['fail_count']}): {r['last_error'][:90]}")
    working = [
        r for k in ("endpoint", "module", "caption") for r in (rep["telemetry"].get(k) or [])
        if r["live_ok_count"] > 0
    ]
    if working:
        lines.append(f"\n✅ موارد تأییدشده با دیتای واقعی ({len(working)} مورد):")
        for r in working[:15]:
            lines.append(f"  - [{r['kind']}] {r['name']} (موفق×{r['live_ok_count']})")
    if detail:
        cat = rep.get("card_modules_catalog") or {}
        cm_live = {r["name"]: r for r in (rep["telemetry"].get("card_module") or [])}
        lines.append("\n🧩 تفکیک تک‌تک زیرماژول‌ها در هر کارت:")
        for cid, mlist in sorted(cat.items()):
            if not mlist:
                lines.append(f"  - {cid}: (کارت تک‌صفحه‌ای/اسلایدی)")
                continue
            tags = []
            for mn in mlist:
                rec = cm_live.get(f"{cid}::{mn}")
                st = "✅" if (rec and rec["live_ok_count"] > 0) else ("🟡" if (rec and rec["fallback_count"] > 0) else "⬜")
                tags.append(f"{st}{mn}")
            lines.append(f"  - {cid} ({len(mlist)}): " + " | ".join(tags))
    return "\n".join(lines)


def export_capability_report_json(out_path: Path | None = None, *, db_path: Path | None = None) -> Path:
    rep = build_capability_report(db_path=db_path)
    target = Path(out_path) if out_path is not None else (ROOT / "data" / "capability_report.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(target, json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target
