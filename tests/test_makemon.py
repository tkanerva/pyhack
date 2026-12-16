"""Tests for monster genesis (core.makemon, the src/makemon.c port).

Two kinds of test: the *selection* rules (which species a level may
draw, what mkclass answers, how a monster's level and hit points grow
with depth) and the *creation* rules (makemon places a legal monster,
honours its MM_ flags, and answers None instead of raising when it
cannot).
"""

import pytest

from core import makemon, mkobj
from core.makemon import (
    MongenOrder,
    adj_lev,
    makemon as spawn,
    mbirth_limit,
    mkclass,
    mkclass_aligned,
    monmax_difficulty,
    monmin_difficulty,
    mongen_order,
    newmonhp,
    peace_minded,
    rndmonst,
    set_malign,
    uncommon,
)
from core.mklev import blank_map, makelevel
from core.objects import ObjClass, ObjType
from core.monst import (
    A_LAWFUL,
    G_GENOD,
    MONS,
    PM_GIANT_ANT,
    PM_GOBLIN,
    PM_KILLER_BEE,
    PM_SOLDIER,
    S_ANT,
    S_HUMAN,
    S_MIMIC_DEF,
    PerMonst,
    monsndx,
)
from core.monst_defs import A_CHAOTIC, PM_SHOPKEEPER
from core.rnd import Rng
from core.rules import level_difficulty
from core.types import (
    MmFlags,
    World,
    you,
)
from conftest import assert_item_locations, make_map, make_monster, make_world


def _rng(seed: int = 1) -> Rng:
    return Rng(b"makemon-test:%d" % seed)


def _mon(pm: int) -> PerMonst:
    """The PerMonst row for a PM index (the table has these rows)."""
    ptr = MONS[pm]
    assert ptr is not None
    return ptr


def _world(lev: int = 1, width: int = 12, height: int = 8):
    w = make_world(map=make_map(width=width, height=height))
    w.hero.pos = (6, 4)
    w.lev = lev
    w.max_lev = 5
    return w


# ------------------------------------------------------------
# level_difficulty and the difficulty band
# ------------------------------------------------------------


def test_level_difficulty_is_the_level_number():
    """The one depth helper: C's level_difficulty() is depth(&u.uz) for an
    ordinary hero (dungeon.c 2046-2047) -- the level number of the linear
    main dungeon -- and every monster-genesis caller reads it through the
    helper.  The C special cases (the endgame sanctum formula, the Amulet
    floor, the Sokoban builds-up adjustment and the ring of aggravate
    monster's doubling, 2042-2093) are not modelled."""
    w = _world(lev=7)
    assert level_difficulty(w) == 7


def test_the_difficulty_band_macros_are_the_c_ones():
    # monst.h: monmin = levdif / 6, monmax = (levdif + ulevel) / 2
    assert monmin_difficulty(12) == 2
    assert monmax_difficulty(12, 6) == 9


# ------------------------------------------------------------
# selecting a species
# ------------------------------------------------------------


@pytest.mark.parametrize("seed", range(1, 6))
def test_rndmonst_stays_inside_the_difficulty_band(seed):
    w = _world(lev=6)
    rng = _rng(seed)
    lo = monmin_difficulty(level_difficulty(w))
    hi = monmax_difficulty(level_difficulty(w), you(w.hero).ulevel)
    for _ in range(40):
        ptr = rndmonst(w, rng)
        assert ptr is not None
        assert lo <= ptr.difficulty <= hi
        assert not uncommon(w, ptr.pmidx)


def test_rndmonst_returns_none_when_every_species_is_gone():
    """C: rndmonst_adj's weighted reservoir walks the whole table and
    answers NULL when nothing was selected (makemon.c 1724-1729), which
    is makemon's "no more monsters!" (1221-1223); the callers treat that
    as a normal result, so it must be None, not an exception.  The
    switch that empties the table here is the genocide bit: uncommon()
    answers TRUE for G_GONE (1597)."""
    w = _world(lev=3)
    for i in range(len(MONS)):
        w.mon_state.svflags(i, int(G_GENOD), True)
    assert rndmonst(w, _rng()) is None


