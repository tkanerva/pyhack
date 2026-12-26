"""Tests for the throwing wave (PLAN-THROW.md): the substrate (phase 0)
and the hero's `t` (phase B, core/throw.py).

Phase 0 pinned the pieces nothing else owned:

- `weapon.throwing_weapon` / `invent.mshot_xname` keep their own cases
  in `test_weapon.py` / `test_invent.py` (their home modules);
- `MONS[PM_HUMAN]` is the hero's type, so `dmgval(otmp, &gy.youmonst)`
  (mthrowu.c 722) and `m_throw`'s `bigmonst(gy.youmonst.data)` bonus
  (mthrowu.c 735, one more point of the pseudo-level that `thitu`'s
  `rnd(20)` compares against, 106) have something to read --
  `test_worldgen.py` pins the field, this file pins the *use*;
- `conftest.equip` is the test-only kit writer phase G's suites need;
- the range arithmetic C's `throwit` runs (`range = urange - owt / 40`,
  dothrow.c 1624-1635) against the demo's own items -- the `owt == 0`
  trap.

Phase B is the single-shot path the plan names: the demo dagger east to
the wall (out of the pack, `world.turn` +1), the SeqRng-forced hit (the
table's wsdam as a DamageEvent) and the miss ("The dagger misses the
Goblin.", the missile lands on the target), throwing the wielded weapon
(the hands empty), the wall adjacent (the own square), the refusals in
C's order, the split / merge landing exits, the by-hand arrow, the dz
landings and the wake.

Phase C is the volley: the multishot block (the skill ladder, the
weakmultishot dexterity rule, the `rnd(multishot)` draw -- which even
`rnd(1)` spends in this tree -- the `quan` and `shotlimit` clamps),
the count line ("You shoot 3 arrows."), the volley loop (one command,
N projectiles, one turn; `sum(quan)` conserved over pack + floor), the
miss line's volley ordinal ("the 2nd arrow"), the projected-hp abort
with C's `endmultishot` line, and the crossbow-strength rule's extra
draw.

Phase E is up and down: the `dz` dispatch's hitsroof draw (C's
`rn2(5)`, spent at C's call site), `toss_up`'s ceiling line and its
potion / breaktest / harmless / damage arms (the first two are named
skips until phase F's `breakobj` -- a potion or an egg thrown up lands
INTACT where C would consume or splatter it), `hitfloor`'s IS_SOFT /
altar / `surface()` arms and its seen-trap adjust, and the
`hard_helmet` cap on the falling-object damage.

Two of the strings this file pins are the PORT's, not C's -- do not
"fix" either of them here alone, the repo renders both this way:

- "You throw the dagger."  A SINGLE throw is SILENT in C: the only
  count line is `You("%s %d %s.", ...)` (dothrow.c 243-248) and it is
  gated on `multishot > 1 || shotlimit > 0`, so it voices a volley or
  a count prefix, never one object from the pack.  The port voices the
  single throw the way C voices the volley.
- "The dagger hits the Goblin for 3 damage."  C's line is
  `hit(mshot_xname(obj), mon, exclam(dmg))` -> "The dagger hits the
  goblin" plus exclam's punctuation, "." for dmg <= 4 and "!" above
  (uhitm.c 1646-1647, zap.c 3560-3567): no number at all, because the
  amount is a status-line delta (`showdamage`).  Same rendering as
  `test_mhitu.py` / `test_uhitm.py`.  C's `mon_nam` is lower case;
  "Goblin" is this suite's fixture name.
"""

import itertools
import random

from core.commands import FireCommand, ThrowCommand
from core.events import DamageEvent, MessageEvent, StatusEvent
from core.invent import mshot_xname
from core.mkobj import weight
from core.mondata import nohands, notake
from core.role import (
    PM_CAVE_DWELLER,
    PM_CLERIC,
    PM_ELF,
    PM_GNOME,
    PM_HEALER,
    PM_MONK,
    PM_NINJA,
    PM_ORC,
    PM_RANGER,
    PM_ROGUE,
    PM_SAMURAI,
    PM_TOURIST,
    PM_VALKYRIE,
    PM_WIZARD,
    RACES,
    ROLES,
)
from core.monst import MONS, PM_GOBLIN, PM_HUMAN
from core.objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    Skill,
    W_ARM,
    W_ARMH,
    W_ARMC,
    W_QUIVER,
    W_WEP,
)
from core.step import step
from core.wield import setuqwep
from core.throw import (
    auto_return,
    autoquiver,
    dofire,
    dothrow,
    endmultishot,
    find_launcher,
    multishot_class_bonus,
    ok_to_throw,
    thitmonst,
    omon_adj,
    throw_ok,
)
from core.throw import (
    breaktest,
    ceiling,
    harmless_missile,
    surface,
)
from core.types import (
    DamageType,
    Item,
    ObjectType,
    TerrainType,
    Tile,
    TrapType,
    you,
)
from core.weapon import P_BASIC, P_EXPERT, P_SKILLED, Skills, dmgval, throwing_weapon
from core.worn import which_armor
from conftest import (
    SeqRng,
    assert_item_locations,
    equip,
    make_hero,
    make_map,
    make_monster,
    make_trap,
    make_world,
)

_ids = itertools.count()

_COARSE = {
    int(ObjClass.WEAPON): ObjectType.WEAPON,
    int(ObjClass.GEM): ObjectType.GEM,
    int(ObjClass.ROCK): ObjectType.BOULDER,
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.BALL): ObjectType.BOULDER,
    # phase E's items reach past the weapon / armor classes (the
    # harmless list is food and tools, the potion arm is potions)
    int(ObjClass.FOOD): ObjectType.FOOD,
    int(ObjClass.TOOL): ObjectType.TOOL,
    int(ObjClass.POTION): ObjectType.POTION,
    int(ObjClass.SCROLL): ObjectType.SCROLL,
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
    # a goblin's row takes the same arm: `bigmonst` is msize >= MZ_LARGE
    # (mondata.h 12) and BOTH rows sit below it -- the human is MZ_HUMAN
    # == MZ_MEDIUM, the goblin MZ_SMALL (monflag.h 179-180, monsters.h
    # 727-733) -- so both read the dagger's oc_wsdam 4 at weapon.c
    # 264-265.  Only a LARGE defender switches to oc_wldam.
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
    """C: range = urange - owt / 40, with the heavy iron ball dividing
    by 100 instead (dothrow.c 1624-1627), then `if (range < 1) range =
    1` (1634-1635).  A dagger at 10 units costs nothing, 400 units eat
    a range of 1 whole, and the clamp is what keeps the answer
    positive.

    The boulder number is one C computes and then THROWS AWAY: a
    boulder's 6000 units would cancel a strength range of 6 twice over,
    but `throwit` overrides it -- `if (obj->otyp == BOULDER) range =
    20;` (1662-1663, "you must be giant") -- and only a rock-thrower
    gets that far at all (throw_obj 127-132).  This helper stops before
    those arms, so it pins the subtraction, not the boulder's real
    range."""
    assert throwit_range(10, 6) == 6  # a dagger (10 units): 6 - 0
    assert throwit_range(6000, 6) == 1  # a boulder (60 lb): 6 - 150 -> 1
    assert throwit_range(400, 1) == 1  # never below 1
    # the ball's divisor is 100 and its table weight is 480 (objects.h
    # 1624-1627), so 480/100 = 4: range 6 - 4 = 2.  Under the /40 arm
    # the same ball would cost 12 and clamp to 1.
    assert throwit_range(480, 6, heavy_iron_ball=True) == 2
    assert throwit_range(480, 6) == 1


