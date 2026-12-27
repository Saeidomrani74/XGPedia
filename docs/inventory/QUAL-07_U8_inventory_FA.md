# سیاههٔ U8 برای حذف‌های فاز ۴ (QUAL-07) — ثبت‌شده پیش از هر حذف

بازسازی: `python tools/dead_name_inventory.py docs/inventory/qual07_targets.json`

## سازوکارهای ارجاع که بررسی شدند

| سازوکار | محل‌های موجود در کد | نتیجه برای نامزدها |
|---|---|---|
| import پویا (`importlib`) | `providers/league_live_registry.py`، `design_masters.py`، `tools/behavior_snapshot.py` | هیچ نامزدی با نام ساخته‌شده خوانده نمی‌شود (`fetch_{league}_*` در تست‌ها جزو نامزدها نیست) |
| reflection (`getattr`/`setattr`/`globals()`) | `core/identity_service.py`، پوسته‌های `tools/export_design_masters.py` و `design_master_showcase.py` | `_PLAYER_FA_MAP` و `_PLAYER_NAMES_FA` زنده‌اند و نامزد نیستند |
| ثبت handler هنگام import | `publishers/telegram_bot.py` (ماژول‌های `bot_studio_*`) | خودِ import ماژول‌ها می‌ماند و ترتیب آن حفظ می‌شود |
| پیکربندی و زمان‌بند (`config/`، `.github/`، `*.bat`، `scripts/`) | جست‌وجوی متنی | هیچ ارجاعی نیست |
| مصرف‌کنندهٔ بیرونی | — | طبق U8 (پاسخ مالک) وجود ندارد؛ حذف تا کار واقعی موقت است |

بازگشت هر حذف: `git revert <کامیت همان گروه>` و سپس برداشتن نام تسک از `DONE` در `tests/test_stage2_qual_dead_names.py`.

## عمداً نگه داشته‌شده

- BUILD-02: `special_poster_card._metrics_module_html`، `cards.FONT_FILES`، `cards.FONTS_DIR`، `providers/api_football.py`.
- بی‌ارجاع ولی بیرون از کارت‌های تسک (حذف نمی‌شوند): `cards.NO_DATA`، `cards.MODULE_DEFS`، `cards._glow_color`، توابع `list_all_*_items`، `leagues.league_by_csv_code`، `metrics.form_points` و `metrics.stat_or_none`.

تنها ارجاع زندهٔ جدول (`_brand_header_logo`) یک import بی‌مصرف است که همراه خودِ تابع حذف می‌شود.

## جدول نامزدها

