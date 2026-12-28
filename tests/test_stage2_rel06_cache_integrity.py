"""REL-06 — کش خراب = miss (دریافت دوباره)، نوشتن اتمیک، تصویر ناقص سرو یا ذخیره نمی‌شود."""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path

import pytest

import tools.fetch_player_photos as fpp
from src.xgpedia.providers import dynamic_crests, pl_badges_free, pl_picker_free, shotmap_xg_free, ucl_badges_free

ROOT = Path(__file__).resolve().parents[1]
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 900 + b"\x00\x00\x00\x00IEND\xaeB`\x82"
TRUNCATED = PNG[:700]


class _Resp:
    def __init__(self, body: bytes):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, *a):
        return self.body


def _serve(monkeypatch, module, body: bytes) -> list[str]:
    calls: list[str] = []

    def fake(req, timeout=None):
        calls.append(req.full_url)
        return _Resp(body)

    monkeypatch.setattr(module.urllib.request, "urlopen", fake)
    return calls


def test_corrupt_understat_season_cache_is_refetched(monkeypatch, tmp_path):
    monkeypatch.setattr(pl_picker_free, "_UNDERSTAT_CACHE_DIR", tmp_path)
    monkeypatch.setattr(pl_picker_free, "_UNDERSTAT_MEM_CACHE", {})
    cache = tmp_path / "epl_2015.json"
    cache.write_text('[{"id": "1", "x": "' + "a" * 600, encoding="utf-8")
    calls = _serve(monkeypatch, pl_picker_free, b"""var datesData = JSON.parse('[{"id": "7"}]')""")
    assert pl_picker_free._fetch_understat_epl_season_dates(2015) == [{"id": "7"}]
    assert len(calls) == 1
    assert json.loads(cache.read_text(encoding="utf-8")) == [{"id": "7"}]


@pytest.mark.parametrize("bad", ['[{"h": "Arsenal"' + " " * 500, '{"not": "a list"}' + " " * 500, "[1, 2]" + " " * 500])
def test_corrupt_csv_h2h_cache_is_refetched(monkeypatch, tmp_path, bad):
    monkeypatch.setattr(pl_picker_free, "_CSV_H2H_CACHE_DIR", tmp_path)
    monkeypatch.setattr(pl_picker_free, "_FD_CSV_MEM_CACHE", {})
    cache = tmp_path / "E0_1516.json"
    cache.write_text(bad, encoding="utf-8")
    _serve(monkeypatch, pl_picker_free, b"Date,HomeTeam,AwayTeam,FTHG,FTAG\n08/08/2015,Arsenal,West Ham,0,2\n")
    rows = pl_picker_free._fetch_fd_couk_e0_season(2015)
    assert [(r["h"], r["hg"], r["ag"]) for r in rows] == [("Arsenal", 0, 2)]
    assert json.loads(cache.read_text(encoding="utf-8")) == rows


def test_corrupt_shot_cache_is_refetched(monkeypatch, tmp_path):
    monkeypatch.setattr(shotmap_xg_free, "SHOTMAP_CACHE_DIR", tmp_path)
    cache = tmp_path / "u_55.json"
    cache.write_text('[{"x": 0.9, ' + "a" * 200, encoding="utf-8")
    monkeypatch.setattr(shotmap_xg_free, "_http_get_text", lambda *a, **k: "html")
    monkeypatch.setattr(shotmap_xg_free, "_extract_understat_var", lambda *a: {})
    monkeypatch.setattr(shotmap_xg_free, "parse_understat_shots_payload", lambda raw: [{"xg": 0.3}])
    assert shotmap_xg_free.fetch_understat_match_shots("55") == [{"xg": 0.3}]
    assert json.loads(cache.read_text(encoding="utf-8")) == [{"xg": 0.3}]


