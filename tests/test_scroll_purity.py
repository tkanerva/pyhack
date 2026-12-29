"""PLAN-EXPLODE-PURE.md: the scroll explosion loops' purity gate.

``core/scrolls.py``'s scroll explosion loops are the tree's FOURTH
effect-yielding producer family (the protocol PLAN-MHITM-PURE.md gave
``core/mhitm``, PLAN-TRAP-PURE.md ``core/traps`` and PLAN-ZAP-PURE.md
``core/zap``): ``_seffect_fire`` / ``explode_fire`` /
``explode_monster`` / ``mon_explodes`` / ``monster_death_effects`` are
GENERATORS that yield intent batches (the driver ``core.rules.
run_effects`` pumps each batch through ``process_events``) and never
write.

Like the traps / zap gates the scan is restricted to the PRODUCERS:
``core/scrolls.py`` also owns the read.c effect table, the pure
decision helpers (``_resists_magic_blast`` / the intent builders) and
the list-returning entry point (``read_scroll``, C's doread) that
DRIVES the producers with ``run_effects``.

The gate checks:

  - every producer is a generator function;
  - no producer assigns a Monster or Item field (the scroll's
    consumption ``useupall`` lives in the entry-point contract -- it
    stays inside the producer as the standing item-movement exception,
    so it is NOT in the forbidden-call set);
  - no producer calls a mutation choke point or a writer the appliers
    own (``process_events`` / ``run_effects`` / ``apply_damage`` /
    ``teleport_to_floor`` / ``burnarmor`` / ``monstseesu`` /
    ``monstunseesu``);
  - the call sites (``read_scroll``'s fire arm, ``rules.apply_damage``'
    death hook) DRIVE the producers with ``run_effects`` (a bare call
    would leave an undriven generator and the stream would never be
    applied).

The generator RETURN value: ``monster_death_effects`` RETURNS C's
corpse_chance answer (the AT_BOOM mattk or None); the rest return
nothing (a caller that needs an outcome reads the applied world -- the
protocol's rule).
"""

from __future__ import annotations

import ast
import dataclasses
import pathlib

from core.types import Item, Monster

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCROLLS = ROOT / "core" / "scrolls.py"
RULES = ROOT / "core" / "rules.py"

MONSTER_FIELDS = {f.name for f in dataclasses.fields(Monster)}
ITEM_FIELDS = {f.name for f in dataclasses.fields(Item)}

# the scroll-explosion producers (the generators this wave converted)
PRODUCERS = {
    "_seffect_fire",
    "explode_fire",
    "explode_monster",
    "mon_explodes",
    "monster_death_effects",
}

FORBIDDEN_CALLS = {
    "process_events",
    "run_effects",
    "apply_damage",
    "teleport_to_floor",
    "burnarmor",
    "monstseesu",
    "monstunseesu",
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
    defs = _producer_defs(_tree(SCROLLS))
    missing = PRODUCERS - set(defs)
    assert not missing, f"the explode producers are gone: {sorted(missing)}"
    plain = [name for name in sorted(PRODUCERS) if not _is_generator_def(defs[name])]
    assert not plain, f"core/scrolls.py producers that are not generators: {plain}"


def test_no_producer_writes_a_monster_or_item_field():
    """The in-place writes the old shapes made must all be intents now
    (the inline ``monstseesu`` / ``burnarmor`` calls of the fire arms
    are the writers this wave turned)."""
    bad = []
    for name, defn in _producer_defs(_tree(SCROLLS)).items():
        for line, attr in _assigned_attributes(defn):
            if attr in MONSTER_FIELDS:
                bad.append((name, line, "Monster." + attr))
            if attr in ITEM_FIELDS:
                bad.append((name, line, "Item." + attr))
    assert not bad, f"core/scrolls.py producers write state: {bad}"


def test_no_producer_calls_a_mutation_choke_point():
    """The choke points and the writers the appliers own belong to
    ``core.rules`` now -- a producer yields the intent instead."""
    bad = []
    for name, defn in _producer_defs(_tree(SCROLLS)).items():
        hits = sorted(_called_names(defn) & FORBIDDEN_CALLS)
        if hits:
            bad.append((name, hits))
    assert not bad, f"core/scrolls.py producers call mutators: {bad}"


def _def_named(tree: ast.Module, name: str) -> ast.FunctionDef:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    raise AssertionError(f"{name} is gone")


def test_read_scroll_drives_the_fire_effect():
    """The entry-point half: the SCR_FIRE arm drives ``_seffect_fire``
    with ``run_effects`` (a bare call would leave an undriven
    generator and the tower of flame would never apply).  PLAN-ITEMS
    phase E moved the arm into ``seffects`` (the dispatch table);
    ``doread`` is the entry point and delegates to it."""
    tree = _tree(SCROLLS)
    fn = _def_named(tree, "seffects")
    # doread (the entry point; read_scroll is its alias) delegates
    # to seffects rather than carrying the ladder itself
    doread_fn = _def_named(tree, "doread")
    assert "seffects" in _called_names(doread_fn)
    driven = 0
    bare = []
    for sub in ast.walk(fn):
        if (
            isinstance(sub, ast.Call)
            and isinstance(sub.func, ast.Name)
            and sub.func.id == "_seffect_fire"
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
    assert not bare, f"seffects calls _seffect_fire bare: {bare}"
    assert driven >= 1, "seffects no longer drives the fire effect"


def test_apply_damage_drives_the_death_hook():
    """The other entry point: ``rules.apply_damage``'s death hook
    drives ``monster_death_effects`` with ``run_effects`` (the spore
    chain: a spore killed by another blast applies its own boom
    through the same driver -- a bare ``events +=`` would leak the
    generator's list-on-list into the stream)."""
    tree = _tree(RULES)
    fn = _def_named(tree, "apply_damage")
    driven = 0
    bare = []
    for sub in ast.walk(fn):
        if (
            isinstance(sub, ast.Call)
            and isinstance(sub.func, ast.Name)
            and sub.func.id == "monster_death_effects"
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
    assert not bare, f"apply_damage calls the death hook bare: {bare}"
    assert driven >= 1, "apply_damage no longer drives the death hook"
