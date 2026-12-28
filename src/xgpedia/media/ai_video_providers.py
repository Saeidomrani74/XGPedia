"""روتر جامع ویدیوی هوش مصنوعی و فوتیج رایگان (`ai_video_providers.py` — v0.99.1).

ارائه‌دهندگان پشتیبانی‌شده (همگی بدون وابستگی به `requests`، با محافظ SSRF و سانسور کلید):
  1. SiliconFlow (`SILICONFLOW_API_KEY`) — مدل‌های Wan2.1 / Wan2.2 (اعتبار رایگان ثبت‌نام)
  2. Hugging Face Inference (`HF_TOKEN`) — مدل‌های Wan2.1-T2V-1.3B و Lightricks/LTX-Video
  3. fal.ai (`FAL_KEY`) — مدل‌های سریع Wan / LTX-Video (اعتبار رایگان اولیه)
  4. Pollinations.ai Video (`POLLINATIONS_API_KEY`) — مدل‌های seedance / veo
  5. Replicate (`REPLICATE_API_TOKEN`) — مدل wan-2.1-t2v-480p
  6. Pexels Stock Football Video (`PEXELS_API_KEY`) — ۱۰۰٪ رایگان (۲۰۰ درخواست/ساعت) برای B-Roll واقعی استادیوم و فوتبال
  7. Pixabay Stock Football Video (`PIXABAY_API_KEY`) — ۱۰۰٪ رایگان برای B-Roll فوتبال
"""
from __future__ import annotations

import os
import random
import threading
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from src.xgpedia.core.redact import redact_secrets
from src.xgpedia.media.free_media import validate_safe_external_url
from src.xgpedia.core.atomic_io import write_bytes_atomic


AI_VIDEO_ALLOWED_HOSTS: tuple[str, ...] = (
    "api.siliconflow.com",
    "api.siliconflow.cn",
    "siliconflow.com",
    "router.huggingface.co",
    "huggingface.co",
    "cdn-lfs.hf.co",
    "queue.fal.run",
    "fal.media",
    "v3.fal.media",
    "v3b.fal.media",
    "gen.pollinations.ai",
    "pollinations.ai",
    "api.replicate.com",
    "replicate.delivery",
    "api.pexels.com",
    "videos.pexels.com",
    "player.vimeo.com",
    "pixabay.com",
    "cdn.pixabay.com",
    "storage.googleapis.com",
)


@dataclass(frozen=True)
class AIVideoProviderInfo:
    key: str
    name: str
    env_var: str
    kind: str  # "ai_t2v" | "stock_broll"
    free_tier_fa: str
    signup_url: str


AI_VIDEO_PROVIDERS_CATALOG: tuple[AIVideoProviderInfo, ...] = (
    AIVideoProviderInfo(
        key="huggingface_wan",
        name="Hugging Face Inference (Wan2.1 / LTX-Video)",
        env_var="HF_TOKEN",
        kind="ai_t2v",
        free_tier_fa="سهمیه رایگان ماهانه با حساب Hugging Face (بدون نیاز به کارت بانکی)",
        signup_url="https://huggingface.co/settings/tokens",
    ),
    AIVideoProviderInfo(
        key="siliconflow_wan",
        name="SiliconFlow (Wan2.1 / Wan2.2 T2V)",
        env_var="SILICONFLOW_API_KEY",
        kind="ai_t2v",
        free_tier_fa="اعتبار هدیه ثبت‌نام (~۱ دلار) برای ساخت چند ویدیوی آزمایشی Wan2.1/2.2",
        signup_url="https://cloud.siliconflow.com/",
    ),
    AIVideoProviderInfo(
        key="pollinations_video",
        name="Pollinations.ai Video (Seedance / Veo)",
        env_var="POLLINATIONS_API_KEY",
        kind="ai_t2v",
        free_tier_fa="سهمیه رایگان توسعه‌دهندگان با کلید رایگان Pollinations",
        signup_url="https://enter.pollinations.ai/keys",
    ),
    AIVideoProviderInfo(
        key="fal_wan",
        name="fal.ai (Wan 2.1 / LTX-Video)",
        env_var="FAL_KEY",
        kind="ai_t2v",
        free_tier_fa="اعتبار آزمایشی اولیه با ثبت‌نام GitHub/Google، بسیار سریع",
        signup_url="https://fal.ai/dashboard/keys",
    ),
    AIVideoProviderInfo(
        key="replicate_wan",
        name="Replicate (Wan 2.1 T2V)",
        env_var="REPLICATE_API_TOKEN",
        kind="ai_t2v",
        free_tier_fa="اعتبار آزمایشی رایگان برای تست مدل‌های متن-به-ویدیو",
        signup_url="https://replicate.com/account/api-tokens",
    ),
    AIVideoProviderInfo(
        key="pexels_football",
        name="Pexels HD Football B-Roll",
        env_var="PEXELS_API_KEY",
        kind="stock_broll",
        free_tier_fa="کاملاً رایگان (۲۰۰ درخواست/ساعت) — فوتیج HD واقعی ورزشگاه و فوتبال بدون واترمارک",
        signup_url="https://www.pexels.com/api/",
    ),
    AIVideoProviderInfo(
        key="pixabay_football",
        name="Pixabay HD Football B-Roll",
        env_var="PIXABAY_API_KEY",
        kind="stock_broll",
        free_tier_fa="کاملاً رایگان (۱۰۰ درخواست/دقیقه) — ویدیوهای استوک فوتبال بدون کپی‌رایت",
        signup_url="https://pixabay.com/api/docs/",
    ),
)


