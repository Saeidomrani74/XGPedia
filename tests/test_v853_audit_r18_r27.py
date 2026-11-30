"""تست‌های نسخهٔ v0.85.3: بستن موارد ممیزی R18 (SSRF)، R23 (BEGIN IMMEDIATE)، R26 (ZWJ/escape) و R27 (restore-drill)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.xgpedia import db as db_mod
from src.xgpedia.media.free_media import validate_safe_external_url
from src.xgpedia.publishers import telegram_publish as tp


def test_r18_ssrf_allowlist_and_private_ip_rejection():
    # Allowed HTTPS host passes (skip live DNS in offline test)
    ok = validate_safe_external_url("https://api.replicate.com/v1/predictions/123", resolve_dns=False)
    assert ok.startswith("https://api.replicate.com/")

    # Non-HTTPS rejected
    with pytest.raises(ValueError, match="https"):
        validate_safe_external_url("http://api.replicate.com/v1/test", resolve_dns=False)

    # Disallowed host rejected
    with pytest.raises(ValueError, match="allowlist"):
        validate_safe_external_url("https://evil.example.com/payload.png", resolve_dns=False)

    # Loopback / private / cloud-metadata IPs rejected
    for bad in (
        "https://127.0.0.1/admin",
        "https://169.254.169.254/latest/meta-data/",
        "https://10.0.0.5/internal",
        "https://localhost/secret",
    ):
        with pytest.raises(ValueError):
            validate_safe_external_url(bad, resolve_dns=False)


def test_r23_db_begin_immediate_mode(tmp_path: Path):
    orig = db_mod.DATABASE_PATH
    try:
        db_mod.DATABASE_PATH = tmp_path / "r23.sqlite"
        db_mod.init_db()
        with db_mod.db(immediate=True) as conn:
            conn.execute(
                "INSERT INTO publish_claims (post_id, claimed_at, claimed_by) VALUES (99, 1234.5, 1)"
            )
        with db_mod.db() as conn:
            row = conn.execute("SELECT post_id FROM publish_claims WHERE post_id=99").fetchone()
            assert row is not None and row["post_id"] == 99
    finally:
        db_mod.DATABASE_PATH = orig


def test_r26_grapheme_zwj_truncation_before_html_escape():
    # ZWJ family emoji must never be split mid-sequence
    txt = "آرسنال 👨‍👩‍👧‍👦 برد"
    # Cutting inside the family emoji should drop the incomplete ZWJ sequence cleanly
    cut = tp._utf16_truncate(txt, 10)
    assert not cut.endswith("\u200d")
    assert "\u200d" not in cut or cut.endswith("👨‍👩‍👧‍👦")

    # Truncation BEFORE html.escape must never leave broken HTML entities like "&am" or "&lt"
    post = {
        "post_id": 1,
        "post_type": "preview",
        "title": "A & B < C > D",
        "caption": ("X & Y < Z " * 120),
        "draft_json": json.dumps({"title": "A & B", "caption": "X & Y < Z " * 120}),
        "fact_json": "{}",
    }
    fitted = tp.fit_caption("HEAD", post, limit=180)
    assert tp._utf16_len(fitted) <= 180
    # No truncated HTML entity at the end before "…"
    assert not fitted.rstrip("…").endswith(("&", "&a", "&am", "&amp", "&l", "&lt", "&g", "&gt", "&q", "&qu", "&quo", "&quot"))


def test_r27_restore_drill_verifies_wal_backup_integrity(tmp_path: Path):
    orig = db_mod.DATABASE_PATH
    try:
        db_mod.DATABASE_PATH = tmp_path / "prod.sqlite"
        db_mod.init_db()
        with db_mod.db(immediate=True) as conn:
            conn.execute(
                "INSERT INTO publish_claims (post_id, claimed_at, claimed_by) VALUES (501, 1000.0, 7)"
            )
        report = db_mod.run_restore_drill(db_mod.DATABASE_PATH)
        assert report["ok"] is True
        assert report["integrity_check"] == "ok"
        assert report["schema_version"] == db_mod.SCHEMA_VERSION
        assert Path(report["backup_path"]).exists()
        assert report["table_counts"]["publish_claims"] == 1
    finally:
        db_mod.DATABASE_PATH = orig
