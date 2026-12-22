#!/usr/bin/env python3
"""Build a complete XGPedia source/assets package with explicit secret exclusions.

The builder preserves project outputs, brand assets, design masters, templates,
and raw source payloads. It excludes local credentials, sessions, databases,
private keys, caches and transient logs. No source files are modified.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

VERSION = "1.3.0"
SKIP_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".nox",
    "node_modules", ".idea", ".vscode", "site-packages",
}
SENSITIVE_DIRS = {"secrets", "secret", "sessions", ".sessions", "private_credentials"}
DATABASE_SUFFIXES = {".sqlite", ".sqlite3", ".db", ".sqlite-wal", ".sqlite-shm", ".db-wal", ".db-shm"}
PRIVATE_KEY_SUFFIXES = {".key", ".p12", ".pfx", ".jks", ".keystore"}
TRANSIENT_SUFFIXES = {".pyc", ".pyo", ".log", ".tmp", ".temp", ".swp", ".swo", ".bak", ".session", ".token"}
EXCLUDED_NAMES = {
    ".env", "credentials.json", "service-account.json", "id_rsa", "id_ed25519",
    "known_hosts", "authorized_keys",
}
PRESERVED_ENV_EXAMPLES = {".env.example", ".env.sample", ".env.template", ".env.dist"}
SAFE_PUBLIC_CERTS = {"config/certs/irib_ca_bundle.pem"}
COMPRESSED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov", ".mp3", ".wav",
    ".zip", ".gz", ".bz2", ".xz", ".7z", ".rar", ".woff", ".woff2", ".ttf", ".otf",
    ".pdf", ".sqlite", ".db",
}


def is_sensitive_json_name(name: str) -> bool:
    lower = name.lower()
    sensitive_terms = ("token", "session", "oauth", "credential", "secret", "service-account")
    return lower.endswith((".json", ".json5", ".yaml", ".yml", ".toml")) and any(t in lower for t in sensitive_terms)


def is_excluded(rel: str, is_dir: bool = False, size: int | None = None) -> tuple[bool, str]:
    normalized = rel.replace("\\", "/")
    p = Path(normalized)
    parts = [part.lower() for part in p.parts]
    name = p.name.lower()
    if any(part in SKIP_DIRS for part in parts):
        return True, "development_environment_or_cache"
    if any(part in SENSITIVE_DIRS for part in parts):
        return True, "sensitive_directory"
    if name in PRESERVED_ENV_EXAMPLES:
        return False, ""
    if name == ".env" or name.startswith(".env."):
        return True, "environment_secret_file"
    if name in EXCLUDED_NAMES or is_sensitive_json_name(name):
        return True, "credential_session_or_token_file"
    if not is_dir and (p.suffix.lower() in DATABASE_SUFFIXES):
        return True, "local_database_or_journal"
    if not is_dir and p.suffix.lower() in PRIVATE_KEY_SUFFIXES:
        return True, "private_key_or_keystore"
    if not is_dir and p.suffix.lower() == ".pem" and normalized not in SAFE_PUBLIC_CERTS:
        return True, "unverified_pem_or_private_key"
    if not is_dir and p.suffix.lower() in TRANSIENT_SUFFIXES:
        return True, "transient_log_or_generated_file"
    if not is_dir and name.endswith((".db-wal", ".db-shm", ".sqlite-wal", ".sqlite-shm")):
        return True, "local_database_or_journal"
    if not is_dir and size == 0 and name == "{out.resolve()}":
        # Preserve unknown zero-byte files by default; this is only diagnostic.
        return False, ""
    return False, ""


def collect_files(root: Path) -> tuple[list[Path], list[dict]]:
    included: list[Path] = []
    excluded: list[dict] = []
    for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
        base = Path(current)
        kept_dirs: list[str] = []
        for d in sorted(dirs):
            candidate = base / d
            rel = candidate.relative_to(root).as_posix()
            skip, reason = is_excluded(rel, is_dir=True)
            if skip or candidate.is_symlink():
                excluded.append({"path": rel, "reason": reason or "symlink_not_followed"})
            else:
                kept_dirs.append(d)
        dirs[:] = kept_dirs
        for name in sorted(files):
            path = base / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                excluded.append({"path": rel, "reason": "symlink_not_followed"})
                continue
            try:
                size = path.stat().st_size
                skip, reason = is_excluded(rel, size=size)
                if skip:
                    excluded.append({"path": rel, "reason": reason})
                    continue
                if path.is_file():
                    included.append(path)
            except OSError as exc:
                excluded.append({"path": rel, "reason": f"unreadable: {type(exc).__name__}"})
    included.sort(key=lambda x: x.relative_to(root).as_posix().casefold())
    return included, excluded


def sha256_stream(stream, sink=None) -> tuple[int, str]:
    digest = hashlib.sha256()
    total = 0
    while True:
        chunk = stream.read(1024 * 1024)
        if not chunk:
            break
        if sink is not None:
            sink.write(chunk)
        digest.update(chunk)
        total += len(chunk)
    return total, digest.hexdigest()


def build(root: Path, output: Path, progress_files: int = 100) -> dict:
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Project directory does not exist: {root}")
    output = output.expanduser().resolve()
    if root == output or root in output.parents:
        raise ValueError("Output ZIP must be outside the project root.")
    output.parent.mkdir(parents=True, exist_ok=True)
    included, excluded = collect_files(root)
    if not included:
        raise ValueError("No files found to package.")

    print(f"Scanning complete: {len(included):,} files to include; {len(excluded):,} excluded.", flush=True)
    print("Packaging preserves output/, brand/, design_masters/, studio_templates/ and data/raw/.", flush=True)
    print("Local databases, .env, session/token JSON, private keys, caches and logs are excluded.", flush=True)

    rows: list[dict] = []
    metadata = {
        "product": "XGPedia",
        "package_type": "complete_source_assets_and_generated_outputs",
        "tool": "XGPedia Release Builder",
        "tool_version": VERSION,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source_root_name": root.name,
        "preserved_paths_policy": ["brand/", "output/", "design_masters/", "studio_templates/", "data/raw/", "source code", "tests", "docs"],
        "excluded_policy": "Credentials, session/token files, local DBs, private keys, caches and transient logs excluded.",
        "included_file_count": len(included),
    }
    manifest_name = "RELEASE_MANIFEST_SHA256.csv"
    metadata_name = "RELEASE_METADATA.json"
    temp_output = output.with_name(output.name + ".building")
    temp_output.unlink(missing_ok=True)
    processed_bytes = 0

    try:
        with zipfile.ZipFile(temp_output, "w", allowZip64=True) as zf:
            for index, path in enumerate(included, 1):
                rel = path.relative_to(root).as_posix()
                before = path.stat()
                info = zipfile.ZipInfo(rel)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                suffix = path.suffix.lower()
                info.compress_type = zipfile.ZIP_STORED if suffix in COMPRESSED_EXTENSIONS else zipfile.ZIP_DEFLATED
                info._compresslevel = 6
                with path.open("rb") as src, zf.open(info, "w", force_zip64=True) as dst:
                    size, digest = sha256_stream(src, dst)
                after = path.stat()
                if size != before.st_size or before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns:
                    raise RuntimeError(f"File changed while packaging; rerun after it is stable: {rel}")
                rows.append({"path": rel, "size_bytes": size, "sha256": digest})
                processed_bytes += size
                if index % progress_files == 0 or index == len(included):
                    print(f"Packaged {index:,}/{len(included):,} files | {processed_bytes:,} source bytes | {rel}", flush=True)

            sio = io.StringIO(newline="")
            writer = csv.DictWriter(sio, fieldnames=["path", "size_bytes", "sha256"])
            writer.writeheader()
            writer.writerows(rows)
            zf.writestr(manifest_name, sio.getvalue().encode("utf-8-sig"), compress_type=zipfile.ZIP_DEFLATED)
            metadata["manifest_file"] = manifest_name
            metadata["excluded_file_count"] = len(excluded)
            zf.writestr(metadata_name, (json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        temp_output.replace(output)
    except Exception:
        temp_output.unlink(missing_ok=True)
        raise

    sidecar = output.with_name(output.stem + "_MANIFEST_SHA256.csv")
    with sidecar.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=["path", "size_bytes", "sha256"])
        writer.writeheader()
        writer.writerows(rows)
    excluded_csv = output.with_name(output.stem + "_EXCLUDED_FILES.csv")
    with excluded_csv.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=["path", "reason"])
        writer.writeheader()
        writer.writerows(excluded)
    report_path = output.with_name(output.stem + "_BUILD_REPORT.json")
    report = {
        **metadata,
        "output_zip": str(output),
        "output_size_bytes": output.stat().st_size,
        "manifest_sidecar": str(sidecar),
        "excluded_files_csv": str(excluded_csv),
        "excluded_reason_counts": dict(Counter(item["reason"] for item in excluded)),
        "note": "Review excluded-file CSV before sharing. Source project was not modified.",
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"zip": output, "zip_bytes": output.stat().st_size, "files": len(rows), "excluded": len(excluded), "manifest": sidecar, "excluded_csv": excluded_csv, "report": report_path}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build complete XGPedia project package without local secrets.")
    parser.add_argument("project_root", help="Path to the complete local project")
    parser.add_argument("--out", help="Output ZIP path (must be outside project root)")
    parser.add_argument("--progress-files", type=int, default=100, help="Print progress every N files (default: 100)")
    args = parser.parse_args()
    if args.progress_files < 1:
        parser.error("--progress-files must be >= 1")
    root = Path(args.project_root).expanduser()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_UTC")
    output = Path(args.out).expanduser() if args.out else root.resolve().parent / f"{root.name}_Complete_Release_{stamp}.zip"
    try:
        result = build(root, output, args.progress_files)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print("\nPackage created successfully:")
    print(f"  ZIP:               {result['zip']}")
    print(f"  Files included:    {result['files']:,}")
    print(f"  Files excluded:    {result['excluded']:,}")
    print(f"  ZIP size:          {result['zip_bytes']:,} bytes")
    print(f"  SHA-256 manifest:  {result['manifest']}")
    print(f"  Exclusion list:    {result['excluded_csv']}")
    print(f"  Build report:      {result['report']}")
    print("Next: run release_validator.py against this ZIP.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
