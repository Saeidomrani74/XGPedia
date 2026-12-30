# Handoff D242

## اجرا (PowerShell)
```
git am XGPedia_D242.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1923 passed و visual-qa 7/7.

## تغییرات
- کارت‌های زندهٔ FPL دیگر درصد «تطابق» برای جایگزین‌ها ندارند.
- سختی نبوده = بدون مربع سختی؛ میانگین فقط از مقدارهای معلوم.
- بدون ناحیهٔ شناخته‌شده اسکن بدن نیست و فقط تشخیص/مکانیسم می‌ماند.
- گل/پاس گل نبوده دیگر «۰» نوشته نمی‌شود.

## اینجا اجرا شد
Python 3.12: pytest در ۴ دسته 1872 passed و 51 skipped (جمعاً 1923)؛ ruff، لایه‌ها و لینک سند سبز. pin کارت‌ها تغییر نکرد. visual-qa اینجا اجرا نشد (فونت برند نیست).

## کار بعد
سیاهه §۲۱: `studio_templates/injury_lab.html`. موارد §۲۲ باز است.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
