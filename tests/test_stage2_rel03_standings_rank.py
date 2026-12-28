"""REL-03 — ردیف منطقهٔ سقوط بدون rank از pos استفاده می‌کند."""
from __future__ import annotations

from src.xgpedia.render.card_kit import standings_card


# REL-03
def test_relegation_row_without_rank_uses_position():
    teams = [{"name": f"T{i}", "code": f"T{i}", "pos": i, "pts": 40 - i} for i in range(1, 21)]
    html = standings_card._render_relegation_module({"teams": teams}, "w-full")
    assert ">۲۰</span>" in html and ">۱۶</span>" in html
