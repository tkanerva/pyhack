"""Tests for object genesis (core.mkobj, the src/mkobj.c port).

The plan's exit check is the 480-row smoke test ("for every otyp in the
table, mksobj returns an Item whose fields are inside the C ranges"), so
that is here; the rest covers the pieces the level generator leans on --
gold, containers, corpses and the BUC lottery, plus
`obj_no_longer_held` -- the crysknife reversion, driven through the
real throw / drop commands rather than the function alone.
"""

import itertools

import pytest

from core.drop import drop
from core.events import MessageEvent
from core.mklev import blank_map, makelevel
from core.mkobj import (
    CORPSTAT_FEMALE,
    CORPSTAT_MALE,
    CORPSTAT_NEUTER,
    CORPSTAT_NONE,
    add_to_container,
    bcsign,
    bless,
    blessorcurse,
    curse,
    delete_contents,
    gold_at,
    hero_gold,
    is_container,
    mkcorpstat,
    mkgold,
    obj_no_longer_held,
    place_object,
    rnd_class,
    weight,
)
from core.mkobj import mkobj as make_random_object
from core.mkobj import mksobj
from core.monst import MONS
from core.objects import BASES, NUM_OBJECTS, OBJECTS, ObjClass, ObjType
from core.rnd import Rng
from core.throw import dothrow
from core.types import Item, ObjectType
from conftest import SeqRng, assert_item_locations, equip, make_map, make_world

O = ObjType  # noqa: E741 -- the house alias for the object table


def _rng(seed: int = 1) -> Rng:
    return Rng(b"mkobj-test:%d" % seed)


def _world(width: int = 12, height: int = 8):
    w = make_world(map=make_map(width=width, height=height))
    w.hero.pos = (6, 4)
    return w


# ------------------------------------------------------------
# the 480-row smoke test (PLAN-MKOBJ.md phase B exit check)
# ------------------------------------------------------------


@pytest.mark.parametrize("otyp", range(NUM_OBJECTS))
def test_mksobj_makes_every_object_in_the_table(otyp):
    """Every row of objects[] must come back as a well-formed Item.

    Note this is a *port* smoke test, not a C rule: C's mksobj_init()
    (mkobj.c 875-1170) switches on the class and has no ILLOBJ_CLASS
    case, so `mksobj()` there panics on the two table slots that carry
    it -- otyp 0 (the real "strange object", objects.h 78-80) and
    otyp 1 (the GENERIC_ILLOBJ class dummy, objects.h 86).  Only if
    `init` is FALSE is mksobj(STRANGE_OBJECT) harmless (mksobj_init is
    skipped).  The port answers a plain object for those rows.
    """
    w = _world()
    item = mksobj(w, _rng(otyp % 7 + 1), otyp)
    assert item.otyp == otyp
    assert item.oclass == int(OBJECTS[otyp].oclass)
    assert item.quan >= 1
    assert item.owt >= 0
    assert isinstance(item.otype, ObjectType)
    assert item.id in w.items
    # an object is built, never placed
    assert item.pos is None and item.carrier is None


def test_mksobj_does_not_place_the_object():
    w = _world()
    item = mksobj(w, _rng(), int(O.DAGGER))
    assert item.pos is None
    assert w.items_at((6, 4)) == []


def test_the_class_tag_follows_the_otyp():
    """`otype` is the port's coarse class tag, finer than C's oclass for
    the three monster-bearing rows: C files a corpse and an egg under
    FOOD_CLASS and a statue under ROCK_CLASS (objects.h 1050-1054,
    1620-1622), which is why mkobj.c's per-class init has to reach into
    them by otyp; `oclass` above keeps the C value."""
    w = _world()
    corpse = mksobj(w, _rng(), int(O.CORPSE))
    assert corpse.otype == ObjectType.CORPSE
    egg = mksobj(w, _rng(2), int(O.EGG))
    assert egg.otype == ObjectType.EGG
    statue = mksobj(w, _rng(3), int(O.STATUE))
    assert statue.otype == ObjectType.STATUE


# ------------------------------------------------------------
# weight
# ------------------------------------------------------------


def test_a_stack_weighs_its_unit_weight_times_the_count():
    """weight()'s last line is `wt ? wt * quan : (quan + 1) >> 1`
    (mkobj.c 1990), where wt is objects[otyp].oc_weight."""
    w = _world()
    item = mksobj(w, _rng(), int(O.DAGGER))
    item.quan = 3
    unit = OBJECTS[item.otyp].weight
    assert weight(w, item) == 3 * unit


