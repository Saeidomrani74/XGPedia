# مرجع CLI ‏(`python run.py`)

> تولید خودکار از `run.py`؛ دستی ویرایش نشود. بازتولید: `python tools/gen_cli_reference.py --write`

42 زیرفرمان.

## `init`

create the SQLite database

## `publish-quarantine`

list / resolve publishes with an unknown outcome

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--resolve` | sent \| retry | — | — |
| `--channel` | telegram \| telegram_reel | — | — |
| `--id` | str | — | — |

## `sync-results`

download results + xG CSV into DB

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--season` | int | فصل جاری | season start year (e.g. 2026 = current 2026-27, 2025 = previous) |

## `fixtures`

upcoming fixtures (needs football-data.org token)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--days` | int | 7 | — |

## `facts`

build the facts JSON for one fixture

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--fixture` | str | **الزامی** | — |
| `--out` | str | — | optional output path for the JSON file |
| `--post-match` | پرچم | — | post-match facts: final score + this match's stats (finished matches only) |

## `status`

data freshness + DB stats

## `list-fixtures`

list fixture IDs stored in DB (for facts)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--limit` | int | 20 | — |

## `test-provider`

provider field coverage test

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--matches` | int | 5 | — |

## `draft`

generate + validate a post draft with LLM

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--fixture` | str | **الزامی** | — |
| `--platform` | telegram \| instagram \| website \| tiktok | telegram | — |
| `--post-type` | preview \| post_match \| number_of_day | preview | — |

## `list-posts`

list saved posts (drafts)

## `show-post`

show one post in full

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--post-id` | int | **الزامی** | — |

## `export-post`

export one post as a standalone JSON file

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--post-id` | int | **الزامی** | — |
| `--out` | str | — | output path (default: data/exports/post_&lt;id>_v&lt;ver>.json) |

## `render-post`

render a saved post to an image card (PNG/JPEG)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--post-id` | int | **الزامی** | — |
| `--out` | str | — | output directory (default: output/) |
| `--format` | 4:5 \| 9:16 \| 16:9 | 4:5 | card format (default: 4:5 = 1080x1350; 9:16 = 1080x1920 story; 16:9 = 1920x1080 banner) |
| `--layout` | smart \| v1 \| v2 \| v3 | smart | module layout version (default: smart = data-driven selection) |
| `--mono` | پرچم | — | monochrome white brand logo in the masthead (default: official duotone) |

## `publish`

send a post to Telegram review/publish flow (aiogram)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--post-id` | int | **الزامی** | — |
| `--dry-run` | پرچم | — | send card + caption to the first admin only - nothing is published |

## `check-telegram`

read-only Telegram config check (token/channel/admins - nothing is sent)

## `weekly-report`

short weekly report into docs/weekly/ (Gate 3)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--days` | int | 7 | report window in days (default 7) |

## `daily`

full daily chain: sync -> previews for target date -> review queue

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--date` | date | — | target date YYYY-MM-DD (default: tomorrow UTC) |
| `--limit` | int | 8 | max posts per run - LLM cost cap (default 8) |
| `--format` | 4:5 \| 9:16 \| 16:9 | 4:5 | card format for renders (default 4:5 = telegram feed) |
| `--no-submit` | پرچم | — | render cards only - skip the Telegram review queue |
| `--no-sync` | پرچم | — | skip data sync and use DB as-is (testing / offline rerun) |

## `today`

interactive 1-command workflow: sync today unstarted matches -> pick -> generate -> publish or schedule HH:MM

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--no-sync` | پرچم | — | skip API/CSV sync and use DB as-is |
| `--format` | 4:5 \| 9:16 \| 16:9 | 4:5 | card format (default 4:5) |

## `bot`

run interactive Telegram admin bot + automatic publish scheduler

## `llm-status`

show prioritized free LLM + image/video fallback chain

## `test-platforms`

Test configured Omnichannel platforms (Bale, Eitaa, X, Instagram)

## `test-xg`

Test real Opta xG fetch (SofaScore / FotMob / Playwright / Understat)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `home` | str | **الزامی** | Home team English name (e.g. Lille) |
| `away` | str | **الزامی** | Away team English name (e.g. Bayern Munich) |
| `date` | str | **الزامی** | Match date YYYY-MM-DD (e.g. 2026-11-25) |

## `visual-qa`

آزمون رگرسیون بصری خودکار ۴ کارت کلیدی با Playwright (ابعاد/لوگو/سرریز متن)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--out` | str | — | پوشه خروجی تصاویر QA (پیش‌فرض: output/visual_qa) |

## `data-chains`

List all source-chain cards, required fields, and credibility-ranked data source chains

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--card` | str | — | Filter by card ID (e.g. post_match, pre_match, player_profile) |

## `correct-post`

ثبت اصلاحیه رسمی برای پست منتشرشده در moderation_logs

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `post_id` | int | **الزامی** | شناسهٔ عددی پست |
| `--reason` | str | **الزامی** | شرح علت اصلاحیه |
| `--old` | str | — | مقدار قبلی (اختیاری) |
| `--new` | str | — | مقدار اصلاح‌شده (اختیاری) |
| `--admin-id` | int | 0 | شناسهٔ ادمین ثبت‌کننده |

## `reconcile-publishes`