def test_uncommon_filters_the_never_generated_species():
    """C's uncommon() (makemon.c 1592-1603) rejects G_NOGEN/G_UNIQ rows,
    then the G_GONE (genocided or extinct) mvitals bits, then -- outside
    Gehennom -- the G_HELL-only species."""
    w = _world()
    # the killer bee is a common species...
    assert uncommon(w, PM_KILLER_BEE) is False
    # ... and a genocided one is gone
    w.mon_state.svflags(PM_GOBLIN, int(G_GENOD), True)
    assert uncommon(w, PM_GOBLIN) is True


def test_mongen_order_is_a_pure_function_of_the_table():
    """C caches it behind a boolean; here it is derived from the frozen
    monster table, so two calls agree and the class runs are
    contiguous."""
    a = mongen_order()
    b = mongen_order()
    assert a is b
    assert isinstance(a, MongenOrder)
    # every listed index is an implemented row below the special section
    assert all(MONS[i] is not None for i in a.order)
    assert a.maxf[S_ANT] > 0


def test_mkclass_returns_the_requested_class():
    w = _world(lev=10)
    for seed in range(1, 8):
        ptr = mkclass(w, _rng(seed), S_ANT)
        assert ptr is not None
        assert ptr.mlet == S_ANT


def test_mkclass_answers_none_for_a_class_with_no_species():
    """S_MIMIC_DEF is C's mimic-disguise placeholder, not a monster: no
    row carries that class, so mkclass() has nothing to answer.  C would
    impossible(); the port answers None (a level may not put a monster
    there)."""
    w = _world(lev=10)
    assert mkclass(w, _rng(), S_MIMIC_DEF) is None


def test_mkclass_aligned_respects_the_alignment():
    """C's filter is `sgn(mons[].maligntyp) != sgn(atyp)` (makemon.c
    1926-1927), so it is the SIGN that has to match: a merely neutral row
    is skipped by a lawful request too, and the survivor must have a
    strictly positive maligntyp.

    Every *generatable* S_HUMAN row is chaotic (soldier -2, sergeant -3,
    lieutenant -4, captain -5, the were-creatures -7, the elves -5..-10)
    or neutral (doppelganger, nurse).  The lawful humans (guard +10,
    Croesus +15) are G_NOGEN, and mk_gen_ok() rejects G_NOGEN (1740-1743,
    gn_mask at 1933), so a lawful request has nothing left: num stays 0
    and mkclass_aligned answers NULL (1964-1965).  The chaotic request
    gets one of the soldiers' kin.
    """
    w = _world(lev=10)
    for seed in range(1, 6):
        assert mkclass_aligned(w, _rng(seed), S_HUMAN, 0, A_LAWFUL) is None
        ptr = mkclass_aligned(w, _rng(seed), S_HUMAN, 0, A_CHAOTIC)
        assert ptr is not None
        assert ptr.mlet == S_HUMAN
        assert ptr.maligntyp < 0


# ------------------------------------------------------------
# how strong
# ------------------------------------------------------------


def test_adj_lev_grows_with_depth():
    """C: adj_lev (makemon.c 2015-2046) is `+1 level per five of depth
    past the base`, so the same species is stronger deeper down; the
    crude `3 * mlevel / 2` cap below is what stops it growing forever.
    """
    ptr = _mon(PM_GIANT_ANT)
    shallow = adj_lev(_world(lev=1), ptr)
    deep = adj_lev(_world(lev=30), ptr)
    assert deep > shallow


def test_adj_lev_never_exceeds_the_crude_upper_limit():
    """`tmp2 = (3 * mlevel) / 2` is C's crude upper limit (2042-2045),
    itself capped at 49; adj_lev answers min(tmp, tmp2), with 0 as the
    lower limit."""
    ptr = _mon(PM_GIANT_ANT)
    assert adj_lev(_world(lev=50), ptr) <= (3 * ptr.mlevel) // 2


