# فاز ۷ — Testing and Regression Hardening (گیت G7) در ۶ بخش

هر بخش مستقل تحویل می‌شود (zip تغییرات + handoff کامل + پرامپت). وضعیت همین‌جا به‌روز می‌شود.

| بخش | تسک | محتوا | وضعیت |
|-----|-----|-------|-------|
| 1 | TEST-06، TEST-05، COMP-01/02 | ایزوله‌سازی درخت، ساعت ثابت، پایان خط، کف پایتون و ماتریس CI | ✅ |
| 2 | TEST-02 (الف) | characterization مولدها: کپشن خالی در موفقیت، ردیف draft پس از خطای رندر، افزایش post_id؛ دو تست ضعیف Review 4 (WAV و wrapper لیگ) | ✅ |
| 3 | TEST-02 (ب) | قرارداد providerها و پین HTML شانزده کارت مرجع (پس از سنجیدن پوشش موجود tools/behavior_snapshot.py) | ✅ |
| 4 | TEST-04 (الف) | گزارش coverage یک‌پیکربندی؛ studio_core_generators و h2h_teams_free | ✅ |
| 5 | TEST-04 (ب) | xg_engine_playwright و players_rating_free؛ سنجش دوباره؛ رندر آفلاین نشان (D169) | ✅ |
| 6 | TEST-01 + G7 | گیت golden/pixel با skip نام‌دار؛ بستن G7 (D172–D175) | ✅ کد؛ G7 منتظر اجرای مالک |

- کارت‌های کامل تسک‌ها: طرح جامع، «Phase 7».
- اگر async تازه‌ای نوشته شد، pytest-asyncio اول در pyproject اعلام شود (اصلاحیهٔ TEST-03).
- U11 پیوست نشد؛ مرجع پیکسلی را مالک با `python tools/pixel_gate.py --write` می‌سازد (`docs/inventory/TEST-01_FA.md`).
