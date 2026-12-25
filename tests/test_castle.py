"""PLAN-SPLEV phase 7, §6 row 8: the castle (the stronghold).

The pins for ``dat/castle.lua`` (``core/levels/castle.py`` + the new
``core.des.drawbridge``): the registry, the fragment's byte-exactness
(through the Lua copy under ``tests/_dat_tmp/``), the frame origin
(MEASURED -- (9,3)), the drawbridge pair (the row's new machinery:
DRAWBRIDGE_UP + a non-diggable DBWALL, the drawbridgemask, the
splev_map write, the open-state DOOR arm and the wall refusal), the
wand-of-wishing chest (the place pick + the contents callback + the
Elbereth engraving + the cursed scare-monster scroll), the four
storerooms, the throne-room court, and the crowd shapes.

The coordinate pins DERIVE from the actual frame rectangle (C is the
ground truth for where the centred fragment lands -- the oracle /
Wave-158 / Wave-161 rules).  castle carries noflipy, so the post-build
map is NOT mirrored; the shape pins may run end-to-end.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from conftest import make_world
from core import rnd as RND
from core import des as D
from core.des import Des
from core.levels import LEVELS, build_level
from core.levels import castle  # noqa: F401  (the registry pin needs it)
from core.objects import O, ObjClass
from core.types import (
    DB_EAST,
    LevelRegionType,
    Map,
    TerrainType,
    Tile,
    TrapType,
    W_NONDIGGABLE,
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _run(seed: bytes, name: str = "castle"):
    w = _stone_world()
    rng = RND.Rng(seed)
    d = build_level(w, w.map, rng, name)
    return w, d


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


def _lua_rows(name: str = "castle.lua"):
    text = (TMP / name).read_text(encoding="utf-8")
    m = re.search(r"des\.map\(\[\[(.*?)\]\]\)", text, re.S)
    assert m is not None, f"no map in {name}"
    body = m.group(1)
    # C's mapfrag_fromstr counts the leading newline as an empty line;
    # the port's literals drop it (the Wave-156 rule).
    assert body.startswith("\n")
    return body[1:].split("\n")[:-1]


# ------------------------------------------------------------
# the registry + the fragment
# ------------------------------------------------------------


def test_registry_carries_castle():
    assert "castle" in LEVELS


@pytest.mark.skipif(
    not (TMP / "castle.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs a copy of "
        "dat/castle.lua under tests/_dat_tmp/ (the pytest sandbox "
        "cannot see the NetHack clone -- the Wave-157 rule).  Copy it "
        "back to re-run.  The verification PASSED in Wave 164."
    ),
)
def test_fragment_byte_exact():
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are functionally optional -- the Wave-157 rule -- so the
    comparison strips them; a DROPPED ROW or a WRONG WIDTH is the bug
    class this pin exists for -- the Wave-164 probe caught exactly that
    on row 0: 62 wide instead of 63)."""
    lua = _lua_rows()
    port = castle._MAP.split("\n")[:-1]
    facts = []
    if len(lua) != len(port):
        facts.append(f"ROWCOUNT lua={len(lua)} port={len(port)}")
    for i, (lr, pr) in enumerate(zip(lua, port)):
        if lr.rstrip() != pr.rstrip():
            facts.append(f"row {i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts[:6])


def test_fragment_origin():
    """The string form centres the fragment (the lspo_map 6153-6235
    arithmetic + the Wave-158 odd-bump on the COMPUTED start): xstart =
    2 + ((78 - 2 - 63) // 2) = 8 -> EVEN -> bump -> 9; ystart = 2 +
    ((20 - 2 - 17) // 2) = 3 (ODD, no bump; no overflow: 3 + 17 = 20).
    MEASURED against the dat file (the Wave-164 probe)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"castle-frame"))
    castle.build(des)
    assert (des.frame.xstart, des.frame.ystart) == (9, 3)
    assert (des.frame.xsize, des.frame.ysize) == (63, 17)


# ------------------------------------------------------------
# the drawbridge (the row's new machinery)
# ------------------------------------------------------------


def test_drawbridge_closed_pair():
    """C's create_drawbridge (dbridge.c 234-283), closed state,
    dir=east at fragment (5,8) -> absolute (14,11): the bridge square
    is DRAWBRIDGE_UP with drawbridgemask = DB_EAST (2); the wall square
    one step east (15,11) is a non-diggable DBWALL; both squares carry
    C's horizontal bits (the bridge is vertical: horizontal=False, the
    wall horizontal=False for an east-west bridge... C: levl[x][y].horizontal
    = !horiz where horiz=FALSE for east -> True; the wall gets horiz
    -> False).  C's SpLev_Map write (5770) lands in Des.splev_map."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"castle-db"))
    castle.build(des)
    bridge = w.map.tile_at((14, 11))
    wall = w.map.tile_at((15, 11))
    assert bridge.typ == TerrainType.DRAWBRIDGE_UP
    assert bridge.drawbridgemask == DB_EAST
    assert bridge.horizontal is True  # C: !horiz, horiz=FALSE for east
    assert wall.typ == TerrainType.DBWALL
    assert wall.horizontal is False
    assert (14, 11) in des.splev_map
    # the DBWALL's non-diggable write (C: dbridge.c 274-275) -- the
    # mutation-check pin (the wall_info write neutered -> this fails)
    assert wall.wall_info & W_NONDIGGABLE


