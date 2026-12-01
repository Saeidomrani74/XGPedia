"""تست‌های فاز ۹ گام ۳ (`v0.97.0` — دیمن رویدادمحور EVENT:*، وضعیت زنده HT/FT و قلاب تله‌متری ۱۰۶ اندپوینت)."""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
import urllib.error
import urllib.request

from src.xgpedia.core import capability_telemetry as ct
from src.xgpedia.core import endpoint_telemetry_hook as eth
from src.xgpedia.core import event_triggers as et
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr


def test_live_match_status_normalizer_and_ht_postponed_behavior(tmp_path: Path) -> None:
    assert et.normalize_match_status("HALF_TIME") == "HT"
    assert et.normalize_match_status("PAUSED") == "HT"
    assert et.normalize_match_status("FINISHED") == "FT"
    assert et.normalize_match_status("POSTPONED") == "POSTPONED"
    assert et.normalize_match_status("CANCELLED") == "CANCELLED"

    db = tmp_path / "live_st.sqlite"
    rm.seed_default_routines(db_path=db)
    now_dt = datetime(2026, 12, 1, 19, 0, 0, tzinfo=rr._TEHRAN_TZ)

    # بازی ۱: وضعیت زنده صریح HT (حتی اگر فقط ۳۰ دقیقه از شروع گذشته باشد باید فوری HT due شود)
    # بازی ۲: POSTPONED -> نباید هیچ اسلاتی ایجاد کند
    matches = [
        {
            "fixture_id": "fdo:ht_live",
            "competition": "CL",
            "home_team": "Arsenal",
            "away_team": "Bayern Munich",
            "kickoff_tehran": (now_dt - timedelta(minutes=30)).isoformat(),
            "status": "HT",
        },
        {
            "fixture_id": "fdo:pst1",
            "competition": "PL",
            "home_team": "Chelsea",
            "away_team": "Liverpool",
            "kickoff_tehran": (now_dt - timedelta(minutes=50)).isoformat(),
            "status": "POSTPONED",
        },
    ]
    due = rr.evaluate_due_routines(now_dt=now_dt, matches=matches, db_path=db)
    assert any(d["routine_id"] == "d_live_halftime" and d["target_ref"] == "fdo:ht_live" for d in due)
    assert not any(d["target_ref"] == "fdo:pst1" for d in due)


def test_all_four_event_detectors_and_anti_spam_cap(tmp_path: Path) -> None:
    db = tmp_path / "events.sqlite"
    rm.seed_default_routines(db_path=db)
    now_dt = rr.now_tehran()

    triggered = et.evaluate_event_triggers(
        now_dt=now_dt,
        breaking_news_items=[
            {"id": "n1", "title": "رسمی: سرمربی جدید منصوب شد", "breaking": True},
            {"id": "n2", "title": "تمرین عادی صبحگاهی"},
        ],
        finished_matches=[
            {"fixture_id": "m_big", "home_team": "Real Madrid", "away_team": "Sevilla", "home_score": 5, "away_score": 0, "status": "FT"},
            {"fixture_id": "m_small", "home_team": "Everton", "away_team": "Fulham", "home_score": 1, "away_score": 0, "status": "FT"},
        ],
        injury_items=[
            {"id": "inj1", "player": "Bukayo Saka", "status": "injured", "chance_of_playing": 0},
        ],
        transfer_items=[
            {"id": "tr1", "player": "Florian Wirtz", "status": "Here We Go — توافق نهایی", "confirmed": True},
        ],
        db_path=db,
    )
    ev_types = {t["event_type"] for t in triggered}
    assert ev_types == {"breaking_news", "big_win_or_record", "major_injury", "transfer_confirmed"}

    # ثبت content_used و routine_run برای breaking_news -> در تیک بعدی نباید دوباره تریگر شود (کول‌داون + ضدتکرار)
    bn = next(t for t in triggered if t["event_type"] == "breaking_news")
    rr.record_content_used(bn["content_hash"], f"event:breaking_news:{bn['card_type']}", db_path=db)
    rr.record_routine_run(bn["run_key"], bn["routine_id"], now_dt.strftime("%Y-%m-%d"), target_ref=bn["target_ref"], db_path=db)

    ok_cd, _ = et.can_fire_event_routine("e_breaking_news", now_dt=now_dt + timedelta(minutes=10), cooldown_minutes=60, db_path=db)
    assert ok_cd is False

    # حتی بعد از کول‌داون، همان خبر تکراری نباید دوباره تریگر شود
    again = et.evaluate_event_triggers(
        now_dt=now_dt + timedelta(minutes=90),
        breaking_news_items=[{"id": "n1", "title": "رسمی: سرمربی جدید منصوب شد", "breaking": True}],
        finished_matches=[],
        injury_items=[],
        transfer_items=[],
        db_path=db,
    )
    assert again == []


def test_endpoint_telemetry_hook_normalization_and_recording(tmp_path: Path) -> None:
    assert eth.normalize_endpoint_key("https://api.football-data.org/v4/matches/543210?apiKey=SECRET") == "api.football-data.org/v4/matches/{id}"
    assert eth.normalize_endpoint_key("http://127.0.0.1:8765/index.html") is None
    assert eth.normalize_endpoint_key("https://api.telegram.org/bot123:ABC/sendMessage") is None

    db = tmp_path / "ep_hook.sqlite"

    class _FakeResp:
        status = 200

    def _fake_open(self, fullurl, data=None, timeout=None):
        u = fullurl if isinstance(fullurl, str) else fullurl.full_url
        if "fail" in u:
            raise urllib.error.HTTPError(u, 503, "Service Unavailable", {}, None)
        return _FakeResp()

    eth.uninstall_endpoint_telemetry_hook()
    try:
        with patch.object(urllib.request.OpenerDirector, "open", _fake_open):
            eth.install_endpoint_telemetry_hook(db_path=db)
            assert eth.is_endpoint_telemetry_hook_installed() is True

            opener = urllib.request.build_opener()
            opener.open("https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?token=SECRET123")
            try:
                opener.open("https://site.api.espn.com/apis/site/v2/fail/999?api_key=SECRET456")
            except urllib.error.HTTPError:
                pass
    finally:
        eth.uninstall_endpoint_telemetry_hook()
        assert eth.is_endpoint_telemetry_hook_installed() is False

    rows = ct.load_telemetry_rows(db_path=db)
    by_name = {r["name"]: r for r in rows if r["kind"] == "endpoint"}
    assert "site.api.espn.com/apis/site/v2/sports" in by_name
    assert by_name["site.api.espn.com/apis/site/v2/sports"]["live_ok_count"] == 1
    assert "site.api.espn.com/apis/site/v2/fail" in by_name
    assert by_name["site.api.espn.com/apis/site/v2/fail"]["fail_count"] == 1
    assert "SECRET456" not in str(by_name["site.api.espn.com/apis/site/v2/fail"]["last_error"])
