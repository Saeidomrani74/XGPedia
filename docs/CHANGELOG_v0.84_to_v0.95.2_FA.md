# تاریخچهٔ دقیق تغییرات و دستاوردهای چت (`v0.84.0` تا `v0.95.2`)

این سند خلاصهٔ مو‌به‌موی تمام کارهای انجام‌شده، تست‌شده و تأییدشده روی ویندوز در چت قبلی است تا در چت جدید هیچ جزئیات، تصمیم یا باگِ رفع‌شده‌ای فراموش نشود.

## ۱. یکپارچه‌سازی کامل دیزاین‌سیستم و ۲۶ کارت مرجع (`v0.84.0` – `v0.86.0` و `v0.91.1`)
- تمام ۲۶ خانوادهٔ کارت روی `design_tokens.py` + `unified_shell.py` یکپارچه شدند (۱۲ تصمیم قفل‌شده).
- ابزار `tools/export_design_masters.py` ساخته شد و ۲۶ فایل HTML تعاملی آفلاین + `index.html` با فونت اشتراکی `_assets/fonts.css` تولید شدند (`26/26 compliant=True`).
- در `v0.91.1` مشکل هم‌پوشانی فوتر در همهٔ ۲۶ کارت با اصلاح `FOOTER_PADDING = "10px 44px 10px"` و `STAGE_PADDING` رفع و با `Visual QA 7/7` تأیید شد.

## ۲. هویت بصری، ۱٬۵۴۶ عکس بازیکن، زیربرندها و کارت ۲۶ام (`v0.86.2` – `v0.87.2`)
- **عکس‌های آفلاین بازیکنان روی ویندوز**: **۱٬۵۴۶ عکس آماده** (`۲۷۱/۲۷۱ = ۱۰۰٪` مرحلهٔ ۱ در ۷ لیگ + `۱٬۲۷۵` مرحلهٔ ۲ از FPL و ESPN برای لالیگا، سری آ، بوندس‌لیگا، لیگ ۱، UCL و UEL).
- **زیربرندهای SVG**: ۴ نسخه در `brand/logo/subbrands/` (`mono`, `light`, `iran`, `club-template`) + `brand_logos.py` + سوئیچ `subbrand`/`brand_mono` در `unified_shell.py`.
- **کارت ۲۶ام (`special_poster`)**: `special_poster_card.py` با ۵ حالت (`derby`, `final`, `matchday`, `big_win`, `record`) + `config/special_poster_presets.json`.
- رفع ایمپورت چرخه‌ای در `src/xgpedia/providers/xg_engine_fotmob.py` (ایمپورت `_to_float` از `xg_engine_common`).

## ۳. بستن ممیزی Review 4 و سخت‌سازی اعتبارسنجی (`v0.87.3` – `v0.88.2` و `v0.92.1`)
- گارد آفلاین سطح سوکت در `tests/conftest.py` (با مجازبودن loopback/AF_UNIX)، تابع `prune_raw_payloads` در `db.py`، یکتاسازی `nickname_fa` در `glossary_fa.json` و مستندسازی ۴۶ باشگاه بدون `fdo_id`.
- سخت‌سازی `editorial/validate.py`: قفل پیوند ۱۰ شاخص به تیم (`numeric_binding`)، تفکیک `امید گل` از `goals`، مدیریت بندهای مقایسه‌ای حریف و جداسازی امن اعداد اعشاری.
- افزودن `core/provenance.py` (`attach_provenance`, `check_fact_staleness`) و حذف `verify=False` در `irib_conductor.py` (`config/certs/irib_ca_bundle.pem` + `ssl.create_default_context`).
- گسترش گیت `ruff` به `E9,F401,F601,F63,F7,F811,F82,F821,B023` (صفر خطا).
- ساخت هارنس آفلاین واقعی `aiogram` (`tests/test_d02_telegram_bot_harness.py` با کنترل طول `<= 64 bytes` برای تمام `callback_data`ها).

