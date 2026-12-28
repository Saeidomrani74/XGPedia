"""DATA-05B / U6 — قرنطینه و رسید انتشار تلگرام (پست و ریلز)، پشت XGPEDIA_PUBLISH_QUARANTINE."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from src.xgpedia import db as db_mod
from src.xgpedia.publishers import receipts
from src.xgpedia.publishers import telegram_publish as tp


class TelegramBadRequest(Exception):
    """هم‌نام استثنای رد صریح aiogram."""


class Transport:
    def __init__(self, *errors):
        self.errors = list(errors)
        self.calls = 0

    async def send_photo(self, chat_id, photo, caption="", **kw):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return SimpleNamespace(chat_id=chat_id, message_id=10 + self.calls)


@pytest.fixture
def post(tmp_path, monkeypatch):
    monkeypatch.setattr(db_mod, "DATABASE_PATH", tmp_path / "q.sqlite")
    monkeypatch.setenv("XGPEDIA_PUBLISH_QUARANTINE", "1")
    monkeypatch.setattr(tp, "TELEGRAM_CHANNEL_ID", "@test")
    monkeypatch.setattr(tp, "find_card_image", lambda *a: "card.png")
    monkeypatch.setattr(tp, "fit_caption", lambda *a: "caption")
    monkeypatch.setattr(tp, "load_post", lambda pid: {"post_id": pid, "status": "awaiting_approval",
                                                      "content_version": "v1", "title": "t", "post_type": "x"})
    monkeypatch.setattr(tp, "_set_status", lambda *a: None)
    monkeypatch.setattr(tp, "_log_moderation", lambda *a: None)
    db_mod.init_db()
    with db_mod.db() as conn:
        conn.execute("PRAGMA foreign_keys=OFF")
    real_db = db_mod.db

    from contextlib import contextmanager

    @contextmanager
    def no_fk(**kw):
        with real_db(**kw) as conn:
            conn.commit()
            conn.execute("PRAGMA foreign_keys=OFF")
            yield conn

    monkeypatch.setattr(tp, "db", no_fk)
    return 4242


def _publish(pid, transport):
    admin = next(iter(tp.ADMIN_TELEGRAM_IDS), 1)
    return asyncio.run(tp.approve_and_publish(pid, admin, transport, send_poll=False, cross_post=False))


@pytest.fixture(autouse=True)
def _admin(monkeypatch):
    monkeypatch.setattr(tp, "ADMIN_TELEGRAM_IDS", frozenset({1}))


@pytest.mark.parametrize("error", [TimeoutError("read timed out"), RuntimeError("?"), asyncio.CancelledError()])
def test_ambiguous_send_is_quarantined_not_repeated(post, error):
    transport = Transport(error)
    with pytest.raises(type(error)):
        _publish(post, transport)
    with pytest.raises(receipts.QuarantinedPublish):
        _publish(post, transport)
    assert transport.calls == 1
    assert [(r["channel"], r["item_id"]) for r in receipts.list_quarantined()] == [("telegram", "4242")]


def test_definite_rejection_may_be_retried(post):
    transport = Transport(TelegramBadRequest("chat not found"))
    with pytest.raises(TelegramBadRequest):
        _publish(post, transport)
    _publish(post, transport)
    assert transport.calls == 2 and receipts.list_quarantined() == []


def test_flag_off_keeps_today_behaviour(post, monkeypatch):
    monkeypatch.delenv("XGPEDIA_PUBLISH_QUARANTINE")
    transport = Transport(TimeoutError())
    with pytest.raises(TimeoutError):
        _publish(post, transport)
    _publish(post, transport)
    assert transport.calls == 2


def test_operator_release_allows_one_retry(post):
    transport = Transport(TimeoutError())
    with pytest.raises(TimeoutError):
        _publish(post, transport)
    tp.reconcile_post_publish(post, action="release_retry")
    _publish(post, transport)
    assert transport.calls == 2 and receipts.list_quarantined() == []


def test_operator_confirm_sent_closes_the_item(post):
    transport = Transport(TimeoutError())
    with pytest.raises(TimeoutError):
        _publish(post, transport)
    tp.reconcile_post_publish(post, action="confirm_sent", telegram_message_id="@test:9")
    assert receipts.list_quarantined() == []
    with pytest.raises(ValueError):
        _publish(post, transport)
    assert transport.calls == 1


def test_reel_timeout_is_not_sent_again(post, monkeypatch, tmp_path):
    from src.xgpedia.publishers import modular_cards_bot as mcb
    from src.xgpedia.publishers import omnichannel

    async def none(*a, **k):
        return []

    async def noop(*a, **k):
        return None

    monkeypatch.setattr(omnichannel, "broadcast_video", none)
    monkeypatch.setattr(mcb, "broadcast_video", none, raising=False)
    monkeypatch.setattr(mcb, "TELEGRAM_CHANNEL_ID", "@test", raising=False)
    monkeypatch.setattr("src.xgpedia.config.TELEGRAM_CHANNEL_ID", "@test")
    monkeypatch.setattr(mcb, "_safe_answer", noop)
    video = tmp_path / "r.mp4"
    video.write_bytes(b"x")

    class Bot:
        calls = 0

        async def send_video(self, *a, **k):
            Bot.calls += 1
            raise TimeoutError

    admin = next(iter(mcb.ADMIN_TELEGRAM_IDS), 1) if hasattr(mcb, "ADMIN_TELEGRAM_IDS") else 1
    cb = SimpleNamespace(data="reel:pub:q1", from_user=SimpleNamespace(id=admin),
                         message=SimpleNamespace(edit_reply_markup=noop, answer=noop))
    mcb.REEL_PREVIEW_CACHE["q1"] = {"video_path": str(video), "caption": "c", "title": "t"}
    try:
        asyncio.run(mcb._on_reel_publish_action(cb, Bot()))
        asyncio.run(mcb._on_reel_publish_action(cb, Bot()))
    finally:
        mcb.REEL_PREVIEW_CACHE.pop("q1", None)
    assert Bot.calls == 1
    assert [r["channel"] for r in receipts.list_quarantined()] == ["telegram_reel"]


def test_cli_lists_and_resolves(post, capsys):
    import run

    receipts.begin("telegram_reel", "abc")
    assert run.main(["publish-quarantine"]) == 0
    assert "telegram_reel" in capsys.readouterr().out
    assert run.main(["publish-quarantine", "--resolve", "retry", "--channel", "telegram_reel", "--id", "abc"]) == 0
    assert receipts.list_quarantined() == []
