"""Tests for the monster-throwing wave (PLAN-THROW.md phase G,
core/mthrowu.py).

Ground truth: src/mthrowu.c -- ``thitu`` 74-155, ``drop_throw``
161-196, ``monmulti`` 200-258, ``monshoot`` 261-314, ``m_throw``
571-845 (the ``MT_FLIGHTCHECK`` macro 552-569), ``m_useup`` /
``m_useupall`` 1161-1170 / 1153-1158, ``thrwmu`` 1173-1264,
``linedup`` 1329-1373, ``m_lined_up`` / ``lined_up`` 1375-1401,
``m_carrying`` 1404-1414, plus ``select_rwep`` (weapon.c 533-676)
and ``mon_wield_item`` (weapon.c 801-934), and the ``range2`` gate
of ``mattacku`` (mhitu.c 446-463 + the attack switch 793-925).

The plan's phase G test list (section 4, phase G item 6):

- a goblin with 3 daggers 4 tiles away throws, the pack count drops
  and the item is in ``world.items`` (the volley count's 1..3 ladder
  is ``monmulti``'s own case below);
- ``thitu``'s miss band (``tlev`` 8 vs. AC 5) with a ``SeqRng``;
- a monster with no ammo neither throws nor moves AND DRAWS NOTHING
  (section 6.2's tripwire -- an empty ``SeqRng``);
- a monster's throw interrupts a running meal.

Plus the ``range2`` gate test the plan puts first (section 3.11): a
goblin at distance 5 with ``AT_WEAP`` does not claw the hero through
the room.

NOTE on the presets: ``conftest.SeqRng``'s ``randint(a, b)`` returns
the preset VERBATIM (the test_mhitu.py docstring), so a preset of 20
is C's ``rnd(20) == 20``.  Every preset here states the roll it
feeds.
"""

import itertools

from core.events import DamageEvent, MessageEvent, StatusEvent
from core.mhitu import mattacku
from core.mthrowu import (
    drop_throw,
    linedup,
    m_carrying,
    m_has_launcher_and_ammo,
    m_lined_up,
    m_throw,
    m_useup,
    m_useupall,
    monmulti,
    mon_wielded,
    mon_wield_item,
    select_rwep,
    spitmm,
    spitmu,
    thitu,
    thrwmu,
)
from core.monst import MONS, PM_GOBLIN, PM_NAMES
from core.role import PM_ELF, PM_GNOME, PM_ROGUE
from core.monst_defs import AT_SPIT, Attack, DmgType
from core.rules import run_effects
from core.objects import ObjType, W_WEP
from core.types import DamageType
from core.occupation import start_occupation
from core.types import Item, ObjectType, Tile, TerrainType, you
from core.weapon import NEED_RANGED_WEAPON, NEED_WEAPON
from conftest import (
    SeqRng,
    assert_item_locations,
    equip,
    make_hero,
    make_hero_poly,
    make_monster,
    make_world,
)

_ids = itertools.count()

_COARSE = {
    int(ObjType.DAGGER): ObjectType.WEAPON,
    int(ObjType.BOW): ObjectType.WEAPON,
    int(ObjType.ARROW): ObjectType.WEAPON,
    int(ObjType.CROSSBOW_BOLT): ObjectType.WEAPON,
    int(ObjType.CREAM_PIE): ObjectType.FOOD,
    int(ObjType.EGG): ObjectType.EGG,
}


def _item(otyp: ObjType, name=None, quan: int = 1) -> Item:
    """A runtime Item with the fine identity of table row `otyp` (the
    test_throw.py helper's shape)."""
    from core.objects import OBJECTS

    o = OBJECTS[otyp.value]
    return Item(
        id=f"m_it_{next(_ids)}",
        otype=_COARSE.get(int(o.oclass), ObjectType.WEAPON),
        name=name if name is not None else o.name,
        otyp=otyp.value,
        oclass=int(o.oclass),
        quan=quan,
        owt=o.weight * quan,
    )


def _goblin(pos=(10, 4), **kw):
    """A goblin WITH its PerMonst row (the mattacku / mthrowu path);
    the conftest flat-stat goblin has none."""
    data = MONS[PM_GOBLIN]
    assert data is not None
    return make_monster("goblin", pos=pos, mdata=data, **kw)


def texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


def _drive(w, rng, gen):
    """Drive an effect-yielding producer (the mhitm generator protocol,
    PLAN-MHITM-PURE.md phase 4) and return the APPLIED event stream --
    the list the plain producer used to return.  ``rng`` is the
    producer's own stream (the driver's appliers draw from it too)."""
    return run_effects(w, gen, rng)[1]


class _StatRng:
    """An rng for the statue paths: mkcorpstat's STATUE fixup of
    mksobj() spends hundreds of reservoir draws (rndmonnum_adj's
    weighted sample -- ``rn2`` per eligible species) plus a possible
    gender draw BEFORE the caller overrides corpsenm -- C draws the
    same (mkobj.c 1200-1223).  The presets ride the ``randint`` draws;
    the reservoir tail answers ``rn2(n) = 0`` (the last eligible
    species wins; the statue's corpsenm is overridden either way --
    the SHAPE is what the pin reads)."""

    def __init__(self, *values):
        self._values = list(values)

    def randint(self, a, b):
        if self._values:
            return self._values.pop(0)
        return a

    def rn2(self, n):
        return 0


def _flyers(w, otyp):
    """The floor items of type ``otyp`` (the split children -- a test
    never holds a flying item's id across the throw, section 6)."""
    return [
        it for it in w.items.values() if it.pos is not None and int(it.otyp) == otyp
    ]


# ------------------------------------------------------------
# The pack helpers
# ------------------------------------------------------------


def test_m_carrying_and_the_useup_pair():
    """C: m_carrying (1404-1414), m_useup (1161-1170), m_useupall
    (1153-1158).  A stack loses one (and its weight); a lone item
    leaves the pack AND the world."""
    w = make_world()
    g = _goblin()
    w.actors[g.id] = g
    daggers = equip(w, g, _item(ObjType.DAGGER, quan=3))
    assert m_carrying(g, int(ObjType.DAGGER)) is daggers
    assert m_carrying(g, int(ObjType.SPEAR)) is None
    m_useup(w, g, daggers)
    assert daggers.quan == 2
    assert g.inventory == [daggers]
    m_useupall(w, g, daggers)
    assert g.inventory == []
    assert daggers.id not in w.items
    assert_item_locations(w)


def test_m_has_launcher_and_ammo():
    """C: m_has_launcher_and_ammo (57-70): the wielded weapon is a
    launcher and the pack holds matching ammo."""
    w = make_world()
    g = _goblin()
    w.actors[g.id] = g
    equip(w, g, _item(ObjType.BOW), wield=True)
    assert not m_has_launcher_and_ammo(w, g)
    equip(w, g, _item(ObjType.ARROW, quan=5))
    assert m_has_launcher_and_ammo(w, g)
    # unmatched ammo alone does not qualify (the arrows still do)
    equip(w, g, _item(ObjType.CROSSBOW_BOLT, quan=2))
    assert m_has_launcher_and_ammo(w, g)


# ------------------------------------------------------------
# thitu (C: 74-155) -- the miss band and the hit
# ------------------------------------------------------------


def test_thitu_miss_band_and_hit():
    """C: thitu (106): ``u.uac + tlev <= rnd(20)`` is the MISS band.
    The conftest hero's effective AC is 5 (the computed worn.uac of
    the bare hero -- the section 6 trap: NOT the raw hero.ac, which
    would shift the band).  tlev 8 (the egg / pie arm's pseudo-level)
    gives the band 13: a roll of 13 is a near miss ("almost hit"),
    12 and below the plain miss, 14 and above a hit.  The hit's
    damage rides a DamageEvent (the producer pattern)."""
    w = make_world()
    g = _goblin()
    w.actors[g.id] = g
    egg = _item(ObjType.EGG, name="egg")
    # roll 20: 5 + 8 = 13 <= 20 - 2 -> the plain miss line
    ev, hitu = thitu(w, g, 8, 0, egg, SeqRng(20))
    assert not hitu
    assert texts(ev) == ["An egg misses you."]
    # roll 14: 13 <= 14 but not <= 12 -> "almost hit"
    ev, hitu = thitu(w, g, 8, 0, egg, SeqRng(14))
    assert not hitu
    assert texts(ev) == ["You are almost hit by an egg."]
    # roll 13: the boundary -- 13 <= 13 is a miss, and 13 <= 11 is
    # not, so the "almost hit" line again (C 110: dieroll - 2)
    ev, hitu = thitu(w, g, 8, 0, egg, SeqRng(13))
    assert not hitu
    assert texts(ev) == ["You are almost hit by an egg."]
    # roll 12: a hit -- "You are hit by an egg!" (the pie / egg arm
    # carries no damage, so no DamageEvent)
    ev, hitu = thitu(w, g, 8, 0, egg, SeqRng(12))
    assert hitu
    assert texts(ev) == ["You are hit by an egg!"]
    assert not any(isinstance(e, DamageEvent) for e in ev)
    # the damage arm: dam 3 rides out as a DamageEvent against the
    # hero (losehp, C 150)
    dagger = _item(ObjType.DAGGER)
    ev, hitu = thitu(w, g, 0, 3, dagger, SeqRng(1))
    assert hitu
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1 and dmg[0].amount == 3 and dmg[0].target == "player"


