"""Tests for the identification system (Wave 119): the identify scroll.

C ground truth:

* ``seffect_identify`` (read.c 2055-2100): the scroll uses ITSELF up
  first (2071 -- ``useup(sobj); *sobjp = 0``), then the disclosure
  ("You identify this as an identify scroll." for a confused reader or
  a cursed scroll of a type the hero did not know; "This is an identify
  scroll." for an unconfused reader who did not know it), then
  ``learnscrolltyp`` (read.c 57-66: ``makeknown`` + ``more_experienced(0,
  10)``), then -- unless the confused / cursed-unknown arm stopped it --
  the ``cval`` lottery (blessed, or not cursed and ``!rn2(5)``, redraws
  it as ``rn2(5)``; 0 means the whole pack) and ``identify_pack``.
* ``identify_pack`` (invent.c 2751-2786): the nothing-left line ("You
  have already identified all / the rest of your possessions."), the
  identify-everything branch, and the ``id_limit`` prompt branch -- the
  port collapses the ggetobj / menu_identify prompt to the first
  ``id_limit`` unidentified items in pack order (decision 5).
* ``fully_identify_obj`` (invent.c 2631-2642) sets the item flags
  through the core choke point (``core.rules.apply_discovery``): the
  type discovered + observed, ``known`` / ``bknown`` / ``rknown`` and
  ``set_cknown_lknown``'s ``cknown`` / ``lknown`` pair.
* ``not_fully_identified`` (objnam.c 1810-1843) is the "anything left
  to learn" predicate the pack walk filters on.
"""

from core.events import MessageEvent
from core.invent import (
    count_unidentified,
    fully_identify_obj,
    identify,
    identify_pack,
    not_fully_identified,
    set_cknown_lknown,
)
from core.objects import ObjClass, ObjType
from core.rules import process_events
from core.scrolls import read_scroll
from core.types import Item, ObjectType, ScrollType, you
from conftest import SeqRng, make_world

O = ObjType  # noqa: E741 -- the house alias for the object table


def texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def make_scroll(blessed=False, cursed=False, id="scr_0"):
    """A scroll of identify with its real otyp (C's SCR_IDENTIFY)."""
    return Item(
        id=id,
        otype=ObjectType.SCROLL,
        name="identify",
        otyp=int(O.SCR_IDENTIFY),
        oclass=int(ObjClass.SCROLL),
        blessed=blessed,
        cursed=cursed,
        scroll_type=ScrollType.IDENTIFY,
        carrier="player",
    )


def sword(id="sword_0", invlet="a"):
    return Item(
        id=id,
        otype=ObjectType.WEAPON,
        name="short sword",
        otyp=int(O.SHORT_SWORD),
        oclass=int(ObjClass.WEAPON),
        invlet=invlet,
        carrier="player",
    )


def box(id="chest_0", invlet="c"):
    return Item(
        id=id,
        otype=ObjectType.TOOL,
        name="chest",
        otyp=int(O.CHEST),
        oclass=int(ObjClass.TOOL),
        invlet=invlet,
        carrier="player",
    )


def give(world, item):
    world.items[item.id] = item
    world.hero.inventory.append(item)
    return item


def read(world, scroll, rng=None):
    return read_scroll(world, "player", scroll.id, rng if rng is not None else SeqRng())


# ------------------------------------------------------------
# not_fully_identified (objnam.c 1810-1843) + set_cknown_lknown
# ------------------------------------------------------------


def test_gold_is_always_fully_identified():
    """C: ``if (otmp->oclass == COIN_CLASS) return FALSE`` (1814-1815)."""
    w = make_world()
    gold = Item(
        id="gold_0",
        otype=ObjectType.COIN,
        name="gold piece",
        otyp=int(O.GOLD_PIECE),
        oclass=int(ObjClass.COIN),
        quan=50,
        carrier="player",
    )
    assert not_fully_identified(w, gold) is False


def test_the_four_fundamental_hallmarks():
    """C 1817-1824: known / dknown / bknown / the TYPE's name known --
    any one missing keeps the object unidentified."""
    w = make_world()
    w.obj_tables.name_known.add(int(O.SHORT_SWORD))
    sw = sword()
    assert not_fully_identified(w, sw) is True
    sw.known = True
    assert not_fully_identified(w, sw) is True
    sw.dknown = True
    assert not_fully_identified(w, sw) is True
    sw.bknown = True
    # the three flags are set -- the weapon's rknown hall is left (1836)
    assert not_fully_identified(w, sw) is True
    sw.rknown = True
    assert not_fully_identified(w, sw) is False


