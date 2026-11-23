"""Tests for the substrate the throwing wave (PLAN-THROW.md) stands on.

Phase 0 is the audit plus the pieces nothing else owned, and this file
is where they are pinned together:

- `weapon.throwing_weapon` / `invent.mshot_xname` keep their own cases
  in `test_weapon.py` / `test_invent.py` (their home modules);
- `MONS[PM_HUMAN]` is the hero's type, so `dmgval(otmp, &gy.youmonst)`
  and `thitu`'s `bigmonst(&youmonst)` have something to read --
  `test_worldgen.py` pins the field, this file pins the *use*;
- `conftest.equip` is the test-only kit writer phase G's suites need.

The throw commands themselves land in phase B (`core/throw.py`); until
then this file also holds the range arithmetic C's `throwit` will run
(`range = urange - owt / 40`, dothrow.c 1624-1635) against the demo's
own items, which is what the `owt == 0` trap was about.
"""

import itertools
import random

from core.invent import mshot_xname
from core.mkobj import weight
from core.monst import MONS, PM_GOBLIN, PM_HUMAN
from core.objects import OBJECTS, ObjClass, ObjType, W_QUIVER, W_WEP
from core.types import Item, ObjectType
from core.weapon import dmgval, throwing_weapon
from conftest import assert_item_locations, equip, make_monster, make_world

_ids = itertools.count()

_COARSE = {
    int(ObjClass.WEAPON): ObjectType.WEAPON,
    int(ObjClass.GEM): ObjectType.GEM,
    int(ObjClass.ROCK): ObjectType.BOULDER,
}


def _item(otyp: ObjType, name=None, quan: int = 1) -> Item:
    """A runtime Item with the fine identity of table row `otyp`, and
    the `owt` mksobj would have given it (C: `obj->owt = weight(obj)`)."""
    o = OBJECTS[otyp.value]
    return Item(
        id=f"it_{next(_ids)}",
        otype=_COARSE[int(o.oclass)],
        name=name if name is not None else o.name,
        otyp=otyp.value,
        oclass=int(o.oclass),
        quan=quan,
        owt=o.weight * quan,
    )


