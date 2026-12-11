"""PLAN-PICKUP.md phase F tests: autopickup -- autopick_testobj /
autopick (src/pickup.c 929-965 / 974-1003), the after-a-move hook
(``after_hero_move``: spoteffects' pickup(1) half, hack.c 3381, with
C's check_here(n_picked > 0) tail, pickup.c 903-904), the World fields
(``autopickup`` / ``pickup_types``, C's flags.pickup / pickup_types)
and lift_object's " (except gold)" knapsack suffix (1753-1756, the
phase-B named skip that lands here).

C provenance:

- ``autopick_testobj`` (929-965): the shop-costly gate (936-940 -- an
  unpaid item on a costly_spot that is not ``no_charge`` is never
  auto-picked; C caches the costly_spot answer once per autopickup
  through ``calc_costly``), the ``pickup_types`` class-glyph match
  (953: ``!*otypes || strchr(otypes, def_oc_syms[oclass].sym)`` --
  ``"$"`` gold, ``"$?!"`` gold + potions + scrolls, the empty string
  "all") and the named skips (the how_lost arms -- no LOST_* state
  exists; the AUTOPICKUP_EXCEPTION list -- options.c's).
- ``autopick`` (974-1003): C's two walks (count, then collect) over the
  square's chain, collapsed into one snapshot pass.
- ``after_hero_move``: C's gates (697-703: the empty-square / pool /
  lava arm reads the engraving and returns -- the 903-904 tail is
  SKIPPED), the disabled arm (724-731: ``check_here(FALSE)`` -- the
  look still happens), the take loop (819-830, C breaks on a refusal)
  and the ``check_here(n_picked > 0)`` tail.
- the hook wiring: ``step._do_move`` (the move onto gold takes it) and
  ``stairs.goto_level`` (C's do.c 2003 -- the stair landing is a
  pickup(1) square too).
- the " (except gold)" suffix (1753-1756): C's ``nxtobj(obj,
  GOLD_PIECE, ...)`` peek at the square's pile for a gold piece behind
  the refused item.

House conventions (test_pickup_look.py's header): the fixtures carry
their REAL class glyph (C's floor objects always do -- the oclass-0
RANDOM placeholder's glyph is C's '\\0', which ``strchr`` matches, so a
class-less hand-built item rides autopickup's placeholder arm); the
look paths draw NOTHING (the empty-SeqRng tripwire).
"""

from core import MoveCommand, StairsCommand, step
from core.engrave import E_ENGRAVE, make_engr_at
from core.mkobj import coarse_otype, weight
from core.objects import ObjClass, ObjType, class_glyph
from core.pickup import (
    after_hero_move,
    autopick,
    autopick_testobj,
    lift_object,
)
from core.stairs import rebuild_stairs
from core.types import STAIR_UP, Item, ObjectType, TerrainType, Tile
from conftest import SeqRng, assert_item_locations, make_hero, make_map, make_world

HERO_POS = (6, 4)
O = ObjType  # noqa: E741  (the house alias, mkobj.py's own)


def _typed(w, i, otyp: int, pos=HERO_POS, quan=1) -> Item:
    """A real-OBJECTS-row floor item with its real weight and class
    glyph (C's mksobj shape)."""
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    it = Item(
        id=f"typed_{i}",
        otype=coarse_otype(otyp),
        name=row.name if row.name is not None else f"object {i}",
        otyp=otyp,
        oclass=int(row.oclass),
        dknown=True,
        quan=quan,
        pos=pos,
    )
    it.owt = weight(w, it)
    w.items[it.id] = it
    return it


def _gold(w, i, amount=27, pos=HERO_POS) -> Item:
    """A gold pile on the square (the mkgold shape: COIN class, real
    weight)."""
    return _typed(w, i, int(O.GOLD_PIECE), pos=pos, quan=amount)


def _scroll(w, i, pos=HERO_POS) -> Item:
    return _typed(w, i, int(O.SCR_TELEPORTATION), pos=pos)


def _potion(w, i, pos=HERO_POS) -> Item:
    return _typed(w, i, int(O.POT_HEALING), pos=pos)


def _dagger(w, i, pos=HERO_POS) -> Item:
    return _typed(w, i, int(O.DAGGER), pos=pos)


# ----------------------------------------------------------------
# autopick_testobj (C 929-965)
# ----------------------------------------------------------------


def test_autopick_testobj_matches_the_class_glyph():
    """C 953: the match is the class glyph inside pickup_types --
    "$" takes gold only, "$?!" takes gold + potions + scrolls, the
    empty string is "all" (C's `!*otypes` arm)."""
    w = make_world()
    gold = _gold(w, 1)
    scroll = _scroll(w, 2)
    potion = _potion(w, 3)
    assert class_glyph(int(ObjClass.COIN)) == "$"
    assert class_glyph(int(ObjClass.SCROLL)) == "?"
    assert class_glyph(int(ObjClass.POTION)) == "!"
    assert w.pickup_types == "$"  # C's own default
    assert autopick_testobj(w, gold)
    assert not autopick_testobj(w, scroll)
    assert not autopick_testobj(w, potion)
    w.pickup_types = "$?!"
    assert autopick_testobj(w, gold)
    assert autopick_testobj(w, scroll)
    assert autopick_testobj(w, potion)
    w.pickup_types = ""
    assert autopick_testobj(w, gold)
    assert autopick_testobj(w, scroll)
    assert autopick_testobj(w, potion)


