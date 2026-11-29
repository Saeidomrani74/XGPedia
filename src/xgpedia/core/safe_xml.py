"""پارس امن XML برای فیدهای RSS — رد صریح DOCTYPE/ENTITY پیش از ElementTree (D-10)."""
from __future__ import annotations

import xml.etree.ElementTree as ET


def safe_xml_fromstring(raw: str | bytes | bytearray) -> ET.Element:
    """رد هرگونه اعلامیهٔ DOCTYPE یا ENTITY پیش از پارس XML برای جلوگیری از XXE/Billion Laughs."""
    text = raw.decode("utf-8", errors="ignore") if isinstance(raw, (bytes, bytearray)) else str(raw)
    head = text[:4096].upper()
    if "<!DOCTYPE" in head or "<!ENTITY" in head:
        raise ValueError("Unsafe XML payload rejected: DOCTYPE/ENTITY declarations are not allowed")
    return ET.fromstring(raw)
