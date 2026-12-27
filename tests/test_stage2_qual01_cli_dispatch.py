"""QUAL-01 — هر زیردستور `run.py` با `set_defaults(func=...)` توزیع می‌شود و exit code ثابت است."""
from __future__ import annotations

import argparse
import inspect

import pytest

import run


def _parser() -> argparse.ArgumentParser:
    class Captured(Exception):
        pass

    def grab(self, *args, **kwargs):
        raise Captured(self)

    original = argparse.ArgumentParser.parse_args
    argparse.ArgumentParser.parse_args = grab
    try:
        run.main([])
    except Captured as exc:
        return exc.args[0]
    finally:
        argparse.ArgumentParser.parse_args = original
    raise AssertionError("parse_args not called")


def _subcommands() -> dict[str, argparse.ArgumentParser]:
    action = next(a for a in _parser()._actions if isinstance(a, argparse._SubParsersAction))
    return action.choices


def test_every_subcommand_has_its_own_handler() -> None:
    subcommands = _subcommands()
    assert len(subcommands) == 41
    handlers = [p.get_default("func") for p in subcommands.values()]
    assert all(callable(h) for h in handlers)
    assert len(set(handlers)) == 41
    assert "args.cmd ==" not in inspect.getsource(run.main)


@pytest.mark.parametrize("ok, code", [(True, 0), (False, 1)])
def test_handler_exit_code_is_returned(monkeypatch, capsys, ok: bool, code: int) -> None:
    from src.xgpedia import db

    report = {"ok": ok, "integrity_check": "ok", "schema_version": 1, "backup_bytes": 1,
              "backup_path": "x", "table_counts": {}}
    monkeypatch.setattr(db, "run_restore_drill", lambda: report)
    assert run.main(["restore-drill"]) == code
    assert "restore-drill" in capsys.readouterr().out


def test_handler_without_result_exits_zero(monkeypatch) -> None:
    seen: list[str] = []
    monkeypatch.setattr(run, "cmd_status", lambda args: seen.append(args.cmd))
    assert run.main(["status"]) == 0
    assert seen == ["status"]
