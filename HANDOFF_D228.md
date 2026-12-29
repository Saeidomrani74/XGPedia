# Handoff D228

## اجرا (PowerShell)
```
git am XGPedia_D228.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1776 passed و visual-qa 7/7. پین HTML تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- کارت تجمیعی `live_24h_all`: متن خلاصه تعداد و گل همان بازی‌های روی کارت را می‌گوید؛ بیش از دو لیگ «چند لیگ».
- عددهای متن خلاصهٔ کارت‌های `live_24h_*` (روی کارت و در کپشن) فارسی شد.
- سیاهه §۱۳: یک مورد باز تازه.

## بررسی‌شده در این محیط (Linux)
- pytest: 1725 passed، 51 skipped. ruff، لایه‌ها و لینک سندها سبز.
- visual-qa اجرا نشد (فونت برند در handoff نیست). کارت با دادهٔ زنده دیده نشده.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
