"""DATA-04 / U12 — نرمال‌سازی متن فایل تحت کنترل نسخه را تغییر نمی‌دهد (مگر با کلید opt-in)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.xgpedia.editorial import football_encyclopedia as fe

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def enc(monkeypatch, tmp_path):
    path = tmp_path / "enc.json"
    path.write_text(json.dumps({"forbidden_calques": {}}), encoding="utf-8")
    monkeypatch.setattr(fe, "ENCYCLOPEDIA_PATH", path)
    monkeypatch.delenv("XGPEDIA_ENCYCLOPEDIA_AUTO_PENDING", raising=False)
    fe.clear_encyclopedia_caches()
    yield path
    fe.clear_encyclopedia_caches()


def test_normalising_does_not_rewrite_the_file_but_still_fixes_the_text(enc):
    before = enc.read_bytes()
    got = fe.normalize_football_persian("حرکت بی-نقص و پاس-عمقی در ضد-حمله")
    assert got == "حرکت بدون نقص و پاس عمقی در ضدحمله"
    assert enc.read_bytes() == before


def test_hyphen_rule_keeps_whole_word_matching(enc):
    assert fe.normalize_football_persian("پیراهن آبی-قرمز") == "پیراهن آبی-قرمز"


def test_opt_in_records_for_review_only(enc, monkeypatch):
    monkeypatch.setenv("XGPEDIA_ENCYCLOPEDIA_AUTO_PENDING", "1")
    assert fe.normalize_football_persian("حرکت بی-نقص") == "حرکت بی-نقص"
    data = json.loads(enc.read_text(encoding="utf-8"))
    assert data["pending_review"] == ["بی-نقص"] and data["forbidden_calques"] == {}


def test_u12_alias_is_in_the_tracked_dictionary():
    data = json.loads((ROOT / "config" / "football_encyclopedia_fa.json").read_text(encoding="utf-8"))
    assert data["forbidden_calques"]["ضد-حمله"] == "ضدحمله"