| تسک | فایل | نام | ارجاع زنده |
|---|---|---|---|
| QUAL-04 | `providers/espn_free.py` | `ESPN_EPL_SCOREBOARD` | ندارد |
| QUAL-04 | `providers/espn_free.py` | `ESPN_EPL_SUMMARY` | ندارد |
| QUAL-04 | `providers/football_data_couk.py` | `CSV_STAT_COLUMNS` | ندارد |
| QUAL-04 | `providers/goal_api.py` | `fetch_goal_api_fixtures_by_date` | ندارد |
| QUAL-04 | `providers/iran_pgpl.py` | `ESPN_PGPL_BASE` | ندارد |
| QUAL-04 | `providers/live_ticker_free.py` | `fetch_live_ticker_bundle` | ندارد |
| QUAL-04 | `providers/player_photos_offline.py` | `player_photos_coverage_stats` | ندارد |
| QUAL-05 | `render/card_kit/players_rating_card.py` | `_brand_logo_html` | ندارد |
| QUAL-05 | `render/card_kit/news_card.py` | `_brand_logo_html` | ندارد |
| QUAL-05 | `render/card_kit/transfer_radar_card.py` | `_brand_logo_html` | ندارد |
| QUAL-05 | `render/card_kit/injury_card.py` | `_brand_logo_html` | ندارد |
| QUAL-05 | `render/card_kit/injury_card.py` | `INJURY_DEFAULT_HEADER` | ندارد |
| QUAL-05 | `render/card_kit/standings_card.py` | `_brand_logo_html` | ندارد |
| QUAL-05 | `render/card_kit/standings_card.py` | `STANDINGS_DEFAULT_HEADER` | ندارد |
| QUAL-05 | `render/card_kit/player_card.py` | `_brand_logo_html` | ندارد |
| QUAL-05 | `render/card_kit/player_card.py` | `PLAYER_DEFAULT_HEADER` | ندارد |
| QUAL-05 | `render/card_kit/lineup_injuries_card.py` | `_brand_logo_img` | ندارد |
| QUAL-05 | `render/card_kit/number_of_day_card.py` | `_brand_logo_img` | ندارد |
| QUAL-05 | `render/card_kit/quote_card.py` | `_brand_logo_img` | ندارد |
| QUAL-05 | `render/card_kit/value_radar_card.py` | `_brand_logo_img` | ندارد |
| QUAL-05 | `render/card_kit/debate_card.py` | `_brand_logo_img` | ندارد |
| QUAL-05 | `render/card_kit/matchday_results_card.py` | `_brand_logo_img` | ندارد |
| QUAL-05 | `render/card_kit/matchday_results_card.py` | `_mirror_corners_html` | ندارد |
| QUAL-05 | `render/card_kit/h2h_players_card.py` | `_brand_logo_img` | ندارد |
| QUAL-05 | `render/card_kit/h2h_players_card.py` | `_mirror_corners_html` | ندارد |
| QUAL-05 | `render/card_kit/on_this_day_art.py` | `_brand_header_logo` | src/xgpedia/render/card_kit/on_this_day_card.py:200: import |
| QUAL-05 | `render/card_kit/on_this_day_card.py` | `OTD_DEFAULT_SLIDE` | ندارد |
| QUAL-05 | `render/card_kit/unified_shell.py` | `format_dimensions` | ندارد |
| QUAL-05 | `render/card_kit/unified_shell.py` | `normalize_shell_meta` | ندارد |
| QUAL-05 | `render/cards.py` | `TEMPLATES_DIR` | ندارد |
| QUAL-05 | `render/studio_engine.py` | `DEFAULT_PRE_MATCH_HEADER_MODE` | ندارد |
| QUAL-05 | `render/studio_engine.py` | `DEFAULT_PRE_MATCH_BROADCAST_FALLBACK` | ندارد |
| QUAL-08 | `core/routine_runner.py` | `_COMPETITION_PRIORITY` | ندارد |
| QUAL-08 | `core/routine_runner.py` | `_sort_matches_by_priority` | ندارد |
| QUAL-08 | `core/routine_runner.py` | `_safe_load_today_matches` | ندارد |
| QUAL-08 | `providers/injury_free.py` | `_PHONETIC_DIGRAPHS` | ندارد |
| QUAL-08 | `providers/injury_free.py` | `_PHONETIC_CHARS` | ندارد |
| QUAL-08 | `providers/injury_free.py` | `_GLOSSARY_PLAYERS_CACHE` | ندارد |
| QUAL-08 | `providers/injury_free.py` | `_get_glossary_player_index` | ندارد |
| QUAL-08 | `render/cards.py` | `_font_faces` | ندارد |
| QUAL-08 | `render/cards.py` | `_crosshairs` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_NEWS_ITEM_MAP` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_NEWS_LAST_DATA` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_NEWS_STATE` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_OTD_EVENT_MAP` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_OTD_STATE` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_format_news_list_message` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_render_news_customizer_view` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_render_otd_customizer_view` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `cmd_news` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `cmd_onthisday` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_news_back` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_news_customizer_action` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_news_list` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_news_open` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_news_page` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_otd_back` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_otd_customizer_action` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_otd_list` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_otd_open` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_BDAY_LAST_DATA` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_BDAY_STATE` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_TOT_ITEM_MAP` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_TOT_LAST_LIST` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_TOT_STATE` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_TR_ITEM_MAP` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_TR_LAST_DATA` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_build_transfer_schematic` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_format_birthday_list_message` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_format_tot_list_message` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_format_transfer_list_message` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_render_birthday_customizer_view` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `_render_tot_customizer_view` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `cmd_birthday` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `cmd_thisorthat` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `cmd_transfers` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_bday_back` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_bday_customizer_action` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_bday_list_page` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_bday_open` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_bday_presets` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_bday_refresh` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_bday_search` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tot_ai_new` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tot_back` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tot_customizer_action` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tot_list_page` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tot_open` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tr_back` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tr_customizer_action` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tr_list_page` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tr_open` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tr_presets` | ندارد |
| QUAL-07 | `publishers/telegram_bot.py` | `on_tr_refresh` | ندارد |
| QUAL-07 | `publishers/modular_cards_helpers.py` | `_specs` | ندارد |
