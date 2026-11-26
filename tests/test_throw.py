"""Tests for the throwing wave (PLAN-THROW.md): the substrate (phase 0)
and the hero's `t` (phase B, core/throw.py).

Phase 0 pinned the pieces nothing else owned:

- `weapon.throwing_weapon` / `invent.mshot_xname` keep their own cases
  in `test_weapon.py` / `test_invent.py` (their home modules);
- `MONS[PM_HUMAN]` is the hero's type, so `dmgval(otmp, &gy.youmonst)`
  and `thitu`'s `bigmonst(&youmonst)` have something to read --
  `test_worldgen.py` pins the field, this file pins the *use*;
- `conftest.equip` is the test-only kit writer phase G's suites need;
- the range arithmetic C's `throwit` runs (`range = urange - owt / 40`,
  dothrow.c 1624-1635) against the demo's own items -- the `owt == 0`
  trap.

Phase B is the single-shot path the plan names: the demo dagger east to
the wall (out of the pack, `world.turn` +1, "You throw the dagger."),
the SeqRng-forced hit (the table's wsdam as a DamageEvent) and the miss
("The dagger misses the Goblin.", the missile lands on the target),
throwing the wielded weapon (the hands empty), the wall adjacent (the
own square), the refusals in C's order, the split / merge landing exits,
the by-hand arrow, the dz landings and the wake.
"""

import itertools
import random

from core.commands import ThrowCommand
from core.events import DamageEvent, MessageEvent, StatusEvent
from core.invent import mshot_xname
from core.mkobj import weight
from core.mondata import nohands, notake
from core.monst import MONS, PM_GOBLIN, PM_HUMAN
from core.objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    Skill,
    W_ARM,
    W_ARMC,
    W_QUIVER,
    W_WEP,
)
from core.step import step
from core.throw import dothrow, ok_to_throw, omon_adj, throw_ok
from core.types import DamageType, Item, ObjectType
from core.weapon import P_BASIC, Skills, dmgval, throwing_weapon
from core.worn import which_armor
from conftest import (
    SeqRng,
    assert_item_locations,
    equip,
    make_hero,
    make_map,
    make_monster,
    make_world,
)

_ids = itertools.count()

_COARSE = {
    int(ObjClass.WEAPON): ObjectType.WEAPON,
    int(ObjClass.GEM): ObjectType.GEM,
    int(ObjClass.ROCK): ObjectType.BOULDER,
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.BALL): ObjectType.BOULDER,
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


# ------------------------------------------------------------
# Phase B -- the hero's `t` (core/throw.py)
# ------------------------------------------------------------


def _texts(events) -> list:
    """The MessageEvent texts of a step / dothrow answer."""
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _basic_skill(hero, skill: Skill) -> None:
    """Give the hero the C fresh-hero skill (P_BASIC) in one weapon.

    C's u_init starts the role's weapon at P_BASIC; the port's
    ``Skills()`` default is P_ISRESTRICTED, whose -4 (weapon_hit_bonus
    `_WPN_HIT_BY_LEVEL`) the to-hit tests must not silently inherit."""
    skills = Skills()
    skills.skill[int(skill)] = P_BASIC
    hero.skills = skills


def test_the_demo_dagger_flies_east_to_the_wall():
    """PLAN-THROW.md phase B exit (item 5): throw the demo dagger east
    -> the dagger is on the floor at the wall, out of the pack, `world.
    turn` +1, "You throw the dagger."  The whole path is draw-free, so
    an empty SeqRng is the tripwire for a draw sneaking in."""
    w = make_world(map=make_map(walls=((10, 4),)))
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    turn0 = w.turn
    ev = step(w, ThrowCommand(dagger.id, 1, 0, 0), SeqRng())
    assert w.turn == turn0 + 1  # one command = one turn, as in C
    assert dagger.pos == (9, 4) and dagger.carrier is None
    assert dagger not in w.hero.inventory
    assert "You throw the dagger." in _texts(ev)
    assert_item_locations(w)


