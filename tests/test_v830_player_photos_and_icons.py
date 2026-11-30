"""تست‌های جامع فاز ۲ (v0.83.0): پک ۱۲ آیکون SVG اختصاصی و خط تولید چندمنبعی عکس بازیکنان."""
from __future__ import annotations

import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def test_v830_custom_svg_icon_pack_12_icons_offline():
    from src.xgpedia.render.card_kit.icons import ICONS_DIR, icon_data_uri, icon_svg, list_available_icons

    icons = list_available_icons()
    expected = {
        "ball", "stadium", "whistle", "yellow_card", "red_card", "injury",
        "captain", "radar", "ev_crown", "sub", "clock", "trophy",
    }
    assert expected.issubset(set(icons)), f"Missing icons: {expected - set(icons)}"
    for name in expected:
        raw = (ICONS_DIR / f"{name}.svg").read_text(encoding="utf-8")
        ET.fromstring(raw.encode("utf-8"))
        inline = icon_svg(name, size=18, color="#E62E45")
        assert 'width="18"' in inline and 'height="18"' in inline
        uri = icon_data_uri(name)
        assert uri and uri.startswith("data:image/svg+xml;base64,")


def test_v830_player_photos_registry_synced_with_271_glossary_players():
    glossary = json.loads((ROOT / "config" / "glossary_fa.json").read_text(encoding="utf-8"))
    reg = json.loads((ROOT / "config" / "player_photos.json").read_text(encoding="utf-8"))
    stage1_players = [p for p in reg["players"] if int(p.get("stage") or 1) == 1]
    assert len(stage1_players) == len(glossary["players"]) == 271
    assert all(int(p.get("stage") or 1) in (1, 2) for p in reg["players"])


def test_v830_offline_player_photo_resolver_and_data_uri():
    from src.xgpedia.providers import player_photos_offline as ppo

    # ساخت یک فایل PNG معتبر موقت (>256 بایت) برای تست رجیستری آفلاین
    fake_png = b"\x89PNG\r\n\x1a\n" + (b"\x00" * 400)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        (td_p / "raya-ars.png").write_bytes(fake_png)
        with patch.object(ppo, "PLAYER_PHOTOS_DIR", td_p):
            ppo.clear_player_photo_cache()
            uri_by_id = ppo.player_photo_data_uri("raya-ars")
            uri_by_en = ppo.player_photo_data_uri("David Raya Martin")
            uri_by_fa = ppo.player_photo_data_uri("داوید رایا")
            assert uri_by_id and uri_by_id.startswith("data:image/png;base64,")
            assert uri_by_en == uri_by_id
            assert uri_by_fa == uri_by_id
            assert ppo.player_photo_data_uri("nonexistent-player-xyz") is None
            ppo.clear_player_photo_cache()


def test_v830_fetch_player_photos_rules_no_requests_soccer_only_and_infobox():
    import importlib.util

    tool_path = ROOT / "tools" / "fetch_player_photos.py"
    src = tool_path.read_text(encoding="utf-8")
    assert "import requests" not in src, "Rule #3 violation: no requests dependency allowed"

    spec = importlib.util.spec_from_file_location("fetch_player_photos", tool_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)

    # Wikipedia Section-0 Infobox parser
    wt = "{{Infobox football biography\n| name = Bukayo Saka\n| image = Bukayo Saka 2024.jpg\n}}"
    assert mod.parse_wikipedia_infobox_image(wt) == "Bukayo Saka 2024.jpg"
    assert mod.parse_wikipedia_infobox_image("| image = Flag.svg\n") is None

    # TheSportsDB strict Soccer-only filter (Rule #1: Association Football ONLY)
    nfl_only = {"player": [{"strSport": "American Football", "strCutout": "https://ex.com/nfl.png"}]}
    assert mod.filter_thesportsdb_soccer_photo(nfl_only) is None
    mixed = {
        "player": [
            {"strSport": "Rugby", "strCutout": "https://ex.com/rugby.png"},
            {"strSport": "Soccer", "strCutout": "https://ex.com/saka.png"},
        ]
    }
    assert mod.filter_thesportsdb_soccer_photo(mixed) == "https://ex.com/saka.png"
    assert len(mod.load_stage1_key_players()) == 271