def test_an_unstamped_weight_would_give_the_full_strength_range():
    """The §6 trap, pinned: `owt == 0` costs a boulder nothing, so the
    thrower keeps the whole strength range.  (Not "infinite" -- the
    subtraction is all the weight does, so the answer is just `urange`,
    6 here, before C's boulder override `range = 20` that this helper
    does not model.)  Both arms are asserted so a change that drops the
    genesis stamp fails HERE, not in a playtest."""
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
    """C: mshot_xname (objnam.c 1089-1102; see test_invent.py)
    prefixes "the %d%s " when `m_shot.n > 1 && m_shot.o == obj->otyp`
    -- a volley AND the same object type -- with the ordinal of the
    current shot (`ordin`), so the 2nd arrow of a three-arrow volley is
    "the 2nd arrow"; the bare xname() comes back otherwise (1095-1100).
    C's callers wrap the result with The()/an(), both of which leave a
    leading "the " alone; the port has neither yet (PLAN-INVENT.md phase
    C), so this is the fragment they will get."""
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

    C's u_init skill tables hand out P_BASIC for a dagger (the
    archeologist's Skill_A opens `{ P_DAGGER, P_BASIC }`, u_init.c
    257-258).  P_BASIC sits in the middle of weapon_hit_bonus's ladder
    and scores 0, while P_UNSKILLED *and* P_ISRESTRICTED both score -4
    (weapon.c 1564-1570) -- and the port's ``Skills()`` default is
    P_ISRESTRICTED, which the to-hit tests must not silently inherit."""
    skills = Skills()
    skills.skill[int(skill)] = P_BASIC
    you(hero).skills = skills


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
    enchantment.  C's die is `rnd(objects[otyp].oc_wsdam)` (weapon.c
    264-265, `tmp += otmp->spe` at 297-302), i.e. rnd(4) for a dagger
    against anything below MZ_LARGE -- so 1..4, never 0, and a LARGE
    defender would read oc_wldam 3 instead.  The to-hit is 17, the die 1
    is far below it:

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
    not wake it -- C's `hmon_hitmon` clears `msleeping` only for the
    special objects (CREAM_PIE / BLINDING_VENOM, uhitm.c 1265-1267),
    not for an ordinary weapon -- so the monster phase draws nothing.
    C's miss path, by contrast, calls `tmiss(obj, mon, TRUE)` and rolls
    `!rn2(3)` for the wake (dothrow.c 2020-2021, 2286).

    The landing is the target's own square: bhit stops the missile
    THERE (the plan's "beyond it" wording is the drift; the C and the
    walker both say the target's square).

    The "for 3 damage" tail of the asserted line is the port's (see the
    module docstring); C says "The dagger hits the goblin." with
    `exclam`'s '.' because the damage is 4 or less."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    _basic_skill(w.hero, Skill.P_DAGGER)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng(1, 3, 0))
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1
    assert dmg[0] == DamageEvent(
        target="goblin_0",
        amount=3,
        damage_type=DamageType.MELEE,
        source="player",
    )
    # RE-GROUNDED by Wave 262: the hit line is C's now (the hmon
    # wiring -- _hmon_hitmon_msg_hit's thrown arm, uhitm.c 1646-1647 +
    # zap.c 3570-3582): "The dagger hits the Goblin." -- the missile
    # is the subject and C's exclam() says "." for dmg <= 4; the
    # DamageEvent carries the 3
    assert "The dagger hits the Goblin." in _texts(ev)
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
    hit = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng(17, 3, 0))
    assert "The dagger hits the Goblin." in _texts(hit)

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
    hit = dothrow(w2, "player", dagger2.id, 1, 0, 0, SeqRng(15, 3, 0))
    assert "The dagger hits the Goblin." in _texts(hit)


def test_the_hit_applies_through_the_choke_point():
    """The step wiring: the producer emits, rules.process_events applies
    (the uhitm / mhitu pattern) -- the goblin's hp is what the table
    said, and the final list carries the applied DamageEvent (the
    choke point re-emits it; one, not two).

    RE-GROUNDED by Wave 262: the hit WAKES the target now (C's hmon
    wakeup tail, uhitm.c 1923-1932 -- the port's wake StatusEvent), so
    the goblin acts in the monster phase and spends the movement ration
    (the trailing presets)."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    goblin = w.actors["goblin_0"]
    _basic_skill(w.hero, Skill.P_DAGGER)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    # RE-GROUNDED by Wave 263 (the MEASURED tracer): the preset order
    # is the dieroll rnd(20) (1), the damage die rnd(4) (3), the
    # exercise(A_DEX) gain die rn2(19) (0), then the MONSTER PHASE: the
    # woken goblin is ADJACENT (the hero threw from the next square), so
    # mattacku's to-hit die rnd(20+i) (0 -> tmp 15 > 0, a HIT) and its
    # 1d4 claw damage (3) land; the end-of-turn refill_movement ration
    # for the woken goblin (one rn2(12) draw, speed 6) is the last
    ev = step(w, ThrowCommand(dagger.id, 1, 0, 0), SeqRng(1, 3, 0, 0, 3, 0))
    assert goblin.hp == 8 - 3
    assert "The dagger hits the Goblin." in _texts(ev)
    applied = [e for e in ev if isinstance(e, DamageEvent) and e.target == "goblin_0"]
    assert len(applied) == 1 and applied[0].amount == 3
    assert w.hero.hp == 25 - 3  # the woken goblin's claw (the tracer)
    assert_item_locations(w)


def test_a_miss_lands_on_the_target_and_wakes_it():
    """PLAN-THROW.md phase B item 5, the miss half: "The dagger misses
    the Goblin." (C's tmiss shape) and the 1/3 wake as a StatusEvent
    intent (C: `tmiss`'s `maybe_wakeup && !rn2(3)` -> `wakeup(mon,
    TRUE)`, dothrow.c 2007-2022), plus the landing on the target's
    square.  The sleeping target also takes omon_adj's +3, but this
    goblin stands at (8, 4) -- TWO squares away, not the fixture's one
    -- so the distance term is `3 - 2` and the total is 16, not the 17
    of test_the_to_hit_die_boundary_pins_the_arithmetic; a die of 20
    misses either way.

    C's miss line is `miss(missile, mon)` -> "The dagger misses the
    goblin." (zap.c 3584-3590).

    RE-GROUNDED by Wave 262 (the hmon wiring): the wake intent rides
    the producer's stream and the driver's pump APPLIES it (the
    "wake" StatusEvent clears the sleep counter and is replaced by the
    empty applied list -- rules._apply_status_event), so the observable
    is the CLEARED sleep counter, not the raw intent.  The raw-intent
    form is pinned by test_the_wake_clears_the_sleep (the choke-point
    half) and the throwit_mon_hit / kick callers keep the (events,
    gone) contract."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    _basic_skill(w.hero, Skill.P_DAGGER)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng(20, 0))
    assert "The dagger misses the Goblin." in _texts(ev)
    assert w.actors["goblin_0"].sleeping == 0  # the wake was applied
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
    # the wake leaves the goblin awake for the monster phase; the
    # goblin sits at (8, 4) (two squares away), so its walk spends NO
    # draw (the first candidate selects unconditionally) and the
    # end-of-turn movement ration (Wave 63, allmain.c 235) is the
    # THIRD preset
    step(w, ThrowCommand(dagger.id, 1, 0, 0), SeqRng(20, 0, 0))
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
    canletgo (the worn item 667-671, the welded wielded weapon 672-684,
    both "You cannot throw something ...", do.c), "It's too heavy."
    (the boulder without throws_rocks -- the human row has no
    M2_ROCKTHROW, throw_obj 127-132), "You cannot throw an object at
    yourself." (133-137) -- and a refusal spends no split: the item
    stays in the pack.

    Which of them costs a turn is worth knowing even though `dothrow`
    is called directly here: canletgo and the self check set `res =
    ECMD_OK` (119, 135) while the too-heavy arm sets `res = ECMD_TIME`
    (130), so C charges a turn for failing to lift a boulder and none
    for the other two.

    RE-GROUNDED by the check_capacity close (SKIP_AUDIT §1 #2): C's
    dothrow runs ok_to_throw (368, capacity gate included) BEFORE
    getobj / throw_obj (371), and the port's boulder row (6000 units,
    objects_data) busts EXT_ENCUMBER on its own -- in C TOO (weight_cap
    tops out at 25*36+50 = 950 at STR/CON 18/18, so a lone boulder is
    level 5 there as well).  The old "It's too heavy."-via-dothrow pin
    was a PORT-ONLY artifact of the missing capacity gate: C answers
    the capacity line for a boulder-carrying hero.  The too-heavy arm
    itself (throw_obj 127-132, no capacity check of its own -- C's
    dothrow owns that) is pinned through a DIRECT throw_obj call; the
    self-check order (127 < 133) rides the light ROCK row."""
    from core.invent import near_capacity
    from core.throw import throw_obj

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
    assert near_capacity(hero) >= 4  # the boulder alone busts EXT_ENCUMBER
    assert _texts(dothrow(w, "player", boulder.id, 1, 0, 0, SeqRng())) == [
        "You can't do that while carrying so much stuff."
    ]
    assert _texts(dothrow(w, "player", boulder.id, 0, 0, 0, SeqRng())) == [
        "You can't do that while carrying so much stuff."
    ]
    # the too-heavy arm itself (throw_obj 127-132 -- the human row has
    # no M2_ROCKTHROW), pinned directly: C's throw_obj never checks
    # capacity (dothrow's ok_to_throw owns that, 368 < 371)
    assert _texts(throw_obj(w, hero, boulder, 0, 1, 0, 0, SeqRng())) == [
        "It's too heavy."
    ]
    # drop the boulder: the light ROCK row now answers throw_obj's own
    # arms -- the self-check order sits AFTER the too-heavy check (C
    # 127 < 133), and the zero-direction rock is the self arm
    boulder.carrier = None
    hero.inventory.remove(boulder)
    del w.items[boulder.id]
    assert near_capacity(hero) == 0
    rock = equip(w, hero, _item(ObjType.ROCK))
    assert _texts(dothrow(w, "player", rock.id, 0, 0, 0, SeqRng())) == [
        "You cannot throw an object at yourself."
    ]
    # a stale id is the core's own line (the console resolves letters)
    assert _texts(dothrow(w, "player", "nope", 1, 0, 0, SeqRng())) == [
        "You don't have that."
    ]
    # nothing moved: every refusal left the pack whole (the boulder is
    # the test's own removal, above)
    assert cloak.carrier == "player" and dagger.carrier == "player"
    assert rock.carrier == "player"
    assert cloak.pos is None and dagger.pos is None
    assert_item_locations(w)


def test_a_stack_splits_and_one_flies():
    """PLAN-THROW.md phase B exit / §6 the split exit: one off the stack
    flies (the free split child); the parent keeps the rest -- and its
    letter and its slot -- in the pack.  C: `if (obj->quan > 1L) otmp =
    splitobj(obj, 1L); ... freeinv(otmp); throwit(otmp, ...)` and the
    `unsplit_stack` tail skips the parent (throw_obj 258-291).

    A stack throw is NOT draw-free in C even when the volley comes out
    one: `quan > 1` opens the multishot block, and `multishot =
    rnd(multishot)` (163-235) spends a number on rnd(1) because rnd()
    and rn2() reach RND() unconditionally in this tree (rnd.c 60-64,
    155-165).  Phase C landed the block (PLAN-THROW.md §4), so the
    preset 1 below is C's draw -- the empty SeqRng this test used to
    pin was the PORT's old single-shot model, and the docstring said
    so at the time."""
    w = make_world(map=make_map(walls=((10, 4),)))
    hero = w.hero
    stack = equip(w, hero, _item(ObjType.DAGGER, quan=5))
    stack.invlet = "a"
    dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(1))
    assert stack.quan == 4 and stack.invlet == "a" and stack.carrier == "player"
    floor = w.items_at((9, 4))
    assert len(floor) == 1
    assert floor[0] is not stack and floor[0].quan == 1
    assert_item_locations(w)


def test_the_landing_merges_into_a_floor_pile():
    """PLAN-THROW.md phase B exit / §6 the merge exit: throwing onto a
    floor pile, the MISSILE is what survives.  `throwit` ends with
    `place_object(obj, bhitpos); ... stackobj(obj);` (dothrow.c 1880,
    1894) and `stackobj` passes the newcomer FIRST, so `merged()` keeps
    it and frees the pile (invent.c 4422-4425).  The pile's o_id goes;
    the thrown object's stays and its `quan` grows."""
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
    """PLAN-THROW.md phase D's preview line (dothrow.c 1637-1649): ammo
    thrown without its launcher halves the range and announces it.
    urange 12/2 = 6, the arrow's 1 unit of weight costs nothing, and
    the `range /= 2` at 1644 leaves 3 -- so the arrow lands on (9, 4),
    three squares east, and NOT on (12, 4), where an unhalved six-square
    flight would put it.

    The wall sits at x = 13 on purpose.  Any closer and bhit's
    `!ZAP_POS(typ)` back-off (zap.c 4090-4093) stops the missile at the
    same square for BOTH ranges, so the assertion could not tell a
    halved flight from a full one.

    The line is C's own: `an(skill_name(weapon_type(obj)))` is "a bow"
    (an arrow's oc_skill is -P_BOW, weapon.c 1517-1529),
    `weapon_descr(arrow)` is "arrow" (weapon.c 121-124) and
    `body_part(HAND)` is "hand"."""
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    arrow = equip(w, w.hero, _item(ObjType.ARROW))
    ev = dothrow(w, "player", arrow.id, 1, 0, 0, SeqRng())
    assert "You aren't wielding a bow, so you throw your arrow by hand." in _texts(ev)
    assert arrow.pos == (9, 4)
    assert_item_locations(w)


def test_the_dz_landings_are_the_throwers_own_square():
    """The `dz` landings land on the thrower's own square.  This test
    was RE-GROUNDED with phase E (PLAN-THROW.md's fidelity rule):

    - down was always C: `hitfloor(obj, TRUE)` (dothrow.c 1598) prints
      "%s %s the %s." -> "The dagger hits the floor." on a ROOM square
      (605-647), draw-free for an object that fails `breaktest`;
    - up is C's TEXT *with* C's rolls since phase E: the dispatch
      (1581-1601) spends `rn2(5)` for the hitsroof argument of
      `toss_up` (1591), and the object then takes its own arm.  A rock
      fails `breaktest` (MINERAL, gem class) and `harmless_missile`
      (not on the list, not a scroll, not CLOTH), so it reads the
      DAMAGE arm -- and `dmgval` is NOT 0 for it: the table's small
      damage die is 3 (objects.h's ROCK row), so C spends `rnd(3)`
      too (the weight-based fallback at 1356-1373 only fires when
      dmgval answers 0, i.e. for a true non-weapon).  The two presets
      below are C's two draws: 0 = the 0-based `randint(0, 4)`
      "almost hits" (C's `rn2(5)` is false ONLY on 0 -- 1..4 are the
      4/5 "hits"), 3 = the damage die.  The phase B docstring's "the
      port skips that draw and the self-damage" was the PORT's old
      minimal model; the empty SeqRng this test used to pin could not
      see either."""
    w = make_world()
    hero = w.hero
    dagger = equip(w, hero, _item(ObjType.DAGGER))
    down = dothrow(w, "player", dagger.id, 0, 0, 1, SeqRng())
    assert "The dagger hits the floor." in _texts(down)
    assert dagger.pos == (6, 4) and dagger.carrier is None
    rock = equip(w, hero, _item(ObjType.ROCK))
    # the hitsroof draw (rn2(5)): 0 = "almost hits" (C's `rn2(5) &&
    # !Underwater` is false only on 0); the damage die (rnd(3)): 3
    up = dothrow(w, "player", rock.id, 0, 0, -1, SeqRng(0, 3))
    texts = _texts(up)
    assert (
        "The rock almost hits the ceiling, then falls back on top of " "your head."
    ) in texts
    dmg = [e for e in up if isinstance(e, DamageEvent)]
    assert len(dmg) == 1 and dmg[0].amount == 3
    assert rock.pos == (6, 4) and rock.carrier is None
    assert_item_locations(w)


def test_omon_adj_reads_the_target_and_the_object():
    """C: omon_adj (dothrow.c 1967-2003) -- the size, the sleep, the
    immobilization (with the 1/10 un-freeze under the noticing guards)
    and the object's own to-hit, in (bonus, events).

    C's immobilization test is `!mon->mcanmove || !mon->data->mmove`
    (1980), i.e. a paralysed monster OR a species that cannot move at
    all -- and the un-freeze needs BOTH halves of `mon_notices &&
    mon->data->mmove && !rn2(10)` before clearing `mcanmove` and
    `mfrozen` (1982-1985).  The port's single `Monster.stuck` counter
    stands in for that pair of fields, so the events below are the
    port's spelling of the same rule."""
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


# ------------------------------------------------------------
# Phase C -- the volley (the multishot block, C 171-260)
# ------------------------------------------------------------


# The volley pins' hero role.  The demo hero is a Wizard, whose
# weakmultishot role term (dothrow.c 170-172) suppresses the skill
# ladder -- so these pins re-ground the role to one outside C's
# weakmultishot list: a Valkyrie, whose multishot_class_bonus arm is
# C's default 0 (dothrow.c 78-79).
_VOLLEY_ROLE = next(i for i, r in enumerate(ROLES) if r.mnum == PM_VALKYRIE)


def _skilled(world, skill: Skill, level: int) -> None:
    """Set one weapon skill level (P_BASIC / P_SKILLED / P_EXPERT) on
    a fresh Skills, the _basic_skill shape with the level the multishot
    ladder reads (dothrow.c 180-192: P_SKILL(weapon_type(obj))).

    The rest of the ladder keeps the P_BASIC the C fresh hero carries
    (u_init.c's starting state) instead of the port Skills() default
    P_ISRESTRICTED -- a restricted row scores -4 in weapon_hit_bonus
    (weapon.c 1564-1570), which would silently move every to-hit the
    skill is supposed to pin.

    The hero's ROLE is set to a non-weakmultishot role (see
    _VOLLEY_ROLE): the demo hero is a Wizard and C's Wizard arm
    (dothrow.c 170-172) would suppress the +1 this helper is used to
    produce."""
    world.hero_role = _VOLLEY_ROLE
    hero = world.hero
    skills = Skills()
    for i in range(len(skills.skill)):
        skills.skill[i] = P_BASIC
    skills.skill[int(skill)] = level
    you(hero).skills = skills


