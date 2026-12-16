"""PLAN-TRAP-PURE.md: the trap-chain purity gate.

``core/traps.py``'s trap chain is the tree's SECOND effect-yielding
producer (the protocol PLAN-MHITM-PURE.md gave ``core/mhitm``):
``check_traps`` / ``mintrap`` / ``_trigger_trap`` and every
``TRAP_EFFECTS`` entry are GENERATORS that yield intent batches (the
driver ``core.rules.run_effects`` pumps each batch through
``process_events``) and never write.

This module is the enforcement, an AST scan of the PRODUCER functions.
Unlike the mhitm gate (a whole-module scan) the scan is restricted to
the producers: ``core/traps.py`` also owns the module's data tables
(``TRAP_TTYPS`` / ``TRAP_NAMES`` / ``TRAP_EFFECTS``) and the writer
helpers a beam and the driver's appliers still call (``delfloortrap`` /
``mons_see_trap`` / ``burn_web``), so a whole-file scan would trip over
the module's own legitimate surface.

The gate checks:

  - every producer is a generator function;
  - no producer assigns a Monster field (``mon.meating = 5`` was the
    old shape) or a Trap field (``trap.triggered`` / ``trap.seen`` /
    ``trap.trap_type`` -- the flag writes are the intents now);
  - no producer calls a mutation choke point (``apply_damage`` /
    ``apply_stuck`` / ``put_to_sleep`` / ``teleport_to_floor`` /
    ``burnarmor`` / ``mon_learns_traps`` / ``mons_see_trap`` /
    ``delfloortrap`` / ``process_events`` / ``run_effects``);
  - the call sites in monmove / dogmove / step DRIVE the producers
    with ``core.rules.run_effects`` (a bare call would leave an
    undriven generator object and the reaction reads would go stale).

The generator's return value is None: a caller that needs an outcome
reads the applied world (``mon.alive`` / ``is_stuck(mon)``), which is
the reaction the driver exists for (``monmove.mmove``'s trapped head).
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import pathlib

from core.traps import TRAP_EFFECTS
from core.types import Monster, Trap

ROOT = pathlib.Path(__file__).resolve().parent.parent
TRAPS = ROOT / "core" / "traps.py"

MONSTER_FIELDS = {f.name for f in dataclasses.fields(Monster)}
TRAP_FIELDS = {f.name for f in dataclasses.fields(Trap)}

# the trap-chain producers (the generators this wave converted)
PRODUCERS = {
    "_pit_effect",
    "_spiked_pit_effect",
    "_fire_trap_effect",
    "_ranged_trap_effect",
    "_sleeping_gas_effect",
    "_teleport_effect",
    "_trapdoor_effect",
    "_web_effect",
    "_boulder_effect",
    "_explode_generic",
    "_trigger_trap",
    "check_traps",
    "mintrap",
}

FORBIDDEN_CALLS = {
    "apply_damage",
    "apply_stuck",
    "put_to_sleep",
    "teleport_to_floor",
    "burnarmor",
    "mon_learns_traps",
    "mons_see_trap",
    "delfloortrap",
    "process_events",
    "run_effects",
}

# the files that drive the trap chain: every check_traps / mintrap call
# in them must be wrapped in run_effects (...)
DRIVERS = ("monmove.py", "dogmove.py", "step.py")


def _tree(path: pathlib.Path) -> ast.Module:
    return ast.parse(path.read_text())


def _producer_defs(tree: ast.Module):
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name in PRODUCERS
    }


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
    defs = _producer_defs(_tree(TRAPS))
    missing = PRODUCERS - set(defs)
    assert not missing, f"the trap-chain producers are gone: {sorted(missing)}"
    plain = [name for name in sorted(PRODUCERS) if not _is_generator_def(defs[name])]
    assert not plain, f"core/traps.py producers that are not generators: {plain}"


def _is_generator_def(node: ast.FunctionDef) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, (ast.Yield, ast.YieldFrom)):
            return True
    return False


def test_the_registry_entries_return_generators():
    """Every TRAP_EFFECTS entry returns a generator (the registry is the
    dispatch the producers ``yield from``).  Calling a generator function
    (or the arrow/dart lambdas that wrap one) runs no body, so a bare
    dummy call is safe and only inspects the return type."""
    bad = []
    for trap_type, effect in TRAP_EFFECTS.items():
        gen = effect(
            None, Trap(id="t_0", trap_type=trap_type, pos=(0, 0)), "player", None
        )
        if not inspect.isgenerator(gen):
            bad.append(trap_type.name)
        else:
            gen.close()
    assert not bad, f"TRAP_EFFECTS entries that are not effect-yielding: {bad}"


def test_no_producer_writes_a_monster_or_trap_field():
    """The in-place writes the old effects made (``mon.meating = 5``,
    ``trap.triggered = True``, ``trap.trap_type = PIT``,
    ``trap.seen = True``) must all be intents now."""
    bad = []
    for name, defn in _producer_defs(_tree(TRAPS)).items():
        for line, attr in _assigned_attributes(defn):
            if attr in MONSTER_FIELDS:
                bad.append((name, line, "Monster." + attr))
            if attr in TRAP_FIELDS:
                bad.append((name, line, "Trap." + attr))
    assert not bad, f"core/traps.py producers write state: {bad}"


def test_no_producer_calls_a_mutation_choke_point():
    """The choke points (and the knowledge / trap-deletion writers) are
    the appliers' or the driver's now -- a producer yields the intent."""
    bad = []
    for name, defn in _producer_defs(_tree(TRAPS)).items():
        hits = sorted(_called_names(defn) & FORBIDDEN_CALLS)
        if hits:
            bad.append((name, hits))
    assert not bad, f"core/traps.py producers call mutators: {bad}"


def test_the_call_sites_drive_the_producers_with_run_effects():
    """The other half of the protocol: every ``check_traps`` / ``mintrap``
    call is the argument of a ``run_effects(...)`` call (a bare call would
    leave an undriven generator and the caller's ``mon.alive`` /
    ``is_stuck`` read would see stale state)."""
    for filename in DRIVERS:
        tree = _tree(ROOT / "core" / filename)
        parent = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parent[child] = node
        driven = 0
        bare = []
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in ("check_traps", "mintrap")
            ):
                outer = parent.get(node)
                if (
                    isinstance(outer, ast.Call)
                    and isinstance(outer.func, ast.Name)
                    and outer.func.id == "run_effects"
                ):
                    driven += 1
                else:
                    bare.append(node.lineno)
        assert not bare, f"core/{filename} calls the trap chain bare: {bare}"
        assert driven >= 1, f"core/{filename} no longer drives the trap chain"
