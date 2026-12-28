"""تست‌های یادگیری خودکار و آموزش فارسی دایره‌المعارف (`v0.99.7`)."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.xgpedia.editorial import football_encyclopedia as fe


class TestEncyclopediaSelfLearning(unittest.TestCase):
    def test_persian_nl_instruction_parser(self) -> None:
        p1 = fe.parse_persian_correction_instruction("پاس‌گذاری اشتباهه، پاس‌کاری درسته")
        self.assertEqual(p1[0][0], "پاس‌گذاری")
        self.assertEqual(p1[0][1], "پاس‌کاری")

        p2 = fe.parse_persian_correction_instruction("به جای مچ‌سیتی بنویس منچسترسیتی")
        self.assertEqual(p2[0][0], "مچ‌سیتی")
        self.assertEqual(p2[0][1], "منچسترسیتی")
        self.assertEqual(p2[0][2], "club_name_fixes")

        p3 = fe.parse_persian_correction_instruction("شوت‌گیری => شوت‌زنی")
        self.assertEqual(p3[0][:2], ("شوت‌گیری", "شوت‌زنی"))

    def test_persistent_learn_and_auto_detect(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp_json = Path(td) / "enc.json"
            tmp_json.write_text(json.dumps({"forbidden_calques": {}, "club_name_fixes": {}, "player_name_fixes": {}}), encoding="utf-8")
            with mock.patch.object(fe, "ENCYCLOPEDIA_PATH", tmp_json):
                fe.clear_encyclopedia_caches()
                ok, _ = fe.learn_encyclopedia_rule("شوت‌گیری", "شوت‌زنی")
                self.assertTrue(ok)
                self.assertEqual(fe.normalize_football_persian("شوت‌گیری عالی"), "شوت‌زنی عالی")
                # کشف هوشمند خودکار الگوی خط‌تیره‌دار در متن تولیدی
                fixed = fe.normalize_football_persian("حرکت‌های بی-خطا در ضد-حمله")
                self.assertIn("بدون خطا", fixed)
                self.assertIn("ضدحمله", fixed)
                saved = json.loads(tmp_json.read_text(encoding="utf-8"))
                self.assertNotIn("بی-خطا", saved["forbidden_calques"])  # DATA-04: متن اصلاح می‌شود، فایل نه
            fe.clear_encyclopedia_caches()


if __name__ == "__main__":
    unittest.main()
