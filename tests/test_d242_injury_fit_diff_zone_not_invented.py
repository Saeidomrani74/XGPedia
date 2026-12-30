"""D242: درصد تطابق، سختی بازی و ناحیهٔ مصدومیت فقط وقتی منبع داده باشد (null ≠ 0)."""
import pytest

from src.xgpedia.providers import injury_free as inj
from src.xgpedia.render.card_kit.injury_card import get_injury_modules, render_injury_html

PIP = 'class="in-pip '
FIT = "تطابق "
SCAN = 'id="injGlow"'


def _fpl(**fixture):
    bootstrap = {
        "teams": [{"id": 1, "name": "Arsenal"}, {"id": 2, "name": "Chelsea"}],
        "elements": [
            {"id": 9, "team": 1, "element_type": 3, "status": "i", "news": "Knock", "web_name": "X"},
            {"id": 10, "team": 1, "element_type": 3, "status": "a", "minutes": 900, "web_name": "Y"},
        ],
    }
    return inj.parse_fpl_injuries(bootstrap, [{"team_h": 1, "team_a": 2, **fixture}])[0]


def _render(module, **item):
    base = {"player": {"name": "آزمایشی"}, "injury": {"diagnosis": "ضربدیدگی"}}
    return render_injury_html({**base, **item}, enabled_modules=[module])


def test_fpl_replacement_has_no_fit_or_invented_goals():
    rep = _fpl()["replacements"][0]
    assert rep.get("fit") is None
    assert "گل" not in rep["note"]


@pytest.mark.parametrize("raw", [None, 0, 9, "x"])
def test_fpl_unknown_difficulty_is_none(raw):
    assert _fpl(team_h_difficulty=raw)["fixtures"][0]["diff"] is None


def test_fpl_keeps_real_difficulty():
    assert _fpl(team_h_difficulty=5)["fixtures"][0]["diff"] == 5


@pytest.mark.parametrize("fit", [None, "", "x", -1, 101, True])
def test_card_hides_unknown_fit(fit):
    html = _render("replacements", replacements=[{"name": "الف", "fit": fit}])
    assert FIT not in html and "الف" in html


def test_card_shows_real_zero_fit():
    assert FIT + "۰٪" in _render("replacements", replacements=[{"name": "الف", "fit": 0}])


def test_card_hides_unknown_difficulty():
    html = _render("missed", fixtures=[{"opp": "الف", "diff": None}])
    assert PIP not in html and "سختی " not in html


def test_card_averages_only_known_difficulty():
    html = _render("missed", fixtures=[{"opp": "الف", "diff": 5}, {"opp": "ب"}])
    assert "سختی ۵٫۰/۵" in html or "سختی ۵.۰/۵" in html
    assert html.count(PIP) == 5


@pytest.mark.parametrize("zone", [None, "", "elbow"])
def test_card_hides_scan_without_zone(zone):
    html = _render("anatomical", injury={"zone": zone, "diagnosis": "ضربدیدگی"})
    assert SCAN not in html and "ضربدیدگی" in html


def test_card_keeps_scan_for_known_zone():
    assert SCAN in _render("anatomical", injury={"zone": "calf"})


def test_unknown_zone_alone_is_not_a_module():
    assert get_injury_modules({"injury": {"zone": "elbow"}})[0] == []
