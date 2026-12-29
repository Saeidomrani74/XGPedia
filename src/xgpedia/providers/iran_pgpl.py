"""فاز ۴ (`v0.91.0`) — پرووایدر اختصاصی فوتبال ایران (لیگ برتر خلیج فارس — PGPL) + مدل بومی Proxy xG.

اصول معماری و شفافیت داده:
  - صرفاً Association Football / Soccer (بدون وابستگی به `requests`).
  - `null ≠ 0`: در نبود آمار شوت واقعی، مدل Proxy xG مقدار `None` برمی‌گرداند و هرگز عدد صفر یا تخمینی نمی‌سازد.
  - تفکیک شفاف از Opta xG: تمام خروجی‌های مدل بومی با برچسب `Proxy xG (برآورد بومی — غیراپتا)` و
    `is_opta_xg=False` ثبت می‌شوند.
  - الصاق خودکار `_provenance` برای کنترل تازگی داده و سازگاری با تمام ۲۶ ماژول `card_kit` (زیربرند `iran`).
"""
from __future__ import annotations

from functools import lru_cache
import json
import time
from typing import Any
import urllib.request

from src.xgpedia.config import ROOT, current_season_label
from src.xgpedia.core import api_health
from src.xgpedia.core.provenance import attach_provenance
from src.xgpedia.core.redact import safe_error_text
from src.xgpedia.providers.stat_values import int_or_none
from src.xgpedia.providers.irib_conductor import (
    ConductorProgram,
    match_fixture_broadcast,
    normalize_fa,
)

IRAN_TEAMS_PATH = ROOT / "config" / "iran_teams.json"
ESPN_PGPL_STANDINGS_URL = "https://site.api.espn.com/apis/v2/sports/soccer/irn.1/standings"
PROXY_XG_LABEL_FA = "Proxy xG (برآورد بومی — غیراپتا)"

_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


@lru_cache(maxsize=1)
def load_iran_teams() -> list[dict[str, Any]]:
    """بارگذاری فهرست کامل تیم‌های لیگ برتر خلیج فارس از `config/iran_teams.json`."""
    if not IRAN_TEAMS_PATH.exists():
        return []
    raw = json.loads(IRAN_TEAMS_PATH.read_text(encoding="utf-8"))
    return list(raw.get("teams") or [])


@lru_cache(maxsize=1)
def _iran_team_index() -> dict[str, dict[str, Any]]:
    idx: dict[str, dict[str, Any]] = {}
    for t in load_iran_teams():
        keys = [
            str(t.get("id") or "").strip().lower(),
            str(t.get("name_en") or "").strip().lower(),
            normalize_fa(str(t.get("name_fa") or "")),
            normalize_fa(str(t.get("nickname_fa") or "")),
        ]
        for al in t.get("aliases") or []:
            keys.append(str(al).strip().lower())
            keys.append(normalize_fa(str(al)))
        for k in keys:
            if k and k not in idx:
                idx[k] = t
    return idx


def resolve_iran_team(name_or_id: str) -> dict[str, Any] | None:
    """یافتن رکورد رسمی یک باشگاه لیگ برتر ایران از روی نام فارسی، انگلیسی، شناسه یا لقب."""
    q = str(name_or_id or "").strip()
    if not q:
        return None
    idx = _iran_team_index()
    return idx.get(q.lower()) or idx.get(normalize_fa(q))


