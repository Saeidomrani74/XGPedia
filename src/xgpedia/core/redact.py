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
# v0.99.10 (Review 3 F5): کلید در هدر (`x-goog-api-key: ...`)، بدنهٔ JSON (`"api_key": "..."`) و خط `token: ...`
_HEADER_OR_JSON_SECRET_RE = re.compile(
    r"""(?ix)
    (["']?[A-Za-z_\-]*(?:api[_-]?key|token|secret|password|authorization)["']?\s*:\s*["']?)
    (?:(?:Bearer|Basic)\s+)?
    [^\s,"'&}\]]+
    """
)
_PREFIXED_TOKEN_RE = re.compile(
    r"\b(?:AIza[0-9A-Za-z_\-]{30,}|sk-[A-Za-z0-9_\-]{16,}|gh[pousr]_[A-Za-z0-9]{30,}"
    r"|gsk_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9\-]{10,}|AKIA[0-9A-Z]{16})\b"
)


def redact_secrets(text: Any) -> str:
    """حذف تمام توکن‌ها، کلیدهای API، Bearer و رمزهای پروکسی از متن."""
    s = "" if text is None else str(text)
    s = _BOT_TOKEN_RE.sub(r"\1" + _MASK, s)
    s = _EITAA_TOKEN_RE.sub(r"\1" + _MASK, s)
    s = _KV_SECRET_RE.sub(r"\1" + _MASK, s)
    s = _BEARER_RE.sub(r"\1" + _MASK, s)
    s = _USERINFO_RE.sub(r"\1" + _MASK + "@", s)
    s = _HEADER_OR_JSON_SECRET_RE.sub(lambda m: m.group(1) + _MASK, s)
    s = _PREFIXED_TOKEN_RE.sub(_MASK, s)
    return s


def safe_error_text(exc: BaseException, *, limit: int = 300) -> str:
    """تولید متن خطای ایمن بدون نشت هیچ توکنی برای ذخیره در DB/لاگ/UI."""
    return f"{type(exc).__name__}: {redact_secrets(str(exc))}"[:limit]


_EXC_FORMATTER = logging.Formatter()


def _redact_arg(val: Any) -> Any:
    if isinstance(val, (str, BaseException)):
        return redact_secrets(val)
    return val


class SecretRedactingFilter(logging.Filter):
    """فیلتر مرکزی `logging` برای پاک‌سازی خودکار کلیدها، توکن‌ها و رمز پروکسی از تمام لاگ‌ها (`A4`)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, (str, BaseException)):
            record.msg = redact_secrets(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(_redact_arg(a) for a in record.args)
            elif isinstance(record.args, dict):
                record.args = {k: _redact_arg(v) for k, v in record.args.items()}
            else:
                record.args = _redact_arg(record.args)
        if record.exc_info and not record.exc_text:
            try:
                record.exc_text = redact_secrets(_EXC_FORMATTER.formatException(record.exc_info))
            except Exception:
                record.exc_text = None
        elif record.exc_text:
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
    # پیشنهاد ۳۸: جلوگیری از چاپ URL حاوی کلید (?key=...) در لاگ INFO کتابخانه‌های httpx/httpcore
    for noisy in ("httpx", "httpcore"):
        nl = logging.getLogger(noisy)
        if nl.level == logging.NOTSET or nl.level < logging.WARNING:
            nl.setLevel(logging.WARNING)
    return flt
