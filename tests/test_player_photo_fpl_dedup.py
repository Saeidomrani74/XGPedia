import importlib.util
from pathlib import Path
from unittest.mock import call, patch


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "fetch_player_photos.py"


def load_fetcher():
    spec = importlib.util.spec_from_file_location(
        "fetch_player_photos_fpl_dedup_test",
        TOOL,
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_fpl_fallback_skips_attempted_code_and_keeps_alternates():
    mod = load_fetcher()
    expected = (b"verified-image", ".png", "fpl_cutout")
    index = {"test player::AVL": [111, 222, 333]}

    with patch.object(
        mod,
        "_download_fpl_code",
        side_effect=[None, expected],
    ) as download:
        result = mod._fetch_from_fpl(
            "Test Player",
            index,
            team="AVL",
            exclude_codes={111},
        )

    assert result == expected
    assert download.call_args_list == [call(222), call(333)]


def test_fpl_fallback_returns_none_when_every_candidate_was_attempted():
    mod = load_fetcher()
    index = {"test player::AVL": [111, 222]}

    with patch.object(mod, "_download_fpl_code") as download:
        result = mod._fetch_from_fpl(
            "Test Player",
            index,
            team="AVL",
            exclude_codes={111, 222},
        )

    assert result is None
    download.assert_not_called()


def test_fpl_fallback_without_exclusions_preserves_legacy_order():
    mod = load_fetcher()
    expected = (b"verified-image", ".png", "fpl_cutout")
    index = {"test player::AVL": [111, 222, 333]}

    with patch.object(
        mod,
        "_download_fpl_code",
        side_effect=[None, None, expected],
    ) as download:
        result = mod._fetch_from_fpl(
            "Test Player",
            index,
            team="AVL",
        )

    assert result == expected
    assert download.call_args_list == [
        call(111),
        call(222),
        call(333),
    ]


def test_fetch_one_player_does_not_download_direct_fpl_code_twice(tmp_path):
    mod = load_fetcher()
    mod.OUT_DIR = tmp_path / "player_photos"

    expected_data = b"\x89PNG\r\n\x1a\nverified-image-data"
    expected_result = (expected_data, ".png", "fpl_cutout")

    entry = {
        "id": "test-player",
        "name_en": "Test Player",
        "team": "AVL",
        "fpl_code": 111,
    }
    index = {
        "test player::AVL": [111, 222],
    }

    with patch.object(
        mod,
        "_download_fpl_code",
        side_effect=[None, expected_result],
    ) as download, patch.object(
        mod, "_fetch_from_espn_search"
    ) as espn_search, patch.object(
        mod, "_fetch_from_fotmob"
    ) as fotmob, patch.object(
        mod, "_fetch_from_wikipedia_infobox"
    ) as wikipedia, patch.object(
        mod, "_fetch_from_thesportsdb"
    ) as thesportsdb:
        result = mod.fetch_one_player(
            entry,
            index,
            force=True,
            fast_stage2=False,
        )

    assert result == (
        "test-player",
        "brand/player_photos/test-player.png",
        "fpl_cutout",
    )

    # Direct attempt uses 111; fallback must skip 111 and try 222 only.
    assert download.call_args_list == [call(111), call(222)]

    espn_search.assert_not_called()
    fotmob.assert_not_called()
    wikipedia.assert_not_called()
    thesportsdb.assert_not_called()

    saved = mod.OUT_DIR / "test-player.png"
    assert saved.is_file()
    assert saved.read_bytes() == expected_data
