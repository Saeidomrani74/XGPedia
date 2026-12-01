"""پاک‌سازی سراسری توکن‌ها و کلیدهای حساس از پیام‌های خطا و لاگ‌ها (قاعدهٔ A4 — v0.85.5)."""
from __future__ import annotations

import logging
import re
from typing import Any

_MASK = "***"
_BOT_TOKEN_RE = re.compile(r"(/bot)[0-9A-Za-z:_\-]{8,}")
_EITAA_TOKEN_RE = re.compile(r"(eitaayar\.ir/api/)[^/\s'\"?#]+", re.IGNORECASE)
_KV_SECRET_RE = re.compile(
    r"(?i)\b([A-Za-z_\-]*(?:key|token|secret|password)=)[^&\s'\"]+"
)
_BEARER_RE = re.compile(r"(?i)(Bearer\s+)[^&\s'\"]+")
_USERINFO_RE = re.compile(r"(//)[^/@\s]+:[^/@\s]+@")


def redact_secrets(text: Any) -> str:
    """حذف تمام توکن‌ها، کلیدهای API، Bearer و رمزهای پروکسی از متن."""
    s = "" if text is None else str(text)
    s = _BOT_TOKEN_RE.sub(r"\1" + _MASK, s)
    s = _EITAA_TOKEN_RE.sub(r"\1" + _MASK, s)
    s = _KV_SECRET_RE.sub(r"\1" + _MASK, s)
    s = _BEARER_RE.sub(r"\1" + _MASK, s)
    s = _USERINFO_RE.sub(r"\1" + _MASK + "@", s)
    return s


def safe_error_text(exc: BaseException, *, limit: int = 300) -> str:
    """تولید متن خطای ایمن بدون نشت هیچ توکنی برای ذخیره در DB/لاگ/UI."""
    return f"{type(exc).__name__}: {redact_secrets(str(exc))}"[:limit]


class SecretRedactingFilter(logging.Filter):
    """فیلتر مرکزی `logging` برای پاک‌سازی خودکار کلیدها، توکن‌ها و رمز پروکسی از تمام لاگ‌ها (`A4`)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_secrets(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(redact_secrets(a) if isinstance(a, str) else a for a in record.args)
            elif isinstance(record.args, dict):
                record.args = {k: (redact_secrets(v) if isinstance(v, str) else v) for k, v in record.args.items()}
            elif isinstance(record.args, str):
                record.args = redact_secrets(record.args)
        if record.exc_text:
            record.exc_text = redact_secrets(record.exc_text)
        return True


def install_logging_redaction(logger: logging.Logger | None = None) -> SecretRedactingFilter:
    """نصب یک‌باره (idempotent) فیلتر پاک‌سازی اسرار روی لاگر هدف (پیش‌فرض: root logger و همهٔ handlerها)."""
    target = logger if logger is not None else logging.getLogger()
    for flt in target.filters:
        if isinstance(flt, SecretRedactingFilter):
            return flt
    flt = SecretRedactingFilter()
    target.addFilter(flt)
    for h in target.handlers:
        if not any(isinstance(f, SecretRedactingFilter) for f in h.filters):
            h.addFilter(flt)
    return flt
