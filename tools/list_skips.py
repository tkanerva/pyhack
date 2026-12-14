#!/usr/bin/env python3
"""List the port's deferred branches: the ``SKIP:`` markers.

ARCHITECTURE.md's "The skip ledger" section defines the marker::

    SKIP: <c file> <span> — needs <machinery> — <what is deferred>

It is written as a comment beside the deferred branch, or as a line in
the module / function docstring when the branch has no code site of
its own.  This tool is the mechanical-retrieval half: it collects every
marker in the tree, parses it, and prints the rows (or, with
``--check``, fails on a malformed one).

Why it exists: a ``named skip`` written in prose is found only by
somebody who remembers to look.  A marker is greppable, table-able,
and -- with ``--by-need`` -- answers "what lands the day <machinery>
lands?" in one command.  The rule that keeps it honest: **when the
machinery a marker names lands in a wave, that marker is the wave's
work** (the branch is closed and the marker deleted in that commit).

Usage::

    python tools/list_skips.py                # the table, one row per marker
    python tools/list_skips.py --by-need      # grouped by the machinery
    python tools/list_skips.py --need poly    # only the markers waiting on poly
    python tools/list_skips.py --check        # exit 1 on a malformed marker
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence

# The directories the ledger lives in.  tests/ is excluded on purpose: a
# test that quotes a marker must not become one.
SCAN_DIRS = ("core", "ui")
SCAN_FILES = ("main.py",)

# The marker grammar.  The separators accept the em dash the convention
# uses as well as the ASCII " -- " a plain-text editor produces, and the
# span is "N" or "N-M".
SEP = r"(?:\u2014|--|-)"
MARKER_RE = re.compile(
    r"SKIP:\s*(?P<cfile>[A-Za-z0-9_]+\.c)\s+"
    r"(?P<span>[0-9]+(?:\s*[-\u2013]\s*[0-9]+)?)"
    r"\s*" + SEP + r"\s*needs\s+(?P<need>[A-Za-z0-9_][A-Za-z0-9_.+-]*)"
    r"\s*" + SEP + r"\s*(?P<note>\S.*)$"
)

# Any line that LOOKS like a marker, for the --check complaint: a line
# STARTING with the token (after an optional comment marker) but not
# the grammar is a malformed marker, not prose.  A sentence that merely
# mentions the word is not one.
MAYBE_RE = re.compile(r"^\s*(?:#\s*)?SKIP:")


@dataclass(frozen=True)
class Skip:
    """One parsed marker."""

    path: str  # repo-relative, e.g. core/monmove.py
    line: int  # 1-based
    cfile: str  # e.g. monmove.c
    span: str  # "1853-1854" (normalised to an ASCII hyphen)
    need: str  # the machinery it waits for
    note: str


def scan_files(root: Path) -> List[Path]:
    """Every Python file the ledger covers, sorted."""
    out: List[Path] = []
    for name in SCAN_DIRS:
        base = root / name
        if base.is_dir():
            out.extend(sorted(base.rglob("*.py")))
    for name in SCAN_FILES:
        path = root / name
        if path.is_file():
            out.append(path)
    return [p for p in out if "__pycache__" not in p.parts]


def iter_markers(root: Path) -> "tuple[List[Skip], List[str]]":
    """Every parsed marker, and every marker-shaped line that did not
    parse (``path:line: text``)."""
    skips: List[Skip] = []
    bad: List[str] = []
    for path in scan_files(root):
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.split("\n"), start=1):
            if not MAYBE_RE.search(line):
                continue
            match = MARKER_RE.search(line.rstrip())
            if match is None:
                bad.append("{}:{}: {}".format(rel, lineno, line.strip()))
                continue
            span = re.sub(r"\s*[-\u2013]\s*", "-", match.group("span"))
            skips.append(
                Skip(
                    path=rel,
                    line=lineno,
                    cfile=match.group("cfile"),
                    span=span,
                    need=match.group("need"),
                    note=match.group("note").strip(),
                )
            )
    return skips, bad


def render_table(skips: Sequence[Skip]) -> str:
    """The flat table: one row per marker, the file:line first so an
    editor can jump to it."""
    if not skips:
        return "(no SKIP: markers)"
    width = max(len(s.path) for s in skips) + 6
    width = min(width, 40)
    out: List[str] = []
    out.append(
        "{:<{w}} {:<16} {:<14} {}".format(
            "where", "c span", "needs", "what is deferred", w=width
        )
    )
    out.append(
        "{:<{w}} {:<16} {:<14} {}".format("-" * 5, "-" * 6, "-" * 5, "-" * 20, w=width)
    )
    for s in skips:
        out.append(
            "{:<{w}} {:<16} {:<14} {}".format(
                "{}:{}".format(s.path, s.line),
                "{} {}".format(s.cfile, s.span),
                s.need,
                s.note,
                w=width,
            )
        )
    return "\n".join(out)


def render_by_need(skips: Sequence[Skip]) -> str:
    """Grouped by the machinery waited for -- the "what unblocks
    together" view."""
    groups: Dict[str, List[Skip]] = {}
    for s in skips:
        groups.setdefault(s.need, []).append(s)
    out: List[str] = []
    for need in sorted(groups, key=lambda n: (-len(groups[n]), n)):
        rows = groups[need]
        out.append("{} ({}):".format(need, len(rows)))
        for s in rows:
            out.append(
                "    {}:{}  {} {}  -- {}".format(
                    s.path, s.line, s.cfile, s.span, s.note
                )
            )
        out.append("")
    return "\n".join(out).rstrip() or "(no SKIP: markers)"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--root", default=None, help="repo root (default: the parent of tools/)"
    )
    parser.add_argument(
        "--by-need",
        action="store_true",
        help="group the rows by the machinery waited for",
    )
    parser.add_argument(
        "--need", default=None, help="only the markers waiting on this machinery"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if any marker-shaped line is malformed",
    )
    args = parser.parse_args(argv)

    root = (
        Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    )
    skips, bad = iter_markers(root)

    if args.need is not None:
        skips = [s for s in skips if s.need == args.need]

    if args.check:
        if bad:
            for line in bad:
                print("malformed SKIP marker: {}".format(line), file=sys.stderr)
            print(
                "{} malformed, {} parsed".format(len(bad), len(skips)), file=sys.stderr
            )
            return 1
        print("{} SKIP markers, all well-formed".format(len(skips)))
        return 0

    if args.by_need:
        print(render_by_need(skips))
    else:
        print(render_table(skips))
    if bad and args.need is None:
        print(
            "\n{} malformed SKIP marker(s) -- run --check".format(len(bad)),
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
