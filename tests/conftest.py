"""تنظیمات مشترک pytest برای XGPedia:
- ایزوله‌سازی کامل توکن‌ها/نشست‌های X و Instagram در `tmp_path` (بدون نوشتن در ریشهٔ ریپو)
- تضمین وجود فیکسچر `data/samples/fact.json` از روی `tests/fixtures/fact.json` در checkout تمیز
- ایزوله‌سازی کامل حافظهٔ سلامت APIها (`api_health`) در حالت حافظه (بدون نوشتن روی دیسک)
- مسدودسازی درخواست‌های تصادفی شبکه (ویکی‌پدیا / RSS / FPL / LLM آنلاین / urllib خارجی)
  در تست‌های واحد تا کل مجموعهٔ تست‌ها سریع، یکدست و ۱۰۰٪ مستقل از اینترنت باشد.
- Stage Two / A20: یک اجرای تست درخت کاری را دست‌نخورده می‌گذارد؛ همهٔ مسیرهای نوشتنی
  (DB، payload خام، کش providerها، دایرةالمعارف) به پوشهٔ موقت می‌روند و در پایان جلسه،
  هر تغییر در درخت پروژه گزارش و اجرا FAIL می‌شود.
"""
from __future__ import annotations

import sys

# COMP-02: f-stringهای PEP 701 روی مفسر قدیمی SyntaxError می‌دهند؛ زودتر و روشن متوقف شو
if sys.version_info < (3, 12):
    sys.exit(f"XGPedia requires Python 3.12+ (found {sys.version_info[0]}.{sys.version_info[1]}).")

import atexit
import os
import shutil
import socket
import tempfile
import urllib.request
from pathlib import Path

import pytest

# v0.80.4 — ایزولهٔ دیتابیس: pytest هرگز نباید در data/dev.sqlite واقعیِ پروژه بنویسد.
# قبلاً ۱۲ تست در <project>/data/ می‌نوشتند و ردیف‌هایی با کلید واقعی (مثل fpl_element_summary:<id>،
# TTL شش‌ساعته، دادهٔ ساختگی) در api_hydration_cache باقی می‌ماند و اجرای واقعیِ بعدی را آلوده می‌کرد.
# این بلوک باید پیش از import هر ماژول src.* اجرا شود (config مسیر را هنگام import می‌خواند).
# برای عیب‌یابی عمدی روی DB واقعی: XGPEDIA_TEST_KEEP_DB=1
if not os.environ.get("XGPEDIA_TEST_KEEP_DB"):
    _TEST_DB_DIR = tempfile.mkdtemp(prefix="xgpedia_pytest_db_")
    os.environ["DATABASE_PATH"] = os.path.join(_TEST_DB_DIR, "pytest.sqlite")
    # A20: payload خام providerها هم بیرون از درخت پروژه نوشته شود
    os.environ["RAW_PAYLOAD_DIR"] = os.path.join(_TEST_DB_DIR, "raw")
    _TEST_DB_PATH = Path(os.environ["DATABASE_PATH"])
    _SCRATCH_DIR = Path(tempfile.mkdtemp(prefix="xgpedia_pytest_scratch_"))
    atexit.register(shutil.rmtree, _TEST_DB_DIR, ignore_errors=True)
    atexit.register(shutil.rmtree, _SCRATCH_DIR, ignore_errors=True)
else:
    _TEST_DB_PATH = None
    _SCRATCH_DIR = None

_REPO_ROOT = Path(__file__).resolve().parent.parent
_FIXTURE_FACT = _REPO_ROOT / "tests" / "fixtures" / "fact.json"
_SAMPLE_FACT = _REPO_ROOT / "data" / "samples" / "fact.json"


