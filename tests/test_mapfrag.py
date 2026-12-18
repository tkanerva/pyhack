"""PLAN-SPLEV.md phase 2: the map-fragment reader, the map-character
legend and the coordinate frame (core.mapfrag).

The pins for ``src/nhlua.c``'s ``char2typ[]`` legend (334-403),
``src/sp_lev.c``'s ``mapfrag_*`` reader (226-312) and the
``get_location`` family (1201-1404) plus ``cvt_to_abscoord`` /
``cvt_to_relcoord`` (4781-4812).  The legend is pinned row by row (the
34 entries in C's order, C's first-match lookup, the many-to-one '-' wall
family, the 'x' fallback); the fragment pins C's parsing (digit
stripping, the line count, the MAP_Y_LIM off-by-one), C's three exact
error strings and the centred match over ``match_maptyps``; the location
pins are the humidity-flag table, the random walk's draw count (the
counting zero-rng), the exhaustive-scan fallback and the packed-coord
unpacking.
"""

from __future__ import annotations

import pytest

from conftest import SeqRng, make_map
from core.mapfrag import (
    ANY_LOC,
    CHAR2TYP,
    DRY,
    HOT,
    MAP_Y_LIM,
    NO_LOC_WARN,
    SOLID,
    SPACELOC,
    WET,
    check_mapchr,
    cvt_to_abscoord,
    cvt_to_relcoord,
    get_free_room_loc,
    get_location,
    get_location_coord,
    get_room_loc,
    get_unpacked_coord,
    is_ok_location,
    level_frame,
    mapfrag_canmatch,
    mapfrag_error,
    mapfrag_fromstr,
    mapfrag_get,
    mapfrag_match,
    pm_good_location,
    pm_to_humidity,
    sp_coord_pack,
    sp_coord_pack_random,
    splev_chr2typ,
    splev_typ2chr,
)
from core.monst import MONS, PM_HUMAN, PM_NAMES
from core.types import Room, TerrainType, Tile

# the twelve wall types + STONE (C: IS_STWALL's range), in C's order
WALL_TYPES = (
    TerrainType.STONE,
    TerrainType.VWALL,
    TerrainType.HWALL,
    TerrainType.TLCORNER,
    TerrainType.TRCORNER,
    TerrainType.BLCORNER,
    TerrainType.BRCORNER,
    TerrainType.CROSSWALL,
    TerrainType.TUWALL,
    TerrainType.TDWALL,
    TerrainType.TLWALL,
    TerrainType.TRWALL,
    TerrainType.DBWALL,
)


class _Rng:
    """SeqRng plus rn1 (conftest's stand-in has no rn1, which the room
    draws -- somexy's somex / somey -- need)."""

    def __init__(self, *values):
        self._values = list(values)

    def rn2(self, x):
        return self._values.pop(0) % x

    def rn1(self, x, y):
        return self._values.pop(0) % x + y


class _CountingZeroRng:
    """Every draw is 0; counts the calls (the draw-count pins)."""

    def __init__(self):
        self.calls = 0

    def rn2(self, x):
        self.calls += 1
        return 0


# ------------------------------------------------------------
# The legend (nhlua.c 334-403)
# ------------------------------------------------------------


def test_the_legend_is_cs_34_entry_table():
    """C: nhlua.c 337-373 -- 34 rows in C's order: the eleven '-' wall
    entries ('|' is VWALL -- the twelve wall types), the boundary-hack
    'B' and the two wildcards 'w' / 'x'."""
    assert len(CHAR2TYP) == 34
    assert sum(1 for ch, _ in CHAR2TYP if ch == "-") == 11
    assert splev_chr2typ("-") == TerrainType.HWALL  # the FIRST '-' wins
    assert splev_chr2typ("|") == TerrainType.VWALL
    assert splev_chr2typ("w") == TerrainType.MATCH_WALL
    assert splev_chr2typ("x") == TerrainType.MAX_TYPE
    assert splev_chr2typ("B") == TerrainType.CROSSWALL
    assert splev_chr2typ(" ") == TerrainType.STONE
    assert splev_chr2typ("F") == TerrainType.IRONBARS  # Fe = iron
    assert splev_chr2typ("\\") == TerrainType.THRONE


