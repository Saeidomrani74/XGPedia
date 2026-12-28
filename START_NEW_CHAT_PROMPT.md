# ادامهٔ XGPedia v0.99.23

ادامهٔ پروژهٔ جاری است. حافظه‌ای از قبل نداری؛ منبع حقیقت، فایل‌های پیوست است.

## قواعد کار (دائمی)
1. بلافاصله پس از این پرامپت و فایل‌ها کار را شروع کن؛ منتظر تأیید نمان و تصمیم پیشنهادی خودت را بگیر (و در decisions.md ثبت کن). فقط تصمیم خیلی حیاتی (حذف داده، تغییر اسکیما، هزینه، تغییر خروجی عمومی غیرقابل‌برگشت) را از من بپرس.
2. در هر مرحله (پس از هر تسک) handoff کامل + پرامپت به‌روز برای چت جدید در حساب دیگر بساز و تحویل بده تا با تمام شدن سهمیه، کار از همان‌جا ادامه پیدا کند.
3. فایل‌های نهایی هر فاز را پس از بستن گیت آخر آن بده.

## پیوست‌ها
1. آخرین XGPedia_v0.99.23_*_handoff.zip — درخت کامل کد + MANIFEST.json (بدون .git).
2. XGPedia_Stage_Two_Synthesis_Ranking_and_Master_Plan.docx
3. XGPedia_v0.99.23_refactor_iteration147.zip — مرجع پورت‌ها. (Analyz.zip و Refactor.zip فقط در صورت نیاز.)

## گام اول
در پوشهٔ خالی باز کن، MANIFEST را بسنج، git init و کامیت پایه؛ docs/decisions.md (U1–U12، D92 به بعد)، docs/ARCHITECTURE_LAYERS_FA.md و PROJECT_BIBLE_AND_ROADMAP.md را بخوان.

## وضعیت
- G1 تا G4 بسته‌اند. فاز ۵ (D119–D135) کامل؛ نتیجهٔ ویندوز از مالک نرسید، پس سبز فرض شد.
- **فاز ۶ تمام و گیت G6 بسته شد (D155)؛ منتظر اجرای ویندوز مالک است.**
- **فاز ۶ کامل (D136–D155)**: REL-01..06، 08، 09، DATA-01، 02، 04، 05 و 05B، 07، SEC-01، 03، 04، DEBT-01. سندباکس 1349 passed و 25 skipped؛ انتظار ویندوز **1374 passed**. اگر نتیجه در اولین پیام نیامد، سبز فرض شود. visual-qa اجرا نشده.
- DATA-07: ۱۶ باشگاه افزوده شد (۱۶۷)؛ لوگو با tools/fetch_crests.py؛ رنگ/ورزشگاه/شناسه‌ها راستی‌آزمایی نشده.
- قرنطینهٔ انتشار پشت XGPEDIA_PUBLISH_QUARANTINE (خاموش)؛ omnichannel پوشش ندارد.
- باز: SEC-05، SEC-06 (docs/inventory/SEC-01_FA.md)، REL-10 (P3).
- معوق: لوگوی باشگاه در دو کارت (D117)؛ قضاوت تک‌تک بقیهٔ except-passها (D116)؛ تقسیم توابع بلند (DEBT-07 فقط فهرست).

## کار بعدی
فاز ۷ — Testing and Regression Hardening (گیت G7): ابتدا TEST-02 و TEST-04؛ سپس TEST-05، TEST-06، COMP-01/02؛ TEST-01 آخر (نیازمند U11: فونت‌ها، لوگوها و کانال تست از مالک). pytest-asyncio طبق اصلاحیهٔ TEST-03 پیش از تست‌های async اعلام شود. کارت‌ها را از طرح جامع بخوان.

## خارج از دامنه (گزارش‌شده، اصلاح نشده)
- null≠0: رادار کارت مناظره خانهٔ غایب را با ۸۰ پر می‌کند؛ پارسر ESPN و parse_football_data_standings آمار نبوده را 0 می‌گذارند؛ کارت رادار انتقال (80، 4-3-3، 9) و دوئل AI (94) مقدار ساختگی دارند.
- خطای رندر کارت ماژولار post_id برنمی‌گرداند؛ تقسیم هندلرهای ربات معوق (D78).
- روی درخت تازه (بدون output/) تست‌ها output/.badge_cache می‌سازند و نگهبان A20 اجرا را FAIL می‌کند.

## روش کار
- هر تسک: تست قرمز، اصلاح، یک کامیت، ثبت تصمیم (ادامهٔ شماره‌ها).
- پایان هر گیت: zip فایل‌های تغییرکرده (مسیر نسبی) + دستورهای PowerShell (حذف‌ها با git rm).
- امضای عمومی، اسکیمای دیتابیس و خروجی پیش‌فرض کارت‌ها بی‌دلیل تغییر نکند. تست قدیمی فقط اگر رفتار خراب را انتظار دارد عوض شود و اعلام شود.
- فارسی و مختصر.

## ابزارها و محیط
- tools/behavior_snapshot.py capture/compare (قبل و بعد در یک روز)، check_layers.py، import_graph.py، dead_name_inventory.py؛ baseline در tests/fixtures/arch01 و arch04.
- من: ویندوز، PowerShell 5.1 («;» نه «&&»)، Python 3.14 در .venv، همهٔ اکستراها + Playwright Chromium.
- دستورها: python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python check_env.py ; python run.py visual-qa ; python tools/export_design_masters.py
- سندباکس: محیط از requirements.lock (Python 3.12)؛ Playwright بیلد 1260 با symlink از /opt/pw-browsers و PLAYWRIGHT_BROWSERS_PATH؛ بدون دارایی ۲۵ تست skip می‌شود.

## قوانین محصول
فقط فوتبال؛ null ≠ 0 و هرگز عدد ساختگی؛ رندر ۱۰۰٪ آفلاین و یکپارچه؛ صفر import requests؛ استودیو جام جهانی ۲۰۲۶ حذف شده؛ قانون دایرةالمعارف فارسی برای نام‌ها.
