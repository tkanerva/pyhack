"""PLAN-APPLY phase 0 pins: the `doapply` dispatcher skeleton
(core/apply.py), the `You.digging` state, and `is_pick_axe`.

Ground truth: C's `doapply` (apply.c 4214-4426).  The head, in C's
order (the verified read, not the plan draft's): the `nohands`
refusal (4220-4223, "aren't able to use or apply tools in your
current form."), the silent `check_capacity` refusal (4224-4225),
then the class ladder -- the lock-tool branch (4286-4290) is LIVE
through `core.lock.pick_lock`, every other class answers C's
default refusal (4417-4418, "Sorry, I don't know how to use that.")
as ECMD_FAIL.  C has NO stung / helpless arms in the head and NO
`u.utool` / `World.digting` field anywhere (the multi-turn dig
state is `svc.context.digging`, include/context.h 31-37).

Draw discipline: every phase-0 path is draw-free, so the pins use
an empty `SeqRng` -- the tripwire for any accidental draw.
"""

from __future__ import annotations

from conftest import SeqRng, equip, make_hero, make_map, make_world
from core import dogmove
from core.apply import doapply, is_pick_axe
from core.commands import ApplyCommand
from core.events import MessageEvent
from core.monst import MONS, PM_NAMES
from core.objects import O
from core.step import step
from core.types import Item, you


def _carried(w, i, otyp: int, pos=(6, 4)) -> Item:
    """A real-OBJECTS-row carried item (the test_apport `_carried`
    shape)."""
    from core.mkobj import coarse_otype
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    it = Item(
        id=f"a_{i}",
        otype=coarse_otype(otyp),
        name=row.name if row.name is not None else f"object {i}",
        otyp=otyp,
        oclass=int(row.oclass),
        pos=pos,
        lev=1,
        dknown=True,
    )
    w.items[it.id] = it
    return it


def _world(hero=None, items=()):
    hero = hero if hero is not None else make_hero(pos=(6, 4))
    w = make_world(map=make_map(width=12, height=8), hero=hero, items=items)
    return w


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _give(w, hero, it: Item) -> Item:
    equip(w, hero, it)
    return it


# ------------------------------------------------------------
# is_pick_axe (apply.c 4413: is_pick(obj) || is_axe(obj))
# ------------------------------------------------------------


def test_is_pick_axe_pick_mattock_axe_true():
    """C 4413: `is_pick(obj) || is_axe(obj)` -- the pick-axe, the
    dwarvish mattock and an axe all answer True at the oclass /
    subtyp boundary."""
    w = _world()
    hero = w.hero
    for otyp in (int(O.PICK_AXE), int(O.DWARVISH_MATTOCK), int(O.AXE)):
        item = _give(w, hero, _carried(w, otyp, otyp))
        assert is_pick_axe(item) is True, otyp


def test_is_pick_axe_non_pick_non_axe_false():
    """A lock-pick (TOOL class, not pick/axe skill), a dagger
    (WEAPON, dagger skill) and a lamp answer False."""
    w = _world()
    hero = w.hero
    for otyp in (int(O.LOCK_PICK), int(O.DAGGER), int(O.OIL_LAMP)):
        item = _give(w, hero, _carried(w, otyp, otyp))
        assert is_pick_axe(item) is False, otyp


# ------------------------------------------------------------
# doapply's head (apply.c 4220-4225)
# ------------------------------------------------------------


def test_doapply_nohands_refusal_is_c_line_and_no_turn():
    """C 4220-4223: a handless form gets "aren't able to use or
    apply tools in your current form." and ECMD_OK (no turn).
    The fixture is a real M1_NOHANDS row (the snake's) -- the
    `nohands` gate reads the row, not a flag."""
    from core.monst_defs import M1_NOHANDS

    snake = MONS[PM_NAMES.index("snake")]
    assert snake is not None and bool(snake.mflags1 & M1_NOHANDS)
    hero = make_hero(pos=(6, 4), mdata=snake, mnum=snake.pmidx)
    w = _world(hero=hero)
    lamp = _give(w, hero, _carried(w, 1, int(O.OIL_LAMP)))
    events, spent = doapply(w, hero.id, lamp.id, 0, 0, SeqRng())
    assert _texts(events) == [
        "You aren't able to use or apply tools in your current form."
    ]
    assert spent is False


def test_doapply_unknown_class_refusal_is_c_line_and_no_turn():
    """C 4417-4418: an unlanded class answers "Sorry, I don't know
    how to use that." as ECMD_FAIL (no turn), draw-free.  (Phase D
    landed the oil lamp, phase E the bell, so the unknown-class
    example is now a wand -- the WAND_CLASS head is still a
    phase-F row.)"""
    w = _world()
    hero = w.hero
    bell = _give(w, hero, _carried(w, 1, int(O.WAN_STRIKING)))
    events, spent = doapply(w, hero.id, bell.id, 0, 0, SeqRng())
    assert _texts(events) == ["Sorry, I don't know how to use that."]
    assert spent is False


