import hashlib
import importlib.util
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "fetch_player_photos.py"


def load_fetcher():
    spec = importlib.util.spec_from_file_location(
        "fetch_player_photos_thesportsdb_api_test",
        TOOL,
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_png():
    return b"\x89PNG\r\n\x1a\n" + (b"\x00" * 1500)


def soccer_payload(name="Test Player"):
    return {
        "player": [{
            "idPlayer": "98765",
            "strPlayer": name,
            "strSport": "Soccer",
            "strCutout": "https://example.test/player.png",
        }]
    }


def test_thesportsdb_uses_key_123_and_preserves_soccer_filter():
    mod = load_fetcher()
    png = fake_png()
    mod.THESPORTSDB_APPROVED_IMAGE_SHA256_BY_URL = {
        "https://example.test/player.png": hashlib.sha256(png).hexdigest(),
    }

    with patch.object(
        mod, "_http_get_json", return_value=soccer_payload()
    ) as json_get, patch.object(
        mod, "_http_get_bytes", return_value=(200, png, "image/png")
    ) as download:
        result = mod._fetch_from_thesportsdb("Test Player")

    assert result == (png, ".png", "thesportsdb_soccer")
    url = json_get.call_args.args[0]
    assert "/api/v1/json/123/searchplayers.php" in url
    assert "/api/v1/json/3/" not in url
    assert parse_qs(urlparse(url).query)["p"] == ["Test Player"]
    download.assert_called_once_with("https://example.test/player.png")


def test_thesportsdb_preserves_ascii_fallback_with_key_123():
    mod = load_fetcher()
    png = fake_png()
    mod.THESPORTSDB_APPROVED_IMAGE_SHA256_BY_URL = {
        "https://example.test/player.png": hashlib.sha256(png).hexdigest(),
    }
    accented_name = "\u00c1lvaro Nu\u00f1ez"

    with patch.object(
        mod,
        "_http_get_json",
        side_effect=[None, soccer_payload("Alvaro Nunez")],
    ) as json_get, patch.object(
        mod, "_http_get_bytes", return_value=(200, png, "image/png")
    ):
        result = mod._fetch_from_thesportsdb(accented_name)

    assert result == (png, ".png", "thesportsdb_soccer")
    assert json_get.call_count == 2

    queries = [
        parse_qs(urlparse(c.args[0]).query)["p"][0]
        for c in json_get.call_args_list
    ]
    assert queries == [accented_name, "alvaro nunez"]
    assert all(
        "/api/v1/json/123/searchplayers.php" in c.args[0]
        for c in json_get.call_args_list
    )


def test_thesportsdb_blocks_unapproved_image_before_download():
    mod = load_fetcher()

    with patch.object(
        mod, "_http_get_json", return_value=soccer_payload()
    ) as json_get, patch.object(
        mod, "_http_get_bytes"
    ) as image_get:
        result = mod._fetch_from_thesportsdb("Test Player")

    assert result is None
    json_get.assert_called_once()
    image_get.assert_not_called()


def test_thesportsdb_rejects_changed_bytes_for_approved_url():
    mod = load_fetcher()
    png = fake_png()

    mod.THESPORTSDB_APPROVED_IMAGE_SHA256_BY_URL = {
        "https://example.test/player.png": "0" * 64,
    }

    with patch.object(
        mod, "_http_get_json", return_value=soccer_payload()
    ), patch.object(
        mod, "_http_get_bytes",
        return_value=(200, png, "image/png"),
    ) as image_get:
        result = mod._fetch_from_thesportsdb("Test Player")

    assert result is None
    image_get.assert_called_once_with("https://example.test/player.png")


def test_thesportsdb_403_returns_none_without_image_download():
    mod = load_fetcher()

    with patch.object(
        mod, "_http_get_bytes", return_value=(403, b"", "")
    ) as http_get:
        result = mod._fetch_from_thesportsdb("Test Player")

    assert result is None
    http_get.assert_called_once()
    assert "/api/v1/json/123/searchplayers.php" in http_get.call_args.args[0]
