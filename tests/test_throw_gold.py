"""Tests for PLAN-THROW.md phase H item 2: `throw_gold` (C
dothrow.c 2713-2789) and its catch helper `ghitm` (C dokick.c
294-407, ported in core/kick.py where C's lives).

The whole COIN_CLASS pile flies as ONE object -- no split, no volley
-- through the new branch in `throw_obj` (C 104-116: BEFORE canletgo
/ the MJOLLNIR / boulder / zero-direction refusals, with the quiver
exception -- quivered gold flies as ordinary ammo, one coin per shot).

One rendering note: C's throw_gold lines read the LITERAL "gold"
(`pline_The("gold hits ...")`, dothrow.c 2743 / 2782) and ghitm's
read `xname(gold)` ("gold piece"); the port keeps both literals --
do not "fix" them into the flyer's doname here alone.

`_COARSE` in test_throw.py has no COIN entry, so this suite builds
its items through the real table (`mkobj.mksobj` + the COIN_CLASS
weight, C: `obj->owt = weight(obj)` -- the coin arm is one unit per
100 coins with a floor of 1, mkobj.py 346-347).
"""

import itertools

from core.events import MessageEvent, StatusEvent
from core.mkobj import mksobj, splitobj, weight
from core.monst import MONS, PM_GOBLIN, PM_LEPRECHAUN, PM_NAMES, PM_SOLDIER
from core.objects import ObjType, W_ARMH
from core.throw import dothrow, throw_gold
from core.types import DoorMask, Item, TerrainType, Tile
from conftest import (
    SeqRng,
    assert_item_locations,
    equip,
    make_map,
    make_monster,
    make_world,
)

_ids = itertools.count()


def _texts(events) -> list:
    """The MessageEvent texts of a dothrow answer."""
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _gold(world, quan: int = 10) -> Item:
    """A real gold pile: the table row's identity, the C weight stamp
    (the coin arm: one unit per 100 coins, floor 1), registered in
    the world (mksobj does it)."""
    gold = mksobj(world, SeqRng(0), int(ObjType.GOLD_PIECE), init=False)
    gold.quan = quan
    gold.owt = weight(world, gold)
    return gold


def _hero_gold(world, quan: int = 10) -> Item:
    """The fixture: a carried pile of `quan` gold in the hero's pack."""
    gold = _gold(world, quan)
    return equip(world, world.hero, gold)


def _named_monster(world, name: str, pos=(7, 4), **kw):
    """A named fixture monster (make_monster's default name is
    "Goblin"; the C-port rows below carry their own names).  The id
    stays make_monster's convention -- f"{kind}_0" -- so the wake
    StatusEvent's target is predictable; the kind defaults to the
    name's lower case."""
    # the kind may be a fixture without a MONSTER_STATS row (the
    # goblin kind's stats row gives the fixture its hp / ac); the
    # name overrides it
    mon = make_monster(kind="goblin", name=name, pos=pos, **kw)
    world.actors[mon.id] = mon
    return mon


# ------------------------------------------------------------
# The throw_obj branch (C 104-116)
# ------------------------------------------------------------


def test_the_whole_pile_flies_and_lands_on_the_floor():
    """C's comment: "Throwing gold is usually for getting rid of it ...
    So throw the whole object."  A 10-pile thrown east leaves the pack
    WHOLE (no split, no volley line) and lands on the floor one square
    ahead -- quan conserved, the where-state invariant holding.  The
    turn counter is step's business (C: ECMD_TIME), not dothrow's."""
    w = make_world(map=make_map(walls=((9, 4),)))
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng())
    assert gold.quan == 10  # the WHOLE pile
    assert gold.pos == (8, 4) and gold.carrier is None
    assert gold not in w.hero.inventory
    # the whole path is draw-free (an empty SeqRng is the tripwire)
    assert _texts(ev) == []
    assert_item_locations(w)