def test_newmonhp_gives_at_least_two_hit_points():
    """C's "all ones" boost (makemon.c 1047-1053): a level-0 species takes
    the `basehp = 1; mhpmax = mhp = rnd(4)` branch (1037-1039), and a roll
    of exactly 1 equals basehp and gets +1, so the floor is 2."""
    w = _world(lev=1)
    mon = makemon.Monster(id="m", name="m", pos=(3, 3), hp=0, max_hp=0, ac=10)
    newmonhp(w, _rng(3), mon, PM_GOBLIN)
    assert mon.max_hp >= 2
    assert mon.hp == mon.max_hp


def test_mbirth_limit_is_the_population_cap():
    """C: MAXMONNO (120, global.h 423) is the birth count at which a
    common species goes extinct, with two hand-tuned exceptions -- the
    nazgul 9 and the erinys 3 (makemon.c 1541-1551).  propagate()
    compares mvitals[].born against it (964) and sets G_EXTINCT at 972."""
    assert makemon.MAXMONNO == 120
    assert mbirth_limit(PM_GOBLIN) == makemon.MAXMONNO


# ------------------------------------------------------------
# creating one
# ------------------------------------------------------------


def test_makemon_places_a_specific_monster():
    w = _world()
    mon = spawn(w, _rng(), _mon(PM_GIANT_ANT), (8, 4))
    assert mon is not None
    assert mon.pos == (8, 4)
    assert mon.lev == w.lev
    assert mon.mdata is _mon(PM_GIANT_ANT)
    assert mon.mnum == PM_GIANT_ANT
    assert mon.hp == mon.max_hp >= 2
    assert w.actors[mon.id] is mon


def test_makemon_never_lands_on_the_hero_or_another_monster():
    """The random-position path is makemon_rnd_goodpos() -> goodpos(),
    and makemon's gpflags always carry GP_AVOID_MONPOS (1085, 1163);
    goodpos() rejects the hero's square unless GP_ALLOW_U (107-112) and
    any occupied square under that bit (114-115)."""
    w = _world()
    taken = {w.hero.pos}
    for seed in range(1, 12):
        mon = spawn(w, _rng(seed), _mon(PM_GIANT_ANT))
        assert mon is not None
        assert w.map.is_walkable(mon.pos)
        assert mon.pos not in taken
        taken.add(mon.pos)


def test_makemon_returns_none_on_a_level_with_no_legal_square():
    """C's NULL for "cannot place it": ask for the position (0, 0) and
    makemon() itself runs makemon_rnd_goodpos() (1172-1176), whose 50
    random tries plus the whole-map scan (1093-1136) find no goodpos() on
    a solid-stone level -- the answer is NULL, not a crash
    (PLAN-MAKEMON.md §7).

    A specific type at a specific square is the caller's decision in C
    (makemon() only sanity-checks the coordinates at 1188-1191, which is
    why the special levels may put a monster in a wall); the goodpos()
    search is the random-position and the random-type paths.
    """
    m = blank_map(10, 6)
    w = make_world(map=m)
    assert spawn(w, _rng(), _mon(PM_GIANT_ANT)) is None


def test_makemon_does_not_need_a_placed_hero():
    """C generates level 1 before the hero exists: `u.ulevel` is already
    1 (u_init) and `u_at(x, y)` compares against an unplaced (0, 0), so
    it is false for every real square.  The genesis reads
    `World.hero_or_none` / `World.hero_ulevel` for exactly that reason.
    """
    w = World(map=make_map(width=12, height=8))
    assert w.hero_or_none is None
    assert w.hero_ulevel == 1
    mon = spawn(w, _rng(), _mon(PM_GIANT_ANT), (3, 3))
    assert mon is not None
    assert mon.pos == (3, 3)
    assert mon.m_lev == adj_lev(w, _mon(PM_GIANT_ANT))


