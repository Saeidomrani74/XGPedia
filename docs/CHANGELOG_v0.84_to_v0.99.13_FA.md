# تاریخچهٔ دقیق تغییرات و دستاوردها (`v0.84.0` تا `v0.99.13`)

این سند خلاصهٔ مو‌به‌موی تمام کارهای انجام‌شده، تست‌شده و تأییدشده روی ویندوز تا نسخهٔ **`v0.99.8`** است تا در چت جدید هیچ جزئیات، تصمیم یا باگِ رفع‌شده‌ای فراموش نشود.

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

## ۸. پایشگر زندهٔ دود ۲۶ کارت، رفع ۹ باگ واقعی و رسیدن به ۲۶/۲۶ `live_ok` (`v0.95.3` – `v0.95.7`)
- **`v0.95.3` — ساخت `Routine Dry-Run & Live Smoke Suite` (فاز ۹ گام ۱ / پیشنهاد ۱۹)**:
  - ایجاد `src/xgpedia/core/routine_smoke_suite.py` (انتخاب ۱ روتین نماینده برای هر ۲۶ خانوادهٔ کارت، اجرای زنده با سقف زمان کنترل‌شده و حالت سریع آفلاین `dry_run`، پاک‌سازی توکن‌ها در خطاها با `redact_secrets`، تفاضل تله‌متری اندپوینت‌های `failed`/`fallback` پیش و پس از اجرا، ثبت مستقیم در `capability_telemetry`، ذخیرهٔ `data/routine_smoke_report.json` و به‌روزرسانی `data/capability_report.json` بدون تداخل `run_key` با روتین‌های روزانه).
  - افزودن آرگومان‌های `--smoke-test`، `--smoke-dry-run`، `--cards`، `--timeout` و `--sync-first` به دستور `run.py routines` + ۳ تست آفلاین در `tests/test_v953_routine_smoke_suite.py`.
  - اولین اجرای زنده روی ویندوز (۲۶ کارت): **۱۹/۲۶ `live_ok`** و کشف ۷ خطای واقعی در `form_power`، `h2h_teams`، `live_ticker`، `on_this_day`، `post_match`، `pre_match` و `this_or_that`.
- **`v0.95.4` — رفع هم‌زمان ۷ خطای کشف‌شده در اولین Smoke Test**:
  - `render/card_kit/form_power_card.py` و `live_ticker_card.py`: افزودن پارامتر `modules` به‌عنوان alias برای `custom_modules` (رفع `TypeError: got an unexpected keyword argument 'modules'`).
  - `core/routine_runner.py`: افزودن کلیدهای `"today"` و `"archive"` به `_pick_first_item` و `execute_routine_slot` (رفع خطای `on_this_day`) + مستثنی‌کردن `"smoke_test"`، `"smoke_dry_run"`، `"monthly"` و `"event"` از `fixture_id` (رفع `KeyError: fixture smoke_test not found`).
  - `providers/this_or_that_free.py`: افزودن `_mget` در `build_today_match_debates` برای پشتیبانی از آبجکت‌های dataclass `TodayMatchInfo` (رفع `AttributeError: 'TodayMatchInfo' object has no attribute 'get'`).
  - `providers/pl_picker_free.py` و `h2h_teams_free.py`: افزودن کش حافظه‌ای مثبت (۳۰ دقیقه) و منفی (۵ دقیقه) روی `_fetch_understat_epl_season_dates` و `_fetch_fd_couk_e0_season` + محدودکردن جفت‌های هوشمند PL به ۶ مورد (رفع تایماوت ۱۲۰ ثانیه‌ای `h2h_teams` → `live_ok` در `64.4s`).
  - ۴ تست رگرسیون در `tests/test_v954_smoke_fixes.py`. نتیجهٔ اجرای زنده: **۲۴/۲۶ `live_ok`** + ۱ فالبک (`form_power`) + ۱ خطا (`post_match`).
