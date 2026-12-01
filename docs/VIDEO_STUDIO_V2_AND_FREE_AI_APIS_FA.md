# XGPedia Video Studio v2 (`v0.99.1`) — راهنمای جامع استودیو ویدیو، ابزارهای گیت‌هاب و APIهای رایگان ویدیوی هوش مصنوعی

این سند مستند فنی و عملیاتی **استودیو ویدیو XGPedia v2** است که برای تولید ویدیوهای وایرال اینستاگرام ریلز (`9:16`)، فید (`4:5`) و یوتیوب (`16:9` / Shorts) طراحی و به‌طور کامل پیاده‌سازی شده است.

---

## ۱. معماری و ایدهٔ کلیدی: ضرب طبل حماسی + کلاژ اسلوموشن در ضرب آخر

- **موتور موسیقی طبل حماسی (`src/xgpedia/media/epic_drums_synth.py`)**:
  - ۱۰۰٪ آفلاین و بدون کپی‌رایت با ۴ سبک موسیقی اختصاصی فوتبال و خروجی دقیق `BeatGrid`:
    1. `epic_taiko` (۱۲۸ BPM): طبل جنگی تایکو، ضربهٔ چوب، رایزر پرتنش و انفجار ساب‌بیس در ضرب آخر.
    2. `stadium_war_drums` (۱۱۸ BPM): کوبش سنگین استادیومی (Stomp-Stomp-Clap) و تام‌های حماسی.
    3. `hype_phonk_drums` (۱۳۴ BPM): کیک ۸۰۸ کوبنده، کاوبل و ریتم تند برای دوئل‌ها و اخبار فوری.
    4. `cinematic_climax` (۱۱۰ BPM): تیمپانی ارکسترال و ساب‌برَام سینمایی برای نقل‌قول‌ها و تاریخ فوتبال.
- **موتور همگام‌سازی ضرب و ضرب آخر (`src/xgpedia/media/beat_sync_engine.py`)**:
  - **فاز ضرب‌ها (`t < drop_time`)**: روی هر ضرب طبل، تصویر/کارت جدید با افکت پانچ زوم (`Zoom-Punch`)، فلاش نورانی و لرزش میکرو-دوربین کات می‌خورد.
  - **فاز ضرب آخر (`t >= drop_time`)**: موج انفجاری (Shockwave) فعال می‌شود و تمام لایه‌های کلیدی (عکس بازیکنان، لوگوها، پس‌زمینه) **روی هم** چیده می‌شوند و با **حرکت آهستهٔ پارالاکس (Slow-Motion Drift + Ken Burns)** حرکت می‌کنند.
  - دارای ۲ موتور رندر مکمل:
    - `html` (Playwright HTML5/CSS3/SVG — الهام‌گرفته از `heygen-com/hyperframes` و `claude-motion-design`): بهترین تایپوگرافی فارسی (`Vazirmatn`) و افکت‌های سینمایی.
    - `native` (PIL + FFmpeg rawvideo pipe): فوق‌سریع و بدون نیاز به Chromium.
- **نریشن فارسی اختیاری + داکینگ خودکار (`src/xgpedia/media/persian_tts.py`)**:
  - پشتیبانی از `edge-tts` رایگان (`fa-IR-FaridNeural` و `fa-IR-DilaraNeural`) با کاهش هوشمند صدای موزیک هنگام صحبت (`sidechaincompress`).

---

## ۲. ۵ بخش مجزا و ۱۲ قالب آماده (قابل تست از همین لحظه)

