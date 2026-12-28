# XGPedia v0.99.23 — فاز ۸، بخش ۳

حافظه‌ای نداری؛ منبع حقیقت فایل پیوست است.

## قواعد
- بلافاصله شروع کن؛ خودت تصمیم بگیر و در docs/decisions.md ثبت کن. فقط تصمیم حیاتی (حذف داده، اسکیما، هزینه، خروجی عمومی برگشت‌ناپذیر) را بپرس.
- توکن محدود است: تسک کوچک، خواندن هدفمند (کل decisions.md و طرح را نخوان)، جواب کوتاه و فارسی.
- هر پاسخ فقط یک بخش؛ پایانش zip تغییرات + handoff + همین پرامپت به‌روز، سپس توقف. هر تسک یک کامیت.

## پیوست
XGPedia_v0.99.23_phase8_part2_handoff.zip + طرح جامع (`XGPedia_Implementation_Handover.md`؛ برای ماتریس لازم است، در zip نیست).

## وضعیت
فازهای ۱–۷ و G1–G7 بسته (D178). فاز ۸ بخش‌های ۱، ۱ب و ۲ انجام شد (D180–D186). برنامه: docs/PHASE8_PLAN_FA.md.
ویندوز: 1608 passed (رفع D183 تأیید شد). سندباکس (3.12): 1557 passed و 51 skipped؛ ruff، check_layers، check_doc_links سبز.
visual-qa در سندباکس 0/7 است (فونت Vazirmatn در zip نیست).

## کار این بخش (۳)
ماتریس ردیابی (الف): وضعیت نهایی همهٔ تسک‌های backlog؛ هر تسک یک disposition راستی‌آزمایی‌شده با ارجاع (کد، تست یا D-رکورد).
- فقط بخش backlog طرح را بخوان؛ خروجی: سند جدید در docs/.
- یافته‌های باز بخش ۲: بکاپ روزانهٔ خودکار نیست (D185)؛ `data-chains` می‌گوید ۲۳ کارت و `capability-report` ۲۶ (D186).
- پس از هر تغییر سند: `python tools/check_doc_links.py` ؛ پس از تغییر CLI: `python tools/gen_cli_reference.py --write`

## محیط
pip از requirements.lock (در بخش ۱ب شبکه بود؛ اگر نبود و کل تست‌ها اجرا نشد صریح بگو). Playwright بیلد 1260: symlink از /opt/pw-browsers (chromium و headless_shell 1243→1260، ffmpeg 1011→1013) و PLAYWRIGHT_BROWSERS_PATH.
مالک: ویندوز، PowerShell 5.1 («;»)، Python 3.14: python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa

## قوانین محصول
فقط فوتبال؛ null ≠ 0 و هرگز عدد ساختگی؛ رندر ۱۰۰٪ آفلاین؛ صفر import requests؛ استودیو جام جهانی ۲۰۲۶ حذف شده؛ نام‌ها طبق دایرةالمعارف فارسی. امضای عمومی، اسکیما و خروجی کارت‌ها بی‌دلیل تغییر نکند.

## معوق (خارج از دامنه)
SEC-05/06، REL-10، D117، D116، DEBT-07، DATA-07؛ null≠0 و عدد ساختگی: players_rating (D171)، رادار مناظره/انتقال، دوئل AI، پارسر ESPN و football-data؛ post_id در خطای کارت ماژولار؛ D78.