@dataclass
class AIVideoClipResult:
    ok: bool
    provider: str = ""
    video_path: Path | None = None
    kind: str = ""
    errors: list[str] | None = None


def list_configured_ai_video_providers() -> list[dict[str, Any]]:
    """گزارش وضعیت کلیدهای API ویدیوی هوش مصنوعی و فوتیج رایگان."""
    rows: list[dict[str, Any]] = []
    for info in AI_VIDEO_PROVIDERS_CATALOG:
        configured = bool((os.environ.get(info.env_var) or "").strip())
        rows.append({
            "key": info.key,
            "name": info.name,
            "env_var": info.env_var,
            "kind": info.kind,
            "configured": configured,
            "free_tier_fa": info.free_tier_fa,
            "signup_url": info.signup_url,
        })
    return rows


def format_ai_video_status_fa() -> str:
    """خلاصهٔ فارسی و خوانا از وضعیت پرووایدرهای رایگان ویدیوی هوش مصنوعی."""
    rows = list_configured_ai_video_providers()
    active = sum(1 for r in rows if r["configured"])
    lines = [
        f"🤖 <b>وضعیت موتورهای ویدیوی هوش مصنوعی و فوتیج رایگان</b> ({active}/{len(rows)} فعال)",
        "",
    ]
    for r in rows:
        icon = "🟢" if r["configured"] else "⚪️"
        tag = "AI ویدیو" if r["kind"] == "ai_t2v" else "فوتیج رایگان"
        lines.append(f"{icon} <b>{r['name']}</b> [{tag}]")
        lines.append(f"   کلید: <code>{r['env_var']}</code> — {r['free_tier_fa']}")
    if active == 0:
        lines.append("")
        lines.append("💡 حتی بدون هیچ کلید API، تمام ۱۲ قالب استودیو به‌صورت ۱۰۰٪ آفلاین با عکس بازیکنان، لوگوها و موزیک طبل حماسی کار می‌کنند.")
    return "\n".join(lines)


def _safe_client(timeout: float) -> httpx.Client:
    def _req_hook(request: httpx.Request) -> None:
        validate_safe_external_url(str(request.url), allowed_hosts=AI_VIDEO_ALLOWED_HOSTS)

    def _resp_hook(response: httpx.Response) -> None:
        if response.is_redirect:
            loc = response.headers.get("location")
            if loc:
                nxt = urllib.parse.urljoin(str(response.url), loc)
                validate_safe_external_url(nxt, allowed_hosts=AI_VIDEO_ALLOWED_HOSTS)

    return httpx.Client(
        timeout=timeout,
        follow_redirects=True,
        event_hooks={"request": [_req_hook], "response": [_resp_hook]},
    )


_COOLDOWN_LOCK = threading.Lock()
_FAILED_PROVIDER_UNTIL: dict[str, float] = {}
_COOLDOWN_SEC = 600.0


