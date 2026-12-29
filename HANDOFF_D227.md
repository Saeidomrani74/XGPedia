# Handoff D227

## اجرا (PowerShell)
```
git am XGPedia_D227.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1773 passed و visual-qa 7/7. پین HTML تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- کارت چندلیگی `live_24h_all`: «ستاره روز لیگ برتر»؛ اگر هیچ بازی لیگ برتر روی کارت نباشد، ستاره نمی‌آید.
- برچسب «(برآورد XGPedia)» دیگر از وسط نمی‌شکند.
- سیاهه §۱۲: دو مورد باز تازه.

## بررسی‌شده در این محیط (Linux، Python 3.12)
- pytest (۴ دسته): 1722 passed، 51 skipped. ruff، لایه‌ها و لینک سندها سبز.
- visual-qa اجرا نشد (فونت برند در handoff نیست).
- داک ستاره با فونت جایگزین رندر شد: برچسب دو خط می‌شود و بیرون نمی‌زند؛ با فونت برند و دادهٔ زنده دیده نشده.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
