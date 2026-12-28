"""D187 — شمارش کارت در راهنمای زنجیرهٔ منابع با رجیستری برابر است."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_source_chain_doc_card_count_matches_registry():
    cards = json.loads((ROOT / "config/data_source_chains.json").read_text(encoding="utf-8"))["cards"]
    n = str(len(cards)).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
    doc = (ROOT / "docs/DATA_SOURCE_CHAINS_FA.md").read_text(encoding="utf-8")
    assert f"**{n} کارت**" in doc
    assert f"هر {n} کارت" in doc
