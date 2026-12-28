"""فاز ۷ / TEST-06 — برداشت رفتار نباید در درخت پروژه کش نشان (badge) بسازد."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.providers import dynamic_crests, pl_badges_free, ucl_badges_free
from tools import behavior_snapshot

_MODULES = (dynamic_crests, pl_badges_free, ucl_badges_free)


def _point_at(monkeypatch, directory: Path) -> None:
    for module in _MODULES:
        monkeypatch.setattr(module, "BADGE_CACHE_DIR", directory)


def test_capture_uses_a_copy_of_the_badge_cache(tmp_path: Path, monkeypatch) -> None:
    real = tmp_path / "real" / ".badge_cache"
    real.mkdir(parents=True)
    (real / "pl_t1.png").write_bytes(b"crest")
    _point_at(monkeypatch, real)

    behavior_snapshot.isolate_badge_cache(tmp_path / "scratch")

    for module in _MODULES:
        assert module.BADGE_CACHE_DIR != real
        assert (module.BADGE_CACHE_DIR / "pl_t1.png").read_bytes() == b"crest"


def test_missing_badge_cache_is_not_created(tmp_path: Path, monkeypatch) -> None:
    real = tmp_path / "real" / ".badge_cache"
    _point_at(monkeypatch, real)

    behavior_snapshot.isolate_badge_cache(tmp_path / "scratch")

    assert not real.parent.exists()
    for module in _MODULES:
        assert module.BADGE_CACHE_DIR != real
