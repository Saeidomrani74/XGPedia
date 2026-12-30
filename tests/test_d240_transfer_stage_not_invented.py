"""D240 — مرحلهٔ مذاکرات فقط وقتی معلوم است نشان داده می‌شود (null ≠ 0)."""
import pytest

from src.xgpedia.providers.transfer_radar_free import compute_rumor_hotness
from src.xgpedia.render.card_kit.transfer_radar_card import (
    get_transfer_modules,
    render_transfer_radar_html,
)

TITLE = "مسیر پیشرفت معامله"


def test_news_without_signal_has_no_stage() -> None:
    _, status, stage = compute_rumor_hotness("Winger linked with a summer move", "")
    assert status == "radar" and stage is None


def test_news_with_signal_keeps_its_stage() -> None:
    assert compute_rumor_hotness("Club in talks for midfielder", "")[2] == 2
    assert compute_rumor_hotness("Here we go: done deal", "")[2] == 5


@pytest.mark.parametrize("stage", [None, 0, 6, "", "x", True])
def test_unknown_stage_hides_pipeline(stage: object) -> None:
    item = {"stage": stage}
    assert not any(m["id"] == "pipeline" for m in get_transfer_modules(item, "slide1")[0])
    assert TITLE not in render_transfer_radar_html(item, enabled_modules=["pipeline"])


def test_known_stage_is_shown() -> None:
    html = render_transfer_radar_html({"stage": 4}, enabled_modules=["pipeline"])
    assert TITLE in html and "مرحله ۴ از ۵" in html
