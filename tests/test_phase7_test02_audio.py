"""فاز ۷ / TEST-02 — خروجی صوتی سنتزکننده نمونه‌به‌نمونه قفل است (جایگزین تست ضعیف Review 4).

رواداری ۲ واحد از ۳۰٬۰۰۰ برای تفاوت ulp توابع math بین سیستم‌عامل‌هاست، نه تغییر صدا.
بازسازی مرجع (فقط با تغییر عمدی صدا): XGP_WRITE_PHASE7=1
"""
from __future__ import annotations

import array
import gzip
import os
import sys
import wave
from pathlib import Path

import pytest

from src.xgpedia.media import audio_synth

REFERENCE = Path(__file__).parent / "fixtures" / "phase7" / "beat_4k.pcm.gz"
TOLERANCE = 2


@pytest.fixture(autouse=True)
def _fresh_cache(monkeypatch):
    monkeypatch.setattr(audio_synth, "_WAV_PCM_CACHE", {})


def _pcm(path: Path, **kwargs) -> bytes:
    params = {"duration_sec": 2.0, "sample_rate": 4000, "impact_times": (0.8,), **kwargs}
    with wave.open(str(audio_synth.synthesize_sports_beat_wav(path, **params)), "rb") as wf:
        assert (wf.getnchannels(), wf.getsampwidth(), wf.getframerate()) == (2, 2, params["sample_rate"])
        return wf.readframes(wf.getnframes())


def _samples(pcm: bytes) -> array.array:
    values = array.array("h", pcm)
    if sys.byteorder == "big":
        values.byteswap()
    return values


def test_waveform_matches_reference(tmp_path: Path) -> None:
    pcm = _pcm(tmp_path / "beat.wav")
    if os.environ.get("XGP_WRITE_PHASE7"):
        REFERENCE.parent.mkdir(parents=True, exist_ok=True)
        REFERENCE.write_bytes(gzip.compress(pcm, mtime=0))
    expected = _samples(gzip.decompress(REFERENCE.read_bytes()))
    actual = _samples(pcm)

    assert len(actual) == len(expected) == 2 * 8000
    assert max(abs(a - b) for a, b in zip(actual, expected)) <= TOLERANCE


def test_cache_distinguishes_impact_times(tmp_path: Path) -> None:
    first = _pcm(tmp_path / "a.wav")
    moved = _pcm(tmp_path / "b.wav", impact_times=(1.4,))

    assert first != moved
    assert _pcm(tmp_path / "c.wav") == first
