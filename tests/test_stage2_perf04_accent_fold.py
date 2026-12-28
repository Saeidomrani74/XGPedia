"""PERF-04 (دنباله): `_strip_accents_lower` مسیر تطبیق تیم حافظه دارد و خروجی همان است."""
from __future__ import annotations

import inspect
import re
import unicodedata

from src.xgpedia.providers import xg_engine_common as xc

_TABLE = {"ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ß": "ss", "æ": "ae", "Æ": "AE",
          "œ": "oe", "Œ": "OE", "ı": "i", "İ": "I", "ş": "s", "Ş": "S", "ğ": "g", "Ğ": "G"}
_WORDS = ("fc|fk|cf|sc|ac|sk|bk|nk|pfk|pfc|afc|cfc|ssc|scu|gnk|hnk|krc|rsc|bsc|tsv|kv|ff|if|ik|sl|gd|ud|cd|"
          "rcd|ca|us|as|ogc|rc|sv|vfl|vfb|tsg|fsv|rb|losc|club|de")


def _reference(text):
    s = unicodedata.normalize("NFKD", str(text or "").translate(str.maketrans(_TABLE)))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(rf"\b(?:{_WORDS})\b", " ", s.lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def test_same_output_and_cached() -> None:
    corpus = [None, "", "FC Bayern München", "Club Atlético de Madrid", "İstanbul Başakşehir F.K.", "Rapid-Wien",
              "پرسپولیس", "1. FC Union Berlin", "Bodø/Glimt", "AS Monaco", "RB Leipzig", "Ajax"]
    for _ in range(2):
        assert [xc._strip_accents_lower(t) for t in corpus] == [_reference(t) for t in corpus]
    assert "maketrans" not in inspect.getsource(xc._strip_accents_lower)
    assert xc._strip_accents_str.cache_info().hits > 0
