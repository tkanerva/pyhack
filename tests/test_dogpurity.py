"""PLAN-DOG-PURE (the pet-hunger purity wave, Wave 88): the gate for
``core/dogmove.py``'s hunger producers.

``dog_hunger`` / ``dog_starve`` (src/dogmove.c 364-396 / 349-360) are
the tree's LAST effect-yielding L1 producers (the protocol
PLAN-MHITM-PURE.md gave ``core/mhitm``, PLAN-TRAP-PURE.md
``core/traps``, PLAN-ZAP-PURE.md ``core/zap`` and
PLAN-EXPLODE-PURE.md ``core/scrolls``): GENERATORS that yield intent
batches (the driver ``core.rules.run_effects`` pumps each batch through
``process_events`` before the producer resumes) and never write state.
Their intent set: ``EdogEvent`` (the pet's hunger book --
``core.rules.apply_edog``), the reused ``StatusEvent(effect=
"confusion")`` (C's bare ``mconf = 1``) and ``DamageEvent`` (the hp
clamp and the ``mondied`` forced kill).

Like the other purity gates the scan is restricted to the PRODUCERS:
``core/dogmove.py`` also owns ``dog_move`` / ``dog_eat`` /
``dog_invent`` -- the entry points that DRIVE the producers (the
``dog_move`` head) or ride the item-movement channel (``dog_eat``'s
edog clock bookkeeping) -- and those are NOT in the scan.

The gate checks:

  - both producers are generator functions;
  - neither assigns a Monster or Item field (the halving's mhpmax and
    the confusion ride intents now);
  - neither calls a mutation choke point or a writer the appliers own
    (``process_events`` / ``run_effects`` / ``apply_damage`` /
    ``apply_confusion`` / ``stop_occupation``);
  - the call site (``dog_move``'s head) DRIVES ``dog_hunger`` with
    ``run_effects`` (a bare call would leave an undriven generator and
    the halving / kill would never apply).
"""

from __future__ import annotations

import ast
import dataclasses
import pathlib

from core.types import Item, Monster

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOGMOVE = ROOT / "core" / "dogmove.py"

MONSTER_FIELDS = {f.name for f in dataclasses.fields(Monster)}
ITEM_FIELDS = {f.name for f in dataclasses.fields(Item)}

PRODUCERS = {"dog_hunger", "dog_starve"}

FORBIDDEN_CALLS = {
    "process_events",
    "run_effects",
    "apply_damage",
    "apply_confusion",
    "stop_occupation",
}


def _tree(path: pathlib.Path) -> ast.Module:
    return ast.parse(path.read_text())


def _producer_defs(tree: ast.Module):
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name in PRODUCERS
    }


def _is_generator_def(node: ast.FunctionDef) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, (ast.Yield, ast.YieldFrom)):
            return True
    return False


def _assigned_attributes(node: ast.AST):
    """Every ``x.attr = ...`` / ``x.attr += ...`` target inside `node`."""
    out = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Assign):
            targets = sub.targets
        elif isinstance(sub, (ast.AugAssign, ast.AnnAssign)):
            targets = [sub.target]
        else:
            continue
        for target in targets:
            elements = getattr(target, "elts", [target])
            for elt in elements:
                if isinstance(elt, ast.Attribute):
                    out.append((elt.lineno, elt.attr))
    return out


def _called_names(node: ast.AST):
    called = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            fn = sub.func
            if isinstance(fn, ast.Name):
                called.add(fn.id)
            elif isinstance(fn, ast.Attribute):
                called.add(fn.attr)
    return called


def test_every_producer_is_a_generator_function():
    """The protocol's first half: the named producers are generators
    (a plain list-returning function would be the old mutating shape)."""
    defs = _producer_defs(_tree(DOGMOVE))
    missing = PRODUCERS - set(defs)
    assert not missing, f"the hunger producers are gone: {sorted(missing)}"
    plain = [name for name in sorted(PRODUCERS) if not _is_generator_def(defs[name])]
    assert not plain, f"core/dogmove.py producers that are not generators: {plain}"


def test_no_producer_writes_a_monster_or_item_field():
    """The in-place writes the old shapes made must all be intents now
    (``mon.confused`` / ``mon.max_hp`` / ``mon.hp`` / ``ed.hungrytime``
    / ``ed.mhpmax_penalty`` were the five direct writes this wave
    turned)."""
    bad = []
    for name, defn in _producer_defs(_tree(DOGMOVE)).items():
        for line, attr in _assigned_attributes(defn):
            if attr in MONSTER_FIELDS:
                bad.append((name, line, "Monster." + attr))
            if attr in ITEM_FIELDS:
                bad.append((name, line, "Item." + attr))
    assert not bad, f"core/dogmove.py producers write state: {bad}"


def test_no_producer_calls_a_mutation_choke_point():
    """The choke points and the writers the appliers own belong to
    ``core.rules`` now -- a producer yields the intent instead.  The
    inline ``apply_damage`` of the old ``dog_starve`` and the inline
    ``stop_occupation`` of the halving arm are the writers this wave
    turned (stop_occupation's dropped list is the standing named skip;
    the call itself leaves the producer)."""
    bad = []
    for name, defn in _producer_defs(_tree(DOGMOVE)).items():
        hits = sorted(_called_names(defn) & FORBIDDEN_CALLS)
        if hits:
            bad.append((name, hits))
    assert not bad, f"core/dogmove.py producers call mutators: {bad}"


def test_dog_move_drives_the_hunger_producer():
    """The entry-point half: ``dog_move``'s head drives
    ``dog_hunger`` with ``run_effects`` (a bare call would leave an
    undriven generator -- the halving, the clamp and the kill would
    never apply and the alive re-read could never fire)."""
    tree = _tree(DOGMOVE)
    fn = None
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "dog_move":
            fn = node
            break
    assert fn is not None, "dog_move is gone"
    driven = 0
    bare = []
    for sub in ast.walk(fn):
        if (
            isinstance(sub, ast.Call)
            and isinstance(sub.func, ast.Name)
            and sub.func.id == "dog_hunger"
        ):
            outer = None
            for parent in ast.walk(tree):
                if any(child is sub for child in ast.iter_child_nodes(parent)):
                    outer = parent
                    break
            if (
                isinstance(outer, ast.Call)
                and isinstance(outer.func, ast.Name)
                and outer.func.id == "run_effects"
            ):
                driven += 1
            else:
                bare.append(sub.lineno)
    assert not bare, f"dog_move calls dog_hunger bare: {bare}"
    assert driven >= 1, "dog_move no longer drives the hunger producer"
