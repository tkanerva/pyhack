"""Tests for core.drop -- the drop family (PLAN-DROP.md phases A, B
and G: the drop core, the D batch, the floor-effect hook).

House conventions (tests/test_stacking.py): the item builder uses the
REAL core.objects rows, every test asserts the world state *and* the
event list, and ``assert_item_locations`` runs after every mutation --
the tripwire for the ``dropz`` ordering trap (freeinv -> masks ->
place_object, one place per item at every point).

Two conventions these tests lean on, both restatements of C facts:

- a count of 0 means "no count prefix" (C: getobj's ``!cntgiven``,
  do.c/invent.c), which drops the whole stack.  The C front end is also
  what rejects a count larger than the stack -- ``You("don't have that
  many!  You have only %ld.", otmp->quan)``, invent.c 2063-2064, which
  re-prompts instead of dropping anything -- so only ``cnt == quan``
  (the whole stack) ever reaches ``drop()`` in the real game.
- message text is the reduced naming of PLAN-DROP.md phase C, "the
  <table row name>": C's ``doname()`` would say "a scroll of blank
  paper" (a *known* blank scroll; "an unlabeled scroll" while its type
  is unknown) / "3 daggers" where the port says "the blank paper" /
  "the 3 daggers".

The do.c drop() branches this file does not exercise (each belongs to
a system with its own suite): swallowed -> the engulfer's inventory
(do.c 736-751, dropz 816-825), ``!can_reach_floor()`` -> hitfloor
(levitation, 758-773), a ring dropped on a sink -> dosinkring
(753-757), ``IS_ALTAR`` -> doaltarobj (774, 792-793), with_impact /
container_impact_dmg (dropz 830-831), shop billing (835-836) and the
boulder / water / lava flooreffects branches.
"""

import itertools

import pytest

from core import DropCommand, step
from core.drop import (
    FLOOR_EFFECTS,
    better_not_try_to_drop_that,
    canletgo,
    corpse_drop_question,
    doddrop,
    drop,
    flooreffects,
)
from core.events import MessageEvent
from core.monst import PM_COCKATRICE
from core.objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    W_AMUL,
    W_ARMG,
    W_ARMC,
    W_QUIVER,
    W_SWAPWEP,
    W_WEP,
)
from core.types import Item, ObjectType, TerrainType
from core.worn import which_armor
from conftest import SeqRng, assert_item_locations, make_world

HERO_POS = (6, 4)

_ids = itertools.count()

_COARSE = {
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.WEAPON): ObjectType.WEAPON,
    int(ObjClass.RING): ObjectType.RING,
    int(ObjClass.AMULET): ObjectType.AMULET,
    int(ObjClass.TOOL): ObjectType.TOOL,
    int(ObjClass.FOOD): ObjectType.FOOD,
    int(ObjClass.POTION): ObjectType.POTION,
    int(ObjClass.SCROLL): ObjectType.SCROLL,
    int(ObjClass.SPBOOK): ObjectType.BOOK,
    int(ObjClass.WAND): ObjectType.WAND,
    int(ObjClass.GEM): ObjectType.GEM,
}


def _item(
    otyp: ObjType,
    name: str | None = None,
    quan: int = 1,
    cursed: bool = False,
    owornmask: int = 0,
) -> Item:
    """A runtime Item with the fine identity of table row `otyp`."""
    o = OBJECTS[otyp.value]
    return Item(
        id=f"it_{next(_ids)}",
        otype=_COARSE[int(o.oclass)],
        name=name if name is not None else o.name,
        otyp=otyp.value,
        oclass=int(o.oclass),
        quan=quan,
        cursed=cursed,
        owornmask=owornmask,
    )


def _add(w, mon, item) -> Item:
    """Carry `item` in `mon`'s inventory (and the world registry)."""
    item.carrier = mon.id
    mon.inventory.append(item)
    w.items[item.id] = item
    return item


