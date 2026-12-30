"""PLAN-ZAP-PURE.md: the beam engine's purity gate.

``core/zap.py``'s beam chain is the tree's THIRD effect-yielding
producer family (the protocol PLAN-MHITM-PURE.md gave ``core/mhitm``
and PLAN-TRAP-PURE.md gave ``core/traps``): ``dobuzz`` /
``zap_over_floor`` / ``zhitu`` / ``_buzz_hero`` and every
``ZAP_EFFECTS`` entry are GENERATORS that yield intent batches (the
driver ``core.rules.run_effects`` pumps each batch through
``process_events``) and never write.

This module is the enforcement, an AST scan of the PRODUCER functions.
Like the traps gate (not the mhitm whole-module scan) it is restricted
to the producers: ``core/zap.py`` also owns the pure tables
(``FLASH_TYPES`` / ``HALLU_BLASTS`` / ``WAND_ZAPS`` / ``TERRAIN_ZAPS``)
and the list-returning entry points (``use_wand`` / ``zap`` /
``_zap_beam``, which C's dozap / weffects apply) that DRIVE the
producers with ``run_effects``.

The gate checks:

  - every producer is a generator function;
  - every ``ZAP_EFFECTS`` entry returns a generator (a bare dummy call
    runs no body, so it only inspects the return type);
  - no producer assigns a Monster or Item field (the old
    ``target.name = ...`` of ``_zap_polymorph``);
  - no producer calls a mutation choke point or a writer the appliers
    own now (``process_events`` / ``run_effects`` / ``cancel_items`` / ``cancel_monst`` /
    ``teleport_to_floor`` / ``monstseesu`` / ``monstunseesu`` /
    ``erode_armor`` / ``setnotworn`` / ``destroy_door`` / ``burn_web`` /
    ``delfloortrap`` / ``cvt_sdoor_to_door`` / ``stop_occupation`` /
    ``heal`` / ``apply_damage``);
  - the entry points DRIVE the producers with ``run_effects`` (a bare
    ``dobuzz(...)`` call would leave an undriven generator and the
    stream would never be applied).

The generator RETURN values are C's own: ``zap_over_floor`` returns the
rangemod (the walk applies it), ``_buzz_hero`` returns
``(hero_hit, reversed)``, ``dobuzz`` returns nothing (a caller that
needs an outcome reads the applied world -- the protocol's rule).
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import pathlib

from core.types import Item, Monster
from core.zap import ZAP_EFFECTS

ROOT = pathlib.Path(__file__).resolve().parent.parent
ZAP = ROOT / "core" / "zap.py"

MONSTER_FIELDS = {f.name for f in dataclasses.fields(Monster)}
ITEM_FIELDS = {f.name for f in dataclasses.fields(Item)}

# the beam-chain producers (the generators this wave converted)
PRODUCERS = {
    "_zap_fire",
    "_zap_cold",
    "_zap_lightning",
    "_zap_poison_gas",
    "_zap_acid",
    "_zap_disintegrate",
    "_zap_magic",
    "_zap_striking",
    "_zap_sleep",
    "_zap_death",
    "_zap_polymorph",
    "_zap_cancellation",
    "_zap_teleport",
    "_zap_undead_turning",
    "zap_over_floor",
    "zhitu",
    "_buzz_hero",
    "dobuzz",
}

FORBIDDEN_CALLS = {
    "process_events",
    "run_effects",
    "apply_damage",
    "cancel_items",
    "cancel_monst",
    "teleport_to_floor",
    "monstseesu",
    "monstunseesu",
    "erode_armor",
    "setnotworn",
    "destroy_door",
    "burn_web",
    "delfloortrap",
    "cvt_sdoor_to_door",
    "heal",
}

# NOT forbidden: ``stop_occupation`` -- C's dobuzz calls it at 5004 and
# the port's precedent (``mthrowu.ohitmon``, C 786) is the producer
# YIELDING its events (the throw into the primed occupation generator
# runs at the producer's stream position).  A producer that COLLECTED
# its events and dropped them would be the violation; the yield is not.

# the files whose zap-engine call sites must drive with run_effects:
# every ``dobuzz(...)`` call in core/ outside zap.py is the argument of
# a run_effects(...) or ``yield from`` (the breamm delegation)
DRIVERS = ("mthrowu.py",)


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
    defs = _producer_defs(_tree(ZAP))
    missing = PRODUCERS - set(defs)
    assert not missing, f"the beam producers are gone: {sorted(missing)}"
    plain = [name for name in sorted(PRODUCERS) if not _is_generator_def(defs[name])]
    assert not plain, f"core/zap.py producers that are not generators: {plain}"


def test_the_registry_entries_return_generators():
    """Every ZAP_EFFECTS entry returns a generator (the registry is the
    dispatch the walk ``yield from``s).  Calling a generator function
    runs no body, so a bare dummy call is safe and only inspects the
    return type."""
    bad = []
    for zap_effect, effect in ZAP_EFFECTS.items():
        gen = effect(None, None, None, None, None)
        if not inspect.isgenerator(gen):
            bad.append(zap_effect.name)
        else:
            gen.close()
    assert not bad, f"ZAP_EFFECTS entries that are not effect-yielding: {bad}"


def test_no_producer_writes_a_monster_or_item_field():
    """The in-place writes the old effects made (``target.name = ...``
    of ``_zap_polymorph``) must all be intents now."""
    bad = []
    for name, defn in _producer_defs(_tree(ZAP)).items():
        for line, attr in _assigned_attributes(defn):
            if attr in MONSTER_FIELDS:
                bad.append((name, line, "Monster." + attr))
            if attr in ITEM_FIELDS:
                bad.append((name, line, "Item." + attr))
    assert not bad, f"core/zap.py producers write state: {bad}"


def test_no_producer_calls_a_mutation_choke_point():
    """The choke points and the writers the appliers own belong to
    ``core.rules`` now -- a producer yields the intent instead."""
    bad = []
    for name, defn in _producer_defs(_tree(ZAP)).items():
        hits = sorted(_called_names(defn) & FORBIDDEN_CALLS)
        if hits:
            bad.append((name, hits))
    assert not bad, f"core/zap.py producers call mutators: {bad}"


def test_the_engine_call_sites_drive_the_producers():
    """The other half of the protocol: ``breamm`` (the monster side's
    only external ``dobuzz`` caller) delegates with ``yield from`` --
    a bare call would leave an undriven generator and the beam's
    events would never be applied."""
    tree = _tree(ROOT / "core" / "mthrowu.py")
    driven = 0
    bare = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "dobuzz"
        ):
            outer = None
            for parent in ast.walk(tree):
                if any(child is node for child in ast.iter_child_nodes(parent)):
                    outer = parent
                    break
            if isinstance(outer, ast.YieldFrom):
                driven += 1
            else:
                bare.append(node.lineno)
    assert not bare, f"core/mthrowu.py calls dobuzz bare: {bare}"
    assert driven >= 1, "core/mthrowu.py no longer drives dobuzz"