- **`v0.95.5` — رفع `ImportError` پنهان `form_power` و گسترش بازهٔ `post_match`**:
  - `providers/form_power_free.py`: اصلاح تایپوی ایمپورت `fetch_live_standings_items` به `fetch_live_standings` (که قبلاً در `except Exception` بلعیده می‌شد و همیشه روی پریست می‌افتاد).
  - `core/routine_runner.py`: گسترش پله‌ای بازهٔ جستجوی بازی‌های پایان‌یافته برای `post_match` (`24h -> 168h -> 720h`).
  - ۲ تست رگرسیون در `tests/test_v955_postmatch_formpower_fixes.py`.
- **`v0.95.6` — فرم واقعی SQLite + FPL برای `form_power` و تایماوت ۱۸۰ ثانیه‌ای**:
  - `providers/form_power_free.py`: افزودن `_load_db_last5_form_map()` (استخراج فرم واقعی ۵ بازی اخیر از نتایج ثبت‌شده در SQLite محلی) + fallback زنده به `fetch_fpl_premier_league_standings` هنگامی که Football-Data/ESPN فیلد `form` را خالی برمی‌گرداند (با حفظ کامل `null ≠ 0`). نتیجه: `form_power` به **`live_ok` در `45.6s`** رسید (۲۵/۲۶).
  - `core/routine_smoke_suite.py` و `run.py`: افزایش تایماوت پیش‌فرض هر کارت از ۱۲۰ به ۱۸۰ ثانیه + ۲ تست در `tests/test_v956_form_power_live_and_timeout.py`.
- **`v0.95.7` — رفع باگ ریشه‌ای `post_match` و ثبت ۲۶/۲۶ `live_ok` (۱۰۰٪)**:
  - `core/routine_runner.py`: اصلاح ارسال `post_type="post_match"` به جای `"recap"` به `generate_match_post_async` (پیش‌تر باعث ساخت فکت پیش‌ازبازی و حلقهٔ بازتلاش validator تا تایماوت ۱۲۰s می‌شد).
  - `today_workflow.py`: افزودن نگاشت دفاعی `recap -> post_match` و افزایش تایماوت داخلی `_step1_facts_and_draft` از ۱۲۰ به ۱۵۰ ثانیه.
  - تأیید زنده روی ویندوز: `post_match` در **`93.0s`** به **`live_ok`** رسید و آمار تله‌متری `/capabilities` به **`ماژول‌ها 26/33 زنده | ۰ فالبک | ۰ خطا`** تثبیت شد.
- **ترجیح جدید تثبیت‌شدهٔ مالک**: فایل‌های `.zip` پچ به‌صورت خودکار کپی/اکسترکت می‌شوند؛ دیگر نیازی به نوشتن دستور `Expand-Archive` در پیام‌های PowerShell نیست.

## ۹. ممیزی کامل Review 5، گیت کدی انتشار خودکار، `Match Tier` و سخت‌سازی زمان‌بند (`v0.95.8` – `v0.96.2`)
- **`v0.95.8` — بستن تمام موارد بحرانی (P0) ممیزی Review 5**:
  - ایجاد `core/auto_publish_guard.py`: اعمال سخت‌گیرانهٔ قانون بتای ۱۰۰ پست (حداقل ۱۰۰ پست تأییدشده، ۳۰ نمونه روی همان کارت، نرخ تأیید ≥۹۵٪، حد پایین Wilson ≥۰٫۹۰ و محدودیت فاز اول به ۴ کارت تماماً داده‌محور: `standings`، `matchday_results`، `top_scorers`، `form_power`) در هر دو نقطه (`/routines` و زمان‌بند ربات).
  - سخت‌سازی `core/routine_runner.py`: پشتیبانی از `HT`/`FT` و مسابقات پس از نیمه‌شب، تعویق هوشمند `RoutineDeferred` برای بازی‌های تمام‌نشده، ثبت خطا و ضدتوفان بازتلاش، پشتیبانی `weekly:tue,wed,thu`، `repeat_rule` fail-closed، `--tick` ایمن بدون مصرف `run_key`، `html.escape`، `prune_old_routine_runs`، بهداشت `build_handoff_zip.bat` و خارج‌کردن `data/ig_session.json` از Git.
