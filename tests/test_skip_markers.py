"""The SKIP: ledger stays machine-readable.

ARCHITECTURE.md's "The skip ledger" section defines the marker::

    SKIP: <c file> <span> — needs <machinery> — <what is deferred>

and ``tools/list_skips.py`` is the retriever (``--by-need`` groups by
the machinery waited for, ``--check`` fails on a malformed marker).
These tests are the tripwire: a marker that does not parse is a ledger
row nobody can list.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    """Import tools/list_skips.py by path (tools/ is not a package).

    The module is registered in sys.modules before it runs: the
    ``@dataclass`` decorator looks its own module up there.
    """
    name = "list_skips_tool"
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "tools" / "list_skips.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_every_skip_marker_parses():
    mod = _load()
    skips, bad = mod.iter_markers(ROOT)
    assert bad == [], "malformed SKIP markers: %s" % (bad,)
    assert skips, "the ledger is empty -- has the marker convention moved?"


def test_the_marker_grammar_reads_its_fields():
    mod = _load()
    match = mod.MARKER_RE.search(
        "    # SKIP: monmove.c 1853-1854 — needs swallow — the u.uswallow head"
    )
    assert match is not None
    assert match.group("cfile") == "monmove.c"
    assert match.group("span") == "1853-1854"
    assert match.group("need") == "swallow"
    assert match.group("note") == "the u.uswallow head"


def test_a_marker_without_the_needs_clause_is_malformed():
    mod = _load()
    # the two-dash spelling parses, a missing "needs" does not
    assert (
        mod.MARKER_RE.search("SKIP: zap.c 10-12 -- needs poly -- the arm") is not None
    )
    assert mod.MARKER_RE.search("SKIP: zap.c 10-12 the arm") is None
