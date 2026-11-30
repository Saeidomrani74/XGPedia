# ماتریس قابلیت‌ها و دروازه‌های کیفیت XGPedia (`v0.86.1` — R40)

| حوزه | قابلیت / پوشش فعلی | وضعیت | مرجع کد / گیت |
| :--- | :--- | :---: | :--- |
| **خانواده‌های کارت** | ۲۵ خانوادهٔ کارت (ماژولار و چنداسلایدی) با فرمت‌های `4:5`، `9:16` و `16:9` | ✅ فعال | `src/xgpedia/render/card_kit/` |
| **دیزاین‌سیستم واحد** | پوستهٔ واحد `unified_shell.py` + `design_tokens.py` + ۲۵ فایل HTML تعاملی + گالری `index.html` | ✅ ۲۵/۲۵ سبز | `tools/export_design_masters.py` |
| **رقابت‌های تحت پوشش** | ۷ رقابت اروپا (`PL`, `CL`, `EL`, `PD`, `SA`, `BL1`, `FL1`) + رجیستری `league_live_registry.py` | ✅ فعال | `src/xgpedia/core/leagues.py` |
| **باشگاه‌ها و بازیکنان** | ۱۵۱ باشگاه متقارن ۱:۱ با ۱۵۱ لوگوی آفلاین + ۲۷۱ بازیکن یکتا + ۱۲ آیکون SVG اختصاصی | ✅ تأییدشده | `config/glossary_fa.json`, `brand/` |
| **موتور ویدیو و ریلز** | `motion_reel.py` + `video_pipeline.py` + سنتز صوت ۱۲۴ BPM با کش WAV (`R36`) + `reel_outbox` (`R01`) | ✅ فعال | `src/xgpedia/media/` |
| **پلتفرم‌های انتشار** | تلگرام (فعال)، اینستاگرام (آماده)، بله (آماده)، ایتا (آماده)، ایکس OAuth PKCE (`R16`/`R20`) | ✅ فعال | `src/xgpedia/publishers/` |
| **امنیت و پایداری (`A1–A6`)** | قفل اتمی `publish_claims`، `reel_outbox`، `reconcile-publishes`، SSRF guard (`R18`)، `core/redact.py` (`A4`)، `restore-drill` (`R27`) و چرخش بکاپ | ✅ تأییدشده | `db.py`, `core/redact.py`, `free_media.py` |
| **آزمون و CI** | `pytest` (۶۱۰+ تست)، `visual-qa` (۷/۷ + گیت ۲۵ کارت `R45`)، Ruff (`F821`/`F401`/`B023`)، `pip-audit` (`R41`) | ✅ سبز | `.github/workflows/pr_ci.yml` |
