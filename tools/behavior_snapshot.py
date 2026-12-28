"""برداشت و مقایسهٔ رفتار بیرونی پروژه پیش و پس از refactor (فاز ۳).

    python tools/behavior_snapshot.py capture <out_dir>
    python tools/behavior_snapshot.py compare <dir_a> <dir_b>

سه خروجی ساخته می‌شود:
  cli.json  — ساختار parser دستور run.py (زیردستورها، optionها، پیش‌فرض‌ها، متن help)
  api.json  — نام‌ها و امضاهای سطح ماژول در src.xgpedia (نام re-export شده هم دیده می‌شود)
  html/     — HTML کارت‌های مرجع (design masters)

هر دو طرف مقایسه باید روی یک سیستم و در یک روز برداشت شوند.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import inspect
import json
import os
import pkgutil
import re
import sys
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORMATS = ("4:5", "9:16")
_ADDRESS_RE = re.compile(r" at 0x[0-9A-Fa-f]+")


def _stable(value: object) -> str:
    return _ADDRESS_RE.sub("", repr(value)).replace(str(ROOT), "<ROOT>")


def _write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def _dump_parser(parser: argparse.ArgumentParser) -> dict:
    out: dict = {"description": parser.description, "epilog": parser.epilog, "options": [], "subcommands": {}}
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            helps = {c.dest: c.help for c in action._choices_actions}
            for name, sub in action.choices.items():
                out["subcommands"][name] = {"help": helps.get(name), **_dump_parser(sub)}
            continue
        out["options"].append({
            "flags": list(action.option_strings),
            "dest": action.dest,
            "action": type(action).__name__,
            "default": _stable(action.default),
            "choices": _stable(list(action.choices)) if action.choices else None,
            "required": action.required,
            "nargs": _stable(action.nargs),
            "type": getattr(action.type, "__name__", None),
            "help": action.help,
        })
    return out


def capture_cli() -> dict:
    spec = importlib.util.spec_from_file_location("xgpedia_run_cli", ROOT / "run.py")
    run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run)

    class _Captured(Exception):
        pass

    def _grab(self, *args, **kwargs):
        raise _Captured(self)

    original = argparse.ArgumentParser.parse_args
    argparse.ArgumentParser.parse_args = _grab
    try:
        run.main([])
    except _Captured as exc:
        return _dump_parser(exc.args[0])
    finally:
        argparse.ArgumentParser.parse_args = original
    raise RuntimeError("run.main() did not call parse_args")


def capture_api() -> dict:
    # telegram_bot اول import می‌شود تا ترتیب ثبت handlerها مانند اجرای واقعی باشد
    importlib.import_module("src.xgpedia.publishers.telegram_bot")
    package = importlib.import_module("src.xgpedia")
    names = sorted(m.name for m in pkgutil.walk_packages(package.__path__, "src.xgpedia."))
    out: dict = {}
    for mod_name in names:
        module = importlib.import_module(mod_name)
        members: dict[str, str] = {}
        for name, obj in vars(module).items():
            if name.startswith("__") or inspect.ismodule(obj):
                continue
            if inspect.isfunction(obj) or inspect.isclass(obj):
                if not str(getattr(obj, "__module__", "")).startswith("src.xgpedia"):
                    continue
                try:
                    sig = _stable(inspect.signature(obj))
                except (TypeError, ValueError):
                    sig = "?"
                members[name] = ("class " if inspect.isclass(obj) else "def ") + sig
            else:
                members[name] = "value"
        out[mod_name] = members
    return out


def isolate_badge_cache(scratch: Path) -> None:
    """برداشت HTML روی کپی کش نشان کار می‌کند تا چیزی در درخت پروژه ساخته یا عوض نشود."""
    from src.xgpedia.providers import dynamic_crests, pl_badges_free, ucl_badges_free

    for module in (dynamic_crests, pl_badges_free, ucl_badges_free):
        source = module.BADGE_CACHE_DIR
        target = scratch / source.name
        if source.is_dir():
            shutil.copytree(source, target, dirs_exist_ok=True)
        module.BADGE_CACHE_DIR = target


def capture_html(out_dir: Path) -> None:
    from tools.export_design_masters import export_design_masters

    export_design_masters(out_dir=out_dir, formats=list(FORMATS))


def capture(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="xgp_snapshot_", ignore_cleanup_errors=True) as tmp:
        os.environ["DATABASE_PATH"] = str(Path(tmp) / "snapshot.sqlite")
        _write_json(out_dir / "cli.json", capture_cli())
        _write_json(out_dir / "api.json", capture_api())
        isolate_badge_cache(Path(tmp))
        capture_html(out_dir / "html")


def compare(left: Path, right: Path) -> int:
    def files(base: Path) -> dict[str, Path]:
        return {p.relative_to(base).as_posix(): p for p in base.rglob("*") if p.is_file()}

    a, b = files(left), files(right)
    problems = [f"only in {left.name}: {n}" for n in sorted(a.keys() - b.keys())]
    problems += [f"only in {right.name}: {n}" for n in sorted(b.keys() - a.keys())]
    for name in sorted(a.keys() & b.keys()):
        if a[name].read_bytes() == b[name].read_bytes():
            continue
        problems.append(f"changed: {name}")
        if name == "api.json":
            old, new = (json.loads(p.read_text(encoding="utf-8")) for p in (a[name], b[name]))
            for mod in sorted(old.keys() | new.keys()):
                x, y = old.get(mod, {}), new.get(mod, {})
                for member in sorted(x.keys() | y.keys()):
                    if x.get(member) != y.get(member):
                        problems.append(f"  {mod}.{member}: {x.get(member)} -> {y.get(member)}")
    print("\n".join(problems) if problems else f"identical ({len(a)} files)")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Capture/compare XGPedia observable behaviour")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("capture").add_argument("out", type=Path)
    cmp_parser = sub.add_parser("compare")
    cmp_parser.add_argument("left", type=Path)
    cmp_parser.add_argument("right", type=Path)
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # کنسول ویندوز
    if args.cmd == "compare":
        return compare(args.left, args.right)
    sys.path.insert(0, str(ROOT))
    capture(args.out.resolve())
    print(f"captured -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
