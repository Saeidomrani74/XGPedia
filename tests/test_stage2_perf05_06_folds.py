"""PERF-05/06: جدول‌های ترجمه یک بار ساخته می‌شوند؛ خروجی fold همان قبلی است."""
from __future__ import annotations

import inspect
import unicodedata

from src.xgpedia import config as cfg
from src.xgpedia.core import identity_service

_BASE = {"ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ß": "ss", "æ": "ae", "Æ": "AE",
         "œ": "oe", "Œ": "OE"}
_CORPUS = [None, "", "  ", 0, 7, "Ødegaard", "  Łukasz ", "Straße", "Müller", "São Paulo", "ð þ Þ Ð",
           "İstanbul Başakşehir", "Æsir Œuvre", "پرسپولیس", "Atlético", "ǅ ﬁ ①"]


def _reference(text, table):
    s = unicodedata.normalize("NFKD", str(text or "").translate(str.maketrans(table)))
    return "".join(ch for ch in s if not unicodedata.combining(ch)).strip().lower()


def test_identity_fold_matches_reference_without_rebuilding_table() -> None:
    table = {**_BASE, "Ø": "o", "Ł": "l", "Đ": "d", "Æ": "ae", "Œ": "oe", "ð": "d", "Ð": "d", "þ": "th", "Þ": "th"}
    assert [identity_service._fold(t) for t in _CORPUS] == [_reference(t, table) for t in _CORPUS]
    assert "maketrans" not in inspect.getsource(identity_service._fold)


def test_ascii_fold_matches_reference_and_is_cached() -> None:
    for _ in range(2):
        assert [cfg._ascii_fold(t) for t in _CORPUS] == [_reference(t, _BASE) for t in _CORPUS]
    assert "maketrans" not in inspect.getsource(cfg._ascii_fold)
    assert cfg._ascii_fold_str.cache_info().maxsize == 8192
    assert cfg._ascii_fold_str.cache_info().hits > 0
