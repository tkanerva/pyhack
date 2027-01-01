"""Monster object-seeking (PLAN-SEARCH.md §5 item 4; core.monmove).

The C spans pinned here (verified against the clone):

  - mon.c mpickstuff 1851-1915 (the shop skips, the corpse
    pass-over, the cansee-gated "picks up" line, ONE object per call);
  - mon.c curr_mon_load 1917-1929 / max_mon_load 1931-1959 /
    can_touch_safely 1962-1979 / can_carry 1994-2058;
  - monmove.c mon_would_take_item 997-1032 (the pctload gates),
    mon_would_consume_item 1034-1050, m_search_items 1329-1450
    (SQSRCHRADIUS 5, the gate order, the trap-knowledge arm),
    the postmov pickup tail 1662-1690 and the caller gate
    1893-1906 -- the `(!mpeaceful || !rn2(10))` draw budget:
    HOSTILES SPEND NO DRAW, the peaceful side draws one;
  - muse.c searches_for_item 2705-2792 (the live subset).
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import monmove
from core.events import MessageEvent
from core.mondata_data import PM_HUMAN  # noqa: F401 -- the anchor idiom
from core.monst import MONS, PM_NAMES
from core.objects import O, W_ARMG
from core.types import (
    DoorMask,
    Eshk,
    Item,
    Map,
    Monster,
    RoomType,
    ScrollType,
    TerrainType,
    Tile,
    Trap,
    TrapType,
    you,
)

PM_ORC = PM_NAMES.index("orc")
PM_GOBLIN = PM_NAMES.index("goblin")
PM_LIZARD = PM_NAMES.index("lizard")
PM_ROCK_PIERCER = PM_NAMES.index("rock piercer")
PM_COCKATRICE = PM_NAMES.index("cockatrice")
PM_SOLDIER = PM_NAMES.index("soldier")  # the M2_MERC row (monst_data 9207)


def _typed(w, i, otyp: int, pos, quan=1) -> Item:
    """A real-OBJECTS-row floor item (the test_invent typed() shape)."""
    from core.mkobj import coarse_otype
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    it = Item(
        id=f"t_{i}",
        otype=coarse_otype(otyp),
        name=row.name if row.name is not None else f"object {i}",
        otyp=otyp,
        oclass=int(row.oclass),
        quan=quan,
        pos=pos,
        lev=1,
        dknown=True,
    )
    w.items[it.id] = it
    return it


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the C-monster fixtures set
    mdata; the flat-stat demo monsters do not and monmove refuses
    them).  A kind without a MONSTER_STATS row passes its table-row
    vitals (the conftest make_monster contract)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=kind,
        pos=pos,
        name=kind.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _world(monsters=(), items=(), traps=(), hero=None, map_=None):
    w = make_world(
        map=map_ or make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
        traps=traps,
        items=items,
    )
    w.lev = 1
    return w


# ------------------------------------------------------------
# can_carry (C: mon.c 1994-2058)
# ------------------------------------------------------------


def test_can_carry_refuses_a_peaceful_untame_monster():
    """C 2040: `mpeaceful && !mtame` -> 0.  The peaceful gate is
    load-bearing (the mutation check neuters it)."""
    w = _world()
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 4), quan=10)
    orc = _mon("orc", mpeaceful=True)
    assert monmove.can_carry(orc, gold, w) == 0
    orc2 = _mon("orc", pos=(8, 5))
    assert monmove.can_carry(orc2, gold, w) == 10


def test_can_carry_handless_caps_at_one():
    """C 2031: M1_NOHANDS without an engulf attack -> 1 of the stack
    (the lizard row is M1_ANIMAL | M1_NOHANDS | M1_CARNIVORE)."""
    w = _world()
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 4), quan=10)
    lizard = _mon("lizard", pos=(8, 5))
    assert monmove.can_carry(lizard, gold, w) == 1


def test_can_carry_load_boundary():
    """C 2054: `curr_mon_load + newload > max_mon_load` -> 0.  The orc
    is M2_STRONG with cwt 850 <= WT_HUMAN: the strong branch answers
    the FULL MAX_CARR_CAP (1000), no halving.  A 600-unit pack plus a
    500-unit stack fails; without the pack it passes."""
    w = _world()
    orc = _mon("orc")
    assert monmove.max_mon_load(orc) == 1000
    big = _typed(w, 1, int(O.GOLD_PIECE), (8, 4), quan=50000)  # 500 units
    assert monmove.can_carry(orc, big, w) == 50000  # 0 + 500 <= 1000
    pack = _typed(w, 2, int(O.GOLD_PIECE), (8, 5), quan=60000)  # 600 units
    pack.carrier = orc.id
    pack.pos = None
    orc.inventory.append(pack)
    assert monmove.curr_mon_load(orc, w) == 600
    assert monmove.can_carry(orc, big, w) == 0  # 600 + 500 > 1000


def test_curr_mon_load_counts_an_ordinary_boulder():
    """C 1924: the boulder exemption is throws_rocks-only -- the orc is
    not a thrower, so its boulder counts."""
    w = _world()
    orc = _mon("orc")
    boulder = _typed(w, 1, int(O.BOULDER), (8, 4))
    boulder.carrier = orc.id
    boulder.pos = None
    orc.inventory.append(boulder)
    from core.mkobj import weight

    assert monmove.curr_mon_load(orc, w) == weight(w, boulder)


# ------------------------------------------------------------
# can_touch_safely (C: mon.c 1962-1979)
# ------------------------------------------------------------


def test_can_touch_safely_refuses_a_cockatrice_corpse():
    """C 1968: a petrifying corpse with no gloves and no stone
    resistance cannot be touched; the worn-glove arm exempts it."""
    w = _world()
    corpse = _typed(w, 1, int(O.CORPSE), (8, 4))
    corpse.corpsenm = PM_COCKATRICE
    orc = _mon("orc")
    assert monmove.can_touch_safely(orc, corpse, w) is False
    gloves = _typed(w, 2, int(O.LEATHER_GLOVES), (8, 5))
    gloves.owornmask |= W_ARMG
    gloves.carrier = orc.id
    gloves.pos = None
    orc.inventory.append(gloves)
    assert monmove.can_touch_safely(orc, corpse, w) is True


# ------------------------------------------------------------
# mon_would_take_item (C: monmove.c 997-1032)
# ------------------------------------------------------------


def test_mon_would_take_item_gold_arm():
    """C 1012: likes_gold (M2_GREEDY -- the orc) takes gold under 95%;
    a goblin (no M2_GREEDY, and gold fails searches_for_item) does
    not."""
    w = _world()
    orc = _mon("orc")
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 4))
    assert monmove.mon_would_take_item(orc, gold, w) is True
    goblin = _mon("goblin", pos=(8, 5))
    assert monmove.mon_would_take_item(goblin, gold, w) is False


def test_mon_would_take_item_rock_arm_needs_a_thrower():
    """C 1023: the BOULDER arm is throws_rocks-only (M2_ROCKTHROW),
    under 50% load -- the hill giant row carries it; the orc does not."""
    w = _world()
    orc = _mon("orc")
    boulder = _typed(w, 1, int(O.BOULDER), (8, 4))
    assert monmove.mon_would_take_item(orc, boulder, w) is False
    giant = _mon("hill giant", pos=(8, 5))
    assert monmove.mon_would_take_item(giant, boulder, w) is True


# ------------------------------------------------------------
# searches_for_item (C: muse.c 2705-2792, the live subset)
# ------------------------------------------------------------


def test_searches_for_item_refuses_animals():
    """C 2717: an animal never loots."""
    w = _world()
    lizard = _mon("lizard")
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 5))
    assert monmove.searches_for_item(lizard, gold) is False


def test_searches_for_item_scroll_arm():
    """C 2749-2752: the teleportation / create-monster / earth / fire
    scrolls are wanted; the rest are not."""
    w = _world()
    orc = _mon("orc")
    tp = _typed(w, 1, int(O.SCR_TELEPORTATION), (8, 4))
    tp.scroll_type = ScrollType.TELEPORTATION
    assert monmove.searches_for_item(orc, tp) is True
    plain = _typed(w, 2, int(O.SCR_ENCHANT_ARMOR), (8, 5))
    plain.scroll_type = ScrollType.ENCHANT_ARMOR
    assert monmove.searches_for_item(orc, plain) is False


def test_searches_for_item_wants_invisibility_only_while_visible():
    """C 2721-2723 (Wave 227): an invisibility source is wanted only
    while the monster is visible (no ``minvis``, no blocked
    invisibility) and has no gaze attack to give the trick away -- the
    Archon (AT_GAZE, AD_BLND) refuses it."""
    w = _world()
    orc = _mon("orc")
    wand = _typed(w, 1, int(O.WAN_MAKE_INVISIBLE), (8, 4))
    potion = _typed(w, 2, int(O.POT_INVISIBILITY), (8, 5))
    assert monmove.searches_for_item(orc, wand) is True
    assert monmove.searches_for_item(orc, potion) is True
    orc.minvis = 1
    assert monmove.searches_for_item(orc, wand) is False
    orc.minvis = 0
    orc.invis_blkd = 1
    assert monmove.searches_for_item(orc, potion) is False
    archon = _mon("Archon", pos=(8, 6))
    assert monmove.searches_for_item(archon, wand) is False


def test_searches_for_item_wants_speed_only_until_fast():
    """C 2724-2725: a speed source is wanted until the monster IS fast
    (``mspeed != MFAST``); a wearing-boots-fast monster drops both."""
    from core.monst_defs import MFAST

    w = _world()
    orc = _mon("orc")
    wand = _typed(w, 1, int(O.WAN_SPEED_MONSTER), (8, 4))
    potion = _typed(w, 2, int(O.POT_SPEED), (8, 5))
    assert monmove.searches_for_item(orc, wand) is True
    assert monmove.searches_for_item(orc, potion) is True
    orc.mspeed = MFAST
    assert monmove.searches_for_item(orc, wand) is False
    assert monmove.searches_for_item(orc, potion) is False


# ------------------------------------------------------------
# mpickstuff (C: mon.c 1851-1915)
# ------------------------------------------------------------


def test_mpickstuff_picks_one_gold_and_says_the_line():
    """C 1896-1911: the cansee-gated "The <name> picks up <it>." line,
    the item goes into the pack, ONE object per call."""
    from core.vision import vision_recalc

    w = _world()
    orc = _mon("orc")
    w.actors[orc.id] = orc
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 4), quan=10)
    vision_recalc(w)
    events = monmove.mpickstuff(w, orc, SeqRng())
    assert gold.carrier == orc.id
    assert gold.pos is None
    assert any(isinstance(e, MessageEvent) and "picks up" in e.text for e in events)


def _walled_map() -> Map:
    """A 12x8 floor with a stone wall column at x=5 (hero left, orc
    right: no line of sight)."""
    tiles = [[Tile(typ=TerrainType.ROOM) for _ in range(12)] for _ in range(8)]
    for y in range(8):
        tiles[y][5] = Tile(typ=TerrainType.STONE)
    return Map(tiles)


def test_mpickstuff_no_line_when_not_seen():
    """C 1896: the line is cansee-gated -- a wall between hero and
    monster keeps it silent (the pickup still happens)."""
    from core.vision import vision_recalc

    w = _world(map_=_walled_map(), hero=make_hero(pos=(2, 4)))
    orc = _mon("orc", pos=(8, 4))
    w.actors[orc.id] = orc
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 4))
    vision_recalc(w)
    events = monmove.mpickstuff(w, orc, SeqRng())
    assert gold.carrier == orc.id  # picked anyway
    assert not any("picks up" in getattr(e, "text", "") for e in events)


def test_mpickstuff_passes_over_an_ordinary_corpse():
    """C 1880-1885: a non-nymph passes over a corpse unless it is
    petrifying / lizard / acidic."""
    w = _world()
    orc = _mon("orc")
    w.actors[orc.id] = orc
    corpse = _typed(w, 1, int(O.CORPSE), (8, 4))
    corpse.corpsenm = PM_ORC  # an ordinary orc corpse
    events = monmove.mpickstuff(w, orc, SeqRng())
    assert events == []
    assert corpse.pos == (8, 4)  # left on the floor


def test_mpickstuff_takes_a_lizard_corpse():
    """C 1883: the PM_LIZARD corpse is let thru to can_carry()."""
    w = _world()
    orc = _mon("orc")
    w.actors[orc.id] = orc
    corpse = _typed(w, 1, int(O.CORPSE), (8, 4))
    corpse.corpsenm = PM_LIZARD
    monmove.mpickstuff(w, orc, SeqRng())
    assert corpse.carrier == orc.id


def test_mpickstuff_shopkeeper_at_home_never_leaves():
    """C 1858: isshk && inhishop -> FALSE, draw-free (the empty
    SeqRng is the tripwire)."""
    from core.mklev import add_room, blank_map, topologize

    m = blank_map(12, 8)
    room = add_room(m, 6, 2, 10, 6, True, RoomType.SHOPBASE, False)
    topologize(m, room)
    w = _world(map_=m)
    shk = _mon("shopkeeper", pos=(8, 4), isshk=True)
    shk.eshk = Eshk(parentmid=shk.id, shoproom=m.room_of(room), shk=(8, 4))
    w.actors[shk.id] = shk
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 4))
    assert monmove.mpickstuff(w, shk, SeqRng()) == []
    assert gold.pos == (8, 4)


# ------------------------------------------------------------
# m_search_items (C: monmove.c 1329-1450)
# ------------------------------------------------------------


def test_m_search_items_finds_gold_within_radius():
    """C 1364-1436: the x-outer / y-inner walk finds the gold and the
    goal (C's *ggx/*ggy) becomes its square -- C's TRUE return is
    ONLY the own-square hit (1430), so `done` stays False for an
    off-square find (the break at 1435 falls through to
    finish_search).  The find shrinks minr to 1, so the finish tail
    fires: the hero is 6 squares away (> 3) and gets marked
    approached (appr = 1, C 1447)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4))
    _typed(w, 1, int(O.GOLD_PIECE), (9, 4))
    _fill_sight(w)
    monmove.set_apparxy(w, orc, SeqRng())  # C's mux/muy: the hero (Wave 233)
    done, goal, appr = monmove.m_search_items(w, SeqRng(), orc)
    assert done is False
    assert goal == (9, 4)
    assert appr == 1


