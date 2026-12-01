"""تست‌های رگرسیون پچ v0.99.2: رفع بن‌بست FFmpeg ویندوز، اصلاح نقل‌قول، تکرار منبع و عکس بازیکن در رادارها."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from src.xgpedia.providers.player_photos_offline import get_player_photo_data_uri, player_photo_data_uri
from src.xgpedia.providers.quote_free import (
    _detect_speaker_and_club,
    _has_foreign_script,
    _looks_like_third_person_report,
)
from src.xgpedia.publishers.telegram_publish import _format_source_html, _strip_inline_source_lines, build_caption


class TestV992Hotfixes(unittest.TestCase):
    def test_beat_sync_engine_avoids_stderr_pipe_deadlock(self) -> None:
        src = Path("src/xgpedia/media/beat_sync_engine.py").read_text(encoding="utf-8")
        self.assertNotIn("stderr=subprocess.PIPE", src)
        self.assertIn("ffmpeg_stderr.log", src)

    def test_quote_speaker_mourinho_not_bellingham(self) -> None:
        info = _detect_speaker_and_club(
            "Mourinho praises Jude Bellingham as one of the best of his generation",
            "Jose Mourinho spoke about Real Madrid midfielder Jude Bellingham ahead of the clash.",
        )
        self.assertEqual(info["speaker"], "ژوزه مورینیو")

    def test_quote_foreign_script_and_third_person_guards(self) -> None:
        self.assertTrue(_has_foreign_script("موری뉴 بلینگام را یکی از بهترین بازیکنان خواند."))
        self.assertTrue(_has_foreign_script("نقل‌قول با کاراکتر چینی 足球"))
        self.assertFalse(_has_foreign_script("بلینگام یکی از بهترین بازیکنان نسل خودش است."))
        self.assertTrue(_looks_like_third_person_report("مورینیو بلینگام را یکی از بهترین بازیکنان نسل خود خواند."))
        self.assertFalse(_looks_like_third_person_report("بلینگام ذهنیت فوق‌العاده‌ای دارد و تفاوت را رقم می‌زند."))

    def test_single_bold_emoji_hyperlinked_source_everywhere(self) -> None:
        src_html = _format_source_html(
            "ESPN Soccer",
            {"source": {"provider": "ESPN Soccer", "url": "https://www.espn.com/soccer/story/_/id/50610604"}},
        )
        self.assertIn("📰 <b>منبع:</b>", src_html)
        self.assertIn('<a href="https://www.espn.com/soccer/story/_/id/50610604"><b>ESPN Soccer</b></a>', src_html)

        cleaned = _strip_inline_source_lines("💬 ژوزه مورینیو:\n«متن»\n📊 منبع: ESPN Soccer\n@XGPedia")
        self.assertNotIn("منبع:", cleaned)
        self.assertIn("@XGPedia", cleaned)

        post = {
            "post_type": "quote",
            "title": "نقل‌قول روز | ژوزه مورینیو",
            "caption": "💬 ژوزه مورینیو:\n«جمله مستقیم»\n📊 منبع: ESPN Soccer\n@XGPedia",
            "draft_json": json.dumps({"title": "نقل‌قول روز | ژوزه مورینیو", "source_note": "ESPN Soccer"}),
            "fact_json": json.dumps({"source_url": "https://www.espn.com/soccer/story/_/id/50610604", "source": {"provider": "ESPN Soccer"}}),
        }
        final_cap = build_caption(post)
        self.assertEqual(final_cap.count("منبع:"), 1)
        self.assertIn("📰 <b>منبع:</b>", final_cap)

    def test_player_photo_alias_and_radar_imports(self) -> None:
        self.assertIs(get_player_photo_data_uri, player_photo_data_uri)
        vr_src = Path("src/xgpedia/render/card_kit/value_radar_card.py").read_text(encoding="utf-8")
        tr_src = Path("src/xgpedia/render/card_kit/transfer_radar_card.py").read_text(encoding="utf-8")
        self.assertIn("player_photo_data_uri", vr_src)
        self.assertIn("player_photo_data_uri", tr_src)


if __name__ == "__main__":
    unittest.main()