def estimate_pgpl_proxy_xg(
    *,
    shots_on_target: float | int | None = None,
    total_shots: float | int | None = None,
    big_chances: float | int | None = None,
    penalties: float | int | None = None,
    possession_pct: float | int | None = None,
) -> dict[str, Any] | None:
    """مدل برآورد بومی Proxy xG برای مسابقات لیگ برتر ایران (با تفکیک شفاف از Opta xG).

    وزن‌های شفاف مبتنی بر نرخ تبدیل تاریخی شوت در فوتبال باشگاهی:
      - پنالتی: 0.76
      - موقعیت بزرگ (در صورت ثبت): 0.30
      - شوت در چارچوب (غیراز پنالتی): 0.12
      - شوت خارج از چارچوب: 0.03
      - تعدیل خفیف مالکیت (حداکثر ±8٪ در صورت وجود دادهٔ مالکیت)

    در نبود هیچ آمار شوتی (`shots_on_target` و `total_shots` و `big_chances` هر سه `None`)،
    مقدار `None` برمی‌گرداند (`null ≠ 0`).
    """
    if shots_on_target is None and total_shots is None and big_chances is None and penalties is None:
        return None

    sot = max(0.0, float(shots_on_target)) if shots_on_target is not None else 0.0
    tot = max(sot, float(total_shots)) if total_shots is not None else sot
    off_target = max(0.0, tot - sot)
    bc = max(0.0, float(big_chances)) if big_chances is not None else 0.0
    pens = max(0.0, float(penalties)) if penalties is not None else 0.0

    # جلوگیری از شمارش مضاعف پنالتی در شوت در چارچوب
    open_sot = max(0.0, sot - pens)
    raw_xg = (pens * 0.76) + (bc * 0.30) + (open_sot * 0.12) + (off_target * 0.03)

    if possession_pct is not None:
        poss = max(20.0, min(80.0, float(possession_pct)))
        # تعدیل ملایم ±8% متناسب با تسلط بر توپ
        raw_xg *= 1.0 + ((poss - 50.0) / 30.0) * 0.08

    return {
        "proxy_xg": round(max(0.0, raw_xg), 2),
        "xg_source": "proxy_xg_pgpl",
        "is_opta_xg": False,
        "label_fa": PROXY_XG_LABEL_FA,
    }


