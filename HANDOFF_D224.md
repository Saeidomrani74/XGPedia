# Handoff D224

## اجرا (PowerShell)
```
git am XGPedia_D224.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1761 passed و visual-qa 7/7. ظاهر کارت‌ها تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- D224: پشتیبان «متن لینک» FotMob حالا تطبیق می‌دهد و اگر ترتیب نام‌ها برعکس باشد xG را جابه‌جا می‌کند.
- تست قدیمی که «هرگز تطبیق نمی‌دهد» را قفل کرده بود وارونه شد.

## بررسی‌شده در این محیط (Linux)
- pytest (در ۴ دسته): 1710 passed، 51 skipped. ruff، لایه‌ها و لینک سندها سبز.
- visual-qa: ۰ از ۷ با «Vazirmatn font failed to load»؛ روی کامیت مبنا هم همین است (فونت برند در handoff نیست). روی ویندوز باید تأیید شود.
- FotMob زنده آزموده نشد؛ قالب متن لینک با دادهٔ ساختگی تست شده است.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