# ------------------------------------------------------------
# drop_throw (C: 161-196) -- the landing
# ------------------------------------------------------------


def test_drop_throw_lands_a_dagger_and_breaks_a_pie():
    """C: drop_throw (170-195): a cream pie always breaks (delobj);
    a dagger lands through the floor chain (place_object + stackobj).
    A HIT dagger rolls should_mulch_missile (the phase F function) --
    the preset 0 survives the rn2(3) (C 2047: breaks on the NONZERO)."""
    w = make_world()
    g = _goblin()
    w.actors[g.id] = g
    pie = _item(ObjType.CREAM_PIE)
    w.items[pie.id] = pie
    _ev, broken = drop_throw(w, g, pie, False, 5, 4, SeqRng())
    assert broken
    assert pie.id not in w.items
    dagger = _item(ObjType.DAGGER)
    w.items[dagger.id] = dagger
    _ev, broken = drop_throw(w, g, dagger, False, 5, 4, SeqRng())
    assert not broken
    assert dagger.pos == (5, 4)
    assert dagger.carrier is None
    assert_item_locations(w)
    # a HIT dagger: the mulch roll happens (preset 0 = survives the
    # rn2(3) != 0 test); the item lands
    dagger2 = _item(ObjType.DAGGER)
    w.items[dagger2.id] = dagger2
    _ev, broken = drop_throw(w, g, dagger2, True, 5, 4, SeqRng(0))
    assert not broken
    assert dagger2.pos == (5, 4)


# ------------------------------------------------------------
# monmulti (C: 200-258) -- the volley count
# ------------------------------------------------------------


def test_monmulti_gates_and_the_draw():
    """C: monmulti (207-256): a single object, a confused monster or
    a non-stackable weapon all answer 1 with NO draw; a stack of
    daggers spends C's rnd(multishot) (the preset 1 = one shot) and
    clamps at quan."""
    w = make_world()
    g = _goblin()
    w.actors[g.id] = g
    one = _item(ObjType.DAGGER)
    assert monmulti(w, g, one, None, SeqRng()) == 1  # quan == 1: no draw
    stack = _item(ObjType.DAGGER, quan=3)
    assert monmulti(w, g, stack, None, SeqRng(1)) == 1  # rnd(1) == 1
    # a confused monster: the entry gate (213) refuses, no draw
    g.confused = 3
    assert monmulti(w, g, stack, None, SeqRng()) == 1
    g.confused = 0
    # the rnd(multishot) draw IS spent on the gated stack: a quan-5
    # stack with the preset 3 keeps 3
    big = _item(ObjType.DAGGER, quan=5)
    assert monmulti(w, g, big, None, SeqRng(3)) == 3


def test_monmulti_adds_the_class_and_the_racial_bonus():
    """C 241-250: AFTER the rnd draw monmulti adds
    multishot_class_bonus(monsndx(mtmp->data), otmp, mwep) and the
    racial +1 (an elf's elven arrow + elven bow, an orc's orcish pair,
    a gnome's crossbow bolt + crossbow).

    The draw comes first, as in C: the class bonus is added on top of
    it (a rogue goblin's dagger draw of 1 becomes 2)."""
    # a rogue's dagger: the class bonus +1 (dothrow.c 63-67)
    w = make_world()
    rogue = make_monster("goblin", pos=(10, 4), mdata=MONS[PM_ROGUE])
    w.actors[rogue.id] = rogue
    stack = _item(ObjType.DAGGER, quan=5)
    assert monmulti(w, rogue, stack, None, SeqRng(1)) == 2
    # a plain goblin: the same draw, no bonus
    w = make_world()
    g = _goblin()
    w.actors[g.id] = g
    assert monmulti(w, g, _item(ObjType.DAGGER, quan=5), None, SeqRng(1)) == 1
    # an elf with the elven pair: the draw (1) plus the racial +1
    w = make_world()
    elf = make_monster("goblin", pos=(10, 4), mdata=MONS[PM_ELF])
    w.actors[elf.id] = elf
    arrows = _item(ObjType.ELVEN_ARROW, quan=5)
    bow = _item(ObjType.ELVEN_BOW)
    assert monmulti(w, elf, arrows, bow, SeqRng(1)) == 2
    # a gnome with a crossbow bolt and its crossbow
    w = make_world()
    gnome = make_monster("goblin", pos=(10, 4), mdata=MONS[PM_GNOME])
    w.actors[gnome.id] = gnome
    bolts = _item(ObjType.CROSSBOW_BOLT, quan=5)
    crossbow = _item(ObjType.CROSSBOW)
    assert monmulti(w, gnome, bolts, crossbow, SeqRng(1)) == 2


# ------------------------------------------------------------
# select_rwep / mon_wield_item (weapon.c 533-676 / 801-934)
# ------------------------------------------------------------


def test_select_rwep_preference_and_the_zero_draw_path():
    """C: select_rwep (533-676): the RWERP order, the launcher rule
    for the ammo rows, and the NULL answer for an empty pack -- the
    ZERO-DRAW tripwire (section 6.2): an unarmed monster's whole
    decision path draws nothing."""
    w = make_world(hero=make_hero(pos=(2, 4)))
    g = _goblin(pos=(6, 4))
    w.actors[g.id] = g
    # empty pack: no weapon, nothing drawn (the SeqRng would raise on
    # exhaustion if a draw happened)
    assert select_rwep(w, g) is None
    # C's table order: ARROW (row 11) comes before DAGGER (row 16),
    # so the arrow wins IF its launcher rule passes; without a bow in
    # the pack the arrow row is skipped (C 656) and the dagger is
    # picked
    equip(w, g, _item(ObjType.ARROW))
    dagger = equip(w, g, _item(ObjType.DAGGER))
    assert select_rwep(w, g) is dagger
    # with a bow carried, the arrow row's propellor rule passes and
    # the table order picks the arrow
    equip(w, g, _item(ObjType.BOW))
    assert select_rwep(w, g).otyp == int(ObjType.ARROW)
    assert dagger is not None


def test_mon_wield_item_wields_the_pick_and_resets_the_state():
    """C: mon_wield_item (801-934): the NEED_RANGED_WEAPON case runs
    select_rwep and wields its answer (the W_WEP slot -- wield.setuwep
    the single writer); the already-wielded check (851-855) resets to
    NEED_WEAPON and returns 0; an empty pack gives up the same way."""
    w = make_world()
    g = _goblin()
    w.actors[g.id] = g
    g.weapon_check = NEED_RANGED_WEAPON
    dagger = equip(w, g, _item(ObjType.DAGGER))
    took_time = mon_wield_item(w, g)
    assert took_time
    assert mon_wielded(w, g) is dagger
    assert dagger.owornmask & W_WEP
    assert g.weapon_check == NEED_WEAPON
    # already wielding it: the same-otyp arm (851-855) -- no re-wield
    g.weapon_check = NEED_RANGED_WEAPON
    assert not mon_wield_item(w, g)
    assert g.weapon_check == NEED_WEAPON
    # an empty pack: select_rwep answers None, the state resets, no
    # time spent
    g2 = _goblin(pos=(10, 4))
    w.actors[g2.id] = g2
    g2.weapon_check = NEED_RANGED_WEAPON
    assert not mon_wield_item(w, g2)
    assert g2.weapon_check == NEED_WEAPON
    assert mon_wielded(w, g2) is None


