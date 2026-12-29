# Handoff D232

## اجرا (PowerShell)
```
git am XGPedia_D232.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1802 passed و visual-qa 7/7. پین HTML تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- کارت نتایج ۲۴ ساعت: بازیِ تمام‌شده با پنالتی «PEN» و با وقت اضافه «AET» می‌خورد (قبلاً پنالتی «FT» بود).

## تأیید نشده
- شکل وضعیت ESPN از مخزن‌ها و صفحه‌های عمومی تأیید شد، نه از درخواست زنده.
- باز: سیاهه §۱۶.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