- **`v0.95.9` — بستن موارد P1 ممیزی Review 5**:
  - سخت‌سازی `null ≠ 0` (مخفی‌سازی ترکیب/آمادگی ناموجود در `lineup_injuries_card.py`، `minute=None` در `xg_engine`).
  - اتصال سازندهٔ واقعی `special_poster`، قلاب `api_health.record_failure` و `iran_pgpl`، رفع دوبارشماری و وضعیت `degraded` در `capability_telemetry`، قفل فایل و `0o600` در `x_oauth.py`، پشتیبانی `HEAD` و هدرهای امن در `gallery_server.py`، `WAL`/`busy_timeout`، حذف هر ۲۷ لیترال هاردکد `26/27` فصل، اصلاح غلط املایی `کریستال پالاس`، رفع `SyntaxWarning`های `\d` و ایندکس O(1) در `canonical_team_name()`.
- **`v0.96.0` — ضدتکرار محتوا، قفل `target_ref` و فاز ۹ گام ۲ (`core/match_tier.py`)**:
  - رفع `F821` در `config.py`، جدول `routine_content_used` با هش SHA-256، قفل `target_ref` روی کارت‌های مسابقه‌محور، و `core/match_tier.py` (طبقه‌بندی اهمیت بازی‌ها به Tier 1/2/3 + تشخیص خودکار `week_pattern` و `month_mode` از جدول `fixtures` با احترام به override دستی ادمین).
- **`v0.96.1` — هم‌ترازی ۱۴ تست قدیمی** (`STAGE_PADDING`، مسیرهای شخصی، رشته‌های نقشهٔ راه) و رسیدن به ۶۹۰ تست ۱۰۰٪ سبز روی ویندوز.
- **`v0.96.2` — سخت‌سازی نهایی Quick Wins**:
  - قفل اتمی `claim_routine_run`/`release_routine_claim` با lease ۱۵ دقیقه‌ای، صف غیرمسدودکنندهٔ زمان‌بند (`asyncio.Semaphore(2)`)، فیلتر مرکزی `SecretRedactingFilter` و `install_logging_redaction()`، دیتابیس جداگانهٔ `data/smoke_staging.sqlite` برای Smoke Test، حذف پیش‌فرض‌های باقی‌ماندهٔ `"Opta"` و پشتیبانی `ZoneInfo("Asia/Tehran")`.

## ۱۰. تکمیل کامل فاز ۹، بستهٔ بتای ۱۰۰ پست، پوستر زنده و لیگ برتر ایران (`v0.97.0` – `v0.97.3`)
- **`v0.97.0` — فاز ۹ گام ۳ (دیمن زندهٔ `EVENT:*` + قلاب یکپارچهٔ ۱۰۶ اندپوینت)**:
  - ایجاد `core/event_triggers.py`: دیمن پایش زندهٔ ۴ روتین رویدادمحور (`breaking_news`، `big_win_or_record`، `major_injury`، `transfer_confirmed`) با سقف ضداسپم، کول‌داون و نرمال‌ساز وضعیت مسابقه (`1H/HT/2H/FT/ET/PEN/POSTPONED/CANCELLED`).
  - ایجاد `core/endpoint_telemetry_hook.py`: قلاب یکپارچهٔ HTTP روی `urllib` و `httpx` برای ثبت خودکار کل ۱۰۶ اندپوینت در `/capabilities` بدون ویرایش ۵۱ پرووایدر.
- **`v0.97.1` — Beta-100 Ops Kit**:
  - فیلتر ضدپریست روی `EVENT:*`، ایجاد `core/daily_ops_digest.py` (`/digest`، `--digest` و ارسال خودکار شبانه ساعت ۲۳:۵۵–۲۳:۵۹) و خروج تمیز `close_browser_pool` در `routine_smoke_suite.py` برای رفع هشدار `BaseSubprocessTransport` پایتون ۳.۱۴.
