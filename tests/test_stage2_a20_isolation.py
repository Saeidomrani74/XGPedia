"""Stage Two - Phase 1 / A20: a test run must leave the working tree byte-identical.

هر مسیری که تست‌ها می‌توانند در آن بنویسند باید بیرون از درخت پروژه باشد: مسیر پیش‌فرض
پایگاه داده وقتی ``DATABASE_PATH`` از محیط پاک شده (تست‌هایی که محیط را با
``patch.dict(..., clear=True)`` پاک می‌کنند)، پوشهٔ payload خام، پوشه‌های کش providerها و
فایل دایرةالمعارف. ``conftest`` همچنین در پایان هر اجرا، تغییر درخت کاری را گزارش می‌کند.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from src.xgpedia import config
from src.xgpedia.config import ROOT
from src.xgpedia.core import capability_telemetry, routine_manager, routine_runner
from src.xgpedia.editorial import football_encyclopedia
from src.xgpedia.providers import (
    dynamic_crests,
    pl_badges_free,
    pl_picker_free,
    shotmap_xg_free,
    ucl_badges_free,
)
from tests import conftest as conftest_module

pytestmark = pytest.mark.skipif(
    bool(os.environ.get("XGPEDIA_TEST_KEEP_DB")), reason="XGPEDIA_TEST_KEEP_DB=1"
)


def _inside_project(path: Path) -> bool:
    return ROOT.resolve() in Path(path).resolve().parents


def test_scrubbed_environment_never_falls_back_into_the_project_tree(monkeypatch: pytest.MonkeyPatch) -> None:
    """بدون DATABASE_PATH در محیط، سه ماژول DB-دار نباید به data/dev.sqlite واقعی برگردند."""
    monkeypatch.delenv("DATABASE_PATH", raising=False)
    for module in (capability_telemetry, routine_manager, routine_runner):
        fallback = module._active_db_path()
        assert not _inside_project(fallback), f"{module.__name__}: {fallback}"
        assert fallback == conftest_module._TEST_DB_PATH


def test_raw_payload_dir_is_outside_the_project_tree() -> None:
    assert not _inside_project(config.RAW_PAYLOAD_DIR)


def test_provider_cache_dirs_are_outside_the_project_tree() -> None:
    """شش ثابت پوشهٔ کش providerها که در زمان فراخوانی ساخته می‌شوند."""
    constants = (
        (shotmap_xg_free, "SHOTMAP_CACHE_DIR"),
        (dynamic_crests, "BADGE_CACHE_DIR"),
        (pl_badges_free, "BADGE_CACHE_DIR"),
        (ucl_badges_free, "BADGE_CACHE_DIR"),
        (pl_picker_free, "_UNDERSTAT_CACHE_DIR"),
        (pl_picker_free, "_CSV_H2H_CACHE_DIR"),
    )
    for module, name in constants:
        cache_dir = getattr(module, name)
        assert not _inside_project(cache_dir), f"{module.__name__}.{name}: {cache_dir}"


def test_encyclopedia_path_is_a_temporary_copy() -> None:
    """فایل دایرةالمعارفِ تحت کنترل نسخه فقط خوانده می‌شود؛ تست‌ها روی یک کپی کار می‌کنند."""
    path = football_encyclopedia.ENCYCLOPEDIA_PATH
    assert not _inside_project(path)
    assert path.is_file()
    assert path.read_bytes() == (ROOT / "config" / "football_encyclopedia_fa.json").read_bytes()


def test_tree_change_detector_reports_added_modified_and_removed_entries() -> None:
    """تابع مقایسهٔ تصویر درخت: فایل تغییرکرده، پوشه/فایل تازه و ورودی حذف‌شده."""
    before = {"d:data": None, "f:README.md": "a", "f:config/x.json": "b"}
    after = {"d:data": None, "d:data/raw": None, "f:README.md": "changed", "f:new.txt": "c"}
    assert conftest_module._tree_changes(before, after) == {
        "modified": ["README.md"],
        "added": ["data/raw", "new.txt"],
        "removed": ["config/x.json"],
    }


def test_in_tree_pytest_basetemp_is_not_reported(tmp_path):
    """دستور مالک `--basetemp=.pytest_tmp_run` داخل درخت می‌نویسد؛ خروجی خود pytest تغییر درخت نیست."""
    from tests.conftest import _snapshot_tree, _tree_changes

    before = _snapshot_tree(tmp_path)
    inside = tmp_path / ".pytest_tmp_run" / "test_x0"
    inside.mkdir(parents=True)
    (inside / "f.json").write_text("{}", encoding="utf-8")
    (tmp_path / "leak.txt").write_text("x", encoding="utf-8")

    assert _tree_changes(before, _snapshot_tree(tmp_path))["added"] == ["leak.txt"]
