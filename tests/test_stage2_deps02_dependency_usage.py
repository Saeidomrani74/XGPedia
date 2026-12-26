"""Stage Two - Phase 1 / DEPS-02: declared runtime dependencies are really used.

قاعده: هر بسته‌ای که در ``dependencies`` یا extraهای زمان‌اجرای ``pyproject.toml`` اعلام شده،
 باید جایی در ``src/`` import شود. قبل از این تست، ``feedparser`` در extra ``publish``
اعلام شده بود و در هیچ‌جای پروژه استفاده نمی‌شد.
"""
from __future__ import annotations

import ast
import tomllib

from src.xgpedia.config import ROOT

# extraهای زمان‌اجرای برنامه؛ extraهای dev ابزار خط فرمان هستند (ruff، pytest) و در src import نمی‌شوند.
RUNTIME_EXTRAS = ("render", "publish", "scrape", "instagram", "media")
# نام بسته‌های PyPI که با نام ماژول قابل importشان متفاوت است.
IMPORT_NAME_EXCEPTIONS = {"python-dotenv": "dotenv", "beautifulsoup4": "bs4", "pillow": "PIL"}


def _import_name(dist: str) -> str:
    return IMPORT_NAME_EXCEPTIONS.get(dist, dist.replace("-", "_").replace(".", "_"))


def _parse_requirement(req: str) -> str:
    name = req.split(";")[0]
    for sep in ("<", ">", "=", "!", "~", " ", "["):
        name = name.split(sep)[0]
    return name.strip().lower()


def _declared_runtime_dependencies() -> dict[str, str]:
    """نقشهٔ «نام بسته → جای اعلام» برای dependencies و extraهای زمان‌اجرای pyproject.toml."""
    with (ROOT / "pyproject.toml").open("rb") as fh:
        pyproject = tomllib.load(fh)
    project = pyproject["project"]
    declared = {_parse_requirement(req): "project.dependencies" for req in project["dependencies"]}
    extras = project.get("optional-dependencies", {})
    for extra in RUNTIME_EXTRAS:
        for req in extras.get(extra, []):
            declared.setdefault(_parse_requirement(req), f"optional-dependencies.{extra}")
    return declared


def _source_text_and_imports() -> tuple[str, set[str]]:
    """متن همهٔ ماژول‌های src و نام‌های سطح‌بالایی که با import صریح آمده‌اند."""
    texts: list[str] = []
    imported: set[str] = set()
    for path in sorted((ROOT / "src").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        texts.append(text)
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                imported.add(node.module.split(".")[0])
    return "\n".join(texts), imported


def test_runtime_dependencies_are_imported_somewhere() -> None:
    """هیچ بسته‌ای اعلام نشده باشد که در src/ نه با import و نه با ارجاع پویا استفاده شود."""
    source_text, imported = _source_text_and_imports()
    unused = []
    for dist, where in sorted(_declared_runtime_dependencies().items()):
        module = _import_name(dist)
        if module in imported:
            continue
        # import پویا یا ارجاع متنی (importlib، curl_cffi.requests و ...) را هم استفاده می‌شماریم.
        if module in source_text:
            continue
        unused.append(f"{dist} ({where})")
    assert not unused, f"declared but never used in src/: {unused}"
