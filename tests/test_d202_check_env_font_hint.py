"""D202 — راهنمای نصب فونت فقط وقتی فونت نیست چاپ می‌شود، نه کنار [OK]."""
import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("playwright")
pytest.importorskip("jdatetime")


@pytest.mark.parametrize("present, status", [(True, "[OK]"), (False, "[WARN]")])
def test_brand_font_hint_only_when_missing(monkeypatch, tmp_path, present, status):
    path = Path(__file__).resolve().parents[1] / "check_env.py"
    spec = importlib.util.spec_from_file_location("check_env_under_test", path)
    env = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(env)
    monkeypatch.setattr(env, "check_url", lambda *a, **k: None)
    # ریشهٔ موقت: نتیجه به فایل‌های واقعی مخزن و .env مالک وابسته نباشد
    monkeypatch.setattr(env, "__file__", str(tmp_path / "check_env.py"))
    if present:
        fonts = tmp_path / "brand" / "fonts"
        fonts.mkdir(parents=True)
        (fonts / "Vazirmatn-Regular.woff2").write_bytes(b"x")

    env.main()

    [(got, _, detail)] = [r for r in env.results if r[1].startswith("brand fonts")]
    assert got == status
    assert ("re-extract" in detail) is (not present)
