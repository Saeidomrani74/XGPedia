# دافتر تصمیم — Decision Log
# قاعده: هر تغییر فقط با یک خط «تاریخ | تصمیم | دلیل». هیچ تصمیمی در میانهٔ فاز بازنمی‌شود.

| کد | تصمیم | دلیل | بازنگری |
|----|-------|------|---------|
| D1 | نام: XGPedia؛ نمایشی «XGPedia | ایکس‌جی‌پدیا»؛ هندل یکسان xgpedia@ | نام تأییدشده | اگر هندل آزاد نبود |
| D2 | هویت: قرمز #FC0C26 + سرمه‌ای #223D67 + دو سطح Ink/Paper | استخراج از خود لوگو | پایان هفتهٔ ۲ با نمونه کارت‌ها |
| D3 | لیگ: فقط Premier League تا پایان هفتهٔ ۸ | تمرکز و کنترل کیفیت | دروازهٔ ۳ |
| D4 | داده: آزمون API-Football و football-data.org روی ۵ مسابقه؛ منبع اصلی پس از آزمون | تصمیم بر پایهٔ پوشش واقعی | پایان هفتهٔ ۳ (Gate 2) |
| D5 | xG: منبع صریح و نام‌برده در هر پست؛ در صورت ناکافی بودن، Sportmonks + افزونهٔ xG در Gate 2 | برند = xG | Gate 2 |
| D6 | پایگاه داده: SQLite + repository + migration | ساده، مهاجرت‌پذیر | نیاز چندفرآیندی |
| D7 | هسته: Python 3.12؛ n8n فقط در صورت نیاز orchestration بصری | منطق قطعی تست‌پذیر | هفتهٔ ۹ |
| D8 | LLM: interface عمومی LLMProvider.generate()؛ ≥۲ مدل روی ۲۰ مسابقه | عدم قفل‌شدن | هفتهٔ ۴ |
| D9 | تصویر: HTML/CSS + Playwright؛ PNG تلگرام، JPEG اینستاگرام | درست‌نمایی فارسی + الزام API | — |
| D10 | ویدیو: فریم‌های Playwright + FFmpeg؛ زیرنویس متحرک اول؛ TTS بعد از Gate 3 | کاهش وابستگی | Gate 3 |
| D11 | تلگرام: کانال + گروه متصل + ربات؛ انتشار با تأیید | — | Gate 4 |
| D12 | اینستاگرام: نیمه‌خودکار (Meta Business Suite)؛ API فقط اگر آزمون permission پاس شد | ریسک App Review/منطقه | هفتهٔ ۹ |
| D13 | تیک‌تاک: دستی با rendition مستقل بدون لوگو | قواعد audit | واسط audit‌شده |
| D14 | سایت: Astro + Cloudflare Pages؛ deploy دسته‌ای | سقف ۵۰۰ build/ماه | هفتهٔ ۸ |
| D15 | اجرا: لپ‌تاپ ← GitHub Actions ← VPS در Gate 3 | هزینهٔ تدریجی | Gate 3 |
| D16 | ارقام آماری لاتین با tabular؛ تاریخ فارسی با ارقام فارسی | جلوگیری از باگ RTL | — |
| D17 | زمان: ذخیرهٔ UTC؛ نمایش «به وقت تهران (UTC+3:30)» | کیک‌آف‌های شبانهٔ اروپا | — |
| D18 | قیمت API-Football: مبنای بودجه ۱۶/۲۶/۳۶ دلار (تأیید ۱۱ و ۱۲ نوامبر ۲۰۲۶)؛ ردیف ۱۹/۲۹/۳۹ فهرست RapidAPI هنگام خرید در checkout کنترل شود | دو راستی‌آزمایی مستقل | قبل از هر خرید |
| D19 | قالب‌های نسخهٔ ۱ (هر سه سند): Preview، Post Match، Number of the Day | تمرکز؛ تنوع از داده بیاید | پس از هفتهٔ ۸ |

## تاریخچهٔ تغییرات
- 2026-11-13 | ایجاد دفتر تصمیم از سند ادغام نهایی ۶.۰ | شروع اجرا
- 2026-11-17 | D21: سرصفحهٔ کارت = لوگوی SVG رسمی برند به‌صورت data-URI (الگوی نشان تیم‌ها)؛ دوبنگی = نسخهٔ معکوس رسمی فصل ۶ سند (XG سفید + PEDIA قرمز، فقط fill سرمه‌ای XG بازرنگ می‌شود)، مونو = logo-white.svg عیناً با فلگ `render-post --mono`؛ آواتار مربعی logo-xg-white.svg به‌عنوان فاوآیکون HTML | سرمه‌ای لوگو روی Ink کنتراست ≈۱٫۸:۱ ممنوع (فصل ۶ سند)؛ بدون فایل رسمی → نشان بازسازی استودیو (fallback) | در بازبینی بصری پست ۱
- 2026-11-17 | D22: کارت پس‌از‌بازی = تم «مجله تاکتیکی خاکی و برنز» (Warm Terracotta) عین استودیوی post-match.html؛ رنگ‌ها فقط از brand.json (بخش جدید postmatch_palette)؛ دادهٔ کارت = result + match_stats (فکت post_match فقط برای بازی finished) + روند شامل خود بازی؛ احتمال/xPts از xG خودِ بازی با Dixon-Coles؛ ارقام آماری طبق D16 لاتین می‌مانند (استودیو فارسی می‌نوشت — قاعدهٔ قفل‌شده مقدم است)؛ ماژول‌های بی‌داده (MOTM/موج/گلزنان دقیقه‌دار) رزرو | درخواست مستقیم کاربر + فصل ۶ سند (قالب Post Match) | با رسیدن provider رویدادی
- 2026-11-17 | D23: چیدمان smart فضاآگاه شد — در پیش‌بازی poisson/trend10 با وجود داده وارد smart می‌شوند (رفع بدهی ۶/۲ HANDOFF) و ظرفیت نیم‌عرض‌ها per فرمت است (پیش‌بازی ۴/۶/۲ و پس‌از‌بازی ۲/۴/۲ برای 4:5/9:16/16:9) تا فضا پر شود بدون سرریز؛ نیم‌عرض یتیم تمام‌عرض؛ نور محیطی رنگ تیم‌ها قوی‌تر (آلفای 55 روی تیره / 3C روی روشن) و رنگ‌های تیره با _glow_color (حداقل روشنایی ۳۰٪ تیره / ۵۲٪ روشن، فام و اشباع عین تیم) قابل‌دید می‌شوند | درخواست مستقیم کاربر: بک‌گراند تیمی قوی‌تر + پرشدن فضا + خوانایی متن‌های ریز (فونت‌های زیر ۱۳.۵ بزرگ شدند) | بازبینی بصری هر دو کارت
- 2026-11-18 | D24: تایپوگرافی موبایل — کارت روی گوشی (~۳۹۰px) با ضریب ~۰٫۳۷ دیده می‌شود؛ کف خوانایی روی بوم ۱۰۸۰px = متن خواندنی ≥۲۴px و برچسب تزئینی ≥۲۰px (تست‌های test_post_match_mobile_font_floors و test_preview_mobile_font_floors قفلش می‌کنند)؛ همهٔ اندازه‌ها متغیر CSS در :root و بازتنظیم در .fmt-916 (کف + کادرهای بزرگ‌تر) و .fmt-169 (~۱٫۴۵–۱٫۵ برابر چون بوم ۱۹۲۰px با ضریب ~۰٫۲۰ دیده می‌شود)؛ در ازای آن محتوا per فرمت کم شد (خوانایی بر تراکم): پس‌از‌بازی ۴:۵/۱۶:۹ = stats(۴/۳ ردیف)+story بدون verdict و telemetry، ۹:۱۶ = stats+story/trend10 نیم‌عرض+verdict؛ کارت پیش‌بازی هم به همان مقیاس آمد: ۴:۵ = stats+focus (روایت)، ۹:۱۶ = stats+poisson/trend10 نیم‌عرض+signals، ۱۶:۹ = stats+trend10 تمام‌عرض (ماتریس پواسون ۶ردیفه و signals فقط در ۹:۱۶ جا می‌شوند)؛ نمودار روند هر دو کارت با vh=190؛ ردیف xPts دوسلولی (حذف «کل xG»)، حذف کپشن کپسول و پسوند PRE/POST-MATCH پانویس؛ متن‌های LLM با line-clamp (بولت focus حداکثر ۲ خط، story حداکثر ۳ خط) در برابر متن بلند محافظت می‌شوند | درخواست مستقیم کاربر: «متن‌ها هنوز خیلی ریزند، برای انتشار روی گوشی/تلگرام/اینستاگرام قابل استفاده نیست» | صفر سرریز در ۶ حالت (۲ کارت × ۳ فرمت) با tools/check_post_overflow.py + بازبینی VLM در مقیاس ۳۹۰px (نتیجه/تیم‌ها/آمار هر دو کارت خوانده شدند)
- 2026-11-18 | D25: لایهٔ انتشار تلگرام (فصل ۷ / NEXT_STEPS مرحلهٔ ۲) — منطق در publishers/telegram_publish.py جدا از aiogram: transport قابل‌تزریق (Protocol) پس تست‌ها بدون توکن/شبکه؛ فلوی وضعیت draft/validated → submit → awaiting_approval → ادمین (فقط ADMIN_TELEGRAM_IDS طبق D11) approve → ارسال کارت+کپشن به TELEGRAM_CHANNEL_ID → published + publishing_logs(result=ok, platform_message_id) + moderation_logs؛ reject → failed؛ edit → draft؛ idempotency: publishing_logs ok موجود → ارسال مجدد ممنوع؛ کپشن HTML ایمن (escape کامل متن LLM + هشتگ نوع پست)؛ CLI: run.py publish --post-id N [--dry-run] (درای‌ران فقط برای اولین ادمین، result=dry_run، بدون انتشار)؛ ربات polling: python -m src.xgpedia.publishers.telegram_bot | درخواست مستقیم کاربر (مرحلهٔ ۲ NEXT_STEPS) + معیار پایان همان‌جا | ۱۰ تست بدون شبکه (test_telegram_publish.py) — استقرار واقعی با توکن کاربر: dry-run → کانال تستی
- 2026-11-18 | D26: خط تولید روزانهٔ سرتاسری (NEXT_STEPS مرحلهٔ ۳) — ارکستراتور src/xgpedia/daily.py با شش گام قابل‌تزریق (sync-results، fixtures، facts، draft، render، submit — همان الگوی transport مرحلهٔ ۲) و CLI: run.py daily --date/--limit/--format/--no-submit/--no-sync (پیش‌فرض هدف = فردای UTC، سقف ۸ پست برای هزینهٔ LLM)؛ idempotency روزانه: بازیِ دارایِ پستِ همان (post_type, target_platform) → SKIP؛ ایزولاسیون خطا: شکست یک بازی بقیه را نمی‌اندازد و exit code ۱ = اجرا ناقص برای Task Scheduler؛ sync با تحمل خطا (دادهٔ DB قبلی می‌ماند)؛ submit فقط وقتی TELEGRAM_BOT_TOKEN و ADMIN_TELEGRAM_IDS هر دو باشند (وگرنه WARN نه خطا — کارت در output/ می‌ماند)؛ شکست رندر/صف → دستور بازیابی دستی دقیق (render-post/publish --post-id N) در failed و لاگ؛ daily-sync.bat فقط run.py daily را صدا می‌زند؛ CI تعمیر شد (بدهی ۶/۴ HANDOFF): فلگ --days، توکن FOOTBALL_DATA_ORG_TOKEN، گام fixtures فقط با secret، + گام sync-results و pytest؛ .gitignore کامل (output/، logs/، .idea/، .pytest_cache/، xgpedia.egg-info/…)؛ نسخه 0.10.0 | درخواست مستقیم کاربر (مرحلهٔ ۳ NEXT_STEPS) | ۱۱ تست بدون شبکه (test_daily.py؛ کل مجموعه ۱۴۰) — اجرای واقعی روی ویندوز کاربر باقی مانده
- 2026-11-18 | D27: بهبودهای رندر (NEXT_STEPS مرحلهٔ ۴) — بند ۱ (smart + trend10/poisson) از قبل با D23/D24 و تست‌هایش حله؛ ردیف ضرایب ۱X۲ سه‌گروهِ استاتیک با space-between شد: در 16:9 سه گروه ۸۹۰px در ردیف ۶۹۸px جا نمی‌شد و لنگرِ مطلقِ ضریب مساوی روی برچسب می‌افتاد؛ draw_anchor_pct حذف و مفهوم «ضرایب منصفانه» به کپشن بالای کپسول («احتمال ۱X۲ · ضرایب منصفانه — مدل Dixon-Coles») منتقل شد؛ ماژول focus: طرح زمین از آیکون یتیمِ گوشه (148px، opacity 13%) به واترمارک بزرگ وسط نیمهٔ چپ (min(44%,330px)، 17%) — رفع سمت‌چپ‌خالی؛ trend10 نیم‌عرض: عنوان کوتاه «روند xG» (تمام‌عرض: عنوان کامل)؛ پانویس پواسون نیم‌عرض: top2 (دو نتیجه) چون wrap سه‌نتیجه‌ای از پایین کارت بریده می‌شد؛ عنوان سیگنال BTTS «گل هر دو تیم» شد (کلمهٔ یتیم) + text-wrap: balance؛ آیکون جام pill با 0.9em مقیاس می‌شود؛ ۳ تست جدید: عدم تصادم سه گروه ضرایب با DOM rect در هر سه فرمت، پیکسلی 9:16/16:9 (ابعاد دقیق + غیرخالی)، smoke JPEG اینستاگرام (platform=instagram → q90) | درخواست مستقیم کاربر (مرحلهٔ ۴ NEXT_STEPS) + بازبینی بصری سه‌فرمته با VLM | پروب rect (بدون تصادم/سرریز در هر سه فرمت) + بازبینی بصری PASS هر سه فرمت؛ کل مجموعه ۱۴۰ (+۳ تلگرام با extras)
- 2026-11-21 | D28: آماده‌سازی دروازهٔ ۳ (NEXT_STEPS مرحلهٔ ۶؛ کارت‌های نوع جدید مرحلهٔ ۵ به درخواست کاربر به تعویق افتاد و پیش‌نیاز Gate 3 نیست) — run.py check-telegram: بررسی فقط-خواندنی پیکربندی تلگرام با getMe/getChat/getChatMember در src/xgpedia/publishers/telegram_check.py (fetch قابل‌تزریق با httpx — aiogram لازم نیست؛ هیچ پیامی ارسال نمی‌شود): سه خطای رایج روز صفر (توکن غلط، رباتِ غیرادمینِ کانال، ادمینِ بدون /start) قبل از اولین dry-run پیدا می‌شوند؛ خطوط خروجی عمداً انگلیسی (سیاست run.py: کنسول ویندوز فارسی را خراب نشان می‌دهد)؛ run.py weekly-report: src/xgpedia/reports.py — گزارش هفتگی مارک‌داون فارسی در docs/weekly/week-<شروع>_<پایان>.md از DB (پست‌ها بر اساس وضعیت شامل validated، publishing_logs ok/dry_run/خطا، تصمیم‌های ادمین، تازگی داده) با رأی قاعدهٔ توقف (≥۲ خطای مهم = ⛔ توقف آن دسته) — همان «گزارش هفتگی در docs/» معیار پایان؛ docs/GATE3_RUNBOOK.md: راهنمای اجرایی روز ۰ (BotFather/کانال/.env/start) تا روز ۷ + جدول عیب‌یابی با پیام‌های واقعی کد | درخواست مستقیم کاربر («فعلاً با همین کارت بریم جلو») | ۹ تست بدون شبکه (test_gate3_tools.py)؛ کل مجموعه ۱۵۲؛ اجرای واقعی Gate 3 روی ویندوز کاربر باقی مانده
- 2026-11-21 | D29 (اصلاحیهٔ 0.11.1): تحمل نبودِ Pillow در تست‌های رندر — گزارش کاربر از ویندوز: ۱۵۰ pass + ۲ fail با ModuleNotFoundError: No module named 'PIL' در test_render_pixels_916_and_169 و test_instagram_jpeg_smoke (playwright نصب بود ولی pillow نه). ریشه: این دو تستِ D27 الگوی محافظ‌سازی خود فایل (try/except ImportError در بقیهٔ محل‌های PIL) را نداشتند — فقط playwright را importorskip کرده بودند. اصلاح: pytest.importorskip("PIL", reason="render extras not installed") در هر دو + افزودن pillow>=10.0 به extras رندر pyproject (pip install -e ".[render]" حالا آن را می‌آورد؛ کد src همچنان به PIL نیاز ندارد — فقط راستی‌آزمایی پیکسلی تست‌هاست) | گزارش خطای مستقیم کاربر (pytest روی ویندوز) | بازتولید دقیق خطا در سندباکس: بدون pillow → ۲ skip + ۴۸ pass؛ با pillow → ۱۵۲ pass
- 2026-11-21 | D30 (نسخهٔ 0.11.2): retry خطای گذرا در فراخوانی LLM — گزارش کاربر از اجرای واقعی daily روی ویندوز: هر دو fixture آن روز FAIL شد با `ReadTimeout` و `503 Service Unavailable` (سرویس LLM گوگل)؛ رفتار pipeline درست بود (ایزولاسیون خطا، خلاصهٔ صادق، exit code=1) ولی هر لرزش گذرای سرویس یعنی از‌دست‌رفتن پست آن بازی تا اجرای دستی دوباره. اصلاح: `OpenAICompatibleLLM._chat` — تا `max_attempts` (پیش‌فرض 3) با backoff نمایی (`backoff_seconds`، پیش‌فرض 5s) روی `httpx.TransportError` (شامل ReadTimeout/ConnectTimeout) و statusهای 429/500/502/503/504؛ خطای پایدار (۴xx) همان‌جا raise؛ آخرین تلاش هرچه شد همان بالا می‌رود؛ قابل تنظیم از env با `LLM_MAX_ATTEMPTS`/`LLM_BACKOFF_SECONDS` (بدون تغییر کد)؛ یک خط انگلیسی per retry در کنسول. ضمناً WARN تازگی ۱۳روزهٔ همان اجرا = وقفهٔ ملی نوامبر (آخرین بازی CSV: 8 نوامبر، بازی بعدی: 21-22 نوامبر) — رفتار درست، در GATE3_RUNBOOK ثبت شد | گزارش مستقیم کاربر (خروجی daily) | ۷ تست بدون شبکه (test_llm_transient_retry.py: timeout-then-success، 503-then-success، تسلیم پس از max_attempts با backoff 5s/10s، 503 در آخرین تلاش، بدون retry روی 4xx، مسیر کامل generate، env override)؛ کل مجموعه ۱۵۹

## تغییرات نسخهٔ ۸ (۱۵ نوامبر ۲۰۲۶)
- 2026-11-15 | D4 بازنگری: منبع اصلی داده = football-data.co.uk (xG/آمار) + football-data.org (بازی/جدول)؛ API-Football فقط fallback پولی | پلن رایگان API-Football به فصل‌های ۲۰۲۷–۲۰۲۶ و ۲۰۲۶–۲۰۲۵ دسترسی ندارد؛ راستی‌آزمایی زنده در سند «تحلیل منابع داده» | Gate 2
- 2026-11-15 | D5 پابرجا: xG فقط از football-data.co.uk با provider یکتا؛ قاعدهٔ عدم ادغام xG دو provider در metrics.py و sync.py برقرار | برند = xG | بازنگری در Gate 2
- 2026-11-15 | D20: نگاشت نام تیم‌ها در config/team_mapping.json (نه هاردکد)؛ فصل جدید = تغییر CURRENT_SEASON_START + افزودن تیم‌های صعودکرده | سه سیستم نام متفاوت (CSV کوتاه/استاندارد/fdo id) | هر تابستان

## D31 — جایگزینی رندر کارت‌های پیش‌ازبازی و پس‌ازبازی با موتور قالب استودیویی مستقیم (`studio_templates/`) (2026-11-21)

- **تصمیم:** به جای بازنویسی جداگانهٔ قالب‌های Jinja، فایل‌های HTML استودیو (`studio_templates/pre_match.html` و `studio_templates/post_match.html`) عیناً به‌عنوان منبع طراحی قرار گرفتند و موتور `src/xgpedia/render/studio_engine.py` مستقیماً از روی آن‌ها خروجی نهایی را با داده‌های واقعی می‌سازد.
- **اولویت ماژول‌ها (فقط با دیتای کامل و واقعی):**
  - پیش‌ازبازی: `radar` → `keyduel` → `signals` → `wave` → `trend10` → `stats` → `poisson`.
  - پس‌ازبازی: `xgrace` → `shotmap` → `momentum` → `efficiency` → `toprated` → `motm` → `stats`.
- **انتقال به کپشن:** متن «باید حواسشون بهش باشه» (`watchout`) و «روایت آماری و گره تاکتیکی بازی» (`autopsy`) هرگز روی کارت نمایش داده نمی‌شوند و به‌صورت خودکار در متن کپشن قرار می‌گیرند.
- **خودبسندگی و ضدسرریز:** فونت‌های محلی و CSS پشتیبان Tailwind درون HTML خروجی جاسازی می‌شوند، لینک‌های خارجی CDN حذف می‌شوند و نیم‌فضاهای خالی (`orphan half-width`) به‌صورت خودکار تمام‌عرض می‌شوند.

## D32 — خودکارسازی کامل بازی‌های امروز در ربات تلگرام و ترمینال + زمان‌بندی ۲۴ ساعته + پالایش سبک فارسی (2026-11-21)

