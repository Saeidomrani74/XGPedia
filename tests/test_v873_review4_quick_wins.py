"""تست‌های بستهٔ سریع دسته ۱ Review4 (`v0.87.3`): محافظ socket، پاک‌سازی data/raw، یکتایی لقب باشگاه‌ها و همگام‌سازی نسخه‌ها."""
from __future__ import annotations

import json
import os
import re
import socket
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_v873_socket_guard_blocks_external_network_connections():
    with pytest.raises(RuntimeError, match="Live external socket disabled"):
        socket.create_connection(("example.com", 443), timeout=1.0)


def test_v873_prune_raw_payloads_deletes_old_and_keeps_recent(tmp_path: Path):
    from src.xgpedia.db import prune_raw_payloads

    old_ts = time.time() - 30 * 86400
    for i in range(6):
        f = tmp_path / f"old_{i}.json"
        f.write_text("{}", encoding="utf-8")
        os.utime(f, (old_ts, old_ts))
    for i in range(3):
        f = tmp_path / f"fresh_{i}.json"
        f.write_text("{}", encoding="utf-8")

    removed = prune_raw_payloads(tmp_path, max_age_days=14, keep_min_files=4)
    assert removed == 5
    remaining = sorted(p.name for p in tmp_path.glob("*.json"))
    assert len(remaining) == 4
    assert all(f"fresh_{i}.json" in remaining for i in range(3))


def test_v873_glossary_club_nicknames_unique_and_team_mapping_documented():
    gl = json.loads((ROOT / "config" / "glossary_fa.json").read_text(encoding="utf-8"))
    seen: dict[str, str] = {}
    dups: list[tuple[str, str, str]] = []
    for t in gl["teams"]:
        nick = str(t.get("nickname_fa") or "").strip()
        if not nick:
            continue
        if nick in seen:
            dups.append((nick, seen[nick], t["id"]))
        else:
            seen[nick] = t["id"]
    assert dups == [], f"Duplicate club nickname_fa found: {dups}"

    tm = json.loads((ROOT / "config" / "team_mapping.json").read_text(encoding="utf-8"))
    assert "fdo_id" in str(tm.get("note") or "")


def test_v873_versions_and_docs_synchronized():
    pp = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'version\s*=\s*"0\.(?:8[7-9]|9\d)\.\d+"', pp)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert re.search(r"v0\.(?:8[7-9]|9\d)\.\d+", readme)
    prompt = (ROOT / "START_NEW_CHAT_PROMPT.md").read_text(encoding="utf-8")
    assert re.search(r"v0\.(?:8[7-9]|9\d)\.\d+", prompt)
    bible = (ROOT / "PROJECT_BIBLE_AND_ROADMAP.md").read_text(encoding="utf-8")
    assert re.search(r"v0\.(?:8[7-9]|9\d)\.\d+", bible)