- **`v0.97.2` — ادغام ۶ اصلاح ممیزی عمیق `v0.96.3`**:
  - کش DDL مبتنی بر inode، نگهداری صبحگاهی `d_morning_sync`، تک‌کوئری `_load_recent_used_hashes`، `_rt_inflight_keys` در زمان‌بند، رفع `/favicon.ico` (204) + حلقه deadline در `x_oauth.py`، پسوند `Z` و `busy_timeout` در `match_tier.py` و سانسور سراسری لاگ CLI در `run.py`.
- **`v0.97.3` — پوستر زندهٔ Tier 1، جدول لیگ برتر ایران در `/standings` و پاس‌دادن `tone`/`leagues`**:
  - ایجاد `providers/special_poster_live.py` برای ساخت زندهٔ پوستر ویژه (`is_sample=False`) از مهم‌ترین بازی Tier 1 امروز همراه با کنداکتور پخش شبکه سه/ورزش در `d_matchday_poster` و `w_euro_midweek_pack`.
  - اتصال جدول زندهٔ لیگ برتر خلیج فارس ایران (`PGPL` / `irn.1`) به `standings_free.py` (`/standings` و `w_standings_update`).
  - پاس‌دادن خودکار `tone` و فیلتر `leagues` در `routine_runner.py`.

## ۱۱. یکپارچه‌سازی بصری ۲۶ کارت، رفع باگ‌های تست زنده، پروفایل فوق‌فشرده و آماده‌سازی بتا (`v0.97.4` – `v0.98.2` → `v0.99.0`)
- **`v0.97.4` — رفع ایرادات UX و بصری تست زندهٔ ربات**:
  - رفع کرش `aiogram` v3 در `EditMessageCaption` هنگام رد/انتشار، افزودن دکمهٔ `🔄 تلاش مجدد تولید` روی خطاهای روتین، خط مورب واقعی + نواحی سبز/قرمز در `value_radar_card.py`، عکس آفلاین بازیکنان + لوگوی ۶۰px + زمین `920×820` + یکدستی `availability_pct` در `lineup_injuries`، نمایش ۸ ردیف در `matchweek_wrapup`، حذف برش `...` در لید `news_card.py` و گیت خلوص خط فارسی `persian_script` در `editorial/validate.py`.
- **`v0.97.5` و `v0.97.6` — یکپارچه‌سازی سراسری کپسول‌های قطعه‌قطعه و ۲۶ فایل HTML**:
  - کپسول قطعه‌قطعهٔ یکپارچه (`.xg-seg-bar` در `unified_shell.py` و اعمال روی کل کارت‌های مقایسه‌ای: `player_card`، `h2h_teams`، `live_ticker`، `this_or_that`، `injury_lab`، `matchweek_wrapup`، `shotmap_xg`).
  - تگ `VS` یکدست در `special_poster`، خط مورب شکسته + عکس با هالهٔ رنگ تیم در `value_radar`، اسکوربورد یکدست با `post_match` در `live_ticker`، `color-scheme: only dark` در `design_master_showcase.py`، و تثبیت **قانون دائمی یکپارچگی بصری روی کل ۲۶ کارت + `python tools/export_design_masters.py` (`26/26 compliant=True`)**.
- **`v0.97.7` — فارسی‌سازی خودکار OTD، لوگوی انتقالات و تمیزکاری پیش‌نمایش**:
  - تشخیص و ترجمهٔ خودکار رویدادهای انگلیسی ویکی‌پدیا به فارسی روان در `studio_core_generators.py` و حذف پیام اضافهٔ «آیتم بعدی فید» در `telegram_bot.py`.
- **`v0.97.8` — ۵ اصلاح ممیزی تولید**:
  - تطابق کلیدهای خروجی `iran_pgpl` با `standings_free.py`، خواندن واقعی `colors.primary` از کش `team_identity()` در `special_poster_live.py`، `_safe_float` + محدودسازی `big_win_or_record` به `FT/ET/PEN` + حذف N+1 در `event_triggers.py`، و غیرمسدودسازی `asyncio.to_thread` در `endpoint_telemetry_hook.py` و `telegram_bot.py`.