def test_typ2chr_is_the_first_occurrence_inverse():
    """C: splev_typ2chr (394-403) walks from the top and stops below
    MAX_TYPE: the '-' wall family all answer '-' (and read back as
    HWALL -- the table is many-to-one), every other type round-trips."""
    first = {}
    for ch, typ in CHAR2TYP:
        first.setdefault(typ, ch)
    for typ, ch in first.items():
        if typ >= TerrainType.MAX_TYPE:
            continue
        assert splev_typ2chr(typ) == ch
        if ch != "-":
            assert splev_chr2typ(ch) == typ, typ
    for typ in (
        TerrainType.HWALL,
        TerrainType.TLCORNER,
        TerrainType.CROSSWALL,
        TerrainType.DBWALL,
    ):
        assert splev_typ2chr(typ) == "-"
    assert splev_chr2typ("-") == TerrainType.HWALL


def test_typ2chr_answers_x_for_a_type_with_no_legend_char():
    """C's fallback 'x': STAIRS / LADDER / GRAVE / ALTAR are placed by
    des.stair etc., not by a map character; the wildcards too."""
    for typ in (
        TerrainType.STAIRS,
        TerrainType.LADDER,
        TerrainType.GRAVE,
        TerrainType.ALTAR,
        TerrainType.MATCH_WALL,
        TerrainType.MAX_TYPE,
    ):
        assert splev_typ2chr(typ) == "x", typ


def test_an_unknown_char_is_invalid_type():
    """C: splev_chr2typ's INVALID_TYPE (rm.h 109 = 127) and check_mapchr's
    one-character gate."""
    assert splev_chr2typ("?") == TerrainType.INVALID_TYPE
    assert TerrainType.INVALID_TYPE == 127
    assert check_mapchr("w") == TerrainType.MATCH_WALL
    assert check_mapchr("??") == TerrainType.INVALID_TYPE
    assert check_mapchr("") == TerrainType.INVALID_TYPE
    assert check_mapchr(None) == TerrainType.INVALID_TYPE


# ------------------------------------------------------------
# The map fragment (sp_lev.c 226-312)
# ------------------------------------------------------------


def test_fromstr_counts_the_lines_and_the_longest_line():
    """C: mapfrag_fromstr (226-253) -- wid is str_lines_maxlen, hei the
    line count (a trailing newline does NOT add a line: C's `while
    (*tmps)` loop)."""
    mf = mapfrag_fromstr("abc\ndefgh")
    assert mf is not None
    assert (mf.wid, mf.hei) == (5, 2)
    assert mf.rows == ("abc", "defgh")
    mf = mapfrag_fromstr("abc\n")
    assert mf is not None
    assert (mf.wid, mf.hei) == (3, 1)
    mf = mapfrag_fromstr("")
    assert mf is not None
    assert (mf.wid, mf.hei, mf.rows) == (0, 0, ())


def test_digits_are_stripped_from_the_fragment():
    """C: stripdigits (hacklib.c 520-531) runs on the whole buffer before
    the width is measured."""
    mf = mapfrag_fromstr("a1b\n2c3")
    assert mf is not None
    assert (mf.wid, mf.hei) == (2, 2)
    assert mf.rows == ("ab", "c")


def test_a_fragment_taller_than_the_limit_is_rejected():
    """C checks `mf->hei > MAP_Y_LIM` BEFORE the increment: MAP_Y_LIM + 1
    lines still parse (the off-by-one is kept), MAP_Y_LIM + 2 is NULL."""
    assert MAP_Y_LIM == 21
    ok = mapfrag_fromstr("\n".join(["."] * (MAP_Y_LIM + 1)))
    assert ok is not None and ok.hei == MAP_Y_LIM + 1
    assert mapfrag_fromstr("\n".join(["."] * (MAP_Y_LIM + 2))) is None


def test_the_ragged_right_edge_reads_as_stone():
    """The documented divergence: C indexes its raw buffer at
    y * (wid + 1) + x, so a short row would read across the newline into
    the next row; the port pads the ragged right edge with ' ' (STONE)."""
    mf = mapfrag_fromstr("...\n..")
    assert mf is not None
    assert (mf.wid, mf.hei) == (3, 2)
    assert mapfrag_get(mf, 2, 1) == TerrainType.STONE
    assert mapfrag_get(mf, 1, 1) == TerrainType.ROOM
    assert mapfrag_get(mf, 0, 0) == TerrainType.ROOM


def test_mapfrag_get_out_of_range_raises_cs_panic_message():
    """C panics outside the fragment; the port raises IndexError with C's
    message."""
    mf = mapfrag_fromstr("...")
    assert mf is not None
    assert mapfrag_get(mf, 0, 0) == TerrainType.ROOM
    with pytest.raises(IndexError, match="outside mapfrag"):
        mapfrag_get(mf, 3, 0)
    with pytest.raises(IndexError):
        mapfrag_get(mf, 0, 1)
    with pytest.raises(IndexError):
        mapfrag_get(mf, -1, 0)


