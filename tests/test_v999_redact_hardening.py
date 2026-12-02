"""v0.99.9: پوشش قالب‌های نشت کلید که الگوی `key=` نمی‌گرفت (هدر، JSON، توکن پیشوندی)."""
from __future__ import annotations

import pytest

from src.xgpedia.core.redact import redact_secrets


@pytest.mark.parametrize(
    "text,secret",
    [
        ("x-goog-api-key: AIzaSyA1234567890abcdefghijklmnopqrstuv", "AIzaSyA1234567890abcdefghijklmnopqrstuv"),
        ('{"api_key": "sk-live-1234567890abcdef"}', "sk-live-1234567890abcdef"),
        ("token: ghp_abcdefghijklmnopqrstuvwxyz0123456789", "ghp_abcdefghijklmnopqrstuvwxyz0123456789"),
        ("Authorization: Basic dXNlcjpwYXNz", "dXNlcjpwYXNz"),
        ("failed with AIzaSyA1234567890abcdefghijklmnopqrstuv in body", "AIzaSyA1234567890abcdefghijklmnopqrstuv"),
    ],
)
def test_new_leak_shapes_are_masked(text, secret):
    assert secret not in redact_secrets(text)


def test_existing_shapes_still_masked_and_plain_text_untouched():
    assert "ABC123" not in redact_secrets("GET /api?key=ABC123&q=x")
    assert "AAHdq" not in redact_secrets("https://api.telegram.org/bot123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw/send")
    assert redact_secrets("بازی منچسترسیتی و آرسنال 2-1 تمام شد") == "بازی منچسترسیتی و آرسنال 2-1 تمام شد"