| بخش | شناسهٔ قالب | عنوان فارسی | موزیک پیش‌فرض | منبع دارایی |
| :--- | :--- | :--- | :--- | :--- |
| ⚔️ رویارویی‌ها (`matchups`) | `derby_beat_hype` | تریلر حماسی رویارویی تیم‌ها | `epic_taiko` | ۱۵۱ لوگو + ۱٬۵۴۶ عکس بازیکن |
| ⚔️ رویارویی‌ها (`matchups`) | `player_vs_player_beat` | دوئل طبل‌کوب دو بازیکن | `hype_phonk_drums` | عکس آفلاین دو بازیکن + لوگوها |
| ⚔️ رویارویی‌ها (`matchups`) | `this_or_that_flash` | مقایسه سریع «این یا اون؟» | `hype_phonk_drums` | کات سریع دوگزینه‌ای برای کامنت |
| 🌟 بازیکنان (`players`) | `player_spotlight_epic` | پرتره حماسی ستاره | `epic_taiko` | عکس بازیکن + لوگو + ۴ ضرب آمار |
| 🌟 بازیکنان (`players`) | `top5_countdown_beat` | شمارش معکوس ۵ برتر | `stadium_war_drums` | شمارش ۵ تا ۱ ← نفر اول اسلوموشن |
| 🌟 بازیکنان (`players`) | `lineup_squad_reveal` | رونمایی ضرب‌آهنگ ترکیب | `stadium_war_drums` | معرفی تک‌به‌تک ترکیب ← کلاژ تیمی |
| ⚡ خبر و رویداد (`news_events`) | `daily_news_beat_reel` | فوریِ تصویری روز | `hype_phonk_drums` | عکس‌ها و تیترهای جدید روز |
| ⚡ خبر و رویداد (`news_events`) | `transfer_radar_flash` | رادار نقل‌وانتقالات | `epic_taiko` | مبدأ ← بازیکن ← مقصد (گارد `from ≠ to`) |
| ⚡ خبر و رویداد (`news_events`) | `on_this_day_cinema` | در چنین روزی (سینمایی) | `cinematic_climax` | تاریخ فوتبال + اسلوموشن نوستالژیک |
| 📊 آمار و موشن (`data_motion`) | `xg_match_story_beat` | روایت تاکتیکی بازی و xG | `epic_taiko` | آمار xG، شوت، MVP و اسکور |
| 📊 آمار و موشن (`data_motion`) | `kinetic_quote_debate` | نقل‌قول و مناظره کینتیک | `cinematic_climax` | تایپوگرافی متحرک فارسی |
| 🤖 هوش مصنوعی (`ai_hybrid`) | `ai_hybrid_epic_reel` | ریلز ترکیبی هوش مصنوعی | `cinematic_climax` | ویدیوی AI/Pexels + گرافیک فارسی |

---

## ۳. دستورات تست فوری روی ویندوز (PowerShell 5.1)

```powershell
# مشاهده لیست کامل ۵ بخش، ۱۲ قالب و ۴ سبک طبل
python run.py video-studio --list

# مشاهده وضعیت کلیدهای رایگان ویدیوی AI و فوتیج HD
python run.py video-studio --ai-status

# ساخت فوری تریلر رویارویی با موتور Playwright HTML و طبل تایکو
python run.py video-studio --template derby_beat_hype --music epic_taiko --aspect 9:16

# ساخت فوری شمارش معکوس ۵ برتر با طبل استادیوم
python run.py video-studio --template top5_countdown_beat --music stadium_war_drums --aspect 9:16

# ساخت سریع کل ۱۲ دمو با یک دستور برای بازبینی، تایید، ویرایش یا حذف
python run.py video-studio --render-all-demos --engine native

# و داخل تلگرام پس از اجرای `python run.py bot`:
# دستور /video را بفرستید تا پنل تعاملی ۵ بخش و ۱۲ قالب باز شود.
```

---

## ۴. راهنمای دریافت کلید API رایگان برای ویدیوهای هوش مصنوعی و فوتیج HD

تمام این ارائه‌دهندگان در `src/xgpedia/media/ai_video_providers.py` آماده و متصل شده‌اند؛ کافی است هر کدام را خواستید در فایل `.env` قرار دهید:

1. **Hugging Face Inference (`HF_TOKEN`)** — مدل‌های `Wan-AI/Wan2.1-T2V-1.3B` و `Lightricks/LTX-Video`:
   - ثبت‌نام رایگان در `https://huggingface.co/settings/tokens` ← ساخت Token با دسترسی `Make calls to Inference Providers` ← قرار دادن در `HF_TOKEN=...`.
2. **SiliconFlow (`SILICONFLOW_API_KEY`)** — مدل‌های `Wan2.1-T2V-14B` / `Wan2.2`:
   - ثبت‌نام در `https://cloud.siliconflow.com/` (اعتبار هدیه ثبت‌نام ~۱ دلار) ← دریافت API Key ← `SILICONFLOW_API_KEY=...`.
3. **Pollinations.ai Video (`POLLINATIONS_API_KEY`)** — مدل‌های `seedance` / `veo`:
   - دریافت کلید رایگان از `https://enter.pollinations.ai/keys` ← `POLLINATIONS_API_KEY=...`.
4. **fal.ai (`FAL_KEY`)** — مدل‌های سریع `Wan` و `LTX-Video`:
   - ورود با GitHub/Google در `https://fal.ai/dashboard/keys` ← دریافت اعتبار آزمایشی ← `FAL_KEY=...`.
5. **Replicate (`REPLICATE_API_TOKEN`)** — مدل `wan-video/wan-2.1-t2v-480p`:
   - ورود در `https://replicate.com/account/api-tokens` ← `REPLICATE_API_TOKEN=...`.
6. **Pexels & Pixabay HD Football B-Roll (`PEXELS_API_KEY` و `PIXABAY_API_KEY`)** — ۱۰۰٪ رایگان همیشگی:
   - دریافت کلید فوری رایگان از `https://www.pexels.com/api/` (۲۰۰ درخواست/ساعت) و `https://pixabay.com/api/docs/` برای دریافت ویدیوهای واقعی HD ورزشگاه و فوتبال بدون واترمارک جهت ترکیب با گرافیک فارسی XGPedia.
