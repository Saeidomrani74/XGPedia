"""پارس امن XML برای فیدهای RSS — رد صریح DOCTYPE در خودِ پارسر (D-10، SEC-02).

قاعده: هر اعلامیهٔ DOCTYPE، در هر جای سند و با هر کدگذاری، با ``ValueError`` رد می‌شود؛
چون تعریف ENTITY فقط داخل DOCTYPE ممکن است، entity سفارشی هم رد می‌شود. متن «<!DOCTYPE»
داخل comment یا CDATA دادهٔ عادی است و رد نمی‌شود.
محدودیت: سقف اندازه و عمق سند اینجا کنترل نمی‌شود. متن غیر XML (مثلاً صفحهٔ HTML خطا)
ممکن است به‌جای ``ValueError`` خطای ``ET.ParseError`` بدهد.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET


class _NoDoctypeBuilder(ET.TreeBuilder):
    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise ValueError("Unsafe XML payload rejected: DOCTYPE/ENTITY declarations are not allowed")


def safe_xml_fromstring(raw: str | bytes | bytearray) -> ET.Element:
    """رد DOCTYPE (و در نتیجه ENTITY) هنگام پارس، برای جلوگیری از XXE/Billion Laughs."""
    return ET.fromstring(raw, parser=ET.XMLParser(target=_NoDoctypeBuilder()))
