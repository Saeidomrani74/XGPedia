"""فاز ۷ / TEST-02 — characterization مولدهای کارت: رفتاری که فازهای بعد نباید ناخواسته عوض کنند.

رندر PNG، غنی‌سازی داده و قالب HTML جایگزین شده‌اند؛ آن‌چه سنجیده می‌شود قرارداد خود مولد است:
نتیجه، ردیف `posts`، فایل‌ها و شمارنده‌ها.
"""
from __future__ import annotations

import asyncio
import importlib
import sqlite3
from pathlib import Path

import pytest

from src.xgpedia import db as dbm
from src.xgpedia.render import render_png
from src.xgpedia.workflows import studio_core_generators as core
from src.xgpedia.workflows import studio_generators

CARD = "src.xgpedia.render.card_kit."
PROV = "src.xgpedia.providers."

# (نام مولد، post_type، (ماژول، تابع) غنی‌ساز، (ماژول، تابع) قالب HTML، (ماژول، تابع) کپشن)
CASES = [
    ("on_this_day", "on_this_day", None,
     ("on_this_day_card", "render_on_this_day_html"), ("on_this_day_card", "build_on_this_day_caption")),
    ("news", "breaking_news", ("breaking_news_free", "translate_news_item_to_persian"),
     ("news_card", "render_news_html"), ("news_card", "build_news_caption")),
    ("birthday", "birthday", ("birthday_free", "enrich_birthday_player"),
     ("birthday_card", "render_birthday_html"), ("birthday_card", "build_birthday_caption")),
    ("transfer", "transfer_radar", ("transfer_radar_free", "enrich_transfer_rumor"),
     ("transfer_radar_card", "render_transfer_radar_html"), ("transfer_radar_card", "build_transfer_caption")),
    ("this_or_that", "this_or_that", None,
     ("this_or_that_card", "render_this_or_that_html"), ("this_or_that_card", "build_this_or_that_caption")),
    ("players_rating", "players_rating", ("players_rating_free", "enrich_players_rating_match"),
     ("players_rating_card", "render_players_rating_html"), ("players_rating_card", "build_players_rating_caption")),
    ("standings", "standings", ("standings_free", "enrich_standings_league"),
     ("standings_card", "render_standings_html"), ("standings_card", "build_standings_caption")),
    ("injury", "injury_lab", ("injury_free", "enrich_injury_item"),
     ("injury_card", "render_injury_html"), ("injury_card", "build_injury_caption")),
    ("player_profile", "player_profile", ("player_profile_free", "enrich_player_profile"),
     ("player_card", "render_player_html"), ("player_card", "build_player_caption")),
    ("h2h_teams", "h2h_teams", ("h2h_teams_free", "hydrate_h2h_teams_item"),
     ("h2h_teams_card", "render_h2h_teams_html"), None),
    ("player_fc27", "player_fc27", ("player_fc27_free", "hydrate_player_fc27_item"),
     ("player_fc27_card", "render_player_fc27_html"), None),
    ("h2h_players", "h2h_players", ("h2h_players_free", "hydrate_h2h_players_item"),
     ("h2h_players_card", "render_h2h_players_html"), None),
    ("top_scorers", "top_scorers", ("top_scorers_free", "hydrate_top_scorers_item"),
     ("top_scorers_card", "render_top_scorers_html"), None),
    ("matchday_results", "matchday_results", None,
     ("matchday_results_card", "render_matchday_results_html"), None),
    ("quote", "quote", ("quote_free", "hydrate_quote_item"), ("quote_card", "render_quote_html"), None),
    ("debate", "debate", ("debate_free", "hydrate_debate_item"), ("debate_card", "render_debate_html"), None),
    ("number_of_day", "number_of_day", ("number_of_day_free", "hydrate_number_of_day_item"),
     ("number_of_day_card", "render_number_of_day_html"), None),
    ("matchweek_wrapup", "matchweek_wrapup", None,
     ("matchweek_wrapup_card", "render_matchweek_wrapup_html"), None),
    ("shotmap_xg", "shotmap_xg", ("shotmap_xg_free", "hydrate_shotmap_xg_item"),
     ("shotmap_xg_card", "render_shotmap_xg_html"), None),
    ("value_radar", "value_radar", ("value_radar_free", "hydrate_value_radar_item"),
     ("value_radar_card", "render_value_radar_html"), None),
    ("lineup_injuries", "lineup_injuries", ("lineup_injuries_free", "hydrate_lineup_injuries_item"),
     ("lineup_injuries_card", "render_lineup_injuries_html"), None),
    ("form_power", "form_power", ("form_power_free", "hydrate_form_power_item"),
     ("form_power_card", "render_form_power_html"), None),
    ("live_ticker", "live_ticker", ("live_ticker_free", "hydrate_live_ticker_item"),
     ("live_ticker_card", "render_live_ticker_html"), None),
    ("special_poster", "special_poster", None,
     ("special_poster_card", "render_special_poster_html"), None),
]

