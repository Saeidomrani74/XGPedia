# Handoff D241

## اجرا (PowerShell)
```
git am XGPedia_D241.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1903 passed و visual-qa 7/7. هنگام pytest، `daily-sync.bat` در حال اجرا نباشد (A20).

## تغییرات
- خبر RSS مصدومیت دیگر «مرحله ۱» و «۱۰٪» ندارد.
- کارت‌های زندهٔ FPL دیگر ماژول «نقشه راه ریکاوری» ندارند (FPL مرحله نمی‌دهد).
- درصد نبوده = بدون باکس «شانس بازی بعد»؛ صفر واقعی نمایش داده می‌شود.

## اینجا اجرا شد
Python 3.12: pytest در ۴ دسته 1852 passed و 51 skipped (جمعاً 1903)؛ ruff، لایه‌ها و لینک سند سبز. pin کارت‌ها تغییر نکرد. visual-qa اینجا اجرا نشد (فونت برند نیست).

## کار بعد
سیاهه §۲۱: درصد «تطابق» ساختگی جایگزین‌ها.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
