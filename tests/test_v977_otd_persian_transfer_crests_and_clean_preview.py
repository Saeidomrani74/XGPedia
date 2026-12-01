"""تست‌های رگرسیون `v0.97.7` (ترجمه خودکار فارسی OTD، لوگوی واقعی باشگاه در رادار نقل‌وانتقالات و حذف پیام اضافه پیش‌نمایش)."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from src.xgpedia.render.card_kit import transfer_radar_card as trc
import src.xgpedia.today_workflow  # noqa: F401
from src.xgpedia.workflows import studio_core_generators as scg


def test_otd_english_event_auto_translates_to_persian() -> None:
    en_event = {
        "id": "wiki_2019_1201",
        "year": 2019,
        "title": "Vivianne Miedema",
        "subtitle": "Vivianne Miedema scored six goals and had four assists for Arsenal W.F.C.",
        "narrative": {"body": "Anna Margaretha Marina Astrid Miedema is a Dutch professional footballer."},
    }
    fake_json = json.dumps(
        {
            "title": "درخشش تاریخی ویوین میدیما",
            "subtitle": "میدیما با ۶ گل و ۴ پاس گل در یک بازی رکورد لیگ برتر زنان انگلیس را شکست.",
            "body": "ویوین میدیما، مهاجم هلندی فوتبال زنان، در این دیدار تاریخی در پیراهن آرسنال خوش درخشید.",
        },
        ensure_ascii=False,
    )
    with patch("src.xgpedia.editorial.llm_provider.generate_text", return_value=fake_json):
        out = scg._localize_otd_event_to_fa(en_event)
    assert out["title"] == "درخشش تاریخی ویوین میدیما"
    assert "رکورد لیگ برتر زنان" in out["subtitle"]
    assert "مهاجم هلندی" in out["narrative"]["body"]


def test_transfer_radar_renders_real_club_crest_when_available() -> None:
    fake_uri = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB"
    with patch.object(trc, "_resolve_real_club_crest_uri", return_value=fake_uri):
        html = trc._crest_svg({"name": "لیورپول", "name_en": "Liverpool", "code": "LIV", "color": "#C8102E"}, "to", 96)
    assert f'<img src="{fake_uri}"' in html
    assert "<svg" not in html


def test_separate_next_item_prompt_message_removed_from_bot() -> None:
    tb = Path("src/xgpedia/publishers/telegram_bot.py").read_text(encoding="utf-8")
    assert "ترجیح می‌دهید آیتم بعدی فید" not in tb
