# Handoff D245

## اجرا (PowerShell)
```
git am XGPedia_D245.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1970 passed و visual-qa 7/7.

## تغییرات (سیاهه §۲۳)
- خبر RSS دیگر وضعیت حدسی، `WIRE ALERT`، «بررسی پزشکی» و «نامشخص» نمی‌سازد.
- کارت و کپشن `diagnosis`/`eta`/`returnDate` نبوده را پنهان می‌کنند (نه «—»).
- برچسب پنل ربات `None` چاپ نمی‌کند؛ بدون تشخیص و شانس بازی، حکم پیش‌فرض ساخته نمی‌شود.
- خروجی پریست‌ها (۹۶ حالت و کپشن) با مبنا یکسان؛ `pixel_gate --write` لازم نیست.

## اینجا اجرا شد
Python 3.12: pytest در ۴ دسته 1919 passed و 51 skipped (فونت/دارایی‌های حذف‌شده از handoff؛ جمعاً 1970). ruff، لایه‌ها و لینک سند سبز. visual-qa اجرا نشد.

## کار بعد
سیاهه §۲۴.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
