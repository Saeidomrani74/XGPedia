"""DOC-01: لینک‌ها، لنگرها و ارجاع‌های مسیر در اسناد markdown. خروج 1 = ارجاع کهنه."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
_SKIP = {"venv", "node_modules", "output", "data", "__pycache__"}
# ثبت‌های تاریخی: مسیرِ حذف‌شده در آن‌ها خطا نیست؛ فقط لینک markdown سنجیده می‌شود (D181)
_HISTORY = ("docs/decisions.md", "docs/CHANGELOG_", "docs/AUDIT_", "docs/weekly/")
# فایل‌هایی که نقشهٔ راه پیشنهاد داده و هنوز ساخته نشده‌اند
PLANNED = frozenset({"config/channels.yaml"})
_RUNTIME = ("data/", "output/")
_BASES = ("", "src/xgpedia/", "src/", "docs/")
_LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)")
_PATH = re.compile(
    r"(?<![\w.\-/])((?:\.?[\w\-]+(?:\.[\w\-]+)*/)+[\w\-]+(?:\.[\w\-]+)*"
    r"\.(?:py|md|json|toml|ya?ml|bat|ps1|html|j2|txt|lock|svg|example|pem)(?![\w]))"
    r"(?::(\d+)(?:-(\d+))?|::(\w+))?"
)


def _slug(title: str) -> str:
    """لنگر تیتر به روش GitHub."""
    title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title).strip().lower()
    return re.sub(r"[^\w\- \u200c]", "", title).replace("\u200c", "").replace(" ", "-")


def _anchors(path: Path) -> set[str]:
    found: set[str] = set()
    seen: dict[str, int] = {}
    fenced = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        found.update(re.findall(r"<a\s+(?:id|name)=\"([^\"]+)\"", line))
        heading = re.match(r"#{1,6}\s+(.*?)\s*#*$", line)
        if heading:
            slug = _slug(heading[1])
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            found.add(f"{slug}-{count}" if count else slug)
    return found


def _documents(root: Path) -> list[Path]:
    docs = []
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root).as_posix()
        parts = rel.split("/")[:-1]
        if rel.startswith("docs/archive/") or any(p in _SKIP or (p.startswith(".") and p != ".github") for p in parts):
            continue
        docs.append(path)
    return docs


def _check_link(root: Path, doc: Path, target: str) -> str | None:
    if re.match(r"[a-z][a-z0-9+.\-]*:", target, re.I):
        return None
    name, _, anchor = unquote(target).partition("#")
    dest = doc.parent / name if name else doc
    if not dest.exists():
        return f"missing file: {target}"
    if anchor and dest.suffix == ".md" and anchor.replace("\u200c", "") not in _anchors(dest):
        return f"missing anchor: {target}"
    return None


def _check_path(root: Path, doc: Path, match: re.Match[str]) -> str | None:
    rel, first, last, symbol = match.groups()
    if rel.startswith(_RUNTIME) or rel in PLANNED:
        return None
    candidates = [doc.parent / rel, *(root / (base + rel) for base in _BASES)]
    dest = next((c for c in candidates if c.is_file()), None)
    if dest is None:
        return f"missing path: {rel}"
    if not (first or symbol):
        return None
    text = dest.read_text(encoding="utf-8")
    if first and int(last or first) > len(text.splitlines()):
        return f"line out of range: {match[0]}"
    if symbol and not re.search(rf"\b(?:def|class)\s+{symbol}\b", text):
        return f"missing symbol: {match[0]}"
    return None


def scan(root: Path = ROOT) -> list[str]:
    problems: list[str] = []
    for doc in _documents(root):
        rel = doc.relative_to(root).as_posix()
        historical = rel.startswith(_HISTORY)
        fenced = False
        for number, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("```"):
                fenced = not fenced
            found: list[str | None] = []
            if not fenced:
                prose = re.sub(r"`[^`]*`", "", line)
                found += [_check_link(root, doc, t) for t in _LINK.findall(prose)]
            if not historical:
                bare = re.sub(r"https?://\S+", "", _LINK.sub("", line)).replace("\\", "/")
                found += [_check_path(root, doc, m) for m in _PATH.finditer(bare)]
            problems += [f"{rel}:{number}: {p}" for p in found if p]
    return problems


def main() -> int:
    problems = scan()
    for problem in problems:
        print(problem)
    if not problems:
        print("doc links OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