def test_a_forced_hit_emits_the_tables_wsdam():
    """PLAN-THROW.md phase B item 5, the hit half: the SeqRng-forced hit
    emits the DamageEvent the choke point will apply -- the amount is
    the preset damage die (3, the table's wsdam is 4) plus the +0
    enchantment.  The to-hit is 17, the die 1 is far below it:

    -1 (C's thrown base) + level 1 + the goblin's find_mac 10 (its
    PerMonst row's ac, C 2092 via worn.find_mac) = 10; the dex 12
    ladder adds nothing; the distance 3 - 1 adds +2; omon_adj adds +3
    (the small target -1, the sleep +2, the dagger's table hit bonus
    +2); the dagger is a throwing weapon, so C 2242 adds +2 (C 2244's
    -2 is the arm for a weapon NOT meant to be thrown -- a dagger
    pierces, so throwing_weapon() is true, pinned by
    test_the_demo_dagger_is_a_throwing_weapon); and the P_BASIC skill
    contributes 0 (the C fresh-hero state, _basic_skill).
    test_the_to_hit_die_boundary_pins_that_arithmetic is the case that
    can FAIL if any term moves; this one only needs a hit.

    The target sleeps (its +2 is the omon_adj term above) and a hit does
    not wake it (apply_damage does not), so the monster phase draws
    nothing.

    The landing is the target's own square: bhit stops the missile
    THERE (the plan's "beyond it" wording is the drift; the C and the
    walker both say the target's square)."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    _basic_skill(w.hero, Skill.P_DAGGER)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng(1, 3))
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1
    assert dmg[0] == DamageEvent(
        target="goblin_0",
        amount=3,
        damage_type=DamageType.MELEE,
        source="player",
    )
    assert "The dagger hits the Goblin for 3 damage." in _texts(ev)
    assert dagger.pos == (7, 4)  # the missile stops on the target
    assert_item_locations(w)


def _sleeping_goblin_fixture():
    """The hit-test fixture: a P_BASIC dagger-skill hero at (6, 4), one
    square from a sleeping goblin at (7, 4), the wall at (10, 4).

    The goblin's armor class in the to-hit is its PerMonst row (``ac``
    10), as in C ``find_mac``; the flat-stat ``ac`` field on the
    Monster (7 here) is the demo's melee shortcut and is not read."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    _basic_skill(w.hero, Skill.P_DAGGER)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    return w, dagger


def test_the_to_hit_die_boundary_pins_the_arithmetic():
    """The to-hit arithmetic, pinned where it can actually fail.

    For the `_sleeping_goblin_fixture` the total is 17, so a die of 17
    hits and a die of 18 misses.  A `SeqRng(1, 3)` cannot tell 3 from 7
    from 17 (any positive to-hit hits); this pair can, which is what
    makes it a test of the formula rather than of "a hit happened".

    The terms in C's order (dothrow.c 2092-2248): -1 base + level 1 +
    find_mac 10 (the row's ac -- worth a LOT: without it the total was
    7 and a die of 8 missed) = 10, dex 12 -> +0, the distance 3 - 1 ->
    +2, omon_adj's +3 (size -1, sleep +2, hitval +2), the +2 for a
    throwing weapon, the P_BASIC skill's 0."""
    w, dagger = _sleeping_goblin_fixture()
    hit = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng(17, 3))
    assert "The dagger hits the Goblin for 3 damage." in _texts(hit)

    w2, dagger2 = _sleeping_goblin_fixture()
    miss = dothrow(w2, "player", dagger2.id, 1, 0, 0, SeqRng(18, 0))
    assert "The dagger misses the Goblin." in _texts(miss)


def test_the_targets_armour_moves_the_to_hit_boundary():
    """find_mac's gear half is live in the to-hit, not just its row
    half: dress the sleeping goblin in leather armour (ARM_BONUS 2,
    worn.find_mac) and the die that hit at 17 now misses -- 15 is the
    new boundary.  C: the armour a target wears changes what a thrown
    object has to beat (dothrow.c 2092 -> worn.c 717-736)."""
    w, dagger = _sleeping_goblin_fixture()
    goblin = w.actors["goblin_0"]
    armour = _item(ObjType.LEATHER_ARMOR)
    armour.owornmask = W_ARM  # worn: find_mac subtracts its ARM_BONUS
    equip(w, goblin, armour)
    miss = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng(16, 0))
    assert "The dagger misses the Goblin." in _texts(miss)

    w2, dagger2 = _sleeping_goblin_fixture()
    goblin2 = w2.actors["goblin_0"]
    armour2 = _item(ObjType.LEATHER_ARMOR)
    armour2.owornmask = W_ARM
    equip(w2, goblin2, armour2)
    hit = dothrow(w2, "player", dagger2.id, 1, 0, 0, SeqRng(15, 3))
    assert "The dagger hits the Goblin for 3 damage." in _texts(hit)


