# Handoff D225

## اجرا (PowerShell)
```
git am XGPedia_D225.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1765 passed و visual-qa 7/7. قالب کارت‌ها تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- D225: در هفتهٔ دوبل FPL، نمرات بازیکنان، جزئیات پس‌ازبازی و نتایج روز فقط آمار همان بازی را می‌گیرند.
- xG بازیکنِ دو-بازی و xG تیمش خالی می‌ماند، چون FPL فقط جمع هفته را می‌دهد. نتایج روز ممکن است آن را از Understat/ESPN پر کند (مسیر موجود).

## بررسی‌شده در این محیط (Linux)
- pytest (در ۴ دسته): 1714 passed، 51 skipped (دارایی‌های حذف‌شده از handoff). ruff، لایه‌ها و لینک سندها سبز.
- visual-qa اجرا نشد (فونت برند در handoff نیست)؛ روی ویندوز تأیید شود.
- FPL زنده آزموده نشد: ساختار `explain` و `fixtures[].stats` با دادهٔ ساختگی تست شده. پس از اولین هفتهٔ دوبل یک کارت را با سایت FPL مقایسه کن.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
