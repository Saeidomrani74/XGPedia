import importlib.util
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "fetch_player_photos.py"


def load_fetcher():
    spec = importlib.util.spec_from_file_location(
        "fetch_player_photos_identity_test",
        TOOL,
    )
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def fake_png():
    return b"\x89PNG\r\n\x1a\n" + (b"\x00" * 1500)


def test_title_matching_uses_whole_tokens():
    mod = load_fetcher()

    assert mod._title_matches_player(
        "Jonathan Burkardt", "Jonathan Burkardt"
    )
    assert mod._title_matches_player(
        "Jonathan Burkardt (footballer)", "Jonathan Burkardt"
    )
    assert mod._title_matches_player(
        "David Raya", "David Raya Martin"
    )

    assert not mod._title_matches_player(
        "Jonathan Burr", "Jonathan Burkardt"
    )
    assert not mod._title_matches_player(
        "Burkardt", "Jonathan Burkardt"
    )
    assert not mod._title_matches_player(
        "", "Jonathan Burkardt"
    )


def test_fotmob_skips_wrong_first_suggestion():
    mod = load_fetcher()

    payload = [
        {
            "suggestions": [
                {"type": "player", "id": "100", "name": "Wrong Player"},
                {"type": "team", "id": "200", "name": "Jonathan Burkardt FC"},
                {"type": "player", "id": "300", "name": "Jonathan Burkardt"},
            ]
        }
    ]

    with patch.object(mod, "_http_get_json", return_value=payload), patch.object(
        mod, "_http_get_bytes",
        return_value=(200, fake_png(), "image/png")
    ) as download:
        result = mod._fetch_from_fotmob("Jonathan Burkardt")

    assert result is not None
    assert result[2] == "fotmob_cdn"
    assert "300.png" in download.call_args.args[0]


def test_fotmob_rejects_ambiguous_matching_ids():
    mod = load_fetcher()

    payload = [
        {
            "suggestions": [
                {"type": "player", "id": "300", "name": "Jonathan Burkardt"},
                {"type": "player", "id": "301", "name": "Jonathan Burkardt"},
            ]
        }
    ]

    with patch.object(mod, "_http_get_json", return_value=payload), patch.object(
        mod, "_http_get_bytes"
    ) as download:
        result = mod._fetch_from_fotmob("Jonathan Burkardt")

    assert result is None
    download.assert_not_called()


def test_fotmob_rejects_suggestions_without_names():
    mod = load_fetcher()

    payload = [
        {"suggestions": [{"type": "player", "id": "300"}]}
    ]

    with patch.object(mod, "_http_get_json", return_value=payload), patch.object(
        mod, "_http_get_bytes"
    ) as download:
        result = mod._fetch_from_fotmob("Jonathan Burkardt")

    assert result is None
    download.assert_not_called()


def test_thesportsdb_strict_mode_checks_player_name():
    mod = load_fetcher()

    payload = {
        "player": [
            {
                "idPlayer": "1",
                "strPlayer": "Wrong Player",
                "strSport": "Soccer",
                "strCutout": "https://example.test/wrong.png",
            },
            {
                "idPlayer": "2",
                "strPlayer": "Jonathan Burkardt",
                "strSport": "Soccer",
                "strCutout": "https://example.test/correct.png",
            },
        ]
    }

    assert mod.filter_thesportsdb_soccer_photo(
        payload, "Jonathan Burkardt"
    ) == "https://example.test/correct.png"


def test_thesportsdb_rejects_ambiguous_same_name_players():
    mod = load_fetcher()

    payload = {
        "player": [
            {
                "idPlayer": "2",
                "strPlayer": "Jonathan Burkardt",
                "strSport": "Soccer",
                "strCutout": "https://example.test/one.png",
            },
            {
                "idPlayer": "3",
                "strPlayer": "Jonathan Burkardt",
                "strSport": "Soccer",
                "strCutout": "https://example.test/two.png",
            },
        ]
    }

    assert mod.filter_thesportsdb_soccer_photo(
        payload, "Jonathan Burkardt"
    ) is None


def test_thesportsdb_strict_mode_still_rejects_non_soccer():
    mod = load_fetcher()

    payload = {
        "player": [
            {
                "idPlayer": "1",
                "strPlayer": "Jonathan Burkardt",
                "strSport": "American Football",
                "strCutout": "https://example.test/wrong.png",
            }
        ]
    }

    assert mod.filter_thesportsdb_soccer_photo(
        payload, "Jonathan Burkardt"
    ) is None


def test_thesportsdb_legacy_call_signature_is_preserved():
    mod = load_fetcher()

    payload = {
        "player": [
            {
                "strSport": "Rugby",
                "strCutout": "https://example.test/rugby.png",
            },
            {
                "strSport": "Soccer",
                "strCutout": "https://example.test/soccer.png",
            },
        ]
    }

    assert mod.filter_thesportsdb_soccer_photo(
        payload
    ) == "https://example.test/soccer.png"


def test_espn_search_rejects_unverifiable_candidate_names():
    mod = load_fetcher()

    payload = {
        "items": [
            {
                "id": "277391",
                "sport": "soccer",
                "uid": "s:600~a:277391",
                "image": {
                    "default": "https://example.test/player.png"
                },
            }
        ]
    }

    assert mod.filter_espn_soccer_athlete(
        payload, "Jonathan Burkardt"
    ) == (None, None)


def test_wikipedia_does_not_open_unmatched_english_results():
    mod = load_fetcher()
    requested = []

    def fake_json(url, *, timeout=15, extra_headers=None):
        requested.append(url)

        if "list=search" in url:
            return {
                "query": {
                    "search": [
                        {"title": "Completely Different Footballer"}
                    ]
                }
            }

        if "generator=search" in url:
            return {
                "query": {
                    "pages": {
                        "123": {
                            "index": 1,
                            "title": "Unrelated Player",
                            "thumbnail": {
                                "source": "https://example.test/unrelated.png"
                            },
                            "pageprops": {"wikibase_item": "Q999"},
                        }
                    }
                }
            }

        return {"query": {"pages": {}}}

    with patch.object(
        mod, "WIKI_LANG_QUERIES",
        (("en", "footballer"), ("de", "Fu?ballspieler"))
    ), patch.object(mod, "_http_get_json", side_effect=fake_json), patch.object(
        mod, "_http_get_bytes"
    ) as download:
        result = mod._fetch_from_wikipedia_infobox("Jonathan Burkardt")

    assert result is None
    assert not any("rvprop=content" in url for url in requested)
    download.assert_not_called()


def test_existing_wikipedia_multilanguage_test_contract():
    mod = load_fetcher()
    png = fake_png()

    def fake_json(url, *, timeout=15, extra_headers=None):
        if "en.wikipedia.org" in url and "list=search" in url:
            return {"query": {"search": []}}

        if "de.wikipedia.org" in url and "generator=search" in url:
            return {
                "query": {
                    "pages": {
                        "123": {
                            "index": 1,
                            "title": "Merlin R?hl",
                            "thumbnail": {
                                "source": "https://example.test/rohl.png"
                            },
                            "pageprops": {"wikibase_item": "Q1001"},
                        }
                    }
                }
            }

        return {"query": {"pages": {}}}

    with patch.object(mod, "_http_get_json", side_effect=fake_json), patch.object(
        mod, "_http_get_bytes", return_value=(200, png, "image/png")
    ):
        result = mod._fetch_from_wikipedia_infobox("Merlin R?hl")

    assert result is not None
    assert result[1] == ".png"
    assert result[2] == "wikipedia_de_pageimage"
