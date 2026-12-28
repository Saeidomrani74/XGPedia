"""DATA-07 — همهٔ باشگاه‌های فصل ۲۰۲۶–۲۷ چهار لیگ در هر چهار رجیستری هستند."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.xgpedia.config import canonical_team_name, team_name_fa

ROOT = Path(__file__).resolve().parents[1]
NEW = {
    # نام canonical: (کد، نام فارسی، املاهای منابع)
    "Hamburger SV": ("HSV", "هامبورگ", ["Hamburg", "Hamburger SV"]),
    "FC Koln": ("KOE", "کلن", ["1. FC Köln", "1. FC Koeln", "FC Koln", "FC Cologne"]),
    "Schalke 04": ("S04", "شالکه", ["FC Schalke 04", "Schalke"]),
    "SV Elversberg": ("ELV", "الورسبرگ", ["Elversberg", "SV 07 Elversberg"]),
    "SC Paderborn": ("PAD", "پادربورن", ["SC Paderborn 07", "Paderborn"]),
    "Deportivo La Coruna": ("DEP", "دپورتیوو لاکرونیا", ["Deportivo A Coruña", "La Coruna", "RC Deportivo de La Coruña"]),
    "Elche": ("ELC", "الچه", ["Elche CF"]),
    "Levante": ("LVT", "لوانته", ["Levante UD"]),
    "Malaga": ("MCF", "مالاگا", ["Málaga CF", "Málaga"]),
    "Racing Santander": ("RAC", "راسینگ سانتاندر", ["Racing de Santander", "Real Racing Club", "Santander"]),
    "Frosinone": ("FRO", "فروزینونه", ["Frosinone Calcio"]),
    "Sassuolo": ("SAS", "ساسولو", ["US Sassuolo Calcio", "US Sassuolo"]),
    "Paris FC": ("PFC", "پاریس اف‌سی", ["Paris FC"]),
    "Lorient": ("LOR", "لوریان", ["FC Lorient"]),
    "Troyes": ("TRO", "تروا", ["ESTAC Troyes", "ES Troyes AC"]),
    "Le Mans": ("LMS", "لومان", ["Le Mans FC"]),
}


def _teams(name):
    return json.loads((ROOT / "config" / f"{name}.json").read_text(encoding="utf-8"))["teams"]


@pytest.mark.parametrize("canonical", list(NEW))
def test_club_is_registered_everywhere(canonical):
    code, name_fa, spellings = NEW[canonical]
    assert _teams("team_identities")[canonical]["code"] == code
    assert _teams("team_mapping")[canonical]["name_fa"] == name_fa
    assert _teams("team_venues")[canonical]["stadium_fa"]
    assert [g["name_en"] for g in _teams("glossary_fa") if g["id"] == code] == [canonical]
    for raw in spellings:
        assert canonical_team_name(raw) == canonical, raw
        assert team_name_fa(raw) == name_fa, raw


@pytest.mark.parametrize(
    "raw,expected",
    [("PSG", "Paris Saint-Germain"), ("Paris Saint-Germain", "Paris Saint-Germain"), ("RC Lens", "Lens"),
     ("Deportivo Alaves", "Alaves"), ("Bayer Leverkusen", "Bayer Leverkusen"), ("Real Sociedad", "Real Sociedad")],
)
def test_existing_clubs_are_not_captured_by_new_aliases(raw, expected):
    assert canonical_team_name(raw) == expected
