"""تست‌های رگرسیون جامع v0.80.7 (ادغام کامل یافته‌های Review 3: پوشه ۲ + پوشه ۳ + R09/R10/R16/R19/R22 + گزارش ۱)."""

from __future__ import annotations

import asyncio
import json
import sqlite3
from pathlib import Path

import pytest


def test_teams_match_blocks_derby_false_positives() -> None:
    """F03: تیم‌های هم‌شهری و دربی نباید به‌اشتباه یکسان تشخیص داده شوند."""
    from src.xgpedia.providers.xg_engine_common import _teams_match

    assert _teams_match("Manchester United", "Manchester City") is False
    assert _teams_match("Borussia Dortmund", "Borussia Monchengladbach") is False
    assert _teams_match("Paris Saint-Germain", "Paris FC") is False
    assert _teams_match("Inter Milan", "AC Milan") is False
    assert _teams_match("Arsenal", "Arsenal FC") is True


def test_validate_extract_numbers_persian_decimals_and_thousands() -> None:
    """A-01: ممیز فارسی (۶٫۷)، ویرگول اعشاری و جداکنندهٔ هزارگان (۱٬۲۰۰) نباید به دو عدد بشکنند."""
    from src.xgpedia.editorial.validate import _extract_numbers

    nums = _extract_numbers("میانگین کرنر ۶٫۷ و 5,6 و تماشاگر ۱٬۲۰۰ نفر")
    assert 6.7 in nums
    assert 5.6 in nums
    assert 1200.0 in nums


def test_team_mapping_has_no_duplicate_fdo_ids() -> None:
    """B-04: در team_mapping.json هیچ fdo_id تکراری وجود نداشته باشد."""
    mapping_path = Path(__file__).resolve().parents[1] / "config" / "team_mapping.json"
    data = json.loads(mapping_path.read_text(encoding="utf-8"))
    teams = data.get("teams", data) if isinstance(data, dict) else {}
    seen: dict[int, str] = {}
    dups: list[tuple[int, str, str]] = []
    for name, meta in teams.items():
        if isinstance(meta, dict) and meta.get("fdo_id") is not None:
            fid = int(meta["fdo_id"])
            if fid in seen:
                dups.append((fid, seen[fid], name))
            else:
                seen[fid] = name
    assert dups == [], f"Duplicate fdo_id entries found: {dups}"


def test_football_data_couk_to_float_rejects_non_finite() -> None:
    """گزارش ۱: مقادیر inf و nan باید None برگردانند (قاعدهٔ null ≠ 0)."""
    from src.xgpedia.providers.football_data_couk import _to_float

    assert _to_float("inf") is None
    assert _to_float("-inf") is None
    assert _to_float("nan") is None
    assert _to_float("NaN") is None
    assert _to_float("2.35") == 2.35


def test_utf16_truncate_preserves_surrogate_pairs() -> None:
    """F11: برش کپشن تلگرام نباید جفت surrogate ایموجی را وسط بشکند."""
    from src.xgpedia.publishers.telegram_publish import _utf16_truncate

    sample = "⚽" * 20  # هر ایموجی = ۱ واحد UTF-16 یا ۲ واحد برای ایموجی‌های غیر-BMP
    emoji_4b = "🔥" * 10  # هر 🔥 = ۲ واحد UTF-16
    cut = _utf16_truncate(emoji_4b, 5)
    assert cut == "🔥🔥"
    assert cut.encode("utf-8")  # معتبر و بدون surrogate شکسته
    assert _utf16_truncate(sample, 100) == sample


def test_db_schema_has_publish_claims_and_platform_columns(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ادغام db.py: جدول publish_claims و ستون‌های platform/error_detail در publishing_logs هم‌زمان موجود باشند."""
    import src.xgpedia.db as db_mod

    db_file = tmp_path / "v807_test.sqlite"
    monkeypatch.setattr(db_mod, "DATABASE_PATH", db_file)
    db_mod.init_db()

    conn = sqlite3.connect(str(db_file))
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert "publish_claims" in tables
        cols = {r[1] for r in conn.execute("PRAGMA table_info(publishing_logs)").fetchall()}
        assert "platform" in cols
        assert "error_detail" in cols
    finally:
        conn.close()


def test_telegram_check_flags_missing_can_post_messages() -> None:
    """R19: ادمین بودن بدون دسترسی can_post_messages در کانال باید FAIL شود."""
    from src.xgpedia.publishers.telegram_check import check_telegram

    async def fake_fetch(method: str, params: dict | None = None) -> dict:
        if method == "getMe":
            return {"ok": True, "result": {"id": 999, "username": "xgpedia_bot"}}
        if method == "getChat":
            cid = (params or {}).get("chat_id")
            if str(cid) == "@test_ch":
                return {"ok": True, "result": {"id": -1001, "type": "channel", "title": "XGPedia Test"}}
            return {"ok": True, "result": {"id": cid, "type": "private"}}
        if method == "getChatMember":
            return {"ok": True, "result": {"status": "administrator", "can_post_messages": False}}
        return {"ok": False}

    ok, lines = asyncio.run(
        check_telegram(
            fake_fetch,
            token="123456:fake_token",
            channel_id="@test_ch",
            admin_ids={111},
        )
    )
    assert ok is False
    assert any("can_post_messages" in ln for ln in lines)


def test_visual_qa_clipped_texts_added_to_issues() -> None:
    """R22: وجود clipped_texts باید به res.issues اضافه شود."""
    src_text = (Path(__file__).resolve().parents[1] / "src/xgpedia/render/visual_qa.py").read_text(encoding="utf-8")
    assert "if res.clipped_texts:" in src_text
    assert "clipped text detected" in src_text


def test_x_oauth_escapes_error_param() -> None:
    """R16: خطای بازگشتی در callback محلی X OAuth باید html.escape شود."""
    src_text = (Path(__file__).resolve().parents[1] / "src/xgpedia/publishers/x_oauth.py").read_text(encoding="utf-8")
    assert "html.escape(str(result_box[\"error\"]))" in src_text


def test_opta_hub_date_window_filter_active() -> None:
    """R09: فیلتر بازهٔ زمانی ±۱ روزه در opta_hub نباید pass خالی باشد."""
    src_text = (Path(__file__).resolve().parents[1] / "src/xgpedia/providers/opta_hub.py").read_text(encoding="utf-8")
    assert "abs((row_day - target_day).days) > 1" in src_text


def test_sync_radar_sql_filters_by_season() -> None:
    """R10: کوئری رادار تاکتیکی باید روی f.season = ? فیلتر شود."""
    src_text = (Path(__file__).resolve().parents[1] / "src/xgpedia/sync.py").read_text(encoding="utf-8")
    assert src_text.count("WHERE f.status = 'finished' AND f.season = ? AND f.kickoff_utc < ? AND s.provider = ?") >= 2


def test_motion_reel_has_no_innerhtml_or_fake_100pct() -> None:
    """F15/F16: در motion_reel نباید innerHTML یا درصد جعلی ۱۰۰٪ در بنر وجود داشته باشد."""
    src_text = (Path(__file__).resolve().parents[1] / "src/xgpedia/media/motion_reel.py").read_text(encoding="utf-8")
    assert ".innerHTML" not in src_text
    assert "دادهٔ ۱۰۰٪ واقعی" not in src_text