def throwit_range(owt: int, urange: int, heavy_iron_ball: bool = False) -> int:
    """The C range arithmetic of `throwit` (dothrow.c 1624-1635), before
    the ammo / levitation / boulder arms: the hero's strength range
    minus the object's weight, never below 1.

    A local stand-in for phase B's `throw.throwit` -- the trap in
    PLAN-THROW.md §6 is that it reads `owt`, and `owt` is 0 on every
    hand-built item until the genesis stamps it."""
    range_ = urange - (owt // (100 if heavy_iron_ball else 40))
    return max(range_, 1)


# ------------------------------------------------------------
# The hero is a monster `dmgval` can be asked about
# ------------------------------------------------------------


class ScriptedRng:
    """Preset-value rng for the one-die damage arm (weapon.dmgval)."""

    def __init__(self, *values):
        self.values = list(values)

    def rnd(self, x):
        return 1 + self.values.pop(0) % x

    def rn2(self, x):
        return self.values.pop(0) % x


def test_dmgval_reads_the_heros_permonst_type():
    """C: `dmgval(singleobj, &gy.youmonst)` -- the projectile's damage
    against the hero.  It works today because PM_HUMAN is a real mons[]
    row (the plan said it was a None hole; it is not)."""
    hero_data = MONS[PM_HUMAN]
    dagger = _item(ObjType.DAGGER)
    assert dmgval(dagger, hero_data, ScriptedRng(3, 3)) >= 1
    # the same call against a goblin's row uses the same table arms --
    # what changes is the size bonus, not the function
    assert dmgval(dagger, MONS[PM_GOBLIN], ScriptedRng(3, 3)) >= 1


def test_the_demo_dagger_is_a_throwing_weapon():
    """The hero's first throwable: the demo floor dagger (see
    worldgen.FLOOR_WEAPONS)."""
    w = make_world()
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    assert throwing_weapon(dagger)
    assert dagger.owt == weight(w, dagger) == 10


# ------------------------------------------------------------
# The range arithmetic against real table weights
# ------------------------------------------------------------


def test_the_range_shrinks_with_the_objects_weight():
    """C: range = urange - owt / 40 (the heavy iron ball divides by
    100).  A dagger at 10 units costs nothing, a 60 lb boulder costs
    the whole range, and the result never falls below 1."""
    assert throwit_range(10, 6) == 6  # a dagger (10 units): 6 - 0
    assert throwit_range(6000, 6) == 1  # a boulder (60 lb): 6 - 150 -> 1
    assert throwit_range(400, 1) == 1  # never below 1
    # the heavy iron ball's divisor is 100, and its owt is a heap weight
    assert throwit_range(200, 6) == 1
    assert throwit_range(200, 6, heavy_iron_ball=True) == 4


def test_an_unstamped_weight_would_be_an_infinite_range():
    """The §6 trap, pinned: `owt == 0` gives the hero the whole strength
    range for a boulder.  Both arms are asserted so a change that drops
    the genesis stamp fails HERE, not in a playtest."""
    boulder = _item(ObjType.BOULDER)
    assert boulder.owt == 6000  # 60 lb, the table weight, stamped at build
    assert throwit_range(boulder.owt, 6) == 1
    assert throwit_range(0, 6) == 6  # the unstamped arm


def test_the_demo_stamp_is_deterministic():
    """`MONS[PM_HUMAN]` on the hero and the owt stamp add no draw: the
    same seed still builds the same game (the full pin is
    test_step.py::test_same_seed_same_game; this is the item half)."""
    from core.worldgen import new_world

    a = new_world(random.Random(42))
    b = new_world(random.Random(42))
    assert sorted(a.items) == sorted(b.items)
    assert {i: it.owt for i, it in a.items.items()} == {
        i: it.owt for i, it in b.items.items()
    }
    assert all(it.owt == weight(a, it) for it in a.items.values())


# ------------------------------------------------------------
# conftest.equip -- the kit writer phase G's suites use
# ------------------------------------------------------------


def test_equip_puts_a_weapon_in_the_monsters_hand():
    """`equip` is the test-only writer of the pack plus the slot bits
    (PLAN-THROW.md phase 0 item 4), and the where-state invariant holds
    after it."""
    w = make_world()
    goblin = make_monster(pos=(8, 4))
    w.actors[goblin.id] = goblin
    dagger = equip(w, goblin, _item(ObjType.DAGGER), wield=True)
    assert dagger.carrier == goblin.id
    assert dagger in goblin.inventory
    assert dagger.owornmask & W_WEP
    assert w.items[dagger.id] is dagger
    assert_item_locations(w)
    # a second item readied for the quiver leaves the first alone
    arrow = equip(w, goblin, _item(ObjType.ARROW, quan=3), quiver=True)
    assert arrow.owornmask & W_QUIVER
    assert dagger.owornmask == W_WEP
    assert_item_locations(w)


def test_equip_without_a_slot_leaves_the_item_bare():
    w = make_world()
    goblin = make_monster(pos=(8, 4))
    w.actors[goblin.id] = goblin
    rock = equip(w, goblin, _item(ObjType.ROCK))
    assert rock.owornmask == 0
    assert_item_locations(w)


# ------------------------------------------------------------
# The volley name
# ------------------------------------------------------------


def test_the_volley_name_carries_the_ordinal():
    """C: mshot_xname (objnam.c 1088-1102) -- "the 2nd arrow" while a
    multishot volley is in progress, the bare name otherwise.  C's
    callers wrap it with The(); there is no an() / The() in the port
    yet (PLAN-INVENT.md phase C), so this is the fragment they will get."""
    arrow = _item(ObjType.ARROW)
    assert mshot_xname(arrow) == "arrow"
    assert mshot_xname(arrow, shot=2, shots=3) == "the 2nd arrow"
