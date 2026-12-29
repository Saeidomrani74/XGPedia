"""D219: «داغ بودن» شاخص کلیدواژه‌ای XGPedia است، نه درصد احتمال انتقال."""

from src.xgpedia.providers.transfer_radar_free import parse_transfer_rss_xml
from src.xgpedia.render.card_kit.transfer_radar_card import render_transfer_radar_html

XML = (
    b"<rss><channel><item><title>Club in advanced talks to sign Player</title>"
    b"<link>https://example.com/a</link></item></channel></rss>"
)


def test_hotness_is_an_index_out_of_100_not_a_percentage() -> None:
    item = parse_transfer_rss_xml(XML, source_name="Test", tier=1)[0]
    item["hotness"] = 78
    html = render_transfer_radar_html(item)
    assert "شاخص XGPedia" in html and "۷۸ از ۱۰۰" in html
    assert "۷۸٪" not in html and "داغ بودن شایعه" not in html


def test_no_hotness_means_no_index_box() -> None:
    item = parse_transfer_rss_xml(XML, source_name="Test", tier=1)[0]
    item["hotness"] = None
    assert "شاخص XGPedia" not in render_transfer_radar_html(item)