def test_autopick_testobj_costly_spot_gate():
    """C 933-940: an item on a costly_spot that is not no_charge is
    never auto-picked (the shop gate).  The demo map has no shop, so
    the gate is C's FALSE there and the arm is pinned with a monkey-
    patched costly_spot (the real shop world is test_shop.py's -- the
    C 5370-5384 shape: the keeper's own square is NOT costly, a shop
    square is)."""
    from core import shk

    w = make_world()
    gold = _gold(w, 1)
    # no shop: costly_spot is False, the gate never fires
    assert autopick_testobj(w, gold, calc_costly=True)
    real = shk.costly_spot
    shk.costly_spot = lambda world, x, y: True
    try:
        # a costly square: the gate refuses
        assert not autopick_testobj(w, gold, calc_costly=True)
        # ... unless the item is no_charge (C's own exemption)
        gold.no_charge = True
        assert autopick_testobj(w, gold, calc_costly=True)
        # calc_costly False: C's cached-FALSE arm -- the gate does not
        # fire (the answer rides the FIRST item only, C 995)
        gold.no_charge = False
        assert autopick_testobj(w, gold, calc_costly=False)
    finally:
        shk.costly_spot = real


# ----------------------------------------------------------------
# autopick (C 974-1003)
# ----------------------------------------------------------------


def test_autopick_selects_the_eligible_subset():
    """C 974-1003: the eligible subset of the pile, in pile order --
    gold taken, the scroll and the dagger left."""
    w = make_world()
    gold = _gold(w, 1)
    _scroll(w, 2)
    _dagger(w, 3)
    pile = w.items_at(HERO_POS)
    selected = autopick(w, pile)
    assert selected == [gold]


# ----------------------------------------------------------------
# after_hero_move: the gates, the grab, the tail
# ----------------------------------------------------------------


def test_after_hero_move_takes_gold_silently():
    """C: walking onto gold with the default pickup_types "$" takes it
    with the port's pickup line (the plan's "taken silently" = no
    extra chatter; C's line is pickup_prinv's, the port's sentence
    shape) and the check_here tail answers on the emptied square."""
    w = make_world()
    gold = _gold(w, 1, amount=27)
    ev = after_hero_move(w, SeqRng())
    texts = [e.text for e in ev]
    assert any("gold" in t or "27" in t for t in texts)
    assert gold.carrier == "player" and gold.pos is None
    assert_item_locations(w)


def test_after_hero_move_leaves_a_scroll():
    """C: a scroll is outside "$" -- it stays on the floor and the
    check_here tail prints the look line."""
    w = make_world()
    scroll = _scroll(w, 1)
    ev = after_hero_move(w, SeqRng())
    texts = [e.text for e in ev]
    assert any(t.startswith("You see here ") and "scroll" in t for t in texts)
    assert scroll.pos == HERO_POS and scroll.carrier is None


def test_after_hero_move_wider_types_take_scrolls_and_potions():
    """The plan's item-3 test: pickup_types "$?!" takes scrolls and
    potions too (one line per object, C's per-object loop)."""
    w = make_world()
    w.pickup_types = "$?!"
    _gold(w, 1)
    scroll = _scroll(w, 2)
    potion = _potion(w, 3)
    ev = after_hero_move(w, SeqRng())
    assert scroll.carrier == "player"
    assert potion.carrier == "player"
    assert not any(e.text.startswith("You see here ") for e in ev)
    assert_item_locations(w)


def test_after_hero_move_empty_square_reads_the_engraving():
    """C 697-703: the nothing-here arm reads the engraving and
    RETURNS -- the 903-904 check_here tail does not ride on top."""
    w = make_world()
    make_engr_at(w.map, *HERO_POS, "Dwarow", E_ENGRAVE)
    ev = after_hero_move(w, SeqRng())
    texts = [e.text for e in ev]
    assert "Something is engraved here on the floor." in texts
    assert texts[-1] == 'You read: "Dwarow".'
    # and NO "no objects here" line rides it (the early return)
    assert not any("no objects" in t for t in texts)


def test_after_hero_move_pool_square_reads_the_engraving():
    """C 697-703: a pool square is the early-return arm too (the item
    is NOT picked from the water)."""
    w = make_world()
    w.map.tiles[HERO_POS[1]][HERO_POS[0]] = Tile(typ=TerrainType.POOL)
    gold = _gold(w, 1)
    make_engr_at(w.map, *HERO_POS, "Elbereth", E_ENGRAVE)
    ev = after_hero_move(w, SeqRng())
    texts = [e.text for e in ev]
    assert any("engraved" in t for t in texts)
    assert gold.pos == HERO_POS and gold.carrier is None