- **گردش‌کار یک‌دکمه‌ای/یک‌دستوری:** `src/xgpedia/today_workflow.py` + پنل تعاملی ادمین در `telegram_bot.py` + دستورهای `python run.py today` و `python run.py bot`.
- **زمان‌بندی انتشار ۲۴ ساعته تهران:** جدول `scheduled_publishes` در `db.py` با ورودی `HH:MM` (مانند `09:35`) و حلقهٔ زمان‌بند پس‌زمینه درون ربات تلگرام (هر ۱۵ ثانیه).
- **گزارش‌دهی دقیق خطاها:** هر مرحله (`sync_results`، `sync_fixtures`، `facts`، `editorial`، `render`، `publish`) خطای دقیق و علت آن را به‌وضوح به ادمین گزارش می‌دهد.
- **سبک فارسی طبیعی:** حذف عبارت‌های فنی مثل `(n=10)` از `prompt.py` و افزودن دروازهٔ `style` در `validate.py`.

## D33 — منابع رایگان تکمیلی برای فعال‌سازی ماژول‌های اولویت بالا (رادار، مهرهٔ کلیدی، +EV و نقشه شوت) (2026-11-22)

- **تطابق نام تیم‌ها (`canonical_team_name`):** نگاشت خودکار نام‌های خام `football-data.org` (مانند `Liverpool FC`، `Hull City AFC`) به نام‌های استاندارد `football-data.co.uk` و `team_identities.json`.
- **رادار ۶ محوره تاکتیکی (`radar`):** محاسبهٔ صدک واقعی بین تیم‌های لیگ از آمار DB (همراه با PPDA و Deep از Understat در صورت دسترس‌پذیری).
- **مهرهٔ کلیدی و نقشه شوت (`understat.py`):** اسکرپ JSON عمومی رایگان Understat (بدون کلید API) با تحمل کامل خطا.
- **سیگنال‌های ارزش بازار (`+EV`):** خواندن ضرایب واقعی بوک‌میکرها از فایل رایگان `football-data.co.uk/fixtures.csv` و ذخیره در جدول `fixture_odds`.

## D34 — معماری ماژولار و یکپارچهٔ کارت‌ها (`card_kit`) + تکمیل هدر + کاستومایزر تعاملی ربات (2026-11-22)

- **قالب پایهٔ یکپارچه (`src/xgpedia/render/card_kit/base_shell.py`):** همهٔ کارت‌ها (پیش‌بازی، پس‌بازی و کارت‌های آتی) روی یک پوستهٔ پایهٔ واحد برگرفته از `Pre-Match.html` (پس‌زمینهٔ Deep Navy `#0D1730`، زمین چمن SVG، هدر دوخطی کامل، فوتر یکسان و فونت‌های توکار `.woff2` بدون CDN و بدون JS) رندر می‌شوند.
- **ماژول‌های جداگانه و بهینه برای نیم‌عرض و تمام‌عرض (`card_kit/modules/`):** هر ماژول (`radar`، `trend10`، `wave`، `stats`، `keyduel`، `poisson`، `signals`، `xgrace`، `shotmap`، `momentum`، `efficiency`، `toprated`، `motm`) در فایل مجزا با `viewBox` و `preserveAspectRatio="xMidYMid meet"` اختصاصی برای `half` و `full` و کلاس `fit-svg` پیاده‌سازی شده تا هیچ نمودار یا متنی در هیچ فرمتی (`4:5`، `9:16`، `16:9`) بریده نشود.
- **تکمیل اطلاعات هدر و فوتر:** افزودن `config/team_venues.json` (ورزشگاه و سرمربی ۲۰ تیم لیگ برتر) و ذخیرهٔ واقعی `matchday` در `db.py` و `sync.py` برای نمایش هفتهٔ واقعی بازی، نام ورزشگاه، سرمربی‌ها و برچسب پخش زنده (به‌جای `W9` ثابت).
- **کاستومایزر تعاملی در ربات تلگرام (`telegram_bot.py` + `today_workflow.py`):** پس از انتخاب بازی، ادمین فقط ماژول‌های دارای دادهٔ واقعی را می‌بیند و می‌تواند پیش از ساخت کارت، هر ماژول را روشن/خاموش کند، عرض آن را بین نیم‌عرض (`½`) و تمام‌عرض (`۱`) تغییر دهد و فرمت (`4:5`/`9:16`/`16:9`)، حالت هدر (`کامل`/`فشرده`) و شبکهٔ پخش زنده را انتخاب کند.

## D35 — رفع هنگ رندر ربات + جدول پخش صداوسیما + کش هوشمند API + ویرایش و تولید مجدد متن (2026-11-22)

- **رفع هنگ Playwright در ربات تلگرام (`render_png.py` + `today_workflow.py` + `telegram_bot.py`):** جایگزینی اجرای تودرتوی `asyncio.run` داخل `asyncio.to_thread` با `generate_match_post_async` (اجرای مستقیم `await render(...)` روی event loop اصلی با timeout صریح و گزارش زندهٔ ۳ مرحله‌ای به ادمین).
- **تشخیص خودکار پخش زنده (`src/xgpedia/providers/irib_conductor.py`):** اسکرپ رایگان جدول پخش `https://varzeshtv.ir/conductor` و `https://tv3.ir/conductor` با نرمال‌سازی حروف/ZWJ و فیلتر برنامه‌های تکراری، ذخیره در `fixture_broadcasts` و پیش‌انتخاب خودکار در کاستومایزر و هدر کارت.
- **کش هوشمند دیتابیس (`sync_cache`):** جلوگیری از درخواست‌های تکراری API (`football-data.org`، `football-data.co.uk`، `Understat`، صداوسیما) وقتی داده‌های همان روز در بازهٔ TTL در دیتابیس موجود باشند؛ همراه با دکمهٔ «⚡ دریافت اجباری از API».
- **تولید مجدد و ویرایش متن با توضیح ادمین (`llm_provider.py` + `draft.py` + `today_workflow.py` + `telegram_bot.py`):** دکمه‌های «🔄 تولید مجدد متن» و «✏️ ویرایش متن با توضیح» روی پیش‌نمایش پست (بازنویسی با حفظ اعداد و اعتبارسنجی ۷ دروازه‌ای بدون نیاز به رندر مجدد تصویر).

## D36 — زنجیرهٔ پشتیبان چندارائه‌دهندهٔ رایگان متن (LLM) + روتر رایگان تصویر و ویدیو باکیفیت (2026-11-22)

- **روتر چندمدلی/چندارائه‌دهندهٔ LLM (`MultiProviderLLM` در `src/xgpedia/editorial/llm_provider.py`):**
  - ترتیب اولویت Gemini روی آدرس رسمی OpenAI-compatible (`https://generativelanguage.googleapis.com/v1beta/openai`): `gemini-4-hydrogen` ← `gemini-4-neon` ← `gemini-3.8-flash` ← `gemini-3.6-flash` ← `gemini-3.5-flash-lite` ← `gemini-2.5-flash`.
  - پشتیبان‌های رایگان با کیفیت فارسی عالی (فعال‌سازی خودکار با کلید در `.env`): Groq (`qwen/qwen3.8-27b`)، OpenRouter (`google/gemma-4-31b-it:free`)، Cohere (`command-a-03-2025` / `c4ai-aya-expanse-32b`)، Mistral AI، NVIDIA NIM، Cloudflare Workers AI و Z.ai.
  - پشتیبان‌های اضطراری بدون نیاز به کلید (`OVHcloud Qwen3.5-397B-A17B`، `Kilo Code`، `LLM7.io`) برای جلوگیری از توقف روی خطای `429`/`503`.
- **روتر رایگان تصویر و ویدیو باکیفیت (`src/xgpedia/media/free_media.py`):**
  - تصویر: Cloudflare FLUX.1 ← Replicate FLUX ← Together FLUX ← Stability Core ← Hugging Face FLUX ← Pollinations FLUX (نامحدود و بدون کلید).
  - ویدیو: Replicate Wan 2.1 ← Hugging Face Wan 2.1 ← موتور محلی FFmpeg Ken-Burns (تبدیل کارت PNG یا تصویر به ویدیوی 1080p بدون واترمارک).
- **دستورهای CLI و راهنمای راه‌اندازی:** افزودن `llm-status`، `gen-image` و `gen-video` به `run.py` و راهنمای گام‌به‌گام `docs/FREE_AI_SETUP_FA.md`.

## D37 — دریافت زنده و دائمی سرمربی و ورزشگاه از `football-data.org` (حذف کامل هاردکد) (2026-11-22)

- **پرووایدر (`football_data_org.py`):** افزودن متد `teams()` برای فراخوانی `/v4/competitions/PL/teams` (رایگان، ۱ درخواست در روز با کش ۲۴ ساعته در `sync_cache`).
- **دیتابیس (`db.py` + `sync.py`):** افزودن جدول `team_metadata (team, season, venue_en, coach_en, provider, collected_at)` و تابع `sync_team_metadata()`.
- **حذف کامل هاردکد سرمربی:** در `config/team_venues.json` دیگر هیچ سرمربی‌ای به تیم قفل نشده؛ `build_match_facts()` سرمربی را فقط از دادهٔ زندهٔ `team_metadata` می‌خواند (در صورت وجود ترجمهٔ فارسی نام همان سرمربی آن را فارسی نمایش می‌دهد و برای هر سرمربی جدید، نام واقعی API را نمایش می‌دهد؛ اگر دادهٔ زنده نباشد خالی می‌ماند و هرگز نام قدیمی/ساختگی نشان نمی‌دهد).

## D38 — فعال‌سازی کامل همهٔ ۷ ماژول پیش‌بازی از منابع رایگان + لوگوی واقعی برند + منوی تاشو/دائمی ربات (2026-11-22)

- **فعال‌سازی ماژول‌های `keyduel`، `signals` (+EV) و `wave` (موج ۱۵ دقیقه‌ای) به‌صورت رایگان:**
  - افزودن پرووایدر رایگان و بدون کلید `src/xgpedia/providers/espn_free.py` برای استخراج ضرایب زنده (`odds`)، ستاره‌های تیم (`leaders`) و توزیع واقعی ۶ بازهٔ ۱۵ دقیقه‌ای گل‌ها (`wave`).
  - افزودن `FootballDataOrg.scorers()` (`/v4/competitions/PL/scorers`) برای تأمین مطمئن `keyduel` بدون محدودیت کلودفلر، و اصلاح نگاشت نام تیم و فرمت تاریخ در `football_data_couk.py`.
  - افزودن `wave_json` به `team_enrichments` و `wave` به `TeamSide` و ادغام چندمنبعی در `_team_enrichment_from_db()`.
- **لوگوی واقعی و اصلاح فاصلهٔ فوتر (`base_shell.py` + `cards.py` + `post_match_cards.py`):** جایگزینی لوگوی واقعی `brand/logo/svg/logo.svg` در گوشهٔ بالا چپ کارت و افزایش `+6px` فاصلهٔ عمودی فوتر `@XGPedia` از گوشه‌های قرمز پایین.
- **منوی تاشو و دائمی ربات (`telegram_bot.py`):** افزودن `ReplyKeyboardMarkup(is_persistent=True, resize_keyboard=True)` با ۶ دکمهٔ پرکاربرد در پایین چت و دکمهٔ اینلاین `🏠 منوی اصلی` برای نویگیشن سریع.

### D39 — باز کردن همهٔ ۷ ماژول پیش‌ازبازی + جابه‌جایی عمودی + پیش‌نمایش شماتیک + اعتبارسنجی سخت‌گیرانهٔ نیم‌عرض (v0.20.0)
- **FPL Official Public API (`src/xgpedia/providers/fpl_free.py`)**: افزودن منبع رایگان رسمی لیگ برتر انگلیس (`fantasy.premierleague.com/api/bootstrap-static/` بدون نیاز به API Key) با شاخص‌های واقعی Opta (`expected_goal_involvements`, `goals_scored`, `assists`, `minutes`) برای پر کردن ماژول **مهره کلیدی (`keyduel`)** در همهٔ ۲۰ تیم لیگ برتر.
- **CSV HT/FT Wave (`compute_wave_from_csv` در `football_data_couk.py`)**: استخراج خودکار ماژول **موج زمانی ۱۵ دقیقه‌ای (`wave`)** از تفکیک واقعی گل‌های نیمهٔ اول (`HTHG/HTAG`) و نیمهٔ دوم (`FTHG/FTAG`) در `E0.csv` بدون هیچ درخواست HTTP اضافه.
- **جابه‌جایی عمودی (`⬆️`/`⬇️`) و پیش‌نمایش شماتیک (`<pre>`)**: در پنل کاستومایزر تلگرام، کاربر می‌تواند ترتیب عمودی ماژول‌ها را تغییر دهد و چیدمان مکانی کارت نهایی را لحظه‌به‌لحظه در قالب شماتیک ببیند.
- **اعتبارسنجی سخت‌گیرانهٔ نیم‌عرض (`validate_half_width_layout`)**: اگر ماژول نیم‌عرضی جلویش خالی باشد (بدون جفت)، به جای تمام‌عرض شدن خودکار، در پیش‌نمایش شماتیک علامت `⚠️ جای خالی!` نمایش داده می‌شود و هنگام زدن دکمهٔ ساخت، خطای صریح به کاربر اعلام می‌شود.

### D40 — سرمربی زنده از ویکی‌پدیا + اخبار مهم بازی در کپشن + شروع از مدل دلخواه LLM + سیگنال طلایی ارزش + اصلاح هفته‌های روند xG (v0.21.0)
- **سرمربی زنده و همیشه فارسی (`src/xgpedia/providers/live_intel_free.py` + `config.py`)**: استخراج لحظه‌ای سرمربی فعلی تیم‌ها از Infobox ویکی‌پدیای انگلیسی و ترجمهٔ خودکار از ویکی‌پدیای فارسی (`langlinks`) + دیکشنری گسترده + آوانویسی خودکار، تا تغییرات لحظه‌ای سرمربی‌ها (اخراج/استخدام) هرگز جا نماند و نام انگلیسی روی کارت ظاهر نشود.
- **تزریق اخبار مهم ۷ روز اخیر در کپشن (`fetch_match_breaking_news`)**: دریافت رایگان تیترهای واقعی دو تیم از Google News RSS و BBC Sport RSS و انتقال آن در کلید `recent_news` به LLM برای پوشش طبیعی رویدادهای مهم (اولین بازی سرمربی جدید، مصدومیت، محرومیت).
- **تنظیم مدل شروع LLM + کول‌داون خودکار (`LLM_START_INDEX` + منوی `⚙️ تنظیم مدل شروع هوش مصنوعی`)**: امکان شروع فوری از هر مدل (مثلاً `#4 gemini-3.6-flash`) هم از `.env` و هم از داخل ربات تلگرام، همراه با کول‌داون ۱۵ دقیقه‌ای برای مدل‌های 429/503/Timeout و کاهش timeout به ۲۲ ثانیه.
- **ارتقای سیگنال‌های ارزش (`cards.py` + `signals.py` + `base_shell.py`)**: بررسی ۸ بازار متنوع (1, X, 2, 1X, X2, O2.5, U2.5, BTTS)، نمایش صرفاً ۲ تا ۳ سیگنال واقعاً با ارزش مثبت، افکت طلایی ویژه (`.er-gold` / `.egold`) برای موارد بسیار با ارزش (`EV >= 8%`) و برچسب صریح «ارزش منفی» برای مقادیر منفی.
- **اصلاح هفته‌های روند xG (`trend10.py` + `sync.py`)**: فیلتر فصل جاری برای `xg_series` و جهت‌دهی صحیح `direction="rtl"` روی برچسب‌های `هـ۲..هـ۱۱` و توضیح محور افقی.
- **دکمه‌های خوانای کاستومایزر تلگرام (`telegram_bot.py`)**: جدا کردن دکمهٔ نام کامل ماژول در یک ردیف تمام‌عرض و قراردادن ۳ دکمهٔ کنترل (`عرض`، `⬆️ بالا`، `⬇️ پایین`) در ردیف فشردهٔ زیر آن.

### D41 — رفع قطعی باگ ۲ ماژول باقی‌مانده (wave/keyduel) + اصلاح اعداد هفته روند xG + صفت خلاقانه هدر (v0.22.0)
- **رفع باگ مسیر CSV برای `wave`**: استفاده از مسیر واقعی `saved_csv_path` برگشتی از `fetch_season_rows` به‌جای مسیر اشتباه `E0_2026.csv`، تا ماژول موج زمانی ۱۵ دقیقه‌ای (`wave`) در هر همگام‌سازی برای هر ۲۰ تیم ذخیره شود.
- **تضمین ۱۰۰٪ `keyduel`**: اجرای همزمان `football-data.org/scorers` (که همیشه 200 OK است) کنار FPL Official در `_default_sync_understat`.
- **اصلاح اعداد هفته در `trend10`**: حذف حرف `ه`/`هـ` که در فونت وزیرمتن شبیه عدد `۵` خوانده می‌شد و نمایش عدد صحیح و خالص هفته‌های واقعی (`۲`..`۱۱`) با برچسب `هفته` در ابتدای محور + حذف کامل خط توضیحی پایین نمودار.
- **صفت توصیفی خلاقانه در هدر (`_creative_match_descriptor`)**: جایگزینی عبارت تکراری «پیش‌بازی آماری» با برچسب‌های جذاب و متناسب با هر بازی (دربی‌ها، نبرد سنگین‌وزن‌ها، نبرد دو خط حمله آتشین، شطرنج تاکتیکی و بسته، دوئل میلیمتری آماده‌ها و...).

### D42 — بازبینی کامل کد، رفع باگ SQL ذخیرهٔ سرمربی ویکی‌پدیا و یکپارچه‌سازی ساختار پوشه‌ها (v0.23.0)
- **رفع باگ کلیدی `sync_live_coaches_for_teams`**: اصلاح `ON CONFLICT(team, season)` به `ON CONFLICT(team, season, provider)` مطابق کلید اصلی `team_metadata`، و ارتقای `_team_live_metadata` برای ادغام هوشمند سرمربی زنده از `wikipedia-live` با ورزشگاه از `football-data.org`.
- **تکمیل `.env.example`**: مستندسازی کامل متغیرهای `LLM_START_INDEX`، `LLM_SKIP_MODELS`، `LLM_TIMEOUT_SECONDS`، `LLM_COOLDOWN_SECONDS`، `LLM7_API_KEY` و `XGPEDIA_SEASON_START`.
- **ساختاربندی تمیز مستندات**: انتقال سندهای قدیمی به `docs/archive/` و متمرکزکردن سند جامع پروژه در `docs/PROJECT_BIBLE_AND_ROADMAP.md` کنار `START_NEW_CHAT_PROMPT.md` در ریشه.

### D43 — ثبت قالب پیش‌فرض رسمی کارت پیش‌ازبازی برای خودکارسازی (v0.24.8)
- **چیدمان پیش‌فرض (`DEFAULT_PRE_MATCH_TEMPLATE` در `studio_engine.py`):**
  - ردیف ۱: **رادار تاکتیکی (`radar`، نیم‌عرض `½`)** کنار **روند xG اخیر (`trend10`، نیم‌عرض `½`)**
  - ردیف ۲: **سیگنال‌های ارزش (`signals`، تمام‌عرض `۱`)**
- **هدر و پخش زنده:** هدر همیشه در حالت کامل (`header_mode = "full"`)؛ پخش زنده خودکار از کنداکتور صداوسیما (`شبکه سه` / `شبکه ورزش`) و در صورت نبودن، به‌طور پیش‌فرض **«پخش آنلاین»**.

### D44 — ثبت قالب پیش‌فرض رسمی کارت پس‌ازبازی و حذف آمارهای تکراری (v0.25.3)
- **چیدمان پیش‌فرض (`DEFAULT_POST_MATCH_TEMPLATE` در `studio_engine.py`):**
  - هدر کامل (`header_mode = "full"`) با عنوان خلاقانه و متناسب با نتیجهٔ همان بازی (به‌جای عنوان ثابت «کالبدشکافی پس از بازی») و نام فارسی گلزنان.
  - ردیف ۱: **موج فشار (`momentum`، نیم‌عرض `½`)** کنار **آمار مسابقه (`stats`، نیم‌عرض `½`)**
  - ردیف ۲: **برترین‌های زمین (`toprated`، نیم‌عرض `½`)** کنار **دقت ضربه و دروازه‌بان (`efficiency`، نیم‌عرض `½`)**
- **حذف تکرار با هیرو و سایر ماژول‌ها:** حذف `xG` از `stats` و جایگزینی با **کیفیت هر شوت (`xG/شوت`)**؛ حذف `G−xG` از `efficiency` و جایگزینی با **دقت شوت در چارچوب (`٪`)**؛ جایگزینی چیپ‌های تکراری `MOTM` با **تهدید دروازه (`Threat`)** و **خلاقیت (`Creativity`)** واقعی Opta در کنار `xG + xA`.

