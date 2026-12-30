"""D245: RSS وضعیت/گرید/مدت نمی‌سازد؛ تشخیص، مدت و بازگشت نبوده پنهان‌اند (سیاهه §۲۳؛ null ≠ 0)."""
import pytest

from src.xgpedia.providers import injury_free as inj
from src.xgpedia.publishers.modular_cards_helpers import _item_label
from src.xgpedia.render.card_kit.injury_card import build_injury_caption, render_injury_html

DIAG, ETA, RET = "تشخیص کادر پزشکی", "مدت دوری", "بازگشت تخمینی"
BLANK = [{}, {"diagnosis": None, "eta": None, "returnDate": None}, {"diagnosis": "", "eta": " ", "returnDate": ""}]


def _item(**injury):
    return {"player": {"name": "آزمایشی", "club": "باشگاه"}, "injury": {"zone": "calf", **injury}}


def _render(mode="full", **injury):
    return render_injury_html(_item(**injury), enabled_modules=["anatomical"], header_mode=mode)


@pytest.mark.parametrize("headline", ["Football striker hamstring injury", "Football star ACL knee injury"])
def test_rss_alert_guesses_nothing(monkeypatch, headline):
    xml = f"<rss><channel><item><title>{headline}</title></item></channel></rss>".encode()
    monkeypatch.setattr(inj, "_http_get_bytes", lambda url, timeout=0: xml)
    got = inj.fetch_injury_rss_alerts(limit=1)[0]["injury"]
    assert [got[k] for k in ("severity", "grade", "eta", "returnDate")] == [None] * 4
    assert got["diagnosis"] == headline


@pytest.mark.parametrize("blank", BLANK)
@pytest.mark.parametrize("mode", ["full", "compact"])
def test_blank_fields_are_hidden(mode, blank):
    html = _render(mode, **blank)
    for text in (DIAG, ETA, RET, "بازگشت:", ">—<", ">None<", 'class="in-mech-box"', 'class="in-kpi3"', "باشگاه • <"):
        assert text not in html, text


def test_present_fields_are_shown_and_grid_follows_count():
    full = _render(diagnosis="ضربدیدگی", eta="۲ هفته")
    assert DIAG in full and ETA in full and RET not in full
    assert 'class="in-kpi3" style="grid-template-columns:repeat(1,1fr)"' in full
    compact = _render("compact", diagnosis="ضربدیدگی", eta="۲ هفته")
    assert "باشگاه • ضربدیدگی" in compact and "بازگشت:" in compact


def test_caption_skips_blank_fields():
    assert "🚨" not in build_injury_caption(_item())
    got = build_injury_caption(_item(eta="۲ هفته"))
    assert "🚨 مدت دوری: ۲ هفته" in got and "تشخیص" not in got


def test_panel_label_has_no_none():
    assert _item_label("injury_lab", _item(eta=None)) == "آزمایشی (باشگاه)"
    assert _item_label("injury_lab", _item(eta="۲ هفته")) == "آزمایشی (باشگاه) • ۲ هفته"


def test_no_verdict_without_diagnosis():
    assert not inj.enrich_injury_item(_item(), fetch_network=False).get("verdict")
