"""تست‌های تله‌متری زنده و گزارش جامع ماژول‌ها، کپشن‌ها و اندپوینت‌ها (`v0.93.0`)."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.core.capability_telemetry import (
    build_capability_report,
    discover_capability_inventory,
    export_capability_report_json,
    format_capability_report_text,
    record_capability,
)


def test_v930_inventory_discovers_all_modules_captions_and_endpoints():
    inv = discover_capability_inventory()
    c = inv["counts"]
    assert c["card_families"] >= 26
    assert c["inner_modules"] >= 7
    assert c["caption_builders"] >= 10
    assert c["editorial_tones"] >= 4
    assert c["providers"] >= 50
    assert c["unique_endpoints"] >= 90


def test_v930_record_capability_persists_redacts_secrets_and_builds_report(tmp_path: Path):
    db = tmp_path / "telemetry_test.sqlite"
    record_capability("endpoint", "fpl:bootstrap", "live_ok", source="fpl_free", db_path=db)
    record_capability("endpoint", "fpl:bootstrap", "live_ok", source="fpl_free", db_path=db)
    record_capability(
        "endpoint",
        "odds:epl",
        "failed",
        error="HTTP 401 https://api.the-odds-api.com/?apiKey=SUPERSECRET12345",
        db_path=db,
    )
    record_capability("module", "pre_match", "live_ok", db_path=db)
    record_capability("module", "special_poster", "fallback", db_path=db)
    record_capability("caption", "studio_engine:build_card_caption", "live_ok", db_path=db)

    rep = build_capability_report(db_path=db)
    assert rep["summary"]["endpoint"]["live_ok"] == 1
    assert rep["summary"]["endpoint"]["failing"] == 1
    assert rep["summary"]["module"]["live_ok"] == 1
    assert rep["summary"]["module"]["fallback_only"] == 1
    assert rep["summary"]["caption"]["live_ok"] == 1

    # اطمینان از پاک‌سازی توکن در پیام خطای ذخیره‌شده
    ep_rows = {r["name"]: r for r in rep["telemetry"]["endpoint"]}
    assert "SUPERSECRET12345" not in ep_rows["odds:epl"]["last_error"]
    assert "***" in ep_rows["odds:epl"]["last_error"]

    txt = format_capability_report_text(rep)
    assert "گزارش جامع قابلیت‌ها" in txt
    assert "fpl:bootstrap" in txt
    assert "odds:epl" in txt

    out_json = export_capability_report_json(tmp_path / "cap_report.json", db_path=db)
    assert out_json.exists() and out_json.stat().st_size > 100


def test_v931_per_card_submodule_extraction_and_detail_report(tmp_path: Path):
    from src.xgpedia.core.capability_telemetry import (
        extract_rendered_card_modules,
        record_card_render_modules,
    )

    body = (
        '<section class="xm" data-mod="hero">Hero</section>'
        '<section class="xm"><div class="mh-title">رادار تاکتیکی</div></section>'
    )
    mods = extract_rendered_card_modules(body)
    assert mods == ["hero", "رادار تاکتیکی"]

    db = tmp_path / "cm.sqlite"
    recorded = record_card_render_modules("pre_match", body, is_sample=False, db_path=db)
    assert len(recorded) == 2
    rep = build_capability_report(db_path=db)
    assert rep["inventory_counts"]["card_submodules"] >= 35
    assert rep["summary"]["card_module"]["live_ok"] == 2
    txt = format_capability_report_text(rep, detail=True)
    assert "زیرماژول‌های داخلی هر ۲۶ کارت" in txt
    assert "تفکیک تک‌تک زیرماژول‌ها" in txt