class AIVideoProviderRouter:
    """روتر چندارائه‌دهنده برای دریافت ویدیوی کوتاه AI یا فوتیج HD فوتبال."""

    def __init__(self, timeout: float = 120.0) -> None:
        self.timeout = timeout

    def available_keys(self, *, prefer_stock: bool = False) -> list[str]:
        ai_keys: list[str] = []
        stock_keys: list[str] = []
        for info in AI_VIDEO_PROVIDERS_CATALOG:
            if (os.environ.get(info.env_var) or "").strip():
                if info.kind == "stock_broll":
                    stock_keys.append(info.key)
                else:
                    ai_keys.append(info.key)
        return (stock_keys + ai_keys) if prefer_stock else (ai_keys + stock_keys)

    def fetch_clip(
        self,
        prompt: str,
        output_mp4: Path | str,
        *,
        aspect: str = "9:16",
        prefer_stock: bool = False,
        stock_query: str = "soccer stadium night lights crowd",
    ) -> AIVideoClipResult:
        """دریافت کلیپ MP4 از اولین ارائه‌دهندهٔ فعال؛ در نبود کلید بدون کرش خطای خوانا می‌دهد."""
        out = Path(output_mp4)
        out.parent.mkdir(parents=True, exist_ok=True)
        keys = self.available_keys(prefer_stock=prefer_stock)
        if not keys:
            return AIVideoClipResult(
                ok=False,
                errors=["هیچ کلید API ویدیوی هوش مصنوعی/فوتیج تنظیم نشده است (حالت آفلاین فعال است)."],
            )

        # تضمین قانون صرفاً فوتبال در پرامپت
        safe_prompt = f"Association football soccer cinematic footage: {prompt}. No American football, no rugby."
        errors: list[str] = []
        now_ts = time.time()
        for key in keys:
            with _COOLDOWN_LOCK:
                if _FAILED_PROVIDER_UNTIL.get(key, 0.0) > now_ts:
                    continue
            try:
                if key == "siliconflow_wan":
                    raw = self._call_siliconflow(safe_prompt, aspect)
                    kind = "ai_t2v"
                elif key == "huggingface_wan":
                    raw = self._call_hf("Wan-AI/Wan2.1-T2V-1.3B", safe_prompt)
                    kind = "ai_t2v"
                elif key == "pollinations_video":
                    raw = self._call_pollinations(safe_prompt)
                    kind = "ai_t2v"
                elif key == "fal_wan":
                    raw = self._call_fal(safe_prompt, aspect)
                    kind = "ai_t2v"
                elif key == "replicate_wan":
                    raw = self._call_replicate(safe_prompt)
                    kind = "ai_t2v"
                elif key == "pexels_football":
                    raw = self._call_pexels(stock_query, aspect)
                    kind = "stock_broll"
                elif key == "pixabay_football":
                    raw = self._call_pixabay(stock_query)
                    kind = "stock_broll"
                else:
                    continue
                if len(raw) < 8192:
                    raise ValueError("video payload too small")
                write_bytes_atomic(out, raw)
                return AIVideoClipResult(ok=True, provider=key, video_path=out, kind=kind)
            except Exception as exc:
                with _COOLDOWN_LOCK:
                    _FAILED_PROVIDER_UNTIL[key] = time.time() + _COOLDOWN_SEC
                errors.append(f"{key}: {type(exc).__name__}: {redact_secrets(str(exc))[:140]}")
        return AIVideoClipResult(ok=False, errors=errors)

    def _call_siliconflow(self, prompt: str, aspect: str) -> bytes:
        key = os.environ["SILICONFLOW_API_KEY"].strip()
        size = "720x1280" if aspect == "9:16" else ("1280x720" if aspect == "16:9" else "960x960")
        with _safe_client(self.timeout) as client:
            r = client.post(
                "https://api.siliconflow.com/v1/video/submit",
                headers={"Authorization": f"Bearer {key}"},
                json={"model": "Wan-AI/Wan2.1-T2V-14B", "prompt": prompt, "image_size": size},
            )
            r.raise_for_status()
            req_id = r.json().get("requestId")
            if not req_id:
                raise ValueError("missing requestId")
            deadline = time.time() + self.timeout
            while time.time() < deadline:
                time.sleep(4.0)
                st = client.post(
                    "https://api.siliconflow.com/v1/video/status",
                    headers={"Authorization": f"Bearer {key}"},
                    json={"requestId": req_id},
                )
                st.raise_for_status()
                body = st.json()
                status = str(body.get("status") or "").lower()
                if status in ("succeed", "succeeded", "completed"):
                    vids = (body.get("results") or {}).get("videos") or []
                    if vids and vids[0].get("url"):
                        vr = client.get(vids[0]["url"])
                        vr.raise_for_status()
                        return vr.content
                    raise ValueError("no video url in siliconflow response")
                if status in ("failed", "error"):
                    raise RuntimeError(f"siliconflow status={status}")
            raise TimeoutError("siliconflow polling timeout")

    def _call_hf(self, model_id: str, prompt: str) -> bytes:
        tok = os.environ["HF_TOKEN"].strip()
        with _safe_client(self.timeout) as client:
            r = client.post(
                f"https://router.huggingface.co/hf-inference/models/{model_id}",
                headers={"Authorization": f"Bearer {tok}"},
                json={"inputs": prompt},
            )
            r.raise_for_status()
            return r.content

    def _call_pollinations(self, prompt: str) -> bytes:
        key = os.environ["POLLINATIONS_API_KEY"].strip()
        enc = urllib.parse.quote(prompt, safe="")
        with _safe_client(self.timeout) as client:
            r = client.get(
                f"https://gen.pollinations.ai/video/{enc}?model=seedance",
                headers={"Authorization": f"Bearer {key}"},
            )
            r.raise_for_status()
            return r.content

    def _call_fal(self, prompt: str, aspect: str) -> bytes:
        key = os.environ["FAL_KEY"].strip()
        ar = "9:16" if aspect == "9:16" else ("16:9" if aspect == "16:9" else "1:1")
        with _safe_client(self.timeout) as client:
            r = client.post(
                "https://queue.fal.run/fal-ai/ltx-video",
                headers={"Authorization": f"Key {key}"},
                json={"prompt": prompt, "aspect_ratio": ar},
            )
            r.raise_for_status()
            job = r.json()
            status_url = job.get("status_url") or job.get("response_url")
            if not status_url:
                raise ValueError("fal missing status_url")
            deadline = time.time() + self.timeout
            while time.time() < deadline:
                time.sleep(3.5)
                sr = client.get(status_url, headers={"Authorization": f"Key {key}"})
                sr.raise_for_status()
                data = sr.json()
                if data.get("status") == "COMPLETED":
                    res_url = job.get("response_url") or status_url
                    rr = client.get(res_url, headers={"Authorization": f"Key {key}"})
                    rr.raise_for_status()
                    v_url = (rr.json().get("video") or {}).get("url")
                    if not v_url:
                        raise ValueError("fal missing video url")
                    vr = client.get(v_url)
                    vr.raise_for_status()
                    return vr.content
                if data.get("status") in ("FAILED", "CANCELED"):
                    raise RuntimeError(f"fal status={data.get('status')}")
            raise TimeoutError("fal timeout")

    def _call_replicate(self, prompt: str) -> bytes:
        tok = os.environ["REPLICATE_API_TOKEN"].strip()
        with _safe_client(self.timeout) as client:
            r = client.post(
                "https://api.replicate.com/v1/models/wan-video/wan-2.2-t2v-fast/predictions",
                headers={"Authorization": f"Bearer {tok}"},
                json={"input": {"prompt": prompt}},
            )
            r.raise_for_status()
            pred = r.json()
            poll_url = (pred.get("urls") or {}).get("get")
            if not poll_url:
                raise ValueError("replicate missing poll_url")
            deadline = time.time() + self.timeout
            while pred.get("status") not in {"succeeded", "failed", "canceled"} and time.time() < deadline:
                time.sleep(3.0)
                pr = client.get(poll_url, headers={"Authorization": f"Bearer {tok}"})
                pr.raise_for_status()
                pred = pr.json()
            if pred.get("status") != "succeeded":
                raise RuntimeError(f"replicate status={pred.get('status')}")
            out_url = pred["output"][0] if isinstance(pred.get("output"), list) else pred.get("output")
            vr = client.get(out_url)
            vr.raise_for_status()
            return vr.content

    def _call_pexels(self, query: str, aspect: str) -> bytes:
        key = os.environ["PEXELS_API_KEY"].strip()
        orient = "portrait" if aspect == "9:16" else "landscape"
        q = urllib.parse.quote(query, safe="")
        with _safe_client(45.0) as client:
            r = client.get(
                f"https://api.pexels.com/videos/search?query={q}&orientation={orient}&per_page=5",
                headers={"Authorization": key},
            )
            r.raise_for_status()
            vids = r.json().get("videos") or []
            for v in vids:
                files = sorted(v.get("video_files") or [], key=lambda x: int(x.get("width") or 0), reverse=True)
                for vf in files:
                    link = vf.get("link")
                    if link and int(vf.get("width") or 0) <= 1920:
                        vr = client.get(link)
                        vr.raise_for_status()
                        return vr.content
            raise ValueError("no matching pexels football video found")

    def _call_pixabay(self, query: str) -> bytes:
        key = os.environ["PIXABAY_API_KEY"].strip()
        q = urllib.parse.quote(query, safe="")
        with _safe_client(45.0) as client:
            r = client.get(
                f"https://pixabay.com/api/videos/?key={key}&q={q}&category=sports&per_page=5",
            )
            r.raise_for_status()
            hits = list(r.json().get("hits") or [])
            random.shuffle(hits)
            for h in hits:
                vids = h.get("videos") or {}
                for tier in ("large", "medium", "small"):
                    u = (vids.get(tier) or {}).get("url")
                    if u:
                        vr = client.get(u)
                        vr.raise_for_status()
                        return vr.content
            raise ValueError("no matching pixabay football video found")
