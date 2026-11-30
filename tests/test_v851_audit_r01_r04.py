"""تست‌های نسخهٔ v0.85.1: بستن موارد ممیزی میان‌مدت R01، R02، R03 و R04."""
from __future__ import annotations

import asyncio
from pathlib import Path

from src.xgpedia import db as db_mod
from src.xgpedia.providers.quote_free import extract_quote_candidate
from src.xgpedia.publishers import telegram_publish as tp


def _setup_temp_db(tmp_path: Path, monkeypatch_fn=None):
    db_file = tmp_path / "test_r01_r04.sqlite"
    orig_db = db_mod.DATABASE_PATH
    orig_tp_db = getattr(tp, "DATABASE_PATH", None)
    db_mod.DATABASE_PATH = db_file
    db_mod.init_db()
    return orig_db, orig_tp_db


def test_r01_reel_outbox_persists_and_blocks_duplicates_after_restart(tmp_path: Path):
    orig_db, _ = _setup_temp_db(tmp_path)
    try:
        with db_mod.db() as conn:
            assert db_mod.get_schema_version(conn) == db_mod.SCHEMA_VERSION
            tbls = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            assert "reel_outbox" in tbls

        ok1, r1 = db_mod.claim_reel_outbox(
            "reel_001", card_type="pre_match", title="دربی لندن", video_path="/tmp/r1.mp4", claimed_by=101, now=1000.0
        )
        assert ok1 is True and r1 == "claimed"

        # Concurrent claim while publishing is blocked
        ok2, r2 = db_mod.claim_reel_outbox("reel_001", claimed_by=102, now=1050.0)
        assert ok2 is False and r2 == "in_progress"

        # Finish as published -> persists across restarts and permanently blocks re-publish
        db_mod.finish_reel_outbox(
            "reel_001",
            status="published",
            telegram_message_id="-100123:77",
            platforms=[{"platform": "telegram", "ok": True, "message_id": "-100123:77"}],
        )
        ok3, r3 = db_mod.claim_reel_outbox("reel_001", claimed_by=101, now=9999.0)
        assert ok3 is False and r3 == "already_published"

        entry = db_mod.get_reel_outbox_entry("reel_001")
        assert entry is not None
        assert entry["status"] == "published"
        assert entry["telegram_message_id"] == "-100123:77"
        assert len(db_mod.list_reel_outbox(status="published")) == 1

        # Failed reel can be retried cleanly
        ok_f, _ = db_mod.claim_reel_outbox("reel_fail", card_type="quote", title="تست", now=2000.0)
        assert ok_f is True
        db_mod.finish_reel_outbox("reel_fail", status="failed", error_detail="network timeout")
        ok_retry, r_retry = db_mod.claim_reel_outbox("reel_fail", card_type="quote", title="تست", now=2010.0)
        assert ok_retry is True and r_retry == "claimed"
    finally:
        db_mod.DATABASE_PATH = orig_db


def test_r02_reconciler_confirm_sent_and_release_retry(tmp_path: Path):
    orig_db, _ = _setup_temp_db(tmp_path)
    try:
        with db_mod.db() as conn:
            conn.execute(
                "INSERT INTO posts (post_id, fixture_id, post_type, target_platform, title, caption, status, content_version, created_at) "
                "VALUES (10, 'fx_10', 'pre_match', 'telegram', 'آرسنال - چلسی', 'کپشن', 'awaiting_approval', 1, '2026-11-29T10:00:00Z')"
            )
            conn.execute(
                "INSERT INTO posts (post_id, fixture_id, post_type, target_platform, title, caption, status, content_version, created_at) "
                "VALUES (11, 'fx_11', 'post_match', 'telegram', 'بارسلونا - رئال', 'کپشن ۲', 'awaiting_approval', 1, '2026-11-29T10:00:00Z')"
            )

        assert tp.claim_for_publish(10, 42, now=1000.0) is True
        assert tp.claim_for_publish(11, 42, now=1000.0) is True

        claims = tp.find_stale_publish_claims(ttl_sec=600, now=1700.0, include_active=False)
        assert [c["post_id"] for c in claims] == [10, 11]
        assert all(c["is_stale"] for c in claims)

        # Action 1: confirm_sent marks published + logs publishing_logs + releases claim
        res1 = tp.reconcile_post_publish(10, action="confirm_sent", telegram_message_id="-100999:555", admin_user_id=42)
        assert res1["status"] == "published"
        assert res1["telegram_message_id"] == "-100999:555"
        assert tp.already_published(10) is not None

        # Action 2: release_retry releases claim without marking published
        res2 = tp.reconcile_post_publish(11, action="release_retry", admin_user_id=42)
        assert res2["status"] == "awaiting_approval"
        assert tp.already_published(11) is None
        assert tp.find_stale_publish_claims(now=1700.0) == []
    finally:
        db_mod.DATABASE_PATH = orig_db


