# Handoff D249

## اجرا (PowerShell)
```
git am XGPedia_D249.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 2011 passed و visual-qa 7/7.

## تغییرات (سیاهه §۲۵، دو مورد اول)
- کمر/دنده/بازو/دست: ناحیه ندارند، اسکن پنهان و تشخیص باقی است.
- «راست» از برچسب ناحیه‌ها و فیلد بی‌مصرف `side` حذف شد.
- خروجی ۴۸ حالت کارت پریست‌ها بایت‌به‌بایت ثابت؛ `pixel_gate --write` لازم نیست.

## اینجا چه اجرا شد و چه نشد
Python 3.12 بدون شبکه: pytest و ruff نصب نشد. تست D249 (قرمز ۸ → سبز ۱۰)، D247 (۲۵ سبز) و `test_v855_review4_unified`/`test_v31_four_modular_cards` تا حد بدون fixture با اجراکنندهٔ موقت؛ قالب استودیو در Chromium بدون خطا. **کل تست‌ها، ruff و visual-qa اجرا نشد.**

## کار بعد
دو مورد باقی‌ماندهٔ §۲۵؛ مورد تازه در §۲۶.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