def test_fully_identify_obj_sets_every_hallmark_through_the_choke_point():
    """C 2631-2642: makeknown + observe_object + known / bknown /
    rknown, applied by core.rules.apply_discovery (the single writer)."""
    w = make_world()
    sw = sword()
    give(w, sw)
    assert not_fully_identified(w, sw) is True
    process_events(w, fully_identify_obj(w, sw), None)
    assert (sw.known, sw.dknown, sw.bknown, sw.rknown) == (
        True,
        True,
        True,
        True,
    )
    assert int(O.SHORT_SWORD) in w.obj_tables.name_known
    assert not_fully_identified(w, sw) is False


def test_container_needs_cknown_and_a_box_needs_lknown():
    """C 1825-1827: a container / statue wants cknown; a box (CHEST /
    LARGE_BOX) wants lknown too.  set_cknown_lknown (invent.c
    2618-2628) sets both."""
    w = make_world()
    w.obj_tables.name_known.add(int(O.CHEST))
    w.obj_tables.name_known.add(int(O.STATUE))
    bx = box()
    bx.known = bx.dknown = bx.bknown = True
    assert not_fully_identified(w, bx) is True  # cknown False
    bx.cknown = True  # contents known, lock state still unknown
    assert not_fully_identified(w, bx) is True  # lknown False
    bx.lknown = True
    assert not_fully_identified(w, bx) is False
    set_cknown_lknown(bx)  # the identifying writer sets both
    assert bx.cknown is True and bx.lknown is True


def test_a_statue_takes_the_container_pair_and_a_tin_only_cknown():
    """C 2621-2624: container / statue -> cknown + lknown; TIN ->
    cknown only."""
    statue = Item(
        id="stat_0", otype=ObjectType.STATUE, name="statue", otyp=int(O.STATUE)
    )
    statue.oclass = int(ObjClass.ROCK)
    set_cknown_lknown(statue)
    assert statue.cknown is True and statue.lknown is True
    tin = Item(id="tin_0", otype=ObjectType.FOOD, name="tin", otyp=int(O.TIN))
    tin.oclass = int(ObjClass.FOOD)
    set_cknown_lknown(tin)
    assert tin.cknown is True and tin.lknown is False


# ------------------------------------------------------------
# the identify scroll: seffect_identify (read.c 2055-2100)
# ------------------------------------------------------------


def test_identify_scroll_discloses_and_identifies_everything():
    """The unblessed reader who did not know the type: the cval
    lottery's ``!rn2(5)`` hits (preset 0) and redraws ``rn2(5)`` == 0 --
    "identify everything".  The disclosure line is emitted, the type is
    learned, the pack is identified and the scroll is gone (C: the
    effect useups it itself, read.c 2071)."""
    w = make_world()
    sw = sword()
    give(w, sw)
    scr = make_scroll()
    give(w, scr)
    ev = read(w, scr, SeqRng(0, 0))
    assert texts(ev)[0] == "As you read the scroll, it disappears."
    assert "This is an identify scroll." in texts(ev)
    assert scr not in w.hero.inventory  # useup'd by the effect itself
    assert (sw.known, sw.dknown, sw.bknown, sw.rknown) == (True, True, True, True)
    assert int(O.SCR_IDENTIFY) in w.obj_tables.name_known
    assert int(O.SHORT_SWORD) in w.obj_tables.name_known
    assert not_fully_identified(w, sw) is False
    # the prinv line names the item (the letter from its invlet)
    assert any(line.startswith("a - ") for line in texts(ev))


def test_identify_scroll_already_known_type_skips_the_disclosure():
    """C 2077-2080: ``else if (!already_known)`` -- a known type prints
    no line and spends no XP."""
    w = make_world()
    w.obj_tables.name_known.add(int(O.SCR_IDENTIFY))
    sw = sword()
    give(w, sw)
    scr = make_scroll()
    give(w, scr)
    before = you(w.hero).urexp
    ev = read(w, scr, SeqRng(0, 0))
    assert "This is an identify scroll." not in texts(ev)
    assert "You identify this as an identify scroll." not in texts(ev)
    assert you(w.hero).urexp == before
    assert sw.known is True  # the pack walk still runs


def test_learnscrolltyp_awards_ten_score_xp():
    """C's learnscrolltyp: ``more_experienced(0, 10)`` (read.c 62) --
    the score XP only; the levelling XP (uexp) does not move."""
    w = make_world()
    scr = make_scroll()
    give(w, scr)
    before_exp = you(w.hero).uexp
    before_rexp = you(w.hero).urexp
    read(w, scr, SeqRng(0, 0))
    assert you(w.hero).uexp == before_exp
    assert you(w.hero).urexp == before_rexp + 10