@pytest.fixture(scope="session", autouse=True)
def _isolate_writable_paths():
    """A20: ثابت‌های مسیری که در زمان import به داخل درخت پروژه اشاره می‌کنند، برای کل جلسه موقت می‌شوند."""
    if _SCRATCH_DIR is None:
        yield
        return
    from src.xgpedia.core import capability_telemetry, routine_manager, routine_runner, routine_state
    from src.xgpedia.editorial import football_encyclopedia
    from src.xgpedia.providers import (
        dynamic_crests,
        pl_badges_free,
        pl_picker_free,
        shotmap_xg_free,
        ucl_badges_free,
    )

    saved: list[tuple[object, str, object]] = []

    def redirect(obj: object, name: str, target: object) -> None:
        saved.append((obj, name, getattr(obj, name)))
        setattr(obj, name, target)

    # پوشه‌های کش providerها (mkdir در زمان فراخوانی) — نام پوشه مثل درخت واقعی می‌ماند
    for module, name in (
        (shotmap_xg_free, "SHOTMAP_CACHE_DIR"),
        (dynamic_crests, "BADGE_CACHE_DIR"),
        (pl_badges_free, "BADGE_CACHE_DIR"),
        (ucl_badges_free, "BADGE_CACHE_DIR"),
        (pl_picker_free, "_UNDERSTAT_CACHE_DIR"),
        (pl_picker_free, "_CSV_H2H_CACHE_DIR"),
    ):
        redirect(module, name, _SCRATCH_DIR / "output" / getattr(module, name).name)

    # دایرةالمعارفِ تحت کنترل نسخه: تست‌ها روی یک کپی کار می‌کنند
    original_encyclopedia = football_encyclopedia.ENCYCLOPEDIA_PATH
    encyclopedia_copy = _SCRATCH_DIR / "config" / original_encyclopedia.name
    encyclopedia_copy.parent.mkdir(parents=True, exist_ok=True)
    if original_encyclopedia.exists():
        shutil.copyfile(original_encyclopedia, encyclopedia_copy)
    redirect(football_encyclopedia, "ENCYCLOPEDIA_PATH", encyclopedia_copy)

    # وقتی یک تست محیط را پاک می‌کند (patch.dict(..., clear=True))، مسیر پیش‌فرض DB واقعی
    # پروژه نباید به‌کار بیفتد؛ در آن حالت DB آزمایشی جلسه برگردانده می‌شود
    for module in (capability_telemetry, routine_manager, routine_runner, routine_state):
        original = module._active_db_path

        def guarded(db_path=None, *, _original=original):
            if db_path is None and not str(os.environ.get("DATABASE_PATH") or "").strip():
                return _TEST_DB_PATH
            return _original(db_path)

        redirect(module, "_active_db_path", guarded)

    yield
    for obj, name, value in reversed(saved):
        setattr(obj, name, value)


@pytest.fixture(scope="session", autouse=True)
def _ensure_sample_fact_fixture():
    """در checkout تمیز که پوشهٔ data/ وجود ندارد، فیکسچر fact.json را از tests/fixtures/ کپی می‌کند.

    پوشه‌هایی که این فیکسچر خودش ساخته است در پایان جلسه حذف می‌شوند تا درخت پروژه دست‌نخورده بماند.
    """
    created = False
    created_dirs: list[Path] = []
    if not _SAMPLE_FACT.exists() and _FIXTURE_FACT.exists():
        probe = _SAMPLE_FACT.parent
        while not probe.exists():
            created_dirs.append(probe)
            probe = probe.parent
        _SAMPLE_FACT.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(_FIXTURE_FACT, _SAMPLE_FACT)
        created = True
    yield
    if created and _SAMPLE_FACT.exists():
        try:
            _SAMPLE_FACT.unlink()
        except OSError:
            pass
    for directory in sorted(created_dirs, key=lambda p: len(p.parts), reverse=True):
        try:
            directory.rmdir()
        except OSError:
            pass