## D45 — کارت «در چنین روزی» (On This Day Showreel V2 — حالت اسلایدی) و دستورالعمل دائم کارت‌های جدید
- **تاریخ**: ۲۰۲۶-۱۱-۲۳ (نسخه v0.26.0)
- **تصمیم**:
  1. کارت جدید **«در چنین روزی»** (`src/xgpedia/render/card_kit/on_this_day_card.py`) در حالت **اسلایدی (Slide-Based)** پیاده‌سازی شد: هر ۴ پوستر مستقل (`cover`, `tactical`, `collector`, `editorial`) × ۳ تم (`core`, `gold`, `noir`) × ۳ فرمت (`4:5`, `9:16`, `16:9`) × ۳ پس‌زمینه (`stadium`, `spotlight`, `pure`) به‌صورت ۱۰۰٪ آفلاین (بدون CDN، با فونت محلی و لوگوی SVG واقعی برند) حفظ شدند و ماژول‌های داخلی هر اسلاید به‌صورت جداگانه در ربات قابل روشن/خاموش کردن هستند.
  2. منبع دیتای رایگان، زنده و بدون API Key: **Wikimedia REST API** فارسی و انگلیسی (`fa/en.wikipedia.org/api/rest_v1/feed/onthisday/all/{MM}/{DD}`) با فیلتر دقیق فوتبال + آرشیو مستند محلی (`config/on_this_day_archive.json`). اصل `null ≠ 0` کاملاً رعایت می‌شود (بدون ساخت امتیاز یا مختصات تاکتیکی جعلی برای رویدادهای بدون دیتا).
  3. استاندارد دائم افزودن کارت‌های جدید: دو حالت رسمی **«اسلایدی»** (حفظ کامل تمام پوسترها + انتخاب ماژول‌های داخلی) و **«ماژولار»** (استخراج ماژول‌ها به رجیستری مشترک با تغییر سایز `1/½` و ترتیب).

## D46 — کارت «خبر فوری و رسمی» (PRO WIRE v2 — حالت اسلایدی)
- **تاریخ**: ۲۰۲۶-۱۱-۲۳ (نسخه v0.27.0)
- **تصمیم**:
  1. کارت جدید **«خبر فوری و رسمی»** (`src/xgpedia/render/card_kit/news_card.py`) در حالت **اسلایدی (Slide-Based)** پیاده‌سازی شد: هر ۴ پوستر مستقل (`cinematic` [پیش‌فرض], `magazine`, `wire`, `dossier`) × ۵ مود خبری (`breaking`, `official`, `transfer`, `exclusive`, `alert`) × ۴ فرمت (`4:5`, `9:16`, `1:1`, `16:9`) × ۵ رنگ‌پردازی تصویر (`cinema`, `crimson`, `navy`, `noir`, `raw`) به‌صورت ۱۰۰٪ آفلاین با هم‌ترازی دقیق چهارگوشهٔ قرمز و `+4px` فاصلهٔ عمودی بالا حفظ شدند و ماژول‌های داخلی (`seal`, `ticker`, `pitch`, `hl_box`, و ماژول‌های پایین `dock`) در ربات قابل انتخاب هستند.
  2. منبع دیتای ۱۰۰٪ رایگان و زنده (بدون API Key و بدون وابستگی به `requests`): ESPN Soccer Live News JSON API + BBC Sport Football RSS + The Guardian Football RSS (`src/xgpedia/providers/breaking_news_free.py`) در کنار ۵ پریست آماده (`config/news_presets.json`) با رعایت کامل `null ≠ 0`.

### یادداشت تکمیلی D46 (v0.27.1 — ترجمه ژورنالیستی + تصویر واقعی و نقشه راه تصاویر تولیدی)
- **ترجمهٔ خودکار فارسی روان ژورنالیستی**: اخبار زندهٔ انگلیسی (ESPN / BBC Sport / Guardian) پیش از رندر از طریق زنجیرهٔ LLM رایگان پروژه (`translate_news_item_to_persian`) به فارسی روان ژورنالیستی ترجمه می‌شوند (بدون عددسازی).
- **تصویر واقعی خبر**: تصویر اصلی خبر (`photoUrl`) به‌صورت خودکار دریافت و به Data URI آفلاین تبدیل می‌شود تا کارت با عکس واقعی همان خبر رندر شود.
- **برنامهٔ آینده (To-Do ثبت‌شده)**: در فازهای بعدی، پس از اتصال کامل خط تولید تصاویر اختصاصی/هوش مصنوعی، تصاویر واقعی فعلی با عکس‌های تولیدشده جایگزین خواهند شد.

## D47 — استودیو تولد فوتبالیست‌ها (Birthday Studio EDITION 2.0 — حالت اسلایدی، منحصراً Soccer)
- **تاریخ**: ۲۰۲۶-۱۱-۲۴ (نسخه v0.28.0–v0.28.1)
- **تصمیم**:
  1. کارت **استودیو تولد** (`src/xgpedia/render/card_kit/birthday_card.py`) در حالت **اسلایدی** با ۳ مود (`poster` [پیش‌فرض]، `career`، `spotlight`) × ۳ فرمت (`4:5`، `9:16`، `16:9`) × ۶ ماژول داخلی پیاده‌سازی شد.
  2. **قانون دائمی فوتبال (Association Football / Soccer ONLY)**: در `src/xgpedia/providers/birthday_free.py` و کل اکوسیستم، هرگونه بازیکن فوتبال آمریکایی (NFL)، استرالیایی (AFL)، کانادایی (CFL)، گیلیک یا راگبی با رجکس سخت‌گیرانه و شرط `strSport == "Soccer"` در TheSportsDB حذف می‌شود.
  3. **اکوسیستم دادهٔ چندمنبعی رایگان**: Wikimedia REST `onthisday/births` (زبان‌های EN/DE/ES — `fa` حذف شد چون 404 می‌داد) + کوئری سریع ۴.۵ ثانیه‌ای Wikidata SPARQL (`Q937857`) + پارسر چندپارامتری Wikipedia Infobox + TheSportsDB Free API (`123`/`3` + اختیاری `THESPORTSDB_API_KEY`) + پریست‌های آماده (`config/birthday_presets.json`).

## D48 — رادار نقل‌وانتقالات (Transfer Radar Studio — حالت ماژولار کامل + ذخیره ۵ قالب نام‌گذاری‌شده)
- **تاریخ**: ۲۰۲۶-۱۱-۲۴ (نسخه v0.29.0–v0.30.2)
- **تصمیم**:
  1. کارت **رادار نقل‌وانتقالات** (`src/xgpedia/render/card_kit/transfer_radar_card.py`) به صورت **ماژولار کامل** (در تراز Pre-Match) پیاده‌سازی شد: استخراج تک‌تک ماژول‌ها (`pipeline`, `package`, `verdict`, `rivals`, `fit`, `mvtrend`, `valuation`, `credibility`)، پشتیبانی از عرض نیم (`½`) و تمام‌عرض (`۱`)، جابه‌جایی ترتیب (`⬆️`/`⬇️`)، پیش‌نمایش شماتیک، و **کادر بالایی شفاف (`background:transparent`)** مطابق ۱:۱ با `transfer_radar.html` تا حلقه‌های رادار و هاله‌های رنگی پشت آن دیده شوند.
  2. **سیستم ذخیرهٔ تا ۵ قالب نام‌گذاری‌شده (`src/xgpedia/layout_templates.py`)**: ذخیرهٔ دائمی تا ۵ چیدمان دلخواه با نام در جدول `sync_cache` دیتابیس SQLite برای **هر خانوادهٔ کارت ماژولار** (متصل به Transfer Radar، Pre-Match و Post-Match).
  3. **اکوسیستم ۵ منبع رایگان RSS فوتبال + امتیاز داغی (`src/xgpedia/providers/transfer_radar_free.py`)**: The Guardian Transfer Window، BBC Sport Football، Sky Sports Football، CaughtOffside و 90min با امتیازدهی داغی `0..100` (`get_top_hot_transfer_rumors` آماده برای اتوماسیون آینده)، کدهای استاندارد ۳حرفی لاتین باشگاه (`_CLUB_CODE_MAP`: `ARS`, `RBL`, `CHE`, `PSG`, ...) و حذف خودکار نشت حروف سیریلیک/شرق‌آسیایی از خروجی LLM.

## D49 — استودیو دوئل «این یا اون؟» (This or That Showreel — حالت اسلایدی)
- **تاریخ**: ۲۰۲۶-۱۱-۲۴ (نسخه v0.30.0–v0.30.1)
- **تصمیم**:
  1. کارت **این یا اون** (`src/xgpedia/render/card_kit/this_or_that_card.py`) در حالت **اسلایدی** با ۴ چیدمان (`diagonal` [پیش‌فرض]، `split`، `cards`، `rapid`) و تطابق ۱:۱ با `this_or_that.html` (واترمارک شماره بزرگ، خط مورب نقطه‌چین موازی، جزئیات کامل پیراهن SVG، نشان فلزی، حلقه‌های رادار پس‌زمینه و باکس آیکون CTA) پیاده‌سازی شد.
  2. **پیشنهادهای جذاب و جدال‌انگیز (`src/xgpedia/providers/this_or_that_free.py` و `config/this_or_that_presets.json`)**: ۱۰ دوئل داغ ایرانی و جهانی (دایی × طارمی، زیدان × اینیستا، مسی × رونالدو، ساکا × یامال و...) + پیشنهادهای زندهٔ روز مسابقه + تولید دوئل سفارشی با LLM.

## D50 — استانداردهای دائمی v0.30.2 (تطابق ۱:۱، چرخش چندکلیدی LLM، هشتگ سراسری، صفحه‌بندی ربات)
- **تاریخ**: ۲۰۲۶-۱۱-۲۴ (نسخه v0.30.2)
- **قوانین غیرقابل‌تخطی ثبت‌شده برای تمام کارت‌های فعلی و آینده**:
  1. **تطابق گرافیکی ۱:۱ با قالب‌های HTML ارسالی**: هیچ جزئیات بصری (شفافیت کادرها، واترمارک، قوس، رادار، گرادیان، آیکون) هنگام پورت به `card_kit` نباید ساده‌سازی یا حذف شود.
  2. **فقط فوتبال (Association Football / Soccer)**: حذف مطلق NFL/AFL/CFL/Gaelic/Rugby.
  3. **استاندارد کامل کارت‌های ماژولار**: استخراج تک‌تک ماژول‌ها + نیم‌عرض/تمام‌عرض (`½`/`۱`) + ترتیب دلخواه (`⬆️`/`⬇️`) + ذخیره تا ۵ قالب نام‌گذاری‌شده.
  4. **اکوسیستم دادهٔ چندمنبعی رایگان + عدم وابستگی به `requests`**: برای هر کارت جدید، دادهٔ تمام بخش‌ها از چند منبع رایگان با `urllib.request`/`httpx` تأمین شود و `null ≠ 0` رعایت گردد.
  5. **چرخش چندکلیدی/چنداکانتی LLM و همگام‌سازی Timeout (`v0.27.3`)**: پشتیبانی از `VAR=k1,k2` و `VAR_2..VAR_20` + جفت‌های Cloudflare و `cancel_event` برای جلوگیری از خطای زودهنگام در ربات.
  6. **صفحه‌بندی اجباری ربات تلگرام** روی تمام لیست‌های در حال رشد + **هشتگ‌های مرتبط زیر همهٔ کارت‌ها** (`telegram_publish.py`) + **منبع لینک‌دار** + **کپشن ایمن ≤۱۰۲۴ کاراکتر** بدون برش وسط جمله.

## D51 — کارت ماژولار نمرات بازیکنان (Players Rating Studio — v0.31.0)
- پورت ۱:۱ `studio_templates/players_rating.html` به `src/xgpedia/render/card_kit/players_rating_card.py` (۱۰۰٪ آفلاین با فریم چهارگوشهٔ قرمز).
- ۴ ماژول مستقل (`pitch`, `subs`, `ranking`, `verdict`) با پشتیبانی کامل `½`/`۱`، جابه‌جایی ترتیب، تم‌های زمین (`turf`/`navy`/`gold`)، حالت زمین (`both`/`home`/`away`) و ذخیره تا ۵ قالب نام‌گذاری‌شده.
- تأمین دادهٔ رایگان از ESPN Soccer Summary API و پریست‌های `config/players_rating_presets.json` + دستور `/ratings`.

## D52 — کارت ماژولار جدول رده‌بندی (Standings Studio — v0.31.0)
- پورت ۱:۱ `studio_templates/standings.html` به `src/xgpedia/render/card_kit/standings_card.py` (۱۰۰٪ آفلاین).
- ۵ ماژول مستقل (`table`, `justice`, `quadrant`, `title_race`, `relegation`) با ۳ لنز (`classic`, `xpts`, `xg`)، ۴ برش (`top6`, `top10`, `full`, `bottom`)، هدر تاج صدرنشینی/فشرده و ۵ قالب نام‌گذاری‌شده.
- تأمین دادهٔ رایگان از ESPN Soccer Standings API + Understat (`xPTS`, `xG/90`, `xGA/90`) + شبیه‌سازی مونت‌کارلو قطعی + دستور `/standings`.

## D53 — کارت ماژولار آزمایشگاه مصدومیت (Injury Lab — v0.31.0)
- پورت ۱:۱ `studio_templates/injury_lab.html` به `src/xgpedia/render/card_kit/injury_card.py` (۱۰۰٪ آفلاین).
- ۷ ماژول مستقل (`anatomical`, `missed`, `timeline`, `impact`, `replacements`, `history`, `verdict`) با اسکنر آناتومی ۷ ناحیه، ۴ سطح شدت (`out`/`long`/`doubt`/`fit`) و ۵ قالب نام‌گذاری‌شده.
- تأمین دادهٔ رایگان از FPL Bootstrap/Fixtures API + فیدهای RSS فوتبال (منحصراً Soccer) + Wikimedia + دستور `/injury`.

## D54 — کارت ماژولار پروفایل فنی بازیکن (Player Card Studio — v0.31.0)
- پورت ۱:۱ `studio_templates/player_profile.html` به `src/xgpedia/render/card_kit/player_card.py` (۱۰۰٪ آفلاین).
- ۹ ماژول مستقل (`kpi`, `percentiles`, `scout`, `radar`, `pitchmap`, `form`, `xgchain`, `duels`, `similar`) با ۳ تم (`classic`/`gold`/`blueprint`)، هدر سینمایی/فشرده و ۵ قالب نام‌گذاری‌شده.
- تأمین دادهٔ رایگان از FPL Bootstrap + Element Summary API (صدک واقعی هم‌پستی‌ها، فرم ۶ بازی و شباهت کسینوسی DNA Match) + Wikimedia + دستور `/player`.

### D55 — کارت ماژولار «تقابل مستقیم تیم‌ها» (H2H Teams Studio — v0.32.0)
- **پورت ۱:۱ آفلاین** از `studio_templates/h2h_teams.html` در `src/xgpedia/render/card_kit/h2h_teams_card.py` با کرونوگراف ۲۴۰ درجه SVG و ۷ ماژول مستقل (`chronicle`, `balance`, `momentum`, `fortress`, `kings`, `dna`, `timing`).
- **دادهٔ واقعی رایگان**: `src/xgpedia/providers/h2h_teams_free.py` از ESPN Soccer Scoreboard + Summary (`headToHeadGames`) و Football-Data.org v4 (اختیاری) + پریست‌های `config/h2h_teams_presets.json`؛ دستور `/h2hteams`.

### D56 — کارت ماژولار «کارت بازیکن FC27» (FC27 Chrono Player Card — v0.32.0)
- **پورت ۱:۱ آفلاین** از `studio_templates/player_fc27.html` در `src/xgpedia/render/card_kit/player_fc27_card.py` با ۶ پوسته (`signature`, `persian` با اسطرلاب طلایی، `icon`, `tots`, `ucl`, `future`) و ۶ ماژول مستقل (`fc_card`, `per90`, `index_form`, `radar`, `heatmap`, `verdict`).
- **دادهٔ واقعی رایگان**: `src/xgpedia/providers/player_fc27_free.py` از FPL Official Bootstrap/Element-Summary + عکس رسمی فصل جاری لیگ برتر + TheSportsDB (`Soccer`-only) برای شماره پیراهن واقعی؛ دستور `/fc27`.

### D57 — کارت ماژولار «مقایسه دو بازیکن» (H2H Players Duel Studio — v0.32.0)
- **پورت ۱:۱ آفلاین** از `studio_templates/h2h_players.html` در `src/xgpedia/render/card_kit/h2h_players_card.py` با استیج دوئل، الماس VS و ۷ ماژول مستقل (`vitals`, `dna`, `radar`, `finishing`, `trend`, `impact`, `archetype`).
- **دادهٔ واقعی رایگان**: `src/xgpedia/providers/h2h_players_free.py` (جفت‌سازی خودکار هم‌پست‌های برتر FPL + عکس رسمی فصل جاری + TheSportsDB)؛ دستور `/h2hplayers`.

### D58 — کارت ماژولار «جدول گلزنان / کفش طلا» (Top Scorers Studio — v0.32.0)
- **پورت ۱:۱ آفلاین** از `studio_templates/top_scorers.html` در `src/xgpedia/render/card_kit/top_scorers_card.py` با ۶ ماژول مستقل (`leaderboard`, `insight`, `duel`, `radar`, `matrix`, `trajectory`).
- **دادهٔ واقعی رایگان**: `src/xgpedia/providers/top_scorers_free.py` از FPL Official Bootstrap (گل، Opta xG، دقایق، عکس رسمی) + Football-Data.org v4 (اختیاری)؛ دستور `/scorers`.

### D59 — کارت ماژولار «نتایج بازی‌های روز / ۲۴ ساعت اخیر» (Matchday Results Studio — v0.32.0)
- **پورت ۱:۱ آفلاین** از `studio_templates/matchday_results.html` در `src/xgpedia/render/card_kit/matchday_results_card.py` با ۶ ماژول مستقل (`featured`, `scoreboard`, `bento_grid`, `xg_divergence`, `awards`, `editorial`).
- **دادهٔ واقعی ۲۴ ساعته**: `src/xgpedia/providers/matchday_results_free.py` با فیلتر دقیق `is_finished_within_24h` (۱ ثانیه تا ۲۴ ساعت قبل) روی ۱۴ لیگ معتبر فوتبال در ESPN Soccer API (بدون xG جعلی، `null ≠ 0`)؛ دستور `/results`.
- **استاندارد فریم ۴ گوشه قرمز یکپارچه** در تمام ۵ کارت رعایت شده است (`pad_top=24/22/139`, `pad_bot=20/16/171`, `header 12px 36px 8px`, `stage 8px 40px`, `footer 10px 44px 10px`).

## مرحلهٔ دوم (Stage Two) — فاز ۱: پایه و ایمنی (2026-12-25)

محدودهٔ کار مطابق سند `XGPedia_Implementation_Handover.md`: فاز ۱ نقشهٔ راه (تسک‌های TEST-03، BUILD-03، BUILD-01، DEPS-01، DEPS-02 و DATA-06) تا گیت G1 و توقف پیش از فاز ۲ برای تأیید مالک. کد پایه درخت تحویلی H0 است (تصمیم U1) و با تگ `h0` روی کامیت `cf4863a` ثبت شده است. هیچ فایلی زیر `src/` در این فاز تغییر نکرده است؛ تغییرات فقط در `pyproject.toml`، `requirements.lock`، `tests/conftest.py`، `tools/` و مستندات است.

### ثبت تصمیم‌های مالک — U1 تا U12 (پاسخ 2026-12-25)

پاسخ مالک بدون تغییر (انگلیسی) و تفسیر آن فارسی آمده است. این تصمیم‌ها تا وقتی مالک آن‌ها را تغییر ندهد معتبرند.

| شناسه | پاسخ مالک | تفسیر | اثر | فاز |
| --- | --- | --- | --- | --- |
| U1 | option 1 h0 as code baseline | درخت تحویلی H0 خط پایهٔ کد است؛ آرشیاف iteration-147 فقط منبع پورت اصلاح‌ها است. | تسک‌های کدی همهٔ فازها | ۱ |
| U2 | no implemention at all, return in another time, for now disable it | هیچ‌کدام از دو گزینه: جستجوی inline تلگرام فعلاً به‌صورت کنترل‌شده غیرفعال می‌شود و بعداً بازنگری می‌شود. | BUG-05 | ۲ |
| U3 | for now it is just for hobby and not business, no need to license. | برای استفادهٔ سرگرمی درِ لایسنس فعلاً لازم نیست؛ با کاربرد تجاری دوباره باز می‌شود. | بخش لایسنس SEC-01 و DATA-03 | ۶ |
| U4 | option 1 | `designs/pre_match_studio.html` و `designs/post_match_studio.html` به‌عنوان فایل تکراری حذف می‌شوند. | گام حذف BUILD-02 | ۴ |
| U5 | option 1 | سنتز صوت با NumPy رد می‌شود؛ صوت روی مسیر فعلی می‌ماند. | PERF-14 | ۵ |
| U6 | option 1 | قرنطینه به‌همراه جدول receipt جمع‌شونده، کانال‌به‌کانال و پشت feature-flag. | بخش انتشار DATA-05 | ۶ |
| U7 | make archive in a location and move files, delete from project tree but not totally. | سیاست «آرشیو به‌جای حذف»: فایل از درخت پروژه بیرون می‌رود ولی نگه داشته می‌شود؛ مکان پوشه در شروع فاز ۶ تأیید می‌شود (پیشنهاد پیش‌فرض: پوشهٔ هم‌سطح `XGPedia_archive` با امکان تغییر از محیط). | سیاست نگهداری DEBT-01 | ۶ |
| U8 | option 1, but last confirmation must be after test and real work without problem | هیچ importکنندهٔ بیرونی وجود ندارد؛ حذف‌ها تا تست واقعی مالک موقت‌اند و هرکدام دستور بازگشت دارد. **DEPS-02 و BUILD-01: قطعی — تأیید ۲۰۲۶-۱۲-۲۵ با 884 passed**؛ شرط U8 برای حذف‌های بعدی (QUAL-07، DEBT-01) پابرجاست. | گام‌های حذف QUAL-07، BUILD-01، DEPS-02 و DEBT-01 | ۱ به بعد |
| U9 | option 1 | چهار مورد رابط که کار نمی‌کنند به‌عنوان قابلیت واقعی وصل می‌شوند. | BUG-06، BUG-12، BUG-13، BUG-14 | ۲ |
| U10 | option 1 | helper توکن `football-data.org` یکسان می‌شود و نام قدیمی متغیر تقدم دارد. | DEPS-03 | ۴ |
| U11 | option 1 | مالک پیش از فاز ۷ runner ویندوز/CI، دارایی‌های واقعی، کانال تست تلگرام و پاسخ‌های ارائه‌دهنده را فراهم می‌کند؛ اعتبارنامه فقط از `.env` یا رازهای CI. | گیت‌های فاز ۷ | ۷ |
| U12 | option 1 | نام مستعار دانشنامه `ضد-حمله` به `ضدحمله` اصلاح می‌شود. | DATA-04 | ۶ |

