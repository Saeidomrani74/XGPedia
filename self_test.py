#!/usr/bin/env python3
"""Self-tests for XGPedia Release Builder and Validator v1.3.0."""
from __future__ import annotations

import tempfile
import zipfile
from pathlib import Path

from release_builder import build
from release_validator import validate


def write(root: Path, rel: str, data: bytes) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="xgpedia_release_test_") as tmp:
        base = Path(tmp)
        project = base / "XGPedia"
        project.mkdir()
        output = base / "XGPedia_Complete.zip"

        # Files/assets that must be preserved.
        write(project, "src/xgpedia/app.py", b"print('xgpedia')\n")
        write(project, "brand/fonts/main.woff2", b"font-data")
        write(project, "brand/crests/ABC.svg", b"<svg/>")
        write(project, "brand/player_photos/player.jpg", b"photo")
        write(project, "brand/backgrounds/bg.webp", b"bg")
        write(project, "design_masters/template.html", b"<html></html>")
        write(project, "studio_templates/editor.json", b"{}")
        write(project, "output/post.html", b"generated output")
        write(project, "output/video_studio/clip.mp4", b"fake-video-data")
        write(project, "data/raw/source.json", b"raw payload")
        write(project, "config/certs/irib_ca_bundle.pem", b"PUBLIC CA CERT")
        write(project, "README.md", b"docs")

        # Files that must be excluded.
        write(project, ".env", b"SECRET=do-not-package")
        write(project, ".env.example", b"SECRET=replace-me")
        write(project, "data/dev.sqlite", b"sqlite-db")
        write(project, "data/ig_session.json", b"session-secret")
        write(project, "data/x_oauth_tokens_backup.json", b"oauth-secret")
        write(project, "config/private/private_key.pem", b"PRIVATE KEY")
        write(project, "data/.sessions/session.session", b"session")
        write(project, ".git/config", b"git")
        write(project, "logs/runtime.log", b"log")

        result = build(project, output, progress_files=2)
        assert output.exists() and result["files"] >= 10
        with zipfile.ZipFile(output) as zf:
            names = set(zf.namelist())
            required = {
                "brand/fonts/main.woff2", "brand/crests/ABC.svg", "brand/player_photos/player.jpg",
                "brand/backgrounds/bg.webp", "design_masters/template.html", "studio_templates/editor.json",
                "output/post.html", "output/video_studio/clip.mp4", "data/raw/source.json",
                "config/certs/irib_ca_bundle.pem", ".env.example",
            }
            assert required.issubset(names), required - names
            forbidden = {
                ".env", "data/dev.sqlite", "data/ig_session.json", "data/x_oauth_tokens_backup.json",
                "config/private/private_key.pem", "data/.sessions/session.session", ".git/config", "logs/runtime.log",
            }
            assert not (forbidden & names), forbidden & names

        report = validate(output, require_assets=True)
        assert report["passed"], report["problems"]
        assert report["files_sha256_checked"] == report["metadata"]["included_file_count"]
        print("PASS: complete assets, generated outputs and raw payloads are preserved")
        print("PASS: .env, DB, session/token files, private keys, caches and logs are excluded")
        print("PASS: public CA bundle and .env.example remain included")
        print("PASS: CRC, embedded manifest, file sizes and SHA-256 all validate")

        # Content tampering / manifest mismatch must fail.
        tampered = base / "tampered.zip"
        with zipfile.ZipFile(output) as src, zipfile.ZipFile(tampered, "w") as dst:
            for item in src.infolist():
                data = src.read(item.filename)
                if item.filename == "README.md":
                    data = b"changed"
                dst.writestr(item, data)
        bad = validate(tampered, require_assets=True)
        assert not bad["passed"] and any("SHA-256 mismatch" in p for p in bad["problems"])
        print("PASS: altered content is detected by SHA-256 verification")

        # Path traversal is rejected.
        unsafe = base / "unsafe.zip"
        with zipfile.ZipFile(unsafe, "w") as zf:
            zf.writestr("../escape.txt", b"x")
        bad = validate(unsafe)
        assert not bad["passed"] and any("Unsafe path" in p for p in bad["problems"])
        print("PASS: path-traversal ZIP is rejected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