def _corpse(corpsenm: int, name: str | None = None) -> Item:
    """A corpse (C: the CORPSE otyp in the FOOD class)."""
    row = OBJECTS[ObjType.CORPSE.value]
    return Item(
        id=f"corp_{next(_ids)}",
        otype=ObjectType.FOOD,
        name=name if name is not None else f"{row.name}",
        otyp=ObjType.CORPSE.value,
        oclass=int(row.oclass),
        corpsenm=corpsenm,
    )


def texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# Phase A -- the drop core
# ------------------------------------------------------------


def test_drop_puts_the_item_on_the_floor():
    w = make_world()
    hero = w.hero
    scroll = _add(w, hero, _item(ObjType.SCR_BLANK_PAPER))
    ev = drop(w, "player", scroll.id, 0, SeqRng())
    assert texts(ev) == ["You drop the blank paper."]
    assert scroll.carrier is None
    assert scroll.pos == HERO_POS
    assert scroll.lev == w.lev
    assert scroll not in hero.inventory
    assert w.items[scroll.id] is scroll
    assert_item_locations(w)
    # the floor half: it is where the hero stands
    assert w.items_at(HERO_POS) == [scroll]


def test_drop_the_wielded_weapon_empties_the_hands():
    """The PLAN-DROP.md phase A exit: dropping the wielded weapon
    cannot leave a dangling id -- the W_WEP bit is the wield, and
    dropz clears it through setuwep (the only writer).

    (C reads the ``uwep`` global here and clears it twice -- drop() at
    do.c 722-728 and dropz() at 809-810; ``which_armor()`` only answers
    the seven *armor* slots in C, worn.c 1006-1027, so the port's
    owornmask scan is the one mechanism for every slot.)"""
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    assert which_armor(w, hero, W_WEP) is sword
    ev = drop(w, "player", sword.id, 0, SeqRng())
    # C's order: the slot clears BEFORE the message, so the line has
    # no "(wielded)" tail (C: setuwep(0) at do.c 727 precedes the
    # doname at 775, and the suffix is gated on owornmask & W_WEP,
    # objnam.c 1571-1586)
    assert texts(ev) == ["You drop the short sword."]
    assert sword.owornmask == 0
    assert which_armor(w, hero, W_WEP) is None
    assert sword.pos == HERO_POS
    assert_item_locations(w)


def test_drop_the_quivered_and_swapped_clears_their_slots():
    w = make_world()
    hero = w.hero
    arrows = _add(w, hero, _item(ObjType.ARROW, quan=3, owornmask=W_QUIVER))
    drop(w, "player", arrows.id, 0, SeqRng())
    assert arrows.owornmask == 0
    assert which_armor(w, hero, W_QUIVER) is None
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    drop(w, "player", dagger.id, 0, SeqRng())
    assert dagger.owornmask == 0
    assert which_armor(w, hero, W_SWAPWEP) is None
    assert_item_locations(w)


def test_drop_refuses_the_worn():
    """canletgo's first refusal -- and the PLAN-DROP.md §6 trap: both
    the W_ARMOR and the W_ACCESSORY bits refuse, so the amulet (an
    accessory) never hits the floor while it counts toward uac
    (find_ac: ``if (uamul && uamul->otyp == AMULET_OF_GUARDING) uac -=
    2``, do_wear.c 2496-2497).

    C's gate is ``obj->owornmask & (W_ARMOR | W_ACCESSORY)`` with
    ``W_ACCESSORY == W_RING | W_AMUL | W_TOOL`` (do.c 667, prop.h 120-
    122); the saddle has its own later check (do.c 705).  The two cases
    share one message, so they get one world each -- canletgo prints it
    through ``Norep()``, which suppresses a repeat of the line just
    shown (pline.c 246-263)."""
    w = make_world()
    hero = w.hero
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC))
    ev = drop(w, "player", cloak.id, 0, SeqRng())
    assert texts(ev) == ["You cannot drop something you are wearing."]
    assert cloak.carrier == "player"
    assert cloak.pos is None
    w2 = make_world()
    amulet = _add(w2, w2.hero, _item(ObjType.AMULET_OF_GUARDING, owornmask=W_AMUL))
    ev = drop(w2, "player", amulet.id, 0, SeqRng())
    assert texts(ev) == ["You cannot drop something you are wearing."]
    assert amulet.carrier == "player"
    assert_item_locations(w)
    assert_item_locations(w2)


