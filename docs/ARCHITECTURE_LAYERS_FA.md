# مرزبندی لایه‌ها (ARCH-05)

## رتبه‌ها (از پایین به بالا)

| رتبه | لایه‌ها |
|------|---------|
| ۰ | `config`، `normalization` |
| ۱ | `db`، `core`، `analytics` |
| ۲ | `providers` |
| ۳ | `editorial`، `render` |
| ۴ | `sync`، `sync_enrichments`، `today_workflow`، `workflows`، `daily`، `media`، `reports`، `layout_templates`، `design_masters`، `design_master_showcase` |
| ۵ | `publishers` |

## قواعد

1. هر لایه فقط از رتبهٔ خودش یا پایین‌تر import می‌کند. `render` از `providers` هم import نمی‌کند.
2. چرخهٔ import زمان بارگذاری ممنوع است.
3. کد `src` از `tools/`، `tests/`، `scripts/` و `run.py` چیزی import نمی‌کند.
4. ماژول سطح اول تازه باید در `RANKS` در `tools/check_layers.py` رتبه بگیرد.

## خط پایه

تخطی‌های موجود در `tools/layering_baseline.json` ثبت شده‌اند. برگرداندن آن‌ها در این مرحله نیست؛
فقط شمارش هیچ جفت‌لایه‌ای نباید زیاد شود. import داخل تابع هم شمرده می‌شود.
پس از کاهش واقعی: `python tools/check_layers.py --write-baseline`.

نگهبان با تست `tests/test_stage2_arch05_layering.py` در مجموعهٔ تست و CI اجرا می‌شود.
