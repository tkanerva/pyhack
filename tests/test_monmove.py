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
    done, goal = search
    assert done is False and goal == (9, 4)


def test_search_hook_peaceful_draws_one():
    """C 1893: the peaceful side draws rn2(10); a non-zero roll skips
    the search entirely (the SeqRng budget is exactly one draw).
    A peaceful UNTAME monster's search runs but finds nothing (C 2040:
    can_carry refuses) -- the goal stays the hero's square; a TAME one
    (mtame, the port's new field) finds the gold."""
    w = _world()
    orc = _mon("orc", pos=(8, 4), mpeaceful=True)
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


def test_pickup_hook_fires_on_an_object_square():
    """C postmov 1662-1690: the move ended on a gold square -- the orc
    picks it up (the empty SeqRng pins the non-shop draw-free path)."""
    from core.vision import vision_recalc

    w = _world()
    orc = _mon("orc", pos=(8, 4))
    w.actors[orc.id] = orc
    gold = _typed(w, 1, int(O.GOLD_PIECE), (8, 4))
    vision_recalc(w)
    events = monmove.monster_pickup_hook(w, orc, SeqRng())
    assert gold.carrier == orc.id
    assert any("picks up" in getattr(e, "text", "") for e in events)


def test_pickup_hook_idle_on_an_empty_square():
    """C postmov: no object, no pickup, no draw."""
    w = _world()
    orc = _mon("orc", pos=(8, 4))
    events = monmove.monster_pickup_hook(w, orc, SeqRng())
    assert events == []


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