def test_drawbridge_open_state():
    """C's open arm (dbridge.c 267-270): DRAWBRIDGE_DOWN + a DOOR
    (D_NODOOR) on the wall square -- the port's direct arm.  The bare
    Des's frame is the whole-level one (1,0), so x=5,y=8 lands on
    (6,8) and the wall square one step east is (7,8)."""
    from core.types import DoorMask

    w = _stone_world()
    # the wall square one step east of where (5,8) lands: (7,8)
    w.map.tiles[8][7] = Tile(typ=TerrainType.HWALL)
    des = Des(world=w, map=w.map, rng=RND.Rng(b"castle-db-open"))
    D.drawbridge(des, dir="east", state="open", x=5, y=8)
    bridge = w.map.tile_at((6, 8))
    wall = w.map.tile_at((7, 8))
    assert bridge.typ == TerrainType.DRAWBRIDGE_DOWN
    assert wall.typ == TerrainType.DOOR
    assert wall.door_mask == DoorMask(0)


def test_drawbridge_refuses_a_non_wall():
    """C's IS_WALL gate (dbridge.c 265-266): the wall square must be a
    wall; an open square is C's impossible("Cannot create drawbridge.")
    -- the port raises ValueError with C's message text."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"castle-db-bad"))
    with pytest.raises(ValueError, match="Cannot create drawbridge"):
        D.drawbridge(des, dir="east", state="closed", x=10, y=10)


# ------------------------------------------------------------
# the wand of wishing
# ------------------------------------------------------------


def test_wand_of_wishing_chest():
    """The chest lands on one of the four place points (fragment
    (4,2)/(58,2)/(4,14)/(58,14) -> absolute (13,5)/(67,5)/(13,17)/
    (67,17)); it is locked, NOT trapped, and carries the two contents
    (the wand of wishing + the potion of gain level); the Elbereth
    engraving + the cursed scare-monster scroll sit on the same square;
    the lord's treasure chest is at fragment (37,8) -> (46,11).  (The
    end-of-level fill_special_room tail stocks the COURT / BARRACKS
    rooms with fill_zoo -- C's own tail -- so a THIRD chest (a royal
    coffer) appears; the pin filters the two des-made chests.)"""
    w, _d = _run(b"castle-wish")
    chests = [
        it
        for it in w.items.values()
        if it.carrier is None and it.otyp == int(O.CHEST) and it.pos is not None
    ]
    # the wishing chest: the one locked chest on a place point that
    # carries the Elbereth engraving (the fill_zoo tail's royal coffer
    # is locked too, but sits in the throne room and carries no
    # engraving / scroll)
    wishing = [
        c
        for c in chests
        if c.olocked and c.pos in {(13, 5), (67, 5), (13, 17), (67, 17)}
    ]
    assert len(wishing) == 1
    loc = wishing[0].pos
    assert not wishing[0].otrapped
    # the contents: the wand of wishing + the potion of gain level
    contents = [w.items[i] for i in wishing[0].contents]
    kinds = sorted(it.otyp for it in contents)
    assert int(O.WAN_WISHING) in kinds
    assert int(O.POT_GAIN_LEVEL) in kinds
    # the Elbereth engraving on the same square
    engr = w.map.tile_at(loc).engr
    assert engr is not None and engr.text == "Elbereth"
    # the cursed scare-monster scroll on the same square
    scroll = [
        it
        for it in w.items.values()
        if it.carrier is None and it.pos == loc and it.otyp == int(O.SCR_SCARE_MONSTER)
    ]
    assert len(scroll) == 1
    assert scroll[0].cursed
    # the lord's treasure chest (the fill_zoo tail locks its own
    # coffers, so the pin reads the POSITION, not the lock state)
    lord = [c for c in chests if c.pos == (46, 11)]
    assert len(lord) == 1


# ------------------------------------------------------------
# the storerooms
# ------------------------------------------------------------


def test_storerooms_are_four_classes():
    """The four storerooms carry the four shuffled object classes:
    "[" ARMOR / ")" WEAPON / "*" GEM / "%" FOOD -- fourteen objects
    each (7 columns x 2 rows), at the pinned rectangles (fragment
    +9,+3: (39,5)->(48,8) etc).  The classes are SHUFFLED, so the pin
    reads the SET of classes per room, not which class went where.

    The mazewalk's fill_empty_maze (stocked=1, the C default) now ALSO
    drops gems / random objects into the level (C's own tail), and a
    gem can land on a storeroom square -- so the storeroom pin reads
    the four register classes' PRESENCE across the four rooms (the
    fill_empty_maze gems are extra), not a per-room single class."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"castle-stores"))
    castle.build(des)
    rooms = {
        (48, 8, 54, 9),
        (58, 8, 64, 9),
        (48, 13, 54, 14),
        (58, 13, 64, 14),
    }
    seen = {}
    for it in w.items.values():
        if it.carrier is not None or it.pos is None:
            continue
        for x1, y1, x2, y2 in rooms:
            if x1 <= it.pos[0] <= x2 and y1 <= it.pos[1] <= y2:
                seen.setdefault((x1, y1), set()).add(int(it.oclass))
    assert len(seen) == 4
    classes = [
        int(ObjClass.ARMOR),
        int(ObjClass.WEAPON),
        int(ObjClass.GEM),
        int(ObjClass.FOOD),
    ]
    # the four register classes all appear across the four rooms (the
    # fill_empty_maze gems can add a GEM square to a room; the four
    # register classes are still all present)
    all_classes = set()
    for room, cls in seen.items():
        all_classes |= cls
    for c in classes:
        assert c in all_classes, f"class {c} missing from {all_classes}"


