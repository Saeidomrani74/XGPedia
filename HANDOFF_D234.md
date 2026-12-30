# Handoff D234

## اجرا (PowerShell)
```
git am XGPedia_D234.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1826 passed و visual-qa 7/7. پین HTML تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- کارت نتایج ۲۴ ساعت: برای بازیِ پنالتی، زیر نتیجه «پنالتی X — Y» (عدد هر تیم سمت خودش) و بازنده کم‌رنگ (بازی شاخص و بنتو).

## تأیید نشده
- نام فیلد `shootoutScore` با درخواست زندهٔ ESPN تأیید نشده؛ تست‌ها payload ساختگی دارند. اگر فیلد نباشد، کارت مثل قبل است.
- برچسب تحلیلی همان بازی هنوز «تساوی» است (نتیجهٔ ۹۰/۱۲۰ دقیقه).

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
