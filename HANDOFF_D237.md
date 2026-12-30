# Handoff D237

## اجرا (PowerShell)
```
git am XGPedia_D237.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1862 passed و visual-qa 7/7. قالب HTML کارت تغییر نکرده؛ `card_html_pins` و `pixel_gate --write` لازم نیست.

## تغییرات
- ۱۱ نفر اول FPL در کارت نمرات از `stats.starts` می‌آید. بدون این فیلد مثل قبل.
- هفتهٔ دوبل: اگر `starts` وضعیت همین بازی را معلوم نکند، جای خالی با دقیقه و BPS پر می‌شود.

## اینجا اجرا شد
- 1808 passed و 54 skipped (جمعاً 1862)، ruff و لایه‌ها و لینک سند سبز. visual-qa اینجا اجرا نشد.

## تأیید نشده
- فیلد `starts` در `event/{gw}/live` فقط در یک کتابخانهٔ شخص ثالث دیده شد، نه با درخواست زنده.
- آرایش هنوز از پست FPL بازیکنان شمرده می‌شود (سیاهه §۱).

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
