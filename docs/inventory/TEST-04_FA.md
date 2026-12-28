# TEST-04 — گزارش پوشش تست

دستور (پیکربندی در `pyproject.toml`، بخش `[tool.coverage]`):

```
python -m pytest tests/ -q --cov --cov-report=term-missing
```

سنجش: سندباکس لینوکس، پایتون ۳٫۱۲، بدون دارایی‌های سنگین (۱۵۴۱ موفق، ۲۵ ردشده). کدی که فقط در زیرپروسه اجرا می‌شود (رندر پین، `behavior_snapshot`) شمرده نمی‌شود. عدد ویندوز با دارایی‌ها می‌تواند کمی بالاتر باشد.

**کل `src/xgpedia`: ۷۰٫۷٪** (پس از بخش ۴: ۶۹٫۳٪)

## چهار ماژول کارت TEST-04

| ماژول | گزارش طرح | سنجش شروع بخش ۴ | اکنون |
|---|---|---|---|
| `workflows/studio_core_generators.py` | ۱۸٪ | ۹۷٪ (D161) | ۹۷٪ |
| `providers/h2h_teams_free.py` | ۱۲٪ | ۱۲٪ | ۹۸٪ (D167) |
| `providers/xg_engine_playwright.py` | ۱۴٪ | ۱۱٪ | ۹۱٪ (D170) |
| `providers/players_rating_free.py` | ۲۶٪ | ۴۵٪ | ۹۴٪ (D170) |

## کم‌پوشش‌ترین ماژول‌ها

| ماژول (`src/xgpedia/`) | خط اجرایی | پوشش |
|---|---|---|
| `publishers/bot_studio_bday_transfer_tot.py` | 779 | 10٪ |
| `publishers/bot_studio_otd_news.py` | 388 | 11٪ |
| `publishers/modular_cards_helpers.py` | 265 | 16٪ |
| `publishers/modular_cards_bot.py` | 776 | 17٪ |
| `publishers/encyclopedia_bot_ui.py` | 70 | 20٪ |
| `publishers/telegram_bot.py` | 1359 | 25٪ |
| `publishers/progress_utils.py` | 55 | 29٪ |
| `media/ai_video_providers.py` | 242 | 31٪ |
| `providers/live_intel_free.py` | 265 | 32٪ |
| `media/free_media.py` | 270 | 36٪ |
| `media/persian_tts.py` | 59 | 36٪ |

بیشتر این‌ها رابط ربات تلگرام‌اند (`publishers/`) و در دامنهٔ کارت TEST-04 نیستند.
