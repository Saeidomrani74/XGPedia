# Handoff D226

## اجرا (PowerShell)
```
git am XGPedia_D226.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1770 passed و visual-qa 7/7. پین HTML تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- D226: هر بازی لیگ برتر ستارهٔ خودش را دارد؛ نمره کف ساختگی ندارد و «برآورد XGPedia» برچسب خورده.
- کارت دیگر ستارهٔ یک بازی را «ستاره روز» نمی‌کند و پیش‌فرض 8.8 ندارد.

## بررسی‌شده در این محیط (Linux)
- pytest (در ۴ دسته): 1716 passed، 54 skipped. ruff، لایه‌ها و لینک سندها سبز.
- visual-qa اجرا نشد (فونت برند در handoff نیست).
- جا شدن برچسب «(برآورد XGPedia)» روی کارت زنده چشمی دیده نشده؛ FPL زنده هم آزموده نشد.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
