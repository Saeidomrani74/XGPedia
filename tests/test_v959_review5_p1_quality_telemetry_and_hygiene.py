"""تست‌های رگرسیون پچ ۲ ممیزی Review5 (`v0.95.9` — null≠0، پوستر ویژه، تله‌متری، امنیت و حذف ۲۶/۲۷ هاردکد)."""
from __future__ import annotations

import asyncio
import http.client
import json
import os
from pathlib import Path
import stat
from unittest.mock import AsyncMock, patch
import warnings

from src.xgpedia import config as cfg
from src.xgpedia.core import capability_telemetry as ct
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr
from src.xgpedia.publishers import gallery_server as gs
from src.xgpedia.publishers import x_oauth
from src.xgpedia.render.card_kit.lineup_injuries_card import render_lineup_injuries_html


def test_lineup_injuries_hides_missing_formation_and_availability() -> None:
    item = {
        "league": "لیگ برتر انگلیس",
        "round": "هفته ۱۴",
        "home": {"name": "آرسنال", "code": "ARS", "formation": None, "availability_pct": None, "xi": [], "absentees": []},
        "away": {"name": "چلسی", "code": "CHE", "formation": "", "availability_pct": None, "xi": [], "absentees": []},
    }
    html_s1 = render_lineup_injuries_html(item, slide="slide1", fmt="4:5")
    html_s3 = render_lineup_injuries_html(item, slide="slide3", fmt="4:5")
    for doc in (html_s1, html_s3):
        assert "۴-۳-۳" not in doc and "4-3-3" not in doc
        assert "۴-۲-۳-۱" not in doc and "4-2-3-1" not in doc
        assert "۸۵٪" not in doc
        assert "آمادگی ترکیب" not in doc


def test_capability_telemetry_no_double_count_and_degraded(tmp_path: Path) -> None:
    db = tmp_path / "tel_p1.sqlite"
    ct.record_capability("endpoint", "ep:flaky", "fallback", db_path=db)
    ct.record_capability("endpoint", "ep:flaky", "failed", error="HTTP 503 api_key=SECRET_XYZ_999", db_path=db)
    ct.record_capability("endpoint", "ep:preset_only", "fallback", db_path=db)
    ct.record_capability("endpoint", "ep:healthy", "live_ok", db_path=db)
    # اندپوینتی که قبلاً live_ok بوده و بعد خطا داده -> degraded
    ct.record_capability("endpoint", "ep:degraded", "live_ok", db_path=db)
    ct.record_capability("endpoint", "ep:degraded", "failed", error="timeout", db_path=db)

    rep = ct.build_capability_report(db_path=db)
    s = rep["summary"]["endpoint"]
    assert s["live_ok"] == 2
    assert s["failing"] == 1
    assert s["fallback_only"] == 1
    assert s["degraded"] >= 1
    assert s["live_ok"] + s["failing"] + s["fallback_only"] + s["untested"] == s["total"]

    rows = ct.load_telemetry_rows(db_path=db)
    flaky = next(r for r in rows if r["name"] == "ep:flaky")
    assert "SECRET_XYZ_999" not in str(flaky["last_error"])


def test_special_poster_routes_to_real_generator(tmp_path: Path) -> None:
    db = tmp_path / "sp_route.sqlite"
    rm.seed_default_routines(db_path=db)
    sp_routines = [r for r in rm.list_routines(db_path=db) if r["card_type"] == "special_poster"]
    assert sp_routines, "expected at least one special_poster routine"
    rid = sp_routines[0]["id"]

    class _FakeRes:
        ok = True
        post_id = 777

    mock_gen = AsyncMock(return_value=_FakeRes())
    with patch("src.xgpedia.today_workflow.generate_special_poster_post_async", mock_gen):
        _, res = asyncio.run(
            rr.generate_routine_post_async(rid, target_ref="manual", target_label="تست پوستر", db_path=db)
        )
    assert res.ok is True
    assert mock_gen.await_count == 1


def test_x_oauth_permissions_and_gallery_head_headers(tmp_path: Path) -> None:
    store = tmp_path / "x_tokens.json"
    x_oauth.save_x_tokens({"access_token": "tok_a", "refresh_token": "tok_r", "expires_in": 3600}, path=store)
    if os.name != "nt":
        assert stat.S_IMODE(store.stat().st_mode) == 0o600

    (tmp_path / "index.html").write_text("<html><body>ok</body></html>", encoding="utf-8")
    handle = gs.start_gallery_server(host="127.0.0.1", port=0, root_dir=tmp_path, singleton=False)
    try:
        conn = http.client.HTTPConnection("127.0.0.1", handle.port, timeout=3.0)
        conn.request("HEAD", "/index.html")
        resp = conn.getresponse()
        body = resp.read()
        assert resp.status == 200
        assert body == b""
        assert resp.getheader("X-Content-Type-Options") == "nosniff"
        assert resp.getheader("Referrer-Policy") == "no-referrer"
        conn.close()
    finally:
        handle.stop()


def test_canonical_team_name_and_crystal_palace_typo() -> None:
    assert cfg.canonical_team_name("Arsenal FC") == "Arsenal"
    assert cfg.canonical_team_name("FC Bayern München") == "Bayern Munich"
    assert cfg.canonical_team_name("Man United") == "Manchester United"
    tm_txt = Path("config/team_mapping.json").read_text(encoding="utf-8")
    assert "کریستال پلاس" not in tm_txt
    assert "کریستال پالاس" in tm_txt
    json.loads(tm_txt)


def test_no_hardcoded_2627_season_in_providers_or_cards() -> None:
    bad: list[str] = []
    for folder in (Path("src/xgpedia/providers"), Path("src/xgpedia/render/card_kit")):
        for p in sorted(folder.rglob("*.py")):
            if "26/27" in p.read_text(encoding="utf-8", errors="ignore"):
                bad.append(p.as_posix())
    assert bad == [], f"Hardcoded 26/27 found in: {bad}"


def test_design_master_showcase_zero_syntax_warning() -> None:
    src = Path("tools/design_master_showcase.py").read_text(encoding="utf-8")
    with warnings.catch_warnings():
        warnings.simplefilter("error", SyntaxWarning)
        compile(src, "tools/design_master_showcase.py", "exec")