def test_doapply_not_carried_is_a_silent_noop():
    """The defensive guard (getobj only answers with a carried
    object): a floor item answers no events and no turn."""
    w = _world()
    hero = w.hero
    lamp = _carried(w, 1, int(O.OIL_LAMP))  # stays on the floor
    assert lamp.carrier is None
    events, spent = doapply(w, hero.id, lamp.id, 0, 0, SeqRng())
    assert events == []
    assert spent is False


# ------------------------------------------------------------
# the lock-tool route (apply.c 4286-4290) through doapply
# ------------------------------------------------------------


def test_doapply_lock_tool_routes_to_pick_lock():
    """C 4286-4290: the lock-tool branch is LIVE -- doapply hands a
    lock-pick to `pick_lock` (the occupation start), spending the
    turn.  The confirm=False shape is C's 'n': a silent no-op, but
    the turn is spent (the house rule)."""
    w = _world()
    hero = w.hero
    pick = _give(w, hero, _carried(w, 1, int(O.LOCK_PICK)))
    events, spent = doapply(w, hero.id, pick.id, 0, 0, SeqRng(), confirm=False)
    assert events == []
    assert spent is True
    assert w.occupation is None  # C's 'n' starts nothing


def test_step_apply_unknown_class_refuses_without_a_turn():
    """The `step` wiring: a non-lock tool reaches `doapply` and
    answers C's refusal line WITHOUT spending a turn (ECMD_FAIL) --
    the world's clock does not advance.  The example is a wand
    (phase E landed the bell)."""
    w = _world()
    hero = w.hero
    bell = _give(w, hero, _carried(w, 1, int(O.WAN_STRIKING)))
    before = w.turn
    events = step(w, ApplyCommand(item_id=bell.id, dx=0, dy=0), SeqRng())
    assert _texts(events) == ["Sorry, I don't know how to use that."]
    assert w.turn == before  # no turn spent on ECMD_FAIL


def test_step_apply_lock_tool_still_routes_to_pick_lock():
    """The lock route must not regress (checklist trap): an
    ApplyCommand with a lock-pick still reaches pick_lock through
    `doapply` (the confirm=False no-op shape spends the turn)."""
    w = _world()
    hero = w.hero
    pick = _give(w, hero, _carried(w, 1, int(O.LOCK_PICK)))
    before = w.turn
    events = step(w, ApplyCommand(item_id=pick.id, dx=0, dy=0, confirm=False), SeqRng())
    assert events == []
    assert w.turn == before + 1  # the turn IS spent on the lock route


# ------------------------------------------------------------
# the digging state (svc.context.digging, context.h 31-37)
# ------------------------------------------------------------


def test_digging_state_round_trips_with_c_defaults():
    """The `You.digging` field files C's dig_info with the C-shaped
    zeroed default: no target, not downward, no effort, no flags --
    and a hand-built write round-trips (phase B's use_pick_axe2
    writes it)."""
    hero = make_hero(pos=(6, 4))
    d = you(hero).digging
    assert (d.pos, d.down, d.effort, d.lastdigtime) == (None, False, 0, 0)
    assert (d.chew, d.warned, d.quiet) == (False, False, False)
    d.pos, d.down, d.effort, d.lastdigtime = (5, 4), True, 3, 42
    d.chew, d.warned, d.quiet = True, True, True
    assert you(hero).digging.pos == (5, 4)
    assert you(hero).digging.down is True
    assert you(hero).digging.effort == 3
    assert you(hero).digging.lastdigtime == 42
    assert (
        you(hero).digging.chew,
        you(hero).digging.warned,
        you(hero).digging.quiet,
    ) == (
        True,
        True,
        True,
    )


# ------------------------------------------------------------
# the dogmove wiring (dogmove.c 86 -- the first is_pick_axe caller)
# ------------------------------------------------------------


def test_dogmove_keep_arm_keeps_exactly_one_digging_tool():
    """C 71-89: the keep arm (C 86: keep this digging tool) now
    answers through `is_pick_axe` -- a non-animal pet that can use
    a pick keeps ONE: a lone pick is not droppable, and with a
    second pick in the pack the keep arm returns the KEPT one
    (the existing test_apport pins re-grounded through the new
    helper; the otyp-literal boundary is the same)."""
    from conftest import make_monster

    ptr = MONS[PM_NAMES.index("dwarf")]
    w = _world()
    dwarf = make_monster(
        kind="dwarf",
        pos=(8, 4),
        name="Dwarf",
        mdata=ptr,
        mnum=ptr.pmidx,
        lev=1,
        hp=8,
        max_hp=8,
        ac=ptr.ac or 10,
        hungrytime=100000,
        mtame=1,
        apport=12,
    )
    w.actors[dwarf.id] = dwarf
    pick = _give(w, dwarf, _carried(w, 1, int(O.PICK_AXE), pos=(8, 4)))
    assert dogmove.droppables(dwarf) is None  # kept, not dropped
    pick2 = _give(w, dwarf, _carried(w, 2, int(O.PICK_AXE), pos=(8, 4)))
    assert dogmove.droppables(dwarf) is pick  # the kept one is returned
    assert pick2 is not pick
