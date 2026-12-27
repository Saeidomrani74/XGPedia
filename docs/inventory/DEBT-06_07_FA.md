# DEBT-06 و DEBT-07 — سیاهه (هنوز بررسی و اصلاح نشده)

## except … pass (160)

| فایل | خط | تابع | نوع | قضاوت |
|---|---|---|---|---|
| `config.py` | 484 | `team_name_fa` | `Exception` | |
| `core/alerting.py` | 62 | `collect_gate3_health` | `Exception` | |
| `core/api_health.py` | 118 | `record_success` | `Exception` | |
| `core/api_health.py` | 163 | `record_failure` | `Exception` | |
| `core/capability_telemetry.py` | 66 | `_connect` | `sqlite3.DatabaseError` | |
| `core/endpoint_telemetry_hook.py` | 136 | `install_endpoint_telemetry_hook` | `Exception` | |
| `core/endpoint_telemetry_hook.py` | 161 | `uninstall_endpoint_telemetry_hook` | `Exception` | |
| `core/identity_service.py` | 48 | `get_unified_player_map` | `Exception` | |
| `core/match_tier.py` | 121 | `_norm_comp_code` | `Exception` | |
| `core/routine_manager.py` | 127 | `_connect` | `sqlite3.DatabaseError` | |
| `core/routine_manager.py` | 517 | `apply_routine_profile` | `ValueError` | |
| `core/routine_runner.py` | 307 | `_default_grace_minutes` | `ValueError` | |
| `core/routine_runner.py` | 593 | `_call_gen_with_optional_tone` | `(TypeError, ValueError)` | |
| `core/routine_smoke_suite.py` | 311 | `run_routine_smoke_suite` | `Exception` | |
| `core/sqlite_util.py` | 33 | `connect` | `sqlite3.DatabaseError` | |
| `db.py` | 316 | `prune_backups` | `OSError` | |
| `db.py` | 346 | `prune_raw_payloads` | `OSError` | |
| `db.py` | 438 | `_ensure_loaded` | `Exception` | |
| `db.py` | 516 | `clear` | `Exception` | |
| `editorial/football_encyclopedia.py` | 72 | `_player_name_index` | `Exception` | |
| `editorial/football_encyclopedia.py` | 90 | `_player_name_index` | `Exception` | |
| `editorial/football_encyclopedia.py` | 116 | `_club_name_index` | `Exception` | |
| `editorial/football_encyclopedia.py` | 135 | `_club_name_index` | `Exception` | |
| `editorial/football_encyclopedia.py` | 336 | `_save_encyclopedia_atomic` | `Exception` | |
| `editorial/validate.py` | 172 | `_input_numbers` | `(TypeError, ValueError)` | |
| `editorial/validate.py` | 180 | `_input_numbers` | `(TypeError, ValueError)` | |
| `editorial/validate.py` | 187 | `_input_numbers` | `(TypeError, ValueError)` | |
| `editorial/validate.py` | 196 | `_input_numbers` | `(TypeError, ValueError)` | |
| `editorial/validate.py` | 207 | `_input_numbers` | `(TypeError, ValueError)` | |
| `editorial/validate.py` | 216 | `_input_numbers` | `(TypeError, ValueError)` | |
| `editorial/validate.py` | 226 | `_input_numbers` | `(TypeError, ValueError)` | |
| `media/beat_sync_engine.py` | 164 | `_hex_to_rgb` | `ValueError` | |
| `media/beat_sync_engine.py` | 954 | `render_beat_video_native` | `Exception` | |
| `media/beat_sync_engine.py` | 964 | `render_beat_video_native` | `Exception` | |
| `media/beat_sync_engine.py` | 1080 | `render_beat_video_html_async` | `Exception` | |
| `media/beat_sync_engine.py` | 1090 | `render_beat_video_html_async` | `Exception` | |
| `media/free_media.py` | 106 | `validate_safe_external_url` | `OSError` | |
| `media/free_media.py` | 351 | `generate` | `Exception` | |
| `media/motion_reel.py` | 35 | `_club_crest_uri` | `Exception` | |
| `media/motion_reel.py` | 165 | `extract_motion_story` | `(TypeError, ValueError)` | |
| `media/persian_tts.py` | 138 | `mix_music_with_narration` | `Exception` | |
| `media/video_studio.py` | 317 | `_resolve_club_code` | `Exception` | |
| `providers/base.py` | 108 | `parse_retry_after` | `ValueError` | |
| `providers/breaking_news_free.py` | 122 | `_format_pub_jalali` | `Exception` | |
| `providers/breaking_news_free.py` | 202 | `fetch_og_image_url` | `Exception` | |
| `providers/debate_free.py` | 826 | `hydrate_debate_item` | `Exception` | |
| `providers/dynamic_crests.py` | 37 | `_load_registry` | `Exception` | |
| `providers/h2h_players_free.py` | 260 | `fetch_live_h2h_players_items` | `Exception` | |
| `providers/h2h_players_free.py` | 286 | `_hydrate_side` | `Exception` | |
| `providers/h2h_players_free.py` | 305 | `_hydrate_side` | `Exception` | |
| `providers/irib_conductor.py` | 141 | `parse_conductor_html` | `Exception` | |
| `providers/irib_conductor.py` | 246 | `build_irib_ssl_verify` | `OSError` | |
| `providers/live_ticker_free.py` | 348 | `fetch_live_ticker_items` | `Exception` | |
| `providers/matchday_results_free.py` | 131 | `_extract_competitor_xg` | `(TypeError, ValueError)` | |
| `providers/matchday_results_free.py` | 179 | `_fetch_espn_event_xg` | `(TypeError, ValueError)` | |
| `providers/matchweek_wrapup_free.py` | 375 | `fetch_live_matchweek_wrapup_items` | `Exception` | |
| `providers/on_this_day_free.py` | 100 | `_gregorian_to_jalali_str` | `Exception` | |
| `providers/opta_hub.py` | 124 | `lookup_db_match_opta` | `Exception` | |
| `providers/opta_hub.py` | 290 | `_fetch_one` | `Exception` | |
| `providers/opta_hub.py` | 387 | `merge_fpl_and_european_bootstrap` | `Exception` | |
| `providers/pl_badges_free.py` | 97 | `lookup_pl_club` | `Exception` | |
| `providers/pl_badges_free.py` | 137 | `get_pl_badge_data_uri` | `Exception` | |
| `providers/pl_badges_free.py` | 163 | `get_pl_badge_data_uri` | `Exception` | |
| `providers/pl_badges_free.py` | 185 | `get_pl_badge_data_uri` | `Exception` | |
| `providers/pl_picker_free.py` | 56 | `fetch_pl_bootstrap_and_fixtures` | `Exception` | |
| `providers/pl_picker_free.py` | 196 | `_fetch_understat_epl_season_dates` | `Exception` | |
| `providers/pl_picker_free.py` | 284 | `_fetch_fd_couk_e0_season` | `Exception` | |
| `providers/pl_picker_free.py` | 447 | `build_pl_h2h_teams_item` | `Exception` | |
| `providers/player_fc27_free.py` | 399 | `hydrate_player_fc27_item` | `ValueError` | |
| `providers/player_profile_free.py` | 307 | `fetch_live_top_players` | `Exception` | |
| `providers/player_profile_free.py` | 433 | `_enrich_bio_and_portrait` | `Exception` | |
| `providers/player_profile_free.py` | 455 | `_enrich_bio_and_portrait` | `Exception` | |
| `providers/player_profile_free.py` | 530 | `enrich_player_profile` | `Exception` | |
| `providers/players_rating_free.py` | 491 | `fetch_live_rated_matches` | `Exception` | |
| `providers/players_rating_free.py` | 774 | `hydrate_players_rating_match` | `Exception` | |
| `providers/players_rating_free.py` | 777 | `hydrate_players_rating_match` | `Exception` | |
| `providers/players_rating_free.py` | 831 | `enrich_players_rating_match` | `Exception` | |
| `providers/shotmap_xg_free.py` | 165 | `fetch_live_shotmap_xg_items` | `Exception` | |
| `providers/special_poster_live.py` | 51 | `_lookup_team_color` | `Exception` | |
| `providers/special_poster_live.py` | 94 | `_resolve_irib_broadcast_label` | `Exception` | |
| `providers/transfer_radar_free.py` | 140 | `_rss_item_age_hours` | `Exception` | |
| `providers/transfer_radar_free.py` | 147 | `_rss_item_age_hours` | `Exception` | |
| `providers/transfer_radar_free.py` | 613 | `enrich_transfer_rumor` | `Exception` | |
| `providers/ucl_badges_free.py` | 203 | `get_ucl_badge_data_uri` | `Exception` | |
| `providers/understat.py` | 224 | `fetch_epl_league_data` | `Exception` | |
| `providers/value_radar_free.py` | 91 | `_team_fa_name` | `Exception` | |
| `providers/xg_engine_common.py` | 160 | `_http_get_text` | `ImportError` | |
| `providers/xg_engine_playwright.py` | 43 | `_run_worker_with_timeout` | `Exception` | |
| `publishers/bot_studio_bday_transfer_tot.py` | 415 | `_progress` | `TelegramBadRequest` | |
| `publishers/bot_studio_bday_transfer_tot.py` | 442 | `on_bday_customizer_action` | `TelegramBadRequest` | |
| `publishers/bot_studio_bday_transfer_tot.py` | 888 | `_progress` | `TelegramBadRequest` | |
| `publishers/bot_studio_bday_transfer_tot.py` | 916 | `on_tr_customizer_action` | `TelegramBadRequest` | |
| `publishers/bot_studio_bday_transfer_tot.py` | 1154 | `_progress` | `TelegramBadRequest` | |
| `publishers/bot_studio_bday_transfer_tot.py` | 1181 | `on_tot_customizer_action` | `TelegramBadRequest` | |
| `publishers/bot_studio_otd_news.py` | 280 | `_progress` | `TelegramBadRequest` | |
| `publishers/bot_studio_otd_news.py` | 591 | `_progress` | `TelegramBadRequest` | |
| `publishers/bot_studio_otd_news.py` | 642 | `on_news_page` | `TelegramBadRequest` | |
| `publishers/modular_cards_bot.py` | 1275 | `_on_customizer` | `TelegramBadRequest` | |
| `publishers/modular_cards_helpers.py` | 15 | `_safe_answer` | `Exception` | |
| `publishers/omnichannel.py` | 266 | `_dump_ig_settings` | `OSError` | |
| `publishers/omnichannel.py` | 375 | `_build_ig_client` | `Exception` | |
| `publishers/progress_utils.py` | 60 | `update` | `Exception` | |
| `publishers/progress_utils.py` | 72 | `stop_heartbeat` | `(asyncio.CancelledError, Exception)` | |
| `publishers/telegram_bot.py` | 161 | `edit_text` | `TelegramBadRequest` | |
| `publishers/telegram_bot.py` | 750 | `_send_post_preview` | `TelegramBadRequest` | |
| `publishers/telegram_bot.py` | 867 | `_prog` | `Exception` | |
| `publishers/telegram_bot.py` | 887 | `_deliver_routine_generation` | `Exception` | |
| `publishers/telegram_bot.py` | 908 | `_deliver_routine_generation` | `Exception` | |
| `publishers/telegram_bot.py` | 913 | `_deliver_routine_generation` | `Exception` | |
| `publishers/telegram_bot.py` | 931 | `_deliver_routine_generation` | `Exception` | |
| `publishers/telegram_bot.py` | 936 | `_deliver_routine_generation` | `Exception` | |
| `publishers/telegram_bot.py` | 960 | `_deliver_routine_generation` | `Exception` | |
| `publishers/telegram_bot.py` | 1591 | `on_nav_ai_status_page` | `TelegramBadRequest` | |
| `publishers/telegram_bot.py` | 1662 | `on_llm_page` | `TelegramBadRequest` | |
| `publishers/telegram_bot.py` | 1679 | `on_llm_set_start` | `TelegramBadRequest` | |
| `publishers/telegram_bot.py` | 2177 | `on_toggle_target_platform` | `Exception` | |
| `publishers/video_studio_bot_ui.py` | 240 | `cb_vs_run_template` | `Exception` | |
| `publishers/x_oauth.py` | 46 | `load_x_tokens` | `Exception` | |
| `publishers/x_oauth.py` | 75 | `save_x_tokens` | `OSError` | |
| `publishers/x_oauth.py` | 81 | `save_x_tokens` | `OSError` | |
| `publishers/x_oauth.py` | 227 | `run_interactive_x_oauth_login` | `Exception` | |
| `render/card_kit/debate_card.py` | 123 | `_side_badge` | `Exception` | |
| `render/card_kit/lineup_injuries_card.py` | 69 | `_club_crest` | `Exception` | |
| `render/card_kit/lineup_injuries_card.py` | 97 | `_resolve_photo_uri` | `Exception` | |
| `render/card_kit/quote_card.py` | 101 | `_club_badge_or_crest` | `Exception` | |
| `render/card_kit/quote_card.py` | 118 | `_club_badge_or_crest` | `Exception` | |
| `render/card_kit/standings_card.py` | 112 | `_crest_svg` | `Exception` | |
| `render/card_kit/standings_card.py` | 121 | `_crest_svg` | `Exception` | |
| `render/card_kit/this_or_that_card.py` | 135 | `_side_visual` | `Exception` | |
| `render/card_kit/transfer_radar_card.py` | 160 | `_resolve_real_club_crest_uri` | `Exception` | |
| `render/card_kit/transfer_radar_card.py` | 171 | `_resolve_real_club_crest_uri` | `Exception` | |
| `render/card_kit/transfer_radar_card.py` | 182 | `_resolve_real_club_crest_uri` | `Exception` | |
| `render/card_kit/transfer_radar_card.py` | 195 | `_resolve_real_club_crest_uri` | `Exception` | |
| `render/card_kit/transfer_radar_card.py` | 252 | `_player_visual` | `Exception` | |
| `render/card_kit/unified_shell.py` | 300 | `render_shell_document` | `Exception` | |
| `render/card_kit/value_radar_card.py` | 82 | `_club_crest` | `Exception` | |
| `render/card_kit/value_radar_card.py` | 221 | `_vr_photo_uri` | `Exception` | |
| `render/cards.py` | 288 | `_crest_data_uri` | `Exception` | |
| `render/cards.py` | 295 | `_crest_data_uri` | `Exception` | |
| `render/render_png.py` | 125 | `render` | `Exception` | |
| `render/render_png.py` | 129 | `render` | `Exception` | |
| `render/studio_engine.py` | 250 | `build_card_caption` | `Exception` | |
| `render/studio_engine.py` | 284 | `build_card_caption` | `Exception` | |
| `render/visual_qa.py` | 279 | `inspect_html_in_playwright` | `Exception` | |
| `sync.py` | 282 | `_team_enrichment_from_db` | `Exception` | |
| `sync.py` | 293 | `_team_enrichment_from_db` | `Exception` | |
| `sync.py` | 381 | `_compute_league_radar_percentiles` | `sqlite3.OperationalError` | |
| `sync.py` | 950 | `build_match_facts` | `Exception` | |
| `sync_enrichments.py` | 441 | `sync_finished_matches_from_fdo` | `Exception` | |
| `sync_enrichments.py` | 596 | `sync_espn_finished_matches` | `Exception` | |
| `workflows/post_match.py` | 126 | `sync_recent_finished_matches` | `Exception` | |
| `workflows/post_match.py` | 269 | `enrich_post_match_fixture` | `Exception` | |
| `workflows/post_match.py` | 329 | `enrich_post_match_fixture` | `Exception` | |
| `workflows/post_match.py` | 383 | `enrich_post_match_fixture` | `Exception` | |
| `workflows/scheduling.py` | 183 | `_notify` | `Exception` | |
| `workflows/scheduling.py` | 233 | `run_due_scheduled_publishes` | `(TypeError, ValueError)` | |
| `workflows/scheduling.py` | 297 | `run_due_scheduled_publishes` | `Exception` | |
| `workflows/studio_core_generators.py` | 709 | `_localize_otd_event_to_fa` | `Exception` | |
| `run.py` | 46 | `<module>` | `(AttributeError, OSError)` | |
| `run.py` | 1010 | `main` | `Exception` | |

