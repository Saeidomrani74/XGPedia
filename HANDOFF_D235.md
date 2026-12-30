# Handoff D235

## اجرا (PowerShell)
```
git am XGPedia_D235.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1852 passed و visual-qa 7/7. پین HTML تغییر نکرده. ظاهر فقط برای بازیِ پنالتی عوض شده؛ اگر `pixel_gate` خطا داد: `python tools/pixel_gate.py --write`.

## تغییرات
- کارت نمرات بازیکنان: «پنالتی X — Y» زیر نتیجه (هدر کامل و فشرده)، بازنده کم‌رنگ‌تر، خط پنالتی و برنده در کپشن.

## تأیید نشده
- نام فیلد `shootoutScore` (در scoreboard و summary) با درخواست زندهٔ ESPN تأیید نشده؛ تست‌ها payload ساختگی دارند. اگر فیلد نباشد، کارت مثل قبل است.

## باز
سیاهه §۱۸: متن تحلیل کارت از برندهٔ پنالتی خبر ندارد.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
