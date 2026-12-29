# Handoff D221–D223

## اجرا (PowerShell)
```
git am XGPedia_D221-D223.mbox
python tools/pixel_gate.py --write
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1755 passed و visual-qa 7/7.

## شکست `transfer_radar`
باگ کد نبود. D217 دادهٔ نمونهٔ کارت مرجع را با جای‌نگهدار عوض کرد و مرجع پیکسلی ویندوز قدیمی ماند.
اینجا رندر پیش و پس از D217–D220 مقایسه شد (بدون فونت برند): فقط همین کارت فرق دارد، با همان ناحیهٔ (0, 0, 1042, 1314).

## تغییرات
- D221: `transfer_radar_flash` بدون بازیکن، مبدأ و مقصد خطا می‌دهد. فیدر ویدیو فهرست `live` را می‌خواند (قبلاً هیچ دادهٔ زنده‌ای نمی‌رسید).
- D222: تقابل openfootball نام کوتاه (Man City) را می‌شناسد؛ Milan دیگر Inter را نمی‌گیرد.
- D223: سند و پرامپت.

## محدودیت
فیدهای RSS انتقال نام مبدأ و مقصد ندارند؛ پس ویدیوی انتقال از ربات و CLI فعلاً همیشه خطای «دادهٔ انتقال نیست» می‌دهد.

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