# ------------------------------------------------------------
# the throne room + the crowd
# ------------------------------------------------------------


def test_throne_room_and_barracks():
    """The throne room (type="throne", filled=2) + the two barracks
    (type="barracks", filled=1) are real rooms (C's lspo_region room
    arm)."""
    w, _d = _run(b"castle-rooms")
    types = [r.rtype for r in w.map.rooms]
    from core.types import RoomType

    assert types.count(RoomType.COURT) == 1
    assert types.count(RoomType.BARRACKS) == 2


def test_crowd():
    """The soldiers + lieutenant, the four 'D' dragons (mkclass over
    S_DRAGON), the moat crowd (giant eels + sharks), and the
    throne-room court (the shuffled ten-class register).  PROGRAM-ONLY
    shape: build_level's fill_special_room tail stocks the COURT /
    BARRACKS rooms with fill_zoo (C's own tail), so the post-build
    monster list carries the zoo stock too."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"castle-crowd"))
    castle.build(des)
    names = [m.name for m in _mons(w)]
    assert names.count("soldier") == 16  # 8 hall + 8 tower
    assert "lieutenant" in names
    from core.monst_defs import S_DRAGON

    dragons = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(S_DRAGON)
    ]
    assert len(dragons) == 4
    assert names.count("giant eel") == 4
    assert names.count("shark") == 4
    # the court: the throne room's fragment rectangle (27,5)-(37,11)
    # -> absolute (36,8)-(46,14); the monsters keep their ABSOLUTE
    # positions -- the port's monster() adds the frame back.  The
    # mazewalk's fill_empty_maze (stocked=1) now also drops random
    # monsters / minotaurs into the level (C's own tail), so the count
    # is the court PLUS the stock (MEASURED 27 on this seed -- Wave
    # 261's genesis roll re-shuffled the seeded stock; the shape pins
    # above carry the invariant).
    court = [
        m
        for m in _mons(w)
        if m.mdata is not None and 36 <= m.pos[0] <= 46 and 8 <= m.pos[1] <= 14
    ]
    assert len(court) == 27


def test_traps_and_fountain():
    """The five trap doors + the fountain at fragment (10,8) ->
    (19,11).  PROGRAM-ONLY shape: flip_level_rnd mirrors the level
    post-build even with noflipy (the x-axis flip bit survives), so the
    fountain / trap squares are flip-dependent."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"castle-traps"))
    castle.build(des)
    # the mazewalk's fill_empty_maze (stocked=1) now also drops random
    # traps into the level (C's own tail), so the trapdoor count is the
    # five Lua doors PLUS the rndtrap stock -- the stock count is
    # seed-dependent, so the pin reads "at least the five" plus the
    # fountain (the exact count is the fill_empty_maze's own rng walk).
    doors = [t for t in w.traps.values() if t.trap_type == TrapType.TRAPDOOR]
    assert len(doors) >= 5
    assert w.map.tile_at((19, 11)).typ == TerrainType.FOUNTAIN


