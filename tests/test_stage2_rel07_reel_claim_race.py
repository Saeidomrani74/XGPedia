"""REL-07 — دو پردازه نباید بتوانند یک ریلز منقضی‌شده را هم‌زمان claim کنند."""
import contextlib
import multiprocessing as mp
import time
from pathlib import Path

import src.xgpedia.db as db_mod


class _SlowAfterRead:
    """مکث پس از SELECT تا پنجرهٔ رقابت به‌صورت قطعی باز شود."""

    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, *args):
        cur = self._conn.execute(sql, *args)
        if sql.lstrip().startswith("SELECT status, claimed_at FROM reel_outbox"):
            row = cur.fetchone()
            time.sleep(1.0)
            return type("Cur", (), {"fetchone": lambda _self: row})()
        return cur


def _claimant(db_path, barrier, results):
    db_mod.DATABASE_PATH = Path(db_path)
    real_db = db_mod.db

    @contextlib.contextmanager
    def slow_db(**kwargs):
        with real_db(**kwargs) as conn:
            yield _SlowAfterRead(conn)

    db_mod.db = slow_db
    barrier.wait(timeout=60)
    results.put(db_mod.claim_reel_outbox("reel_race", now=10_000.0))


def test_expired_row_is_claimed_by_exactly_one_process(tmp_path, monkeypatch):
    db_path = str(tmp_path / "race.sqlite")
    monkeypatch.setattr(db_mod, "DATABASE_PATH", Path(db_path))
    db_mod.init_db()
    assert db_mod.claim_reel_outbox("reel_race", now=1.0)[0]  # claim کهنه

    ctx = mp.get_context("spawn")  # همان رفتار ویندوز
    barrier, results = ctx.Barrier(2), ctx.Queue()
    procs = [ctx.Process(target=_claimant, args=(db_path, barrier, results)) for _ in range(2)]
    for p in procs:
        p.start()
    try:
        outcomes = sorted(results.get(timeout=90) for _ in procs)
    finally:
        for p in procs:
            p.join(timeout=30)
            if p.is_alive():
                p.kill()
    assert outcomes == [(False, "in_progress"), (True, "claimed")]