@pytest.fixture(autouse=True)
def _block_accidental_live_http_and_llm(monkeypatch, tmp_path):
    # ۰) ایزوله‌سازی فایل‌های توکن واقعی کاربر (X / Instagram) درون tmp_path تا هرگز در ریشهٔ ریپو نشت نکنند
    try:
        from src.xgpedia.publishers import x_oauth, omnichannel
        monkeypatch.setattr(x_oauth, "X_TOKEN_STORE", tmp_path / "test_x_tokens.json")
        monkeypatch.setattr(omnichannel, "IG_SESSION_FILE", tmp_path / "test_ig_session.json")
    except Exception:
        pass

    # ۱) ایزوله‌سازی حافظهٔ سلامت APIها برای هر تست
    try:
        from src.xgpedia.core import api_health
        api_health.configure_health_store(persist=False, clear=True)
    except Exception:
        pass

    # ۲) مسدودسازی ویکی‌پدیا/اخبار تصادفی
    from src.xgpedia.providers import live_intel_free as lif
    monkeypatch.setattr(lif, "fetch_live_coach_wikipedia", lambda team, **kw: (None, None))
    monkeypatch.setattr(lif, "fetch_match_breaking_news", lambda h, a, **kw: [])

    # ۳) مسدودسازی FPL / تصاویر آنلاین / generate_text تصادفی
    try:
        from src.xgpedia.providers import fpl_free
        monkeypatch.setattr(fpl_free, "fetch_fpl_bootstrap", lambda *a, **kw: None)
        monkeypatch.setattr(fpl_free, "fetch_fpl_fixtures", lambda *a, **kw: [])
    except Exception:
        pass

    try:
        from src.xgpedia.providers import quote_free
        monkeypatch.setattr(quote_free, "_download_image_data_uri", lambda *a, **kw: "")
        monkeypatch.setattr(quote_free, "_fetch_og_image_from_article", lambda *a, **kw: "")
        monkeypatch.setattr(quote_free, "_fetch_wikipedia_portrait", lambda *a, **kw: "")
    except Exception:
        pass

    try:
        from src.xgpedia.providers import debate_free
        monkeypatch.setattr(debate_free, "_download_image_data_uri", lambda *a, **kw: "")
        monkeypatch.setattr(debate_free, "_fetch_wikipedia_portrait", lambda *a, **kw: "")
    except Exception:
        pass

    try:
        from src.xgpedia.editorial import llm_provider
        monkeypatch.setattr(llm_provider, "generate_text", lambda *a, **kw: "")
    except Exception:
        pass

    # ۴) مسدودسازی httpx.post و urllib.request.urlopen خارجی
    try:
        import httpx

        def _offline_httpx_post(*a, **kw):
            raise RuntimeError("Live httpx.post disabled in unit tests")

        monkeypatch.setattr(httpx, "post", _offline_httpx_post)
    except Exception:
        pass

    _orig_urlopen = urllib.request.urlopen

    def _offline_urlopen(url, *a, **kw):
        u = url.full_url if hasattr(url, "full_url") else str(url)
        if u.startswith(("file://", "http://127.0.0.1", "http://localhost")):
            return _orig_urlopen(url, *a, **kw)
        raise RuntimeError(f"Live external urllib disabled in unit tests: {u[:80]}")

    monkeypatch.setattr(urllib.request, "urlopen", _offline_urlopen)

    # توکن‌های واقعی `.env` مالک وارد تست‌ها نشوند (DEPS-03)
    for _name in ("FOOTBALL_DATA_API_KEY", "FOOTBALL_DATA_ORG_TOKEN"):
        monkeypatch.delenv(_name, raising=False)

    # ۵) محافظ آفلاین در سطح socket (Review 4 — جلوگیری از نشت httpx.get / httpx.Client / curl_cffi به اینترنت)
    if not os.environ.get("XGPEDIA_TEST_ALLOW_NET"):
        _orig_sock_connect = socket.socket.connect
        _orig_create_conn = socket.create_connection

        def _is_loopback_host(host: object) -> bool:
            h = str(host or "").strip().lower()
            return h in ("", "localhost", "127.0.0.1", "::1", "0.0.0.0") or h.startswith("127.")

        def _offline_socket_connect(self, address):
            if getattr(self, "family", None) not in (socket.AF_INET, socket.AF_INET6):
                return _orig_sock_connect(self, address)
            host = address[0] if isinstance(address, tuple) and address else ""
            if _is_loopback_host(host):
                return _orig_sock_connect(self, address)
            raise RuntimeError(f"Live external socket disabled in unit tests: {host}")

        def _offline_create_connection(address, *a, **kw):
            host = address[0] if isinstance(address, tuple) and address else ""
            if _is_loopback_host(host):
                return _orig_create_conn(address, *a, **kw)
            raise RuntimeError(f"Live external socket disabled in unit tests: {host}")

        monkeypatch.setattr(socket.socket, "connect", _offline_socket_connect)
        monkeypatch.setattr(socket, "create_connection", _offline_create_connection)


def require_chromium() -> None:
    """در صورت نصب‌نبودن باینری Chromium، تست رندر را تمیز skip می‌کند (به‌جای کرش در محیط تمیز)."""
    pw = pytest.importorskip("playwright.sync_api", reason="playwright not installed")
    try:
        with pw.sync_playwright() as p:
            exe = Path(p.chromium.executable_path)
            if not exe.exists():
                pytest.skip(f"Playwright Chromium binary not installed at {exe}")
    except Exception as exc:
        pytest.skip(f"Playwright Chromium unavailable: {exc}")


