"""DEBT-02 — هر بدنهٔ تکراری یک تعریف دارد؛ نام‌های قبلی در ماژول‌ها می‌مانند."""
from __future__ import annotations

import ast
import importlib
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "xgpedia"

SHARED = [
    ("core.capability_telemetry", "_active_db_path", "core.sqlite_util", "active_db_path"),
    ("core.routine_manager", "_active_db_path", "core.sqlite_util", "active_db_path"),
    ("core.routine_runner", "_mget", "core.match_tier", "_mget"),
    ("providers.special_poster_live", "_mget", "core.match_tier", "_mget"),
    ("core.routine_state", "_build_tehran_tz", "core.match_tier", "_build_tehran_tz"),
    ("editorial.watchout", "_metric_float", "editorial.narrative", "_num"),
    ("providers.birthday_free", "_gregorian_to_jalali", "core.jalali", "gregorian_to_jalali"),
    ("render.cards", "_gregorian_to_jalali", "core.jalali", "gregorian_to_jalali"),
    ("providers.player_profile_free", "_clean_fa_text", "providers.injury_free", "_clean_fa_text"),
    ("providers.players_rating_free", "_clean_fa_text", "providers.injury_free", "_clean_fa_text"),
    ("providers.player_profile_free", "_http_get_bytes", "providers.injury_free", "_http_get_bytes"),
    ("providers.debate_free", "_fa_name", "providers.shared", "transliterate_or_keep"),
    ("providers.number_of_day_free", "_fa_name", "providers.shared", "transliterate_or_keep"),
    ("providers.matchweek_wrapup_free", "_fa_player", "providers.shared", "transliterate_or_keep"),
    ("providers.shotmap_xg_free", "_fa_player", "providers.shared", "transliterate_or_keep"),
]


def _mod(name: str):
    return importlib.import_module(f"src.xgpedia.{name}")


@pytest.mark.parametrize(("module", "name", "home", "home_name"), SHARED)
def test_one_definition(module: str, name: str, home: str, home_name: str) -> None:
    mod = _mod(module)
    tree = ast.parse(Path(mod.__file__).read_text(encoding="utf-8"))
    assert name not in {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    if name != "_active_db_path":  # conftest این یکی را برای ایزوله‌سازی می‌پیچد
        assert getattr(mod, name) is getattr(_mod(home), home_name)


@pytest.mark.parametrize("stem", ["h2h_players", "h2h_teams", "player_fc27", "player_profile", "players_rating"])
def test_preset_loaders_share_one_reader(stem: str, tmp_path, monkeypatch) -> None:
    module = _mod(f"providers.{stem}_free")
    load = getattr(module, f"load_{stem}_presets")
    path = tmp_path / "p.json"
    monkeypatch.setattr(module, "PRESETS_PATH", path)
    assert load() == []
    for text, expected in (("[{\"a\": 1}]", [{"a": 1}]), ("{}", []), ("broken", [])):
        path.write_text(text, encoding="utf-8")
        assert load() == expected
    assert "json.loads" not in ast.unparse(
        next(n for n in ast.parse(Path(module.__file__).read_text(encoding="utf-8")).body
             if getattr(n, "name", "") == load.__name__)
    )
