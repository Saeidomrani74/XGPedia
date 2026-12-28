"""فاز ۷ / TEST-02 (ب) — قرارداد adapterهای کلیددار: درخواست ارسالی، پاسخ خام و شکست‌ها.

parserهای FotMob/Understat/FPL/ESPN/FDO در ``test_v800_provider_contracts`` پوشش دارند و
``parse_retry_after`` و fallback فصل در ``test_v852``/``test_v854``؛ اینجا تکرار نشده‌اند.
شبکه با ``httpx.MockTransport`` جایگزین می‌شود.
"""
from __future__ import annotations

import json

import httpx
import pytest

from src.xgpedia.providers import api_football, base, football_data_org, the_odds_api
from src.xgpedia.providers.base import ProviderError, RateLimitBudget


@pytest.fixture
def net(monkeypatch: pytest.MonkeyPatch, tmp_path):
    """صف پاسخ‌ها؛ آخرین پاسخ تکرار می‌شود. ``requests`` درخواست‌های واقعاً ارسال‌شده است."""

    class Net:
        def __init__(self) -> None:
            self.requests: list[httpx.Request] = []
            self.replies: list[tuple[int, object]] = []
            self.raw_dir = tmp_path / "raw"

        def handle(self, request: httpx.Request) -> httpx.Response:
            self.requests.append(request)
            status, body = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
            return httpx.Response(status, json=body)

    state = Net()
    real = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(state.handle), **kw))
    monkeypatch.setattr(base, "RAW_PAYLOAD_DIR", state.raw_dir)
    monkeypatch.setattr(base.time, "sleep", lambda _s: None)
    return state


def _saved(net) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(net.raw_dir.rglob("*.json"))]


# ── football-data.org ───────────────────────────────────────────────────────


def test_fdo_request_and_raw_provenance(net) -> None:
    net.replies = [(200, {"standings": []})]
    fdo = football_data_org.FootballDataOrg(token="tkn")
    raw = fdo.standings(season_start=2026, competition=" pd ")
    fdo.close()

    req = net.requests[0]
    assert req.url.path == "/v4/competitions/PD/standings"
    assert dict(req.url.params) == {"season": "2026"}
    assert req.headers["X-Auth-Token"] == "tkn"
    assert (raw.provider, raw.endpoint, raw.http_status) == (
        "football-data-org", "/competitions/PD/standings", 200)
    [doc] = _saved(net)
    assert doc["payload"] == {"standings": []}
    assert doc["payload_hash"] == raw.payload_hash
    assert fdo.budget.used == 1


@pytest.mark.parametrize("status", [429, 503])
def test_fdo_transient_status_is_retried_once(net, status: int) -> None:
    net.replies = [(status, {}), (200, {"matches": []})]
    raw = football_data_org.FootballDataOrg(token="t").upcoming_fixtures(season_start=2026)
    assert raw.payload == {"matches": []}
    assert len(net.requests) == 2
    assert net.requests[0].url.params["status"] == "SCHEDULED"


def test_fdo_persistent_failure_raises_and_saves_nothing(net) -> None:
    net.replies = [(429, {})]
    with pytest.raises(ProviderError, match="429"):
        football_data_org.FootballDataOrg(token="t").scorers()
    assert len(net.requests) == 2
    assert _saved(net) == []


def test_fdo_404_is_not_retried_and_explains_season(net) -> None:
    net.replies = [(404, {"message": "not found"})]
    with pytest.raises(ProviderError, match="XGPEDIA_SEASON_START"):
        football_data_org.FootballDataOrg(token="t").teams()
    assert len(net.requests) == 1


# ── API-Football ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("method, arg, path, params", [
    ("fixtures_by_date", "2026-09-01", "/fixtures", {"date": "2026-09-01", "league": "39"}),
    ("fixture_statistics", 7, "/fixtures/statistics", {"fixture": "7"}),
    ("fixture_events", 7, "/fixtures/events", {"fixture": "7"}),
    ("lineups", 7, "/fixtures/lineups", {"fixture": "7"}),
    ("injuries", 7, "/injuries", {"fixture": "7"}),
])
def test_api_football_endpoints(net, method, arg, path, params) -> None:
    net.replies = [(200, {"errors": [], "response": []})]
    api = api_football.ApiFootball(api_key="k")
    raw = getattr(api, method)(arg)
    api.close()

    req = net.requests[0]
    assert req.url.path == path
    assert dict(req.url.params) == params
    assert req.headers["x-apisports-key"] == "k"
    assert (raw.provider, raw.endpoint) == ("api-football", path)
    assert len(_saved(net)) == 1


