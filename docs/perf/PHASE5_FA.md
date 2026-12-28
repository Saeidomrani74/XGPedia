# فاز ۵ — کارایی (گیت G5)

سنجه: `python tools/perf_bench.py` (آفلاین، دیتابیس موقت). داده: `phase5_before.json` و `phase5_after.json`
(یک ماشین: سندباکس لینوکس، Python 3.12). عددها «زمان هر عملیات»اند؛ نوسان اندازه‌گیری حدود ±۱۰٪ است.
مقایسه: `python tools/perf_bench.py --compare docs/perf/phase5_before.json docs/perf/phase5_after.json`

## پذیرفته‌شده

| تسک | مسیر | پیش | پس |
|-----|------|-----|-----|
| PERF-01/06 | `canonical_team_name` (اولین بار هر نام) | ۲۳۷µs | ۹µs |
| PERF-01/06 | `canonical_team_name` (تکراری) | ۲۲۹µs | ۰٫۱۵µs |
| PERF-01/06 | `team_name_fa` | ۹۲۷µs | ۶۲µs |
| PERF-04/01 | `lookup_db_match_opta` (۱۵۰ بازی) | ۱۵۴ms | ۱٫۷ms |
| PERF-07/15 | `list_db_shotmap_matches` | ۲۶ms | ۴٫۸ms |
| PERF-08 | ثبت تله‌متری یک رندر | ۷٫۹ms، ۹ اتصال | ۰٫۹ms، ۱ اتصال |
| PERF-09 | ۱۰ رندر با لوگوی غایب | ۲۰ تا ۳۰ درخواست | ۱ تا ۲ |
| PERF-02 | `league_by_name` | ۵۳µs | ۴٫۹µs |
| PERF-05 | `identity_service._fold` | ۳٫۶µs | ۲٫۲µs |
| PERF-03 | تکمیل «عدد روز» | ۲ بار (یکی روی event loop) | ۱ بار در thread |

## رد شده با اندازه‌گیری (معیار مقیاس: رندر PNG ۳۶۰–۸۹۰ms)

| تسک | عدد | دلیل |
|-----|-----|------|
| PERF-04 (inline، لوگوی FC27) | ۱٫۴ms / ۴۲µs | inline غیرفعال است (D72)؛ لوگو ناچیز |
| PERF-10 (باقی) | ۰٫۲ تا ۱۶µs صرفه | دیده نمی‌شود |
| PERF-11 | ≤۰٫۳ms هر loader | دیده نمی‌شود |
| PERF-12 | ۴۷µs | کشی وجود ندارد که محدود شود |
| PERF-13 | ۴۳µs، یک بار در کارت | دیده نمی‌شود |
| PERF-14 | — | رد طبق U5 |
| PERF-15 (کش `init_db`) | ۰٫۸ms | خطر کهنگی بیش از سود؛ فقط حلقه اصلاح شد (D135) |

## بیرون از دامنه (گزارش، اصلاح نشده)

- `normalize_football_persian` هنگام ساخت متن، الگوی خط‌تیره‌دار تازه را **خودکار و بدون بازبینی** در
  `config/football_encyclopedia_fa.json` ثبت می‌کند (در سنجه «بی-نقص → بدون نقص» ثبت شد و برگردانده شد).
  `XGPEDIA_ENCYCLOPEDIA_AUTO_PENDING=1` قاعده را فقط در `pending_review` می‌گذارد.