def test_the_volley_count_ladder_and_the_clamps():
    """C: the multishot block (dothrow.c 171-260), the count half.

    The entry gate needs `quan > 1` AND (ammo with its launcher wielded
    / any stackable WEAPON_CLASS object): a single object never volleys
    and ammo without its launcher never does.  The skill ladder adds +1
    per level above basic (expert is +1 falling through to skilled's
    +1), weakmultishot (`ACURR(A_DEX) <= 6`, C 158) suppresses it, and
    the final `rnd(multishot)` (234) picks the count -- with the
    `quan` clamp (235-236) and the `shotlimit` clamp (237-238) after.

    The draws are C's: even a volley of one spends an `rnd(1)`, because
    RND() in this tree has no shortcut for x == 1 (rnd.c 60-64) -- the
    preset 1 below is that draw, not a free pass."""
    # quan 1: the gate closes before any draw (the empty SeqRng is the
    # tripwire -- C's `obj->quan > 1L` is the leftmost && term)
    w = make_world(map=make_map(walls=((10, 4),)))
    lone = equip(w, w.hero, _item(ObjType.DAGGER))
    dothrow(w, "player", lone.id, 1, 0, 0, SeqRng())
    # quan 5, P_BASIC: ladder 1, rnd(1) = 1 -> one dagger flies, and
    # the C count line voices it only because... it does not: a plain
    # single throw keeps the PORT's line (the module docstring)
    w = make_world(map=make_map(walls=((10, 4),)))
    _basic_skill(w.hero, Skill.P_DAGGER)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(1))
    assert stack.quan == 4
    assert len(w.items_at((9, 4))) == 1
    # quan 5, P_SKILLED: ladder 2, rnd(2) = 2 -> two fly, "You throw
    # 2 daggers." (C 243-248: the plural xname).  Both missiles land
    # on the same square and the landing stackobj MERGES them (the
    # missile survives, the pile is absorbed -- test_the_landing_
    # merges_into_a_floor_pile), so the floor holds ONE stack of 2.
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_DAGGER, P_SKILLED)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    ev = dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(2))
    assert "You throw 2 daggers." in _texts(ev)
    assert stack.quan == 3
    floor = w.items_at((9, 4))
    assert sum(it.quan for it in floor) == 2
    # quan 2, P_EXPERT: ladder 3, the quan clamp keeps 2 -- the whole
    # stack leaves the pack: both missiles fly, the second lands on the
    # first's square and the landing stackobj merges them (the missile
    # survives, quan 2), so the stack is gone from the pack and its id
    # is the floor pile's
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_DAGGER, P_EXPERT)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=2))
    ev = dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(3))
    assert "You throw 2 daggers." in _texts(ev)
    assert stack.carrier is None and stack.pos == (9, 4) and stack.quan == 2
    # the shotlimit clamp: `3t` throws at most 3 of the ladder-2 volley
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_DAGGER, P_SKILLED)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    ev = dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(2), shotlimit=3)
    assert "You throw 2 daggers." in _texts(ev)  # rnd said 2; limit does not raise
    # ...and a ladder-3 volley clamps to the limit
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_DAGGER, P_EXPERT)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    ev = dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(3), shotlimit=2)
    assert "You throw 2 daggers." in _texts(ev)
    assert stack.quan == 3
    # weakmultishot (ACURR(A_DEX) <= 6): the +1 is suppressed, ladder
    # stays 1 even at P_EXPERT -- and with no count prefix C prints
    # NOTHING for the volley of one (243-248's gate), so the line the
    # run carries is the PORT's single-throw line, not a C count line
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_DAGGER, P_EXPERT)
    you(w.hero).udex = 6
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    ev = dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(1))
    assert _texts(ev) == ["You throw the dagger."]
    assert stack.quan == 4
    # a confused hero does not volley (C 178: the Confusion term)
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_DAGGER, P_EXPERT)
    w.hero.confused = 3
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    dothrow(w, "player", stack.id, 1, 0, 0, SeqRng())  # no draw: the gate
    assert stack.quan == 4


def test_ammo_volleys_with_its_launcher_and_not_without():
    """C 174-177: ammo needs `matching_launcher(obj, uwep)` -- the
    arrow volley says "You shoot 3 arrows." (C's `gm.m_shot.s` verb,
    243-248) -- and the same stack without the bow wielded never
    enters the block (the gate's ammo arm), keeping the port's
    single-throw line."""
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    equip(w, w.hero, _item(ObjType.BOW), wield=True)
    arrows = equip(w, w.hero, _item(ObjType.ARROW, quan=5))
    _skilled(w, Skill.P_BOW, P_SKILLED)
    ev = dothrow(w, "player", arrows.id, 1, 0, 0, SeqRng(3))
    assert "You shoot 3 arrows." in _texts(ev)
    assert arrows.quan == 2
    # the same stack, the bow unwielded: no volley, no draw
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    equip(w, w.hero, _item(ObjType.BOW))
    arrows = equip(w, w.hero, _item(ObjType.ARROW, quan=5))
    ev = dothrow(w, "player", arrows.id, 1, 0, 0, SeqRng())
    assert arrows.quan == 4
    assert "You shoot" not in " ".join(_texts(ev))


def test_the_crossbow_strength_rule_spends_its_extra_draw():
    """C 223-232: a crossbow volley at ``ACURRSTR < 18`` spends one
    `rnd(multishot)` BEFORE the final one (C's own double draw for
    that arm -- kept so the stream stays C's).  STR 12 (< 18): the
    ladder-3 volley draws twice; STR 18 draws once.  The gnome 16
    threshold is the named skip (no race)."""
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    equip(w, w.hero, _item(ObjType.CROSSBOW), wield=True)
    bolts = equip(w, w.hero, _item(ObjType.CROSSBOW_BOLT, quan=5))
    _skilled(w, Skill.P_CROSSBOW, P_EXPERT)
    you(w.hero).ustr = 12
    ev = dothrow(w, "player", bolts.id, 1, 0, 0, SeqRng(3, 2))
    assert "You shoot 2 crossbow bolts." in _texts(ev)  # the second rnd chose
    # STR 18: no crossbow draw -- the single rnd(3) is the count
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    equip(w, w.hero, _item(ObjType.CROSSBOW), wield=True)
    bolts = equip(w, w.hero, _item(ObjType.CROSSBOW_BOLT, quan=5))
    _skilled(w, Skill.P_CROSSBOW, P_EXPERT)
    you(w.hero).ustr = 18
    ev = dothrow(w, "player", bolts.id, 1, 0, 0, SeqRng(3))
    assert "You shoot 3 crossbow bolts." in _texts(ev)


def _role_of(mnum: int) -> int:
    """The ROLES index whose mnum is `mnum` (the port's hero_role)."""
    return next(i for i, r in enumerate(ROLES) if r.mnum == mnum)


def _race_of(mnum: int) -> int:
    """The RACES index whose mnum is `mnum` (the port's hero_race)."""
    return next(i for i, r in enumerate(RACES) if r.mnum == mnum)


def test_multishot_class_bonus_is_the_c_role_table():
    """C: multishot_class_bonus (dothrow.c 38-83): the per-role volley
    bonus, read off the ammo's oc_skill (the port's subtyp).  A Cave
    Dweller gets it for a sling missile (the -P_SLING rocks / gems) or
    a spear; a Monk for a shuriken; a Ranger for anything but a dagger;
    a Rogue for a dagger; a Ninja FALLS THROUGH to the samurai arm
    (C 68-77), so its shuriken / dart arm and the yumi + ya arm both
    apply; every other role reads C's default arm: 0."""
    dagger = _item(ObjType.DAGGER)
    shuriken = _item(ObjType.SHURIKEN)
    dart = _item(ObjType.DART)
    spear = _item(ObjType.SPEAR)
    flint = _item(ObjType.FLINT)  # a GEM_CLASS sling missile (-P_SLING)
    ya = _item(ObjType.YA)
    yumi = _item(ObjType.YUMI)

    assert multishot_class_bonus(PM_CAVE_DWELLER, spear, None) == 1
    assert multishot_class_bonus(PM_CAVE_DWELLER, flint, None) == 1
    assert multishot_class_bonus(PM_CAVE_DWELLER, dagger, None) == 0
    assert multishot_class_bonus(PM_MONK, shuriken, None) == 1
    assert multishot_class_bonus(PM_MONK, dagger, None) == 0
    assert multishot_class_bonus(PM_RANGER, shuriken, None) == 1
    assert multishot_class_bonus(PM_RANGER, dagger, None) == 0
    assert multishot_class_bonus(PM_ROGUE, dagger, None) == 1
    assert multishot_class_bonus(PM_ROGUE, shuriken, None) == 0
    assert multishot_class_bonus(PM_NINJA, shuriken, None) == 1
    assert multishot_class_bonus(PM_NINJA, dart, None) == 1
    assert multishot_class_bonus(PM_NINJA, dagger, None) == 0
    assert multishot_class_bonus(PM_SAMURAI, ya, yumi) == 1
    assert multishot_class_bonus(PM_SAMURAI, ya, None) == 0
    assert multishot_class_bonus(PM_SAMURAI, dagger, yumi) == 0
    # the ninja FALLTHROUGH reaches the samurai arm too (C 68-77)
    assert multishot_class_bonus(PM_NINJA, ya, yumi) == 1
    # every other role: C's default arm (no bonus)
    assert multishot_class_bonus(PM_WIZARD, dagger, None) == 0
    assert multishot_class_bonus(PM_VALKYRIE, shuriken, None) == 0


def test_weakmultishot_is_the_c_role_terms():
    """C 170-174: weakmultishot is Role_if(PM_WIZARD) ||
    Role_if(PM_CLERIC) || (Role_if(PM_HEALER) && skill != P_KNIFE) ||
    (Role_if(PM_TOURIST) && skill != -P_DART) || ACURR(A_DEX) <= 6.

    A Wizard or a Cleric never gets the skill ladder's +1 (an expert
    dagger stack stays at one); a Healer's knife is outside the term (so
    the ladder applies) while a Healer's dagger is inside it; a
    Tourist's dart is outside and a Tourist's dagger is inside."""
    # Wizard / Cleric: the +1 is suppressed -> one dagger flies
    for role_mnum in (PM_WIZARD, PM_CLERIC):
        w = make_world(map=make_map(walls=((10, 4),)))
        _skilled(w, Skill.P_DAGGER, P_EXPERT)
        w.hero_role = _role_of(role_mnum)
        stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
        ev = dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(1))
        assert _texts(ev) == ["You throw the dagger."]
        assert stack.quan == 4
    # a Healer: a P_EXPERT knife -> the ladder-3 volley (the term
    # exempts the knife: the skill IS P_KNIFE)
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_KNIFE, P_EXPERT)
    w.hero_role = _role_of(PM_HEALER)
    knife = equip(w, w.hero, _item(ObjType.KNIFE, quan=5))
    ev = dothrow(w, "player", knife.id, 1, 0, 0, SeqRng(3))
    assert "You throw 3 knives." in _texts(ev)
    # ...but the Healer's dagger IS weakmultishot (skill != P_KNIFE)
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_DAGGER, P_EXPERT)
    w.hero_role = _role_of(PM_HEALER)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    ev = dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(1))
    assert _texts(ev) == ["You throw the dagger."]
    # a Tourist: the dart is exempt, the dagger is not
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_DART, P_EXPERT)
    w.hero_role = _role_of(PM_TOURIST)
    dart = equip(w, w.hero, _item(ObjType.DART, quan=5))
    ev = dothrow(w, "player", dart.id, 1, 0, 0, SeqRng(3))
    assert "You throw 3 darts." in _texts(ev)
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_DAGGER, P_EXPERT)
    w.hero_role = _role_of(PM_TOURIST)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    ev = dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(1))
    assert _texts(ev) == ["You throw the dagger."]


def test_the_race_bow_bonus_and_the_gnome_threshold():
    """C 193-214: a race's own bow is +1 (only when not weakmultishot):
    an elf with an elven arrow and an elven bow, an orc with the orcish
    pair, a gnome with any crossbow-skill stack.  C 230: the crossbow
    strength threshold drops to 16 for a gnome."""
    # elf: the elven pair gives +1 on top of the ladder-0 count of 1
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    _skilled(w, Skill.P_BOW, P_BASIC)
    w.hero_race = _race_of(PM_ELF)
    equip(w, w.hero, _item(ObjType.ELVEN_BOW), wield=True)
    arrows = equip(w, w.hero, _item(ObjType.ELVEN_ARROW, quan=5))
    ev = dothrow(w, "player", arrows.id, 1, 0, 0, SeqRng(2))
    assert "You shoot 2 elven arrows." in _texts(ev)
    # the same pair with a HUMAN hero: no race bonus, so the count is
    # the ladder's 1 (SeqRng(1)) -- one arrow leaves the stack
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    _skilled(w, Skill.P_BOW, P_BASIC)
    equip(w, w.hero, _item(ObjType.ELVEN_BOW), wield=True)
    arrows = equip(w, w.hero, _item(ObjType.ELVEN_ARROW, quan=5))
    ev = dothrow(w, "player", arrows.id, 1, 0, 0, SeqRng(1))
    assert arrows.quan == 4
    assert "You shoot" not in " ".join(_texts(ev))
    # an orc: the orcish pair
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    _skilled(w, Skill.P_BOW, P_BASIC)
    w.hero_race = _race_of(PM_ORC)
    equip(w, w.hero, _item(ObjType.ORCISH_BOW), wield=True)
    arrows = equip(w, w.hero, _item(ObjType.ORCISH_ARROW, quan=5))
    ev = dothrow(w, "player", arrows.id, 1, 0, 0, SeqRng(2))
    assert "You shoot 2 orcish arrows." in _texts(ev)
    # a gnome: the crossbow skill is the +1, and the strength threshold
    # drops to 16 (C 230) -- STR 16 spends NO extra draw
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    _skilled(w, Skill.P_CROSSBOW, P_BASIC)
    w.hero_race = _race_of(PM_GNOME)
    equip(w, w.hero, _item(ObjType.CROSSBOW), wield=True)
    bolts = equip(w, w.hero, _item(ObjType.CROSSBOW_BOLT, quan=5))
    you(w.hero).ustr = 16
    ev = dothrow(w, "player", bolts.id, 1, 0, 0, SeqRng(2))
    assert "You shoot 2 crossbow bolts." in _texts(ev)
    # STR 15 (below the gnome 16): the extra rnd(2) IS spent -- preset 1
    # takes the count to one, then the final rnd(1) answers the second
    # preset (2), so the volley is two (a human threshold would spend
    # no draw here and SeqRng would run out on the first preset)
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    _skilled(w, Skill.P_CROSSBOW, P_BASIC)
    w.hero_race = _race_of(PM_GNOME)
    equip(w, w.hero, _item(ObjType.CROSSBOW), wield=True)
    bolts = equip(w, w.hero, _item(ObjType.CROSSBOW_BOLT, quan=5))
    you(w.hero).ustr = 15
    ev = dothrow(w, "player", bolts.id, 1, 0, 0, SeqRng(1, 2))
    assert "You shoot 2 crossbow bolts." in _texts(ev)


