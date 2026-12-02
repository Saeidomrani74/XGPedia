"""تست‌های ادامهٔ دسته ۲: انتخابگر پلتفرم مقصد (پیشنهاد ۳۳) و ابزار sync-promoted-clubs (پیشنهاد ۳۲) — v0.99.20."""
from __future__ import annotations

from src.xgpedia.core import promoted_clubs_sync as pcs
from src.xgpedia.publishers import telegram_publish as tp


def test_v9920_selective_omnichannel_platform_toggle_and_callback_budget():
    """پیشنهاد ۳۳: روشن/خاموش کردن پلتفرم مقصد و سقف ≤۶۴ بایت روی callback_data."""
    pid = 999001
    tp._POST_TARGET_PLATFORMS.pop(pid, None)
    assert "instagram" in tp.get_post_target_platforms(pid)
    after_off = tp.toggle_post_target_platform(pid, "instagram")
    assert "instagram" not in after_off and "bale" in after_off
    after_on = tp.toggle_post_target_platform(pid, "instagram")
    assert "instagram" in after_on

    btns = tp.build_platform_selector_buttons(pid)
    assert len(btns) == 4
    for b in btns:
        assert len(b["callback_data"].encode("utf-8")) <= 64
    tp._POST_TARGET_PLATFORMS.pop(pid, None)


def test_v9920_promoted_clubs_sync_avoids_windows_reserved_codes():
    """پیشنهاد ۳۲: کد پیشنهادی باشگاه جدید هرگز نباید از نام‌های رزرو ویندوز (AUX/CON/PRN/NUL) باشد."""
    assert pcs.suggest_safe_club_code("Auxerre", set()) != "AUX"
    assert pcs.suggest_safe_club_code("Concarneau", set()) != "CON"
    assert pcs.suggest_safe_club_code("Prn United", set()) != "PRN"


def test_v9920_promoted_clubs_sync_detects_new_club():
    """پیشنهاد ۳۲: باشگاه صعودکردهٔ ثبت‌نشده در جداول زنده باید شناسایی و گزارش شود."""
    standings = [{
        "fd_code": "PL",
        "teams": [
            {"nameEn": "Arsenal"},
            {"nameEn": "Newly Promoted FC 2027"},
        ],
    }]
    miss = pcs.find_missing_clubs_in_standings(standings)
    names = [m["name_en"] for m in miss]
    assert "Newly Promoted FC 2027" in names
    assert "Arsenal" not in names
    rep = pcs.format_promoted_clubs_report_fa(miss)
    assert "Newly Promoted FC 2027" in rep


def test_v9920_preview_keyboard_includes_platform_selector_and_wiring() -> None:
    """کیبورد پیش‌نمایش ربات و submit_for_review باید ردیف plt: را داشته باشند و approve_and_publish آن را به broadcast_photo بدهد."""
    from pathlib import Path

    tp_src = Path("src/xgpedia/publishers/telegram_publish.py").read_text(encoding="utf-8")
    assert "platforms=selected_plats" in tp_src
    assert "build_platform_selector_buttons(post_id)" in tp_src

    tb_src = Path("src/xgpedia/publishers/telegram_bot.py").read_text(encoding="utf-8")
    assert "tp.build_platform_selector_buttons(post_id)" in tb_src
    assert 'F.data.startswith("plt:")' in tb_src
    assert "tp.toggle_post_target_platform(post_id, plat)" in tb_src

    try:
        from src.xgpedia.publishers.telegram_bot import _preview_keyboard
    except ImportError:
        return
    kb = _preview_keyboard(777, "fix_1", post_type="standings", content_version=2)
    rows = kb["inline_keyboard"]
    plt_row = rows[-1]
    assert len(plt_row) == 4
    assert all(b["callback_data"].startswith("plt:777:") for b in plt_row)