def test_canmatch_needs_odd_width_and_height():
    """C: mapfrag_canmatch (274-278) -- odd width AND odd height."""
    assert mapfrag_canmatch(mapfrag_fromstr("...\n...\n..."))
    assert not mapfrag_canmatch(mapfrag_fromstr("....\n...\n..."))
    assert not mapfrag_canmatch(mapfrag_fromstr("...\n..."))
    assert mapfrag_canmatch(mapfrag_fromstr("w"))


def test_mapfrag_error_answers_cs_three_strings():
    """C: mapfrag_error (280-295) -- NULL, else one of the three
    messages verbatim; the two wildcard centres: 'x' (MAX_TYPE) is
    refused by TYP_CANNOT_MATCH, 'w' (MATCH_WALL) is NOT."""
    assert mapfrag_error(None) == "mapfragment error"
    assert (
        mapfrag_error(mapfrag_fromstr("..\n.."))
        == "mapfragment needs to have odd height and width"
    )
    assert (
        mapfrag_error(mapfrag_fromstr("?x?"))
        == "mapfragment center must be valid terrain"
    )
    assert (
        mapfrag_error(mapfrag_fromstr("???"))
        == "mapfragment center must be valid terrain"
    )
    assert mapfrag_error(mapfrag_fromstr("...")) is None
    assert mapfrag_error(mapfrag_fromstr(".w.")) is None  # MATCH_WALL centre


def test_w_matches_every_wall_type_and_nothing_else():
    """C's match_maptyps: 'w' is MATCH_WALL == IS_STWALL -- STONE plus
    the twelve wall types, and nothing else."""
    mf = mapfrag_fromstr("w")
    assert mf is not None
    for typ in WALL_TYPES:
        m = make_map(6, 4)
        m.tiles[2][3] = Tile(typ=typ)
        assert mapfrag_match(mf, m, 3, 2), typ
    for typ in (
        TerrainType.ROOM,
        TerrainType.CORR,
        TerrainType.DOOR,
        TerrainType.POOL,
        TerrainType.LAVAPOOL,
        TerrainType.IRONBARS,
    ):
        m = make_map(6, 4)
        m.tiles[2][3] = Tile(typ=typ)
        assert not mapfrag_match(mf, m, 3, 2), typ


def test_a_centred_fragment_matches_around_its_centre():
    """C: mapfrag_match (297-312) -- the fragment is anchored at its
    CENTRE; the ring is compared with the eight neighbours."""
    walls = [(4, 3), (5, 3), (6, 3), (4, 4), (6, 4), (4, 5), (5, 5), (6, 5)]
    m = make_map(12, 8, walls=walls)
    mf = mapfrag_fromstr("www\nw.w\nwww")
    assert mf is not None
    assert mapfrag_match(mf, m, 5, 4)
    assert not mapfrag_match(mf, m, 5, 3)  # a wall square is not ROOM
    assert not mapfrag_match(mf, m, 2, 2)  # an open floor ring is not wall


def test_a_square_outside_the_map_reads_as_stone():
    """C's isok() test in mapfrag_match: an outside square compares as
    STONE (column 0 is never isok)."""
    m = make_map(6, 4, walls=[(2, 0)])
    assert mapfrag_match(mapfrag_fromstr(" . "), m, 1, 0)
    assert not mapfrag_match(mapfrag_fromstr("..."), m, 1, 0)


# ------------------------------------------------------------
# The coordinate frame (sp_lev.c 205-212, 4781-4812)
# ------------------------------------------------------------


def test_level_frame_is_the_whole_level():
    """C: reset_xystart_size (205-212) + the decl.c maze bounds."""
    m = make_map(12, 8)
    f = level_frame(m)
    assert (f.xstart, f.ystart, f.xsize, f.ysize) == (1, 0, 11, 8)
    assert (f.x_maze_max, f.y_maze_max) == (10, 6)  # (COLNO-1)&~1, (ROWNO-1)&~1


def test_cvt_to_abscoord_adds_the_room_or_the_map_origin():
    """C: cvt_to_abscoord / cvt_to_relcoord (4781-4812)."""
    m = make_map(12, 8)
    f = level_frame(m)
    assert cvt_to_abscoord(f, 2, 3) == (3, 3)  # xstart 1, ystart 0
    assert cvt_to_relcoord(f, 3, 3) == (2, 3)
    room = Room(lx=4, ly=2, hx=8, hy=5)
    fr = level_frame(m, room=room)
    assert cvt_to_abscoord(fr, 2, 3) == (6, 5)
    assert cvt_to_relcoord(fr, 6, 5) == (2, 3)


