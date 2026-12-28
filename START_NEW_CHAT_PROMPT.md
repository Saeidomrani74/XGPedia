# XGPedia v0.99.23 — پس از Stage Two، بخش ۱: حذف عدد ساختگی

حافظه‌ای نداری؛ منبع حقیقت فایل پیوست است.

## قواعد
- بلافاصله شروع کن؛ خودت تصمیم بگیر و در docs/decisions.md ثبت کن. فقط تصمیم حیاتی (حذف داده، اسکیما، هزینه، خروجی عمومی برگشت‌ناپذیر) را بپرس.
- توکن محدود است: تسک کوچک، خواندن هدفمند (کل decisions.md را نخوان)، جواب کوتاه و فارسی.
- هر پاسخ فقط یک بخش؛ پایانش zip تغییرات + handoff + همین پرامپت به‌روز، سپس توقف. هر تسک یک کامیت.

## پیوست
XGPedia_v0.99.23_phase8_part5_handoff.zip

## وضعیت
Stage Two تمام شد؛ G8 بسته (D190–D192). گزارش و موارد باز: docs/FINAL_VALIDATION_FA.md.
ویندوز (مالک، `8489a1f`): 1609 passed، visual-qa 7/7، CI سبز. سندباکس (3.12): 1558 passed، 51 skipped (دارایی غایب).

## کار این بخش
موارد `null≠0` و عدد ساختگی را سیاهه کن و اولی را اصلاح کن: `players_rating` (D171). سپس به‌ترتیب رادار مناظره/انتقال، دوئل AI، پارسر ESPN و football-data (هر کدام بخش جدا در صورت نیاز). هر اصلاح تست قرمز→سبز دارد. تغییر عمدی ظاهر کارت: `python tools/card_html_pins.py --write` و ثبت در decisions.md.

## محیط
pip از requirements.lock. Playwright بیلد 1260: symlink از /opt/pw-browsers (chromium و headless_shell 1243→1260، ffmpeg 1011→1013) و PLAYWRIGHT_BROWSERS_PATH.
مالک: ویندوز، PowerShell 5.1 («;»)، Python 3.14: python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
پس از تغییر سند: `python tools/check_doc_links.py` ؛ پس از تغییر CLI: `python tools/gen_cli_reference.py --write`

## قوانین محصول
فقط فوتبال؛ null ≠ 0 و هرگز عدد ساختگی؛ رندر ۱۰۰٪ آفلاین؛ صفر import requests؛ استودیو جام جهانی ۲۰۲۶ حذف شده؛ نام‌ها طبق دایرةالمعارف فارسی. امضای عمومی، اسکیما و خروجی کارت‌ها بی‌دلیل تغییر نکند.

## معوق (خارج از دامنه)
SEC-05/06، REL-10، D117، D116، DEBT-06/07، PERF-10، D78، U11 (D191)؛ post_id در خطای کارت ماژولار؛ بکاپ روزانهٔ خودکار (D185)؛ `BoundedTTLCache.update/setdefault` بدون انقضا؛ تطبیق «Man City» در `compute_openfootball_h2h`.
