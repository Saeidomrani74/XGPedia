"""هشدار اختصاصی تیم (`watchout`) — تکمیل فاز ۳ (`v0.89.0`).

این ماژول صرفاً از داده‌های واقعی `MatchFacts` (بدون ساخت هیچ عدد جعلی و با رعایت کامل `null ≠ 0`)
هشدارهای تاکتیکی کوتاه و دقیق فارسی برای بخش «⚠️ باید حواسشون بهش باشه» در کپشن پیش‌ازبازی تولید می‌کند.
مطابق قانون قفل‌شدهٔ دیزاین، `watchout` هرگز روی کارت گرافیکی نمایش داده نمی‌شود و فقط در کپشن می‌آید.
"""
from __future__ import annotations

from typing import Any


def _metric_float(val: Any) -> float | None:
    if val is None:
        return None
    if isinstance(val, dict):
        val = val.get("value")
    elif hasattr(val, "value") and not isinstance(val, (int, float, str)):
        val = getattr(val, "value", None)
    if val is None:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _side_dict(side: Any) -> dict[str, Any]:
    if isinstance(side, dict):
        return side
    if hasattr(side, "model_dump"):
        return side.model_dump(mode="json")
    if hasattr(side, "dict"):
        return side.dict()
    return {}


def build_team_watchout(
    side: Any,
    opponent: Any,
    *,
    competition: str = "",
    availability: list[dict[str, Any]] | None = None,
    recent_news: list[Any] | None = None,
) -> str | None:
    """ساخت هشدار تاکتیکی اختصاصی برای یک تیم بر پایهٔ داده‌های واقعی حریف و ضعف‌های ثبت‌شده."""
    s = _side_dict(side)
    opp = _side_dict(opponent)
    if not s and not opp:
        return None

    opp_name = str(opp.get("name_fa") or opp.get("name_en") or "حریف").strip()
    own_en = str(s.get("name_en") or "").strip().lower()
    own_fa = str(s.get("name_fa") or "").strip().lower()

    alerts: list[str] = []

    opp_xgf = _metric_float(opp.get("xg_for_avg"))
    own_xga = _metric_float(s.get("xg_against_avg"))
    opp_sot = _metric_float(opp.get("sot_avg"))
    opp_cor = _metric_float(opp.get("corners_avg"))

    own_l5 = s.get("last5") if isinstance(s.get("last5"), dict) else {}
    own_ga = _metric_float(own_l5.get("goals_against"))
    own_pts = _metric_float(own_l5.get("points"))

    # ۱) تهدید هجومی حریف یا شکنندگی دفاعی تیم
    if opp_xgf is not None and opp_xgf >= 1.75:
        if own_xga is not None and own_xga >= 1.40:
            alerts.append(f"فشار هجومی بالای {opp_name} روی خط دفاعی آسیب‌پذیر")
        else:
            alerts.append(f"قدرت بالای خلق موقعیت {opp_name} در یک‌سوم هجومی")
    elif own_xga is not None and own_xga >= 1.45:
        alerts.append("نیاز به پوشش بهتر فضاهای پشت مدافعان در انتقال دفاعی")
    elif own_ga is not None and own_ga >= 9:
        alerts.append("آمار بالای گل خورده در بازی‌های اخیر و حساسیت خط دفاعی")

    # ۲) تهدید ضربات ایستگاهی / کرنر حریف
    if opp_cor is not None and opp_cor >= 6.0:
        alerts.append(f"خطر ضربات کرنر و ایستگاهی پرتعداد {opp_name}")

    # ۳) فشار شوت‌زنی حریف
    if opp_sot is not None and opp_sot >= 5.2 and len(alerts) < 2:
        alerts.append(f"حجم بالای شوت در چارچوب {opp_name}")

    # ۴) مهره کلیدی حریف (Key Player)
    opp_kp = opp.get("kp") if isinstance(opp.get("kp"), dict) else {}
    kp_name = str(opp_kp.get("name") or "").strip()
    if kp_name and len(alerts) < 2:
        alerts.append(f"مهار تحرکات و خلق موقعیت {kp_name}")

    # ۵) غیبت/مصدومیت یا فشار امتیازگیری
    if availability and len(alerts) < 2:
        for av in availability:
            if not isinstance(av, dict):
                continue
            av_team = str(av.get("team") or av.get("team_name") or "").strip().lower()
            if av_team and any(own and own in av_team for own in (own_en, own_fa)):  # نام خالی با همه‌چیز تطبیق می‌خورد
                pname = str(av.get("player") or av.get("name") or "").strip()
                if pname:
                    alerts.append(f"تأثیر غیبت احتمالی {pname} بر توازن ترکیب")
                    break

    if not alerts and own_pts is not None and own_pts <= 4:
        alerts.append("فشار روانی و نیاز فوری به امتیازگیری برای خروج از افت اخیر")

    if not alerts and recent_news:
        blob = " ".join(str(n.get("title") or n) if isinstance(n, dict) else str(n) for n in recent_news).lower()
        if any(k in blob for k in ("derby", "final", "champions league", "knockout")) and competition:
            alerts.append(f"مدیریت ریتم و تمرکز در فضای پرفشار {competition}")

    if not alerts:
        return None
    return "؛ ".join(alerts[:2])


def enrich_match_watchouts(facts: dict[str, Any]) -> dict[str, Any]:
    """تکمیل غیرمخرب `home.watchout` و `away.watchout` در دیکشنری فکت‌ها در صورت خالی‌بودن."""
    if not isinstance(facts, dict):
        return facts
    out = dict(facts)
    home = dict(out.get("home") or {})
    away = dict(out.get("away") or {})
    comp_obj = out.get("competition")
    comp = str(comp_obj.get("name_fa") or comp_obj.get("name") or "") if isinstance(comp_obj, dict) else str(comp_obj or "")
    avail = out.get("availability") if isinstance(out.get("availability"), list) else None
    news = out.get("recent_news") if isinstance(out.get("recent_news"), list) else None

    if not str(home.get("watchout") or "").strip():
        w_h = build_team_watchout(home, away, competition=comp, availability=avail, recent_news=news)
        if w_h:
            home["watchout"] = w_h
    if not str(away.get("watchout") or "").strip():
        w_a = build_team_watchout(away, home, competition=comp, availability=avail, recent_news=news)
        if w_a:
            away["watchout"] = w_a

    out["home"] = home
    out["away"] = away
    return out
