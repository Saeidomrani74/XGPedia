"""تولیدکننده‌های ناهمزمان کارت‌های استودیویی و ماژولار (استخراج‌شده از today_workflow.py)."""
from __future__ import annotations


import json
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone  # noqa: F401
from pathlib import Path
from typing import Any

from src.xgpedia.config import ROOT  # noqa: F401
from src.xgpedia.db import db, init_db  # noqa: F401

FA_TO_EN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")



from src.xgpedia.workflows.post_persistence import insert_draft_post, render_post_files
from src.xgpedia.workflows.result_types import PostGenerationResult, _diagnose_exception



async def generate_on_this_day_post_async(
    event: dict[str, Any],
    *,
    slide: str = "cover",
    theme: str = "core",
    fmt: str = "4:5",
    bg_mode: str | None = None,
    enabled_modules: list[str] | None = None,
    platform: str = "telegram",
    out_dir: Path | None = None,
    progress_cb: Callable[[str], Awaitable[None]] | None = None,
) -> PostGenerationResult:
    """تولید ناهمزمان کارت «در چنین روزی» (Showreel V2) با رندر Playwright و ثبت در جدول posts."""
    import asyncio
    from src.xgpedia.render.card_kit.on_this_day_card import (
        build_on_this_day_caption,
        render_on_this_day_html,
    )
    from src.xgpedia.render.studio_engine import FORMATS

    init_db()
    ev_id = str(event.get("id") or "otd_custom")
    fixture_key = f"otd:{ev_id}:{slide}"

    if progress_cb:
        await progress_cb(f"⏳ (۱/۳) در حال ترجمهٔ روان فارسی و آماده‌سازی قالب {slide} ({fmt})...")

    event = await asyncio.to_thread(_localize_otd_event_to_fa, event)

    try:
        caption_text = build_on_this_day_caption(event, slide=slide)
        title = f"در چنین روزی | {event.get('title') or ev_id} ({event.get('year') or ''})"
        post_id, ver = insert_draft_post(
            fixture_key=fixture_key, post_type="on_this_day", platform=platform, title=title, caption=caption_text,
            draft={
                "title": title,
                "slide": slide,
                "theme": theme,
                "fmt": fmt,
                "bg_mode": bg_mode,
                "enabled_modules": enabled_modules,
            },
            fact=event,
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("editorial", e)
        return PostGenerationResult(
            ok=False, fixture_id=fixture_key, failed_stage="editorial",
            error_title=title_err, error_detail=detail,
        )

    if progress_cb:
        await progress_cb(f"⏳ (۲/۳) در حال رندر پوستر «در چنین روزی» ({fmt})...")

    try:
        return await render_post_files(
            post_id=post_id, version=ver, fixture_key=fixture_key, title=title, caption=caption_text,
            name=f"on_this_day_{slide}", formats=FORMATS, fmt=fmt, platform=platform, out_dir=out_dir,
            render_html=lambda: render_on_this_day_html(event, slide=slide, theme=theme, fmt=fmt, bg_mode=bg_mode, enabled_modules=enabled_modules),
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("render", e)
        return PostGenerationResult(
            ok=False, fixture_id=fixture_key, post_id=post_id,
            failed_stage="render", error_title=title_err, error_detail=detail,
        )


async def generate_news_post_async(
    item: dict[str, Any],
    *,
    layout: str = "cinematic",
    mode: str | None = None,
    fmt: str = "4:5",
    mood: str | None = None,
    photo_id: str | None = None,
    tint_mode: str = "light",
    enabled_modules: list[str] | None = None,
    platform: str = "telegram",
    out_dir: Path | None = None,
    progress_cb: Callable[[str], Awaitable[None]] | None = None,
) -> PostGenerationResult:
    """تولید ناهمزمان کارت «خبر فوری و رسمی» (PRO WIRE v2) با رندر Playwright و ثبت در جدول posts."""
    import asyncio
    from src.xgpedia.render.card_kit.news_card import (
        NEWS_FORMATS,
        NEWS_MODES,
        build_news_caption,
        render_news_html,
    )

    init_db()
    item_id = str(item.get("id") or "news_custom")
    eff_mode = mode if mode in NEWS_MODES else str(item.get("mode") or "breaking")
    fixture_key = f"news:{item_id}:{layout}"

    if progress_cb:
        await progress_cb(f"⏳ (۱/۳) در حال ترجمهٔ ژورنالیستی خبر به فارسی و دریافت تصویر واقعی خبر ({fmt})...")

    try:
        from src.xgpedia.providers.breaking_news_free import (
            fetch_image_data_uri,
            translate_news_item_to_persian,
        )

        import threading

        cancel_ev = threading.Event()

        def _prepare_item() -> dict[str, Any]:
            enriched = translate_news_item_to_persian(item, cancel_event=cancel_ev)
            if cancel_ev.is_set():
                raise TimeoutError("زمان آماده‌سازی خبر به پایان رسید.")
            if not enriched.get("photoDataUri") and (enriched.get("photoUrl") or enriched.get("source_url")):
                data_uri = fetch_image_data_uri(enriched.get("photoUrl"), source_url=enriched.get("source_url"))
                if data_uri:
                    enriched["photoDataUri"] = data_uri
            return enriched

        try:
            item = await asyncio.wait_for(asyncio.to_thread(_prepare_item), timeout=110.0)
        finally:
            cancel_ev.set()
        caption_text = build_news_caption(item, mode=eff_mode)
        m_fa = NEWS_MODES.get(eff_mode, NEWS_MODES["breaking"])["fa"]
        clean_hl = str(item.get("headline") or item.get("title") or item_id).replace("*", "")
        title = f"{m_fa} | {clean_hl[:90]}"
        post_id, ver = insert_draft_post(
            fixture_key=fixture_key, post_type="breaking_news", platform=platform, title=title, caption=caption_text,
            draft={
                "title": title,
                "layout": layout,
                "mode": eff_mode,
                "fmt": fmt,
                "mood": mood,
                "photo_id": photo_id,
                "tint_mode": tint_mode,
                "enabled_modules": enabled_modules,
            },
            fact=item,
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("editorial", e)
        return PostGenerationResult(
            ok=False, fixture_id=fixture_key, failed_stage="editorial",
            error_title=title_err, error_detail=detail,
        )

    if progress_cb:
        await progress_cb(f"⏳ (۲/۳) در حال رندر پوستر خبری ({fmt})...")

    try:
        return await render_post_files(
            post_id=post_id, version=ver, fixture_key=fixture_key, title=title, caption=caption_text,
            name=f"news_{layout}", formats=NEWS_FORMATS, fmt=fmt, platform=platform, out_dir=out_dir,
            render_html=lambda: render_news_html(item, layout=layout, mode=eff_mode, fmt=fmt, mood=mood, photo_id=photo_id, tint_mode=tint_mode, enabled_modules=enabled_modules),
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("render", e)
        return PostGenerationResult(
            ok=False, fixture_id=fixture_key, post_id=post_id,
            failed_stage="render", error_title=title_err, error_detail=detail,
        )


async def generate_birthday_post_async(
    item: dict[str, Any],
    *,
    mode: str = "poster",
    fmt: str = "4:5",
    rim_light: bool = True,
    enabled_modules: list[str] | None = None,
    platform: str = "telegram",
    out_dir: Path | None = None,
    progress_cb: Callable[[str], Awaitable[None]] | None = None,
) -> PostGenerationResult:
    """تولید ناهمزمان کارت «تولدت مبارک اسطوره» (Birthday Studio D47) با غنی‌سازی چندمنبعی و رندر Playwright."""
    import asyncio
    import threading
    from src.xgpedia.providers.birthday_free import enrich_birthday_player
    from src.xgpedia.render.card_kit.birthday_card import (
        BIRTHDAY_DEFAULT_MODE,
        BIRTHDAY_FORMATS,
        build_birthday_caption,
        render_birthday_html,
    )

    init_db()
    eff_mode = mode if mode in ("poster", "dossier", "minimal") else BIRTHDAY_DEFAULT_MODE
    item_id = str(item.get("id") or "bday_custom")
    fixture_key = f"birthday:{item_id}:{eff_mode}"

    if progress_cb:
        await progress_cb(f"⏳ (۱/۳) در حال تکمیل آمار واقعی از ویکی‌پدیا/TheSportsDB و نگارش یادداشت تولد ({fmt})...")

    try:
        cancel_ev = threading.Event()

        def _prepare() -> dict[str, Any]:
            return enrich_birthday_player(item, cancel_event=cancel_ev, fetch_network=True)

        try:
            enriched = await asyncio.wait_for(asyncio.to_thread(_prepare), timeout=110.0)
        finally:
            cancel_ev.set()

        caption_text = build_birthday_caption(enriched)
        nm = str(enriched.get("nameFa") or enriched.get("nameEn") or item_id)
        ag = enriched.get("age")
        title = f"تولدت مبارک {nm} ({ag} سالگی)" if ag else f"تولدت مبارک {nm}"
        post_id, ver = insert_draft_post(
            fixture_key=fixture_key, post_type="birthday", platform=platform, title=title, caption=caption_text,
            draft={
                "title": title,
                "mode": eff_mode,
                "fmt": fmt,
                "rim_light": rim_light,
                "enabled_modules": enabled_modules,
            },
            fact=enriched,
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("editorial", e)
        return PostGenerationResult(
            ok=False, fixture_id=fixture_key, failed_stage="editorial",
            error_title=title_err, error_detail=detail,
        )

    if progress_cb:
        await progress_cb(f"⏳ (۲/۳) در حال رندر پوستر تولد ({eff_mode} | {fmt})...")

    try:
        return await render_post_files(
            post_id=post_id, version=ver, fixture_key=fixture_key, title=title, caption=caption_text,
            name=f"birthday_{eff_mode}", formats=BIRTHDAY_FORMATS, fmt=fmt, platform=platform, out_dir=out_dir,
            render_html=lambda: render_birthday_html(enriched, mode=eff_mode, fmt=fmt, rim_light=rim_light, enabled_modules=enabled_modules),
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("render", e)
        return PostGenerationResult(
            ok=False, fixture_id=fixture_key, post_id=post_id,
            failed_stage="render", error_title=title_err, error_detail=detail,
        )


async def generate_transfer_post_async(
    item: dict[str, Any],
    *,
    slide: str = "slide1",
    header_mode: str = "full",
    fmt: str = "4:5",
    enabled_modules: list[str] | None = None,
    custom_modules: list[dict[str, Any]] | None = None,
    extra_kwargs: dict[str, Any] | None = None,
    platform: str = "telegram",
    out_dir: Path | None = None,
    progress_cb: Callable[[str], Awaitable[None]] | None = None,
) -> PostGenerationResult:
    """تولید ناهمزمان کارت ماژولار «رادار نقل‌وانتقالات» (D48) با غنی‌سازی کامل پس از انتخاب شایعه."""
    import asyncio
    import threading
    from src.xgpedia.providers.transfer_radar_free import enrich_transfer_rumor
    from src.xgpedia.render.card_kit.transfer_radar_card import (
        TRANSFER_FORMATS,
        build_transfer_caption,
        render_transfer_radar_html,
    )

    init_db()
    item_id = str(item.get("id") or "tr_custom")
    fixture_key = f"transfer:{item_id}:{slide}"

    if progress_cb:
        await progress_cb(f"⏳ (۱/۳) در حال استخراج جزئیات کامل شایعه، عکس بازیکن و تحلیل فارسی ({fmt})...")

    try:
        cancel_ev = threading.Event()

        def _prepare() -> dict[str, Any]:
            return enrich_transfer_rumor(item, cancel_event=cancel_ev, fetch_network=True)

        try:
            enriched = await asyncio.wait_for(asyncio.to_thread(_prepare), timeout=110.0)
        finally:
            cancel_ev.set()

        caption_text = build_transfer_caption(enriched)
        pl_name = str((enriched.get("player") or {}).get("name") or item_id)
        to_name = str((enriched.get("to") or {}).get("name") or "")
        title = f"رادار نقل‌وانتقالات | {pl_name} ← {to_name}" if to_name else f"رادار نقل‌وانتقالات | {pl_name}"
        post_id, ver = insert_draft_post(
            fixture_key=fixture_key, post_type="transfer_radar", platform=platform, title=title, caption=caption_text,
            draft={
                "title": title,
                "slide": slide,
                "header_mode": header_mode,
                "fmt": fmt,
                "enabled_modules": enabled_modules,
            },
            fact=enriched,
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("editorial", e)
        return PostGenerationResult(
            ok=False, fixture_id=fixture_key, failed_stage="editorial",
            error_title=title_err, error_detail=detail,
        )

    if progress_cb:
        await progress_cb(f"⏳ (۲/۳) در حال رندر کارت ماژولار رادار نقل‌وانتقالات ({slide} | {fmt})...")

    try:
        return await render_post_files(
            post_id=post_id, version=ver, fixture_key=fixture_key, title=title, caption=caption_text,
            name=f"transfer_{slide}", formats=TRANSFER_FORMATS, fmt=fmt, platform=platform, out_dir=out_dir,
            render_html=lambda: render_transfer_radar_html(enriched, slide=slide, header_mode=header_mode, fmt=fmt, enabled_modules=enabled_modules, custom_modules=custom_modules),
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("render", e)
        return PostGenerationResult(
            ok=False, fixture_id=fixture_key, post_id=post_id,
            failed_stage="render", error_title=title_err, error_detail=detail,
        )


async def generate_this_or_that_post_async(
    item: dict[str, Any],
    *,
    layout: str = "diagonal",
    fmt: str = "4:5",
    pick: str = "none",
    enabled_modules: list[str] | None = None,
    platform: str = "telegram",
    out_dir: Path | None = None,
    progress_cb: Callable[[str], Awaitable[None]] | None = None,
) -> PostGenerationResult:
    """تولید ناهمزمان کارت اسلایدی «این یا اون؟» (This or That Showreel — D49)."""
    from src.xgpedia.render.card_kit.this_or_that_card import (
        TOT_FORMATS,
        build_this_or_that_caption,
        render_this_or_that_html,
    )

    init_db()
    item_id = str(item.get("id") or "tot_custom")
    fixture_key = f"this_or_that:{item_id}:{layout}"

    if progress_cb:
        await progress_cb(f"⏳ (۱/۲) در حال آماده‌سازی کپشن جدالی و رندر کارت ({layout} | {fmt})...")

    try:
        caption_text = build_this_or_that_caption(item)
        lbl = str(item.get("label") or item.get("question") or item_id).lstrip("🔥✨ ").strip()
        title = f"این یا اون؟ | {lbl[:85]}"
        post_id, ver = insert_draft_post(
            fixture_key=fixture_key, post_type="this_or_that", platform=platform, title=title, caption=caption_text,
            draft={
                "title": title,
                "layout": layout,
                "fmt": fmt,
                "pick": pick,
                "enabled_modules": enabled_modules,
            },
            fact=item,
        )

        return await render_post_files(
            post_id=post_id, version=ver, fixture_key=fixture_key, title=title, caption=caption_text,
            name=f"tot_{layout}", formats=TOT_FORMATS, fmt=fmt, platform=platform, out_dir=out_dir,
            render_html=lambda: render_this_or_that_html(item, layout=layout, fmt=fmt, pick=pick, enabled_modules=enabled_modules),
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("render", e)
        return PostGenerationResult(
            ok=False, fixture_id=fixture_key, failed_stage="render",
            error_title=title_err, error_detail=detail,
        )


async def generate_players_rating_post_async(
    item: dict[str, Any],
    *,
    slide: str = "slide1",
    header_mode: str = "full",
    fmt: str = "4:5",
    pitch_mode: str | None = None,
    theme: str = "turf",
    kit_mode: bool = True,
    fx_mode: bool = True,
    enabled_modules: list[str] | None = None,
    custom_modules: list[dict[str, Any]] | None = None,
    platform: str = "telegram",
    out_dir: Path | None = None,
    progress_cb: Callable[[str], Awaitable[None]] | None = None,
) -> PostGenerationResult:
    """تولید ناهمزمان کارت ماژولار «نمرات بازیکنان» (D51)."""
    import asyncio
    import threading
    from src.xgpedia.providers.players_rating_free import enrich_players_rating_match
    from src.xgpedia.render.card_kit.players_rating_card import (
        RATINGS_FORMATS,
        build_players_rating_caption,
        render_players_rating_html,
    )

    init_db()
    item_id = str(item.get("id") or "pr_custom")
    fixture_key = f"players_rating:{item_id}:{slide}"
    if progress_cb:
        await progress_cb(f"⏳ (۱/۳) در حال تکمیل نمرات و جمع‌بندی تحریریه مسابقه ({fmt})...")

    try:
        cancel_ev = threading.Event()
        try:
            enriched = await asyncio.wait_for(
                asyncio.to_thread(enrich_players_rating_match, item, cancel_event=cancel_ev, fetch_network=True),
                timeout=90.0,
            )
        finally:
            cancel_ev.set()

        caption_text = build_players_rating_caption(enriched)
        h_n = str((enriched.get("home") or {}).get("name") or "")
        a_n = str((enriched.get("away") or {}).get("name") or "")
        score = "-".join("—" if v is None else str(v) for v in (enriched.get("homeGoals"), enriched.get("awayGoals")))
        title = f"نمرات بازیکنان | {h_n} {score} {a_n}"
        post_id, ver = insert_draft_post(
            fixture_key=fixture_key, post_type="players_rating", platform=platform, title=title, caption=caption_text,
            draft={
                "title": title,
                "slide": slide,
                "header_mode": header_mode,
                "fmt": fmt,
                "pitch_mode": pitch_mode,
                "theme": theme,
            },
            fact=enriched,
        )

        if progress_cb:
            await progress_cb(f"⏳ (۲/۳) در حال رندر کارت ماژولار نمرات بازیکنان ({slide} | {fmt})...")

        return await render_post_files(
            post_id=post_id, version=ver, fixture_key=fixture_key, title=title, caption=caption_text,
            name=f"ratings_{slide}", formats=RATINGS_FORMATS, fmt=fmt, platform=platform, out_dir=out_dir,
            render_html=lambda: render_players_rating_html(enriched, slide=slide, header_mode=header_mode, fmt=fmt, pitch_mode=pitch_mode, theme=theme, kit_mode=kit_mode, fx_mode=fx_mode, enabled_modules=enabled_modules, custom_modules=custom_modules),
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("render", e)
        return PostGenerationResult(ok=False, fixture_id=fixture_key, failed_stage="render", error_title=title_err, error_detail=detail)


async def generate_standings_post_async(
    item: dict[str, Any],
    *,
    slide: str = "slide1",
    header_mode: str = "hero",
    fmt: str = "4:5",
    lens: str | None = None,
    table_slice: str | None = None,
    spotlight: str | None = None,
    enabled_modules: list[str] | None = None,
    custom_modules: list[dict[str, Any]] | None = None,
    platform: str = "telegram",
    out_dir: Path | None = None,
    progress_cb: Callable[[str], Awaitable[None]] | None = None,
) -> PostGenerationResult:
    """تولید ناهمزمان کارت ماژولار «جدول رده‌بندی» (D52)."""
    import asyncio
    from src.xgpedia.providers.standings_free import enrich_standings_league
    from src.xgpedia.render.card_kit.standings_card import (
        STANDINGS_FORMATS,
        build_standings_caption,
        render_standings_html,
    )

    init_db()
    item_id = str(item.get("id") or "st_custom")
    fixture_key = f"standings:{item_id}:{slide}"
    if progress_cb:
        await progress_cb(f"⏳ (۱/۳) در حال آماده‌سازی داده‌های جدول رده‌بندی ({fmt})...")

    try:
        enriched = await asyncio.to_thread(enrich_standings_league, item, fetch_network=False)
        caption_text = build_standings_caption(enriched)
        title = f"جدول رده‌بندی | {enriched.get('name', 'لیگ')}"
        post_id, ver = insert_draft_post(
            fixture_key=fixture_key, post_type="standings", platform=platform, title=title, caption=caption_text,
            draft={
                "title": title,
                "slide": slide,
                "header_mode": header_mode,
                "fmt": fmt,
                "lens": lens,
                "table_slice": table_slice,
            },
            fact=enriched,
        )

        if progress_cb:
            await progress_cb(f"⏳ (۲/۳) در حال رندر کارت ماژولار جدول رده‌بندی ({slide} | {fmt})...")

        return await render_post_files(
            post_id=post_id, version=ver, fixture_key=fixture_key, title=title, caption=caption_text,
            name=f"standings_{slide}", formats=STANDINGS_FORMATS, fmt=fmt, platform=platform, out_dir=out_dir,
            render_html=lambda: render_standings_html(enriched, slide=slide, header_mode=header_mode, fmt=fmt, lens=lens, table_slice=table_slice, spotlight=spotlight, enabled_modules=enabled_modules, custom_modules=custom_modules),
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("render", e)
        return PostGenerationResult(ok=False, fixture_id=fixture_key, failed_stage="render", error_title=title_err, error_detail=detail)


async def generate_injury_post_async(
    item: dict[str, Any],
    *,
    slide: str = "slide1",
    header_mode: str = "full",
    fmt: str = "4:5",
    severity_override: str | None = None,
    enabled_modules: list[str] | None = None,
    custom_modules: list[dict[str, Any]] | None = None,
    platform: str = "telegram",
    out_dir: Path | None = None,
    progress_cb: Callable[[str], Awaitable[None]] | None = None,
) -> PostGenerationResult:
    """تولید ناهمزمان کارت ماژولار «آزمایشگاه مصدومیت» (D53)."""
    import asyncio
    import threading
    from src.xgpedia.providers.injury_free import enrich_injury_item
    from src.xgpedia.render.card_kit.injury_card import (
        INJURY_FORMATS,
        build_injury_caption,
        render_injury_html,
    )

    init_db()
    item_id = str(item.get("id") or "inj_custom")
    fixture_key = f"injury_lab:{item_id}:{slide}"
    if progress_cb:
        await progress_cb(f"⏳ (۱/۳) در حال تکمیل پرونده پزشکی، ترجمه فارسی و عکس بازیکن ({fmt})...")

    try:
        cancel_ev = threading.Event()
        try:
            enriched = await asyncio.wait_for(
                asyncio.to_thread(enrich_injury_item, item, cancel_event=cancel_ev, fetch_network=True),
                timeout=90.0,
            )
        finally:
            cancel_ev.set()

        caption_text = build_injury_caption(enriched)
        pl = enriched.get("player") or {}
        title = f"گزارش مصدومیت | {pl.get('name', '')} ({pl.get('club', '')})"
        post_id, ver = insert_draft_post(
            fixture_key=fixture_key, post_type="injury_lab", platform=platform, title=title, caption=caption_text,
            draft={
                "title": title,
                "slide": slide,
                "header_mode": header_mode,
                "fmt": fmt,
                "severity": severity_override,
            },
            fact=enriched,
        )

        if progress_cb:
            await progress_cb(f"⏳ (۲/۳) در حال رندر کارت ماژولار آزمایشگاه مصدومیت ({slide} | {fmt})...")

        return await render_post_files(
            post_id=post_id, version=ver, fixture_key=fixture_key, title=title, caption=caption_text,
            name=f"injury_{slide}", formats=INJURY_FORMATS, fmt=fmt, platform=platform, out_dir=out_dir,
            render_html=lambda: render_injury_html(enriched, slide=slide, header_mode=header_mode, fmt=fmt, severity_override=severity_override, enabled_modules=enabled_modules, custom_modules=custom_modules),
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("render", e)
        return PostGenerationResult(ok=False, fixture_id=fixture_key, failed_stage="render", error_title=title_err, error_detail=detail)


async def generate_player_profile_post_async(
    item: dict[str, Any],
    *,
    slide: str = "slide1",
    header_mode: str = "full",
    fmt: str = "4:5",
    theme: str = "classic",
    enabled_modules: list[str] | None = None,
    custom_modules: list[dict[str, Any]] | None = None,
    platform: str = "telegram",
    out_dir: Path | None = None,
    progress_cb: Callable[[str], Awaitable[None]] | None = None,
) -> PostGenerationResult:
    """تولید ناهمزمان کارت ماژولار «پروفایل فنی بازیکن» (D54)."""
    import asyncio
    import threading
    from src.xgpedia.providers.player_profile_free import enrich_player_profile
    from src.xgpedia.render.card_kit.player_card import (
        PLAYER_FORMATS,
        build_player_caption,
        render_player_html,
    )

    init_db()
    item_id = str(item.get("id") or "pl_custom")
    fixture_key = f"player_profile:{item_id}:{slide}"
    if progress_cb:
        await progress_cb(f"⏳ (۱/۳) در حال دریافت موج فرم، پرتره و گزارش دیده‌بان ({fmt})...")

    try:
        cancel_ev = threading.Event()
        try:
            enriched = await asyncio.wait_for(
                asyncio.to_thread(enrich_player_profile, item, cancel_event=cancel_ev, fetch_network=True),
                timeout=90.0,
            )
        finally:
            cancel_ev.set()

        caption_text = build_player_caption(enriched)
        title = f"پروفایل بازیکن | {enriched.get('name', '')} ({enriched.get('club', '')})"
        post_id, ver = insert_draft_post(
            fixture_key=fixture_key, post_type="player_profile", platform=platform, title=title, caption=caption_text,
            draft={
                "title": title,
                "slide": slide,
                "header_mode": header_mode,
                "fmt": fmt,
                "theme": theme,
            },
            fact=enriched,
        )

        if progress_cb:
            await progress_cb(f"⏳ (۲/۳) در حال رندر کارت ماژولار پروفایل بازیکن ({slide} | {fmt})...")

        return await render_post_files(
            post_id=post_id, version=ver, fixture_key=fixture_key, title=title, caption=caption_text,
            name=f"player_{slide}", formats=PLAYER_FORMATS, fmt=fmt, platform=platform, out_dir=out_dir,
            render_html=lambda: render_player_html(enriched, slide=slide, header_mode=header_mode, fmt=fmt, theme=theme, enabled_modules=enabled_modules, custom_modules=custom_modules),
        )
    except Exception as e:
        title_err, detail = _diagnose_exception("render", e)
        return PostGenerationResult(ok=False, fixture_id=fixture_key, failed_stage="render", error_title=title_err, error_detail=detail)


def _is_mostly_english(text: str) -> bool:
    s = str(text or "").strip()
    if len(s) < 12:
        return False
    latin = sum(1 for ch in s if "A" <= ch <= "Z" or "a" <= ch <= "z")
    persian = sum(1 for ch in s if "\u0600" <= ch <= "\u06FF")
    return latin >= 10 and latin > persian * 2


def _localize_otd_event_to_fa(event: dict[str, Any]) -> dict[str, Any]:
    """ترجمهٔ خودکار رویدادهای انگلیسی ویکی‌پدیا به فارسی روان پیش از رندر کارت «در چنین روزی»."""
    ev = dict(event or {})
    narr = dict(ev.get("narrative") or {}) if isinstance(ev.get("narrative"), dict) else {}
    t_raw = str(ev.get("title") or "")
    s_raw = str(ev.get("subtitle") or "")
    b_raw = str(narr.get("body") or "")
    if not (_is_mostly_english(t_raw) or _is_mostly_english(s_raw) or _is_mostly_english(b_raw)):
        return ev

    try:
        from src.xgpedia.editorial.llm_provider import _strip_code_fence, generate_text

        prompt = (
            "متن زیر یک رویداد تاریخی فوتبال از ویکی‌پدیای انگلیسی است. "
            "فیلدهای title، subtitle و body را به فارسی بسیار روان، رسانه‌ای و دقیق ترجمه کن. "
            "هرگز کاراکتر غیرفارسی یا عدد جعلی اضافه نکن و خروجی را صرفاً به‌صورت JSON معتبر با کلیدهای title, subtitle, body بده:\n"
            + json.dumps({"title": t_raw, "subtitle": s_raw, "body": b_raw}, ensure_ascii=False)
        )
        raw_out = generate_text(
            "تو مترجم و دبیر ارشد فارسی فوتبال در XGPedia هستی. فقط JSON معتبر برگردان.",
            prompt,
            max_tokens=500,
        )
        translated = json.loads(_strip_code_fence(raw_out or ""))
        if isinstance(translated, dict):
            if translated.get("title") and not _is_mostly_english(str(translated["title"])):
                ev["title"] = str(translated["title"]).strip()
            if translated.get("subtitle") and not _is_mostly_english(str(translated["subtitle"])):
                ev["subtitle"] = str(translated["subtitle"]).strip()
            if translated.get("body") and not _is_mostly_english(str(translated["body"])):
                narr["body"] = str(translated["body"]).strip()
                ev["narrative"] = narr
    except Exception:
        pass
    return ev
