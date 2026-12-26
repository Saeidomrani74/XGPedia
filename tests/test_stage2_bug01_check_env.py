"""BUG-01 — check_env دیگر وابستگی حذف‌شدهٔ jinja2 را نمی‌خواهد."""
from pathlib import Path


def test_check_env_does_not_require_jinja2():
    assert "jinja2" not in Path("check_env.py").read_text(encoding="utf-8")
