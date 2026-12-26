"""BUG-08 — شکل واقعی دادهٔ openfootball."""
from src.xgpedia.providers import open_football_hub


def test_openfootball_h2h_rows_carry_home_side():
    matches = [
        {"date": "2024-01-01", "team1": "Arsenal FC", "team2": "Chelsea FC", "score": {"ft": [2, 1]}},
        {"date": "2024-05-01", "team1": "Chelsea FC", "team2": "Arsenal FC", "score": {"ft": [3, 0]}},
    ]
    res = open_football_hub.compute_openfootball_h2h(matches, "Arsenal", "Chelsea")
    assert [(r["date"], r["s1"], r["s2"], r["t1_home"]) for r in res["recent5"]] == [
        ("2024-05-01", 0, 3, False), ("2024-01-01", 2, 1, True)]


def test_picker_uses_openfootball_fallback_rows(monkeypatch):
    from src.xgpedia.providers import pl_badges_free
    from src.xgpedia.providers import pl_picker_free as picker

    stats = {i: {"raw_name": n, "name": n, "name_fa": n, "name_en": n, "short": n[:3].upper(), "code": n[:3].upper(),
                 "color": c,
                 **dict.fromkeys(["pts", "color2", "id", "rank"], 1)} for i, n, c in ((1, "Arsenal", "#EF0107"), (2, "Chelsea", "#034694"))}
    rows = [{"date": "2019-03-01", "s1": 4, "s2": 1, "t1_home": False}]
    monkeypatch.setattr(open_football_hub, "fetch_openfootball_h2h", lambda *a, **k: {"recent5": rows})
    monkeypatch.setattr(picker, "_compute_pl_team_stats", lambda *a: stats)
    monkeypatch.setattr(picker, "_collect_multi_season_pl_h2h", lambda *a, **k: [])
    monkeypatch.setattr(picker, "_collect_football_data_couk_pl_h2h", lambda *a, **k: [])
    monkeypatch.setattr(picker, "_lookup_pl_h2h_archive", lambda *a: None)
    monkeypatch.setattr(pl_badges_free, "get_pl_badge_data_uri", lambda *a, **k: "")
    res = picker.build_pl_h2h_teams_item(1, 2, boot={"teams": [], "events": []}, fixtures=[])
    assert "2019" in str(res)
