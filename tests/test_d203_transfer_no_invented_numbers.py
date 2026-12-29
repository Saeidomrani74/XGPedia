"""D203 — انتقال: عدد ساختگی ممنوع (null ≠ 0)."""
from types import SimpleNamespace

from src.xgpedia.providers.transfer_radar_free import enrich_transfer_rumor, parse_transfer_rss_xml
from src.xgpedia.render.card_kit.transfer_radar_card import (
    build_transfer_caption,
    render_transfer_radar_html,
)

_RSS = (
    b"<rss><channel><item><title>Arsenal agreed terms, fee \xe2\x82\xac40m</title>"
    b"<description>transfer medical</description><link>https://x.test/a</link></item></channel></rss>"
)


def _live():
    return parse_transfer_rss_xml(_RSS, source_name="BBC Sport", tier=1)[0]


def _body(item, **kw):
    html = render_transfer_radar_html(item, **kw)
    return html.split("<body", 1)[1]


def test_live_item_has_no_invented_probability_or_confidence():
    it = _live()
    assert it["prob"] is None and it["stayProb"] is None
    assert it["finance"]["addon"] is None
    assert it["credibility"]["score"] is None
    assert it["credibility"]["sources"][0]["conf"] is None


def test_llm_enrich_does_not_invent_probability():
    class _LLM:
        def generate(self, system, payload):
            assert "احتمال عدد" not in system
            return SimpleNamespace(
                title="t", caption="c",
                bullets=["PLAYER: الف | Alpha | مهاجم", "CLUBS: آرسنال | چلسی | 40 | hot | 80", "نکته"],
            )

    out = enrich_transfer_rumor(_live(), llm_provider=_LLM(), fetch_network=False)
    assert out["prob"] is None and out["stayProb"] is None
    assert out["finance"]["addon"] is None
    assert out["rivals"] == []


def test_card_and_caption_hide_missing_numbers():
    it = _live()
    it["hotness"] = None
    for header in ("full", "compact"):
        body = _body(it, header_mode=header, enabled_modules=["package", "credibility"])
        for bad in ("احتمال انجام", "۵۰٪", "۱۵٪", "۸۰", "۸۸", "۱۰۰٪", "پاداش ۰", ">۹</text>", "None"):
            assert bad not in body, (header, bad)
    cap = build_transfer_caption(it)
    assert "٪" not in cap and "None" not in cap


def test_card_hides_missing_tactical_and_valuation_numbers():
    it = _live()
    it["tacticalFit"] = {"player": [70] * 6, "hotspots": [[50, 50, 10]]}
    it["valuation"] = [{"title": "v"}]
    body = _body(it, enabled_modules=["tacticalfit", "pitchzone", "valuation"])
    for bad in ("نیاز تیم", "4-3-3", "۴-۳-۳", "marker-end", ">9</text>", "۷۵", "۷۰.۰", "EV</div>"):
        assert bad not in body, bad


def test_known_probability_without_stay_is_not_filled():
    it = _live()
    it["prob"] = 60
    body = _body(it)
    assert "۶۰٪" in body
    assert "ماندن" not in body and "سایر مقاصد" not in body