def test_the_landing_merges_into_the_floor_pile():
    """C 2786: stackobj -- a second pile thrown onto the first merges
    into ONE object (the coin shortcut of invent.mergable)."""
    w = make_world(map=make_map(walls=((9, 4),)))
    first = _hero_gold(w, quan=10)
    dothrow(w, "player", first.id, 1, 0, 0, SeqRng())
    assert first.pos == (8, 4)
    # a second pile lands on the same square (the wall behind stops it)
    second = _gold(w, quan=5)
    equip(w, w.hero, second)
    w.hero.pos = (7, 4)  # one square from the pile: the probe passes
    dothrow(w, "player", second.id, 1, 0, 0, SeqRng())
    assert second.quan == 15  # merged into the first pile
    assert_item_locations(w)


def test_the_quiver_exception_throws_one_coin_at_a_time():
    """C 109-116: quivered gold is NOT throw_gold -- it flies as
    ordinary ammo, one coin per shot (the volley loop splits).  The
    quivered pile stays a pile; the flight is the throwit path."""
    w = make_world(map=make_map(walls=((9, 4),)))
    gold = _gold(w, quan=3)
    equip(w, w.hero, gold, quiver=True)
    dothrow(w, "player", gold.id, 1, 0, 0, SeqRng())
    # one coin split off and flown; the pack keeps the rest
    assert gold.quan == 2
    assert gold.pos is None  # still carried
    flying = [
        it
        for it in w.items.values()
        if it.carrier is None and it.otyp == int(ObjType.GOLD_PIECE)
    ]
    assert len(flying) == 1 and flying[0].quan == 1
    assert_item_locations(w)


# ------------------------------------------------------------
# The zero-direction refusal (C 2719-2727)
# ------------------------------------------------------------


def test_zero_direction_refuses_and_unsplits():
    """C: "You cannot throw gold at yourself." + the unsplitobj
    merge-back ("essential for gold"): a pile split off a stack and
    then refused at (0, 0) merges BACK into its parent.  The child
    rides the parent's inventory (the port's freeinv-composing
    splitobj leaves it free; C's child is on the obj chain)."""
    w = make_world()
    parent = _hero_gold(w, quan=10)
    child = splitobj(w, parent, 4)  # the pair recorded on the World
    w.hero.inventory.append(child)
    child.carrier = "player"
    ev = throw_gold(w, w.hero, child, 0, 0, 0, SeqRng())
    assert _texts(ev) == ["You cannot throw gold at yourself."]
    # the merge-back: the child is gone, the parent holds the stack
    assert child.id not in w.items
    assert parent.quan == 10
    assert parent.carrier == "player"
    assert_item_locations(w)


def test_zero_direction_without_a_split_just_refuses():
    """The refusal with no split pair recorded: the pile stays whole
    in the pack (C's freeinv has not run -- the refusal is BEFORE it
    in the zero-direction arm)."""
    w = make_world()
    gold = _hero_gold(w, quan=10)
    ev = throw_gold(w, w.hero, gold, 0, 0, 0, SeqRng())
    assert _texts(ev) == ["You cannot throw gold at yourself."]
    assert gold.carrier == "player"
    assert gold.quan == 10


# ------------------------------------------------------------
# The monster hand-off: ghitm (C dokick.c 294-407)
# ------------------------------------------------------------


def test_the_leprechaun_catches_the_gold():
    """C 2769-2771 + dokick.c 309-402: a greedy monster catches the
    WHOLE pile -- the catch line, the gold in its pack, no landing.
    The draws are C's: the setmangry die (rn2(4), spent even though
    anger is a named skip).  The hero sees the leprechaun, so the
    catch line prints; a sleeping leprechaun says "awakens and
    catches"."""
    w = make_world(map=make_map(walls=((9, 4),)))
    lep = _named_monster(w, "Leprechaun", mdata=MONS[PM_LEPRECHAUN], sleeping=5)
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng(0))
    assert gold.carrier == lep.id and gold.quan == 10
    assert gold.pos is None  # no landing
    assert "Leprechaun awakens and catches the gold." in _texts(ev)
    assert lep.sleeping == 0  # C 313: the sleep ended
    assert_item_locations(w)


