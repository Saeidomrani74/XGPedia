"""تست‌های آفلاین موتور روتین‌های خودکارسازی و رابط تلگرامی آن (`v0.94.0`)."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.core import routine_manager as rm
from src.xgpedia.publishers import routine_bot_ui as ui
from src.xgpedia.render.visual_qa import ALL_DESIGN_SYSTEM_CARDS


def _collect_callbacks(rows: list[list[dict[str, str]]]) -> list[str]:
    return [btn["callback_data"] for row in rows for btn in row]


def test_default_routines_cover_all_26_cards_and_seed_cleanly(tmp_path: Path) -> None:
    db = tmp_path / "routines.sqlite"
    seeded = rm.seed_default_routines(db_path=db)
    assert seeded >= 28

    all_r = rm.list_routines(db_path=db)
    covered_cards = {r["card_type"] for r in all_r}
    missing = set(ALL_DESIGN_SYSTEM_CARDS) - covered_cards
    assert not missing, f"کارت‌های پوشش‌داده‌نشده در روتین پیش‌فرض: {sorted(missing)}"

    # همه روتین‌های پیش‌فرض در حالت بتا باید auto_publish=False باشند
    assert all(r["auto_publish"] is False for r in all_r)


def test_routine_crud_and_calendar_mode_filtering(tmp_path: Path) -> None:
    db = tmp_path / "routines_crud.sqlite"

    created = rm.add_routine(
        {
            "title_fa": "پوستر لیگ برتر ایران",
            "card_type": "standings",
            "schedule_spec": "10:45",
            "repeat_rule": "weekly:sat",
            "horizon": "weekly",
            "fmt": "9:16",
            "tone": "fan_light",
        },
        db_path=db,
    )
    rid = created["id"]
    assert rm.get_routine(rid, db_path=db)["schedule_spec"] == "10:45"

    updated = rm.update_routine(rid, {"schedule_spec": "11:30", "auto_publish": True}, db_path=db)
    assert updated["schedule_spec"] == "11:30"
    assert updated["auto_publish"] is True

    toggled = rm.toggle_routine(rid, db_path=db)
    assert toggled["enabled"] is False

    assert rm.delete_routine(rid, db_path=db) is True
    assert rm.get_routine(rid, db_path=db) is None

    # فیلتر کردن حالت‌های هفتگی و ماهانه
    rm.set_calendar_mode(week_pattern="league_plus_euro", month_mode="normal", db_path=db)
    euro_ids = {r["id"] for r in rm.resolve_active_routines(db_path=db)}
    assert "w_euro_midweek_pack" in euro_ids
    assert "w_congested_midweek_standings" not in euro_ids

    rm.set_calendar_mode(week_pattern="congested_2m", month_mode="normal", db_path=db)
    cong_ids = {r["id"] for r in rm.resolve_active_routines(db_path=db)}
    assert "w_congested_midweek_standings" in cong_ids
    assert "w_euro_midweek_pack" not in cong_ids

    rm.set_calendar_mode(week_pattern="standard_1m", month_mode="fifa_break", db_path=db)
    break_ids = {r["id"] for r in rm.resolve_active_routines(db_path=db)}
    assert "d_pre_match_card" not in break_ids
    assert "m_this_or_that_poll" in break_ids
    assert "m_player_fc27_evergreen" in break_ids


def test_telegram_routine_ui_callbacks_under_64_bytes_and_text_flows(tmp_path: Path) -> None:
    db = tmp_path / "routines_ui.sqlite"
    uid = 99001

    _, home_rows = ui.render_routines_home(db_path=db)
    _, mode_rows = ui.render_calendar_mode_menu(db_path=db)
    all_cbs = _collect_callbacks(home_rows) + _collect_callbacks(mode_rows)

    for h in rm.VALID_HORIZONS:
        _, h_rows = ui.render_horizon_list(h, db_path=db)
        all_cbs.extend(_collect_callbacks(h_rows))

    for r in rm.list_routines(db_path=db):
        _, d_rows = ui.render_routine_detail(r["id"], confirm_delete=True, db_path=db)
        all_cbs.extend(_collect_callbacks(d_rows))

    oversized = [cb for cb in all_cbs if len(cb.encode("utf-8")) > 64]
    assert not oversized, f"callback_data بیش از ۶۴ بایت: {oversized}"

    # جریان ویرایش ساعت از طریق متن
    _, _, _ = ui.handle_routine_callback("rt:et:d_otd_history", uid, db_path=db)
    res_time = ui.handle_routine_text_input(uid, "09:45", db_path=db)
    assert res_time is not None
    assert rm.get_routine("d_otd_history", db_path=db)["schedule_spec"] == "09:45"

    # جریان افزودن روتین جدید از طریق متن یک‌خطی
    _, _, _ = ui.handle_routine_callback("rt:add", uid, db_path=db)
    res_add = ui.handle_routine_text_input(uid, "پوستر ویژه دربی | special_poster | T-240m | matchday | daily", db_path=db)
    assert res_add is not None
    assert "ساخته شد" in res_add[0]

    # تغییر فرمت و لحن و حذف دومرحله‌ای
    _, _, toast_fmt = ui.handle_routine_callback("rt:fmt:d_otd_history", uid, db_path=db)
    assert toast_fmt and "9:16" in toast_fmt
    _, _, toast_del = ui.handle_routine_callback("rt:delc:d_otd_history", uid, db_path=db)
    assert toast_del and "حذف" in toast_del
    assert rm.get_routine("d_otd_history", db_path=db) is None

    # بازنشانی پیش‌فرض
    _, _, toast_rst = ui.handle_routine_callback("rt:rst", uid, db_path=db)
    assert toast_rst and "بازیابی" in toast_rst
    assert rm.get_routine("d_otd_history", db_path=db) is not None
