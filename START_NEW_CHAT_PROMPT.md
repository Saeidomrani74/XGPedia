# XGPedia v0.99.23 — پس از D231

حافظه‌ای نداری؛ منبع حقیقت فایل پیوست است.

## قواعد
- بلافاصله شروع کن؛ خودت تصمیم بگیر و در docs/decisions.md ثبت کن. فقط تصمیم حیاتی (حذف داده، اسکیما، هزینه، خروجی عمومی برگشت‌ناپذیر) را بپرس.
- توکن محدود است: تسک کوچک، خواندن هدفمند (کل decisions.md را نخوان)، جواب کوتاه و فارسی.
- هر پاسخ فقط یک بخش؛ پایانش zip تغییرات + handoff + همین پرامپت به‌روز، سپس توقف. هر تسک یک کامیت.

## پیوست
handoff تازه از مخزن مالک (`build_handoff_zip.bat`) پس از `git am` پچ D231.
اول بررسی کن ردیف `| D231 |` در docs/decisions.md هست و `tests/test_d231_post_without_completed_is_not_a_result.py` وجود دارد؛ اگر نه، بگو و متوقف شو. «انجام شد» را فقط وقتی باور کن که در فایل‌ها دیده شود.

## وضعیت
D193 تا D231 تمام شد. سیاهه: docs/NULL_ZERO_INVENTORY_FA.md.
انتظار ویندوز: 1796 passed، ruff و لایه‌ها سبز، visual-qa 7/7.

## کار این بخش
اگر مالک کار دیگری ننوشته:
1. سیاهه §۱۵ (مورد باز): در `parse_espn_finished_24h_matches` برچسب بازیِ تمام‌شده با پنالتی احتمالاً «FT» یا `FT-PEN` بریده می‌شود. اول شکل `status.type` (`name`/`shortDetail`) را از payload یا fixture واقعی تأیید کن، بعد بازتولید و اصلاح.

هر اصلاح تست قرمز→سبز دارد. تغییر عمدی ظاهر کارت: `python tools/card_html_pins.py --write` و ثبت در decisions.md؛ مرجع پیکسلی محلی مالک است و در handoff نیست، پس در تحویل بنویس مالک `python tools/pixel_gate.py --write` بزند. تغییر snapshot: `XGP_WRITE_ARCH01=1` (یا `XGP_WRITE_ARCH04=1`) فقط پس از اثبات علت. ماژول‌های providers از editorial تازه import نکنند. تحویل: `git format-patch --stdout` به شکل mbox برای `git am`. zip فقط mbox و handoff داشته باشد.

## محیط
pip از requirements.lock. Playwright: symlink از /opt/pw-browsers (chromium و headless_shell 1243→1260، ffmpeg 1011→1013) و PLAYWRIGHT_BROWSERS_PATH. فونت برند در handoff نیست؛ visual-qa اینجا 0/7 می‌شود (روی مبنا هم). pytest را در ۴ دسته اجرا کن. پیوست .git ندارد؛ یک کامیت مبنا بساز.
مالک: ویندوز، PowerShell 5.1 («;»)، Python 3.14: python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
پس از تغییر سند: `python tools/check_doc_links.py` ؛ پس از تغییر CLI: `python tools/gen_cli_reference.py --write`

## قوانین محصول
فقط فوتبال؛ null ≠ 0 و هرگز عدد ساختگی؛ رندر ۱۰۰٪ آفلاین؛ صفر import requests؛ استودیو جام جهانی ۲۰۲۶ حذف شده؛ نام‌ها طبق دایرةالمعارف فارسی. امضای عمومی، اسکیما و خروجی کارت‌ها بی‌دلیل تغییر نکند.

## معوق (خارج از دامنه)
SEC-05/06، REL-10، D117، D116، DEBT-06/07، PERF-10، D78، U11 (D191)؛ post_id در خطای کارت ماژولار؛ بکاپ روزانهٔ خودکار (D185)؛ `BoundedTTLCache.update/setdefault` بدون انقضا.
