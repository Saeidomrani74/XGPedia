# ماتریس کامل وضعیت ممیزی Review 3 روی نسخهٔ `v0.83.3`

- **نسخهٔ به‌روزرسانی‌شده:** `v0.85.0` (ادامهٔ ممیزی `v0.83.3` · `588 passed` · `7/7 Visual QA` · `25/25 Design System Gate` · `0 F401/B023/F821`)
- **منبع ممیزی:** هر ۳ گزارش جامع `Review3.zip` (پوشه ۲: `F01–F20` و `R01–R45`؛ پوشه ۳: `A-01..C-07` و `D-01..D-15`؛ پوشه ۱: `AUDIT_ROUND3`) + تصمیم‌های مالک (`desicions 1/2/3.txt`).

## ۱. موارد ۱۰۰٪ بسته‌شده و تست‌شده تا `v0.83.3`
- **گزارش ۲ (`F01–F20`):** هر ۲۰ مورد کاملاً در `v0.80.7` ادغام و تست شدند.
- **گزارش ۳ (`A-01..C-07` + `D-01` + `D-09` + `D-10` + `D-11` + `D-15`):** کل موارد امنیتی، قفل اتمی انتشار (`publish_claims`)، اعشار فارسی، زمان‌بند محافظه‌کار، `jobs.yml` سلامت‌محور، حذف `FallbackChain` و `400` از failover، یکپارچه‌سازی `TEHRAN_TZ`، سخت‌سازی ۱۴ مورد `sha1` و ۷ پارسر RSS (`core/safe_xml.py`)، ایمن‌سازی `ffmpeg`/`browser` در `video_pipeline.py` و اجرای `visual-qa`.
- **گزارش ۱:** محافظ `math.isfinite` در `football_data_couk.py`، گردش‌کار اصلاحیهٔ پست (`correct-post`)، و اجرای کامل Visual QA.
- **موارد `R` بسته‌شده در `v0.80.7` تا `v0.83.3`:**
  - `R05` (حذف `bps=12` در `player_profile_free.py` و `"4-3-3"` در `players_rating_free.py` — `v0.83.3`)
  - `R06` (حذف fallback `"گلزن"` در `matchday_results_free.py` — `v0.83.3`)
  - `R09` (فیلتر واقعی ±۱ روزه در `opta_hub.py:62-77` — `v0.80.7`)
  - `R10` (فیلتر `f.season = ?` و `f.competition = ?` در رادار `sync.py` — `v0.80.7` + `v0.83.3`)
  - `R11` (اعمال `can_spend_budget(..., check_min_gap=False)` و قفل single-flight `_INFLIGHT_KEYS` در `hydration_cache.py` — `v0.83.3`)
  - `R15` (جداسازی قالب‌های تولد از رادار نقل‌وانتقالات و سیم‌کشی کامل تمام دکمه‌های `trc:` در `bot_studio_bday_transfer_tot.py` — `v0.83.3`)
  - `R16` (`html.escape` در `x_oauth.py` — `v0.80.7`)
  - `R19` (بررسی `can_post_messages` در `telegram_check.py` — `v0.80.7`)
  - `R20` (آداپتور X پیش‌فرض `skipped=True` برای رسانه بدون `ok` جعلی — `v0.83.2`)
  - `R22` (`clipped_texts` و `vazir_loaded` در `visual_qa.py` + `tempfile.mkdtemp` در `tools/check_post_overflow.py` — `v0.80.7` + `v0.83.3`)
  - `R24` (حفظ `official_rank` رسمی در `standings_free.py` — `v0.83.3`)
  - `R28` (تکمیل `ON CONFLICT(fixture_id) DO UPDATE` برای `season/kickoff_utc/home_team/away_team` در `sync.py` — `v0.83.3`)
  - `R29` (`html.unescape` در `_clean_html_text` در `breaking_news_free.py` — `v0.83.3`)
  - `R35` (تفکیک ۳ KPI در `reports.py` — `v0.83.3`)
  - `R44` (یکپارچگی دقیق ۱۵۱ باشگاه در `config/team_mapping.json` بدون `fdo_id` تکراری)

## ۲. موارد پروژهٔ دیزاین‌سیستم (`docs/UNIFIED_DESIGN_SYSTEM_PLAN_FA.md`) — ✅ ۱۰۰٪ بسته‌شده در `v0.84.0–v0.85.0`
- [x] **`D-14` (`v0.84.0`):** یکسان‌سازی رنگ لوگو (`#223D67`، `#FC0C26`) با پالت رسمی کارت‌ها (`#0D1730`، `#E62E45`) در `design_tokens.py` و `cards.py`.
- [x] **`D-07` (`v0.85.0`):** حذف ۱۳ بلوک base64 تکراری از `studio_templates/` (`1.72 MB → 1.21 MB`، صرفه‌جویی `512 KB`) و بهینه‌سازی ۱۱ لوگوی سنگین (`2.32 MB → 1.73 MB`، از جمله `PSG.svg` `274→33.7 KB`، `COV.svg` `220→128.9 KB` و `LIV.svg` `714→663 KB`).
- [x] **`R37` (`v0.84.0`):** کش کردن CSS فونت آفلاین در حافظه (`get_cached_font_css()` / `studio_engine.py`).
- [x] **`R45` (`v0.84.7`):** پوشش کامل گیت دیزاین‌سیستم روی هر ۲۵/۲۵ خانوادهٔ کارت (`ALL_DESIGN_SYSTEM_CARDS` و `check_all_25_cards_design_system()` در `visual_qa.py`) و ۲۵/۲۵ فایل HTML مرجع سبز در `design_masters/`.

