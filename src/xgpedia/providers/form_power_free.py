"""پرووایدر رایگان کارت «رتبه‌بندی قدرت فرم در برابر جایگاه جدول» (`form_power` — فاز ۱، v0.81.0).

الهام از `tom-draper/pldashboard`:
- مقایسهٔ فرم ۵ بازی اخیر (`form_ppg` و `form_rank`) با میانگین فصل و رتبهٔ فعلی جدول (`season_ppg` و `table_rank`)
- کشف خودکار تیم‌های «داغ / فراتر از جایگاه جدول» (`rank_delta > 0`) و «سرد / افت‌کرده» (`rank_delta < 0`)
- قاعدهٔ اکید `null ≠ 0`: اگر فرم یا xG واقعی موجود نباشد، عدد جعلی ساخته نمی‌شود (`None`).
- پریست‌های آماده (`config/form_power_presets.json`) صرفاً با برچسب `is_preset=True` (نشان «نمونه استودیو • SAMPLE»).
"""
from __future__ import annotations

from src.xgpedia.config import current_season_label

import json
import logging
from pathlib import Path
from typing import Any

from src.xgpedia.config import ROOT, canonical_team_name, team_identity, team_name_fa
from src.xgpedia.providers.stat_values import goal_diff, int_or_none

log = logging.getLogger(__name__)
PRESETS_PATH = ROOT / "config" / "form_power_presets.json"

_PTS_MAP = {"W": 3, "D": 1, "L": 0}


def _form_points(form: list[str] | None) -> tuple[int | None, float | None]:
    """محاسبهٔ امتیاز و میانگین امتیاز فرم ۵ بازی اخیر؛ اگر فرم خالی باشد `(None, None)`."""
    if not form:
        return None, None
    clean = [str(ch).strip().upper() for ch in form if str(ch).strip().upper() in _PTS_MAP]
    if not clean:
        return None, None
    pts = sum(_PTS_MAP[c] for c in clean[-5:])
    ppg = round(pts / len(clean[-5:]), 2)
    return pts, ppg


def _load_db_last5_xg_map() -> dict[str, float]:
    """خواندن میانگین xG پنج بازی اخیر تیم‌ها از SQLite محلی (در صورت وجود دادهٔ واقعی)."""
    out: dict[str, float] = {}
    try:
        from src.xgpedia import db as db_mod
        if not db_mod.DATABASE_PATH.exists():
            return out
        with db_mod.db() as conn:
            rows = conn.execute(
                """
                SELECT s.team, s.value, f.kickoff_utc
                FROM fixture_statistics s
                JOIN fixtures f ON f.fixture_id = s.fixture_id
                WHERE s.metric = 'expected_goals' AND s.value IS NOT NULL AND f.status = 'finished'
                ORDER BY f.kickoff_utc DESC
                """
            ).fetchall()
        by_team: dict[str, list[float]] = {}
        for r in rows:
            t_canon = canonical_team_name(str(r["team"] or ""))
            if not t_canon:
                continue
            lst = by_team.setdefault(t_canon, [])
            if len(lst) < 5:
                lst.append(float(r["value"]))
        for t, vals in by_team.items():
            if vals:
                out[t] = round(sum(vals) / len(vals), 2)
    except Exception as _em_exc:
        from src.xgpedia.core.error_metrics import record_error as _rec_err
        _rec_err("provider.form_power", _em_exc)
    return out


def _load_db_last5_form_map() -> dict[str, list[str]]:
    """استخراج فرم واقعی ۵ بازی اخیر تیم‌ها از نتایج ثبت‌شده در SQLite محلی (بدون عدد جعلی)."""
    out: dict[str, list[str]] = {}
    try:
        from src.xgpedia import db as db_mod
        if not db_mod.DATABASE_PATH.exists():
            return out
        with db_mod.db() as conn:
            rows = conn.execute(
                """
                SELECT f.fixture_id, f.home_team, f.away_team, f.kickoff_utc,
                       sh.value AS hg, sa.value AS ag
                FROM fixtures f
                JOIN fixture_statistics sh ON sh.fixture_id = f.fixture_id AND sh.team = f.home_team AND sh.metric = 'goals'
                JOIN fixture_statistics sa ON sa.fixture_id = f.fixture_id AND sa.team = f.away_team AND sa.metric = 'goals'
                WHERE f.status = 'finished' AND sh.value IS NOT NULL AND sa.value IS NOT NULL
                ORDER BY f.kickoff_utc DESC
                """
            ).fetchall()
        by_team: dict[str, list[str]] = {}
        for r in rows:
            h_c = canonical_team_name(str(r["home_team"] or ""))
            a_c = canonical_team_name(str(r["away_team"] or ""))
            hg, ag = int(round(float(r["hg"]))), int(round(float(r["ag"])))
            h_res = "W" if hg > ag else ("L" if hg < ag else "D")
            a_res = "W" if ag > hg else ("L" if ag < hg else "D")
            if h_c and len(by_team.setdefault(h_c, [])) < 5:
                by_team[h_c].append(h_res)
            if a_c and len(by_team.setdefault(a_c, [])) < 5:
                by_team[a_c].append(a_res)
        for t, vals in by_team.items():
            if vals:
                out[t] = list(reversed(vals))
    except Exception as _em_exc:
        from src.xgpedia.core.error_metrics import record_error as _rec_err
        _rec_err("provider.form_power", _em_exc)
    return out


