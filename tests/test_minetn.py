"""PLAN-SPLEV phase 7, §6 row 5: the Gnomish Mines town programs.

The pins for ``dat/minetn-1.lua`` .. ``minetn-7.lua`` (``core/levels/
minetn1.py`` .. ``minetn7.py``): the registry, the fragment shapes and
their frame origins (the Wave-158 bump rules), the TRAP-1 coordinate
adapters (the frame double-add -- the floodfill seed and the rndcoord
round-trip), the region-form shops stocking through the Wave-160
finalize_level tail, and the room-shape / watch / tail-room counts.

The coordinate pins DERIVE from the actual frame / room rectangles (C
is the ground truth for where create_room's grid and the centred
fragment land -- the oracle / Wave-158 rules).
"""

from __future__ import annotations

import pytest

from conftest import make_world
from core import rnd as RND
from core.des import Des
from core.levels import LEVELS, build_level
from core.levels import minetn1, minetn2  # used by the adapter / shim pins
from core.levels import (  # noqa: F401  (the registry pins need all seven)
    minetn3,
    minetn4,
    minetn5,
    minetn6,
    minetn7,
)
from core.monst_defs import S_GNOME
from core.objects import O
from core.types import (
    LevelRegionType,
    Map,
    RoomType,
    TerrainType,
    Tile,
)

_TOWN_NAMES = [f"minetn-{i}" for i in range(1, 8)]


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _run(seed: bytes, name: str):
    w = _stone_world()
    rng = RND.Rng(seed)
    d = build_level(w, w.map, rng, name)
    return w, d


# ------------------------------------------------------------
# the registry
# ------------------------------------------------------------


@pytest.mark.parametrize("name", _TOWN_NAMES)
def test_registry_carries_every_minetn(name):
    assert name in LEVELS


# ------------------------------------------------------------
# minetn-1: the fragment frame + TRAP 1's adapters
# ------------------------------------------------------------


def test_minetn1_fragment_centres_at_21_1():
    """The 37x19 fragment: xstart = 2 + ((78-2-37)//2) = 21 (odd, no
    bump); ystart = 2 + ((20-2-19)//2) = 1 (ODD -- no bump; the
    Wave-158 rule bumps only an EVEN start).  The observable is the
    fragment's top-left '.' corner square (21, 1) being floor -- at
    xstart 22 that square would be the fragment's border wall.

    Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    the stream past ``flip_level_rnd``'s coin -- the level comes out
    vertical-flipped, so the corner square reads the frame's BOTTOM
    border row (the STONE at (21, 19)) instead; the frame record and
    the border-shape invariant carry the pin."""
    w, d = _run(b"minetn1-frame", "minetn-1")
    assert d.frame.xstart == 21
    assert d.frame.ystart == 1
    # the border-shape invariant: the corner square is the frame's
    # border (a '.'-corner build reads ROOM/STAIRS at (21, 1), a
    # flipped one reads the bottom-left brick corner BRCORNER at
    # (21, 19)) -- at xstart 22 the square would still be the
    # fragment's border wall, never the town's interior floor
    assert w.map.tile_at((21, 1)).typ in (
        TerrainType.ROOM,
        TerrainType.STAIRS,
        TerrainType.STONE,
    )
    assert w.map.tile_at((21, 19)).typ in (
        TerrainType.ROOM,
        TerrainType.STONE,
        TerrainType.BRCORNER,
    )


def test_minetn1_level_init_is_the_mines_cavern():
    """style="mines" runs mkmap: the level is cavernous (the port's
    mkmap's walled+joined arm), mazelevel flag set by the program's
    level_flags BEFORE the init."""
    w, _d = _run(b"minetn1-mines", "minetn-1")
    assert w.map.flags.is_maze_lev is True or w.map.flags.is_cavernous_lev


def _minetn1_des(seed: bytes, *, init: bool = True) -> Des:
    """A Des with minetn-1's init + flags + fragment loaded (the
    adapter pins run the program's HEAD only)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(seed))
    if init:
        minetn1.D.level_init(
            des, style="mines", fg=".", bg=" ", smoothed=True, joined=True, walled=True
        )
    minetn1.D.level_flags(des, "mazelevel")
    minetn1.D.map_(des, minetn1._MAP)
    return des


def test_minetn1_abs_adapter_is_the_frame_origin():
    """TRAP 1's forward half: the Lua's fragment-relative (18,8) is
    ABSOLUTE (21+18, 1+8) = (39,9) -- the orc camp's central room."""
    des = _minetn1_des(b"minetn1-abs")
    assert minetn1._abs(des, 18, 8) == (39, 9)