def test_the_hit_applies_through_the_choke_point():
    """The step wiring: the producer emits, rules.process_events applies
    (the uhitm / mhitu pattern) -- the goblin's hp is what the table
    said, and the final list carries the applied DamageEvent (the
    choke point re-emits it; one, not two).  The sleeping target takes
    the hit and stays asleep, so the monster phase draws nothing (the
    empty tail of the SeqRng is the tripwire)."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    goblin = w.actors["goblin_0"]
    _basic_skill(w.hero, Skill.P_DAGGER)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = step(w, ThrowCommand(dagger.id, 1, 0, 0), SeqRng(1, 3))
    assert goblin.hp == 8 - 3
    assert "The dagger hits the Goblin for 3 damage." in _texts(ev)
    applied = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(applied) == 1 and applied[0].amount == 3
    assert_item_locations(w)


def test_a_miss_lands_on_the_target_and_wakes_it():
    """PLAN-THROW.md phase B item 5, the miss half: "The dagger misses
    the Goblin." (C's tmiss shape), the 1/3 wake as a StatusEvent
    intent (C: `!rn2(3)` -> wakeup) and the landing on the target's
    square.  The sleeping target also takes omon_adj's +2 (the to-hit
    is 17 here, see test_the_to_hit_die_boundary_pins_the_arithmetic),
    so the die must be 20 to miss."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    _basic_skill(w.hero, Skill.P_DAGGER)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng(20, 0))
    assert "The dagger misses the Goblin." in _texts(ev)
    wake = [e for e in ev if isinstance(e, StatusEvent) and e.effect == "wake"]
    assert wake == [StatusEvent(target="goblin_0", effect="wake", duration=0)]
    assert dagger.pos == (8, 4)  # the missile stops on the target
    assert_item_locations(w)


