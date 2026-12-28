# گزارش اعتبارسنجی نهایی — Stage Two (فاز ۸، بخش ۵، گیت G8)

تاریخ: ۲۰۲۶-۱۲-۲۸ · نسخه: `v0.99.23` · در این بخش هیچ فایلی زیر `src/`، `tests/` یا `config/` تغییر نکرد.

## حکم

**G8 بسته می‌شود، با استثناهای ثبت‌شده در بخش ۶** (D192). «بسته» یعنی کار Stage Two از checkout تمیز
قابل راستی‌آزمایی است؛ به معنی آزمودن انتشار واقعی روی کانال‌ها نیست.

| معیار طرح | نتیجه |
|---|---|
| مجموعهٔ کامل تست از checkout تمیز سبز | ✅ CI (سه job) و اجرای مالک؛ سندباکس بدون شکست |
| harness خروجی بدون اختلاف | ✅ با پیکرهٔ جایگزین (بخش ۲) |
| restore drill اجرا و ثبت شد | ✅ پایگاه مصنوعی؛ کلون واقعی مانده |
| چک‌لیست امنیتی اجرا و ثبت شد | ✅ با موارد باز معوق |
| اسناد با کد هماهنگ، بررسی لنگر سبز | ✅ |
| دفتر تصمیم U1–U12 بسته | ✅ U11 صریحاً معوق (D191) |
| گیت‌های قبلی بسته | ✅ G4 و G5 با D192 |

## ۱. مجموعهٔ تست

| محیط | نتیجه | منبع |
|---|---|---|
| ویندوز + 3.14، کامیت `8489a1f` | **1609 passed** | گزارش مالک |
| همان، `visual-qa` | **7/7** | گزارش مالک |
| GitHub Actions (ubuntu 3.12 و 3.14، windows 3.14) | سبز | گزارش مالک |
| سندباکس: clone تمیز، لینوکس + 3.12، `requirements.lock` | **1558 passed، 51 skipped، 0 failed** | اجرای همین بخش |
| سندباکس: ruff، check_layers، check_doc_links، check_env_example، مرجع CLI | سبز | اجرای همین بخش |

۵۱ skip همه به‌دلیل دارایی غایب در zip است: گیت پیکسلی بدون فونت (۲۶)، کرست (۱۷)،
`design_masters` (۴)، فونت (۳)، پس‌زمینه (۱). `visual-qa` در سندباکس اجرا نشد.

محدودیت CI: نصب آن `pip install -e` است نه `requirements.lock`؛ `visual-qa` فقط روی 3.12 اجرا می‌شود و
گام `pip-audit` با `continue-on-error` است (سبز بودن CI به معنی پاک بودن ممیزی نیست).

## ۲. harness خروجی

- پین HTML کارت‌ها (`tests/fixtures/phase7/card_html_sha256.json`، ۷۸ hash = ۲۶ کارت × ۳ فرمت): **بدون اختلاف**.
- طرح «پیکرهٔ فاز ۳» را می‌خواهد. آن برداشت در مخزن نگه داشته نشده و `tools/behavior_snapshot.py` (D79) فقط دو
  برداشت هم‌روز را می‌سنجد. پین‌های فاز ۷ (D164) جایگزین آن‌اند؛ پس تغییر خروجی **پیش از فاز ۷** با این پین‌ها
  سنجیده نمی‌شود. شواهد آن دوره، مقایسه‌های همان روز در گیت‌ها است (مثل D98، D106، D118).
- آرشیو iteration-147 مبنای مقایسه نیست (U1).

## ۳. restore drill

`python tools/restore_drill.py` روی پایگاه مصنوعی: `checks=23 failed=0 ... rollback=OK reupgrade=OK result=OK`.

**مانده:** تکرار روی کلون پایگاه واقعی مالک (بخش ۷ راهنمای `RESTORE_DRILL_RUNBOOK_FA.md`)؛ پایگاه v6 تمرین
شبیه‌سازی‌شده است.

## ۴. چک‌لیست امنیتی