def test_a_container_weighs_its_contents():
    w = _world()
    chest = mksobj(w, _rng(), int(O.CHEST))
    assert is_container(chest)
    empty = weight(w, chest)
    gold = mksobj(w, _rng(2), int(O.GOLD_PIECE))
    gold.quan = 500
    add_to_container(w, chest, gold)
    assert weight(w, chest) > empty


def test_gold_weighs_one_unit_per_hundred_coins():
    w = _world()
    gold = mksobj(w, _rng(), int(O.GOLD_PIECE))
    gold.quan = 250
    assert weight(w, gold) == 3
    gold.quan = 1
    assert weight(w, gold) == 1  # C 5.0: never 0


def test_a_corpse_weighs_what_the_species_weighs():
    """weight() gives a corpse `quan * mons[corpsenm].cwt` and nothing
    else (mkobj.c 1972-1978) -- a corpse row has no oc_weight of its own,
    so the species is the only thing that can weigh it.  mksobj() stamps
    the answer into owt at the end (1257), which is why the field is
    already right when mkcorpstat() hands the corpse back."""
    w = _world()
    corpse = mkcorpstat(w, _rng(), int(O.CORPSE), pos=(3, 3))
    # C: mksobj() rolls a monster for a corpse with no corpsenm (1204-1209)
    assert 0 <= corpse.corpsenm < len(MONS)
    assert corpse.owt == MONS[corpse.corpsenm].cwt * corpse.quan


# ------------------------------------------------------------
# containers: the three where-states are exclusive
# ------------------------------------------------------------


def test_a_contained_item_is_not_on_the_floor_and_not_carried():
    w = _world()
    # init=False: C's mkbox_cnts fills a chest with up to seven items
    # (`n = box->olocked ? 7 : 5`, then `n = rn2(n + 1)`, mkobj.c
    # 315-338), and this test is about the where-state of the one added
    box = mksobj(w, _rng(), int(O.CHEST), init=False)
    assert box.contents == []
    thing = mksobj(w, _rng(2), int(O.DAGGER))
    # the object must still be free: C panics otherwise
    # ("add_to_container: obj where=%d, not free", mkobj.c 2695-2696)
    add_to_container(w, box, thing)
    assert box.contents == [thing.id]
    assert thing.pos is None and thing.carrier is None
    assert w.items[thing.id] is thing


def test_delete_contents_removes_them_from_the_world():
    w = _world()
    box = mksobj(w, _rng(), int(O.CHEST))
    thing = mksobj(w, _rng(2), int(O.DAGGER))
    add_to_container(w, box, thing)
    delete_contents(w, box)
    assert box.contents == []
    assert thing.id not in w.items


def test_a_chest_may_hold_something():
    """mkbox_cnts (mkobj.c 303-384) starts with `n = rn2(n + 1)` where n
    is 5 (or 7 when the chest is locked), so a chest is allowed to be
    empty -- but every chest it fills must hold real objects."""
    w = _world()
    for seed in range(1, 8):
        chest = mksobj(w, _rng(seed), int(O.CHEST))
        for child_id in chest.contents:
            child = w.items[child_id]
            assert child.pos is None and child.carrier is None
            assert child.quan >= 1


# ------------------------------------------------------------
# gold
# ------------------------------------------------------------


def test_mkgold_places_one_pile_and_adds_to_it():
    w = _world()
    first = mkgold(w, _rng(), 50, (3, 3), w.lev)
    assert first.quan == 50
    assert first.pos == (3, 3) and first.lev == w.lev
    second = mkgold(w, _rng(2), 25, (3, 3), w.lev)
    assert second is first  # C: added to the pile already there
    assert first.quan == 75
    assert gold_at(w, w.lev, (3, 3)) is first


def test_mkgold_with_no_amount_rolls_one():
    """mkgold(0L, ...) rolls `mul = rnd(30 / max(12 - depth, 2))` and then
    `amount = 1 + rnd(level_difficulty() + 2) * mul` (mkobj.c 2022-2026),
    so the smallest pile it can make is 1 + 1 * 1 = 2 pieces."""
    w = _world()
    gold = mkgold(w, _rng(3), 0, (4, 4), w.lev)
    assert gold.quan >= 2