# ── v0.99.8 audit-fixes-a ──────────────────────────────────────────────────────
# تست‌های وابسته به دارایی‌های سنگین (فونت‌ها، لوگوی باشگاه‌ها، design_masters، پس‌زمینه‌ها) در
# پکیج handoff حذف شده‌اند؛ روی checkout بدون دارایی این تست‌ها باید skip شوند نه FAIL.
# روی سیستم مالک که دارایی‌ها موجودند هیچ تغییری رخ نمی‌دهد.
_ASSET_DEPENDENT_TESTS = {
    'tests/test_render_cards.py::test_studio_template_folder_exists_and_renders_exact_design': 'brand/fonts',
    'tests/test_v361_five_cards_fixes.py::test_v361_pl_badges_offline_crests_and_tla_lookup': 'brand/crests',
    'tests/test_v362_hotfixes.py::test_v362_real_pl_logos_in_injury_standings_and_player_profile': 'brand/crests',
    'tests/test_v45_ucl_full_support.py::test_ucl_glossary_identities_mapping_and_venues_symmetry': 'brand/crests',
    'tests/test_v45_ucl_full_support.py::test_pl_badges_bridge_transparently_resolves_ucl_clubs_and_offline_crests': 'brand/crests',
    'tests/test_v46_laliga_full_support.py::test_laliga_all_20_clubs_symmetric_in_all_four_configs_and_crests': 'brand/crests',
    'tests/test_v46_laliga_full_support.py::test_pl_badges_bridge_resolves_laliga_clubs_and_offline_crests': 'brand/crests',
    'tests/test_v47_seriea_full_support.py::test_seriea_all_20_clubs_symmetric_in_all_four_configs_and_crests': 'brand/crests',
    'tests/test_v47_seriea_full_support.py::test_pl_badges_bridge_resolves_seriea_clubs_and_offline_crests': 'brand/crests',
    'tests/test_v48_bundesliga_full_support.py::test_bundesliga_all_18_clubs_symmetric_in_all_four_configs_and_crests': 'brand/crests',
    'tests/test_v48_bundesliga_full_support.py::test_pl_badges_bridge_resolves_bundesliga_clubs_and_offline_crests': 'brand/crests',
    'tests/test_v49_ligue1_full_support.py::test_ligue1_all_18_clubs_symmetric_in_all_four_configs_and_crests': 'brand/crests',
    'tests/test_v49_ligue1_full_support.py::test_pl_badges_bridge_resolves_ligue1_clubs_and_offline_crests': 'brand/crests',
    'tests/test_v52_crests_coaches_shortnames_validator.py::test_crest_data_uri_prefers_live_espn_png_over_placeholder_svg': 'brand/crests',
    'tests/test_v63_europa_league_full_support.py::test_151_clubs_1to1_symmetry_no_windows_reserved_and_all_36_uel_clubs_complete': 'brand/crests',
    'tests/test_v68_top_scorers_penalties_crests_and_goal_api.py::test_build_league_scorer_entry_has_persian_name_real_club_crest_penalties_and_xg': 'brand/crests',
    'tests/test_v68_top_scorers_penalties_crests_and_goal_api.py::test_top_scorers_card_uses_european_crest_and_prevents_row8_clipping': 'brand/crests',
    'tests/test_v75_visual_regression_smoke.py::test_visual_smoke_four_flagship_cards_real_png_and_no_overflow': 'brand/fonts',
    'tests/test_v840_design_system_phase0.py::test_r37_offline_font_css_is_cached_in_memory': 'brand/fonts',
    'tests/test_v850_d07_and_final_docs.py::test_d07_studio_templates_have_no_large_inline_base64_and_refs_exist': 'brand/backgrounds',
    'tests/test_v850_d07_and_final_docs.py::test_d07_heavy_crest_svgs_optimized_and_valid_xml': 'brand/crests',
    'tests/test_v860_interactive_design_masters.py::test_v860_all_25_cards_manifest_and_gallery_present_on_disk': 'design_masters',
    'tests/test_v870_phase2_brand_and_posters.py::test_v870_design_master_special_poster_and_visual_qa_registered': 'design_masters',
    'tests/test_v920_gallery_webapp.py::test_v920_gallery_server_serves_index_and_shared_fonts_and_blocks_traversal': 'design_masters',
    'tests/test_v930_capability_telemetry.py::test_v931_per_card_submodule_extraction_and_detail_report': 'design_masters',
}