- **`v0.97.9` — پروفایل فوق‌فشردهٔ ۵۰روتینی (`turbo_busy`)، برش امن HTML و اصلاح زنجیرهٔ لوگوی `transfer_radar`**:
  - ایجاد `config/automation_routines_turbo.json` (۵۰ روتین واقعی با پوشش ۲۶/۲۶ کارت و هر ۴ لحن برای تکمیل بتای ۱۰۰ پست در ۲–۳ روز) + سوئیچ ۱-کلیکی در `/routines` (`rt:prof`) و CLI (`--profile turbo_busy|standard`).
  - افزودن `_truncate_html_lines` در `routine_bot_ui.py` و `telegram_bot.py` برای جلوگیری از خطای `Unclosed end tag` تلگرام روی لیست ۴۱ اسلاتی امروز.
  - اصلاح ایمپورت واقعی زنجیرهٔ ۴لایهٔ لوگو (`pl_badges_free` ← `ucl_badges_free` ← `dynamic_crests` ← `team_crest_path`) در `transfer_radar_card.py` همراه با تست واقعی آفلاین.
- **`v0.98.0` — جدول کامل ۲۰ تیمی + `GF:GA`، فارسی‌سازی سراسری ۱۰۰+ باشگاه، لوگوهای ESPN و پاک‌سازی کپشن‌ها**:
  - افزودن `_EXTRA_CLUB_FA` (۱۰۰+ باشگاه ۵ لیگ معتبر و تیم‌های صعودکرده) و نرمال‌سازی اعراب لاتین (`_ascii_fold`) در `config.py` و `standings_free.py`.
  - نمایش جدول کامل ۲۰ تیمی با جایگزینی خودکار ستون خالی «فرم ۵ بازی» با «گل زده : خورده» (`GF:GA`)، ثبت/کش لوگوی ESPN، حذف تگ خام `<b>` از کل ۴ سازندهٔ کپشن (`standings`, `injury`, `player`, `players_rating`) و حذف پیام اضافهٔ «برای انتخاب بازی بعدی امروز:» پس از انتشار در `telegram_bot.py`.
- **`v0.98.1` — استانداردسازی فید `4:5` و محافظ ضدبرش اینستاگرام**:
  - تبدیل تمام روتین‌های `9:16` در هر دو کاتالوگ `standard` و `turbo_busy` به `4:5` (`1080×1350`) + افزودن محافظ ضدبرش در `_ensure_jpeg_for_ig` (`omnichannel.py`).
- **`v0.98.2` — ۳ بهینه‌سازی نهایی ممیزی**:
  - اولویت لوگوی آفلاین `team_crest_path` در `standings_free.py`، حفظ روتین‌های سفارشی کاربر (`u_*`/`custom`) هنگام تغییر پروفایل در `routine_manager.py` و پوشش بازهٔ کامل نسبت تصویر `[0.80, 1.91]` (از جمله بنرهای فوق‌عریض `1080×566`) + جلوگیری از `.ig.ig.jpg` در `omnichannel.py`.
- **`v0.99.0` — پکیج جامع و خودبسندهٔ تحویل چت جدید (`Release Candidate 1.0`)**:
  - همگام‌سازی کامل نسخه به `0.99.0`، به‌روزرسانی کامل `PROJECT_BIBLE_AND_ROADMAP.md` (با حفظ ۱۰۰٪ نقشهٔ راه قبلی + پیشنهادهای جدید ۲۹ تا ۳۳)، `docs/CHANGELOG_v0.84_to_v0.99.0_FA.md` و `START_NEW_CHAT_PROMPT.md`.