# ------------------------------------------------------------
# is_ok_location / pm_to_humidity (sp_lev.c 1279-1314, 1883-1899)
# ------------------------------------------------------------


def _patched_map():
    """All ROOM with a POOL, a LAVAPOOL, a DOOR and a STONE on row 2."""
    m = make_map(8, 4)
    m.tiles[2][3] = Tile(typ=TerrainType.POOL)
    m.tiles[2][4] = Tile(typ=TerrainType.LAVAPOOL)
    m.tiles[2][5] = Tile(typ=TerrainType.DOOR)
    m.tiles[2][6] = Tile(typ=TerrainType.STONE)
    return m


def test_is_ok_location_reads_the_humidity_flags():
    """C: is_ok_location (1279-1308) -- ANY_LOC, SOLID, DRY/SPACELOC (a
    SPACE_POS square), WET (pool), HOT (lava)."""
    m = _patched_map()
    assert is_ok_location(m, 2, 2, DRY)  # ROOM is a space-pos square
    assert not is_ok_location(m, 6, 2, DRY)  # STONE is not
    assert not is_ok_location(m, 3, 2, DRY)  # POOL is not (SPACE_POS > DOOR)
    assert not is_ok_location(m, 5, 2, DRY)  # DOOR is not (strictly >)
    assert is_ok_location(m, 3, 2, WET)  # POOL
    assert not is_ok_location(m, 2, 2, WET)
    assert is_ok_location(m, 4, 2, HOT)  # LAVAPOOL
    assert not is_ok_location(m, 3, 2, HOT)
    assert is_ok_location(m, 6, 2, SOLID)  # IS_OBSTRUCTED(STONE)
    assert not is_ok_location(m, 2, 2, SOLID)
    assert is_ok_location(m, 6, 2, ANY_LOC)
    assert is_ok_location(m, 40, 40, ANY_LOC)  # even outside the map
    assert is_ok_location(m, 2, 2, SPACELOC)  # SPACELOC is DRY's twin


def test_a_boulder_blocks_dry_but_solid_re_allows_it():
    """C's `sobj_at(BOULDER, x, y)` arm of the DRY / SPACELOC test: the
    frame's boulder_at hook is the port's sobj_at."""
    m = make_map(8, 4)
    f = level_frame(m, boulder_at=lambda x, y: (x, y) == (2, 2))
    assert not is_ok_location(m, 2, 2, DRY, f)
    assert is_ok_location(m, 2, 2, DRY | SOLID, f)
    # a boulder elsewhere leaves the square usable
    assert is_ok_location(m, 3, 2, DRY, f)


def test_the_ok_func_hook_is_consulted_before_the_flags():
    """C: is_ok_location's `if (is_ok_location_func) return func(x, y)`
    runs right after the water-level test -- before ANY_LOC."""
    m = make_map(8, 4, walls=[(2, 2)])
    no = level_frame(m, ok_func=lambda x, y: False)
    yes = level_frame(m, ok_func=lambda x, y: True)
    assert not is_ok_location(m, 2, 2, ANY_LOC, no)
    assert is_ok_location(m, 2, 2, DRY, yes)  # bypasses the humidity test


def test_pm_to_humidity_is_cs_flag_table():
    """C: pm_to_humidity (1883-1899): swimmers WET, flyers / floaters
    HOT|WET, wall-walkers / noncorporeal SOLID, fire-likers HOT."""

    def hum(name):
        return pm_to_humidity(MONS[PM_NAMES.index(name)])

    assert pm_to_humidity(None) == DRY
    assert pm_to_humidity(MONS[PM_HUMAN]) == DRY  # a plain humanoid
    assert hum("electric eel") == WET  # S_EEL
    assert hum("floating eye") == WET | HOT  # amphibious + flyer/floater
    assert hum("earth elemental") == DRY | SOLID  # passes_walls
    assert hum("ghost") == DRY | WET | HOT | SOLID  # flyer + noncorporeal
    assert hum("fire elemental") == DRY | WET | HOT  # flyer + likes_fire


