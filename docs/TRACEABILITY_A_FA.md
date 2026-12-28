# ماتریس ردیابی (الف) — وضعیت نهایی ۹۲ تسک backlog

فاز ۸، بخش ۳ · 2026-12-28 · تصمیم: D188

## دامنه و حد اعتبار
- فهرست ۹۲ شناسه و فاز هر تسک از `XGPedia_Implementation_Handover.md` (خارج از مخزن) است. عنوان‌ها خلاصهٔ ثبت‌ها و تست‌هاست، نه متن طرح.
- disposition با شواهد مخزن سنجیده شد. در بخش ۴ کارت‌های Part VII رسید و ۷ تسک (جزئی و بدون تغییر) با «معیار پذیرش» تطبیق داده شد (`TRACEABILITY_B_FA.md`، D189)؛ ۸۵ تسک دیگر با کارت تطبیق نشده‌اند.
- تست‌های ارجاع‌شده در سندباکس لینوکس (Python 3.12) اجرا شدند: کل مجموعه پیش از این بخش 1557 passed و 51 skipped. مرحلهٔ «قرمز» بازسازی نشد (zip تاریخچهٔ git ندارد).
- «G بسته» از ثبت‌های `docs/decisions.md` و گزارش اجرای ویندوز مالک نقل شده است.

## وضعیت ثبت گیت‌ها
- G1، G2، G3 و G4-A/B با اجرای مالک ثبت شده‌اند (D99، D111 و بخش‌های فاز ۱ تا ۳). G6: D155. G7: D177، D178.
- **G4 نهایی با فرض بسته شد** (D119)، و برای **G5 ثبت صریح بسته‌شدن پیدا نشد**. اجراهای بعدی ویندوز روی کل درخت (D177: 1599 passed؛ D184: 1608 passed) کد هر دو فاز را دربر می‌گیرند.

## جمع‌بندی

| وضعیت | تعداد |
|---|---|
| ✅ انجام شد | ۸۳ |
| ◐ انجام جزئی | ۲ |
| ✖ رد موجه | ۴ |
| 🔎 بررسی شد، تغییری در این تسک لازم نشد | ۲ |
| ⏸ معوق | ۱ |
| جمع | ۹۲ |

## فاز ۱ — پایه و ایمنی (G1: تأیید مالک 2026-12-25)

| تسک | موضوع | وضعیت | ارجاع | یادداشت |
|---|---|---|---|---|
| TEST-03 | ثبت خط پایهٔ تست | ✅ | D60 | — |
| BUILD-03 | zip تحویل، مانیفست و اعتبارسنج | ✅ | D64 `tools/build_handoff_zip.py` `tools/release_validator.py` `tests/test_release_validator.py` | اعتبارسنج روی zip بخش ۲: ۶۳۲ ردیف، OK |
| BUILD-01 | حذف فایل سرگردان `{out.resolve()}` | ✅ | D63 `tests/test_stage2_build01_no_stray_artifact.py` | — |
| DEPS-01 | پین محیط و تکلیف `python-dotenv` | ✅ | D60، D61 `requirements.lock` | ۵۱ پین؛ dotenv ماند |
| DEPS-02 | حذف وابستگی بی‌مصرف `feedparser` | ✅ | D62 `tests/test_stage2_deps02_dependency_usage.py` | — |
| DATA-06 | مانور بازیابی دیتابیس | ✅ | D65 `tests/test_restore_drill.py` `docs/RESTORE_DRILL_RUNBOOK_FA.md` | — |

## فاز ۲ — مسائل بحرانی (G2 بسته)