### D60 — ثبت پایه و پین‌کردن محیط (TEST-03 + DEPS-01)

- **پایهٔ تست:** سه اجرای پیاپی کل مجموعه روی درخت H0 نتیجهٔ یکسان داد: ۸۳۷ تست موفق، ۰ شکست، ۰ خطا و ۲۵ تست ردشده (skip) از ۸۶۲ تست جمع‌آوری‌شده؛ مجموعهٔ نتایج هر سه اجرا بیت‌به‌بیت یکسان بود. زمان اجرا ۴۸٫۰، ۴۶٫۷ و ۸۱٫۷ ثانیه (اجرای سوم هم‌زمان با کار دیگری روی همان دیسک بود).
- **پوشش تست (خط پایه):** ۶۴٫۰۳ درصد روی ۱۸۳ فایل (۳۷٬۱۹۷ دستور، ۱۳٬۳۸۱ خط پوشش‌داده‌نشده). کم‌پوشش‌ترین فایل‌ها: `providers/api_football.py` (٪۰)، `publishers/encyclopedia_bot_ui.py` (٪۰)، `publishers/modular_cards_helpers.py` (٪۶٫۹)، `publishers/bot_studio_bday_transfer_tot.py` (٪۹٫۵) و `workflows/studio_core_generators.py` (٪۱۰٫۰)؛ در کل ۲۰ فایل زیر ۳۰ درصد پوشش هستند.
- **دلیل ۲۵ تست ردشده:** همه به کمبود دارایی محیطی وابسته‌اند، نه به خطای کد: ۱۷ تست `brand/crests`، ۴ تست `design_masters`، ۳ تست `brand/fonts` و ۱ تست `brand/backgrounds`. تا زمان تحویل دارایی‌های واقعی (U11) این عدد معیار مقایسه است و تغییرش زنگ خطر محسوب می‌شود.
- **محیط پین‌شده:** `requirements.lock` با ۵۱ پین دقیق برای Python 3.12 و نشانگرهای همه‌پلتفرمی (برای نمونه `colorama==0.4.6 ; sys_platform == 'win32'` که فقط روی ویندوز نصب می‌شود). اثبات بازتولید: یک venv تازه فقط از همین فایل ساخته شد؛ `pip check` بدون خطا، ۵۰ بسته روی لینوکس نصب شد (پین ۵۱‌ام مخصوص ویندوز است)، ۱۴ import از ۱۴ موفق و کل مجموعه ۸۵۹ موفق / ۰ شکست / ۲۵ ردشده در ۵۱٫۵ ثانیه بدون تغییر در درخت.
- **مرورگر:** Playwright 1.66.1 با Chromium build 1260 در مسیر جدا از درخت پروژه نصب شد؛ تست‌ها با `PLAYWRIGHT_BROWSERS_PATH` به آن مسیر اشاره می‌کنند.
- **پیش از A20 یک اجرای تست فایل `data/dev.sqlite` را در درخت می‌ساخت** (`tree_diff` اجراهای پایه: `added: data/dev.sqlite`)؛ این با D66 رفع شد و سه اجرای پایه بدون آن فایل قابل بازتولید هستند.

### D61 — نگه‌داشتن `python-dotenv` (DEPS-01)

- **پرسش:** آیا `python-dotenv` به‌خاطر هزینهٔ زمان راه‌اندازی از وابستگی‌ها حذف شود؟
- **اندازه‌گیری** با ۱۵ تکرار در مفسر تازه (میانهٔ زمان): مفسر خالی ۱۰٫۴۸ ms؛ `import dotenv` ۳۹٫۲۵ ms (خالص ۲۸٫۷۷ ms)؛ فراخوانی `load_dotenv()` روی آن ۲٫۴۴ ms بیشتر؛ `import src.xgpedia.config` ۴۱٫۷۴ ms (خالص ۳۱٫۲۶ ms). با `-X importtime` سهم تجمعی dotenv ۱۳٬۶۰۶ µs از ۳۰٬۰۳۲ µs در ۹۹ ماژول است (۴۵٫۳ درصد).
- **تصمیم:** وابستگی نگه داشته می‌شود. حذف آن برای حدود ۲۹ ms به ازای هر فرایند، قرارداد پیکربندی `.env` را عوض می‌کند و مطابق قید فاز ۱ نیازمند تأیید صریح مالک است.
- **بازمقیاس:** `python -I scripts/phase1/measure_dotenv_startup.py <tree> <python> 15`

### D62 — حذف `feedparser` از extra با نام `publish` (DEPS-02)

- **شواهد عدم استفاده:** در کل آرشیاف تحویلی H0 تنها یک ارجاع متنی به `feedparser` وجود دارد و آن هم خط اعلام وابستگی در `pyproject.toml` است؛ هیچ import یا استفاده‌ای در `src/`، `run.py`، `tests/`، اسکریپت‌ها و فایل‌های متنی دیگر نیست (بازمقیاس: `python -I scripts/phase1/scan_zip_mentions.py <handoff.zip> feedparser`).
- **تغییر:** نام بسته از `publish` در `pyproject.toml` و `requirements.lock` حذف شد و تست `tests/test_stage2_deps02_dependency_usage.py` این عدم استفاده را قفل می‌کند.
- **وضعیت طبق U8:** قطعی — تأیید ۲۰۲۶-۱۲-۲۵ با 884 passed.
- **بازگشت:** `git revert ca18fcb` و سپس ساختن دوبارهٔ `requirements.lock` با `uv pip compile`.

### D63 — حذف فایل صفر‌بایتی `{out.resolve()}` از ریشهٔ پروژه (BUILD-01)

- **مشاهده:** درخت تحویلی H0 در ریشه یک فایل صفر‌بایتی به نام `{out.resolve()}` داشت که نامش یک عبارت f-string پایتون است.
- **ردیابی منشأ:** در کل درخت H0 فقط یک متن این عبارت را دارد: خط چاپ نتیجه در `tools/build_handoff_zip.py:65` (`print(f"OK -> {out.resolve()} ...")`). زمان فایل در آرشیاف تحویلی ۲ دسامبر ۲۰۲۶ ساعت ۰۹:۱۳:۱۲ است، هم‌روز با ۷۱ ورودی دیگر آرشیاف. این با چسباندن بخشی از دستور چاپ در پوستهٔ ویندوز سازگار است؛ هیچ کدی این نام را نمی‌سازد یا نمی‌خواند.
- **تغییر:** فایل حذف شد و تست `tests/test_stage2_build01_no_stray_artifact.py` ساخته‌شدن دوبارهٔ آن را در ریشهٔ پروژه رد می‌کند (کامیت `f5a209f`).
- **وضعیت طبق U8:** قطعی — تأیید ۲۰۲۶-۱۲-۲۵ با 884 passed.
- **بازگشت:** `git checkout cf4863a -- "{out.resolve()}"`

### D64 — ساخت zip تحویل و فهرست SHA-256 از یک منبع واحد، به‌همراه اعتبارسنج انتشار (BUILD-03)

- **مسئله:** ابزار قبلی `tools/build_handoff_zip.py` zip می‌ساخت ولی هیچ فهرستی از محتوای آن نداشت؛ بررسی صحت zip تحویل ممکن نبود.
- **تغییر:** تابع `collect_files()` یک‌بار فهرست نهایی فایل‌ها را می‌سازد و هم zip و هم `MANIFEST.json` (قالب ۱: مسیر، اندازه و SHA-256 هر فایل) از همان لیست و همان بایت‌ها نوشته می‌شوند. ابزار پس از ساخت، zip را با `tools/release_validator.py` بازبینی می‌کند و اگر نتیجه سالم نبود با خطا خارج می‌شود.
- **اعتبارسنج:** `tools/release_validator.py` فقط با کتابخانهٔ استاندارد کار می‌کند و این‌ها را بررسی می‌کند: ناهمخوانی اندازه یا SHA-256، ورودی تکراری، ورودیِ فهرست‌نشده، خطای CRC، مسیر ناامن (`..`، مسیر مطلق، حرف درایو)، نبودن یا خرابی فهرست و تطابق نسخهٔ استخراج‌شده روی دیسک. کد خروج ۰ سالم، ۱ نامناسب و ۲ آرشیاف غیرقابل خواندن است.
- **آزمون:** ۱۰ تست در `tests/test_release_validator.py` (قرمز پیش از ساخت، سبز پس از ساخت).
- **اجرای واقعی روی درخت پروژه:** ۵۰۶ فایل و ۳٫۱۶ مگابایت؛ فهرست ۵۰۶ ردیف و نتیجهٔ اعتبارسنج `rows=506 mismatches=0 duplicates=0 unlisted=0 crc_errors=0 unsafe=0 result=OK`، روی نسخهٔ استخراج‌شده روی دیسک هم همان نتیجه. آرشیاف تحویلی قبلی مالک با این اعتبارسنج «فهرست موجود نیست» می‌گیرد (کد خروج ۱) چون فهرست ندارد.
- **کامیت:** `b1ab7ed`.

### D65 — ابزار و راهنمای مانور بازیابی دیتابیس (DATA-06)

- **هدف:** پیش از هر کار مهاجرت (تصمیم A16) ثابت شود که از یک دیتابیس نسخهٔ ۶ می‌توان نسخهٔ پشتیبان گرفت، به ۷ مهاجرت داد، به حالت ۶ برگرداند و دوباره به ۷ رساند، بدون از دست رفتن ردیف‌ها.
- **ابزار:** `tools/restore_drill.py` با دستور `python run.py restore-drill` (یا مستقیم با `--work-dir` و `--db`). کل مانور در پوشهٔ کاری جدا و روی یک کپی انجام می‌شود؛ دیتابیس اصلی فقط خوانده می‌شود و اثر انگشت آن پیش و پس از مانور مقایسه می‌شود.
- **۲۳ بررسی در سه بخش:** (الف) پشتیبان‌گیری و بازیابی سالم روی پایگاه نسخهٔ ۷؛ (ب) شبیه‌سازی پایگاه قدیمی نسخهٔ ۶، ساخت خودکار پشتیبان پیش از مهاجرت، افزودن پنج ستون مهاجرت (`fixtures.matchday`، `posts.draft_json`، `publishing_logs.platform`، `publishing_logs.error_detail`، `team_enrichments.wave_json`) و ثابت‌ماندن ردیف‌ها؛ (پ) بازگشت از پشتیبان و مهاجرت دوباره. هر بررسی نام دارد و در گزارش JSON می‌آید.
- **نتیجه در این محیط:** دو مانور واقعی، یکی روی پایگاه مصنوعی (۱۸ جدول، ۳ ردیف در هر جدول) و یکی روی یک کپی بیرونی با ردیف‌های بیشتر؛ هر دو `checks=23 failed=0 ... result=OK`.
- **محدودیت:** نسخهٔ ۶ واقعی در این محیط نبود؛ «پایگاه قدیمی» از طرح نسخهٔ ۷ بدون آن پنج ستون ساخته می‌شود. پیش از اولین مهاجرت واقعی (فاز ۶) مانور باید روی کپی واقعی دیتابیس مالک تکرار شود. حجم دادهٔ واقعی و اجرای هم‌زمان چند فرایند هم در این مانور آزموده نمی‌شود.
- **آزمون و راهنما:** ۵ تست در `tests/test_restore_drill.py`، از جمله یک آزمون منفی که خرابی عمدی پشتیبان را در دو بررسی شناسایی می‌کند. مراحل بازیابی واقعی در `docs/RESTORE_DRILL_RUNBOOK_FA.md` آمده است.
- **کامیت:** `31ed864`.

### D66 — ایزوله‌کردن مسیرهای نوشتنی تست و نگهبان درخت پروژه (A20)

- **هدف (تصمیم A20):** یک اجرای تست باید درخت پروژه را بیت‌به‌بیت بی‌تغییر بگذارد.
- **یافته پیش از تغییر:** هر اجرای مجموعه در درخت پروژه فایل `data/dev.sqlite` را می‌ساخت و پس از اجرا باقی می‌ماند؛ شش ثابت پوشهٔ کش ارائه‌دهنده‌ها و فایل دانشنامه هم مسیرهای ثابت داخل درخت داشتند.
- **تغییر در `tests/conftest.py`:** مسیر دیتابیس و پوشهٔ `RAW_PAYLOAD_DIR` به یک پوشهٔ موقت بیرون از درخت می‌روند؛ شش ثابت کش به یک پوشهٔ موقت هدایت می‌شوند؛ دانشنامه از یک نسخهٔ کپی خوانده می‌شود؛ در سه ماژول (`core/capability_telemetry.py`، `core/routine_runner.py`، `core/routine_manager.py`) تابع `_active_db_path` وقتی متغیر محیطی `DATABASE_PATH` خالی است دیگر به `data/dev.sqlite` داخل درخت برنمی‌گردد. همه‌چیز در پایان جلسه به حالت اول بازمی‌گردد.
- **نگهبان:** در پایان هر جلسه وضعیت درخت با پیش از آن مقایسه می‌شود؛ اگر فایلی تغییر کرده، اضافه یا حذف شده باشد، جلسه با پیام `A20: the test session changed the working tree (it must stay byte-identical):` شکست خورده اعلام می‌شود. کارکرد نگهبان با یک تست عمداً کثیف‌کننده ثابت و سپس حذف شد.
- **آزمون:** ۵ تست در `tests/test_stage2_a20_isolation.py` (قرمز پیش از تغییر، سبز پس از آن). مجموعهٔ کامل پس از تغییر: ۸۵۹ موفق، ۰ شکست، ۲۵ ردشده و `tree_diff` خالی.
- **یادداشت نگهداری:** هر اجرای مجموعه هنوز سه پوشهٔ موقت زیر `/tmp` (`xgp_v61_*`، `xgp_v61_sync_*`، `xgp_v64_*`) پاک نمی‌کند؛ آن‌ها بیرون از درخت پروژه‌اند و در این فاز دست نخوردند (نشانی‌ها: `tests/test_v61_post_match_7_modules_and_speed.py:151` و `:281` و `tests/test_v64_europa_league_real_data_sources.py:123`).
- **کامیت:** `ca610ff`.

### تأیید مالک — بسته‌شدن فاز ۱ (گیت G1) — 2026-12-25

- **اجرای مالک:** کل مجموعهٔ تست روی ویندوز با Python 3.14 → **884 passed / 0 failed / 0 skipped** (گزارش مالک).
- **U8:** حذف `feedparser` (DEPS-02 / D62) و حذف فایل صفر‌بایتی `{out.resolve()}` (BUILD-01 / D63) از «موقت تا تأیید مالک» به **قطعی — تأیید ۲۰۲۶-۱۲-۲۵ با 884 passed** تغییر کرد.
- **گیت G1:** کامل و تأییدشده. شروع اجرای فاز ۲ منوط به تأیید برنامهٔ فاز ۲ توسط مالک است.

## مرحلهٔ دوم — فاز ۲: مسائل بحرانی (2026-12-25)

| کد | تصمیم | دلیل | بازنگری |
|----|-------|------|---------|
| D67 | برنامهٔ فاز ۲ (۲۰ تسک در ۴ موج، گیت‌های G2-A، G2-B و G2) با تأیید مالک اجرا می‌شود؛ در BUG-01 تست «نبودن jinja2 در pyproject.toml» حفظ می‌شود | تأیید مالک 2026-12-25؛ حذف آن تست نگهبان وابستگی را از بین می‌برد | پایان فاز ۲ |
| D68 | SEC-02: رد DOCTYPE در خود پارسر (`core/safe_xml.py`)، نه جستجوی متن | فیلتر قبلی با کامنت بلند و با UTF-16 دور زده می‌شد | — |
| D69 | REL-07: claim ریلز داخل `db(immediate=True)` | تست دوپردازه‌ای پیش از اصلاح دو claim موفق می‌داد | — |
| D70 | DATA-03: رجیستری ناخوانا یا بدساختار = توقف با کد ۱ و بدون نوشتن؛ نبودن یا خالی‌بودن فایل = شروع تازه. ذخیرهٔ اتمی در REL-06 (فاز ۶) می‌ماند | جلوگیری از پاک‌شدن رجیستری عکس‌ها | فاز ۶ |

- **وضعیت موج ۱:** در سندباکس لینوکس (Python 3.12) کل مجموعه 880 passed / 0 failed / 25 skipped و `ruff` بدون خطا. گیت G2-A منتظر اجرای مالک روی ویندوز است.

### فاز ۲ — بسته‌شدن G2-A و موج ۲ (2026-12-25)

- **گیت G2-A:** بسته شد. اجرای مالک روی ویندوز (Python 3.14): **905 passed**، `ruff` بدون خطا.

| کد | تصمیم | دلیل | بازنگری |
|----|-------|------|---------|
| D71 | نگهبان A20 پوشه‌های `.pytest_tmp*` را نادیده می‌گیرد | با دستور `--basetemp=.pytest_tmp_run` خروجی خود pytest «تغییر درخت» گزارش می‌شد و کد خروج را خراب می‌کرد | — |
| D72 | BUG-05: handler جستجوی inline پاسخ خالی می‌دهد؛ `inline_query.py` دست نمی‌خورد | تصمیم U2. ایرادهای DB_PATH و team_name تا فعال‌سازی مجدد باقی است | هنگام فعال‌سازی مجدد |
| D73 | BUG-04: ماژول دوئل بدون دادهٔ واقعی رندر نمی‌شود | null ≠ 0 | — |
| D74 | BUG-06: نشان باشگاه از `cards._crest_data_uri`؛ خبر ویدیو از `breaking_news_free` و فقط تیتر فارسی‌شده | تصمیم U9؛ تیتر انگلیسی روی ویدیو نرود | — |

- **تست‌های قدیمی اصلاح‌شده:** `test_v9918` (نام تابع ناموجود را انتظار داشت)، `test_v9922` (وصل‌بودن جستجوی inline) و `test_v9923` (mock جفت status/body).
- **وضعیت موج ۲:** سندباکس 893 passed / 25 skipped. گیت G2-B منتظر اجرای مالک و Visual QA است.

### فاز ۲ — بسته‌شدن G2-B و موج ۳ (2026-12-26)

- **گیت G2-B:** بسته شد؛ مالک اعلام کرد همهٔ تست‌های موج ۲ روی ویندوز سبز بوده‌اند.

| کد | تصمیم | دلیل | بازنگری |
|----|-------|------|---------|
| D75 | ماژول‌های DNA، رادار و زمینِ دوئل بدون دادهٔ واقعی رندر نمی‌شوند (تأیید مالک) | مقدار ۵۰ و مناطق ثابت دادهٔ ساختگی بود | — |
| D76 | BUG-12: چهار toggle وصل شدند و پیش‌فرض آن‌ها **خاموش** است | خروجی پیش‌فرض کارت‌ها تغییر نکند | نظر مالک پس از دیدن لایه‌ها |

- **یادداشت بازتولید BUG-09:** ورودی: خلاصهٔ ESPN بازی `Chelsea – Liverpool`. نام فارسی تیم‌ها (`چلسی`، `لیورپول`) به `lookup_db_match_opta` می‌رسید و تطبیق نمی‌خورد؛ نام کوتاه بازیکن (`C. Palmer`) هم با `Cole Palmer` یکی نمی‌شد. اصلاح: کلید `name_en` برای تیم و بازیکن. ادعای «شناسهٔ ESPN» مشکلی نساخت.
- **وضعیت موج ۳:** گیت G2-C منتظر اجرای مالک.

### فاز ۲ — بسته‌شدن G2-C و موج ۴ (2026-12-26)

- **گیت G2-C:** بسته شد؛ مالک اعلام کرد همهٔ بررسی‌های موج ۳ موفق و سبز بوده‌اند.
- **موج ۴:** BUG-14، BUG-01، BUG-16 و BUG-17 انجام شد. هر ۲۰ تسک فاز ۲ کد و تست دارند.
- **یادداشت BUG-17:** در بارگذاری موفق، Pillow فایل را خودش می‌بندد؛ نشتی فقط هنگام خطای decode بازتولید شد.
- **امضاها:** امضای توابع عمومی در فایل‌های تغییرکرده نسبت به ابتدای فاز ۲ ثابت است (بررسی AST).
- **موارد باقی‌مانده برای بعد:**
  - جستجوی inline: ایرادهای DB_PATH و team_name تا فعال‌سازی مجدد (U2).
  - ذخیرهٔ اتمی رجیستری عکس‌ها: REL-06، فاز ۶.
  - تطبیق نام تیم در openfootball با نام‌های کوتاه (مثل `Man City`).
  - `BoundedTTLCache.update` و `setdefault` رکورد انقضا نمی‌سازند (خارج از دامنهٔ BUG-16).
- **گیت G2:** منتظر اجرای نهایی مالک.

### فاز ۲ — بسته‌شدن گیت G2 (2026-12-26)

- **گیت G2:** بسته شد؛ مالک اعلام کرد نتیجهٔ اجرای نهایی ویندوز کامل و سبز و بدون مشکل بوده است. فاز ۲ تمام شد.
- **گام بعد:** برنامهٔ فاز ۳ طرح جامع ارائه شود و اجرا فقط پس از تأیید مالک آغاز شود.