def test_pm_good_location_is_pm_to_humidity_then_is_ok_location():
    """C: pm_good_location (1310-1314)."""
    m = _patched_map()
    eel = MONS[PM_NAMES.index("electric eel")]
    human = MONS[PM_HUMAN]
    assert pm_good_location(m, 3, 2, eel)  # WET -> the POOL
    assert not pm_good_location(m, 2, 2, eel)
    assert pm_good_location(m, 2, 2, human)  # DRY -> the ROOM
    assert not pm_good_location(m, 6, 2, human)


# ------------------------------------------------------------
# get_unpacked_coord / get_location_coord (sp_lev.c 1316-1353)
# ------------------------------------------------------------


def test_get_unpacked_coord_reads_the_packed_bits():
    """C: get_unpacked_coord (1316-1334) + SP_COORD_X / _Y / _PACK /
    _IS_RANDOM (sp_lev.h 66, 82-85)."""
    assert sp_coord_pack(3, 5) == 3 + (5 << 16)
    c = get_unpacked_coord(sp_coord_pack(3, 5), DRY)
    assert (c.is_random, c.getloc_flags, c.x, c.y) == (0, DRY, 3, 5)
    # the random flag: (-1, -1); the low bits are the humidity, the
    # caller's default when they are 0
    c = get_unpacked_coord(sp_coord_pack_random(0), HOT)
    assert (c.is_random, c.getloc_flags, c.x, c.y) == (1, HOT, -1, -1)
    c = get_unpacked_coord(sp_coord_pack_random(WET), DRY)
    assert (c.is_random, c.getloc_flags) == (1, WET)


def test_get_location_coord_translates_or_draws():
    """C: get_location_coord (1336-1353) -- a packed coordinate is
    translated by the frame; a RANDOM one draws rn2(xsize), rn2(ysize)."""
    m = make_map(12, 8)
    f = level_frame(m)
    assert get_location_coord(m, DRY, sp_coord_pack(2, 3), f, SeqRng()) == (3, 3)
    x, y = get_location_coord(m, DRY, sp_coord_pack_random(), f, SeqRng(4, 5))
    assert (x, y) == (5, 5)
    room = Room(lx=4, ly=2, hx=8, hy=5)
    fr = level_frame(m, room=room)
    # relative to the open room
    assert get_location_coord(m, DRY, sp_coord_pack(1, 1), fr, SeqRng()) == (5, 3)


def test_get_location_coord_retries_with_the_callers_humidity():
    """C's `if (*x == -1 && *y == -1 && c.is_random)` second call: the
    first pass runs with NO_LOC_WARN (silent -1,-1), the second with the
    caller's humidity, so the loud fallback picks the maze corner (the
    last scanned square here)."""
    m = make_map(12, 8, walls=[(x, y) for x in range(12) for y in range(8)])
    f = level_frame(m)
    x, y = get_location_coord(m, DRY, sp_coord_pack_random(), f, _CountingZeroRng())
    assert (x, y) == (11, 7)


# ------------------------------------------------------------
# get_location (sp_lev.c 1201-1269)
# ------------------------------------------------------------


def test_get_location_translates_a_relative_coordinate():
    """C: get_location's normal branch adds the origin and spends no
    draw (the empty SeqRng is the tripwire)."""
    m = make_map(12, 8)
    f = level_frame(m)
    assert get_location(m, 2, 3, DRY, f, SeqRng()) == (3, 3)
    room = Room(lx=4, ly=2, hx=8, hy=5)
    assert get_location(m, 2, 3, DRY, level_frame(m, room=room), SeqRng()) == (6, 5)


def test_get_location_random_draws_inside_the_frame():
    """The random branch: rn2(xsize) / rn2(ysize) per attempt."""
    m = make_map(12, 8)
    f = level_frame(m)
    assert get_location(m, -1, -1, DRY, f, SeqRng(4, 5)) == (5, 5)


def test_get_location_retries_until_is_ok_location_accepts():
    """C's do-while: each attempt draws both axes and is_ok_location
    decides; the first STONE landing re-draws."""
    m = make_map(12, 8, walls=[(1, 0), (2, 0)])
    f = level_frame(m, xstart=1, ystart=0, xsize=3, ysize=1)
    # attempt 1: x = 1 + rn2(3) = 1 (STONE); attempt 2: x = 1 + 2 = 3 (ROOM)
    assert get_location(m, -1, -1, DRY, f, SeqRng(0, 0, 2, 0)) == (3, 0)


