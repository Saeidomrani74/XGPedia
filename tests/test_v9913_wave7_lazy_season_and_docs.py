"""تست‌های رگرسیون موج ۷ (فصل پویای تنبل در config.py و همگام‌سازی نسخه و اسناد v0.99.13)."""
from __future__ import annotations

from datetime import date

from src.xgpedia import config


def test_wave7_lazy_season_rolls_over_on_aug_1(monkeypatch):
    """O5: محاسبهٔ فصل باید بدون نیاز به ری‌استارت در ۱ اوت به فصل جدید برود."""
    monkeypatch.delenv("XGPEDIA_SEASON_START", raising=False)
    assert config.get_current_season_start(date(2026, 7, 31)) == 2025
    assert config.get_current_season_start(date(2026, 8, 1)) == 2026
    assert config.current_season_label(config.get_current_season_start(date(2026, 8, 1))) == "26/27"


def test_wave7_lazy_season_respects_env_override_and_rejects_invalid(monkeypatch):
    """O5: متغیر محیطی معتبر باید اعمال شود و مقدار نامعتبر به محاسبهٔ خودکار برگردد."""
    monkeypatch.setenv("XGPEDIA_SEASON_START", "2027")
    assert config.get_current_season_start(date(2026, 5, 1)) == 2027
    assert config.current_season_label() == "27/28"

    monkeypatch.setenv("XGPEDIA_SEASON_START", "bad_year")
    assert config.get_current_season_start(date(2026, 9, 10)) == 2026


def test_wave7_version_and_docs_synced_to_v09913():
    """O1: نسخهٔ pyproject.toml، سند Bible و چنج‌لاگ باید با v0.99.13 همگام باشند."""
    pp = (config.ROOT / "pyproject.toml").read_text(encoding="utf-8")
    pb = (config.ROOT / "PROJECT_BIBLE_AND_ROADMAP.md").read_text(encoding="utf-8")
    ch = (config.ROOT / "docs/CHANGELOG_v0.84_to_v0.99.13_FA.md").read_text(encoding="utf-8")
    assert 'version = "0.99.13"' in pp
    assert "v0.99.13" in pb
    assert "v0.99.13" in ch