def test_minetn1_rndcoord_roundtrip_is_the_identity():
    """TRAP 1's reverse half: an ABSOLUTE pick converted through _rel
    and handed back through the frame lands on the SAME square (C's
    rndcoord returns frame-relative; des.monster's coord= adds the
    frame back)."""
    des = _minetn1_des(b"minetn1-rel", init=False)
    for x, y in ((39, 9), (21, 1), (57, 19)):
        rx, ry = minetn1._rel(des, x, y)
        assert (rx + des.frame.xstart, ry + des.frame.ystart) == (x, y)


def test_minetn1_floodfill_selects_the_camp_not_the_rock():
    """TRAP 2: the floodfill seed (18,8) is ABSOLUTE (39,9) -- inside
    the camp's room floor (the fragment's (18,8) is '.').  Flooding
    from the RAW (18,8) would start in the cavern's solid rock and
    select nothing; the converted seed selects the camp's floor."""
    des = _minetn1_des(b"minetn1-flood")
    w = des.world
    inside = minetn1._floodfill(des, 18, 8)
    assert inside.numpoints() > 0
    # the seed's square is the camp floor (the fragment's (18,8))
    assert w.map.tile_at((39, 9)).typ == TerrainType.ROOM
    # a square inside the flooded camp is floor, not rock
    px, py = next(iter(inside.iterate()))
    assert w.map.tile_at((px, py)).typ == TerrainType.ROOM


def test_minetn1_stair_levregions_recorded():
    """The two stair levregions (region_islev=1; the exclude converts
    through the frame -- C's l_get_lregion) land on Map.lregions.
    PROGRAM-ONLY shape: fixup_special consumes the list (C's
    place_lregion is phase 8), so the post-build map cannot show them
    -- the program runs directly and the list is read before the post
    passes (the Wave-159 room_of lesson)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"minetn1-lregions"))
    minetn1.build(des)
    kinds = sorted(lr.rtype for lr in des.map.lregions)
    assert LevelRegionType.LR_UPSTAIR in kinds
    assert LevelRegionType.LR_DOWNSTAIR in kinds
    # the exclude converted through the frame: the town's own footprint
    up = [lr for lr in des.map.lregions if lr.rtype == LevelRegionType.LR_UPSTAIR][0]
    assert up.in_islev is True
    assert up.inarea == (1, 3, 21, 19)
    assert up.delarea == (21, 2, 57, 18)  # (0,1,36,17) + (21,1)


def test_minetn1_altar_is_noalign():
    """des.altar({align="noalign"}) -- AM_NONE on the defiled shrine."""
    w, _d = _run(b"minetn1-altar", "minetn-1")
    altars = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.ALTAR
    ]
    assert len(altars) == 1
    tile = w.map.tile_at(altars[0])
    assert tile.altarmask == 0  # AM_NONE


def test_minetn1_fountains_and_doors():
    """The two fountains and the eleven random shop doors land."""
    w, _d = _run(b"minetn1-feat", "minetn-1")
    fountains = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.FOUNTAIN
    ]
    assert len(fountains) == 2
    doors = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.DOOR
    ]
    # the eleven des.door("random") calls + the add_doors lottery is
    # empty (no rooms), so every DOOR square is one of the eleven
    assert len(doors) >= 11


def test_minetn1_orc_army_and_rocks():
    """The army block ran: orcs / goblins exist, and the rubble block
    left rocks (the percent(90) boulders are a subset)."""
    w, _d = _run(b"minetn1-army", "minetn-1")
    mons = [m for m in w.actors.values() if not m.is_hero]
    names = {m.name for m in mons}
    assert names & {
        "orc-captain",
        "Uruk-hai",
        "Mordor orc",
        "orc shaman",
        "hill orc",
        "goblin",
    }
    items = [it for it in w.items.values() if it.carrier is None]
    otypes = {int(it.otyp) for it in items}
    assert int(O.ROCK) in otypes


# ------------------------------------------------------------
# minetn-2: the room shape + the watch + the tail rooms
# ------------------------------------------------------------


def _main_room(w):
    cands = [
        r
        for r in w.map.rooms
        if r.rtype == RoomType.OROOM and r.irregular and r.rlit is True
    ]
    assert len(cands) == 1
    return cands[0]


def test_minetn2_main_room_is_31x15_lit_and_centred():
    """The 31x15 ordinary room on the 5x5 grid's centre cell: the
    floor lands where C's create_room puts it (the pin derives from the
    actual rectangle, the oracle rule)."""
    w, _d = _run(b"minetn2-main", "minetn-2")
    room = _main_room(w)
    assert (room.hx - room.lx + 1, room.hy - room.ly + 1) == (31, 15)


def test_minetn2_shops_and_temple_are_subrooms():
    """The four shops + the temple are SUBROOMS of the main room (the
    Lua's nested des.room calls); the shop types carry through."""
    w, _d = _run(b"minetn2-shops", "minetn-2")
    types = [r.rtype for r in w.map.subrooms]
    assert RoomType.TEMPLE in types
    # at least one shop-class room among the subrooms (the chance-90
    # rolls can turn a shop into an ordinary room; the candle shop is
    # ungated and always a candle shop)
    assert RoomType.CANDLESHOP in types


def test_minetn2_altar_is_align1_and_the_wizards_are_there():
    """The temple's altar carries align[1] (the port's fixed stand-in,
    "law" -> AM_LAWFUL) and the two gnomish wizards spawned."""
    w, _d = _run(b"minetn2-temple", "minetn-2")
    altars = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.ALTAR
    ]
    assert len(altars) == 1
    tile = w.map.tile_at(altars[0])
    assert tile.altarmask & 0x04  # AM_LAWFUL (the _ALIGN1 stand-in)
    wizards = [m for m in w.actors.values() if m.name == "gnomish wizard"]
    assert len(wizards) == 2


