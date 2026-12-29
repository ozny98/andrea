#!/usr/bin/env python3
"""Runs andrea for this vault, from Claude Code or Codex opened in the vault folder.

Made by andrea; `refresh` rewrites it. Usage: uv run .andrea/andrea.py [--docling] <command> ...
"""
import subprocess
import sys
from pathlib import Path

VAULT = Path(__file__).resolve().parent.parent
SAVED = Path(TOOLKIT_PATH)


def engine():
    for base in (VAULT.parent.parent, SAVED):  # the usual vaults/<name> place first
        found = base / "engine" / "andrea.py"
        if found.is_file():
            return found
    sys.exit("PROBLEM: the andrea folder was not found. Open the andrea folder and run: "
             f'uv run engine/andrea.py refresh "{VAULT}"')


args, extra = sys.argv[1:], []
if args[:1] == ["--docling"]:
    args, extra = args[1:], ["--with", "docling"]
if args[:1] == ["export"] and ("--format=pdf" in args or
        any(args[i:i + 2] == ["--format", "pdf"] for i in range(len(args)))):
    extra += ["--with", "weasyprint"]
if args and not args[0].startswith("-") and not (
        len(args) > 1 and (Path(args[1]) / ".andrea" / "vault.json").is_file()):
    args.insert(1, str(VAULT))
sys.exit(subprocess.run(["uv", "run", *extra, str(engine()), *args]).returncode)