def test_canletgo_table():
    """The canletgo() refusal chain in C's order (do.c 664-711): worn
    (W_ARMOR|W_ACCESSORY) -> welded wielded weapon -> cursed loadstone
    -> leashed pet -> saddle.

    The last two links have no port equivalent yet (types.Item carries
    no ``leashmon`` and there is no riding slot), so the table covers
    the first three.  ``word`` is the verb the caller is trying
    ("drop", "throw", ""); C prints nothing when it is empty but
    still refuses."""
    w = make_world()
    hero = w.hero
    # the welded wielded weapon (C: obj == uwep && welded(uwep), i.e.
    # cursed and not oerodeproof); the W_WEP bit is a single slot, so
    # the axe case gets its own world
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, cursed=True, owornmask=W_WEP))
    assert canletgo(w, hero, sword, "drop") == (
        "You cannot drop something welded to your hand."
    )
    assert canletgo(w, hero, sword, "throw") == (
        "You cannot throw something welded to your hand."
    )
    # the two-handed plural (C: makeplural(body_part(HAND)))
    w2 = make_world()
    hero2 = w2.hero
    axe = _add(w2, hero2, _item(ObjType.TWO_HANDED_SWORD, cursed=True, owornmask=W_WEP))
    assert canletgo(w2, hero2, axe, "drop") == (
        "You cannot drop something welded to your hands."
    )
    # a cursed weapon that is NOT wielded is not welded
    free = _add(w2, hero2, _item(ObjType.SHORT_SWORD, cursed=True))
    assert canletgo(w2, hero2, free) is None
    # the cursed loadstone (C: plur on the stack count).  C's format is
    # "For some reason, you cannot %s%s the stone%s!" -- the middle %s
    # is a corpsenm kludge that only fires for "throw" on a stack
    # ("...cannot throw any of the stones!", do.c 691-694)
    stone = _add(w, hero, _item(ObjType.LOADSTONE, cursed=True))
    assert canletgo(w, hero, stone, "drop") == (
        "For some reason, you cannot drop the stone!"
    )
    stones = _add(w, hero, _item(ObjType.LOADSTONE, cursed=True, quan=2))
    assert canletgo(w, hero, stones, "drop") == (
        "For some reason, you cannot drop the stones!"
    )
    # an uncursed loadstone goes
    plain = _add(w, hero, _item(ObjType.LOADSTONE))
    assert canletgo(w, hero, plain) is None
    # the silent form (C: word == "") still refuses, silently -- the
    # message is gated on *word, the refusal is not
    assert canletgo(w, hero, stone, "") is not None
    assert_item_locations(w)
    assert_item_locations(w2)


