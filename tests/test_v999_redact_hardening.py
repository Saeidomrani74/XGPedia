"""v0.99.9: پوشش قالب‌های نشت کلید که الگوی `key=` نمی‌گرفت (هدر، JSON، توکن پیشوندی)."""
from __future__ import annotations

import pytest

from src.xgpedia.core.redact import redact_secrets

# رشته‌های ساختگی صرفاً برای تست — به‌صورت تکه‌تکه ساخته می‌شوند تا اسکنر استاتیک گیت‌هاب هشدار کاذب ندهد
_FAKE_GOOG = "AIza" + "SyA1234567890" + "abcdefghijklmnopqrstuv"
_FAKE_SK = "sk-" + "live-" + "1234567890abcdef"
_FAKE_GH = "ghp_" + "abcdefghijklm" + "nopqrstuvwxyz0123456789"
_FAKE_TG = "123456789" + ":" + "AAHdq" + "TcvCH1vGWJxfSeofSAs0K5PALDsaw"


@pytest.mark.parametrize(
    "text,secret",
    [
        (f"x-goog-api-key: {_FAKE_GOOG}", _FAKE_GOOG),
        ('{"api_key": "' + _FAKE_SK + '"}', _FAKE_SK),
        (f"token: {_FAKE_GH}", _FAKE_GH),
        ("Authorization: Basic dXNlcjpwYXNz", "dXNlcjpwYXNz"),
        (f"failed with {_FAKE_GOOG} in body", _FAKE_GOOG),
    ],
)
def test_new_leak_shapes_are_masked(text, secret):
    assert secret not in redact_secrets(text)


def test_existing_shapes_still_masked_and_plain_text_untouched():
    assert "ABC123" not in redact_secrets("GET /api?key=ABC123&q=x")
    assert "AAHdq" not in redact_secrets(f"https://api.telegram.org/bot{_FAKE_TG}/send")
    assert redact_secrets("بازی منچسترسیتی و آرسنال 2-1 تمام شد") == "بازی منچسترسیتی و آرسنال 2-1 تمام شد"