## ۱۲. بازطراحی کامل بخش ویدیو (Video Studio v2)، ۸ سبک موزیک سینمایی، رفع باگ‌های زنده و دایره‌المعارف خودآموز فارسی (`v0.99.1` – `v0.99.8`)
- **`v0.99.1` — استودیو ویدیو XGPedia v2 (`5` بخش، `12` قالب آماده، موزیک طبل حماسی، روتر AI ویدیو و نریشن فارسی)**:
  - ایجاد `media/epic_drums_synth.py` (سنتزکنندهٔ ۱۰۰٪ آفلاین موزیک طبل با جدول زمان‌بندی دقیق `BeatGrid`: `beat_times` و `drop_time`).
  - ایجاد `media/beat_sync_engine.py` (کات دقیق روی هر ضرب طبل + کلاژ اسلوموشن لایه‌لایه در ضرب آخر با دو موتور `html` Playwright و `native` PIL+FFmpeg).
  - ایجاد `media/video_studio.py` (۵ بخش مجزا: رویارویی‌ها، دیتابیس بازیکنان، خبر و رویداد، آمار و موشن، هوش مصنوعی؛ ۱۲ قالب آماده متصل به ۱۵۱ لوگو و ۱٬۵۴۶ عکس بازیکن + `build_dual_format_routine_reel_async` برای خروجی دوگانهٔ `4:5` + `9:16`).
  - ایجاد `media/ai_video_providers.py` (روتر ۷ پرووایدر رایگان/اعتبار اولیه: Hugging Face، SiliconFlow، Pollinations، fal.ai، Replicate، Pexels و Pixabay با محافظ SSRF و سانسور کلید) و `media/persian_tts.py` (نریشن اختیاری `edge-tts` با داکینگ `sidechaincompress`).
  - افزودن پنل تعاملی `/video` در تلگرام (`publishers/video_studio_bot_ui.py`)، دستور CLI `python run.py video-studio`، مستند `docs/VIDEO_STUDIO_V2_AND_FREE_AI_APIS_FA.md` و تست‌های `tests/test_v991_video_studio_v2.py`.
  - حذف مسیر شخصی ویندوز از `PROJECT_BIBLE_AND_ROADMAP.md` برای سبزشدن ۲ تست ممیزی (`test_dead_j2_templates_and_jinja2_removed` و `test_final_docs_updated_for_v850_and_sanitized`).
- **`v0.99.2` — رفع ۴ باگ حیاتی تست زنده (بن‌بست ویندوز، کارت نقل‌قول، تکرار منبع و عکس بازیکنان در رادارها)**:
  - رفع بن‌بست (Deadlock) `stderr=subprocess.PIPE` در FFmpeg ویندوز با انتقال `stderr` به فایل لاگ موقت و `-loglevel error` در `beat_sync_engine.py`.
  - اصلاح ۳ باگ کارت نقل‌قول (`providers/quote_free.py`): تشخیص صحیح گوینده با اولویت اولین نام و پشتیبانی از نام تک‌کلمه‌ای (`ژوزه مورینیو` نه `جود بلینگام`)، فیلتر `_has_foreign_script` برای مسدودسازی کاراکترهای کره‌ای/چینی (`موری뉴`) و گارد `_looks_like_third_person_report` برای اجبار به نقل‌قول مستقیم اول‌شخص.
  - حذف خط تکراری `📊 منبع: ...` از بدنهٔ کل ۱۴ سازندهٔ کپشن (`studio_modular_generators.py` و `_strip_inline_source_lines` در `telegram_publish.py`) و یکپارچه‌سازی منبع به یک خط واحد بولد با ایموجی و هایپرلینک (`📰 <b>منبع:</b> <a href="..."><b>...</b></a>`).
  - رفع باگ ایمپورت اشتباه `get_player_photo_data_uri` در `value_radar_card.py` و `lineup_injuries_card.py`، افزودن alias و جستجوی نام خانوادگی یکتا در `player_photos_offline.py` و اتصال عکس آفلاین بازیکنان به `transfer_radar_card.py` + تست‌های `tests/test_v992_hotfixes.py`.
