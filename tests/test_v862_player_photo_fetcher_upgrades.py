"""تست‌های آفلاین ارتقای دانلودر عکس بازیکنان (v0.86.2–v0.86.5): FPL+Club، ESPN Soccer Search & Match Rosters، Understat، ویکی بومی/P18 و ادغام رجیستری."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def _load_fetcher():
    tool_path = ROOT / "tools" / "fetch_player_photos.py"
    spec = importlib.util.spec_from_file_location("fetch_player_photos_v865", tool_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_v862_fpl_club_aware_index_and_photo_stem():
    mod = _load_fetcher()
    payload = {
        "teams": [{"id": 11, "short_name": "LIV"}, {"id": 8, "short_name": "EVE"}],
        "elements": [
            {
                "first_name": "Dominik",
                "second_name": "Szoboszlai",
                "web_name": "Szoboszlai",
                "team": 11,
                "code": 424876,
                "photo": "424876.jpg",
            },
            {
                "first_name": "Merlin",
                "second_name": "Röhl",
                "web_name": "Röhl",
                "team": 8,
                "code": 510001,
                "photo": "510002.jpg",
            },
        ],
    }
    idx = mod.build_fpl_photo_index_from_payload(payload)
    assert mod._lookup_fpl_codes("Dominik Szoboszlai", "LIV", idx) == [424876]
    assert mod._lookup_fpl_codes("Merlin Röhl", "EVE", idx) == [510001, 510002]
    assert mod._lookup_fpl_codes("Dominik Szoboszlai", "LIV", {"dominik szoboszlai": 424876}) == [424876]


def test_v862_espn_soccer_only_filter_and_infobox_wikilink():
    mod = _load_fetcher()
    nfl_payload = {
        "items": [
            {"id": "999", "displayName": "Jonathan Burkardt", "sport": "football", "uid": "s:20~a:999"},
        ]
    }
    assert mod.filter_espn_soccer_athlete(nfl_payload, "Jonathan Burkardt") == (None, None)

    soccer_payload = {
        "results": [
            {
                "contents": [
                    {
                        "id": "277391",
                        "displayName": "Jonathan Burkardt",
                        "sport": "soccer",
                        "uid": "s:600~a:277391",
                        "image": {"default": "https://a.espncdn.com/i/headshots/soccer/players/full/277391.png"},
                    }
                ]
            }
        ]
    }
    aid, img = mod.filter_espn_soccer_athlete(soccer_payload, "Jonathan Burkardt")
    assert aid == "277391"
    assert img == "https://a.espncdn.com/i/headshots/soccer/players/full/277391.png"

    wt = "| image = [[File:Dominik Szoboszlai 2024.jpg|220px]]\n"
    assert mod.parse_wikipedia_infobox_image(wt) == "Dominik Szoboszlai 2024.jpg"


def test_v862_wikipedia_multilang_pageimages_and_wikidata_p18_fallback():
    mod = _load_fetcher()
    fake_png = b"\x89PNG\r\n\x1a\n" + (b"\x00" * 1500)

    def fake_json(url: str, *, timeout: int = 15, extra_headers=None):
        if "en.wikipedia.org" in url and "list=search" in url:
            return {"query": {"search": []}}
        if "de.wikipedia.org" in url and "generator=search" in url:
            return {
                "query": {
                    "pages": {
                        "123": {
                            "index": 1,
                            "title": "Merlin Röhl",
                            "thumbnail": {"source": "https://upload.wikimedia.org/rohl.png"},
                            "pageprops": {"wikibase_item": "Q1001"},
                        }
                    }
                }
            }
        return {"query": {"pages": {}}}

    with patch.object(mod, "_http_get_json", side_effect=fake_json), patch.object(
        mod, "_http_get_bytes", return_value=(200, fake_png, "image/png")
    ):
        res = mod._fetch_from_wikipedia_infobox("Merlin Röhl")
        assert res is not None
        assert res[1] == ".png"
        assert res[2] == "wikipedia_de_pageimage"


def test_v862_merge_registry_preserves_all_existing_players_on_partial_run():
    mod = _load_fetcher()
    existing = [
        {"id": "raya-ars", "name_en": "David Raya", "file": "brand/player_photos/raya-ars.png", "source": "fpl_cutout"},
        {"id": "szoboszlai-liv", "name_en": "Dominik Szoboszlai"},
    ]
    updated = {
        "szoboszlai-liv": {
            "id": "szoboszlai-liv",
            "name_en": "Dominik Szoboszlai",
            "file": "brand/player_photos/szoboszlai-liv.png",
            "source": "espn_search",
        }
    }
    merged = mod.merge_registry_entries(existing, updated)
    assert len(merged) == 2
    by_id = {p["id"]: p for p in merged}
    assert by_id["raya-ars"]["file"] == "brand/player_photos/raya-ars.png"
    assert by_id["szoboszlai-liv"]["source"] == "espn_search"


def test_v863_stage2_deduplicates_stage1_by_norm_name_and_populates_team():
    mod = _load_fetcher()

    def fake_json(url: str, *, timeout: int = 15, extra_headers=None):
        if "bootstrap-static" in url:
            return {
                "teams": [{"id": 1, "short_name": "ARS"}],
                "elements": [
                    {"first_name": "Bukayo", "second_name": "Saka", "web_name": "Saka", "team": 1, "code": 223340},
                    {"first_name": "Ethan", "second_name": "Nwaneri", "web_name": "Nwaneri", "team": 1, "code": 499169},
                ],
            }
        return {}

    with patch.object(mod, "_http_get_json", side_effect=fake_json):
        s2 = mod.discover_stage2_all_league_players({"saka-ars"}, {"bukayo saka"}, leagues=("eng.1",), workers=1)
        assert len(s2) == 1
        assert s2[0]["id"] == "ethan-nwaneri"
        assert s2[0]["team"] == "ARS"
        assert s2[0]["fpl_code"] == 499169
        assert s2[0]["stage"] == 2


def test_v865_understat_and_espn_match_rosters_discovery():
    mod = _load_fetcher()

    def fake_json(url: str, *, timeout: int = 15, extra_headers=None):
        if "understat.com/getLeagueData/La_liga" in url:
            return {
                "players": [
                    {"player_name": "Lamine Yamal", "team_title": "Barcelona", "position": "F"},
                    {"player_name": "Pau Cubarsi", "team_title": "Barcelona", "position": "D"},
                ]
            }
        if "/uefa.champions/scoreboard" in url:
            return {"events": [{"id": "77001", "status": {"type": {"name": "STATUS_FINAL"}}}]}
        if "/uefa.champions/summary?event=77001" in url:
            return {
                "rosters": [
                    {
                        "team": {"abbreviation": "PSV"},
                        "roster": [
                            {"athlete": {"id": "301", "fullName": "Joey Veerman", "headshot": {"href": "https://a.espncdn.com/301.png"}}},
                        ],
                    }
                ]
            }
        return {}

    with patch.object(mod, "_http_get_json", side_effect=fake_json):
        s2 = mod.discover_stage2_all_league_players(
            {"lamine-yamal"},
            {"lamine yamal"},
            leagues=("esp.1", "uefa.champions"),
            include_fpl=False,
            workers=1,
        )
        by_id = {p["id"]: p for p in s2}
        assert "lamine-yamal" not in by_id  # تکراری مرحله ۱ حذف شد
        assert by_id["pau-cubarsi"]["league"] == "esp.1"
        assert by_id["pau-cubarsi"]["team"] == "Barcelona"
        assert by_id["joey-veerman"]["league"] == "uefa.champions"
        assert by_id["joey-veerman"]["espn_id"] == "301"
        assert by_id["joey-veerman"]["headshot_url"] == "https://a.espncdn.com/301.png"
