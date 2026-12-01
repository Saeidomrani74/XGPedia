"""سنتزکنندهٔ ۴ سبک کاملاً متمایز موزیک طبل حماسی فوتبالی (`epic_drums_synth.py` — v0.99.3).

هر ۴ سبک از نظر ریتم، تمپو، سازبندی، فضای صوتی و ضرب آخر (Drop) کاملاً با یکدیگر متفاوت‌اند:
  1. `epic_taiko` (116 BPM) — طبل‌های جنگی تایکو، ضربهٔ چوب هیوشیگی، رول سریع طبل و بوق حماسی در ضرب آخر
  2. `stadium_war_drums` (104 BPM) — کوبش استادیومی «بوم-بوم-کلپ!»، هیاهوی ورزشگاه، سوت داور و فریاد اوج
  3. `hype_phonk_drums` (136 BPM) — بیس ۸۰۸ کوبنده، ملودی کاوبل فونک، های‌هت تریپلت و دراپ سنگین
  4. `cinematic_climax` (92 BPM) — تیمپانی ارکسترال، برَام سینمایی (Hans Zimmer)، کشش وتری و فرود احساسی اسلوموشن
"""
from __future__ import annotations

import math
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import numpy as np  # type: ignore[import-not-found]
except Exception:  # pragma: no cover
    np = None  # type: ignore[assignment]


MUSIC_STYLES: dict[str, dict[str, Any]] = {
    "epic_taiko": {
        "name_fa": "🥁 طبل جنگی تایکو (حماسی و کوبنده)",
        "bpm": 116.0,
        "beat_interval_beats": 1.25,
        "desc_fa": "طبل‌های عمیق تایکو، ضربهٔ چوب، رول جنگی و انفجار بوق حماسی در ضرب آخر",
    },
    "stadium_war_drums": {
        "name_fa": "🏟 طبل استادیوم و سوت داور (بوم-بوم-کلپ)",
        "bpm": 104.0,
        "beat_interval_beats": 1.25,
        "desc_fa": "ریتم معروف استادیوم (Stomp-Stomp-Clap)، هیاهوی هواداران و سوت داور قبل از ضرب آخر",
    },
    "hype_phonk_drums": {
        "name_fa": "⚡ فونک و ۸۰۸ تند (دوئل و فوری)",
        "bpm": 136.0,
        "beat_interval_beats": 1.25,
        "desc_fa": "کیک ۸۰۸ سنگین، ملودی کاوبل پرانرژی، های‌هت سریع و دراپ کوبنده",
    },
    "cinematic_climax": {
        "name_fa": "🎬 سینمایی لیگ قهرمانان (ارکسترال)",
        "bpm": 92.0,
        "beat_interval_beats": 1.25,
        "desc_fa": "تیمپانی ارکسترال، برَام سینمایی سنگین، کشش وتری و اوج باشکوه اسلوموشن",
    },
}


@dataclass(frozen=True)
class BeatGrid:
    """جدول زمان‌بندی دقیق ضرب‌ها برای همگام‌سازی ۱۰۰٪ تصویر با موزیک."""

    wav_path: Path
    style: str
    bpm: float
    duration_sec: float
    beat_times: tuple[float, ...]
    drop_time: float
    outro_time: float
    sample_rate: int = 44100
    extra: dict[str, Any] = field(default_factory=dict)


