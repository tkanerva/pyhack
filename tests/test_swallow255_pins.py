"""Wave 255 pins -- the thrown missiles INTO the engulfer.

C ground truth (dothrow.c):

- 2074: ``guaranteed_hit = engulfing_u(mon)`` -- the hero is swallowed
  INSIDE the target; 2134-2136 adds +1000 to the to-hit (the missile
  cannot miss); 2316 / 2321 give the egg / pie / venom / potion arms the
  same disjunct (no dex roll); 2334-2356 is the fall-through arm -- the
  missile "vanishes into" the engulfer (a digester says "entrails", a
  whirly "currents"), after ``wakeup(mon, TRUE)`` and the
  cockatrice-corpse ``minstapetrify(u.ustuck, TRUE)`` (its delobj half
  is dead here: ``!u.uswallow`` can never hold inside the arm);
- 2268-2273: a thrown missile that KILLS the engulfer is already given
  to it (C's ``wasthrown && !gt.thrownobj`` -- the port reads the kill
  off the DamageEvent, the state is applied by the driver);
- 1571-1580 / 1718-1720 / 1793-1796 / 1828-1831 + ``swallowit``
  (1469-1476): the swallowed hero's throw lands INSIDE the engulfer --
  the missile goes into the engulfer's pack (C's ``mpickobj`` = the
  port's ``addinv``), no landing;
- 610: hitfloor's IS_SOFT early-out carries the ``u.uswallow`` term;
- 2729-2738: throw_gold's swallowed arm -- "The gold disappears into
  the <name>." (+ the digester's " entrails" over ``s_suffix``).

Draw discipline: the swallowed thitmonst hit arm draws the dieroll
(``rnd(20)``) and, on a hit, ``exercise(A_DEX)`` (a draw when the hero
is not already at its best -- the fixtures keep DEX at 18 so the
exercise stays draw-free, the C ``rnd(2)`` guard).
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import invent
from core.monst import MONS, PM_NAMES
from core.monst_defs import PM_COCKATRICE
from core.objects import OBJECTS, ObjClass, ObjType
from core.throw import hitfloor, thitmonst, throw_gold, throwit
from core.types import Item, you


def _engulfer(pos=(8, 4)):
    """An ochre jelly with its real AT_ENGL row (the swallow254 shape)."""
    ptr = MONS[PM_NAMES.index("ochre jelly")]
    assert ptr is not None
    return make_monster(
        kind="ochre jelly",
        pos=pos,
        name="Ochre jelly",
        mdata=ptr,
        mnum=ptr.pmidx,
        hp=20,
        max_hp=20,
        ac=ptr.ac or 5,
        id="ochre_jelly_0",
        lev=1,
    )


def _world(hero=None, monsters=()):
    w = make_world(
        map=make_map(), hero=hero or make_hero(pos=(2, 2)), monsters=monsters
    )
    w.lev = 1
    return w


def _swallowed_by(w, mon):
    """C's u.uswallow + u.ustuck over ``mon`` (the set_ustuck state),
    the full swallowed-state shape of Wave 254: the hero rides the
    swallower's square and ``world.mswallower`` is filled."""
    hero = w.hero
    hero.pos = mon.pos
    you(hero).uswallow = True
    you(hero).ustuck = mon.id
    you(hero).ustuck_mid = 0
    w.mswallower = mon.id
    return hero


def _msgs(events):
    return [e.text for e in events if type(e).__name__ == "MessageEvent"]


def _mkobj(w, carrier, otyp, item_id):
    """A carried item built from its real object row (the
    test_mthrowu._item shape: the fine otyp / oclass from OBJECTS, the
    coarse ObjectType from the class)."""
    from core.types import ObjectType

    row = OBJECTS[otyp]
    coarse_map = {
        int(ObjClass.WEAPON): ObjectType.WEAPON,  # noqa: E501
        int(ObjClass.FOOD): ObjectType.FOOD,
        int(ObjClass.POTION): ObjectType.POTION,
        int(ObjClass.SCROLL): ObjectType.SCROLL,
        int(ObjClass.RING): ObjectType.RING,
        int(ObjClass.ARMOR): ObjectType.ARMOR,
        int(ObjClass.WAND): ObjectType.WAND,
        int(ObjClass.SPBOOK): ObjectType.BOOK,
        int(ObjClass.GEM): ObjectType.GEM,
        int(ObjClass.ROCK): ObjectType.BOULDER,
        int(ObjClass.TOOL): ObjectType.TOOL,
        int(ObjClass.COIN): ObjectType.COIN,
    }
    coarse = coarse_map.get(int(row.oclass), ObjectType.WEAPON)
    item = Item(
        id=item_id,
        otype=coarse,
        name=row.name,
        otyp=otyp,
        oclass=int(row.oclass),
        quan=1,
        owt=row.weight,
    )
    item.carrier = carrier
    w.items[item.id] = item
    w.actors[carrier].inventory.append(item)
    return item


