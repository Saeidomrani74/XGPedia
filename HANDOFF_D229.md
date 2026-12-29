# Handoff D229

## اجرا (PowerShell)
```
git am XGPedia_D229.mbox
python -m pytest tests/ -q --basetemp=.pytest_tmp_run ; ruff check src/ run.py ; python tools/check_layers.py ; python run.py visual-qa
```
انتظار: 1779 passed و visual-qa 7/7. پین HTML تغییر نکرده؛ `pixel_gate.py --write` لازم نیست.

## تغییرات
- کارت تجمیعی `live_24h_all`: «نبرد شاخص روز» در متن (و کپشن) همان بازی برجستهٔ کارت است.
- سیاهه §۱۴: باگ مهم تازه — بازی به‌تعویق‌افتاده «0-0 FT» می‌شود. **تا رفع آن، کارت ۲۴ ساعته را پیش از انتشار با نتایج واقعی چک کن.**

## پرامپت چت بعد
متن `START_NEW_CHAT_PROMPT.md`.