def test_the_wake_clears_the_sleep():
    """The choke point half of the miss: the "wake" StatusEvent clears
    the sleep counter (C's wakeup; the anger / mavenge bookkeeping is
    the named skip)."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    goblin = w.actors["goblin_0"]
    _basic_skill(w.hero, Skill.P_DAGGER)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    # the wake leaves the goblin awake for the monster phase: the chase
    # choice is the third draw (SeqRng.choice returns the preset, so it
    # must be the option tuple itself)
    step(w, ThrowCommand(dagger.id, 1, 0, 0), SeqRng(20, 0, (-1, -1)))
    assert goblin.sleeping == 0
    assert_item_locations(w)


def test_throwing_the_wielded_weapon_empties_the_hand():
    """PLAN-THROW.md phase B item 5: throwing the wielded weapon clears
    the W_WEP slot (setuwep, the only writer) -- the hand is empty,
    the item is on the floor, and the message has no "(wielded)" tail
    (the slot is cleared before the line is built)."""
    w = make_world(map=make_map(walls=((10, 4),)))
    hero = w.hero
    dagger = equip(w, hero, _item(ObjType.DAGGER), wield=True)
    ev = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng())
    assert which_armor(w, hero, W_WEP) is None
    assert dagger.pos == (9, 4)
    assert "You throw the dagger." in _texts(ev)
    assert_item_locations(w)


def test_a_wall_adjacent_stops_at_the_own_square():
    """PLAN-THROW.md phase B item 5: a wall one square away backs the
    missile off onto the thrower's own square (the C asymmetry: a wall
    stops IN FRONT, a sink / water wall stops ON)."""
    w = make_world(map=make_map(walls=((7, 4),)))
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng())
    assert dagger.pos == (6, 4)  # backed off one square: the own square
    assert_item_locations(w)


def test_the_refusals_run_in_c_order_and_leave_the_pack_undisturbed():
    """PLAN-THROW.md phase B item 2: the refusals in C's order --
    canletgo (the worn item, the welded wielded weapon), "It's too
    heavy" (the boulder without throws_rocks -- the human row has no
    M2_ROCKTHROW), "You cannot throw an object at yourself."  A
    refusal spends no split: the item stays in the pack."""
    w = make_world(map=make_map(walls=((10, 4),)))
    hero = w.hero
    cloak = equip(w, hero, _item(ObjType.LEATHER_CLOAK))
    cloak.owornmask = W_ARMC  # worn: canletgo's first arm
    assert _texts(dothrow(w, "player", cloak.id, 1, 0, 0, SeqRng())) == [
        "You cannot throw something you are wearing."
    ]
    dagger = _item(ObjType.DAGGER)
    dagger.cursed = True  # a cursed weapon welds on a wield
    equip(w, hero, dagger, wield=True)
    assert _texts(dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng())) == [
        "You cannot throw something welded to your hand."
    ]
    boulder = equip(w, hero, _item(ObjType.BOULDER))
    assert _texts(dothrow(w, "player", boulder.id, 1, 0, 0, SeqRng())) == [
        "It's too heavy."
    ]
    # the too-heavy check sits BEFORE the self check, as in C (127 < 133)
    assert _texts(dothrow(w, "player", boulder.id, 0, 0, 0, SeqRng())) == [
        "It's too heavy."
    ]
    rock = equip(w, hero, _item(ObjType.ROCK))
    assert _texts(dothrow(w, "player", rock.id, 0, 0, 0, SeqRng())) == [
        "You cannot throw an object at yourself."
    ]
    # a stale id is the core's own line (the console resolves letters)
    assert _texts(dothrow(w, "player", "nope", 1, 0, 0, SeqRng())) == [
        "You don't have that."
    ]
    # nothing moved: every refusal left the pack whole
    assert cloak.carrier == "player" and dagger.carrier == "player"
    assert boulder.carrier == "player" and rock.carrier == "player"
    assert cloak.pos is None and dagger.pos is None
    assert_item_locations(w)


def test_a_stack_splits_and_one_flies():
    """PLAN-THROW.md phase B exit / §6 the split exit: one off the stack
    flies (the free split child); the parent keeps the rest -- and its
    letter and its slot -- in the pack."""
    w = make_world(map=make_map(walls=((10, 4),)))
    hero = w.hero
    stack = equip(w, hero, _item(ObjType.DAGGER, quan=5))
    stack.invlet = "a"
    dothrow(w, "player", stack.id, 1, 0, 0, SeqRng())
    assert stack.quan == 4 and stack.invlet == "a" and stack.carrier == "player"
    floor = w.items_at((9, 4))
    assert len(floor) == 1
    assert floor[0] is not stack and floor[0].quan == 1
    assert_item_locations(w)


def test_the_landing_merges_into_a_floor_pile():
    """PLAN-THROW.md phase B exit / §6 the merge exit: a floor pile at
    the landing square absorbs the missile (stackobj's second caller
    after dropz keeps the just-placed object; the pile's id goes)."""
    w = make_world(map=make_map(walls=((10, 4),)))
    pile = _item(ObjType.DAGGER)
    pile.pos = (9, 4)
    w.items[pile.id] = pile
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng())
    assert w.items.get(pile.id) is None  # the pile was absorbed
    assert dagger.quan == 2 and dagger.pos == (9, 4) and dagger.carrier is None
    assert_item_locations(w)


def test_the_by_hand_arrow_halves_the_range_and_says_so():
    """PLAN-THROW.md phase D's preview line (C 1643-1649): ammo without
    its launcher halves the range and announces it.  urange 12/2 = 6,
    the arrow's 1 unit of weight costs nothing, the halving leaves 3 --
    so the arrow lands at (9, 4), not (11, 4)."""
    w = make_world(map=make_map(walls=((10, 4),)))
    arrow = equip(w, w.hero, _item(ObjType.ARROW))
    ev = dothrow(w, "player", arrow.id, 1, 0, 0, SeqRng())
    assert (
        "You aren't wielding a bow, so you throw your arrow by hand."
        in _texts(ev)
    )
    assert arrow.pos == (9, 4)
    assert_item_locations(w)


def test_the_dz_landings_are_the_throwers_own_square():
    """The phase B minimal dz landings (the module docstring): the
    missile lands on the thrower's own square with C's own line, no
    draw, no damage -- until phase E's toss_up / hitfloor replace
    them."""
    w = make_world()
    hero = w.hero
    dagger = equip(w, hero, _item(ObjType.DAGGER))
    down = dothrow(w, "player", dagger.id, 0, 0, 1, SeqRng())
    assert "The dagger hits the floor." in _texts(down)
    assert dagger.pos == (6, 4) and dagger.carrier is None
    rock = equip(w, hero, _item(ObjType.ROCK))
    up = dothrow(w, "player", rock.id, 0, 0, -1, SeqRng())
    assert (
        "The rock hits the ceiling, then falls back on top of your head."
        in _texts(up)
    )
    assert rock.pos == (6, 4) and rock.carrier is None
    assert_item_locations(w)