def test_r03_send_poll_failure_recorded_in_publishing_logs(tmp_path: Path):
    orig_db, _ = _setup_temp_db(tmp_path)
    orig_admins = tp.ADMIN_TELEGRAM_IDS
    orig_find = tp.find_card_image
    try:
        tp.ADMIN_TELEGRAM_IDS = frozenset({777})
        dummy_img = tmp_path / "card.png"
        dummy_img.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32)
        tp.find_card_image = lambda post_id, version: dummy_img

        with db_mod.db() as conn:
            conn.execute(
                "INSERT INTO posts (post_id, fixture_id, post_type, target_platform, title, caption, fact_json, status, content_version, created_at) "
                "VALUES (20, 'fx_20', 'preview', 'telegram', 'آرسنال برابر چلسی', 'تحلیل پیش‌بازی', '{\"home\":{\"name_fa\":\"آرسنال\"},\"away\":{\"name_fa\":\"چلسی\"}}', 'awaiting_approval', 1, '2026-11-29T10:00:00Z')"
            )

        class _FailingPollTransport:
            async def send_photo(self, chat_id, photo, caption, buttons=None):
                return tp.SentMessage(chat_id=-1001, message_id=901)

            async def send_poll(self, chat_id, question, options):
                raise RuntimeError("Bad Request: POLL_OPTIONS_INVALID")

        res = asyncio.run(
            tp.approve_and_publish(
                20, 777, _FailingPollTransport(), channel_id="-1001", send_poll=True, cross_post=False
            )
        )
        assert res["poll_sent"] is False
        with db_mod.db() as conn:
            rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT platform, result, error_detail FROM publishing_logs WHERE post_id=20 ORDER BY id"
                ).fetchall()
            ]
        assert any(r["platform"] == "telegram" and r["result"] == "ok" for r in rows)
        poll_rows = [r for r in rows if r["platform"] == "telegram_poll"]
        assert len(poll_rows) == 1
        assert poll_rows[0]["result"] == "failed"
        assert "POLL_OPTIONS_INVALID" in (poll_rows[0]["error_detail"] or "")
    finally:
        tp.ADMIN_TELEGRAM_IDS = orig_admins
        tp.find_card_image = orig_find
        db_mod.DATABASE_PATH = orig_db


def test_r04_quote_free_requires_verbatim_quotes_in_live_mode():
    # Unquoted paraphrase must be rejected when require_verbatim=True
    paraphrase = extract_quote_candidate(
        title="Mikel Arteta says Arsenal showed real mentality to control the Premier League title race",
        description="Arsenal boss Mikel Arteta praised his players after the Premier League victory.",
        source_name="BBC Sport",
        image_url="https://ichef.bbci.co.uk/news/240/cpsprodpb/test.jpg",
        require_verbatim=True,
    )
    assert paraphrase is None

    # Same headline with require_verbatim=False still returns with is_verbatim=False
    non_strict = extract_quote_candidate(
        title="Mikel Arteta says Arsenal showed real mentality to control the Premier League title race",
        description="Arsenal boss Mikel Arteta praised his players after the Premier League victory.",
        source_name="BBC Sport",
        image_url="https://ichef.bbci.co.uk/news/240/cpsprodpb/test.jpg",
        require_verbatim=False,
    )
    assert non_strict is not None and non_strict["is_verbatim"] is False

    # Direct verbatim quote inside quotation marks passes require_verbatim=True
    verbatim = extract_quote_candidate(
        title='Mikel Arteta: "We showed real mentality and belief to control the title race"',
        description="Arsenal boss Mikel Arteta praised his players after the Premier League victory.",
        source_name="BBC Sport",
        image_url="https://ichef.bbci.co.uk/news/240/cpsprodpb/test.jpg",
        require_verbatim=True,
    )
    assert verbatim is not None
    assert verbatim["is_verbatim"] is True

    # Live RSS/ESPN fetchers enforce require_verbatim=True
    qf_src = Path("src/xgpedia/providers/quote_free.py").read_text(encoding="utf-8")
    assert qf_src.count("require_verbatim=True") >= 2
