"""BUG-06 / U9 — دو مسیر که ماژول ناموجود import می‌کردند به منبع واقعی وصل‌اند."""
from src.xgpedia.media import video_live_feeder
from src.xgpedia.providers import breaking_news_free as news
from src.xgpedia.render import cards
from src.xgpedia.render.card_kit import this_or_that_card


def test_this_or_that_uses_real_club_crest(monkeypatch):
    monkeypatch.setattr(cards, "_crest_data_uri", lambda name: "data:image/png;base64,REAL" if name == "Arsenal" else None)
    html = this_or_that_card._side_visual({"art": "crest", "name_en": "Arsenal", "name": "آرسنال"}, "a", 200)
    assert "data:image/png;base64,REAL" in html


def _feed(monkeypatch, translate):
    items = [{"headline": "Arsenal win", "lang": "en", "source": "BBC Sport"}]
    monkeypatch.setattr(news, "fetch_live_breaking_news", lambda **k: items)
    monkeypatch.setattr(news, "translate_news_item_to_persian", translate)
    return video_live_feeder.fetch_live_payload_for_template("daily_news_beat_reel")


def test_video_news_feed_is_translated(monkeypatch):
    res = _feed(monkeypatch, lambda it, **k: {**it, "headline": "پیروزی *آرسنال*", "lang": "fa"})
    assert res["is_sample"] is False
    assert res["headlines"][0]["title_fa"] == "پیروزی آرسنال"


def test_untranslated_english_headline_is_never_shown(monkeypatch):
    assert _feed(monkeypatch, lambda it, **k: it) is None
