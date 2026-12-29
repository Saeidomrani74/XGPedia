"""تست‌های جامع استودیو ویدیو XGPedia v2 (`v0.99.1` — ۱۰۰٪ آفلاین)."""
from __future__ import annotations

import asyncio
from pathlib import Path
import unittest

from src.xgpedia.media.ai_video_providers import (
    AI_VIDEO_PROVIDERS_CATALOG,
    AIVideoProviderRouter,
    format_ai_video_status_fa,
    list_configured_ai_video_providers,
)
from src.xgpedia.media.beat_sync_engine import (
    build_beat_motion_html,
    render_beat_video_native,
)
from src.xgpedia.media.epic_drums_synth import (
    MUSIC_STYLES,
    compute_beat_schedule,
    synthesize_epic_drum_track,
)
from src.xgpedia.media.persian_tts import build_ducked_mix_ffmpeg_cmd
from src.xgpedia.media.video_pipeline import find_ffmpeg
from src.xgpedia.media.video_studio import (
    VIDEO_SECTIONS,
    VIDEO_TEMPLATES,
    build_storyboard_for_template,
    format_studio_catalog_text,
    render_studio_template_async,
)


class TestVideoStudioV2(unittest.TestCase):
    def test_music_styles_and_beat_grid(self) -> None:
        self.assertGreaterEqual(len(MUSIC_STYLES), 4)
        for style in MUSIC_STYLES:
            beats, drop_t, outro_t, total_d, bpm = compute_beat_schedule(6, style=style)
            self.assertEqual(len(beats), 6)
            self.assertGreater(bpm, 90.0)
            self.assertGreater(drop_t, beats[-1])
            self.assertGreater(outro_t, drop_t + 2.5)
            self.assertGreater(total_d, outro_t)

    def test_synthesize_epic_drum_wav(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            wav = Path(td) / "taiko.wav"
            grid = synthesize_epic_drum_track(wav, num_beat_cuts=4, style="epic_taiko", slowmo_duration_sec=3.0)
            self.assertTrue(wav.exists())
            self.assertGreater(wav.stat().st_size, 50_000)
            self.assertEqual(len(grid.beat_times), 4)
            self.assertGreater(grid.drop_time, grid.beat_times[-1])

    def test_all_12_templates_build_storyboards_and_html(self) -> None:
        self.assertEqual(len(VIDEO_SECTIONS), 5)
        self.assertEqual(len(VIDEO_TEMPLATES), 12)
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            wav = Path(td) / "g.wav"
            grid = synthesize_epic_drum_track(wav, num_beat_cuts=4, style="epic_taiko", slowmo_duration_sec=3.0)
            for tpl in VIDEO_TEMPLATES:
                # D221: قالب انتقال بدون داده ساخته نمی‌شود
                data = {"player_fa": "بازیکن", "from_fa": "مبدأ", "to_fa": "مقصد"} if tpl.id == "transfer_radar_flash" else None
                sb = build_storyboard_for_template(tpl.id, payload=data)
                self.assertGreaterEqual(len(sb.beat_slides), 3, tpl.id)
                self.assertGreaterEqual(len(sb.climax_layers), 1, tpl.id)
                html_doc = build_beat_motion_html(sb, grid)
                self.assertIn("window.__setTime", html_doc)
                self.assertIn("climaxScene", html_doc)

    def test_transfer_radar_guard_rejects_same_club(self) -> None:
        with self.assertRaises(ValueError):
            build_storyboard_for_template(
                "transfer_radar_flash",
                payload={"player_fa": "بازیکن", "from_fa": "چلسی", "to_fa": "چلسی", "from_en": "Chelsea", "to_en": "Chelsea"},
            )

    def test_ai_video_router_status_and_offline_graceful(self) -> None:
        rows = list_configured_ai_video_providers()
        self.assertEqual(len(rows), len(AI_VIDEO_PROVIDERS_CATALOG))
        self.assertIn("وضعیت موتورهای ویدیوی هوش مصنوعی", format_ai_video_status_fa())
        self.assertIn("XGPedia Video Studio v2", format_studio_catalog_text())
        # در حالت بدون کلید، بدون کرش خطای خوانا برمی‌گرداند
        import os
        import tempfile

        saved = {info.env_var: os.environ.pop(info.env_var, None) for info in AI_VIDEO_PROVIDERS_CATALOG}
        try:
            with tempfile.TemporaryDirectory() as td:
                res = AIVideoProviderRouter().fetch_clip("soccer stadium", Path(td) / "x.mp4")
                self.assertFalse(res.ok)
                self.assertTrue(res.errors)
        finally:
            for k, v in saved.items():
                if v is not None:
                    os.environ[k] = v

    def test_tts_ducking_command_structure(self) -> None:
        cmd = build_ducked_mix_ffmpeg_cmd(Path("m.wav"), Path("v.mp3"), Path("o.wav"))
        self.assertIn("sidechaincompress", " ".join(cmd))

    def test_real_native_mp4_render(self) -> None:
        if not find_ffmpeg():
            self.skipTest("ffmpeg not installed")
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            out_mp4 = Path(td) / "demo_derby.mp4"
            sb = build_storyboard_for_template("derby_beat_hype", aspect="9:16", fps=15)
            sb.slowmo_duration_sec = 2.8
            sb.outro_sec = 0.8
            res = render_beat_video_native(sb, out_mp4)
            self.assertTrue(res.ok, res.error)
            self.assertTrue(out_mp4.exists())
            self.assertGreater(out_mp4.stat().st_size, 20_000)
            self.assertEqual(res.engine, "native")
            self.assertEqual(res.beat_count, len(sb.beat_slides))

            # تست async studio entrypoint
            out2 = Path(td) / "demo_top5.mp4"
            res2 = asyncio.run(
                render_studio_template_async(
                    "top5_countdown_beat",
                    output_mp4=out2,
                    music_style="stadium_war_drums",
                    aspect="9:16",
                    engine="native",
                    fps=15,
                )
            )
            self.assertTrue(res2.ok, res2.error)
            self.assertTrue(out2.exists())

    def test_telegram_callback_data_under_64_bytes(self) -> None:
        try:
            from src.xgpedia.publishers.video_studio_bot_ui import (
                render_video_section_view,
                render_video_studio_home,
            )
        except ModuleNotFoundError:
            self.skipTest("aiogram not installed in minimal test env")
        _, kb = render_video_studio_home(1)
        for row in kb.inline_keyboard:
            for btn in row:
                if btn.callback_data:
                    self.assertLessEqual(len(btn.callback_data.encode("utf-8")), 64)
        for sec in VIDEO_SECTIONS:
            _, skb = render_video_section_view(sec.id, 1)
            for row in skb.inline_keyboard:
                for btn in row:
                    if btn.callback_data:
                        self.assertLessEqual(len(btn.callback_data.encode("utf-8")), 64)


if __name__ == "__main__":
    unittest.main()
