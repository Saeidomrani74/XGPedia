# Handoff D238

## اجرا (PowerShell)
```
git am XGPedia_D238.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1869 passed و visual-qa 7/7. `card_html_pins` و `pixel_gate --write` لازم نیست.

## تغییرات
- نمودار ارزش بازار دیگر سال ثابت ندارد. برای نمایش برچسب: `finance.mvHistory = {"vals": [...], "labels": [...]}`.
- قالب استودیوی انتقال بدون دادهٔ `mv` نمودار ساختگی نمی‌کشد.

## اینجا اجرا شد
- pytest در ۴ دسته: 1818 passed و 51 skipped (جمعاً 1869)؛ ruff، لایه‌ها و لینک سند سبز.
- کارت بدون برچسب یک بار رندر و دیده شد (۴:۵). بخش `mvtrend` قالب استودیو فقط با node و تابع‌های جعلی آزمایش شد، نه در مرورگر. visual-qa اینجا اجرا نشد.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