def compute_beat_schedule(
    num_beat_cuts: int,
    *,
    style: str = "epic_taiko",
    bpm: float | None = None,
    intro_sec: float = 0.28,
    slowmo_duration_sec: float = 5.0,
    outro_sec: float = 1.0,
) -> tuple[list[float], float, float, float, float]:
    """محاسبهٔ زمان دقیق هر ضرب تغییر عکس (~0.55 تا 0.80 ثانیه برای دیده‌شدن واضح) + لحظهٔ ضرب آخر."""
    meta = MUSIC_STYLES.get(style) or MUSIC_STYLES["epic_taiko"]
    eff_bpm = float(bpm or meta["bpm"])
    beat_sec = 60.0 / eff_bpm
    step = max(0.54, min(0.85, beat_sec * float(meta.get("beat_interval_beats", 1.25))))

    n_cuts = max(2, int(num_beat_cuts))
    beat_times: list[float] = []
    cur = max(0.20, float(intro_sec))
    for i in range(n_cuts):
        beat_times.append(round(cur, 4))
        # دو ضرب آخر قبل از Drop کمی سریع‌تر می‌شوند تا تنش بسازند
        if n_cuts >= 5 and i >= n_cuts - 2:
            cur += step * 0.78
        else:
            cur += step

    drop_time = round(cur, 4)
    outro_time = round(drop_time + max(3.5, float(slowmo_duration_sec)), 4)
    total_duration = round(outro_time + max(0.8, float(outro_sec)), 4)
    return beat_times, drop_time, outro_time, total_duration, eff_bpm


