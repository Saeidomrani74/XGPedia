"""اندازه‌گیری تکرارپذیر مسیرهای داغ فاز ۵ (PERF-04).

    python tools/perf_bench.py                         # همهٔ سنجه‌ها
    python tools/perf_bench.py perf01 perf06           # فقط سنجه‌هایی که با این پیشوندها شروع می‌شوند
    python tools/perf_bench.py --json out.json
    python tools/perf_bench.py --compare a.json b.json

کاملاً آفلاین و ایزوله: دیتابیس، کش نشان‌ها و دارایی‌های ساختگی در پوشهٔ موقت ساخته می‌شوند.
زمان‌ها «میانهٔ چند تکرار، میکروثانیه به‌ازای هر عملیات» هستند؛ شمارنده‌ها (`counts`) قطعی‌اند.
دو فایل فقط وقتی قابل مقایسه‌اند که روی یک ماشین برداشت شده باشند.
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import os
import platform
import statistics
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# هر سنجه: tmp -> (تابع اندازه‌گیری, تعداد عملیات در هر فراخوانی, شمارنده‌ها یا None)
Bench = Callable[[Path], tuple[Callable[[], object], int, dict | None]]
BENCHES: dict[str, Bench] = {}


def bench(name: str) -> Callable[[Bench], Bench]:
    def wrap(fn: Bench) -> Bench:
        BENCHES[name] = fn
        return fn

    return wrap


def measure(fn: Callable[[], object], ops: int, *, repeat: int, min_time: float) -> float:
    """میانهٔ زمان هر عملیات (µs)."""
    fn()  # گرم‌کردن
    loops = 1
    while True:
        t0 = time.perf_counter()
        for _ in range(loops):
            fn()
        if time.perf_counter() - t0 >= min_time or loops >= 1 << 16:
            break
        loops *= 2
    samples = []
    for _ in range(repeat):
        gc.collect()
        t0 = time.perf_counter()
        for _ in range(loops):
            fn()
        samples.append((time.perf_counter() - t0) / loops / ops * 1e6)
    return statistics.median(samples)


# ─── دادهٔ مشترک ───

def _name_corpus() -> list[str]:
    """نام‌های واقعی mapping + شکل‌های خام provider + نام‌های ناشناخته (مسیر کند)."""
    from src.xgpedia.config import load_team_mapping

    m = load_team_mapping()
    names: list[str] = []
    for group in ("teams", "relegated_2025_26"):
        for canonical, info in m.get(group, {}).items():
            names.append(canonical)
            names.extend(str(a) for a in (info.get("aliases") or [])[:1])
    unknown = [f"Sporting Nowhere {i} FC" for i in range(20)]
    return names[:200] + unknown


def _seed_db(n: int = 150) -> list[tuple[str, str]]:
    """دیتابیس موقت با n بازی تمام‌شده + آمار و shot map."""
    from src.xgpedia.config import load_team_mapping
    from src.xgpedia.db import db, init_db

    init_db()
    teams = list(load_team_mapping().get("teams", {}))[:40]
    pairs: list[tuple[str, str]] = []
    shots = [[50.0, 30.0, 0.2, "goal", "Player A", 10], [40.0, 20.0, 0.1, "sot", "Player B", 55]]
    with db() as conn:
        for i in range(n):
            h, a = teams[i % len(teams)], teams[(i + 1 + i // len(teams)) % len(teams)]
            fid = f"bench:{i}"
            day = f"2026-{1 + i % 11:02d}-{1 + i % 27:02d}T15:00:00+00:00"
            conn.execute(
                "INSERT OR REPLACE INTO fixtures (fixture_id, provider, competition, season, kickoff_utc,"
                " home_team, away_team, status, collected_at) VALUES (?,?,?,?,?,?,?,'finished',?)",
                (fid, "bench", "Premier League", "2026", day, h, a, day),
            )
            for team, xg, goals in ((h, 1.4, 2), (a, 0.9, 1)):
                for metric, value in (("expected_goals", xg), ("goals", goals), ("big_chances", 2)):
                    conn.execute(
                        "INSERT OR REPLACE INTO fixture_statistics (fixture_id, team, metric, value,"
                        " provider, collected_at) VALUES (?,?,?,?,?,?)",
                        (fid, team, metric, value, "fotmob", day),
                    )
            conn.execute(
                "INSERT OR REPLACE INTO fixture_post_match VALUES (?,?,?,?)",
                (fid, json.dumps({"home_shots": shots, "away_shots": shots, "xg_provider": "fotmob"}),
                 "fotmob", day),
            )
            pairs.append((h, a))
    return pairs


# ─── PERF-01 / 06: نام باشگاه‌ها ───

@bench("perf01.canonical_team_name")
def _b_canon(tmp: Path):
    from src.xgpedia.config import canonical_team_name

    names = _name_corpus()
    return (lambda: [canonical_team_name(n) for n in names]), len(names), None


@bench("perf01.canonical_team_name_cold")
def _b_canon_cold(tmp: Path):
    """حافظه و ایندکس در هر تکرار دور ریخته می‌شوند (اولین بار هر نام)."""
    from src.xgpedia import config

    names = _name_corpus()

    def run() -> None:
        config._team_resolver = None
        index = getattr(config, "_canonical_team_index", None)  # نام پیش از PERF-01
        if index is not None:
            index.cache_clear()
        fold = getattr(config, "_ascii_fold_str", None)  # PERF-06
        if fold is not None:
            fold.cache_clear()
        for n in names:
            config.canonical_team_name(n)

    return run, len(names), None


@bench("perf01.team_name_fa")
def _b_name_fa(tmp: Path):
    from src.xgpedia.config import team_name_fa

    names = _name_corpus()[::4]
    return (lambda: [team_name_fa(n) for n in names]), len(names), None


@bench("perf06.ascii_fold")
def _b_fold(tmp: Path):
    from src.xgpedia import config

    names = _name_corpus()
    return (lambda: [config._ascii_fold(n) for n in names]), len(names), None


# ─── PERF-02: لیگ ───

@bench("perf02.league_by_name")
def _b_league(tmp: Path):
    from src.xgpedia.core.leagues import league_by_name

    raws = ["Premier League - Matchday 5", "UEFA Champions League 2026/27", "Unknown Cup Final", "LaLiga EA Sports"]
    return (lambda: [league_by_name(r) for r in raws]), len(raws), None


# ─── PERF-03: عدد روز ───

@bench("perf03.number_of_day_hydrations")
def _b_nod(tmp: Path):
    import asyncio

    from src.xgpedia.providers import number_of_day_free as nod
    from src.xgpedia.workflows import studio_modular_generators as gen

    calls = {"hydrate": 0, "on_event_loop": 0}
    real = nod.hydrate_number_of_day_item

    def counting(item: dict) -> dict:
        calls["hydrate"] += 1
        try:
            asyncio.get_running_loop()
            calls["on_event_loop"] += 1
        except RuntimeError:
            pass
        return real(item)

    async def fake_render_files(**kwargs):
        return None

    item = dict(nod.load_number_of_day_presets()[0])

    def run() -> None:
        saved = nod.hydrate_number_of_day_item, gen.render_post_files
        nod.hydrate_number_of_day_item, gen.render_post_files = counting, fake_render_files
        try:
            asyncio.run(gen.generate_number_of_day_post_async(item))
        finally:
            nod.hydrate_number_of_day_item, gen.render_post_files = saved

    run()
    return (lambda: real(dict(item))), 1, dict(calls)


# ─── PERF-04: سه نقطهٔ «عمداً بهینه‌نشده» ───

@bench("perf04.inline_club_catalog")
def _b_inline(tmp: Path):
    from src.xgpedia.publishers import inline_query

    return (lambda: inline_query._load_club_catalog()), 1, None


@bench("perf04.lookup_db_match_opta")
def _b_opta(tmp: Path):
    from src.xgpedia.providers import opta_hub

    pairs = _seed_db()
    targets = [pairs[0], pairs[60], pairs[-1], ("Nowhere FC", "Elsewhere FC")]
    return (lambda: [opta_hub.lookup_db_match_opta(h, a) for h, a in targets]), len(targets), None


@bench("perf04.fc27_brand_logo")
def _b_fc27(tmp: Path):
    from src.xgpedia.render.card_kit import player_fc27_card

    return (lambda: player_fc27_card._brand_xg_red_data_uri()), 1, None


# ─── PERF-07: فهرست shot map ───

@bench("perf07.list_db_shotmap_matches")
def _b_shotmap(tmp: Path):
    import sqlite3

    from src.xgpedia.providers import opta_hub

    _seed_db()
    queries: list[str] = []
    real_connect = sqlite3.connect

    def traced(*args, **kwargs):
        conn = real_connect(*args, **kwargs)
        conn.set_trace_callback(queries.append)
        return conn

    sqlite3.connect = traced
    try:
        items = opta_hub.list_db_shotmap_matches(limit=10)
    finally:
        sqlite3.connect = real_connect
    counts = {
        "items": len(items),
        "goal_value_selects": sum("SELECT value FROM fixture_statistics" in q for q in queries),
        "schema_scripts": sum("CREATE TABLE IF NOT EXISTS fixtures" in q for q in queries),
    }
    return (lambda: opta_hub.list_db_shotmap_matches(limit=10)), 1, counts


# ─── PERF-08: تله‌متری ───

@bench("perf08.record_card_render_modules")
def _b_telemetry(tmp: Path):
    import sqlite3

    from src.xgpedia.core import capability_telemetry as ct

    body = "".join(f'<div class="xm" data-mod="m{i}"></div>' for i in range(8))
    path = tmp / "telemetry.sqlite"
    opened = {"n": 0}
    real_connect = sqlite3.connect

    def counting(*args, **kwargs):
        opened["n"] += 1
        return real_connect(*args, **kwargs)

    ct.record_card_render_modules("bench", body, db_path=path)
    sqlite3.connect = counting
    try:
        ct.record_card_render_modules("bench", body, db_path=path)
    finally:
        sqlite3.connect = real_connect
    return (lambda: ct.record_card_render_modules("bench", body, db_path=path)), 1, {"connections": opened["n"]}


# ─── PERF-09: نشان غایب ───

@bench("perf09.missing_badge_fetches")
def _b_badge(tmp: Path):
    import urllib.request

    from src.xgpedia.providers import pl_badges_free as pl
    from src.xgpedia.providers import ucl_badges_free as ucl

    fetched: list[str] = []

    def failing(req, *args, **kwargs):
        fetched.append(req.full_url)
        raise OSError("offline")

    saved = urllib.request.urlopen, pl.BADGE_CACHE_DIR, ucl.BADGE_CACHE_DIR, pl.LOCAL_CRESTS_DIR, ucl.LOCAL_CRESTS_DIR
    urllib.request.urlopen = failing
    pl.BADGE_CACHE_DIR = ucl.BADGE_CACHE_DIR = tmp / "badges"
    pl.LOCAL_CRESTS_DIR = ucl.LOCAL_CRESTS_DIR = tmp / "no_crests"
    counts: dict[str, int] = {}
    try:
        for label, club in (("pl", "Arsenal"), ("ucl", "Real Madrid")):
            fetched.clear()
            for _ in range(10):
                pl.get_pl_badge_data_uri(club)
            counts[f"{label}_fetches_for_10_renders"] = len(fetched)
    finally:
        urllib.request.urlopen, pl.BADGE_CACHE_DIR, ucl.BADGE_CACHE_DIR, pl.LOCAL_CRESTS_DIR, ucl.LOCAL_CRESTS_DIR = saved
    return (lambda: pl.lookup_pl_club("Arsenal")), 1, counts


# ─── PERF-10: regex و جدول‌ها ───

@bench("perf10.role_bound_entities")
def _b_validate(tmp: Path):
    from src.xgpedia.editorial import validate

    text = "مهاجم ارلینگ هالند در این بازی دو گل زد و هافبک مارتین اودگارد پاس گل داد. " * 3
    return (lambda: validate._extract_role_bound_entities(text)), 1, None


@bench("perf10.normalize_football_persian")
def _b_ency(tmp: Path):
    from src.xgpedia.editorial.football_encyclopedia import normalize_football_persian

    text = "آرسنال با پرس شدید و بی‌نقص بازی را برد؛ منچسترسیتی در ضدحمله خطرناک بود. " * 4
    return (lambda: normalize_football_persian(text)), 1, None


@bench("perf10.localize_caption_numbers")
def _b_caption(tmp: Path):
    from src.xgpedia.publishers.telegram_publish import localize_caption_numbers

    text = "<b>آرسنال 2 - 1 چلسی</b>\nxG: 1.85 - 0.92 | مالکیت 58% #XGPedia @XGPedia https://t.me/x\n" * 3
    return (lambda: localize_caption_numbers(text)), 1, None


@bench("perf10.strip_html_for_plain")
def _b_strip(tmp: Path):
    from src.xgpedia.publishers.omnichannel import strip_html_for_plain

    text = "<b>تیتر</b><br/>متن <i>کج</i> با <a href='x'>لینک</a><br>\n" * 5
    return (lambda: strip_html_for_plain(text)), 1, None


@bench("perf10.identity_fold")
def _b_idfold(tmp: Path):
    from src.xgpedia.core import identity_service

    names = _name_corpus()
    return (lambda: [identity_service._fold(n) for n in names]), len(names), None


@bench("perf10.hydration_get_cached")
def _b_hydration(tmp: Path):
    from src.xgpedia.core import hydration_cache as hc
    from src.xgpedia.db import init_db

    init_db()
    hc.set_cached("bench:key", "fpl_bootstrap", {"a": list(range(20))})
    return (lambda: hc.get_cached("bench:key")), 1, None


# ─── PERF-11: بارگذاری پیش‌تنظیم‌ها ───

@bench("perf11.load_all_presets")
def _b_presets(tmp: Path):
    import importlib
    import pkgutil

    import src.xgpedia.providers as providers

    loaders = []
    for info in pkgutil.iter_modules(providers.__path__):
        module = importlib.import_module(f"src.xgpedia.providers.{info.name}")
        for name, obj in vars(module).items():
            if name.startswith("load_") and name.endswith("presets") and obj.__module__ == module.__name__:
                loaders.append(obj)
    return (lambda: [fn() for fn in loaders]), len(loaders), {"loaders": len(loaders)}


# ─── PERF-12: data URI ───

@bench("perf12.crest_data_uri")
def _b_crest(tmp: Path):
    from src.xgpedia.render import cards

    crest = tmp / "ARS.svg"
    crest.write_text("<svg xmlns='http://www.w3.org/2000/svg'>" + "<path d='M0 0L1 1'/>" * 1500 + "</svg>")
    cards.team_crest_path = lambda name: crest
    return (lambda: cards._crest_data_uri("Arsenal")), 1, {"bytes": crest.stat().st_size}


@bench("perf12.brand_avatar_data_uri")
def _b_avatar(tmp: Path):
    from src.xgpedia.render import cards

    return (lambda: cards._brand_avatar_data_uri()), 1, None


# ─── PERF-13: Dixon-Coles ───

@bench("perf13.dixon_coles_matrix")
def _b_dc(tmp: Path):
    from src.xgpedia.analytics.metrics import dixon_coles_matrix

    pairs = [(0.3, 2.9), (1.45, 1.1), (2.2, 0.7), (0.0, 0.0)]
    return (lambda: [dixon_coles_matrix(h, a) for h, a in pairs]), len(pairs), None


# ─── PERF-15: init_db ───

@bench("perf15.init_db")
def _b_init(tmp: Path):
    from src.xgpedia.db import init_db

    init_db()
    return init_db, 1, None


# ─── مقیاس سنجش: رندر HTML یک کارت کامل ───

@bench("ref.render_card_html")
def _b_ref(tmp: Path):
    from src.xgpedia.design_masters import _render_master_number_of_day

    return (lambda: _render_master_number_of_day("4:5")), 1, None


def run(selected: list[str], *, repeat: int, min_time: float) -> dict:
    out: dict = {
        "python": platform.python_version(),
        "platform": platform.system(),
        "results": {},
    }
    names = [n for n in BENCHES if not selected or any(n.startswith(s) for s in selected)]
    for name in names:
        with tempfile.TemporaryDirectory(prefix="xgp_perf_", ignore_cleanup_errors=True) as tmp:
            fn, ops, counts = BENCHES[name](Path(tmp))
            us = measure(fn, ops, repeat=repeat, min_time=min_time)
        row: dict = {"us_per_op": round(us, 3) if math.isfinite(us) else None}
        if counts:
            row["counts"] = counts
        out["results"][name] = row
        print(f"{name:40} {us:12.2f} µs  {counts or ''}", flush=True)
    return out


def compare(a: Path, b: Path) -> None:
    left = json.loads(a.read_text(encoding="utf-8"))["results"]
    right = json.loads(b.read_text(encoding="utf-8"))["results"]
    print(f"{'bench':40} {'before µs':>12} {'after µs':>12} {'ratio':>7}  counts")
    for name in sorted(left.keys() & right.keys()):
        x, y = left[name]["us_per_op"], right[name]["us_per_op"]
        counts = ""
        if left[name].get("counts") != right[name].get("counts"):
            counts = f"{left[name].get('counts')} -> {right[name].get('counts')}"
        print(f"{name:40} {x:12.2f} {y:12.2f} {x / y if y else 0:6.2f}x  {counts}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="XGPedia phase 5 benchmarks")
    parser.add_argument("names", nargs="*", help="پیشوند نام سنجه")
    parser.add_argument("--json", type=Path)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--min-time", type=float, default=0.1)
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("BEFORE", "AFTER"))
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # کنسول ویندوز
    if args.compare:
        compare(*args.compare)
        return 0
    with tempfile.TemporaryDirectory(prefix="xgp_perf_db_", ignore_cleanup_errors=True) as tmp:
        os.environ["DATABASE_PATH"] = str(Path(tmp) / "bench.sqlite")
        os.environ["TELEGRAM_BOT_TOKEN"] = ""
        sys.path.insert(0, str(ROOT))
        result = run(args.names, repeat=args.repeat, min_time=args.min_time)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
