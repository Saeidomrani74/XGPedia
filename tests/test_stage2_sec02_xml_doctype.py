"""SEC-02 — رد DOCTYPE در خودِ پارسر XML، مستقل از جای آن و کدگذاری فایل."""
import pytest

from src.xgpedia.core.safe_xml import safe_xml_fromstring

BOMB = '<!DOCTYPE r [<!ENTITY a "EXPANDED">]><r>&a;</r>'
FEED = "<rss><channel><title>ایکس‌جی</title></channel></rss>"


@pytest.mark.parametrize(
    "payload",
    [
        BOMB,
        "<!--" + "x" * 5000 + "-->" + BOMB,
        ("<!--" + "x" * 5000 + "-->" + BOMB).encode("utf-8"),
        BOMB.encode("utf-16"),
        bytearray(BOMB.encode("utf-16")),
        '<!DOCTYPE rss SYSTEM "http://example.invalid/x.dtd"><rss/>',
    ],
    ids=["plain", "long-comment", "long-comment-bytes", "utf16", "utf16-bytearray", "external-dtd"],
)
def test_doctype_is_rejected(payload):
    with pytest.raises(ValueError, match="DOCTYPE"):
        safe_xml_fromstring(payload)


@pytest.mark.parametrize(
    "payload",
    [
        FEED,
        FEED.encode("utf-8"),
        FEED.encode("utf-16"),
        '<?xml version="1.0" encoding="UTF-8"?>'.encode() + FEED.encode("utf-8"),
    ],
    ids=["str", "utf8", "utf16", "declared"],
)
def test_normal_feed_still_parses(payload):
    assert safe_xml_fromstring(payload).findtext("channel/title") == "ایکس‌جی"


def test_doctype_text_inside_comment_or_cdata_is_data_not_a_declaration():
    root = safe_xml_fromstring("<r><!-- <!DOCTYPE x> --><![CDATA[<!DOCTYPE html>]]></r>")
    assert root.text == "<!DOCTYPE html>"