def test_hero_gold_reads_the_carried_pile():
    """C's money_cnt() (hack.c 4514-4522) walks the chain and returns the
    quan of the FIRST COIN_CLASS object -- it never sums.  That is also
    the whole of the hero's gold, because coin stacks always merge
    (mergable, invent.c 4443-4445: "coins of the same kind will always
    merge"), so the pack holds at most one pile and the two readings
    agree."""
    w = _world()
    gold = mksobj(w, _rng(), int(O.GOLD_PIECE))
    gold.quan = 120
    gold.carrier = "player"
    w.hero.inventory.append(gold)
    assert hero_gold(w) == 120


# ------------------------------------------------------------
# the BUC lottery
# ------------------------------------------------------------


def test_bless_and_curse_are_exclusive():
    w = _world()
    item = mksobj(w, _rng(), int(O.DAGGER))
    bless(item)
    assert bcsign(item) == 1
    curse(item)
    assert bcsign(item) == -1
    assert item.blessed is False


def test_blessorcurse_leaves_a_marked_object_alone():
    """`if (otmp->blessed || otmp->cursed) return;` is the first line of
    blessorcurse (mkobj.c 1858-1859), before either die.  chance = 1
    makes the gate certain (`!rn2(1)` is always true), so the early
    return is the only thing keeping the cursed knife cursed."""
    w = _world()
    item = mksobj(w, _rng(), int(O.DAGGER))
    curse(item)
    blessorcurse(_rng(1), item, 1)
    assert item.cursed is True


def test_blessorcurse_never_marks_both():
    w = _world()
    for seed in range(1, 12):
        item = mksobj(w, _rng(seed), int(O.DAGGER))
        blessorcurse(_rng(seed), item, 1)
        assert not (item.blessed and item.cursed)


# ------------------------------------------------------------
# picking a type
# ------------------------------------------------------------


def test_mkobj_returns_an_object_of_the_requested_class():
    w = _world()
    for seed in range(1, 8):
        item = make_random_object(w, _rng(seed), int(ObjClass.POTION))
        assert item.oclass == int(ObjClass.POTION)


def test_mkobj_of_a_random_class_stays_in_the_table():
    w = _world()
    for seed in range(1, 12):
        item = make_random_object(w, _rng(seed))
        assert 0 <= item.otyp < NUM_OBJECTS
        assert OBJECTS[item.otyp].name is not None


def test_rnd_class_stays_inside_the_range():
    w = _world()
    lo = BASES[int(ObjClass.GEM)]
    for seed in range(1, 8):
        otyp = rnd_class(w, _rng(seed), lo, lo + 4)
        assert lo <= otyp <= lo + 4


def test_rnd_class_matches_c_zero_weight_and_singleton_rules():
    class DrawRng:
        def __init__(self, *values):
            self.values = list(values)
            self.bounds = []

        def rn2(self, x):
            self.bounds.append(("rn2", x))
            return self.values.pop(0)

        def rnd(self, x):
            self.bounds.append(("rnd", x))
            return self.values.pop(0)

    w = _world()
    lo = BASES[int(ObjClass.GEM)]
    for i in range(lo, lo + 5):
        w.obj_tables.prob[i] = 0
    rng = DrawRng(3)
    assert rnd_class(w, rng, lo, lo + 4) == lo + 3
    assert rng.bounds == [("rn2", 5)]

    rng = DrawRng(99)
    assert rnd_class(w, rng, lo, lo) == lo
    assert rng.bounds == []
    assert rnd_class(w, rng, lo + 1, lo) == int(O.STRANGE_OBJECT)
    assert rng.bounds == []

    w.obj_tables.prob[lo] = 2
    w.obj_tables.prob[lo + 1] = 3
    zero_start = lo + 2
    w.obj_tables.prob[zero_start:] = [0] * (len(w.obj_tables.prob) - zero_start)
    rng = DrawRng(2)
    assert rnd_class(w, rng, lo, lo + 1) == lo
    assert rng.bounds == [("rnd", 5)]
    rng = DrawRng(3)
    assert rnd_class(w, rng, lo, lo + 1) == lo + 1
    assert rng.bounds == [("rnd", 5)]


# ------------------------------------------------------------
# placement
# ------------------------------------------------------------


def test_place_object_puts_it_on_the_floor():
    w = _world()
    item = mksobj(w, _rng(), int(O.DAGGER))
    place_object(w, item, (2, 2), w.lev)
    assert w.items_at((2, 2)) == [item]
    assert item.carrier is None


