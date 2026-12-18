"""The monsters' random item pickers (port of src/muse.c).

C provenance (all src/muse.c):

  rnd_defensive_item()   1222-1270
  rnd_offensive_item()   2035-2081
  rnd_misc_item()        2654-2686

Each answers an object type as an ``ObjType`` int (0 = "nothing"), which
the caller hands straight to ``mongets`` -- C's
``(void) mongets(mtmp, rnd_..._item(mtmp))`` idiom at makemon.c 571 (the
m_initweap tail) and 827 / 829 (the m_initinv tail).  The shared gate is
C's: an animal, an exploding monster, a mindless one, a ghost and a kop
get nothing at all.  Each picker draws in C's own order (the draw-order
house rule: the ``rn2(35)`` death-wand roll and the switch's ``rn2(...)``
come in the C sequence, every short-circuited ``rn2`` stays
short-circuited).

Named skips (each is a ledger row at its site):

  - ``noteleport_level(mtmp)`` (1235-1236) -- the retry gate has no
    port; the level is never noteleport (core.teleport's standing
    note), so the gate reads FALSE and the retry never happens;
  - ``Sokoban`` (1261-1262) -- no Sokoban levels;
  - ``mtmp->isgd`` (1264-1265 and 2674-2675) -- Monster has no isgd
    field (the standing ``guard`` token: kick.py's rows).

The ``is_vampshifter(mtmp)`` disjunct of rnd_misc_item (2669) is a
NAMED DIVERGENCE, the Wave-142 rule: the per-monster ``cham`` field the
macro reads (monst.h 228-230) is not in the port's table, so the
disjunct reads FALSE.
"""

from __future__ import annotations

from .mondata import (
    PM_PESTILENCE,
    amorphous,
    attacktype,
    is_animal,
    is_floater,
    mindless,
    noncorporeal,
    nonliving,
    passes_walls,
    unsolid,
)
from .monst_defs import AT_EXPL, S_GHOST, S_KOP
from .objects import O, Prop, W_ARMH
from .props import has_property
from .worn import hard_helmet, which_armor


def _no_item(ptr) -> bool:
    """C's shared head of all three pickers: an animal, an exploding
    monster, a mindless one, a ghost or a kop never gets a random item."""
    return (
        is_animal(ptr)
        or attacktype(ptr, AT_EXPL)
        or mindless(ptr)
        or ptr.mlet == S_GHOST
        or ptr.mlet == S_KOP
    )


#: C's switch rows 1..12 of rnd_offensive_item (2055-2077): the case
#: numbering is C's own, so the table is indexed ``roll - 1``.
_OFFENSIVE_ROWS = (
    int(O.WAN_STRIKING),  # 1
    int(O.POT_ACID),  # 2
    int(O.POT_CONFUSION),  # 3
    int(O.POT_BLINDNESS),  # 4
    int(O.POT_SLEEPING),  # 5
    int(O.POT_PARALYSIS),  # 6
    int(O.WAN_MAGIC_MISSILE),  # 7
    int(O.WAN_MAGIC_MISSILE),  # 8
    int(O.WAN_SLEEP),  # 9
    int(O.WAN_FIRE),  # 10
    int(O.WAN_COLD),  # 11
    int(O.WAN_LIGHTNING),  # 12
)


def rnd_offensive_item(world, rng, mon) -> int:
    """C: muse.c#rnd_offensive_item (2035-2081) -- a wand / potion /
    scroll a monster can attack with, or 0 for "nothing"."""
    ptr = mon.mdata
    assert ptr is not None  # makemon always sets it
    if _no_item(ptr):
        return 0
    difficulty = ptr.difficulty
    if difficulty > 7 and not rng.rn2(35):
        return int(O.WAN_DEATH)
    roll = rng.rn2(9 - (difficulty < 4) + 4 * (difficulty > 6))
    if roll == 0:
        # C 2046-2052: the scroll of earth is the one case with a body;
        # a hard helmet or a form that does not stand on the ground
        # turns the arm into SCR_EARTH, everything else FALLS THROUGH
        # to the wand of striking.
        helmet = which_armor(world, mon, W_ARMH)
        if (
            hard_helmet(helmet)
            or amorphous(ptr)
            or passes_walls(ptr)
            or noncorporeal(ptr)
            or unsolid(ptr)
        ):
            return int(O.SCR_EARTH)
        roll = 1  # C: FALLTHROUGH to case 1
    return _OFFENSIVE_ROWS[roll - 1]


