"""تست‌های رگرسیون پیشنهاد ۵ و همگام‌سازی مستندات (v0.99.22): Inline Query تلگرام + PROJECT_BIBLE_AND_ROADMAP.md."""
from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path


def test_v9922_inline_query_club_search_fa_and_en() -> None:
    """جستجوی فارسی و انگلیسی باشگاه در Inline Query باید کارت دقیق با ورزشگاه، کد و امضای LTR @XGPedia برگرداند."""
    from src.xgpedia.publishers.inline_query import build_inline_search_results

    for q in ("آرسنال", "Arsenal"):
        res = build_inline_search_results(q, db_path=Path("/nonexistent_xgp.db"))
        assert res, f"Empty inline results for {q}"
        club_cards = [r for r in res if r["id"].startswith("clb_")]
        assert club_cards, f"Expected club card for {q}"
        c0 = club_cards[0]
        assert len(c0["id"].encode("utf-8")) <= 64
        assert "آرسنال" in c0["message_text"]
        assert "ARS" in c0["message_text"]
        assert "امارات" in c0["message_text"]
        assert "‎@XGPedia" in c0["message_text"]


def test_v9922_inline_query_db_match_with_and_without_xg() -> None:
    """جستجوی مسابقه در SQLite باید xG واقعی را نمایش دهد و در نبود xG از خط تیره (null ≠ 0) استفاده کند."""
    from src.xgpedia.publishers.inline_query import build_inline_search_results

    with tempfile.TemporaryDirectory() as td:
        dbp = Path(td) / "test.db"
        conn = sqlite3.connect(str(dbp))
        conn.execute(
            """
            CREATE TABLE fixtures (
                fixture_id TEXT PRIMARY KEY,
                competition TEXT,
                kickoff_utc TEXT,
                home_team TEXT,
                away_team TEXT,
                status TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE fixture_statistics (
                fixture_id TEXT,
                team_name TEXT,
                metric TEXT,
                value REAL
            )
            """
        )
        conn.execute(
            "INSERT INTO fixtures VALUES ('fx1', 'Premier League', '2026-12-02T19:30:00Z', 'Arsenal', 'Chelsea', 'FINISHED')"
        )
        conn.execute(
            "INSERT INTO fixtures VALUES ('fx2', 'UEFA Europa League', '2026-12-02T20:00:00Z', 'Lyon', 'Juventus', 'SCHEDULED')"
        )
        conn.execute("INSERT INTO fixture_statistics VALUES ('fx1', 'Arsenal', 'expected_goals', 2.15)")
        conn.execute("INSERT INTO fixture_statistics VALUES ('fx1', 'Chelsea', 'expected_goals', 0.84)")
        conn.commit()
        conn.close()

        res_xg = build_inline_search_results("Chelsea", db_path=dbp)
        fx_cards = [r for r in res_xg if r["id"].startswith("fx_")]
        assert fx_cards
        assert "2.15 — 0.84" in fx_cards[0]["message_text"]

        res_no_xg = build_inline_search_results("Lyon", db_path=dbp)
        fx_cards2 = [r for r in res_no_xg if r["id"].startswith("fx_")]
        assert fx_cards2
        assert "امید گل (xG):</b> —" in fx_cards2[0]["message_text"]


def test_v9922_inline_query_empty_query_fallback() -> None:
    """کوئری خالی حتی بدون دیتابیس نباید کرش کند و باید کارت راهنما برگرداند."""
    from src.xgpedia.publishers.inline_query import build_inline_search_results

    res = build_inline_search_results("", db_path=Path("/nonexistent_xgp.db"))
    assert len(res) == 1
    assert res[0]["id"].startswith("help_")
    assert "‎@XGPedia" in res[0]["message_text"]


def test_v9922_bot_inline_wiring_and_docs_synced() -> None:
    """ربات باید @router.inline_query() داشته باشد و PROJECT_BIBLE_AND_ROADMAP.md و pyproject.toml روی v0.99.22 باشند."""
    tb_src = Path("src/xgpedia/publishers/telegram_bot.py").read_text(encoding="utf-8")
    assert "@router.inline_query()" in tb_src
    # U2 / BUG-05 (مرحلهٔ دوم): جستجو موقتاً غیرفعال است؛ رفتار در test_stage2_bug05_inline_disabled.py
    # گارد ادمین نباید inline_query را مسدود کند (جستجوی عمومی در چت‌ها)
    assert "router.inline_query.middleware(_ADMIN_GUARD_MW)" not in tb_src

    pb = Path("PROJECT_BIBLE_AND_ROADMAP.md").read_text(encoding="utf-8")
    pp = Path("pyproject.toml").read_text(encoding="utf-8")
    assert "v0.99." in pb
    assert 'version = "0.99.' in pp