def test_a_generated_level_carries_real_objects():
    """fill_ordinary_room() stocks an ordinary room with gold (one room
    in three, `!rn2(3)`, mklev.c 986-987), a statue (`!rn2(20)`,
    1003-1006) and a random-class object (`!rn2(3)`, 1158-1169), so a
    generated level has floor objects that the object genesis made."""
    w = make_world(map=blank_map(40, 20))
    w.max_lev = 5
    kinds = set()
    for seed in range(1, 6):
        makelevel(w, w.map, _rng(seed), 2)
        for item in w.items.values():
            if item.pos is not None:
                kinds.add(int(OBJECTS[item.otyp].oclass))
                assert w.map.in_bounds(item.pos)
                assert item.carrier is None
    assert kinds, "the object half of fill_ordinary_room must place items"


def test_a_statue_may_be_placed_by_the_generator():
    w = _world()
    statue = mkcorpstat(w, _rng(4), int(O.STATUE), pos=(3, 3), lev=1)
    assert statue.pos == (3, 3)
    assert statue.corpsenm >= 0
    # C: mkcorpstat records the *caller's* gender flags in the overloaded
    # spe field (`otmp->spe = corpstatflags & CORPSTAT_SPE_VAL`,
    # mkobj.c 2101, SPE_VAL = 0x07).  fill_ordinary_room passes
    # CORPSTAT_INIT (0x08, mklev.c 1004-1006), which masks to
    # CORPSTAT_NONE = 0, "unspecified" -- so the roll mksobj() made is
    # overridden whatever the caller asked for
    assert statue.spe == CORPSTAT_NONE
    female = mkcorpstat(
        w, _rng(4), int(O.STATUE), pos=(4, 4), lev=1, spe=CORPSTAT_FEMALE
    )
    assert female.spe == CORPSTAT_FEMALE
    # ... while mksobj() itself does roll the gender into spe
    plain = mksobj(w, _rng(4), int(O.STATUE))
    assert plain.spe in (CORPSTAT_MALE, CORPSTAT_FEMALE, CORPSTAT_NEUTER)


# ------------------------------------------------------------
# obj_no_longer_held -- the crysknife reversion (C: do.c 890-920)
# ------------------------------------------------------------
#
# C's function is 20 lines: recurse into a container's contents, then
# the one switch arm -- a crysknife that stops being held becomes a
# worm tooth (a fixed one only 1 time in 10).  Its call sites are
# place_object (mkobj.c 2345), add_to_container (2698, for a container
# that is not in a pack), throwit's landing (dothrow.c 1864),
# extract_from_minvent, the #force yank and bones; the port's
# place_object and add_to_container are the two that exist, and the
# throw / drop paths reach the reversion *through* them -- which is why
# these cases drive the real commands and not just the function.
#
# Neither knife row is ever generated (both have `prob = 0`, and the
# scroll of enchant weapon's worm-tooth <-> crysknife transformation is
# a named skip in core.scrolls), so the objects are hand-built here.

_ids = itertools.count()


def _blade(otyp: ObjType, quan: int = 1, proof: bool = False) -> Item:
    """A crysknife / worm tooth with the table's identity -- the `name`
    mksobj would give it and the `owt` it would stamp.  (C's reversion
    changes otyp only and leaves owt alone, but both rows weigh 20, so
    the hand-stamped value is the same either way.)"""
    row = OBJECTS[otyp.value]
    return Item(
        id=f"{otyp.name.lower()}_{next(_ids)}",
        otype=ObjectType.WEAPON,
        name=row.name or "strange object",
        otyp=otyp.value,
        oclass=int(row.oclass),
        quan=quan,
        owt=row.weight * quan,
        oerodeproof=proof,
    )


def _texts(events) -> list:
    """The MessageEvent texts of a step / dothrow / drop answer."""
    return [e.text for e in events if isinstance(e, MessageEvent)]


