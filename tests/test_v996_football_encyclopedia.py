"""تست‌های دایره‌المعارف فوتبال فارسی XGPedia (`v0.99.6`)."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from src.xgpedia.editorial.football_encyclopedia import (
    build_encyclopedia_scouting_tags,
    find_forbidden_calques,
    normalize_football_persian,
    resolve_canonical_club_name_fa,
    resolve_canonical_player_name_fa,
)


class TestFootballEncyclopedia(unittest.TestCase):
    def test_canonical_player_and_club_names(self) -> None:
        self.assertEqual(resolve_canonical_player_name_fa("Erling Haaland"), "ارلینگ هالند")
        self.assertEqual(resolve_canonical_player_name_fa("آرلینگ هالند"), "ارلینگ هالند")
        self.assertEqual(resolve_canonical_player_name_fa("Bukayo Saka"), "بوکایو ساکا")
        self.assertEqual(resolve_canonical_player_name_fa("Kylian Mbappé"), "کیلیان امباپه")
        self.assertEqual(resolve_canonical_club_name_fa("Manchester City"), "منچسترسیتی")
        self.assertEqual(resolve_canonical_club_name_fa("مچ‌سیتی"), "منچسترسیتی")
        self.assertEqual(resolve_canonical_club_name_fa("Manchester United"), "منچستریونایتد")

    def test_normalize_eliminates_all_reported_errors(self) -> None:
        bad = (
            "آرلینگ هالند ماشین گل مچ‌سیتی با تسویه دقیق و قدرتمند، "
            "حرکت‌های بی-توپ و نیاز به بهبود پاس‌گذاری در ترکیب تیم."
        )
        fixed = normalize_football_persian(bad)
        self.assertIn("ارلینگ هالند", fixed)
        self.assertIn("منچسترسیتی", fixed)
        self.assertIn("تمام‌کنندگی زهردار و قدرتمند", fixed)
        self.assertIn("حرکت‌های بدون توپ", fixed)
        self.assertIn("پاس‌کاری", fixed)
        self.assertEqual(find_forbidden_calques(fixed), [])

    def test_scouting_tags_from_encyclopedia(self) -> None:
        strengths, watchout = build_encyclopedia_scouting_tags(
            "ST", p_xg=95, p_thr=95, p_cre=12, p_xa=83, p_inf=95, p_bps=95
        )
        self.assertEqual(len(strengths), 3)
        self.assertIn("تمام‌کنندگی زهردار و دقیق", strengths)
        self.assertIn("پاس‌کاری", watchout)
        for s in strengths + [watchout]:
            self.assertEqual(find_forbidden_calques(s), [])

    def test_all_151_glossary_clubs_clean(self) -> None:
        raw = json.loads(Path("config/glossary_fa.json").read_text(encoding="utf-8"))
        teams = raw.get("teams") or []
        self.assertGreaterEqual(len(teams), 150)
        for t in teams:
            nm = str(t.get("name_fa") or "")
            self.assertTrue(nm)
            self.assertNotIn("مچ", nm)


if __name__ == "__main__":
    unittest.main()
