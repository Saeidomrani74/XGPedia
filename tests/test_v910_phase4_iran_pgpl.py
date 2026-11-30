"""تست‌های فاز ۴ (`v0.91.0`): دیتای فوتبال ایران (لیگ برتر خلیج فارس — PGPL)، نگاشت ۱۸ تیم و مدل Proxy xG بومی."""
from __future__ import annotations

import re
from pathlib import Path

from src.xgpedia.providers.iran_pgpl import (
    PROXY_XG_LABEL_FA,
    build_pgpl_poster_payload,
    estimate_pgpl_proxy_xg,
    load_iran_teams,
    match_pgpl_broadcast,
    parse_pgpl_espn_standings,
    resolve_iran_team,
)
from src.xgpedia.providers.irib_conductor import ConductorProgram
from src.xgpedia.render.card_kit.design_tokens import check_design_system_compliance
from src.xgpedia.render.card_kit.special_poster_card import render_special_poster_html

ROOT = Path(__file__).resolve().parents[1]


def test_v910_iran_teams_config_complete_unique_and_resolvable():
    teams = load_iran_teams()
    assert len(teams) == 18  # فصل ۲۶/۲۷ لیگ برتر خلیج فارس با ۱۸ تیم

    ids = [t["id"] for t in teams]
    nicks = [t["nickname_fa"] for t in teams]
    assert len(set(ids)) == len(teams)
    assert len(set(nicks)) == len(teams)
    for t in teams:
        assert re.fullmatch(r"#[0-9A-Fa-f]{6}", t["color"])
        assert t["stadium_fa"] and t["name_fa"] and t["name_en"]

    assert resolve_iran_team("پرسپولیس")["id"] == "PRS"
    assert resolve_iran_team("Esteghlal")["id"] == "EST"
    assert resolve_iran_team("تی‌تی‌ها")["id"] == "TRA"
    assert resolve_iran_team("گل گهر")["id"] == "GOL"
    assert resolve_iran_team("تیم ناموجود") is None


def test_v910_pgpl_proxy_xg_null_safe_and_separated_from_opta():
    # null != 0: در نبود دادهٔ شوت، None برمی‌گردد
    assert estimate_pgpl_proxy_xg() is None

    res = estimate_pgpl_proxy_xg(
        shots_on_target=6,
        total_shots=14,
        big_chances=2,
        penalties=1,
        possession_pct=58,
    )
    assert res is not None
    assert res["is_opta_xg"] is False
    assert res["xg_source"] == "proxy_xg_pgpl"
    assert res["label_fa"] == PROXY_XG_LABEL_FA
    assert 1.5 <= res["proxy_xg"] <= 3.0


def test_v910_pgpl_standings_parser_irib_match_and_iran_subbrand_poster():
    sample_espn = {
        "children": [
            {
                "standings": {
                    "entries": [
                        {
                            "team": {"displayName": "Persepolis", "abbreviation": "PRS"},
                            "stats": [
                                {"name": "rank", "value": 1},
                                {"name": "gamesPlayed", "value": 10},
                                {"name": "wins", "value": 7},
                                {"name": "ties", "value": 2},
                                {"name": "losses", "value": 1},
                                {"name": "pointsFor", "value": 18},
                                {"name": "pointsAgainst", "value": 6},
                                {"name": "pointDifferential", "value": 12},
                                {"name": "points", "value": 23},
                            ],
                        },
                        {
                            "team": {"displayName": "Tractor", "abbreviation": "TRA"},
                            "stats": [
                                {"name": "rank", "value": 2},
                                {"name": "gamesPlayed", "value": 10},
                                {"name": "wins", "value": 6},
                                {"name": "ties", "value": 3},
                                {"name": "losses", "value": 1},
                                {"name": "pointsFor", "value": 16},
                                {"name": "pointsAgainst", "value": 7},
                                {"name": "pointDifferential", "value": 9},
                                {"name": "points", "value": 21},
                            ],
                        },
                    ]
                }
            }
        ]
    }
    rows = parse_pgpl_espn_standings(sample_espn)
    assert len(rows) == 2
    assert rows[0]["name_fa"] == "پرسپولیس" and rows[0]["points"] == 23

    progs = [
        ConductorProgram("tv3", "پخش زنده: شبکه سه", "17:30", "پخش زنده فوتبال پرسپولیس - استقلال", True),
    ]
    bcast = match_pgpl_broadcast(progs, "Persepolis", "Esteghlal", kickoff_tehran="17:30")
    assert bcast == "پخش زنده: شبکه سه"

    payload = build_pgpl_poster_payload(
        "پرسپولیس",
        "استقلال",
        broadcast=bcast,
        home_stats={"shots_on_target": 5, "total_shots": 12, "big_chances": 2},
        away_stats={"shots_on_target": 4, "total_shots": 10, "big_chances": 1},
    )
    assert payload["_provenance"]["provider"] == "iran_pgpl"
    html = render_special_poster_html(payload, fmt="4:5")
    assert not check_design_system_compliance(html, "pgpl_derby_poster", fmt="4:5")
    assert 'data-subbrand="iran"' in html
    assert "@XGPediaIran" in html
    assert "Proxy xG" in html


def test_v910_phase4_marked_complete_in_roadmap():
    pb = (ROOT / "PROJECT_BIBLE_AND_ROADMAP.md").read_text(encoding="utf-8")
    assert "- [x] ساخت پرووایدر اختصاصی `src/xgpedia/providers/iran_pgpl.py`" in pb
    assert "- [x] نگاشت کامل نام فارسی/انگلیسی" in pb
    assert "- [x] مدل برآورد xG بومی (Proxy xG" in pb
