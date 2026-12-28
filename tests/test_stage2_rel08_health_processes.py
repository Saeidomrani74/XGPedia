"""REL-08 — به‌روزرسانی سلامت API از چند فرایند گم نمی‌شود."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from src.xgpedia.core import api_health, capability_telemetry

ROOT = Path(__file__).resolve().parents[1]
CHILD = """
import sys, time
from pathlib import Path
from src.xgpedia.core import api_health, capability_telemetry
capability_telemetry.record_capability = lambda *a, **k: None
path, key, n = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
api_health.configure_health_store(path=path, persist=True, clear=True)
api_health.get_health_snapshot()
Path(sys.argv[1] + "." + sys.argv[4]).touch()
while len(list(path.parent.glob(path.name + ".ready*"))) < int(sys.argv[5]):
    time.sleep(0.005)
for _ in range(n):
    api_health.record_success(key, 100)
"""


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(capability_telemetry, "record_capability", lambda *a, **k: None)
    monkeypatch.setattr(api_health, "_STATE", {})
    monkeypatch.setattr(api_health, "_LOADED_PATH", None)
    monkeypatch.setattr(api_health, "_PERSIST_ENABLED", True)
    path = tmp_path / "api_health.json"
    api_health.configure_health_store(path=path, persist=True, clear=True)
    return path


def _spawn(path: Path, key: str, n: int, tag: str, peers: int) -> subprocess.Popen:
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    return subprocess.Popen(
        [sys.executable, "-c", CHILD, str(path), key, str(n), tag, str(peers)], cwd=ROOT, env=env
    )


def _ok(path: Path) -> dict[str, int]:
    return {k: v["ok"] for k, v in json.loads(path.read_text(encoding="utf-8")).items()}


def test_update_from_another_process_survives_our_next_write(store):
    api_health.record_success("mine", 100)
    assert _spawn(store, "theirs", 1, "ready1", 1).wait(timeout=60) == 0
    api_health.record_success("mine", 100)
    assert _ok(store) == {"mine": 2, "theirs": 1}


def test_concurrent_writers_keep_every_update(store):
    procs = [_spawn(store, "shared", 60, f"ready{i}", 2) for i in (1, 2)]
    assert [p.wait(timeout=90) for p in procs] == [0, 0]
    assert _ok(store) == {"shared": 120}


def test_memory_state_survives_when_the_store_cannot_be_written(store, monkeypatch):
    api_health.record_success("k", 100)

    def denied(*a, **k):
        raise PermissionError("read-only")

    monkeypatch.setattr(api_health, "write_text_atomic", denied)
    api_health.record_success("k", 100)
    api_health.record_success("k", 100)
    assert api_health.get_health_snapshot()["k"]["ok"] == 3


def test_busy_lock_never_stalls_recording(store, monkeypatch):
    from src.xgpedia.core import atomic_io

    monkeypatch.setattr(api_health, "_LOCK_TIMEOUT_S", 0.1)
    with atomic_io.interprocess_lock(store, timeout=1.0) as first:
        assert first is True
        api_health.record_success("k", 100)
    assert _ok(store) == {"k": 1}
