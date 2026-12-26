"""BUG-09 — نام انگلیسی برای ادغام Opta."""
from src.xgpedia.providers import opta_hub, players_rating_free


def test_opta_ratings_merge_for_clubs_with_persian_names(monkeypatch):
    def player(full, short):
        return {"starter": True, "athlete": {"displayName": full, "shortName": short},
                "position": {"abbreviation": "F"}, "jersey": "7"}

    def side(where, name, abbr):
        return {"homeAway": where, "score": "1", "team": {"displayName": name, "abbreviation": abbr}}

    summary = {
        "header": {"competitions": [{"competitors": [side("home", "Chelsea", "CHE"), side("away", "Liverpool", "LIV")],
                                     "status": {"type": {"completed": True}}}]},
        "rosters": [{"homeAway": "home", "roster": [player("Cole Palmer", "C. Palmer")] + [player(f"H {i}", f"H{i}") for i in range(6)]},
                    {"homeAway": "away", "roster": [player("Mohamed Salah", "M. Salah")] + [player(f"A {i}", f"A{i}") for i in range(6)]}],
    }
    asked = []

    def lookup(home, away, *a):
        asked.append((home, away))
        return {"top_players": [{"player_id": 1, "name": "Cole Palmer", "rating": 9.3}]}

    monkeypatch.setattr(players_rating_free, "_http_get_json", lambda *a, **k: summary)
    monkeypatch.setattr(opta_hub, "lookup_db_match_opta", lookup)
    out = players_rating_free.hydrate_players_rating_match({"needs_summary_fetch": True, "espn_slug": "eng.1", "espn_event_id": "5"})
    assert asked == [("Chelsea", "Liverpool")]
    assert next(p for p in out["home"]["xi"] if p["name"] == "C. Palmer")["rating"] == 9.3
