"""BUG-16 — `del` رکورد انقضا را هم پاک می‌کند."""
import pytest

from src.xgpedia.core.bounded_cache import BoundedTTLCache


def test_del_removes_value_and_expiry():
    cache = BoundedTTLCache(max_items=2)
    cache["a"] = 1
    del cache["a"]
    assert "a" not in cache and "a" not in cache._exp
    with pytest.raises(KeyError):
        del cache["a"]
