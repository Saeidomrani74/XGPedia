"""D204 — دوئل AI: هیچ امتیاز، آمار، شمارهٔ پیراهن یا عدد متنیِ ساختگی (null != 0)."""
from __future__ import annotations

from types import SimpleNamespace

from src.xgpedia.providers import this_or_that_free as tot
from src.xgpedia.render.card_kit.this_or_that_card import get_tot_modules, render_this_or_that_html


def _run(*, topic_hint: str = "", **over):
    draft = SimpleNamespace(**{
        "title": "کدام را انتخاب می‌کنی؟",
        "caption": "رأی بده",
        "source_note": "دوئل اسطوره‌ها",
        "bullets": ["A: مسی | جادوگر | MES | دریبل، پاس", "B: رونالدو | ماشین گل | CR7 | سرعت، هد"],
        **over,
    })
    seen: list[str] = []

    def generate(sys_prompt, _payload):
        seen.append(sys_prompt)
        return draft

    item = tot.generate_ai_debate_proposal(topic_hint=topic_hint, llm_provider=SimpleNamespace(generate=generate))
    return item, seen[0]


def test_no_fabricated_rating_stats_or_shirt_number() -> None:
    bullets = [
        "A: مسی | جادوگر | MES | دریبل",
        "B: رونالدو | ماشین گل | RON | هد",
        "STATS: تأثیر:97:93 | خلاقیت:99:91",
    ]
    item, prompt = _run(bullets=bullets)
    assert item["stats"] == []
    assert item["a"]["rating"] is None and item["b"]["rating"] is None
    assert item["a"]["num"] is None and item["b"]["num"] is None
    assert "STATS" not in prompt and "75" not in prompt


def test_unbacked_numbers_are_removed_from_generated_text() -> None:
    item, _ = _run(
        title="مسی با ۸ توپ طلا یا رونالدو؟",
        caption="رونالدو ۹۰۰ گل دارد؛ رأی بده",
        source_note="رکورد 91 گل",
        bullets=["A: مسی | ۸ توپ طلا | MES | دریبل، ۴۵ جام", "B: رونالدو | ۹۰۰ گل رسمی | RON | هد"],
    )
    a, b = item["a"], item["b"]
    for text in (item["question"], item["cta"], item["category"], a["sub"], b["sub"], *a["tags"], *b["tags"]):
        assert not any(ch.isdigit() for ch in text), text
    assert a["tags"] == ["دریبل"]
    assert item["question"] == "کدام ستاره را برای تیم رویایی‌ات انتخاب می‌کنی؟"


def test_years_hint_numbers_and_side_names_are_kept() -> None:
    item, _ = _run(
        topic_hint="فینال 5 گله",
        title="CR7 در 2008 یا مسی در ۲۰۱۱/۱۲؟",
        caption="فینال ۵ گله را یادت هست؟",
        bullets=["A: مسی | فصل ۲۰۱۱/۱۲ | MES | دریبل", "B: CR7 | فصل 2008 | RON | هد"],
    )
    assert item["question"] == "CR7 در 2008 یا مسی در ۲۰۱۱/۱۲؟"
    assert item["cta"] == "فینال ۵ گله را یادت هست؟"
    assert item["a"]["sub"] == "فصل ۲۰۱۱/۱۲"


def test_card_hides_missing_rating_and_number() -> None:
    item, _ = _run()
    assert not {m["id"]: m for m in get_tot_modules(item)}["stats"]["enabled"]
    for layout in ("diagonal", "split", "cards"):
        out = render_this_or_that_html(item, layout=layout)
        body = out.split("</style>")[-1]
        assert "None" not in body, layout
        assert " XGP</span>" not in body and "۱۰۰</span>" not in body, layout
        assert 'class="fm tt-rat-pill"' not in body, layout
        assert "#</span>" not in body and " #<" not in body, layout
        assert 'letter-spacing="-2"></text>' in body or 'letter-spacing="-2">' not in body, layout


def test_card_still_shows_real_rating_and_number() -> None:
    item = {
        "a": {"name": "الف", "code": "AAA", "num": "19", "rating": 88, "art": "jersey"},
        "b": {"name": "ب", "code": "BBB", "num": 0, "rating": 0, "art": "jersey"},
    }
    out = render_this_or_that_html(item, layout="split")
    assert "۸۸ / ۱۰۰" in out and "۰ / ۱۰۰" in out
    assert "AAA #19</span>" in out and "BBB #0</span>" in out