# رفتار فعلی: فقط این چهار مولد پس از خطای رندر post_id را برمی‌گردانند. بقیه ردیف draft می‌سازند
# ولی شناسه‌اش را گم می‌کنند (کاستی شناخته‌شده؛ با رفع آن همین مجموعه به‌روز شود).
RETURNS_POST_ID_ON_RENDER_FAILURE = {"on_this_day", "news", "birthday", "transfer"}

HTML = "<html>pinned</html>"
_IDS = [c[0] for c in CASES]


@pytest.fixture
def studio(tmp_path: Path, monkeypatch):
    """پایگاه دادهٔ موقت، رندر PNG جعلی و اجراکنندهٔ یک مولد."""
    path = tmp_path / "posts.sqlite"
    monkeypatch.setattr(dbm, "DATABASE_PATH", path)
    state: dict = {"fail_png": False, "seen": []}

    async def fake_png(html_path, img_path, width, height, fmt):
        if state["fail_png"]:
            raise RuntimeError("chromium down")
        Path(img_path).write_bytes(b"img")

    monkeypatch.setattr(render_png, "render", fake_png)
    monkeypatch.setattr(core, "_localize_otd_event_to_fa", lambda e: {**e, "enriched": True})

    def run(case, item: dict | None = None, **kwargs):
        name, _, enricher, renderer, captioner = case
        if enricher:
            monkeypatch.setattr(importlib.import_module(PROV + enricher[0]), enricher[1],
                                lambda it, **kw: {**it, "enriched": True})
        monkeypatch.setattr(importlib.import_module(CARD + renderer[0]), renderer[1],
                            lambda data, *a, **kw: state["seen"].append(data) or HTML)
        if captioner:
            monkeypatch.setattr(importlib.import_module(CARD + captioner[0]), captioner[1],
                                lambda *a, **kw: "CAPTION")
        generate = getattr(studio_generators, f"generate_{name}_post_async")
        return asyncio.run(generate(item or {"id": "a"}, out_dir=tmp_path / "out", **kwargs))

    def rows() -> list[sqlite3.Row]:
        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row
        try:
            return conn.execute("SELECT * FROM posts ORDER BY post_id").fetchall()
        finally:
            conn.close()

    state.update(run=run, rows=rows)
    return state


def test_every_public_generator_is_listed() -> None:
    public = {n for n in dir(studio_generators) if n.startswith("generate_") and n.endswith("_post_async")}
    assert public == {f"generate_{name}_post_async" for name in _IDS}


@pytest.mark.parametrize("case", CASES, ids=_IDS)
def test_success_contract(case, studio) -> None:
    result = studio["run"](case)

    assert result.ok, result.error_detail
    (row,) = studio["rows"]()
    assert (result.post_id, result.content_version) == (row["post_id"], 1)
    assert (row["post_type"], row["status"], row["target_platform"]) == (case[1], "awaiting_approval", "telegram")
    assert result.fixture_id == row["fixture_id"]
    assert result.title == row["title"]
    # کپشن فقط در فایل و پایگاه داده است؛ فیلد caption_text نتیجه در موفقیت خالی می‌ماند
    assert result.caption_text == ""
    assert row["caption"]
    assert result.caption_path.read_text(encoding="utf-8") == row["caption"]
    assert result.html_path.read_text(encoding="utf-8") == HTML
    assert result.image_path.suffix == ".png" and result.image_path.read_bytes() == b"img"
    if case[2] or case[0] == "on_this_day":
        assert studio["seen"][-1]["enriched"] is True


@pytest.mark.parametrize("case", CASES, ids=_IDS)
def test_render_failure_leaves_a_draft_row(case, studio) -> None:
    studio["fail_png"] = True
    result = studio["run"](case)

    assert (result.ok, result.failed_stage) == (False, "render")
    assert result.error_title and result.error_detail
    (row,) = studio["rows"]()
    assert row["status"] == "draft"
    expected = row["post_id"] if case[0] in RETURNS_POST_ID_ON_RENDER_FAILURE else None
    assert result.post_id == expected
    assert result.caption_path is None


@pytest.mark.parametrize("case", CASES, ids=_IDS)
def test_post_id_and_version_increment(case, studio) -> None:
    first = studio["run"](case)
    studio["fail_png"] = True
    studio["run"](case)  # تلاش ناموفق هم یک نسخه مصرف می‌کند
    studio["fail_png"] = False
    third = studio["run"](case)
    other = studio["run"](case, {"id": "b"})

    ids = [r["post_id"] for r in studio["rows"]()]
    assert ids == sorted(set(ids)) and len(ids) == 4
    assert (first.content_version, third.content_version, other.content_version) == (1, 3, 1)
    assert first.post_id < third.post_id < other.post_id
    assert first.image_path != third.image_path


def test_instagram_renders_jpeg(studio) -> None:
    result = studio["run"](CASES[0], platform="instagram")
    assert result.ok, result.error_detail
    assert result.image_path.suffix == ".jpeg"
    assert studio["rows"]()[0]["target_platform"] == "instagram"
