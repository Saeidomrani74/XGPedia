"""انواع نتیجهٔ تولید پست و مترجم خطا — ماژول برگ (بدون وابستگی به بقیهٔ بسته).

v0.99.8 audit-fixes-a: این دو نماد قبلاً در `today_workflow.py` تعریف می‌شدند و ماژول‌های
`workflows/studio_*generators.py` آن‌ها را از آنجا ایمپورت می‌کردند، در حالی که `today_workflow.py`
خودش در انتهای فایل از `workflows.studio_generators` ایمپورت می‌کرد. نتیجه یک ایمپورت چرخه‌ای بود:
هر ایمپورتی که با `workflows.studio_*` شروع شود با `ImportError` شکست می‌خورد. حالا هر دو طرف از
این ماژول برگ ایمپورت می‌کنند و `today_workflow.py` آن‌ها را برای سازگاری دوباره صادر می‌کند.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class PostGenerationResult:
    ok: bool
    fixture_id: str
    post_id: int | None = None
    content_version: int | None = None
    image_path: Path | None = None
    html_path: Path | None = None
    caption_path: Path | None = None
    caption_text: str = ""
    title: str = ""
    failed_stage: str = ""
    error_title: str = ""
    error_detail: str = ""

    def format_error_fa(self) -> str:
        stage_fa = {
            "facts": "استخراج داده‌ها و فکت‌های مسابقه",
            "editorial": "تولید متن با هوش مصنوعی (LLM) یا اعتبارسنجی",
            "render": "رندر کارت تصویری (HTML/Playwright)",
            "db": "ذخیره‌سازی در پایگاه داده",
        }.get(self.failed_stage, self.failed_stage or "نامشخص")
        return (
            f"❌ خطا در مرحلهٔ «{stage_fa}»\n"
            f"بازی: {self.fixture_id}\n"
            f"عنوان خطا: {self.error_title}\n"
            f"علت دقیق:\n{self.error_detail}"
        )


def _diagnose_exception(stage: str, exc: Exception) -> tuple[str, str]:
    """ترجمهٔ دقیق خطاهای فنی به گزارش واضح و قابل عیب‌یابی برای کاربر."""
    msg = str(exc).strip() or repr(exc)
    low = msg.lower()
    etype = type(exc).__name__

    if stage == "sync_results":
        if "timeout" in low or "connect" in low:
            return ("خطای شبکه در دریافت CSV آمار فصل", f"{etype}: {msg}\nبررسی کنید اینترنت/VPN متصل باشد.")
        return ("خطا در همگام‌سازی آمار نتایج فصل (football-data.co.uk)", f"{etype}: {msg}")

    if stage == "sync_fixtures":
        if "token" in low or "403" in low or "401" in low:
            return ("خطای احراز هویت API بازی‌ها (football-data.org)", f"{etype}: {msg}\nمقدار FOOTBALL_DATA_ORG_TOKEN را در .env بررسی کنید.")
        if "429" in low:
            return ("محدودیت نرخ درخواست API (HTTP 429)", f"{etype}: {msg}\nیک دقیقه صبر کنید و دوباره امتحان کنید.")
        return ("خطا در دریافت لیست بازی‌های پیش‌رو (football-data.org)", f"{etype}: {msg}")

    if stage == "facts":
        return ("خطا در ساخت فکت‌های مسابقه", f"{etype}: {msg}")

    if stage == "editorial":
        if "RejectedDraft" in etype:
            return ("متن تولیدی مدل از دروازه‌های اعتبارسنجی رد شد", msg)
        if "api_key" in low or "llm_" in low or "401" in low or "403" in low:
            return ("خطای کلید یا دسترسی سرویس LLM", f"{etype}: {msg}\nتنظیمات LLM_BASE_URL و LLM_API_KEY و LLM_MODEL را در .env بررسی کنید.")
        if "503" in low or "timeout" in low or "429" in low:
            return ("قطعی یا شلوغی موقت سرویس LLM", f"{etype}: {msg}\nچند لحظه بعد دوباره دکمهٔ تولید را بزنید.")
        return ("خطا در تولید پیش‌نویس تحریریه", f"{etype}: {msg}")

    if stage == "render":
        if "playwright" in low or "chromium" in low or "executable" in low:
            return ("خطای مرورگر Playwright در رندر تصویر", f"{etype}: {msg}\nدستور `playwright install chromium` را بررسی کنید.")
        if "studio" in low and "not found" in low:
            return ("قالب HTML استودیو در پوشه studio_templates یافت نشد", f"{etype}: {msg}")
        return ("خطا در رندر کارت تصویری", f"{etype}: {msg}")

    return (f"خطای غیرمنتظره ({etype})", msg)
