"""فاز ۷ / TEST-01 — گیت پیکسلی کارت‌های مرجع.

بدون فونت، مرورگر یا تصویر مرجع، هر کارت با دلیل نام‌دار skip می‌شود. تست‌های «خودِ گیت»
(مقایسه‌گر و گرفتن تغییر تزریقی) به فونت و مرجع نیاز ندارند.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from tests.conftest import require_chromium
from tools import pixel_gate
from tools.build_handoff_zip import collect_files
from tools.card_html_pins import PINS_FILE

CARDS = sorted(
    key.split("|")[0]
    for key in json.loads(PINS_FILE.read_text(encoding="utf-8"))
    if key.endswith(f"|{pixel_gate.FMT}")
)


def _png(path: Path, size: tuple[int, int] = (200, 200), patch: tuple[int, int] | None = None) -> Path:
    """زمینهٔ تیره؛ ``patch=(ضلع, روشنایی)`` یک مربع تزریق می‌کند."""
    image = Image.new("RGB", size, (10, 10, 10))
    if patch:
        side, level = patch
        image.paste((level, 10, 10), (0, 0, side, side))
    image.save(path)
    return path


def test_compare_accepts_identical_and_sub_tolerance_noise(tmp_path: Path) -> None:
    golden = _png(tmp_path / "a.png")
    assert pixel_gate.compare(golden, _png(tmp_path / "b.png")) is None
    assert pixel_gate.compare(golden, _png(tmp_path / "c.png", patch=(200, 20))) is None


def test_compare_catches_injected_change_and_writes_diff(tmp_path: Path) -> None:
    golden = _png(tmp_path / "a.png")
    changed = _png(tmp_path / "b.png", patch=(10, 200))
    problem = pixel_gate.compare(golden, changed, tmp_path / "diff.png")
    assert problem and "100" in problem
    assert (tmp_path / "diff.png").is_file()


def test_compare_rejects_size_change(tmp_path: Path) -> None:
    assert pixel_gate.compare(_png(tmp_path / "a.png"), _png(tmp_path / "b.png", size=(200, 201)))


def test_missing_fonts_are_named(tmp_path: Path) -> None:
    assert pixel_gate.missing_fonts(tmp_path) == [f"brand/fonts/{n}" for n in pixel_gate.FONT_FILES]
    fonts = tmp_path / "brand" / "fonts"
    fonts.mkdir(parents=True)
    for name in pixel_gate.FONT_FILES[1:]:
        (fonts / name).write_bytes(b"x")
    assert pixel_gate.missing_fonts(tmp_path) == [f"brand/fonts/{pixel_gate.FONT_FILES[0]}"]


def test_browser_screenshot_is_stable_and_detects_css_change(tmp_path: Path) -> None:
    require_chromium()
    html = '<body style="margin:0;background:#101010"><div style="width:120px;height:60px;background:{}"></div>'
    pixel_gate.screenshot_pages(
        {"a": html.format("#c00"), "b": html.format("#c00"), "c": html.format("#00c")}, tmp_path, (200, 100)
    )
    assert pixel_gate.compare(tmp_path / "a.png", tmp_path / "b.png") is None
    assert pixel_gate.compare(tmp_path / "a.png", tmp_path / "c.png")


@pytest.fixture(scope="module")
def current_cards(tmp_path_factory: pytest.TempPathFactory) -> Path:
    reason = pixel_gate.skip_reason()
    if reason:
        pytest.skip(reason)
    out = tmp_path_factory.mktemp("pixel_current")
    pixel_gate.render_current(out)
    return out


@pytest.mark.parametrize("card", CARDS)
def test_card_matches_pixel_golden(card: str, current_cards: Path, tmp_path: Path) -> None:
    golden = pixel_gate.baseline_dir() / f"{card}.png"
    assert golden.is_file(), f"تصویر مرجع ندارد: {golden.name} (python tools/pixel_gate.py --write)"
    problem = pixel_gate.compare(golden, current_cards / f"{card}.png", tmp_path / f"{card}.diff.png")
    assert problem is None, f"{card}: {problem} | {tmp_path}"


def test_failed_render_keeps_previous_golden(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    old = _png(tmp_path / "standings.png")
    monkeypatch.setattr(pixel_gate, "baseline_dir", lambda: tmp_path)
    monkeypatch.setattr(pixel_gate, "missing_fonts", lambda: [])
    monkeypatch.setattr(pixel_gate, "chromium_major", lambda: "1")

    def boom(out_dir: Path) -> list[str]:
        raise RuntimeError("render failed")

    monkeypatch.setattr(pixel_gate, "render_current", boom)
    with pytest.raises(RuntimeError):
        pixel_gate.write_baseline()
    assert old.is_file()


def test_local_goldens_stay_out_of_handoff(tmp_path: Path) -> None:
    golden = tmp_path / "tests" / "fixtures" / "phase7" / "pixel" / "win32" / "standings.png"
    golden.parent.mkdir(parents=True)
    golden.write_bytes(b"x")
    (tmp_path / "tests" / "keep.py").write_text("", encoding="utf-8")
    assert [rel for _, rel in collect_files(tmp_path, "out.zip")] == ["tests/keep.py"]