## مرحلهٔ دوم — فاز ۳: بازآرایی معماری (2026-12-26)

- **تأیید مالک:** برنامهٔ فاز ۳ با سه گیت (G3-A، G3-B، G3) تأیید شد. ملاک، کارت‌های تسک است نه متن بخش فاز ۳ طرح جامع.

| کد | تصمیم | دلیل | بازنگری |
|----|-------|------|---------|
| D77 | ترتیب: T0 و ARCH-03؛ سپس ARCH-06، ARCH-05، ARCH-04؛ سپس ARCH-07، ARCH-08، ARCH-01، ARCH-02، QUAL-01 | خط پایهٔ لایه‌ها (ARCH-05) باید پس از جابه‌جایی کد ARCH-06 ثبت شود | پایان فاز ۳ |
| D78 | تقسیم handlerهای `telegram_bot.py` و `modular_cards_bot.py` معوق می‌ماند (تأیید مالک) | ریسک بالا و بدون سود رفتاری | پس از فاز ۳ |
| D79 | T0: ابزار `tools/behavior_snapshot.py` جایگزین پیکرهٔ ۶۵۵۹ نتیجه است (parser دستور `run.py`، امضاهای `src`، HTML کارت‌های 4:5 و 9:16) | پیکرهٔ طرح جامع در پیوست‌ها نیست | — |
| D80 | ARCH-03: `router`، `log` و `_safe_cb_answer` به ماژول برگ `publishers/bot_core.py` رفتند؛ `_send_post_preview` در `telegram_bot` ماند و `bot_core` فقط واسط هم‌امضای دیرهنگام دارد | راه کارت (بردن import داخل تابع) عملی نبود؛ انتقال بدنه، وابستگی‌های زیادی را جابه‌جا و تست `make_transport` را می‌شکست | — |
| D81 | ARCH-03: اجرای `python -m` ماژول ربات را با نام کامل هم ثبت می‌کند تا دوباره اجرا نشود | پیش از این با `ImportError` شکست می‌خورد | — |

- **گراف import (`tools/import_graph.py`):** پیش از تغییر ۱۸۴ ماژول، ۳۳۵ یال top، یک چرخهٔ زمان import، SCC تنبل ۱۳۷. پس از تغییر ۱۸۵ ماژول، ۳۳۶ یال top، صفر چرخه، SCC تنبل ۱۳۸ (فقط عضویت `bot_core`).
| D82 | ARCH-06: منطق design masters به `src/xgpedia/design_masters.py` و `design_master_showcase.py` رفت (ریشهٔ بسته، نه `render/`)؛ دو فایل `tools/` پوستهٔ نازک‌اند | این ماژول همزمان `render` و `providers` را ترکیب می‌کند؛ زیر `render/` حدود ۲۵ یال رو به بالا اضافه می‌کرد | — |
| D83 | ARCH-05: قواعد رتبه‌ای در `docs/ARCHITECTURE_LAYERS_FA.md`؛ خط پایه ۷۷ یال رو به بالا در ۱۶ جفت‌لایه (`tools/layering_baseline.json`). پنج عدد کارت (۱۲، ۴، ۱۳، ۳، ۳۱) عیناً بازتولید شد | یال‌های موجود برگردانده نمی‌شوند؛ فقط افزایش ممنوع است | پس از هر کاهش |
| D84 | ARCH-04: دریافت و پارس پنج لیگ در `providers/espn_league_live.py`؛ نام‌ها، امضاها، کش جداگانه و خروجی هر ماژول حفظ شد (`tests/fixtures/arch04/expected.json`) | مرجع R4 در پیوست‌ها نبود؛ از روی کد فعلی نوشته شد | — |

- **بیرون از دامنه (فقط گزارش):** پارسر لیگ‌ها آمار یا نتیجهٔ نبودهٔ ESPN را `0` می‌گذارد (مغایر قانون null ≠ 0)؛ رفتار عمداً دست‌نخورده ماند.
| D85 | ARCH-07: وضعیت موتور روتین در `core/routine_state.py` و باز کردن SQLite در `core/sqlite_util.py`؛ همهٔ نام‌ها از `routine_runner` هم import می‌شوند. `routine_state` به گارد DB آزمایشی `conftest` اضافه شد | کارت گفته بود هیچ تستی نام‌های منتقل‌شده را patch نمی‌کند؛ گارد D66 این را نقض می‌کرد | — |

- **بیرون از دامنه:** `routine_manager` و `capability_telemetry` همان منطق `_active_db_path`/`_connect` را تکرار می‌کنند و می‌توانند بعداً از `sqlite_util` استفاده کنند.
| D86 | ARCH-08: `_build_layout_schematic` و `_short_mod_name` به `publishers/bot_layout_helpers.py` (بدون aiogram) رفتند و از `telegram_bot` هم import می‌شوند | تست‌پذیری بدون چارچوب ربات | — |
| D87 | ARCH-01: ثبت پیش‌نویس و ساخت فایل‌ها در `workflows/post_persistence.py`؛ آماده‌سازی داده، timeoutهای ۱۱۰/۹۰ ثانیه و پیام خطا در تولیدکننده‌ها ماند. رفتار ۲۵ تولیدکننده در ۴ سناریو با `tests/fixtures/arch01/expected.json` قفل است | — | — |

- **بیرون از دامنه (باگ، اصلاح نشد):** `generate_special_poster_post_async` همیشه در مرحلهٔ رندر شکست می‌خورد (`_render_sp` آرگومان `modules` را نمی‌پذیرد)؛ `routine_runner` آن را فراخوانی می‌کند.
- **بیرون از دامنه:** خطای رندر در مسیر ماژولار `post_id` را برنمی‌گرداند، در حالی که ردیف `draft` ساخته شده است.
| D88 | ARCH-02: گذر دوم xG در `providers/matchday_results_free.py` (فراخوانی به تفکیک لیگ پس از فراخوانی کلی) نگه داشته می‌شود؛ سقف `pending_espn[:10]` برای هر فراخوانی است و گذر دوم مازاد و ناموفق‌ها را کامل می‌کند. شاهد: `tests/test_stage2_arch02_matchday_enrichment.py`. کارت فایل را `studio_core_generators.py` نوشته بود که نادرست است | حذف آن ۴ بازی از ۱۴ را بدون xG می‌گذارد | هنگام تغییر سقف |
| D89 | ARCH-02: تقسیم هندلرهای ربات معوق (D78). دلیل کارت (اجرا نشدن تست aiogram) دیگر برقرار نیست | تصمیم مالک | پس از فاز ۳ |
| D90 | QUAL-01: توزیع دستورهای `run.py` با `set_defaults(func=...)`؛ ۱۶ شاخهٔ درون‌خطی به تابع `cmd_*` تبدیل شدند. help هر ۴۱ زیردستور بایت‌به‌بایت و exit codeها بدون تغییر. قواعد مرزبندی که متن طرح زیر QUAL-01 آورده در ARCH-05 پوشش داده شد | — | — |

- **پایان فاز ۳ در سندباکس:** 1053 passed، 25 skipped (نبود دارایی سنگین)، `layering OK`. موارد معوق: D78 و سه مورد «بیرون از دامنه» (null≠0 در پارسر لیگ‌ها، باگ پوستر ویژه، `post_id` در خطای رندر ماژولار) و تکرار `_connect` در دو ماژول.
| D91 | رفع باگ پوستر ویژه: آداپتر `_render_sp` حالا `modules` می‌پذیرد و `theme`/`modules` را به رندرر می‌دهد. چهار رکورد `special_poster` در `fixtures/arch01/expected.json` که رفتار خراب را ثبت کرده بودند به‌روز شد (تأیید مالک) | پیش از این همیشه در مرحلهٔ رندر شکست می‌خورد | — |

- **وضعیت پایان فاز ۳:** G3 روی ویندوز مالک سبز بود (1078 passed). پس از D91 انتظار 1079 passed. فاز بعد: فاز ۴ (گیت G4).

## مرحلهٔ دوم — فاز ۴: کیفیت کد و نگهداشت‌پذیری (2026-12-26)

| کد | تصمیم | دلیل | بازنگری |
|----|-------|------|---------|
| D92 | برنامهٔ فاز ۴ با سه گیت (G4-A حذف‌ها، G4-B ادغام‌ها، G4 بدهی‌ها) و چهار پاسخ مالک: (۱) در تداخل BUILD-02 با QUAL-05، موارد BUILD-02 می‌مانند؛ (۲) همهٔ ارائه‌دهنده‌ها هر دو نام توکن را می‌پذیرند و `FOOTBALL_DATA_API_KEY` مقدم است؛ (۳) حذف CSS بی‌مصرف (DEBT-05) با معیار یکسانی پیکسلی؛ (۴) تکرار sqlite در `routine_manager`/`capability_telemetry` وارد DEBT-02 می‌شود | تأیید مالک 2026-12-26 | پایان فاز ۴ |
| D93 | QUAL-07/U8: سیاهه با `tools/dead_name_inventory.py` ساخته و در `docs/inventory/` بایگانی شد؛ `_PLAYER_FA_MAP` به‌دلیل `getattr` در `identity_service` زنده است | حذف فقط پس از سیاهه | — |
| D94 | QUAL-04: هفت نام بی‌ارجاع در ارائه‌دهنده‌ها حذف شد | سیاهه: صفر ارجاع | — |
| D95 | QUAL-05: توابع و ثابت‌های مردهٔ لایهٔ رندر حذف شد، همراه importهایی که بی‌مصرف شدند؛ موارد BUILD-02 ماند | سیاهه: صفر ارجاع | — |
| D96 | QUAL-08: نه نام خصوصی بی‌ارجاع (۵ تابع و ۴ ثابت) حذف شد؛ `_PLAYER_FA_MAP` ماند | سیاهه: صفر ارجاع | — |
| D97 | QUAL-07: ۵۳ نام re-export بی‌مصرف و `_specs` حذف شد؛ شش نام مصرف‌شده و ثبت handlerها (با همان ترتیب) ماند | سیاهه: صفر ارجاع | — |
| D98 | گیت G4-A در سندباکس: ۱۱۵۳ موفق، ۲۵ ردشده و یک شکست زمان‌محور از قبل موجود؛ HTML کارت‌ها و CLI یکسان، فقط نام‌های حذف‌شده در امضاها. منتظر اجرای مالک | — | — |

- **بیرون از دامنه (گزارش):** `test_routine_forwards_tone_and_filters_leagues` بین ۲۲:۰۰ تا ۲۴:۰۰ تهران شکست می‌خورد (kickoff = اکنون + ۲ ساعت به روز بعد می‌افتد)؛ روی پایهٔ فاز ۳ هم رخ می‌دهد.
| D99 | G4-A روی ویندوز مالک سبز شد و بسته شد (2026-12-26). تست وابسته به ساعت (`test_routine_forwards_tone_and_filters_leagues`) با تأیید مالک روی ساعت ثابت ظهر تهران بسته شد؛ رفتار کد تغییر نکرد | ادعای تست همان است | — |
| D100 | QUAL-02: `_team_metric_avg(conn, team, metric, before_date)` مشترک شد؛ دو نام قدیمی wrapper ماندند (مصرف‌کننده دارند) | خروجی یکسان | — |
| D101 | QUAL-03: دو شاخهٔ A/B در `_apply_side_line` یکی شد | خروجی یکسان | — |
| D102 | QUAL-06: کلیدهای ساخته‌شده با `chr()` در کارت رادار انتقال به رشتهٔ عادی برگشت | خروجی یکسان؛ fallbackهای عددی موجود دست نخوردند | — |
| D103 | QUAL-09: `_lum` (دو رفتار fallback جدا)، `_rgba` و فهرست‌سازی ماژول به `card_kit/helpers.py` رفت. `hex_rgba`/`build_simple_card_modules` طرح وجود نداشتند و سازنده‌های محلی لوگو مرده بودند (در QUAL-05 حذف شدند) | برابری با نسخهٔ قبلی روی ورودی‌های مرزی بررسی شد | — |
| D104 | DEPS-03: `config.football_data_token()` تنها خوانندهٔ توکن است (نام قدیمی مقدم، طبق U10/D92)؛ conftest توکن‌های `.env` را از تست‌ها دور نگه می‌دارد. اثر رفتاری: با فقط `FOOTBALL_DATA_ORG_TOKEN`، جدول زنده از football-data.org خوانده می‌شود. `h2h_teams_free` فراخوانی واقعی FDO ندارد (فقط برچسب منبع) | یکی‌شدن دو نام | — |
| D105 | BUILD-02: دو فایل تکراری `designs/` حذف شدند (U4، بایت‌به‌بایت برابر با `studio_templates/`). ماندند: `special_poster_card._metrics_module_html`، `cards.FONT_FILES/FONTS_DIR`، `providers/api_football.py` | بدون ارجاع به مسیر حذف‌شده | — |
| D106 | گیت G4-B در سندباکس: ۱۱۸۸ موفق و ۲۵ ردشده؛ HTML کارت‌ها و CLI نسبت به پایهٔ همان روز یکسان؛ امضاها فقط برای کمک‌تابع‌های تازه/مشترک تغییر کرده. منتظر اجرای مالک | — | — |
| D107 | اجرای G4-B روی ویندوز مالک در حدود تست ۸۳۸ (`test_v804_audit_fixes.py::test_scheduler_publishes_when_slightly_late`) بیش از ۲۰ دقیقه گیر کرد؛ علت هنوز معلوم نیست و G4-B **تأیید نشده**. `faulthandler_timeout=120` برای تشخیص اضافه شد | تشخیص پیش از اصلاح | با خروجی مالک |
| D108 | DEBT-04 (موارد اصلی): شاخهٔ births، تعریف دوم `FPL_FIXTURES_URL`، `title` بی‌مصرف و `stop_singleton_gallery_server` حذف شد؛ بقیهٔ موارد کارت سنجیده نشده | بدون ارجاع | — |
| D109 | DEBT-05: ۱۷ قاعدهٔ CSS مردهٔ `.nw-*` (بازمانده از پوستهٔ قدیمی) حذف شد؛ `.nw-header` ماند چون `test_v27_breaking_news` متن آن را می‌سنجد؛ `nw-grid-{n}` پویاست و ماند. برداشت دوم رندر پیش و پس پیکسل‌به‌پیکسل یکسان است (برداشت اول نویز بارگذاری دارد) | تأیید D92 | — |
| D110 | DEBT-07 فهرست شد؛ DEBT-06 فقط سیاهه شد و قضاوت ستون‌ها و اصلاح خطای پنهان باقی است (`docs/inventory/DEBT-06_07_FA.md`). DEBT-02 و 03 تا رفع گیر D107 انجام نشدند؛ G4 **بسته نیست** | بازآرایی روی درخت تأییدنشده انباشته نشود | پس از D107 |
| D111 | G4-B روی ویندوز مالک سبز شد (1213 passed) و بسته شد؛ گیر D107 تکرار نشد و علتش معلوم نیست (faulthandler می‌ماند) | اجرای مالک | — |
| D112 | DEBT-02: ده گروه بدنهٔ یکسان تک‌تعریفی شد (`core/jalali.py`، `providers/shared.py`، `sqlite_util`، `match_tier`)؛ نام‌های قبلی ماندند | رفتار یکسان | — |
| D113 | قاعدهٔ کار مالک: بدون انتظار برای تأیید، تصمیم پیشنهادی گرفته شود مگر خیلی حیاتی؛ در هر مرحله handoff و پرامپت چت جدید ساخته شود | دستور مالک | — |
| D114 | DEBT-03: پنج بلوک کارت فید با جدول `_FEED_CARDS` یک مسیر شدند؛ تست رفتار (آرگومان فهرست‌ساز، برچسب ضدتکرار، smoke، پیام خالی) پیش و پس سبز | رفتار یکسان | — |
| D115 | DEBT-04 (باقی): متغیرهای محلی بی‌مصرف حذف شدند (HTML کارت‌ها و CLI یکسان)؛ `cb_vs_cycle_section` از `_safe_edit` استفاده می‌کند. پارامترهای بی‌مصرف به‌دلیل قانون امضای عمومی ماندند؛ «پیام‌های تکراری ربات» بدون محل مشخص بررسی نشد | — | — |
| D116 | DEBT-06: ۹ import به نام‌های ناموجود پیدا شد؛ ۷ مورد اصلاح شد (فیدهای زندهٔ استودیوی ویدیو، نام فارسی باشگاه در کارت FC، دریافت جدول پخش صداوسیما در پوستر ویژه، `inline_query`، اسلایدهای نتایج) و تست نگهبان import اضافه شد. این مسیرها حالا واقعاً اجرا می‌شوند. بقیهٔ ۱۶۰ مورد except-pass تک‌تک قضاوت نشده‌اند | خطای پنهان | با گزارش استفادهٔ واقعی |
| D117 | لوگوی باشگاه در `form_power_card` و `live_ticker_card` (`club_logo_data_uri` ناموجود) فعال نشد: ظاهر پیش‌فرض را عوض می‌کند و تطبیق لوگو بدون دارایی قابل بررسی نیست | احتمال لوگوی اشتباه | فاز بعد با دارایی |
| D118 | گیت G4 در سندباکس: ۱۲۱۸ موفق، ۲۵ ردشده؛ HTML کارت‌ها و CLI نسبت به پایهٔ همان روز یکسان. DEBT-07 فقط فهرست. منتظر اجرای مالک | — | — |

## مرحلهٔ دوم — فاز ۵: کارایی (2026-12-27)

| کد | تصمیم | دلیل | بازنگری |
|----|-------|------|---------|
| D119 | گیت G4 بسته فرض شد: مالک در اولین پیام فاز ۵ نتیجه‌ای نیاورد و طبق دستور خودش «سبز است». پایهٔ همان روز در سندباکس: ۱۲۱۸ موفق و ۲۵ ردشده | دستور مالک | با گزارش خلاف |
| D120 | PERF-04: `tools/perf_bench.py` (آفلاین، دیتابیس موقت) و خط پایه `docs/perf/phase5_before.json`. معیار پذیرش هر تغییر: برد اندازه‌گیری‌شده و خروجی یکسان؛ رد هر مورد با عدد در `docs/perf/PHASE5_FA.md`. `inline_query` (۱٫۴ms، خود قابلیت طبق D72 غیرفعال) و لوگوی FC27 (۴۲µs در هر رندر) تغییر نکردند؛ `lookup_db_match_opta` با ۱۵۴ms داغ است و در PERF-01/05/15 اصلاح می‌شود | قاعدهٔ «اول اندازه بگیر» | پایان فاز ۵ |
| D121 | PERF-01: `canonical_team_name` ایندکس‌های O(1) برای هر سه مرحله و حافظهٔ ۴۰۹۶تایی دارد که به شیء mapping بسته است (بارگذاری دوباره → بازسازی). گرم ۲۲۸→۰٫۱۷µs، سرد ۲۳۷→۳۰µs، `lookup_db_match_opta` از ۱۵۴ms به ۵٫۹ms. برابری با اسکن خطی روی >۱۰۰۰ نام. `team_name_fa` و `translate_coach_fa` اسکن خطی ماندند (طبق کارت). `canonical_from_csv` و `DISPLAY_TZ` (بدون ارجاع) حذف شدند — حذف موقت طبق U8 | برد اندازه‌گیری‌شده | U8 پس از اجرای مالک |
| D122 | PERF-02: aliasهای لیگ یک بار هنگام import مرتب و کامپایل می‌شوند (`_ALIAS_PATTERNS`)؛ `league_by_name` از ۵۲ به ۴٫۸µs. سهم `core/leagues.py` از PERF-10 همین‌جا انجام شد | برد اندازه‌گیری‌شده، خروجی یکسان | — |
| D123 | PERF-03: «عدد روز» یک بار (پیش از این دو بار) و در `asyncio.to_thread` تکمیل می‌شود (پیش از این بار اول روی event loop، با احتمال فراخوانی LLM). چهار رکورد hash «number_of_day» در `fixtures/arch01/expected.json` که فراخوانی تکراری را قفل کرده بودند بازنویسی شد؛ ثابت شد تنها فرق همان فراخوانی است | رفتار تکراری و مسدودکننده | — |
| D124 | PERF-05: جدول `identity_service._fold` به سطح ماژول رفت (۳٫۵→۲٫۲µs) | برد اندازه‌گیری‌شده | — |
| D125 | PERF-06: جدول `config._ascii_fold` به سطح ماژول رفت و هستهٔ خالص `_ascii_fold_str` حافظهٔ ۸۱۹۲تایی دارد (پوستهٔ `str(text or "")` ماند). `_ascii_fold` ۳٫۵→۰٫۰۹µs، `team_name_fa` ۹۲۷→۶۲µs، مسیر سرد `canonical_team_name` به ۹µs | برد اندازه‌گیری‌شده | — |
| D126 | PERF-04 (دنباله): ۸۰٪ زمان باقی‌ماندهٔ تطبیق تیم در `xg_engine_common._strip_accents_lower` بود؛ جدول و دو regex به سطح ماژول و حافظهٔ ۸۱۹۲تایی. `lookup_db_match_opta` در مجموع ۱۵۴ms → ۱٫۵ms | پروفایل | — |
| D127 | PERF-07: کوئری بی‌مصرف گل‌ها در `list_db_shotmap_matches` حذف شد (فاز ۴ فقط متغیرش را برداشته بود). ۱۰ کوئری کمتر در هر فهرست؛ سود زمانی زیر ۱٪ و در حد نویز | تمیزی مسیر، خروجی یکسان | — |
| D128 | PERF-08: رویدادهای یک رندر (کارت + ماژول‌ها) با یک اتصال و یک commit ثبت می‌شوند (۹ اتصال/۷٫۹ms → ۱/۰٫۸۴ms). پیامد: خطای وسط دسته کل همان رندر را ثبت نمی‌کند (تله‌متری، بی‌اثر بر خروجی). کش «آماده‌شده» در `capability_telemetry`، `routine_manager` و `sqlite_util` حالا حداکثر یک ورودی برای هر فایل دارد (در لینوکس با هر نوشتن یک ورودی اضافه می‌شد؛ در ویندوز نه) | برد اندازه‌گیری‌شده؛ نشت حافظه | — |
| D129 | PERF-09: شکست دریافت لوگو ۱۰ دقیقه حافظه می‌شود (`shared.fetch_recently_failed`) در `pl_badges_free`، `ucl_badges_free` و `dynamic_crests`. برای ۱۰ رندرِ لوگوی غایب: ۲۰/۳۰ درخواست → ۲/۱ (هر درخواست تا ۵ ثانیه انتظار). **باگ درستی هم‌مسیر:** برای باشگاه غیرانگلیسی، پس از شکست ESPN، شناسهٔ ESPN به‌عنوان کد لیگ برتر به `premierleague.com` و کش دیسک `pl_t*.png` می‌رفت (مثلاً اینتر=۱۱۰=استوک) → امکان لوگوی باشگاه دیگر. حالا فقط کرست محلی یا هیچ. تغییر خروجی فقط در همان مسیر خراب | برد اندازه‌گیری‌شده؛ قانون «هرگز دادهٔ ساختگی» | — |
| D130 | PERF-10 (باقی‌مانده): رد. سقف سود: prefix در `validate` حدود ۷µs در هر پیش‌نویس (پس از فراخوانی چندثانیه‌ای LLM)، الگوی رشته‌ای `re` حدود ۰٫۲µs در هر فراخوانی (کش خود `re`)، `_ensure_table` حدود ۱۶ از ۲۳۸µs خواندن کش. معیار مقیاس: رندر PNG ۳۶۰–۸۹۰ms. سهم leagues (D122) و identity (D124) انجام شده | برد قابل‌مشاهده نیست | اگر پروفایل واقعی نشان دهد |
| D131 | PERF-11: رد به‌عنوان کار کارایی. ۲۳ loader به‌طور میانگین ۰٫۱۷ms، بزرگ‌ترین (`player_profile`, ۱۱۸KB) ۰٫۳۳ms و هر کدام یک بار در هر تعامل. کش کپی‌عمیق طرح هویت اشیا را عوض می‌کند. `read_json_list` مشترک از فاز ۴ موجود است؛ ادغام بقیه فقط ارزش نگهداشت دارد | برد قابل‌مشاهده نیست | با بازآرایی providerها |
| D132 | PERF-12: رد. در کد فعلی و آرشیو کش data-URI وجود ندارد (پس کش بی‌سقفی هم نیست). خواندن+base64 کرست ۳۰KB حدود ۴۷µs و لوگوی برند ۳۴µs در هر رندر ۳۶۰ms+؛ کش فقط خطر کهنگی اضافه می‌کند | برد قابل‌مشاهده نیست | — |
| D133 | PERF-13: رد. `dixon_coles_matrix` حدود ۴۳µs و یک بار در هر کارت؛ خروجی و مسیر دست‌نخورده می‌ماند | برد قابل‌مشاهده نیست | اگر در حلقه استفاده شود |
| D134 | PERF-14: رد طبق U5 (خروجی WAV به نصب NumPy وابسته می‌شد). کدی تغییر نکرد | تصمیم مالک | — |
| D135 | PERF-15: `list_db_shotmap_matches` جستجوی Opta را روی همان اتصال باز اجرا می‌کند (`_match_opta_from`)؛ `init_db` در هر فهرست ۱۱→۱ بار، ۱۳٫۲→۴٫۵ms. **کش روی `init_db` اضافه نشد** (۰٫۸ms در هر فراخوانی تکی ناچیز است و کش خطر کهنگی پس از تعویض دیتابیس دارد) | برد اندازه‌گیری‌شده بدون حالت تازه | — |