- **`v0.99.3` — بازطراحی کامل بصری ویدیو به فضای واقعی استادیوم فوتبال و تمایز ۴ سبک طبل**:
  - حذف پس‌زمینهٔ کنسرتی و جایگزینی با زمین چمن شب استادیوم، محوطه جریمه، حلقه‌های رادار سبز تاکتیکی و دو پرتو نورافکن متحرک در `beat_sync_engine.py`.
  - حذف باکس متن شلوغ زیر ضرب‌های سریع (فقط ۱–۲ کلمهٔ درشت و خوانا روی هر ضرب) + ارتقای صحنهٔ پایانی با خط برق میانی، مدال درخشان `VS`/`#1`/`xG`، حلقهٔ چرخان، ۱۸ ذرهٔ استادیوم و نوار شیشه‌ای جمع‌وجور.
- **`v0.99.4` — رفع `ImportError` پوستر روز مسابقه و به‌روزرسانی اندپوینت‌های AI ویدیو**:
  - اکسپورت `SPECIAL_POSTER_FORMATS = FORMATS` در `special_poster_card.py` (رفع خطای `d_matchday_poster`).
  - به‌روزرسانی اندپوینت `fal.ai` (`fal-ai/ltx-video`) و `Replicate` (`wan-video/wan-2.2-t2v-fast`)، افزودن کش منفی ۱۰ دقیقه‌ای (`_FAILED_PROVIDER_UNTIL`) و چرخش تصادفی با اولویت `large` HD در Pixabay.
- **`v0.99.5` — ۸ سبک موزیک طبل و ساب‌بوم سینمایی (هم‌تم `effect.mp3`) + رفع جهت `@XGPedia`**:
  - تحلیل طیفی فایل مرجع `effect.mp3` و ارتقای `epic_drums_synth.py` به **۸ سبک کاملاً متمایز** با ریورب سالن تاریک (`trailer_sub_boom`، `minimal_whoosh_hits`، `epic_taiko`، `stadium_war_drums`، `ucl_anthem_cinema`، `dark_tension_pulse`، `tribal_battle_perc`، `hype_phonk_drums`).
  - رفع مشکل جابه‌جایی `@` به انتهای متن با `dir="ltr"` + `unicode-bidi: isolate` در `beat_sync_engine.py` و `motion_reel.py` و کاراکتر `‎` پیش از `@handle` در `telegram_publish.py`.
- **`v0.99.6` – `v0.99.7b` — دایره‌المعارف مرجع و خودآموز فوتبال فارسی (`/teach` و `/glossary`)**:
  - ایجاد `config/football_encyclopedia_fa.json` و `src/xgpedia/editorial/football_encyclopedia.py` (نام قطعی بازیکنان/باشگاه‌ها، حذف دائمی «تسویه»، «پاس‌گذاری»، «بی-توپ»، «مچ‌سیتی» و «آرلینگ هالند»، و تولید تگ‌های دیده‌بانی از دایره‌المعارف بر اساس صدک آمار واقعی).
  - اتصال به `player_profile_free.py`، `quote_free.py` و `telegram_publish.py` + یادگیری خودکار الگوهای خط‌تیره‌دار (`auto_detect_and_record_calques`).
  - افزودن دستورهای `/teach` و `/glossary` در تلگرام (`publishers/encyclopedia_bot_ui.py`) با پارسر طبیعی فارسی و تشخیص خودکار دستهٔ باشگاه/بازیکن/اصطلاح + تست‌های `tests/test_v996_football_encyclopedia.py` و `tests/test_v997_encyclopedia_learning.py`.
- **`v0.99.8` — پکیج جامع و خودبسندهٔ تحویل چت جدید + نسخه‌دارکردن `build_handoff_zip.bat`**:
  - ارتقای `build_handoff_zip.bat` برای خواندن خودکار نسخه از `pyproject.toml` و تولید `XGPedia_v<VER>_handoff.zip`.
  - به‌روزرسانی `pyproject.toml` به `0.99.8`، همگام‌سازی `PROJECT_BIBLE_AND_ROADMAP.md` (با حفظ ۱۰۰٪ نقشهٔ راه + پیشنهادهای ۱ تا ۳۸)، `docs/CHANGELOG_v0.84_to_v0.99.8_FA.md` و `START_NEW_CHAT_PROMPT.md` با برنامهٔ شروع چت بعدی (بررسی و رتبه‌بندی پکیج ریویوها ← پیاده‌سازی گام‌به‌گام).