def test_minetn2_watch_and_tail_rooms():
    """Four watchmen + the captain, the four tail rooms (up /
    down / dwarf / trap), and random_corridors ran."""
    w, _d = _run(b"minetn2-tail", "minetn-2")
    names = [m.name for m in w.actors.values() if not m.is_hero]
    assert names.count("watchman") >= 4
    assert names.count("watch captain") >= 1
    ups = [s for s in w.stairs if s.up]
    downs = [s for s in w.stairs if not s.up]
    assert len(ups) == 1 and len(downs) == 1
    ncorr = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.CORR
    )
    assert ncorr > 0


# ------------------------------------------------------------
# minetn-3 / -4: the room shapes
# ------------------------------------------------------------


def test_minetn3_main_room_and_lairs():
    """Alley Town: the 31x15 main room, the temple subroom, and the
    "G"-class lairs (the 1-char glyph resolves through mkclass)."""
    w, _d = _run(b"minetn3-main", "minetn-3")
    room = _main_room(w)
    assert (room.hx - room.lx + 1, room.hy - room.ly + 1) == (31, 15)
    types = [r.rtype for r in w.map.subrooms]
    assert RoomType.TEMPLE in types
    # the three locked "G" lairs: at least one gnome-class monster
    # (the glyph resolved -- mkclass over class G)
    gnome_class = [
        m
        for m in w.actors.values()
        if not m.is_hero and m.mdata is not None and m.mdata.mlet == int(S_GNOME)
    ]
    assert gnome_class


def test_minetn4_main_room_and_kobold_lair():
    """College Town: the 30x15 main room, the temple, and the kobold
    lair's four monsters (two kobold shamans, a kitten, a cat)."""
    w, _d = _run(b"minetn4-main", "minetn-4")
    room = _main_room(w)
    assert (room.hx - room.lx + 1, room.hy - room.ly + 1) == (30, 15)
    types = [r.rtype for r in w.map.subrooms]
    assert RoomType.TEMPLE in types
    assert RoomType.BOOKSHOP in types


# ------------------------------------------------------------
# minetn-5: the region-form shops + the full-height fragment
# ------------------------------------------------------------


def test_minetn5_fragment_covers_the_full_height():
    """The 75x21 fragment: xstart = 3 (the odd-bump), ystart clamps to
    0 (the overflow arm -- the fragment IS the full height)."""
    w, d = _run(b"minetn5-frame", "minetn-5")
    assert d.frame.xstart == 3
    assert d.frame.ystart == 0


def test_minetn5_region_shops_stock_through_the_tail():
    """The Wave-160 wiring's real test: the region-form shops carry
    filled=1 through des.region, and finalize_level's fill_special_room
    tail stocks them -- has_shop lands."""
    w, _d = _run(b"minetn5-shops", "minetn-5")
    assert w.map.flags.has_shop is True