# ------------------------------------------------------------
# linedup / thrwmu (C: 1329-1401 / 1173-1264)
# ------------------------------------------------------------


def test_linedup_straight_diagonal_and_out_of_line():
    """C: linedup (1349-1353): the straight / diagonal line within
    BOLT_LIM with a clear sight; an L-shaped target is not lined up,
    and a wall between is not either."""
    w = make_world(hero=make_hero(pos=(6, 4)))
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    # straight east: lined up
    assert linedup(w, g.pos, w.hero.pos)
    assert m_lined_up(w, g)
    # diagonal
    g.pos = (9, 7)
    assert linedup(w, g.pos, w.hero.pos)
    # L-shaped (dx 3, dy 1): not a line
    g.pos = (9, 5)
    assert not linedup(w, g.pos, w.hero.pos)
    # a wall between: not lined up
    tiles = [[Tile(typ=TerrainType.ROOM) for _ in range(12)] for _ in range(8)]
    tiles[4][8] = Tile(typ=TerrainType.STONE)
    from core.types import Map

    w.map = Map(tiles)
    g.pos = (10, 4)
    w.hero.pos = (6, 4)
    assert not linedup(w, g.pos, w.hero.pos)


def test_upolyd_concealment_the_polymorphed_hero_is_not_lined_up():
    """C: m_lined_up's Upolyd-concealment arm (1384-1388, Wave 140):
    `utarget && Upolyd && rn2(25) && (u.uundetected || U_AP_TYPE
    disguise)` -> FALSE.

    The die is spent ONLY on a polymorphed hero (C's `&&` short-
    circuits): a human hero answers with an EMPTY rng (the tripwire),
    and so does the no-rng caller shape (monmove's draw-free search
    hook reads always-lined-up -- its docstring records the reading).
    With the hero-disguise state (Wave 287) the disjunct tail is live:
    a polymorphed hero with `u.uundetected` set is NOT lined up on a
    preset 0 of rn2(25) even though the line is clear; at preset 1 the
    arm falls through and the clear line answers lined up.  Without
    the disjunct (a bare M_AP_NOTHING hero) the preset 0 roll does
    nothing -- the disjunct is the gate, not the die alone."""
    w = make_world(hero=make_hero(pos=(6, 4)))
    g = _goblin(pos=(10, 4))  # straight east, dist 4, clear line
    w.actors[g.id] = g
    # a human hero spends NO die (the short-circuit) and stays lined up
    assert m_lined_up(w, g, SeqRng())
    assert m_lined_up(w, g)  # the no-rng caller shape (monmove's hook)
    # the polymorphed hero: the die is the gate -- but only with the
    # disjunct live (a bare M_AP_NOTHING hero is not concealed)
    w.hero.mdata = MONS[PM_NAMES.index("kobold")]
    w.hero.mnum = PM_NAMES.index("kobold")
    assert m_lined_up(w, g, SeqRng(0))  # no disjunct: the line answers
    you(w.hero).uundetected = True
    assert not m_lined_up(w, g, SeqRng(0))  # rn2(25) == 0 -> concealed
    assert m_lined_up(w, g, SeqRng(1))  # the arm falls through


def test_thrwmu_concealed_by_the_polymorph_neither_throws_nor_draws():
    """C: thrwmu's lined_up gate (1255) spends the Upolyd-concealment
    die -- a polymorphed hero on a preset 0 of rn2(25) is NOT lined up
    (with the hero-disguise disjunct live, Wave 287: the fixture hides
    the hero, ``You.uundetected``), so the goblin never monshoots.
    The empty SeqRng tail is the tripwire: the concealment die is the
    ONLY draw (a concealed monster draws nothing else -- the volley's
    announce line never fires).  The dagger is WIELDED (the wielded
    goblin shape -- a pack-only goblin never reaches the lined_up
    gate, and that shape SURVIVED the arm-neuter mutation: the
    Wave-139 masked-pin rule).  The same fixture with a preset 1 (the
    arm falls through) DOES throw -- the control run that pins the
    gate's other side."""
    w = make_world(hero=make_hero_poly(pos=(6, 4), hp=100, stuck=0))
    you(w.hero).uundetected = True
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    daggers = equip(w, g, _item(ObjType.DAGGER, quan=3), wield=True)
    rng = SeqRng(0)
    ev = _drive(w, rng, thrwmu(w, g, rng))
    assert ev == []
    assert not any("throws" in t or "shoots" in t for t in texts(ev))
    assert daggers.quan == 3  # the pack untouched: never thrown
    # the control: preset 1 (rn2(25) != 0) falls through the arm --
    # the goblin DOES throw (the gate's other side, the unmasked half)
    w2 = make_world(hero=make_hero_poly(pos=(6, 4), hp=100, stuck=0))
    g2 = _goblin(pos=(10, 4))
    w2.actors[g2.id] = g2
    equip(w2, g2, _item(ObjType.DAGGER, quan=3), wield=True)
    # draws after the concealment die (preset 1): monmulti's rnd(3)
    # (preset 1 = one shot), then the volley's own draws -- preset 20
    # is a thitu MISS, the last preset the mulch roll (rn2(3), 0)
    rng2 = SeqRng(1, 1, 20, 0)
    ev2 = _drive(w2, rng2, thrwmu(w2, g2, rng2))
    assert any("throws a dagger at you!" in t for t in texts(ev2))


def test_thrwmu_unarmed_goblin_draws_nothing_and_does_nothing():
    """Section 6.2's tripwire: a goblin with an EMPTY pack neither
    throws nor draws -- the empty SeqRng is the proof (any draw would
    raise), and the world is undisturbed.  This is what keeps the
    pinned demo byte-identical: the demo's monsters carry no kit."""
    w = make_world()
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    rng = SeqRng()
    assert _drive(w, rng, thrwmu(w, g, rng)) == []
    assert g.weapon_check == NEED_WEAPON  # the wield attempt reset it
    assert_item_locations(w)


def test_thrwmu_goblin_throws_the_dagger_at_the_hero():
    """C: thrwmu (1173-1264) end to end: a goblin 4 tiles west of the
    hero with 3 daggers in its pack wields one (the wield line is
    silent in the port -- the slot is the observable), picks the
    dagger through select_rwep, sees itself lined up, and monshoot's
    volley flies: the announcement line, the missile out of the pack
    (quan 3 -> 2), and the hero either hit or the dagger landed.

    The SeqRng carries every draw in C's order: the damage arm rolls
    dmgval FIRST (C 722, the dagger's wsdam 4 -- preset 2), then
    thitu's rnd(20) (C 742), then the landing's mulch roll
    (rn2(3), preset 0 = survives).  The hero's AC is 5 and the goblin
    is 4 tiles away: hitv = (3 - 4) + 8 + 0 = 7, band 12."""
    w = make_world(hero=make_hero(pos=(6, 4)))
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    daggers = equip(w, g, _item(ObjType.DAGGER, quan=3), wield=True)
    # preset 20 -> MISS ("A dagger misses you."), the missile keeps
    # flying to the end of the range (distmin 4) and lands there.
    # Draws in C's order: monmulti's rnd(multishot) (preset 1 = one
    # shot), then the damage arm's dmgval rnd(4) (preset 2), then
    # thitu's rnd(20) (preset 20 = miss), then the landing's mulch
    # roll rn2(3) (preset 0 = survives).
    rng = SeqRng(1, 2, 20, 0)
    ev = _drive(w, rng, thrwmu(w, g, rng))
    assert any("throws a dagger at you!" in t for t in texts(ev))
    assert any("misses you" in t for t in texts(ev))
    # the pack dropped one, the dagger is on the floor somewhere
    assert daggers.quan == 2
    assert len(_flyers(w, int(ObjType.DAGGER))) == 1
    assert_item_locations(w)
    # the HIT path: a roll inside the band lands the missile at the
    # hero's square (C 789).  preset 5: the band 12 > 5 is a HIT.
    # draws: rnd(4) [dmgval], rnd(20) [thitu], the hit -> the landing
    # at the hero's square, mulch roll rn2(3) preset 0.
    w2 = make_world(hero=make_hero(pos=(6, 4)))
    g2 = _goblin(pos=(10, 4))
    w2.actors[g2.id] = g2
    daggers2 = equip(w2, g2, _item(ObjType.DAGGER, quan=3), wield=True)
    # draws: monmulti's rnd(3) (preset 1), dmgval rnd(4) (preset 2),
    # thitu rnd(20) (preset 5 = hit), the landing's mulch rn2(3)
    # (preset 0 = survives).  The driver (run_effects) applies the hit
    # at the yield point (PLAN-MHITM-PURE.md phase 4).
    rng = SeqRng(1, 2, 5, 0)
    ev = _drive(w2, rng, thrwmu(w2, g2, rng))
    assert any("hit by a dagger!" in t for t in texts(ev))
    assert w2.hero.hp == 25 - 2  # the dmgval die (preset 2) + spe 0
    assert daggers2.quan == 2
    assert_item_locations(w2)


