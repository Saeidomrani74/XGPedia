"""تست‌های رگرسیون پیشنهاد ۲۸ (v0.99.21): بهینه‌سازی سرعت کارت‌های کند (quote, matchday_results, pre_match, post_match, render_png)."""
from __future__ import annotations

import time
from pathlib import Path
from unittest.mock import patch


def test_v9921_hydrate_quote_item_runs_three_stages_in_parallel() -> None:
    """ترجمهٔ LLM، آمار FPL و دانلود عکس در hydrate_quote_item باید هم‌زمان اجرا شوند."""
    from src.xgpedia.providers import quote_free

    def slow_tr(*args, **kwargs):
        time.sleep(0.15)
        return ("ما برای قهرمانی می‌جنگیم.", "لیگ برتر • نشست خبری")

    def slow_stats(item):
        time.sleep(0.15)
        item["stats"] = [{"label": "گل", "value": "12"}]

    def slow_photo(*args, **kwargs):
        time.sleep(0.15)
        return "data:image/png;base64,AAAA"

    sample = {
        "quote": "We fight for the title.",
        "speaker": "میکل آرتتا",
        "speaker_en": "Mikel Arteta",
        "competition": "لیگ برتر انگلیس",
        "match": "Arsenal Press Conference",
        "photoSrc": "https://example.com/p.jpg",
    }
    t0 = time.perf_counter()
    with (
        patch.object(quote_free, "_try_translate_quote_and_header_fa", side_effect=slow_tr),
        patch.object(quote_free, "_attach_real_fpl_stats", side_effect=slow_stats),
        patch.object(quote_free, "_resolve_photo_data_uri", side_effect=slow_photo),
    ):
        out = quote_free.hydrate_quote_item(sample)
    elapsed = time.perf_counter() - t0
    assert out["quote"] == "ما برای قهرمانی می‌جنگیم."
    assert out["stats"] == [{"label": "گل", "value": "12"}]
    assert out["photoSrc"] == "data:image/png;base64,AAAA"
    # اجرای ترتیبی >= 0.45s خواهد بود؛ موازی باید زیر 0.35s تمام شود
    assert elapsed < 0.35, f"hydrate_quote_item was not parallel: {elapsed:.3f}s"


def test_v9921_fetch_live_quote_items_runs_feeds_in_parallel() -> None:
    """فیدهای RSS و ESPN نقل‌قول‌ها باید به صورت موازی دریافت شوند."""
    from src.xgpedia.providers import quote_free

    def fake_rss(src_name, url, ticker, timeout=5.0):
        time.sleep(0.12)
        return [{
            "id": f"r_{src_name}",
            "quote": "We played very well tonight.",
            "quote_raw_en": f"We played very well tonight {src_name}",
            "speaker": "پپ گواردیولا",
            "fit_score": 80,
        }]

    def fake_espn(slug, comp_fa, ticker, timeout=5.0):
        time.sleep(0.12)
        return [{
            "id": f"e_{slug}",
            "quote": "This squad has great mentality.",
            "quote_raw_en": f"This squad has great mentality {slug}",
            "speaker": "میکل آرتتا",
            "fit_score": 75,
        }]

    t0 = time.perf_counter()
    with (
        patch.object(quote_free, "_fetch_rss_quotes", side_effect=fake_rss),
        patch.object(quote_free, "_fetch_espn_quotes", side_effect=fake_espn),
    ):
        items = quote_free.fetch_live_quote_items(force_refresh=True, max_items=10)
    elapsed = time.perf_counter() - t0
    assert len(items) >= 2
    # 7 فید × 0.12s ترتیبی = 0.84s؛ موازی باید زیر 0.45s تمام شود
    assert elapsed < 0.45, f"fetch_live_quote_items was not parallel: {elapsed:.3f}s"


def test_v9921_today_workflow_enriches_coaches_and_news_in_parallel() -> None:
    """به‌روزرسانی سرمربی زنده و اخبار داغ پیش‌بازی/پس‌بازی باید هم‌زمان اجرا شوند."""
    from src.xgpedia import today_workflow

    def slow_coaches(facts):
        time.sleep(0.15)
        facts["home"]["sub"] = "میکل آرتتا"

    def slow_news(facts):
        time.sleep(0.15)
        facts["recent_news"] = ["خبر تست"]

    facts = {"home": {"name_en": "Arsenal"}, "away": {"name_en": "Chelsea"}}
    t0 = time.perf_counter()
    with (
        patch.object(today_workflow, "_refresh_live_coaches_on_facts", side_effect=slow_coaches),
        patch.object(today_workflow, "_attach_live_breaking_news", side_effect=slow_news),
    ):
        today_workflow._enrich_facts_live_parallel(facts)
    elapsed = time.perf_counter() - t0
    assert facts["home"]["sub"] == "میکل آرتتا"
    assert facts["recent_news"] == ["خبر تست"]
    assert elapsed < 0.27, f"_enrich_facts_live_parallel was not parallel: {elapsed:.3f}s"


def test_v9921_matchday_results_and_post_match_parallel_and_render_no_networkidle() -> None:
    """بررسی موازی‌سازی FPL+ESPN در matchday_results، موازی‌سازی FPL+xG در post_match و حذف networkidle در render_png."""
    mr_src = Path("src/xgpedia/providers/matchday_results_free.py").read_text(encoding="utf-8")
    assert "fpl_fut = pool.submit(_fetch_fpl_finished_24h_matches, now_utc)" in mr_src
    assert "_fpl_pool.submit(_http_get_json" in mr_src

    pm_src = Path("src/xgpedia/workflows/post_match.py").read_text(encoding="utf-8")
    assert "_fut_fpl = _pm_pool.submit(_fetch_fpl_task)" in pm_src
    assert "_fut_xg = _pm_pool.submit(_fetch_xg_task)" in pm_src

    rp_src = Path("src/xgpedia/render/render_png.py").read_text(encoding="utf-8")
    assert 'wait_for_load_state("networkidle"' not in rp_src
    assert 'wait_until="load"' in rp_src
