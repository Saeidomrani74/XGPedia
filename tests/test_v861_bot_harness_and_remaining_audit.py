"""تست‌های نسخهٔ v0.86.1: موارد باقیماندهٔ ممیزی (R32، R34، R36، R40، R41 و هارنس ربات D-02)."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.core.bounded_cache import BoundedTTLCache, short_callback_id
from src.xgpedia.core.redact import redact_secrets, safe_error_text
from src.xgpedia.media import audio_synth
from src.xgpedia.providers.league_live_registry import (
    get_league_live_module,
    list_registered_live_leagues,
)


def test_r32_league_live_registry_connects_all_5_modules():
    leagues = list_registered_live_leagues()
    assert leagues == ["CL", "PD", "SA", "BL1", "FL1"]
    for code in leagues:
        mod = get_league_live_module(code)
        assert mod is not None
    assert get_league_live_module("UNKNOWN") is None


def test_r36_audio_synth_wav_pcm_cache_reuses_buffer(tmp_path: Path):
    audio_synth._WAV_PCM_CACHE.clear()
    w1 = audio_synth.synthesize_sports_beat_wav(tmp_path / "r1.wav", duration_sec=0.4, sample_rate=8000)
    assert w1.exists() and w1.stat().st_size > 100
    assert len(audio_synth._WAV_PCM_CACHE) == 1

    # Second call with identical params hits cache directly and produces identical WAV bytes
    w2 = audio_synth.synthesize_sports_beat_wav(tmp_path / "r2.wav", duration_sec=0.4, sample_rate=8000)
    assert w2.read_bytes() == w1.read_bytes()
    assert len(audio_synth._WAV_PCM_CACHE) == 1


def test_r34_r40_r41_error_metrics_capability_matrix_and_ci_hardening():
    vp_src = Path("src/xgpedia/media/video_pipeline.py").read_text(encoding="utf-8")
    assert "record_error" in vp_src

    cap_doc = Path("docs/CAPABILITY_MATRIX_FA.md").read_text(encoding="utf-8")
    assert "۲۵ خانوادهٔ کارت" in cap_doc
    assert "reel_outbox" in cap_doc

    ci_src = Path(".github/workflows/pr_ci.yml").read_text(encoding="utf-8")
    jobs_src = Path(".github/workflows/jobs.yml").read_text(encoding="utf-8")
    assert "pip-audit" in ci_src
    assert "actions/checkout@v4.2.2" in ci_src and "actions/checkout@v4.2.2" in jobs_src
    assert "actions/setup-python@v5.3.0" in ci_src and "actions/setup-python@v5.3.0" in jobs_src


def test_d02_offline_bot_router_primitives_harness():
    # Verify core bot callback ID shortening, bounded preview cache, and secret redaction contract
    cache = BoundedTTLCache(max_items=3, ttl_sec=60.0)
    for i in range(5):
        cid = short_callback_id(f"live_match_preview_callback_identifier_{i:04d}_extra_long")
        assert len(cid) <= 36
        cache[cid] = {"idx": i}
    assert len(cache) == 3

    err = safe_error_text(RuntimeError("POST https://api.telegram.org/bot123456:ABCDEF12345/sendPhoto failed"))
    assert "ABCDEF12345" not in err
    assert "***" in redact_secrets("Bearer my_secret_token_99")
