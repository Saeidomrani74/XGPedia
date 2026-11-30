"""تست‌های پچ تجمیعی v0.85.5 (ادغام بهترین یافته‌های هر ۳ تحلیل Review 4)."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from src.xgpedia import config as cfg
from src.xgpedia import db as db_mod
from src.xgpedia.core.redact import redact_secrets, safe_error_text
from src.xgpedia.providers.form_power_free import compute_form_power_table
from src.xgpedia.providers.injury_free import detect_injury_zone
from src.xgpedia.render.card_kit.injury_card import INJURY_ZONES, _body_scanner_svg, render_injury_html


def test_v855_secret_redaction_covers_all_platforms():
    samples = [
        "https://tapi.bale.ai/bot123456:ABCDEF_SECRET_TOKEN/sendPhoto",
        "https://eitaayar.ir/api/bot998877:MY_EITAA_SECRET/sendFile",
        "https://graph.facebook.com/v19.0/123/media?access_token=EAABsbCS123456&caption=hi",
        "https://api.the-odds-api.com/v4/sports/soccer_epl/odds?apiKey=MY_ODDS_KEY_999&regions=uk",
        "Authorization: Bearer sk-live-secret-987654321",
        "https://user_x:super_pass_123@proxy.example.com:8080/path",
    ]
    for raw in samples:
        clean = redact_secrets(raw)
        for leaked in ("ABCDEF_SECRET_TOKEN", "MY_EITAA_SECRET", "EAABsbCS123456", "MY_ODDS_KEY_999", "sk-live-secret-987654321", "super_pass_123"):
            assert leaked not in clean
        assert "***" in clean

    err_txt = safe_error_text(RuntimeError("failed GET https://tapi.bale.ai/bot999:TOPSECRET/sendPhoto"))
    assert "TOPSECRET" not in err_txt
    assert err_txt.startswith("RuntimeError:")


def test_v855_backup_rotation_keeps_last_n_and_preserves_pre_v(tmp_path: Path):
    orig = db_mod.DATABASE_PATH
    try:
        db_mod.DATABASE_PATH = tmp_path / "rot.sqlite"
        db_mod.init_db()
        bdir = tmp_path / "backups"
        bdir.mkdir(parents=True, exist_ok=True)
        # Create 1 pre_v migration backup and 18 manual backups
        pre_v = bdir / "rot_pre_v7_from_v6_20261101T000000Z.sqlite"
        pre_v.write_bytes(b"pre")
        for i in range(18):
            f = bdir / f"rot_manual_202611{i + 1:02d}T000000Z.sqlite"
            f.write_bytes(b"x")
            os_t = time.time() - (20 - i) * 60
            import os
            os.utime(f, (os_t, os_t))

        removed = db_mod.prune_backups(db_mod.DATABASE_PATH, keep_last=14)
        assert removed == 4
        assert pre_v.exists()  # pre_v migration backups never deleted
        remaining = list(bdir.glob("rot_manual_*.sqlite"))
        assert len(remaining) == 14
    finally:
        db_mod.DATABASE_PATH = orig


def test_v855_glossary_and_player_photos_deduplicated_with_confirmed_clubs():
    gl = json.loads(Path("config/glossary_fa.json").read_text(encoding="utf-8"))
    pp = json.loads(Path("config/player_photos.json").read_text(encoding="utf-8"))
    pp_s1 = [p for p in pp["players"] if int(p.get("stage") or 1) == 1]
    assert len(gl["players"]) == len(pp_s1) == 271

    by_id = {p["id"]: p for p in gl["players"]}
    for stale_id in ("xhaka-lev", "wirtz-lev", "marmoush-sge", "barcola-psg", "cherki-lyo", "gyokeres-scp", "gy-keres-ars"):
        assert stale_id not in by_id

    expected = {
        "xhaka-sun": "SUN",
        "wirtz-liv": "LIV",
        "marmoush-tot": "TOT",
        "barcola-liv": "LIV",
        "cherki-mci": "MCI",
        "gyokeres-ars": "ARS",
    }
    for pid, team in expected.items():
        assert pid in by_id and by_id[pid]["team"] == team


def test_v855_ci_f821_and_dynamic_season_and_injury_unspecified_and_form_power_null():
    ci = Path(".github/workflows/pr_ci.yml").read_text(encoding="utf-8")
    pp_toml = Path("pyproject.toml").read_text(encoding="utf-8")
    assert "F821" in ci and "F821" in pp_toml
    assert re.search(r'version = "0\.(?:8[5-9]|9\d)\.\d+"', pp_toml)

    lbl = cfg.current_season_label(2026)
    assert lbl == "26/27"
    assert cfg.current_season_label(2027) == "27/28"

    # R4-03: neutral news without anatomical keyword returns "unspecified" (not fake "hamstring")
    assert detect_injury_zone("Player suspended for one match after red card") == "unspecified"
    assert detect_injury_zone("Bukayo Saka suffers hamstring strain") == "hamstring"
    assert "unspecified" in INJURY_ZONES
    svg = _body_scanner_svg("unspecified", "#F59E0B", False)
    assert "نامشخص" in INJURY_ZONES["unspecified"]["fa"]
    assert f'cx="{INJURY_ZONES["unspecified"]["x"]}"' in svg
    html = render_injury_html({"player": {"name": "تست", "club": "آرسنال"}, "injury": {"zone": "unspecified", "severity": "doubt"}})
    assert "تست" in html

    # Review 1: form_power must NOT substitute season xg90 into xg_l5 when DB last-5 xG is missing
    card = compute_form_power_table(
        {
            "competition": "لیگ برتر انگلیس",
            "leagueEn": "PREMIER LEAGUE",
            "season": "26/27",
            "teams": [
                {"name": "آرسنال", "name_en": "Arsenal", "code": "ARS", "rank": 1, "mp": 12, "pts": 30, "form": ["W", "W", "W", "D", "W"], "xg90": 2.15},
                {"name": "چلسی", "name_en": "Chelsea", "code": "CHE", "rank": 2, "mp": 12, "pts": 25, "form": ["W", "D", "W", "L", "W"], "xg90": 1.75},
                {"name": "لیورپول", "name_en": "Liverpool", "code": "LIV", "rank": 3, "mp": 12, "pts": 24, "form": ["W", "W", "L", "W", "D"], "xg90": 1.95},
                {"name": "منچستر سیتی", "name_en": "Manchester City", "code": "MCI", "rank": 4, "mp": 12, "pts": 22, "form": ["D", "W", "W", "L", "W"], "xg90": 1.85},
            ],
        },
        db_xg_l5={},
    )
    assert card is not None
    assert all(r["xg_l5"] is None for r in card["teams"])