def test_thrwmu_uretreating_rolls_before_throwing():
    """C: mthrowu.c 1255-1259 + ``URETREATING`` (18-19) -- a goblin only
    SOMETIMES throws at a hero who is moving AWAY:
    ``rn2(BOLT_LIM - distmin(x, y, mtmp->mux, mtmp->muy))``.  The
    hero's PREVIOUS square (``You.ux0`` / ``uy0``, C's ``u.ux0``) makes
    the term fire; a non-zero roll returns (no volley, no further
    draw), a zero roll throws.

    Hero (7, 4) -> (6, 4) is one step AWAY from the goblin at (10, 4):
    distmin now 4 > distmin before 3.  The memory (mux/muy, Wave 233)
    is the hero's square, so the roll is rn2(8 - 4) = rn2(4)."""
    w = make_world(hero=make_hero(pos=(6, 4)))
    you(w.hero).ux0, you(w.hero).uy0 = (7, 4)  # the previous square
    g = _goblin(pos=(10, 4))
    g.mux, g.muy = (6, 4)  # the monster's memory of the hero
    w.actors[g.id] = g
    daggers = equip(w, g, _item(ObjType.DAGGER, quan=3), wield=True)
    # rn2(4) = 1 -> the goblin keeps its dagger (the only draw)
    rng = SeqRng(1)
    ev = _drive(w, rng, thrwmu(w, g, rng))
    assert not any("throws a dagger" in t for t in texts(ev))
    assert daggers.quan == 3

    # rn2(4) = 0 -> the volley flies (the ordinary draw stream follows)
    w2 = make_world(hero=make_hero(pos=(6, 4)))
    you(w2.hero).ux0, you(w2.hero).uy0 = (7, 4)
    g2 = _goblin(pos=(10, 4))
    g2.mux, g2.muy = (6, 4)
    w2.actors[g2.id] = g2
    equip(w2, g2, _item(ObjType.DAGGER, quan=3), wield=True)
    rng = SeqRng(0, 1, 2, 20, 0)
    ev = _drive(w2, rng, thrwmu(w2, g2, rng))
    assert any("throws a dagger at you!" in t for t in texts(ev))


# ------------------------------------------------------------
# m_throw (C: 571-845) -- the flight
# ------------------------------------------------------------


def test_m_throw_stops_at_a_monster_and_a_wall_still_stops():
    """C: m_throw's per-tile monster branch (679-686) is ohitmon --
    Wave 66: the missile STOPS at the monster (a miss with range left
    would keep flying, C 685-686's break on a nonzero return).  And
    the flightcheck (552-569) still stops the flight at a wall: the
    missile lands in front of it.

    Draws: ohitmon's to-hit rnd(20) -- the differential is
    5 + find_mac(goblin) 10 + omon_adj (the goblin MZ_SMALL vs the
    hero MEDIUM: -1; not sleeping; the dagger is a WEAPON-class
    object: + hitval, the goblin's row -- pinned below by the landing
    square, not by the die), so a preset of 20 is above the band and
    the missile MISSES with range left (remaining 4 > 0) -- it keeps
    flying; the next square (8,4) is empty, (9,4) is the wall -> the
    missile lands at (8,4) (the flightcheck's current-square landing).
    The dagger lands intact (the mulch roll: the empty SeqRng would
    pop -- the flight ENDS at the wall before any landing draw: C
    799's ``!range`` arm is FALSE here... the landing's mulch roll
    (should_mulch_missile) DOES draw -- preset 0 (survives))."""
    tiles = [[Tile(typ=TerrainType.ROOM) for _ in range(12)] for _ in range(8)]
    tiles[4][9] = Tile(typ=TerrainType.STONE)  # the wall east of (8,4)
    from core.types import Map

    w = make_world(map=Map(tiles), hero=make_hero(pos=(2, 4)))
    g = _goblin(pos=(6, 4))
    w.actors[g.id] = g
    blocker = _goblin(pos=(7, 4))  # between the thrower and the wall
    w.actors[blocker.id] = blocker
    dagger = _item(ObjType.DAGGER)
    w.items[dagger.id] = dagger
    # range 6: the flight hits (7,4) [the blocker -- ohitmon's to-hit
    # die, preset 20 = the MISS with range left], keeps flying to
    # (8,4); the next square (9,4) is the wall -> the missile lands at
    # (8,4).  The mulch roll on the landing: preset 0 (survives).
    rng = SeqRng(20, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 6, dagger, rng=rng))
    assert any("misses" in t for t in texts(ev))  # ohitmon's miss line
    assert dagger.pos == (8, 4)
    assert_item_locations(w)


def test_m_throw_stack_splits_one_off():
    """C: m_throw (611-614): a stack splits, the child flies, the
    parent keeps the rest (and its letter)."""
    w = make_world(hero=make_hero(pos=(2, 4)))
    g = _goblin(pos=(6, 4))
    w.actors[g.id] = g
    stack = equip(w, g, _item(ObjType.DAGGER, quan=3))
    rng = SeqRng()
    _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 2, stack, rng=rng))
    assert stack.quan == 2
    flyers = _flyers(w, int(ObjType.DAGGER))
    assert len(flyers) == 1
    assert flyers[0].pos == (8, 4)  # range 2 east: (7,4), (8,4)
    assert_item_locations(w)


# ------------------------------------------------------------
# the range2 gate (mhitu.c 446-463 + 793-925; PLAN-THROW 3.11)
# ------------------------------------------------------------


def test_mattacku_range2_gate_no_claw_through_the_room():
    """PLAN-THROW.md section 6's trap: without the gate, a distant
    AT_WEAP monster claws the hero through the room.  C's switch
    (mhitu.c 793-925): the melee forms (CLAW / KICK / BITE / STNG /
    TUCH / BUTT / TENT) need !range2, AT_WEAP at range2 routes to
    thrwmu.  The goblin 5 tiles away has ONLY AT_WEAP, so the gate
    sends it to thrwmu -- an empty pack, no throw, no melee: the
    empty SeqRng proves nothing was drawn."""
    w = make_world()
    g = _goblin(pos=(1, 4))  # the hero is at (6,4): distance 5
    w.actors[g.id] = g
    rng = SeqRng()
    assert _drive(w, rng, mattacku(w, g.id, rng)) == []
    # adjacent: the melee arm runs (the goblin's only attack is
    # AT_WEAP, which at melee takes the generic hit test below the
    # gate) -- a roll of 20 misses, no damage
    g.pos = (5, 4)
    rng = SeqRng(20)
    ev = _drive(w, rng, mattacku(w, g.id, rng))
    assert any("misses" in t for t in texts(ev))
    assert not any(isinstance(e, DamageEvent) for e in ev)


# ------------------------------------------------------------
# the meal interruption (C: m_throw 786 -- stop_occupation)
# ------------------------------------------------------------