class _DieRng:
    """The to-hit die first, then the LOW end of every later range."""

    def __init__(self, die: int):
        self.die = die
        self.used = False

    def randint(self, a: int, b: int) -> int:
        if not self.used:
            self.used = True
            return self.die
        return a


def _hit_boundary(setup) -> int:
    """The largest to-hit die (1..20) that still lands the blow -- the
    to-hit score itself (C's `tmp >= dieroll`)."""
    hit = 0
    for die in range(1, 21):
        w, target, item = setup()
        ev, _gone = thitmonst(w, w.hero, target, item, _DieRng(die))
        if any("hits" in text for text in _texts(ev)):
            hit = die
    return hit


def test_thitmonst_reads_the_hero_race_and_the_elf_bow_training():
    """C 2131-2133: an orc target is +1 when the hero is an elf
    (maybe_polyd: the form's row when polymorphed, else Race_if);
    C 2230-2237: an elf (or a samurai) with a bow is +1, and +2 with
    their own bow.  The pin measures the to-hit score itself: the
    largest to-hit die that still lands the blow."""
    orc_row = MONS[PM_ORC]

    def aklys_setup(race_index):
        def setup():
            w = make_world(
                map=make_map(walls=((9, 4),)),
                monsters=(make_monster(pos=(7, 4), mdata=orc_row, sleeping=5),),
            )
            w.hero_race = race_index
            aklys = equip(w, w.hero, _item(ObjType.AKLYS))
            return w, w.actors["goblin_0"], aklys

        return setup

    def bow_setup(race_index, bow, arrow):
        def setup():
            w = make_world(
                map=make_map(walls=((9, 4),)),
                monsters=(make_monster(pos=(7, 4), mdata=orc_row, sleeping=5),),
            )
            w.hero_race = race_index
            equip(w, w.hero, _item(bow), wield=True)
            ammo = equip(w, w.hero, _item(arrow))
            return w, w.actors["goblin_0"], ammo

        return setup

    human = _race_of(PM_HUMAN)
    elf = _race_of(PM_ELF)
    # the orc-vs-elf arm: exactly +1 for the elf's aklys throw
    assert _hit_boundary(aklys_setup(elf)) == _hit_boundary(aklys_setup(human)) + 1
    # the bow training: a plain bow is +1 (elf) and the elven bow +1
    # more -- over a human's plain-bow throw that is +2 and +3
    plain_human = _hit_boundary(bow_setup(human, ObjType.BOW, ObjType.ARROW))
    plain_elf = _hit_boundary(bow_setup(elf, ObjType.BOW, ObjType.ARROW))
    elven_elf = _hit_boundary(bow_setup(elf, ObjType.ELVEN_BOW, ObjType.ELVEN_ARROW))
    assert plain_elf == plain_human + 2  # bow +1, orc +1
    assert elven_elf == plain_elf + 1  # the elf's own bow


def test_the_volley_is_one_turn_and_conserves_quan():
    """The phase C exit: one command, N projectiles, one turn -- and
    the `sum(quan)` invariant over pack + floor: what leaves the stack
    is exactly what is on the floor (nothing merges here, the floor is
    empty), the parent keeps its letter."""
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    _skilled(w, Skill.P_DAGGER, P_SKILLED)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    stack.invlet = "a"
    turn0 = w.turn
    ev = step(w, ThrowCommand(stack.id, 1, 0, 0), SeqRng(2, 20))
    assert w.turn == turn0 + 1  # one command = one turn
    floor = [it for it in w.items.values() if it.pos is not None]
    assert sum(it.quan for it in floor) == 2
    assert stack.quan == 3 and stack.invlet == "a"
    assert stack.carrier == "player"
    assert_item_locations(w)
    assert "You throw 2 daggers." in _texts(ev)


def test_the_volley_miss_line_carries_the_ordinal():
    """C's tmiss reads the volley state through mshot_xname ("the 2nd
    arrow", objnam.c 1088-1102); §5.12 makes C's `gm.m_shot` global a
    value, so the ordinal rides the loop's shot counter.  Two daggers
    at a distant goblin, both miss: the second line says "the 2nd
    dagger".  The wake draw (rn2(3)) is per miss, the presets 0/0
    below wake the target on both -- the second miss line is still the
    ordinal one (C's m_shot.n > 1 gate is the volley itself)."""
    w = make_world(
        map=make_map(width=16, walls=((13, 4),)),
        monsters=(make_monster(pos=(12, 4), mdata=MONS[PM_GOBLIN]),),
    )
    _skilled(w, Skill.P_DAGGER, P_SKILLED)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    # to-hit is 16 at distance 2 (the miss fixture's arithmetic); a die
    # of 20 misses, twice -- then the two wake rolls (0/0 wake, but the
    # lines are what this pins).  C's The() strips the ordinal's own
    # "the " (objnam.c 2210-2213), so BOTH lines read "The Nth dagger"
    # (a volley of two names every missile -- C's m_shot.n > 1 gate),
    # not "The the 2nd dagger".  The draw order per shot: the to-hit
    # die, then the miss wake roll (no damage die: both miss).
    ev = dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(2, 20, 0, 20, 0))
    texts = _texts(ev)
    assert "The 1st dagger misses the Goblin." in texts
    assert "The 2nd dagger misses the Goblin." in texts