| مورد | نتیجه |
|---|---|
| گارد ادمین همهٔ callbackها | ✅ `tests/test_stage2_sec01_callback_guard.py` |
| رد DOCTYPE در XML (SEC-02) | ✅ `tests/test_stage2_sec02_xml_doctype.py` |
| نشت راز در خطا و لاگ (SEC-03/04) | ✅ `tests/test_stage2_sec03_04_secret_leaks.py`، `tests/test_v999_redact_hardening.py` |
| توکن، کلید یا کلید خصوصی در فایل‌های کد | ✅ الگویی پیدا نشد (در راهنمای omnichannel فقط نمونهٔ ساختگی) |
| `.env`، session، توکن یا پایگاه در درخت | ✅ ندارد |
| `import requests`، `verify=False`، `shell=True`، `eval/exec`، `pickle`، `yaml.load` در کد | ✅ ندارد (تنها `shell=True` در docstring است) |
| `pip-audit` روی `requirements.lock` | ⚠️ یک مورد (پایین) |
| SSRF دریافت کرست (SEC-05)، rebinding (SEC-06) | ⏸ باز |

**Pillow 13.0.0، CVE-2026-137940:** تقسیم یا باقی‌ماندهٔ `ImageMath` روی تصویر ساخته‌شده می‌تواند فرایند را از کار
بیندازد. پروژه `ImageMath` را import نمی‌کند، پس این مسیر در کد ما نیست. در دادهٔ PyPI در تاریخ گزارش نسخهٔ
اصلاح‌شده‌ای ثبت نشده؛ قفل وابستگی تغییر نکرد. با انتشار اصلاح، نسخه بالا برود.

روش: تست‌ها و جست‌وجوی ایستا؛ آزمون نفوذ یا شبکهٔ واقعی نبوده است.

## ۵. دفتر تصمیم و گیت‌ها

- U8: بسته (D190). U11: معوق (D191). بقیه پیش‌تر بسته شده‌اند (`TRACEABILITY_B_FA.md` بخش ۲).
- G1، G2، G3، G6 و G7 پیش‌تر ثبت شده‌اند. G4 (فرض D119) و G5 (بدون ثبت صریح) با اجرای کامل سبز بعدی که
  تست‌های همان فازها را در بر دارد بسته شدند (D192).

## ۶. استثناها و موارد باز

- **جزئی:** DEBT-06 (حدود ۱۶۰ `except: pass` قضاوت نشده)، PERF-10.
- **معوق:** DEBT-07، SEC-05، SEC-06، REL-10، D78، D116، D117، D171، inline تلگرام (D72)، پورت «لغو، OAuth، سقف HTTP» (D189).
- **آزموده‌نشده:** انتشار واقعی و payload واقعی ارائه‌دهنده (U11)، macOS، VPS.
- **دادهٔ ساختگی یا `null≠0` باز** (D171 در D193 بسته شد؛ جزئیات: `NULL_ZERO_INVENTORY_FA.md`): رادار مناظره/انتقال، دوئل AI، پارسر ESPN و football-data.
  این‌ها با قانون محصول تعارض دارند و اولویت اول کار بعدی‌اند.
- **ایرادهای شناخته‌شده:** بکاپ روزانهٔ خودکار وجود ندارد (D185)؛ `BoundedTTLCache.update/setdefault` بدون انقضا؛
  تطبیق «Man City» در `compute_openfootball_h2h`؛ `post_id` در خطای کارت ماژولار.

## ۷. بازتولید روی ویندوز (PowerShell 5.1)

```powershell
git clone . ..\xg_clean ; cd ..\xg_clean ; python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pytest tests/ -q --basetemp=.pytest_tmp_run
.\.venv\Scripts\python.exe tools\check_layers.py ; .\.venv\Scripts\python.exe tools\check_doc_links.py
```

drill روی کلون واقعی (برنامه و ربات بسته باشند؛ از ریشهٔ پروژهٔ اصلی):

```powershell
Copy-Item data\dev.sqlite ..\clone_dev.sqlite
python tools\restore_drill.py --work-dir ..\xgpedia_drill --db ..\clone_dev.sqlite --json ..\xgpedia_drill_report.json
```
