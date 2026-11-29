"""معماری یکپارچه و ماژولار کارت‌های XGPedia (`card_kit`)."""
from __future__ import annotations

from src.xgpedia.render.card_kit.base_shell import render_unified_card_html
from src.xgpedia.render.card_kit.design_tokens import (
    DESIGN_SYSTEM_VERSION,
    PALETTE,
    brand_logo_data_uri,
    brand_logo_html,
    check_design_system_compliance,
    get_cached_font_css,
)
from src.xgpedia.render.card_kit.modules import MODULE_REGISTRY, ModuleSpec, render_module_html
from src.xgpedia.render.card_kit.unified_shell import (
    build_canvas_svg,
    build_unified_base_css,
    build_unified_footer,
    build_unified_header,
    render_shell_document,
)

__all__ = [
    "DESIGN_SYSTEM_VERSION",
    "MODULE_REGISTRY",
    "ModuleSpec",
    "PALETTE",
    "brand_logo_data_uri",
    "brand_logo_html",
    "build_canvas_svg",
    "build_unified_base_css",
    "build_unified_footer",
    "build_unified_header",
    "check_design_system_compliance",
    "get_cached_font_css",
    "render_module_html",
    "render_shell_document",
    "render_unified_card_html",
]
