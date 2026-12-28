"""DOC-02: ساخت docs/CLI_REFERENCE_FA.md از پارسر run.py. `--write` برای بازتولید."""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "docs" / "CLI_REFERENCE_FA.md"
# پیش‌فرض‌هایی که با تاریخ عوض می‌شوند؛ مقدارشان در سند ثابت نمی‌شود
_DYNAMIC = {("sync-results", "season"): "فصل جاری"}


def load_parser() -> argparse.ArgumentParser:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("xgpedia_cli_reference", ROOT / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_parser()


def subcommands(parser: argparse.ArgumentParser) -> list[tuple[str, str, argparse.ArgumentParser]]:
    """(نام، راهنما، پارسر) به ترتیب تعریف."""
    action = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    helps = {a.dest: a.help or "" for a in action._choices_actions}
    return [(name, helps.get(name, ""), sub) for name, sub in action.choices.items()]


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|").replace("<", "&lt;")


def _row(command: str, action: argparse.Action) -> str:
    name = ", ".join(action.option_strings) or action.dest
    if action.choices:
        value = " \\| ".join(str(c) for c in action.choices)
    elif action.nargs == 0:
        value = "پرچم"
    else:
        value = getattr(action.type, "__name__", "str").lstrip("_").removesuffix("_arg")
    default = _DYNAMIC.get((command, action.dest), action.default)
    if action.required:
        default = "**الزامی**"
    elif action.nargs == 0 or default in (None, ""):
        default = "—"
    return f"| `{name}` | {value} | {default} | {_cell(action.help or '—')} |"


def render() -> str:
    commands = subcommands(load_parser())
    lines = [
        "# مرجع CLI ‏(`python run.py`)",
        "",
        "> تولید خودکار از `run.py`؛ دستی ویرایش نشود. بازتولید: `python tools/gen_cli_reference.py --write`",
        "",
        f"{len(commands)} زیرفرمان.",
    ]
    for name, help_text, sub in commands:
        lines += ["", f"## `{name}`", "", _cell(help_text) or "—"]
        actions = [a for a in sub._actions if not isinstance(a, argparse._HelpAction)]
        if actions:
            lines += ["", "| آرگومان | مقدار | پیش‌فرض | توضیح |", "|---|---|---|---|"]
            lines += [_row(name, a) for a in actions]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    text = render()
    if "--write" in (sys.argv[1:] if argv is None else argv):
        REFERENCE.write_text(text, encoding="utf-8", newline="\n")
        print(f"written: {REFERENCE.relative_to(ROOT).as_posix()}")
        return 0
    if REFERENCE.is_file() and REFERENCE.read_text(encoding="utf-8") == text:
        print("CLI reference OK")
        return 0
    print("CLI reference is stale: python tools/gen_cli_reference.py --write")
    return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
