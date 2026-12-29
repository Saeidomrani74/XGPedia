"""استودیوی جامع ویدیو XGPedia (`video_studio.py` — v0.99.1).

۵ بخش مجزا و ۱۲ قالب آمادهٔ تولید ویدیو برای اینستاگرام ریلز (`9:16`)، فید (`4:5`) و یوتیوب (`16:9` / Shorts):
  بخش ۱ — رویارویی‌ها و دوئل‌های حماسی (`matchups`):
    1. `derby_beat_hype`       — تریلر حماسی رویارویی تیم‌ها (لوگوها + ستاره‌ها روی هر ضرب ← کلاژ اسلوموشن VS)
    2. `player_vs_player_beat` — دوئل طبل‌کوب دو بازیکن (عکس آفلاین دو بازیکن + آمار ← دوئل لایه‌لایه اسلوموشن)
    3. `this_or_that_flash`    — مقایسه سریع «این یا اون؟» (کات سریع و پرانرژی برای حداکثر کامنت)

  بخش ۲ — دیتابیس بازیکنان و شمارش معکوس (`players`):
    4. `player_spotlight_epic` — پرتره حماسی ستاره (عکس آفلاین بازیکن + لوگو باشگاه + آمار روی هر ضرب)
    5. `top5_countdown_beat`   — شمارش معکوس ۵ برتر (۵ ← ۴ ← ۳ ← ۲ ← ۱ روی طبل جنگی ← نفر اول اسلوموشن)
    6. `lineup_squad_reveal`   — رونمایی ضرب‌آهنگ ترکیب و ستاره‌ها (معرفی پشت‌سرهم بازیکنان ← کلاژ تیمی اسلوموشن)

  بخش ۳ — خبر فوری و رویداد روز (`news_events`):
    7. `daily_news_beat_reel`  — فوریِ تصویری روز (اخبار و عکس‌های جدید روز + تیتر فارسی کوبنده)
    8. `transfer_radar_flash`  — رادار نقل‌وانتقالات ضرب‌آهنگ (مبدأ ← بازیکن ← مقصد با گارد `from_club != to_club`)
    9. `on_this_day_cinema`    — در چنین روزی سینمایی (رویداد تاریخی فوتبال با طبل ارکسترال و اسلوموشن)

  بخش ۴ — آمار، تاکتیک و موشن‌گرافیک کینتیک (`data_motion`):
    10. `xg_match_story_beat`  — روایت تاکتیکی بازی و xG (پیش‌بازی/پس‌ازبازی + آمار واقعی ← اسلوموشن نتیجه)
    11. `kinetic_quote_debate` — نقل‌قول و مناظره کینتیک (تایپوگرافی متحرک فارسی همگام با ضرب طبل)

  بخش ۵ — ویدیوی هوش مصنوعی و ریلز دوخروجی (`ai_hybrid`):
    12. `ai_hybrid_epic_reel`  — ریلز ترکیبی ویدیوی هوش مصنوعی / فوتیج HD + گرافیک فارسی XGPedia + طبل حماسی

تمامی ۱۲ قالب از همین لحظه بدون هیچ وابستگی اجباری قابل تست‌اند و به‌صورت خودکار از
۱۵۱ لوگوی آفلاین باشگاه (`brand/crests/`) و ۱٬۵۴۶ عکس آفلاین بازیکن (`brand/player_photos/`) استفاده می‌کنند.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.xgpedia.config import ROOT, team_crest_path
from src.xgpedia.media.ai_video_providers import AIVideoProviderRouter
from src.xgpedia.media.beat_sync_engine import (
    BeatSlide,
    ClimaxLayer,
    VideoRenderResult,
    VideoStoryboard,
    render_storyboard_async,
)
from src.xgpedia.media.epic_drums_synth import MUSIC_STYLES
from src.xgpedia.providers.player_photos_offline import resolve_player_photo_path


VIDEO_STUDIO_OUT_DIR = ROOT / "output" / "video_studio"


@dataclass(frozen=True)
class VideoSectionInfo:
    id: str
    title_fa: str
    icon: str
    desc_fa: str


@dataclass(frozen=True)
class VideoTemplateInfo:
    id: str
    section_id: str
    title_fa: str
    short_fa: str
    default_music: str
    default_aspect: str
    uses_player_db: bool
    uses_crests: bool
    uses_ai_video: bool
    desc_fa: str


VIDEO_SECTIONS: tuple[VideoSectionInfo, ...] = (
    VideoSectionInfo(
        id="matchups",
        title_fa="رویارویی‌ها و دوئل‌های حماسی",
        icon="⚔️",
        desc_fa="تریلر دربی‌ها، دوئل دو بازیکن و مقایسه سریع این یا اون با ضرب طبل و اسلوموشن VS",
    ),
    VideoSectionInfo(
        id="players",
        title_fa="دیتابیس بازیکنان و شمارش معکوس",
        icon="🌟",
        desc_fa="استفاده مستقیم از ۱٬۵۴۶ عکس آفلاین بازیکنان و ۱۵۱ لوگوی باشگاه (پرتره، ۵ برتر، ترکیب)",
    ),
    VideoSectionInfo(
        id="news_events",
        title_fa="خبر فوری، نقل‌وانتقالات و رویداد روز",
        icon="⚡",
        desc_fa="اخبار و عکس‌های جدید روز، رادار نقل‌وانتقالات ضرب‌آهنگ و در چنین روزی سینمایی",
    ),
    VideoSectionInfo(
        id="data_motion",
        title_fa="آمار، تاکتیک و موشن‌گرافیک کینتیک",
        icon="📊",
        desc_fa="روایت xG بازی‌ها و تایپوگرافی متحرک نقل‌قول/مناظره همگام با ضرب طبل",
    ),
    VideoSectionInfo(
        id="ai_hybrid",
        title_fa="ویدیوی هوش مصنوعی و ریلز دوخروجی",
        icon="🤖",
        desc_fa="ترکیب ویدیوهای AI رایگان (Wan2.1/LTX/Pexels) با گرافیک فارسی، طبل حماسی و نریشن",
    ),
)

VIDEO_TEMPLATES: tuple[VideoTemplateInfo, ...] = (
    VideoTemplateInfo(
        id="derby_beat_hype",
        section_id="matchups",
        title_fa="تریلر حماسی رویارویی تیم‌ها",
        short_fa="⚔️ تریلر رویارویی",
        default_music="epic_taiko",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="نمایش لوگوها و ستاره‌های دو تیم روی هر ضرب طبل + کلاژ روی‌هم‌افتاده VS با حرکت آهسته در ضرب آخر",
    ),
    VideoTemplateInfo(
        id="player_vs_player_beat",
        section_id="matchups",
        title_fa="دوئل طبل‌کوب دو بازیکن",
        short_fa="🥊 دوئل دو بازیکن",
        default_music="hype_phonk_drums",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="مقایسه ضرب‌آهنگ دو ستاره با عکس‌های آفلاین و آمار کلیدی + فرود اسلوموشن دوطرفه",
    ),
    VideoTemplateInfo(
        id="this_or_that_flash",
        section_id="matchups",
        title_fa="مقایسه سریع «این یا اون؟»",
        short_fa="🔥 این یا اون؟",
        default_music="hype_phonk_drums",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="کات‌های پرشتاب برای افزایش کامنت و تعامل در اینستاگرام ریلز و یوتیوب شورتس",
    ),
    VideoTemplateInfo(
        id="player_spotlight_epic",
        section_id="players",
        title_fa="پرتره حماسی ستاره",
        short_fa="🌟 پرتره ستاره",
        default_music="epic_taiko",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="معرفی انفجاری یک بازیکن با عکس دیتابیس، لوگوی باشگاه، ۴ ضرب آماری و کلاژ اسلوموشن",
    ),
    VideoTemplateInfo(
        id="top5_countdown_beat",
        section_id="players",
        title_fa="شمارش معکوس ۵ برتر",
        short_fa="🏆 ۵ برتر (شمارش معکوس)",
        default_music="stadium_war_drums",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="شمارش معکوس ۵ تا ۱ همگام با ضرب طبل‌های استادیوم + رونمایی اسلوموشن نفر اول در ضرب آخر",
    ),
    VideoTemplateInfo(
        id="lineup_squad_reveal",
        section_id="players",
        title_fa="رونمایی ضرب‌آهنگ ترکیب و ستاره‌ها",
        short_fa="📋 رونمایی ترکیب",
        default_music="stadium_war_drums",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="معرفی تک‌به‌تک ستاره‌های ترکیب روی هر ضرب + چیدمان لایه‌لایه اسلوموشن تیم در ضرب آخر",
    ),
    VideoTemplateInfo(
        id="daily_news_beat_reel",
        section_id="news_events",
        title_fa="فوریِ تصویری روز (اخبار جدید)",
        short_fa="📰 فوری تصویری روز",
        default_music="hype_phonk_drums",
        default_aspect="9:16",
        uses_player_db=False,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="تبدیل عکس‌ها و تیترهای جدید روز به ریلز پرانرژی با کات روی ضرب و جمع‌بندی اسلوموشن",
    ),
    VideoTemplateInfo(
        id="transfer_radar_flash",
        section_id="news_events",
        title_fa="رادار نقل‌وانتقالات ضرب‌آهنگ",
        short_fa="📡 رادار انتقالات",
        default_music="epic_taiko",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="باشگاه مبدأ ← بازیکن ← باشگاه مقصد روی ضرب‌های پیاپی (با گارد مبدأ ≠ مقصد) + حکم نهایی اسلوموشن",
    ),
    VideoTemplateInfo(
        id="on_this_day_cinema",
        section_id="news_events",
        title_fa="در چنین روزی (سینمایی)",
        short_fa="🕰 در چنین روزی",
        default_music="cinematic_climax",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="بازآفرینی لحظات ماندگار تاریخ فوتبال با طبل ارکسترال سینمایی و کلاژ نوستالژیک اسلوموشن",
    ),
    VideoTemplateInfo(
        id="xg_match_story_beat",
        section_id="data_motion",
        title_fa="روایت تاکتیکی بازی و xG",
        short_fa="🎯 روایت بازی و xG",
        default_music="epic_taiko",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="روایت ضرب‌آهنگ آمارهای کلیدی مسابقه (امید گل، شوت، مالکیت، ستاره میدان) + جمع‌بندی اسلوموشن",
    ),
    VideoTemplateInfo(
        id="kinetic_quote_debate",
        section_id="data_motion",
        title_fa="نقل‌قول و مناظره کینتیک",
        short_fa="💬 نقل‌قول کینتیک",
        default_music="cinematic_climax",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=False,
        desc_fa="تایپوگرافی متحرک جملات جنجالی و مناظره‌های داغ فوتبال همگام با ضرب طبل برای وایرال شدن",
    ),
    VideoTemplateInfo(
        id="ai_hybrid_epic_reel",
        section_id="ai_hybrid",
        title_fa="ریلز ترکیبی هوش مصنوعی (AI + گرافیک)",
        short_fa="🤖 ریلز هوش مصنوعی",
        default_music="cinematic_climax",
        default_aspect="9:16",
        uses_player_db=True,
        uses_crests=True,
        uses_ai_video=True,
        desc_fa="ترکیب ویدیوی AI رایگان (Wan2.1/LTX/Pexels) با لایهٔ گرافیکی فارسی XGPedia و موزیک طبل حماسی",
    ),
)

TEMPLATE_BY_ID: dict[str, VideoTemplateInfo] = {t.id: t for t in VIDEO_TEMPLATES}
SECTION_BY_ID: dict[str, VideoSectionInfo] = {s.id: s for s in VIDEO_SECTIONS}


class MissingVideoData(ValueError):
    """قالب بدون دادهٔ واقعی ساخته نمی‌شود."""


def _find_player_photo(*candidates: str) -> Path | None:
    for c in candidates:
        p = resolve_player_photo_path(c)
        if p is not None:
            return p
    return None


def _find_crest(name_en: str) -> Path | None:
    try:
        return team_crest_path(name_en)
    except Exception:
        return None


def _list_any_offline_player_photos(limit: int = 8) -> list[Path]:
    d = ROOT / "brand" / "player_photos"
    if not d.exists():
        return []
    out: list[Path] = []
    for ext in ("*.png", "*.webp", "*.jpg"):
        for p in sorted(d.glob(ext)):
            if p.stat().st_size > 1024:
                out.append(p)
                if len(out) >= limit:
                    return out
    return out


_POS_STAR_RANK: dict[str, int] = {"FWD": 0, "MID": 1, "DEF": 2, "GK": 3}


def _resolve_club_code(club_name: str) -> str:
    """تبدیل نام انگلیسی/فارسی یا کد باشگاه به کد ۳حرفی استاندارد `glossary_fa.json`."""
    raw = str(club_name or "").strip()
    if not raw:
        return ""
    up = raw.upper()
    if len(up) in (2, 3) and up.isalpha():
        return up
    try:
        from src.xgpedia.config import canonical_team_name, load_glossary

        canon = canonical_team_name(raw)
        low_raw = raw.lower()
        low_canon = (canon or "").lower()
        for tm in (load_glossary().get("teams") or []):
            if not isinstance(tm, dict):
                continue
            code = str(tm.get("id") or tm.get("code") or "").strip().upper()
            if not code:
                continue
            names = [
                str(tm.get("name_en") or "").strip().lower(),
                str(tm.get("name_fa") or "").strip().lower(),
                *[str(a).strip().lower() for a in (tm.get("aliases") or [])],
            ]
            if low_raw in names or (low_canon and low_canon in names):
                return code
    except Exception:
        pass
    return ""


def find_club_players_offline(club_name: str, *, limit: int = 2) -> list[dict[str, Any]]:
    """یافتن بازیکنان واقعیِ *همان باشگاه* از `config/player_photos.json` (هرگز بازیکن تیم دیگر برنمی‌گرداند)."""
    code = _resolve_club_code(club_name)
    if not code:
        return []
    pp_file = ROOT / "config" / "player_photos.json"
    if not pp_file.exists():
        return []
    try:
        import json as _json

        raw = _json.loads(pp_file.read_text(encoding="utf-8"))
        players = raw.get("players") if isinstance(raw, dict) else []
    except Exception:
        return []
    matched: list[tuple[int, int, int, dict[str, Any]]] = []
    for idx, pl in enumerate(players or []):
        if not isinstance(pl, dict):
            continue
        if str(pl.get("team") or "").strip().upper() != code:
            continue
        pid = str(pl.get("id") or "").strip()
        nm_en = str(pl.get("name_en") or "").strip()
        nm_fa = str(pl.get("name_fa") or nm_en).strip()
        if not nm_en:
            continue
        photo_p = _find_player_photo(pid, nm_en) if pid else _find_player_photo(nm_en)
        has_photo_rank = 0 if photo_p is not None else 1
        pos_rank = _POS_STAR_RANK.get(str(pl.get("position") or "").strip().upper(), 4)
        matched.append((
            has_photo_rank,
            pos_rank,
            idx,
            {
                "id": pid,
                "name_en": nm_en,
                "name_fa": nm_fa,
                "team": code,
                "position": str(pl.get("position") or ""),
                "photo_path": photo_p,
            },
        ))
    matched.sort(key=lambda x: (x[0], x[1], x[2]))
    return [item[3] for item in matched[: max(1, int(limit))]]


def _pick_photo_or_fallback(preferred: list[str], pool: list[Path], idx: int) -> Path | None:
    p = _find_player_photo(*preferred)
    if p is not None:
        return p
    # G8-07: وقتی نام بازیکن مشخص است اما عکسش موجود نیست، هرگز عکس بازیکن دیگری نشان نده
    if any(str(nm or "").strip() for nm in preferred):
        return None
    if pool:
        return pool[idx % len(pool)]
    return None


def build_storyboard_for_template(
    template_id: str,
    *,
    payload: dict[str, Any] | None = None,
    music_style: str | None = None,
    aspect: str | None = None,
    narration_text: str = "",
    fps: int = 24,
) -> VideoStoryboard:
    """ساخت سناریوی آماده با علامت‌گذاری شفاف `is_sample` هنگام نبود دیتای زنده (G8-05)."""
    sb = _build_storyboard_for_template_impl(
        template_id,
        payload=payload,
        music_style=music_style,
        aspect=aspect,
        narration_text=narration_text,
        fps=fps,
    )
    sb.is_sample = bool((payload or {}).get("is_sample")) or (not bool(payload))
    return sb


def _build_storyboard_for_template_impl(
    template_id: str,
    *,
    payload: dict[str, Any] | None = None,
    music_style: str | None = None,
    aspect: str | None = None,
    narration_text: str = "",
    fps: int = 24,
) -> VideoStoryboard:
    """ساخت سناریوی کامل (`VideoStoryboard`) برای هر یک از ۱۲ قالب استودیو (با دادهٔ زنده یا دیتابیس آفلاین)."""
    tpl = TEMPLATE_BY_ID.get(template_id)
    if tpl is None:
        raise ValueError(f"قالب ویدیوی ناشناخته: {template_id}")

    data = dict(payload or {})
    eff_music = music_style if music_style in MUSIC_STYLES else tpl.default_music
    eff_aspect = aspect if aspect in ("9:16", "4:5", "16:9") else tpl.default_aspect
    pool = _list_any_offline_player_photos(10)

    if template_id == "derby_beat_hype":
        is_demo = not bool(data)
        home_fa = str(data.get("home_fa") or "آرسنال")
        away_fa = str(data.get("away_fa") or "منچسترسیتی")
        home_en = str(data.get("home_en") or "Arsenal")
        away_en = str(data.get("away_en") or "Manchester City")
        c_home = _find_crest(home_en)
        c_away = _find_crest(away_en)
        comp = str(data.get("competition") or "لیگ برتر انگلیس")

        if is_demo:
            h_s1_en, h_s1_fa = "Bukayo Saka", "بوکایو ساکا"
            a_s1_en, a_s1_fa = "Erling Haaland", "ارلینگ هالند"
            h_s2_en, h_s2_fa = "Martin Odegaard", "مارتین اودگارد"
            a_s2_en, a_s2_fa = "Phil Foden", "فیل فودن"
            p_home = _find_player_photo(h_s1_en, "saka-ars")
            p_away = _find_player_photo(a_s1_en, "haaland-mci")
            p_home2 = _find_player_photo(h_s2_en, "Declan Rice")
            p_away2 = _find_player_photo(a_s2_en, "Rodri")
        else:
            # قفل اکید تطابق بازیکن با باشگاه: هرگز بازیکن باشگاه دیگری نمایش داده نمی‌شود
            h_roster = find_club_players_offline(home_en, limit=2)
            a_roster = find_club_players_offline(away_en, limit=2)
            h_s1_en = str(data.get("home_star") or (h_roster[0]["name_en"] if len(h_roster) >= 1 else "")).strip()
            h_s1_fa = str(data.get("home_star_fa") or (h_roster[0]["name_fa"] if len(h_roster) >= 1 else home_fa)).strip()
            a_s1_en = str(data.get("away_star") or (a_roster[0]["name_en"] if len(a_roster) >= 1 else "")).strip()
            a_s1_fa = str(data.get("away_star_fa") or (a_roster[0]["name_fa"] if len(a_roster) >= 1 else away_fa)).strip()
            h_s2_en = str(data.get("home_star2") or (h_roster[1]["name_en"] if len(h_roster) >= 2 else "")).strip()
            h_s2_fa = str(data.get("home_star2_fa") or (h_roster[1]["name_fa"] if len(h_roster) >= 2 else f"کلید تاکتیکی {home_fa}")).strip()
            a_s2_en = str(data.get("away_star2") or (a_roster[1]["name_en"] if len(a_roster) >= 2 else "")).strip()
            a_s2_fa = str(data.get("away_star2_fa") or (a_roster[1]["name_fa"] if len(a_roster) >= 2 else f"کلید تاکتیکی {away_fa}")).strip()
            p_home = (_find_player_photo(h_roster[0]["id"], h_s1_en) if (not data.get("home_star") and len(h_roster) >= 1) else _find_player_photo(h_s1_en)) if h_s1_en else None
            p_away = (_find_player_photo(a_roster[0]["id"], a_s1_en) if (not data.get("away_star") and len(a_roster) >= 1) else _find_player_photo(a_s1_en)) if a_s1_en else None
            p_home2 = (_find_player_photo(h_roster[1]["id"], h_s2_en) if (not data.get("home_star2") and len(h_roster) >= 2) else _find_player_photo(h_s2_en)) if h_s2_en else None
            p_away2 = (_find_player_photo(a_roster[1]["id"], a_s2_en) if (not data.get("away_star2") and len(a_roster) >= 2) else _find_player_photo(a_s2_en)) if a_s2_en else None

        slides = [
            BeatSlide(title_fa=home_fa, subtitle_fa=f"میزبان • {comp}", kicker_fa="نبرد بزرگ هفته", image_path=c_home or p_home, crest_path=c_home, accent_hex="#E62E45"),
            BeatSlide(title_fa=away_fa, subtitle_fa=f"میهمان • {comp}", kicker_fa="نبرد بزرگ هفته", image_path=c_away or p_away, crest_path=c_away, accent_hex="#38BDF8"),
            BeatSlide(title_fa=h_s1_fa, subtitle_fa=f"ستارهٔ تهاجمی {home_fa}", kicker_fa="خطرناک‌ترین مهره", stat_badge=str(data.get("home_stat") or ""), image_path=p_home or c_home, crest_path=c_home, accent_hex="#E62E45"),
            BeatSlide(title_fa=a_s1_fa, subtitle_fa=f"ستارهٔ تهاجمی {away_fa}", kicker_fa="خطرناک‌ترین مهره", stat_badge=str(data.get("away_stat") or ""), image_path=p_away or c_away, crest_path=c_away, accent_hex="#38BDF8"),
            BeatSlide(title_fa=h_s2_fa, subtitle_fa=f"کلید تاکتیکی {home_fa}", kicker_fa="دوئل میانه زمین", image_path=p_home2 or p_home or c_home, crest_path=c_home, accent_hex="#E62E45"),
            BeatSlide(title_fa=a_s2_fa, subtitle_fa=f"کلید تاکتیکی {away_fa}", kicker_fa="دوئل میانه زمین", image_path=p_away2 or p_away or c_away, crest_path=c_away, accent_hex="#38BDF8"),
        ]
        layers = [
            ClimaxLayer(label_fa=home_fa, image_path=p_home or c_home, role="left", drift_x=26.0, drift_y=-10.0, scale_start=0.95, scale_end=1.08),
            ClimaxLayer(label_fa=away_fa, image_path=p_away or c_away, role="right", drift_x=-26.0, drift_y=-10.0, scale_start=0.95, scale_end=1.08),
            ClimaxLayer(label_fa=home_fa, image_path=c_home, role="crest_left", drift_x=12.0, drift_y=8.0, scale_start=0.92, scale_end=1.04),
            ClimaxLayer(label_fa=away_fa, image_path=c_away, role="crest_right", drift_x=-12.0, drift_y=8.0, scale_start=0.92, scale_end=1.04),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa=f"{home_fa} × {away_fa}",
            subtitle_fa=comp,
            climax_headline_fa=f"{home_fa}  VS  {away_fa}",
            climax_subline_fa=str(data.get("kickoff_fa") or f"امشب در {comp} • برنده کیست؟"),
            cta_fa="پیش‌بینی نتیجه رو تو کامنت بنویس 👇",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    if template_id == "player_vs_player_beat":
        p1_fa = str(data.get("p1_fa") or "کیلیان امباپه")
        p2_fa = str(data.get("p2_fa") or "لامین یامال")
        ph1 = _find_player_photo(str(data.get("p1_en"))) if data.get("p1_en") else _pick_photo_or_fallback(["Kylian Mbappe", "Vinicius Junior"], pool, 0)
        ph2 = _find_player_photo(str(data.get("p2_en"))) if data.get("p2_en") else _pick_photo_or_fallback(["Lamine Yamal", "Pedri"], pool, 1)
        c1 = _find_crest(str(data.get("c1_en") or "Real Madrid"))
        c2 = _find_crest(str(data.get("c2_en") or "Barcelona"))
        slides = [
            BeatSlide(title_fa=p1_fa, subtitle_fa="ضلع اول دوئل", kicker_fa="PLAYER VS PLAYER", image_path=ph1, crest_path=c1, accent_hex="#E62E45"),
            BeatSlide(title_fa=p2_fa, subtitle_fa="ضلع دوم دوئل", kicker_fa="PLAYER VS PLAYER", image_path=ph2, crest_path=c2, accent_hex="#38BDF8"),
            BeatSlide(title_fa="سرعت و تمام‌کنندگی", subtitle_fa=p1_fa, kicker_fa="مقایسه ضرب‌آهنگ ۱", stat_badge=str(data.get("p1_stat1") or "تهدید مستقیم دروازه"), image_path=ph1, crest_path=c1, accent_hex="#E62E45"),
            BeatSlide(title_fa="خلاقیت و دریبل", subtitle_fa=p2_fa, kicker_fa="مقایسه ضرب‌آهنگ ۲", stat_badge=str(data.get("p2_stat1") or "موقعیت‌سازی بالا"), image_path=ph2, crest_path=c2, accent_hex="#38BDF8"),
            BeatSlide(title_fa="تصمیم نهایی با توست!", subtitle_fa=f"{p1_fa} یا {p2_fa}؟", kicker_fa="دوئل بزرگ XGPedia", image_path=ph1, crest_path=c1, accent_hex="#E62E45"),
        ]
        layers = [
            ClimaxLayer(label_fa=p1_fa, image_path=ph1, role="left", drift_x=24.0, drift_y=-8.0),
            ClimaxLayer(label_fa=p2_fa, image_path=ph2, role="right", drift_x=-24.0, drift_y=-8.0),
            ClimaxLayer(label_fa="", image_path=c1, role="crest_left", drift_x=10.0, drift_y=6.0),
            ClimaxLayer(label_fa="", image_path=c2, role="crest_right", drift_x=-10.0, drift_y=6.0),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa=f"{p1_fa} × {p2_fa}",
            subtitle_fa="دوئل ستاره‌های فوتبال اروپا",
            climax_headline_fa=f"{p1_fa}  VS  {p2_fa}",
            climax_subline_fa="برای تیمت کدوم رو انتخاب می‌کنی؟",
            cta_fa="اسم انتخابت رو کامنت کن 👇",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    if template_id == "this_or_that_flash":
        a_fa = str(data.get("a_fa") or "محمد صلاح")
        b_fa = str(data.get("b_fa") or "کول پالمر")
        c_a = _find_crest(str(data.get("a_club_en") or "Liverpool"))
        c_b = _find_crest(str(data.get("b_club_en") or "Chelsea"))
        if data:
            a_en_v = str(data.get("a_en") or "").strip()
            b_en_v = str(data.get("b_en") or "").strip()
            ph_a = _find_player_photo(a_en_v) if a_en_v else None
            if ph_a is None and data.get("a_club_en"):
                _ra = find_club_players_offline(str(data["a_club_en"]), limit=1)
                ph_a = (_ra[0]["photo_path"] if _ra else None) or c_a
            ph_b = _find_player_photo(b_en_v) if b_en_v else None
            if ph_b is None and data.get("b_club_en"):
                _rb = find_club_players_offline(str(data["b_club_en"]), limit=1)
                ph_b = (_rb[0]["photo_path"] if _rb else None) or c_b
        else:
            ph_a = _pick_photo_or_fallback(["Mohamed Salah"], pool, 0)
            ph_b = _pick_photo_or_fallback(["Cole Palmer"], pool, 1)
        slides = [
            BeatSlide(title_fa=a_fa, subtitle_fa="گزینه اول", kicker_fa="این یا اون؟", image_path=ph_a, crest_path=c_a, accent_hex="#E62E45"),
            BeatSlide(title_fa=b_fa, subtitle_fa="گزینه دوم", kicker_fa="این یا اون؟", image_path=ph_b, crest_path=c_b, accent_hex="#38BDF8"),
            BeatSlide(title_fa=a_fa, subtitle_fa="تجربه و ثبات", kicker_fa="فقط یک انتخاب!", image_path=ph_a, crest_path=c_a, accent_hex="#E62E45"),
            BeatSlide(title_fa=b_fa, subtitle_fa="انفجار و خلاقیت", kicker_fa="فقط یک انتخاب!", image_path=ph_b, crest_path=c_b, accent_hex="#38BDF8"),
            BeatSlide(title_fa="انتخاب سخت!", subtitle_fa=f"۱: {a_fa}  |  ۲: {b_fa}", kicker_fa="نظرسنجی فوری", image_path=ph_a, crest_path=c_a, accent_hex="#F59E0B"),
        ]
        layers = [
            ClimaxLayer(label_fa=a_fa, image_path=ph_a, role="left", drift_x=22.0, drift_y=-12.0),
            ClimaxLayer(label_fa=b_fa, image_path=ph_b, role="right", drift_x=-22.0, drift_y=-12.0),
            ClimaxLayer(label_fa="", image_path=c_a, role="crest_left"),
            ClimaxLayer(label_fa="", image_path=c_b, role="crest_right"),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa=f"این یا اون؟ {a_fa} / {b_fa}",
            climax_headline_fa=f"{a_fa}  یا  {b_fa}؟",
            climax_subline_fa="بدون تعصب فقط یکی رو انتخاب کن!",
            cta_fa="عدد ۱ یا ۲ رو کامنت کن 🔥",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    if template_id == "player_spotlight_epic":
        p_fa = str(data.get("player_fa") or "بوکایو ساکا")
        club_fa = str(data.get("club_fa") or "آرسنال")
        if data:
            p_en_v = str(data.get("player_en") or "").strip()
            ph = _find_player_photo(p_en_v) if p_en_v else None
            if ph is None and data.get("club_en"):
                _rps = find_club_players_offline(str(data["club_en"]), limit=1)
                ph = (_rps[0]["photo_path"] if _rps else None)
        else:
            ph = _pick_photo_or_fallback(["Bukayo Saka"], pool, 0)
        cr = _find_crest(str(data.get("club_en") or "Arsenal"))
        slides = [
            BeatSlide(title_fa=p_fa, subtitle_fa=club_fa, kicker_fa="PLAYER SPOTLIGHT", image_path=ph, crest_path=cr, accent_hex="#E62E45"),
            BeatSlide(title_fa="موتور تهاجمی تیم", subtitle_fa=p_fa, kicker_fa="عملکرد فصل", stat_badge=str(data.get("stat1") or "فرم درخشان"), image_path=ph, crest_path=cr, accent_hex="#E62E45"),
            BeatSlide(title_fa="تأثیرگذاری مستقیم", subtitle_fa=club_fa, kicker_fa="آمار کلیدی", stat_badge=str(data.get("stat2") or "کلیدی در بازی‌های بزرگ"), image_path=cr or ph, crest_path=cr, accent_hex="#38BDF8"),
            BeatSlide(title_fa="ارزش تاکتیکی بالا", subtitle_fa="انتخاب تحریریه XGPedia", kicker_fa="ستارهٔ زیر ذره‌بین", image_path=ph, crest_path=cr, accent_hex="#10B981"),
        ]
        layers = [
            ClimaxLayer(label_fa=p_fa, image_path=ph, role="backdrop", drift_x=10.0, drift_y=-6.0),
            ClimaxLayer(label_fa=p_fa, image_path=ph, role="center", drift_x=0.0, drift_y=-16.0, scale_start=0.96, scale_end=1.08),
            ClimaxLayer(label_fa=club_fa, image_path=cr, role="crest_right", drift_x=-14.0, drift_y=10.0),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa=f"پرتره ستاره: {p_fa}",
            climax_headline_fa=p_fa,
            climax_subline_fa=f"{club_fa} • از ۱ تا ۱۰ چه نمره‌ای می‌دی؟",
            cta_fa="نمره‌ات رو کامنت کن ⭐",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    if template_id == "top5_countdown_beat":
        items = data.get("items") or [
            {"rank": 5, "name_fa": "بوکایو ساکا", "name_en": "Bukayo Saka", "club_en": "Arsenal", "badge": "#5"},
            {"rank": 4, "name_fa": "کول پالمر", "name_en": "Cole Palmer", "club_en": "Chelsea", "badge": "#4"},
            {"rank": 3, "name_fa": "محمد صلاح", "name_en": "Mohamed Salah", "club_en": "Liverpool", "badge": "#3"},
            {"rank": 2, "name_fa": "ارلینگ هالند", "name_en": "Erling Haaland", "club_en": "Manchester City", "badge": "#2"},
            {"rank": 1, "name_fa": "کیلیان امباپه", "name_en": "Kylian Mbappe", "club_en": "Real Madrid", "badge": "#1"},
        ]
        slides = []
        top_photos: list[Path | None] = []
        for idx, it in enumerate(items[:5]):
            ph = _pick_photo_or_fallback([str(it.get("name_en") or "")], pool, idx)
            cr = _find_crest(str(it.get("club_en") or ""))
            top_photos.append(ph)
            slides.append(
                BeatSlide(
                    title_fa=str(it.get("name_fa") or f"رتبه {it.get('rank')}"),
                    subtitle_fa=str(it.get("subtitle_fa") or "برترین‌های فوتبال اروپا"),
                    kicker_fa=f"شمارش معکوس • رتبه {it.get('rank')}",
                    stat_badge=str(it.get("badge") or f"#{it.get('rank')}"),
                    image_path=ph,
                    crest_path=cr,
                    accent_hex="#F59E0B" if int(it.get("rank") or 0) == 1 else "#E62E45",
                )
            )
        # G8-06: انتخاب نفر اول واقعی بر اساس rank == 1 (نه کورکورانه آخرین آیتم لیست)
        win_idx = min(range(len(items[:5])), key=lambda i: int(items[i].get("rank") or 999)) if items else 0
        winner = items[win_idx] if items else {"name_fa": "نفر اول"}
        other_photos = [ph for i, ph in enumerate(top_photos) if i != win_idx]
        layers = [
            ClimaxLayer(label_fa="", image_path=other_photos[-1] if len(other_photos) >= 1 else None, role="left", drift_x=22.0, drift_y=-8.0),
            ClimaxLayer(label_fa="", image_path=other_photos[-2] if len(other_photos) >= 2 else None, role="right", drift_x=-22.0, drift_y=-8.0),
            ClimaxLayer(label_fa=str(winner.get("name_fa") or ""), image_path=top_photos[win_idx] if win_idx < len(top_photos) else None, role="center", drift_x=0.0, drift_y=-14.0, scale_start=0.98, scale_end=1.10),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa=str(data.get("title_fa") or "۵ ستارهٔ برتر هفته"),
            climax_badge_text="#1",
            climax_headline_fa=f"🥇 رتبه ۱: {winner.get('name_fa', '')}",
            climax_subline_fa="با رتبه‌بندی موافقی یا جای کی خالیه؟",
            cta_fa="نفر اولِ خودت رو کامنت کن 🏆",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    if template_id == "lineup_squad_reveal":
        team_fa = str(data.get("team_fa") or "آرسنال")
        team_en = str(data.get("team_en") or "Arsenal")
        cr = _find_crest(team_en)
        roster = data.get("players") or [
            ("دیوید رایا", "David Raya", "دروازه‌بان"),
            ("ویلیام سالیبا", "William Saliba", "قلب دفاع"),
            ("دکلان رایس", "Declan Rice", "هافبک دفاعی"),
            ("مارتین اودگارد", "Martin Odegaard", "کاپیتان و طراح"),
            ("بوکایو ساکا", "Bukayo Saka", "مهاجم راست"),
        ]
        slides = []
        p_paths: list[Path | None] = []
        for idx, row in enumerate(roster[:6]):
            nm_fa, nm_en, pos_fa = row[0], row[1], row[2]
            ph = _pick_photo_or_fallback([nm_en], pool, idx)
            p_paths.append(ph)
            slides.append(
                BeatSlide(title_fa=nm_fa, subtitle_fa=f"{pos_fa} • {team_fa}", kicker_fa="رونمایی ترکیب اصلی", image_path=ph, crest_path=cr, accent_hex="#E62E45")
            )
        layers = [
            ClimaxLayer(label_fa="", image_path=p_paths[0] if p_paths else None, role="left", drift_x=20.0, drift_y=-8.0),
            ClimaxLayer(label_fa="", image_path=p_paths[-1] if p_paths else None, role="right", drift_x=-20.0, drift_y=-8.0),
            ClimaxLayer(label_fa=team_fa, image_path=p_paths[len(p_paths) // 2] if p_paths else cr, role="center", drift_x=0.0, drift_y=-14.0),
            ClimaxLayer(label_fa="", image_path=cr, role="crest_left"),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa=f"رونمایی ستاره‌های {team_fa}",
            climax_badge_text="XI",
            climax_headline_fa=f"ترکیب آتشین {team_fa}",
            climax_subline_fa="بهترین مهرهٔ این ترکیب کیه؟",
            cta_fa="نظرت درباره ترکیب چیه؟ 👇",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    if template_id == "daily_news_beat_reel":
        headlines = data.get("headlines") or [
            {"title_fa": "تیتر اول فوری فوتبال اروپا", "subtitle_fa": "تحولات جدید لیگ برتر و لیگ قهرمانان", "image_path": pool[0] if pool else None},
            {"title_fa": "واکنش سرمربی پیش از نبرد حساس", "subtitle_fa": "آخرین وضعیت مصدومان و ترکیب احتمالی", "image_path": pool[1] if len(pool) > 1 else None},
            {"title_fa": "رکورد جدید در آمارهای امید گل", "subtitle_fa": "بررسی داده‌های زندهٔ هفته در XGPedia", "image_path": pool[2] if len(pool) > 2 else None},
            {"title_fa": "فوری از بازار نقل‌وانتقالات", "subtitle_fa": "مذاکرات جدید باشگاه‌های بزرگ اروپا", "image_path": pool[3] if len(pool) > 3 else None},
        ]
        slides = [
            BeatSlide(
                title_fa=str(h.get("title_fa") or "خبر فوری"),
                subtitle_fa=str(h.get("subtitle_fa") or "تازه‌ترین خبر فوتبال امروز"),
                kicker_fa=f"⚡ فوری روز • #{i + 1}",
                image_path=h.get("image_path"),
                accent_hex="#E62E45",
            )
            for i, h in enumerate(headlines[:6])
        ]
        layers = [
            ClimaxLayer(label_fa="", image_path=slides[0].image_path, role="left", drift_x=18.0, drift_y=-8.0),
            ClimaxLayer(label_fa="", image_path=slides[-1].image_path, role="right", drift_x=-18.0, drift_y=-8.0),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa="فوریِ تصویری امروز فوتبال",
            climax_badge_text="LIVE",
            climax_headline_fa="مهم‌ترین خبر امروز کدام بود؟",
            climax_subline_fa="پوشش لحظه‌ای و داده‌محور در XGPedia",
            cta_fa="برای اخبار فوری فالو کن 🔔",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    if template_id == "transfer_radar_flash":
        player_fa = str(data.get("player_fa") or "").strip()
        from_fa = str(data.get("from_fa") or "").strip()
        to_fa = str(data.get("to_fa") or "").strip()
        # D221: بدون دادهٔ واقعی ویدیوی نمونه ساخته نمی‌شود
        if not (player_fa and from_fa and to_fa):
            raise MissingVideoData("دادهٔ انتقال برای ویدیو نیست: نام بازیکن، باشگاه مبدأ و مقصد لازم است.")
        from_en = str(data.get("from_en") or from_fa)
        to_en = str(data.get("to_en") or to_fa)
        # گارد پیشنهاد ۲۹: هرگز مبدأ == مقصد نباشد
        if from_fa.strip().lower() == to_fa.strip().lower() or from_en.strip().lower() == to_en.strip().lower():
            raise ValueError("گارد transfer_radar: باشگاه مبدأ و مقصد نمی‌توانند یکسان باشند.")
        ph = _pick_photo_or_fallback([str(data.get("player_en") or player_fa)], pool, 0)
        c_from = _find_crest(from_en)
        c_to = _find_crest(to_en)
        slides = [
            BeatSlide(title_fa=from_fa, subtitle_fa="باشگاه مبدأ", kicker_fa="📡 رادار انتقالات", image_path=c_from, crest_path=c_from, accent_hex="#38BDF8"),
            BeatSlide(title_fa=player_fa, subtitle_fa="هدف داغ بازار", kicker_fa="بازیکن زیر ذره‌بین", image_path=ph, accent_hex="#E62E45"),
            BeatSlide(title_fa=to_fa, subtitle_fa="مقصد احتمالی", kicker_fa="انتقال بزرگ؟", image_path=c_to, crest_path=c_to, accent_hex="#10B981"),
            BeatSlide(title_fa=f"{from_fa} ← {to_fa}", subtitle_fa=player_fa, kicker_fa="ارزیابی اعتبار شایعه", stat_badge=str(data.get("tier_badge") or "شایعهٔ داغ بازار"), image_path=ph, crest_path=c_to, accent_hex="#E62E45"),
        ]
        layers = [
            ClimaxLayer(label_fa=from_fa, image_path=c_from, role="crest_left", drift_x=16.0, drift_y=6.0),
            ClimaxLayer(label_fa=to_fa, image_path=c_to, role="crest_right", drift_x=-16.0, drift_y=6.0),
            ClimaxLayer(label_fa=player_fa, image_path=ph, role="center", drift_x=0.0, drift_y=-14.0),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa=f"انتقال {player_fa}",
            climax_badge_text="HERE",
            climax_headline_fa=f"{player_fa} به {to_fa}؟",
            climax_subline_fa=f"از {from_fa} به {to_fa} • موفق می‌شه؟",
            cta_fa="موافقی یا مخالف؟ کامنت بذار 👇",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    if template_id == "on_this_day_cinema":
        year = str(data.get("year") or "۲۰۰۵")
        event_fa = str(data.get("event_fa") or "شب فراموش‌نشدنی تاریخ فوتبال اروپا")
        ph = _pick_photo_or_fallback([str(data.get("player_en") or "")], pool, 0)
        cr = _find_crest(str(data.get("club_en") or "Liverpool"))
        slides = [
            BeatSlide(title_fa=f"سال {year}", subtitle_fa="در چنین روزی در تاریخ فوتبال", kicker_fa="🕰 ON THIS DAY", image_path=cr or ph, crest_path=cr, accent_hex="#F59E0B"),
            BeatSlide(title_fa=event_fa, subtitle_fa=str(data.get("detail_fa") or "لحظه‌ای که مسیر تاریخ فوتبال را تغییر داد"), kicker_fa="روایت تاریخی", image_path=ph, crest_path=cr, accent_hex="#E62E45"),
            BeatSlide(title_fa="یادش بخیر!", subtitle_fa="بهترین خاطرهٔ تو از این شب چیه؟", kicker_fa="آرشیو XGPedia", image_path=ph, crest_path=cr, accent_hex="#38BDF8"),
        ]
        layers = [
            ClimaxLayer(label_fa="", image_path=ph, role="backdrop"),
            ClimaxLayer(label_fa="", image_path=ph, role="center", drift_x=0.0, drift_y=-12.0),
            ClimaxLayer(label_fa="", image_path=cr, role="crest_left"),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa=f"در چنین روزی ({year})",
            climax_badge_text=year,
            climax_headline_fa=f"در چنین روزی • {year}",
            climax_subline_fa=event_fa,
            cta_fa="این بازی یادته؟ تو کامنت بگو 🕰",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    if template_id == "xg_match_story_beat":
        home_fa = str(data.get("home_fa") or "لیورپول")
        away_fa = str(data.get("away_fa") or "چلسی")
        c_h = _find_crest(str(data.get("home_en") or "Liverpool"))
        c_a = _find_crest(str(data.get("away_en") or "Chelsea"))
        if data:
            mvp_en_v = str(data.get("mvp_en") or "").strip()
            ph = _find_player_photo(mvp_en_v) if mvp_en_v else None
            if ph is None:
                _rm = find_club_players_offline(str(data.get("home_en") or ""), limit=1)
                ph = (_rm[0]["photo_path"] if _rm else None) or c_h
        else:
            ph = _pick_photo_or_fallback(["Mohamed Salah"], pool, 0)
        slides = [
            BeatSlide(title_fa=f"{home_fa} × {away_fa}", subtitle_fa="روایت عددی و تاکتیکی مسابقه", kicker_fa="🎯 xG MATCH STORY", image_path=c_h, crest_path=c_a, accent_hex="#E62E45"),
            BeatSlide(title_fa="کیفیت موقعیت‌ها (xG)", subtitle_fa=f"{home_fa} در برابر {away_fa}", kicker_fa="داده‌های واقعی", stat_badge=str(data.get("xg_line") or "برتری امید گل"), image_path=ph, crest_path=c_h, accent_hex="#10B981"),
            BeatSlide(title_fa="فشار و شوت در چارچوب", subtitle_fa="تغییر مومنتوم در نیمه دوم", kicker_fa="نبض مسابقه", stat_badge=str(data.get("shots_line") or "آمار شوت و مالکیت"), image_path=c_a or ph, crest_path=c_a, accent_hex="#38BDF8"),
            BeatSlide(title_fa="ستارهٔ میدان", subtitle_fa=str(data.get("mvp_fa") or "برترین عملکرد مسابقه"), kicker_fa="MVP XGPedia", image_path=ph, crest_path=c_h, accent_hex="#F59E0B"),
        ]
        layers = [
            ClimaxLayer(label_fa="", image_path=c_h, role="crest_left"),
            ClimaxLayer(label_fa="", image_path=c_a, role="crest_right"),
            ClimaxLayer(label_fa="", image_path=ph, role="center", drift_x=0.0, drift_y=-14.0),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa=f"روایت xG: {home_fa} × {away_fa}",
            climax_badge_text="xG",
            climax_headline_fa=str(data.get("score_fa") or f"{home_fa} × {away_fa}"),
            climax_subline_fa="نتیجه عادلانه بود یا آمار حرف دیگری می‌زد؟",
            cta_fa="تحلیل خودت رو بنویس 📊",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    if template_id == "kinetic_quote_debate":
        speaker = str(data.get("speaker_fa") or "مناظره داغ هفته")
        q1 = str(data.get("part1_fa") or "یک جمله که دنیای فوتبال را دوپاره کرد...")
        q2 = str(data.get("part2_fa") or "آیا آمار همیشه حقیقت زمین را می‌گوید؟")
        ph = _pick_photo_or_fallback([str(data.get("speaker_en") or "")], pool, 0)
        slides = [
            BeatSlide(title_fa=speaker, subtitle_fa="نقل‌قول و مناظره روز", kicker_fa="💬 KINETIC DEBATE", image_path=ph, accent_hex="#E62E45"),
            BeatSlide(title_fa=q1, subtitle_fa=speaker, kicker_fa="بخش اول", image_path=ph, accent_hex="#F59E0B"),
            BeatSlide(title_fa=q2, subtitle_fa="موافق یا مخالف؟", kicker_fa="پرسش اصلی", image_path=ph, accent_hex="#38BDF8"),
        ]
        layers = [
            ClimaxLayer(label_fa="", image_path=ph, role="backdrop"),
            ClimaxLayer(label_fa=speaker, image_path=ph, role="center", drift_x=0.0, drift_y=-10.0),
        ]
        return VideoStoryboard(
            template_id=template_id,
            title_fa=speaker,
            climax_badge_text="؟",
            climax_headline_fa="تو با این حرف موافقی؟",
            climax_subline_fa=q2,
            cta_fa="نظرت رو با دلیل کامنت کن 👇",
            beat_slides=slides,
            climax_layers=layers,
            music_style=eff_music,
            aspect=eff_aspect,
            narration_text=narration_text,
            fps=fps,
        )

    # 12) ai_hybrid_epic_reel
    ai_prompt = str(
        data.get("ai_prompt")
        or "Dramatic night floodlights over a packed European football stadium pitch, slow motion rain drops and cinematic red navy atmosphere"
    )
    if data:
        p_en_v = str(data.get("player_en") or "").strip()
        ph = _find_player_photo(p_en_v) if p_en_v else None
        if ph is None and data.get("home_en"):
            _rai = find_club_players_offline(str(data["home_en"]), limit=1)
            ph = (_rai[0]["photo_path"] if _rai else None) or _find_crest(str(data["home_en"]))
    else:
        ph = _pick_photo_or_fallback(["Bukayo Saka"], pool, 0)
    cr = _find_crest(str(data.get("club_en") or "Arsenal"))
    slides = [
        BeatSlide(title_fa=str(data.get("hook_fa") or "شب بزرگ فوتبال اروپا"), subtitle_fa="ترکیب ویدیوی AI + گرافیک XGPedia", kicker_fa="🤖 AI HYBRID REEL", image_path=ph, crest_path=cr, accent_hex="#E62E45"),
        BeatSlide(title_fa=str(data.get("mid1_fa") or "فشار حداکثری در ورزشگاه"), subtitle_fa="آمار زنده و نبض مسابقه", kicker_fa="ضرب دوم", image_path=cr or ph, crest_path=cr, accent_hex="#38BDF8"),
        BeatSlide(title_fa=str(data.get("mid2_fa") or "همه‌چیز در ۹۰ دقیقه مشخص می‌شود"), subtitle_fa="تحلیل اختصاصی @XGPedia", kicker_fa="ضرب سوم", image_path=ph, crest_path=cr, accent_hex="#F59E0B"),
    ]
    layers = [
        ClimaxLayer(label_fa="", image_path=ph, role="center", drift_x=0.0, drift_y=-12.0),
        ClimaxLayer(label_fa="", image_path=cr, role="crest_right"),
    ]
    return VideoStoryboard(
        template_id=template_id,
        title_fa=str(data.get("title_fa") or "ریلز ترکیبی هوش مصنوعی XGPedia"),
        climax_badge_text="XG",
            climax_headline_fa=str(data.get("climax_fa") or "جادوی شب‌های فوتبال"),
        climax_subline_fa="ساخته‌شده با موتور ویدیوی XGPedia Studio v2",
        cta_fa="برای ریلزهای روزانه فالو کن 🔥",
        beat_slides=slides,
        climax_layers=layers,
        music_style=eff_music,
        aspect=eff_aspect,
        narration_text=narration_text,
        fps=fps,
        meta={"ai_prompt": ai_prompt, "prefer_stock": bool(data.get("prefer_stock", False))},
    )


CUSTOM_AUDIO_BEDS_DIR = ROOT / "assets" / "audio" / "beds"
CUSTOM_AUDIO_IMPACTS_DIR = ROOT / "assets" / "audio" / "impacts"
DUAL_FORMAT_ROUTINE_CARDS: frozenset[str] = frozenset({
    "pre_match",
    "post_match",
    "top_scorers",
    "transfer_radar",
    "news",
    "special_poster",
    "number_of_day",
})


def find_custom_audio_track(music_style: str) -> Path | None:
    """پیشنهاد ۳۶: جستجوی خودکار موزیک/افکت واقعی سفارشی در `assets/audio/beds/` یا `impacts/`."""
    style = (music_style or "").strip().lower()
    candidates = [
        CUSTOM_AUDIO_BEDS_DIR / f"{style}.mp3",
        CUSTOM_AUDIO_BEDS_DIR / f"{style}.wav",
        CUSTOM_AUDIO_IMPACTS_DIR / f"{style}.mp3",
        CUSTOM_AUDIO_IMPACTS_DIR / f"{style}.wav",
    ]
    for c in candidates:
        if c.exists() and c.is_file() and c.stat().st_size > 1024:
            return c
    return None


async def render_studio_template_async(
    template_id: str,
    *,
    output_mp4: Path | str | None = None,
    payload: dict[str, Any] | None = None,
    music_style: str | None = None,
    aspect: str | None = None,
    engine: str = "auto",
    narration_text: str = "",
    use_ai_video: bool | None = None,
    use_live_data: bool = False,
    fps: int = 24,
) -> VideoRenderResult:
    """تولید کامل یک ویدیو از هر یک از ۱۲ قالب استودیو (آماده برای CLI، ربات تلگرام و روتین‌ها)."""
    eff_payload = payload
    if eff_payload is None and use_live_data:
        from src.xgpedia.media.video_live_feeder import fetch_live_payload_for_template

        eff_payload = await asyncio.to_thread(fetch_live_payload_for_template, template_id)
    try:
        sb = build_storyboard_for_template(
            template_id,
            payload=eff_payload,
            music_style=music_style,
            aspect=aspect,
            narration_text=narration_text,
            fps=fps,
        )
    except MissingVideoData as exc:
        return VideoRenderResult(ok=False, template_id=template_id, error=str(exc))
    if sb.custom_audio_path is None:
        custom_bed = find_custom_audio_track(sb.music_style)
        if custom_bed is not None:
            sb.custom_audio_path = custom_bed
    out = Path(output_mp4) if output_mp4 else (VIDEO_STUDIO_OUT_DIR / f"{template_id}_{sb.music_style}_{sb.aspect.replace(':', 'x')}.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)

    tpl = TEMPLATE_BY_ID[template_id]
    should_fetch_ai = tpl.uses_ai_video if use_ai_video is None else bool(use_ai_video)
    if should_fetch_ai:
        ai_tmp = out.with_name(out.stem + "_ai_bg.mp4")
        router = AIVideoProviderRouter()
        ai_res = await asyncio.to_thread(
            router.fetch_clip,
            str(sb.meta.get("ai_prompt") or sb.title_fa),
            ai_tmp,
            aspect=sb.aspect,
            prefer_stock=bool(sb.meta.get("prefer_stock", False)),
        )
        if ai_res.ok and ai_res.video_path:
            sb.ai_bg_video_path = ai_res.video_path

    return await render_storyboard_async(sb, out, engine=engine)


async def build_dual_format_routine_reel_async(
    card_kind: str,
    feed_image_path: Path | str,
    *,
    title_fa: str,
    subtitle_fa: str = "",
    extra_images: list[Path | str] | None = None,
    music_style: str = "epic_taiko",
    narration_text: str = "",
    engine: str = "auto",
    output_mp4: Path | str | None = None,
) -> VideoRenderResult:
    """فاز ۶ / پیشنهاد ۳۰: تولید خروجی دوم (`9:16` ریلز/شورتس با طبل حماسی) در کنار عکس فید `4:5` روتین."""
    imgs = [Path(feed_image_path)] + [Path(p) for p in (extra_images or []) if Path(p).exists()]
    slides = [
        BeatSlide(
            title_fa=title_fa if i == 0 else f"{title_fa} • زاویه {i + 1}",
            subtitle_fa=subtitle_fa,
            kicker_fa=f"XGPEDIA REELS • {card_kind.upper()}",
            image_path=im,
            accent_hex="#E62E45" if i % 2 == 0 else "#38BDF8",
        )
        for i, im in enumerate(imgs[:5])
    ]
    if len(slides) < 3:
        # تکرار هوشمند برای حفظ ریتم ۳ تا ۴ ضرب قبل از اسلوموشن
        while len(slides) < 3:
            slides.append(
                BeatSlide(
                    title_fa=title_fa,
                    subtitle_fa=subtitle_fa or "تحلیل داده‌محور فوتبال",
                    kicker_fa="XGPEDIA REELS",
                    image_path=imgs[0],
                    accent_hex="#E62E45",
                )
            )

    layers = [
        ClimaxLayer(label_fa="", image_path=imgs[0], role="backdrop"),
        ClimaxLayer(label_fa=title_fa, image_path=imgs[0], role="center", drift_x=0.0, drift_y=-14.0),
    ]
    sb = VideoStoryboard(
        template_id=f"dual_{card_kind}",
        title_fa=title_fa,
        subtitle_fa=subtitle_fa,
        climax_headline_fa=title_fa,
        climax_subline_fa=subtitle_fa or "نسخه کامل فید ۴:۵ در کانال @XGPedia",
        beat_slides=slides,
        climax_layers=layers,
        music_style=music_style,
        aspect="9:16",
        narration_text=narration_text,
    )
    out = Path(output_mp4) if output_mp4 else (VIDEO_STUDIO_OUT_DIR / f"dual_{card_kind}_9x16.mp4")
    return await render_storyboard_async(sb, out, engine=engine)


def format_studio_catalog_text() -> str:
    """نمای متنی تمیز از ۵ بخش و ۱۲ قالب استودیو ویدیو برای چاپ در CLI."""
    lines = ["=== XGPedia Video Studio v2 (5 Sections / 12 Templates) ==="]
    for sec in VIDEO_SECTIONS:
        lines.append(f"\n[{sec.id}] {sec.icon} {sec.title_fa} — {sec.desc_fa}")
        for tpl in VIDEO_TEMPLATES:
            if tpl.section_id == sec.id:
                tags = []
                if tpl.uses_player_db:
                    tags.append("PlayerDB")
                if tpl.uses_crests:
                    tags.append("Crests")
                if tpl.uses_ai_video:
                    tags.append("AI-Video")
                lines.append(
                    f"  - {tpl.id:24s} | {tpl.title_fa} | music={tpl.default_music} | {','.join(tags)}"
                )
    lines.append("\n=== Epic Drum Music Styles ===")
    for k, m in MUSIC_STYLES.items():
        lines.append(f"  - {k:20s} | {m['name_fa']} ({int(m['bpm'])} BPM)")
    return "\n".join(lines)


async def maybe_build_dual_format_reel_for_routine_async(
    card_kind: str,
    feed_image_path: Path | str,
    *,
    title_fa: str,
    subtitle_fa: str = "",
    dual_reel_enabled: bool | None = None,
    music_style: str = "trailer_sub_boom",
) -> VideoRenderResult | None:
    """پیشنهاد ۳۰: تولید اختیاری ریلز `9:16` همراه کارت فید `4:5` در روتین‌های منتخب."""
    import os as _os

    enabled = (
        bool(dual_reel_enabled)
        if dual_reel_enabled is not None
        else (_os.getenv("XGPEDIA_ROUTINE_DUAL_REEL") or "0").strip().lower() in {"1", "true", "yes", "on"}
    )
    if not enabled or card_kind not in DUAL_FORMAT_ROUTINE_CARDS:
        return None
    return await build_dual_format_routine_reel_async(
        card_kind,
        feed_image_path,
        title_fa=title_fa,
        subtitle_fa=subtitle_fa,
        music_style=music_style,
    )
