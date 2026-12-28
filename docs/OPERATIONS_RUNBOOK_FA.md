# runbook عملیات (DOC-04)

دستورها برای PowerShell 5.1 در ریشهٔ پروژه‌اند. همهٔ پرچم‌ها: `docs/CLI_REFERENCE_FA.md`.

راهنماهای تخصصی: انتشار اول `docs/GATE3_RUNBOOK.md`، بازیابی پایگاه `docs/RESTORE_DRILL_RUNBOOK_FA.md`، اصلاحیه `docs/CORRECTIONS_WORKFLOW_FA.md`.

## ۱. روزانه

```powershell
python run.py status
python run.py daily
python run.py bot
python run.py data-quality-check
```

`daily` برای بازی‌های فردا پیش‌نویس و کارت می‌سازد و اجرای دوباره پست تکراری نمی‌سازد. کد خروج ۱ یعنی اجرا ناقص بوده.
ربات باید جداگانه روشن باشد تا صف تأیید و زمان‌بند کار کنند. زمان‌بندی روزانه: `daily-sync.bat` (لاگ در `logs\daily.log`).

## ۲. بکاپ روزانه (دستی)

**بکاپ خودکار روزانه وجود ندارد.** کد فقط پیش از مهاجرت اسکیما بکاپ می‌گیرد؛ هدف RPO ≤ 24h فقط با اجرای این دستور (دستی یا با Task Scheduler) برقرار می‌شود:

```powershell
python -c "from src.xgpedia.db import backup_database as b; print(b(reason='manual'))"
```

خروجی در `data\backups\` است. یک نسخه را روی دیسک دیگری هم نگه دارید. حذف خودکار بکاپ‌های قدیمی هم فراخوانی نمی‌شود.
`.env`، پوشهٔ `brand\` و `assets\` در این بکاپ نیستند.

## ۳. انتشار گیرکرده یا نامعلوم

**پیش از هر اقدام، کانال را نگاه کنید.** `release_retry` برای پیامی که واقعاً ارسال شده پست تکراری می‌سازد.

```powershell
python run.py reconcile-publishes
python run.py reconcile-publishes --post-id <ID> --action confirm_sent --message-id <CHAT:MSG>
python run.py reconcile-publishes --post-id <ID> --action release_retry
```

دستور اول فقط فهرست می‌کند (`ACTIVE` یعنی شاید ارسال هنوز در جریان است؛ صبر کنید). دومی وقتی پیام در کانال هست، سومی وقتی نیست.

اگر `XGPEDIA_PUBLISH_QUARANTINE` روشن است (پیش‌فرض خاموش؛ فقط پست و ریلز تلگرام):

```powershell
python run.py publish-quarantine
python run.py publish-quarantine --resolve sent --channel telegram --id <ID>
python run.py publish-quarantine --resolve retry --channel telegram --id <ID>
```

انتشار چندپلتفرمی و نظرسنجی قرنطینه ندارند؛ مقصد را دستی بررسی کنید.

## ۴. دادهٔ کهنه یا قطع منبع

```powershell
python run.py sync-results
python run.py fixtures --days 7
python run.py status
python run.py data-chains --card <CARD>
python run.py llm-status
```

هشدار کهنگی در وقفهٔ ملی طبیعی است. دادهٔ نبوده را دستی پر نکنید (null ≠ 0).

## ۵. توکن یا کانال

```powershell
python run.py check-telegram
python run.py gate3-check
python run.py x-auth
python run.py ig-auth
```

توکن فقط در `.env` یا رازهای CI. توکن لورفته را اول نزد ارائه‌دهنده باطل کنید.

## ۶. پیش و پس از تعویض نسخه

1. ربات و هر `run.py` را ببندید و بکاپ بخش ۲ را بگیرید.
2. نسخهٔ جدید را اعمال کنید و اجرا کنید:

```powershell
pip install -r requirements.lock
python -m pytest tests/ -q --basetemp=.pytest_tmp_run
ruff check src/ run.py
python tools/check_layers.py
python run.py restore-drill
python run.py visual-qa
```

3. اگر خراب شد: کد را به کامیت قبلی برگردانید (`git revert <hash>`). پایگاه را فقط وقتی برگردانید که داده خراب شده (`docs/RESTORE_DRILL_RUNBOOK_FA.md`)؛ بازگردانی، رکوردهای انتشارِ بعد از بکاپ را از بین می‌برد و خطر ارسال تکراری دارد.

## ۷. تحویل بسته

`build_handoff_zip.bat` بسته و `MANIFEST.json` را می‌سازد. محدودیت‌های آن: `docs/LINEAGE_AND_ARCHIVE_FA.md`.