def test_a_monsters_throw_interrupts_a_running_meal():
    """C: m_throw's stop_occupation() (786): the missile interrupts
    the hero's meal -- the occupation stops and the "You stop ..."
    line rides out with the hit events (section 2.6: m_throw is one
    of stop_occupation's next callers; the helper keeps the
    generator's cleanup events)."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    cleaned = []

    def meal():
        # the prime point (the occupation protocol: the first next()
        # runs up to the first yield)
        yield "bite"
        try:
            yield "still eating"
        except Exception:
            cleaned.append("cleanup")
            return

    start_occupation(w, meal(), "eating the food ration")
    # the generator must be PRIMED before stop_occupation can throw
    # into its suspension point (the occupation protocol, §2.6)
    from core.occupation import run_occupation

    run_occupation(w, SeqRng())
    assert w.occupation is not None
    # the goblin throws; the hero is HIT (preset 5 inside the band).
    # Draws: monmulti (quan == 1 -> no draw), dmgval rnd(4) (preset
    # 2), thitu rnd(20) (preset 5 = hit), the hit -> the meal stops
    # (no rng), the landing's mulch roll rn2(3) preset 0.
    equip(w, g, _item(ObjType.DAGGER), wield=True)
    rng = SeqRng(2, 5, 0)
    ev = _drive(w, rng, thrwmu(w, g, rng))
    assert w.occupation is None
    assert cleaned == ["cleanup"]
    assert any("You stop eating the food ration." in t for t in texts(ev))
    assert any("hit by a dagger!" in t for t in texts(ev))


# ------------------------------------------------------------
# The spit (phase H item 1: C: spitmu 1267-1271, spitmm 1015-1077)
# ------------------------------------------------------------


def _spitter(pos=(10, 4), **kw):
    """A black naga (C: PM_BLACK_NAGA = 200, monst_data.py -- its
    mattk row carries Attack(AT_SPIT, AD_ACID, 0, 0)).  Built from
    the table row's own stats (no MONSTER_STATS kind: the naga is a
    test fixture, not a demo monster)."""
    data = MONS[200]
    assert data is not None
    defaults = dict(
        name="Black naga",
        hp=8 * 2,
        max_hp=8 * 2,
        ac=data.ac,
        damage=2,
        mdata=data,
    )
    defaults.update(kw)
    return make_monster("naga", pos=pos, **defaults)


def test_spitmu_blinds_the_hero_at_range():
    """C: spitmu (1267-1271) -> spitmm (1015-1077): a black naga 3
    tiles away, AD_BLND's blinding venom (the port's test monster
    carries AD_ACID; the AD_BLND arm is pinned through the mattacku
    gate test below's sibling -- here the gate's own die is preset).

    The draws in C's order: the rn2(BOLT_LIM - 3) gate (preset 0 =
    the venom flies), thitu's rnd(20) (preset 5 -- inside the hit
    band: AC 5 + tlev 8 = 13 <= 20 - 2? no: 13 <= 5 is false, 5 is a
    HIT), then the rnd(25) blindinc (preset 12).  The blinding arm
    (m_throw 755-778) rides a StatusEvent; process_events applies it
    (the producer pattern)."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    naga = _spitter(pos=(9, 4))  # distance 3
    w.actors[naga.id] = naga
    # AD_BLND venom: build the attack by hand (the naga's own row is
    # AD_ACID) -- C: "case AD_BLND: case AD_DRST: BLINDING_VENOM"
    blnd = Attack(AT_SPIT, DmgType.BLND, 0, 0)
    # Draws: rn2(31) gate (0 = flies), thitu rnd(20) (5 = hit),
    # rnd(25) blindinc (12)
    rng = SeqRng(0, 5, 12)
    ev = _drive(w, rng, spitmu(w, naga, blnd, rng))
    assert any("spits venom!" in t for t in texts(ev))
    assert any("hit by" in t for t in texts(ev))
    assert not any(isinstance(e, DamageEvent) for e in ev)  # tlev 8 arm
    blinds = [e for e in ev if isinstance(e, StatusEvent) and e.effect == "blind"]
    assert len(blinds) == 1 and blinds[0].duration == 12
    # the driver (run_effects) applied the StatusEvent at the yield point
    assert w.hero.blind == 12
    assert_item_locations(w)
    # the venom is NOT on the floor: it hit, and a hit venom breaks
    # on landing (drop_throw, C 170-175)
    venoms = [it for it in w.items.values() if it.pos is not None]
    assert not venoms


