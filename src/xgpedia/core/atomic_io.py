"""نوشتن اتمیک و خواندن کش دیسک (REL-06).

دو سیاست شکست که نباید در یک handler مشترک ادغام شوند:
- **کش** خراب یعنی miss: خواننده ``None`` می‌گیرد، دوباره دریافت و بازنویسی می‌کند.
- **رجیستری دستی** خراب یعنی خطا و توقف (``tools/fetch_player_photos._load_registry``).

نوشتن: فایل موقت هم‌پوشه و سپس ``os.replace``؛ پس خواننده یا نسخهٔ قدیمی را می‌بیند
یا نسخهٔ کامل تازه را. ``durable=True`` پیش از جابه‌جایی fsync هم می‌کند.
"""
from __future__ import annotations

import json
import logging
import os
import stat
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator

log = logging.getLogger(__name__)

# ویندوز تا وقتی فرایند دیگری مقصد را باز دارد، replace را با PermissionError رد می‌کند.
_REPLACE_ATTEMPTS = 6
_REPLACE_DELAY_S = 0.05


def write_bytes_atomic(
    path: str | os.PathLike[str], data: bytes, *, durable: bool = False, mode: int | None = None
) -> None:
    target = Path(os.path.realpath(path))  # symlink حفظ می‌شود؛ مقصدش نوشته می‌شود
    tmp = target.with_name(f".{uuid.uuid4().hex[:12]}.tmp")
    if mode is None and os.name != "nt":
        try:
            mode = stat.S_IMODE(os.stat(target).st_mode)
        except OSError:
            mode = None
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o666)
        with os.fdopen(fd, "wb") as fh:
            if mode is not None and os.name != "nt":
                os.chmod(tmp, mode)  # پیش از نوشتن، تا محتوای حساس لحظه‌ای هم باز نماند
            fh.write(data)
            if durable:
                fh.flush()
                os.fsync(fh.fileno())
        for attempt in range(_REPLACE_ATTEMPTS):
            try:
                os.replace(tmp, target)
                break
            except PermissionError:
                if attempt == _REPLACE_ATTEMPTS - 1:
                    raise
                time.sleep(_REPLACE_DELAY_S * (attempt + 1))
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def write_text_atomic(
    path: str | os.PathLike[str],
    text: str,
    *,
    encoding: str = "utf-8",
    durable: bool = False,
    mode: int | None = None,
) -> None:
    """جایگزین ``Path.write_text``؛ ترجمهٔ پایان خط همان رفتار حالت متنی است."""
    if os.linesep != "\n":
        text = text.replace("\n", os.linesep)
    write_bytes_atomic(path, text.encode(encoding), durable=durable, mode=mode)


@contextmanager
def interprocess_lock(target: str | os.PathLike[str], *, timeout: float) -> Iterator[bool]:
    """قفل مشورتی بین فرایندها روی ``<target>.lock``.

    حداکثر ``timeout`` ثانیه صبر می‌کند و می‌گوید قفل گرفته شد یا نه؛ تصمیم ادامه با
    فراخوان است. فایل قفل عمداً پاک نمی‌شود (پاک‌کردن، دو فرایند را روی دو فایل می‌برد).
    """
    path = Path(target)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle = path.with_name(path.name + ".lock").open("a+b")
    except OSError:
        yield False
        return
    with handle:
        deadline = time.monotonic() + timeout
        acquired = _try_lock(handle.fileno())
        while not acquired and time.monotonic() < deadline:
            time.sleep(0.01)
            acquired = _try_lock(handle.fileno())
        try:
            yield acquired
        finally:
            if acquired:
                _unlock(handle.fileno())


def _try_lock(fd: int) -> bool:
    try:
        if os.name == "nt":
            import msvcrt

            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def _unlock(fd: int) -> None:
    if os.name == "nt":
        import msvcrt

        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_UN)


def read_json_cache(path: Path, *, valid: Callable[[Any], bool]) -> Any | None:
    """محتوای کش JSON، یا ``None`` اگر ناخوانا، ناقص یا از شکل دیگری باشد."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        log.warning("corrupt cache ignored: %s (%s)", path.name, type(e).__name__)
        return None
    if not valid(data):
        log.warning("cache with unexpected shape ignored: %s", path.name)
        return None
    return data


def is_dict_list(data: Any) -> bool:
    return isinstance(data, list) and all(isinstance(x, dict) for x in data)


def is_complete_image(raw: bytes) -> bool:
    """بررسی ارزان کامل‌بودن تصویر دانلودی (امضای آغاز و نشان پایان)."""
    tail = raw[-1024:]
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return b"IEND\xaeB`\x82" in tail
    if raw.startswith(b"\xff\xd8\xff"):
        return b"\xff\xd9" in tail
    if raw.startswith((b"GIF87a", b"GIF89a")):
        return raw.rstrip(b"\x00").endswith(b";")
    if raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return len(raw) >= int.from_bytes(raw[4:8], "little") + 8
    return b"<svg" in raw[:4096] and b"</svg>" in tail