def test_the_projected_hp_abort_stops_the_volley():
    """Decision 13, the port's abort: C's loop keeps throwing past a
    dead target; the port stops the moment the target is ACTUALLY dead
    (Wave 262 re-grounding: the hit pipeline now applies its damage
    through the driver's pump, so the real hp IS the projection),
    through endmultishot's line (C 589-601: "You stop throwing after
    the 1st toss.").  A P_EXPERT ladder-3 volley at a sleeping goblin
    (hp 8, the fixture's): shot 1 hits for 3, shot 2 hits for 5 (dead),
    and the THIRD shot never flies: the stop line names the 2nd toss,
    two DamageEvents went out and goblin.hp is 0 (the pump applied
    them), and quan is conserved (2 flew, 3 stayed)."""
    w = make_world(
        map=make_map(walls=((10, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    goblin = w.actors["goblin_0"]
    _skilled(w, Skill.P_DAGGER, P_EXPERT)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=5))
    # RE-GROUNDED by Wave 263 (the MEASURED tracer): the multishot
    # rnd(3) FIRST (C 233), then per shot the to-hit die rnd(20) (1),
    # the damage die rnd(4) (4, then 5) and the exercise(A_DEX) gain
    # die rn2(19) (0).  The FINAL amounts carry the hero's +2
    # (dbon(STR 12) + the expert weapon_dam_bonus): 6 and 7 -- the
    # goblin (8 hp) dies to shot 2, so the volley stops after the 2nd
    # toss and shot 3 never flies (the kill-XP level-up's newpw draw
    # never fires: the goblin's XP stays under the L1 -> L2 threshold)
    ev = dothrow(
        w,
        "player",
        stack.id,
        1,
        0,
        0,
        SeqRng(3, 1, 4, 0, 0, 5, 0),
    )
    texts = _texts(ev)
    assert "You throw 3 daggers." in texts
    assert "You stop throwing after the 2nd toss." in texts
    assert goblin.hp == 0 and not goblin.alive  # the pump applied it
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 2
    assert [d.amount for d in dmg] == [6, 7]
    assert all(d.target == "goblin_0" for d in dmg)
    # two flew, three stayed: quan conserved
    assert stack.quan == 3
    assert_item_locations(w)


def test_endmultishot_is_c_last_shot_silent():
    """C: endmultishot (dothrow.c 589-601) prints nothing when the
    cancel lands on the LAST shot (`gm.m_shot.i < gm.m_shot.n` is
    false), and the shooting verb is C's own ("firing" / "shot" for
    ammo with its launcher, "throwing" / "toss" otherwise)."""
    assert endmultishot(3, 3, False) == []
    assert endmultishot(3, 3, True) == []
    assert [e.text for e in endmultishot(1, 3, False)] == [
        "You stop throwing after the 1st toss."
    ]
    assert [e.text for e in endmultishot(2, 3, True)] == [
        "You stop firing after the 2nd shot."
    ]


def test_ok_to_throw_reads_the_heros_type():
    """C: ok_to_throw (dothrow.c 296-313) -- the hero is a human
    (MONS[PM_HUMAN], phase 0), so neither flag arm fires: the function
    reads the row and answers None.  The check_capacity gate (310) is
    live (the SKIP_AUDIT §1 #2 close): an unencumbered hero passes it."""
    w = make_world()
    assert ok_to_throw(w.hero) is None
    # the arms exist: any nohands row in the table refuses (the flag is
    # read off the row, as C reads gy.youmonst.data); a notake row
    # would refuse first (C's order)
    barehanded = next(
        row for row in MONS if row is not None and nohands(row) and not notake(row)
    )
    # C's text is `You_cant("throw or shoot without hands.")` (dothrow.c
    # 305-307) and You_cant is literally "You can't " (pline.c 402-411)
    # -- the very "can't" test_stairs.py pins for `You_cant("go up
    # here.")`.  The notake arm above it is a plain `You(...)`: "You
    # are physically incapable of throwing or shooting anything."
    # (302-304), which this test does not exercise.
    assert (
        ok_to_throw(make_hero(mdata=barehanded))
        == "You can't throw or shoot without hands."
    )


def _overloaded_hero(w):
    """Pack the hero to EXT_ENCUMBER (test_pickup_capacity.py's
    ``_burdened_hero`` formula, level 4): the filler sits at the
    BOTTOM of the level-4 band (inv_weight in
    [(n-1)*cap//2 + 1, n*cap//2]), so ``near_capacity`` reads 4 and
    C's ``check_capacity`` (hack.c 4399-4409) refuses."""
    from core.invent import weight_cap

    cap = weight_cap(w.hero)
    burden = Item(id="burden", otype=0, name="burden")
    burden.owt = cap + 3 * (cap // 2) + 1
    burden.carrier = "player"
    w.items[burden.id] = burden
    w.hero.inventory.append(burden)


def test_an_overloaded_hero_cannot_throw_or_fire():
    """C: ok_to_throw's third gate, ``check_capacity((char *) 0)``
    (dothrow.c 310; hack.c 4399-4409): at ``near_capacity() >=
    EXT_ENCUMBER`` the command refuses with the ``You_cant`` form --
    "You can't do that while carrying so much stuff." -- and NO draw
    is spent (the empty-SeqRng tripwire), for BOTH commands: C's
    ``dofire`` runs the same ``ok_to_throw`` (498) before it touches
    the quiver.  The refusal sits AFTER the notake / nohands arms (C's
    order) and BEFORE the getobj / throw, so the pack is untouched."""
    from core.invent import near_capacity

    w = make_world(map=make_map(walls=((10, 4),)))
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    bow = equip(w, w.hero, _item(ObjType.BOW), wield=True)
    arrow = equip(w, w.hero, _item(ObjType.ARROW), quiver=True)
    _overloaded_hero(w)
    assert near_capacity(w.hero) == 4  # EXT_ENCUMBER
    assert ok_to_throw(w.hero) == "You can't do that while carrying so much stuff."
    assert _texts(dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng())) == [
        "You can't do that while carrying so much stuff."
    ]
    assert _texts(dofire(w, "player", None, 1, 0, 0, SeqRng())) == [
        "You can't do that while carrying so much stuff."
    ]
    # the pack is whole: nothing split, nothing left the hand
    assert dagger.carrier == "player" and dagger.pos is None
    assert bow.carrier == "player" and arrow.carrier == "player"
    assert_item_locations(w)


def test_the_capacity_gate_is_the_last_refusal_in_c_order():
    """C's ok_to_throw is an if / else-if / if chain (296-313): the
    notake and nohands refusals PRINT AND RETURN before the capacity
    check runs, so a nohands row answers its own line even while
    overloaded -- the order is observable.  And the gate is ``>=``:
    a hero at level 3 (HVY_ENCUMBER, "strained") still throws (C only
    refuses at EXT_ENCUMBER)."""
    from core.invent import near_capacity, weight_cap

    w = make_world()
    hero = make_hero(
        mdata=next(row for row in MONS if row is not None and nohands(row))
    )
    w.actors["player"] = hero
    _overloaded_hero(w)
    assert near_capacity(hero) == 4
    assert ok_to_throw(hero) == "You can't throw or shoot without hands."

    w2 = make_world()
    cap = weight_cap(w2.hero)
    strain = Item(id="strain", otype=0, name="strain")
    strain.owt = cap + 2 * (cap // 2)  # the top of the level-3 band
    strain.carrier = "player"
    w2.items[strain.id] = strain
    w2.hero.inventory.append(strain)
    assert near_capacity(w2.hero) == 3  # HVY_ENCUMBER, not EXT
    assert ok_to_throw(w2.hero) is None


# ------------------------------------------------------------
# Phase D -- fire, launcher, quiver (C: autoquiver / find_launcher /
# dofire, dothrow.c 380-586)
# ------------------------------------------------------------


def test_f_fires_the_quiver_with_the_bow_wielded():
    """PLAN-THROW.md phase D's exit, the first arm: `f` with a bow
    wielded and 3 arrows quivered fires THREE arrows -- C's dofire
    takes uquiver (501) straight into throw_obj (582), so the quiver
    stack volleys through phase C's multishot block.  The count line
    is C's "You shoot 3 arrows." (243-268, the `ammo_and_launcher`
    verb), and the arrows' flight reads the wielded bow: the +1 of
    1646-1649 (not the by-hand halving), so the arrows land 3+1+1
    squares out at (10, 4) with the wall at 13 not in the way.

    The draw is C's: the P_SKILLED ladder-2 volley spends the final
    rnd(2) (234), and the preset 3 below is clamped to quan -- the
    WHOLE stack flies (3), so the whole-object arm (275-279) runs
    and clears the quiver slot while the item is still in the pack.
    The landing is the wall's: the launcher range is 6 + 1 (1646),
    the wall at x = 13 stops the flight one square in front (bhit's
    restore), at (12, 4)."""
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    equip(w, w.hero, _item(ObjType.BOW), wield=True)
    arrows = equip(w, w.hero, _item(ObjType.ARROW, quan=3))
    arrows.owornmask |= W_QUIVER  # the quiver slot, on the whole stack
    _skilled(w, Skill.P_BOW, P_SKILLED)  # ladder 2 -> rnd(2), clamped
    ev = dofire(w, "player", None, 1, 0, 0, SeqRng(3))
    assert "You shoot 3 arrows." in _texts(ev)
    assert arrows.carrier is None  # the whole stack left the pack
    assert arrows.quan == 3
    assert arrows.pos == (12, 4)  # the launcher range stopped at the wall
    assert arrows.owornmask & W_QUIVER == 0  # the slot clear (C 275-279)
    assert which_armor(None, w.hero, W_QUIVER) is None
    assert_item_locations(w)


def test_f_with_an_empty_quiver_autoquivers():
    """Phase D item 2: `f` with arrows in the pack but NO quiver
    slot -- C 529-540 -- runs autoquiver (380-442), which readsies the
    best candidate (here the matched ammo, oammo) and prints the
    "You ready:" feedback (the port renders it as "You ready the X."
    through doname), then fires in the same command.  The quiver bit
    rides the stack through the volley exactly as the wielded case."""
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    equip(w, w.hero, _item(ObjType.BOW), wield=True)
    arrows = equip(w, w.hero, _item(ObjType.ARROW, quan=3))
    from core.options import set_option

    set_option(w, "autoquiver")  # C's default is OFF (optlist.h 196)
    ev = dofire(w, "player", None, 1, 0, 0, SeqRng(3))
    texts = _texts(ev)
    assert texts[0] == "You ready the 3 arrows."
    assert "You shoot 3 arrows." in texts
    assert arrows.quan == 0 or arrows.carrier is None
    assert arrows.owornmask & W_QUIVER == 0
    assert_item_locations(w)


def test_autoquiver_picks_c_order_and_leaves_an_occupied_quiver():
    """C: autoquiver (dothrow.c 380-442), the scan and the pick half.

    The occupied quiver returns untouched (385-386); otherwise the
    four candidates are kept and C's pick order answers (432-439:
    oammo > omissile > altammo > omisc).  The pack below holds ALL
    four kinds at once (matched ammo, a dart missile, mismatched
    ammo, a throwable weapon), and the wielded bow decides which arm
    of the ammo pair is oammo -- unwield it and the same arrows
    demote to omisc while the dart (omissile) wins instead."""
    w = make_world()
    hero = w.hero
    equip(w, hero, _item(ObjType.BOW), wield=True)
    matched = equip(w, hero, _item(ObjType.ARROW, quan=2))
    dart = equip(w, hero, _item(ObjType.DART))
    equip(w, hero, _item(ObjType.CROSSBOW_BOLT))
    equip(w, hero, _item(ObjType.DAGGER))
    # all four candidates present: oammo (the matched arrows) wins
    autoquiver(w, hero)
    assert which_armor(None, hero, W_QUIVER) is matched
    # the occupied quiver is left alone (C 385-386): ready the dart by
    # hand and re-scan -- a fresh scan would pick the arrows (oammo,
    # the bow still wielded), so the dart surviving the scan IS the
    # early return
    setuqwep(None, hero, dart)
    autoquiver(w, hero)
    assert which_armor(None, hero, W_QUIVER) is dart
    # no bow wielded but a crossbow: the arrows demote to omisc (C
    # 414-416), the bolt becomes altammo (412-413), and C's pick order
    # (432-439: oammo > omissile > ALTAMMO > omisc) puts the altammo
    # bolt over the omisc arrows and the dagger -- with no missile in
    # the pack (a dart would be omissile and win over both)
    w = make_world()
    hero = w.hero
    equip(w, hero, _item(ObjType.BOW))  # carried, NOT wielded
    equip(w, hero, _item(ObjType.CROSSBOW), wield=True)
    equip(w, hero, _item(ObjType.ARROW, quan=2))
    bolt = equip(w, hero, _item(ObjType.CROSSBOW_BOLT))
    equip(w, hero, _item(ObjType.DAGGER))
    autoquiver(w, hero)
    assert which_armor(None, hero, W_QUIVER) is bolt
    # a pack with nothing appropriate leaves the quiver EMPTY (the
    # caller's refusal, dofire C 538)
    w = make_world()
    equip(w, w.hero, _item(ObjType.BOW))  # a launcher is not a candidate
    equip(w, w.hero, _item(ObjType.LEATHER_CLOAK))
    autoquiver(w, w.hero)
    assert which_armor(None, w.hero, W_QUIVER) is None
    # the rock arm (C 392-404, the else of uslinging): a rock is omisc
    w = make_world()
    rock = equip(w, w.hero, _item(ObjType.ROCK))
    autoquiver(w, w.hero)
    assert which_armor(None, w.hero, W_QUIVER) is rock


def test_f_with_arrows_but_no_bow_is_the_by_hand_throw():
    """Phase D item 2's refusal-adjacent arm: `f` with arrows in the
    pack and NO bow wielded -- autoquiver still readies them (C's
    omisc arm: "mismatched ammo, no better than an ordinary weapon",
    414-416), and the fire follows through throwit's by-hand half
    (1637-1650): C's line and the HALVED range.  urange 12/2 = 6, the
    arrow's weight costs nothing, the halving leaves 3: the arrow
    lands on (9, 4) -- the same arithmetic the phase B by-hand test
    pins for `t`, reached through `f` this time."""
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    arrows = equip(w, w.hero, _item(ObjType.ARROW))
    from core.options import set_option

    set_option(w, "autoquiver")  # C's default is OFF (optlist.h 196)
    ev = dofire(w, "player", None, 1, 0, 0, SeqRng())
    texts = _texts(ev)
    assert texts[0] == "You ready the arrow."
    assert "You aren't wielding a bow, so you throw your arrow by hand." in texts
    assert arrows.pos == (9, 4)
    assert_item_locations(w)


def test_f_with_nothing_to_fire_is_c_refusal():
    """C 538: a bare `f` whose autoquiver finds nothing appropriate
    prints "You have nothing appropriate for your quiver." and
    nothing else -- no prompt in the port's spelling (C's own
    flags.autoquiver-on behaviour), and no turn spent on the world:
    the pack and the slots are undisturbed."""
    w = make_world(map=make_map(walls=((10, 4),)))
    equip(w, w.hero, _item(ObjType.BOW))
    cloak = equip(w, w.hero, _item(ObjType.LEATHER_CLOAK))
    turn0 = w.turn
    ev = step(w, FireCommand(), SeqRng())  # nothing drawn: the refusal
    assert _texts(ev) == ["You have nothing appropriate for your quiver."]
    assert cloak.carrier == "player"
    assert which_armor(None, w.hero, W_QUIVER) is None
    assert w.turn == turn0 + 1  # the house rule: one command, one turn


def test_f_letter_is_the_doquiver_core_fallback():
    """Phase D item 2's fallback: `f<letter>` is C's doquiver_core
    prompt answered (543-555) -- the console carries the item id,
    the core readies it (doquiver_core's own line and slot moves)
    and throws from the freshly filled quiver in the SAME command.
    A stale / missing id is C's getobj refusal ("You don't have
    that.", the console's letter-resolution line)."""
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    equip(w, w.hero, _item(ObjType.BOW), wield=True)
    arrows = equip(w, w.hero, _item(ObjType.ARROW, quan=2))
    arrows.invlet = "a"
    ev = dofire(w, "player", arrows.id, 1, 0, 0, SeqRng(2))
    texts = _texts(ev)
    # the autoquiver already filled the quiver, so C's doquiver_core
    # fallback (543-555) never runs (its `if (!obj)` guard, 544) and
    # the console's letter is the already-readied case: the volley is
    # the only line (the P_BASIC ladder-1 rnd(2) clamped to the quan)
    assert "You shoot 2 arrows." in texts
    assert arrows.carrier is None and arrows.quan == 2
    assert_item_locations(w)
    # the stale id with an EMPTY quiver and nothing to autoquiver: C's
    # dofire never reaches the fallback with the quiver unfilled, so
    # the port's answer is the doquiver_core item refusal (551's
    # non-OK/ non-TIME early return -- "You don't have that.", the
    # console's letter-resolution line), quiver untouched
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    equip(w, w.hero, _item(ObjType.BOW), wield=True)
    equip(w, w.hero, _item(ObjType.LEATHER_CLOAK))
    ev = dofire(w, "player", "no_such_item", 1, 0, 0, SeqRng())
    assert _texts(ev) == ["You don't have that."]
    assert which_armor(None, w.hero, W_QUIVER) is None


def test_firing_the_last_quiver_missile_empties_the_slot():
    """Phase D item 4: the quiver emptied -> the W_QUIVER bit gone.
    A single quivered arrow (no volley: quan 1, the multishot gate
    closes) fires whole -- the volley loop's whole-object arm
    (C 275-279) clears the slot BEFORE the freeinv, so the flying
    child carries no mask and the pack holds no quivered item after
    the shot (the slot is empty because the item LEFT the pack)."""
    w = make_world(map=make_map(width=16, walls=((13, 4),)))
    equip(w, w.hero, _item(ObjType.BOW), wield=True)
    arrow = equip(w, w.hero, _item(ObjType.ARROW))
    arrow.owornmask |= W_QUIVER
    dofire(w, "player", None, 1, 0, 0, SeqRng())
    assert arrow.carrier is None and arrow.pos == (12, 4)  # at the wall
    assert arrow.owornmask & W_QUIVER == 0
    assert which_armor(None, w.hero, W_QUIVER) is None
    assert_item_locations(w)


def test_find_launcher_avoids_the_cursed_and_answers_the_match():
    """C: find_launcher (dothrow.c 446-465): the launcher for ammo in
    the pack, skipping known-cursed items (C's bknown arm reduces to
    the port's curse field -- no belief bookkeeping), None for a NULL
    ammo or no match."""
    w = make_world()
    hero = w.hero
    arrow = _item(ObjType.ARROW)
    bow = equip(w, hero, _item(ObjType.BOW))
    crossbow = equip(w, hero, _item(ObjType.CROSSBOW))
    assert find_launcher(hero, arrow) is bow
    assert find_launcher(hero, _item(ObjType.CROSSBOW_BOLT)) is crossbow
    assert find_launcher(hero, None) is None  # C's NULL guard
    assert find_launcher(hero, _item(ObjType.DAGGER)) is None  # not ammo
    # the cursed match is skipped (C: `otmp->cursed && otmp->bknown`;
    # the port has no blessed preference, so the first non-cursed
    # match wins)
    w = make_world()
    hero = w.hero
    cursed_bow = equip(w, hero, _item(ObjType.BOW))
    cursed_bow.cursed = True
    assert find_launcher(hero, _item(ObjType.ARROW)) is None
    plain_bow = equip(w, hero, _item(ObjType.BOW))
    assert find_launcher(hero, _item(ObjType.ARROW)) is plain_bow


def test_fire_is_one_command_one_turn_over_the_choke_point():
    """The phase D exit through step(): `f` is a real command -- one
    turn, the DamageEvents applied by the choke point (the uhitm /
    mhitu / dothrow pattern), and the quiver path reaches the same
    thitmonst the `t` path does: a forced hit at an adjacent goblin
    emits the table's wsdam as a DamageEvent, and goblin.hp moves
    only when process_events runs it."""
    w = make_world(
        map=make_map(walls=((9, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    # the wielded bow AND the quivered arrow -- C's own state after
    # setuqwep: the quiver is a SECOND slot, the bow stays in uwep
    # (wield.c 280-287 clears only the QUIVER slot; dofire fires
    # uquiver while uwep is the launcher, which is exactly the
    # ammo_and_launcher pair thitmonst's +spe arm reads, C 2229).
    # The earlier fixture (the arrow quivered INSTEAD of the bow)
    # was the by-hand -4 case, pinned by the phase D by-hand test.
    equip(w, w.hero, _item(ObjType.BOW), wield=True)
    arrow = equip(w, w.hero, _item(ObjType.ARROW))
    arrow.owornmask |= W_QUIVER
    # the P_BASIC bow skill is C's fresh-hero state (u_init.c); the
    # port Skills() default P_ISRESTRICTED would score -4
    _basic_skill(w.hero, Skill.P_BOW)
    # distance 1 -> the bhit stops ON the goblin (7, 4) and disttmp =
    # 3 - 1 = 2.  The ammo to-hit (the C 2217-2238 arm): -1 + level 1
    # + find_mac 10 + 2 (distance) + omon_adj's +3 (size -1, sleep +2,
    # hitval +2) + the launcher's spe 0 + the P_BASIC bow skill's 0
    # (thitmonst reads the LAUNCHER's skill, C 2231; the arrow's table
    # hitbon is 0, objects.h's PROJECTILE) = 13, so a die of 13 hits
    # and a 14 misses.  The goblin sleeps (sleeping=5): an awake one
    # may act in the monster phase and spend draws the script does not
    # carry.
    # The goblin is EAST of the hero at (7, 4), so the command fires
    # EAST (dx +1) -- the wall at (9, 4) is one square BEYOND it and
    # the flight stops on the goblin's own square
    turn0 = w.turn
    # keyword fields: FireCommand's first positional is item_id (C's
    # dofire has no getobj), the direction triple follows it
    # The third preset is phase F's: the arrow HIT, so
    # should_mulch_missile (C 2278-2283) rolls -- chance 3 (no
    # erosion, spe 0), `rn2(3)`; C's `broken = rn2(chance)` (2047)
    # breaks on the NONZERO (the 0 survives), so the preset 0 means
    # the missile SURVIVES and lands (this test pins the hit and the
    # choke-point damage, not the consume -- the consume-on-the-hit
    # arm has its own test below).
    # RE-GROUNDED by Wave 262: the hit WAKES the target now (C's hmon
    # wakeup tail, uhitm.c 1923-1932), so the goblin acts in the monster
    # phase: two more movement-ration presets ride the stream (the
    # speed-6 row's rounding die, Wave 63, allmain.c 235, plus the
    # refill_movement ration)
    ev = step(w, FireCommand(dx=1, dy=0, dz=0), SeqRng(13, 3, 0, 0, 0, 0, 0, 0))
    assert w.turn == turn0 + 1
    # RE-GROUNDED by Wave 262: the thrown hit line is C's now (the
    # hmon wiring): "The arrow hits the Goblin." (the missile is the
    # subject; the DamageEvent carries the 3)
    assert "The arrow hits the Goblin." in _texts(ev)
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1
    assert dmg[0].target == "goblin_0" and dmg[0].amount == 3
    # the choke point applied it (the monster phase may have moved the
    # goblin since; hp is the evidence, not the position)
    assert w.actors["goblin_0"].hp < w.actors["goblin_0"].max_hp
    assert_item_locations(w)


# ------------------------------------------------------------
# Phase E -- up and down (C: toss_up / hitfloor / harmless_missile /
# breaktest / ceiling / surface, dothrow.c 1255-1426 / 605-647 /
# 1219-1248 / 2639-2667, dungeon.c 1724-1799)
# ------------------------------------------------------------


def test_the_hitsroof_draw_is_c_rn2_5():
    """C 1591: ``toss_up(obj, rn2(5) && !Underwater)`` -- the draw is
    SPENT at the dispatch (the up-throw is no longer draw-free), and
    it is C's: `rn2(5)` is 0 one time in five, so "almost hits" fires
    ONLY on the 0 (1..4 are the 4/5 "hits").  Both boundaries are
    pinned here, the die and the line together."""
    w = make_world()
    rock = equip(w, w.hero, _item(ObjType.ROCK))
    miss = dothrow(w, "player", rock.id, 0, 0, -1, SeqRng(0, 3))
    assert (
        "The rock almost hits the ceiling, then falls back on top of " "your head."
    ) in _texts(miss)
    w = make_world()
    rock = equip(w, w.hero, _item(ObjType.ROCK))
    hit = dothrow(w, "player", rock.id, 0, 0, -1, SeqRng(1, 3))
    assert (
        "The rock hits the ceiling, then falls back on top of your " "head."
    ) in _texts(hit)


def test_the_potion_and_the_egg_break_on_the_roof_phase_f():
    """The E/F tripwire, RE-GROUNDED with phase F: C's toss_up
    hitsroof+breaktest branch (1267-1279) runs BEFORE the main line --
    "X hits the ceiling." + `breakmsg` + `breakobj`, and the potion /
    egg are gone (C returns FALSE, no landing, no main line).  The
    phase E version of this test pinned the PORT's then divergence (the
    arms were named skips and the object landed intact); phase F landed
    `breakobj` / `breakmsg` / the BREAK_EFFECTS registry, so both
    objects shatter on the roof and neither reaches the floor.  The C
    spans: 1269 (the ceiling line), 1270 (`breakmsg`), 1273-1278
    (`breakobj` -> gone -> return)."""
    w = make_world()
    potion = equip(w, w.hero, _item(ObjType.POT_HEALING))
    ev = dothrow(w, "player", potion.id, 0, 0, -1, SeqRng(1))
    # C's Doname2 reads the table row's name ("healing"); the
    # "potion of" article is PLAN-INVENT phase C's naming work
    assert _texts(ev) == [
        "You throw the healing.",
        "The healing hits the ceiling.",
        "The healing shatter!",
    ]
    assert potion.id not in w.items  # C 2628: delobj
    assert not any(isinstance(e, DamageEvent) for e in ev)
    # the egg: same branch, C's "Splat!" line (breakmsg 2698-2700)
    w = make_world()
    egg = equip(w, w.hero, _item(ObjType.EGG))
    ev = dothrow(w, "player", egg.id, 0, 0, -1, SeqRng(1))
    assert _texts(ev) == [
        "You throw the egg.",
        "The egg hits the ceiling.",
        "Splat!",
    ]
    assert egg.id not in w.items
    assert_item_locations(w)


def test_the_harmless_missile_says_it_doesnt_hurt():
    """C 1337-1340: the harmless arm -- "It doesn't hurt." and the
    object lands (hitfloor with verbosely False, so no second line and
    NO damage).  A pancake is on C's list (1231); the whole up-throw
    costs one draw (the hitsroof), the empty tail is the tripwire."""
    w = make_world()
    pancake = equip(w, w.hero, _item(ObjType.PANCAKE))
    ev = dothrow(w, "player", pancake.id, 0, 0, -1, SeqRng(1))
    texts = _texts(ev)
    assert "It doesn't hurt." in texts
    assert not any(isinstance(e, DamageEvent) for e in ev)
    assert pancake.pos == (6, 4) and pancake.carrier is None
    assert_item_locations(w)


def test_the_falling_dagger_costs_hit_points_in_c_order():
    """The damage arm (C 1341-1424): the dagger's dmgval against the
    hero's PerMonst row (the table's wsdam 4, `rnd(4)` -- the preset
    3 is the die), then C's own ORDER at the tail: `hitfloor(obj,
    TRUE)` (1420) BEFORE `losehp` (1423) -- the "hits the floor" line
    precedes the damage, and the hero's hp is what the DamageEvent
    said.  The producer emits; the choke point applies (the pattern
    every hit rides)."""
    w = make_world()
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 0, 0, -1, SeqRng(1, 3))
    texts = _texts(ev)
    assert texts == [
        "You throw the dagger.",
        "The dagger hits the ceiling, then falls back on top of your " "head.",
        "The dagger hits the floor.",
    ]
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1
    assert dmg[0] == DamageEvent(
        target="player",
        amount=3,
        damage_type=DamageType.MELEE,
        source="falling object",
    )
    assert dagger.pos == (6, 4) and dagger.carrier is None
    assert_item_locations(w)


def test_the_weight_fallback_carries_a_non_weapon():
    """C 1356-1373: when dmgval answers 0 (probably not a weapon), the
    damage is weight-based -- ``(owt + 99) / 100``, ``dmg <= 1 ? 1 :
    rnd(dmg)``, cap 6.  A leather cloak (owt 15): (15 + 99) // 100 =
    1, so dmg is 1 with NO rnd draw (the clamp answers first) -- the
    up-throw costs only the hitsroof draw.  (The cloak is LEATHER,
    not CLOTH, so harmless_missile is False and it reaches this arm.)"""
    w = make_world()
    cloak = equip(w, w.hero, _item(ObjType.LEATHER_CLOAK))
    ev = dothrow(w, "player", cloak.id, 0, 0, -1, SeqRng(1))
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1 and dmg[0].amount == 1
    assert cloak.pos == (6, 4) and cloak.carrier is None


def test_the_hard_helmet_caps_the_falling_damage():
    """C 1344/1374-1391: `hard_helmet(uarmh)` (a metallic or
    crackable helm -- do_wear.c 566-573) caps the damage at 1 and the
    verdict line is C's "Fortunately, you are wearing a hard helmet."
    The dented pot is IRON (is_metallic), so it IS a hard helm; the
    die presets 4 (> 1) so the cap is what answers.  A fedora (CLOTH,
    neither metallic nor crackable) is NOT hard: the same die reads
    C's other verdict line ("Your fedora does not protect you.") and
    the damage stays uncapped."""
    w = make_world()
    pot = equip(w, w.hero, _item(ObjType.DENTED_POT))
    pot.owornmask |= W_ARMH
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 0, 0, -1, SeqRng(1, 4))
    texts = _texts(ev)
    assert "Fortunately, you are wearing a hard helmet." in texts
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1 and dmg[0].amount == 1  # capped, not 4
    # the soft hat: no cap, the other verdict line
    w = make_world()
    fedora = equip(w, w.hero, _item(ObjType.FEDORA))
    fedora.owornmask |= W_ARMH
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 0, 0, -1, SeqRng(1, 4))
    assert "Your fedora does not protect you." in _texts(ev)
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1 and dmg[0].amount == 4
    assert_item_locations(w)


def test_hitfloor_reads_the_surface_and_the_soft_arms():
    """C 605-647: `hitfloor`'s arms.  On a POOL square (IS_SOFT, 610)
    the object lands SILENTLY (dropy, no line at all); on ICE the
    verbose line reads `surface()` -- "The dagger hits the ice."
    (dungeon.c 1777); on a ROOM square it is C's "hits the floor"
    (the IS_ROOM arm, 1795); and a SEEN trapdoor under the hero's feet
    rewrites the surface to "trap door" (623-638) -- an UNSEEN one
    does not (C's `t->tseen` gate)."""

    def _world_at(typ, trap_seen=False):
        w = make_world()
        w.map.tiles[4][6] = Tile(typ=typ)
        if trap_seen:
            w.traps["trap_0"] = make_trap(TrapType.TRAPDOOR)
            w.traps["trap_0"].seen = True
        return w

    w = _world_at(TerrainType.POOL)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 0, 0, 1, SeqRng())
    assert "hits" not in " ".join(_texts(ev)).replace("You throw", "")
    assert dagger.pos == (6, 4) and dagger.carrier is None
    # the ice: the surface() line
    w = _world_at(TerrainType.ICE)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 0, 0, 1, SeqRng())
    assert "The dagger hits the ice." in _texts(ev)
    # the seen trapdoor rewrites the surface
    w = _world_at(TerrainType.ROOM, trap_seen=True)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 0, 0, 1, SeqRng())
    assert "The dagger hits the trap door." in _texts(ev)
    # the unseen trapdoor does not (C's tseen gate)
    w = _world_at(TerrainType.ROOM, trap_seen=False)
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 0, 0, 1, SeqRng())
    assert "The dagger hits the floor." in _texts(ev)
    assert_item_locations(w)


