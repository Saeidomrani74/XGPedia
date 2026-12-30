"""D246: خبر RSS «گزارش رسمی» نیست؛ حکم و برچسب پیش‌فرض ندارد (سیاهه §۲۴)."""
from src.xgpedia.providers import injury_free as inj


def test_rss_alert_gets_no_default_verdict(monkeypatch):
    xml = b"<rss><channel><item><title>Striker hamstring injury</title></item></channel></rss>"
    monkeypatch.setattr(inj, "_http_get_bytes", lambda url, timeout=0: xml)
    item = inj.fetch_injury_rss_alerts(limit=1)[0]
    assert inj.enrich_injury_item(item, fetch_network=False)["verdict"] is None


def test_fpl_item_keeps_default_verdict():
    item = {"id": "fpl_inj_1", "source": "FPL", "player": {"name": "الف"}, "injury": {"diagnosis": "ضربدیدگی"}}
    assert inj.enrich_injury_item(item, fetch_network=False)["verdict"]["tag"] == "گزارش رسمی FPL"
