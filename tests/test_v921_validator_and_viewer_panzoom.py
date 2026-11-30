"""تست‌های نسخهٔ v0.92.1: رفع خطای کاذب امیدگل/گل و مقایسه با حریف در validate.py + زوم/پن موبایل در ویوئر گالری."""
from __future__ import annotations

import json
from pathlib import Path

from src.xgpedia.editorial.llm_provider import DraftOutput
from src.xgpedia.editorial.validate import validate
from src.xgpedia.normalization.models import Last5, MatchFacts, StatValue, TeamSide
from tools.design_master_showcase import build_interactive_master_html

ROOT = Path(__file__).resolve().parents[1]


def test_v921_validate_does_not_confuse_omid_gol_with_goals_or_comparative_opponent():
    raw = json.loads((ROOT / "tests" / "fixtures" / "fact.json").read_text(encoding="utf-8"))
    m = MatchFacts(**raw)
    m.home = TeamSide(
        name_en="Cagliari",
        name_fa="کالیاری",
        last5=Last5(n=5, points=5, goals_for=4, goals_against=8),
        xg_for_avg=StatValue(value=1.33, n=5),
        xg_against_avg=StatValue(value=1.88, n=5),
    )
    m.away = TeamSide(
        name_en="AC Milan",
        name_fa="میلان",
        last5=Last5(n=5, points=11, goals_for=10, goals_against=4),
        xg_for_avg=StatValue(value=1.68, n=5),
        xg_against_avg=StatValue(value=0.95, n=5),
    )
    draft = DraftOutput(
        status="ok",
        title="پیش‌بازی کالیاری و میلان",
        caption="کالیاری با میانگین امید گل 1.33 و امید گل خورده 1.88 در برابر 1.68 حریف به میدان می‌رود.",
        bullets=["میلان میانگین امید گل 1.68 دارد."],
        source_note="",
        uncertainties=[],
    )
    rep = validate(draft, m, set())
    assert rep.passed, f"Unexpected failures: {rep.failures}"


def test_v921_gallery_viewer_has_pan_zoom_pinch_and_telegram_webapp_expand():
    html = build_interactive_master_html(
        card_id="special_poster",
        variants=[{"id": "p0", "group": "preset", "label": "تست", "fmt": "4:5", "html": "<html><body>ok</body></html>"}],
        asset_mode="shared",
    )
    assert "xg-zoom-in" in html and "xg-zoom-out" in html and "xg-zoom-fit" in html
    assert "touch-action:none" in html
    assert "pointer-events:none" in html
    assert "Telegram" in html and "expand" in html
