"""ردیابی منشأ داده (Fact-Level Provenance) و کنترل دادهٔ کهنه برای خواننده‌های مستقل DB (`v0.88.0`).

این ماژول پاسخ مستقیم به بند P0/P1 ممیزی Review 4 است:
  - ثبت یکنواخت `provider`, `retrieved_at`, `competition`, `season`, `source_record_id`, `license_scope`
  - تشخیص خودکار دادهٔ کهنه (`is_stale`) بر اساس `max_age_hours`
  - ارائهٔ برچسب شفاف فارسی (`STALE_BADGE_FA`) تا هیچ DB-reader مستقلی دادهٔ کهنه را بی‌برچسب منتشر نکند.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

from src.xgpedia.config import current_season_label

STALE_BADGE_FA = "دادهٔ آرشیوی • نیازمند تازه‌سازی"


@dataclass(frozen=True)
class FactProvenance:
    provider: str
    retrieved_at: str
    competition: str = ""
    season: str = ""
    source_record_id: str = ""
    license_scope: str = "beta_free"
    max_age_hours: float = 24.0


def _parse_iso_utc(raw: str | None) -> datetime | None:
    s = str(raw or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def attach_provenance(
    payload: dict[str, Any],
    *,
    provider: str,
    competition: str = "",
    season: str = "",
    retrieved_at: str | None = None,
    source_record_id: str = "",
    license_scope: str = "beta_free",
    max_age_hours: float = 24.0,
) -> dict[str, Any]:
    """الصاق بلوک استاندارد `_provenance` به خروجی هر DB-reader یا Provider بدون تغییر فیلدهای دیگر."""
    ts = str(retrieved_at or datetime.now(timezone.utc).isoformat())
    prov = FactProvenance(
        provider=str(provider or "unknown").strip(),
        retrieved_at=ts,
        competition=str(competition or payload.get("competition") or "").strip(),
        season=str(season or payload.get("season") or current_season_label()).strip(),
        source_record_id=str(source_record_id or "").strip(),
        license_scope=str(license_scope or "beta_free").strip(),
        max_age_hours=float(max_age_hours),
    )
    out = dict(payload)
    out["_provenance"] = asdict(prov)
    return out


def check_fact_staleness(
    payload: dict[str, Any] | None,
    *,
    now_utc: datetime | None = None,
    default_max_age_hours: float = 24.0,
) -> dict[str, Any]:
    """بررسی تازگی یا کهنگی یک Fact دارای `_provenance` برای گیت پیش از انتشار."""
    prov = (payload or {}).get("_provenance") if isinstance(payload, dict) else None
    if not isinstance(prov, dict) or not prov.get("retrieved_at"):
        return {
            "is_stale": True,
            "age_hours": None,
            "provider": str((prov or {}).get("provider") or "unknown") if isinstance(prov, dict) else "unknown",
            "badge_fa": STALE_BADGE_FA,
            "reason": "missing_provenance_timestamp",
        }

    dt = _parse_iso_utc(str(prov.get("retrieved_at") or ""))
    if dt is None:
        return {
            "is_stale": True,
            "age_hours": None,
            "provider": str(prov.get("provider") or "unknown"),
            "badge_fa": STALE_BADGE_FA,
            "reason": "invalid_provenance_timestamp",
        }

    ref = now_utc.astimezone(timezone.utc) if now_utc is not None else datetime.now(timezone.utc)
    age_hours = max(0.0, (ref - dt).total_seconds() / 3600.0)
    limit = float(prov.get("max_age_hours") or default_max_age_hours)
    is_stale = age_hours > limit
    return {
        "is_stale": is_stale,
        "age_hours": round(age_hours, 2),
        "provider": str(prov.get("provider") or "unknown"),
        "badge_fa": STALE_BADGE_FA if is_stale else "",
        "reason": "expired" if is_stale else "fresh",
    }
