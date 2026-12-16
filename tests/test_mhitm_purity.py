"""PLAN-MHITM-PURE.md phase 5: the mhitm purity gate.

``core/mhitm.py`` is the tree's one effect-yielding producer: it may
READ the world and YIELD intent batches (``core.rules.run_effects``
pumps them through ``process_events``), but it must WRITE nothing.
This module is the enforcement, an AST scan of the source:

  - no assignment to a Monster dataclass field (the natural shape of an
    in-place write: the old ``mdef.sleeping = 0``);
  - no call to a mutation choke point (``apply_damage`` /
    ``apply_monstone`` / ``monstone`` / ``apply_erode_armor`` /
    ``erode_armor`` / ``apply_wield`` / ``mon_wield_item`` /
    ``process_events`` / ``run_effects`` / the slot writers
    ``setuwep`` / ``setworn``);
  - no module-level mutable global (the old ``_mdamagem_events``
    collector the plan's phase 0 deleted).

Phase 4 (the ranged arms) LANDED: ``breamm`` / ``spitmm``
(``core.mthrowu``) are effect-yielding generators too, so ``mattackm``
delegates to them with ``yield from`` instead of calling a producer
that mutates inside its own body.  The gate checks that delegation is
still the shape (a plain call would be the old mutating arm) and that
the two producers really are generator functions.
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import pathlib

from core.types import Monster

MHITM = pathlib.Path(__file__).resolve().parent.parent / "core" / "mhitm.py"

MONSTER_FIELDS = {f.name for f in dataclasses.fields(Monster)}

FORBIDDEN_CALLS = {
    "apply_damage",
    "apply_monstone",
    "monstone",
    "apply_erode_armor",
    "erode_armor",
    "apply_wield",
    "mon_wield_item",
    "process_events",
    "run_effects",
    "setuwep",
    "setworn",
}

# PLAN-MHITM-PURE.md phase 4 (the ranged arms): the two mthrowu
# producers mattackm delegates to with ``yield from`` now.
RANGED_ARMS = {"breamm", "spitmm"}


def _tree() -> ast.Module:
    return ast.parse(MHITM.read_text())


def _assigned_attributes(tree: ast.Module):
    """Every ``x.attr = ...`` / ``x.attr += ...`` target in the tree."""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
            targets = [node.target]
        else:
            continue
        for target in targets:
            elements = getattr(target, "elts", [target])
            for elt in elements:
                if isinstance(elt, ast.Attribute):
                    out.append((elt.lineno, elt.attr))
    return out


def _called_names(tree: ast.Module):
    """Every plain or attribute call's callee name in the tree."""
    called = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            if isinstance(fn, ast.Name):
                called.add(fn.id)
            elif isinstance(fn, ast.Attribute):
                called.add(fn.attr)
    return called


def test_no_monster_field_is_written_in_mhitm():
    """The in-place writes the plan lists (``mdef.sleeping = 0``,
    ``mdef.mundetected = False``, ``mdef.stuck = 0``, the ``pos``
    swap ...) must all be intents now: an assignment whose attribute is
    a Monster field is a red test."""
    bad = [
        (line, attr)
        for line, attr in _assigned_attributes(_tree())
        if attr in MONSTER_FIELDS
    ]
    assert not bad, f"core/mhitm.py writes a Monster field: {bad}"


def test_no_mutation_choke_point_is_called_in_mhitm():
    """The choke points (and the slot writers) belong to
    ``core.rules``' appliers now -- mhitm yields the intent instead."""
    called = _called_names(_tree())
    bad = sorted(called & FORBIDDEN_CALLS)
    assert not bad, f"core/mhitm.py calls a mutator: {bad}"


def test_mhitm_has_no_module_level_mutable_globals():
    """The old ``_mdamagem_events`` collector was the module's one
    global side channel (phase 0 deleted it): a module-level list /
    dict / set literal is a red test (``__all__`` alone is allowed)."""
    bad = []
    for node in _tree().body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign):
            targets, value = [node.target], node.value
        else:
            continue
        if not isinstance(
            value,
            (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp),
        ):
            continue
        names = [t.id for t in targets if isinstance(t, ast.Name)]
        if names == ["__all__"]:
            continue
        bad.append((node.lineno, names))
    assert not bad, f"core/mhitm.py has a mutable module global: {bad}"


def test_the_ranged_arms_are_delegated_with_yield_from():
    """The phase-4 names are producers mattackm yields from (the
    effect-yielding producer protocol); a plain call would be the old
    mutating arm shape."""
    delegated = set()
    for node in ast.walk(_tree()):
        if (
            isinstance(node, ast.YieldFrom)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
        ):
            delegated.add(node.value.func.id)
    assert RANGED_ARMS <= delegated, (
        "core/mhitm.py no longer delegates the ranged arms with "
        "'yield from' -- the phase-4 producer protocol changed"
    )


def test_the_ranged_arm_producers_are_generators():
    """The other half of the gate: the two mthrowu names really are
    generator functions (an effect-yielding producer), not plain
    producers that mutate inside."""
    from core.mthrowu import breamm, spitmm

    assert inspect.isgeneratorfunction(breamm)
    assert inspect.isgeneratorfunction(spitmm)