def test_drop_half_a_stack():
    """The count prefix: split the child (core.mkobj.splitobj) and
    drop it; the parent keeps its letter and the rest (PLAN-DROP.md
    phase A item 2).

    C's getobj does the split (invent.c 2075-2087: ``cnt == quan`` drops
    the whole object, anything less goes through ``splitobj(otmp, cnt)``,
    which requires ``num < quan``, mkobj.c 462), and splitobj hands back
    the *new* object holding the count (mkobj.c 457-502).  The child
    inherits the parent's ``invlet`` in C -- ``*otmp = *obj`` copies the
    whole struct and nothing clears it, so dropped floor objects keep a
    stale letter; the port only letters *held* items (types.Item.invlet),
    hence the empty letter on the child below."""
    w = make_world()
    hero = w.hero
    darts = _add(w, hero, _item(ObjType.DAGGER, quan=10))
    letter = "a"
    darts.invlet = letter
    ev = drop(w, "player", darts.id, 5, SeqRng())
    assert texts(ev) == ["You drop the 5 daggers."]
    # the parent: 5 left, letter kept, still in the pack
    assert darts.quan == 5
    assert darts.invlet == letter
    assert darts.carrier == "player"
    # the child: a new id on the floor at the hero's feet
    on_floor = w.items_at(HERO_POS)
    assert len(on_floor) == 1
    child = on_floor[0]
    assert child is not darts
    assert child.quan == 5
    # C would still carry the parent's letter here (see the docstring);
    # the port's invlet is the inventory slot, so a landed item has none
    assert child.invlet == ""
    assert child.carrier is None
    assert child.pos == HERO_POS
    assert child.id in w.items
    assert_item_locations(w)


def test_drop_a_count_at_or_above_the_stack_drops_it_whole():
    """Only ``cnt == quan`` is a legal full-stack drop in C: getobj
    refuses a larger count outright ("You don't have that many!  You
    have only 3.", invent.c 2063-2064) and re-prompts, so a count above
    the stack never reaches drop().  The port's drop() has no prompt
    loop in front of it, so it clamps -- the same landing state C's
    getobj would have produced for ``cnt == quan``."""
    w = make_world()
    hero = w.hero
    darts = _add(w, hero, _item(ObjType.DAGGER, quan=3))
    ev = drop(w, "player", darts.id, 7, SeqRng())
    assert texts(ev) == ["You drop the 3 daggers."]
    assert darts.pos == HERO_POS
    assert darts.carrier is None
    assert_item_locations(w)


def test_drop_not_carried():
    """In C this guard lives in getobj ("You don't have that object.",
    invent.c 2059); the port's drop() answers the same question itself
    with the shortened line, and leaves the floor item alone."""
    w = make_world()
    floor_item = _item(ObjType.DAGGER)
    floor_item.pos = (3, 3)
    w.items[floor_item.id] = floor_item
    assert texts(drop(w, "player", floor_item.id, 0, SeqRng())) == [
        "You don't have that."
    ]
    assert texts(drop(w, "player", "nope", 0, SeqRng())) == ["You don't have that."]
    assert floor_item.pos == (3, 3)
    assert_item_locations(w)


# ------------------------------------------------------------
# Phase A item 3 -- the corpse paranoia prompt
# ------------------------------------------------------------


def test_corpse_drop_question():
    """C's better_not_try_to_drop_that (do.c 946-962), called from
    drop() at do.c 720 -- after canletgo (718), before the
    uwep/uquiver/uswapwep clearing (722-734), so a refusal leaves every
    slot alone.  Only a CORPSE whose hero is not already safe gets the
    prompt --
    ``u_safe_from_fatal_corpse(otmp, st_all)`` is TRUE for worn gloves,
    for a non-corpse, for a species that is not touch_petrifies()
    (cockatrice / chickatrice only, mondata.h 200) and for stoning
    resistance (pickup.c 272-281).  The prompt body is
    "Drop the %s corpse without %s protection on?" with obj_pmname()
    and body_part(HAND).

    Answering anything but "yes" aborts the drop: ``paranoid_ynq(TRUE,
    buf, FALSE) != 'y'``, and an empty answer leaves its ``c = 'n'
    /* default result */`` in place (cmd.c 5628, 5673-5674), so hitting
    <return> refuses.  That is the port's no-force answer;
    ``force=True`` is the typed "yes".  Note the
    prompt is a confirmation only -- dropping a cockatrice corpse is
    not itself fatal; fatal_corpse_mistake() guards pick-up and
    container handling (pickup.c 1832, 2619, 2751), not do.c's drop
    path."""
    w = make_world()
    hero = w.hero
    corpse = _add(w, hero, _corpse(PM_COCKATRICE, "cockatrice corpse"))
    assert corpse_drop_question(w, hero, corpse) == (
        "Drop the cockatrice corpse without hand protection on?"
    )
    # the drop-side answer: the refusal without force, None with it
    assert (
        better_not_try_to_drop_that(w, hero, corpse)
        == "Drop the cockatrice corpse without hand protection on?"
    )
    assert better_not_try_to_drop_that(w, hero, corpse, force=True) is None
    # gloves on: safe, no question (C's u_safe_from_fatal_corpse)
    _add(w, hero, _item(ObjType.LEATHER_GLOVES, owornmask=W_ARMG))
    assert corpse_drop_question(w, hero, corpse) is None
    # a non-fatal corpse: no question (species 1 is the killer bee --
    # the monster table's second row, right after giant ant -- and
    # touch_petrifies() only matches cockatrice / chickatrice)
    w2 = make_world()
    bee = _add(w2, w2.hero, _corpse(1, "killer bee corpse"))
    assert corpse_drop_question(w2, w2.hero, bee) is None