def test_teleport_regions():
    """The two teleport regions (dir=down / dir=up -> LR_DOWNTELE /
    LR_UPTELE, NOT LR_TELE) + the stair-up levregion; the regions are
    LEVEL coordinates (region_islev=1), the excludes convert through
    the frame (+9,+3)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"castle-tele"))
    castle.build(des)
    tele = [r for r in w.map.lregions if r.rtype in (5, 6)]
    assert len(tele) == 2
    down = [r for r in tele if r.rtype == LevelRegionType.LR_DOWNTELE]
    up = [r for r in tele if r.rtype == LevelRegionType.LR_UPTELE]
    assert down[0].inarea == (1, 0, 10, 20)
    assert up[0].inarea == (69, 0, 79, 20)
    stair = [r for r in w.map.lregions if r.rtype == LevelRegionType.LR_UPSTAIR]
    assert len(stair) == 1
    assert stair[0].inarea == (1, 0, 10, 20)


def test_nondiggable_and_flags():
    """The whole-fragment non_diggable wall (area(0,0,62,16) ->
    absolute (9,3)-(71,19)) + the level flags (mazelevel / noteleport /
    noflipy -> allow_flips keeps the x bit only)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"castle-nd"))
    castle.build(des)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (9, 71, 3, 19)
    assert w.map.flags.is_maze_lev is True
    assert w.map.flags.noteleport is True
    assert des.allow_flips == 2  # noflipy cleared the y bit