## ۳. موارد باز میان‌مدت (پس از تثبیت قالب یا موازی با بتای ۳۰–۱۰۰ پست)
- **پایداری و داده:**
  - [x] `R01` (`v0.85.1` — جدول پایدار `reel_outbox` در `db.py` `SCHEMA_VERSION=7` و اتصال کامل به انتشار ریلز در `modular_cards_bot.py`)
  - [x] `R02` (`v0.85.1` — `find_stale_publish_claims` و `reconcile_post_publish` در `telegram_publish.py` + دستور `python run.py reconcile-publishes`)
  - [x] `R03` (`v0.85.1` — ثبت خطای `send_poll` با `platform="telegram_poll"` و `error_detail` در `publishing_logs`)
  - [x] `R04` (`v0.85.1` — `require_verbatim=True` در فیدهای زندهٔ `quote_free.py` و فیلد `is_verbatim`)
  - [x] `R07`/`R08` (`v0.85.2` — `player_rating_composite_key` با `player_id+fixture_id` و برچسب «منبع ترکیبی» در `players_rating_free.py`)
  - [x] `R12`/`R13` (`v0.85.2` — `fetch_fpl_live_event`/`fetch_fpl_element_summary` در `fpl_free.py` + `parse_retry_after` و jitter در `base.py`/`football_data_org.py`)
  - [x] `R14` (`v0.85.2` — `select_best_tsdb_soccer_player` با تطبیق دقیق نام+باشگاه و Soccer ONLY در `player_profile_free.py` و `injury_free.py`)
  - [x] `R18` (`v0.85.3` — `ALLOWED_MEDIA_HOSTS` + `validate_safe_external_url` + هوک‌های SSRF درخواست/ریدایرکت در `free_media.py`)
  - [x] `R23` (`v0.85.3` — پارامتر `db(immediate=True)` با `BEGIN IMMEDIATE` و `rollback` امن در `db.py`)
  - [x] `R25` (`v0.85.4` — جایگزینی تردهای `daemon=True` در `xg_engine_playwright.py` با `_run_worker_with_timeout` و بستن تضمینی مرورگر)
  - [x] `R26` (`v0.85.3` — `_utf16_truncate` مقاوم در برابر ZWJ/grapheme + `_escape_after_utf16_truncate` پیش از `html.escape` در `telegram_publish.py`)
  - [x] `R27` (`v0.85.3` — `run_restore_drill()` در `db.py` + دستور `python run.py restore-drill` در `run.py`)
  - [x] `R30`/`R31` (`v0.85.4` — شناسهٔ پایدار RSS از `guid`/`link` در `breaking_news_free.py` و `transfer_radar_free.py` + فیلتر سخت‌گیرانهٔ نویز)
  - [x] `R32` (`v0.86.1` — اتصال رسمی ۵ ماژول `*_live_free.py` از طریق `providers/league_live_registry.py`)
  - [x] `R33`/`R38` (`v0.85.4` — `BoundedTTLCache` و `short_callback_id` در `core/bounded_cache.py` و اتصال به روترهای ربات)
  - [x] `R34`/`D-04` (`v0.86.1` — اتصال مسیرهای `except: pass` خط تولید ویدیو و پرووایدرها به `core/error_metrics.py`)
  - [x] `R36` (`v0.86.1` — کش بافر PCM صوت ۱۲۴ BPM بین ریلزها در `audio_synth.py` در کنار کش فونت `R37`)
  - [x] `R40`/`R41` (`v0.86.1` — `docs/CAPABILITY_MATRIX_FA.md` + pin اکشن‌های CI و `pip-audit`)؛ `R42`/`R43` موکول به تست اکانت زنده و بازآرایی تدریجی
  - [x] `D-02` (`v0.86.1` — هارنس تست آفلاین لایهٔ ربات در `tests/test_v861_bot_harness_and_remaining_audit.py`)
  - `D-03` (شکستن تدریجی توابع بلند `telegram_bot.py` و پارسرها)
  - [x] `D-06` (`v0.85.4` — fallback خودکار به `season_start - 1` در `FootballDataOrg.played_fixtures` هنگام خالی‌بودن فصل جدید)
  - `D-13` (حذف دستی پوشهٔ خالی `scripts_win/` روی ویندوز)

## ۴. موارد کنارگذاشته‌شده یا موکول به دروازهٔ VPS / تجاری‌سازی (طبق تصمیم مالک)
- خاموش‌کردن منابع رایگان (FDC/FPL/ESPN/Understat/FotMob) و غیرفعال‌کردن ریلز در بتا ← **رد شد؛ همه فعال می‌مانند**.
- `D-05` (`public_router` عمومی در فاز ۳) · `D-08` (بازبینی حقوقی منابع داده پیش از درآمدزایی) · `D-12`/`R17` (`chmod 0600` و قفل چندپروسه‌ای فایل توکن X هنگام انتقال به VPS لینوکس).