def test_drop_the_cockatrice_corpse():
    w = make_world()
    hero = w.hero
    corpse = _add(w, hero, _corpse(PM_COCKATRICE, "cockatrice corpse"))
    # without force: the refusal (the core's own prompt text)
    ev = drop(w, "player", corpse.id, 0, SeqRng())
    assert texts(ev) == ["Drop the cockatrice corpse without hand protection on?"]
    assert corpse.carrier == "player"
    assert corpse.pos is None
    # with force: it drops
    ev = drop(w, "player", corpse.id, 0, SeqRng(), force=True)
    assert texts(ev) == ["You drop the cockatrice corpse."]
    assert corpse.pos == HERO_POS
    assert_item_locations(w)
    # gloves on: no question, no force needed
    w2 = make_world()
    _add(w2, w2.hero, _item(ObjType.LEATHER_GLOVES, owornmask=W_ARMG))
    corpse2 = _add(w2, w2.hero, _corpse(PM_COCKATRICE, "cockatrice corpse"))
    ev = drop(w2, "player", corpse2.id, 0, SeqRng())
    assert texts(ev) == ["You drop the cockatrice corpse."]
    assert_item_locations(w2)


# ------------------------------------------------------------
# Phase G -- the floor-effect hook
# ------------------------------------------------------------


def test_flooreffects_on_plain_floor_is_a_noop():
    """The registry is empty (decision 7): a drop on plain floor
    answers False -- the item lands, nothing special happens.

    C's chain is door-sized: boulder-in-pool, boulder-into-pit/hole,
    lava, pool, a pit/shaft the hero is standing on, globby merge, a
    monster dropping onto a visible altar, and hot ground under a
    potion (do.c 185-355).  A dagger on a plain ROOM square matches
    none of them, so ``res`` stays FALSE (do.c 172) and dropz goes on
    to place_object."""
    w = make_world()
    item = _item(ObjType.DAGGER)
    item.pos = HERO_POS
    w.items[item.id] = item
    assert flooreffects(w, item, *HERO_POS, "drop") is False
    assert item.pos == HERO_POS


def test_flooreffects_refuses_a_carried_item():
    """C's panic, spelled as a ValueError: the item must be free
    (``if (obj->where != OBJ_FREE) panic("flooreffects: obj not
    free")``, do.c 174-175 -- the routine unlinks nobj/nexthere and
    hands the object to water_damage()/lava_damage())."""
    w = make_world()
    hero = w.hero
    item = _add(w, hero, _item(ObjType.DAGGER))
    with pytest.raises(ValueError, match="not free"):
        flooreffects(w, item, *HERO_POS, "drop")


