# Handoff D239–D240

## اجرا (PowerShell)
```
git am XGPedia_D239-D240.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1884 passed و visual-qa 7/7. هنگام pytest، `daily-sync.bat` در حال اجرا نباشد (A20).

## تغییرات
- D239: قالب استودیوی انتقال برای مرحله، نقشهٔ حرارتی، فلش، سن و شمارهٔ نبوده چیزی نمی‌سازد.
- D240: کارت انتقال مرحلهٔ نامعلوم را پنهان می‌کند؛ خبر زندهٔ بدون سرنخ دیگر «مرحله ۲» نمی‌گیرد.

## اینجا اجرا شد
- pytest در ۴ دسته: 1833 passed و 51 skipped (جمعاً 1884). ruff، لایه‌ها و لینک سند: نتیجه در پاسخ چت. visual-qa اینجا اجرا نشد (فونت برند نیست).

## کار بعد
سیاهه §۲۰: درصد ساختگی `nextProb: 10` در خبر زندهٔ مصدومیت.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