def test_omon_adj_reads_the_target_and_the_object():
    """C: omon_adj (dothrow.c 1968-2003) -- the size, the sleep, the
    immobilization (with the 1/10 un-freeze under the noticing guards)
    and the object's own to-hit, in (bonus, events)."""
    w = make_world()
    goblin = make_monster(mdata=MONS[PM_GOBLIN])
    w.actors[goblin.id] = goblin
    dagger = _item(ObjType.DAGGER)
    ball = _item(ObjType.HEAVY_IRON_BALL)
    boulder = _item(ObjType.BOULDER)
    # size -1 (small vs MEDIUM) + the dagger's table hit bonus +2
    assert omon_adj(w, goblin, dagger, False, SeqRng()) == (1, [])
    # a sleeping target is +2 more
    goblin.sleeping = 5
    assert omon_adj(w, goblin, dagger, False, SeqRng()) == (3, [])
    goblin.sleeping = 0
    # an immobilized target is +4; a noticing thrower draws the 1/10
    # un-freeze -- the preset 1 misses it (the counter stays, no event)
    goblin.stuck = 5
    assert omon_adj(w, goblin, dagger, True, SeqRng(1)) == (5, [])
    # ...and the preset 0 rides the StatusEvent (the choke point
    # clears the counter, as in the wake)
    adj, ev = omon_adj(w, goblin, dagger, True, SeqRng(0))
    assert adj == 5
    assert ev == [StatusEvent(target="goblin_0", effect="unstick", duration=0)]
    goblin.stuck = 0
    # the object arms: the ball +2 (C: obj != uball -- no ball in the
    # port), the boulder +6, neither reading hitval
    assert omon_adj(w, goblin, ball, False, SeqRng())[0] == -1 + 2
    assert omon_adj(w, goblin, boulder, False, SeqRng())[0] == -1 + 6


def test_throw_ok_ranks_the_ladder():
    """C: throw_ok (dothrow.c 316-348) -- the getobj filter as a pure
    verdict.  The port's arms, in C's order: the welded downplay (the
    bknown half is the belief bookkeeping, out), the throw-and-return
    suggest (the boomerang; the wielded aklys -- the Mjollnir arm is
    out), the single wielded weapon downplay, coins / weapons / gems
    (while slinging) / rock-thrower boulders suggest, everything else
    downplay.  The human hero is not a rock-thrower, so its boulder
    downplays."""
    w = make_world()
    hero = w.hero
    wielded = equip(w, hero, _item(ObjType.DAGGER), wield=True)
    assert throw_ok(w, hero, wielded) == "downplay"
    spare = equip(w, hero, _item(ObjType.DAGGER))
    assert throw_ok(w, hero, spare) == "suggest"  # a weapon, not slinging
    coin = Item(
        id="coin_0",
        otype=0,
        name="gold piece",
        oclass=int(ObjClass.COIN),
        quan=50,
    )
    equip(w, hero, coin)
    assert throw_ok(w, hero, coin) == "suggest"
    boulder = equip(w, hero, _item(ObjType.BOULDER))
    assert throw_ok(w, hero, boulder) == "downplay"  # no M2_ROCKTHROW


def test_ok_to_throw_reads_the_heros_type():
    """C: ok_to_throw (dothrow.c 296-313) -- the hero is a human
    (MONS[PM_HUMAN], phase 0), so neither flag arm fires: the function
    reads the row and answers None.  The check_capacity refusal is the
    named skip (§5.14) -- it cannot fire until PLAN-INVENT D."""
    w = make_world()
    assert ok_to_throw(w.hero) is None
    # the arms exist: any nohands row in the table refuses (the flag is
    # read off the row, as C reads gy.youmonst.data); a notake row
    # would refuse first (C's order)
    barehanded = next(
        row for row in MONS if row is not None and nohands(row) and not notake(row)
    )
    assert (
        ok_to_throw(make_hero(mdata=barehanded))
        == "You cannot throw or shoot without hands."
    )
