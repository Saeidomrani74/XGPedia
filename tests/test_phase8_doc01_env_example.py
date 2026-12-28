"""DOC-01: `.env.example` با کلیدهایی که کد می‌خواند یکی است."""
import importlib.util
from pathlib import Path

_TOOL = Path(__file__).resolve().parent.parent / "tools" / "check_env_example.py"
_spec = importlib.util.spec_from_file_location("check_env_example", _TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


def test_env_example_matches_code():
    assert tool.scan() == ([], [])


def test_scan_reports_both_directions(tmp_path):
    (tmp_path / ".env.example").write_text("# STALE_KEY=\n", encoding="utf-8")
    (tmp_path / "run.py").write_text('import os\nos.getenv("NEW_KEY")\n', encoding="utf-8")
    (tmp_path / "check_env.py").write_text("", encoding="utf-8")
    assert tool.scan(tmp_path) == (["NEW_KEY"], ["STALE_KEY"])
