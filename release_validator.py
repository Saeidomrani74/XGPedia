#!/usr/bin/env python3
"""Validate XGPedia ZIP safety, CRC and SHA-256 manifest."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath

VERSION = "1.3.0"
MANIFEST_NAME = "RELEASE_MANIFEST_SHA256.csv"
METADATA_NAME = "RELEASE_METADATA.json"
FORBIDDEN_SUFFIXES = {".sqlite", ".sqlite3", ".db", ".sqlite-wal", ".sqlite-shm", ".db-wal", ".db-shm", ".key", ".p12", ".pfx", ".jks", ".keystore", ".session", ".token"}
FORBIDDEN_NAMES = {".env", "credentials.json", "service-account.json", "id_rsa", "id_ed25519", "known_hosts", "authorized_keys"}
ENV_EXAMPLES = {".env.example", ".env.sample", ".env.template", ".env.dist"}
FORBIDDEN_DIRS = {"secrets", "secret", "sessions", ".sessions", "private_credentials"}
SAFE_PUBLIC_CERTS = {"config/certs/irib_ca_bundle.pem"}


def unsafe_path(name: str) -> str | None:
    if "\\" in name:
        return "backslash_in_archive_path"
    p = PurePosixPath(name)
    if p.is_absolute() or name.startswith("/"):
        return "absolute_path"
    if any(part in {"..", ""} for part in p.parts):
        return "path_traversal_or_empty_segment"
    if p.parts and ":" in p.parts[0]:
        return "drive_or_uri_path"
    return None


def forbidden_file(name: str) -> str | None:
    p = PurePosixPath(name)
    parts = {part.lower() for part in p.parts}
    base = p.name.lower()
    if parts & FORBIDDEN_DIRS:
        return "sensitive_directory"
    if base in ENV_EXAMPLES:
        return None
    if base == ".env" or base.startswith(".env."):
        return "environment_secret_file"
    if base in FORBIDDEN_NAMES:
        return "credential_or_private_key_file"
    if name in SAFE_PUBLIC_CERTS:
        pass
    elif p.suffix.lower() == ".pem":
        return "unverified_pem_or_private_key"
    if p.suffix.lower() in FORBIDDEN_SUFFIXES:
        return "database_or_secret_file"
    if p.suffix.lower() in {".json", ".json5", ".yaml", ".yml", ".toml"} and any(term in base for term in ("token", "session", "oauth", "credential", "secret", "service-account")):
        return "credential_session_or_token_file"
    return None


def digest_stream(stream) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    while True:
        chunk = stream.read(1024 * 1024)
        if not chunk:
            break
        digest.update(chunk)
        size += len(chunk)
    return size, digest.hexdigest()


def validate(zip_path: Path, require_assets: bool = False, external_manifest: Path | None = None) -> dict:
    zip_path = zip_path.expanduser().resolve()
    if not zip_path.is_file():
        raise ValueError(f"ZIP file does not exist: {zip_path}")
    problems: list[str] = []
    warnings: list[str] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = [item for item in zf.infolist() if not item.is_dir()]
        names = [item.filename for item in infos]
        duplicates = [name for name, count in Counter(names).items() if count > 1]
        if duplicates:
            problems.append(f"Duplicate archive paths: {duplicates[:20]}")
        for name in names:
            issue = unsafe_path(name)
            if issue:
                problems.append(f"Unsafe path ({issue}): {name}")
            forbidden = forbidden_file(name)
            if forbidden:
                problems.append(f"Forbidden sensitive/runtime file ({forbidden}): {name}")
        bad_member = zf.testzip()
        if bad_member:
            problems.append(f"ZIP CRC failure in: {bad_member}")

        if external_manifest:
            manifest_bytes = external_manifest.expanduser().read_bytes()
        elif MANIFEST_NAME in names:
            manifest_bytes = zf.read(MANIFEST_NAME)
        else:
            manifest_bytes = None
            problems.append(f"Missing {MANIFEST_NAME}")

        manifest: dict[str, tuple[int, str]] = {}
        if manifest_bytes is not None:
            try:
                reader = csv.DictReader(io.StringIO(manifest_bytes.decode("utf-8-sig")))
                required = {"path", "size_bytes", "sha256"}
                if not reader.fieldnames or not required.issubset(reader.fieldnames):
                    raise ValueError("Manifest requires path,size_bytes,sha256 columns")
                for row in reader:
                    name = row["path"]
                    if name in manifest:
                        problems.append(f"Duplicate manifest path: {name}")
                        continue
                    if unsafe_path(name):
                        problems.append(f"Unsafe manifest path: {name}")
                    manifest[name] = (int(row["size_bytes"]), row["sha256"].strip().lower())
            except Exception as exc:
                problems.append(f"Cannot parse manifest: {exc}")

        internal_names = set(names) - {MANIFEST_NAME, METADATA_NAME}
        if manifest_bytes is not None:
            absent = sorted(set(manifest) - internal_names)
            unmanifested = sorted(internal_names - set(manifest))
            if absent:
                problems.append(f"Manifest paths absent from ZIP: {absent[:20]}")
            if unmanifested:
                problems.append(f"ZIP files absent from manifest: {unmanifested[:20]}")
            checked = 0
            for name in sorted(internal_names & set(manifest)):
                with zf.open(name, "r") as stream:
                    actual_size, actual_digest = digest_stream(stream)
                expected_size, expected_digest = manifest[name]
                if actual_size != expected_size:
                    problems.append(f"Size mismatch for {name}: expected {expected_size}, got {actual_size}")
                if actual_digest != expected_digest:
                    problems.append(f"SHA-256 mismatch for {name}")
                checked += 1
        else:
            checked = 0

        if require_assets:
            groups = {
                "fonts": ("fonts", {".woff", ".woff2", ".ttf", ".otf", ".eot"}),
                "crests": ("crests", set()),
                "player_photos": ("player_photos", set()),
                "backgrounds": ("backgrounds", set()),
            }
            lower_names = [name.lower() for name in internal_names]
            missing = []
            for group, (part, exts) in groups.items():
                present = any(part in PurePosixPath(name).parts or (bool(exts) and PurePosixPath(name).suffix.lower() in exts) for name in lower_names)
                if not present:
                    missing.append(group)
            if missing:
                problems.append("Required asset groups not found: " + ", ".join(missing))

        metadata = {}
        if METADATA_NAME in names:
            try:
                metadata = json.loads(zf.read(METADATA_NAME).decode("utf-8"))
            except Exception as exc:
                problems.append(f"Cannot parse {METADATA_NAME}: {exc}")
        else:
            warnings.append(f"No valid {METADATA_NAME} found.")

    return {
        "tool": "XGPedia Release Validator",
        "version": VERSION,
        "zip": str(zip_path),
        "zip_size_bytes": zip_path.stat().st_size,
        "files_in_zip": len(infos),
        "files_sha256_checked": checked,
        "require_assets": require_assets,
        "metadata": metadata,
        "problems": problems,
        "warnings": warnings,
        "passed": not problems,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate XGPedia release ZIP and SHA-256 manifest.")
    parser.add_argument("zip_path")
    parser.add_argument("--require-assets", action="store_true")
    parser.add_argument("--manifest", help="Use an external CSV manifest instead of the embedded manifest")
    parser.add_argument("--json-out", help="Write validation report JSON")
    args = parser.parse_args()
    try:
        result = validate(Path(args.zip_path), args.require_assets, Path(args.manifest) if args.manifest else None)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    print(rendered)
    if args.json_out:
        Path(args.json_out).write_text(rendered + "\n", encoding="utf-8")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