def test_flooreffects_registry_entry_is_invoked_once():
    """The registry SHAPE (decision 7): a (test-only) terrain entry is
    invoked exactly once, with the landing square and the verb, and a
    False answer means the item lands -- the terrain waves fill
    FLOOR_EFFECTS without touching drop.py.

    A fountain is the one furniture square C's flooreffects does *not*
    handle (only the pool branch's comment mentions them, do.c 273-275),
    so pinning the hook on a FOUNTAIN tile cannot collide with a C rule
    that lands later."""
    w = make_world()
    hero = w.hero
    tile = w.map.tile_at(HERO_POS)
    old_typ = tile.typ
    tile.typ = TerrainType.FOUNTAIN
    calls: list = []

    def splash(world, item, x, y, verb):
        calls.append((item.id, x, y, verb))
        return False  # the item stays (C: res = FALSE)

    FLOOR_EFFECTS[TerrainType.FOUNTAIN] = splash
    try:
        carried = _add(w, hero, _item(ObjType.DAGGER))
        drop(w, "player", carried.id, 0, SeqRng())
    finally:
        del FLOOR_EFFECTS[TerrainType.FOUNTAIN]
        tile.typ = old_typ
    assert calls == [(carried.id, HERO_POS[0], HERO_POS[1], "drop")]
    assert carried.pos == HERO_POS  # it landed, the effect did not eat it
    assert_item_locations(w)


def test_drop_on_a_flooreffect_tile_is_consumed():
    """dropz's C order: flooreffects before place_object -- an effect
    that eats the item leaves nothing on the floor and no message
    beyond the drop line (C: ``if (flooreffects(obj, u.ux, u.uy,
    "drop")) return;`` at do.c 827-828, which skips place_object /
    stackobj / newsym; the drop line itself is printed earlier, in
    drop() at 775).  Lava is the C case that answers TRUE that way:
    ``is_lava(x, y) -> res = lava_damage(obj, x, y)`` (do.c 270-271)."""
    w = make_world()
    hero = w.hero
    tile = w.map.tile_at(HERO_POS)
    old_typ = tile.typ
    tile.typ = TerrainType.LAVAPOOL

    def lava(world, item, x, y, verb):
        from core.invent import delobj

        delobj(world, item.id)
        return True

    FLOOR_EFFECTS[TerrainType.LAVAPOOL] = lava
    try:
        carried = _add(w, hero, _item(ObjType.POT_HEALING))
        ev = drop(w, "player", carried.id, 0, SeqRng())
    finally:
        del FLOOR_EFFECTS[TerrainType.LAVAPOOL]
        tile.typ = old_typ
    # the reduced naming: the table row's name ("healing"), not the
    # objnam "potion of healing" (phase C)
    assert texts(ev) == ["You drop the healing."]
    assert w.items.get(carried.id) is None
    assert w.items_at(HERO_POS) == []
    assert_item_locations(w)


# ------------------------------------------------------------
# Phase B -- the D batch
# ------------------------------------------------------------


def test_doddrop_drops_several_in_one_turn():
    """C's doddrop (do.c 923-944) is the #droptype command: it hands the
    whole selection to ggetobj("drop", drop, ...) (or the menu_drop
    menu), so several drop() calls happen inside ONE command and the
    whole batch costs one turn.  ggetobj answers "You have nothing to
    drop." (do.c 928-931) when the pack is empty; the turn itself comes
    from the command, not from the number of items."""
    w = make_world()
    hero = w.hero
    a = _add(w, hero, _item(ObjType.DAGGER))
    b = _add(w, hero, _item(ObjType.SCR_BLANK_PAPER))
    c = _add(w, hero, _item(ObjType.POT_HEALING))
    turn0 = w.turn
    ev = step(w, DropCommand(items=((a.id, 0), (b.id, 0), (c.id, 0))), SeqRng())
    assert w.turn == turn0 + 1  # one command = one turn, C: the batch
    assert a.pos == HERO_POS and b.pos == HERO_POS and c.pos == HERO_POS
    assert not hero.inventory
    assert len(texts(ev)) == 3  # one message per item
    assert_item_locations(w)