## assert (9)

| فایل | خط | تابع | قضاوت |
|---|---|---|---|
| `core/alerting.py` | 162 | `send_alert_digest_telegram` | |
| `core/routine_manager.py` | 396 | `add_routine` | |
| `core/routine_manager.py` | 458 | `update_routine` | |
| `core/routine_runner.py` | 231 | `_resolve_target_times_for_routine` | |
| `media/beat_sync_engine.py` | 898 | `render_beat_video_native` | |
| `media/beat_sync_engine.py` | 1063 | `render_beat_video_html_async` | |
| `media/epic_drums_synth.py` | 107 | `_synthesize_numpy` | |
| `media/video_pipeline.py` | 263 | `add_cover_and_watermark` | |
| `media/video_pipeline.py` | 362 | `render_modular_card_reel_async` | |

## توابع بالای ۲۰۰ خط (45) — فقط فهرست، بدون تقسیم

| خط‌ها | فایل | تابع | شروع |
|---|---|---|---|
| 688 | `publishers/modular_cards_bot.py` | `_register_card_handlers` | 589 |
| 502 | `media/video_studio.py` | `_build_storyboard_for_template_impl` | 402 |
| 470 | `render/card_kit/news_card.py` | `render_news_html` | 286 |
| 449 | `render/card_kit/quote_card.py` | `render_quote_html` | 233 |
| 429 | `media/beat_sync_engine.py` | `build_beat_motion_html` | 344 |
| 425 | `render/card_kit/debate_card.py` | `render_debate_html` | 255 |
| 409 | `render/card_kit/number_of_day_card.py` | `render_number_of_day_html` | 148 |
| 385 | `providers/debate_free.py` | `build_fpl_live_debates` | 124 |
| 381 | `today_workflow.py` | `sync_today_matches` | 278 |
| 360 | `providers/xg_engine_fotmob.py` | `parse_fotmob_match_details` | 88 |
| 343 | `media/motion_reel.py` | `render_kinetic_motion_html` | 208 |
| 338 | `design_master_showcase.py` | `build_interactive_master_html` | 81 |
| 333 | `render/card_kit/player_card.py` | `render_player_html` | 272 |
| 315 | `providers/number_of_day_free.py` | `build_fpl_live_numbers` | 80 |
| 310 | `publishers/modular_cards_bot.py` | `_on_customizer` | 967 |
| 307 | `render/card_kit/this_or_that_card.py` | `render_this_or_that_html` | 170 |
| 304 | `render/card_kit/birthday_card.py` | `render_birthday_html` | 353 |
| 302 | `publishers/telegram_bot.py` | `on_any_text` | 1111 |
| 301 | `render/card_kit/on_this_day_card.py` | `render_on_this_day_html` | 581 |
| 288 | `render/card_kit/transfer_radar_card.py` | `render_transfer_radar_html` | 559 |
| 282 | `render/card_kit/injury_card.py` | `render_injury_html` | 243 |
| 278 | `providers/espn_free.py` | `parse_espn_finished_summary` | 251 |
| 276 | `render/card_kit/value_radar_card.py` | `render_value_radar_html` | 318 |
| 258 | `render/card_kit/transfer_radar_card.py` | `_render_module` | 298 |
| 257 | `media/epic_drums_synth.py` | `_synthesize_numpy` | 98 |
| 234 | `providers/pl_picker_free.py` | `build_pl_h2h_teams_item` | 394 |
| 232 | `render/card_kit/h2h_teams_card.py` | `render_h2h_teams_html` | 558 |
| 231 | `providers/matchweek_wrapup_free.py` | `build_fpl_matchweek_wrapup` | 71 |
| 229 | `render/cards.py` | `build_preview_context` | 539 |
| 228 | `run.py` | `main` | 1005 |
| 228 | `publishers/modular_cards_bot.py` | `_on_manual_picker` | 657 |
| 225 | `render/post_match_cards.py` | `build_post_match_context` | 222 |
| 225 | `editorial/llm_provider.py` | `build_free_llm_chain_from_env` | 316 |
| 224 | `publishers/modular_cards_bot.py` | `render_modular_customizer_view` | 359 |
| 222 | `render/card_kit/value_radar_card.py` | `_scatter_svg` | 93 |
| 219 | `providers/xg_engine_playwright.py` | `fetch_fotmob_via_playwright` | 54 |
| 212 | `render/studio_engine.py` | `_compile_single_tw` | 425 |
| 209 | `render/card_kit/lineup_injuries_card.py` | `render_lineup_injuries_html` | 226 |
| 209 | `render/card_kit/base_shell.py` | `_match_card_css` | 251 |
| 208 | `core/routine_runner.py` | `_build_routine_post_inner` | 751 |
| 205 | `publishers/telegram_bot.py` | `on_customizer_action` | 1842 |
| 205 | `media/beat_sync_engine.py` | `render_beat_video_native` | 775 |
| 205 | `core/routine_smoke_suite.py` | `run_routine_smoke_suite` | 139 |
| 203 | `sync.py` | `build_match_facts` | 750 |
| 202 | `providers/fpl_free.py` | `parse_fpl_match_post_details` | 111 |

## نتیجهٔ بررسی (D116)
بررسی هدفمند: importهای پشت handlerهای خاموش (۹ مورد ناموجود؛ ۷ اصلاح، ۲ معوق در D117). سایر ردیف‌ها تک‌تک قضاوت نشده‌اند.