def test_a_thrown_crysknife_lands_as_a_worm_tooth():
    """Probe 1 of the C call sites: the throw landing.  The knife leaves
    the pack, flies east and is a worm tooth by the time it is on the
    floor.  C's throwit calls obj_no_longer_held at its landing
    (1864) *before* place_object (1880); the port makes the call inside
    place_object, and the reversion is idempotent, so the one call gives
    the same answer.

    The message is built before the flight, so it still says
    "crysknife" -- the C ordering (the throw message is composed before
    throwit, dothrow.c 245-270), pinned here because a port that
    reverted at the message would say "worm tooth".  The reversion
    itself draws nothing: an unproofed knife short-circuits C's
    `!obj->oerodeproof || !rn2(10)` (do.c 911), so the empty SeqRng is
    the tripwire.  (C's landing code would go on to run breaktest() ->
    obj_resists() on the non-soft square and draw one rn2(100); the
    port does not model object breaking, so nothing follows.)"""
    w = make_world(map=make_map(walls=((10, 4),)))
    knife = equip(w, w.hero, _blade(O.CRYSKNIFE))
    ev = dothrow(w, "player", knife.id, 1, 0, 0, SeqRng())
    assert knife.pos == (9, 4) and knife.carrier is None
    assert knife.otyp == int(O.WORM_TOOTH)
    assert knife.name == "worm tooth"
    assert knife.otype == ObjectType.WEAPON  # the coarse class is unchanged
    # C's reversion (do.c 915-916) writes otyp and oerodeproof and does
    # NOT re-weigh: owt keeps the crysknife's value.  It still matches
    # the table here only because both rows weigh 20 (objects.h 228-233)
    assert OBJECTS[int(O.CRYSKNIFE)].weight == OBJECTS[int(O.WORM_TOOTH)].weight
    assert knife.owt == OBJECTS[int(O.CRYSKNIFE)].weight
    assert "You throw the crysknife." in _texts(ev)
    assert_item_locations(w)


def test_a_dropped_crysknife_becomes_a_worm_tooth():
    """Probe 2: the drop path reaches the reversion through
    place_object (dropz, C do.c 806-843) and costs no draw."""
    w = make_world()
    knife = equip(w, w.hero, _blade(O.CRYSKNIFE))
    ev = drop(w, "player", knife.id, 0, SeqRng())
    assert knife.pos == (6, 4) and knife.carrier is None
    assert knife.otyp == int(O.WORM_TOOTH) and knife.name == "worm tooth"
    assert "You drop the crysknife." in _texts(ev)
    assert_item_locations(w)


def test_a_knife_put_into_a_floor_container_reverts():
    """Probe 3: add_to_container's arm -- C 2697 runs the check because
    the container (`where` = OBJ_FLOOR here) is not in a pack."""
    w = _world()
    sack = mksobj(w, _rng(), int(O.SACK), init=False)
    place_object(w, sack, (3, 3), w.lev, SeqRng())  # a sack: no draw
    knife = _blade(O.CRYSKNIFE)
    assert add_to_container(w, sack, knife, SeqRng()) is knife
    assert sack.contents == [knife.id]
    assert knife.otyp == int(O.WORM_TOOTH) and knife.name == "worm tooth"
    assert_item_locations(w)


def test_a_knife_put_into_a_carried_container_is_still_held():
    """The guard on that same arm: C skips the check when the container
    is OBJ_INVENT / OBJ_MINVENT, because the object is still held.  The
    knife keeps its edge and costs no draw.

    Without the guard a knife could never be carried in anything -- and
    probe 4 (the recursion) would have nothing to recurse into."""
    w = _world()
    sack = equip(w, w.hero, mksobj(w, _rng(), int(O.SACK), init=False))
    knife = add_to_container(w, sack, _blade(O.CRYSKNIFE), SeqRng())
    assert knife.otyp == int(O.CRYSKNIFE) and knife.name == "crysknife"
    assert sack.carrier == "player" and sack.pos is None
    assert knife.carrier is None and knife.pos is None
    assert sack.contents == [knife.id]
    assert_item_locations(w)


def test_a_contained_container_is_not_a_pack():
    """C compares `where`, so a container inside another container is
    NOT "in a pack" even when the outer one is: a knife put into a bag
    that is itself in the hero's backpack reverts at once.  Pinned
    because it looks like a bug and is C's own answer."""
    w = _world()
    outer = equip(w, w.hero, mksobj(w, _rng(), int(O.SACK), init=False))
    inner = mksobj(w, _rng(2), int(O.SACK), init=False)
    assert add_to_container(w, outer, inner, SeqRng()) is inner
    assert inner.otyp == int(O.SACK)  # not a knife: nothing to revert
    knife = add_to_container(w, inner, _blade(O.CRYSKNIFE), SeqRng())
    assert knife.otyp == int(O.WORM_TOOTH)
    assert_item_locations(w)


