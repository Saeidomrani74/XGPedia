"""ابزار همگام‌سازی و ممیزی باشگاه‌های صعودکردهٔ ابتدای فصل (`sync-promoted-clubs` — پیشنهاد ۳۲، v0.99.20).

باشگاه‌های موجود در جدول زندهٔ ۵ لیگ معتبر اروپا را با ۴ فایل متقارن پیکربندی
(`glossary_fa.json`، `team_identities.json`، `team_mapping.json`، `team_venues.json`)
و پوشهٔ لوگوهای آفلاین (`brand/crests/`) تطبیق می‌دهد و هر باشگاه صعودکرده یا ناقص را
همراه با کد پیشنهادی امن (با رعایت ممنوعیت نام‌های رزرو ویندوز AUX/CON/PRN/NUL/COM/LPT) گزارش می‌کند.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from src.xgpedia.config import ROOT

_WIN_RESERVED: frozenset[str] = frozenset({
    "AUX", "CON", "PRN", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
})


def suggest_safe_club_code(name_en: str, existing_codes: set[str]) -> str:
    """پیشنهاد کد ۳حرفی یکتا و غیررزرو ویندوز برای باشگاه جدید."""
    letters = re.sub(r"[^A-Za-z]", "", str(name_en or "")).upper()
    base = (letters[:3] or "CLB").ljust(3, "X")
    cand = base
    suffix_idx = 0
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    while cand in _WIN_RESERVED or cand in existing_codes:
        ch = alphabet[suffix_idx % len(alphabet)]
        cand = base[:2] + ch
        suffix_idx += 1
        if suffix_idx > 26:
            cand = base[0] + alphabet[(suffix_idx // 26) % 26] + ch
    return cand


def _extract_dict_team_keys(raw: Any) -> set[str]:
    """استخراج کلیدهای نرمال‌شدهٔ باشگاه‌ها از ساختار `{"teams": {...}}` یا دیکشنری تخت."""
    if not isinstance(raw, dict):
        return set()
    teams_map = raw.get("teams") if isinstance(raw.get("teams"), dict) else raw
    keys: set[str] = set()
    for k, v in teams_map.items():
        ks = str(k).strip().lower()
        if ks:
            keys.add(ks)
        if isinstance(v, dict):
            for fld in ("code", "csv_short", "name_en", "name_fa"):
                val = v.get(fld)
                if val:
                    keys.add(str(val).strip().lower())
            for al in (v.get("aliases") or []):
                if al:
                    keys.add(str(al).strip().lower())
    return keys


def _load_known_club_sets(root: Path = ROOT) -> tuple[set[str], set[str], dict[str, str], set[str], set[str], set[str]]:
    def _j(rel: str) -> Any:
        p = root / rel
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    gl = _j("config/glossary_fa.json")
    gl_names: set[str] = set()
    gl_codes: set[str] = set()
    name_to_code: dict[str, str] = {}
    for tm in (gl.get("teams") or []):
        if isinstance(tm, dict):
            cid = str(tm.get("id") or "").upper()
            if cid:
                gl_codes.add(cid)
            for fld in ("name_en", "name_fa"):
                if tm.get(fld):
                    low_val = str(tm[fld]).strip().lower()
                    gl_names.add(low_val)
                    if cid:
                        name_to_code[low_val] = cid
            for al in (tm.get("aliases") or []):
                low_al = str(al).strip().lower()
                if low_al:
                    gl_names.add(low_al)
                    if cid:
                        name_to_code[low_al] = cid

    ti_keys = _extract_dict_team_keys(_j("config/team_identities.json"))
    tm_keys = _extract_dict_team_keys(_j("config/team_mapping.json"))
    tv_keys = _extract_dict_team_keys(_j("config/team_venues.json"))

    return gl_names, gl_codes, name_to_code, ti_keys, tm_keys, tv_keys


def find_missing_clubs_in_standings(
    standings_items: list[dict[str, Any]],
    *,
    root: Path = ROOT,
) -> list[dict[str, Any]]:
    """شناسایی باشگاه‌های صعودکرده یا ثبت‌نشده در جداول زنده نسبت به ۴ فایل پیکربندی و لوگوها."""
    gl_names, gl_codes, name_to_code, ti_keys, tm_keys, tv_keys = _load_known_club_sets(root)
    existing_codes = set(gl_codes)
    crest_dir = root / "brand" / "crests"
    missing: list[dict[str, Any]] = []
    seen_en: set[str] = set()

    for pkg in (standings_items or []):
        if not isinstance(pkg, dict):
            continue
        league = str(pkg.get("fd_code") or pkg.get("competition") or pkg.get("name") or "")
        for t in (pkg.get("teams") or []):
            if not isinstance(t, dict):
                continue
            nm_en = str(t.get("nameEn") or t.get("name_en") or t.get("name") or "").strip()
            if not nm_en:
                continue
            low = nm_en.lower()
            if low in seen_en:
                continue
            seen_en.add(low)

            known_code = name_to_code.get(low, "").lower()
            candidates = {low} | ({known_code} if known_code else set())

            gaps: list[str] = []
            if low not in gl_names:
                gaps.append("glossary_fa.json")
            if ti_keys and not (candidates & ti_keys):
                gaps.append("team_identities.json")
            if tm_keys and not (candidates & tm_keys):
                gaps.append("team_mapping.json")
            if tv_keys and not (candidates & tv_keys):
                gaps.append("team_venues.json")

            if gaps:
                code = name_to_code.get(low) or suggest_safe_club_code(nm_en, existing_codes)
                existing_codes.add(code)
                has_crest = bool(
                    crest_dir.exists()
                    and any((crest_dir / f"{code}{ext}").exists() for ext in (".png", ".svg", ".webp"))
                )
                if not has_crest:
                    gaps.append("brand/crests/")
                missing.append({
                    "league": league,
                    "name_en": nm_en,
                    "suggested_code": code,
                    "missing_in": gaps,
                })
    return missing


def format_promoted_clubs_report_fa(missing: list[dict[str, Any]]) -> str:
    """گزارش خوانای فارسی برای دستور `python run.py sync-promoted-clubs`."""
    if not missing:
        return "✅ تمام باشگاه‌های جداول زنده در هر ۴ فایل پیکربندی و پوشهٔ لوگوها ثبت و متقارن هستند."
    lines = [
        f"🆕 <b>باشگاه‌های صعودکرده / نیازمند ثبت ({len(missing)} مورد):</b>",
    ]
    for m in missing[:20]:
        lines.append(
            f"• [{m['league']}] <b>{m['name_en']}</b> → کد پیشنهادی: <code>{m['suggested_code']}</code> | کمبودها: {', '.join(m['missing_in'])}"
        )
    return "\n".join(lines)