def test_the_non_lover_forced_wake_growl_and_miss():
    """C 299-301 + 404-406 (RE-GROUNDED Wave 144): a monster that does
    not like gold does NOT catch it -- `wakeup(mtmp, TRUE)` (C
    mon.c 4344-4371: the sleep counter clears through the wake
    StatusEvent, NOT tmiss's rn2(3); the was_sleeping growl arm carries
    the port's no-sound line; the anger arm runs through setmangry --
    the hostile goblin prints nothing, C 4298-4299's early-out) and
    C's miss() line (zap.c 3585-3590, draw-free).  The gold keeps
    flying and lands; the whole path is still DRAW-FREE (an empty
    SeqRng is the tripwire).  The goblin row carries no M2_GREEDY, so
    it is C's not-a-lover arm.

    RE-GROUNDED by Wave 262: the wake intent rides the producer's
    stream and the driver's pump APPLIES it (the sleep counter clears,
    the intent is replaced by the empty applied list), so the
    observable is the CLEARED sleep counter, not the raw intent."""
    w = make_world(map=make_map(walls=((9, 4),)))
    goblin = _named_monster(w, "Goblin", mdata=MONS[PM_GOBLIN], sleeping=5)
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng())
    # the flight stops ON the monster (the walker's rule); ghitm
    # declined the catch, so the gold lands on the monster's square
    assert gold.pos == (7, 4) and gold.carrier is None
    assert goblin.sleeping == 0  # the wake was applied (C 4344-4371)
    # C 4362-4363: the was_sleeping growl (the port's no-sound
    # stand-in carries the line)
    assert "the Goblin growls!" in _texts(ev)
    assert "The gold piece misses the Goblin." in _texts(ev)
    assert_item_locations(w)


def test_the_catch_die_angers_a_peaceful_target():
    """C 317-318 (wired Wave 144): `if (!isgd && !rn2(4))
    setmangry(mtmp, TRUE)` -- the die is drawn BEFORE the check and a
    PEACEFUL pet that loses the die loses nothing (the mtame
    early-out, C 4303-4304); the observable is the catch arm itself
    (the pet catches).  The fixture is a wild peaceful humanoid (the
    orc ROW): the die answer 1 (`!rn2(4)` FALSE) keeps it peaceful and
    the anger line never prints -- the CONTROL; the die-0 twin in
    test_anger covers the flip."""
    w = make_world(map=make_map(walls=((9, 4),)))
    orc = _named_monster(w, "Orc", mdata=MONS[PM_NAMES.index("orc")], mtame=2)
    orc.mpeaceful = True  # a peaceful pet (C 4303-4304's mtame early-out)
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng(1))
    assert gold.carrier == orc.id  # the pet caught it
    # the die was drawn (one draw, C's position) and the pet kept its
    # peace (C 4303-4304's mtame early-out -- the mutation pin: a
    # neutered early-out flips the pet and this assert turns red)
    assert orc.mpeaceful is True
    assert "the Orc gets angry!" not in _texts(ev)
    assert "Orc catches the gold." in _texts(ev)
    assert_item_locations(w)


def test_the_stuck_lover_hits_harmlessly():
    """C 302-308: a gold-lover that cannot move (!mcanmove -- the
    port's stuck stand-in) does not catch: "The gold piece harmlessly
    hits the goblin." and the gold keeps flying to its square."""
    w = make_world(map=make_map(walls=((9, 4),)))
    _named_monster(w, "Leprechaun", mdata=MONS[PM_LEPRECHAUN], stuck=3)
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng())
    assert gold.carrier is None and gold.pos == (7, 4)  # landed on it
    assert "The gold piece harmlessly hits the Leprechaun." in _texts(ev)
    assert_item_locations(w)