def test_makemon_honours_mm_asleep_and_mm_angry():
    """MM_ASLEEP is a plain `mtmp->msleeping = 1` right after the struct
    is zeroed (makemon.c 1247-1248), and MM_ANGRY overrides the mood the
    monster would otherwise be given: `mpeaceful = (mmflags & MM_ANGRY)
    ? FALSE : peace_minded(ptr)` (1299).

    The giant ant cannot show MM_ANGRY -- it is M2_HOSTILE, so
    peace_minded() answers FALSE either way (2274-2275); a control case
    for the angry bit needs an always-peaceful row, and the shopkeeper
    is one (M2_PEACEFUL -> TRUE at 2272-2273).
    """
    w = _world()
    awake = spawn(w, _rng(2), _mon(PM_GIANT_ANT), (2, 2))
    assert awake is not None and not awake.sleeping
    asleep = spawn(w, _rng(2), _mon(PM_GIANT_ANT), (3, 2), MmFlags.ASLEEP)
    assert asleep is not None and asleep.sleeping
    w2 = _world()
    placid = spawn(w2, _rng(2), _mon(PM_SHOPKEEPER), (2, 2))
    assert placid is not None and placid.mpeaceful is True
    w3 = _world()
    angry = spawn(w3, _rng(2), _mon(PM_SHOPKEEPER), (2, 2), MmFlags.ANGRY)
    assert angry is not None and angry.mpeaceful is False


def test_makemon_refuses_a_genocided_species():
    """C: a *specific* species is refused outright when its mvflags carry
    G_GENOD (makemon.c 1202-1207) -- no extinction check, no birth
    count, just NULL.  (Only the random path goes through rndmonst.)"""
    w = _world()
    w.mon_state.svflags(PM_GIANT_ANT, int(G_GENOD), True)
    assert spawn(w, _rng(), _mon(PM_GIANT_ANT), (3, 3)) is None


def test_makemon_mm_adjacentok_moves_off_an_occupied_square():
    """C: an occupied square is refused unless MM_ADJACENTOK is asked for,
    and then enexto_core() looks for the nearest good square instead
    (makemon.c 1193-1200); if it finds none, makemon answers NULL too.
    """
    w = _world()
    first = spawn(w, _rng(4), _mon(PM_GIANT_ANT), (4, 4))
    assert first is not None
    assert spawn(w, _rng(5), _mon(PM_GIANT_ANT), (4, 4)) is None
    second = spawn(w, _rng(5), _mon(PM_GIANT_ANT), (4, 4), MmFlags.ADJACENTOK)
    assert second is not None and second.pos != (4, 4)


def test_makemon_records_the_birth_for_the_vitals():
    """C: makemon calls propagate(mndx, countbirth, FALSE) (1233), which
    bumps mvitals[mndx].born -- the counter mbirth_limit / the extinction
    rule read (makemon.c 970-980, unless the caller passed
    MM_NOCOUNTBIRTH)."""
    w = _world()
    spawn(w, _rng(6), _mon(PM_GIANT_ANT), (3, 3))
    assert w.mon_state.mvitals[PM_GIANT_ANT].born == 1


def test_makemon_gives_a_monster_money_and_gear():
    """The inventory mechanism (C: mongets / mkmonmoney): a purse is one
    COIN stack and a second purse merges into it (mergable's coin rule)
    instead of becoming a second item -- while gear is an item of its
    own, and mongets answers the stack the object landed in.

    C's mkmonmoney sets `gold->quan = amount` and `gold->owt =
    weight(gold)` before add_to_minv (makemon.c 575-586); merged()
    recomputes the stack's owt for COIN_CLASS (invent.c 838-839), which
    is why a 40+10 pile weighs the same as a fresh 50.  C's mongets
    answers NULL once mpickobj() reports the object was merged away and
    freed (2224-2227, steal.c 680); the port answers the surviving
    stack's id instead.
    """
    w = _world()
    mon = spawn(w, _rng(7), _mon(PM_SOLDIER), (3, 3), MmFlags.NO_MINVENT)
    assert mon is not None
    assert mon.inventory == []
    makemon.mkmonmoney(w, _rng(8), mon, 40)
    gold = [it for it in mon.inventory if it.oclass == int(ObjClass.COIN)]
    assert len(gold) == 1 and gold[0].quan == 40
    assert gold[0].carrier == mon.id
    makemon.mkmonmoney(w, _rng(8), mon, 10)
    assert len(mon.inventory) == 1  # one pile, not two
    assert gold[0].quan == 50  # the 10 joined the 40 (quan, not a copy)
    assert gold[0].owt == mkobj.weight(w, gold[0])  # weight follows quan
    # gear is its own item, and the id mongets answers is the item that
    # survived -- the new ration, since nothing in the pack matched it
    gear = makemon.mongets(w, _rng(9), mon, int(ObjType.C_RATION))
    assert len(mon.inventory) == 2
    assert gear == mon.inventory[1].id
    # a second, identical ration merges into the first: mongets answers
    # the stack that holds it, and the pack does not grow
    again = makemon.mongets(w, _rng(10), mon, int(ObjType.C_RATION))
    assert len(mon.inventory) == 2
    assert again == gear
    assert mon.inventory[1].quan >= 2
    assert_item_locations(w)