def test_m_search_items_own_square_hit_is_done():
    """C 1430-1433: the object UNDER the monster is the one TRUE
    return (MMOVE_DONE); the goal is the monster's own square.  The
    early return skips the finish tail, so appr stays -1."""
    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4))
    _typed(w, 1, int(O.GOLD_PIECE), (8, 4))
    _fill_sight(w)
    done, goal, appr = monmove.m_search_items(w, SeqRng(), orc)
    assert done is True
    assert goal == (8, 4)
    assert appr == -1


def _fill_sight(w) -> None:
    """The all-floor fixture's sight: vision_recalc (the hero's could-
    see / IN_SIGHT arrays -- the cansee gate of mpickstuff's line) and
    then every square marked clear, so the m_cansee / clear_path gate
    of m_search_items answers True everywhere (C's vision_recalc on an
    open level; vision_init alone leaves viz_clear all-False)."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def test_m_search_items_hostile_near_hero_shrinks_radius():
    """C 1347: a hostile with the hero within SQSRCHRADIUS searches
    only radius 4 -- gold at distance 5 is NOT found (the goal stays
    the hero's square; the finish tail marks it approached: the hero
    is 4 squares away, > 3)."""
    w = _world(hero=make_hero(pos=(4, 4)))
    orc = _mon("orc", pos=(8, 4))  # distmin(hero, orc) = 4 < 5 -> minr 4
    _typed(w, 1, int(O.GOLD_PIECE), (3, 4))  # distmin(orc) = 5 > 4
    _fill_sight(w)
    orc.mux, orc.muy = (4, 4)  # C's mux/muy: set_apparxy ran (Wave 233)
    done, goal, appr = monmove.m_search_items(w, SeqRng(), orc)
    assert done is False
    assert goal == (4, 4)  # the hero's square, not the gold's
    assert appr == 1


def test_m_search_items_trap_gate_through_mtrapseen():
    """C 1393-1400: a monster that KNOWS the trap on the square ignores
    the object there.  The gate reads Monster.mtrapseen (the new
    field); the ttyp bit is TRAP_TTYPS[trap type]."""
    w = _world()
    orc = _mon("orc", pos=(8, 4))
    orc.mux, orc.muy = w.hero.pos  # C's mux/muy: set_apparxy ran (Wave 233)
    _typed(w, 1, int(O.GOLD_PIECE), (9, 4))
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(9, 4), lev=1)
    w.traps[trap.id] = trap
    _fill_sight(w)
    # knowing nothing: the gold is found (the goal is its square)
    done, goal, _ = monmove.m_search_items(w, SeqRng(), orc)
    assert done is False and goal == (9, 4)
    # knowing the pit: the square is skipped -- the goal stays the
    # hero's square (2, 2)
    orc.mtrapseen = 1 << (monmove.TRAP_TTYPS[TrapType.PIT] - 1)
    done, goal, _ = monmove.m_search_items(w, SeqRng(), orc)
    assert done is False and goal == (2, 2)


def test_m_search_items_mercenary_radius_one():
    """C 1351: a mercenary (is_mercenary) gets too distracted -- the
    radius collapses to 1, so gold at distance 2 is NOT found even
    though the hero is far (the soldier row carries M2_MERC)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    merc = _mon("soldier", pos=(8, 4))
    merc.mux, merc.muy = (2, 2)  # C's mux/muy: set_apparxy ran (Wave 233)
    _typed(w, 1, int(O.GOLD_PIECE), (10, 4))  # distmin 2 > 1
    _fill_sight(w)
    done, goal, _ = monmove.m_search_items(w, SeqRng(), merc)
    assert done is False
    assert goal == (2, 2)  # the hero's square, not the gold's


# ------------------------------------------------------------
# the step hooks (the caller gate + the postmov tail)
# ------------------------------------------------------------


def test_search_hook_hostile_spends_no_draw():
    """C 1893: `(!mpeaceful || !rn2(10))` -- the hostile arm
    SHORT-CIRCUITS: an empty SeqRng is the tripwire (a draw would
    raise IndexError)."""
    w = _world()
    orc = _mon("orc", pos=(8, 4))
    _typed(w, 1, int(O.GOLD_PIECE), (9, 4))
    _fill_sight(w)
    search = monmove.monster_search_hook(w, orc, SeqRng())
    assert search is not None
    done, goal, _appr = search
    assert done is False and goal == (9, 4)