def test_doddrop_a_worn_item_refuses_and_the_rest_drop():
    """PLAN-DROP.md phase B test 3: a batch that contains a worn item
    drops the rest and refuses that one.

    C: askchain calls ``tmp = (*fn)(otmp)`` per item and only bails out
    when the result is negative (``if (tmp < 0) goto ret;``, invent.c
    2495-2507).  A refusal is ECMD_FAIL (0), so the batch keeps going;
    only ECMD_TIME (1) counts as a drop."""
    w = make_world()
    hero = w.hero
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC))
    dagger = _add(w, hero, _item(ObjType.DAGGER))
    ev = doddrop(w, "player", ((cloak.id, 0), (dagger.id, 0)), SeqRng())
    assert "You cannot drop something you are wearing." in texts(ev)
    assert "You drop the dagger." in texts(ev)
    assert cloak.carrier == "player"  # still on
    assert dagger.pos == HERO_POS
    assert_item_locations(w)


def test_doddrop_snapshot_survives_a_merge():
    """The snapshot trap (PLAN-DROP.md §6): the entries are resolved
    BEFORE the loop, so a stackobj merge (a floor pile absorbing a
    dropped item) cannot invalidate the entries behind it.

    C spells that out in askchain (invent.c 2405-2433): the chain is
    snapshotted by ``sortloot(objchn, SORTLOOT_INVLET, ...)`` and the
    loop walks it with the per-object ``bypass`` bit instead of the
    nobj chain, exactly because "Multiple Drop can change the gi.invent
    chain while it operates".

    Which object survives the merge is fixed by place_object putting
    the new object at the head of the pile (mkobj.c 2343-2360) and
    stackobj then merging the older pile INTO it: ``merged(&obj,
    &otmp)`` grows the just-placed object's ``quan`` (invent.c 835-836)
    and ``obfree(obj, otmp)`` frees the older one (944); stackobj itself
    is invent.c 4415-4427."""
    w = make_world()
    hero = w.hero
    # an identical dagger is already on the floor at the hero's feet
    pile = _item(ObjType.DAGGER, quan=1)
    pile.pos = HERO_POS
    w.items[pile.id] = pile
    a = _add(w, hero, _item(ObjType.DAGGER, quan=1))
    b = _add(w, hero, _item(ObjType.SCR_BLANK_PAPER))
    ev = doddrop(w, "player", ((a.id, 0), (b.id, 0)), SeqRng())
    # the first drop merged into the floor pile: the pile's id is
    # gone (stackobj's merged() deletes the loser -- C's stackobj
    # keeps the just-placed object), and the survivor is now 2; the
    # second entry still dropped
    assert w.items.get(pile.id) is None
    assert a.quan == 2 and a.pos == HERO_POS
    assert b.pos == HERO_POS
    assert "You drop the dagger." in texts(ev)
    assert "You drop the blank paper." in texts(ev)
    assert_item_locations(w)


def test_doddrop_split_entries():
    """The count prefix in the batch: ``D3a2b`` (the console's parsing)
    splits both stacks; the parents keep their letters.

    Both C multi-drop paths split per entry: the traditional one through
    getobj's GETOBJ_ALLOWCNT (invent.c 2075-2087) and the menu one
    through menudrop_split(otmp, cnt) (do.c 963-977).  Both fall back to
    "drop the whole stack" when ``cnt >= quan``, and both leave a cursed
    loadstone / welded weapon unsplit."""
    w = make_world()
    hero = w.hero
    a = _add(w, hero, _item(ObjType.DAGGER, quan=10))
    a.invlet = "a"
    b = _add(w, hero, _item(ObjType.DART, quan=8))
    b.invlet = "b"
    doddrop(w, "player", ((a.id, 3), (b.id, 2)), SeqRng())
    assert a.quan == 7 and a.invlet == "a" and a.carrier == "player"
    assert b.quan == 6 and b.invlet == "b" and b.carrier == "player"
    floor = {it.quan for it in w.items_at(HERO_POS)}
    assert floor == {2, 3}
    assert_item_locations(w)