# ------------------------------------------------------------
# dothrow.c 2074 + 2134-2136 -- the guaranteed hit
# ------------------------------------------------------------


def test_thitmonst_swallowed_engulfer_cannot_miss():
    """C 2074 + 2134-2136: the hero is swallowed inside the target --
    ``guaranteed_hit`` adds +1000, so even a dieroll of 20 hits."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    dagger = _mkobj(w, "player", int(ObjType.DAGGER), "dagger_0")
    # the dieroll is 20 -- the highest possible; the hit still lands.
    # The budget: the dieroll (20), the exercise(A_DEX) gain die
    # (rn2(19)), the dmgval base die (rnd(wsdam) -- the dagger's wsdam
    # is 4) and the should_mulch die (rn2(3), nonzero -> broken)
    events, gone = thitmonst(w, w.hero, mon, dagger, SeqRng(20, 0, 1, 1))
    assert gone is False
    # RE-GROUNDED by Wave 262: the hit line is C's now (the hmon
    # wiring, uhitm.c 1646-1647): "The dagger hits the Ochre jelly."
    assert any("hits the Ochre jelly" in m for m in _msgs(events))


def test_thitmonst_not_swallowed_can_miss():
    """The control: without the swallow state the same dieroll-20 roll
    against an AC-5 jelly MISSES (the mutation this catches: dropping
    the ``engulfing_u`` gate keeps the missile on the miss line)."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    dagger = _mkobj(w, "player", int(ObjType.DAGGER), "dagger_0")
    # the miss arm draws the tmiss wake roll (rn2(3))
    events, gone = thitmonst(w, w.hero, mon, dagger, SeqRng(20, 0))
    assert gone is False
    assert any("misses the Ochre jelly" in m for m in _msgs(events))


# ------------------------------------------------------------
# dothrow.c 2316 / 2321 -- the egg / potion disjuncts
# ------------------------------------------------------------


def test_thitmonst_swallowed_egg_needs_no_dex_roll():
    """C 2316: ``guaranteed_hit || ACURR(A_DEX) > rnd(25)`` -- the
    swallowed hero's egg lands with NO dex roll (the draw stream is the
    dieroll only)."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    egg = _mkobj(w, "player", int(ObjType.EGG), "egg_0")
    # one draw only: the dieroll (the egg arm's rnd(25) is skipped by
    # the guaranteed_hit disjunct)
    events, gone = thitmonst(w, w.hero, mon, egg, SeqRng(20))
    assert gone is True
    # RE-GROUNDED by Wave 262: C's thrown hit line (the hmon wiring)
    assert any("hits the Ochre jelly" in m for m in _msgs(events))


def test_thitmonst_swallowed_potion_needs_no_dex_roll():
    """C 2321: the potion arm carries the same disjunct -- the swallowed
    hero's potion crashes with no rnd(25) draw.  Wave 283: potionhit
    now draws its bottlename + the rn2(5) shard roll (preset 1: no
    shard) after the dieroll; the GENERIC_POTION otyp has no switch
    arm, so the potion is simply consumed."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    potion = _mkobj(w, "player", int(ObjType.GENERIC_POTION), "potion_0")
    events, gone = thitmonst(w, w.hero, mon, potion, SeqRng(20, 0, 1))
    assert gone is True
    assert any("crashes on the Ochre jelly" in m for m in _msgs(events))


# ------------------------------------------------------------
# dothrow.c 2334-2356 -- the "vanishes into" arm
# ------------------------------------------------------------


