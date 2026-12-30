# Handoff D236

## اجرا (PowerShell)
```
git am XGPedia_D236.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1858 passed و visual-qa 7/7. قالب HTML کارت تغییر نکرده؛ `card_html_pins` و `pixel_gate --write` لازم نیست.

## تغییرات
- تحلیل کارت نمرات (متن جایگزین و پرامپت LLM) در بازیِ پنالتی برنده را می‌گوید. بازی‌های دیگر مثل قبل.

## تأیید نشده
- پاسخ LLM واقعی آزمایش نشده؛ فقط پرامپت بررسی شد.
- نام فیلد `shootoutScore` هنوز با درخواست زندهٔ ESPN تأیید نشده (از D234/D235).

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
