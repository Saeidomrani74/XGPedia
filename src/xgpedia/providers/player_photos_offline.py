"""رجیستری و بارگذار ۱۰۰٪ آفلاین عکس بازیکنان (`brand/player_photos/` + `config/player_photos.json` — فاز ۲، v0.83.0).

پشتیبانی کامل از:
- جست‌وجو با شناسهٔ یکتا (`saka-ars`)، نام انگلیسی (با یا بدون اکسنت)، نام فارسی و alias
- فرمت‌های `.png`، `.webp`، `.jpg` و `.svg` به صورت Data URI آفلاین بدون هیچ درخواست شبکه‌ای هنگام رندر Playwright
- آمار پوشش مرحله ۱ (۲۷۷ بازیکن کلیدی) و مرحله ۲ (تمام بازیکنان لیگ‌ها)
"""
from __future__ import annotations

import base64
from functools import lru_cache
import json
from pathlib import Path
import unicodedata
from typing import Any

from src.xgpedia.config import ROOT

PLAYER_PHOTOS_DIR = ROOT / "brand" / "player_photos"
PLAYER_PHOTOS_REGISTRY = ROOT / "config" / "player_photos.json"

_MIME_BY_EXT = {
    ".png": "image/png",
    ".webp": "image/webp",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
}


def _norm_key(text: str) -> str:
    s = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode("ascii").lower().strip()
    if s:
        return " ".join(s.split())
    return " ".join(str(text or "").strip().lower().split())


@lru_cache(maxsize=1)
def _load_registry_index() -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    if not PLAYER_PHOTOS_REGISTRY.exists():
        return {}, []
    try:
        raw = json.loads(PLAYER_PHOTOS_REGISTRY.read_text(encoding="utf-8"))
        entries = raw.get("players") if isinstance(raw, dict) else raw
        if not isinstance(entries, list):
            return {}, []
    except Exception:
        return {}, []

    index: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        keys = [
            str(entry.get("id") or "").strip().lower(),
            _norm_key(str(entry.get("name_en") or "")),
            str(entry.get("name_fa") or "").strip().lower(),
        ]
        for al in entry.get("aliases") or []:
            keys.append(str(al).strip().lower())
            keys.append(_norm_key(str(al)))
        for k in keys:
            if k and k not in index:
                index[k] = entry
    # کلید ثانویهٔ نام خانوادگی یکتا (برای کارت‌هایی مثل رادار ارزش که فقط نام کوتاه مثل Foden / فودن دارند)
    surname_counts: dict[str, int] = {}
    surname_map: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        for raw_nm in (str(entry.get("name_en") or ""), str(entry.get("name_fa") or "")):
            toks = [t for t in raw_nm.strip().split() if len(t) >= 3]
            if len(toks) >= 2:
                last = _norm_key(toks[-1]) if raw_nm.isascii() else toks[-1].strip().lower()
                if last:
                    surname_counts[last] = surname_counts.get(last, 0) + 1
                    surname_map[last] = entry
    for last_k, cnt in surname_counts.items():
        if cnt == 1 and last_k not in index:
            index[last_k] = surname_map[last_k]
    return index, entries


def clear_player_photo_cache() -> None:
    """پاک‌سازی کش حافظه پس از به‌روزرسانی رجیستری عکس بازیکنان."""
    _load_registry_index.cache_clear()
    player_photo_data_uri.cache_clear()


def resolve_player_photo_path(name_or_id: str) -> Path | None:
    """یافتن فایل عکس آفلاین بازیکن در `brand/player_photos/` بدون تماس با شبکه."""
    q = str(name_or_id or "").strip()
    if not q:
        return None
    index, _ = _load_registry_index()
    entry = index.get(q.lower()) or index.get(_norm_key(q))
    candidates: list[Path] = []
    if entry and entry.get("file"):
        f_rel = Path(str(entry["file"]))
        candidates.append(f_rel if f_rel.is_absolute() else (ROOT / f_rel))
        candidates.append(PLAYER_PHOTOS_DIR / f_rel.name)
    slug = str((entry or {}).get("id") or q).strip().lower().replace(" ", "-")
    for ext in (".png", ".webp", ".jpg", ".jpeg", ".svg"):
        candidates.append(PLAYER_PHOTOS_DIR / f"{slug}{ext}")

    for cand in candidates:
        if cand.exists() and cand.is_file() and cand.stat().st_size > 256:
            return cand
    return None


@lru_cache(maxsize=512)
def player_photo_data_uri(name_or_id: str) -> str | None:
    """تبدیل عکس آفلاین بازیکن به Data URI برای استفادهٔ ۱۰۰٪ آفلاین در کارت‌های HTML."""
    p = resolve_player_photo_path(name_or_id)
    if p is None:
        return None
    mime = _MIME_BY_EXT.get(p.suffix.lower())
    if not mime:
        return None
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def player_photos_coverage_stats() -> dict[str, Any]:
    """گزارش پوشش عکس‌های آفلاین بازیکنان به تفکیک مرحله ۱ (کلیدی) و مرحله ۲ (کل لیگ‌ها)."""
    _, entries = _load_registry_index()
    s1_tot = s1_ok = s2_tot = s2_ok = 0
    for e in entries:
        st = int(e.get("stage") or 1)
        has_file = resolve_player_photo_path(str(e.get("id") or e.get("name_en") or "")) is not None
        if st == 1:
            s1_tot += 1
            if has_file:
                s1_ok += 1
        else:
            s2_tot += 1
            if has_file:
                s2_ok += 1
    tot = s1_tot + s2_tot
    ok = s1_ok + s2_ok
    return {
        "stage1_total": s1_tot,
        "stage1_downloaded": s1_ok,
        "stage1_pct": round((s1_ok / s1_tot) * 100.0, 1) if s1_tot else 0.0,
        "stage2_total": s2_tot,
        "stage2_downloaded": s2_ok,
        "total": tot,
        "downloaded": ok,
    }


# Alias سازگار برای کارت‌هایی که با نام get_player_photo_data_uri ایمپورت می‌کنند
get_player_photo_data_uri = player_photo_data_uri