| تسک | موضوع | وضعیت | ارجاع | یادداشت |
|---|---|---|---|---|
| DATA-03 | رجیستری عکس بازیکن پاک نشود (P0) | ✅ | D70 `tests/test_stage2_data03_photo_registry.py` | ذخیرهٔ اتمی: D137 |
| REL-07 | race در claim انتشار ریلز (P0) | ✅ | D69 `tests/test_stage2_rel07_reel_claim_race.py` | — |
| SEC-02 | دورزدن فیلتر DOCTYPE (P0) | ✅ | D68 `tests/test_stage2_sec02_xml_doctype.py` | — |
| BUG-01 | `check_env` و وابستگی حذف‌شده | ✅ | D67 `tests/test_stage2_bug01_check_env.py` | — |
| BUG-02 | نگهبان داده از دیتابیس تنظیم‌شده | ✅ | `tests/test_stage2_bug02_guard_db.py` | — |
| BUG-03 | خروجی `_http_get_json` در xG یوفا | ✅ | `tests/test_stage2_bug03_uefa_espn_xg.py` | — |
| BUG-04 | دوئل با دادهٔ ناقص | ✅ | D73، D75 `tests/test_stage2_bug04_duel_missing_data.py` | — |
| BUG-05 | جستجوی inline | ✅ | D72 (U2) `tests/test_stage2_bug05_inline_disabled.py` | غیرفعال شد؛ ایرادهای DB_PATH و team_name تا فعال‌سازی باقی است |
| BUG-06 | import ماژول ناموجود | ✅ | D74 (U9) `tests/test_stage2_bug06_missing_imports.py` | — |
| BUG-07 | نرمال‌سازی verdict | ✅ | `tests/test_stage2_bug07_verdict_fa.py` | — |
| BUG-08 | شکل واقعی دادهٔ openfootball | ✅ | `tests/test_stage2_bug08_openfootball.py` | ایراد جدا دربارهٔ نام کوتاه: بخش «موارد باز» |
| BUG-09 | نام انگلیسی در ادغام Opta | ✅ | `tests/test_stage2_bug09_opta_merge.py` | — |
| BUG-10 | نام خالی و تطبیق همهٔ تیم‌ها | ✅ | `tests/test_stage2_bug10_watchout.py` | — |
| BUG-11 | «None٪» روی کارت | ✅ | `tests/test_stage2_bug11_none_percent.py` | — |
| BUG-12 | toggleهای بی‌اثر | ✅ | D76 `tests/test_stage2_bug12_toggles.py` | پیش‌فرض خاموش |
| BUG-13 | شاخهٔ مستقل form_power و live_ticker | ✅ | `tests/test_stage2_bug13_branches.py` | — |
| BUG-14 | دکمهٔ «دادهٔ زنده» در ویدیو | ✅ | `tests/test_stage2_bug14_live_toggle.py` | — |
| BUG-15 | دکمه‌های قالب تولد | ✅ | `tests/test_stage2_bug15_bday_buttons.py` | — |
| BUG-16 | `del` و رکورد انقضای کش | ✅ | `tests/test_stage2_bug16_cache_del.py` | `update`/`setdefault`: بخش «موارد باز» |
| BUG-17 | بستن فایل تصویر | ✅ | `tests/test_stage2_bug17_image_handle.py` | — |

## فاز ۳ — بازآرایی معماری (G3)

| تسک | موضوع | وضعیت | ارجاع | یادداشت |
|---|---|---|---|---|
| ARCH-01 | ثبت پیش‌نویس در یک مسیر | ✅ | D87 `src/xgpedia/workflows/post_persistence.py` `tests/test_stage2_arch01_post_persistence.py` | — |
| ARCH-02 | غنی‌سازی matchday و تقسیم هندلرها | ✅ | D88، D89 `tests/test_stage2_arch02_matchday_enrichment.py` | تقسیم هندلرهای دو ربات معوق (D78) ؛ با معیار کارت: D189 |
| ARCH-03 | حذف چرخهٔ import | ✅ | D80، D81 `src/xgpedia/publishers/bot_core.py` `tests/test_stage2_arch03_import_cycles.py` | — |
| ARCH-04 | مسیر مشترک پنج لیگ ESPN | ✅ | D84 `src/xgpedia/providers/espn_league_live.py` `tests/test_stage2_arch04_league_parity.py` | — |
| ARCH-05 | قواعد و نگهبان لایه‌ها | ✅ | D83، D177 `tools/check_layers.py` `docs/ARCHITECTURE_LAYERS_FA.md` `tests/test_stage2_arch05_layering.py` | یال رو به بالا ۷۷→۷۳ |
| ARCH-06 | مرز بستهٔ design masters | ✅ | D82 `src/xgpedia/design_masters.py` `tests/test_stage2_arch06_package_boundary.py` | — |
| ARCH-07 | وضعیت روتین در core | ✅ | D85 `src/xgpedia/core/routine_state.py` `tests/test_stage2_arch07_routine_state.py` | — |
| ARCH-08 | کمک‌تابع‌های چیدمان بدون aiogram | ✅ | D86 `src/xgpedia/publishers/bot_layout_helpers.py` `tests/test_stage2_arch08_layout_helpers.py` | — |
| QUAL-01 | توزیع دستورهای CLI | ✅ | D90 `tests/test_stage2_qual01_cli_dispatch.py` | — |

