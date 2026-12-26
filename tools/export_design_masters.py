"""پوستهٔ نازک (ARCH-06) — منطق در `src/xgpedia/design_masters.py` است.

همهٔ نام‌های آن ماژول از همین مسیر قدیمی هم قابل import می‌مانند.
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.xgpedia import design_masters as _impl  # noqa: E402

globals().update({k: v for k, v in vars(_impl).items() if not k.startswith("__")})


if __name__ == "__main__":
    raise SystemExit(_impl.main())
