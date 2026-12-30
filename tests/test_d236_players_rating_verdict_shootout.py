"""D236: تحلیل کارت نمرات (پرامپت LLM و متن جایگزین) برندهٔ پنالتی را می‌گوید."""
from __future__ import annotations

import pytest

from src.xgpedia.editorial import llm_provider
from src.xgpedia.providers import players_rating_free as pr


def _item(home_so=None, away_so=None) -> dict:
    home = {"name": "آرسنال", "xi": [{"name": "ساکا", "rating": 8.1}]}
    away = {"name": "چلسی", "xi": [{"name": "پالمر", "rating": 7.4}]}
    if home_so is not None:
        home["shootout"] = home_so
    if away_so is not None:
        away["shootout"] = away_so
    return {"home": home, "away": away, "homeGoals": 1, "awayGoals": 1, "competition": "جام"}


def _body(item: dict) -> str:
    return pr.enrich_players_rating_match(item, fetch_network=False)["verdict"]["body"]


def _prompt(monkeypatch: pytest.MonkeyPatch, item: dict) -> str:
    seen: list[str] = []
    monkeypatch.setattr(llm_provider, "generate_text", lambda prompt, **kw: seen.append(prompt) or "")
    pr.enrich_players_rating_match(item, fetch_network=True)
    return seen[0]


@pytest.mark.parametrize(("so", "line"), [
    ((4, 3), "آرسنال در ضربات پنالتی 4 بر 3 برنده شد"),
    ((3, 5), "چلسی در ضربات پنالتی 5 بر 3 برنده شد"),
])
def test_fallback_and_prompt_name_the_winner(monkeypatch: pytest.MonkeyPatch, so, line: str) -> None:
    assert _body(_item(*so)).endswith(f" {line}.")
    assert line in _prompt(monkeypatch, _item(*so))


@pytest.mark.parametrize("so", [(None, None), (4, None), (None, 3), (4, 4)])
def test_without_valid_shootout_text_is_unchanged(monkeypatch: pytest.MonkeyPatch, so) -> None:
    assert _body(_item(*so)) == (
        "در تقابل آرسنال و چلسی با نتیجه 1-1، ساکا با نمره 8.1 بالاترین اثرگذاری فنی را در زمین ثبت کرد."
    )
    assert "پنالتی" not in _prompt(monkeypatch, _item(*so))
