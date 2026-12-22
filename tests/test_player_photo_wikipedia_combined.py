import importlib.util
from pathlib import Path
from unittest.mock import call, patch

import pytest


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "fetch_player_photos.py"


def load_fetcher():
    spec = importlib.util.spec_from_file_location(
        "fetch_player_photos_wikipedia_combined_test",
        TOOL,
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_png():
    return b"\x89PNG\r\n\x1a\n" + (b"\x00" * 1500)


def combined_response(*, search_hits=None, pages=None):
    return {
        "query": {
            "search": search_hits if search_hits is not None else [],
            "pages": pages if pages is not None else {},
        }
    }


def make_page(
    *,
    title="Test Player",
    revision="No infobox image",
    thumbnail=None,
    qid="Q123",
):
    page = {
        "index": 1,
        "title": title,
        "pageprops": {"wikibase_item": qid},
    }
    if revision is not None:
        page["revisions"] = [{"*": revision}]
    if thumbnail:
        page["thumbnail"] = {"source": thumbnail}
    return page


def test_combined_request_replaces_english_search_and_pageimage_calls():
    mod = load_fetcher()
    png = fake_png()
    payload = combined_response(
        search_hits=[{"title": "Test Player"}],
        pages={
            "1": make_page(
                revision=None,
                thumbnail="https://example.test/player.png"
            )
        },
    )

    with patch.object(
        mod, "_http_get_json", return_value=payload
    ) as json_get, patch.object(
        mod, "_http_get_bytes", return_value=(200, png, "image/png")
    ) as bytes_get:
        result = mod._fetch_from_wikipedia_infobox("Test Player")

    assert result == (png, ".png", "wikipedia_en_pageimage")
    assert json_get.call_count == 2

    request_urls = [item.args[0] for item in json_get.call_args_list]

    assert "list=search" in request_urls[0]
    assert "generator=search" in request_urls[0]
    assert "prop=pageimages%7Cpageprops" in request_urls[0]
    assert "rvprop=content" not in request_urls[0]

    # Only the identity-matched list result gets a separate revision lookup.
    assert "rvprop=content" in request_urls[1]
    assert "generator=search" not in request_urls[1]
    bytes_get.assert_called_once_with(
        "https://example.test/player.png"
    )


def test_missing_pages_section_runs_legacy_english_pageimage_sequence():
    mod = load_fetcher()
    png = fake_png()
    requested = []

    def fake_json(url, *, timeout=15, extra_headers=None):
        requested.append(url)

        # Combined response is incomplete: search exists, pages is absent.
        if "list=search" in url and "generator=search" in url:
            return {
                "query": {
                    "search": [{"title": "Test Player"}]
                }
            }

        # Legacy list search.
        if "list=search" in url:
            return {"query": {"search": []}}

        # Legacy English PageImages search.
        if "generator=search" in url:
            return {
                "query": {
                    "pages": {
                        "1": make_page(
                            thumbnail="https://example.test/player.png"
                        )
                    }
                }
            }

        raise AssertionError(f"Unexpected API request: {url}")

    with patch.object(
        mod, "_http_get_json", side_effect=fake_json
    ) as json_get, patch.object(
        mod, "_http_get_bytes", return_value=(200, png, "image/png")
    ) as bytes_get:
        result = mod._fetch_from_wikipedia_infobox("Test Player")

    assert result == (png, ".png", "wikipedia_en_pageimage")
    assert json_get.call_count == 3

    assert "list=search" in requested[0]
    assert "generator=search" in requested[0]

    assert "list=search" in requested[1]
    assert "generator=search" not in requested[1]

    assert "generator=search" in requested[2]
    assert "list=search" not in requested[2]

    bytes_get.assert_called_once_with(
        "https://example.test/player.png"
    )


@pytest.mark.parametrize(
    "mismatch_kind",
    ["list_only", "generator_only"],
)
def test_combined_search_result_mismatch_uses_legacy_sequence(
    mismatch_kind,
):
    mod = load_fetcher()
    png = fake_png()
    requested = []

    if mismatch_kind == "list_only":
        combined = combined_response(
            search_hits=[{"title": "Test Player"}],
            pages={
                "1": make_page(
                    title="Unrelated Player",
                    thumbnail="https://example.test/unrelated.png",
                )
            },
        )
    else:
        combined = combined_response(
            search_hits=[],
            pages={
                "1": make_page(
                    title="Test Player",
                    thumbnail="https://example.test/player.png",
                )
            },
        )

    def fake_json(url, *, timeout=15, extra_headers=None):
        requested.append(url)

        if "list=search" in url and "generator=search" in url:
            return combined

        if "prop=revisions" in url:
            return {
                "query": {
                    "pages": {
                        "1": {
                            "revisions": [{"*": "No infobox image"}]
                        }
                    }
                }
            }

        if "list=search" in url:
            hits = (
                [{"title": "Test Player"}]
                if mismatch_kind == "list_only"
                else []
            )
            return {"query": {"search": hits}}

        if "generator=search" in url:
            return {
                "query": {
                    "pages": {
                        "1": make_page(
                            thumbnail="https://example.test/player.png"
                        )
                    }
                }
            }

        raise AssertionError(f"Unexpected API request: {url}")

    with patch.object(
        mod, "_http_get_json", side_effect=fake_json
    ) as json_get, patch.object(
        mod, "_http_get_bytes", return_value=(200, png, "image/png")
    ) as bytes_get:
        result = mod._fetch_from_wikipedia_infobox("Test Player")

    assert result == (png, ".png", "wikipedia_en_pageimage")

    expected_calls = 4 if mismatch_kind == "list_only" else 3
    assert json_get.call_count == expected_calls

    assert "list=search" in requested[0]
    assert "generator=search" in requested[0]

    assert "list=search" in requested[1]
    assert "generator=search" not in requested[1]

    if mismatch_kind == "list_only":
        assert "prop=revisions" in requested[2]
        assert "generator=search" in requested[3]
    else:
        assert "generator=search" in requested[2]

    bytes_get.assert_called_once_with(
        "https://example.test/player.png"
    )


def test_combined_api_error_runs_original_legacy_sequence():
    mod = load_fetcher()
    png = fake_png()
    requested = []

    def fake_json(url, *, timeout=15, extra_headers=None):
        requested.append(url)

        if "list=search" in url and "generator=search" in url:
            return {"error": {"code": "cirrussearch-too-busy-error"}}

        if "list=search" in url:
            return {
                "query": {
                    "search": [{"title": "Test Player"}]
                }
            }

        if "prop=revisions" in url:
            return {
                "query": {
                    "pages": {
                        "1": {
                            "revisions": [{"*": "No infobox image"}]
                        }
                    }
                }
            }

        if "generator=search" in url:
            return {
                "query": {
                    "pages": {
                        "1": make_page(
                            thumbnail="https://example.test/player.png"
                        )
                    }
                }
            }

        raise AssertionError(f"Unexpected API request: {url}")

    with patch.object(
        mod, "_http_get_json", side_effect=fake_json
    ), patch.object(
        mod, "_http_get_bytes", return_value=(200, png, "image/png")
    ):
        result = mod._fetch_from_wikipedia_infobox("Test Player")

    assert result == (png, ".png", "wikipedia_en_pageimage")
    assert len(requested) == 4
    assert "list=search" in requested[0]
    assert "generator=search" in requested[0]
    assert "list=search" in requested[1]
    assert "generator=search" not in requested[1]
    assert "prop=revisions" in requested[2]
    assert "generator=search" in requested[3]


@pytest.mark.parametrize("generator_page_present", [True, False])
def test_missing_combined_revision_uses_targeted_legacy_revision_fallback(
    generator_page_present,
):
    mod = load_fetcher()
    png = fake_png()
    requested = []

    pages = (
        {
            "1": make_page(
                revision=None,
                thumbnail=None,
            )
        }
        if generator_page_present else {}
    )
    combined = combined_response(
        search_hits=[{"title": "Test Player"}],
        pages=pages,
    )

    def fake_json(url, *, timeout=15, extra_headers=None):
        requested.append(url)

        if "list=search" in url and "generator=search" in url:
            return combined

        if "prop=revisions" in url:
            return {
                "query": {
                    "pages": {
                        "1": {
                            "revisions": [{
                                "*": "| image = [[File:Test Player.jpg|220px]]\n"
                            }]
                        }
                    }
                }
            }

        if "prop=imageinfo" in url:
            return {
                "query": {
                    "pages": {
                        "1": {
                            "imageinfo": [{
                                "thumburl": "https://example.test/player.jpg"
                            }]
                        }
                    }
                }
            }

        # Legacy fallback after the combined response has no matching page.
        if "list=search" in url:
            return {"query": {"search": []}}

        if "generator=search" in url:
            return {
                "query": {
                    "pages": {
                        "1": make_page(
                            thumbnail="https://example.test/player.png"
                        )
                    }
                }
            }

        raise AssertionError(f"Unexpected API request: {url}")

    with patch.object(
        mod, "_http_get_json", side_effect=fake_json
    ), patch.object(
        mod, "_http_get_bytes", return_value=(200, png, "image/png")
    ) as bytes_get:
        result = mod._fetch_from_wikipedia_infobox("Test Player")

    assert len(requested) == 3
    assert "list=search" in requested[0]
    assert "generator=search" in requested[0]

    if generator_page_present:
        assert result == (png, ".png", "wikipedia_infobox")
        assert "prop=revisions" in requested[1]
        assert "prop=imageinfo" in requested[2]
        bytes_get.assert_called_once_with(
            "https://example.test/player.jpg"
        )
    else:
        assert result == (png, ".png", "wikipedia_en_pageimage")
        assert "list=search" in requested[1]
        assert "generator=search" not in requested[1]
        assert "generator=search" in requested[2]
        bytes_get.assert_called_once_with(
            "https://example.test/player.png"
        )


def test_combined_response_preserves_qid_for_wikidata_fallback():
    mod = load_fetcher()
    expected = (fake_png(), ".png", "wikidata_p18")
    payload = combined_response(
        search_hits=[{"title": "Test Player"}],
        pages={
            "1": make_page(
                revision=None,
                thumbnail=None,
                qid="Q98765",
            )
        },
    )

    def fake_json(url, *, timeout=15, extra_headers=None):
        if "list=search" in url:
            return payload
        return {"query": {"pages": {}}}

    with patch.object(
        mod, "_http_get_json", side_effect=fake_json
    ) as json_get, patch.object(
        mod, "_fetch_from_wikidata_p18", return_value=expected
    ) as wikidata:
        result = mod._fetch_from_wikipedia_infobox("Test Player")

    assert result == expected
    wikidata.assert_called_once_with("Q98765")
    assert json_get.call_count == 8

    request_urls = [item.args[0] for item in json_get.call_args_list]
    assert "list=search" in request_urls[0]
    assert "rvprop=content" in request_urls[1]
    assert all(
        "generator=search" in url
        for url in request_urls[2:]
    )


def test_fast_mode_keeps_existing_english_and_native_language_sequence():
    mod = load_fetcher()
    png = fake_png()
    requested = []

    def fake_json(url, *, timeout=15, extra_headers=None):
        requested.append(url)

        if "en.wikipedia.org" in url:
            return {"query": {"pages": {}}}

        if "es.wikipedia.org" in url:
            return {
                "query": {
                    "pages": {
                        "1": make_page(
                            thumbnail="https://example.test/es-player.png"
                        )
                    }
                }
            }

        raise AssertionError(f"Unexpected API request: {url}")

    with patch.object(
        mod, "_http_get_json", side_effect=fake_json
    ) as json_get, patch.object(
        mod, "_http_get_bytes", return_value=(200, png, "image/png")
    ):
        result = mod._fetch_from_wikipedia_infobox(
            "Test Player",
            fast=True,
            league="esp.1",
        )

    assert result == (png, ".png", "wikipedia_es_pageimage")
    assert json_get.call_count == 2
    assert "en.wikipedia.org" in requested[0]
    assert "es.wikipedia.org" in requested[1]
    assert all("generator=search" in url for url in requested)
    assert all("list=search" not in url for url in requested)