def _synthesize_numpy(
    duration_sec: float,
    bpm: float,
    style: str,
    beat_times: list[float],
    drop_time: float,
    sample_rate: int,
) -> bytes:
    """تولید ۴ سبک موسیقی کاملاً متفاوت و متمایز با NumPy."""
    assert np is not None
    total_samples = max(sample_rate, int(math.ceil(duration_sec * sample_rate)))
    two_pi = 2.0 * math.pi
    seed_map = {"epic_taiko": 101, "stadium_war_drums": 202, "hype_phonk_drums": 303, "cinematic_climax": 404}
    rng = np.random.default_rng(seed_map.get(style, 101))

    mix_l = np.zeros(total_samples, dtype=np.float64)
    mix_r = np.zeros(total_samples, dtype=np.float64)
    beat_sec = 60.0 / bpm

    def _add(at_t: float, sig_l: Any, sig_r: Any | None = None) -> None:
        i0 = int(at_t * sample_rate)
        if i0 < 0 or i0 >= total_samples:
            return
        ln = min(len(sig_l), total_samples - i0)
        if ln <= 0:
            return
        mix_l[i0 : i0 + ln] += sig_l[:ln]
        mix_r[i0 : i0 + ln] += (sig_l[:ln] if sig_r is None else sig_r[:ln])

    def _taiko(at_t: float, amp: float = 0.95, f0: float = 54.0, decay: float = 6.5, pan: float = 0.0) -> None:
        ln = int(0.65 * sample_rate)
        dt = np.arange(ln, dtype=np.float64) / sample_rate
        pitch = f0 + (f0 * 2.8) * np.exp(-dt * 26.0)
        ph = np.cumsum(pitch) * (two_pi / sample_rate)
        body = np.sin(ph) * np.exp(-dt * decay)
        rim = np.sin(ph * 2.12) * np.exp(-dt * (decay * 2.2)) * 0.35
        crack = rng.uniform(-1.0, 1.0, ln) * np.exp(-dt * 95.0) * 0.32
        sig = (body + rim + crack) * amp
        lg = math.sqrt(0.5 * (1.0 - max(-0.85, min(0.85, pan)))) * 1.4
        rg = math.sqrt(0.5 * (1.0 + max(-0.85, min(0.85, pan)))) * 1.4
        _add(at_t, sig * lg, sig * rg)

    def _wood_clack(at_t: float, amp: float = 0.55, freq: float = 1180.0, pan: float = 0.25) -> None:
        ln = int(0.11 * sample_rate)
        dt = np.arange(ln, dtype=np.float64) / sample_rate
        sig = (np.sin(two_pi * freq * dt) + 0.55 * np.sin(two_pi * freq * 1.47 * dt)) * np.exp(-dt * 52.0) * amp
        _add(at_t, sig * (1.0 - max(0.0, pan) * 0.5), sig * (1.0 + min(0.0, pan) * 0.5))

    def _stadium_clap(at_t: float, amp: float = 0.72) -> None:
        ln = int(0.28 * sample_rate)
        dt = np.arange(ln, dtype=np.float64) / sample_rate
        # کلپ چندلایهٔ جمعیت ورزشگاه
        env = np.zeros(ln, dtype=np.float64)
        for off, w in ((0.0, 1.0), (0.011, 0.85), (0.021, 0.7), (0.035, 0.55)):
            m = dt >= off
            env[m] += w * np.exp(-(dt[m] - off) * 34.0)
        n_l = rng.uniform(-1.0, 1.0, ln) * env * amp
        n_r = rng.uniform(-1.0, 1.0, ln) * env * amp
        _add(at_t, n_l, n_r)

    def _referee_whistle(at_t: float, dur: float = 0.36, amp: float = 0.26) -> None:
        ln = int(dur * sample_rate)
        dt = np.arange(ln, dtype=np.float64) / sample_rate
        # لرزش نخود داخل سوت داور (pea trill ~28Hz)
        trill = 1.0 + 0.045 * np.sin(two_pi * 28.0 * dt)
        freq = 2850.0 * trill
        ph = np.cumsum(freq) * (two_pi / sample_rate)
        env = np.minimum(1.0, dt / 0.025) * np.minimum(1.0, np.maximum(0.0, (dur - dt) / 0.06))
        sig = (np.sin(ph) * 0.75 + np.sin(ph * 2.0) * 0.15) * env * amp
        _add(at_t, sig * 0.9, sig * 1.1)

    def _phonk_808(at_t: float, f_note: float = 49.0, dur: float = 0.42, amp: float = 0.95) -> None:
        ln = int(dur * sample_rate)
        dt = np.arange(ln, dtype=np.float64) / sample_rate
        pitch = f_note + 135.0 * np.exp(-dt * 42.0)
        ph = np.cumsum(pitch) * (two_pi / sample_rate)
        # سچوریشن سنگین سبک ۸۰۸ فونک
        sig = np.tanh(np.sin(ph) * 2.6) * np.exp(-dt * 4.8) * amp
        _add(at_t, sig, sig)

    def _cowbell(at_t: float, freq: float = 587.33, dur: float = 0.18, amp: float = 0.40, pan: float = 0.0) -> None:
        ln = int(dur * sample_rate)
        dt = np.arange(ln, dtype=np.float64) / sample_rate
        sq1 = np.sign(np.sin(two_pi * freq * dt))
        sq2 = np.sign(np.sin(two_pi * (freq * 1.498) * dt))
        sig = (sq1 * 0.6 + sq2 * 0.4) * np.exp(-dt * 16.0) * amp
        _add(at_t, sig * (1.0 - max(0.0, pan) * 0.4), sig * (1.0 + min(0.0, pan) * 0.4))

    def _brass_braam(at_t: float, root_f: float = 55.0, dur: float = 2.4, amp: float = 0.68) -> None:
        ln = int(dur * sample_rate)
        dt = np.arange(ln, dtype=np.float64) / sample_rate
        env = np.minimum(1.0, dt / 0.14) * np.exp(-dt * 0.85)
        # موج اره‌ای/برنجی چندلایه (ساخت هارمونیک‌های بوق سینمایی)
        sig_l = np.zeros(ln, dtype=np.float64)
        sig_r = np.zeros(ln, dtype=np.float64)
        for k in range(1, 7):
            sig_l += (np.sin(two_pi * root_f * k * dt) / (k ** 0.85)) * 0.55
            sig_r += (np.sin(two_pi * (root_f * 1.003) * k * dt + 0.2) / (k ** 0.85)) * 0.55
            # فاصلهٔ پنجم حماسی
            sig_l += (np.sin(two_pi * (root_f * 1.5) * k * dt) / (k ** 1.1)) * 0.28
            sig_r += (np.sin(two_pi * (root_f * 1.503) * k * dt) / (k ** 1.1)) * 0.28
        _add(at_t, np.tanh(sig_l * 1.4) * env * amp, np.tanh(sig_r * 1.4) * env * amp)

    def _riser(end_t: float, dur: float = 1.1, amp: float = 0.45) -> None:
        start_t = max(0.0, end_t - dur)
        ln = int((end_t - start_t) * sample_rate)
        if ln <= 64:
            return
        p = np.linspace(0.0, 1.0, ln, dtype=np.float64)
        freq = 120.0 + 950.0 * (p ** 2.6)
        ph = np.cumsum(freq) * (two_pi / sample_rate)
        sig = (np.sin(ph) * 0.42 + rng.uniform(-1.0, 1.0, ln) * 0.58) * (p ** 2.1) * amp
        _add(start_t, sig, sig * 0.96)

    # =========================================================================
    # سبک ۱: طبل جنگی تایکو ژاپنی (epic_taiko)
    # =========================================================================
    if style == "epic_taiko":
        for i, bt in enumerate(beat_times):
            _taiko(bt, amp=1.0, f0=48.0 if i % 2 == 0 else 58.0, decay=6.0, pan=(-0.35 if i % 2 == 0 else 0.35))
            _wood_clack(bt, amp=0.52, freq=1240.0 if i % 2 == 0 else 980.0, pan=(0.4 if i % 2 == 0 else -0.4))
            if i + 1 < len(beat_times):
                span = beat_times[i + 1] - bt
                _taiko(bt + span * 0.5, amp=0.58, f0=84.0, decay=11.0, pan=(0.3 if i % 2 == 0 else -0.3))
                _wood_clack(bt + span * 0.75, amp=0.34, freq=1420.0, pan=0.0)
        # رول سریع طبل تایکو + رایزر پیش از ضرب آخر
        _riser(drop_time, dur=1.0, amp=0.45)
        for k in range(1, 7):
            _taiko(drop_time - k * 0.095, amp=0.45 + (7 - k) * 0.08, f0=70.0 + (7 - k) * 7.0, decay=14.0, pan=(-0.4 if k % 2 else 0.4))
        # ضرب آخر: انفجار تایکو + بوق حماسی ر مینور
        _taiko(drop_time, amp=1.15, f0=38.0, decay=2.4, pan=0.0)
        _brass_braam(drop_time, root_f=73.42, dur=3.8, amp=0.62)
        # ریتم نیمه‌سرعت تایکو در بخش اسلوموشن
        pt = drop_time + 1.15
        idx_s = 0
        while pt < duration_sec - 0.6:
            _taiko(pt, amp=0.72, f0=46.0 if idx_s % 2 == 0 else 54.0, decay=5.0, pan=(-0.25 if idx_s % 2 == 0 else 0.25))
            _wood_clack(pt + 0.55, amp=0.32, freq=1120.0)
            pt += 1.15
            idx_s += 1

    # =========================================================================
    # سبک ۲: طبل استادیوم و تشویق هواداران (stadium_war_drums)
    # =========================================================================
    elif style == "stadium_war_drums":
        # پس‌زمینهٔ هیاهوی گرم استادیوم (نویز فیلترشده با حرکت موجی)
        raw_crowd = rng.uniform(-1.0, 1.0, total_samples)
        # میانگین متحرک ساده برای تبدیل نویز تیز به صدای گرم جمعیت استادیوم
        kernel = np.ones(18, dtype=np.float64) / 18.0
        crowd = np.convolve(raw_crowd, kernel, mode="same")
        t_all = np.arange(total_samples, dtype=np.float64) / sample_rate
        crowd_swell = 0.16 + 0.14 * (t_all >= drop_time).astype(np.float64) + 0.05 * np.sin(two_pi * 0.5 * t_all)
        mix_l += crowd * crowd_swell
        mix_r += np.roll(crowd, 37) * crowd_swell

        # الگوی بوم-بوم-کلپ روی هر ضرب
        for i, bt in enumerate(beat_times):
            _taiko(bt, amp=1.05, f0=46.0, decay=7.0, pan=0.0)
            _taiko(bt + 0.17, amp=0.78, f0=52.0, decay=9.0, pan=0.0)
            _stadium_clap(bt + 0.34, amp=0.78)
        # سوت داور دقیقاً قبل از ضرب آخر!
        _referee_whistle(max(0.1, drop_time - 0.42), dur=0.38, amp=0.28)
        # ضرب آخر: کوبش غول‌پیکر + هیاهوی اوج ورزشگاه
        _taiko(drop_time, amp=1.20, f0=36.0, decay=2.2, pan=0.0)
        _stadium_clap(drop_time + 0.04, amp=0.90)
        _brass_braam(drop_time, root_f=65.41, dur=3.2, amp=0.45)
        pt = drop_time + 0.95
        while pt < duration_sec - 0.6:
            _taiko(pt, amp=0.78, f0=46.0, decay=6.5)
            _taiko(pt + 0.22, amp=0.58, f0=52.0, decay=8.0)
            _stadium_clap(pt + 0.46, amp=0.65)
            pt += 1.25

    # =========================================================================
    # سبک ۳: فونک و ۸۰۸ تند (hype_phonk_drums)
    # =========================================================================
    elif style == "hype_phonk_drums":
        cow_melody = (587.33, 698.46, 587.33, 523.25, 440.0, 523.25, 587.33, 659.25)
        bass_notes = (55.0, 55.0, 49.0, 43.65)
        for i, bt in enumerate(beat_times):
            _phonk_808(bt, f_note=bass_notes[i % len(bass_notes)], dur=0.44, amp=0.98)
            _cowbell(bt, freq=cow_melody[i % len(cow_melody)], dur=0.22, amp=0.46, pan=(-0.3 if i % 2 == 0 else 0.3))
            _cowbell(bt + 0.22, freq=cow_melody[(i + 2) % len(cow_melody)], dur=0.16, amp=0.34, pan=(0.3 if i % 2 == 0 else -0.3))
            _stadium_clap(bt + 0.26, amp=0.48)
            # های‌هت‌های سریع ۱۶ام
            for h in range(4):
                ht = bt + h * 0.13
                ln = int(0.032 * sample_rate)
                dt = np.arange(ln, dtype=np.float64) / sample_rate
                hh = rng.uniform(-1.0, 1.0, ln) * np.exp(-dt * 110.0) * (0.24 if h % 2 == 0 else 0.14)
                _add(ht, hh, hh * 0.9)
        _riser(drop_time, dur=0.85, amp=0.50)
        # ضرب آخر: ۸۰۸ غول‌آسا + ریف کاوبل اسلوموشن (Half-time Phonk)
        _phonk_808(drop_time, f_note=41.2, dur=1.4, amp=1.15)
        _cowbell(drop_time, freq=587.33, dur=0.35, amp=0.50)
        pt = drop_time + 0.68
        step_i = 0
        while pt < duration_sec - 0.5:
            if step_i % 2 == 0:
                _phonk_808(pt, f_note=43.65 if step_i % 4 == 0 else 49.0, dur=0.65, amp=0.88)
            else:
                _stadium_clap(pt, amp=0.58)
            _cowbell(pt, freq=cow_melody[step_i % len(cow_melody)], dur=0.24, amp=0.38, pan=(-0.25 if step_i % 2 else 0.25))
            pt += 0.68
            step_i += 1

    # =========================================================================
    # سبک ۴: سینمایی لیگ قهرمانان / ارکسترال (cinematic_climax)
    # =========================================================================
    else:
        chords = (55.0, 65.41, 73.42, 49.0)
        for i, bt in enumerate(beat_times):
            # تیمپانی ارکسترال سنگین با طنین بلند
            _taiko(bt, amp=0.95, f0=62.0 if i % 2 == 0 else 55.0, decay=3.2, pan=0.0)
            _brass_braam(bt, root_f=chords[i % len(chords)], dur=0.72, amp=0.38)
        _riser(drop_time, dur=1.45, amp=0.54)
        # ضرب آخر: برَام عظیم هانس زیمر + آکورد وتری باشکوه اسلوموشن
        _taiko(drop_time, amp=1.12, f0=36.0, decay=1.8, pan=0.0)
        _brass_braam(drop_time, root_f=55.0, dur=4.8, amp=0.74)
        # آکورد وتری ارکسترال در لا مینور (A3, C4, E4, A4)
        rem = max(0, total_samples - int(drop_time * sample_rate))
        if rem > 64:
            dt = np.arange(rem, dtype=np.float64) / sample_rate
            env = np.minimum(1.0, dt / 0.45) * np.exp(-dt * 0.14)
            st_l = (
                np.sin(two_pi * 220.0 * dt) * 0.32
                + np.sin(two_pi * 261.63 * dt) * 0.28
                + np.sin(two_pi * 329.63 * dt) * 0.24
                + np.sin(two_pi * 440.0 * dt) * 0.16
            ) * env * 0.38
            st_r = (
                np.sin(two_pi * 220.7 * dt + 0.4) * 0.32
                + np.sin(two_pi * 262.1 * dt) * 0.28
                + np.sin(two_pi * 330.2 * dt + 0.5) * 0.24
                + np.sin(two_pi * 441.0 * dt) * 0.16
            ) * env * 0.38
            _add(drop_time, st_l, st_r)
        pt = drop_time + 1.5
        while pt < duration_sec - 0.7:
            _taiko(pt, amp=0.75, f0=48.0, decay=2.8)
            pt += 1.5

    # محو نرم ورود و خروج + لیمیتر استودیویی
    env = np.ones(total_samples, dtype=np.float64)
    fi = min(total_samples, int(0.05 * sample_rate))
    if fi > 0:
        env[:fi] = np.linspace(0.0, 1.0, fi)
    fo = min(total_samples, int(0.75 * sample_rate))
    if fo > 0:
        env[-fo:] *= np.linspace(1.0, 0.0, fo)

    sl = np.tanh(mix_l * env * 1.15) * 30500.0
    sr = np.tanh(mix_r * env * 1.15) * 30500.0
    stereo = np.empty(total_samples * 2, dtype=np.int16)
    stereo[0::2] = np.clip(sl, -32767, 32767).astype(np.int16)
    stereo[1::2] = np.clip(sr, -32767, 32767).astype(np.int16)
    return stereo.tobytes()


