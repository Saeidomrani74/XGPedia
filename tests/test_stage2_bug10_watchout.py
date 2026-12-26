"""BUG-10 — نام خالی با همهٔ تیم‌ها تطبیق نمی‌خورد."""
from src.xgpedia.editorial.watchout import build_team_watchout


def test_team_without_persian_name_does_not_take_other_teams_absence():
    absent = [{"team": "Chelsea", "player": "Palmer"}]
    opp = {"name_en": "Chelsea"}
    other = build_team_watchout({"name_en": "Arsenal"}, opp, availability=absent)
    own = build_team_watchout({"name_en": "Chelsea"}, {"name_en": "Arsenal"}, availability=absent)
    assert "Palmer" not in str(other)
    assert "Palmer" in str(own)
