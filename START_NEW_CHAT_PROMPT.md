# XGPedia v0.99.23 — فاز ۸، بخش ۵

حافظه‌ای نداری؛ منبع حقیقت فایل پیوست است.

## قواعد
- بلافاصله شروع کن؛ خودت تصمیم بگیر و در docs/decisions.md ثبت کن. فقط تصمیم حیاتی (حذف داده، اسکیما، هزینه، خروجی عمومی برگشت‌ناپذیر) را بپرس.
- توکن محدود است: تسک کوچک، خواندن هدفمند (کل decisions.md و طرح را نخوان)، جواب کوتاه و فارسی.
- هر پاسخ فقط یک بخش؛ پایانش zip تغییرات + handoff + همین پرامپت به‌روز، سپس توقف. هر تسک یک کامیت.

## پیوست
XGPedia_v0.99.23_phase8_part4_handoff.zip. طرح (`XGPedia_Stage_Two_Synthesis_Ranking_and_Master_Plan.docx`) برای کارت‌های Phase 8 و G8 مفید است.

## وضعیت
فازهای ۱–۷ بسته (G4 با فرض D119؛ برای G5 ثبت صریح نیست). فاز ۸ بخش‌های ۱، ۱ب، ۲، ۳ و ۴ انجام شد (D180–D189). برنامه: docs/PHASE8_PLAN_FA.md.
ویندوز (آخرین اجرای مالک، پیش از بخش ۳): 1608 passed؛ انتظار پس از آن 1609. سندباکس (3.12، بخش ۳): 1558 passed و 51 skipped. در بخش ۴ (فقط سند) pytest اجرا نشد؛ check_layers و check_doc_links سبز.
visual-qa در سندباکس 0/7 است (فونت Vazirmatn در zip نیست).

## کار این بخش (۵)
اعتبارسنجی نهایی در یک گزارش در docs/: مجموعهٔ تست، harness خروجی، restore drill، چک‌لیست امنیتی؛ بستن G8. از checkout تمیز (بخشی با اجرای مالک).
- ابتدا `docs/TRACEABILITY_B_FA.md` بخش ۵ (موارد باز) را بخوان.
- از مالک بپرس: حذف‌های موقت U8 قطعی شوند؟
- پس از هر تغییر سند: `python tools/check_doc_links.py` ؛ پس از تغییر CLI: `python tools/gen_cli_reference.py --write`

## محیط
pip از requirements.lock (در بخش ۱ب شبکه بود؛ اگر نبود و کل تست‌ها اجرا نشد صریح بگو). Playwright بیلد 1260: symlink از /opt/pw-browsers (chromium و headless_shell 1243→1260، ffmpeg 1011→1013) و PLAYWRIGHT_BROWSERS_PATH.
مالک: ویندوز، PowerShell 5.1 («;»)، Python 3.14: python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa

## قوانین محصول
فقط فوتبال؛ null ≠ 0 و هرگز عدد ساختگی؛ رندر ۱۰۰٪ آفلاین؛ صفر import requests؛ استودیو جام جهانی ۲۰۲۶ حذف شده؛ نام‌ها طبق دایرةالمعارف فارسی. امضای عمومی، اسکیما و خروجی کارت‌ها بی‌دلیل تغییر نکند.

## معوق (خارج از دامنه)
SEC-05/06، REL-10، D117، D116، DEBT-07؛ null≠0 و عدد ساختگی: players_rating (D171)، رادار مناظره/انتقال، دوئل AI، پارسر ESPN و football-data؛ post_id در خطای کارت ماژولار؛ D78.
موارد باز بخش ۳: بکاپ روزانهٔ خودکار (D185)؛ `BoundedTTLCache.update/setdefault` بدون انقضا؛ تطبیق «Man City» در `compute_openfootball_h2h`.