def compute_form_power_table(
    standings_item: dict[str, Any],
    *,
    db_xg_l5: dict[str, float] | None = None,
    db_form_l5: dict[str, list[str]] | None = None,
) -> dict[str, Any] | None:
    """تبدیل یک آیتم جدول رده‌بندی به مدل تحلیلی «قدرت فرم در برابر جایگاه جدول»."""
    raw_teams = standings_item.get("teams") or []
    if len(raw_teams) < 4:
        return None

    xg_map = db_xg_l5 if db_xg_l5 is not None else _load_db_last5_xg_map()
    form_map = db_form_l5 if db_form_l5 is not None else _load_db_last5_form_map()
    enriched: list[dict[str, Any]] = []

    for idx, t in enumerate(raw_teams, 1):
        if not isinstance(t, dict):
            continue
        name_en = canonical_team_name(str(t.get("name_en") or t.get("nameEn") or t.get("name") or ""))
        name_fa = str(t.get("name") or (team_name_fa(name_en) if name_en else "")).strip()
        if not name_fa:
            continue
        ident = team_identity(name_en or name_fa) or {}
        code = str(t.get("code") or ident.get("code") or "").upper()
        color = str(t.get("color") or ident.get("primary") or "#38BDF8")

        table_rank = int(t.get("rank") or idx)
        mp_raw = t.get("mp") if t.get("mp") is not None else t.get("played")
        pts_raw = t.get("pts")
        mp = int(mp_raw) if mp_raw is not None else None
        pts = int(pts_raw) if pts_raw is not None else None
        season_ppg = round(pts / mp, 2) if (pts is not None and mp is not None and mp > 0) else None

        raw_f = t.get("form") or (form_map.get(name_en) if name_en else None) or []
        form_list = [str(ch).strip().upper() for ch in raw_f if str(ch).strip().upper() in _PTS_MAP][-5:]
        f_pts, f_ppg = _form_points(form_list)
        if f_ppg is None:
            continue

        ppg_delta = round(f_ppg - season_ppg, 2) if (season_ppg is not None) else None
        # قانون null ≠ 0 (ممیزی دور ۴): xg_l5 فقط از ۵ بازی اخیر می‌آید و با xg90 کل فصل جایگزین نمی‌شود
        xg_l5 = xg_map.get(name_en) if name_en else None

        gd = int_or_none(t.get("gd"))
        enriched.append({
            "name": name_fa,
            "name_en": name_en or name_fa,
            "code": code,
            "color": color,
            "table_rank": table_rank,
            "mp": mp,
            "pts": pts,
            "season_ppg": season_ppg,
            "form": form_list,
            "form_pts": f_pts,
            "form_ppg": f_ppg,
            "ppg_delta": ppg_delta,
            "xg_l5": xg_l5,
            "gd": gd if gd is not None else goal_diff(int_or_none(t.get("gf")), int_or_none(t.get("ga"))),
        })

    if len(enriched) < 4:
        return None

    # رتبه‌بندی قدرت فرم ۵ بازی اخیر (میانگین امتیاز فرم، سپس امتیاز فرم، سپس تفاضل گل)
    by_form = sorted(
        enriched,
        key=lambda x: (-(x["form_ppg"] or 0.0), -(x["form_pts"] or 0), -(x["gd"] or 0), x["table_rank"]),
    )
    for f_rank, row in enumerate(by_form, 1):
        row["form_rank"] = f_rank
        row["rank_delta"] = row["table_rank"] - f_rank

    risers = sorted(by_form, key=lambda x: (-x["rank_delta"], -(x["ppg_delta"] or 0.0)))
    fallers = sorted(by_form, key=lambda x: (x["rank_delta"], (x["ppg_delta"] or 0.0)))
    hot = risers[0]
    cold = fallers[0]

    lg_fa = str(standings_item.get("name") or "لیگ اروپا")
    lg_en = str(standings_item.get("leagueEn") or "EUROPEAN LEAGUE").upper()
    lg_code = str(standings_item.get("code") or standings_item.get("id") or "EU").upper()
    season = str(standings_item.get("season") or current_season_label())
    verdict = (
        f"{hot['name']} با جهش +{hot['rank_delta']} پله‌ای (رتبهٔ جدول {hot['table_rank']} در برابر رتبهٔ فرم {hot['form_rank']}) "
        f"داغ‌ترین تیم ۵ هفتهٔ اخیر است؛ در مقابل {cold['name']} با افت {cold['rank_delta']} پله‌ای بیشترین فاصله منفی از جایگاه جدولی خود را دارد."
    )

    return {
        "id": f"live_fp_{lg_code.lower()}",
        "is_preset": bool(standings_item.get("is_preset")),
        "league_code": lg_code,
        "league_fa": lg_fa,
        "league_en": lg_en,
        "season": season,
        "round_fa": str(standings_item.get("round") or "فرم ۵ بازی اخیر در برابر جایگاه جدول"),
        "title": f"قدرت فرم در برابر جایگاه جدول — {lg_fa}",
        "subtitle": "مقایسهٔ فرم ۵ بازی اخیر با رتبهٔ فعلی جدول",
        "source": str(standings_item.get("source") or "ESPN / Understat / XGPedia"),
        "editorial_verdict": verdict,
        "teams": by_form,
    }


