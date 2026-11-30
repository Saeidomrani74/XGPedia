"""تست‌های سخت‌سازی تحریریه و معماری (`v0.88.0`): validate.py پیشرفته، Provenance/Stale، حذف verify=False در IRIB و گسترش ruff."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.xgpedia.editorial.llm_provider import DraftOutput
from src.xgpedia.editorial.validate import validate
from src.xgpedia.normalization.models import Last5, MatchFacts, MatchStats, StatValue, TeamSide

ROOT = Path(__file__).resolve().parents[1]


def _sample_match() -> MatchFacts:
    import json

    raw = json.loads((ROOT / "tests" / "fixtures" / "fact.json").read_text(encoding="utf-8"))
    m = MatchFacts(**raw)
    m.home = TeamSide(
        name_en="Arsenal",
        name_fa="آرسنال",
        last5=Last5(n=5, points=13, goals_for=11, goals_against=3),
        xg_for_avg=StatValue(value=2.1, n=5),
        xg_against_avg=StatValue(value=0.8, n=5),
        corners_avg=StatValue(value=6.4, n=5),
        match_stats=MatchStats(
            possession=StatValue(value=62.0),
            total_shots=StatValue(value=16.0),
            shots_on_target=StatValue(value=7.0),
            big_chances=StatValue(value=4.0),
            yellow_cards=StatValue(value=2.0),
        ),
    )
    m.away = TeamSide(
        name_en="Tottenham",
        name_fa="تاتنهام",
        last5=Last5(n=5, points=8, goals_for=7, goals_against=6),
        xg_for_avg=StatValue(value=1.4, n=5),
        xg_against_avg=StatValue(value=1.5, n=5),
        corners_avg=StatValue(value=4.8, n=5),
        match_stats=MatchStats(
            possession=StatValue(value=38.0),
            total_shots=StatValue(value=9.0),
            shots_on_target=StatValue(value=3.0),
            big_chances=StatValue(value=1.0),
            yellow_cards=StatValue(value=3.0),
        ),
    )
    return m


def test_v880_validate_10_metric_binding_and_small_number_guard():
    m = _sample_match()
    # جابه‌جایی مالکیت و شوت بین میزبان و میهمان باید رد شود
    swapped_poss = DraftOutput(
        status="ok",
        title="پیش‌بازی آرسنال و تاتنهام",
        caption="آرسنال مالکیت 38 درصد داشت و 9 شوت زد.",
        bullets=[],
        source_note="",
        uncertainties=[],
    )
    rep = validate(swapped_poss, m, set())
    assert not rep.passed
    assert any("[numeric_binding]" in f for f in rep.failures)

    # عبور تصادفی عدد کوچک: عدد 2 در کارت زرد هست ولی امتیاز آرسنال 13 است، نه 2!
    small_num_leak = DraftOutput(
        status="ok",
        title="آمار آرسنال",
        caption="آرسنال در ۵ بازی اخیر 2 امتیاز گرفته است.",
        bullets=[],
        source_note="",
        uncertainties=[],
    )
    rep2 = validate(small_num_leak, m, set())
    assert not rep2.passed
    assert any("[numeric_binding]" in f for f in rep2.failures)

    # متن دقیق باید بدون خطا قبول شود
    valid_draft = DraftOutput(
        status="ok",
        title="پیش‌بازی آرسنال و تاتنهام",
        caption="آرسنال در ۵ بازی اخیر 13 امتیاز گرفته و مالکیت 62 درصد دارد.",
        bullets=["تاتنهام 8 امتیاز و 9 شوت ثبت کرده است."],
        source_note="",
        uncertainties=[],
    )
    rep_ok = validate(valid_draft, m, set())
    assert rep_ok.passed, f"Unexpected failures: {rep_ok.failures}"


def test_v880_validate_exact_token_entity_matching():
    m = _sample_match()
    # نام ساختگی که فقط زیررشته‌ای از یک بازیکن واقعی است (مثل «بوکایو ساکای جعلی») نباید با تطبیق سست عبور کند
    fake_sub = DraftOutput(
        status="ok",
        title="تحلیل بازی",
        caption="مهاجم کیانوش رضایی گلزن برتر تیم است.",
        bullets=[],
        source_note="",
        uncertainties=[],
    )
    rep = validate(fake_sub, m, set())
    assert not rep.passed
    assert any("[entity]" in f for f in rep.failures)


def test_v880_provenance_attach_and_stale_data_detection():
    from src.xgpedia.core.provenance import STALE_BADGE_FA, attach_provenance, check_fact_staleness

    now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
    fresh_payload = attach_provenance(
        {"competition": "Premier League", "rows": []},
        provider="fpl_free",
        retrieved_at=(now - timedelta(hours=3)).isoformat(),
        max_age_hours=24.0,
    )
    st_fresh = check_fact_staleness(fresh_payload, now_utc=now)
    assert st_fresh["is_stale"] is False
    assert st_fresh["badge_fa"] == ""

    old_payload = attach_provenance(
        {"competition": "Premier League", "rows": []},
        provider="sqlite_cache",
        retrieved_at=(now - timedelta(hours=48)).isoformat(),
        max_age_hours=24.0,
    )
    st_old = check_fact_staleness(old_payload, now_utc=now)
    assert st_old["is_stale"] is True
    assert st_old["badge_fa"] == STALE_BADGE_FA

    # بدون provenance => stale
    assert check_fact_staleness({"rows": []}, now_utc=now)["is_stale"] is True


def test_v880_irib_conductor_no_hardcoded_verify_false_and_ruff_expanded():
    irib_src = (ROOT / "src" / "xgpedia" / "providers" / "irib_conductor.py").read_text(encoding="utf-8")
    assert "verify=False" not in irib_src, "Hardcoded verify=False must be removed from irib_conductor.py"
    assert (ROOT / "config" / "certs" / "irib_ca_bundle.pem").exists()

    pp = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    ci = (ROOT / ".github" / "workflows" / "pr_ci.yml").read_text(encoding="utf-8")
    assert "F401" in pp and "F601" in pp
    assert "F401" in ci and "F601" in ci