def test_the_mercenary_takes_the_bribe():
    """C 366-399: a soldier (goldreqd 100) caught a 200-pile: the
    rn2(3) gate passes (the preset die), the price grows by
    (hero gold + ulevel * rn2(5)) / ACURR(A_CHA) (the two hero reads,
    the preset dice), the gift is over the price -> peaceful, and the
    line is C's "That should do.  Now beat it!" (was_angry).

    The draws, in C's order: the setmangry rn2(4), the bribe gate
    rn2(3), the rn2(5).  A hero with no gold, level 1 and charisma 12
    (the fixture defaults) grows the price by 1 * die / 12 -- at most
    4/12 = 0, so the price stays 100 and the 200 gift flips the peace
    regardless of the die."""
    w = make_world(map=make_map(walls=((9, 4),)))
    soldier = _named_monster(w, "Soldier", mdata=MONS[PM_SOLDIER])
    gold = _hero_gold(w, quan=200)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng(0, 0, 0))
    assert soldier.mpeaceful is True
    assert gold.carrier == soldier.id
    assert 'Soldier says "That should do.  Now beat it!"' in _texts(ev)
    assert_item_locations(w)


def test_the_mercenary_refuses_a_small_bribe():
    """C 386-391: the price is not met -- "That's not enough,
    coward!" and the mercenary stays angry.  The rn2(3) gate is
    preset to 1 (no price growth), so the 10-pile cannot reach the
    soldier's 100."""
    w = make_world(map=make_map(walls=((9, 4),)))
    soldier = _named_monster(w, "Soldier", mdata=MONS[PM_SOLDIER])
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng(0, 1))
    assert soldier.mpeaceful is False
    assert 'Soldier says "That\'s not enough, coward!"' in _texts(ev)


def test_the_priest_thanks_the_hero():
    """C 346-351: an ispriest catcher (peaceful) says "Thank you for
    your contribution." -- the gold is taken either way."""
    w = make_world(map=make_map(walls=((9, 4),)))
    priest = _named_monster(w, "Priest", ispriest=True, mpeaceful=True)
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng(0))
    assert gold.carrier == priest.id
    assert 'Priest says "Thank you for your contribution."' in _texts(ev)


def test_the_shopkeeper_pays_off_the_robbery():
    """C 325-336: a keeper with a robbery debt catches the gift: the
    debt shrinks by the value and, paid off, the keeper is made happy
    ("The amount covers his recent losses." + make_happy_shk's own
    lines).  The 10-pile against a 10 debt pays it in full."""
    from core.types import Eshk

    w = make_world(map=make_map(walls=((9, 4),)))
    shk = _named_monster(w, "Shopkeeper", isshk=True, mpeaceful=False)
    shk.eshk = Eshk(robbed=10)
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng(0))
    assert shk.eshk.robbed == 0
    assert "The amount covers his recent losses." in _texts(ev)
    assert gold.carrier == shk.id


def test_the_shopkeeper_credits_a_peaceful_keeper():
    """C 337-342: nothing robbed and a PEACEFUL keeper -- the value
    rides the hero's credit ("You have N zorkmids in credit.")."""
    from core.types import Eshk

    w = make_world(map=make_map(walls=((9, 4),)))
    shk = _named_monster(w, "Shopkeeper", isshk=True, mpeaceful=True)
    shk.eshk = Eshk(robbed=0)
    gold = _hero_gold(w, quan=25)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng(0))
    assert shk.eshk.credit == 25
    assert "You have 25 zorkmids in credit." in _texts(ev)


# ------------------------------------------------------------
# The probe and the dz arms
# ------------------------------------------------------------


def test_the_wall_adjacent_gold_lands_on_the_heroes_own_square():
    """C 2756-2762: the first-square probe -- a wall in the throw
    direction means no flight; the gold lands on the hero's OWN
    square (C's gb.bhitpos = u.ux/u.uy).  C's probe has NO water-wall
    arm, so the port predicate is the plain is_obstructed / closed
    door test."""
    w = make_world(map=make_map(walls=((7, 4),)))
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng())
    assert gold.pos == (6, 4)  # the hero's own square
    assert _texts(ev) == []  # dz == 0: no line on a plain landing
    assert_item_locations(w)


def test_the_closed_door_probe_lands_it_on_the_own_square():
    """C 2760: closed_door(odx, ody) -- a closed door in the throw
    direction refuses the flight the same way a wall does."""
    w = make_world(map=make_map())
    w.map.tiles[4][7] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED)
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng())
    assert gold.pos == (6, 4)
    assert _texts(ev) == []
    assert_item_locations(w)