def _badge_case(monkeypatch, tmp_path, kind):
    """(تابع دریافت، ماژول، مسیر کش)"""
    if kind == "pl":
        monkeypatch.setattr(pl_badges_free, "BADGE_CACHE_DIR", tmp_path)
        monkeypatch.setattr(pl_badges_free, "_MEM_CACHE", {})
        monkeypatch.setattr(pl_badges_free, "_load_local_crest_svg_uri", lambda tla: None)
        return (lambda: pl_badges_free.get_pl_badge_data_uri("ARS")), pl_badges_free, tmp_path / "pl_t3.png"
    if kind == "ucl":
        monkeypatch.setattr(ucl_badges_free, "BADGE_CACHE_DIR", tmp_path)
        monkeypatch.setattr(ucl_badges_free, "LOCAL_CRESTS_DIR", tmp_path / "none")
        return (lambda: ucl_badges_free.get_ucl_badge_data_uri("Inter", tla_hint="INT")), ucl_badges_free, tmp_path / "ucl_int.png"
    monkeypatch.setattr(dynamic_crests, "BADGE_CACHE_DIR", tmp_path)
    monkeypatch.setattr(dynamic_crests, "_lookup_registered_url", lambda n: "https://example.test/c.png")
    slug = dynamic_crests._slug_key(dynamic_crests.canonical_team_name("Inter"))
    return (lambda: dynamic_crests.fetch_and_cache_crest_data_uri("Inter")), dynamic_crests, tmp_path / f"dyn_{slug}.png"


@pytest.fixture(autouse=True)
def _no_failure_memory():
    from src.xgpedia.providers import shared

    shared._FAILED_FETCHES.clear()
    yield
    shared._FAILED_FETCHES.clear()


@pytest.mark.parametrize("kind", ["pl", "ucl", "dyn"])
def test_truncated_cached_crest_is_downloaded_again(monkeypatch, tmp_path, kind):
    fetch, module, cache = _badge_case(monkeypatch, tmp_path, kind)
    cache.write_bytes(TRUNCATED)
    calls = _serve(monkeypatch, module, PNG)
    assert fetch().startswith("data:image/png;base64,")
    assert calls and cache.read_bytes() == PNG


@pytest.mark.parametrize("kind", ["pl", "ucl", "dyn"])
def test_truncated_download_is_neither_cached_nor_served(monkeypatch, tmp_path, kind):
    fetch, module, cache = _badge_case(monkeypatch, tmp_path, kind)
    _serve(monkeypatch, module, TRUNCATED)
    assert fetch() is None
    assert not cache.exists()


def test_interrupted_registry_save_keeps_old_file(monkeypatch, tmp_path):
    path = tmp_path / "player_photos.json"
    path.write_bytes(b'{"players": [{"id": "saka-ars"}]}')
    monkeypatch.setattr(fpp, "REGISTRY_PATH", path)

    def boom(*a, **k):
        raise OSError("interrupted")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        fpp._save_registry([])
    assert path.read_bytes() == b'{"players": [{"id": "saka-ars"}]}'
    assert os.listdir(tmp_path) == ["player_photos.json"]


def test_interrupted_write_keeps_old_file_and_leaves_no_temp(monkeypatch, tmp_path):
    from src.xgpedia.core import atomic_io

    path = tmp_path / "a.json"
    path.write_text("old", encoding="utf-8")

    def boom(*a):
        raise KeyboardInterrupt

    monkeypatch.setattr(atomic_io.os, "fsync", boom)
    with pytest.raises(KeyboardInterrupt):
        atomic_io.write_text_atomic(path, "new", durable=True)
    assert path.read_text(encoding="utf-8") == "old"
    assert os.listdir(tmp_path) == ["a.json"]


def test_replace_is_retried_when_windows_holds_the_target(monkeypatch, tmp_path):
    from src.xgpedia.core import atomic_io

    real, attempts = os.replace, []

    def flaky(a, b):
        attempts.append(1)
        if len(attempts) < 3:
            raise PermissionError("in use")
        real(a, b)

    monkeypatch.setattr(atomic_io.os, "replace", flaky)
    atomic_io.write_bytes_atomic(tmp_path / "x.bin", b"ok")
    assert (tmp_path / "x.bin").read_bytes() == b"ok" and len(attempts) == 3


def test_src_has_no_direct_path_writes():
    offenders = []
    for path in [*sorted((ROOT / "src").rglob("*.py")), ROOT / "run.py"]:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("write_text", "write_bytes")
            ):
                offenders.append(f"{path.relative_to(ROOT).as_posix()}:{node.lineno}")
    assert offenders == []
