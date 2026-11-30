"""تست‌های رگرسیون ممیزی v0.80.4 — هر تست روی کد قبلی باید رد می‌شد.

پوشش: دروازهٔ عددی (اعشار فارسی) · انتشار هم‌زمان (claim اتمی) · زمان‌بند (سقف تأخیر/claim/اعلان) ·
ثبت متریک فقط برای تصمیم موفق · ریلز دابل‌تپ · fdo_id یکتا · نشت کلید Pollinations · فصل نامعتبر.
بدون شبکه و بدون توکن؛ هر تست async با asyncio.run اجرا می‌شود.
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.xgpedia import db as db_mod  # noqa: E402
from src.xgpedia.db import SCHEMA  # noqa: E402
from src.xgpedia.editorial.llm_provider import DraftOutput  # noqa: E402
from src.xgpedia.editorial.validate import extract_numbers, validate  # noqa: E402
from src.xgpedia.normalization.models import (  # noqa: E402
    Last5, MatchFacts, SourceInfo, StatValue, TeamSide,
)
from src.xgpedia.publishers import telegram_publish as tp  # noqa: E402
from src.xgpedia.workflows import scheduling as sched  # noqa: E402

ADMIN = 111


# ───────────────────────── ۱) دروازهٔ عددی ─────────────────────────
def _match() -> MatchFacts:
    return MatchFacts(
        fixture_id="api-football:1",
        competition={"name": "Premier League", "season": "2026/27"},
        kickoff_utc="2026-11-14T17:30:00Z",
        source=SourceInfo(provider="api-football", collected_at="2026-11-13T09:00:00Z"),
        home=TeamSide(name_fa="آرسنال", name_en="Arsenal",
                      last5=Last5(n=5, points=10, goals_for=9, goals_against=4),
                      xg_for_avg=StatValue(value=1.82, n=5, provider="api-football"),
                      corners_avg=StatValue(value=6.1, n=5)),
        away=TeamSide(name_fa="چلسی", name_en="Chelsea",
                      last5=Last5(n=5, points=7, goals_for=6, goals_against=6),
                      xg_for_avg=None, corners_avg=StatValue(value=5.4, n=5)),
    )


def _draft(**kw) -> DraftOutput:
    base = dict(status="ok", title="آرسنال در فرم بهتر است",
                bullets=["آرسنال ۱۰ امتیاز از ۵ بازی اخیر", "میانگین xG: 1.82 در ۵ بازی"],
                caption="تحلیل پیش‌بازی با دادهٔ کامل.",
                source_note="API-Football · 2026-11-13", uncertainties=[])
    base.update(kw)
    return DraftOutput(**base)


@pytest.mark.parametrize("text,expected", [
    ("xG برابر 2.5 بود", [2.5]),
    ("xG برابر ۲.۵ بود", [2.5]),
    ("xG برابر ۲٫۵ بود", [2.5]),          # ممیز اعشار فارسی/عربی
    ("xG برابر ۲/۵ بود", [2.5]),           # اعشار با اسلش (رایج در تایپ فارسی)
    ("xG برابر 2,5 بود", [2.5]),           # ویرگول اعشار
    ("۱٬۲۰۰ شوت", [1200.0]),               # هزارگان فارسی
    ("1,200 شوت", [1200.0]),
    ("1,234,567 بیننده", [1234567.0]),
    ("مالکیت ۶۲٪", [62.0]),
    ("بین ۳ تا ۵ گل", [3.0, 5.0]),
    ("تاریخ 2026/11/28", [2026.0, 11.0, 28.0]),
])
def test_extract_numbers_treats_decimal_tokens_as_one_number(text, expected):
    assert extract_numbers(text) == expected


def test_extract_numbers_lenient_keeps_components_for_fact_side():
    got = extract_numbers("1/2 فینال و 45,67", lenient=True)
    # «a/b» به‌سبک فارسی اعشار a.b است (۱/۲ = ۱٫۲)؛ در حالت lenient اجزای ۱ و ۲ هم مجازند
    assert 1.2 in got and 1.0 in got and 2.0 in got and 45.67 in got and 45.0 in got and 67.0 in got


@pytest.mark.parametrize("fabricated", ["۶٫۷", "۴/۹", "5,6", "6.7"])
def test_fabricated_decimal_cannot_slip_through_as_two_known_integers(fabricated):
    # 4،5،6،7،9 همگی در مجموعهٔ اعداد مجازِ فکت‌های نمونه هستند؛ ولی «6.7» و «4.9» و «5.6» نیستند.
    d = _draft(caption=f"میانگین کرنر آرسنال {fabricated} بود")
    assert not validate(d, _match(), set()).passed


def test_legit_persian_decimal_of_known_value_passes_numeric_gate():
    d = _draft(bullets=["آرسنال ۱۰ امتیاز از ۵ بازی اخیر", "میانگین xG: ۱٫۸۲ در ۵ بازی"])
    rep = validate(d, _match(), set())
    assert not [f for f in rep.failures if "عدد" in f], rep.failures


def test_percentage_with_persian_decimal_is_range_checked():
    d = _draft(caption="مالکیت توپ ۱۰۵٫۲٪ بود")
    assert not validate(d, _match(), set()).passed


# ───────────────────────── زیرساخت DB/انتشار ─────────────────────────
@pytest.fixture()
def pub_db(tmp_path, monkeypatch):
    conn = sqlite3.connect(tmp_path / "pub.sqlite")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    draft = {"status": "ok", "title": "نبرد صدرنشینان", "bullets": ["الف", "ب"], "caption": "پیش‌بازی",
             "source_note": "football-data-co-uk · 2026-11-15", "uncertainties": []}
    conn.execute(
        "INSERT INTO posts (fixture_id, post_type, target_platform, content_version, status,"
        " title, caption, draft_json, fact_json, created_at)"
        " VALUES ('fdcouk:x:Arsenal:Liverpool','quote','telegram',1,'awaiting_approval',"
        " 'نبرد صدرنشینان', 'پیش‌بازی', ?, '{}', '2026-11-15T00:00:00Z')",
        (json.dumps(draft, ensure_ascii=False),),
    )
    conn.commit()

    @contextlib.contextmanager
    def fake_db():
        yield conn

    monkeypatch.setattr(tp, "db", fake_db)
    monkeypatch.setattr(sched, "db", fake_db)
    monkeypatch.setattr(sched, "init_db", lambda: None)
    monkeypatch.setattr(tp, "ADMIN_TELEGRAM_IDS", frozenset({ADMIN}))
    out = tmp_path / "output"
    out.mkdir()
    (out / "post_1_v1_quote_1080x1350.png").write_bytes(b"png")
    monkeypatch.setattr(tp, "ROOT", tmp_path)
    yield conn
    conn.close()


class Transport:
    def __init__(self, delay: float = 0.0, fail_first: bool = False) -> None:
        self.sent: list[dict] = []
        self.delay = delay
        self.fail_first = fail_first
        self._calls = 0

    async def send_photo(self, chat_id, photo, caption, reply_markup=None):
        self._calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.fail_first and self._calls == 1:
            raise RuntimeError("telegram down")
        self.sent.append({"chat_id": chat_id, "caption": caption})
        return tp.SentMessage(chat_id, 1000 + len(self.sent))

    async def edit_text(self, chat_id, message_id, text):
        pass


def _publish(t: Transport):
    return tp.approve_and_publish(1, ADMIN, t, channel_id="@ch", send_poll=False, cross_post=False)


# ───────────────────────── ۲) انتشار هم‌زمان ─────────────────────────
def test_concurrent_double_approve_publishes_exactly_once(pub_db):
    t = Transport(delay=0.05)

    async def go():
        return await asyncio.gather(_publish(t), _publish(t), return_exceptions=True)

    res = asyncio.run(go())
    ok = [r for r in res if isinstance(r, dict)]
    errs = [r for r in res if isinstance(r, Exception)]
    assert len(ok) == 1 and len(errs) == 1 and isinstance(errs[0], ValueError)
    assert len(t.sent) == 1
    n_ok = pub_db.execute("SELECT COUNT(*) FROM publishing_logs WHERE post_id=1 AND result='ok'").fetchone()[0]
    assert n_ok == 1
    assert pub_db.execute("SELECT COUNT(*) FROM publish_claims").fetchone()[0] == 0  # claim پس از موفقیت آزاد شد


def test_failed_send_releases_claim_and_allows_retry(pub_db):
    t = Transport(fail_first=True)
    with pytest.raises(RuntimeError):
        asyncio.run(_publish(t))
    assert pub_db.execute("SELECT COUNT(*) FROM publish_claims").fetchone()[0] == 0
    res = asyncio.run(_publish(t))
    assert res["message_id"] and len(t.sent) == 1


def test_claim_ttl_expiry_unblocks_a_crashed_publish(pub_db):
    assert tp.claim_for_publish(1, ADMIN, now=1000.0) is True
    assert tp.claim_for_publish(1, ADMIN, now=1001.0) is False
    assert tp.claim_for_publish(1, ADMIN, now=1000.0 + tp.PUBLISH_CLAIM_TTL_SEC + 1) is True


def test_manual_publish_cancels_pending_schedule(pub_db):
    pub_db.execute(
        "INSERT INTO scheduled_publishes (post_id, scheduled_at_utc, scheduled_time_tehran, scheduled_by_admin,"
        " status, created_at) VALUES (1,'2099-01-01T10:00:00Z','10:00',?, 'pending','2026-11-21T00:00:00Z')", (ADMIN,))
    asyncio.run(_publish(Transport()))
    st = pub_db.execute("SELECT status FROM scheduled_publishes WHERE post_id=1").fetchone()[0]
    assert st == "cancelled"


def test_crosspost_failure_is_reported_not_swallowed(pub_db, monkeypatch):
    from src.xgpedia.publishers import omnichannel

    async def boom(*a, **k):
        raise RuntimeError("ig token expired")

    monkeypatch.setattr(omnichannel, "broadcast_photo", boom)
    res = asyncio.run(tp.approve_and_publish(1, ADMIN, Transport(), channel_id="@ch", send_poll=False, cross_post=True))
    assert res["omnichannel"] and res["omnichannel"][0]["ok"] is False
    assert "ig token expired" in res["omnichannel"][0]["error"]


# ───────────────────────── ۳) زمان‌بند ─────────────────────────
def _schedule_row(conn, scheduled_at: str, status: str = "pending", executed_at: str | None = None) -> None:
    conn.execute("UPDATE posts SET status='scheduled' WHERE post_id=1")
    conn.execute(
        "INSERT INTO scheduled_publishes (post_id, scheduled_at_utc, scheduled_time_tehran, scheduled_by_admin,"
        " status, created_at, executed_at) VALUES (1, ?, '09:35', ?, ?, '2026-11-21T05:00:00Z', ?)",
        (scheduled_at, ADMIN, status, executed_at),
    )


def _row(conn):
    return conn.execute("SELECT status, error_detail FROM scheduled_publishes WHERE post_id=1").fetchone()


def test_scheduler_skips_stale_schedule_after_long_downtime(pub_db):
    _schedule_row(pub_db, "2026-11-21T06:05:00Z")
    t = Transport()
    notes: list[tuple[int, str]] = []

    async def notify(uid, text):
        notes.append((uid, text))

    now = datetime(2026, 11, 21, 9, 30, tzinfo=timezone.utc)  # ۳ ساعت و ۲۵ دقیقه دیرتر
    out = asyncio.run(sched.run_due_scheduled_publishes(t, channel_id="@ch", now_utc=now, notify_fn=notify))
    assert len(out) == 1 and out[0]["ok"] is False and out[0].get("expired") is True
    assert t.sent == []
    assert _row(pub_db)["status"] == "expired"
    assert pub_db.execute("SELECT status FROM posts WHERE post_id=1").fetchone()[0] == "awaiting_approval"
    assert notes and "منقضی" in notes[0][1]


def test_scheduler_publishes_when_slightly_late(pub_db):
    _schedule_row(pub_db, "2026-11-21T06:05:00Z")
    t = Transport()
    now = datetime(2026, 11, 21, 6, 10, tzinfo=timezone.utc)  # ۵ دقیقه دیر — مجاز
    out = asyncio.run(sched.run_due_scheduled_publishes(t, channel_id="@ch", now_utc=now))
    assert len(out) == 1 and out[0]["ok"] is True and len(t.sent) == 1
    assert _row(pub_db)["status"] == "published"


def test_two_overlapping_scheduler_ticks_publish_once(pub_db):
    _schedule_row(pub_db, "2026-11-21T06:05:00Z")
    t = Transport(delay=0.05)
    now = datetime(2026, 11, 21, 6, 6, tzinfo=timezone.utc)

    async def go():
        return await asyncio.gather(
            sched.run_due_scheduled_publishes(t, channel_id="@ch", now_utc=now),
            sched.run_due_scheduled_publishes(t, channel_id="@ch", now_utc=now),
        )

    asyncio.run(go())
    assert len(t.sent) == 1


def test_notify_failure_does_not_flip_published_schedule_to_failed(pub_db):
    _schedule_row(pub_db, "2026-11-21T06:05:00Z")
    now = datetime(2026, 11, 21, 6, 6, tzinfo=timezone.utc)

    async def bad_notify(uid, text):
        raise RuntimeError("admin chat blocked the bot")

    out = asyncio.run(sched.run_due_scheduled_publishes(Transport(), channel_id="@ch", now_utc=now, notify_fn=bad_notify))
    assert out[0]["ok"] is True
    assert _row(pub_db)["status"] == "published"


def test_publish_failure_returns_post_to_approval_queue(pub_db):
    _schedule_row(pub_db, "2026-11-21T06:05:00Z")
    now = datetime(2026, 11, 21, 6, 6, tzinfo=timezone.utc)
    out = asyncio.run(sched.run_due_scheduled_publishes(Transport(fail_first=True), channel_id="@ch", now_utc=now))
    assert out[0]["ok"] is False
    assert _row(pub_db)["status"] == "failed"
    assert pub_db.execute("SELECT status FROM posts WHERE post_id=1").fetchone()[0] == "awaiting_approval"


def test_stale_running_row_is_failed_never_republished(pub_db):
    _schedule_row(pub_db, "2026-11-21T06:05:00Z", status="running", executed_at="2026-11-21T06:05:30Z")
    t = Transport()
    now = datetime(2026, 11, 21, 7, 0, tzinfo=timezone.utc)
    out = asyncio.run(sched.run_due_scheduled_publishes(t, channel_id="@ch", now_utc=now))
    assert t.sent == []
    assert out and out[0]["ok"] is False
    assert _row(pub_db)["status"] == "failed"


def test_lateness_limit_can_be_disabled_by_env(pub_db, monkeypatch):
    monkeypatch.setenv("XGPEDIA_MAX_SCHEDULE_LATENESS_MIN", "0")
    _schedule_row(pub_db, "2026-11-21T06:05:00Z")
    t = Transport()
    now = datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc)
    out = asyncio.run(sched.run_due_scheduled_publishes(t, channel_id="@ch", now_utc=now))
    assert out[0]["ok"] is True and len(t.sent) == 1


# ───────────────────────── ۴) متریک تصمیم ادمین ─────────────────────────
def _fake_cb(data: str):
    answers: list[str] = []

    async def answer(*a, **k):
        answers.append(str(a))

    msg = SimpleNamespace(chat=SimpleNamespace(id=5), message_id=7, answer=answer)
    return SimpleNamespace(data=data, from_user=SimpleNamespace(id=ADMIN), message=msg), answers


@pytest.fixture()
def bot_mod(monkeypatch):
    pytest.importorskip("aiogram")
    from src.xgpedia.publishers import telegram_bot as tb

    class T:
        async def edit_text(self, *a, **k):
            pass

    async def noop(*a, **k):
        pass

    monkeypatch.setattr(tb, "make_transport", lambda bot: T())
    monkeypatch.setattr(tb, "_safe_cb_answer", noop)
    return tb


def test_failed_approval_is_not_recorded_as_approved(bot_mod, monkeypatch):
    calls: list[tuple] = []
    monkeypatch.setattr(db_mod, "record_post_metric", lambda *a, **k: calls.append((a, k)))

    async def fail(*a, **k):
        raise ValueError("post 1 already published (idempotency)")

    monkeypatch.setattr(tp, "approve_and_publish", fail)
    cb, _ = _fake_cb("approve:1:1")
    asyncio.run(bot_mod.on_decision(cb, bot=None))
    assert calls == []


def test_successful_approval_is_recorded_with_real_post_type(bot_mod, monkeypatch):
    calls: list[tuple] = []
    monkeypatch.setattr(db_mod, "record_post_metric", lambda *a, **k: calls.append((a, k)))

    async def ok(*a, **k):
        return {"message_id": 9}

    monkeypatch.setattr(tp, "approve_and_publish", ok)
    monkeypatch.setattr(tp, "load_post", lambda pid: {"post_type": "quote"})
    cb, _ = _fake_cb("approve:1:1")
    asyncio.run(bot_mod.on_decision(cb, bot=None))
    assert len(calls) == 1 and calls[0][0] == ("quote", "approved") and calls[0][1]["post_id"] == 1


def test_edit_decision_counts_one_edit(bot_mod, monkeypatch):
    calls: list[tuple] = []
    monkeypatch.setattr(db_mod, "record_post_metric", lambda *a, **k: calls.append((a, k)))

    async def ok(*a, **k):
        return None

    monkeypatch.setattr(tp, "back_to_draft", ok)
    monkeypatch.setattr(tp, "load_post", lambda pid: {"post_type": "preview"})
    cb, _ = _fake_cb("edit:1")
    asyncio.run(bot_mod.on_decision(cb, bot=None))
    assert calls[0][0] == ("preview", "edited") and calls[0][1]["edit_count"] == 1


def test_modular_router_gets_the_admin_guard(bot_mod):
    from src.xgpedia.publishers.modular_cards_bot import modular_router
    bot_mod._ensure_admin_guard(modular_router)
    mws = [getattr(m, "__self__", m) for m in modular_router.message.outer_middleware]
    inner = [getattr(m, "__self__", m) for m in modular_router.message.middleware]
    assert bot_mod._ADMIN_GUARD_MW in (mws + inner) or id(modular_router) in bot_mod._GUARDED_ROUTERS


# ───────────────────────── ۵) ریلز: دابل‌تپ ─────────────────────────
def test_reel_double_tap_publishes_once_and_failure_keeps_buttons(tmp_path, monkeypatch):
    pytest.importorskip("aiogram")
    from src.xgpedia import config as cfg
    from src.xgpedia.publishers import modular_cards_bot as mcb
    from src.xgpedia.publishers import omnichannel

    video = tmp_path / "reel.mp4"
    video.write_bytes(b"x" * 10)
    from src.xgpedia import db as db_mod

    monkeypatch.setattr(db_mod, "DATABASE_PATH", tmp_path / "reel_test.sqlite")
    db_mod.init_db()
    monkeypatch.setattr(tp, "ADMIN_TELEGRAM_IDS", frozenset({ADMIN}))
    monkeypatch.setattr(cfg, "TELEGRAM_CHANNEL_ID", "@ch")

    async def no_omni(*a, **k):
        return []

    async def noop(*a, **k):
        pass

    monkeypatch.setattr(omnichannel, "broadcast_video", no_omni)
    monkeypatch.setattr(mcb, "_safe_answer", noop)

    class Bot:
        def __init__(self, fail: bool = False) -> None:
            self.calls = 0
            self.fail = fail

        async def send_video(self, ch, video=None, caption=None):
            self.calls += 1
            await asyncio.sleep(0.05)
            if self.fail:
                raise RuntimeError("flood control")
            return SimpleNamespace(message_id=1)

    def cb():
        msg = SimpleNamespace(edit_reply_markup=noop, answer=noop)
        return SimpleNamespace(data="reel:pub:r1", from_user=SimpleNamespace(id=ADMIN), message=msg)

    # دابل‌تپ → فقط یک ارسال
    mcb.REEL_PREVIEW_CACHE["r1"] = {"video_path": str(video), "caption": "c", "title": "t"}
    bot = Bot()

    async def go():
        await asyncio.gather(mcb._on_reel_publish_action(cb(), bot), mcb._on_reel_publish_action(cb(), bot))

    asyncio.run(go())
    assert bot.calls == 1
    assert "r1" not in mcb.REEL_PREVIEW_CACHE

    # شکست کامل روی ریلز جدید → ورودی کش برای تلاش مجدد برمی‌گردد (ریلز r1 پیش‌تر در reel_outbox منتشر شده است)
    def cb2():
        msg = SimpleNamespace(edit_reply_markup=noop, answer=noop)
        return SimpleNamespace(data="reel:pub:r2", from_user=SimpleNamespace(id=ADMIN), message=msg)

    mcb.REEL_PREVIEW_CACHE["r2"] = {"video_path": str(video), "caption": "c", "title": "t"}
    asyncio.run(mcb._on_reel_publish_action(cb2(), Bot(fail=True)))
    assert "r2" in mcb.REEL_PREVIEW_CACHE
    mcb.REEL_PREVIEW_CACHE.pop("r1", None)


# ───────────────────────── ۶) دادهٔ پیکربندی / امنیت / تنظیمات ─────────────────────────
def test_fdo_ids_are_unique_across_clubs():
    teams = json.loads((ROOT / "config" / "team_mapping.json").read_text(encoding="utf-8"))["teams"]
    seen: dict[int, str] = {}
    for name, v in teams.items():
        fid = v.get("fdo_id")
        if fid is None:
            continue
        assert fid not in seen, f"fdo_id {fid} shared by {seen[fid]!r} and {name!r}"
        seen[fid] = name


def test_pollinations_key_is_not_placed_in_url_and_errors_are_redacted():
    from src.xgpedia.media import free_media
    src = Path(free_media.__file__).read_text(encoding="utf-8")
    assert "&key=" not in src and "?key=" not in src
    red = free_media._redact_secrets
    assert "sk_live_abc" not in red("Client error for url 'https://x/y?model=flux&key=sk_live_abc&z=1'")
    assert "sk_live_abc" not in red("Authorization: Bearer sk_live_abc")
    assert red("no secret here") == "no secret here"


def test_invalid_season_override_does_not_crash_import():
    code = (
        "import os; os.environ['XGPEDIA_SEASON_START']='2026/27';"
        "import src.xgpedia.config as c; print(c.CURRENT_SEASON_START)"
    )
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    assert 2000 <= int(p.stdout.strip().splitlines()[-1]) <= 2100


def test_migrate_adds_claim_table_to_an_older_database(tmp_path, monkeypatch):
    monkeypatch.setattr(db_mod, "DATABASE_PATH", tmp_path / "old.sqlite")  # مسیر ناموجود → بکاپ واقعی ساخته نمی‌شود
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("DROP TABLE publish_claims")
    conn.execute("PRAGMA user_version = 5")
    db_mod._migrate(conn)
    assert conn.execute("SELECT name FROM sqlite_master WHERE name='publish_claims'").fetchone()
    assert db_mod.get_schema_version(conn) == db_mod.SCHEMA_VERSION


def test_pytest_never_uses_the_projects_real_dev_database():
    """قبلاً ۱۲ تست در data/dev.sqlite واقعی می‌نوشتند (کلید واقعی کش با داده‌ی ساختگی، TTL شش‌ساعته)."""
    import os
    if os.environ.get("XGPEDIA_TEST_KEEP_DB"):
        pytest.skip("XGPEDIA_TEST_KEEP_DB=1")
    assert (ROOT / "data").resolve() not in db_mod.DATABASE_PATH.resolve().parents