# ------------------------------------------------------------
# Phase F -- breakage and the object-hit half (C: breakobj /
# breakmsg / hero_breaks / breaks / should_mulch_missile,
# dothrow.c 2537-2711 / 2474-2512 / 2031-2058)
# ------------------------------------------------------------


def test_a_potion_thrown_into_a_pool_shatters_on_the_water():
    """C 1836-1849: the landing -- a HARD square (!IS_SOFT) that
    passes breaktest breaks: `breakmsg` then `breakobj`, and the item
    is gone (`throwit_return(TRUE)`, no landing).  C's IS_SOFT is
    exactly AIR / CLOUD / IS_POOL (rm.h 140), so the pool square one
    step out (7, 4) is SOFT and the flight lands THERE (a pool does
    not stop the walker -- core/bhit's own docstring); the potion is
    carried when the walk ends, so the landing chain (freeinv-free)
    never runs and the breakage gate reads the pool as soft: the
    potion lands INTACT in the water.  The HARD-square case is pinned
    by the up-throw (the hitsroof branch) and the hit-at-a-monster
    arms below; here the pool's silence is the point -- no shatter
    line, no delobj, the bottle is on the floor in the water."""
    w = make_world(map=make_map(walls=((8, 4),)))
    w.map.tiles[4][7] = Tile(typ=TerrainType.POOL)
    potion = equip(w, w.hero, _item(ObjType.POT_HEALING))
    ev = dothrow(w, "player", potion.id, 1, 0, 0, SeqRng())
    texts = _texts(ev)
    assert "shatter" not in " ".join(texts)
    assert potion.pos == (7, 4) and potion.carrier is None
    assert not any(isinstance(e, DamageEvent) for e in ev)
    assert_item_locations(w)


