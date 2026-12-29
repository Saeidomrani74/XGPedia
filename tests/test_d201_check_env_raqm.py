"""D201 — check_env نبود libraqm را هشدار می‌دهد (متن فارسی Pillow برعکس می‌شود)."""
import importlib.util
from pathlib import Path

import pytest

features = pytest.importorskip("PIL.features")


@pytest.fixture
def env(monkeypatch):
    path = Path(__file__).resolve().parents[1] / "check_env.py"
    spec = importlib.util.spec_from_file_location("check_env_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "check_url", lambda *a, **k: None)
    return module


def _raqm_rows(module):
    return [row for row in module.results if "raqm" in row[1]]


@pytest.mark.parametrize("has_raqm, status", [(True, "[OK]"), (False, "[WARN]")])
def test_main_reports_raqm(env, monkeypatch, capsys, has_raqm, status):
    monkeypatch.setattr(features, "check", lambda name: has_raqm)
    env.main()
    [(got, _, detail)] = _raqm_rows(env)
    assert got == status
    assert ("FriBiDi" in detail) is (not has_raqm)
    assert "raqm" in capsys.readouterr().out


def test_missing_pillow_warns_instead_of_crashing(env, monkeypatch):
    real = env.importlib.util.find_spec
    monkeypatch.setattr(env.importlib.util, "find_spec",
                        lambda name, *a: None if name == "PIL" else real(name, *a))
    env.check_raqm()
    [(status, _, detail)] = _raqm_rows(env)
    assert status == "[WARN]"
    assert "Pillow" in detail