بازبینی و تطبیق پست‌های گیرکرده در publish_claims پس از کرش (R02)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--post-id` | int | — | شناسهٔ پست برای تطبیق |
| `--action` | confirm_sent \| release_retry | — | اقدام تطبیق |
| `--message-id` | str | — | شناسهٔ پیام کانال (مثلاً -100123:456) |
| `--admin-id` | int | 0 | شناسهٔ ادمین |

## `gate3-check`

بررسی آمادگی ۷ روزهٔ دروازهٔ ۳، توکن‌ها و کانال هشدار

## `restore-drill`

تست خودکار بکاپ و بازیابی WAL دیتابیس در محیط ایزوله (R27)

## `capability-report`

گزارش زنده تعداد و وضعیت واقعی ماژول‌ها، کپشن‌ها و اندپوینت‌ها

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--detail` | پرچم | — | نمایش تفکیک تک‌تک زیرماژول‌های هر ۲۶ کارت |

## `routines`

نمایش و مدیریت روتین‌های خودکارسازی (روزانه/هفتگی/ماهانه/رویدادمحور)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--horizon` | daily \| weekly \| monthly \| event | — | فیلتر افق زمانی |
| `--week-pattern` | standard_1m \| congested_2m \| league_plus_cup \| league_plus_euro | — | تغییر الگوی هفته |
| `--month-mode` | normal \| fifa_break \| off_season | — | تغییر حالت ماه |
| `--profile` | standard \| turbo_busy | — | تغییر پروفایل روتین‌ها (استاندارد ۳۲تایی یا فوق‌فشرده ۵۰تایی) |
| `--plan-today` | پرچم | — | نمایش جدول زمانی زندهٔ اجرای امروز به وقت تهران |
| `--tick` | پرچم | — | نمایش dry-run روتین‌های در نوبت الان (بدون مصرف run_key) |
| `--events-check` | پرچم | — | پایش زندهٔ ۴ تریگر رویدادمحور EVENT:* (بدون ارسال) |
| `--digest` | پرچم | — | نمایش گزارش شبانهٔ عملیات روزانه (Daily Ops Digest) |
| `--run-now` | str | — | اجرای فوری یک روتین مشخص با شناسه (مثلاً d_otd_history) |
| `--engine` | on \| off | — | روشن یا خاموش کردن موتور اجرای خودکار |
| `--smoke-test` | پرچم | — | اجرای آزمون زندهٔ دود (Smoke Test) روی هر ۲۶ خانوادهٔ کارت با تله‌متری |
| `--smoke-dry-run` | پرچم | — | اجرای سریع آفلاین Smoke Test روی ۲۶ کارت بدون شبکه و Playwright |
| `--cards` | str | — | فیلتر کارت‌های مشخص با کاما برای Smoke Test (مثلاً standings,top_scorers,news) |
| `--timeout` | float | 180.0 | حداکثر زمان مجاز هر کارت در Smoke Test بر حسب ثانیه (پیش‌فرض ۱۸۰) |
| `--sync-first` | پرچم | — | سینک سریع مسابقات امروز پیش از شروع Smoke Test زنده |

## `gallery`

راه‌اندازی سرور محلی گالری ۲۶کارته design_masters (آماده اتصال به Telegram Mini App)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--port` | int | 8765 | پورت سرور محلی (پیش‌فرض 8765) |

## `send-alerts`

ارسال گزارش هشدار/خطا به کانال هشدار تلگرام

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--dry-run` | پرچم | — | نمایش متن گزارش بدون ارسال به تلگرام |

## `x-auth`

X (Twitter) OAuth 2.0 PKCE one-time login & auto-refresh setup

## `ig-auth`

Instagram direct login via instagrapi (no Meta Developer Portal needed)

## `diagnose-modules`

inspect DB counts for keyduel, signals (+EV), wave, and coaches

## `gen-image`

generate a high-quality free image using multi-provider fallback

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--prompt` | str | **الزامی** | — |
| `--out` | str | output/generated_image.png | — |
| `--width` | int | 1080 | — |
| `--height` | int | 1350 | — |

## `gen-video`

generate a high-quality free video or animated Reel from image

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--prompt` | str | — | — |
| `--image` | str | — | optional source image/card PNG for local FFmpeg animated Reel |
| `--out` | str | output/generated_video.mp4 | — |
| `--duration` | int | 6 | — |
| `--width` | int | 1080 | — |
| `--height` | int | 1920 | — |

## `video-studio`

XGPedia Video Studio v2 (12 beat-synced templates + epic drums + AI video)

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--list` | پرچم | — | list all 5 sections, 12 templates, and 4 epic drum styles |
| `--ai-status` | پرچم | — | show configured free AI video & stock B-roll providers |
| `--template` | str | — | template ID to render (e.g. derby_beat_hype, top5_countdown_beat) |
| `--render-all-demos` | پرچم | — | render demo MP4s for all 12 templates |
| `--music` | str | — | epic_taiko \| stadium_war_drums \| hype_phonk_drums \| cinematic_climax |
| `--aspect` | str | — | 9:16 \| 4:5 \| 16:9 |
| `--engine` | auto \| html \| native | auto | render engine |
| `--narration` | str | — | optional Persian narration text via edge-tts |
| `--fps` | int | 24 | — |
| `--live` | پرچم | — | feed live today data (matches/news/transfers/scorers) into the template |
| `--out` | str | — | optional output MP4 path |

## `reset-beta-counter`

reset post_metrics beta-100 approval counter to 0/100

## `data-quality-check`

Data Quality Guard: detect finished matches missing xG after 1.5h

## `sync-promoted-clubs`

Audit promoted/new clubs in live standings against the 4 symmetric config files

## `sync-uefa-xg`

Backfill real xG for finished UEFA Europa/Champions League matches missing xG

| آرگومان | مقدار | پیش‌فرض | توضیح |
|---|---|---|---|
| `--days` | int | 14 | Lookback window in days (default: 14) |
| `--limit` | int | 25 | Max fixtures to backfill per run (default: 25) |
| `--playwright` | پرچم | — | Allow FotMob Playwright interception if HTTP fails |
