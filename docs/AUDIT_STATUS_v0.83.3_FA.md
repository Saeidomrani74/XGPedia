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
  - `R01` (جدول پایدار `reel_outbox` در SQLite برای سابقهٔ انتشار ریلز پس از ری‌استارت)
  - `R02` (reconciler تعاملی برای بررسی `message_id` پس از کرش وسط ارسال)
  - `R03` (ثبت خطای `send_poll` با `platform="telegram_poll"` در `publishing_logs`)
  - `R04` (اجباری‌کردن نقل‌قول `verbatim` داخل گیومه در `quote_free.py`)
  - `R07`/`R08` (کلید ترکیبی `player_id+fixture_id` در `players_rating_free.py` و نمایش «منبع ترکیبی» در UI)
  - `R12`/`R13` (یکپارچه‌سازی transport مستقیم FPL + خواندن `Retry-After` با jitter در `football_data_org.py`)
  - `R14` (تطبیق دقیق نام+باشگاه در TheSportsDB برای `player_profile_free.py` و `injury_free.py`)
  - `R18` (allowlist میزبان و رد redirect به شبکهٔ خصوصی در `free_media.py`)
  - `R23` (`BEGIN IMMEDIATE` اختیاری در `db.py` برای چند worker آینده)
  - `R25` بخش دوم (مهاجرت `xg_engine_playwright.py:239-241,325` از ترد daemon به timeout ناهمگام؛ بخش `render_png.py` در `v0.83.2` بسته شد)
  - `R26` (برش grapheme/ZWJ پیش از escape در کپشن)
  - `R27` (اسکریپت `python run.py restore-drill` برای تست بازیابی بکاپ WAL)
  - `R30`/`R31` (شناسهٔ پایدار RSS بر پایهٔ `guid`/`link` و تشدید پارس نقل‌وانتقالات/مصدومیت)
  - `R32` (تصمیم‌گیری برای حذف یا اتصال ۵ ماژول بلااستفادهٔ `*_live_free.py`)
  - `R33`/`R38` (سقف `MAX_ITEMS` و TTL برای کش‌های حافظهٔ ربات و شناسه‌های کوتاه یکتا به‌جای `iid[:44]`)
  - `R34`/`D-04` (کاهش تدریجی `except/pass` باقی‌مانده و اتصال به `error_metrics`)
  - `R36` بخش دوم (کش مرورگر/فونت/WAV بین ریلزها در `video_pipeline.py`)
  - `R40`/`R41`/`R42`/`R43` (ماتریس قابلیت‌ها، `pip-audit`/pin اکشن‌ها، تست زندهٔ اکانت Instagram/X، و شکستن تدریجی `telegram_bot.py`)
  - `D-02` (هارنس تست `aiogram` برای رساندن پوشش لایهٔ ربات به ≥ ۶۰٪)
  - `D-03` (شکستن تدریجی توابع بلند `telegram_bot.py` و پارسرها)
  - `D-06` (fallback خودکار به فصل قبل در ۱ اوت وقتی فصل جدید بازی تمام‌شده ندارد)
  - `D-13` (حذف دستی پوشهٔ خالی `scripts_win/` روی ویندوز)

## ۴. موارد کنارگذاشته‌شده یا موکول به دروازهٔ VPS / تجاری‌سازی (طبق تصمیم مالک)
- خاموش‌کردن منابع رایگان (FDC/FPL/ESPN/Understat/FotMob) و غیرفعال‌کردن ریلز در بتا ← **رد شد؛ همه فعال می‌مانند**.
- `D-05` (`public_router` عمومی در فاز ۳) · `D-08` (بازبینی حقوقی منابع داده پیش از درآمدزایی) · `D-12`/`R17` (`chmod 0600` و قفل چندپروسه‌ای فایل توکن X هنگام انتقال به VPS لینوکس).