# ------------------------------------------------------------
# mood
# ------------------------------------------------------------


def test_peace_minded_follows_the_always_flags():
    """C's peace_minded (makemon.c 2267-2308) tests always_peaceful, then
    always_hostile, *before* it ever looks at the alignments, so an
    always_hostile row is hostile to everyone."""
    w = _world()
    for seed in range(1, 5):
        # the soldier is M2_HOSTILE (always_hostile)
        assert peace_minded(w, _mon(PM_SOLDIER), _rng(seed)) is False


def test_set_malign_records_the_c_score():
    """C's branch order (makemon.c 2338-2365): the hero is A_NEUTRAL, so
    `coaligned` means sgn(mal) == 0.

    - the giant ant is maligntyp 0 (coaligned) BUT always_hostile, and
      that branch answers 0, not a negative score: killing an
      always-hostile monster is never bad (2352-2357);
    - a goblin (maligntyp -3, no M2_HOSTILE/M2_PEACEFUL) that is not
      coaligned falls through to `malign = abs(mal)` = 3 (2364-2365).
    """
    w = _world()
    ant = make_monster("goblin", pos=(8, 4))
    ant.mdata = _mon(PM_GIANT_ANT)
    ant.mpeaceful = True
    set_malign(w, ant)
    assert ant.malign == 0
    goblin = make_monster("orc", pos=(2, 2))
    goblin.mdata = _mon(PM_GOBLIN)
    goblin.mpeaceful = False
    set_malign(w, goblin)
    assert goblin.malign == 3


# ------------------------------------------------------------
# the level generator now uses all of it
# ------------------------------------------------------------


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_a_generated_level_is_populated_from_the_real_table(seed):
    """fill_ordinary_room() calls makemon(), so every monster on a
    generated level carries a PerMonst type, a mons[] index, its
    instance level and at least two hit points.

    C's monster roll is one room in three -- `if ((u.uhave.amulet ||
    !rn2(3)) && somexyspace(croom, &pos)) makemon(NULL, pos.x, pos.y,
    MM_NOGRP)` (mklev.c 974-975); the demo hero has no Amulet -- so a
    small level legitimately comes out empty: that half is
    test_the_room_filler_places_monsters, and these are the properties of
    whatever was made.
    """
    w = make_world(map=blank_map(40, 20))
    w.max_lev = 5
    makelevel(w, w.map, _rng(seed), 2)
    monsters = [m for m in w.actors.values() if not m.is_hero]
    for mon in monsters:
        assert mon.mdata is not None
        assert mon.mnum == monsndx(mon.mdata)
        assert mon.lev == 2
        assert mon.max_hp >= 2 and mon.hp == mon.max_hp
        assert w.map.is_walkable(mon.pos)
        assert mon.pos != w.hero.pos


def test_the_room_filler_places_monsters():
    """C: fill_ordinary_room's `if ((u.uhave.amulet || !rn2(3)) &&
    somexyspace(croom, &pos)) makemon((struct permonst *) 0, pos.x,
    pos.y, MM_NOGRP)` (mklev.c 974-975) -- a monster in one room in
    three.  A single small level is empty about one time in four, so this
    counts over eight levels: a filler that places nothing cannot reach
    the bar, while C's rate clears it with room to spare."""
    placed = 0
    for seed in range(1, 9):
        w = make_world(map=blank_map(40, 20))
        w.max_lev = 5
        makelevel(w, w.map, _rng(seed), 2)
        placed += len([m for m in w.actors.values() if not m.is_hero])
    assert placed >= 3, "the room filler must place monsters"
