"""ساخت فایل زیپ نسخه‌دار و سبک تحویل پروژه XGPedia (بدون فایل‌های سنگین، موقت، اسرار و اسناد کهنه).

زیپ و مانیفست SHA-256 آن از یک فهرست واحد (``collect_files``) ساخته می‌شوند: هر فایل یک‌بار
خوانده می‌شود، همان بایت‌ها در زیپ نوشته و هش/اندازه‌اش ثبت می‌شود. در پایان، زیپِ ساخته‌شده
با ``tools/release_validator.py`` در برابر مانیفستش بررسی می‌شود و در صورت ناهمخوانی ساخت
با خطا تمام می‌شود.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

MANIFEST_NAME = "MANIFEST.json"
MANIFEST_FORMAT = 1

SKIP_DIRS: frozenset[str] = frozenset({
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".pytest_tmp_run",
    ".ruff_cache", ".mypy_cache", ".idea", ".vscode", ".zcode", "dist", "build",
    "htmlcov", "design_masters", "data", "output", "logs", "backups", "tmp",
    "assets", "pins_dump", "player_photos", "crests", "backgrounds", "fonts", "node_modules",
})

SKIP_EXTS: frozenset[str] = frozenset({
    ".pyc", ".pyo", ".sqlite", ".sqlite-wal", ".sqlite-shm", ".db",
    ".mp4", ".mov", ".webm", ".mp3", ".wav", ".m4a", ".ogg",
    ".zip", ".log", ".tmp", ".bak", ".orig", ".key", ".p12", ".pfx", ".coverage",
})

SKIP_FILES: frozenset[str] = frozenset({
    ".coverage", ".env", ".env.local", ".env.prod", ".env.production",
    "XGPedia_handoff.zip", "ig_session.json", "x_tokens.json",
    "cookies.json", "session.json", "NEW_CHAT_PROMPT.txt",
    "CHANGELOG_v0.84_to_v0.95.2_FA.md",
    "CHANGELOG_v0.84_to_v0.95.7_FA.md",
    "CHANGELOG_v0.84_to_v0.99.0_FA.md",
    "CHANGELOG_v0.84_to_v0.99.8_FA.md",
    # مانیفست همیشه در زمان ساخت تولید می‌شود؛ نسخهٔ استخراج‌شدهٔ کهنه نباید وارد زیپ شود
    MANIFEST_NAME,
})

SKIP_REL: frozenset[str] = frozenset({
    "docs/PROJECT_BIBLE_AND_ROADMAP.md",
})


def collect_files(base: Path, out_name: str) -> list[tuple[Path, str]]:
    """فهرست واحد فایل‌های تحویل (مسیر مطلق، مسیر نسبی با /)؛ زیپ و مانیفست هر دو از همین می‌آیند."""
    collected: list[tuple[Path, str]] = []
    for p in sorted(base.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(base)
        rel_posix = rel.as_posix()
        if rel_posix in SKIP_REL or p.name in SKIP_FILES or p.name == out_name:
            continue
        # تصاویر مرجع گیت پیکسلی مخصوص همین سیستم‌اند (TEST-01)
        if rel_posix.startswith("tests/fixtures/phase7/pixel/"):
            continue
        if p.name.startswith(".env.") and p.name != ".env.example":
            continue
        if p.suffix.lower() in SKIP_EXTS:
            continue
        if any(
            part in SKIP_DIRS or part.startswith(".pytest_tmp") or part.endswith(".egg-info")
            for part in rel.parts
        ):
            continue
        collected.append((p, rel_posix))
    return collected


def _load_validator():
    """ابزار بررسی در همان پوشه است؛ با مسیر لود می‌شود تا هم از خط فرمان و هم به‌صورت ماژول کار کند."""
    spec = importlib.util.spec_from_file_location(
        "xgpedia_release_validator", Path(__file__).with_name("release_validator.py")
    )
    module = importlib.util.module_from_spec(spec)
    # بدون ثبت در sys.modules، dataclassهای ماژول فضای نام خود را پیدا نمی‌کنند
    sys.modules[spec.name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def build_handoff_zip(root: Path | None = None) -> Path:
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    pt = base / "pyproject.toml"
    m = re.search(r'^\s*version\s*=\s*"([^"]+)"', pt.read_text(encoding="utf-8"), re.M) if pt.exists() else None
    ver = m.group(1).strip() if m else "dev"
    out = base / f"XGPedia_v{ver}_handoff.zip"

    entries = collect_files(base, out.name)
    rows: list[dict[str, object]] = []
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for p, rel_posix in entries:
            data = p.read_bytes()
            info = zipfile.ZipInfo.from_file(p, rel_posix)
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, data)
            rows.append({"path": rel_posix, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        manifest = {
            "format": MANIFEST_FORMAT,
            "project": "XGPedia",
            "version": ver,
            "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "algorithm": "sha256",
            "file_count": len(rows),
            "files": rows,
        }
        zf.writestr(MANIFEST_NAME, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    count = len(rows)
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"OK -> {out.resolve()} (v{ver} | {count} files | {size_mb:.2f} MB)")
    print(f"manifest -> {MANIFEST_NAME} ({count} rows | sha256)")
    report = _load_validator().validate_archive(out)
    print(report.summary)
    if not report.ok:
        raise SystemExit("handoff zip does not match its manifest")
    return out


if __name__ == "__main__":
    build_handoff_zip()