def synthesize_epic_drum_track(
    output_wav: Path | str,
    *,
    num_beat_cuts: int = 6,
    style: str = "epic_taiko",
    bpm: float | None = None,
    intro_sec: float = 0.28,
    slowmo_duration_sec: float = 5.0,
    outro_sec: float = 1.0,
    sample_rate: int = 44100,
) -> BeatGrid:
    """ساخت فایل WAV طبل حماسی متمایز و بازگرداندن جدول دقیق ضرب‌ها (`BeatGrid`)."""
    norm_style = style if style in MUSIC_STYLES else "epic_taiko"
    beat_times, drop_time, outro_time, total_duration, eff_bpm = compute_beat_schedule(
        num_beat_cuts=num_beat_cuts,
        style=norm_style,
        bpm=bpm,
        intro_sec=intro_sec,
        slowmo_duration_sec=slowmo_duration_sec,
        outro_sec=outro_sec,
    )
    out = Path(output_wav)
    out.parent.mkdir(parents=True, exist_ok=True)

    if np is not None:
        pcm = _synthesize_numpy(total_duration, eff_bpm, norm_style, beat_times, drop_time, sample_rate)
        with wave.open(str(out), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm)
    else:
        from src.xgpedia.media.audio_synth import synthesize_sports_beat_wav

        synthesize_sports_beat_wav(
            out,
            duration_sec=total_duration,
            bpm=eff_bpm,
            sample_rate=sample_rate,
            impact_times=tuple(beat_times + [drop_time]),
        )

    return BeatGrid(
        wav_path=out,
        style=norm_style,
        bpm=eff_bpm,
        duration_sec=total_duration,
        beat_times=tuple(beat_times),
        drop_time=drop_time,
        outro_time=outro_time,
        sample_rate=sample_rate,
        extra={"label_fa": MUSIC_STYLES[norm_style]["name_fa"]},
    )
