"""بررسی یک زیپ تحویل در برابر مانیفست SHA-256 داخل خودش (فقط کتابخانهٔ استاندارد).

Usage:
    python tools/release_validator.py <archive.zip> [--extract DIR] [--json]

ابزار مستقل از وابستگی‌های پروژه است تا روی هر ماشین فقط با پایتون قابل اجرا باشد:
هر ورودی از نظر CRC خوانده می‌شود، مسیرهای تکراری و ناامن گزارش می‌شوند و هر سطر
مانیفست (مسیر، اندازه، SHA-256) با همان ورودی مقایسه می‌شود؛ با ``--extract`` همین
مقایسه روی فایل‌های استخراج‌شده روی دیسک تکرار می‌شود. خط آخر خروجی یک خلاصهٔ ASCII
است و کد خروج بدون مشکل ۰، با مشکل ۱ و آرشیو غیرقابل‌خواندن ۲.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
import zlib
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath

MANIFEST_NAME = "MANIFEST.json"
MANIFEST_FORMAT = 1
_CHUNK = 1 << 20
MAX_PRINTED_PROBLEMS = 50
_DRIVE = re.compile(r"^[A-Za-z]:")
_READ_ERRORS = (zipfile.BadZipFile, zlib.error, EOFError)


@dataclass
class ValidationReport:
    """نتیجهٔ بررسی: شمارنده‌ها، فهرست مشکلات و وضعیت نهایی."""

    archive: str
    rows: int = 0
    mismatches: int = 0
    duplicates: int = 0
    unlisted: int = 0
    crc_errors: int = 0
    unsafe: int = 0
    extracted: int = 0
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems

    @property
    def summary(self) -> str:
        result = "OK" if self.ok else "FAIL"
        return (
            f"rows={self.rows} mismatches={self.mismatches} duplicates={self.duplicates}"
            f" unlisted={self.unlisted} crc_errors={self.crc_errors} unsafe={self.unsafe}"
            f" result={result}"
        )


def _ascii(text: str) -> str:
    """خروجی خط فرمان ASCII می‌ماند؛ نام‌های غیر ASCII به صورت escape چاپ می‌شوند."""
    return text.encode("ascii", "backslashreplace").decode("ascii")


def _is_unsafe(name: str) -> bool:
    """مسیر مطلق، مسیر ویندوزی (درایو یا بک‌اسلش) یا بالارونده از پوشهٔ استخراج."""
    return (
        name.startswith("/")
        or "\\" in name
        or bool(_DRIVE.match(name))
        or ".." in PurePosixPath(name).parts
    )


def _digest_file(path: Path) -> tuple[int, str]:
    """اندازه و SHA-256 یک فایل روی دیسک، به‌صورت جریانی."""
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        while chunk := fh.read(_CHUNK):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def validate_archive(zip_path: Path | str, *, extract_dir: Path | str | None = None) -> ValidationReport:
    """زیپ را در برابر مانیفست داخلی‌اش می‌سنجد؛ با ``extract_dir`` فایل‌ها را هم بیرون می‌آورد."""
    path = Path(zip_path)
    report = ValidationReport(archive=str(path))
    problems = report.problems

    with zipfile.ZipFile(path) as zf:
        infos = [info for info in zf.infolist() if not info.is_dir()]
        names = [info.filename for info in infos]

        counts = Counter(names)
        for name, count in sorted(counts.items()):
            if count > 1:
                report.duplicates += 1
                problems.append(f"duplicate: {_ascii(name)}")
        safe = {name for name in names if not _is_unsafe(name)}
        for name in sorted(set(names) - safe):
            report.unsafe += 1
            problems.append(f"unsafe: {_ascii(name)}")

        # CRC هر ورودی هنگام خواندن سنجیده می‌شود؛ اندازه و هش همین‌جا نگه داشته می‌شود
        digests: dict[str, tuple[int, str]] = {}
        for name in sorted(safe):
            digest = hashlib.sha256()
            size = 0
            try:
                with zf.open(zf.getinfo(name)) as fh:
                    while chunk := fh.read(_CHUNK):
                        digest.update(chunk)
                        size += len(chunk)
            except _READ_ERRORS:
                report.crc_errors += 1
                problems.append(f"crc: {_ascii(name)}")
                continue
            digests[name] = (size, digest.hexdigest())

        rows: list = []
        manifest_ok = False
        if MANIFEST_NAME not in counts:
            problems.append(f"manifest missing: {MANIFEST_NAME}")
        else:
            try:
                manifest = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
                rows = manifest["files"]
                manifest_ok = True
                if manifest.get("file_count") != len(rows):
                    problems.append(
                        f"file_count: manifest={manifest.get('file_count')} rows={len(rows)}"
                    )
                if manifest.get("format") != MANIFEST_FORMAT:
                    problems.append(f"manifest format: {manifest.get('format')}")
            except (*_READ_ERRORS, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
                problems.append(f"manifest unreadable: {type(exc).__name__}")

        report.rows = len(rows)
        listed: set[str] = set()
        parsed: dict[str, tuple[int, str]] = {}
        for row in rows:
            try:
                rel = str(row["path"])
                size = int(row["size"])
                sha256 = str(row["sha256"]).lower()
            except (KeyError, TypeError, ValueError):
                report.mismatches += 1
                problems.append(f"manifest row malformed: {_ascii(json.dumps(row)[:80])}")
                continue
            if rel in listed:
                report.duplicates += 1
                problems.append(f"duplicate: {_ascii(rel)}")
                continue
            listed.add(rel)
            if _is_unsafe(rel):
                report.unsafe += 1
                problems.append(f"unsafe: {_ascii(rel)}")
                continue
            parsed[rel] = (size, sha256)
            if rel not in digests:
                # ورودیِ دچار خطای CRC یا ناامن بالاتر گزارش شده است؛ ورودیِ غایب ناهمخوانی است
                if rel not in names:
                    report.mismatches += 1
                    problems.append(f"missing: {_ascii(rel)}")
                continue
            actual_size, actual_sha256 = digests[rel]
            row_bad = False
            if size != actual_size:
                problems.append(f"size: {_ascii(rel)}")
                row_bad = True
            if sha256 != actual_sha256:
                problems.append(f"sha256: {_ascii(rel)}")
                row_bad = True
            if row_bad:
                report.mismatches += 1

        # بدون مانیفست خوانا، «فهرست‌نشده» معنا ندارد (همهٔ ورودی‌ها چنین‌اند) و فقط همان یک مشکل گزارش می‌شود
        if manifest_ok:
            for name in sorted(set(names) - listed - {MANIFEST_NAME}):
                report.unlisted += 1
                problems.append(f"unlisted: {_ascii(name)}")

        if extract_dir is not None:
            target = Path(extract_dir)
            target.mkdir(parents=True, exist_ok=True)
            for name in sorted(safe):
                destination = target.joinpath(*PurePosixPath(name).parts)
                destination.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(zf.getinfo(name)) as src, destination.open("wb") as dst:
                    while chunk := src.read(_CHUNK):
                        dst.write(chunk)
                report.extracted += 1
            for name in sorted(listed):
                destination = target.joinpath(*PurePosixPath(name).parts)
                if not destination.is_file():
                    problems.append(f"disk missing: {_ascii(name)}")
                    continue
                actual_size, actual_sha256 = _digest_file(destination)
                size, sha256 = parsed[name]
                if size != actual_size:
                    problems.append(f"disk size: {_ascii(name)}")
                if sha256 != actual_sha256:
                    problems.append(f"disk sha256: {_ascii(name)}")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify a release ZIP against the SHA-256 manifest stored inside it."
    )
    parser.add_argument("archive", type=Path, help="path to the .zip file to verify")
    parser.add_argument(
        "--extract",
        type=Path,
        default=None,
        help="also extract the archive into this directory and verify each manifest row on disk",
    )
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    args = parser.parse_args(argv)

    if not args.archive.is_file():
        print(f"error: archive not found: {_ascii(str(args.archive))}")
        return 2
    try:
        report = validate_archive(args.archive, extract_dir=args.extract)
    except zipfile.BadZipFile as exc:
        print(f"error: not a readable ZIP: {_ascii(str(exc))}")
        return 2
    if args.json:
        print(json.dumps(asdict(report), indent=2))
    else:
        shown = report.problems[:MAX_PRINTED_PROBLEMS]
        for problem in shown:
            print(f"  - {problem}")
        hidden = len(report.problems) - len(shown)
        if hidden:
            print(f"  - ... and {hidden} more (use --json for the full list)")
        print(report.summary)
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
