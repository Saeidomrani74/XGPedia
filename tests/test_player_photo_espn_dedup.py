import importlib.util
from pathlib import Path
from unittest.mock import call, patch

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "fetch_player_photos.py"


def load_fetcher():
    spec = importlib.util.spec_from_file_location(
        "fetch_player_photos_espn_dedup_test",
        TOOL,
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def athlete_payload(athlete_id="777"):
    return {
        "items": [
            {
                "id": str(athlete_id),
                "displayName": "Test Player",
                "sport": "soccer",
                "uid": f"s:600~a:{athlete_id}",
            }
        ]
    }


def cdn_url(athlete_id="777"):
    return (
        "https://a.espncdn.com/combiner/i?"
        f"img=/i/headshots/soccer/players/full/{athlete_id}.png&w=250&h=250"
    )


def test_search_skips_same_url_after_404_across_normalized_queries():
    mod = load_fetcher()
    known_404 = set()

    with patch.object(
        mod, "_norm_name", return_value="alternate query"
    ), patch.object(
        mod, "_http_get_json", return_value=athlete_payload()
    ) as json_get, patch.object(
        mod, "_http_get_bytes", return_value=(404, b"", "")
    ) as bytes_get:
        result = mod._fetch_from_espn_search(
            "Original Query",
            known_404_urls=known_404,
        )

    assert result is None
    assert json_get.call_count == 2
    assert bytes_get.call_args_list == [call(cdn_url())]
    assert known_404 == {cdn_url()}


def test_search_retries_same_url_after_non_404_failure():
    mod = load_fetcher()
    known_404 = set()

    with patch.object(
        mod, "_norm_name", return_value="alternate query"
    ), patch.object(
        mod, "_http_get_json", return_value=athlete_payload()
    ), patch.object(
        mod,
        "_http_get_bytes",
        side_effect=[
            (0, b"", ""),
            (404, b"", ""),
        ],
    ) as bytes_get:
        result = mod._fetch_from_espn_search(
            "Original Query",
            known_404_urls=known_404,
        )

    assert result is None
    assert bytes_get.call_args_list == [
        call(cdn_url()),
        call(cdn_url()),
    ]
    assert known_404 == {cdn_url()}


def test_fetch_one_player_shares_direct_espn_404_with_search(tmp_path):
    mod = load_fetcher()
    mod.OUT_DIR = tmp_path / "player_photos"

    entry = {
        "id": "test-player",
        "name_en": "Test Player",
        "espn_id": "777",
    }

    with patch.object(
        mod, "_fetch_from_fpl", return_value=None
    ), patch.object(
        mod, "_http_get_bytes", return_value=(404, b"", "")
    ) as bytes_get, patch.object(
        mod, "_http_get_json", return_value=athlete_payload()
    ) as json_get, patch.object(
        mod, "_fetch_from_fotmob", return_value=None
    ), patch.object(
        mod, "_fetch_from_wikipedia_infobox", return_value=None
    ), patch.object(
        mod, "_fetch_from_thesportsdb", return_value=None
    ):
        result = mod.fetch_one_player(
            entry,
            {},
            force=True,
            fast_stage2=False,
        )

    assert result == ("test-player", None, None)
    assert bytes_get.call_args_list == [call(cdn_url())]
    assert json_get.call_count == 1
