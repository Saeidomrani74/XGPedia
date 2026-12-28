"""D193: کارت نمرات بازیکنان برای دادهٔ نبوده عدد نمی‌سازد (null ≠ 0)."""
from __future__ import annotations

from src.xgpedia.providers import fpl_free
from src.xgpedia.providers import players_rating_free as pr
from src.xgpedia.render.card_kit import players_rating_card as card


def item() -> dict:
    player = {"name": "بی‌نمره", "num": "", "pos": "CM", "line": 2, "col": 0.5, "rating": None}
    side = {"name": "تیم", "code": "TST", "xi": [player], "subs": [{"name": "ذخیره", "rating": None, "min": ""}]}
    return {"home": side, "away": dict(side), "homeGoals": None, "awayGoals": None}


def test_missing_rating_and_score_render_as_dash() -> None:
    html = card.render_players_rating_html(item(), enabled_modules=["pitch", "subs", "ranking"])
    assert "۶.۵" not in html and "۰.۰" not in html  # نمره/میانگین ساختگی
    assert ">۰</span>" not in html  # نتیجهٔ ساختگی
    assert ">#</span>" not in html  # شمارهٔ خالی
    assert "—" in html


def test_caption_without_score_or_rating() -> None:
    text = card.build_players_rating_caption(item())
    assert "—–—" in text and "۰" not in text and "MOTM" not in text


def test_fpl_squad_uses_the_keys_the_card_draws(monkeypatch) -> None:
    """D194: ۱۱ نفر FPL روی هم نمی‌افتند و گل‌شان نشان داده می‌شود."""
    boot = {"elements": [{"id": i, "team": 1, "element_type": 1 if i == 1 else 2 if i < 6 else 3 if i < 9 else 4,
                          "web_name": f"P{i}"} for i in range(1, 12)]}
    live = {"elements": [{"id": i, "stats": {"minutes": 90, "bps": 20, "goals_scored": int(i == 9),
                                             "yellow_cards": int(i == 2)}} for i in range(1, 12)]}
    monkeypatch.setattr(fpl_free, "fetch_fpl_bootstrap", lambda **kw: boot)
    monkeypatch.setattr(fpl_free, "fetch_fpl_live_event", lambda gw, **kw: live)
    out = pr.hydrate_fpl_match_ratings({"fpl_event": 8, "fpl_team_h": 1, "fpl_team_a": 2, "home": {}, "away": {}})
    xi = out["home"]["xi"]
    assert len({(p["line"], p["col"]) for p in xi}) == 11
    by_name = {p["name"]: p for p in xi}
    assert (by_name["P1"]["line"], by_name["P9"]["line"], by_name["P9"]["g"], by_name["P2"]["yc"]) == (0, 3, 1, 1)