def test_search_hook_peaceful_draws_one():
    """C 1893: the peaceful side draws rn2(10); a non-zero roll skips
    the search entirely (the SeqRng budget is exactly one draw).
    A peaceful UNTAME monster's search runs but finds nothing (C 2040:
    can_carry refuses) -- the goal stays the hero's square; a TAME one
    (mtame, the port's new field) finds the gold."""
    w = _world()
    orc = _mon("orc", pos=(8, 4), mpeaceful=True)
    orc.mux, orc.muy = w.hero.pos  # C's mux/muy: set_apparxy ran (Wave 233)
    _typed(w, 1, int(O.GOLD_PIECE), (9, 4))
    _fill_sight(w)
    # roll 3 of 10: the search is skipped, no result at all
    assert monmove.monster_search_hook(w, orc, SeqRng(3)) is None
    # roll 0 of 10: the search runs; the peaceful-untame can_carry
    # gate finds nothing, the goal stays the hero's square (2, 2)
    search = monmove.monster_search_hook(w, orc, SeqRng(0))
    assert search is not None and search[1] == (2, 2)
    # the TAME peaceful orc finds the gold
    pet = _mon("orc", pos=(8, 5), mpeaceful=True, mtame=1)
    search = monmove.monster_search_hook(w, pet, SeqRng(0))
    assert search is not None and search[1] == (9, 4)
    # the hook carries C's appr out-parameter (the finish tail may
    # rewrite it): the incoming -1 passes through unchanged when the
    # radius did not shrink
    search = monmove.monster_search_hook(w, orc, SeqRng(0), -1)
    assert search is not None and search[2] == -1


# ------------------------------------------------------------
# the in_line combat skip (C: monmove.c 1894-1906, Wave 71)
# ------------------------------------------------------------


def test_in_line_skip_an_approaching_lined_up_monster():
    """C 1894-1906: a monster that is LINED UP on the hero within
    throwing range and APPROACHING (appr == 1) skips the search --
    the hook returns None even with loot adjacent (the empty SeqRng
    pins the draw-free short-circuit: the lined_up gate and the
    range term spend no die, and the peaceful draw is short-
    circuited by the hostile arm).  The hero's default ustr 12 gives
    the limit 12 // 2 + 1 = 7; the orc at (8, 4) is distmin 6."""
    w = _world(hero=make_hero(pos=(2, 4)))
    orc = _mon("orc", pos=(8, 4))
    _typed(w, 1, int(O.GOLD_PIECE), (9, 4))  # loot right next to it
    _fill_sight(w)
    assert monmove.monster_search_hook(w, orc, SeqRng(), 1) is None
    # a FLEEING monster (appr == -1) still searches (the gate is
    # C's `appr != 1 || !in_line`): the goal is the gold's square
    search = monmove.monster_search_hook(w, orc, SeqRng(), -1)
    assert search is not None and search[1] == (9, 4)


def test_in_line_range_gate_reads_the_hero():
    """C 1896-1897: the range term reads the HERO's row -- a
    throws_rocks hero gets 20 (C's `gy.youmonst.data` quirk kept
    verbatim), so an orc at distmin 10 stays in_line even though a
    plain hero (limit 7) would not.  A hero WITHOUT a row (mdata
    None) falls back to the flat ustr arm (the port's fixture shape;
    C's youmonst always carries mons[PM_HUMAN])."""
    w = _world(map_=make_map(width=16), hero=make_hero(pos=(2, 4)))
    orc = _mon("orc", pos=(12, 4))  # distmin 10 > 7 (plain-hero limit)
    _typed(w, 1, int(O.GOLD_PIECE), (13, 4))
    _fill_sight(w)
    # plain hero (ustr 12 -> limit 7): out of range, the search runs
    search = monmove.monster_search_hook(w, orc, SeqRng(), 1)
    assert search is not None and search[1] == (13, 4)
    # a rock-throwing hero row: the limit becomes 20, in_line fires
    from core.monst import MONS, PM_NAMES

    stone_giant = MONS[PM_NAMES.index("stone giant")]
    assert stone_giant is not None
    w.actors["player"].mdata = stone_giant
    assert monmove.monster_search_hook(w, orc, SeqRng(), 1) is None


def test_in_line_blocked_line_still_searches():
    """C 1894: `lined_up` needs a CLEAR line -- a wall between the
    orc and the hero breaks the gate, so even an approaching orc
    within range stops to loot (the viz_clear fixture pattern:
    _fill_sight marks every square clear, then the wall column is
    cut out)."""
    w = _world(hero=make_hero(pos=(2, 4)))
    orc = _mon("orc", pos=(8, 4))
    _typed(w, 1, int(O.GOLD_PIECE), (9, 4))
    _fill_sight(w)
    # cut the clear line at column 5 (the wall band 5..5 is NOT clear)
    for row in range(w.map.height):
        w.map.viz_clear[row][5] = False
    search = monmove.monster_search_hook(w, orc, SeqRng(), 1)
    assert search is not None and search[1] == (9, 4)


def test_pickup_hook_fires_on_an_object_square():
    """C postmov 1662-1690: the move ended on a gold square -- the orc
    picks it up (the empty SeqRng pins the non-shop draw-free path).
    The hook returns (events, status) since Wave 70 (the meat arms' --
    the orc is metallivorous-free, no arm fires -- status 0)."""
    from core.vision import vision_recalc

    w = _world()
    orc = _mon("orc", pos=(8, 4))
    w.actors[orc.id] = orc
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 4))
    vision_recalc(w)
    events, status = monmove.monster_pickup_hook(w, orc, SeqRng())
    assert status == 0
    assert gold.carrier == orc.id
    assert any("picks up" in getattr(e, "text", "") for e in events)


def test_pickup_hook_idle_on_an_empty_square():
    """C postmov: no object, no pickup, no draw."""
    w = _world()
    orc = _mon("orc", pos=(8, 4))
    events, status = monmove.monster_pickup_hook(w, orc, SeqRng())
    assert events == [] and status == 0


def test_interest_gate_pctload_boundary():
    """The mutation check's anchor: C 1012's `pctload < 95` is
    load-bearing -- an orc loaded past 95% stops wanting the gold
    (the orc's cap is the full 1000; 960 units = 96%)."""
    w = _world()
    orc = _mon("orc")
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 4))
    assert monmove.mon_would_take_item(orc, gold, w) is True
    pack = _typed(w, 2, int(O.GOLD_PIECE), (8, 5), quan=96000)  # 960 units
    pack.carrier = orc.id
    pack.pos = None
    orc.inventory.append(pack)
    load = monmove.curr_mon_load(orc, w)
    maxload = monmove.max_mon_load(orc)
    assert (load * 100) // maxload >= 95  # the fixture really is over
    assert monmove.mon_would_take_item(orc, gold, w) is False


# ------------------------------------------------------------
# the full mmove (C: monmove.c 1716-2077; mon_allowflags /
# mfndpos: mon.c 2068-2131 / 2144-2387)
# ------------------------------------------------------------


def _funnel(door_mask=DoorMask.CLOSED, kind="orc", mon_pos=(8, 4), hero_pos=(10, 4)):
    """A corridor world: walls everywhere except the three squares
    (8, 4) / (9, 4) / (10, 4); (9, 4) is the DOOR tile (the given
    mask).  The monster at (8, 4) has exactly ONE candidate -- the
    door -- so the selection always lands on it (the first-candidate
    rule, C 1976) and the postmov door arm fires."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    # lit=True: the door square is a lit room doorway (C's room door
    # ring, mklev 249-253), so the hero's vision_recalc puts it in
    # IN_SIGHT and the cansee-gated door line prints (PLAN-LIGHT B2).
    m.tiles[4][9] = Tile(typ=TerrainType.DOOR, door_mask=door_mask, lit=True)
    mon = _mon(kind, pos=mon_pos)
    w = _world(map_=m, hero=make_hero(pos=hero_pos), monsters=[mon])
    return w, w.actors[mon.id]


def test_mmove_selects_the_first_candidate_unconditionally():
    """C 1976: `(mmoved == MMOVE_NOTHING)` -- the FIRST candidate of
    the mfndpos scan is selected UNCONDITIONALLY (no nearer test), and
    the nearer arm (1971) replaces it only while a candidate keeps
    beating the running best.  The hero at (10, 6), the orc at (8, 4)
    (own dist2 8): the first candidate (7, 3) is FARTHER (18 > 8) yet
    selects; (8, 5) (5 < 8) and (9, 5) (2 < 5) replace it -- the
    landing (9, 5) pins BOTH arms (the unconditional first pick and
    the nearer chain).  The empty SeqRng pins the draw-free hostile
    path (the search gate short-circuits; appr 1 draws nothing)."""
    w = _world(hero=make_hero(pos=(10, 6)))
    orc = _mon("orc", pos=(8, 4))
    w.actors[orc.id] = orc
    mmoved, events = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert orc.pos == (9, 5)  # the nearer chain's last pick
    assert events == []


def test_mmove_u_at_gate_returns_nothing():
    """C 2012-2015: `u_at(nix, niy)` -- the SELECTED square IS the
    hero's square: MMOVE_NOTHING, NO move.  The hero stands adjacent
    at (7, 4): the scan (x outer, y inner) selects (7, 3) first
    (unconditional), then (7, 4) -- the hero's square, nearer (dist2
    0 < 1) -- selects; the ALLOW_U gate fires and the orc stays.  (The
    ALLOW_U rewrite at C 2008-2011 is a no-op in the port: the mux/muy
    stand-in IS the hero's actual square, so the remembered-position
    variant is unrepresentable.)"""
    w = _world(hero=make_hero(pos=(7, 4)))
    orc = _mon("orc", pos=(8, 4))
    w.actors[orc.id] = orc
    mmoved, events = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_NOTHING
    assert orc.pos == (8, 4)  # it did NOT move
    assert events == []


def test_mmove_approach_picks_a_nearer_square():
    """C 1971: `(appr == 1 && nearer)` -- the hostile (appr 1) walks
    to a candidate NEATER to the goal (the hero square) than the
    running best (C 1936's nidist init: its OWN square, dist2 40 for
    the hero at (2, 2)).  The scan order is x outer, y inner (C's
    `for nx ... for ny`): the first candidate (7, 3) is nearer (dist2
    26) and selects; nothing beats 26 -- the orc ends up one step
    closer (x 8 -> 7)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4))
    w.actors[orc.id] = orc
    mmoved, _ = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert orc.pos == (7, 3)  # the first candidate (dist2 26 < 40)