def rnd_defensive_item(world, rng, mon) -> int:
    """C: muse.c#rnd_defensive_item (1222-1270) -- a teleport / healing
    / digging item, or 0 for "nothing"."""
    del world  # the picker reads no world state (the skips below are why)
    ptr = mon.mdata
    assert ptr is not None
    if _no_item(ptr):
        return 0
    difficulty = ptr.difficulty
    # C 1232: the switch's width grows with the monster's difficulty.
    # C's `try_again:` label re-rolls on two gates -- the noteleport
    # retry (1235-1236) and the Sokoban digging retry (1261-1262) --
    # both named skips below, so the port draws the switch ONCE.
    roll = rng.rn2(8 + (difficulty > 3) + (difficulty > 6) + (difficulty > 8))
    if roll in (6, 9):
        # SKIP: muse.c 1235-1236 -- needs noteleport -- the noteleport_level retry gate (goto try_again; the level is never noteleport, so the gate reads FALSE)
        if not rng.rn2(3):
            return int(O.WAN_TELEPORTATION)
        roll = 0  # C: FALLTHROUGH to case 0
    if roll in (0, 1):
        return int(O.SCR_TELEPORTATION)
    if roll in (8, 10):
        if not rng.rn2(3):
            return int(O.WAN_CREATE_MONSTER)
        roll = 2  # C: FALLTHROUGH to case 2
    if roll == 2:
        return int(O.SCR_CREATE_MONSTER)
    if roll == 3:
        return int(O.POT_HEALING)
    if roll == 4:
        return int(O.POT_EXTRA_HEALING)
    if roll == 5:
        # C 1257: the rider of Pestilence gets the potion of sickness
        # (it must not heal the hero's enemy... it must not heal).
        if ptr.pmidx != PM_PESTILENCE:
            return int(O.POT_FULL_HEALING)
        return int(O.POT_SICKNESS)
    if roll == 7:
        # SKIP: muse.c 1261-1262 -- needs sokoban -- the "usually avoid digging in Sokoban" rn2(4) retry
        # SKIP: muse.c 1264-1265 -- needs guard -- the mtmp->isgd term of the refusal gate (no guard extra)
        if is_floater(ptr) or mon.isshk or mon.ispriest:
            return 0
        return int(O.WAN_DIGGING)
    # C's switch has no default: every roll 0..10 is one of the cases
    raise AssertionError("rnd_defensive_item: unexpected roll %r" % (roll,))


def rnd_misc_item(world, rng, mon) -> int:
    """C: muse.c#rnd_misc_item (2654-2686) -- a self-strengthening item
    (polymorph / speed / invisibility / gain level / life saving), or 0
    for "nothing"."""
    ptr = mon.mdata
    assert ptr is not None
    if _no_item(ptr):
        return 0
    difficulty = ptr.difficulty
    # C 2662-2667: only weak monsters get the polymorph item -- a strong
    # one would never use it.
    if difficulty < 6 and not rng.rn2(30):
        return int(O.POT_POLYMORPH) if rng.rn2(6) else int(O.WAN_POLYMORPH)
    # C 2669: `!rn2(40) && !nonliving(pm) && !is_vampshifter(mtmp)` --
    # the is_vampshifter disjunct is a NAMED DIVERGENCE (no cham field,
    # the Wave-142 rule); the rn2(40) is drawn FIRST and short-circuits.
    if not rng.rn2(40) and not nonliving(ptr):
        return int(O.AMULET_OF_LIFE_SAVING)
    roll = rng.rn2(3)
    if roll == 0:
        # SKIP: muse.c 2674-2675 -- needs guard -- the mtmp->isgd refusal of the speed arm (no guard extra)
        return int(O.POT_SPEED) if rng.rn2(6) else int(O.WAN_SPEED_MONSTER)
    if roll == 1:
        # C 2678: a peaceful monster will not turn itself invisible
        # while the hero can see the invisible (See_invisible is the
        # hero's SEE_INVIS property).
        if mon.mpeaceful and not has_property(world, world.hero, Prop.SEE_INVIS):
            return 0
        return int(O.POT_INVISIBILITY) if rng.rn2(6) else int(O.WAN_MAKE_INVISIBLE)
    return int(O.POT_GAIN_LEVEL)


__all__ = ["rnd_defensive_item", "rnd_offensive_item", "rnd_misc_item"]
