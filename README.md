# XGPedia v0.99.23 — موتور محتوای آماری فوتبال

رسانهٔ فارسی تحلیل داده‌محور فوتبال: **عدد را API می‌دهد، متن را مدل زبانی می‌نویسد، تصویر را قالب HTML می‌سازد.**
مدل زبانی هرگز عدد از حافظهٔ خودش نمی‌نویسد.

## از کجا شروع کنم

| سند | برای چه |
|---|---|
| `START_NEW_CHAT_PROMPT.md` | وضعیت روز و کار بعدی |
| `PROJECT_BIBLE_AND_ROADMAP.md` | معماری، قوانین دائمی، نقشهٔ راه |
| `docs/OPERATIONS_RUNBOOK_FA.md` | کار روزانه، بکاپ، رخدادها |
| `docs/CLI_REFERENCE_FA.md` | همهٔ ۴۲ زیرفرمان `run.py` (تولیدشده از کد) |
| `docs/DATA_SOURCE_CHAINS_FA.md` | زنجیرهٔ منابع داده |
| `docs/LINEAGE_AND_ARCHIVE_FA.md` | تبار کد و مرزهای آرشیو |

## شروع سریع روی ویندوز

Python 3.12 یا بالاتر (مالک: 3.14). هر نسخه را در **پوشهٔ تازه** باز کنید.

```powershell
.\setup.bat
.\.venv\Scripts\Activate.ps1
pip install -r requirements.lock
playwright install chromium
python check_env.py
python run.py sync-results
python run.py fixtures --days 7
python run.py status
```

`setup.bat` فقط هستهٔ پروژه و `pytest` را نصب می‌کند؛ رندر و ربات به `requirements.lock` نیاز دارند.
کلیدها را از روی `.env.example` در `.env` بگذارید. فونت‌ها، لوگوها و عکس‌ها در zip تحویل نیستند.

### چرا خروجی ترمینال همه انگلیسی است؟

سه دلیل — هر سه محدودیت خود ویندوز است، نه انتخاب سلیقه‌ای:

1. **فایل‌های bat**: پردازشگر `cmd.exe` فایل‌های bat حاوی متن فارسی/UTF-8 را غلط تجزیه می‌کند (دستورها از وسط می‌شکنند — مثل `'cho' is not recognized`).
2. **متن فارسی در کنسول**: کنسول قدیمی ویندوز (`cmd.exe`) متن راست‌به‌چپ را درست شکل نمی‌دهد — حروف فارسی جدا و برعکس نمایش داده می‌شوند. این مشکل رندر خود ویندوز است و از داخل کد قابل اصلاح نیست.
3. بنابراین **همهٔ پیام‌های ترمینال (bat + پایتون) انگلیسی/ASCII** هستند تا در هر ترمینالی درست دیده شوند. اسناد و گزارش‌های فایل (README، docs/، provider-test.md) فارسی می‌مانند چون در ادیتور/مرورگر درست رندر می‌شوند.

## اندازه و وضعیت سنجیده‌شده (v0.99.23)

- ۱۹۷ فایل پایتون در `src/` + `run.py` (حدود ۷۶٬۶۰۰ خط)، ۲۵۴ فایل تست، ۴۲ زیرفرمان.
- ۲۶ خانوادهٔ کارت + ۷ ماژول داخلی، ۵۴ پرووایدر و ۱۰۳ اندپوینت (`capability-report`؛ شمارش است، نه آزمون زنده).
- ویندوز + Python 3.14 (مالک): **1608 passed**. ruff، check_layers و visual-qa 7/7 پیش از D183 سبز بودند.
- لینوکس + Python 3.12: 1557 passed و 51 skipped (به‌خاطر دارایی‌های غایب)؛ ruff و check_layers سبز.

**آزموده‌نشده:** macOS؛ کل مجموعه روی لینوکس + 3.14؛ ویندوز + 3.12؛ نتیجهٔ اجرای GitHub Actions؛ VPS؛ انتشار واقعی روی کانال‌ها در فاز ۸.

## محدودیت‌های شناخته‌شده

- جستجوی inline تلگرام عمداً غیرفعال است (U2).
- انتشار خودکار پیش‌فرض خاموش و پشت `core/auto_publish_guard.py` است.
- بکاپ روزانهٔ خودکار وجود ندارد (بخش ۲ runbook).

## ساختار

```
src/xgpedia/   analytics, core, editorial, media, normalization, providers, publishers, render, workflows
config/        نگاشت تیم‌ها، دانشنامه، presetها
studio_templates/  قالب‌های استودیو
tools/         نگهبان‌ها و ابزار ساخت بسته
tests/
run.py         درگاه خط فرمان
```

## قواعد حیاتی

- فقط فوتبال.
- **null ≠ 0** و هرگز عدد ساختگی.
- رندر ۱۰۰٪ آفلاین؛ بدون `import requests`.
- xG دو provider ادغام نمی‌شود؛ هر عدد منتشرشده تا پاسخ خام provider ردیابی‌پذیر است.

## بررسی پیش از تحویل

```powershell
python -m pytest tests/ -q --basetemp=.pytest_tmp_run
ruff check src/ run.py
python tools/check_layers.py
python tools/check_doc_links.py
python run.py visual-qa
```

## عیب‌یابی ویندوز

| علامت | علت | راه‌حل |
|---|---|---|
| `'python' is not recognized` | پایتون در PATH نیست | نصب مجدد با تیک «Add python.exe to PATH»؛ یا اجرای bat از داخل «Command Prompt» بعد از `py -3` |
| پیام‌های عجیب قطعه‌قطعه در bat (مثل `'cho' is not recognized`) | فایل bat ویرایش شده و متن فارسی گرفته | نسخهٔ سالم را از zip دوباره باز کنید؛ فایل‌های bat فقط ASCII بمانند |
| `ImportError: cannot import name ...` در تست‌ها | **فایل‌های به‌جامانده از نسخهٔ قبلی** — extract جدید روی پوشهٔ قدیمی انجام شده | پوشهٔ قدیمی را کامل حذف/تغییرنام دهید و zip را در پوشهٔ تازه باز کنید، بعد setup.bat |
| فارسی برعکس/جدا در ترمینال | کنسول ویندوز متن RTL را درست رندر نمی‌کند | طبیعی است — خروجی‌های ترمینال این پکیج انگلیسی است؛ فارسی فقط در فایل‌ها و اسناد است |
| `[FAIL] football-data.co.uk ... handshake timed out` | کندی/فیلترینگ شبکه به میزبان CSV | check_env سه بار تلاش می‌کند؛ اگر باز هم نشد VPN یا ساعت دیگری امتحان کنید |
| `pytest: No module named pytest` | نصب توسعه‌ای بدون dev | `pip install pytest` (در setup.bat خودکار است) |
| خطای ۴۲۹ در fixtures | سقف ۱۰ درخواست/دقیقه football-data.org | چند ثانیه صبر؛ آداپتر خودش backoff می‌زند |
| تازگی داده > ۴ روز در status | تعطیلی بین‌المللی یا تغییر ساختار CSV | فایل خام همان روز را در `data/raw/` ببینید |