def load_form_power_presets(path: Path | None = None) -> list[dict[str, Any]]:
    """بارگذاری پریست‌های نمونه از `config/form_power_presets.json` با تگ اجباری `is_preset=True`."""
    p = path or PRESETS_PATH
    if not p.exists():
        return []
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        items = raw.get("presets") if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            return []
        out: list[dict[str, Any]] = []
        for it in items:
            if isinstance(it, dict):
                cp = dict(it)
                cp["is_preset"] = True
                cp.setdefault("source", "نمونه استودیو • XGPedia Sample")
                out.append(cp)
        return out
    except Exception as _em_exc:
        from src.xgpedia.core.error_metrics import record_error as _rec_err
        _rec_err("provider.form_power", _em_exc)
        return []


def fetch_live_form_power_items(*, force_refresh: bool = False) -> list[dict[str, Any]]:
    """استخراج زندهٔ رتبه‌بندی قدرت فرم ۵ بازی اخیر در برابر جدول برای ۵ لیگ معتبر اروپا."""
    out: list[dict[str, Any]] = []
    try:
        from src.xgpedia.providers.standings_free import (
            STANDINGS_LEAGUE_SPECS,
            fetch_fpl_premier_league_standings,
            fetch_live_standings,
        )
        st_items = fetch_live_standings(force_refresh=force_refresh)
        db_xg = _load_db_last5_xg_map()
        db_form = _load_db_last5_form_map()
        for st in st_items:
            if not isinstance(st, dict) or st.get("is_preset"):
                continue
            fp = compute_form_power_table(st, db_xg_l5=db_xg, db_form_l5=db_form)
            if fp:
                out.append(fp)
        # اگر جدول‌های FDO/ESPN بدون فیلد form برگشتند، جدول زندهٔ FPL (دارای فرم واقعی ۵ بازی اخیر) را مستقیم اضافه کن
        if not out:
            pl_spec = next((s for s in STANDINGS_LEAGUE_SPECS if s.get("espn_slug") == "eng.1"), None)
            if pl_spec:
                fpl_st = fetch_fpl_premier_league_standings(pl_spec)
                if fpl_st:
                    fp_pl = compute_form_power_table(fpl_st, db_xg_l5=db_xg, db_form_l5=db_form)
                    if fp_pl:
                        out.append(fp_pl)
    except Exception as _em_exc:
        from src.xgpedia.core.error_metrics import record_error as _rec_err
        _rec_err("provider.form_power", _em_exc)
    return out


def fetch_form_power_items(*, include_live: bool = True, force_refresh: bool = False) -> dict[str, list[dict[str, Any]]]:
    live = fetch_live_form_power_items(force_refresh=force_refresh) if include_live else []
    presets = load_form_power_presets()
    return {"live": live, "presets": presets}


def hydrate_form_power_item(item: dict[str, Any], *, fetch_network: bool = False) -> dict[str, Any]:
    """تضمین کامل‌بودن فیلدهای آیتم قدرت فرم پیش از رندر (بدون تغییر روی پریست‌ها)."""
    out = dict(item or {})
    if out.get("is_preset") or str(out.get("id") or "").startswith("preset_"):
        out["is_preset"] = True
        return out
    teams = out.get("teams") or []
    if teams and all("form_rank" in t for t in teams):
        return out
    recomputed = compute_form_power_table(out)
    return recomputed if recomputed else out