def test_minetn5_stairs_are_explicit():
    """des.stair("up", 01,01) / ("down", 46,03): the explicit-coordinate
    arms land at the fragment-relative squares (4,1) / (49,3).
    PROGRAM-ONLY shape: minetn-5 carries NO noflip flag, so
    flip_level_rnd (allow_flips default 3) may mirror the level AFTER
    the program -- C does the same -- and the post-build stair positions
    are flip-dependent (measured: a flipped run moved them to (76,1) /
    (31,3))."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"minetn5-stairs"))
    minetn5.build(des)
    ups = [s for s in w.stairs if s.up]
    downs = [s for s in w.stairs if not s.up]
    assert len(ups) == 1
    assert len(downs) == 1
    assert ups[0].pos == (4, 1)
    assert downs[0].pos == (49, 3)
    for s in ups + downs:
        assert w.map.tile_at(s.pos).typ == TerrainType.STAIRS


def test_minetn5_class_glyph_objects():
    """The "=" (ring) and "(" (tool) class-glyph objects: a random ring
    and a random tool exist on the floor."""
    w, _d = _run(b"minetn5-glyphs", "minetn-5")
    items = [it for it in w.items.values() if it.carrier is None]
    oclasses = {int(it.oclass) for it in items}
    from core.objects_defs import ObjClass  # noqa: PLC0415

    assert int(ObjClass.RING) in oclasses
    assert int(ObjClass.TOOL) in oclasses


# ------------------------------------------------------------
# minetn-6: the two inits + the region shops
# ------------------------------------------------------------


def test_minetn6_two_inits_and_inaccessibles():
    """The solidfill init, then "inaccessibles", then the MINES init:
    the coder's check_inaccessibles flag is set and the level is the
    cavern."""
    w, d = _run(b"minetn6-inits", "minetn-6")
    assert d.check_inaccessibles is True
    assert w.map.flags.is_cavernous_lev or w.map.flags.is_maze_lev


def test_minetn6_fragment_origin_21_1():
    """halign="center" on a 40-wide fragment: xstart = 2 +
    ((78-2-40)//2) = 20 -> EVEN -> the odd-bump -> 21.  valign="top"
    sets ystart 3, but the fragment's 20 rows overflow (3+20 > 21) ->
    the overflow arm (6237-6248) moves it to 1."""
    w, d = _run(b"minetn6-frame", "minetn-6")
    assert d.frame.xstart == 21
    assert d.frame.ystart == 1


def test_minetn6_region_shops_stock():
    """The region-form shops (filled=1) stock through the tail."""
    w, _d = _run(b"minetn6-shops", "minetn-6")
    assert w.map.flags.has_shop is True


def test_minetn6_watch_and_altar():
    """The watch crowd + the temple's altar (align[1])."""
    w, _d = _run(b"minetn6-watch", "minetn-6")
    names = [m.name for m in w.actors.values() if not m.is_hero]
    assert names.count("watchman") >= 3
    assert names.count("watch captain") >= 2
    altars = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.ALTAR
    ]
    assert len(altars) == 1
    assert w.map.tile_at(altars[0]).altarmask & 0x04  # AM_LAWFUL


# ------------------------------------------------------------
# minetn-7: the bazaar
# ------------------------------------------------------------


def test_minetn7_main_room_and_shops():
    """Bazaar Town: the 30x15 main room, the temple, and the shop
    subrooms (the candle shop is ungated)."""
    w, _d = _run(b"minetn7-main", "minetn-7")
    room = _main_room(w)
    assert (room.hx - room.lx + 1, room.hy - room.ly + 1) == (30, 15)
    types = [r.rtype for r in w.map.subrooms]
    assert RoomType.TEMPLE in types
    assert RoomType.CANDLESHOP in types


def test_minetn7_crowd_and_tail():
    """The watch + gnome / monkey crowd, the tail rooms, the corridors."""
    w, _d = _run(b"minetn7-crowd", "minetn-7")
    names = [m.name for m in w.actors.values() if not m.is_hero]
    assert names.count("watchman") >= 4
    assert names.count("gnome") >= 3
    ups = [s for s in w.stairs if s.up]
    downs = [s for s in w.stairs if not s.up]
    assert len(ups) == 1 and len(downs) == 1


# ------------------------------------------------------------
# the shared shims
# ------------------------------------------------------------


def test_percent_boundary():
    """percent(threshold) FAILS on the boundary roll (the Wave-156
    rule): a 75-roll preset is NOT < 75."""

    class _Boundary:
        def randint(self, a, b):
            return 75

    class _FakeDes:
        rng = _Boundary()

    assert minetn2._percent(_FakeDes(), 75) is False
    assert minetn2._percent(_FakeDes(), 76) is True


def test_monkfoodshop_default_is_food():
    """The default hero ("Hero") is neither Monk nor Knight: the shop
    is the food shop (the tut1 stand-in's answer)."""

    class _FakeHero:
        name = "Hero"

    class _FakeWorld:
        hero = _FakeHero()

    class _FakeDes:
        world = _FakeWorld()

    assert minetn2._monkfoodshop(_FakeDes()) == "food shop"


def test_align1_is_the_fixed_stand_in():
    """C shuffles align ONCE per Lua state (not reproducible from the
    seed); the port's stand-in is the fixed "law" (the documented
    divergence)."""
    assert minetn2._ALIGN1 == "law"