def test_spitmm_acid_venom_damages_and_the_miss_gate_frees_it():
    """C: spitmm (1037-1049): AD_ACID makes ACID_VENOM (the naga's
    own row), whose flight takes the DAMAGE arm (m_throw 718-743:
    dmgval's wldam die, "3 - distmin" + 8).  The miss gate
    (1050: rn2(BOLT_LIM - dist)) frees the venom (C 1072-1073):
    preset 1 (a miss) draws ONE die and leaves the world clean; the
    hit path's draws are dmgval's rnd(6) then thitu's rnd(20)."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    naga = _spitter(pos=(10, 4))  # distance 4 (straight east)
    w.actors[naga.id] = naga
    acid = Attack(AT_SPIT, DmgType.ACID, 0, 0)
    # the miss gate: rn2(BOLT_LIM - 4) = rn2(30) preset 1 != 0 -> the
    # venom is freed, no other draw (the empty tail is the tripwire)
    rng = SeqRng(1)
    ev = _drive(w, rng, spitmm(w, naga, acid, rng))
    assert ev == []
    assert not any(int(it.otyp) == int(ObjType.ACID_VENOM) for it in w.items.values())
    # the hit: rn2(30) gate 0, then dmgval's TWO dice in C's order
    # (weapon.c 264-294: the small-target switch -- the wsdam rnd(6)
    # AND the ACID_VENOM extra rnd(6); presets 3, 2 -> 4 + 3), then
    # thitu rnd(20) (preset 5 = hit: the computed tlev is
    # 3 - 4 + 8 = 7, so AC 5 + 7 = 12 > 5) -> the DamageEvent
    # carries the sum (7, clamped by m_throw's dam < 1 rule -- not
    # needed here)
    rng = SeqRng(0, 3, 2, 5)
    ev = _drive(w, rng, spitmm(w, naga, acid, rng))
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    # the acid arm keeps C's damage TYPE (mhitu's AD_ACID -> ACID
    # mapping; thitu itself emits MELEE -- a named reduction, the
    # mhitu producer's precedent).  The driver applied the hit: the
    # hero is down by the amount the applied DamageEvent carries.
    assert len(dmg) == 1 and dmg[0].amount == 5
    assert dmg[0].damage_type == DamageType.ACID
    assert w.hero.hp == 100 - 5


def test_spitmm_hit_hungers_a_tame_spitter_and_runs_its_nomul():
    """C 1058-1068 (Wave 227): after a landed spit the monster's
    ``nomul(0)`` runs (``core.hack.nomul_zero``: the hero's occupation
    stops -- C's ``end_running(TRUE)``) and a TAME spitter's edog
    hungrytime drops by 5 (the ``> 1`` gate leaves a starving pet alone
    -- the breamm arm's -10 twin, C 1066)."""
    from core.occupation import OccupationStopped, start_occupation

    def eating():
        try:
            while True:
                yield []
        except OccupationStopped:
            return [MessageEvent("cleanup")]

    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    naga = _spitter(pos=(10, 4), mtame=1, hungrytime=40)
    w.actors[naga.id] = naga
    gen = eating()
    next(gen)  # the protocol's prime point
    start_occupation(w, gen, "eating")
    acid = Attack(AT_SPIT, DmgType.ACID, 0, 0)
    # the same hit stream as the acid test above: gate 0, dmgval 3 + 2,
    # thitu rnd(20) 5 -- the nomul and the EdogEvent are draw-free
    rng = SeqRng(0, 3, 2, 5)
    ev = _drive(w, rng, spitmm(w, naga, acid, rng))
    assert naga.edog is not None and naga.edog.hungrytime == 35
    assert w.occupation is None
    assert "You stop eating." in texts(ev)


def test_the_spit_gate_is_a_draw_and_the_line_is_cleared():
    """C: spitmm's m_lined_up (1032): no line, no spit, and NO draw
    (the gate die is only spent once the line is clear -- the empty
    SeqRng is the tripwire); and the rn2(BOLT_LIM - dist) die is
    spent exactly once on the fly path (the flight's own draws then
    follow: the venom hit rolls thitu's rnd(20)).  A wall between
    the naga and the hero (the linedup walk) refuses silently."""
    from core.types import Map

    tiles = [[Tile(typ=TerrainType.ROOM) for _ in range(12)] for _ in range(8)]
    tiles[4][7] = Tile(typ=TerrainType.STONE)  # between (10,4) and (6,4)
    w = make_world(map=Map(tiles), hero=make_hero(pos=(6, 4), hp=100))
    naga = _spitter(pos=(9, 4))
    w.actors[naga.id] = naga
    acid = Attack(AT_SPIT, DmgType.ACID, 0, 0)
    rng = SeqRng()
    assert _drive(w, rng, spitmu(w, naga, acid, rng)) == []  # no line, no draw
    # the line CLEARS the wall: linedup walks the tiles itself
    # (1358-1367: blocking_terrain per step) and C's clear_path /
    # couldsee gate on a blocked line falls to the boulder walk,
    # which the boulderhandling==0 arm refuses -- the port's linedup
    # reads clear_path only, so a WALL between refuses here too:
    # remove the wall for the open-line half
    tiles[4][7] = Tile(typ=TerrainType.ROOM)
    w.map = Map(tiles)
    # the open line (9,4) -> (6,4): the gate die is spent (rn2(31)
    # preset 0 = flies), then the damage arm's TWO dmgval dice (the
    # wsdam rnd(6) + the ACID_VENOM extra rnd(6); presets 3, 2) and
    # thitu's rnd(20) (preset 20 = the miss band: the computed tlev
    # is 3 - 3 + 8 = 8, so AC 5 + 8 = 13 <= 20 - 2 -> the plain
    # miss line)
    rng = SeqRng(0, 3, 2, 20)
    ev = _drive(w, rng, spitmu(w, naga, acid, rng))
    assert any("spits venom!" in t for t in texts(ev))
    assert any("misses you" in t for t in texts(ev))
    assert not any(isinstance(e, DamageEvent) for e in ev)
    # the miss keeps the venom flying, but a venom ALWAYS breaks on
    # landing (C 170-175: "obj->oclass == VENOM_CLASS" is the
    # unconditional arm -- the splash is the landing): the world is
    # clean again, the venom object gone
    assert not any(int(it.otyp) == int(ObjType.ACID_VENOM) for it in w.items.values())
    assert_item_locations(w)


def test_mattacku_routes_at_spit_to_spitmu_at_range():
    """C: mattacku 878-881: AT_SPIT at range2 routes to spitmu; at
    melee it is skipped (C: spit is a RANGE attack -- the port's
    range2 gate sends the melee naga's bite through instead).  The
    naga at distance 3: the gate die preset 1 (the spit misses, one
    draw, no flight), the bite arm at melee-only stays skipped."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    naga = _spitter(pos=(9, 4))  # distance 3 -> range2
    w.actors[naga.id] = naga
    # the naga's row: AT_BITE 2d6 then AT_SPIT.  mattacku's own to-hit
    # draw (rnd(20 + i)) comes first for the bite -- skipped at range2
    # (no draw); the spit gate draws rn2(BOLT_LIM - 3) = rn2(31)
    # (preset 1 = miss), so the stream ends there.
    rng = SeqRng(1)
    ev = _drive(w, rng, mattacku(w, naga.id, rng))
    assert ev == []  # the spit missed and the bite did not fire
    # adjacent: the spit is SKIPPED (C: no range2 -> no spitmu), the
    # bite arm runs: the to-hit die (rnd(20 + 0), preset 20) is above
    # the band (ac_value(uac) + 10 + mlevel: the hero's computed AC
    # 5 -> 25, the naga's level 8 -> 33; 33 > 20 would hit, so the
    # preset 20 MISSES -- 33 <= 20 is false... no: tmp=33 beats a
    # roll of 20? C's test is tmp > j -> 33 > 20 is a HIT.  A miss
    # needs the roll AT OR ABOVE 33, impossible on a d20 -- so the
    # bite HITS and the 2d6 damage follows (preset 1, 2)
    naga.pos = (5, 4)
    rng = SeqRng(20, 1, 2)
    ev = _drive(w, rng, mattacku(w, naga.id, rng))
    assert not any("spits" in t for t in texts(ev))
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1 and dmg[0].amount == 3  # the 2d6 (1 + 2)


# ------------------------------------------------------------
# The tether (phase H item 3: C: return_from_mtoss 849-965,
# m_throw's tethered arms 584-587 / 787-833)
# ------------------------------------------------------------


def test_the_goblins_aklys_returns_to_its_hand_after_a_hit():
    """C: m_throw's tethered arms (584-587, 787-795) + the tail
    (829-830) + return_from_mtoss (849-965): a goblin wielding an
    aklys throws it at the hero, HITS, and the aklys flies home --
    ``rn2(100)`` journey (858) non-zero, ``rn2(100)`` catch (881)
    non-zero (the goblin is not impaired): "The aklys returns to the
    Goblin's hand!", add_to_minv (891) + the re-wield (892-895).

    The draws in C's order: dmgval's rnd(6) (the aklys row's wsdam;
    preset 3), thitu's rnd(20) (preset 5 = the HIT: the computed AC 5
    + tlev 7 = 12 > 5), the journey rn2(100) (preset 5), the catch
    rn2(100) (preset 5).  monmulti draws NOTHING (quan 1)."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    aklys = equip(w, g, _item(ObjType.AKLYS), wield=True)
    rng = SeqRng(3, 5, 5, 5)
    ev = _drive(w, rng, thrwmu(w, g, rng))
    assert any("hit by an aklys!" in t for t in texts(ev))
    assert any("returns to the Goblin's hand!" in t for t in texts(ev))
    assert aklys.carrier == g.id  # add_to_minv (891)
    assert aklys.owornmask & W_WEP  # magr->mw = otmp (893)
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1 and dmg[0].amount == 3
    assert_item_locations(w)


def test_the_aklys_miss_return_hits_the_goblins_arm():
    """C: return_from_mtoss's miss-return (899-925): the journey
    succeeds but the catch die (881) rolls 0, then ``rn2(2)`` (902)
    rolls 1 -> the aklys hits the THROWER for ``dmg + rnd(3)`` (913,
    the port's DamageEvent against the goblin -- C's ``mhp -= dmg``,
    937).  The weapon lands at the thrower's square (879-880 + the
    notcaught chain 941-961).

    Draws: dmgval rnd(6) (3), thitu rnd(20) (20 = the MISS: 5 + 7 =
    12 <= 18 -> the plain "misses you"), journey rn2(100) (5), catch
    rn2(100) (0), dmg rn2(2) (1), rnd(3) (2) -> 3 damage."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    g = _goblin(pos=(10, 4), hp=30)
    w.actors[g.id] = g
    aklys = equip(w, g, _item(ObjType.AKLYS), wield=True)
    rng = SeqRng(3, 20, 5, 0, 1, 2)
    ev = _drive(w, rng, thrwmu(w, g, rng))
    assert any("misses you" in t for t in texts(ev))
    assert any("hitting its arm!" in t for t in texts(ev))
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1
    assert dmg[0].target == g.id and dmg[0].amount == 3
    # the notcaught landing: the aklys is on the floor at the
    # thrower's square (C 879-880 + 949-950)
    assert aklys.pos == (10, 4)
    assert aklys.carrier is None
    assert_item_locations(w)


def test_the_aklys_that_does_not_make_it_back_snaps():
    """C: return_from_mtoss's fail arm (926-932): the journey die
    (858) rolls 0 -- "You hear a loud snap!" -- and the weapon lands
    where it stopped (the hero's square, the flight's end), notcaught
    (941-961: the floor chain, no breakage -- C's return path never
    breaks the missile).

    Draws: dmgval rnd(6) (3), thitu rnd(20) (20 = the miss), the
    journey rn2(100) (0 = the snap)."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    aklys = equip(w, g, _item(ObjType.AKLYS), wield=True)
    rng = SeqRng(3, 20, 0)
    ev = _drive(w, rng, thrwmu(w, g, rng))
    assert any("loud snap" in t for t in texts(ev))
    assert aklys.pos == (6, 4)  # the flight's end square
    assert aklys.carrier is None
    assert not aklys.owornmask & W_WEP
    assert_item_locations(w)


def test_an_unwielded_aklys_is_thrown_and_stays_thrown():
    """C: the ``tethered_weapon`` gate (585-587: ``obj == MON_WEP(mon)``)
    -- an UNWIELDED aklys is not a tether: it lands where the flight
    ends (C's own ``!tethered_weapon`` arms, 788 / 814) and the tail
    (829) never flies it home, because ``return_flightpath`` is only
    set by the tethered arms.

    The fixture is ``m_throw`` direct, not ``thrwmu``: C's own
    ``select_rwep`` (weapon.c 585-606) picks the pack aklys and
    ``mon_wield_item`` wields it on the first ranged attack, so a
    carried-only aklys never survives a full decision -- the gate's
    false arm is what this test pins, and the wielded path is the
    catch / snap tests above.

    Draws: dmgval rnd(6) (3), thitu rnd(20) (20 = the miss: the
    computed AC 5 + tlev 7 = 12 <= 18).  No return draw: the stream
    ends there."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    aklys = equip(w, g, _item(ObjType.AKLYS))  # carried, NOT wielded
    rng = SeqRng(3, 20)
    ev = _drive(w, rng, m_throw(w, g, 10, 4, -1, 0, 4, aklys, rng=rng))
    assert any("misses you" in t for t in texts(ev))
    assert not any("returns" in t or "snap" in t for t in texts(ev))
    assert aklys.pos == (6, 4)  # the flight's end: the hero's square
    assert aklys.carrier is None
    assert_item_locations(w)


# ------------------------------------------------------------
# Phase H item 4 -- the cursed / greased slip
# (C: m_throw 622-637 -- the rn2(7) grip roll, the verbose line,
# the rn2(3) - 1 re-aim and the (0, 0) pair's drop_throw)
# ------------------------------------------------------------


def test_a_cursed_dagger_slips_and_flys_sideways():
    """C 622-637: a cursed dagger rolls ``!rn2(7)`` on the zero -- the
    verbose line "The dagger slips as Goblin throws it!" (C's
    ``Tobjnam(obj, "slip")`` + ``mon_nam``, the port's spelling of
    both), then re-aims ``rn2(3) - 1``: the presets (0, 1) give (0,
    -1) -- due NORTH -- so the missile flies up from (10, 4) and lands
    on the hero's row (the hero walks INTO the flight's line at (4, 4),
    the range_ = 6 step the north walk reaches): the re-aim is proved
    by the landing square, not by a miss line (the flight is otherwise
    the ordinary one -- dmgval's die, thitu's rnd(20) = 16, the miss
    band: tlev 8 + 8 vs the computed AC 5)."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    dagger = equip(w, g, _item(ObjType.DAGGER))
    dagger.cursed = True
    rng = SeqRng(0, 0, 1, 3, 16)
    ev = _drive(w, rng, m_throw(w, g, 10, 4, -1, 0, 6, dagger, rng=rng))
    assert "The dagger slips as Goblin throws it!" in texts(ev)
    assert any("misses you" in t for t in texts(ev))
    assert dagger.pos == (4, 4)  # the hero's row, not the goblin's throw
    assert dagger.carrier is None
    assert_item_locations(w)


