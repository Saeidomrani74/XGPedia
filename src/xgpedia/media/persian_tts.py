"""ماژول نریشن فارسی اختیاری (`edge-tts` رایگان) و میکس خودکار با داکینگ (Auto-Ducking) روی موزیک طبل.

اگر `edge-tts` روی سیستم نصب نباشد (`pip install edge-tts`)، برنامه بدون خطا به مسیر موزیک خالص ادامه می‌دهد.
"""
from __future__ import annotations

import asyncio
import importlib.util
import subprocess
from dataclasses import dataclass
from pathlib import Path

from src.xgpedia.media.video_pipeline import find_ffmpeg


PERSIAN_VOICES: dict[str, str] = {
    "farid": "fa-IR-FaridNeural",    # صدای مرد پرانرژی ورزشی (پیشنهادی برای ریلز)
    "dilara": "fa-IR-DilaraNeural",  # صدای زن واضح خبری/تحلیلی
}


@dataclass
class NarrationResult:
    ok: bool
    audio_path: Path | None = None
    voice: str = ""
    error: str = ""


def is_edge_tts_available() -> bool:
    return importlib.util.find_spec("edge_tts") is not None


async def synthesize_persian_narration_async(
    text: str,
    output_mp3: Path | str,
    *,
    voice_key: str = "farid",
    rate: str = "+6%",
) -> NarrationResult:
    """تولید نریشن فارسی با `edge-tts` (رایگان و بدون API Key)."""
    clean_text = " ".join(str(text or "").split()).strip()
    if not clean_text:
        return NarrationResult(ok=False, error="متن نریشن خالی است.")
    if not is_edge_tts_available():
        return NarrationResult(
            ok=False,
            error="کتابخانهٔ اختیاری edge-tts نصب نیست (نصب رایگان: pip install edge-tts).",
        )
    voice = PERSIAN_VOICES.get(voice_key, PERSIAN_VOICES["farid"])
    out = Path(output_mp3)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        import edge_tts  # type: ignore[import-not-found]

        comm = edge_tts.Communicate(clean_text, voice=voice, rate=rate)
        await comm.save(str(out))
        if not out.exists() or out.stat().st_size < 512:
            return NarrationResult(ok=False, voice=voice, error="فایل خروجی edge-tts خالی بود.")
        return NarrationResult(ok=True, audio_path=out, voice=voice)
    except Exception as exc:
        return NarrationResult(ok=False, voice=voice, error=f"{type(exc).__name__}: {exc}")


def synthesize_persian_narration(
    text: str,
    output_mp3: Path | str,
    *,
    voice_key: str = "farid",
    rate: str = "+6%",
) -> NarrationResult:
    """نسخهٔ همگام برای استفاده در CLI و پایپ‌لاین‌های غیر-async."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None:
        return NarrationResult(ok=False, error="از نسخهٔ async در حلقهٔ رویداد فعال استفاده کنید.")
    return asyncio.run(synthesize_persian_narration_async(text, output_mp3, voice_key=voice_key, rate=rate))


def build_ducked_mix_ffmpeg_cmd(
    music_wav: Path,
    voice_audio: Path,
    output_wav: Path,
    *,
    ffmpeg_bin: str = "ffmpeg",
    music_gain: float = 0.85,
    voice_gain: float = 1.25,
    voice_delay_ms: int = 350,
) -> list[str]:
    """ساخت دستور FFmpeg برای داکینگ خودکار موزیک زیر صدای گوینده (`sidechaincompress`)."""
    filt = (
        f"[1:a]adelay={int(voice_delay_ms)}|{int(voice_delay_ms)},volume={voice_gain:.2f},asplit=2[v_sc_raw][v_mix];"
        f"[v_sc_raw]apad[v_sc];"
        f"[0:a]volume={music_gain:.2f}[m_in];"
        f"[m_in][v_sc]sidechaincompress=threshold=0.03:ratio=5:attack=25:release=280[m_duck];"
        f"[m_duck][v_mix]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[aout]"
    )
    return [
        ffmpeg_bin,
        "-y",
        "-i",
        str(music_wav),
        "-i",
        str(voice_audio),
        "-filter_complex",
        filt,
        "-map",
        "[aout]",
        "-ar",
        "44100",
        "-ac",
        "2",
        str(output_wav),
    ]


def mix_music_with_narration(
    music_wav: Path | str,
    voice_audio: Path | str,
    output_wav: Path | str,
    *,
    voice_delay_ms: int = 350,
    timeout_sec: float = 45.0,
) -> Path | None:
    """میکس واقعی موزیک طبل با نریشن فارسی و کاهش هوشمند صدای موزیک هنگام صحبت."""
    ffmpeg = find_ffmpeg()
    m_p, v_p, out_p = Path(music_wav), Path(voice_audio), Path(output_wav)
    if not ffmpeg or not m_p.exists() or not v_p.exists():
        return None
    out_p.parent.mkdir(parents=True, exist_ok=True)
    cmd = build_ducked_mix_ffmpeg_cmd(m_p, v_p, out_p, ffmpeg_bin=ffmpeg, voice_delay_ms=voice_delay_ms)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec)
        if proc.returncode == 0 and out_p.exists() and out_p.stat().st_size > 1024:
            return out_p
    except Exception:
        pass
    return None
