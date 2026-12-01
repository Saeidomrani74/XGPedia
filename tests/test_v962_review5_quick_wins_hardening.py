"""تست‌های رگرسیون پچ `v0.96.2` (۵ مورد Quick Wins پایانی Review5)."""
from __future__ import annotations

from datetime import datetime
import logging
from pathlib import Path

from src.xgpedia.core import match_tier as mt
from src.xgpedia.core import redact
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr


def test_atomic_routine_claim_and_release_prevents_concurrent_duplicate(tmp_path: Path) -> None:
    db = tmp_path / "claim.sqlite"
    rm.seed_default_routines(db_path=db)
    rk = "2026-12-01:d_otd_history:daily"

    assert rr.claim_routine_run(rk, "d_otd_history", "2026-12-01", target_ref="daily", db_path=db) is True
    # تلاش دوم هم‌زمان باید رد شود
    assert rr.claim_routine_run(rk, "d_otd_history", "2026-12-01", target_ref="daily", db_path=db) is False

    # در برنامه روز باید وضعیت running (⚙️) داشته باشد و دوباره due نشود
    now_dt = datetime(2026, 12, 1, 10, 5, 0, tzinfo=rr._TEHRAN_TZ)
    due = rr.evaluate_due_routines(now_dt=now_dt, matches=[], db_path=db)
    assert "d_otd_history" not in {d["routine_id"] for d in due}
    plan = rr.build_today_execution_plan(now_dt=now_dt, matches=[], db_path=db)
    row = next(p for p in plan if p["routine_id"] == "d_otd_history")
    assert row["state"] == "running"

    # آزادسازی claim هنگام RoutineDeferred
    rr.release_routine_claim(rk, db_path=db)
    assert rr.claim_routine_run(rk, "d_otd_history", "2026-12-01", target_ref="daily", db_path=db) is True


def test_central_logging_redaction_filter_masks_secrets() -> None:
    logger = logging.getLogger("xgpedia.test.redact_v962")
    logger.handlers.clear()
    logger.filters.clear()
    logger.propagate = False

    captured: list[str] = []

    class _CapHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            captured.append(self.format(record))

    logger.addHandler(_CapHandler())
    flt1 = redact.install_logging_redaction(logger)
    flt2 = redact.install_logging_redaction(logger)
    assert flt1 is flt2  # idempotent

    logger.warning(
        "proxy http://user:PASS999@127.0.0.1:8080 failed with %s and /bot123456:ABCDEFGH_SECRET",
        "api_key=MY_SECRET_KEY_42",
    )
    assert len(captured) == 1
    msg = captured[0]
    assert "PASS999" not in msg
    assert "MY_SECRET_KEY_42" not in msg
    assert "ABCDEFGH_SECRET" not in msg


def test_smoke_suite_uses_staging_db_and_no_opta_default_fallbacks() -> None:
    smoke_src = Path("src/xgpedia/core/routine_smoke_suite.py").read_text(encoding="utf-8")
    assert "smoke_staging.sqlite" in smoke_src

    for rel in (
        "src/xgpedia/render/card_kit/h2h_players_card.py",
        "src/xgpedia/render/card_kit/matchday_results_card.py",
        "src/xgpedia/render/card_kit/top_scorers_card.py",
        "src/xgpedia/render/card_kit/value_radar_card.py",
        "src/xgpedia/render/card_kit/h2h_teams_card.py",
        "src/xgpedia/render/card_kit/player_fc27_card.py",
    ):
        txt = Path(rel).read_text(encoding="utf-8")
        assert 'or "Opta' not in txt, f"Misleading Opta fallback still in {rel}"


def test_tehran_tz_and_docs_version_hygiene() -> None:
    now_r = datetime.now(rr._TEHRAN_TZ)
    now_m = datetime.now(mt._TEHRAN_TZ)
    assert now_r.utcoffset().total_seconds() == 3.5 * 3600
    assert now_m.utcoffset().total_seconds() == 3.5 * 3600

    import re
    assert re.search(r"v0\.9[6-9]\.\d+|v[1-9]\.", Path("README.md").read_text(encoding="utf-8"))
    assert re.search(r'version\s*=\s*"0\.9[6-9]\.\d+"', Path("pyproject.toml").read_text(encoding="utf-8"))
    assert "AUDIT_STATUS_v0.91.0_FA.md" not in Path("PROJECT_BIBLE_AND_ROADMAP.md").read_text(encoding="utf-8")
