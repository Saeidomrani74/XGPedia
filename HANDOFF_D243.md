# Handoff D243

## اجرا (PowerShell)
```
git am XGPedia_D243.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1936 passed و visual-qa 7/7.

## تغییرات
فقط قالب استودیوی مصدومیت؛ مقدار نبوده یا خارج از بازه پنهان می‌شود:
- شانس بازی بعد، مرحلهٔ ریکاوری، ریسک عود، تطابق، سختی، اسکن بدن.
- رفع باگ: ریسک عود واقعی `0` «۳۰٪» نشان داده می‌شد.
- خروجی پریست‌ها (۶۰ حالت) بدون تغییر؛ کارت‌ها و pinها دست نخورده.

## اینجا اجرا شد
Python 3.12: pytest در ۴ دسته 1885 passed و 51 skipped (جمعاً 1936)؛ ruff، لایه‌ها و لینک سند سبز. visual-qa اینجا اجرا نشد (فونت برند نیست).

## کار بعد
سیاهه §۲۲.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
