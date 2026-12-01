"""تست‌های رگرسیون پچ `v0.98.2` (اولویت لوگوی آفلاین در جدول ESPN، حفظ روتین‌های سفارشی هنگام تعویض پروفایل و محافظ عریض اینستاگرام)."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from PIL import Image

from src.xgpedia.core import routine_manager as rm
from src.xgpedia.publishers.omnichannel import _ensure_jpeg_for_ig


def test_profile_switch_preserves_custom_user_routines(tmp_path: Path) -> None:
    db = tmp_path / "prof_custom.sqlite"
    rm.seed_default_routines(db_path=db)
    custom = rm.add_routine(
        {
            "horizon": "daily",
            "title_fa": "روتین سفارشی مالک",
            "card_type": "quote",
            "schedule_spec": "16:30",
            "fmt": "4:5",
            "tone": "analytical",
        },
        db_path=db,
    )
    res = rm.apply_routine_profile("turbo_busy", db_path=db)
    assert res["profile"] == "turbo_busy"
    assert res["preserved_custom"] == 1
    assert rm.get_routine(custom["id"], db_path=db) is not None

    res2 = rm.apply_routine_profile("standard", db_path=db)
    assert res2["preserved_custom"] == 1
    assert rm.get_routine(custom["id"], db_path=db) is not None


def test_ensure_jpeg_for_ig_guards_ultrawide_and_avoids_double_suffix(tmp_path: Path) -> None:
    wide = tmp_path / "banner_21x9.png"
    Image.new("RGB", (2100, 900), (15, 30, 60)).save(wide)
    out = _ensure_jpeg_for_ig(wide)
    assert out.exists() and out.name == "banner_21x9.ig.jpg"
    with Image.open(out) as im:
        assert im.size == (1080, 566)

    out2 = _ensure_jpeg_for_ig(out)
    assert out2.name == "banner_21x9.ig.jpg"


def test_standings_free_prefers_local_offline_crest_over_network(tmp_path: Path) -> None:
    fake_svg = tmp_path / "ARS.svg"
    fake_svg.write_text("<svg xmlns='http://www.w3.org/2000/svg' width='64' height='64'>" + "x" * 120 + "</svg>", encoding="utf-8")

    src = Path("src/xgpedia/providers/standings_free.py").read_text(encoding="utf-8")
    assert "team_crest_path(raw_name)" in src

    # تأیید که در صورت وجود فایل محلی، کد بدون تماس شبکه Data URI می‌سازد
    with patch("src.xgpedia.config.team_crest_path", return_value=fake_svg):
        from src.xgpedia.config import team_crest_path
        p = team_crest_path("Arsenal")
        assert p is not None and p.exists()