@pytest.mark.parametrize("status, body, calls", [
    (200, {"errors": {"token": "bad"}}, 1),  # خطا با HTTP 200
    (403, {}, 1),
    (500, {}, 2),
])
def test_api_football_failures(net, status: int, body: dict, calls: int) -> None:
    net.replies = [(status, body)]
    with pytest.raises(ProviderError):
        api_football.ApiFootball(api_key="k").lineups(1)
    assert len(net.requests) == calls
    assert _saved(net) == []


def test_budget_stops_at_80_percent_before_any_request(net) -> None:
    net.replies = [(200, {})]
    budget = RateLimitBudget(daily_limit=10, used=8)
    with pytest.raises(RuntimeError, match="سهمیه"):
        api_football.ApiFootball(api_key="k", budget=budget).lineups(1)
    assert net.requests == [] and budget.used == 8


# ── The Odds API ────────────────────────────────────────────────────────────


def _event(*markets: dict, **extra) -> dict:
    return {"home_team": "Arsenal", "away_team": "Chelsea", "commence_time": "2026-09-01T16:30:00Z",
            "bookmakers": [{"markets": [m]} for m in markets], **extra}


def _h2h(home, draw, away) -> dict:
    names = ("Arsenal", "Draw", "Chelsea")
    return {"key": "h2h", "outcomes": [{"name": n, "price": p} for n, p in zip(names, (home, draw, away))]}


def test_odds_parser_averages_and_keeps_missing_markets_none() -> None:
    totals = {"key": "totals", "outcomes": [
        {"name": "Over", "point": 2.5, "price": 1.9},
        {"name": "Over", "point": 3.5, "price": 3.0},
        {"name": "Under", "point": 2.5, "price": 2.0},
    ]}
    [full] = the_odds_api.parse_odds_api_events([_event(_h2h(1.5, 4.0, 6.0), _h2h(1.6, None, 1.0), totals)])
    assert full == {"home_team": "Arsenal", "away_team": "Chelsea", "match_date": "2026-09-01",
                    "home_odds": 1.55, "draw_odds": 4.0, "away_odds": 6.0,
                    "over25_odds": 1.9, "btts_odds": None}

    [only_totals] = the_odds_api.parse_odds_api_events([_event(totals)])
    assert (only_totals["home_odds"], only_totals["draw_odds"], only_totals["away_odds"]) == (None, None, None)


def test_odds_parser_drops_unusable_events() -> None:
    assert the_odds_api.parse_odds_api_events(
        [_event(), _event(_h2h(1.0, "x", None)), _event(_h2h(2, 3, 4), away_team="")]) == []


def test_odds_without_key_sends_nothing(net, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ODDS_API_KEY", raising=False)
    provider = the_odds_api.TheOddsAPIProvider()
    assert provider.fetch_epl_odds() == [] == provider.fetch_all_european_odds()
    assert net.requests == []


def test_odds_request_and_one_failing_league_is_skipped(net) -> None:
    from src.xgpedia.core.leagues import EUROPEAN_LEAGUES

    net.replies = [(500, {}), (200, [_event(_h2h(2.0, 3.0, 4.0))])]
    out = the_odds_api.TheOddsAPIProvider(api_key="k").fetch_all_european_odds()

    assert len(out) == len(EUROPEAN_LEAGUES) - 1
    assert [r.url.path for r in net.requests] == [
        f"/v4/sports/{lg.odds_sport_key}/odds" for lg in EUROPEAN_LEAGUES]
    assert dict(net.requests[0].url.params) == {
        "apiKey": "k", "regions": "uk,eu", "markets": "h2h,totals", "oddsFormat": "decimal"}