## مرحلهٔ دوم — فاز ۶: قابلیت اطمینان و یکپارچگی داده

| کد | تصمیم | دلیل | بازنگری |
|----|-------|------|---------|
| D136 | U7 (تأیید پیش‌فرض طبق D113): مکان آرشیو پوشهٔ هم‌سطح `XGPedia_archive` است. تا وقتی تسکی واقعاً فایلی را جابه‌جا نکند چیزی ساخته نمی‌شود | جابه‌جایی است، نه حذف | با نظر مالک |
| D137 | REL-06: ماژول `core/atomic_io.py`. کش JSON خراب یا بدشکل = miss و دریافت دوباره (Understat فصل، CSV تقابل، شوت‌مپ)؛ رجیستری دستی عکس‌ها همچنان خطای سخت (DATA-03). TTL کش منفی از قبل وجود داشت. همهٔ `write_text`/`write_bytes` در `src/`، `run.py` و دو ابزار دریافت دارایی اتمیک شدند (تست نگهبان)؛ fsync فقط برای رجیستری، توکن X و payload خام | فایل خراب دیگر دائمی نمی‌ماند | — |
| D138 | REL-06 / تصمیم PNG: فقط کش دانلودی `output/.badge_cache` بررسی کامل‌بودن می‌شود (امضا و نشان پایان) و پاسخ ناقص نه ذخیره و نه سرو می‌شود. دارایی‌های `brand/` دست‌ساز فرض می‌شوند و بررسی یا بازنویسی نمی‌شوند. دادهٔ ساختگی یک تست قدیمی (`test_v53`، PNG بدون IEND) کامل شد | دارایی مالک تغییر نکند | — |
| D139 | REL-01: مقدار NULL در همهٔ میانگین‌ها، سری xG و نتایج فرم کنار گذاشته می‌شود (پیش از LIMIT)؛ `n` فقط بازی‌های دارای داده است | null ≠ 0 | — |
| D140 | REL-02: شرح کارت («برچسب فصل») با کد نمی‌خواند؛ نقص واقعی تلورانس تاریخ با تفریق `YYYYMMDD` بود. `shared.days_apart` روزشمار است | بازی ۱ اکتبر با ۳۰ سپتامبر تطبیق نمی‌شد | — |
| D141 | REL-03 و REL-04: ردیف منطقهٔ سقوط بدون rank از pos استفاده می‌کند؛ منوی دوئل بازیکنان ماژول بدون داده را خاموش و گزارش می‌کند (همان قاعدهٔ رندر) | — | — |
| D142 | REL-05: امتیاز XGP غایب «—» است (پیش از این کرش)؛ MOTM غیرعددی حذف می‌شود؛ «سه کارت همیشه‌روشن» = مناظره، عدد روز، این یا آن (برداشت ما)؛ باکس جمع‌بندی خالی و ردیف آمار با ۵۰ ساختگی رسم نمی‌شود. تست قدیمی `test_qual09` که جمع‌بندی روشنِ بدون متن را انتظار داشت ورودی متن‌دار گرفت. رادار مناظره هنوز خانهٔ غایب را با ۸۰ پر می‌کند (خارج از دامنه) | null ≠ 0 | — |
| D143 | REL-08: بازتولید شد (نوشتهٔ فرایند دیگر پاک می‌شد). ثبت موفق، ثبت خطا و reset زیر قفل `api_health.json.lock` دوباره می‌خوانند و ذخیره می‌کنند (`atomic_io.interprocess_lock`). مهلت قفل ۲ ثانیه و سپس ادامه بدون قفل؛ اگر ذخیره شکست بخورد نسخهٔ حافظه نگه داشته می‌شود. خواندن‌ها (`is_cooling`، امتیاز) عمداً دست‌نخورده‌اند، پس کول‌داون فرایند دیگر تا اولین ثبت بعدی دیده نمی‌شود | ثبت سلامت هرگز درخواست اصلی را متوقف نکند | — |
| D144 | REL-09: فقط بررسی (`docs/inventory/REL-09_FA.md`)؛ کدی تغییر نکرد. انتشار مانده امن است (بازانتشار خودکار ندارد)؛ روتین تمدید lease ندارد → تسک پیشنهادی REL-10 (P3) | خطر فقط با دو فرایند و ساخت بالای ۱۵ دقیقه | اگر ساخت طولانی دیده شود |
| D145 | DATA-01: اجرای تکراری اسکیما حذف شد (انحراف اعلام‌شده: بکاپ `pre_v7` حالا اسکیمای قدیمی است). تأیید صریح مالک گرفته نشد (پاسخ «Continue»)؛ طبق D113 اجرا شد. بازگشت: `git revert` کامیت «DATA-01». مانور بازیابی ۲۳/۲۳ | بکاپ باید کپی واقعی وضعیت قبل باشد | با نظر مالک |
| D146 | DATA-02: بدون تغییر کد. «1. FC Koeln» alias ندارد چون کلن اصلاً در `team_mapping` ثبت نیست. با فهرست ۲۰۲۶–۲۷ بوندس‌لیگا، ۵ باشگاه از ۱۸ ثبت نیستند (کلن، هامبورگ، شالکه، الورسبرگ، پادربورن). افزودنشان شمارش ۱۵۱ و شناسه‌ها/رنگ‌ها را تغییر می‌دهد → تسک پیشنهادی DATA-07 (نیازمند تصمیم مالک). لیگ‌های دیگر سنجیده نشدند | ساخت نام یا شناسه بدون منبع ممنوع | با تأیید مالک |
| D147 | DATA-04 + U12: نرمال‌سازی دیگر فایل دانشنامه را بازنویسی نمی‌کند؛ الگوهای «بی-/پاس-/ضد-» فقط در متن اصلاح می‌شوند. با `XGPEDIA_ENCYCLOPEDIA_AUTO_PENDING=1` مثل قبل به `pending_review` می‌روند. `ضد-حمله → ضدحمله` به فایل افزوده شد. یک ادعای `test_v997` که نوشتن خودکار را انتظار داشت معکوس شد | فایل تحت کنترل نسخه در رندر تغییر نکند | — |
| D148 | DATA-05 (سخت‌سازی SQLite، معادل D173–D178 آرشیو، بدون تغییر امضا): نام بکاپ یکتا؛ بکاپ پیش از مهاجرت fail-closed (شامل user_version=0 با جدول موجود)؛ رد اسکیمای تازه‌تر با RuntimeError؛ انتشار پس از integrity_check؛ چرخش زیر قفل و با حفظ بکاپ تازه؛ نشانهٔ `dbid` در نام. بکاپ‌های قدیمیِ ناشناخته دیگر خودکار حذف نمی‌شوند. SCHEMA_VERSION همان ۷ | بکاپ و مهاجرت کامل و اتمیک | — |
| D149 | اسلایس‌های انتشار DATA-05 (U6: قرنطینه + رسید، کانال‌به‌کانال، پشت feature flag) جدا شدند به **DATA-05B** و هنوز اجرا نشده‌اند | کار طراحی جدا با جدول افزایشی | پیش از بستن G6 |
| D150 | SEC-01: ممیزی در `docs/inventory/SEC-01_FA.md`. SEC-05 (SSRF کرست) و SEC-06 باز ماندند | هر تغییر فقط پس از یافته | — |
| D151 | SEC-03/04: خطای ارسال هشدار بدون URL توکن‌دار (`RuntimeError`، پیش از این `HTTPStatusError`)؛ متن خطای ذخیره‌شده redact می‌شود | نشت توکن ربات | — |
| D152 | DEBT-01: پیش‌فرض `prune_raw_payloads` = `RAW_PAYLOAD_DIR`؛ تابع حذف نشد و فراخوان خودکاری اضافه نشد (U7). جدول `raw_payloads` دست‌نخورده | — | — |
| D153 | DATA-07 (تأیید مالک): ۱۶ باشگاه فصل ۲۰۲۶–۲۷ افزوده شد (بوندس‌لیگا ۵، لالیگا ۵، سری آ ۲، لیگ ۱ ۴)، فهرست‌ها با وب سنجیده شد؛ رجیستری ۱۵۱ → ۱۶۷. باشگاه‌های سقوط‌کرده حذف نشدند. `espn_id`/`fdo_id` بدون منبع نوشته نشد؛ `crest` خالی است (`tools/fetch_crests.py`)؛ رنگ و ورزشگاه راستی‌آزمایی نشده. چهار تست شمارش از ۱۵۱ به ۱۶۷ رفتند. DATA-02 (D146) با همین بسته شد | لیگ‌های غیر PL روی ترکیب ۲۰۲۴–۲۵ مانده بودند | رنگ/ورزشگاه/شناسه‌ها |
| D154 | DATA-05B / U6 (گزینهٔ ۱): جدول افزایشی `publish_receipts` و `publishers/receipts.py`؛ کانال‌های «پست تلگرام» و «ریلز تلگرام»، پشت `XGPEDIA_PUBLISH_QUARANTINE` (پیش‌فرض خاموش). فقط رد صریح تلگرام اجازهٔ تکرار دارد؛ هر نتیجهٔ دیگر قرنطینه می‌شود. تعیین تکلیف: `run.py publish-quarantine` یا reconcile موجود. **پوشش ندارد:** انتشار چندپلتفرمی (omnichannel) و نظرسنجی. تست‌های شمارشی: ۱۹ جدول و ۴۲ زیرفرمان | پست تکراری عمومی برگشت‌پذیر نیست | پس از فعال‌سازی واقعی |
| D155 | گیت **G6 بسته شد**: سیاست‌های خرابی، قرارداد بکاپ/مهاجرت، قرنطینه و چک‌لیست SEC-01 با تست پوشش دارند؛ P0/P1 باز در کلاس قابلیت اطمینان نمانده. اجرای ویندوز و `visual-qa` با مالک است. باز (غیرمسدودکننده): SEC-05، SEC-06، REL-10 | معیار گیت | اگر اجرای ویندوز قرمز باشد |

## مرحلهٔ دوم — فاز ۷: سخت‌سازی تست

| ID | تصمیم | دلیل | بازبینی |
|----|-------|------|---------|
| D156 | فاز ۷ به ۶ بخش با تحویل مستقل تقسیم شد (docs/PHASE7_PLAN_FA.md)؛ TEST-06 و تسک‌های کوچک پیش از TEST-02/04 آمدند | خواست مالک (سهمیه)؛ اجرای پایه روی درخت تازه قرمز بود | — |
| D157 | TEST-06: ایزوله‌سازی دایرةالمعارف از D66 موجود بود؛ باقی‌ماندهٔ نشتی `output/.badge_cache` از `tools/behavior_snapshot.py` (زیرپروسه) بسته شد: برداشت روی کپی کش کار می‌کند | A20 روی درخت تازه اجرا را FAIL می‌کرد | — |
| D158 | TEST-05: از پیش رفع شده (ساعت ثابت ظهر تهران در test_v973)؛ کد تازه‌ای لازم نشد (بررسی با خواندن کد) | — | — |
| D159 | COMP-01: قاعدهٔ `.gitattributes` مرجع است (bat=CRLF، بقیه LF)؛ سه فایل ناهمخوان اصلاح شد. دو نویسندهٔ فایل تحت گیت (دایرةالمعارف و `tools/fetch_player_photos.py`) حالا روی ویندوز هم LF می‌نویسند. گزارش‌های تولیدی `docs/` از تست بیرون‌اند | hash یکسان بین لینوکس و ویندوز | — |
| D160 | COMP-02: `run.py` و `conftest` زیر پایتون ۳٫۱۲ با پیام روشن خارج می‌شوند؛ CI یک job ویندوز (3.14) گرفت | کف نسخه قرارداد سخت است (PEP 701). job ویندوز دقیقهٔ Actions را دوبرابر مصرف می‌کند؛ قابل حذف | اگر سهمیهٔ Actions تنگ شد |

