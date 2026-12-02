"""ساخت فایل زیپ نسخه‌دار و سبک تحویل پروژه XGPedia (بدون فایل‌های سنگین، موقت، اسرار و اسناد کهنه)."""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

SKIP_DIRS: frozenset[str] = frozenset({
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".pytest_tmp_run",
    ".ruff_cache", ".mypy_cache", ".idea", ".vscode", ".zcode", "dist", "build",
    "htmlcov", "design_masters", "data", "output", "logs", "backups", "tmp",
    "assets", "player_photos", "crests", "backgrounds", "fonts", "node_modules",
})

SKIP_EXTS: frozenset[str] = frozenset({
    ".pyc", ".pyo", ".sqlite", ".sqlite-wal", ".sqlite-shm", ".db",
    ".mp4", ".mov", ".webm", ".mp3", ".wav", ".m4a", ".ogg",
    ".zip", ".log", ".tmp", ".bak", ".orig", ".key", ".p12", ".pfx", ".coverage",
})

SKIP_FILES: frozenset[str] = frozenset({
    ".env", ".env.local", ".env.prod", ".env.production",
    "XGPedia_handoff.zip", "ig_session.json", "x_tokens.json",
    "cookies.json", "session.json", "NEW_CHAT_PROMPT.txt",
    "CHANGELOG_v0.84_to_v0.95.2_FA.md",
    "CHANGELOG_v0.84_to_v0.95.7_FA.md",
    "CHANGELOG_v0.84_to_v0.99.0_FA.md",
    "CHANGELOG_v0.84_to_v0.99.8_FA.md",
})

SKIP_REL: frozenset[str] = frozenset({
    "docs/PROJECT_BIBLE_AND_ROADMAP.md",
})


def build_handoff_zip(root: Path | None = None) -> Path:
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    pt = base / "pyproject.toml"
    m = re.search(r'^\s*version\s*=\s*"([^"]+)"', pt.read_text(encoding="utf-8"), re.M) if pt.exists() else None
    ver = m.group(1).strip() if m else "dev"
    out = base / f"XGPedia_v{ver}_handoff.zip"

    count = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(base)
            rel_posix = rel.as_posix()
            if rel_posix in SKIP_REL or p.name in SKIP_FILES or p.name == out.name:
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
            zf.write(p, rel_posix)
            count += 1

    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"OK -> {out.resolve()} (v{ver} | {count} files | {size_mb:.2f} MB)")
    return out


if __name__ == "__main__":
    build_handoff_zip()
