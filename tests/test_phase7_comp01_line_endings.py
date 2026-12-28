"""فاز ۷ / COMP-01 — پایان خط فایل‌ها با قاعدهٔ .gitattributes یکی است."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from src.xgpedia.editorial import football_encyclopedia
from tools import fetch_player_photos

ROOT = Path(__file__).resolve().parents[1]
_CRLF = sorted([*ROOT.glob("*.bat"), *ROOT.glob("scripts/**/*.bat"), *ROOT.glob("scripts/**/*.ps1")])
# docs/ عمداً بیرون است: گزارش‌های تولیدی (provider-test، weekly) پایان خط سیستم‌عامل را دارند
_LF = sorted([*ROOT.glob("config/**/*.json"), *ROOT.glob("brand/*.json")])


@pytest.mark.parametrize("path", _CRLF, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_windows_scripts_are_crlf(path: Path) -> None:
    data = path.read_bytes()
    assert data.count(b"\n") == data.count(b"\r\n")


def test_tracked_json_is_lf() -> None:
    assert _LF
    assert [p.relative_to(ROOT).as_posix() for p in _LF if b"\r\n" in p.read_bytes()] == []


def _act_like_windows(monkeypatch) -> None:
    """ترجمهٔ پایان خط ویندوز را روی هر دو مسیر نوشتن (حالت متنی و os.linesep) شبیه‌سازی می‌کند."""
    real = os.fdopen

    def fdopen(fd, mode="r", *args, **kwargs):
        if "w" in mode and "b" not in mode:
            kwargs.setdefault("newline", "\r\n")
        return real(fd, mode, *args, **kwargs)

    monkeypatch.setattr(os, "fdopen", fdopen)
    monkeypatch.setattr(os, "linesep", "\r\n")


def test_encyclopedia_save_stays_lf_on_windows(tmp_path: Path, monkeypatch) -> None:
    target = tmp_path / "football_encyclopedia_fa.json"
    monkeypatch.setattr(football_encyclopedia, "ENCYCLOPEDIA_PATH", target)
    _act_like_windows(monkeypatch)

    football_encyclopedia._save_encyclopedia_atomic({"a": [1, 2]})

    assert b"\r\n" not in target.read_bytes()


def test_player_registry_save_stays_lf_on_windows(tmp_path: Path, monkeypatch) -> None:
    target = tmp_path / "player_photos.json"
    monkeypatch.setattr(fetch_player_photos, "REGISTRY_PATH", target)
    _act_like_windows(monkeypatch)

    fetch_player_photos._save_registry([{"name": "a"}])

    assert b"\r\n" not in target.read_bytes()