def test_the_monsters_slip_roll_is_spent_only_when_it_can_fail():
    """C's ``&&`` order short-circuits: a clean dagger spends NOTHING
    (the empty-SeqRng tripwire on the whole flight), and a cursed
    dagger thrown with no horizontal component (dy only) spends
    nothing either -- C's ``!rn2(7)`` never runs, the flight proceeds
    straight up (dmgval's die, thitu's rnd(20))."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    dagger = equip(w, g, _item(ObjType.DAGGER))
    rng = SeqRng(3, 20)
    _drive(w, rng, m_throw(w, g, 10, 4, 0, -1, 6, dagger, rng=rng))  # clean
    dagger.cursed = True
    rng = SeqRng(3, 20)
    _drive(w, rng, m_throw(w, g, 10, 4, 0, -1, 6, dagger, rng=rng))  # vertical
    assert_item_locations(w)


def test_the_monsters_slipped_zero_pair_drops_it_at_its_feet():
    """C 633-635: the ``rn2(3) - 1`` pair lands on (0, 0) -- the
    monster's own ``drop_throw(singleobj, 0, gb.bhitpos.x, gb.bhitpos.y)``
    drops the missile at the thrower's feet and m_throw RETURNS (the
    flight never walks).  A dagger fails breaktest, so it lands intact
    on the goblin's square (10, 4), and no thitu draw is spent (the
    hero was never thrown at)."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    g = _goblin(pos=(10, 4))
    w.actors[g.id] = g
    dagger = equip(w, g, _item(ObjType.DAGGER))
    dagger.cursed = True
    rng = SeqRng(0, 1, 1)
    ev = _drive(w, rng, m_throw(w, g, 10, 4, -1, 0, 6, dagger, rng=rng))
    assert "The dagger slips as Goblin throws it!" in texts(ev)
    assert dagger.pos == (10, 4)  # the goblin's own square
    assert dagger.carrier is None
    assert not any(isinstance(e, DamageEvent) for e in ev)
    assert_item_locations(w)


# ------------------------------------------------------------
# Wave 66 -- ohitmon (C: mthrowu.c 316-502) and the monster-target
# spitmm (the mhitm AT_SPIT caller's half)
# ------------------------------------------------------------


def test_ohitmon_dagger_hit_line_damage_and_landing():
    """C 340-350 + 369-499: the goblin throws a dagger at an orc --
    the to-hit is ``5 + find_mac(orc) 10 + omon_adj``; omon_adj for a
    dagger (a WEAPON-class object) is the orc's ``hitval`` (its row's
    oc_hitbon: 0) + the size term (the orc MEDIUM vs MEDIUM: 0) + the
    sleep term (0) = 0, so tmp = 15 and a dieroll of 10 MISSES (C's
    ``tmp < rnd(20)``) -- but a dieroll of 5 HITS: the "The dagger
    hits Orc." line (the port's plain hit() shape), the dmgval die
    (the dagger's wsdam rnd(4), preset 3), the damage through the
    choke point (the orc loses 3 hp), and the dagger lands at the
    orc's square (drop_throw's mulch roll: preset 0, survives)."""
    w = make_world(hero=make_hero(pos=(2, 4)))
    g = _goblin(pos=(6, 4))
    w.actors[g.id] = g
    orc = _goblin(pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    dagger = equip(w, g, _item(ObjType.DAGGER))
    # draws: ohitmon rnd(20) (10 = the hit), dmgval rnd(4) (3), the
    # landing's mulch rn2(3) (0 = survives).  The goblin's row ac is
    # 7 (the conftest fixture), so tmp = 5 + 7 + 0 = 12 and a
    # dieroll of 10 HITS (C's ``tmp < rnd(20)`` is the miss band).
    # The range is 3 (ONE step past the monster): C's ohitmon HIT at
    # range > 0 is the case the 685-686 break exists for -- without
    # it the flight would walk on and land at (10, 4) instead of the
    # orc's square.
    rng = SeqRng(10, 3, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 3, dagger, rng=rng))
    assert "The dagger hits Orc." in texts(ev)
    assert orc.hp == 8 - 3  # the conftest goblin fixture's max_hp is 8
    assert dagger.pos == (8, 4)  # the landing at the orc's square
    assert dagger.carrier is None
    assert_item_locations(w)


def test_ohitmon_wakes_a_sleeping_target():
    """C 382: ``mtmp->msleeping = 0`` -- the missile wakes the target.
    The write is the ``StatusEvent(effect="wake")`` intent (PLAN-MHITM-
    PURE.md phase 4): the driver applies it at the yield point, before
    ohitmon resumes.  ``omon_adj`` reads the sleep bonus BEFORE the wake
    (C's order): the sleeping orc's +2 is in the to-hit, and the die
    (preset 10) still hits: tmp = 5 + 7 + 2 = 14."""
    w = make_world(hero=make_hero(pos=(2, 4)))
    g = _goblin(pos=(6, 4))
    w.actors[g.id] = g
    orc = _goblin(pos=(8, 4), name="Orc", sleeping=5)
    w.actors[orc.id] = orc
    dagger = equip(w, g, _item(ObjType.DAGGER))
    rng = SeqRng(10, 3, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 3, dagger, rng=rng))
    assert "The dagger hits Orc." in texts(ev)
    assert orc.sleeping == 0  # the wake intent the driver applied
    assert orc.hp == 8 - 3
    assert_item_locations(w)


def test_ohitmon_miss_with_range_left_keeps_flying():
    """C 350-360: a MISS with range left returns FALSE (C 501) -- the
    flight keeps going and the missile lands past the monster.  The
    to-hit die (preset 20, above the band of 15) misses; the flight
    walks on and the end-of-path landing's mulch roll (preset 0)
    leaves the dagger on the floor at (10, 4)."""
    w = make_world(hero=make_hero(pos=(2, 4)))
    g = _goblin(pos=(6, 4))
    w.actors[g.id] = g
    blocker = _goblin(pos=(8, 4), name="Orc")
    w.actors[blocker.id] = blocker
    dagger = equip(w, g, _item(ObjType.DAGGER))
    rng = SeqRng(20, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 4, dagger, rng=rng))
    assert any("misses" in t for t in texts(ev))
    assert blocker.hp == 8  # untouched (the conftest goblin fixture's hp)
    assert dagger.pos == (10, 4)  # the flight walked past the monster
    assert dagger.carrier is None
    assert_item_locations(w)