def test_get_location_scans_when_the_100_random_tries_fail():
    """C's fallback: 100 failed draws (200 rn2 calls), then the
    exhaustive scan in x-outer / y-inner order finds the one ROOM
    square -- the frame's very last."""
    walls = [(x, y) for x in range(12) for y in range(8) if (x, y) != (11, 7)]
    m = make_map(12, 8, walls=walls)
    f = level_frame(m)
    rng = _CountingZeroRng()
    assert get_location(m, -1, -1, DRY, f, rng) == (11, 7)
    assert rng.calls == 200


def test_a_failed_random_search_with_no_loc_warn_answers_minus_one():
    """C's NO_LOC_WARN tail: the scan found nothing -> (-1, -1)."""
    m = make_map(12, 8, walls=[(x, y) for x in range(12) for y in range(8)])
    f = level_frame(m)
    assert get_location(m, -1, -1, DRY | NO_LOC_WARN, f, _CountingZeroRng()) == (
        -1,
        -1,
    )


def test_get_location_puts_an_out_of_bounds_coordinate_at_the_maze_corner():
    """C's isok tail: without ANY_LOC an out-of-bounds pair becomes the
    maze corner (x_maze_max, y_maze_max), or (-1, -1) with NO_LOC_WARN."""
    m = make_map(12, 8)
    f = level_frame(m)
    assert get_location(m, 100, 100, DRY, f, SeqRng()) == (10, 6)
    assert get_location(m, 100, 100, DRY | NO_LOC_WARN, f, SeqRng()) == (-1, -1)
    assert get_location(m, 100, 100, ANY_LOC, f, SeqRng()) == (101, 100)


def test_get_location_random_inside_a_room_uses_somexy():
    """C's croom branch: somexy (the room's own draw), not rn2 over the
    extent."""
    m = make_map(12, 8)
    room = Room(lx=2, ly=1, hx=5, hy=4)
    f = level_frame(m, room=room)
    # somex: rn1(4, 2) = 1 % 4 + 2 = 3; somey: rn1(4, 1) = 2 % 4 + 1 = 3
    assert get_location(m, -1, -1, DRY, f, _Rng(1, 2)) == (3, 3)


# ------------------------------------------------------------
# get_room_loc / get_free_room_loc (sp_lev.c 1359-1404)
# ------------------------------------------------------------


def test_get_room_loc_is_relative_or_random_inside_the_room():
    """C: get_room_loc (1359-1378) -- the room's lx / ly is added; a
    negative axis draws rn2 over that axis only."""
    m = make_map(12, 8)
    room = Room(lx=2, ly=1, hx=5, hy=4)  # 4 x 4
    assert get_room_loc(m, 1, 1, room, SeqRng()) == (3, 2)
    assert get_room_loc(m, -1, 1, room, SeqRng(2)) == (4, 2)
    assert get_room_loc(m, 1, -1, room, SeqRng(3)) == (3, 4)
    # both negative: somexy (somex / somey are rn1 over the room)
    assert get_room_loc(m, -1, -1, room, _Rng(2, 3)) == (4, 4)


def test_get_free_room_loc_takes_the_packed_coord_when_it_is_room():
    """C: get_free_room_loc (1384-1404) -- the first try is the packed
    coordinate (DRY, relative to the open room); a ROOM square answers at
    once and spends no draw."""
    m = make_map(12, 8)
    room = Room(lx=2, ly=1, hx=5, hy=4)
    f = level_frame(m)
    assert get_free_room_loc(m, 1, 1, room, sp_coord_pack(0, 0), f, SeqRng()) == (
        2,
        1,
    )


def test_get_free_room_loc_retries_get_room_loc_until_room():
    """The retry loop re-runs get_room_loc with the CALLER's x, y (C's
    `try_x = *x, try_y = *y`) until the square is ROOM."""
    m = make_map(12, 8, walls=[(3, 2)])
    room = Room(lx=2, ly=1, hx=5, hy=4)
    f = level_frame(m)
    # the packed (1, 1) lands on the STONE (3, 2); (-1, -1) draws somexy
    assert get_free_room_loc(m, -1, -1, room, sp_coord_pack(1, 1), f, _Rng(0, 0)) == (
        2,
        1,
    )


def test_get_free_room_loc_panics_when_no_room_square_exists():
    """C's `if (trycnt > 100) panic(...)`."""
    m = make_map(12, 8, walls=[(3, 2)])
    room = Room(lx=2, ly=1, hx=5, hy=4)
    f = level_frame(m)
    with pytest.raises(RuntimeError, match="can't find a place"):
        get_free_room_loc(m, 1, 1, room, sp_coord_pack(1, 1), f, SeqRng())