def test_dropping_a_sack_reverts_the_knife_inside():
    """Probe 4: the recursion.  A knife carried inside a carried sack is
    held (no reversion yet); dropping the sack makes the contents "no
    longer held" too -- C walks `obj->cobj` before its switch -- and the
    knife becomes a worm tooth when the sack lands."""
    w = _world()
    sack = equip(w, w.hero, mksobj(w, _rng(), int(O.SACK), init=False))
    knife = add_to_container(w, sack, _blade(O.CRYSKNIFE), SeqRng())
    assert knife.otyp == int(O.CRYSKNIFE)
    drop(w, "player", sack.id, 0, SeqRng())
    assert sack.pos == (6, 4) and sack.carrier is None
    assert knife.otyp == int(O.WORM_TOOTH) and knife.name == "worm tooth"
    assert sack.contents == [knife.id]  # still inside the sack, just not held
    assert_item_locations(w)


def test_a_proofed_knife_reverts_only_on_a_zero():
    """C's `!obj->oerodeproof || !rn2(10)`: a fixed knife reverts on a
    die of 0 and keeps its edge on 1..9.  The boundary pair is the
    arithmetic lesson of this suite -- a die of 0 and a die of 1 are the
    only two answers that differ, and SeqRng hands them back verbatim."""
    low = _world()
    reverts = _blade(O.CRYSKNIFE, proof=True)
    place_object(low, reverts, (3, 3), low.lev, SeqRng(0))
    assert reverts.otyp == int(O.WORM_TOOTH)
    assert reverts.oerodeproof is False  # C: obj->oerodeproof = 0

    high = _world()
    holds = _blade(O.CRYSKNIFE, proof=True)
    place_object(high, holds, (3, 3), high.lev, SeqRng(1))
    assert holds.otyp == int(O.CRYSKNIFE) and holds.name == "crysknife"
    assert holds.oerodeproof is True


def test_a_proofed_stack_rolls_once_for_the_whole_stack():
    """C's own comment: "when a stack of the latter is involved, it
    could be worthwhile to give each individual crysknife its own
    separate 10% chance, but we aren't in any position to handle stack
    splitting here".  One die for three knives -- the SeqRng holds
    exactly one value, so a second draw raises."""
    w = _world()
    stack = _blade(O.CRYSKNIFE, quan=3, proof=True)
    place_object(w, stack, (3, 3), w.lev, SeqRng(0))
    assert stack.quan == 3
    assert stack.otyp == int(O.WORM_TOOTH)
    # owt is never recomputed by the reversion; it is still the 3-knife
    # stack's weight, which the worm tooth row's own weight matches
    assert stack.owt == OBJECTS[int(O.CRYSKNIFE)].weight * 3


def test_the_reverted_knife_merges_with_a_worm_tooth_pile():
    """The retype happens *inside* place_object, i.e. before the
    caller's stackobj: a thrown crysknife landing on a worm tooth joins
    the pile, which it could not do while it still called itself a
    crysknife (mergable needs `obj->otyp == otmp->otyp`, invent.c 4439).
    C gets the same order -- its obj_no_longer_held (1864) precedes its
    stackobj (1894)."""
    w = make_world(map=make_map(walls=((10, 4),)))
    pile = _blade(O.WORM_TOOTH)
    pile.pos = (9, 4)
    w.items[pile.id] = pile
    knife = equip(w, w.hero, _blade(O.CRYSKNIFE))
    dothrow(w, "player", knife.id, 1, 0, 0, SeqRng())
    assert w.items.get(pile.id) is None  # absorbed by the survivor
    assert knife.otyp == int(O.WORM_TOOTH) and knife.quan == 2
    assert knife.pos == (9, 4)
    assert_item_locations(w)


def test_obj_no_longer_held_leaves_everything_else_alone():
    """The switch has one arm: a dagger placed on the floor is a dagger
    (and costs no draw), and a null object is C's early return."""
    w = _world()
    dagger = mksobj(w, _rng(), int(O.DAGGER))
    dagger.spe = 2
    place_object(w, dagger, (3, 3), w.lev, SeqRng())
    assert dagger.otyp == int(O.DAGGER) and dagger.name == "dagger"
    assert dagger.spe == 2
    obj_no_longer_held(w, None, SeqRng())  # C: `if (!obj) return;`
