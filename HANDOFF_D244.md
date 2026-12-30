# Handoff D244

## اجرا (PowerShell)
```
git am XGPedia_D244.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1958 passed و visual-qa 7/7.

## تغییرات (سیاهه §۲۲)
نبوده = پنهان، در کارت، کپشن، پنل ربات و قالب استودیو:
- `severity` نبوده دیگر «غیبت قطعی» نیست؛ `grade` نبوده دیگر `MEDICAL` نیست.
- ردیف `impact` ناقص و فصل `history` بدون `days` حذف می‌شود؛ `0` واقعی می‌ماند.
- ناحیهٔ `unspecified` اسکن بدن ندارد.
- خروجی پریست‌ها بدون تغییر (کارت ۴۸ حالت و قالب استودیو با مبنا یکسان). pinها دست نخورده؛ `pixel_gate --write` لازم نیست.

## اینجا اجرا شد
Python 3.12: pytest در ۴ دسته 1907 passed و 51 skipped (جمعاً 1958)؛ ruff، لایه‌ها و لینک سند سبز. visual-qa اینجا اجرا نشد (فونت برند نیست).

## کار بعد
سیاهه §۲۳.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