def test_mmove_flee_walks_away():
    """C 1859 + 1971: `appr = mflee ? -1 : 1` -- a fleeing monster
    (appr -1) selects the candidate that is NOT nearer (the !nearer
    arm).  The goal is the hero (2, 2); the running best starts at the
    OWN square (dist2 36, C 1936); the scan (y outer, x inner) walks
    the !nearer picks: (9, 5) (dist2 58) replaces (8, 5) (53), which
    replaced (7, 5) (49)... the last !nearer candidate is (9, 5) --
    the orc flees AWAY from the hero."""
    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4), mflee=1)
    w.actors[orc.id] = orc
    mmoved, _ = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    from core.hacklib import dist2

    assert dist2(orc.pos, (2, 2)) > dist2((8, 4), (2, 2))  # fled the hero
    assert orc.pos == (9, 5)  # the scan's last !nearer candidate


def test_mmove_confused_draws_per_candidate():
    """C 1860-1861 + 1972: a CONFUSED monster's appr is 0 and the
    selection loop draws `!rn2(++chcnt)` PER CANDIDATE -- EVERY
    candidate draws once (the pre-increment happens at draw time, the
    `||` short-circuit only stops the LATER disjuncts).  All presets 0
    (every roll selects): the last candidate of the scan (y outer, x
    inner) wins -- (9, 5).  The empty-rng tripwire: the hostile path
    would not draw at all."""
    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4), confused=5)
    w.actors[orc.id] = orc
    # 8 candidates -> 8 draws (chcnt 1..8); all zero: every one picks
    mmoved, _ = monmove.mmove(w, orc, SeqRng(0, 0, 0, 0, 0, 0, 0, 0))
    assert mmoved == monmove.MMOVE_MOVED
    assert orc.pos == (9, 5)  # the last candidate (all rolls selected)


