"""SEC-03 / SEC-04 — توکن نه در خطای ارسال هشدار دیده می‌شود، نه در خطای ذخیره‌شدهٔ انتشار."""
from __future__ import annotations

import asyncio
import traceback

import httpx
import pytest

from src.xgpedia.core import alerting, error_metrics

TOKEN = "123456:FAKE_TOKEN_abcdefgh"


def test_alert_send_failure_does_not_expose_the_bot_token(monkeypatch):
    monkeypatch.setattr(alerting, "TELEGRAM_BOT_TOKEN", TOKEN)
    monkeypatch.setattr(alerting, "resolve_alert_chat_id", lambda: 1)
    monkeypatch.setattr(alerting, "format_alert_digest_fa", lambda: "x")
    real = httpx.AsyncClient
    monkeypatch.setattr(
        httpx, "AsyncClient",
        lambda **k: real(transport=httpx.MockTransport(lambda r: httpx.Response(401, request=r)), **k),
    )
    with pytest.raises(RuntimeError) as err:
        asyncio.run(alerting.send_alert_digest_telegram(backoff_sec=0))
    shown = "".join(traceback.format_exception(err.value))  # همان چیزی که CLI چاپ می‌کند
    assert "401" in shown and TOKEN not in shown


def test_suppressed_errors_are_stored_redacted():
    error_metrics.reset_error_counts()
    error_metrics.record_error("t", RuntimeError(f"https://api.telegram.org/bot{TOKEN}/x"), detail=f"token={TOKEN}")
    assert TOKEN not in str(list(error_metrics._RECENT))


def test_publish_log_stores_no_token(monkeypatch):
    from contextlib import contextmanager

    from src.xgpedia.publishers import telegram_publish as tp

    saved: list[tuple] = []

    class Conn:
        def execute(self, sql, params=()):
            saved.append(params)

    @contextmanager
    def fake_db():
        yield Conn()

    monkeypatch.setattr(tp, "db", fake_db)
    tp._record_publish_result(1, result="failed", platform="telegram",
                              error_detail=f"RuntimeError: https://api.telegram.org/bot{TOKEN}/sendPhoto")
    detail = saved[0][-1]
    assert TOKEN not in detail and "sendPhoto" in detail


def test_schedule_error_text_is_redacted_at_the_source():
    import inspect

    from src.xgpedia.workflows import scheduling

    assert "safe_error_text(e" in inspect.getsource(scheduling)
