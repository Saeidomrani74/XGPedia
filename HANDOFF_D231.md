# Handoff D231

## اجرا (PowerShell)
```
git am XGPedia_D231.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1796 passed و visual-qa 7/7. پین HTML تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- بازی به‌تعویق‌افتاده، لغوشده یا نیمه‌کاره دیگر در آمار تیم، امتیاز بازیکنان، تیکر زنده و موج زمانی گل‌ها «تمام‌شده» حساب نمی‌شود.
- fixture پنج تست قدیمی کلید `completed` گرفت.

## تأیید نشده
آینهٔ worldcup26.ir کلید `completed` می‌فرستد یا نه. اگر نه، بازی تمام‌شده‌اش در تیکر دیده نمی‌شود.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
