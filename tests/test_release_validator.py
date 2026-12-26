"""Stage Two - Phase 1 / BUILD-03: release ZIP and manifest come from one source.

زیپ تحویل و مانیفست SHA-256 آن باید از یک فهرست واحد ساخته شوند و ابزار مستقل
``tools/release_validator.py`` هر سطر مانیفست را در برابر فایلِ استخراج‌شده بسنجد:
تعداد سطرها، ناهمخوانی، مسیر تکراری، ورودیِ فهرست‌نشده و خطای CRC. تست‌های منفی
هر خرابی را جداگانه در یک کپی دست‌کاری‌شده از زیپ سالم ایجاد می‌کنند.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from tools.build_handoff_zip import MANIFEST_NAME, build_handoff_zip
from tools.release_validator import validate_archive

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "tools" / "release_validator.py"
EXPECTED_FILES = ("README.md", "docs/notes.txt", "pyproject.toml", "src/pkg/__init__.py", "src/pkg/fa.py")
# فایل‌هایی که فیلترهای زیپ تحویل کنار می‌گذارند: نام، پسوند/پوشهٔ داده و پوشهٔ IDE
SKIPPED_FILES = (".env", "data/dev.sqlite", ".idea/ws.xml")


def _fake_project(tmp_path: Path) -> Path:
    """یک درخت کوچک نمونه با همان فایل‌هایی که فیلترهای زیپ باید نگه دارند یا کنار بگذارند."""
    base = tmp_path / "proj"
    files = {
        "pyproject.toml": '[project]\nname = "demo"\nversion = "1.2.3"\n',
        "README.md": "# demo\n",
        "src/pkg/__init__.py": "VALUE = 1\n",
        "src/pkg/fa.py": "TERM = 'ضدحمله'\n",
        "docs/notes.txt": "notes\n",
        ".env": "SECRET=1\n",
        "data/dev.sqlite": "not really sqlite\n",
        ".idea/ws.xml": "<x/>\n",
    }
    for rel, text in files.items():
        (base / rel).parent.mkdir(parents=True, exist_ok=True)
        (base / rel).write_text(text, encoding="utf-8")
    return base


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _rewrite(
    src: Path,
    dst: Path,
    *,
    replace: dict[str, bytes] | None = None,
    extra: tuple[tuple[str, bytes], ...] = (),
    drop: tuple[str, ...] = (),
    repeat: str | None = None,
) -> None:
    """ساخت زیپ دست‌کاری‌شده از روی زیپ سالم: جایگزینی، حذف، تکرار یا افزودن یک ورودی."""
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            name = info.filename
            if name in drop:
                continue
            data = replace[name] if replace and name in replace else zin.read(name)
            entry = zipfile.ZipInfo(name, date_time=info.date_time)
            entry.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(entry, data)
            if name == repeat:
                again = zipfile.ZipInfo(name, date_time=info.date_time)
                again.compress_type = zipfile.ZIP_DEFLATED
                zout.writestr(again, data)
        for name, data in extra:
            entry = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(entry, data)


def _corrupt_stored_byte(src: Path, dst: Path, member: str) -> None:
    """خراب کردن یک بایت از دادهٔ ورودیِ فشرده‌نشده تا CRC همان ورودی با محتوا نخواند."""
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w") as zout:
        for info in zin.infolist():
            entry = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            entry.compress_type = zipfile.ZIP_STORED
            zout.writestr(entry, zin.read(info.filename))
        header_offset = zout.getinfo(member).header_offset
    raw = bytearray(dst.read_bytes())
    # سرآیند محلی: ۳۰ بایت ثابت + طول نام (آفست ۲۶) + طول فیلد extra (آفست ۲۸)، سپس داده
    name_len = int.from_bytes(raw[header_offset + 26 : header_offset + 28], "little")
    extra_len = int.from_bytes(raw[header_offset + 28 : header_offset + 30], "little")
    data_offset = header_offset + 30 + name_len + extra_len
    raw[data_offset] ^= 0x01
    dst.write_bytes(raw)


def _run_cli(zip_path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(VALIDATOR), str(zip_path)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_zip_and_manifest_come_from_one_source(tmp_path: Path) -> None:
    """هر ورودی غیر از مانیفست دقیقاً یک سطر با اندازه و SHA-256 همان بایت‌ها داشته باشد."""
    base = _fake_project(tmp_path)
    out = build_handoff_zip(root=base)
    assert out == base / "XGPedia_v1.2.3_handoff.zip"
    with zipfile.ZipFile(out) as zf:
        names = [n for n in zf.namelist() if n != MANIFEST_NAME]
        manifest = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
        rows = manifest["files"]
        assert sorted(names) == sorted(EXPECTED_FILES)
        for skipped in SKIPPED_FILES:
            assert skipped not in names
        assert manifest["algorithm"] == "sha256"
        assert manifest["file_count"] == len(EXPECTED_FILES) == len(rows)
        assert sorted(row["path"] for row in rows) == sorted(names)
        for row in rows:
            data = zf.read(row["path"])
            assert row["size"] == len(data) == (base / row["path"]).stat().st_size
            assert row["sha256"] == _sha256(data) == _sha256((base / row["path"]).read_bytes())


def test_validator_reports_row_count_and_zero_mismatches(tmp_path: Path) -> None:
    """معیار پذیرش: شمارندهٔ سطرها درست و شمارندهٔ ناهمخوانی صفر، در حافظه و روی فایل‌های استخراج‌شده."""
    out = build_handoff_zip(root=_fake_project(tmp_path))
    report = validate_archive(out)
    assert report.ok
    assert report.summary == (
        "rows=5 mismatches=0 duplicates=0 unlisted=0 crc_errors=0 unsafe=0 result=OK"
    )
    assert report.problems == []

    extract_dir = tmp_path / "extracted"
    on_disk = validate_archive(out, extract_dir=extract_dir)
    assert on_disk.ok and on_disk.rows == 5
    assert all((extract_dir / name).is_file() for name in EXPECTED_FILES)


def test_validator_cli_exits_zero_on_a_good_archive(tmp_path: Path) -> None:
    """خط فرمانِ ابزار مستقل (فقط کتابخانهٔ استاندارد) روی زیپ سالم کد ۰ و خلاصهٔ OK می‌دهد."""
    out = build_handoff_zip(root=_fake_project(tmp_path))
    proc = _run_cli(out)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "rows=5 mismatches=0" in proc.stdout and "result=OK" in proc.stdout
    assert proc.stdout.isascii()


def test_validator_detects_a_modified_file(tmp_path: Path) -> None:
    """معیار پذیرش: فایلی که محتوایش بعد از ساخت مانیفست عوض شده، ناهمخوان و FAIL است."""
    good = build_handoff_zip(root=_fake_project(tmp_path))
    tampered = tmp_path / "tampered.zip"
    _rewrite(good, tampered, replace={"src/pkg/fa.py": b"TERM = 'x'\n"})
    report = validate_archive(tampered)
    assert not report.ok
    assert report.rows == 5
    assert report.mismatches == 1
    assert "sha256: src/pkg/fa.py" in report.problems
    proc = _run_cli(tampered)
    assert proc.returncode == 1
    assert "result=FAIL" in proc.stdout


def test_validator_detects_size_tampering_in_manifest(tmp_path: Path) -> None:
    """اگر فقط اندازهٔ یک سطر مانیفست عوض شود، همان سطر ناهمخوان گزارش می‌شود."""
    good = build_handoff_zip(root=_fake_project(tmp_path))
    with zipfile.ZipFile(good) as zf:
        manifest = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
    for row in manifest["files"]:
        if row["path"] == "README.md":
            row["size"] += 1
    tampered = tmp_path / "size.zip"
    _rewrite(good, tampered, replace={MANIFEST_NAME: json.dumps(manifest).encode("utf-8")})
    report = validate_archive(tampered)
    assert not report.ok
    assert report.mismatches == 1
    assert "size: README.md" in report.problems


def test_validator_detects_duplicate_paths(tmp_path: Path) -> None:
    """دو ورودی با یک مسیر (که خواننده‌ها یکی را بی‌صدا نادیده می‌گیرند) گزارش می‌شود."""
    good = build_handoff_zip(root=_fake_project(tmp_path))
    duplicated = tmp_path / "duplicate.zip"
    # خودِ zipfile هم هشدار «Duplicate name» می‌دهد؛ همین هشدار نشان می‌دهد ورودی واقعاً تکرار شده است
    with pytest.warns(UserWarning, match="Duplicate name"):
        _rewrite(good, duplicated, repeat="README.md")
    report = validate_archive(duplicated)
    assert not report.ok
    assert report.duplicates == 1
    assert "duplicate: README.md" in report.problems


def test_validator_detects_unlisted_entries_and_missing_rows(tmp_path: Path) -> None:
    """ورودی‌ای که در مانیفست نیست و سطری که ورودی ندارد، هر دو گزارش می‌شوند."""
    good = build_handoff_zip(root=_fake_project(tmp_path))
    with_extra = tmp_path / "extra.zip"
    _rewrite(good, with_extra, extra=(("evil.py", b"print(1)\n"),))
    report = validate_archive(with_extra)
    assert not report.ok
    assert report.unlisted == 1
    assert "unlisted: evil.py" in report.problems

    with_missing = tmp_path / "missing.zip"
    _rewrite(good, with_missing, drop=("README.md",))
    report = validate_archive(with_missing)
    assert not report.ok
    assert report.mismatches == 1
    assert "missing: README.md" in report.problems


def test_validator_detects_crc_error(tmp_path: Path) -> None:
    """خرابی بایت داده (CRC) جدا از ناهمخوانی مانیفست و با نام همان ورودی گزارش می‌شود."""
    good = build_handoff_zip(root=_fake_project(tmp_path))
    corrupted = tmp_path / "corrupted.zip"
    _corrupt_stored_byte(good, corrupted, "src/pkg/fa.py")
    report = validate_archive(corrupted)
    assert not report.ok
    assert report.crc_errors == 1
    assert report.mismatches == 0
    assert "crc: src/pkg/fa.py" in report.problems


def test_validator_rejects_archive_without_manifest(tmp_path: Path) -> None:
    """زیپ بدون مانیفست قابل تأیید نیست."""
    good = build_handoff_zip(root=_fake_project(tmp_path))
    bare = tmp_path / "bare.zip"
    _rewrite(good, bare, drop=(MANIFEST_NAME,))
    report = validate_archive(bare)
    assert not report.ok
    # بدون مانیفست، ورودی‌ها یکی‌یکی «فهرست‌نشده» گزارش نمی‌شوند؛ فقط همین یک مشکل کافی است
    assert report.problems == [f"manifest missing: {MANIFEST_NAME}"]
    assert report.rows == 0 and report.unlisted == 0


def test_validator_refuses_unsafe_paths(tmp_path: Path) -> None:
    """مسیرِ خارج از پوشهٔ استخراج (zip-slip) گزارش می‌شود و روی دیسک نوشته نمی‌شود."""
    good = build_handoff_zip(root=_fake_project(tmp_path))
    unsafe = tmp_path / "unsafe.zip"
    _rewrite(good, unsafe, extra=(("../escape.txt", b"x\n"),))
    extract_dir = tmp_path / "extracted"
    report = validate_archive(unsafe, extract_dir=extract_dir)
    assert not report.ok
    assert report.unsafe == 1
    assert "unsafe: ../escape.txt" in report.problems
    assert not (tmp_path / "escape.txt").exists()
    assert not (extract_dir / "escape.txt").exists()