def test_thitmonst_swallowed_flint_hit_is_not_mulched():
    """C 2278-2283 + should_mulch (2046-2055): the swallowed hero's
    flint is a GEM (sling ammo) -- the chance die (rn2(4)) rolls 0 (NOT
    broken) and the flint save (rn2(2)) rolls 0 (saved), so the flint
    SURVIVES the hit (no delobj, gone False).  The budget: the dieroll,
    the exercise gain die (rn2(19)), the dmgval base die (rnd(6) -- the
    flint's wsdam), the mulch chance die (rn2(4) = 0), the flint save
    die (rn2(2) = 0)."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    gem = _mkobj(w, "player", int(ObjType.FLINT), "flint_0")
    events, gone = thitmonst(w, w.hero, mon, gem, SeqRng(20, 0, 1, 0, 0))
    assert gone is False
    # RE-GROUNDED by Wave 262: C's thrown hit line (the hmon wiring)
    assert any("hits the Ochre jelly" in m for m in _msgs(events))


def test_thitmonst_swallowed_corpse_vanish_line():
    """C 2334-2356 on the vanish path: a CORPSE that is not a
    petrifier takes the final else -- no hit arm claimed it (the corpse
    otyp has no weapon / ammo / gem class), so the wake rides and the
    line says "vanishes into the Ochre jelly." (no trail)."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    corpse = _mkobj(w, "player", int(ObjType.CORPSE), "corpse_0")
    corpse.corpsenm = PM_NAMES.index("goblin")  # not a petrifier
    events, gone = thitmonst(w, w.hero, mon, corpse, SeqRng(20))
    assert gone is False
    wakes = [
        e for e in events if type(e).__name__ == "StatusEvent" and e.effect == "wake"
    ]
    assert wakes, "C 2340: wakeup(mon, TRUE) rides the vanish arm"
    assert _msgs(events) == ["The corpse vanishes into the Ochre jelly."]


def test_thitmonst_swallowed_cockatrice_corpse_petrifies_the_engulfer():
    """C 2341-2349: a petrifying corpse thrown into an ANIMAL engulfer
    petrifies it (``minstapetrify(u.ustuck, TRUE)``); the arm's delobj
    half is dead (``!u.uswallow`` cannot hold inside the arm)."""
    # the engulfer must be an ANIMAL that does NOT resist stone (C's
    # minstapetrify reads resists_ston on the engulfer): the purple
    # worm is M1_ANIMAL with no MR_STONE (the cockatrice IS a stone
    # resistor -- C's own arm would no-op on it)
    worm = make_monster(
        kind="purple worm",
        pos=(8, 4),
        name="Purple worm",
        mdata=MONS[PM_NAMES.index("purple worm")],
        mnum=MONS[PM_NAMES.index("purple worm")].pmidx,
        hp=30,
        max_hp=30,
        ac=6,
        id="purple_worm_0",
        lev=1,
    )
    w = _world(monsters=[worm])
    _swallowed_by(w, worm)
    corpse = _mkobj(w, "player", int(ObjType.CORPSE), "corpse_0")
    corpse.corpsenm = PM_COCKATRICE  # the petrifier
    # the budget: the dieroll only -- the vanish arm's wake + line are
    # draw-free; minstapetrify's byplayer arm draws nothing
    events, gone = thitmonst(w, w.hero, worm, corpse, SeqRng(20))
    # the vanish line rides after the petrify batch
    assert any("vanishes into the Purple worm" in m for m in _msgs(events))
    # the engulfer was minstapetrified (the byplayer arm: forced-kill
    # DamageEvent or the stone state -- the generator yielded its batch)
    assert any(
        type(e).__name__ in ("DamageEvent", "MonsterStoneEvent") for e in events
    ), "C 2343: minstapetrify(u.ustuck, TRUE) yields its intent batch"


# ------------------------------------------------------------
# dothrow.c 2268-2273 -- the killed engulfer consumes the missile
# ------------------------------------------------------------


def test_thitmonst_killed_engulfer_consumes_the_missile():
    """C 2268-2273: the hero swallowed, the thrown missile KILLS the
    engulfer -- C's ``wasthrown && !gt.thrownobj`` returns 1 (the
    missile is gone with the engulfer's corpse-drop).  The port reads
    the kill off the DamageEvent (the hp write is the driver's)."""
    mon = _engulfer(pos=(8, 4))
    mon.hp = 1  # one hit kills it
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    dagger = _mkobj(w, "player", int(ObjType.DAGGER), "dagger_0")
    # the budget: the dieroll, the dmgval base die (rnd(4) -- the
    # dagger's wsdam; preset 4 = max so the 1-hp jelly dies), the
    # exercise gain die (rn2(19)); the kill short-circuits before the
    # mulch die (and the dagger is neither ammo nor missile, so the
    # mulch gate would answer False anyway)
    events, gone = thitmonst(w, w.hero, mon, dagger, SeqRng(20, 4, 0))
    assert gone is True, str([type(e).__name__ for e in events])
    assert any(type(e).__name__ == "DamageEvent" and e.amount >= 1 for e in events)


# ------------------------------------------------------------
# dothrow.c 1718-1720 + swallowit (1469-1476)
# ------------------------------------------------------------


