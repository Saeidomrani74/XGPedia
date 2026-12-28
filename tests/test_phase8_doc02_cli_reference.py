"""DOC-02: مرجع CLI باید با پارسر run.py یکی باشد."""
from __future__ import annotations

from tools.gen_cli_reference import REFERENCE, load_parser, render, subcommands


def test_reference_matches_parser():
    assert REFERENCE.read_text(encoding="utf-8") == render(), (
        "python tools/gen_cli_reference.py --write"
    )


def test_every_subcommand_is_wired_and_documented():
    text = REFERENCE.read_text(encoding="utf-8")
    commands = subcommands(load_parser())
    assert commands
    for name, help_text, sub in commands:
        assert help_text, name
        assert callable(sub.get_default("func")), name
        assert f"## `{name}`" in text
    assert text.count("\n## `") == len(commands)


def test_new_argument_makes_reference_stale(monkeypatch):
    parser = load_parser()
    subcommands(parser)[0][2].add_argument("--drift", help="x")
    monkeypatch.setattr("tools.gen_cli_reference.load_parser", lambda: parser)
    assert render() != REFERENCE.read_text(encoding="utf-8")
