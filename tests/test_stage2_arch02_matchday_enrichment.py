"""ARCH-02 — چرا غنی‌سازی xG کارت نتایج دو بار اجرا می‌شود (D88).

هر فراخوانی `enrich_matches_with_real_xg` حداکثر ۱۰ رویداد ESPN می‌گیرد. گذر دوم
(به تفکیک لیگ) بازی‌های ماورای این سقف و درخواست‌های ناموفق گذر اول را کامل می‌کند.
"""
from __future__ import annotations

import pytest

from src.xgpedia.providers import matchday_results_free as mdr
from src.xgpedia.providers import open_football_hub, opta_hub


def _match(slug: str, i: int) -> dict:
    return {
        "event_id": f"{slug}-{i}", "league_slug": slug, "finished_elapsed_sec": i,
        "home": {"name": f"H{slug}{i}", "code": f"H{slug}{i}", "score": 1, "color": "#111111"},
        "away": {"name": f"A{slug}{i}", "code": f"A{slug}{i}", "score": 0, "color": "#222222"},
    }


@pytest.mark.parametrize("first_attempt_fails", [False, True])
def test_second_pass_completes_budget_overflow_and_failures(monkeypatch, first_attempt_fails: bool) -> None:
    leagues = {slug: [_match(slug, i) for i in range(7)] for slug in ("aa.1", "ger.1")}
    attempts: list[str] = []

    def fetch_xg(slug: str, event_id: str):
        attempts.append(event_id)
        if first_attempt_fails and event_id == "aa.1-0" and attempts.count(event_id) == 1:
            return None
        return (1.5, 0.5)

    monkeypatch.setattr(mdr, "ESPN_SOCCER_LEAGUES", [("aa.1", "الف", "A"), ("ger.1", "ب", "B")])
    monkeypatch.setattr(mdr, "_fetch_fpl_finished_24h_matches", lambda now: ([], None))
    monkeypatch.setattr(mdr, "_fetch_league_24h", lambda slug, *a: leagues[slug])
    monkeypatch.setattr(mdr, "_fetch_espn_event_xg", fetch_xg)
    monkeypatch.setattr(mdr, "_infer_understat_league", lambda m: None)
    monkeypatch.setattr(mdr, "_LIVE_CACHE", {"ts": 0.0, "items": None})
    monkeypatch.setattr(opta_hub, "lookup_db_match_opta", lambda h, a: None)
    monkeypatch.setattr(open_football_hub, "fetch_openligadb_bundesliga_matchday", lambda: [])

    mdr.fetch_live_matchday_results_items(force_refresh=True)

    matches = leagues["aa.1"] + leagues["ger.1"]
    assert all(m["home"].get("xg") == 1.5 and m["away"].get("xg") == 0.5 for m in matches)
    # ۱۰ درخواست در گذر اول؛ ۴ بازی مانده (و یک ناموفق) در گذر دوم
    assert len(attempts) == (15 if first_attempt_fails else 14)
    assert len(set(attempts)) == 14