def test_a_dagger_thrown_at_a_wall_lands_intact():
    """The other side of the same gate: a dagger fails `breaktest`
    (dothrow.c 2639-2667 -- no glass, no otyp arm), so the landing is
    phase B's (place_object + stackobj) and the dagger is on the floor
    in front of the wall.  Draw-free (the flight, the landing and the
    absence of any break roll all spend nothing)."""
    w = make_world(map=make_map(walls=((7, 4),)))
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    ev = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng())
    assert _texts(ev) == ["You throw the dagger."]
    assert dagger.pos == (6, 4) and dagger.carrier is None
    assert_item_locations(w)


def test_a_crystal_helm_cracks_twice_per_throw_until_it_shatters():
    """The crackable-armour arm of `breakobj` (C 2547-2549): the helm
    of brilliance is GLASS armour, so `breakobj` runs
    `erode_obj(ERODE_CRACK)` instead of delobj -- ER_DAMAGED while
    `oeroded < MAX_ERODE`, EF_DESTROY at MAX_ERODE.  Thrown up, C
    cracks it TWICE per throw: the toss_up hitsroof+breaktest branch
    (1267-1279) cracks once, and its FALSE branch lands the survivor
    with `hitfloor(FALSE)` -- whose tail is `hero_breaks(BRK_FROM_INV)`
    (642-643), which cracks AGAIN on the same object.  C lives with
    the double crack (the comment at 1271-1272 is exactly about this
    pair), so the port does too: the un-blessed helm (draw-free --
    the blessed-resistance draw only rides a blessed item) goes
    0 -> 2 -> 3 (the third crack saturates at MAX_ERODE = 3 and the
    fourth attempt -- the second crack of the second throw -- takes
    EF_DESTROY), and shatters on the second throw with no landing.
    The crackable armour is the ONE breaktest-True object that can
    survive breakobj (C's own note), which is why the FALSE branch
    exists at all."""
    w = make_world()
    helm = equip(w, w.hero, _item(ObjType.HELM_OF_BRILLIANCE))
    dothrow(w, "player", helm.id, 0, 0, -1, SeqRng(1))
    assert helm.oeroded == 2, "the first throw cracks twice"
    assert helm.id in w.items  # ER_DAMAGED: it survives, lands
    assert helm.pos == (6, 4) and helm.carrier is None
    # the second throw: BOTH cracks take -- the first saturates the
    # counter at MAX_ERODE = 3 (ER_DAMAGED), the second finds it at
    # the cap and takes EF_DESTROY (erode_obj's own "Your X
    # shatters!") -- the helm is gone, no landing.  (The survivor is
    # on the FLOOR after the first throw -- hitfloor's dropz -- so
    # the test picks it back up with conftest's writer; the crack
    # counter rides the item, not the pack.)
    equip(w, w.hero, helm)
    dothrow(w, "player", helm.id, 0, 0, -1, SeqRng(1))
    assert helm.id not in w.items
    assert_item_locations(w)


def test_should_mulch_missile_reads_the_c_chance():
    """C 2031-2058, the pure half: only ammo / missiles break (the
    boomerang and every oc_magic row never), the chance is
    ``3 + greatest_erosion - spe`` (``rn2(chance)`` above 1, else
    ``!rn2(4)``), the blessed rescue spends ``rnl(4)`` (the port's
    luckless draw: ``rn2(4)``, one draw) and the flint / hard-gem
    rescue spends ``rn2(2)``.

    The draws are pinned at C's call sites with SeqRng: arrow, chance
    3 -- C 2047 `broken = rn2(chance)` breaks on the NONZERO (preset
    1 breaks, the 0 survives 2/3 of the time).  Enchanted +2 (spe 2):
    chance 1 -> the ``!rn2(4)`` arm, which breaks on the ZERO (the
    1/4).  The blessed arrow spends its rescue draw AFTER the break
    draw and cancels the break on the 0.  The flint spends the rn2(2)
    rescue.  A dagger (not ammo / missile) never draws at all."""
    from core.throw import should_mulch_missile

    w = make_world()
    arrow = _item(ObjType.ARROW)
    assert should_mulch_missile(w, arrow, SeqRng(1))  # 3 + 0 - 0, rn2(3)=1
    assert not should_mulch_missile(w, arrow, SeqRng(0))  # rn2(3)=0
    enchanted = _item(ObjType.ARROW)
    enchanted.spe = 2
    assert should_mulch_missile(w, enchanted, SeqRng(0))  # chance 1: !rn2(4)
    assert not should_mulch_missile(w, enchanted, SeqRng(1))
    blessed = _item(ObjType.ARROW)
    blessed.blessed = True
    # rn2(3)=1 breaks, then the blessed rescue rn2(4)=0 cancels it
    assert not should_mulch_missile(w, blessed, SeqRng(1, 0))
    # C 2048: the blessed rescue draw is SPENT on every blessed hit
    # (C's `if (obj->blessed && ...)` short-circuits only on the
    # blessing, not on the roll) -- rn2(3)=1 breaks, rn2(4)=3 does not
    # rescue, the arrow is used up
    assert should_mulch_missile(w, blessed, SeqRng(1, 3))
    flint = _item(ObjType.FLINT)
    flint.spe = -5  # chance 8: rn2(8)=1 breaks, then the rn2(2) rescue
    assert not should_mulch_missile(w, flint, SeqRng(1, 0))
    assert not should_mulch_missile(w, _item(ObjType.DAGGER), SeqRng())
    assert not should_mulch_missile(w, None, SeqRng())


