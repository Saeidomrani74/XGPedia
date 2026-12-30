"""D248: eta/returnDate نبوده در FPL = None نه «نامشخص» (سیاهه §۲۴؛ null ≠ 0)."""
import pytest

from src.xgpedia.providers import injury_free as inj


def _injury(news):
    boot = {"teams": [{"id": 1, "name": "Arsenal"}],
            "elements": [{"id": 9, "team": 1, "status": "i", "news": news, "web_name": "A"}]}
    return inj.parse_fpl_injuries(boot)[0]["injury"]


@pytest.mark.parametrize("news", ["Knock - Unknown return date", "Hamstring injury", "مصدومیت همسترینگ"])
def test_unknown_return_is_none(news):
    got = _injury(news)
    assert (got["eta"], got["returnDate"]) == (None, None)


def test_known_and_long_term():
    got = _injury("Hamstring injury - Expected back 05 Dec")
    assert got["returnDate"] and got["eta"] == f"تا {got['returnDate']}"
    long = _injury("ACL injury - Unknown return date")
    assert (long["eta"], long["returnDate"]) == ("بلندمدت", None)