## فاز ۴ — کیفیت کد (G4؛ D111، D118)

| تسک | موضوع | وضعیت | ارجاع | یادداشت |
|---|---|---|---|---|
| QUAL-02 | تابع مشترک میانگین تیم | ✅ | D100 `tests/test_stage2_qual02_03_06.py` | — |
| QUAL-03 | ادغام دو شاخهٔ یکسان | ✅ | D101 `tests/test_stage2_qual02_03_06.py` | — |
| QUAL-04 | نام‌های مردهٔ ارائه‌دهنده‌ها | ✅ | D94 `tests/test_stage2_qual_dead_names.py` | — |
| QUAL-05 | کد مردهٔ رندر | ✅ | D95 `tests/test_stage2_qual_dead_names.py` | — |
| QUAL-06 | کلیدهای ساخته‌شده با `chr()` | ✅ | D102 `tests/test_stage2_qual02_03_06.py` | — |
| QUAL-07 | re-exportهای بی‌مصرف (U8) | ✅ | D93، D97 `tests/test_stage2_qual07_inventory.py` `docs/inventory/QUAL-07_U8_inventory_FA.md` | `_PLAYER_FA_MAP` زنده است و ماند |
| QUAL-08 | نام‌های خصوصی بی‌ارجاع | ✅ | D96 `tests/test_stage2_qual_dead_names.py` | — |
| QUAL-09 | کمک‌تابع‌های تکراری کارت | ✅ | D103 `src/xgpedia/render/card_kit/helpers.py` `tests/test_stage2_qual09.py` | دو نامِ کارت طرح وجود نداشت |
| DEPS-03 | خوانندهٔ واحد توکن (U10) | ✅ | D104 `tests/test_stage2_deps03_token.py` | — |
| BUILD-02 | فایل‌های تکراری `designs/` (U4) | ✅ | D105 `tests/test_stage2_build02.py` | — |
| DEBT-02 | بدنه‌های تکراری | ✅ | D112 `tests/test_stage2_debt02.py` | — |
| DEBT-03 | مسیر واحد کارت‌های فید | ✅ | D114 `tests/test_stage2_debt03.py` | — |
| DEBT-04 | کد مرده و بی‌مصرف | ✅ | D108، D115 `tests/test_stage2_debt04_05.py` | پارامترهای بی‌مصرف به‌خاطر امضای عمومی ماندند؛ «پیام‌های تکراری ربات» بررسی نشد ؛ با معیار کارت: D189 |
| DEBT-05 | CSS مرده | ✅ | D109 `tests/test_stage2_debt04_05.py` | رندر پیکسل‌به‌پیکسل یکسان |
| DEBT-06 | خطاهای پنهان‌شده | ◐ | D110، D116 `tests/test_stage2_debt06_imports.py` `docs/inventory/DEBT-06_07_FA.md` | ۷ مورد از ۹ import اصلاح شد؛ حدود ۱۶۰ `except-pass` قضاوت نشده |
| DEBT-07 | فهرست بدهی باقی‌مانده | ⏸ | D110، D118 `docs/inventory/DEBT-06_07_FA.md` | فقط فهرست شد |

## فاز ۵ — کارایی (G5)

