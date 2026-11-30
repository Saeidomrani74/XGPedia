"""رجیستری یکپارچهٔ ۵ ماژول زندهٔ لیگ‌های اروپایی (`*_live_free.py` — R32, v0.86.1).

به‌جای نگه‌داری پراکنده یا حذف ماژول‌های تست‌شدهٔ ۵ رقابت اروپایی (`CL`, `PD`, `SA`, `BL1`, `FL1`)،
این رجیستری نقطهٔ دسترسی استاندارد و قابل کشف برای همهٔ مصرف‌کنندگان فراهم می‌کند.
"""
from __future__ import annotations

import importlib
from types import ModuleType

LEAGUE_LIVE_MODULES: dict[str, str] = {
    "CL": "src.xgpedia.providers.ucl_live_free",
    "PD": "src.xgpedia.providers.laliga_live_free",
    "SA": "src.xgpedia.providers.seriea_live_free",
    "BL1": "src.xgpedia.providers.bundesliga_live_free",
    "FL1": "src.xgpedia.providers.ligue1_live_free",
}


def list_registered_live_leagues() -> list[str]:
    """فهرست کد رقابت‌های اروپایی متصل در رجیستری `*_live_free.py`."""
    return list(LEAGUE_LIVE_MODULES.keys())


def get_league_live_module(comp_code: str) -> ModuleType | None:
    """بارگذاری تنبل ماژول `*_live_free.py` متناظر با کد رقابت (مثلاً `CL` یا `PD`)."""
    mod_path = LEAGUE_LIVE_MODULES.get(str(comp_code or "").strip().upper())
    if not mod_path:
        return None
    return importlib.import_module(mod_path)