## ۴. روایت هوشمند، ویدیو/ریلز و لیگ برتر ایران (`v0.89.0` – `v0.91.0`)
- `v0.89.0`: افزودن `editorial/watchout.py` و ارتقای قلاب‌های ۷ لیگ در `editorial/narrative.py` + اتصال به `studio_engine.py`.
- `v0.90.0`: افزودن `media/clip_cover_and_slideshow.py` (کاور، واترمارک FFmpeg و اسلایدشوی خودکار برای `quote`/`debate`/`number_of_day`/`pre_match`) + اتصال به `video_pipeline.py`.
- `v0.91.0`: افزودن `config/iran_teams.json` (۱۸ تیم فصل ۲۶/۲۷ لیگ برتر خلیج فارس) و `providers/iran_pgpl.py` با مدل شفاف `Proxy xG (برآورد بومی — غیراپتا)`، پارسر جدول ESPN `irn.1` و تطبیق پخش زندهٔ IRIB.

## ۵. گالری زنده Mini App در تلگرام (`v0.92.0` – `v0.92.1`)
- ساخت `publishers/gallery_server.py` + دستور `python run.py gallery` + دستور `/gallery` و دکمهٔ `WebAppInfo` در `telegram_bot.py`.
- ارتقای `tools/design_master_showcase.py` با Auto-Fit موبایل، Pan، Zoom، Pinch-to-Zoom و `Telegram.WebApp.expand()`.
- تست زنده توسط مالک روی تلگرام با `cloudflared tunnel --url http://127.0.0.1:8765` (موفقیت‌آمیز).

## ۶. تله‌متری زنده قابلیت‌ها و آمار زیرماژول‌ها (`v0.93.0` – `v0.93.1`)
- ساخت `core/capability_telemetry.py` (جدول SQLite `capability_telemetry` با پاک‌سازی توکن‌ها و قلاب خودکار در `api_health.py`، `unified_shell.py` و `studio_engine.py`).
- دستور `/capabilities` در تلگرام و `python run.py capability-report --detail` در CLI با آمار کامل:
  - **۲۶ خانواده کارت + ۷ ماژول داخلی + ۵۱ زیرماژول داخلی کارت‌ها**
  - **۱۰ سازنده کپشن + ۴ لحن تحریریه**
  - **۵۱ پرووایدر / ۱۰۶ اندپوینت یکتای خارجی**

## ۷. موتور روتین‌های خودکارسازی و اجرای زنده (`v0.94.0` – `v0.95.2`)
- `v0.94.0`: ایجاد `config/automation_routines.json` (۳۲ روتین با پوشش ۲۶/۲۶ کارت در ۴ افق روزانه، هفتگی با ۴ الگو، ماهانه با ۳ حالت، و رویدادمحور) + `core/routine_manager.py` (CRUD کامل در SQLite) + `publishers/routine_bot_ui.py` (پنل کامل `/routines` در تلگرام).
- `v0.95.0`: ایجاد `core/routine_runner.py` (ارزیابی ساعت تهران + بازی‌های روز + یکتاسازی در `routine_runs` + تیک ۶۰ ثانیه‌ای در `_scheduler_loop(bot)` + CLI `--plan-today`/`--tick`/`--run-now`/`--engine`).
- `v0.95.1`: اتصال ساخت واقعی کارت PNG + کپشن (`generate_routine_post_async`) برای همهٔ ۲۶ کارت و ارسال پیش‌نمایش همراه با دکمهٔ **«✅ انتشار فوری در کانال»** (یا انتشار خودکار در صورت فعال‌بودن `auto_publish`).
- `v0.95.2`: رفع خطای خواندن آبجکت `TodayMatchInfo` در زمان‌بند (`_mget` + پشتیبانی از `HH:MM` تهران و نام فارسی تیم‌ها).