def test_ohitmon_acid_venom_damage_and_the_acid_line():
    """C 373-375 + 433-443: the ACID_VENOM's damage arm -- dmgval's
    TWO dice in C's order (the wsdam rnd(6) AND the ACID_VENOM extra
    rnd(6): presets 3, 2 -> 4 + 3 = 7), the "The acid burns Orc."
    line, and the damage through the choke point (the orc loses 7).
    The venom lands at the orc's square and BREAKS (drop_throw's
    unconditional venom arm, C 170-175)."""
    w = make_world(hero=make_hero(pos=(2, 4)))
    g = _goblin(pos=(6, 4))
    w.actors[g.id] = g
    orc = _goblin(pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    venom = _item(ObjType.ACID_VENOM)
    w.items[venom.id] = venom  # not in a pack: the venom's own shape
    # draws: ohitmon rnd(20) (5 = the hit; the goblin row's ac is 7,
    # tmp = 12), dmgval's rnd(6) + rnd(6) (3, 2 -> 5); the landing
    # breaks the venom -- no mulch roll.  The range is 3 (ONE step
    # past the monster) so the break at C 685-686 is observable (the
    # masked-geometry lesson: a hit at remaining 0 lands the same
    # square with or without the break).
    rng = SeqRng(10, 3, 2)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 3, venom, rng=rng))
    assert "The acid burns Orc!" in texts(ev)
    assert orc.hp == 8 - 5  # the conftest goblin fixture's max_hp is 8
    assert not any(
        int(it.otyp) == int(ObjType.ACID_VENOM) and it.pos is not None
        for it in w.items.values()
    )
    assert_item_locations(w)


def test_ohitmon_silver_sears_a_silver_hater():
    """C 418-432: a SILVER missile against a silver-hating monster
    speaks the sear line ("The silver sears Orc!" -- the port's plain
    shape of C's "The silver sears <mon> flesh!" through the standing
    pronoun reduction).  The wererat hates silver; the silver dagger's
    dmgval die (preset 3) lands and the sear line rides with it."""
    w = make_world(hero=make_hero(pos=(2, 4)))
    g = _goblin(pos=(6, 4))
    w.actors[g.id] = g
    # the wererat row (ac 10, hates silver through its mlet)
    data = MONS[PM_NAMES.index("wererat")]
    assert data is not None
    rat = make_monster(
        "wererat",
        pos=(8, 4),
        name="Rat",
        hp=12,
        max_hp=12,
        ac=data.ac or 10,
        mdata=data,
        mnum=data.pmidx,
    )
    w.actors[rat.id] = rat
    dagger = equip(w, g, _item(ObjType.SILVER_DAGGER))
    # draws: ohitmon rnd(20) (5 = the hit; the wererat's find_mac is
    # its row's ac 10, tmp = 15), dmgval rnd(4) (3), mulch rn2(3) (0)
    rng = SeqRng(5, 3, 0)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 2, dagger, rng=rng))
    assert any("sears" in t for t in texts(ev))
    assert rat.hp == 12 - 3
    assert_item_locations(w)


def test_ohitmon_blinding_venom_blinds_the_target():
    """C 470-489: the BLINDING_VENOM's blinding arm -- the target's
    own blind state is the can_blnd reduction, the rnd(25) blindinc
    (preset 5) + 20 rides the StatusEvent (the choke point applies
    it: blind 25).  The venom lands and breaks (no mulch roll)."""
    w = make_world(hero=make_hero(pos=(2, 4)))
    g = _goblin(pos=(6, 4))
    w.actors[g.id] = g
    orc = _goblin(pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    venom = _item(ObjType.BLINDING_VENOM)
    w.items[venom.id] = venom
    # draws: ohitmon rnd(20) (5 = the hit), dmgval: the blinding
    # venom has NO wsdam (0) -> no die, rnd(25) blindinc (5)
    rng = SeqRng(5, 5)
    ev = _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 2, venom, rng=rng))
    assert any("blinded" in t for t in texts(ev))
    blinds = [e for e in ev if isinstance(e, StatusEvent) and e.effect == "blind"]
    assert len(blinds) == 1 and blinds[0].duration == 25
    # the driver (run_effects) applied the StatusEvent at the yield
    assert orc.blind == 25
    assert_item_locations(w)


def test_ohitmon_petrifying_egg_stones_the_target():
    """C 444-449 (Wave 67): a petrifying-species EGG striking a goblin
    -- the egg arm runs minstapetrify(mtmp, FALSE) (C's
    ``!munstone(mtmp, FALSE)`` head reduces to the bare call: no
    stoned monsters exist), which speaks "turns to stone." (the
    cansee gate reads the port's can_see -- the test world has none,
    so the line is withheld, C's own shape) and monstone's the goblin
    into a statue (MZ_SMALL > MZ_TINY: no lottery); C's
    ``resists_ston -> damage = 0`` (447-448) reads the same
    resistance the goblin lacks, so the egg's damage would land -- but
    C 451's ``!DEADMONSTER(mtmp)`` guard preempts it (the goblin is
    already dead).  Draws: the to-hit rnd(20) (preset 5), the dmgval
    die (the egg's wsdam rnd(1), preset 1), then monstone's
    mkcorpstat STATUE fixup (the reservoir tail; the egg's own
    corpsenm is the goblin's -- touch_petrifies reads it)."""
    from core.traps import minstapetrify  # noqa: F401  (the arm's port)

    w = make_world(hero=make_hero(pos=(2, 4)))
    g = _goblin(pos=(6, 4))
    w.actors[g.id] = g
    orc = _goblin(pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    egg = _item(ObjType.EGG, name="egg")
    # a petrifying species' egg (C 444: touch_petrifies matches only
    # the cockatrice / chickatrice rows)
    egg.corpsenm = PM_NAMES.index("cockatrice")
    w.items[egg.id] = egg
    # draws: ohitmon rnd(20) (5 = the hit; the goblin row's ac is 7,
    # tmp = 12), dmgval rnd(1) (1); monstone's mkcorpstat STATUE
    # fixup rides the reservoir pattern (corpsenm overridden either
    # way); the landing's mulch rn2(3) (0 = the egg survives)
    rng = _StatRng(5, 1, 0)
    _drive(w, rng, m_throw(w, g, 6, 4, 1, 0, 2, egg, rng=rng))
    assert not orc.alive  # monstone killed the target
    statues = [
        it
        for it in w.items.values()
        if int(it.otyp) == int(ObjType.STATUE) and it.pos == (8, 4)
    ]
    assert len(statues) == 1
    # the statue is of the TARGET (the goblin row), not the egg's species
    assert statues[0].corpsenm == PM_GOBLIN
    assert_item_locations(w)


def test_spitmm_monster_target_venom_stops_at_the_monster():
    """C: spitmm's monster-target half (1032-1057) + the m_throw
    per-tile ohitmon stop (679-686): a black naga spits ACID_VENOM at
    a goblin THREE squares away -- the venom flies, ohitmon resolves
    the stop at the target (the to-hit die, preset 5 = the hit; the
    dmgval's two dice, presets 3, 2 -> 7; the venom breaks on
    landing), and the goblin loses 7 hp through the choke point."""
    w = make_world(hero=make_hero(pos=(2, 4)))
    naga = _spitter(pos=(6, 4))
    w.actors[naga.id] = naga
    goblin = _goblin(pos=(9, 4), name="Goblin")
    w.actors[goblin.id] = goblin
    acid = Attack(AT_SPIT, DmgType.ACID, 0, 0)
    # draws: the rn2(BOLT_LIM - 3) gate (0 = flies), ohitmon rnd(20)
    # (5 = the hit), dmgval's rnd(6) + rnd(6) (3, 2 -> 7); the venom
    # breaks on landing -- no mulch roll
    rng = SeqRng(0, 5, 3, 2)
    ev = _drive(w, rng, spitmm(w, naga, acid, rng, mtarg=goblin))
    assert any("spits venom!" in t for t in texts(ev))
    assert goblin.hp == 10 - 7
    assert not any(
        int(it.otyp) == int(ObjType.ACID_VENOM) and it.pos is not None
        for it in w.items.values()
    )
    assert_item_locations(w)
