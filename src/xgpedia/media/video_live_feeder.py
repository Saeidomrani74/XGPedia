"""فید دیتای زندهٔ روز برای ۱۲ قالب استودیو ویدیو XGPedia v2 (فاز ۶ — پیشنهاد ۳۵).

تمام قالب‌های استودیو ویدیو را به بازی‌ها، اخبار، نقل‌وانتقالات، گلزنان و آمار واقعی همان روز متصل می‌کند.
قانون اکید `null ≠ 0`: در نبود دادهٔ زنده، هیچ عددی جعل نمی‌شود و `None` برمی‌گردد تا استودیو
به‌صورت شفاف با `is_sample=True` روی حالت نمونه بیفتد.
"""
from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)


def _mget(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _pick_top_match(matches: list[Any]) -> Any | None:
    if not matches:
        return None
    try:
        from src.xgpedia.core.match_tier import classify_match_tier

        ranked = sorted(
            matches,
            key=lambda m: (classify_match_tier(m)[0], str(_mget(m, "kickoff_utc") or "")),
        )
        return ranked[0]
    except Exception:
        return matches[0]


def build_live_payload_from_today_match(template_id: str, matches: list[Any]) -> dict[str, Any] | None:
    """ساخت payload زنده از مهم‌ترین بازی امروز برای قالب‌های مسابقه‌محور."""
    top = _pick_top_match(matches)
    if top is None:
        return None
    h_en = str(_mget(top, "home_en") or _mget(top, "home_team") or "").strip()
    a_en = str(_mget(top, "away_en") or _mget(top, "away_team") or "").strip()
    h_fa = str(_mget(top, "home_fa") or h_en).strip()
    a_fa = str(_mget(top, "away_fa") or a_en).strip()
    comp = str(_mget(top, "competition_fa") or _mget(top, "competition") or "فوتبال اروپا").strip()
    kickoff_fa = str(_mget(top, "kickoff_tehran") or _mget(top, "kickoff_fa") or "امروز").strip()
    if not (h_fa and a_fa):
        return None

    if template_id == "derby_beat_hype":
        return {
            "is_sample": False,
            "home_fa": h_fa,
            "away_fa": a_fa,
            "home_en": h_en,
            "away_en": a_en,
            "competition": comp,
            "kickoff_fa": kickoff_fa,
            "home_stat": "",
            "away_stat": "",
        }
    if template_id == "this_or_that_flash":
        return {
            "is_sample": False,
            "a_fa": h_fa,
            "b_fa": a_fa,
            "a_en": h_en,
            "b_en": a_en,
            "a_club_en": h_en,
            "b_club_en": a_en,
        }
    if template_id == "ai_hybrid_epic_reel":
        return {
            "is_sample": False,
            "home_en": h_en,
            "away_en": a_en,
            "title_fa": f"نبرد بزرگ امروز: {h_fa} × {a_fa}",
            "hook_fa": f"{comp} • {kickoff_fa}",
            "climax_fa": f"{h_fa} برابر {a_fa}",
            "ai_prompt": f"cinematic night football stadium floodlights {h_en} vs {a_en} dramatic atmosphere",
            "prefer_stock": True,
        }
    return None


def build_live_payload_from_news(items: list[dict[str, Any]]) -> dict[str, Any] | None:
    """ساخت payload زنده برای `daily_news_beat_reel` از اخبار رسمی روز."""
    live = [it for it in (items or []) if isinstance(it, dict) and not it.get("is_preset") and not it.get("is_sample")]
    if not live:
        return None
    headlines = []
    for it in live[:5]:
        ttl = str(it.get("headline") or it.get("title") or "").strip()
        if not ttl:
            continue
        headlines.append({
            "title_fa": ttl[:72],
            "kicker": str(it.get("source") or it.get("league") or "خبر روز").strip()[:28],
            "club_en": str(it.get("club_en") or it.get("team_en") or "").strip(),
        })
    if not headlines:
        return None
    return {"is_sample": False, "headlines": headlines}


def build_live_payload_from_transfers(items: list[dict[str, Any]]) -> dict[str, Any] | None:
    """ساخت payload زنده برای `transfer_radar_flash` از شایعات/انتقالات روز."""
    live = [it for it in (items or []) if isinstance(it, dict) and not it.get("is_preset") and not it.get("is_sample")]
    if not live:
        return None
    for it in live:
        frm = it.get("from") or {}
        dst = it.get("to") or {}
        player = it.get("player")
        p_name = player.get("name") if isinstance(player, dict) else player
        p_fa = str(it.get("player_fa") or p_name or "").strip()
        p_en = str(it.get("player_en") or (player.get("nameEn") if isinstance(player, dict) else "") or p_fa).strip()
        f_fa = str(frm.get("name") or it.get("from_fa") or "").strip()
        t_fa = str(dst.get("name") or it.get("to_fa") or "").strip()
        if p_fa and f_fa and t_fa and f_fa != t_fa:
            return {
                "is_sample": False,
                "player_fa": p_fa,
                "player_en": p_en,
                "from_fa": f_fa,
                "from_en": str(frm.get("name_en") or f_fa),
                "to_fa": t_fa,
                "to_en": str(dst.get("name_en") or t_fa),
                "tier_badge": str(it.get("tier_badge") or it.get("tier") or "LIVE RADAR"),
            }
    return None


def build_live_payload_from_scorers(template_id: str, players: list[dict[str, Any]], *, title_fa: str = "۵ گلزن برتر اروپا") -> dict[str, Any] | None:
    """ساخت payload زنده برای `top5_countdown_beat`, `player_spotlight_epic`, `player_vs_player_beat`."""
    valid = [p for p in (players or []) if isinstance(p, dict) and (p.get("name") or p.get("name_fa") or p.get("player"))]
    if not valid:
        return None
    if template_id == "top5_countdown_beat":
        top5 = valid[:5]
        # چینش شمارش معکوس ۵ ← ۱ (نفر اول واقعی rank=1)
        items = []
        for idx, pl in enumerate(top5, 1):
            nm_fa = str(pl.get("name_fa") or pl.get("name") or pl.get("player") or "")
            nm_en = str(pl.get("name_en") or pl.get("player_en") or nm_fa)
            club_en = str(pl.get("club_en") or pl.get("team_en") or pl.get("club") or "")
            goals = pl.get("goals")
            sub = f"{goals} گل" if goals is not None else str(pl.get("club") or "برترین‌های فصل")
            items.append({
                "rank": idx,
                "name_fa": nm_fa,
                "name_en": nm_en,
                "club_en": club_en,
                "badge": f"#{idx}",
                "subtitle_fa": sub,
            })
        items.reverse()
        return {"is_sample": False, "title_fa": title_fa, "items": items}
    if template_id == "player_spotlight_epic":
        p0 = valid[0]
        goals = p0.get("goals")
        assists = p0.get("assists")
        return {
            "is_sample": False,
            "player_fa": str(p0.get("name_fa") or p0.get("name") or ""),
            "player_en": str(p0.get("name_en") or p0.get("name") or ""),
            "club_fa": str(p0.get("club_fa") or p0.get("club") or ""),
            "club_en": str(p0.get("club_en") or p0.get("team_en") or ""),
            "stat1": f"{goals} گل" if goals is not None else "",
            "stat2": f"{assists} پاس گل" if assists is not None else "",
        }
    if template_id == "player_vs_player_beat" and len(valid) >= 2:
        p1, p2 = valid[0], valid[1]
        g1, g2 = p1.get("goals"), p2.get("goals")
        return {
            "is_sample": False,
            "p1_fa": str(p1.get("name_fa") or p1.get("name") or ""),
            "p1_en": str(p1.get("name_en") or p1.get("name") or ""),
            "c1_en": str(p1.get("club_en") or p1.get("team_en") or ""),
            "p1_stat1": f"{g1} گل" if g1 is not None else "",
            "p2_fa": str(p2.get("name_fa") or p2.get("name") or ""),
            "p2_en": str(p2.get("name_en") or p2.get("name") or ""),
            "c2_en": str(p2.get("club_en") or p2.get("team_en") or ""),
            "p2_stat1": f"{g2} گل" if g2 is not None else "",
        }
    return None


def build_live_payload_from_finished_match(matches: list[Any], *, opta_lookup: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """ساخت payload زنده برای `xg_match_story_beat` از تازه‌ترین بازی پایان‌یافته."""
    m = _pick_top_match(matches)
    if m is None:
        return None
    h_en = str(_mget(m, "home_en") or _mget(m, "home_team") or "").strip()
    a_en = str(_mget(m, "away_en") or _mget(m, "away_team") or "").strip()
    h_fa = str(_mget(m, "home_fa") or h_en).strip()
    a_fa = str(_mget(m, "away_fa") or a_en).strip()
    hs = _mget(m, "home_goals")
    if hs is None:
        hs = _mget(m, "home_score")
    as_ = _mget(m, "away_goals")
    if as_ is None:
        as_ = _mget(m, "away_score")
    if not (h_fa and a_fa) or hs is None or as_ is None:
        return None
    xg_line = ""
    if isinstance(opta_lookup, dict):
        hxg = opta_lookup.get("home_xg")
        axg = opta_lookup.get("away_xg")
        if hxg is not None and axg is not None:
            xg_line = f"xG: {float(hxg):.2f} - {float(axg):.2f}"
    return {
        "is_sample": False,
        "home_fa": h_fa,
        "away_fa": a_fa,
        "home_en": h_en,
        "away_en": a_en,
        "score_fa": f"{int(hs)} - {int(as_)}",
        "xg_line": xg_line,
        "shots_line": "",
    }


def _persian_news_items(items: list[dict[str, Any]], *, limit: int = 5) -> list[dict[str, Any]]:
    """تیترهای زنده انگلیسی‌اند؛ فقط آن‌هایی که واقعاً فارسی شده‌اند روی ویدیو می‌روند."""
    from src.xgpedia.providers import breaking_news_free as news

    out: list[dict[str, Any]] = []
    for item in items[:limit]:
        translated = news.translate_news_item_to_persian(item)
        headline = str(translated.get("headline") or "").replace("*", "").strip()
        if translated.get("lang") == "fa" and headline and not news._looks_mostly_english(headline):
            out.append({**translated, "headline": headline})
    return out


def fetch_live_payload_for_template(template_id: str) -> dict[str, Any] | None:
    """دریافت خودکار دیتای زندهٔ روز برای هر یک از ۱۲ قالب استودیو ویدیو (با مدیریت خطای امن)."""
    try:
        if template_id in ("derby_beat_hype", "this_or_that_flash", "ai_hybrid_epic_reel"):
            from src.xgpedia import today_workflow as tw

            matches = tw.list_today_matches() or []
            return build_live_payload_from_today_match(template_id, matches)

        if template_id == "daily_news_beat_reel":
            from src.xgpedia.providers.breaking_news_free import fetch_live_breaking_news

            return build_live_payload_from_news(_persian_news_items(fetch_live_breaking_news() or []))

        if template_id == "transfer_radar_flash":
            from src.xgpedia.providers.transfer_radar_free import list_transfer_items

            return build_live_payload_from_transfers(list_transfer_items(include_live=True).get("live") or [])

        if template_id in ("top5_countdown_beat", "player_spotlight_epic", "player_vs_player_beat"):
            from src.xgpedia.providers.top_scorers_free import fetch_live_top_scorers_items

            pkgs = fetch_live_top_scorers_items() or []
            for pkg in pkgs:
                if isinstance(pkg, dict) and pkg.get("players"):
                    res = build_live_payload_from_scorers(
                        template_id,
                        pkg["players"],
                        title_fa=str(pkg.get("title") or "۵ گلزن برتر"),
                    )
                    if res:
                        return res
            return None

        if template_id == "xg_match_story_beat":
            from src.xgpedia import today_workflow as tw
            from src.xgpedia.providers.opta_hub import lookup_db_match_opta

            rec = tw.list_recent_finished_fixtures(hours=48.0) or []
            top = _pick_top_match(rec)
            opta = None
            if top is not None:
                opta = lookup_db_match_opta(
                    str(_mget(top, "home_en") or _mget(top, "home_team") or ""),
                    str(_mget(top, "away_en") or _mget(top, "away_team") or ""),
                )
            return build_live_payload_from_finished_match(rec, opta_lookup=opta)

        if template_id == "kinetic_quote_debate":
            from src.xgpedia.providers.quote_free import fetch_live_quote_items

            items = [q for q in (fetch_live_quote_items() or []) if isinstance(q, dict) and not q.get("is_preset")]
            if items:
                q0 = items[0]
                return {
                    "is_sample": False,
                    "title_fa": str(q0.get("title") or "نقل‌قول روز"),
                    "speaker_fa": str(q0.get("speaker") or ""),
                    "speaker_en": str(q0.get("speaker_en") or ""),
                    "part1_fa": str(q0.get("quote") or "")[:90],
                    "part2_fa": str(q0.get("context") or "")[:90],
                }
            return None

        if template_id == "on_this_day_cinema":
            from src.xgpedia.providers.on_this_day_free import list_on_this_day_events

            evs = [e for e in (list_on_this_day_events(include_live=True) or []) if isinstance(e, dict) and not e.get("is_preset")]
            if evs:
                e0 = evs[0]
                return {
                    "is_sample": False,
                    "year": e0.get("year"),
                    "event_fa": str(e0.get("title") or ""),
                    "detail_fa": str(e0.get("subtitle") or e0.get("summary") or "")[:110],
                }
            return None

        if template_id == "lineup_squad_reveal":
            from src.xgpedia.providers.lineup_injuries_free import fetch_live_lineup_injuries_items

            litems = [x for x in (fetch_live_lineup_injuries_items() or []) if isinstance(x, dict) and not x.get("is_preset")]
            if litems:
                h = (litems[0].get("home") or {})
                pls = h.get("xi") or h.get("players") or []
                if pls:
                    return {
                        "is_sample": False,
                        "team_fa": str(h.get("name") or ""),
                        "team_en": str(h.get("name_en") or ""),
                        "players": pls[:11],
                    }
            return None
    except Exception as exc:
        log.debug("live video feeder fallback to sample for %s: %s", template_id, exc)
    return None
