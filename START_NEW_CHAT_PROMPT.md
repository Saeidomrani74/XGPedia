# XGPedia v0.99.23 — پس از Stage Two، بخش ۴: انتقال

حافظه‌ای نداری؛ منبع حقیقت فایل پیوست است.

## قواعد
- بلافاصله شروع کن؛ خودت تصمیم بگیر و در docs/decisions.md ثبت کن. فقط تصمیم حیاتی (حذف داده، اسکیما، هزینه، خروجی عمومی برگشت‌ناپذیر) را بپرس.
- توکن محدود است: تسک کوچک، خواندن هدفمند (کل decisions.md را نخوان)، جواب کوتاه و فارسی.
- هر پاسخ فقط یک بخش؛ پایانش zip تغییرات + handoff + همین پرامپت به‌روز، سپس توقف. هر تسک یک کامیت.

## پیوست
handoff تازه از مخزن مالک (`build_handoff_zip.bat`) پس از `git am` پچ D202.
اول بررسی کن ردیف `| D202 |` در docs/decisions.md هست و `tests/test_d202_check_env_font_hint.py` وجود دارد؛ اگر نه، بگو و متوقف شو. «انجام شد» را فقط وقتی باور کن که در فایل‌ها دیده شود.

## وضعیت
D193 تا D202 تمام شد (D200: بدون `voteA` نوار مناظره کشیده نمی‌شود؛ D201: `check_env.py` نبود raqm را هشدار می‌دهد؛ سیستم مالک با نصب FriBiDi `raqm=True`؛ D202: راهنمای فونت فقط هنگام نبود فونت). سیاهه: docs/NULL_ZERO_INVENTORY_FA.md.
سندباکس (3.12): 1591 passed، 51 skipped؛ ruff و check_layers سبز. انتظار ویندوز: 1642 passed (آخرین اجرای مالک پیش از D202: 1640).

## کار این بخش
سیاهه §۳ انتقال. سپس در پاسخ‌های جدا: §۴ دوئل AI، §۵ ESPN و football-data.
هر اصلاح تست قرمز→سبز دارد. تغییر عمدی ظاهر کارت: `python tools/card_html_pins.py --write` و ثبت در decisions.md. تغییر snapshot: `XGP_WRITE_ARCH01=1` فقط پس از اثبات علت. تحویل: `git format-patch --stdout` به شکل mbox برای `git am`. zip فقط mbox و handoff داشته باشد (کپی مخزن در آن نباشد).

## محیط
pip از requirements.lock. Playwright: symlink از /opt/pw-browsers (chromium و headless_shell 1243→1260، ffmpeg 1011→1013) و PLAYWRIGHT_BROWSERS_PATH.
مالک: ویندوز، PowerShell 5.1 («;»)، Python 3.14: python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
پس از تغییر سند: `python tools/check_doc_links.py` ؛ پس از تغییر CLI: `python tools/gen_cli_reference.py --write`

## قوانین محصول
فقط فوتبال؛ null ≠ 0 و هرگز عدد ساختگی؛ رندر ۱۰۰٪ آفلاین؛ صفر import requests؛ استودیو جام جهانی ۲۰۲۶ حذف شده؛ نام‌ها طبق دایرةالمعارف فارسی. امضای عمومی، اسکیما و خروجی کارت‌ها بی‌دلیل تغییر نکند.

## معوق (خارج از دامنه)
SEC-05/06، REL-10، D117، D116، DEBT-06/07، PERF-10، D78، U11 (D191)؛ post_id در خطای کارت ماژولار؛ بکاپ روزانهٔ خودکار (D185)؛ `BoundedTTLCache.update/setdefault` بدون انقضا؛ تطبیق «Man City» در `compute_openfootball_h2h`.
