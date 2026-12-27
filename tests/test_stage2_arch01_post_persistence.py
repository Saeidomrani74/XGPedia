"""ARCH-01 — رفتار هر ۲۵ تولیدکنندهٔ استودیو پیش و پس از استخراج `post_persistence` یکسان است.

رندر، PNG و غنی‌سازی شبکه‌ای ساختگی‌اند؛ DB و فایل‌ها واقعی و موقت.
`fixtures/arch01/expected.json` از کد پیش از refactor ساخته شده است (`XGP_WRITE_ARCH01=1`).
"""
from __future__ import annotations

import asyncio
import hashlib
import importlib
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = Path(__file__).parent / "fixtures" / "arch01" / "expected.json"

PROVIDERS = {
    "breaking_news_free": ["translate_news_item_to_persian", "fetch_image_data_uri"],
    "birthday_free": ["enrich_birthday_player"],
    "transfer_radar_free": ["enrich_transfer_rumor"],
    "players_rating_free": ["enrich_players_rating_match"],
    "standings_free": ["enrich_standings_league"],
    "injury_free": ["enrich_injury_item"],
    "player_profile_free": ["enrich_player_profile"],
    "h2h_teams_free": ["hydrate_h2h_teams_item"],
    "player_fc27_free": ["hydrate_player_fc27_item"],
    "h2h_players_free": ["hydrate_h2h_players_item"],
    "top_scorers_free": ["hydrate_top_scorers_item"],
    "quote_free": ["hydrate_quote_item"],
    "debate_free": ["hydrate_debate_item"],
    "number_of_day_free": ["hydrate_number_of_day_item"],
    "shotmap_xg_free": ["hydrate_shotmap_xg_item"],
    "value_radar_free": ["hydrate_value_radar_item"],
    "lineup_injuries_free": ["hydrate_lineup_injuries_item"],
    "form_power_free": ["hydrate_form_power_item"],
    "live_ticker_free": ["hydrate_live_ticker_item", "format_live_ticker_text_fa"],
}
CARDS = {
    "on_this_day_card": ["build_on_this_day_caption", "render_on_this_day_html"],
    "news_card": ["build_news_caption", "render_news_html"],
    "birthday_card": ["build_birthday_caption", "render_birthday_html"],
    "transfer_radar_card": ["build_transfer_caption", "render_transfer_radar_html"],
    "this_or_that_card": ["build_this_or_that_caption", "render_this_or_that_html"],
    "players_rating_card": ["build_players_rating_caption", "render_players_rating_html"],
    "standings_card": ["build_standings_caption", "render_standings_html"],
    "injury_card": ["build_injury_caption", "render_injury_html"],
    "player_card": ["build_player_caption", "render_player_html"],
    "h2h_teams_card": ["render_h2h_teams_html"],
    "player_fc27_card": ["render_player_fc27_html"],
    "h2h_players_card": ["render_h2h_players_html"],
    "top_scorers_card": ["render_top_scorers_html"],
    "matchday_results_card": ["render_matchday_results_html"],
    "quote_card": ["render_quote_html"],
    "debate_card": ["render_debate_html"],
    "number_of_day_card": ["render_number_of_day_html"],
    "matchweek_wrapup_card": ["render_matchweek_wrapup_html"],
    "shotmap_xg_card": ["render_shotmap_xg_html"],
    "value_radar_card": ["render_value_radar_html"],
    "lineup_injuries_card": ["render_lineup_injuries_html"],
    "form_power_card": ["render_form_power_html"],
    "live_ticker_card": ["render_live_ticker_html"],
    "special_poster_card": ["render_special_poster_html"],
}
GENERATORS = [f"generate_{n}_post_async" for n in (
    "on_this_day", "news", "birthday", "transfer", "this_or_that", "players_rating", "standings", "injury",
    "player_profile", "h2h_teams", "player_fc27", "h2h_players", "top_scorers", "matchday_results", "quote",
    "debate", "number_of_day", "matchweek_wrapup", "shotmap_xg", "value_radar", "form_power", "live_ticker",
    "lineup_injuries", "special_poster",
)]
ITEM = {
    "id": "it1", "title": "T", "headline": "H*", "year": 1999, "name": "N", "club": "C", "speaker": "S",
    "quote": "Q*", "competition": "PL", "home": {"name": "A"}, "away": {"name": "B"}, "player": {"name": "P", "club": "C"},
    "nameFa": "نام", "age": 30, "to": {"name": "X"}, "question": "?", "number": 7, "round": "R1", "ovr": 88,
}


def _plain(value):
    return json.loads(json.dumps(value, ensure_ascii=False, default=lambda o: type(o).__name__, sort_keys=True))


