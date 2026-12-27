"""BUILD-02 — فایل‌های تکراری `designs/` حذف شدند و مرجع‌ها در `studio_templates/` هستند (U4)."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_duplicate_design_files_are_gone() -> None:
    for name in ("pre_match", "post_match"):
        assert not (ROOT / "designs" / f"{name}_studio.html").exists()
        assert (ROOT / "studio_templates" / f"{name}.html").is_file()