def test_after_hero_move_disabled_still_looks():
    """C 724-731: flags.pickup off -- the grab does not happen, the
    check_here look still does."""
    w = make_world()
    w.autopickup = False
    gold = _gold(w, 1)
    ev = after_hero_move(w, SeqRng())
    texts = [e.text for e in ev]
    assert any(t.startswith("You see here ") for t in texts)
    assert gold.pos == HERO_POS and gold.carrier is None


def test_after_hero_move_takes_gold_with_a_full_knapsack():
    """C 824-826's shape with the 52-letter pack: the gold is COIN_CLASS
    and rides the knapsack exemption (C 1744-1748), so it is taken
    past the limit; the dagger is outside "$" (not even selected),
    stays on the floor and the check_here tail lists it."""
    w = make_world()
    _full_knapsack(w)
    gold = _gold(w, 1)  # the eligible item ("$" matches)
    dagger = _dagger(w, 2)  # outside "$": stays, the look lists it
    ev = after_hero_move(w, SeqRng())
    texts = [e.text for e in ev]
    assert gold.carrier == "player"
    assert dagger.pos == HERO_POS and dagger.carrier is None
    # the check_here tail lists what is left (the dagger)
    assert any(t.startswith("You see here ") and "dagger" in t for t in texts)
    assert_item_locations(w)


# ----------------------------------------------------------------
# the hook wiring: step and the stair landing
# ----------------------------------------------------------------


def test_step_move_onto_gold_takes_it():
    """The decision-8 hook now rides C's pickup(1) half: a move onto a
    gold square takes the gold in the same turn (the look line of the
    emptied square is C's tail)."""
    w = make_world()
    gold = _gold(w, 1, pos=(HERO_POS[0] + 1, HERO_POS[1]))
    ev = step(w, MoveCommand(1, 0), SeqRng())
    assert gold.carrier == "player"
    assert any("gold" in e.text or "27" in e.text for e in ev)
    assert_item_locations(w)


def test_step_move_onto_a_scroll_only_looks():
    """The same hook with a scroll: the look line, no grab (the
    Wave-39 behaviour, unchanged by phase F)."""
    w = make_world()
    _scroll(w, 1, pos=(HERO_POS[0] + 1, HERO_POS[1]))
    ev = step(w, MoveCommand(1, 0), SeqRng())
    assert any(
        t.startswith("You see here ") and "scroll" in t for t in [e.text for e in ev]
    )


def test_stair_landing_takes_gold():
    """C do.c 2003: the stair landing is a pickup(1) square -- gold on
    the arrival square is taken.  The hand-built level 2 carries its
    UP staircase at (2, 2) (goto_level puts the hero on the staircase
    leading back to the level just left); the gold is planted there
    before the descent."""
    m1 = make_map()
    m1.tiles[3][6] = Tile(typ=TerrainType.STAIRS)
    w = make_world(map=m1, hero=make_hero(pos=(6, 3)))
    w.max_lev = 2
    rebuild_stairs(w)
    m2 = make_map()
    # going DOWN, goto_level looks for the staircase leading back UP
    # (want_up = not up); a stair_dir == 0 tile is C's bug shape
    m2.tiles[2][2] = Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_UP)
    w.levels[2] = m2
    gold = _gold(w, 1, pos=(2, 2))
    gold.lev = 2  # items_at filters by level (C's per-level objlist)
    step(w, StairsCommand(up=False), SeqRng())
    assert w.lev == 2
    assert w.hero.pos == (2, 2)
    assert gold.carrier == "player" and gold.pos is None
    assert_item_locations(w)


# ----------------------------------------------------------------
# the " (except gold)" knapsack suffix (C 1753-1756)
# ----------------------------------------------------------------


def _full_knapsack(w) -> None:
    for i in range(52):
        it = Item(
            id=f"filler_{i}",
            otype=ObjectType.ARMOR,
            name=f"filler {i}",
            invlet=chr(ord("a") + i) if i < 26 else chr(ord("A") + i - 26),
        )
        it.carrier = "player"
        w.items[it.id] = it
        w.hero.inventory.append(it)


def test_knapsack_suffix_when_gold_lies_here():
    """C 1753-1756: the refused item's square holds a gold piece, so
    the knapsack line grows " (except gold)" (C's nxtobj peek)."""
    w = make_world()
    _full_knapsack(w)
    dagger = _dagger(w, 1)
    _gold(w, 2)
    count, msg = lift_object(w, w.hero, dagger)
    assert count == 0
    assert msg == "Your knapsack cannot accommodate any more items (except gold)."


def test_knapsack_suffix_absent_without_gold():
    """The same refusal on a square with no gold: the plain line (the
    Wave-36 pin, unchanged)."""
    w = make_world()
    _full_knapsack(w)
    dagger = _dagger(w, 1)
    count, msg = lift_object(w, w.hero, dagger)
    assert count == 0
    assert msg == "Your knapsack cannot accommodate any more items."
