"""قلاب تله‌متری یکپارچه روی لایهٔ HTTP برای پوشش زندهٔ کل ۱۰۶ اندپوینت (`v0.97.0` — پیشنهاد ۲۶).

به‌جای ویرایش دستی ۵۱ فایل پرووایدر، یک قلاب سبک و شفاف روی `urllib.request.OpenerDirector.open`
(و در صورت نصب بودن، `httpx.Client.send` و `httpx.AsyncClient.send`) نصب می‌کند تا هر درخواست
خروجی به APIهای خارجی به‌صورت خودکار با وضعیت `live_ok` یا `failed` در `capability_telemetry`
ثبت شود — بدون نشت کلید/توکن، بدون تداخل با `localhost` و بدون ایجاد خطا در جریان اصلی برنامه.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
import re
import threading
from typing import Any
from urllib.parse import urlparse
import urllib.request

from src.xgpedia.core import capability_telemetry as ct
from src.xgpedia.core.redact import redact_secrets

_LOCK = threading.Lock()
_INSTALLED = False
_ORIG_URLLIB_OPEN: Any = None
_ORIG_HTTPX_SEND: Any = None
_ORIG_HTTPX_ASYNC_SEND: Any = None
_HOOK_DB_PATH: Path | None = None

_IGNORED_HOSTS: frozenset[str] = frozenset(
    {"localhost", "127.0.0.1", "::1", "0.0.0.0", "api.telegram.org"}
)
_NUMERIC_SEG_RE = re.compile(r"/\d+(?=/|$)")


def _normalize_url_and_host(url: str) -> tuple[str | None, str]:
    raw = str(url or "").strip()
    if not raw or not raw.startswith(("http://", "https://")):
        return None, ""
    try:
        parsed = urlparse(raw)
    except Exception:
        return None, ""
    host = (parsed.hostname or "").strip().lower()
    if not host or host in _IGNORED_HOSTS or host.endswith(".local"):
        return None, ""
    path = _NUMERIC_SEG_RE.sub("/{id}", parsed.path or "/")
    segs = [s for s in path.split("/") if s][:4]
    norm_path = "/" + "/".join(segs) if segs else "/"
    return f"{host}{norm_path}", host


def normalize_endpoint_key(url: str) -> str | None:
    """تبدیل URL خام به کلید یکتای اندپوینت بدون query/secret و بدون شناسه‌های عددی متغیر."""
    key, _ = _normalize_url_and_host(url)
    return key


def _record_http_outcome(url: str, *, ok: bool, status_code: int | None = None, error: str = "") -> None:
    key, host = _normalize_url_and_host(url)
    if not key:
        return
    try:
        if ok:
            ct.record_capability("endpoint", key, "live_ok", source=host, db_path=_HOOK_DB_PATH)
        else:
            err_msg = f"HTTP {status_code}" if status_code else redact_secrets(error or "request_error")
            ct.record_capability("endpoint", key, "failed", source=host, error=err_msg, db_path=_HOOK_DB_PATH)
    except Exception:
        return


def _extract_urllib_url(fullurl: Any) -> str:
    if isinstance(fullurl, str):
        return fullurl
    return str(getattr(fullurl, "full_url", "") or "")


def install_endpoint_telemetry_hook(*, db_path: Path | None = None) -> bool:
    """نصب یک‌باره (idempotent) قلاب تله‌متری روی لایهٔ HTTP پروژه."""
    global _INSTALLED, _ORIG_URLLIB_OPEN, _ORIG_HTTPX_SEND, _ORIG_HTTPX_ASYNC_SEND, _HOOK_DB_PATH
    with _LOCK:
        _HOOK_DB_PATH = db_path
        if _INSTALLED:
            return True

        _ORIG_URLLIB_OPEN = urllib.request.OpenerDirector.open

        def _wrapped_urllib_open(self: Any, fullurl: Any, data: Any = None, timeout: Any = ...) -> Any:
            url = _extract_urllib_url(fullurl)
            try:
                if timeout is ...:
                    resp = _ORIG_URLLIB_OPEN(self, fullurl, data)
                else:
                    resp = _ORIG_URLLIB_OPEN(self, fullurl, data, timeout)
                code = int(getattr(resp, "status", None) or getattr(resp, "code", 200) or 200)
                _record_http_outcome(url, ok=(200 <= code < 400), status_code=code)
                return resp
            except urllib.error.HTTPError as he:
                _record_http_outcome(url, ok=False, status_code=int(getattr(he, "code", 0) or 0), error=str(he))
                raise
            except Exception as exc:
                _record_http_outcome(url, ok=False, error=f"{type(exc).__name__}: {exc}")
                raise

        urllib.request.OpenerDirector.open = _wrapped_urllib_open  # type: ignore[method-assign]

        try:
            import httpx

            _ORIG_HTTPX_SEND = httpx.Client.send
            _ORIG_HTTPX_ASYNC_SEND = httpx.AsyncClient.send

            def _wrapped_httpx_send(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
                url = str(getattr(request, "url", "") or "")
                try:
                    resp = _ORIG_HTTPX_SEND(self, request, *args, **kwargs)
                    code = int(getattr(resp, "status_code", 200) or 200)
                    _record_http_outcome(url, ok=(200 <= code < 400), status_code=code)
                    return resp
                except Exception as exc:
                    _record_http_outcome(url, ok=False, error=f"{type(exc).__name__}: {exc}")
                    raise

            async def _wrapped_httpx_async_send(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
                url = str(getattr(request, "url", "") or "")
                try:
                    resp = await _ORIG_HTTPX_ASYNC_SEND(self, request, *args, **kwargs)
                    code = int(getattr(resp, "status_code", 200) or 200)
                    await asyncio.to_thread(_record_http_outcome, url, ok=(200 <= code < 400), status_code=code)
                    return resp
                except Exception as exc:
                    await asyncio.to_thread(_record_http_outcome, url, ok=False, error=f"{type(exc).__name__}: {exc}")
                    raise

            httpx.Client.send = _wrapped_httpx_send  # type: ignore[method-assign]
            httpx.AsyncClient.send = _wrapped_httpx_async_send  # type: ignore[method-assign]
        except Exception:
            pass

        _INSTALLED = True
        return True


def uninstall_endpoint_telemetry_hook() -> None:
    """حذف قلاب تله‌متری (عمدتاً برای ایزوله‌سازی تست‌ها)."""
    global _INSTALLED, _ORIG_URLLIB_OPEN, _ORIG_HTTPX_SEND, _ORIG_HTTPX_ASYNC_SEND, _HOOK_DB_PATH
    with _LOCK:
        if not _INSTALLED:
            return
        if _ORIG_URLLIB_OPEN is not None:
            urllib.request.OpenerDirector.open = _ORIG_URLLIB_OPEN  # type: ignore[method-assign]
            _ORIG_URLLIB_OPEN = None
        try:
            import httpx

            if _ORIG_HTTPX_SEND is not None:
                httpx.Client.send = _ORIG_HTTPX_SEND  # type: ignore[method-assign]
                _ORIG_HTTPX_SEND = None
            if _ORIG_HTTPX_ASYNC_SEND is not None:
                httpx.AsyncClient.send = _ORIG_HTTPX_ASYNC_SEND  # type: ignore[method-assign]
                _ORIG_HTTPX_ASYNC_SEND = None
        except Exception:
            pass
        _HOOK_DB_PATH = None
        _INSTALLED = False


def is_endpoint_telemetry_hook_installed() -> bool:
    return _INSTALLED
