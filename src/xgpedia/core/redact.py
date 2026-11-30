"""پاک‌سازی سراسری توکن‌ها و کلیدهای حساس از پیام‌های خطا و لاگ‌ها (قاعدهٔ A4 — v0.85.5)."""
from __future__ import annotations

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
