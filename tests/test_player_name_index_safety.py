import json

import pytest

from src.xgpedia.editorial import football_encyclopedia as fe


FA_HAALAND = "\u0627\u0631\u0644\u06cc\u0646\u06af \u0647\u0627\u0644\u0646\u062f"
FA_SAKA = "\u0628\u0648\u06a9\u0627\u06cc\u0648 \u0633\u0627\u06a9\u0627"
FA_MBAPPE = "\u06a9\u06cc\u0644\u06cc\u0627\u0646 \u0627\u0645\u0628\u0627\u067e\u0647"
FA_MURILLO = "\u0645\u0648\u0631\u06cc\u0644\u0648"
FA_EVANILSON = "\u0627\u0648\u0627\u0646\u06cc\u0644\u0633\u0648\u0646"
FA_ONE = "\u0628\u0627\u0632\u06cc\u06a9\u0646 \u0627\u0648\u0644"
FA_TWO = "\u0628\u0627\u0632\u06cc\u06a9\u0646 \u062f\u0648\u0645"
FA_FALLBACK = "\u0628\u0627\u0632\u06cc\u06a9\u0646 \u067e\u0634\u062a\u06cc\u0628\u0627\u0646"
FA_UNIQUE = "\u0628\u0627\u0632\u06cc\u06a9\u0646 \u06cc\u06a9\u062a\u0627"


@pytest.fixture(autouse=True)
def clear_encyclopedia_caches():
    fe.clear_encyclopedia_caches()
    yield
    fe.clear_encyclopedia_caches()


def _write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def test_stage2_english_only_records_do_not_enter_persian_index():
    index = fe._player_name_index()

    ambiguous_keys = (
        "beto",
        "neto",
        "andrey santos",
        "davies",
        "patterson",
        "phillips",
        "sanchez",
        "wilson",
        "wright",
    )

    for key in ambiguous_keys:
        assert key not in index, f"English-only/ambiguous key leaked: {key}"


def test_ambiguous_names_do_not_resolve_to_an_arbitrary_player():
    assert fe.resolve_canonical_player_name_fa("Beto") == "Beto"
    assert fe.resolve_canonical_player_name_fa("Neto") == "Neto"
    assert fe.resolve_canonical_player_name_fa("Wilson") == "Wilson"


def test_punctuation_only_key_is_not_indexed():
    index = fe._player_name_index()
    assert "-" not in index


def test_existing_authoritative_glossary_names_are_preserved():
    assert fe.resolve_canonical_player_name_fa("Erling Haaland") == FA_HAALAND
    assert fe.resolve_canonical_player_name_fa("Bukayo Saka") == FA_SAKA
    assert fe.resolve_canonical_player_name_fa("Kylian Mbappe") == FA_MBAPPE
    assert fe.resolve_canonical_player_name_fa("Murillo") == FA_MURILLO
    assert fe.resolve_canonical_player_name_fa("Evanilson") == FA_EVANILSON


def test_ambiguous_glossary_key_is_not_overridden_by_photo_fallback(
    tmp_path, monkeypatch
):
    glossary_path = tmp_path / "glossary.json"
    photos_path = tmp_path / "photos.json"

    _write_json(
        glossary_path,
        {
            "players": [
                {
                    "id": "player-one",
                    "name_en": "First Player",
                    "name_fa": FA_ONE,
                    "aliases": ["shared"],
                },
                {
                    "id": "player-two",
                    "name_en": "Second Player",
                    "name_fa": FA_TWO,
                    "aliases": ["shared"],
                },
            ]
        },
    )

    _write_json(
        photos_path,
        {
            "players": [
                {
                    "id": "fallback-player",
                    "name_en": "Fallback Player",
                    "name_fa": FA_FALLBACK,
                    "aliases": ["shared"],
                }
            ]
        },
    )

    monkeypatch.setattr(fe, "GLOSSARY_PATH", glossary_path)
    monkeypatch.setattr(fe, "PLAYER_PHOTOS_PATH", photos_path)
    fe.clear_encyclopedia_caches()

    assert "shared" not in fe._player_name_index()


def test_ambiguous_photo_registry_key_is_not_first_wins(tmp_path, monkeypatch):
    glossary_path = tmp_path / "glossary.json"
    photos_path = tmp_path / "photos.json"

    _write_json(glossary_path, {"players": []})

    _write_json(
        photos_path,
        {
            "players": [
                {
                    "id": "one",
                    "name_en": "First Player",
                    "name_fa": FA_ONE,
                    "aliases": ["shared"],
                },
                {
                    "id": "two",
                    "name_en": "Second Player",
                    "name_fa": FA_TWO,
                    "aliases": ["shared"],
                },
            ]
        },
    )

    monkeypatch.setattr(fe, "GLOSSARY_PATH", glossary_path)
    monkeypatch.setattr(fe, "PLAYER_PHOTOS_PATH", photos_path)
    fe.clear_encyclopedia_caches()

    assert "shared" not in fe._player_name_index()


def test_unique_photo_registry_fallback_is_preserved(tmp_path, monkeypatch):
    glossary_path = tmp_path / "glossary.json"
    photos_path = tmp_path / "photos.json"

    _write_json(glossary_path, {"players": []})

    _write_json(
        photos_path,
        {
            "players": [
                {
                    "id": "unique-player",
                    "name_en": "Unique Player",
                    "name_fa": FA_UNIQUE,
                    "aliases": ["unique"],
                }
            ]
        },
    )

    monkeypatch.setattr(fe, "GLOSSARY_PATH", glossary_path)
    monkeypatch.setattr(fe, "PLAYER_PHOTOS_PATH", photos_path)
    fe.clear_encyclopedia_caches()

    assert fe._player_name_index()["unique"] == FA_UNIQUE