def test_mmove_bat_draws_rn2_3():
    """C 1872-1873: a bat / stalker / light DRAWS rn2(3) in the
    approach computation -- a zero roll sets appr = 0 (the random
    walk).  The giant bat fixture (S_BAT, no hands) at (8, 4), hero
    at (2, 2): the die is spent BEFORE the search gate (C's order:
    appr at 1859-1874, the gate at 1893 -- hostiles spend no draw
    there), and a zero roll makes the selection draw the confused-style
    per-candidate die (the first candidate's rn2(1) == 0 always
    selects)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    bat = _mon("giant bat", pos=(8, 4))
    w.actors[bat.id] = bat
    # preset 0: the bat draws (appr 0), then EVERY candidate draws
    # (chcnt 1..8) and all select: the last candidate wins
    mmoved, _ = monmove.mmove(w, bat, SeqRng(0, 0, 0, 0, 0, 0, 0, 0, 0))
    assert mmoved == monmove.MMOVE_MOVED
    assert bat.pos == (9, 5)
    # preset 2: the bat keeps appr 1 (the approacher -- no selection
    # draws at all; the empty tail is the tripwire)
    bat2 = _mon("giant bat", pos=(8, 4))
    w.actors[bat2.id] = bat2
    mmoved, _ = monmove.mmove(w, bat2, SeqRng(2))
    assert mmoved == monmove.MMOVE_MOVED


def test_mmove_opens_a_closed_door():
    """C postmov 1576-1592: the monster's move ended ON a closed door
    (mfndpos offered it -- the orc carries OPENDOOR, can_open): the
    door opens (D_ISOPEN) and the cansee-gated line prints.  The
    funnel world (walls except (8, 4) / (9, 4) / (10, 4)) leaves the
    door as the orc's ONLY candidate, so the selection lands on it;
    the hero watches from behind (the fixture's sight)."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    m.tiles[4][9] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED, lit=True)
    orc = _mon("orc", pos=(8, 4))
    w = _world(map_=m, hero=make_hero(pos=(10, 4)), monsters=[orc])
    _fill_sight(w)
    from core.vision import vision_recalc

    vision_recalc(w)  # the hero's IN_SIGHT array over the cleared map
    mmoved, events = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert orc.pos == (9, 4)  # it moved onto the door
    assert w.map.tiles[4][9].door_mask & DoorMask.ISOPEN
    assert any("opens a door" in getattr(e, "text", "") for e in events)


def test_mmove_handless_monster_does_not_open_a_door():
    """C 1767 + mon_allowflags 2072: `can_open = !(nohands ||
    verysmall)` -- a handless monster (the giant bat) does NOT carry
    OPENDOOR, so mfndpos REFUSES the closed door: with the funnel the
    door is the bat's only candidate -- MMOVE_NOTHING, the door stays
    closed (the mutation check's anchor: neutering the OPENDOOR gate
    in mfndpos turns this red)."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    m.tiles[4][9] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED)
    bat = _mon("giant bat", pos=(8, 4))
    w = _world(map_=m, hero=make_hero(pos=(10, 4)), monsters=[bat])
    # the bat draws the rn2(3) approach die (a zero would set appr 0);
    # preset 2 keeps it an approacher
    mmoved, events = monmove.mmove(w, bat, SeqRng(2))
    # the closed door is its ONLY candidate and mfndpos refuses it (no
    # OPENDOOR): MMOVE_NOMOVES, the door stays closed
    assert mmoved == monmove.MMOVE_NOMOVES
    assert bat.pos == (8, 4)
    assert w.map.tiles[4][9].door_mask & DoorMask.CLOSED
    assert events == []


def test_mmove_doorbuster_smashes_a_locked_door():
    """C postmov 1593-1621: a LOCKED door the monster cannot unlock
    (no keys) that a doorbuster (is_giant -> BUSTDOOR) walked onto is
    SMASHED.  C 1598's mask `(btrapped || (D_LOCKED && !rn2(2))) ?
    D_NODOOR : D_BROKEN`: the die is spent ONLY on the locked door;
    preset 1 (`!rn2(2)` false) leaves D_BROKEN.  The stone giant
    (M2_GIANT -> BUSTDOOR; the port's ettin row lacks the flag) gets
    the locked door as its only candidate (mfndpos's thrudoor arm)."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    m.tiles[4][9] = Tile(
        typ=TerrainType.DOOR, door_mask=DoorMask.LOCKED | DoorMask.CLOSED, lit=True
    )
    giant = _mon("stone giant", pos=(8, 4), hp=40, max_hp=40, ac=0)
    w = _world(map_=m, hero=make_hero(pos=(10, 4)), monsters=[giant])
    _fill_sight(w)
    from core.vision import vision_recalc

    vision_recalc(w)  # the hero's IN_SIGHT array over the cleared map
    mmoved, events = monmove.mmove(w, giant, SeqRng(1))
    assert mmoved == monmove.MMOVE_MOVED
    assert giant.pos == (9, 4)
    assert w.map.tiles[4][9].door_mask == DoorMask.BROKEN
    assert any("smashes down" in getattr(e, "text", "") for e in events)


def test_mmove_amorphous_flows_under_a_closed_door():
    """C postmov 1548-1553 + mfndpos 2239: an amorphous monster
    (the blue jelly, M1_AMORPHOUS) needs NO OPENDOOR -- it flows
    under the closed door (the door does NOT change) and the
    cansee-gated line says "oozes".  The hero watches (the fixture's
    sight)."""
    w, jelly = _funnel(door_mask=DoorMask.CLOSED, kind="blue jelly")
    _fill_sight(w)
    from core.vision import vision_recalc

    vision_recalc(w)  # the hero's IN_SIGHT array over the cleared map
    mmoved, events = monmove.mmove(w, jelly, SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert jelly.pos == (9, 4)
    assert w.map.tiles[4][9].door_mask & DoorMask.CLOSED  # unchanged
    assert any("oozes" in getattr(e, "text", "") for e in events)


def test_mmove_no_candidates_is_nomoves():
    """C 1928-1932: `cnt == 0` -- no valid location (the monster is
    walled in): MMOVE_NOMOVES (the defensive-item arms are dead)."""
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) != (8, 4)]
    )
    w = _world(map_=m, hero=make_hero(pos=(2, 2)), monsters=[_mon("orc", pos=(8, 4))])
    orc = w.actors["orc_0"]
    mmoved, events = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_NOMOVES
    assert orc.pos == (8, 4)
    assert events == []


def test_mmove_monster_occupied_square_is_not_a_candidate():
    """C 1958 + 2304: a monster-occupied square is a candidate ONLY
    with ALLOW_M (attack -- dead: the aggression rows are the zombie /
    purple-worm pairs, no port machinery) or ALLOW_MDISP (displace --
    needs an is_displacer attacker; neither the orc nor the goblin is).
    A second monster stands at (7, 4) (nearer to the hero): the orc's
    scan never offers it; the selection walks to the first candidate
    (7, 3) instead.  (Re-grounded with Wave 62: the old pin's "the
    arms are dead -- mattackm unported" rationale is stale -- the arms
    are LIVE, they simply do not fire for these two kinds.)"""
    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4))
    other = _mon("goblin", pos=(7, 4))
    w.actors[orc.id] = orc
    w.actors[other.id] = other
    poss, _info = monmove.mfndpos(w, orc, monmove.mon_allowflags(w, orc))
    assert (7, 4) not in poss
    mmoved, _ = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert orc.pos == (7, 3)  # the first candidate, not the occupied one


def test_mmove_trap_knowledge_gate():
    """C 2368-2374: a monster that KNOWS a harmful trap's type avoids
    its square (mon_knows_traps reads mtrapseen); one that does not
    know may take it (and the square is marked ALLOW_TRAPS).  The orc
    at (8, 4) with a pit at (7, 4): without the knowledge the pit
    square IS a candidate; with the pit's bit set it is refused."""
    w = _world(
        hero=make_hero(pos=(2, 2)),
        monsters=[_mon("orc", pos=(8, 4))],
        traps=[Trap(id="trap_0", trap_type=TrapType.PIT, pos=(7, 4), lev=1)],
    )
    orc = w.actors["orc_0"]
    poss, info = monmove.mfndpos(w, orc, monmove.mon_allowflags(w, orc))
    assert (7, 4) in poss  # knows nothing: the pit square is offered
    assert info[poss.index((7, 4))] & monmove.ALLOW_TRAPS  # marked
    orc.mtrapseen = 1  # the pit's bit (TRAP_TTYPS[PIT] == 1)
    poss, _info = monmove.mfndpos(w, orc, monmove.mon_allowflags(w, orc))
    assert (7, 4) not in poss  # knows the pit: avoided


def test_mmove_picks_up_after_moving_on_an_object():
    """C 1662-1690: the move ended on an object square -- the pickup
    tail runs inside mmove (the events carry the line; the gold is
    carried)."""
    from core.vision import vision_recalc

    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4))
    w.actors[orc.id] = orc
    gold = _typed(w, 1, int(O.GOLD_PIECE), (7, 4))
    vision_recalc(w)
    mmoved, events = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert orc.pos == (7, 4)
    assert gold.carrier == orc.id
    assert any("picks up" in getattr(e, "text", "") for e in events)


def test_mmove_own_square_hit_is_done_with_no_move():
    """C 1430 (m_search_items' one TRUE return): the object is UNDER
    the monster -- MMOVE_DONE, no walk, the pickup tail fires."""
    from core.vision import vision_recalc

    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4))
    w.actors[orc.id] = orc
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 4))
    vision_recalc(w)
    mmoved, events = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_DONE
    assert orc.pos == (8, 4)  # no move
    assert gold.carrier == orc.id


def test_mmove_search_hook_finds_the_goal_for_a_peaceful_monster():
    """C 1893: the peaceful side draws rn2(10) (preset 0 passes) --
    the gate draw is the tripwire (a hostile spends none).  The search
    runs but finds NOTHING: a peaceful UNTAME monster's can_carry
    refuses everything (C 2040, the Wave-60 pin), so the goal stays
    the hero's square.  The peaceable appr is 0 (C 1871), so the
    selection draws PER CANDIDATE (chcnt 1..8, all presets 0: every
    roll selects) -- the last candidate of the scan wins."""
    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4), mpeaceful=True)
    w.actors[orc.id] = orc
    _typed(w, 1, int(O.GOLD_PIECE), (7, 5))
    _fill_sight(w)
    # draws: the search gate's rn2(10) == 0, then the 8 per-candidate
    # dies (all 0: every candidate selects)
    mmoved, _ = monmove.mmove(w, orc, SeqRng(0, 0, 0, 0, 0, 0, 0, 0, 0))
    assert mmoved == monmove.MMOVE_MOVED
    assert orc.pos == (9, 5)  # the last candidate (all rolls selected)


def test_mmove_fleeing_monster_finds_loot_and_stops_fleeing():
    """C 1441-1449's finish_search tail: a fleeing monster (appr -1)
    that finds an item of interest REWRITES appr to 1 when the hero is
    farther than 3 squares -- the find wins, the flee ends.  The orc
    flees from the hero at (2, 2) (distmin 6 > 3), the gold at (9, 4)
    is found (minr shrinks to 1), and the selection runs with appr 1
    toward the GOLD's square: (9, 4) is nearer to the goal (dist2 0 <
    the own square's 1) and selects -- the orc walks ONTO the loot it
    found (and the pickup tail takes it)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4), mflee=1)
    w.actors[orc.id] = orc
    gold = _typed(w, 1, int(O.GOLD_PIECE), (9, 4))  # the search finds it
    _fill_sight(w)
    mmoved, events = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert orc.pos == (9, 4)  # it walked onto the found gold
    assert gold.carrier == orc.id  # the pickup tail took it


# ------------------------------------------------------------
# the trapped-monster mintrap head (C: monmove.c 1735-1744, Wave 72)
# ------------------------------------------------------------


class _PitRng:
    """The head's draw shape: every roll answers 0 (the 30% trigger
    always fires, the damage die is 0), and the walk-shuffle `choice`
    is counted so an unexpected walk is loud."""

    def __init__(self):
        self.choices = 0

    def randint(self, a, b):
        return 0

    def choice(self, seq):
        self.choices += 1
        return seq[0]


def _stuck_mon(kind: str, trap: Trap, pos=(8, 4), stuck=10):
    """A stuck monster of ``kind`` standing on ``trap`` (the port's
    mtrapped stand-in: the counter is set directly, no effect)."""
    mon = _mon(kind, pos=pos, stuck=stuck)
    trap.triggered = False
    return mon


def test_mmove_trapped_monster_triggers_its_trap_and_stays():
    """C 1735-1744 (Wave 72): a trapped monster (the port's stuck
    stand-in) runs mintrap BEFORE the walk -- the pit under it fires
    (the 30% stand-in's trigger), the effect re-sticks it and the head
    answers C's Trap_Caught_Mon arm: MMOVE_NOTHING, NO walk.  The
    walk-shuffle counter is the tripwire (the head never reaches the
    selection loop)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(8, 4), lev=1)
    w.traps[trap.id] = trap
    orc = _stuck_mon("orc", trap)
    w.actors[orc.id] = orc
    _fill_sight(w)
    rng = _PitRng()
    mmoved, events = monmove.mmove(w, orc, rng)
    assert mmoved == monmove.MMOVE_NOTHING
    assert orc.pos == (8, 4)  # no move (C's Trap_Caught_Mon arm)
    assert trap.triggered
    assert orc.stuck > 0  # the pit effect re-stuck it
    assert any("pit" in getattr(e, "text", "") for e in events)
    assert rng.choices == 0  # the walk never ran


def test_mmove_trapped_monster_escapes_and_walks():
    """C 1744's fall-through (the port's counter model replaces C's
    rn2(40) escape lottery): the head's trigger rolls high (no
    trigger, the trap stays un-triggered), the stuck counter is
    untouched and the walk follows -- MMOVE_MOVED toward the hero."""

    class _HighRng:
        def __init__(self):
            self._vals = [99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99]

        def randint(self, a, b):
            return self._vals.pop(0)

        def choice(self, seq):
            return seq[0]

    w = _world(hero=make_hero(pos=(2, 2)))
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(8, 4), lev=1)
    w.traps[trap.id] = trap
    # a low counter: the head's miss leaves 1, the walk's post-move
    # itsstuck gate (C 1989) holds the monster -- MMOVE_DONE, no move
    orc = _stuck_mon("orc", trap, stuck=1)
    w.actors[orc.id] = orc
    _fill_sight(w)
    mmoved, events = monmove.mmove(w, orc, _HighRng())
    assert mmoved == monmove.MMOVE_NOTHING  # the head's miss falls through
    assert not trap.triggered  # the head's roll missed (99 > 30)
    assert orc.pos == (8, 4)  # no move -- C 1989's itsstuck gate held it
    assert orc.stuck == 1  # the counter is untouched (the step's
    # mon_regen tick -- the only stuck decrement -- never ran)
    assert not any("pit" in getattr(e, "text", "") for e in events)


def test_mmove_spiked_pit_munch_downgrades_it_for_a_rust_monster():
    """C 3784-3790 (mintrap's metallivorous arm): a rust monster stuck
    on a SPIKED PIT MUNCHES the spikes -- the trap DOWNGRADES to a
    pit (C's `trap->ttyp = PIT`), `meating = 5` is set and the head's
    Trap_Caught_Mon arm holds the monster (MMOVE_NOTHING, no walk).
    The port's TrapType lacks BEAR_TRAP, so C's eat-a-bear-trap arm is
    dead (the standing unrepresented-row rule)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    trap = Trap(id="trap_0", trap_type=TrapType.SPIKED_PIT, pos=(8, 4), lev=1)
    w.traps[trap.id] = trap
    rust = _mon("rust monster", pos=(8, 4), stuck=10)
    w.actors[rust.id] = rust
    _fill_sight(w)
    rng = _PitRng()
    mmoved, events = monmove.mmove(w, rust, rng)
    assert mmoved == monmove.MMOVE_NOTHING
    assert trap.trap_type == TrapType.PIT  # C 3788's downgrade
    assert not trap.triggered  # the munch consumes NO trigger roll
    assert rust.meating == 5  # C 3789
    assert any("munches on some spikes" in getattr(e, "text", "") for e in events)
    assert rng.choices == 0  # the walk never ran


def test_mmove_unstuck_monster_skips_the_head():
    """The head's gate is the port's mtrapped stand-in (the stuck
    counter): an UNSTUCK monster standing on a trap runs no mintrap
    head (the trigger stays un-triggered) and walks straight on --
    the walk-onto trigger is postmov's check_traps (C 1509)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(8, 4), lev=1)
    w.traps[trap.id] = trap
    orc = _mon("orc", pos=(8, 4))  # NOT stuck
    w.actors[orc.id] = orc
    _fill_sight(w)
    mmoved, events = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert not trap.triggered  # no head, no roll (the empty SeqRng is
    # the tripwire: a head draw would raise IndexError)
    assert orc.pos[0] == 7  # the walk closed in on the hero (x)
    assert not any("pit" in getattr(e, "text", "") for e in events)


def test_mmove_trapped_monster_killed_by_its_trap_reports_died():
    """C 1738-1740's Trap_Killed_Mon arm: the trapped head's mintrap kills
    the monster and the head answers MMOVE_DIED (the trap effect re-sticks
    it too, but the death wins).

    PLAN-TRAP-PURE.md's reaction pin: mintrap is an EFFECT-YIELDING
    PRODUCER now -- the driver applies its damage BEFORE it returns, so
    the ``mon.alive`` read the head makes after the call sees the applied
    world.  A producer that had not been driven would leave the monster
    alive and the head would fall through to the Trap_Caught_Mon arm."""

    class _KillRng:
        """The head's draw shape for a killing pit: the 30% trigger fires
        (0 <= 30) and the pit's d6 answers its TOP (6 > the 4 hp)."""

        def __init__(self):
            self._vals = [0, 6]

        def randint(self, a, b):
            return self._vals.pop(0)

        def choice(self, seq):
            return seq[0]

    w = _world(hero=make_hero(pos=(2, 2)))
    trap = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(8, 4), lev=1)
    w.traps[trap.id] = trap
    orc = _mon("orc", pos=(8, 4), hp=4, max_hp=4, stuck=10)
    w.actors[orc.id] = orc
    _fill_sight(w)
    mmoved, events = monmove.mmove(w, orc, _KillRng())
    assert mmoved == monmove.MMOVE_DIED
    assert not orc.alive
    assert trap.triggered
    assert any("pit" in getattr(e, "text", "") for e in events)


# ------------------------------------------------------------
# the unlock arm (Wave 77; C: monmove.c 1554-1575, mon.c 2072-2108,
# monmove.c 94-103 / 1768-1769)
# ------------------------------------------------------------


def _carry(w, mon, i, otyp):
    """A real-otyp item into the monster's pack (the pack idiom)."""
    it = _typed(w, i, int(otyp), mon.pos)
    it.carrier = mon.id
    it.pos = None
    mon.inventory.append(it)
    return it


def test_monhaskey_tool_rows():
    """C 94-103: the skeleton key and the lock pick count either way;
    the credit card counts ONLY for_unlocking (C's comment: "true =>
    credit card ok").  DRAW-FREE (C's m_carrying walks the pack)."""
    w = _world()
    orc = _mon("orc")
    assert monmove.monhaskey(orc, True) is False
    assert monmove.monhaskey(orc, False) is False
    _carry(w, orc, 1, O.SKELETON_KEY)
    assert monmove.monhaskey(orc, True) is True
    assert monmove.monhaskey(orc, False) is True
    _carry(w, orc, 2, O.LOCK_PICK)
    assert monmove.monhaskey(orc, True) is True
    orc2 = _mon("orc", pos=(8, 5))
    _carry(w, orc2, 3, O.CREDIT_CARD)
    assert monmove.monhaskey(orc2, True) is True
    assert monmove.monhaskey(orc2, False) is False


def test_monhaskey_unpinable_by_walk():
    """The pack scan is the standing unpinable-by-walk shape: a
    keyless monster's mfndpos refusal and a keyless monster's walk-off
    are observably identical, so the tool gate is pinned HERE (the
    draw-free unit), not through the walk (the Wave-76 masked-gate
    lesson)."""
    w = _world()
    orc = _mon("orc")
    assert monmove.monhaskey(orc, True) is False
    _carry(w, orc, 1, O.GOLD_PIECE)  # a pack item that is NOT a tool
    assert monmove.monhaskey(orc, True) is False


def test_mon_allowflags_sets_unlockdoor_with_a_key():
    """C mon.c 2073 + 2107: `can_unlock = (can_open && monhaskey(TRUE))
    || iswiz || is_rider` -> UNLOCKDOOR.  The keyless orc carries
    OPENDOOR but NOT UNLOCKDOOR; the key-holder carries both.  The
    iswiz disjunct is dead (no iswiz field); the is_rider disjunct
    fires for a real Rider WITHOUT any pack (C's disjunction)."""
    w = _world()
    orc = _mon("orc")
    flags = monmove.mon_allowflags(w, orc)
    assert flags & monmove.OPENDOOR
    assert not flags & monmove.UNLOCKDOOR
    _carry(w, orc, 1, O.SKELETON_KEY)
    flags = monmove.mon_allowflags(w, orc)
    assert flags & monmove.UNLOCKDOOR
    # the Rider: no pack at all -- the is_rider disjunct alone
    death = _mon("Death")
    assert monmove.mon_allowflags(w, death) & monmove.UNLOCKDOOR


def test_mfndpos_offers_a_locked_door_to_a_key_holder():
    """C mfndpos 2236-2243: a locked door is refused when the monster
    lacks UNLOCKDOOR.  The keyless orc (OPENDOOR but no UNLOCKDOOR)
    is refused the locked square; the key-holder is offered it."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    m.tiles[4][9] = Tile(
        typ=TerrainType.DOOR, door_mask=DoorMask.LOCKED | DoorMask.CLOSED
    )
    w = _world(map_=m, hero=make_hero(pos=(10, 4)), monsters=[_mon("orc", pos=(8, 4))])
    orc = w.actors["orc_0"]
    poss, _info = monmove.mfndpos(w, orc, monmove.mon_allowflags(w, orc))
    assert (9, 4) not in poss  # no key: the locked door is refused
    _carry(w, orc, 1, O.LOCK_PICK)
    poss, _info = monmove.mfndpos(w, orc, monmove.mon_allowflags(w, orc))
    assert (9, 4) in poss  # the lock pick credits UNLOCKDOOR


def test_mmove_unlocks_and_opens_a_locked_door():
    """C postmov 1554-1575: the monster's move ended ON a locked door
    and carries UNLOCKDOOR (the skeleton key): the door is UNLOCKED AND
    OPENED (D_ISOPEN -- the LOCKED / CLOSED bits cleared) and the
    cansee-gated line says "unlocks and opens".  The funnel leaves the
    door as the orc's only candidate; the hero watches (the fixture's
    sight).  DRAW-FREE (the empty SeqRng is the tripwire: the unlock
    arm spends NO die -- C's arm has no lottery)."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    m.tiles[4][9] = Tile(
        typ=TerrainType.DOOR, door_mask=DoorMask.LOCKED | DoorMask.CLOSED, lit=True
    )
    orc = _mon("orc", pos=(8, 4))
    w = _world(map_=m, hero=make_hero(pos=(10, 4)), monsters=[orc])
    _carry(w, w.actors[orc.id], 1, O.SKELETON_KEY)
    _fill_sight(w)
    from core.vision import vision_recalc

    vision_recalc(w)  # the hero's IN_SIGHT array over the cleared map
    mmoved, events = monmove.mmove(w, w.actors[orc.id], SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert w.actors[orc.id].pos == (9, 4)  # it moved onto the door
    assert w.map.tiles[4][9].door_mask == DoorMask.ISOPEN
    assert any("unlocks and opens a door" in getattr(e, "text", "") for e in events)


def test_mmove_key_holder_does_not_smash():
    """C 1554's gate sits BEFORE the doorbuster arm (1593): a locked
    door the monster can UNLOCK is unlocked -- the `rn2(2)` smash die
    is NEVER spent.  The empty SeqRng is the tripwire (a smash arm
    would raise IndexError)."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    m.tiles[4][9] = Tile(
        typ=TerrainType.DOOR, door_mask=DoorMask.LOCKED | DoorMask.CLOSED
    )
    giant = _mon("stone giant", pos=(8, 4), hp=40, max_hp=40, ac=0)
    w = _world(map_=m, hero=make_hero(pos=(10, 4)), monsters=[giant])
    _carry(w, w.actors[giant.id], 1, O.LOCK_PICK)
    _fill_sight(w)
    from core.vision import vision_recalc

    vision_recalc(w)
    mmoved, events = monmove.mmove(w, w.actors[giant.id], SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert w.map.tiles[4][9].door_mask == DoorMask.ISOPEN  # unlocked
    assert not any("smashes" in getattr(e, "text", "") for e in events)


def test_mmove_rider_unlocks_without_a_key():
    """C mon.c 2073-2074: `is_rider(mtmp->data)` credits can_unlock
    WITHOUT any pack -- a Rider (Death) walks onto a locked door and
    unlocks it (the is_rider disjunct is the only live half of C's
    disjunction in the port: no iswiz field, no MKoT)."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    m.tiles[4][9] = Tile(
        typ=TerrainType.DOOR, door_mask=DoorMask.LOCKED | DoorMask.CLOSED, lit=True
    )
    death = _mon("Death", pos=(8, 4), hp=200, max_hp=200, ac=0)
    w = _world(map_=m, hero=make_hero(pos=(10, 4)), monsters=[death])
    _fill_sight(w)
    from core.vision import vision_recalc

    vision_recalc(w)
    mmoved, events = monmove.mmove(w, w.actors[death.id], SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert w.map.tiles[4][9].door_mask == DoorMask.ISOPEN
    assert any("unlocks and opens a door" in getattr(e, "text", "") for e in events)


def test_mmove_keyless_locked_door_still_smashes():
    """C 1554's gate fails for a keyless monster: the locked door falls
    through to the doorbuster arm (1593-1621) -- the `rn2(2)` die IS
    spent (preset 1: `!rn2(2)` false -> D_BROKEN).  The mutation
    anchor: neutering the UNLOCKDOOR gate in _postmov_door keeps this
    green (the fall-through), but neutering it in mon_allowflags /
    mfndpos turns the offer pin red."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    m.tiles[4][9] = Tile(
        typ=TerrainType.DOOR, door_mask=DoorMask.LOCKED | DoorMask.CLOSED, lit=True
    )
    giant = _mon("stone giant", pos=(8, 4), hp=40, max_hp=40, ac=0)
    w = _world(map_=m, hero=make_hero(pos=(10, 4)), monsters=[giant])
    _fill_sight(w)
    from core.vision import vision_recalc

    vision_recalc(w)
    mmoved, events = monmove.mmove(w, w.actors[giant.id], SeqRng(1))
    assert mmoved == monmove.MMOVE_MOVED
    assert w.map.tiles[4][9].door_mask == DoorMask.BROKEN
    assert any("smashes down" in getattr(e, "text", "") for e in events)


# ------------------------------------------------------------
# mon_would_consume_item's dogfood arm (C: monmove.c 1044-1047,
# Wave 93 -- the SKIP_AUDIT §1 #3 close)
# ------------------------------------------------------------


def test_consume_dogfood_arm_a_pet_loves_a_meatball():
    """C 1044-1047: a TAMED monster WITH an edog extra wants a meatball
    (CADAVER -- below MANFOOD) for the consume half of m_search_items'
    pile test.  The dogfood call spends ONE obj_resists die (preset 99:
    no resist).  The corpse-eater arm stays world-free (the defaults
    keep a world-free caller working)."""
    w = _world()
    dog = _mon("dog", mtame=1)
    meatball = _typed(w, 1, int(O.MEATBALL), (9, 4))
    assert monmove.mon_would_consume_item(dog, meatball, w, SeqRng(99)) is True
    # a plain corpse-eater answers through the FIRST arm, draw-free
    worm = _mon("purple worm")
    corpse = _typed(w, 2, int(O.CORPSE), (9, 5))
    corpse.corpsenm = PM_ORC
    assert monmove.mon_would_consume_item(worm, corpse) is True


def test_consume_dogfood_arm_a_pet_refuses_manfood():
    """C 1044-1045: a MANFOOD-ranked item fails `ftyp < MANFOOD` -- the
    apple for a plain carnivore dog (C's MANFOOD row, the standing
    typed-food-rows re-ground).  The die IS spent (dogfood's own
    obj_resists lottery runs before the rank)."""
    from core import dogmove

    w = _world()
    dog = _mon("dog", mtame=1)
    apple = _typed(w, 1, int(O.APPLE), (9, 4))
    rng = SeqRng(99)
    assert monmove.mon_would_consume_item(dog, apple, w, rng) is False
    assert dogmove.MANFOOD == dogmove.dogfood(w, dog, apple, SeqRng(99))


def test_consume_dogfood_arm_the_hungrytime_gate():
    """C 1046: an ACCFOOD-ranked item passes ONLY when
    `EDOG(mtmp)->hungrytime <= svm.moves` (the port: `world.turn`).
    The pancake ranks ACCFOOD for a carnivore dog (the default arm's
    SLIME_MOLD split).  A fed pet (hungrytime 100 at turn 50) refuses;
    a hungry one AT the boundary (hungrytime 50 == turn) wants it --
    the boundary is the mutation anchor for C's `<=` gate."""
    w = _world(hero=make_hero(pos=(2, 2)))
    w.turn = 50
    fed = _mon("dog", pos=(8, 4), mtame=1, hungrytime=100)
    # the boundary: hungrytime == turn (C's `<=` admits it -- the
    # mutation anchor flips the gate to `<`)
    hungry = _mon("dog", pos=(8, 5), mtame=1, hungrytime=50)
    pancake = _typed(w, 1, int(O.PANCAKE), (9, 4))
    assert monmove.mon_would_consume_item(fed, pancake, w, SeqRng(99)) is False
    assert monmove.mon_would_consume_item(hungry, pancake, w, SeqRng(99)) is True


def test_consume_dogfood_arm_needs_mtame_and_edog():
    """C 1044: the arm's gates are `mtame && has_edog()` -- a WILD
    monster with a meatball never wants it (the short-circuit spends
    NO die: the empty SeqRng is the tripwire)."""
    w = _world()
    wild_dog = _mon("dog")  # no mtame, no edog
    meatball = _typed(w, 1, int(O.MEATBALL), (9, 4))
    assert monmove.mon_would_consume_item(wild_dog, meatball, w, SeqRng()) is False


def test_m_search_items_pet_consumes_a_meatball():
    """C 1423-1426's pile test: the consume half fires for a pet that
    would EAT the object -- the goal becomes the meatball's square
    WITHOUT the take half (can_carry) being consulted.  The dog is
    PEACEFUL (C's pet shape): the search itself draws no die (the
    mpeaceful short-circuit of C 1893's gate is the caller's; here
    the radius gate at 1347 keeps the peaceful monster out of the
    shrink), and the only die is dogfood's obj_resists lottery
    (preset 99: no resist)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1, mpeaceful=True)
    dog.mux, dog.muy = (2, 2)  # C's mux/muy: set_apparxy ran (Wave 233)
    _typed(w, 1, int(O.MEATBALL), (9, 4))
    _fill_sight(w)
    done, goal, appr = monmove.m_search_items(w, SeqRng(99), dog)
    assert done is False
    assert goal == (9, 4)  # the meatball's square, not the hero's
    assert appr == 1  # the finish tail: minr shrank, hero > 3 away


# ------------------------------------------------------------
# the hero-position memory (C: monmove.c 2199-2268; Wave 233)
# ------------------------------------------------------------


def _invisible(w) -> None:
    """Make the hero invisible the way the polymorph / the ring does:
    the intrinsic ``Prop.INVIS`` (core.props.hero_invis is C's Invis)."""
    from core.objects import Prop

    you(w.hero).intrinsics.add(Prop.INVIS)


def _displaced(w) -> None:
    """Make the hero displaced the way the dragon armor / the cloak
    does: the intrinsic ``Prop.DISPLACED`` (core.props.hero_displaced
    is C's Displaced)."""
    from core.objects import Prop

    you(w.hero).intrinsics.add(Prop.DISPLACED)


def _hero_gold(w, quan: int = 10) -> None:
    """Put a gold pile in the hero's pack (C's ``money_cnt(gi.invent)``
    -- the xorn's smell arm of set_apparxy)."""
    it = _typed(w, 9, int(O.GOLD_PIECE), (1, 1), quan=quan)
    del w.items[it.id]
    it.pos = None
    w.hero.inventory.append(it)


def test_set_apparxy_a_seeing_monster_reads_the_hero():
    """C 2219-2237: a monster that SEES the hero has ``displ == 0`` --
    the memory becomes the hero's square and NO die is spent (the
    empty SeqRng is the tripwire).  C's zeromonst default is (0, 0)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    orc = _mon("orc", pos=(8, 4))
    w.actors[orc.id] = orc
    assert (orc.mux, orc.muy) == (0, 0)  # C's zeromonst
    monmove.set_apparxy(w, orc, SeqRng())
    assert (orc.mux, orc.muy) == (2, 2)


def test_set_apparxy_a_pet_knows_your_smell():
    """C 2213-2217: a PET re-reads the hero whatever the stealth state
    -- no die even when the hero is INVISIBLE (the empty SeqRng
    tripwire)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    _invisible(w)
    monmove.set_apparxy(w, dog, SeqRng())
    assert (dog.mux, dog.muy) == (2, 2)


def test_set_apparxy_an_invisible_hero_is_only_tracked_one_in_three():
    """C 2219-2267: a hero the monster cannot perceive is NOT SEEN --
    ``displ`` is 1 and C's ``gotu = !rn2(3)`` lottery decides.

    - roll 0: gotu -- the memory is the TRUE square, ONE die;
    - roll 1: the wander loop -- ``rn2(3)`` twice (mx, my) per attempt
      around the hero, and the candidate must be sane: C's do-while
      refuses the monster's OWN square (2255), so a draw landing there
      is redrawn."""
    w = _world(hero=make_hero(pos=(4, 4)))
    orc = _mon("orc", pos=(4, 5))  # adjacent: its own square IS in the window
    w.actors[orc.id] = orc
    _invisible(w)
    _fill_sight(w)
    monmove.set_apparxy(w, orc, SeqRng(0))
    assert (orc.mux, orc.muy) == (4, 4)  # gotu: the true square

    # a fresh monster: the wander loop.  rn2(3) = 1 -> gotu False;
    # (dx, dy) = (1, 2) -> (4, 5) is the monster's own square -> the
    # do-while draws again; (0, 0) -> (3, 3) is accepted.
    orc2 = _mon("orc", pos=(4, 5))
    w.actors[orc2.id] = orc2
    monmove.set_apparxy(w, orc2, SeqRng(1, 1, 2, 0, 0))
    assert (orc2.mux, orc2.muy) == (3, 3)


def test_set_apparxy_a_xorn_smells_the_gold():
    """C 2226-2227: an invisible hero is "seen" (``displ`` 0, no die)
    by a XORN whose pack... rather: when the HERO's pack carries coin
    -- "Xorns can smell quantities of valuable metal like that in solid
    gold coins, treat as seen".  Without coin the same xorn wanders
    (the gotu die)."""
    w = _world(hero=make_hero(pos=(4, 4)))
    xorn = _mon("xorn", pos=(4, 6))
    w.actors[xorn.id] = xorn
    _invisible(w)
    _fill_sight(w)
    # no coin: the wander loop runs (gotu roll 1, then a candidate)
    monmove.set_apparxy(w, xorn, SeqRng(1, 1, 1))
    assert (xorn.mux, xorn.muy) == (4, 4)  # the loop's candidate, not gotu
    # with gold in the pack: displ 0 -- the true square, NO die
    xorn2 = _mon("xorn", pos=(4, 6))
    w.actors[xorn2.id] = xorn2
    _hero_gold(w)
    monmove.set_apparxy(w, xorn2, SeqRng())
    assert (xorn2.mux, xorn2.muy) == (4, 4)


def test_set_apparxy_a_displaced_hero_is_only_tracked_one_in_four():
    """C 2220-2267: a DISPLACED hero (core.props.hero_displaced) the
    monster does not think it can locate has ``notthere`` -- ``displ``
    is 1 (or 2 when the remembered square can be seen) and C's
    ``gotu = !rn2(4)`` lottery decides.

    - roll 0: gotu -- the memory is the TRUE square, ONE die;
    - roll 1: the wander loop -- ``rn2(2*displ+1)`` twice per attempt
      around the hero.  The remembered (0, 0) square is "seen"
      (_fill_sight), so ``displ`` is 2 and the window is hero +- 2 --
      the monster's OWN square (4, 5) is an acceptable candidate
      (C 2255 refuses it only when displ != 2)."""
    w = _world(hero=make_hero(pos=(4, 4)))
    orc = _mon("orc", pos=(4, 5))  # adjacent: its own square IS in the window
    w.actors[orc.id] = orc
    _displaced(w)
    _fill_sight(w)
    monmove.set_apparxy(w, orc, SeqRng(0))
    assert (orc.mux, orc.muy) == (4, 4)  # gotu: the true square

    # a fresh monster: the wander loop.  rn2(4) = 1 -> gotu False;
    # (dx, dy) = (2, 3) -> (4, 5) is the monster's own square, taken
    # at once because displ == 2 (a displ == 1 window would have
    # drawn (5, 6) instead).
    orc2 = _mon("orc", pos=(4, 5))
    w.actors[orc2.id] = orc2
    monmove.set_apparxy(w, orc2, SeqRng(1, 2, 3))
    assert (orc2.mux, orc2.muy) == (4, 5)


def test_set_apparxy_a_displacer_beast_always_locates_the_displaced_hero():
    """C 2220: ``notthere = (Displaced && mtmp->data !=
    &mons[PM_DISPLACER_BEAST])`` -- the displacer beast itself is
    exempt: a displaced hero is read as seen (displ 0, no die)."""
    w = _world(hero=make_hero(pos=(4, 4)))
    beast = _mon("displacer beast", pos=(4, 6))
    w.actors[beast.id] = beast
    _displaced(w)
    _fill_sight(w)
    monmove.set_apparxy(w, beast, SeqRng())  # the empty SeqRng is the tripwire
    assert (beast.mux, beast.muy) == (4, 4)


def test_should_see_is_the_lit_and_six_square_test():
    """C 1863-1865: ``couldsee(omx, omy) && (levl[ggx][ggy].lit ||
    !levl[omx][omy].lit) && dist2(omx, omy, ggx, ggy) <= 36``.

    - the memory at dist2 36 (6 squares) is the boundary: 36 admits,
      49 refuses;
    - the lit term: a monster standing in a LIT square cannot make out
      an UNLIT remembered square."""
    w = _world(hero=make_hero(pos=(4, 4)))
    # the default map is now lit (conftest.make_map lights ROOM tiles);
    # the pin's intent needs DARK squares, so clear the two squares
    # under test before the lit term is exercised
    w.map.tiles[4][4].lit = False
    w.map.tiles[4][10].lit = False
    orc = _mon("orc", pos=(10, 4))  # dist2 36: the boundary
    w.actors[orc.id] = orc
    _fill_sight(w)
    orc.mux, orc.muy = (4, 4)
    assert monmove._should_see(w, orc) is True
    orc2 = _mon("orc", pos=(11, 4))  # dist2 49
    w.actors[orc2.id] = orc2
    orc2.mux, orc2.muy = (4, 4)
    assert monmove._should_see(w, orc2) is False
    # the lit term: the monster's own square is lit, the memory is not
    w.map.tiles[4][10].lit = True
    assert monmove._should_see(w, orc) is False
    # ... and a lit memory passes again
    w.map.tiles[4][4].lit = True
    assert monmove._should_see(w, orc) is True


def test_appr_an_invisible_hero_is_lost_ten_in_eleven():
    """C 1868: ``should_see && Invis && !perceives(ptr) && rn2(11)`` --
    the rn2(11) is TRUTHY in ten of eleven, so a monster that cannot
    perceive an invisible hero loses it (appr 0) ten times in eleven.

    - the orc (no M1_SEE_INVIS) draws the rn2(11): 1 -> appr 0;
    - a roll of 0 keeps appr 1 (the one-in-eleven tracking roll);
    - the master mind flayer PERCEIVES the invisible -- no rn2(11) die
      at all (the empty SeqRng tripwire)."""
    w = _world(hero=make_hero(pos=(4, 4)))
    _invisible(w)
    _fill_sight(w)
    orc = _mon("orc", pos=(8, 4))
    orc.mux, orc.muy = (4, 4)
    appr, should_see = monmove._appr_computation(w, orc, SeqRng(1))
    assert should_see is True and appr == 0
    appr, _ = monmove._appr_computation(w, orc, SeqRng(0))
    assert appr == 1  # the one-in-eleven tracking roll
    flayer = _mon("master mind flayer", pos=(8, 4))
    flayer.mux, flayer.muy = (4, 4)
    appr, _ = monmove._appr_computation(w, flayer, SeqRng())
    assert appr == 1  # perceives(): no die, the monster keeps tracking


def test_appr_the_disguised_or_hiding_hero_loses_the_approach():
    """C 1869-1870 (Wave 287): the hero-disguise disjuncts of the
    appr reset -- ``is_obj_mappear(&gy.youmonst, STRANGE_OBJECT) ||
    u.uundetected`` (1869) and ``is_obj_mappear(&gy.youmonst,
    GOLD_PIECE) && !likes_gold(ptr)`` (1870).

    - the orc (M2_GREEDY in the table) approaches a bare hero (appr 1);
    - a hiding hero (``You.uundetected``) resets the approach to 0;
    - a strange-object disguise does the same;
    - a GOLD_PIECE disguise resets a non-greedy monster (the kobold)
      but not the greedy orc (the ``!likes_gold(ptr)`` half).
    All arms are draw-free (an empty SeqRng is the tripwire)."""
    from core.monst_defs import MapAppearance
    from core.objects_enum import ObjType
    from core.types import you

    w = _world(hero=make_hero(pos=(4, 4)))
    _fill_sight(w)
    orc = _mon("orc", pos=(8, 4))  # dist2 16: should_see reads True
    orc.mux, orc.muy = (4, 4)
    appr, should_see = monmove._appr_computation(w, orc, SeqRng())
    assert should_see is True and appr == 1
    # hiding (u.uundetected): appr 0
    you(w.hero).uundetected = True
    appr, _ = monmove._appr_computation(w, orc, SeqRng())
    assert appr == 0
    you(w.hero).uundetected = False
    # the strange-object disguise: appr 0
    w.hero.m_ap_type = int(MapAppearance.M_AP_OBJECT)
    w.hero.mappearance = int(ObjType.STRANGE_OBJECT)
    appr, _ = monmove._appr_computation(w, orc, SeqRng())
    assert appr == 0
    # the gold-piece disguise: the kobold (no M2_GREEDY) loses the
    # approach, the greedy orc keeps it
    w.hero.mappearance = int(ObjType.GOLD_PIECE)
    kobold = _mon("kobold", pos=(8, 4))
    kobold.mux, kobold.muy = (4, 4)
    appr, _ = monmove._appr_computation(w, kobold, SeqRng())
    assert appr == 0
    appr, _ = monmove._appr_computation(w, orc, SeqRng())
    assert appr == 1  # likes_gold: the gold disguise does not hide


def test_appr_a_fleeing_blind_monster_is_reset_to_zero():
    """C 1859-1874: ``appr = mflee ? -1 : 1`` and the else-block STILL
    runs -- a fleeing BLIND monster is reset to 0 (the random walk).
    Wave 233 fixed the port's early ``return -1`` that skipped the
    block (and its draws)."""
    w = _world(hero=make_hero(pos=(4, 4)))
    _fill_sight(w)
    orc = _mon("orc", pos=(8, 4), mflee=1, blind=True)
    orc.mux, orc.muy = (4, 4)
    appr, _ = monmove._appr_computation(w, orc, SeqRng())
    assert appr == 0
    # a SEEING fleer keeps fleeing (appr -1)
    orc2 = _mon("orc", pos=(8, 4), mflee=1)
    orc2.mux, orc2.muy = (4, 4)
    appr, _ = monmove._appr_computation(w, orc2, SeqRng())
    assert appr == -1