| D161 | TEST-02 (الف): قرارداد هر ۲۴ مولد کارت قفل شد. رفتار فعلی پین شد، از جمله: `caption_text` در موفقیت خالی است؛ فقط on_this_day، news، birthday و transfer پس از خطای رندر `post_id` برمی‌گردانند. اصلاح نشد (تغییر رفتار، خارج از دامنهٔ تست) | characterization پیش از تغییر | هنگام رفع post_id |
| D162 | wrapperهای لیگ ESPN تست تازه نگرفتند: `test_stage2_arch04_league_parity` دادهٔ برگشتی را قفل کرده و تغییر `drawn`→`draw` را می‌گیرد (آزموده شد) | تست تکراری | — |
| D163 | صدا: مرجع PCM کوتاه (`tests/fixtures/phase7/beat_4k.pcm.gz`) با رواداری ۲ از ۳۰٬۰۰۰، به‌جای hash دقیق | ulp توابع math بین لینوکس و ویندوز | اگر صدا عمداً عوض شود |
| D164 | TEST-02 (ب): HTML کارت‌ها پین شد — هر ۲۶ کارت `MASTER_EXPORTERS` در سه فرمت (۷۸ hash)، نه فقط «۱۶ کارت» طرح که فهرستش ثبت نشده. رندر در ریشهٔ ایزوله (بدون فونت/کرست/عکس/کش/`.env`) با تاریخ ثابت ۲۰۲۶/۰۶/۱۵ و `cos/sin` گردشده؛ کد محصول دست نخورد. پوشش تکراری نیست: `behavior_snapshot` فقط دو برداشت هم‌روز را می‌سنجد و arch01 رندر را جعل می‌کند | کارت تولد و «در چنین روزی» به تاریخ روز وابسته‌اند؛ رادار FC27 به ulp حساس است | با تغییر عمدی ظاهر: `python tools/card_html_pins.py --write`. ویرایش محلی `brand.json`/`config` هم پین را قرمز می‌کند |
| D165 | TEST-02 (ب): قرارداد HTTP سه adapter کلیددار (football-data.org، API-Football، The Odds API) و parser ضرایب با `MockTransport` قفل شد (۱۸ تست). parserهای پنج provider از `test_v800_provider_contracts` پوشش داشتند و تکرار نشدند. رفتار فعلی پین شد؛ کد محصول تغییر نکرد | این سه، ۰ تا ۵۱٪ پوشش داشتند و درخواست/شکست‌شان بی‌تست بود | — |
| D166 | اصلاح D164: اجرای ویندوز مالک ۱ شکست داشت (۴۵ پین از ۱۵ کارت). علت: رندر کارت، نشان کش‌نشده را از premierleague.com/ESPN دانلود می‌کند و سندباکس اینترنت نداشت. شبکه در رندرِ پین بسته شد و تست نگهبان اضافه شد؛ hashها عوض نشدند. کد محصول تغییر نکرد | پین باید مستقل از اینترنت باشد. شبیه‌سازی اینترنت وصل همان ۴۵ کلید را قرمز کرد | دانلود هنگام رندر با قاعدهٔ «رندر آفلاین» ناسازگار است؛ اصلاحش خروجی کارت را عوض می‌کند و تصمیم مالک می‌خواهد |
| D167 | TEST-04 (الف): `h2h_teams_free` با ۱۵ تست characterization از ۱۲٪ به ۹۸٪ رسید. `studio_core_generators` تست تازه نگرفت: با تست‌های D161 به ۹۷٪ رسیده است | تست تکراری | — |
| D168 | TEST-04: پیکربندی واحد coverage در `pyproject.toml` و گزارش در `docs/inventory/TEST-04_FA.md` (کل ۶۹٫۳٪). آستانهٔ اجباری (`fail_under`) و تغییر CI اضافه نشد. `.coverage` و `pins_dump/` از زیپ handoff بیرون ماندند | معیار کارت: گزارش موجود باشد؛ آستانه روی ماشین‌های با دارایی متفاوت قرمز کاذب می‌دهد | پس از بخش ۵ |
| D169 | رندر دیگر نشان دانلود نمی‌کند (تأیید مالک). دانلود با `prefetch_crests` پس از ذخیرهٔ fixtures در sync انجام می‌شود (`sync-results`، `fixtures`، `daily`، sync امروز؛ سقف ۴۵ ثانیه برای هر فراخوانی) و در دریافت زندهٔ گلزنان. fallback محلی دیگر در حافظه نمی‌ماند تا PNG تازه بدون ری‌استارت دیده شود. یک assert در test_v52 به `fetch_network=False` عوض شد | قانون رندر ۱۰۰٪ آفلاین. شنود رندر ۲۶ کارت: صفر درخواست؛ پین HTML بدون تغییر | نشان باشگاهی که در fixtures و دریافت زنده نیست دانلود نمی‌شود (سپر یا SVG محلی) |
| D170 | TEST-04 (ب): `xg_engine_playwright` از ۱۱٪ به ۹۱٪ (۱۸ تست با Playwright ساختگی) و `players_rating_free` از ۴۵٪ به ۹۴٪ (۳۸ تست) رسید. رفتار فعلی پین شد و کد این دو ماژول تغییر نکرد. کل پوشش ۶۹٫۳٪ → ۷۰٫۷٪ | characterization پیش از هر اصلاح | — |
| D171 | یافته‌های D170 اصلاح نشدند (خارج از دامنهٔ تست): در نمرات بازیکنان نتیجهٔ نبوده 0، شمارهٔ پیراهن نبوده 1، دقیقهٔ تعویض نبوده «۷۰'»، xG تیم بی‌داده 0.0 می‌شود و ردیف تکراری FPL دوبار در xG جمع می‌شود؛ پشتیبان «متن لینک» در FotMob هرگز تطبیق نمی‌دهد | مغایر `null ≠ 0`؛ اصلاح باید تسک جدا با تغییر آگاهانهٔ تست‌ها باشد | پیشنهاد: پیش از انتشار خودکار |
| D172 | TEST-01: گیت پیکسلی `tools/pixel_gate.py`؛ رندر ایزولهٔ پین HTML + فقط `brand/fonts`، قالب 4:5 هر ۲۶ کارت، رواداری ۱۶/۲۵۵ و ۰٫۰۲٪ پیکسل، مرجع جدا برای هر سیستم‌عامل و نسخهٔ Chromium، نبود پیش‌نیاز = skip نام‌دار. U11 پیوست نشد | مرجع مستقل از کرست و شبکه؛ پیکسل به سیستم وابسته است | اگر کرست واقعی هم باید پوشش بگیرد |
| D173 | تصاویر مرجع محلی می‌مانند (`.gitignore` و بیرون از زیپ handoff) | حدود ۲۰ مگابایت در هر بازسازی و مخصوص همان سیستم؛ افزودن بعدی به گیت آسان است، پاک‌کردن از تاریخچه نه | اگر CI باید پیکسل را بسنجد |
| D174 | `render_pages` پارامترهای `extra_trees` و `formats` گرفت (پیش‌فرض بدون تغییر، ۷۸ پین منطبق) | رندر ۷۸ صفحه با فونت درج‌شده حافظه را پر می‌کرد (کد خروج ‎-9) | — |
| D175 | G7 هنوز **بسته نشده**: اجرای کامل ویندوز، مرجع پیکسلی با فونت واقعی و نتیجهٔ CI مانده (`docs/inventory/TEST-01_FA.md`) | سندباکس بدون شبکه کل تست‌ها را اجرا نکرد | پس از خروجی مالک |
| D176 | فاز ۸ به ۵ بخش تقسیم شد (`docs/PHASE8_PLAN_FA.md`)؛ اجرای آن تا بسته‌شدن G7 شروع نمی‌شود. DOC-01 هر دو تعریف طرح (لنگر اسناد و `.env.example`) را می‌پوشاند. G7 در این نوبت بسته نشد: خروجی ویندوز و CI دریافت نشد | پیش‌نیاز فاز ۸ در طرح: بسته‌بودن هر هفت گیت | پس از خروجی مالک |
| D177 | خروجی مالک (ویندوز، کامیت f26f3b3): pytest `1599 passed`؛ pixel gate `26/26`؛ ruff و check_layers سبز؛ visual-qa `7/7`؛ خط پایهٔ لایه‌ها فشرده شد (`core -> providers` از 12 به 8، جمع 73). **G7 فقط منتظر نتیجهٔ GitHub Actions است** | معیار طرح: CI دروازهٔ همهٔ تغییرات بعدی است؛ بدون نتیجه‌اش گیت بسته نمی‌شود | پس از نتیجهٔ CI |
| D178 | **G7 بسته شد**: CI هر سه job سبز (گزارش مالک) به‌علاوهٔ D177 | معیار گیت کامل است | — |
| D179 | به خواست مالک (سهمیه) تسک‌های فاز ۸ کوچک‌تر شدند: این بخش فقط کلیدهای `.env.example` از DOC-01؛ لنگر اسناد و DOC-02 به بخش بعد رفتند | صرفه‌جویی توکن | — |
| D180 | DOC-01 (env): ۱۶ کلید مستند شد (طرح: ۱۲)، `LLM_PROVIDER` حذف شد؛ `PYTHONUNBUFFERED` مستثنا (خوانندهٔ آن خود پایتون است). نگهبان: `tools/check_env_example.py` | کد مرجع است، نه عدد طرح | — |
| D181 | DOC-01 (لنگرها): `tools/check_doc_links.py` لینک/لنگر markdown و ارجاع‌های مسیر (`مسیر`، `:خط`، `::نماد`) را می‌سنجد. ثبت‌های تاریخی (`decisions`، `CHANGELOG`، `AUDIT`، `weekly`) فقط برای لینک؛ `docs/archive` بیرون. ۹ ارجاع کهنه در اسناد و ۲ شمارهٔ خط در REL-09 اصلاح شد | مسیر حذف‌شده در سند تاریخی درست است. درستیِ محتوای خطِ ارجاع‌شده خودکار سنجیده نمی‌شود | — |
| D182 | DOC-02: تعریف پارسر از `main` به `build_parser()` منتقل شد (رفتار و امضای `main` بدون تغییر). `docs/CLI_REFERENCE_FA.md` با `tools/gen_cli_reference.py --write` از actionهای پارسر ساخته می‌شود، نه `format_help` | خروجی argparse بین 3.12 و 3.14 فرق دارد. پیش‌فرض تاریخ‌محور `--season` «فصل جاری» نوشته می‌شود تا تابستان قرمز کاذب ندهد | — |
| D183 | اصلاح D181: اجرای ویندوز مالک ۱ شکست داشت؛ `check_doc_links` طرح‌های محلی `.zcode/` را سند پروژه می‌شمرد. همهٔ پوشه‌های نقطه‌دار جز `.github` بیرون ماندند | پوشهٔ ابزار محلی جزو مخزن و handoff نیست | — |
| D184 | DOC-03: تبار کد و مرزهای آرشیو در `docs/LINEAGE_AND_ARCHIVE_FA.md`. تگ `h0`/`cf4863a` از ثبت‌ها نقل شد (zip `.git` ندارد). مالک رفع D183 را روی ویندوز تأیید کرد: 1608 passed | اسناد آرشیو iteration-147 پایه نیستند (U1)؛ بازسازی یا انتقالشان لازم نیست | — |
| D185 | DOC-04: `docs/OPERATIONS_RUNBOOK_FA.md` (روزانه، بکاپ، انتشار گیرکرده، داده، توکن، تعویض نسخه) فقط با دستورهای موجود. **یافته:** بکاپ روزانهٔ خودکار وجود ندارد (`backup_database` فقط پیش از مهاجرت و در restore-drill)؛ دستور دستی ثبت شد و کدی اضافه نشد | فاز ۸ مستندسازی است؛ زمان‌بندی بکاپ تغییر رفتار است | بله؛ بکاپ خودکار تسک جدا |
| D186 | DOC-05: README بازنویسی شد (متن نسخهٔ ۸ حذف؛ در git می‌ماند)، سرآغاز و بخش‌های ۲ و ۳ PROJECT_BIBLE و START_NEW_CHAT_PROMPT به‌روز شدند. شمارش‌ها سنجیده‌اند؛ شمارش لوگو/عکس سنجیده‌نشده علامت خورد. **باز:** راهنمای `data-chains` می‌گوید ۲۳ کارت، `capability-report` ۲۶ | متن CLI در فاز مستندسازی تغییر نکرد | بله |
| D187 | یافتهٔ D186 بسته شد: رجیستری منابع ۲۵ کارت دارد (`data-chains` همین را چاپ می‌کند) و متن «۲۳» در help، توضیح config و سند کهنه بود. «۲۶» در `capability-report` شمارش خروجی‌گیرهای طراحی است و فهرست جدایی است. نگهبان: `tests/test_phase8_card_count.py` | عدد از رجیستری سنجیده شد | — |
| D188 | ماتریس ردیابی (الف) در `docs/TRACEABILITY_A_FA.md`: ۸۰ انجام، ۵ جزئی، ۴ رد موجه، ۲ بدون تغییر، ۱ معوق. مبنا شواهد مخزن است، چون کارت‌های Part VII پیوست نبود. DATA-07 انجام‌شده است (D153) و از فهرست معوق پرامپت حذف شد. دو ایراد بازتولیدشده (کش و openfootball) در «موارد باز» ثبت شد و اصلاح نشد (خارج از دامنهٔ سند) | هر تسک یک disposition با ارجاع | با رسیدن طرح کامل |
| D189 | ماتریس ردیابی (ب) در `docs/TRACEABILITY_B_FA.md` (۲۱۶ ردیف merge map، ۱۳۱ یافته، U1–U12). با معیار کارت‌ها ARCH-02، DEBT-04 و DATA-05 «انجام» شدند؛ DEBT-06 و PERF-10 جزئی ماندند. مرزهای آرشیو (R1-12) به سند تبار افزوده شد. پورت «لغو، OAuth، سقف HTTP» از SYN-D07 معوق شد چون در معیار کارت DATA-05 نیست. U8 و U11 باز مانده‌اند | ردیف بی‌تکلیف صفر؛ دامنه فقط سند | بله |
| D190 | **U8 بسته شد** (فاز ۸، بخش ۵): مالک قطعی‌شدن حذف‌های موقت (D93–D97، D108، D115) را تأیید کرد؛ کدی تغییر نکرد | شرط U8 (تست و کار واقعی) را مالک تأیید کرد | از تاریخچهٔ git |
| D191 | U11 صریحاً **معوق** بسته شد: runner و فونت‌ها فراهم شد، کانال تست تلگرام و payload واقعی تحویل نشد | پیش‌نیاز G8 بستن صریح دفتر تصمیم است | با رسیدن کانال تست و payload |
| D192 | **G8 بسته شد** با استثناهای `docs/FINAL_VALIDATION_FA.md` بخش ۶. G4 و G5 هم با اجرای کامل سبز مالک (۱۶۰۹ موفق، `8489a1f`) بسته شدند. «checkout تمیز» = CI سبز (گزارش مالک) و clone تمیز سندباکس. پین HTML فاز ۷ جای پیکرهٔ فاز ۳ نشست. CVE-2026-137940 (Pillow) ثبت شد؛ `ImageMath` استفاده نمی‌شود و قفل تغییر نکرد | همهٔ معیارهای طرح سنجیده یا استثنا ثبت شده | با شکست CI یا drill روی کلون واقعی |
| D193 | D171 اصلاح شد: برای نتیجه، شماره، دقیقه، xG و نمرهٔ نبوده عدد ساخته نمی‌شود؛ بازیِ بی‌نتیجه کنار می‌رود؛ خط‌های پاس ثابت ESPN و جمع‌بندی بدون نمره حذف شد. خروجی کارت با دادهٔ کامل تغییر نکرد؛ snapshot عنوان `arch01` برای آیتم بی‌نتیجه آگاهانه به‌روز شد | `null ≠ 0` | سیاهه: `docs/NULL_ZERO_INVENTORY_FA.md` |
| D194 | باگ خارج از D171: ترکیب FPL کلیدهای `line/col/g/a/yc/rc` را نداشت و ۱۱ بازیکن در کارت روی هم می‌افتادند؛ اضافه شد (`x/y` حفظ شد) | کارت لیگ برتر قابل‌استفاده نبود | کامیت جدا، تست قرمز→سبز |
| D195 | رادار مناظرهٔ زنده: کف ۴۸ و مقدار ۷۰ حذف شد (نسبت ۰–۱۰۰ به طرف بهتر)؛ آمار غایب محور خالی («—») است و متن و ردیفش ساخته نمی‌شود؛ پرکردن ۸۰ در رندر، رأی مشتق/۵۳، `heat` ثابت و هفتهٔ پیش‌فرض ۱ حذف شد. متریک‌ها مقدار واقعی را چاپ می‌کنند (`aText/bText`). «استحکام دفاع» به‌جای `35-ga` نسبت گل‌خورده در هر بازی است | `null ≠ 0` و بدون عدد ساختگی | تغییر عمدی ظاهر کارت؛ pinها تغییر نکردند |
| D196 | مالک نوشت «با پیشنهادت موافقم»، اما متن پیشنهاد در بسته ثبت نبود. فرض: برچسب «برآورد XGPedia» برای نمرهٔ ESPN/FPL؛ در بخش جدا اجرا می‌شود مگر مالک رد کند | کم‌خطر و برگشت‌پذیر | با نظر مالک |
| D197 | `voteA`، `heat` و `voteTotal` دست‌ساز («۱۸٬۴۲۰ رأی») از پرست‌های مناظره حذف شد؛ مانند مناظرهٔ زنده «نظرسنجی باز». ثبت قبلی این تصمیم به مخزن مالک نرسیده بود و دوباره اجرا شد | رأی ساختگی؛ تأیید مالک | از تاریخچهٔ git |
| D198 | مالک D196 را تأیید کرد و اجرا شد: بازیکنِ نمره‌دار از ESPN/FPL پرچم `rating_estimated` می‌گیرد (جایگزینی با Opta پاکش می‌کند). کارت در سربرگ «نمرات: برآورد XGPedia» (در ترکیب: «بخشی از نمرات») و کپشن کنار ستارهٔ زمین «(برآورد XGPedia)» دارد. پرست‌ها پرچم ندارند (نشان «نمونه» دارند) و HTMLشان تغییر نکرد | نمرهٔ مشتق نباید Opta دیده شود | برگشت‌پذیر |
| D199 | مالک: عددهای دست‌ساز پرست‌های مناظره و نمرات بازیکنان بمانند، با برچسب «ارزیابی تحریریه» در سربرگ (و در کپشن نمرات). منبع‌های Opta، Metrica، LaLiga Beyond Stats و UEFA در پرست‌های نمرات به «XGPedia Editorial» تغییر کرد. pin کارت‌های `debate` و `players_rating` به‌روز شد | عدد دست‌ساز نباید به ارائه‌دهندهٔ داده نسبت داده شود؛ دربارهٔ سه منبع دیگر همان دلیل صادق است | برگشت‌پذیر |
| D200 | پس از D197 نوار زیر شاخص تحریریه در کارت مناظرهٔ بدون رأی خالی می‌ماند (مثل ۰٪)؛ حالا بدون `voteA` نوار کشیده نمی‌شود. pin کارت `debate` به‌روز شد. مرجع پیکسلی محلی است و پس از D197–D200 باید `python tools/pixel_gate.py --write` اجرا شود | null ≠ 0 | برگشت‌پذیر |
| D201 | گزارش مالک (فارسی برعکس): روی سیستم مالک با نصب FriBiDi حل شد (`PIL.features.check("raqm")` = True). `check_env.py` نبود raqm (یا Pillow) را با `[WARN]` و راهنمای نصب اعلام می‌کند؛ تست `tests/test_d201_check_env_raqm.py`. متن ترمینال را وارونه نمی‌کنیم چون کپی و لاگ خراب می‌شود | وابستگی سیستمی است و pip آن را تضمین نمی‌کند؛ هشدار، نه FAIL، چون کارت‌های HTML به آن وابسته نیستند | برگشت‌پذیر |
| D202 | گزارش خروجی مالک: `check_env.py` کنار `[OK] brand fonts` پیام «re-extract the package» چاپ می‌کرد؛ راهنما حالا فقط وقتی فونت نیست داده می‌شود. تست `tests/test_d202_check_env_font_hint.py` | پیام گمراه‌کننده | برگشت‌پذیر |
| D203 | انتقال زنده (سیاهه §۳): درصد احتمال/ماندن دیگر از وضعیت خبر یا LLM ساخته نمی‌شود؛ امتیاز اعتبار ۸۸/۷۲ و پاداش ۰ حذف شد. کارت، کپشن و ربات مقدار غایب (احتمال، اعتبار، داغی، شمارهٔ پیراهن، نیاز تیم، پیکان حرکت، آرایش، میله‌های ارزش و EV) را پنهان می‌کنند؛ ماژول رقبای خودکار دیگر ساخته نمی‌شود. «⇄» دوئل رأی خالی را ۵۰ نمی‌کند. تست `tests/test_d203_transfer_no_invented_numbers.py`؛ پرست‌ها و pin کارت‌ها بدون تغییر | null ≠ 0 | برگشت‌پذیر |

