"""BUG-07 — عنوان و تگ verdict نرمال می‌شوند."""
from src.xgpedia.editorial import football_encyclopedia
from src.xgpedia.providers import transfer_radar_free


def test_transfer_verdict_title_and_tag_are_normalised(monkeypatch):
    monkeypatch.setattr(football_encyclopedia, "normalize_football_persian", lambda s: "N:" + s)
    item = {"id": "x", "player": {}, "verdict": {"title": "عنوان", "tag": "برچسب"}}
    out = transfer_radar_free.enrich_transfer_rumor(item, fetch_network=False, llm_provider=None)
    assert out["verdict"]["title"] == "N:عنوان"
    assert out["verdict"]["tag"] == "N:برچسب"
