"""D238 — نمودار «روند ارزش‌گذاری» سال و عدد ساختگی نشان نمی‌دهد."""
from pathlib import Path

from src.xgpedia.render.card_kit.transfer_radar_card import (
    get_transfer_modules,
    render_transfer_radar_html,
)

YEARS = ("۲۰۲۱", "۲۰۲۲", "۲۰۲۳", "۲۰۲۴", "۲۰۲۵", "۲۰۲۶")
TITLE = "روند ارزش‌گذاری در بازار"


def _html(finance: dict) -> str:
    return render_transfer_radar_html({"finance": finance}, enabled_modules=["mvtrend"])


def _has_module(finance: dict) -> bool:
    mods, _ = get_transfer_modules({"finance": finance}, "slide3")
    return any(m["id"] == "mvtrend" for m in mods)


def test_plain_mv_has_no_year_labels() -> None:
    html = _html({"mv": [10, 20, 30]})
    assert TITLE in html and "€30M" in html
    assert not any(y in html for y in YEARS)


def test_labels_come_from_data() -> None:
    html = _html({"mvHistory": {"vals": [10, 30], "labels": ["۱۴۰۳", "۱۴۰۵"]}})
    assert ">۱۴۰۳</text>" in html and ">۱۴۰۵</text>" in html
    assert not any(y in html for y in YEARS)


def test_mismatched_labels_are_dropped() -> None:
    html = _html({"mvHistory": {"vals": [10, 20, 30], "labels": ["۱۴۰۳"]}})
    assert TITLE in html and "۱۴۰۳" not in html


def test_missing_point_keeps_its_neighbours_labels() -> None:
    html = _html({"mvHistory": {"vals": [10, None, 30], "labels": ["الف۱", "ب۲", "ج۳"]}})
    assert "الف۱" in html and "ج۳" in html and "ب۲" not in html


def test_fewer_than_two_numbers_hides_module() -> None:
    assert not _has_module({"mv": [None, 20]})
    assert not _has_module({"mv": ["", "x", 5]})
    assert _has_module({"mv": [5, 20]})


def test_zero_start_has_no_growth_percent() -> None:
    html = _html({"mv": [0, 20]})
    assert TITLE in html and "٪ رشد" not in html


def test_studio_template_has_no_fixed_years_or_fake_series() -> None:
    src = Path("studio_templates/transfer_radar.html").read_text(encoding="utf-8")
    assert "'۲۰۲۱','۲۰۲۲'" not in src
    assert "[10,20,35,50,65" not in src