| D204 | دوئل AI (سیاهه §۴): امتیاز ۹۴، آمارهای پیش‌فرض و آمار ۷۵–۹۹ درخواستی از LLM و شمارهٔ پیراهن ۱۰/۰۷ حذف شد. متن مدلِ دارای عدد بی‌پشتوانه (جز سال/فصل، نام طرفین و `topic_hint`) با پیش‌فرض جایگزین یا حذف می‌شود؛ عدد حروفی («هشت») تشخیص داده نمی‌شود. کارت امتیاز/شمارهٔ غایب را پنهان می‌کند (شامل دوئل بازی‌های امروز که «XGP» و «/ ۱۰۰» خالی داشت). `tests/test_d204_ai_debate_no_invented_numbers.py` | null ≠ 0 | برگشت‌پذیر |
| D205 | ESPN و football-data (سیاهه §۵): آمار جدول و نتیجهٔ نبوده (و نتیجهٔ بازی شروع‌نشده) `None` است؛ خلاصهٔ هفتهٔ ۵ لیگ از جدول ناقص ساخته نمی‌شود (اسنپ‌شات قبلی تیمِ بی‌آمار را «بهترین دفاع با ۰ گل خورده» می‌نامید، پس `arch04/expected.json` بازتولید شد و تست برابری خلاصهٔ هفته را از جدول کامل می‌سازد). گلِ بی‌دقیقه بعد از وقت اضافه مرتب می‌شود؛ «None پاس گل» و «۰ گل»ِ football-data حذف شد. جدول `standings_free`/`open_football_hub` قسمت ۲ است. `tests/test_d205_espn_football_data_null_not_zero.py` | null ≠ 0 | برگشت‌پذیر |
| D206 | جدول لیگ (سیاهه §۶): آمار نبودهٔ football-data، ESPN، OpenLigaDB، worldcup26، لیگ ایران و xG آندراستت `None` است؛ امتیاز از `w*3+d` ساخته نمی‌شود و بازی بی‌نتیجهٔ OpenLigaDB «۰-۰» نیست. کارت «—» نشان می‌دهد و «بهترین حمله/دفاع»، نوار ۳ تیم، «فاصله تا بقا» (با خط فرضی ۱۲) و خلاصهٔ هفته را از دادهٔ ناقص نمی‌سازد. دو باگ کنارش: دفاع با ۰ گل خورده از «بهترین دفاع» حذف می‌شد؛ رتبهٔ اعشاری ESPN (۱.۰) رتبهٔ رسمی حساب نمی‌شد. تفاضل گل کارت قدرت فرم از گل‌ها محاسبه می‌شود. `tests/test_d206_standings_null_not_zero.py` | null ≠ 0 | برگشت‌پذیر |
| D207 | پست بازیکن حدس زده نمی‌شود: پستِ نامعلومِ گلزن (ESPN، football-data، OpenLigaDB، کارت گلزنان) «گلزن» است، نه «مهاجم»؛ مدافع کناریِ football-data دیگر «مهاجم» نیست؛ پرچم ذخیرهٔ Understat (`S`) پست نیست. ESPN اگر دستهٔ گل نداشته باشد مهرهٔ کلیدی نمی‌سازد (عدد شوت «گل» می‌شد). `tests/test_d207_no_guessed_position.py` | null ≠ 0 | برگشت‌پذیر |
| D208 | سیاهه §۸: خلاصهٔ هفتهٔ مبتنی بر جدول (بوندس‌لیگا/لالیگا) `formRank` ندارد (قبلاً برابر رتبهٔ جدول بود)؛ کارت در این حالت «جدول رده‌بندی» است، بدون ادعای فرم و نشان «ثابت». نام رقابت از کلید `name` جدول. `tests/test_d208_wrapup_no_invented_form.py` | null ≠ 0 | برگشت‌پذیر |
| D209 | سیاهه §۸: هدر فشردهٔ `standings_card` کارت‌های «بیشترین بازدهی» و «بدشانس‌ترین تیم» را فقط با xPTS و امتیاز همهٔ تیم‌ها می‌سازد (قبلاً بدون xPTS صدر و قعر جدول این نام‌ها را می‌گرفتند). تغییر عمدی ظاهر: ستون‌ها برابر تعداد کارت‌ها. `tests/test_d209_compact_hero_no_luck_without_xpts.py` | null ≠ 0 | برگشت‌پذیر |
| D210 | سیاهه §۸: آمار باشگاه غیرانگلیسی در `quote_free` از `teams` جدول و کلیدهای `pts`/`gf`/`gd` خوانده می‌شود (قبلاً هرگز آمار نمی‌داد)؛ تطبیق با کد باشگاه یا دقیقاً یک نام؛ گلِ صفر صفر می‌ماند و مقدار نبوده حذف می‌شود. تست دادهٔ ساختگیِ `test_v382_quote_fixes` با شکل واقعی هماهنگ شد. `tests/test_d210_quote_non_english_club_stats.py` | null ≠ 0 | برگشت‌پذیر |
| D211 | سیاهه §۸: `_fotmob_pos_fa` پست ناشناخته (از جمله `positionId` عددی) را «بازیکن» می‌نویسد، نه «مهاجم»؛ رشتهٔ خالی نیست چون `_valid_motm` پست لازم دارد. `tests/test_d211_fotmob_unknown_position.py` | null ≠ 0 | برگشت‌پذیر |
| D212 | سیاهه §۸: ماژول «عدالت آماری» (`standings_card`) فقط وقتی ساخته می‌شود که `pts` و `xpts` همهٔ تیم‌ها معلوم باشد (هر دو کارت ادعای کل جدول‌اند)؛ وگرنه در فهرست ماژول‌های ناموجود استودیو می‌آید و جدول می‌ماند. تغییر عمدی ظاهر فقط در حالت دادهٔ ناقص؛ پین‌ها عوض نشدند. `tests/test_d212_justice_module_needs_full_xpts.py` | null ≠ 0 | برگشت‌پذیر |
| D213 | سیاهه §۸: مسیر FPL در `quote_free._attach_real_fpl_stats` مقدار نبودهٔ xG/گل/پاس/کلین‌شیت را حذف می‌کند، نه `0`؛ جمع تیم فقط با مقدار معلومِ همهٔ بازیکنان ساخته می‌شود؛ صفر واقعی می‌ماند. `tests/test_d213_quote_fpl_stats_null_not_zero.py` | null ≠ 0 | برگشت‌پذیر |
| D214 | سیاهه §۸: `matchweek_wrapup_free` «بدشانس‌ترین» و سه‌تایی‌های G − xG را فقط وقتی می‌سازد که xG همهٔ تیم‌های بازی‌کرده کامل باشد؛ xG تیم فقط با مقدار معلومِ همهٔ بازیکنانش جمع می‌شود. تغییر عمدی ظاهر فقط با دادهٔ ناقص. `tests/test_d214_wrapup_unluckiest_needs_full_xg.py` | null ≠ 0 | برگشت‌پذیر |
| D215 | سیاهه §۸: «کلین‌شیت» تیم در `quote_free` مسیر FPL از بازی‌های تمام‌شدهٔ `fixtures` شمرده می‌شود، نه بیشینهٔ بازیکنان؛ بدون بازی یا با نتیجهٔ نامعلوم حذف می‌شود. تست D213 مطابق آن به‌روز شد. `tests/test_d215_quote_fpl_team_clean_sheets_from_fixtures.py` | عدد درست | برگشت‌پذیر |
| D216 | سیاهه §۸: «گل زده فصل» تیم در `quote_free` مسیر FPL از نتایج بازی‌های تمام‌شدهٔ `fixtures` شمرده می‌شود (با گل‌به‌خودی حریف)، نه جمع گل بازیکنان؛ بدون بازی، با نتیجهٔ نامعلوم یا خطای دریافت حذف می‌شود و به جمع بازیکنان برنمی‌گردد. تست‌های D213 و D215 مطابق آن به‌روز شدند. دو سطر خالیِ شکنندهٔ جدول پیش از D214 و D215 حذف شد. `tests/test_d216_quote_fpl_team_goals_from_fixtures.py` | عدد درست | برگشت‌پذیر |
| D217 | مالک: چهار نمونهٔ `config/transfer_presets.json` حذف شدند (فایل `[]`؛ بارگذار می‌ماند). مرجع طراحی `transfer_radar` جای‌نگهدار بی‌نام و بی‌عدد است؛ ربات دکمهٔ پریست را فقط با وجود پریست نشان می‌دهد و بدون خبر زنده همین را می‌گوید. تست‌های کارت از `tests/fixtures/transfer_sample.json` می‌خوانند. `studio_templates/transfer_radar.html` (مرجع طراحی) تغییر نکرد. سه pin کارت `transfer_radar` به‌روز شد. `tests/test_d217_no_transfer_samples.py` | عدد ساختگی و خبر کهنه کنار نام خبرنگار واقعی | از تاریخچهٔ git |
| D218 | مالک: `pollA` دست‌ساز از ده پرست `config/this_or_that_presets.json` حذف شد. امتیاز و آمار ماندند و کارت پرست، وقتی عددی نشان می‌دهد، برچسب «ارزیابی تحریریه» دارد (مانند D199). چیدمان `rapid` و دوئل غیرپرست برچسب ندارند. `studio_templates/this_or_that.html` (مرجع طراحی) تغییر نکرد. `tests/test_d218_this_or_that_editorial_label.py` | رأی ساختگی؛ عدد دست‌ساز نباید داده دیده شود | از تاریخچهٔ git |
| D219 | مالک: امتیاز «داغ بودن» خبر زندهٔ انتقال به شکل «۷۸ از ۱۰۰» با برچسب «شاخص XGPedia» نمایش داده می‌شود، نه با ٪؛ سربرگ فهرست ربات هم توضیح می‌دهد. «انطباق تاکتیکی» تغییر نکرد. `tests/test_d219_transfer_hotness_index.py` | شاخص کلیدواژه‌ای نباید احتمال انتقال دیده شود | برگشت‌پذیر |
| D220 | ردیف‌های کهنهٔ «تصمیم مالک» در سیاهه §۱ و §۲ با D197–D200 هماهنگ شد؛ مورد تازهٔ §۹ (پیش‌فرض ساختگی ویدیوی انتقال) ثبت و پرامپت چت بعد به‌روز شد | سیاهه باید وضعیت واقعی کد را بگوید | — |
| D221 | `transfer_radar_flash` بدون نام بازیکن، مبدأ و مقصد ساخته نمی‌شود (خطای خوانا)؛ نمونهٔ «گیوکرش ← آرسنال» حذف شد و فیدر ویدیو حالا فهرست `live` را می‌خواند. `tests/test_d221_transfer_video_needs_data.py` | null ≠ 0؛ هرگز دادهٔ ساختگی | برگشت‌پذیر |
| D222 | `compute_openfootball_h2h` نام‌ها را با `canonical_team_name` تطبیق می‌دهد («Man City» = «Manchester City FC»)؛ نام خارج از نگاشت مثل قبل زیررشته‌ای است. `tests/test_d222_openfootball_short_names.py` | تقابل نام کوتاه صفر می‌شد و «Milan» با «Internazionale Milano» قاطی می‌شد | برگشت‌پذیر |
| D223 | شکست گیت پیکسلی `transfer_radar` پس از D217 از مرجع محلی کهنه بود (جای‌نگهدار بدون عدد)، نه از کد؛ پس از هر تغییر عمدی ظاهر، مالک `pixel_gate.py --write` می‌زند. پرامپت چت بعد به‌روز شد | مرجع پیکسلی در مخزن و handoff نیست | — |
| D224 | پشتیبان «متن لینک» FotMob متن را به تکه‌های نام می‌شکند و هر تکه را با `_teams_match` می‌سنجد (`_match_fotmob_link_text`)؛ ترتیب نام‌ها جابه‌جایی میزبان/میهمان را می‌دهد؛ `href` دیگر جزو متن تطبیق نیست (اسلاگ «-vs-» در مرحلهٔ قبل بررسی می‌شود). `tests/test_d224_fotmob_link_text_fallback.py` | کل متن لینک با هویت یک تیم مقایسه می‌شد و هرگز تطبیق نمی‌داد؛ تطبیق زیررشته‌ای تیم اشتباه می‌گرفت | برگشت‌پذیر |
| D225 | هفتهٔ دوبل FPL: آمار هر بازی با `providers/fpl_fixture_stats.py` جدا می‌شود (دقیقه از `explain`، شمارش‌ها و BPS از `fixtures[].stats`)؛ xG/xA بازیکن دو-بازی و xG تیمش خالی می‌ماند (صفرِ هفته صفر می‌ماند). بدون `fixtures[].stats` نمرات و جزئیات پس‌ازبازی ساخته نمی‌شوند و «ستارهٔ روز» اعلام نمی‌شود. xG تیمِ بی‌داده در نتایج روز دیگر 0.0 نیست. `tests/test_d225_fpl_double_gameweek.py` | `live.stats` جمع کل هفته است و گل و نمرهٔ بازی دیگر روی کارت این بازی می‌آمد | برگشت‌پذیر |
| D226 | نتایج روز (FPL): `motm` هر بازی مال همان بازی است؛ ستارهٔ روز بیشترین BPS روز است و اگر دادهٔ یک بازی نامعلوم باشد اعلام نمی‌شود (ستارهٔ بازی‌های معلوم می‌ماند). کف 6.5 حذف شد و نمره «برآورد XGPedia» دارد (D198). کارت دیگر ستارهٔ یک بازی را «ستاره روز» نمی‌کند و پیش‌فرض 8.8 حذف شد (بی‌نمره «—»). کارت لیگ برتر ESPN هم ستارهٔ روز را می‌گیرد. پین HTML تغییری نکرد. `tests/test_d226_matchday_star.py` | null ≠ 0 و عدد ساختگی ممنوع | برگشت‌پذیر |
| D227 | کارت `live_24h_all`: اگر روی کارت بازی غیر لیگ برتر هم باشد، ستارهٔ FPL «ستاره روز لیگ برتر» نام می‌گیرد؛ اگر هیچ بازی لیگ برتر روی کارت نباشد ستاره حذف می‌شود. کارت فقط لیگ برتر و کارت `eng.1` تغییری ندارند. پین HTML تغییری نکرد. `tests/test_d227_live_all_star_scope.py` | ادعای ستاره نباید از دامنهٔ داده‌اش بزرگ‌تر باشد | برگشت‌پذیر |
| D228 | `editorialNote` کارت‌های `live_24h_*`: کارت تجمیعی تعداد و گل **بازی‌های روی کارت** (حداکثر ۸) را می‌گوید نه همهٔ بازی‌ها؛ بیش از دو لیگ «چند لیگ»؛ عددهای متن (کارت تجمیعی و تک‌لیگی، کارت و کپشن) فارسی‌اند. ظاهر و پین HTML تغییری نکرد. `tests/test_d228_live_note_scope.py` | متن باید با سرجمع و فهرست همان کارت بخواند؛ شمردن همه و نام بردن از ۸ بازی لیگ‌ها را جا می‌انداخت | برگشت‌پذیر |
| D229 | `editorialNote` کارت `live_24h_all`: «نبرد شاخص روز» همان بازی `featuredIdx` است (پرگل‌ترین، در تساوی کم‌اختلاف‌ترین) نه تازه‌ترین بازی؛ متن روی کارت و کپشن عوض می‌شود، پین HTML نه. `tests/test_d229_live_note_featured.py` | متن باید با کارت بخواند؛ عوض‌کردن `featuredIdx` چیدمان کارت را تغییر می‌داد | برگشت‌پذیر |

| D230 | `parse_espn_finished_24h_matches`: فقط رویداد `completed=True` با امتیاز هر دو تیم وارد کارت ۲۴ ساعته می‌شود؛ «post» تنها (Postponed/Canceled/Abandoned) و امتیاز نبوده رد می‌شود. AET/PEN با `completed=True` می‌ماند. پین HTML تغییری نکرد. `tests/test_d230_espn_24h_only_played_matches.py` | null ≠ 0؛ بازی برگزارنشده نباید «0-0 FT» منتشر شود | برگشت‌پذیر |
| D231 | رویداد ESPN بدون `completed=True` نتیجه نیست: در `espn_free` (آمار تیم، خلاصهٔ بازی، دریافت ۲۴ ساعت، موج زمانی)، `players_rating_free` و `live_ticker_free` رد می‌شود؛ تیکر برای «post» ناتمام کارتی نمی‌سازد. کلید غایب هم مثل D230 «ناتمام» است. fixtureهای بازی تمام‌شده `completed` گرفتند. پین HTML تغییری نکرد. `tests/test_d231_post_without_completed_is_not_a_result.py` | null ≠ 0؛ بازی Postponed به شکل «۰–۰ پایان بازی» بیرون می‌آمد و مخرج موج زمانی را بزرگ می‌کرد. ریسک: اگر آینهٔ worldcup26.ir کلید `completed` نفرستد، بازی تمام‌شده‌اش در تیکر دیده نمی‌شود (payload تأیید نشده) | برگشت‌پذیر |
| D232 | برچسب کارت ۲۴ ساعته از `status.type` ساخته می‌شود: `STATUS_FINAL_PEN` یا `FT-Pens` ← «PEN»، `STATUS_FINAL_AET` یا `AET` ← «AET»، وگرنه «FT». برش ۶ نویسه‌ای `shortDetail` حذف شد. نتیجهٔ ضربات پنالتی (`shootoutScore`) روی کارت نیامد (افزودن محتوا، جدا). پین HTML تغییری نکرد. `tests/test_d232_espn_24h_penalty_label.py` | برچسب «FT» برای بازیِ تمام‌شده با پنالتی نادرست است |
| D233 | برچسب کارت نمرات بازیکنان (scoreboard و summary در ESPN) مثل D232 از `status.type` ساخته می‌شود: PEN، AET یا FT. تابع به `providers/shared.espn_final_label` رفت تا هر دو کارت یک منبع داشته باشند. اگر summary وضعیت نداشته باشد، برچسب scoreboard می‌ماند. مسیر FPL (لیگ برتر) «FT» ماند. پین HTML تغییری نکرد. `tests/test_d233_players_rating_penalty_label.py` | «پایان مسابقه • FT» برای بازیِ پنالتی و وقت اضافه نادرست است |
| D234 | کارت ۲۴ ساعته `shootoutScore` را می‌خواند و زیر نتیجه «پنالتی X — Y» می‌نویسد؛ در تساوی، بازندهٔ پنالتی کم‌رنگ می‌شود (بازی شاخص و بنتو). فقط وقتی برچسب «PEN» است و هر دو عدد معتبر و نابرابرند؛ وگرنه کلید ساخته نمی‌شود. تغییر ظاهر عمدی و فقط برای بازیِ پنالتی؛ پین HTML تغییری نکرد. `tests/test_d234_24h_shootout_score.py` | «۱–۱ PEN» برنده را نشان نمی‌داد؛ null ≠ 0 |
| D235 | کارت نمرات بازیکنان برای بازیِ پنالتی `shootoutScore` را از scoreboard و summary می‌خواند: زیر نتیجه «پنالتی X — Y»، کم‌رنگی بازنده در تساوی، و خط پنالتی با نام برنده در کپشن. اگر summary عدد نداشت، عدد scoreboard حفظ می‌شود. عدد نبوده، نامعتبر یا برابر = هیچ. توابع مشترک به `providers/shared` (`espn_shootout`) و `card_kit/helpers` رفت؛ خروجی D234 و پین HTML تغییر نکرد. `tests/test_d235_players_rating_shootout.py` | ادامهٔ D234؛ null ≠ 0 |
| D236 | تحلیل کارت نمرات برای بازیِ پنالتی برنده را می‌گوید: متن جایگزین جملهٔ «X در ضربات پنالتی N بر M برنده شد» را اضافه می‌کند و همین جمله به پرامپت LLM می‌رود. عدد نبوده یا برابر = متن و پرامپت مثل قبل. خروجی LLM پس‌پردازش نمی‌شود (کارت و کپشن خط پنالتی قطعی دارند). کمک‌تابع در خود provider ماند تا وابستگی تازه به render ساخته نشود. `tests/test_d236_players_rating_verdict_shootout.py` | ادامهٔ D235؛ null ≠ 0 |
| D237 | ۱۱ نفر اول FPL در کارت نمرات از `stats.starts` می‌آید؛ مرتب‌سازی: فیکس، نامعلوم، ذخیره و داخل هرکدام دقیقه و BPS. بی‌این فیلد (یا پرنشده) ترتیب مثل قبل. هفتهٔ دوبل: `starts` جمع هفته است، پس فقط ۰ یا برابر تعداد بازی‌های انجام‌شدهٔ بازیکن قطعی است؛ وگرنه نامعلوم. نام فیلد با پاسخ زنده تأیید نشده. قالب کارت و پین HTML تغییر نکرد. `tests/test_d237_fpl_starting_xi.py` | مصدومِ زودتعویض‌شده از ترکیب بیرون می‌افتاد و ذخیرهٔ پردقیقه «فیکس» نشان داده می‌شد |
| D238 | نمودار `mvtrend` کارت انتقال دیگر سال ثابت ۲۰۲۱–۲۰۲۶ ندارد: `finance.mv` فقط فهرست عدد است و سال از آن درنمی‌آید. برچسب فقط از `finance.mvHistory.labels` (شکلی که قالب استودیو از قبل می‌خواند) و فقط وقتی هم‌طول `vals` باشد. مقدار نبوده یا نامعتبر حذف می‌شود؛ کمتر از دو عدد = بدون ماژول؛ شروع صفر = بدون درصد رشد. سری ساختگی `[10,20,35,50,65,…]` از قالب استودیو حذف شد. بی‌برچسب، ارتفاع SVG از 249 به 205 می‌رسد. پین HTML تغییر نکرد. `tests/test_d238_transfer_mvtrend_years.py` | سیاهه §۳؛ null ≠ 0 |
| D239 | قالب استودیوی انتقال (`studio_templates/transfer_radar.html`) پیش‌فرض ساختگی ندارد: `stage` نبوده = بدون ماژول مسیر؛ `hotspots` نبوده = بدون نقشهٔ حرارتی؛ `arrow` نبوده = بدون فلش و نقطهٔ بازیکن (مثل رندرر پایتون)؛ سن و شمارهٔ پاک‌شده در ویرایشگر خالی می‌مانند (قبلاً ۲۴ و ۹). رندر خودکار این قالب را نمی‌خواند؛ خروجی تصویر آن فقط اسکرین‌شات دستی است. `tests/test_d239_transfer_studio_no_defaults.py` | سیاهه §۱۹؛ null ≠ 0 |
| D240 | مرحلهٔ مذاکرات انتقال فقط وقتی معلوم است نشان داده می‌شود: `compute_rumor_hotness` برای خبر بدون سرنخ `stage=None` برمی‌گرداند (قبلاً ۲) و کارت برای مقدار نبوده یا خارج از ۱..۵ ماژول مسیر را پنهان می‌کند (قبلاً `0` «مرحله ۲» و `6` «مرحله ۵» می‌شد). `tests/test_d240_transfer_stage_not_invented.py` | null ≠ 0؛ خبر بی‌سرنخ «تماس ایجنت» نبود |
| D241 | مصدومیت: مرحلهٔ ریکاوری و «شانس بازی بعد» فقط وقتی منبع داده باشد: خبر RSS دیگر `stage: 1` و `nextProb: 10` ندارد؛ FPL هم `stage` نمی‌گیرد (قبلاً از روی درصد ساخته می‌شد) و `chance` نبوده = `None` (قبلاً ۰ یا ۵۰). کارت مقدار نبوده یا خارج از بازه (۱..۵ و ۰..۱۰۰) را پنهان می‌کند و متن جایگزین و پرامپت درصد نمی‌سازند. `tests/test_d241_injury_stage_prob_not_invented.py` | null ≠ 0؛ FPL مرحلهٔ ریکاوری نمی‌دهد |
| D242 | مصدومیت: `injury_free` (FPL) دیگر درصد «تطابق» جایگزین را از xGI نمی‌سازد (قبلاً `72 + xgi90*24`)، سختی نبوده `None` است (قبلاً ۳) و گل/پاس گل نبوده نوشته نمی‌شود. کارت تطابق و سختی نبوده را پنهان می‌کند (صفر واقعی تطابق می‌ماند) و بدون ناحیهٔ شناخته‌شده اسکن بدن ندارد (قبلاً همسترینگ)؛ ظاهر پریست‌ها تغییر نکرد | null ≠ 0؛ FPL درصد تطابق نمی‌دهد |
| D243 | قالب استودیوی مصدومیت: `nextProb`، `stage`، `reinjuryRisk`، تطابق، سختی و ناحیهٔ بدن فقط وقتی معتبر باشند نشان داده می‌شوند (هم‌بازهٔ کارت). قبلاً پیش‌فرض ۰/۲/۳۰/۳/همسترینگ داشتند و ریسک عود واقعی `0` «۳۰٪» می‌شد. خروجی پریست‌ها تغییر نکرد. `tests/test_d243_injury_studio_no_defaults.py` | null ≠ 0 |
| D244 | کارت، کپشن، پنل ربات و قالب استودیوی مصدومیت: `severity` نبوده/ناشناخته بدون برچسب و با رنگ خنثی (دیگر «غیبت قطعی» نیست)؛ `grade` نبوده پنهان؛ ردیف `impact` بدون هر دو طرف و فصل `history` بدون `days` حذف (ماژول خالی پنهان)؛ مجموع و ریسک عود نبوده پنهان؛ ناحیهٔ `unspecified` بدون اسکن. خروجی پریست‌ها و pinها تغییر نکرد. `tests/test_d244_injury_missing_is_hidden.py` | null ≠ 0 |
| D245 | مصدومیت: خبر RSS دیگر `severity` (حدس کلیدواژه‌ای)، `grade` (`WIRE ALERT`)، `eta` و `returnDate` جای‌پرکن ندارد. کارت و کپشن، `diagnosis`/`eta`/`returnDate` نبوده را پنهان می‌کنند (نه «—»)؛ شبکهٔ KPI به تعداد خانه‌ها؛ برچسب پنل بدون `None`؛ حکم پیش‌فرض بدون تشخیص و شانس ساخته نمی‌شود. خروجی پریست‌ها تغییر نکرد. `tests/test_d245_injury_rss_and_blank_fields.py` | null ≠ 0 |
| D246 | مصدومیت: خبر RSS حکم و برچسب پیش‌فرض «گزارش رسمی» نمی‌گیرد (حکم نبوده = پنهان). FPL و دستی بدون تغییر. `tests/test_d246_rss_not_official_report.py` | تیتر رسانه گزارش رسمی نیست |
| D247 | مصدومیت: ناحیه و ترجمهٔ تشخیص با کلمهٔ کامل (قبلاً `Football` = مچ پا، `Illness - Expected back` = کمر)؛ back/head/face/hand/eye فقط با زمینهٔ پزشکی. `knee`/`meniscus`/`patella` ناحیهٔ تازهٔ `knee` («زانو»)، نه `acl`؛ دیگر خودبه‌خود «سنگین/بلندمدت» نیست. کارت و قالب استودیو. `tests/test_d247_injury_zone_whole_words.py` | null ≠ 0؛ رباط صلیبی حدس زده نشود |
| D248 | مصدومیت FPL: بازگشت نامعلوم → `returnDate=None` و `eta=None` (بلندمدت بدون تغییر)، تا کارت/کپشن/پنل پنهانش کنند. امضای `translate_injury_diagnosis_fa` تغییر نکرد. `tests/test_d248_fpl_unknown_return_is_none.py` | null ≠ 0 |
| D249 | مصدومیت: کمر/دنده/بازو/دست دیگر ناحیهٔ `shoulder` نیست (`unspecified` = اسکن پنهان؛ تشخیص می‌ماند). «راست» ساختگی از `INJURY_ZONES` و `injury_lab.html` و فیلد بی‌مصرف `side` حذف شد (در خروجی چاپ نمی‌شدند). انتظار D247 برای کمر و دست به‌روز شد. `tests/test_d249_injury_zone_no_fake_shoulder_or_side.py` | null ≠ 0؛ ناحیهٔ تازه (طراحی جدید) اضافه نشد |
