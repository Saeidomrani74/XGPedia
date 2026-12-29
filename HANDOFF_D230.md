# Handoff D230

## اجرا (PowerShell)
```
git am XGPedia_D230.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1788 passed و visual-qa 7/7. پین HTML تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- کارت ۲۴ ساعته: بازی به‌تعویق‌افتاده، لغوشده یا نیمه‌کاره و بازی بی‌امتیاز دیگر وارد نمی‌شود.
- سیاهه §۱۵: موارد مشابه در سه ماژول دیگر (باز).

## محیط اینجا
1734 passed و 54 skipped در ۴ دسته؛ ruff و لایه‌ها سبز. visual-qa اجرا نشد (فونت برند در handoff نیست).

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