def _asset_missing(rel: str) -> bool:
    d = _REPO_ROOT / rel
    if not d.exists():
        return True
    return d.is_dir() and not any(d.iterdir())


def pytest_runtest_setup(item):
    req = _ASSET_DEPENDENT_TESTS.get(str(item.nodeid).replace("\\", "/"))
    if req and _asset_missing(req):
        pytest.skip(f"دارایی سنگین در این checkout موجود نیست: {req} (از زیپ handoff حذف شده است)")


# ── Stage Two / A20 — بررسی درخت کاری در پایان جلسه ───────────────────────────
# تصویر درخت: مسیر نسبی → (اندازه، mtime_ns) برای فایل و None برای پوشه. خروجی‌های خودِ
# ابزار تست (کش pytest، pyc، دادهٔ coverage) نادیده گرفته می‌شوند. اندازه و mtime نمایشگر
# سریع تغییرند؛ گزارش شواهد با SHA-256 همهٔ فایل‌ها جداگانه و بیرون از pytest سنجیده می‌شود.
_TREE_IGNORED_DIRS = frozenset({
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache",
    "htmlcov", "node_modules",
})
_TREE_BEFORE: dict[str, tuple[int, int] | None] | None = None
_TREE_LIST_LIMIT = 20


def _snapshot_tree(root: Path) -> dict[str, tuple[int, int] | None]:
    snapshot: dict[str, tuple[int, int] | None] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        # `.pytest_tmp*` همان basetemp خود pytest است (دستور استاندارد روی ویندوز) و در .gitignore آمده
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in _TREE_IGNORED_DIRS and not d.endswith(".egg-info") and not d.startswith(".pytest_tmp")
        )
        base = Path(dirpath)
        for name in dirnames:
            snapshot[f"d:{(base / name).relative_to(root).as_posix()}"] = None
        for name in sorted(filenames):
            if name.startswith(".coverage") or name.endswith((".pyc", ".pyo")):
                continue
            path = base / name
            try:
                stat = path.stat()
            except OSError:
                continue
            snapshot[f"f:{path.relative_to(root).as_posix()}"] = (stat.st_size, stat.st_mtime_ns)
    return snapshot


def _tree_changes(
    before: dict[str, tuple[int, int] | None], after: dict[str, tuple[int, int] | None]
) -> dict[str, list[str]]:
    """تفاوت دو تصویر درخت: فایل تغییرکرده، ورودی تازه (فایل یا پوشه) و ورودی حذف‌شده."""
    return {
        "modified": sorted(
            key[2:] for key in before.keys() & after.keys()
            if key.startswith("f:") and before[key] != after[key]
        ),
        "added": sorted(key[2:] for key in after.keys() - before.keys()),
        "removed": sorted(key[2:] for key in before.keys() - after.keys()),
    }


def pytest_sessionstart(session) -> None:
    global _TREE_BEFORE
    if _SCRATCH_DIR is not None:
        _TREE_BEFORE = _snapshot_tree(_REPO_ROOT)


@pytest.hookimpl(tryfirst=True)
def pytest_sessionfinish(session, exitstatus) -> None:
    """تغییر درخت کاری در طول جلسه = آلودگی تست؛ با پیام روشن، اجرا FAIL می‌شود."""
    if _TREE_BEFORE is None:
        return
    changes = _tree_changes(_TREE_BEFORE, _snapshot_tree(_REPO_ROOT))
    if not any(changes.values()):
        return
    lines = ["A20: the test session changed the working tree (it must stay byte-identical):"]
    for kind in ("modified", "added", "removed"):
        for rel in changes[kind][:_TREE_LIST_LIMIT]:
            lines.append(f"  {kind}: {rel}")
        hidden = len(changes[kind]) - _TREE_LIST_LIMIT
        if hidden > 0:
            lines.append(f"  {kind}: ... and {hidden} more")
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    if reporter is not None:
        reporter.write_sep("=", "A20 working-tree check", red=True)
        for line in lines:
            reporter.write_line(line, red=True)
    else:
        for line in lines:
            print(line)
    session.exitstatus = pytest.ExitCode.TESTS_FAILED