def _http_get_json(url: str, *, timeout: float = 10.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": _BROWSER_UA, "Accept": "application/json"})
    hk = "iran_pgpl:espn"
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if int(resp.status) != 200:
                api_health.record_failure(hk, f"HTTP {resp.status}", status_code=int(resp.status))
                return None
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            api_health.record_success(hk, (time.perf_counter() - t0) * 1000.0)
            return data
    except Exception as exc:
        api_health.record_failure(hk, safe_error_text(exc))
        return None


def parse_pgpl_espn_standings(payload: dict[str, Any] | None) -> list[dict[str, Any]]:
    """پارس جدول رده‌بندی لیگ برتر ایران از ساختار استاندارد ESPN (`irn.1/standings`)."""
    if not isinstance(payload, dict):
        return []
    rows: list[dict[str, Any]] = []
    children = payload.get("children") or [payload]
    for child in children:
        entries = ((child.get("standings") or {}).get("entries")) if isinstance(child, dict) else None
        if not isinstance(entries, list):
            continue
        for pos_idx, ent in enumerate(entries, start=1):
            if not isinstance(ent, dict):
                continue
            t_obj = ent.get("team") or {}
            name_en = str(t_obj.get("displayName") or t_obj.get("name") or "").strip()
            mapped = resolve_iran_team(name_en)
            stats_map = {
                str(s.get("name") or ""): s.get("value")
                for s in (ent.get("stats") or [])
                if isinstance(s, dict) and s.get("name")
            }
            rank = int_or_none(stats_map.get("rank")) or pos_idx
            rows.append({
                "rank": rank,
                "team_id": (mapped or {}).get("id") or str(t_obj.get("abbreviation") or "").upper(),
                "name_en": (mapped or {}).get("name_en") or name_en,
                "name_fa": (mapped or {}).get("name_fa") or name_en,
                "played": int_or_none(stats_map.get("gamesPlayed")),
                "won": int_or_none(stats_map.get("wins")),
                "drawn": int_or_none(stats_map.get("ties")),
                "lost": int_or_none(stats_map.get("losses")),
                "gf": int_or_none(stats_map.get("pointsFor")),
                "ga": int_or_none(stats_map.get("pointsAgainst")),
                "gd": int_or_none(stats_map.get("pointDifferential")),
                "points": int_or_none(stats_map.get("points")),
            })
    rows.sort(key=lambda r: (r["rank"], -(r["points"] or 0), -(r["gd"] or 0)))
    return rows


def fetch_pgpl_standings(*, timeout: float = 10.0) -> dict[str, Any] | None:
    """دریافت جدول زندهٔ لیگ برتر خلیج فارس همراه با Provenance استاندارد."""
    raw = _http_get_json(ESPN_PGPL_STANDINGS_URL, timeout=timeout)
    rows = parse_pgpl_espn_standings(raw)
    if not rows:
        return None
    return attach_provenance(
        {
            "competition": "لیگ برتر خلیج فارس",
            "competition_en": "Persian Gulf Pro League",
            "season": current_season_label(),
            "subbrand": "iran",
            "rows": rows,
        },
        provider="espn_irn1",
        competition="لیگ برتر خلیج فارس",
        max_age_hours=6.0,
    )


def match_pgpl_broadcast(
    programs: list[ConductorProgram],
    home_name: str,
    away_name: str,
    *,
    kickoff_tehran: str = "",
) -> str:
    """تطبیق بازی لیگ برتر ایران با جدول پخش زندهٔ صداوسیما (`irib_conductor.py`)."""
    h = resolve_iran_team(home_name) or {}
    a = resolve_iran_team(away_name) or {}
    hit = match_fixture_broadcast(
        programs,
        str(h.get("name_en") or home_name),
        str(a.get("name_en") or away_name),
        home_fa=str(h.get("name_fa") or home_name),
        away_fa=str(a.get("name_fa") or away_name),
        kickoff_tehran=kickoff_tehran,
    )
    return hit.channel_label if hit else ""


def build_pgpl_poster_payload(
    home_name: str,
    away_name: str,
    *,
    mode: str = "derby",
    round_text: str = "هفته ۱۵ • لیگ برتر خلیج فارس",
    kickoff: str = "جمعه ۱۷:۳۰",
    broadcast: str = "شبکه سه",
    home_stats: dict[str, Any] | None = None,
    away_stats: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """ساخت پیلود استاندارد PGPL آمادهٔ رندر روی `special_poster_card.py` با زیربرند `iran` و برچسب Proxy xG."""
    h = resolve_iran_team(home_name) or {"name_en": home_name, "name_fa": home_name, "color": "#D71920"}
    a = resolve_iran_team(away_name) or {"name_en": away_name, "name_fa": away_name, "color": "#0052A5"}
    h_pxg = estimate_pgpl_proxy_xg(**(home_stats or {}))
    a_pxg = estimate_pgpl_proxy_xg(**(away_stats or {}))

    metrics: list[dict[str, str]] = [
        {"label": "ورزشگاه میزبان", "value": str(h.get("stadium_fa") or "—")},
        {"label": "پخش زنده", "value": broadcast or "نامشخص"},
    ]
    if h_pxg and a_pxg:
        metrics.append({
            "label": PROXY_XG_LABEL_FA,
            "value": f"{h_pxg['proxy_xg']:.2f} — {a_pxg['proxy_xg']:.2f}",
        })

    payload = {
        "mode": mode,
        "subbrand": "iran",
        "brand_mono": False,
        "competition": "لیگ برتر خلیج فارس",
        "round": round_text,
        "kickoff": kickoff,
        "stadium": str(h.get("stadium_fa") or ""),
        "broadcast": broadcast,
        "title_fa": f"{h['name_fa']} × {a['name_fa']}",
        "subtitle_en": "PERSIAN GULF PRO LEAGUE",
        "tagline": f"نبرد {h['name_fa']} و {a['name_fa']} در فصل {current_season_label()} لیگ برتر ایران",
        "home": {"name": h["name_en"], "name_fa": h["name_fa"], "color": h.get("color", "#D71920")},
        "away": {"name": a["name_en"], "name_fa": a["name_fa"], "color": a.get("color", "#0052A5")},
        "proxy_xg_home": h_pxg,
        "proxy_xg_away": a_pxg,
        "metrics": metrics,
        "source": "PGPL / IRIB / XGPedia Proxy xG",
        "micro_tag": f"PGPL IRAN • {current_season_label()}",
        "is_preset": False,
    }
    return attach_provenance(
        payload,
        provider="iran_pgpl",
        competition="لیگ برتر خلیج فارس",
        season=current_season_label(),
        max_age_hours=12.0,
    )
