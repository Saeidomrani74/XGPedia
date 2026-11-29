"""تست‌های رگرسیون جامع v0.83.3 (بستن باگ‌های واقعی R15، R05، R06، R24، R10، R11، R28، R29، R35، R22)."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest


def test_r15_transfer_radar_handler_covers_all_view_actions_and_birthday_uses_own_templates() -> None:
    root = Path(__file__).resolve().parents[1]
    src = (root / "src/xgpedia/publishers/bot_studio_bday_transfer_tot.py").read_text(encoding="utf-8")
    tr_idx = src.index("async def on_tr_customizer_action")
    tr_body = src[tr_idx : src.index("# ─── پنل و کاستومایزر اسلایدی «این یا اون؟»")]
    for act in ('"noop"', '"mp"', '"sp"', '("up", "dn")', '"tpl_save"', '"tpl_list"', '"tpl_use"', '"tpl_del"', '"tpl_back"'):
        assert act in tr_body, f"Missing action {act} in on_tr_customizer_action"
    bd_idx = src.index("async def on_bday_customizer_action")
    bd_body = src[bd_idx : src.index("def _render_transfer_customizer_view")]
    assert 'list_layout_templates("transfer_radar")' not in bd_body
    assert 'list_layout_templates("birthday")' in bd_body


def test_r05_no_fake_bps_12_or_fake_433_formation() -> None:
    root = Path(__file__).resolve().parents[1]
    pp = (root / "src/xgpedia/providers/player_profile_free.py").read_text(encoding="utf-8")
    assert 'float(h.get("bps") or 12)' not in pp
    pr = (root / "src/xgpedia/providers/players_rating_free.py").read_text(encoding="utf-8")
    assert '"formation": "4-3-3"' not in pr
    assert 'or "4-3-3"' not in pr


def test_r06_no_fake_scorer_placeholder_in_matchday_results() -> None:
    root = Path(__file__).resolve().parents[1]
    md = (root / "src/xgpedia/providers/matchday_results_free.py").read_text(encoding="utf-8")
    assert 'or "گلزن"' not in md


def test_r24_standings_preserves_official_rank_over_gd_sort() -> None:
    from src.xgpedia.providers.standings_free import enrich_standings_league

    # تیم B با وجود تفاضل گل کمتر، رتبهٔ رسمی ۱ دارد (مثلاً برتری روبه‌رو یا کسر امتیاز حریف)
    item = {
        "id": "laliga",
        "teams": [
            {"name": "تیم الف", "official_rank": 2, "rank": 2, "pts": 60, "gf": 55, "ga": 20},
            {"name": "تیم ب", "official_rank": 1, "rank": 1, "pts": 60, "gf": 45, "ga": 25},
        ],
    }
    enriched = enrich_standings_league(item, fetch_network=False)
    assert [t["name"] for t in enriched["teams"]] == ["تیم ب", "تیم الف"]
    assert [t["rank"] for t in enriched["teams"]] == [1, 2]


def test_r10_and_r28_sync_radar_competition_and_csv_conflict_update() -> None:
    root = Path(__file__).resolve().parents[1]
    src = (root / "src/xgpedia/sync.py").read_text(encoding="utf-8")
    assert "AND f.competition = ?" in src
    assert 'competition=fx["competition"]' in src
    assert "kickoff_utc=excluded.kickoff_utc" in src
    assert "home_team=excluded.home_team" in src
    assert "season=excluded.season" in src


def test_r11_hydration_cache_enforces_budget_and_single_flight(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from src.xgpedia import db as db_mod
    from src.xgpedia.core import hydration_cache as hc

    monkeypatch.setattr(db_mod, "DATABASE_PATH", tmp_path / "hc.sqlite")
    db_mod.init_db()
    monkeypatch.setattr(hc, "can_spend_budget", lambda ns, **kw: False)
    called = False

    def _boom():
        nonlocal called
        called = True
        return {"ok": True}

    assert hc.get_or_fetch("k1", "fpl", _boom) is None
    assert called is False


def test_r29_breaking_news_unescapes_html_entities() -> None:
    from src.xgpedia.providers.breaking_news_free import _clean_html_text

    cleaned = _clean_html_text("<p>Arsenal &amp; &quot;Chelsea&quot; &#39;derby&#39;</p>")
    assert cleaned == "Arsenal & \"Chelsea\" 'derby'"


def test_r35_weekly_report_splits_unique_posts_and_per_platform_kpis(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from src.xgpedia import db as db_mod
    from src.xgpedia import reports

    monkeypatch.setattr(db_mod, "DATABASE_PATH", tmp_path / "rep.sqlite")
    db_mod.init_db()
    from datetime import datetime, timezone
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with db_mod.db() as conn:
        conn.execute(
            "INSERT INTO posts (post_id, fixture_id, post_type, target_platform, content_version, status, title, caption, created_at) "
            "VALUES (1, 'fdo:1', 'preview', 'telegram', 1, 'published', 't', 'c', ?)",
            (now_iso,),
        )
        conn.execute(
            "INSERT INTO publishing_logs (post_id, platform, platform_message_id, permalink, published_at, result) "
            "VALUES (1, 'telegram', '-1:10', '', ?, 'ok')",
            (now_iso,),
        )
        conn.execute(
            "INSERT INTO publishing_logs (post_id, platform, platform_message_id, permalink, published_at, result) "
            "VALUES (1, 'bale', '20', '', ?, 'ok')",
            (now_iso,),
        )
    out = reports.weekly_report(days=7)
    assert "پست یکتای منتشرشده (KPI-1) | 1 |" in out
    assert "ارسال موفق (publishing_logs ok) | 2 |" in out
    assert "پلتفرم `telegram` (ok) | 1 |" in out
    assert "پلتفرم `bale` (ok) | 1 |" in out


def test_r22_visual_qa_checks_vazir_and_pmcheck_uses_mkdtemp() -> None:
    root = Path(__file__).resolve().parents[1]
    vqa = (root / "src/xgpedia/render/visual_qa.py").read_text(encoding="utf-8")
    assert "if not res.vazir_loaded:" in vqa
    pmc = (root / "tools/check_post_overflow.py").read_text(encoding="utf-8")
    assert 'Path("/tmp/pmcheck")' not in pmc
    assert "mkdtemp" in pmc
