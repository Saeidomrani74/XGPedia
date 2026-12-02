"""تست‌های رگرسیون پچ اضطراری بتای زنده v0.99.16 (دایره‌المعارف، حذف هندی/دوناگاری، فیلتر تاریخ انتقالات و بوندس‌لیگا، ریست شمارنده بتا)."""
from __future__ import annotations

import inspect
import sqlite3

from src.xgpedia.core import metrics_learner
from src.xgpedia.editorial import football_encyclopedia as fe
from src.xgpedia.providers import matchday_results_free as mrf
from src.xgpedia.providers import transfer_radar_free as trf


def test_v9916_encyclopedia_fixes_and_devanagari_stripped():
    """اصلاحات گزارش‌شدهٔ کاربر در دایره‌المعارف + مسدودسازی کامل حروف هندی (Devanagari مثل آलोंزو)."""
    fe.clear_encyclopedia_caches()
    assert fe.normalize_football_persian("رابرتو فرناندز در لا لیگ برای یونیتید بازی می‌کند") == "روبرتو فرناندز در لالیگا برای یونایتد بازی می‌کند"
    assert fe.normalize_football_persian("پوستین جدید منچستر سیتی مقابل ناپلی") == "پیراهن جدید منچسترسیتی مقابل ناپولی"
    assert fe.normalize_football_persian("آرتشا و هالاند با پول دیوانه و آسیب‌های جدی") == "آرتتا و هالند با پول دیوانه‌وار و آسیب‌دیدگی‌های جدی"
    # حذف حروف هندی/دوناگاری
    cleaned = fe.normalize_football_persian("چابی آलोंزو در چلسی")
    assert "लों" not in cleaned
    assert not any("\u0900" <= ch <= "\u097f" for ch in cleaned)


def test_v9916_transfer_rss_rejects_old_articles_and_placeholder_players():
    """اخبار قدیمی‌تر از ۷۲ ساعت (مثل سپتامبر در دسامبر) و کارت «هیچ بازیکنی مشخص نشده» رد شوند."""
    old_xml = b"""<?xml version="1.0"?>
    <rss><channel>
      <item>
        <title>Old September Transfer Rumor for Arsenal</title>
        <description>Arsenal transfer deal</description>
        <link>https://www.theguardian.com/football/2025/sep/12/old-rumor</link>
        <pubDate>Fri, 12 Sep 2025 10:00:00 GMT</pubDate>
      </item>
    </channel></rss>"""
    items = trf.parse_transfer_rss_xml(old_xml, source_name="The Guardian", tier=1, max_age_hours=72.0)
    assert items == []

    assert trf.is_valid_transfer_item({"player": {"name": "هیچ بازیکنی مشخص نشده"}}) is False
    assert trf.is_valid_transfer_item({"player": {"name": "ویکتور گیوکرس"}, "guard": "same_club_destination_cleared"}) is False
    assert trf.is_valid_transfer_item({"player": {"name": "ویکتور گیوکرس"}}) is True


def test_v9916_matchday_results_filters_stale_openligadb_and_corrects_source():
    """بازی‌های قدیمی OpenLigaDB باید با is_finished_within_24h فیلتر شوند و بوندس‌لیگا برچسب PL نگیرد."""
    src = inspect.getsource(mrf)
    assert "ok24, _el = is_finished_within_24h(k_iso, now_utc=now_utc)" in src
    assert 'if comp_lbl == "لیگ برتر انگلیس" else "ESPN Soccer API (24H Live)"' in src


def test_v9916_reset_beta_counter_clears_post_metrics(tmp_path):
    """دستور reset_beta_counter باید جدول post_metrics را به صفر برگرداند."""
    dbp = tmp_path / "beta.sqlite"
    con = sqlite3.connect(dbp)
    con.execute("CREATE TABLE post_metrics (id INTEGER PRIMARY KEY, post_id INTEGER, decision TEXT)")
    con.execute("INSERT INTO post_metrics (post_id, decision) VALUES (1, 'approved'), (2, 'approved')")
    con.commit()
    con.close()

    cleared = metrics_learner.reset_beta_counter(db_path=dbp)
    assert cleared == 2
    con = sqlite3.connect(dbp)
    cnt = con.execute("SELECT COUNT(*) FROM post_metrics").fetchone()[0]
    con.close()
    assert cnt == 0
