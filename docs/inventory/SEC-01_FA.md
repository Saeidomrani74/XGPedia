# SEC-01 — ممیزی رازها، لاگ و توکن

مسیرها نسبت به `src/xgpedia/`. دامنه: خواندن توکن، رسیدن آن به لاگ/دیتابیس، allowlist رسانه، نام فایل
از ورودی کاربر، دسترسی callbackها. روش: جست‌وجوی ایستا و بازتولید آفلاین؛ آزمون نفوذ یا شبکهٔ واقعی نبوده.

## یافته‌ها

| کد | شدت | محل | یافته | وضعیت |
|----|-----|------|-------|-------|
| SEC-03 | بالا | `core/alerting.py` (`_default_send`) | خطای HTTP ارسال هشدار، نشانی کامل با **توکن ربات** را در traceback خط فرمان (`run.py send-alerts`) چاپ می‌کرد. بازتولید شد (401). | اصلاح شد |
| SEC-04 | متوسط | `publishers/telegram_publish.py` (`_record_publish_result`)، `workflows/scheduling.py`، `core/error_metrics.py` | متن خام استثنا بدون redaction ذخیره یا برای ادمین ارسال می‌شد. نشت واقعی از این مسیر بازتولید نشد. | اصلاح شد |
| SEC-05 | متوسط | `providers/dynamic_crests.py` (دریافت URL لوگو از رجیستری)، `_lookup_registered_url` | URL که از دادهٔ ارائه‌دهندهٔ بیرونی می‌آید بدون محافظ SSRF دریافت می‌شود. محافظ فقط در `media/free_media.py` است. | **باز**: فهرست میزبان مجاز کرست لازم است |
| SEC-06 | پایین | `media/free_media.py` (`validate_safe_external_url`) | خطای DNS نادیده گرفته می‌شود و بررسی DNS با اتصال واقعی اتمیک نیست (rebinding). میزبان‌ها allowlist دارند. | **باز** |

## بدون یافته
- همهٔ چهار router ربات میدلور ادمین دارند (`publishers/telegram_bot.py`، `_ensure_admin_guard`).
- دانلود فایل کاربر در ربات پیدا نشد.
- لاگ آدرس پروکسی ماسک می‌شود؛ توکن X با مجوز 0600 نوشته می‌شود.

## محدودیت
- فیلتر redaction فقط روی لاگ است؛ traceback استثنای مهارنشده از آن رد نمی‌شود.
- خطاهای ربات که برای ادمین فرستاده می‌شوند (`str(e)`) تک‌به‌تک ردیابی نشدند.

## چک‌لیست فاز ۶

### ماتریس دسترسی callback
| Router | فایل ثبت | گارد ادمین |
|---|---|---|
| `router` (شامل `bot_studio_*`) | `bot_core.py` | `telegram_bot.py` در سطح ماژول |
| `modular_router` | `modular_cards_bot.py` | `_ensure_admin_guard` پیش از include |
| `video_studio_router` | `video_studio_bot_ui.py` | همان |
| `encyclopedia_router` | `encyclopedia_bot_ui.py` | همان |

همهٔ callbackها (از جمله `api:health_reset`، `llm:set:`، `reel:`) فقط برای ادمین‌اند؛ نقش جداگانه‌ای وجود ندارد.
تست: `tests/test_stage2_sec01_callback_guard.py`.

### اعتبارنامه‌های آپلود و انتشار
- X، اینستاگرام، بله، ایتا و تلگرام از `.env` خوانده می‌شوند؛ توکن‌های تازه‌شدهٔ X در `data/x_oauth_tokens.json`.
- `.env`، فایل‌های session و توکن در `.gitignore` هستند و `data/` و `.env*` وارد zip تحویل نمی‌شوند.
- `IG_PASSWORD` و `IG_SESSIONID` متن ساده در `.env` می‌مانند (ریسک پذیرفتهٔ استفادهٔ تک‌کاربره).

### گیت لایسنس (U3)
پاسخ مالک: استفادهٔ سرگرمی، لایسنس لازم نیست. با کاربرد تجاری دوباره باز می‌شود.

### وضعیت SSRF
`media/free_media.py` محافظ دارد؛ دریافت لوگوی کرست ندارد (SEC-05، باز).