def _fake(monkeypatch, scenario: str, calls: list) -> None:
    def install(module_name: str, attr: str, fn) -> None:
        monkeypatch.setattr(importlib.import_module(module_name), attr, fn)

    for mod, names in PROVIDERS.items():
        for name in names:
            def enrich(*args, _name=name, **kwargs):
                calls.append([_name, sorted(kwargs)])
                if _name == "fetch_image_data_uri":
                    return None
                if _name == "format_live_ticker_text_fa":
                    return "TICKER"
                return dict(args[0])

            install(f"src.xgpedia.providers.{mod}", name, enrich)
    for mod, names in CARDS.items():
        for name in names:
            def card(data, *args, _name=name, **kwargs):
                calls.append([_name, list(args), kwargs])
                return f"{_name} {json.dumps(_plain([list(args), kwargs]), sort_keys=True)}"

            install(f"src.xgpedia.render.card_kit.{mod}", name, card)

    async def render_png(html_path, img_path, width, height, img_fmt):
        calls.append(["render_png", Path(html_path).name, Path(img_path).name, width, height, img_fmt])
        if scenario == "render_fail":
            raise RuntimeError("boom")
        Path(img_path).write_bytes(b"img")

    install("src.xgpedia.render.render_png", "render", render_png)
    install("src.xgpedia.workflows.studio_core_generators", "_localize_otd_event_to_fa", lambda e: dict(e))
    real_wait_for = asyncio.wait_for

    def wait_for(awaitable, timeout):
        # فقط timeoutهای خود پروژه؛ فراخوانی‌های داخلی asyncio بسته به نسخهٔ Python متفاوت‌اند
        if "xgpedia" in sys._getframe(1).f_code.co_filename.replace("\\", "/").split("/src/")[-1]:
            calls.append(["timeout", timeout])
        return real_wait_for(awaitable, timeout)

    monkeypatch.setattr(asyncio, "wait_for", wait_for)


def _observe(name: str, scenario: str, tmp_path: Path, monkeypatch) -> dict:
    from src.xgpedia import db as dbmod
    from src.xgpedia.workflows import studio_generators

    monkeypatch.setattr(dbmod, "DATABASE_PATH", tmp_path / "arch01.sqlite")
    out = tmp_path / "out"
    calls: list = []
    progress: list[str] = []
    _fake(monkeypatch, scenario, calls)

    async def on_progress(message: str) -> None:
        progress.append(message)

    item = dict(ITEM)
    if scenario == "insert_fail":
        item["unserializable"] = object()
    results = []
    for _ in range(2):  # بار دوم شمارهٔ نسخه را می‌سنجد
        res = asyncio.run(getattr(studio_generators, name)(
            item, platform="instagram" if scenario == "instagram" else "telegram",
            out_dir=out, progress_cb=on_progress,
        ))
        results.append({
            "ok": res.ok, "fixture_id": res.fixture_id, "post_id": res.post_id,
            "content_version": res.content_version, "title": res.title, "failed_stage": res.failed_stage,
            "error_title": res.error_title,
            "paths": [p and Path(p).relative_to(out).as_posix() for p in (res.image_path, res.html_path, res.caption_path)],
        })
    dbmod.init_db()
    with dbmod.db() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM posts ORDER BY post_id")]
    for row in rows:
        row.pop("created_at")
    files = {}
    if out.exists():
        files = {  # پایان‌خط ویندوز نباید hash را عوض کند
            p.name: hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]
            for p in sorted(out.iterdir())
        }
    return _plain({"results": results, "rows": rows, "files": files, "calls": calls, "progress": progress})


@pytest.mark.parametrize("scenario", ["telegram", "instagram", "render_fail", "insert_fail"])
@pytest.mark.parametrize("name", GENERATORS)
def test_generator_behaviour_is_unchanged(name: str, scenario: str, tmp_path: Path, monkeypatch) -> None:
    got = _observe(name, scenario, tmp_path, monkeypatch)
    key = f"{name}:{scenario}"
    digest = hashlib.sha256(json.dumps(got, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    # خلاصهٔ خوانا برای بازبینی، و hash کل مشاهده برای تطابق دقیق
    record = {"ok": got["results"][0]["ok"], "stage": got["results"][0]["failed_stage"], "rows": len(got["rows"]),
              "files": len(got["files"]), "sha256": digest}
    if os.environ.get("XGP_WRITE_ARCH01"):
        data = json.loads(EXPECTED.read_text(encoding="utf-8")) if EXPECTED.exists() else {}
        data[key] = record
        EXPECTED.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    assert record == json.loads(EXPECTED.read_text(encoding="utf-8"))[key], json.dumps(got, ensure_ascii=False, indent=1)


def test_render_step_lives_in_one_place() -> None:
    workflows = ROOT / "src" / "xgpedia" / "workflows"
    for name in ("studio_core_generators.py", "studio_modular_generators.py"):
        source = (workflows / name).read_text(encoding="utf-8")
        assert "render_png" not in source and "INSERT INTO posts" not in source, name
    helper = (workflows / "post_persistence.py").read_text(encoding="utf-8")
    assert helper.count("INSERT INTO posts") == 1 and helper.count("render_png_async(str(") == 1