| تسک | موضوع | وضعیت | ارجاع | یادداشت |
|---|---|---|---|---|
| PERF-04 | بنچمارک و تطبیق تیم | ✅ | D120، D126 `tools/perf_bench.py` `tests/test_stage2_perf04_accent_fold.py` `tests/test_stage2_perf04_bench.py` | ۱۵۴ms→۱٫۵ms (ثبت D126) |
| PERF-01 | ایندکس نام تیم | ✅ | D121 `tests/test_stage2_perf01_team_names.py` | — |
| PERF-02 | الگوهای نام لیگ | ✅ | D122 `tests/test_stage2_perf02_leagues.py` | — |
| PERF-03 | «عدد روز» فقط یک بار | ✅ | D123 `tests/test_stage2_perf03_number_of_day.py` | — |
| PERF-05 | جدول fold هویت | ✅ | D124 `tests/test_stage2_perf05_06_folds.py` | — |
| PERF-06 | fold در config | ✅ | D125 `tests/test_stage2_perf05_06_folds.py` | — |
| PERF-07 | کوئری بی‌مصرف shotmap | ✅ | D127 `tests/test_stage2_perf07_shotmap.py` | سود در حد نویز |
| PERF-08 | یک اتصال برای تله‌متری رندر | ✅ | D128 `tests/test_stage2_perf08_telemetry.py` | — |
| PERF-09 | حافظهٔ شکست دریافت لوگو | ✅ | D129 `tests/test_stage2_perf09_badges.py` | — |
| PERF-10 | ریزبهینه‌سازی‌ها | ◐ | D122، D124، D130 `docs/perf/PHASE5_FA.md` | سهم leagues و identity انجام شد؛ بقیه با عدد رد شد |
| PERF-11 | کش loaderهای JSON | ✖ | D131 `docs/perf/PHASE5_FA.md` | میانگین ۰٫۱۷ms در هر تعامل |
| PERF-12 | سقف کش data-URI | ✖ | D132 `docs/perf/PHASE5_FA.md` | چنین کشی در کد نیست |
| PERF-13 | ماتریس Dixon-Coles | ✖ | D133 `docs/perf/PHASE5_FA.md` | ۴۳µs |
| PERF-14 | سنتز صوت با NumPy (U5) | ✖ | D134 `docs/perf/PHASE5_FA.md` | خروجی به نصب NumPy وابسته می‌شد |
| PERF-15 | `init_db` در مسیر Opta | ✅ | D135 `tests/test_stage2_perf15_init_db.py` | — |

## فاز ۶ — اطمینان و یکپارچگی داده (G6: D155)

| تسک | موضوع | وضعیت | ارجاع | یادداشت |
|---|---|---|---|---|
| REL-01 | NULL در میانگین‌ها | ✅ | D139 `tests/test_stage2_rel01_null_stats.py` | — |
| REL-02 | تلورانس تاریخ در مرز ماه | ✅ | D140 `tests/test_stage2_rel02_month_boundary.py` | — |
| REL-03 | منطقهٔ سقوط بدون rank | ✅ | D141 `tests/test_stage2_rel03_standings_rank.py` | — |
| REL-04 | ماژول بی‌داده در دوئل | ✅ | D141 `tests/test_stage2_rel04_h2h_modules.py` | — |
| REL-05 | لبه‌های رندر | ✅ | D142 `tests/test_stage2_rel05_render_edges.py` | پر کردن رادار مناظره با ۸۰ معوق |
| REL-06 | کش خراب و نوشتن اتمی | ✅ | D137، D138 `src/xgpedia/core/atomic_io.py` `tests/test_stage2_rel06_cache_integrity.py` | — |
| REL-08 | سلامت API بین دو فرایند | ✅ | D143 `tests/test_stage2_rel08_health_processes.py` | — |
| REL-09 | سیاست کار ماندهٔ ۱۵ دقیقه‌ای | 🔎 | D144 `docs/inventory/REL-09_FA.md` | تمدید lease → REL-10 |
| DATA-01 | اجرای تکراری اسکیما | ✅ | D145 `tests/test_stage2_data01_schema_once.py` | تأیید صریح مالک ثبت نشده (اجرا طبق D113) |
| DATA-02 | alias باشگاه ثبت‌نشده | ✅ | D146، D153 `tests/test_stage2_data07_current_clubs.py` | از راه DATA-07 بسته شد |
| DATA-04 | بازنویسی فایل دانشنامه (U12) | ✅ | D147 `tests/test_stage2_data04_encyclopedia.py` | — |
| DATA-05 | سخت‌سازی SQLite و قرنطینهٔ انتشار (U6) | ✅ | D148، D154 `tests/test_stage2_data05_sqlite_hardening.py` `tests/test_stage2_data05b_publish_quarantine.py` | قرنطینه پیش‌فرض خاموش است و omnichannel و نظرسنجی را پوشش نمی‌دهد ؛ با معیار کارت: D189 |
| SEC-01 | ممیزی امنیتی و callback | ✅ | D150 `docs/inventory/SEC-01_FA.md` `tests/test_stage2_sec01_callback_guard.py` | پیگیری‌ها: SEC-05/06 |
| DEBT-01 | پیش‌فرض هرس payload خام (U7) | ✅ | D152 `tests/test_stage2_debt01_raw_prune_dir.py` | حذف خودکار اضافه نشد |

## فاز ۷ — تست (G7: D177، D178)

