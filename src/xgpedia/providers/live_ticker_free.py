"""پرووایدر رایگان «تیکر زندهٔ دقیقه‌به‌دقیقه (Live Ticker) + کارت بین دو نیمه» (`live_ticker` — فاز ۱، v0.82.0).

منابع رایگان (صرفاً Association Football / `soccer`، بدون کلید API، با `httpx.Client(timeout=...)`):
1. `worldcup26.ir/get/soccer/{league}/scoreboard` و `worldcup26.ir/get/soccer/{league}/events/{eventId}/plays`
2. پشتیبان مستقیم ESPN public (`site.api.espn.com/apis/site/v2/sports/soccer/{league}/summary`)
3. پریست‌های آماده (`config/live_ticker_presets.json`) صرفاً با برچسب `is_preset=True`.
قاعدهٔ اکید `null ≠ 0`: هر آماری که در پاسخ زنده نباشد `None` می‌ماند و در کارت مخفی می‌شود.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import httpx

from src.xgpedia.config import ROOT, canonical_team_name, team_identity, team_name_fa, translate_player_fa

log = logging.getLogger(__name__)
PRESETS_PATH = ROOT / "config" / "live_ticker_presets.json"
WC26_BASE = "https://worldcup26.ir/get/soccer"
ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"

LIVE_LEAGUES: tuple[tuple[str, str, str], ...] = (
    ("eng.1", "لیگ برتر انگلیس", "PREMIER LEAGUE"),
    ("uefa.champions", "لیگ قهرمانان اروپا", "UEFA CHAMPIONS LEAGUE"),
    ("uefa.europa", "لیگ اروپا", "UEFA EUROPA LEAGUE"),
    ("esp.1", "لالیگا اسپانیا", "LA LIGA"),
    ("ita.1", "سری آ ایتالیا", "SERIE A"),
    ("ger.1", "بوندس‌لیگا آلمان", "BUNDESLIGA"),
    ("fra.1", "لیگ ۱ فرانسه", "LIGUE 1"),
)

_EVENT_EMOJI = {
    "goal": "⚽",
    "red_card": "🟥",
    "yellow_card": "🟨",
    "substitution": "🔄",
    "big_chance": "🎯",
}


def _classify_play_type(play: dict[str, Any]) -> str | None:
    t_obj = play.get("type") if isinstance(play.get("type"), dict) else {}
    raw_t = f"{t_obj.get('text', '')} {t_obj.get('type', '')} {play.get('text', '')}".lower()
    if play.get("scoringPlay") or "goal" in raw_t or "penalty - scored" in raw_t:
        if "offside" not in raw_t and "missed" not in raw_t and "saved" not in raw_t and "no goal" not in raw_t:
            return "goal"
    if play.get("redCard") or "red card" in raw_t or "sent off" in raw_t:
        return "red_card"
    if play.get("yellowCard") or "yellow card" in raw_t:
        return "yellow_card"
    if "substitution" in raw_t or "replaces" in raw_t:
        return "substitution"
    if "hit the" in raw_t or "crossbar" in raw_t or "post" in raw_t or "penalty - saved" in raw_t or "penalty - missed" in raw_t:
        return "big_chance"
    return None


def parse_live_plays(
    plays_payload: dict[str, Any] | list[dict[str, Any]],
    *,
    home_team_id: str | None = None,
    away_team_id: str | None = None,
    max_events: int = 10,
) -> list[dict[str, Any]]:
    """استخراج رویدادهای کلیدی دقیقه‌به‌دقیقه (گل، کارت قرمز/زرد، تعویض، موقعیت خطرناک) از `/plays`."""
    if isinstance(plays_payload, list):
        raw_plays = plays_payload
    elif isinstance(plays_payload, dict):
        raw_plays = (
            plays_payload.get("items")
            or plays_payload.get("plays")
            or plays_payload.get("keyEvents")
            or plays_payload.get("commentary")
            or []
        )
    else:
        return []

    events: list[dict[str, Any]] = []
    for pl in raw_plays:
        if not isinstance(pl, dict):
            continue
        ev_type = _classify_play_type(pl)
        if not ev_type:
            continue

        clk = pl.get("clock")
        if isinstance(clk, dict):
            minute = str(clk.get("displayValue") or clk.get("value") or "").strip()
        elif isinstance(pl.get("time"), dict):
            minute = str(pl["time"].get("displayValue") or "").strip()
        else:
            minute = str(pl.get("minute") or clk or "").strip()
        if minute and not minute.endswith("'") and minute[0].isdigit():
            minute += "'"

        tid = str((pl.get("team") or {}).get("id") or "") if isinstance(pl.get("team"), dict) else ""
        if home_team_id and tid == str(home_team_id):
            side = "home"
        elif away_team_id and tid == str(away_team_id):
            side = "away"
        else:
            side = str(pl.get("side") or "neutral")

        # نام بازیکن از participants
        player_raw = ""
        parts = pl.get("participants") or []
        if isinstance(parts, list) and parts:
            first_p = parts[0] if isinstance(parts[0], dict) else {}
            ath = first_p.get("athlete") if isinstance(first_p.get("athlete"), dict) else {}
            player_raw = str(ath.get("displayName") or ath.get("shortName") or first_p.get("name") or "").strip()
        if not player_raw:
            player_raw = str(pl.get("player") or "").strip()
        player_fa = translate_player_fa(player_raw) if player_raw else ""

        detail = str(pl.get("shortText") or pl.get("text") or "").strip()
        if len(detail) > 95:
            detail = detail[:92].rstrip() + "…"

        events.append({
            "minute": minute or "—",
            "type": ev_type,
            "side": side,
            "player": player_fa or "رویداد بازی",
            "detail": detail,
        })

    return events[-max_events:]


def _parse_float_or_none(v: Any) -> float | None:
    if v in (None, "", "—", "-"):
        return None
    try:
        return float(str(v).replace("%", "").strip())
    except (TypeError, ValueError):
        return None


def build_live_ticker_item(
    event_obj: dict[str, Any],
    plays_payload: dict[str, Any] | list[dict[str, Any]] | None,
    *,
    league_slug: str,
    competition_fa: str,
    competition_en: str,
) -> dict[str, Any] | None:
    """تبدیل یک رویداد زنده/بین‌دونیمه/پایان‌یافته به آیتم استاندارد کارت `live_ticker`."""
    comps = event_obj.get("competitions") or []
    comp = comps[0] if (isinstance(comps, list) and comps) else event_obj
    competitors = comp.get("competitors") or []
    home_c = next((c for c in competitors if c.get("homeAway") == "home"), None)
    away_c = next((c for c in competitors if c.get("homeAway") == "away"), None)
    if not home_c or not away_c:
        return None

    h_team = home_c.get("team") or {}
    a_team = away_c.get("team") or {}
    h_en = canonical_team_name(str(h_team.get("displayName") or h_team.get("name") or ""))
    a_en = canonical_team_name(str(a_team.get("displayName") or a_team.get("name") or ""))
    if not h_en or not a_en:
        return None

    h_id = str(h_team.get("id") or home_c.get("id") or "")
    a_id = str(a_team.get("id") or away_c.get("id") or "")
    h_ident = team_identity(h_en) or {}
    a_ident = team_identity(a_en) or {}

    st_type = (comp.get("status") or event_obj.get("status") or {}).get("type") or {}
    state = str(st_type.get("state") or "").lower()
    st_name = str(st_type.get("name") or "").upper()
    clock_disp = str((comp.get("status") or event_obj.get("status") or {}).get("displayClock") or st_type.get("shortDetail") or "").strip()

    if "HALFTIME" in st_name or clock_disp.upper() == "HT":
        phase = "HT"
        clock_fa = "بین دو نیمه"
    elif state == "post" or st_type.get("completed"):
        phase = "FT"
        clock_fa = "پایان بازی"
    else:
        phase = "LIVE"
        clock_fa = clock_disp or "زنده"

    h_score = int(float(home_c["score"])) if home_c.get("score") not in (None, "") else None
    a_score = int(float(away_c["score"])) if away_c.get("score") not in (None, "") else None

    events = parse_live_plays(plays_payload or {}, home_team_id=h_id, away_team_id=a_id)

    # استخراج آمار واقعی (null != 0) از statistics داخل competitors
    def _stat_map(c_obj: dict[str, Any]) -> dict[str, float]:
        out_m: dict[str, float] = {}
        for s in c_obj.get("statistics") or []:
            if not isinstance(s, dict):
                continue
            k = str(s.get("name") or "").strip().lower()
            val = _parse_float_or_none(s.get("displayValue") if s.get("displayValue") is not None else s.get("value"))
            if k and val is not None:
                out_m[k] = val
        return out_m

    hm = _stat_map(home_c)
    am = _stat_map(away_c)
    stats: dict[str, list[float]] = {}
    for out_k, keys in (
        ("xg", ("expectedgoals", "xg")),
        ("possession", ("possessionpct", "possession")),
        ("shots", ("totalshots", "shots")),
        ("sot", ("shotsontarget", "sot")),
        ("corners", ("woncorners", "corners")),
    ):
        hv = next((hm[k] for k in keys if k in hm), None)
        av = next((am[k] for k in keys if k in am), None)
        if hv is not None and av is not None:
            stats[out_k] = [hv, av]

    h_fa = team_name_fa(h_en)
    a_fa = team_name_fa(a_en)
    sc_txt = f"{h_score} - {a_score}" if (h_score is not None and a_score is not None) else "vs"
    phase_lbl = "بین دو نیمه" if phase == "HT" else ("پایان بازی" if phase == "FT" else f"زنده {clock_fa}")
    ev_id = str(event_obj.get("id") or f"{h_en}_{a_en}")

    goals_h = [f"{e['player']} {e['minute']}" for e in events if e["type"] == "goal" and e["side"] == "home"]
    goals_a = [f"{e['player']} {e['minute']}" for e in events if e["type"] == "goal" and e["side"] == "away"]

    verdict = (
        f"گزارش {phase_lbl}: {h_fa} {sc_txt} {a_fa} — "
        f"{len(events)} رویداد کلیدی ثبت‌شده تا این لحظه در {competition_fa}."
    )

    return {
        "id": f"live_lt_{ev_id}",
        "is_preset": False,
        "event_id": ev_id,
        "league_slug": league_slug,
        "competition_fa": competition_fa,
        "competition_en": competition_en,
        "phase": phase,
        "clock": clock_fa,
        "title": f"{phase_lbl} | {h_fa} {sc_txt} {a_fa}",
        "source": "worldcup26.ir / ESPN Live",
        "home": {
            "name": h_fa,
            "name_en": h_en,
            "code": str(h_ident.get("code") or "").upper(),
            "color": str(h_ident.get("primary") or "#E62E45"),
            "score": h_score,
            "scorers": "، ".join(goals_h),
        },
        "away": {
            "name": a_fa,
            "name_en": a_en,
            "code": str(a_ident.get("code") or "").upper(),
            "color": str(a_ident.get("primary") or "#38BDF8"),
            "score": a_score,
            "scorers": "، ".join(goals_a),
        },
        "stats": stats,
        "events": events,
        "editorial_verdict": verdict,
    }


def format_live_ticker_text_fa(item: dict[str, Any]) -> str:
    """قالب متنی کوتاه و فوری تیکر زنده برای انتشار سریع در تلگرام (≤۱۰۲۴ کاراکتر)."""
    h = item.get("home") or {}
    a = item.get("away") or {}
    hs = h.get("score")
    as_ = a.get("score")
    sc = f"{hs} - {as_}" if (hs is not None and as_ is not None) else "vs"
    fallback_ttl = f"{h.get('name', '')} {sc} {a.get('name', '')}".strip()
    lines = [
        f"🔴 <b>{item.get('title') or fallback_ttl}</b>",
        f"🏆 {item.get('competition_fa', '')} | ⏱ {item.get('clock', '')}",
        "",
    ]
    for ev in (item.get("events") or [])[-6:]:
        emo = _EVENT_EMOJI.get(str(ev.get("type") or ""), "•")
        lines.append(f"{emo} <b>{ev.get('minute', '')}</b> {ev.get('player', '')} — {ev.get('detail', '')}")
    if item.get("editorial_verdict"):
        lines.append(f"\n📌 {item['editorial_verdict']}")
    lines.append("\n@XGPedia #تیکر_زنده")
    text = "\n".join(lines)
    return text[:1020] + "…" if len(text) > 1024 else text


def load_live_ticker_presets(path: Path | None = None) -> list[dict[str, Any]]:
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
        _rec_err("provider.live_ticker", _em_exc)
        return []


def fetch_live_ticker_items(*, force_refresh: bool = False, timeout: float = 8.0) -> list[dict[str, Any]]:
    """دریافت بازی‌های زنده و بین‌دونیمه (و پایان‌یافتهٔ امروز) از worldcup26.ir + پشتیبان ESPN."""
    out: list[dict[str, Any]] = []
    headers = {"User-Agent": "XGPedia/0.82 (LiveTicker)"}
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True, headers=headers) as client:
            for slug, comp_fa, comp_en in LIVE_LEAGUES:
                sb_data = None
                for base in (WC26_BASE, ESPN_BASE):
                    try:
                        r = client.get(f"{base}/{slug}/scoreboard")
                        if r.status_code == 200:
                            sb_data = r.json()
                            break
                    except Exception:
                        continue
                if not isinstance(sb_data, dict):
                    continue
                for ev in (sb_data.get("events") or [])[:6]:
                    if not isinstance(ev, dict):
                        continue
                    state = str(((ev.get("status") or {}).get("type") or {}).get("state") or "").lower()
                    if state not in ("in", "post"):
                        continue
                    ev_id = str(ev.get("id") or "")
                    plays_payload = None
                    if ev_id:
                        try:
                            plays_url = (
                                f"{WC26_BASE}/{slug}/events/{ev_id}/plays"
                                if base == WC26_BASE
                                else f"{ESPN_BASE}/{slug}/summary?event={ev_id}"
                            )
                            rp = client.get(plays_url)
                            if rp.status_code == 200:
                                plays_payload = rp.json()
                        except Exception:
                            pass
                    item = build_live_ticker_item(
                        ev, plays_payload, league_slug=slug, competition_fa=comp_fa, competition_en=comp_en
                    )
                    if item:
                        src_tag = "worldcup26.ir" if base == WC26_BASE else "ESPN"
                        item["source"] = f"{src_tag} Live"
                        item["events_source"] = src_tag
                    if item:
                        out.append(item)
                if len(out) >= 12:
                    break
    except Exception as _em_exc:
        from src.xgpedia.core.error_metrics import record_error as _rec_err
        _rec_err("provider.live_ticker", _em_exc)
    return out


def fetch_live_ticker_bundle(*, include_live: bool = True, force_refresh: bool = False) -> dict[str, list[dict[str, Any]]]:
    live = fetch_live_ticker_items(force_refresh=force_refresh) if include_live else []
    presets = load_live_ticker_presets()
    return {"live": live, "presets": presets}


def hydrate_live_ticker_item(item: dict[str, Any], *, fetch_network: bool = False) -> dict[str, Any]:
    out = dict(item or {})
    if out.get("is_preset") or str(out.get("id") or "").startswith("preset_"):
        out["is_preset"] = True
    return out
