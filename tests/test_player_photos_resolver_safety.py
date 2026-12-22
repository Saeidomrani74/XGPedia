import json

import pytest

from src.xgpedia.providers import player_photos_offline as ppo


FA_RAYA = "\u062f\u0627\u0648\u06cc\u062f \u0631\u0627\u06cc\u0627"
FA_FODEN = "\u0641\u06cc\u0644 \u0641\u0648\u062f\u0646"
FA_MURILLO = "\u0645\u0648\u0631\u06cc\u0644\u0648"
FA_EVANILSON = "\u0627\u0648\u0627\u0646\u06cc\u0644\u0633\u0648\u0646"


@pytest.fixture(autouse=True)
def clear_photo_caches(monkeypatch):
    ppo.clear_player_photo_cache()
    yield
    ppo.clear_player_photo_cache()


def _record(
    player_id,
    name_en,
    name_fa=None,
    aliases=None,
    stage=2,
):
    return {
        "id": player_id,
        "name_en": name_en,
        "name_fa": name_fa if name_fa is not None else name_en,
        "aliases": aliases or [],
        "stage": stage,
        "file": f"missing-parent/{player_id}.png",
    }


def _install_registry(tmp_path, monkeypatch):
    photo_dir = tmp_path / "photos"
    photo_dir.mkdir()

    entries = [
        # Exact ID must beat another player's alias.
        _record("beto", "Beto"),
        _record(
            "norberto-bercique-gomes-betuncal",
            "Norberto Bercique Gomes Betuncal",
            aliases=["Beto"],
        ),
        _record("neto", "Neto"),
        _record(
            "pedro-lomba-neto",
            "Pedro Lomba Neto",
            aliases=["Neto"],
        ),

        # Exact full name must beat another player's alias.
        _record("andrey-santos", "Andrey Santos"),
        _record(
            "andrey-nascimento-dos-santos",
            "Andrey Nascimento dos Santos",
            aliases=["Andrey Santos"],
        ),
        _record(
            "murillo-nfo",
            "Murillo",
            FA_MURILLO,
            stage=1,
        ),
        _record(
            "murillo-costa-dos-santos",
            "Murillo Costa dos Santos",
            aliases=["Murillo"],
        ),
        _record(
            "evanilson-bou",
            "Evanilson",
            FA_EVANILSON,
            stage=1,
        ),
        _record(
            "francisco-evanilson-de-lima-barbosa",
            "Francisco Evanilson de Lima Barbosa",
            aliases=["Evanilson"],
        ),

        # Ambiguous surnames.
        _record("callum-wilson", "Callum Wilson"),
        _record("ben-wilson", "Ben Wilson"),
        _record("harry-wilson", "Harry Wilson"),
        _record("dillon-phillips", "Dillon Phillips"),
        _record("kalvin-phillips", "Kalvin Phillips"),
        _record("ashley-phillips", "Ashley Phillips"),

        # Unique surname and alias.
        _record("phil-foden", "Phil Foden", FA_FODEN),
        _record(
            "unique-player",
            "Unique Player",
            aliases=["Unique Alias"],
        ),

        # Ambiguous alias.
        _record(
            "alias-player-one",
            "Alias Player One",
            aliases=["Shared Alias"],
        ),
        _record(
            "alias-player-two",
            "Alias Player Two",
            aliases=["Shared Alias"],
        ),

        # Persian full-name lookup.
        _record(
            "raya-ars",
            "David Raya Martin",
            FA_RAYA,
            stage=1,
        ),
    ]

    for entry in entries:
        filename = f"{entry['id']}.png"
        (photo_dir / filename).write_bytes(
            b"\x89PNG\r\n\x1a\n" + (b"\x00" * 400)
        )

    # These files must not bypass ambiguity checks.
    for filename in (
        "wilson.png",
        "phillips.png",
        "shared-alias.png",
        "-.png",
        "unknown-player.png",
    ):
        (photo_dir / filename).write_bytes(
            b"\x89PNG\r\n\x1a\n" + (b"\x00" * 400)
        )

    registry = tmp_path / "player_photos.json"
    registry.write_text(
        json.dumps({"players": entries}, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )

    monkeypatch.setattr(ppo, "PLAYER_PHOTOS_REGISTRY", registry)
    monkeypatch.setattr(ppo, "PLAYER_PHOTOS_DIR", photo_dir)
    ppo.clear_player_photo_cache()

    return entries, photo_dir


def _resolved_name(query):
    path = ppo.resolve_player_photo_path(query)
    return path.name if path else None


def test_exact_ids_precede_other_players_aliases(tmp_path, monkeypatch):
    _install_registry(tmp_path, monkeypatch)

    assert _resolved_name("beto") == "beto.png"
    assert _resolved_name("Beto") == "beto.png"
    assert _resolved_name("neto") == "neto.png"
    assert _resolved_name("Neto") == "neto.png"


def test_full_names_precede_other_players_aliases(tmp_path, monkeypatch):
    _install_registry(tmp_path, monkeypatch)

    assert _resolved_name("Andrey Santos") == "andrey-santos.png"
    assert _resolved_name("Murillo") == "murillo-nfo.png"
    assert _resolved_name("Evanilson") == "evanilson-bou.png"


def test_ambiguous_surnames_do_not_use_guessed_files(tmp_path, monkeypatch):
    _install_registry(tmp_path, monkeypatch)

    assert _resolved_name("Wilson") is None
    assert _resolved_name("Phillips") is None


def test_ambiguous_alias_does_not_use_guessed_file(tmp_path, monkeypatch):
    _install_registry(tmp_path, monkeypatch)

    assert _resolved_name("Shared Alias") is None


def test_unique_alias_and_surname_are_preserved(tmp_path, monkeypatch):
    _install_registry(tmp_path, monkeypatch)

    assert _resolved_name("Unique Alias") == "unique-player.png"
    assert _resolved_name("Foden") == "phil-foden.png"


def test_persian_full_name_lookup_is_preserved(tmp_path, monkeypatch):
    _install_registry(tmp_path, monkeypatch)

    assert _resolved_name(FA_RAYA) == "raya-ars.png"


def test_unknown_file_fallback_and_invalid_punctuation(tmp_path, monkeypatch):
    _install_registry(tmp_path, monkeypatch)

    assert _resolved_name("unknown-player") == "unknown-player.png"
    assert _resolved_name("-") is None


def test_data_uri_api_alias_and_cache_clear(tmp_path, monkeypatch):
    _install_registry(tmp_path, monkeypatch)

    assert ppo.get_player_photo_data_uri is ppo.player_photo_data_uri

    uri = ppo.player_photo_data_uri("Beto")
    assert uri and uri.startswith("data:image/png;base64,")

    path = ppo.resolve_player_photo_path("Beto")
    assert path is not None
    path.unlink()

    # Cached Data URI remains available until explicitly cleared.
    assert ppo.player_photo_data_uri("Beto") == uri

    ppo.clear_player_photo_cache()
    assert ppo.player_photo_data_uri("Beto") is None


def test_coverage_statistics_and_all_registry_ids_remain_usable(
    tmp_path, monkeypatch
):
    entries, _ = _install_registry(tmp_path, monkeypatch)

    stats = ppo.player_photos_coverage_stats()

    assert stats["total"] == len(entries)
    assert stats["downloaded"] == len(entries)
    assert stats["stage1_total"] == 3
    assert stats["stage1_downloaded"] == 3
