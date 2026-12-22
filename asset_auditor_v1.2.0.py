#!/usr/bin/env python3
"""Read-only, streaming inventory and asset-reference auditor for XGPedia.

v1.2.0: bounds reference regexes and skips searching generated data trees. Streams the
project tree, reports progress, avoids materializing every file path in memory, and checks Windows junctions and symbolic links.
No project files are modified.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Iterable

VERSION = "1.2.0"
SKIP_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".nox",
    "node_modules", ".idea", ".vscode", "site-packages",
}
TEXT_EXTS = {
    ".py", ".pyi", ".js", ".jsx", ".ts", ".tsx", ".html", ".htm",
    ".css", ".scss", ".sass", ".json", ".jsonc", ".yaml", ".yml",
    ".toml", ".ini", ".cfg", ".xml", ".svg", ".md", ".txt", ".jinja",
    ".j2", ".sql", ".sh", ".bat", ".ps1",
}
ASSET_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff",
    ".avif", ".ico", ".svg", ".woff", ".woff2", ".ttf", ".otf", ".eot",
    ".mp3", ".wav", ".ogg", ".mp4", ".webm", ".mov", ".pdf",
}
# Every repeated token component is length-bounded. The previous unbounded
# pattern could take an extremely long time on long path-free JSON strings.
ASSET_SUFFIX = r"(?:png|jpe?g|webp|gif|bmp|tiff?|avif|ico|svg|woff2?|ttf|otf|eot|mp3|wav|ogg|mp4|webm|mov|pdf)"
PATH_TOKEN_RE = re.compile(
    rf"(?i)(?:[A-Z0-9_.@+ -]{{1,120}}[/\\]){{1,8}}[A-Z0-9_.@+ -]{{1,120}}\.{ASSET_SUFFIX}"
)
BASENAME_RE = re.compile(
    rf"(?i)(?<![A-Z0-9_.-])[A-Z0-9_.-]{{1,180}}\.{ASSET_SUFFIX}(?![A-Z0-9_.-])"
)
SECRET_PARTS = {".git", ".venv", "venv", "secrets", "secret", "sessions", ".sessions"}


def rel_posix(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def category_for(rel: str) -> str:
    p = rel.lower().replace("\\", "/")
    parts = set(p.split("/"))
    ext = Path(p).suffix.lower()
    if "design_masters" in parts or "design-master" in p:
        return "design_masters"
    if "player_photos" in parts or "player-photos" in p or "portraits" in parts:
        return "player_photos"
    if "crests" in parts or "badges" in parts or "logos" in parts:
        return "crests_logos"
    if "backgrounds" in parts or "background" in parts:
        return "backgrounds"
    if "fonts" in parts or ext in {".woff", ".woff2", ".ttf", ".otf", ".eot"}:
        return "fonts"
    if ext in ASSET_EXTS:
        if ext in {".mp3", ".wav", ".ogg", ".mp4", ".webm", ".mov"}:
            return "audio_video"
        if ext == ".pdf":
            return "documents_pdf"
        return "images_other"
    return "other"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_text_read(path: Path, max_bytes: int) -> str | None:
    try:
        if path.stat().st_size > max_bytes:
            return None
        raw = path.read_bytes()
        if b"\x00" in raw[:8192]:
            return None
        return raw.decode("utf-8-sig", errors="replace")
    except (OSError, UnicodeError):
        return None


def is_secretish(rel: str) -> bool:
    parts = set(rel.lower().replace("\\", "/").split("/"))
    return bool(parts & SECRET_PARTS) or Path(rel).name.lower() in {".env", "credentials.json", "secrets.json"}


def is_generated_data_reference_scan(rel: str) -> bool:
    """Avoid content-searching generated payload/cache trees; still inventory them."""
    parts = rel.lower().replace("\\", "/").split("/")
    for index, part in enumerate(parts[:-1]):
        if part in {"cache", "logs", "backups", "sessions", "exports"}:
            return True
        if part == "raw" and index > 0 and parts[index - 1] in {"data", "payloads"}:
            return True
    return False


def is_junction(path: str) -> bool:
    # os.path.isjunction exists on modern Python for Windows; gracefully fall back.
    checker = getattr(os.path, "isjunction", None)
    if checker is None:
        return False
    try:
        return bool(checker(path))
    except OSError:
        return False


def write_csv(path: Path, fieldnames: list[str], rows: Iterable[dict]) -> int:
    count = 0
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
            count += 1
    return count


def audit(
    root: Path,
    out_dir: Path,
    hash_duplicates: bool,
    max_text_bytes: int,
    progress_every: int,
    extra_skip_dirs: set[str],
) -> dict:
    root = root.resolve()
    out_dir = out_dir.resolve()
    if not root.is_dir():
        raise ValueError(f"Project directory does not exist: {root}")
    if out_dir == root or root in out_dir.parents:
        raise ValueError("Report directory must be outside the project root.")
    out_dir.mkdir(parents=True, exist_ok=True)

    inventory_path = out_dir / "asset_inventory.csv"
    inventory_fields = ["path", "size_bytes", "extension", "category"]
    by_size: dict[int, list[tuple[Path, str]]] = defaultdict(list)
    asset_files: list[tuple[Path, str, int, str]] = []
    referenced_paths: set[str] = set()
    referenced_basenames: set[str] = set()
    category_counts: dict[str, int] = defaultdict(int)
    category_bytes: dict[str, int] = defaultdict(int)
    total_bytes = 0
    total_files = 0
    scanned_text_files = 0
    skipped_text_files = 0
    skipped_generated_data_text_files = 0
    errors = 0
    started = time.monotonic()

    print(f"Starting read-only scan: {root}", flush=True)
    print(f"Progress is printed every {progress_every:,} files.", flush=True)

    with inventory_path.open("w", newline="", encoding="utf-8-sig") as inv_file:
        writer = csv.DictWriter(inv_file, fieldnames=inventory_fields)
        writer.writeheader()
        for current, dirs, names in os.walk(root, topdown=True, followlinks=False):
            kept_dirs = []
            for dirname in dirs:
                full_dir = os.path.join(current, dirname)
                if dirname in SKIP_DIRS or dirname in extra_skip_dirs:
                    continue
                if os.path.islink(full_dir) or is_junction(full_dir):
                    continue
                kept_dirs.append(dirname)
            dirs[:] = sorted(kept_dirs)

            for name in sorted(names):
                p = Path(current) / name
                try:
                    if p.is_symlink() or not p.is_file():
                        continue
                    stat = p.stat()
                except OSError:
                    errors += 1
                    continue

                rel = rel_posix(p, root)
                size = stat.st_size
                cat = category_for(rel)
                total_files += 1
                total_bytes += size
                category_counts[cat] += 1
                category_bytes[cat] += size
                writer.writerow({"path": rel, "size_bytes": size, "extension": p.suffix.lower(), "category": cat})

                if cat != "other":
                    asset_files.append((p, rel, size, cat))
                    if size > 0:
                        by_size[size].append((p, rel))

                if p.suffix.lower() in TEXT_EXTS and not is_secretish(rel):
                    if is_generated_data_reference_scan(rel):
                        # Raw provider payloads are not source-code asset references.
                        # They remain fully represented in the inventory CSV.
                        skipped_generated_data_text_files += 1
                    else:
                        content = safe_text_read(p, max_text_bytes)
                        if content is None:
                            skipped_text_files += 1
                        else:
                            scanned_text_files += 1
                            for token in PATH_TOKEN_RE.findall(content):
                                cleaned = token.strip(" \t\r\n\"'`[](){}<>,;:")
                                normalized = cleaned.replace("\\", "/").lstrip("./")
                                referenced_paths.add(normalized.lower())
                                referenced_basenames.add(Path(normalized).name.lower())
                            for token in BASENAME_RE.findall(content):
                                referenced_basenames.add(token.lower())

                if total_files % progress_every == 0:
                    elapsed = max(time.monotonic() - started, 0.001)
                    rate = total_files / elapsed
                    print(
                        f"Scanned {total_files:,} files | {total_bytes:,} bytes | "
                        f"text scanned {scanned_text_files:,} | {rate:,.0f} files/s | {rel}",
                        flush=True,
                    )

    # Candidate duplicates are limited to recognized assets, not every source/data file.
    duplicate_rows: list[dict] = []
    duplicate_groups = 0
    for size, entries in sorted(by_size.items()):
        if len(entries) < 2:
            continue
        if hash_duplicates:
            hashes: dict[str, list[str]] = defaultdict(list)
            for p, rel in entries:
                try:
                    hashes[sha256_file(p)].append(rel)
                except OSError:
                    errors += 1
            for digest, paths in sorted(hashes.items()):
                if len(paths) > 1:
                    duplicate_groups += 1
                    for rel in paths:
                        duplicate_rows.append({"size_bytes": size, "sha256": digest, "confidence": "exact_hash_match", "path": rel})
        else:
            duplicate_groups += 1
            for _, rel in entries:
                duplicate_rows.append({"size_bytes": size, "sha256": "", "confidence": "same_size_candidate_only", "path": rel})
    write_csv(out_dir / "duplicate_candidates.csv", ["size_bytes", "sha256", "confidence", "path"], duplicate_rows)

    missing_rows: list[dict] = []
    for token in sorted(referenced_paths):
        try:
            found = (root / Path(token)).exists()
        except (OSError, ValueError):
            found = False
        if not found:
            missing_rows.append({"reference_candidate": token, "found_from": "text_path_scan", "note": "Candidate only; may be runtime-relative or generated."})
    write_csv(out_dir / "missing_static_references.csv", ["reference_candidate", "found_from", "note"], missing_rows)

    orphan_rows: list[dict] = []
    for p, rel, size, cat in asset_files:
        low_parts = set(rel.lower().replace("\\", "/").split("/"))
        likely_asset_dir = bool(low_parts & {"brand", "assets", "static", "images", "fonts", "crests", "player_photos", "backgrounds", "design_masters"})
        if likely_asset_dir and rel.lower() not in referenced_paths and p.name.lower() not in referenced_basenames:
            orphan_rows.append({"path": rel, "size_bytes": size, "category": cat, "warning": "Unreferenced by static text scan only; do not delete without manual review."})
    write_csv(out_dir / "orphan_candidates_DO_NOT_DELETE.csv", ["path", "size_bytes", "category", "warning"], orphan_rows)

    elapsed = round(time.monotonic() - started, 2)
    summary = {
        "tool": "XGPedia Asset Auditor",
        "version": VERSION,
        "project_root": str(root),
        "read_only": True,
        "total_files": total_files,
        "total_size_bytes": total_bytes,
        "asset_files_counted": len(asset_files),
        "categories": {k: {"files": category_counts[k], "size_bytes": category_bytes[k]} for k in sorted(category_counts)},
        "scanned_text_files": scanned_text_files,
        "skipped_text_files_over_limit_or_unreadable": skipped_text_files,
        "skipped_generated_data_text_files_from_reference_scan": skipped_generated_data_text_files,
        "reference_path_candidates": len(referenced_paths),
        "missing_reference_candidates": len(missing_rows),
        "duplicate_groups": duplicate_groups,
        "duplicate_mode": "sha256_exact" if hash_duplicates else "same_size_asset_candidates_only",
        "orphan_candidates": len(orphan_rows),
        "scan_errors": errors,
        "elapsed_seconds": elapsed,
        "extra_skipped_directory_names": sorted(extra_skip_dirs),
        "reports": [
            "asset_inventory.csv",
            "missing_static_references.csv",
            "duplicate_candidates.csv",
            "orphan_candidates_DO_NOT_DELETE.csv",
        ],
        "important": [
            "Generated data/cache/log/backup/export text trees are inventoried but not searched for static asset references.",
            "Reference regex tokens are length-bounded to avoid pathological processing on long JSON strings.",
            "Missing references and orphan candidates are static-scan hints, not proof.",
            "Never delete an asset solely because it appears in the orphan report.",
            "No file contents are placed in the reports.",
            "Duplicate candidates cover recognized assets only; same-size is not proof of duplication unless SHA-256 mode is enabled.",
        ],
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Streaming, read-only XGPedia asset inventory and reference audit")
    ap.add_argument("project_root", help="Path to the complete local XGPedia project")
    ap.add_argument("--out", help="Report output directory (default: ./XGPedia_Audit_Reports)")
    ap.add_argument("--hash-duplicates", action="store_true", help="Hash same-size asset files to confirm exact duplicates; may take time")
    ap.add_argument("--max-text-mb", type=int, default=5, help="Skip text files larger than this size while scanning references (default: 5 MiB)")
    ap.add_argument("--progress-every", type=int, default=2000, help="Print progress every N scanned files (default: 2000)")
    ap.add_argument("--exclude-dir", action="append", default=[], help="Additional directory name to exclude; may be repeated")
    args = ap.parse_args()
    if args.max_text_mb < 1:
        ap.error("--max-text-mb must be at least 1")
    if args.progress_every < 1:
        ap.error("--progress-every must be at least 1")
    root = Path(args.project_root).expanduser()
    out = Path(args.out).expanduser() if args.out else Path.cwd() / "XGPedia_Audit_Reports"
    try:
        summary = audit(
            root, out, args.hash_duplicates, args.max_text_mb * 1024 * 1024,
            args.progress_every, set(args.exclude_dir),
        )
    except KeyboardInterrupt:
        print("\nCancelled by user. Partial inventory CSV may exist; do not treat it as a completed audit.", file=sys.stderr)
        return 130
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Audit completed in {summary['elapsed_seconds']} seconds.")
    print(f"Files: {summary['total_files']:,}; size: {summary['total_size_bytes']:,} bytes")
    print(
        f"Text files scanned: {summary['scanned_text_files']:,}; "
        f"skipped (size/unreadable): {summary['skipped_text_files_over_limit_or_unreadable']:,}; "
        f"generated-data text skipped: {summary['skipped_generated_data_text_files_from_reference_scan']:,}"
    )
    print(f"Reports: {out.resolve()}")
    print("Reminder: orphan/missing items are candidates for manual review, not deletion instructions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