| تسک | موضوع | وضعیت | ارجاع | یادداشت |
|---|---|---|---|---|
| TEST-01 | گیت پیکسلی | ✅ | D172، D177 `tools/pixel_gate.py` `tests/test_phase7_test01_pixel_gate.py` | این‌جا ۲۶ مورد skip (بدون فونت)؛ ویندوز مالک 26/26 |
| TEST-02 | پین کارت، صدا و قرارداد provider | ✅ | D161، D163–D165 `tests/test_phase7_test02_audio.py` `tests/test_phase7_test02_card_html.py` `tests/test_phase7_test02_generators.py` `tests/test_phase7_test02_provider_contracts.py` | — |
| TEST-04 | پوشش تست | ✅ | D167، D168، D170 `docs/inventory/TEST-04_FA.md` `tests/test_phase7_test04_h2h_teams_free.py` `tests/test_phase7_test04_players_rating_free.py` `tests/test_phase7_test04_xg_engine_playwright.py` | آستانهٔ اجباری اضافه نشد |
| TEST-05 | تست وابسته به ساعت | 🔎 | D158 `tests/test_v973_live_poster_iran_pgpl_and_tone_leagues.py` | از پیش رفع شده بود |
| TEST-06 | نشتی نوشتن در درخت | ✅ | D157 `tests/test_phase7_test06_tree_isolation.py` | — |
| COMP-01 | پایان خط | ✅ | D159 `tests/test_phase7_comp01_line_endings.py` | — |
| COMP-02 | کف نسخهٔ پایتون | ✅ | D160 `tests/test_phase7_comp02_python_floor.py` | — |

## فاز ۸ — مستندات

| تسک | موضوع | وضعیت | ارجاع | یادداشت |
|---|---|---|---|---|
| DOC-01 | `.env.example` و لنگر اسناد | ✅ | D180، D181، D183 `tools/check_env_example.py` `tools/check_doc_links.py` `tests/test_phase8_doc01_env_example.py` `tests/test_phase8_doc01_links.py` | — |
| DOC-02 | مرجع CLI | ✅ | D182 `docs/CLI_REFERENCE_FA.md` `tools/gen_cli_reference.py` `tests/test_phase8_doc02_cli_reference.py` | — |
| DOC-03 | تبار کد و مرز آرشیو | ✅ | D184 `docs/LINEAGE_AND_ARCHIVE_FA.md` | — |
| DOC-04 | runbook عملیات | ✅ | D185 `docs/OPERATIONS_RUNBOOK_FA.md` | بکاپ روزانهٔ خودکار: «موارد باز» |
| DOC-05 | README و اسناد ورودی | ✅ | D186، D187 `README.md` `PROJECT_BIBLE_AND_ROADMAP.md` `START_NEW_CHAT_PROMPT.md` | — |

## تسک‌های افزوده در حین اجرا (خارج از ۹۲)

| تسک | وضعیت | ارجاع | یادداشت |
|---|---|---|---|
| SEC-03 | ✅ | D151 `tests/test_stage2_sec03_04_secret_leaks.py` | خطای ارسال بدون URL توکن‌دار |
| SEC-04 | ✅ | D151 `tests/test_stage2_sec03_04_secret_leaks.py` | redact متن خطا |
| DATA-07 | ✅ | D153 `tests/test_stage2_data07_current_clubs.py` | ۱۶ باشگاه؛ کرست، `espn_id`/`fdo_id` و رنگ/ورزشگاه باقی |
| SEC-05 | ⏸ | D150، D155 | SSRF در دریافت کرست |
| SEC-06 | ⏸ | D150، D155 | طبق `docs/inventory/SEC-01_FA.md` |
| REL-10 | ⏸ | D144، D155 | تمدید lease روتین |

## موارد باز (برای بخش‌های ۴ و ۵)
1. بکاپ روزانهٔ خودکار وجود ندارد (D185)؛ دستور دستی در runbook است.
2. `BoundedTTLCache.update` و `setdefault` رکورد انقضا نمی‌سازند (`src/xgpedia/core/bounded_cache.py`)؛ در این بخش بازتولید شد.
3. `compute_openfootball_h2h` با نام کوتاه «Man City» صفر بازی برمی‌گرداند و با «Manchester City» نه (`src/xgpedia/providers/open_football_hub.py`)؛ بازتولید شد.
4. علت گیرکردن یک‌بارهٔ مجموعهٔ تست روی ویندوز معلوم نشد (D107، D111).
5. معوق‌های پیشین: D78 (هندلرهای ربات)، D116، D117، D171، ایرادهای inline (D72)، DEBT-07، SEC-05/06، REL-10.
6. شمارش کارت «۲۳ در برابر ۲۶» (D186) با D187 بسته شد.
