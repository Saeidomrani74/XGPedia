"""سازندهٔ زندهٔ پوستر ویژهٔ روز (`special_poster` — `v0.97.3`) از مهم‌ترین بازی Tier 1 امروز + ساعت پخش صداوسیما."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from src.xgpedia.config import canonical_team_name, current_season_label, team_identity, team_name_fa
from src.xgpedia.core.match_tier import classify_match_tier

_COMP_FA: dict[str, str] = {
    "PL": "لیگ برتر انگلیس",
    "PD": "لالیگا اسپانیا",
    "SA": "سری آ ایتالیا",
    "BL1": "بوندسلیگا آلمان",
    "FL1": "لیگ یک فرانسه",
    "CL": "لیگ قهرمانان اروپا",
    "EL": "لیگ اروپا",
    "PGPL": "لیگ برتر خلیج فارس",
}

_COMP_EN: dict[str, str] = {
    "PL": "PREMIER LEAGUE",
    "PD": "LALIGA EA SPORTS",
    "SA": "SERIE A",
    "BL1": "BUNDESLIGA",
    "FL1": "LIGUE 1",
    "CL": "UEFA CHAMPIONS LEAGUE",
    "EL": "UEFA EUROPA LEAGUE",
    "PGPL": "PERSIAN GULF PRO LEAGUE",
}


def _mget(match: Any, key: str, default: Any = None) -> Any:
    if isinstance(match, dict):
        return match.get(key, default)
    return getattr(match, key, default)


def _lookup_team_color(canonical_name: str, default_color: str) -> str:
    try:
        info = team_identity(canonical_name) or {}
        colors = info.get("colors")
        raw_col = ""
        if isinstance(colors, dict):
            raw_col = str(colors.get("primary") or "")
        elif isinstance(colors, list) and colors:
            raw_col = str(colors[0] or "")
        col = (raw_col or str(info.get("primary_color") or info.get("color") or "")).strip()
        if col.startswith("#") and len(col) in (4, 7):
            return col
    except Exception:
        pass
    return default_color


def _resolve_irib_broadcast_label(
    home_en: str,
    away_en: str,
    home_fa: str,
    away_fa: str,
    kickoff_tehran: str,
    *,
    irib_programs: list[Any] | None = None,
    fetch_irib: bool = False,
) -> str:
    """یافتن شبکه و ساعت پخش زنده از جدول صداوسیما (شبکه سه / ورزش)."""
    programs = irib_programs
    if programs is None and fetch_irib:
        try:
            from src.xgpedia.providers.irib_conductor import fetch_today_irib_programs

            programs = fetch_today_irib_programs()
        except Exception:
            programs = []
    if not programs:
        return ""
    try:
        from src.xgpedia.providers.irib_conductor import match_fixture_broadcast

        hit = match_fixture_broadcast(
            programs,
            home_en,
            away_en,
            home_fa=home_fa,
            away_fa=away_fa,
            kickoff_tehran=kickoff_tehran,
        )
        if hit is not None:
            ch = str(getattr(hit, "channel_label", "") or "").strip()
            st = str(getattr(hit, "start_time", "") or kickoff_tehran).strip()
            if ch and st:
                return f"{ch} · ساعت {st}"
            return ch
    except Exception:
        pass
    return ""


def build_live_special_poster_item(
    match: Any,
    *,
    mode: str = "matchday",
    irib_programs: list[Any] | None = None,
    fetch_irib: bool = False,
    now_dt: datetime | None = None,
) -> dict[str, Any]:
    """تبدیل مهم‌ترین بازی زندهٔ Tier 1 امروز به آیتم استاندارد `special_poster` (با `is_sample=False`)."""
    comp = str(_mget(match, "competition") or "").strip().upper()
    home_en_raw = str(_mget(match, "home_team") or _mget(match, "home_en") or _mget(match, "home") or "Home")
    away_en_raw = str(_mget(match, "away_team") or _mget(match, "away_en") or _mget(match, "away") or "Away")
    home_c = canonical_team_name(home_en_raw)
    away_c = canonical_team_name(away_en_raw)
    home_fa = str(_mget(match, "home_fa") or team_name_fa(home_c) or home_c)
    away_fa = str(_mget(match, "away_fa") or team_name_fa(away_c) or away_c)
    ko_tehran = str(_mget(match, "kickoff_tehran") or "").strip()
    fid = str(_mget(match, "fixture_id") or _mget(match, "id") or f"live_{home_c}_{away_c}")

    tier, tier_reason = classify_match_tier(match)
    eff_mode = "derby" if ("دربی" in tier_reason and mode == "matchday") else mode

    comp_fa = _COMP_FA.get(comp, comp or "فوتبال اروپا")
    comp_en = _COMP_EN.get(comp, comp or "MATCHDAY")
    broadcast_lbl = _resolve_irib_broadcast_label(
        home_c,
        away_c,
        home_fa,
        away_fa,
        ko_tehran,
        irib_programs=irib_programs,
        fetch_irib=fetch_irib,
    )

    kickoff_disp = f"امروز ساعت {ko_tehran} تهران" if ko_tehran else "امروز"
    subbrand = "iran" if comp == "PGPL" else "main"

    metrics = [
        {"label": "سطح اهمیت", "value": f"Tier {tier} · {tier_reason}"},
        {"label": "ساعت شروع", "value": ko_tehran or "—"},
    ]
    if broadcast_lbl:
        metrics.append({"label": "پخش زنده", "value": broadcast_lbl})

    return {
        "id": f"live_sp_{fid}",
        "fixture_id": fid,
        "mode": eff_mode,
        "is_sample": False,
        "label": f"{home_fa} × {away_fa} ({comp_fa})",
        "subbrand": subbrand,
        "brand_mono": False,
        "competition": comp_fa,
        "round": f"{tier_reason} • فصل {current_season_label()}",
        "kickoff": kickoff_disp,
        "stadium": str(_mget(match, "stadium") or ""),
        "broadcast": broadcast_lbl or "پخش زنده شبکه‌های ورزشی",
        "title_fa": f"{home_fa} مقابل {away_fa}",
        "headline": f"نبرد ویژه امروز: {home_fa} × {away_fa}",
        "subtitle_en": f"{comp_en} • MATCHDAY SPOTLIGHT",
        "tagline": f"{tier_reason} در {comp_fa} — {kickoff_disp}" + (f" | {broadcast_lbl}" if broadcast_lbl else ""),
        "home": {
            "name": home_c,
            "name_fa": home_fa,
            "color": _lookup_team_color(home_c, "#E62E45"),
            "form": "",
        },
        "away": {
            "name": away_c,
            "name_fa": away_fa,
            "color": _lookup_team_color(away_c, "#38BDF8"),
            "form": "",
        },
        "metrics": metrics,
        "source": "XGPedia Live Fixtures" + (" / IRIB" if broadcast_lbl else ""),
        "micro_tag": f"{comp_en} • {eff_mode.upper()} • {current_season_label()}",
    }
