"""پیش‌نمایش متنی چیدمان ماژول‌ها (ARCH-08) — بدون وابستگی به aiogram."""
from __future__ import annotations

from typing import Any

from src.xgpedia.render.card_kit.base_shell import validate_half_width_layout


def _short_mod_name(title_fa: str, max_len: int = 13) -> str:
    t = title_fa.strip()
    return t if len(t) <= max_len else t[: max_len - 1].rstrip() + "…"


def _build_layout_schematic(modules: list[dict[str, Any]], *, post_type: str = "preview") -> tuple[str, list[str]]:
    """ساخت پیش‌نمایش شماتیک مکانی ماژول‌ها (ردیف‌به‌ردیف) + لیست خطاهای نیم‌عرض بدون جفت."""
    active = [m for m in modules if m.get("enabled", True)]
    errors = validate_half_width_layout(active)
    hdr_lbl = "🏟 هدر + نتیجه نهایی" if post_type == "post_match" else "🏟 هدر + شانس برد"
    lines = [f"┌─ {hdr_lbl} ─┐"]
    i = 0
    row_no = 1
    while i < len(active):
        cur = active[i]
        cur_name = _short_mod_name(cur.get("title_fa") or cur.get("id") or "ماژول", 14)
        if cur.get("span") == "half":
            if i + 1 < len(active) and active[i + 1].get("span") == "half":
                nxt = active[i + 1]
                nxt_name = _short_mod_name(nxt.get("title_fa") or nxt.get("id") or "ماژول", 14)
                lines.append(f"│{row_no}. [{cur_name}] │ [{nxt_name}]│")
                i += 2
                row_no += 1
                continue
            lines.append(f"│{row_no}. [{cur_name}] │ [⚠️ جای خالی!]│")
            i += 1
            row_no += 1
            continue
        lines.append(f"│{row_no}. [ ══ {cur_name} (تمام‌عرض) ══ ]│")
        i += 1
        row_no += 1
    lines.append("└─ @XGPedia ───────────┘")
    return "\n".join(lines), errors
