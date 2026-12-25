"""DATA-03 — رجیستری ناخوانای عکس‌ها هرگز با لیست خالی بازنویسی نمی‌شود."""
import pytest

import tools.fetch_player_photos as fpp


@pytest.fixture
def registry(tmp_path, monkeypatch):
    path = tmp_path / "player_photos.json"
    monkeypatch.setattr(fpp, "REGISTRY_PATH", path)
    monkeypatch.setattr(fpp, "load_stage1_key_players", lambda: [])
    monkeypatch.setattr(fpp, "_build_fpl_photo_index", lambda: {})  # بدون شبکه
    return path


@pytest.mark.parametrize(
    "content",
    [b'{"players": [{"id": "saka-ars"', b"\xff\xfe\x00garbage", b"[]", b'{"players": null}', b"{}"],
    ids=["truncated", "not-utf8", "not-object", "players-null", "players-missing"],
)
def test_unreadable_registry_aborts_and_stays_identical(registry, content, capsys):
    registry.write_bytes(content)
    assert fpp.main([]) == 1
    assert registry.read_bytes() == content
    assert "player_photos.json" in capsys.readouterr().err


def test_read_error_aborts(registry, capsys):
    registry.mkdir()  # خواندن آن OSError می‌دهد
    assert fpp.main([]) == 1
    assert registry.is_dir()


@pytest.mark.parametrize("content", [None, b"", b"  \n"], ids=["absent", "empty", "blank"])
def test_absent_or_blank_registry_is_a_fresh_start(registry, content):
    if content is not None:
        registry.write_bytes(content)
    assert fpp.main([]) == 0
    assert registry.read_text(encoding="utf-8").lstrip().startswith("{")
