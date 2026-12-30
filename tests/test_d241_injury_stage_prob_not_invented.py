"""D241: مرحلهٔ ریکاوری و شانس بازی بعد فقط وقتی منبع داده باشد (null ≠ 0)."""
import pytest

from src.xgpedia.providers import injury_free as inj
from src.xgpedia.render.card_kit.injury_card import get_injury_modules, render_injury_html

KPI = "شانس بازی بعد"


def _item(**injury):
    return {"player": {"name": "آزمایشی", "club": "باشگاه"}, "injury": {"zone": "calf", **injury}}


def _rss(monkeypatch):
    xml = b"<rss><channel><item><title>Football striker hamstring injury</title></item></channel></rss>"
    monkeypatch.setattr(inj, "_http_get_bytes", lambda url, timeout=0: xml)
    return inj.fetch_injury_rss_alerts(limit=1)[0]


def _fpl(status, chance):
    return inj.parse_fpl_injuries({
        "teams": [{"id": 1, "name": "Arsenal"}],
        "elements": [{"id": 9, "team": 1, "status": status, "news": "Knock",
                      "chance_of_playing_next_round": chance, "web_name": "X"}],
    }, [])[0]


def test_rss_alert_has_no_stage_or_probability(monkeypatch):
    got = _rss(monkeypatch)["injury"]
    assert got["stage"] is None and got["nextProb"] is None


@pytest.mark.parametrize("status", ["i", "d"])
def test_fpl_without_chance_has_no_probability(status):
    assert _fpl(status, None)["injury"]["nextProb"] is None


def test_fpl_keeps_real_chance_but_never_a_stage():
    assert _fpl("i", 0)["injury"]["nextProb"] == 0
    assert _fpl("d", 75)["injury"]["stage"] is None


@pytest.mark.parametrize("prob", [None, "", "x", -1, 101, True])
def test_card_hides_unknown_probability(prob):
    assert KPI not in render_injury_html(_item(nextProb=prob), slide="slide1")


def test_card_shows_real_zero():
    html = render_injury_html(_item(nextProb=0), slide="slide1")
    assert KPI in html and "۰٪" in html


@pytest.mark.parametrize("stage", [None, 0, 6, "", "x", True])
def test_card_hides_unknown_stage_even_if_forced(stage):
    item = _item(stage=stage)
    assert "timeline" not in [m["id"] for m in get_injury_modules(item, "slide2")[0]]
    forced = [{"id": "timeline", "enabled": True, "span": "full"}]
    assert "STAGE " not in render_injury_html(item, custom_modules=forced)


def test_card_shows_known_stage():
    assert "STAGE 4/5" in render_injury_html(_item(stage=4), slide="slide2")


def test_fallback_verdict_omits_unknown_probability():
    body = inj.enrich_injury_item(_item(diagnosis="کشیدگی"), fetch_network=False)["verdict"]["body"]
    assert "درصد" not in body and "None" not in body
    body = inj.enrich_injury_item(_item(nextProb=0), fetch_network=False)["verdict"]["body"]
    assert "0 درصد" in body
