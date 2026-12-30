# Handoff D246–D248

## اجرا (PowerShell)
```
git am XGPedia_D246-D248.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 2001 passed و visual-qa 7/7.

## تغییرات (سیاهه §۲۴)
- D246: خبر RSS حکم و برچسب «گزارش رسمی» نمی‌گیرد.
- D247: ناحیه و ترجمهٔ تشخیص با کلمهٔ کامل (قبلاً `Illness - Expected back` «آسیب‌دیدگی کمر» می‌شد). زانو ناحیهٔ جدا دارد، نه رباط صلیبی.
- D248: بازگشت نامعلوم FPL = `None` و پنهان.
- خروجی کارت و کپشن پریست‌ها (۳۲ حالت) با مبنا یکسان؛ `pixel_gate --write` لازم نیست.

## اینجا اجرا شد
Python 3.12: pytest در ۴ دسته 1950 passed و 51 skipped. ruff، لایه‌ها و لینک سند سبز. visual-qa اجرا نشد.

## کار بعد
سیاهه §۲۵.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