def test_throwit_swallowed_missile_goes_into_the_engulfer():
    """C 1718-1720: the swallowed hero's plain throw is swallowed --
    swallowit puts the missile into the engulfer's pack (C's mpickobj),
    and NOTHING lands on the floor."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    dagger = _mkobj(w, "player", int(ObjType.DAGGER), "dagger_0")
    # freeinv runs inside throw_obj; call throwit directly with the
    # item already off the pack (the volley loop's shape)
    invent.freeinv(w, "player", dagger)
    events = throwit(w, w.hero, dagger, 1, 0, 0, SeqRng())
    assert dagger.carrier == mon.id
    assert mon.inventory is not None and dagger in mon.inventory
    assert all(
        type(e).__name__ != "MessageEvent" or "land" not in m.lower()
        for e in events
        for m in [e.text]
    )


def test_throwit_swallowed_returning_aklys_is_swallowed_not_returned():
    """C 1718: ``u.uswallow && !iflags.returning_missile`` -- the
    RETURNING aklys skips the 1718 head (returning is True) and falls
    into the return branch; the swallowed arms at 1793-1796 / 1828-1831
    send it down the gullet instead of landing."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    aklys = _mkobj(w, "player", int(ObjType.AKLYS), "aklys_0")
    invent.freeinv(w, "player", aklys)
    # the return journey (rn2(100) != 0), the miss-return dmg roll (1),
    # the arm damage (rnd(3)); the swallow arms take it before landing
    throwit(
        w,
        w.hero,
        aklys,
        1,
        0,
        0,
        SeqRng(99, 1, 1),
        wep_mask=1,  # W_WEP: the tethered / returning flag
    )
    assert aklys.carrier == mon.id
    assert aklys in mon.inventory


# ------------------------------------------------------------
# dothrow.c 610 -- hitfloor's swallowed early-out
# ------------------------------------------------------------


def test_hitfloor_swallowed_drops_silently():
    """C 610: the swallowed hero's object at the floor (his own square,
    inside the engulfer) goes through dropy with NO verbose line -- the
    ``u.uswallow`` term of the IS_SOFT early-out.  The pin asserts the
    SILENCE (the verbosely=True line must NOT print -- the mutant that
    drops the uswallow term prints "The dagger hits the ground.") and
    the silent landing on the engulfer's square (the hero's own)."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    dagger = _mkobj(w, "player", int(ObjType.DAGGER), "dagger_0")
    invent.freeinv(w, "player", dagger)
    events = hitfloor(w, w.hero, dagger, True, SeqRng())
    # the early-out: NO verbose "hits the <surface>" line at all
    assert _msgs(events) == [], str([type(e).__name__ for e in events])
    # the item landed silently on the engulfer's square (the hero's own)
    assert dagger.pos == mon.pos
    assert dagger.carrier is None


# ------------------------------------------------------------
# dothrow.c 2729-2738 -- throw_gold's swallowed arm
# ------------------------------------------------------------


def test_throw_gold_swallowed_disappears_into_engulfer():
    """C 2729-2738: the swallowed hero's gold disappears into the
    swallower -- the line over mon_nam (no trail for a non-digesting
    engulfer) and C's add_to_minv (the port's addinv) into the
    engulfer's pack; nothing lands."""
    mon = _engulfer(pos=(8, 4))
    w = _world(monsters=[mon])
    _swallowed_by(w, mon)
    gold = _mkobj(w, "player", int(ObjType.GOLD_PIECE), "gold_0")
    gold.quan = 30
    gold.owt = 30
    events = throw_gold(w, w.hero, gold, 1, 0, 0, SeqRng())
    assert _msgs(events) == ["The gold disappears into the Ochre jelly."]
    assert gold.carrier == mon.id
    assert gold in mon.inventory


def test_throw_gold_swallowed_digesting_swallower_says_entrails():
    """C 2732-2734: a DIGESTING engulfer's line carries the possessive
    " entrails" tail (``strcat(s_suffix(swallower), " entrails")``)."""
    worm = make_monster(
        kind="purple worm",
        pos=(8, 4),
        name="Purple worm",
        mdata=MONS[PM_NAMES.index("purple worm")],
        mnum=MONS[PM_NAMES.index("purple worm")].pmidx,
        hp=30,
        max_hp=30,
        ac=6,
        id="purple_worm_0",
        lev=1,
    )
    w = _world(monsters=[worm])
    _swallowed_by(w, worm)
    gold = _mkobj(w, "player", int(ObjType.GOLD_PIECE), "gold_0")
    gold.quan = 30
    gold.owt = 30
    events = throw_gold(w, w.hero, gold, 1, 0, 0, SeqRng())
    assert _msgs(events) == ["The gold disappears into the Purple worm's entrails."]
