# Handoff D233

## اجرا (PowerShell)
```
git am XGPedia_D233.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1811 passed و visual-qa 7/7. پین HTML تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- کارت نمرات بازیکنان: بازیِ پنالتی «PEN» و وقت اضافه «AET» می‌خورد (قبلاً همیشه «FT»).

## تأیید نشده
- شکل `status` در summary و scoreboard با درخواست زنده تأیید نشده؛ تست‌ها payload ساختگی دارند.
- باز: سیاهه §۱۶ (`shootoutScore`).

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