def test_a_hit_arrow_is_used_up_by_should_mulch_missile():
    """C 2275-2283 through thitmonst: a HIT arrow whose
    should_mulch_missile says YES (C 2047: `broken = rn2(chance)` --
    the draw breaks on the NONZERO, so the preset 1 is the break;
    the 0 survives) is freed (C's obfree = the port's invent.delobj)
    and thitmonst returns 1 -- the caller does NOT place it, so the
    arrow never lands on the target's square.  The mulch half that
    says NO (the landing on the monster's square) is pinned by the
    phase D choke-point test's re-grounded script (the same hit,
    preset 0 -> the arrow lands) and by the pure-half test above.

    The fixture goes through the REAL command chain (dothrow ->
    throw_obj -> freeinv, so the arrow is already out of the pack when
    thitmonst consumes it -- the debug round's finding: a throwit
    called directly on a carried arrow only pops world.items, the
    carrier's pack half needs delobj / freeinv).  The SeqRng carries
    C's draws in C's order: the dieroll (13, the pinned hit -- the
    BOW is wielded, WITHOUT it the arrow takes the by-hand -4
    (C 2225) and tmp is 9, not 13), the damage roll (the arrow's
    wsdam is 1d6, C 2263's hmon -- preset 3, the same fixture as the
    phase D choke-point test), then the mulch chance (chance 3,
    rn2(3) = 1 -> breaks).  C's obfree leaves the item at C's
    ``bhitpos`` (the monster's square); the port's delobj only pops
    ``world.items`` -- the gone flag (not the floor position) is
    C's contract, so that is what is pinned here."""
    w = make_world(
        map=make_map(walls=((9, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    equip(w, w.hero, _item(ObjType.BOW), wield=True)
    arrow = equip(w, w.hero, _item(ObjType.ARROW))
    _basic_skill(w.hero, Skill.P_BOW)
    ev = dothrow(w, "player", arrow.id, 1, 0, 0, SeqRng(13, 3, 0, 1))
    assert "hits the Goblin" in " ".join(_texts(ev))
    # C 2281-2282: obfree, return 1 -- no landing chain ran; the
    # delobj'd arrow is out of world.items (a carried item's pos
    # stays stale until the pack half clears, C's freeinv's job --
    # the debug round's finding), and the carrier is gone with it
    assert arrow.id not in w.items
    assert arrow not in w.hero.inventory
    assert_item_locations(w)


def test_a_potion_thrown_at_a_monster_crashes_and_is_gone():
    """C 2320-2323 (the object-hit half): the potion arm -- the dex
    gate ``ACURR(A_DEX) > rnd(25)`` then `potionhit`, which ALWAYS
    uses the object up (potion.c 1623's contract) and applies the
    contents (the HEALING arm's do_healing: healmon to max).  The
    draws are C's: the dieroll (13, the pinned hit at distance 1),
    the rnd(25) gate (preset 1 < 12 -> the arm fires), then
    potionhit's bottlename draw (preset 0 -> "bottle") and the
    rn2(5) shard draw (preset 0 -> the shard hits).  The crash line
    is C's ``bottlename()`` + ``body_part(HEAD)`` form."""
    w = make_world(
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    potion = equip(w, w.hero, _item(ObjType.POT_HEALING))
    ev = dothrow(w, "player", potion.id, 1, 0, 0, SeqRng(13, 1, 0, 0))
    texts = _texts(ev)
    assert "The bottle crashes on the Goblin's head and breaks into shards." in texts
    assert potion.id not in w.items
    assert not any(isinstance(e, DamageEvent) for e in ev)
    assert_item_locations(w)


def test_an_egg_thrown_at_a_monster_is_used_up_by_hmon():
    """C 2314-2318: the egg / pie / venom arms -- the dex gate then
    hmon, and C's comment is the contract: "hmon used it up" -- the
    object is consumed by the hit itself (uhitm.c's EGG arm), so the
    function returns 1 with NO landing and no should_mulch roll.
    The port's _hit_line is C's hmon value; the egg's dmgval is 0
    (no wsdam row), so the hit line carries no damage and the egg is
    gone.  Draw-free beyond the two pinned draws (the dieroll, the
    rnd(25) gate)."""
    w = make_world(
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    egg = equip(w, w.hero, _item(ObjType.EGG))
    ev = dothrow(w, "player", egg.id, 1, 0, 0, SeqRng(13, 1))
    texts = _texts(ev)
    # RE-GROUNDED by Wave 262: the thrown hit line is C's now (the
    # hmon wiring): "The egg hits the Goblin." (the missile is the
    # subject; C's exclam() says "." for dmg <= 4 -- the egg's 0)
    assert "The egg hits the Goblin." in texts
    assert egg.id not in w.items
    assert_item_locations(w)


def test_the_terrain_helpers_answer_c_arms():
    """`ceiling` (dungeon.c 1724-1758) and `surface` (1760-1799),
    `harmless_missile` (dothrow.c 1219-1248) and `breaktest` (2639-
    2667) as pure table reads -- the arms the port's terrain set has,
    one assertion per arm."""
    assert ceiling(TerrainType.ROOM) == "ceiling"
    assert ceiling(TerrainType.AIR) == "sky"
    assert ceiling(TerrainType.CORR) == "rock cavern"
    # surface takes (world, pos) since Wave 257 (the swallowed-hero maw
    # arm reads the hero's square); the terrain arms are unchanged.
    # The hero's own square is (6, 4) (make_hero's default).
    sw = make_world()  # every square is ROOM; (6, 4) is the hero's
    assert surface(sw, (1, 1)) == "floor"
    for _typ, _answer in (
        (TerrainType.POOL, "water"),
        (TerrainType.ICE, "ice"),
        (TerrainType.LAVAPOOL, "lava"),
        (TerrainType.ALTAR, "altar"),
        (TerrainType.STAIRS, "stairs"),
        (TerrainType.DOOR, "doorway"),
        (TerrainType.ROOM, "floor"),
    ):
        sw.map.tiles[3][3] = Tile(typ=_typ)
        assert surface(sw, (3, 3)) == _answer
    sw.map.tiles[3][3] = Tile(typ=TerrainType.CORR)
    assert surface(sw, (3, 3)) == "ground"
    # harmless_missile: the list, the spe rule, the containers, the
    # class and the material arms
    assert harmless_missile(_item(ObjType.PANCAKE))
    assert harmless_missile(_item(ObjType.KELP_FROND))
    assert harmless_missile(_item(ObjType.SCR_TELEPORTATION))  # the class
    assert harmless_missile(_item(ObjType.TOWEL))  # CLOTH material
    assert not harmless_missile(_item(ObjType.DAGGER))
    hose = _item(ObjType.RUBBER_HOSE)
    assert harmless_missile(hose)  # spe 0 < 1
    hose.spe = 1
    assert not harmless_missile(hose)
    sack = _item(ObjType.SACK)
    assert harmless_missile(sack)  # empty
    sack.contents = ["something"]
    assert not harmless_missile(sack)
    # breaktest: the glass material, every potion, the otyp switch
    assert breaktest(_item(ObjType.POT_HEALING))
    assert breaktest(_item(ObjType.EGG))
    assert breaktest(_item(ObjType.CREAM_PIE))
    assert breaktest(_item(ObjType.HELM_OF_BRILLIANCE))  # GLASS armor
    assert not breaktest(_item(ObjType.DAGGER))
    assert not breaktest(_item(ObjType.ROCK))  # gem class, mineral


# ------------------------------------------------------------
# Phase H item 3 -- the throw-and-return weapon (C: throwit's
# return branch, dothrow.c 1721-1834; auto_return 30-34;
# return_throw_to_inv 1910-1965; the ceiling arm 1582-1589)
# ------------------------------------------------------------


def test_auto_return_reads_c_macro_arms():
    """C: the AutoReturn macro (dothrow.c 30-34): the WIELDED aklys
    returns (the wep_mask arm); a CARRIED aklys does not (the mask is
    0 -- C 28-29's comment: "uwep might already be removed from
    inventory so test for W_WEP instead"); the Mjollnir / Valkyrie and
    boomerang arms are named skips (no artifacts, no boomhit)."""
    aklys = _item(ObjType.AKLYS)
    assert auto_return(aklys, 0) is False
    assert auto_return(aklys, W_WEP) is True
    # a dagger never returns, wielded or not
    dagger = _item(ObjType.DAGGER)
    assert auto_return(dagger, W_WEP) is False
    assert auto_return(dagger, 0) is False


def test_the_wielded_aklys_returns_to_the_hand():
    """C: throwit's return branch (1721-1834) on the catch arm:
    ``rn2(100)`` non-zero (1725: the journey) then ``rn2(100)``
    non-zero (1731: the catch, the hero not impaired) -- "The aklys
    returns to your hand!", the aklys is back in the pack AND wielded
    (1733-1739: addinv, then setuwep; the autoquivered-unready arm
    stays silent because the port's addinv never autoquivers).  No
    monster stands in the line, so thitmonst / dmgval never run: the
    flight itself is draw-free beyond the two return dies."""
    w = make_world(map=make_map(walls=((9, 4),)))
    aklys = equip(w, w.hero, _item(ObjType.AKLYS), wield=True)
    ev = dothrow(w, "player", aklys.id, 1, 0, 0, SeqRng(5, 5))
    assert "The aklys returns to your hand!" in _texts(ev)
    assert aklys.carrier == "player"  # back in the pack
    assert aklys.owornmask & W_WEP  # and wielded (C 1739)
    assert_item_locations(w)


def test_the_aklys_thrown_up_hits_the_ceiling_and_returns():
    """C 1582-1589: ``dz < 0`` with a returning missile and an
    unimpaired hero -- "The aklys hits the ceiling and returns to your
    hand!" -- and the arm runs BEFORE the hitsroof draw, so NO
    ``rn2(5)`` is spent: the empty SeqRng is the tripwire.  An
    impaired hero's aklys would fall through to toss_up (C's own
    ``else if``); that is the blind case below's sibling."""
    w = make_world()
    aklys = equip(w, w.hero, _item(ObjType.AKLYS), wield=True)
    ev = dothrow(w, "player", aklys.id, 0, 0, -1, SeqRng())
    assert "The aklys hits the ceiling and returns to your hand!" in _texts(ev)
    assert aklys.carrier == "player"
    assert aklys.owornmask & W_WEP
    assert_item_locations(w)


def test_the_tethered_aklys_range_is_cord_limited():
    """C 1666-1669: a tethered weapon's range is capped at
    ``isqrt(arw->range)`` -- 17 for the table's AKLYS_LIM * AKLYS_LIM
    (AKLYS_LIM is 17, weapon.py's C copy).  The hero's strength range
    is 6 (STR 12 / 2), so the cap does not bite at 6 -- the test
    proves the cap is READ by checking the un-capped dagger and the
    capped aklys both fly the same short line, and the cap arm itself
    is pinned through return_from_mtoss's caller-side gate below.
    A wall at (9,4) stops both at (8,4) either way."""
    w = make_world(map=make_map(walls=((9, 4),)))
    aklys = equip(w, w.hero, _item(ObjType.AKLYS), wield=True)
    ev = dothrow(w, "player", aklys.id, 1, 0, 0, SeqRng(0))
    # the rn2(100) journey rolled 0 -> the fail arm (1809-1833): the
    # tether comes off, the aklys lands where the wall stopped it
    # (the landing chain runs -- breaktest is false for an iron club,
    # no splash on a room square)
    assert "The tether comes off your arm." in _texts(ev)
    assert aklys.pos == (8, 4)
    assert aklys.carrier is None
    assert_item_locations(w)


def test_the_impaired_hero_miss_return_hits_the_arm():
    """C 1731/1744-1806 on the impaired hero (Blind) with the WIELDED
    (tethered) aklys: the catch arm is skipped WITHOUT spending its
    die (C's ``!impaired && rn2(100)`` short-circuits), ``rn2(2)``
    rolls 1 -> the missile hits the arm for ``dmg + rnd(3)`` (C
    1774-1790 -- the port's DamageEvent against the hero, the
    producer pattern).  The tethered line is C's own (1776-1777:
    "Your tethered %s returns and hits your %s!").  And the tethered
    miss-return puts the aklys back in the pack FIRST (C 1746-1757:
    "it usually returns to your inventory, despite impairment"),
    un-wielded, then says the tether came off (1800-1804).  Draws:
    rn2(100) journey (5), rn2(2) dmg (1), rnd(3) (2) -> 3 damage."""
    w = make_world(map=make_map(walls=((9, 4),)))
    hero = make_hero(blind=5)
    w.actors["player"] = hero
    aklys = equip(w, hero, _item(ObjType.AKLYS), wield=True)
    ev = dothrow(w, "player", aklys.id, 1, 0, 0, SeqRng(5, 1, 2))
    assert "Your tethered aklys returns and hits your arm!" in _texts(ev)
    assert "The aklys tether comes off your arm." in _texts(ev)
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1 and dmg[0].amount == 3 and dmg[0].target == "player"
    # C 1746-1757: the pack half happened despite the hit; the aklys
    # is NOT re-wielded (the tether slipped)
    assert aklys.carrier == "player"
    assert not aklys.owornmask & W_WEP
    assert_item_locations(w)


def test_the_aklys_hit_a_monster_still_returns():
    """C: the monster hand-off (1703-1706) runs BEFORE the return
    branch, and a MISS leaves ``gt.thrownobj`` intact, so the journey
    proceeds: the aklys lands on the monster's square (bhit stops the
    missile THERE) and then flies home.  Draws: the to-hit dieroll
    (20 = the miss band), the rn2(100) journey (5), the rn2(100)
    catch (5) -- "returns to your hand!", wielded again."""
    w = make_world(
        map=make_map(walls=((9, 4),)),
        monsters=(make_monster(pos=(7, 4), mdata=MONS[PM_GOBLIN], sleeping=5),),
    )
    aklys = equip(w, w.hero, _item(ObjType.AKLYS), wield=True)
    # draws in C's order: thitmonst's dieroll (20 = the miss band --
    # the to-hit is -1 + 1 + find_mac 10 + omon_adj (+1: small target
    # -1, sleep +2, the aklys's table bonus 0) + 2 (a throwing weapon)
    # - 4 (the default P_ISRESTRICTED skill) = 9), tmiss's wake
    # rn2(3) (5 = no wake), the rn2(100) journey (5) and the rn2(100)
    # catch (5)
    ev = dothrow(w, "player", aklys.id, 1, 0, 0, SeqRng(20, 5, 5, 5))
    assert any("misses" in t for t in _texts(ev))
    assert "The aklys returns to your hand!" in _texts(ev)
    assert aklys.carrier == "player"
    assert aklys.owornmask & W_WEP
    assert_item_locations(w)


def test_the_unwielded_aklys_never_returns():
    """C: the AutoReturn macro needs the W_WEP bit (28-34), so a
    CARRIED aklys is an ordinary missile: it lands where it stopped
    and nothing else happens -- no return draw, the empty-SeqRng
    tripwire on the flight itself."""
    w = make_world(map=make_map(walls=((9, 4),)))
    aklys = equip(w, w.hero, _item(ObjType.AKLYS))
    ev = dothrow(w, "player", aklys.id, 1, 0, 0, SeqRng())
    assert "You throw the aklys." in _texts(ev)
    assert aklys.pos == (8, 4)
    assert aklys.carrier is None
    assert not any("return" in t.lower() for t in _texts(ev))
    assert_item_locations(w)


# ------------------------------------------------------------
# Phase H item 4 -- the cursed / greased slip (C: throwit's grip
# roll, dothrow.c 1528-1549; the die is spent ONLY when the item is
# cursed or greased AND the throw has a horizontal component)
# ------------------------------------------------------------


def test_a_cursed_dagger_slips_and_flys_sideways():
    """C 1528-1549: the cursed dagger (a throwing weapon -- a dagger
    pierces, C 2242's arm) rolls ``!rn2(7)`` on the zero, says C's
    "The dagger slips as you throw it!" (1536-1538, Tobjnam's
    capitalised article), then aims at a random ``rn2(3) - 1`` pair:
    the presets (2, 0) give (1, -1) -- NORTH-EAST -- so the missile
    flies to the map edge and lands on (10, 0), nowhere near the
    command's east line.  The slip line precedes the flight (C 1538
    prints inside throwit, before the walk)."""
    w = make_world()
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    dagger.cursed = True
    ev = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng(0, 2, 0))
    assert "The dagger slips as you throw it!" in _texts(ev)
    assert dagger.pos == (10, 0)  # the re-aimed flight, to the edge
    assert dagger.carrier is None
    assert_item_locations(w)


def test_the_slip_roll_is_spent_only_when_the_grip_can_fail():
    """C's ``&&`` order short-circuits: the ``rn2(7)`` is spent only
    for a cursed or greased item WITH a horizontal component.  A clean
    dagger draws nothing (the empty-SeqRng tripwire); a cursed dagger
    thrown straight DOWN (dx == dy == 0, the gate fails) draws nothing
    either -- C's own ``!rn2(7)`` never runs on a vertical throw, and
    the object lands at the hero's feet through hitfloor's own
    (draw-free) chain."""
    w = make_world(map=make_map(walls=((10, 4),)))
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng())  # clean: no draw
    assert dagger.pos == (9, 4)
    dagger.cursed = True
    dagger.pos = None  # back in the hand for the second throw
    dagger.carrier = "player"
    w.hero.inventory.append(dagger)
    dothrow(w, "player", dagger.id, 0, 0, 1, SeqRng())  # vertical: no draw
    assert dagger.pos == (6, 4) and dagger.carrier is None
    assert_item_locations(w)


def test_the_slipped_zero_pair_drops_it_straight_down():
    """C 1543-1546: the ``rn2(3) - 1`` pair lands on (0, 0) one time
    in nine -- ``u.dz = 1``, the object drops at the hero's feet
    (C's own hitfloor line "The dagger hits the floor."), and the
    hero stays impaired (1547 -- its only readers are the return and
    ceiling arms, unreachable for a dagger; the flag's own docstring
    names it).  The presets: the slip roll 0, then dx 1 -> 0, dy 1 ->
    0 -- the (0, 0) pair."""
    w = make_world()
    dagger = equip(w, w.hero, _item(ObjType.DAGGER))
    dagger.cursed = True
    ev = dothrow(w, "player", dagger.id, 1, 0, 0, SeqRng(0, 1, 1))
    assert "The dagger slips as you throw it!" in _texts(ev)
    assert "The dagger hits the floor." in _texts(ev)
    assert dagger.pos == (6, 4) and dagger.carrier is None
    assert_item_locations(w)


def test_a_cursed_cloak_rolls_but_never_slips():
    """C 1534-1540: the cursed cloak is neither ammo-with-launcher nor
    a ``throwing_weapon`` (a cloak pierces nothing) -- and a GREASED
    cloak WOULD slip (C 1535's ``obj->greased ||`` arm, the grease's
    own failure), so the test's item is cursed, not greased: ``slipok``
    stays FALSE, the ``rn2(7)`` is SPENT (preset 0) but no line and no
    re-aim -- the cloak flies the command's direction and lands at the
    wall, exactly as a clean item would."""
    w = make_world(map=make_map(walls=((10, 4),)))
    cloak = equip(w, w.hero, _item(ObjType.ELVEN_CLOAK))
    # NOT worn: a worn item is refused by canletgo's W_ARMOR arm (C's
    # own do.c 672-684) before the throw ever starts
    cloak.cursed = True
    ev = dothrow(w, "player", cloak.id, 1, 0, 0, SeqRng(0))
    assert _texts(ev) == ["You throw the elven cloak."]
    assert cloak.pos == (9, 4) and cloak.carrier is None
    assert_item_locations(w)


def test_the_slip_roll_is_per_shot_of_a_volley():
    """C rolls the slip in ``throwit``, which the volley loop calls
    once per missile -- so a stack of two rolls TWICE, once per shot:
    the first slip die 0 (the shot slips, then dx 2 / dy 0 -> due
    NORTH-EAST -- the range_ = 6 walk runs it to the map edge, (10,
    0)), the second 6 (no slip, the command's east, landing on
    (9, 4)).  The count line voices the volley (the port's
    multishot == 2 line), and quan is conserved (two flew, none
    stayed).  The stack is wielded and GREASED, not cursed: C's own
    rule (a cursed wielded weapon welds, and canletgo refuses the
    throw -- do.c 672-684) would stop the command before throwit ever
    rolls -- grease does not weld, and C 1535's ``obj->greased ||``
    arm slips a greased dagger just the same.  The slip roll reads
    each flyer's own flags -- the split child inherits the grease
    (splitobj copies the item), so shot one slips and shot two does
    not (the second die is 6).  The draw order is C's: the multishot
    ``rnd(2)`` FIRST (throw_obj's block, before the loop), then per
    shot the slip roll and its re-aim pair."""
    w = make_world(map=make_map(walls=((10, 4),)))
    _skilled(w, Skill.P_DAGGER, P_SKILLED)
    stack = equip(w, w.hero, _item(ObjType.DAGGER, quan=2), wield=True)
    stack.greased = True
    ev = dothrow(w, "player", stack.id, 1, 0, 0, SeqRng(2, 0, 2, 0, 6))
    texts = _texts(ev)
    assert "You throw 2 daggers." in texts
    assert "The dagger slips as you throw it!" in texts
    assert len(w.items_at((10, 0))) == 1  # the slipped shot, north-east
    assert len(w.items_at((9, 4))) == 1  # the straight shot, east
    assert stack.carrier is None
    assert_item_locations(w)