def test_confused_identify_scroll_only_identifies_itself():
    """C 2075-2082: a confused reader gets "You identify this as an
    identify scroll.", learns the type, and RETURNS -- the pack is not
    touched."""
    w = make_world()
    w.hero.confused = 10
    sw = sword()
    give(w, sw)
    scr = make_scroll()
    give(w, scr)
    ev = read(w, scr, SeqRng())
    assert "You identify this as an identify scroll." in texts(ev)
    assert sw.known is False and sw.dknown is False
    assert int(O.SCR_IDENTIFY) in w.obj_tables.name_known
    assert scr not in w.hero.inventory


def test_cursed_identify_scroll_unknown_type_stops():
    """C 2075-2082: a cursed scroll of a type the hero did not know is
    the confused-reader arm (the disclosure line + the early return)."""
    w = make_world()
    sw = sword()
    give(w, sw)
    scr = make_scroll(cursed=True)
    give(w, scr)
    ev = read(w, scr, SeqRng())
    assert "You identify this as an identify scroll." in texts(ev)
    assert sw.known is False
    assert int(O.SCR_IDENTIFY) in w.obj_tables.name_known
    assert scr not in w.hero.inventory


def test_cursed_identify_scroll_known_type_still_identifies():
    """C 2075: the cursed arm needs ``!already_known``; a known type
    falls through to the pack walk.  A cursed, non-blessed scroll takes
    NO lottery draw (``scursed`` blocks the ``!rn2(5)`` gate), so cval
    stays 1: exactly one item is identified."""
    w = make_world()
    w.obj_tables.name_known.add(int(O.SCR_IDENTIFY))
    a, b = sword("sword_0", "a"), sword("sword_1", "b")
    give(w, a)
    give(w, b)
    scr = make_scroll(cursed=True)
    give(w, scr)
    read(w, scr, SeqRng())  # no dice: cval stays 1
    assert a.known is True
    assert b.known is False  # id_limit 1 -> only the first item


def test_blessed_identify_scroll_draws_cval_and_identifies_that_many():
    """C 2087-2093: a blessed scroll draws ``cval = rn2(5)``; a partial
    cval takes the id_limit branch -- here 2 of the 3 items (the port's
    decision-5 collapse: the first two in pack order)."""
    w = make_world()
    items = [sword(f"sword_{i}", "abcdef"[i]) for i in range(3)]
    for it in items:
        give(w, it)
    scr = make_scroll(blessed=True)
    give(w, scr)
    read(w, scr, SeqRng(2))  # cval == 2
    assert [it.known for it in items] == [True, True, False]


def test_unblessed_identify_scroll_lottery_miss_identifies_one():
    """C 2087: ``sblessed || (!scursed && !rn2(5))`` -- the miss keeps
    ``cval = 1``, so exactly one item is identified."""
    w = make_world()
    a, b = sword("sword_0", "a"), sword("sword_1", "b")
    give(w, a)
    give(w, b)
    scr = make_scroll()
    give(w, scr)
    read(w, scr, SeqRng(3))  # rn2(5) == 3: the gate is false
    assert a.known is True
    assert b.known is False


def test_identify_scroll_alone_in_the_pack():
    """C 2094-2098: after useup the pack is empty ->
    "You're not carrying anything else to be identified."."""
    w = make_world()
    scr = make_scroll()
    give(w, scr)
    ev = read(w, scr, SeqRng())
    assert "You're not carrying anything else to be identified." in texts(ev)
    assert scr not in w.hero.inventory


def test_identify_pack_reports_nothing_to_do():
    """C 2759-2761: ``You("have already identified %s of your
    possessions.", !learning_id ? "all" : "the rest")``."""
    w = make_world()
    sw = sword()
    give(w, sw)
    w.obj_tables.name_known.add(int(O.SHORT_SWORD))
    process_events(w, fully_identify_obj(w, sw), None)
    assert count_unidentified(w, w.hero) == 0
    ev = identify_pack(w, w.hero, 0, False)
    assert texts(ev) == ["You have already identified all of your possessions."]
    ev = identify_pack(w, w.hero, 0, True)
    assert texts(ev) == ["You have already identified the rest of your possessions."]


def test_identify_applies_the_discovery_through_the_choke_point():
    """``identify`` applies its DiscoveryEvent before rendering the pack
    line (C's order: fully_identify_obj, then prinv), so the line sees
    the new knowledge."""
    w = make_world()
    sw = sword()
    give(w, sw)
    ev = identify(w, w.hero, sw)
    assert sw.known is True and sw.dknown is True and sw.bknown is True
    assert texts(ev) == ["a - short sword."]
