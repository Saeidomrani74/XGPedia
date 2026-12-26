"""کش حافظهٔ محدود با TTL (`R33`) و تولید شناسهٔ کوتاه یکتا برای callback تلگرام (`R38`)."""
from __future__ import annotations

import hashlib
import time
from collections import OrderedDict
from typing import Any


class BoundedTTLCache(dict):
    """دیکشنری سازگار با `dict` دارای سقف `max_items` و انقضای `ttl_sec` (R33).

    از نشت حافظه در اجرای ۲۴/۷ ربات جلوگیری می‌کند و هم‌زمان ۱۰۰٪ با عملیات استاندارد `dict` سازگار است.
    """

    def __init__(self, *, max_items: int = 200, ttl_sec: float = 3600.0) -> None:
        super().__init__()
        self.max_items = max(1, int(max_items))
        self.ttl_sec = max(0.01, float(ttl_sec))
        self._exp: OrderedDict[Any, float] = OrderedDict()

    def _prune(self, now: float | None = None) -> None:
        ts = time.monotonic() if now is None else now
        expired = [k for k, exp in self._exp.items() if exp <= ts]
        for k in expired:
            self._exp.pop(k, None)
            super().pop(k, None)
        while len(self) > self.max_items and self._exp:
            oldest_k, _ = self._exp.popitem(last=False)
            super().pop(oldest_k, None)

    def __setitem__(self, key: Any, value: Any) -> None:
        now = time.monotonic()
        self._exp.pop(key, None)
        self._exp[key] = now + self.ttl_sec
        super().__setitem__(key, value)
        self._prune(now)

    def __delitem__(self, key: Any) -> None:
        super().__delitem__(key)
        self._exp.pop(key, None)

    def __getitem__(self, key: Any) -> Any:
        self._prune()
        return super().__getitem__(key)

    def get(self, key: Any, default: Any = None) -> Any:
        self._prune()
        return super().get(key, default)

    def __contains__(self, key: object) -> bool:
        self._prune()
        return super().__contains__(key)

    def pop(self, key: Any, *args: Any) -> Any:
        self._exp.pop(key, None)
        return super().pop(key, *args)

    def clear(self) -> None:
        self._exp.clear()
        super().clear()


def short_callback_id(raw_id: str, *, max_len: int = 36) -> str:
    """شناسهٔ کوتاه، یکتا و قطعی برای `callback_data` تلگرام به‌جای برش سادهٔ `iid[:44]` (R38)."""
    s = str(raw_id or "").strip()
    if len(s) <= max_len:
        return s
    digest = hashlib.sha1(s.encode("utf-8", errors="ignore"), usedforsecurity=False).hexdigest()[:12]
    prefix_len = max(4, max_len - 13)
    return f"{s[:prefix_len]}_{digest}"