## ۱۳. ممیزی جامع ۴گانهٔ `review6` و تثبیت پیش از `v1.0.0` (`v0.99.9` – `v0.99.13`)
- **`v0.99.9` (موج‌های ۱ تا ۴)**:
  - ادغام بدون تداخل ریویوهای ۱، ۲ و ۴ (رفع «بارسلوناا»/«ناتینگهام فارست فارست» + `_ENC_LOCK` و کش حافظه‌ای در `football_encyclopedia.py`، قفل سخت `target_ref` در `routine_runner.py`، سانسور `api_health.py`، ایمپورت چرخه‌ای `result_types.py`، دکمهٔ `vs:rerun` و قفل `_COOLDOWN_LOCK`).
  - رفع ریشهٔ ۲۴ کارت در `helpers.py` (`fa(None)=""`, `esc(0)="0"`)، قرارداد کلید جدول لیگ ایران (`rank`/`mp` + `pos`/`played`)، رفع کرش `special_poster`، رفع `home_goals` در `event_triggers`، سانسور `Exception`/`exc_info` و `httpx`/`httpcore` در `redact.py` و `apad` در `persian_tts.py`.
  - بستن کامل ۱۲ P0 داده‌ای و تصمیم‌های مالک ۱ تا ۳ (`opta_hub`، `post_match_cards`، `matchday_results_free`، `quote_card`، `h2h_players_card`، `debate`، `this_or_that`، زنجیرهٔ تک‌منبعی xG در `sync.py` و حذف انتشار `daily.py`).
  - رفع `leagues.league_by_name`، `match_tier`، حفظ خط منبع در کپشن سرریز و بی‌اثرکردن دکمه‌های کهنه در `telegram_publish`، پوشش `uncertainties` و کره‌ای در `validate.py`، سخت‌سازی `auto_publish_guard` و افزودن `renew_routine_lease` و `reclaim_stale_running_runs`.
- **`v0.99.10` (ادغام ریویو ۳)**:
  - افزودن گارد محافظه‌کارانهٔ «مبدأ ≠ مقصد» در `transfer_radar_free.py` (پیشنهاد ۲۹)، سانسور هدر/JSON و پیشوند توکن‌های `AIza`/`sk-`/`ghp_`/`gsk_`/`AKIA` در `redact.py` و ذخیرهٔ اتمی با فایل موقت یکتا (`tempfile.mkstemp`) در `football_encyclopedia.py`.
- **`v0.99.11` (موج ۵)**:
  - حذف پیش‌فرض‌های ساختگی `"91"`، `"100+"`، `£5M` و سال جاری در کارت‌ها، کل‌واژهٔ `\bvar\b` در `debate_free`، گارد `minute=None` و برچسب دقیق `Understat` در `opta_hub`، و حذف برچسب ساختگی «پخش آنلاین» در `sync.py` و `render/cards.py`.
- **`v0.99.12` (موج ۶)**:
  - رفع کد خروج ۲ در `run.py publish`، `await` کردن تسک‌های زمان‌بند هنگام shutdown و بازیابی اسلات‌های `running` کهنه در `telegram_bot.py`، حذف فایل ناقص/فقط‌صدا هنگام خطای FFmpeg در `beat_sync_engine.py`، پرچم `is_sample` در `video_studio.py` و حذف آمادگی ۸۵٪ و چیدمان ۴-۳-۳ ساختگی در `motion_reel.py`.
- **`v0.99.13` (موج ۷ — نهایی)**:
  - محاسبهٔ تنبل فصل جاری (`get_current_season_start()` در `config.py`) برای عبور امن ربات ۲۴/۷ از ۱ اوت بدون ری‌استارت، و همگام‌سازی `PROJECT_BIBLE_AND_ROADMAP.md` و تاریخچهٔ تغییرات تا `v0.99.13`.