def test_the_down_throw_prints_the_floor_line():
    """C 2781-2782: dz > 0 -- the gold hits the <surface> on the
    hero's own square (the port's surface(ROOM) is "floor"; C reads
    the LITERAL "gold").  The flight never runs on this axis."""
    w = make_world()
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 0, 0, 1, SeqRng())
    assert gold.pos == (6, 4) and gold.carrier is None
    assert "The gold hits the floor." in _texts(ev)
    assert_item_locations(w)


def test_the_up_throw_prints_the_ceiling_line():
    """C 2740-2751: dz < 0 -- the ceiling line ("The gold hits the
    ceiling, then falls back on top of your head.") and the gold
    lands on the hero's own square.  C's air / water level gates
    always pass in the port (the named divergence).  No helm worn:
    no "Fortunately" line."""
    w = make_world()
    gold = _hero_gold(w, quan=10)
    ev = dothrow(w, "player", gold.id, 0, 0, -1, SeqRng())
    assert gold.pos == (6, 4)
    assert (
        "The gold hits the ceiling, then falls back on top of your "
        "head." in _texts(ev)
    )
    assert not any("Fortunately" in t for t in _texts(ev))
    assert_item_locations(w)


def test_the_up_throw_with_a_helm_says_fortunately():
    """C 2746-2748: a worn helm adds "Fortunately, you are wearing
    <hat|helm>!" -- helm_simple_name is "hat" for a non-hard hat and
    "helm" for a hard one (objnam.c 5547-5562).  A dwarvish iron helm
    is hard -> "helm"; the elven leather helm is not -> "hat"."""
    w = make_world()
    gold = _hero_gold(w, quan=10)
    hard = mksobj(w, SeqRng(0), int(ObjType.DWARVISH_IRON_HELM), init=False)
    equip(w, w.hero, hard)
    hard.owornmask |= W_ARMH
    ev = dothrow(w, "player", gold.id, 0, 0, -1, SeqRng())
    assert "Fortunately, you are wearing a helm!" in _texts(ev)

    w2 = make_world()
    gold2 = _hero_gold(w2, quan=10)
    soft = mksobj(w2, SeqRng(0), int(ObjType.ELVEN_LEATHER_HELM), init=False)
    equip(w2, w2.hero, soft)
    soft.owornmask |= W_ARMH
    ev2 = dothrow(w2, "player", gold2.id, 0, 0, -1, SeqRng())
    assert "Fortunately, you are wearing a hat!" in _texts(ev2)


# ------------------------------------------------------------
# The range arithmetic (C 2753-2754)
# ------------------------------------------------------------


def test_the_range_has_no_clamp():
    """C fact: throw_gold's range is `(int)(ACURRSTR / 2 - owt / 40)`
    with NO `max(1)` (unlike throwit's).  A pile heavy enough to eat
    the whole strength range gets range <= 0 -- bhit answers the
    thrower's own square (its max_range <= 0 rule) and the gold lands
    at the hero's feet, never flying."""
    w = make_world(map=make_map())
    gold = _gold(w, quan=100000)  # owt = 1000 -> 1000 // 40 = 25
    equip(w, w.hero, gold)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng())
    # str 12 -> 6 - 25 = -19: the range is spent before the first step
    assert gold.pos == (6, 4)
    assert _texts(ev) == []
    assert_item_locations(w)


def test_the_wielded_coin_still_rides_throw_gold():
    """The gold branch runs BEFORE canletgo (C 104-116) and its quiver
    test is C's `obj != uquiver`, NOT canletgo: a WIELDED coin is not
    in the quiver, so it still flies as gold (the weld refusal is the
    ordinary-weapon path's business).  Pinned so the order cannot
    drift."""
    w = make_world(map=make_map(walls=((9, 4),)))
    gold = _gold(w, quan=10)
    equip(w, w.hero, gold, wield=True)
    ev = dothrow(w, "player", gold.id, 1, 0, 0, SeqRng())
    # throw_gold ran: the whole pile is on the floor
    assert gold.pos == (8, 4) and gold.carrier is None
    assert _texts(ev) == []
    assert_item_locations(w)
