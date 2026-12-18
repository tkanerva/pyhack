"""PLAN-SPLEV.md phase 1: the selection algebra (core.selection).

The pins for ``src/selvar.c`` + the ``src/nhlsel.c`` wrappers the
``dat/*.lua`` level programs call: the point set and its cached bounds,
the set algebra (C's operators over the pair's CACHED bounds), the
shape constructors (line / rect / fillrect / randline / ellipse /
circle / gradient / grow), the two filters, the floodfill walk and the
draw discipline of each one (the SeqRng presets are C's rn2 widths, the
empty-SeqRng stream is the draw-free tripwire).
"""

from __future__ import annotations

import pytest

from conftest import SeqRng, make_map, make_world
from core.glyph import GLYPH_UNEXPLORED
from core.selection import (
    SEL_GRADIENT_RADIAL,
    SEL_GRADIENT_SQUARE,
    W_ANY,
    W_EAST,
    W_NORTH,
    W_RANDOM,
    W_SOUTH,
    W_WEST,
    Selection,
    floodfillchk_match_accessible,
    match_maptyps,
    random_wdir,
    selection_from_mkroom,
)
from core.types import ROOMOFFSET, Room, TerrainType, Tile

WID, HEI = 12, 8


def _sel() -> Selection:
    """An empty selection over the 12x8 test grid."""
    return Selection(WID, HEI)


def _set(*pts) -> Selection:
    s = _sel()
    for x, y in pts:
        s.setpoint(x, y, 1)
    return s


def _points(s: Selection):
    return sorted(s.iterate())


class MidRng:
    """The every-draw stand-in (the Wave-134 lesson): rn2(x) == x // 2 --
    the midpoint of every die, which is what keeps randline's
    midpoint-displacement walk inside the map."""

    def rn2(self, x):
        return x // 2


class ZeroRng:
    """Every draw is 0 -- the gradient band's "no roll passes" arm and
    the draw-free stand-in where a path must spend nothing."""

    def rn2(self, x):
        return 0


class MaxRng:
    """Every draw is the top of its die -- the gradient band's "every
    roll passes" arm (rn2(x) == x - 1)."""

    def rn2(self, x):
        return x - 1


# ------------------------------------------------------------
# The point set and the cached bounds (selvar.c 14-208)
# ------------------------------------------------------------


def test_an_empty_selection_bounds_is_the_whole_map():
    """C's sentinel: bounds.lx = wid (COLNO) is "empty", and
    selection_getbounds answers the whole map for it."""
    s = _sel()
    assert s.numpoints() == 0
    assert list(s.iterate()) == []
    b = s.getbounds()
    assert (b.lx, b.ly, b.hx, b.hy) == (0, 0, WID - 1, HEI - 1)


def test_setpoint_widens_the_cached_bounds_and_clear_marks_it_dirty():
    """C: setpoint() widens the cached box while it is clean and only
    MARKS it dirty on a clear; getbounds() does the scan."""
    s = _sel()
    s.setpoint(5, 3, 1)
    assert (s.bounds.lx, s.bounds.ly, s.bounds.hx, s.bounds.hy) == (5, 3, 5, 3)
    assert not s.bounds_dirty
    s.setpoint(2, 6, 1)
    assert (s.bounds.lx, s.bounds.ly, s.bounds.hx, s.bounds.hy) == (2, 3, 5, 6)
    # clearing a SET point dirties the box; clearing an UNSET one is a
    # no-op (C's comment: "if changing a point from 0 to 0, nothing has
    # really changed with the bounds")
    s.setpoint(9, 1, 0)
    assert not s.bounds_dirty
    s.setpoint(5, 3, 0)
    assert s.bounds_dirty
    b = s.getbounds()
    assert (b.lx, b.ly, b.hx, b.hy) == (2, 6, 2, 6)
    assert not s.bounds_dirty


def test_points_outside_the_grid_are_ignored():
    s = _sel()
    s.setpoint(-1, 0, 1)
    s.setpoint(0, HEI, 1)
    s.setpoint(WID, 0, 1)
    assert s.numpoints() == 0
    assert s.getpoint(WID, 0) == 0
    assert s.getpoint(-1, 0) == 0


def test_clear_sets_every_point_and_resets_the_bounds():
    s = _set((5, 3))
    s.clear(1)
    assert s.numpoints() == WID * HEI
    b = s.getbounds()
    assert (b.lx, b.ly, b.hx, b.hy) == (0, 0, WID - 1, HEI - 1)
    s.clear(0)
    assert s.numpoints() == 0


def test_clone_is_a_deep_copy():
    s = _set((1, 1))
    c = s.clone()
    c.setpoint(2, 2, 1)
    assert s.getpoint(2, 2) == 0
    assert c.numpoints() == 2


# ------------------------------------------------------------
# The set algebra (selvar.c 210-221 + nhlsel.c 259-385)
# ------------------------------------------------------------


def test_the_operators_are_pointwise_over_the_pair():
    a = _set((1, 1), (2, 2), (3, 3))
    b = _set((2, 2), (3, 3), (4, 4))
    assert _points(a & b) == [(2, 2), (3, 3)]
    assert _points(a | b) == [(1, 1), (2, 2), (3, 3), (4, 4)]
    assert _points(a ^ b) == [(1, 1), (4, 4)]
    assert _points(a - b) == [(1, 1)]
    assert _points(b - a) == [(4, 4)]
    # the receivers are untouched (C clones into the result)
    assert _points(a) == [(1, 1), (2, 2), (3, 3)]
    assert _points(b) == [(2, 2), (3, 3), (4, 4)]


def test_the_union_operator_keeps_cs_bounds_assignment():
    """C's l_selection_or sets selr->bounds = rect; the and/xor/sub
    arms either leave the widened box or recalc (xor / sub)."""
    a = _set((1, 1))
    b = _set((5, 5))
    r = a | b
    assert (r.bounds.lx, r.bounds.ly, r.bounds.hx, r.bounds.hy) == (1, 1, 5, 5)
    x = a ^ b
    assert (x.bounds.lx, x.bounds.ly, x.bounds.hx, x.bounds.hy) == (1, 1, 5, 5)
    # the XOR of two identical sets is empty -> recalc -> the sentinel
    e = a ^ a
    assert e.numpoints() == 0
    eb = e.getbounds()
    assert (eb.lx, eb.ly, eb.hx, eb.hy) == (0, 0, WID - 1, HEI - 1)


def test_negate_flips_every_point_of_a_clone():
    a = _set((1, 1))
    n = a.negate()
    assert a.getpoint(1, 1) == 1  # the receiver is untouched
    assert n.getpoint(1, 1) == 0
    assert n.numpoints() == WID * HEI - 1
    # every point, border column included (C walks x 0..wid-1)
    assert n.getpoint(0, 0) == 1
    # `~sel` is the same wrapper (C's __bnot / __unm)
    assert (~a).numpoints() == WID * HEI - 1


# ------------------------------------------------------------
# The shape constructors (selvar.c 283-723)
# ------------------------------------------------------------


def test_line_is_bresenham_and_clones():
    s = _sel()
    h = s.line(1, 1, 5, 1)
    assert _points(h) == [(1, 1), (2, 1), (3, 1), (4, 1), (5, 1)]
    assert _points(s) == []  # the receiver was cloned
    d = _sel().line(1, 1, 4, 4)
    assert _points(d) == [(1, 1), (2, 2), (3, 3), (4, 4)]
    # a single point: the zero-delta arm (C's "already all done")
    assert _points(_sel().line(3, 3, 3, 3)) == [(3, 3)]


def test_rect_is_the_outline_and_fillrect_the_area():
    r = _sel().rect(2, 1, 6, 4)
    assert r.numpoints() == 14  # 5 + 5 (rows) + 4 + 4 (cols) - 4 corners
    assert r.getpoint(2, 1) == 1 and r.getpoint(6, 4) == 1
    assert r.getpoint(4, 2) == 0  # the interior stays empty
    f = _sel().fillrect(2, 1, 6, 4)
    assert f.numpoints() == 20
    assert f.getpoint(4, 2) == 1
    # `selection.area` is the same function (nhlsel.c 994)
    assert Selection.area is Selection.fillrect
    assert _points(_sel().area(2, 1, 6, 4)) == _points(f)
    # the x1 == x2 arm: a single column (C 576-578)
    col = _sel().fillrect(3, 1, 3, 4)
    assert _points(col) == [(3, 1), (3, 2), (3, 3), (3, 4)]


def test_randline_is_deterministic_and_always_hits_both_endpoints():
    r = _sel().randline(MidRng(), 1, 1, 5, 1, roughness=7)
    assert _points(r) == [(1, 1), (2, 1), (3, 1), (4, 1), (5, 1)]
    # the same walk again: same set (no rng state leaks in)
    assert _points(_sel().randline(MidRng(), 1, 1, 5, 1)) == _points(r)
    # rec < 1 / identical endpoints: C's early return
    assert _points(_sel().randline(MidRng(), 2, 2, 2, 2)) == []


def test_circle_is_the_ellipse_with_equal_radii():
    outline = _sel().circle(6, 4, 2)  # filled defaults to False
    assert outline.numpoints() == 12
    b = outline.getbounds()
    assert (b.lx, b.ly, b.hx, b.hy) == (4, 2, 8, 6)
    assert outline.getpoint(4, 4) == 1 and outline.getpoint(8, 4) == 1
    assert outline.getpoint(6, 2) == 1 and outline.getpoint(6, 6) == 1
    assert outline.getpoint(6, 4) == 0  # a hollow ring
    filled = _sel().circle(6, 4, 2, filled=True)
    assert filled.numpoints() == 21
    assert filled.getpoint(6, 4) == 1
    # the fill covers the ring
    assert all(filled.getpoint(x, y) for x, y in outline.iterate())
    # ellipse mutates IN PLACE (C's wrapper does not clone)
    same = _sel()
    assert same.ellipse(6, 4, 2, 2) is same
    assert same.numpoints() == 12


def test_gradient_radial_band_and_the_short_circuited_draw():
    """C's `d0 <= mind*mind || (d0 <= maxd*maxd && d0-mind*mind <
    rn2(dofs))` short-circuits: a zero-width gradient draws NOTHING."""
    only_centre = _sel().gradient(SeqRng(), 6, 4, 6, 4, SEL_GRADIENT_RADIAL, 0, 0)
    assert _points(only_centre) == [(6, 4)]
    # mindist 1 / maxdist 2: the unconditional d0 <= 1 core is the
    # centre plus its four orthogonal neighbours; the band adds a
    # square only on an rn2(3) that beats d0 - 1 (ZeroRng never does,
    # MaxRng always does to its top: d0 - 1 < 2 -> d0 < 3)
    core = _sel().gradient(ZeroRng(), 6, 4, 6, 4, SEL_GRADIENT_RADIAL, 1, 2)
    assert _points(core) == [(5, 4), (6, 3), (6, 4), (6, 5), (7, 4)]
    band = _sel().gradient(MaxRng(), 6, 4, 6, 4, SEL_GRADIENT_RADIAL, 1, 2)
    assert band.numpoints() == 9  # the core plus the four diagonal d0 == 2
    assert band.getpoint(5, 3) == 1
    assert band.getpoint(4, 4) == 0  # d0 = 4, past MaxRng's reach
    # a two-point gradient line (C's x2/y2 form): the segment metric
    line = _sel().gradient(MaxRng(), 2, 4, 4, 4, SEL_GRADIENT_RADIAL, 1, 2)
    assert line.getpoint(3, 4) == 1 and line.getpoint(2, 4) == 1


def test_gradient_square_type_is_a_different_band():
    sq = _sel().gradient(SeqRng(), 6, 4, 6, 4, SEL_GRADIENT_SQUARE, 0, 0)
    assert _points(sq) == [(6, 4)]
    # the square metric is max(|dx|, |dy|) (d0 == max(dx^2, dy^2)); the
    # radial arm would have had d0 == 4 at (4, 2) -- here it is 4 too,
    # but (4, 3) is 4 by the square metric and 1 + 1 = 2 radially
    wide = _sel().gradient(MaxRng(), 6, 4, 6, 4, SEL_GRADIENT_SQUARE, 0, 3)
    assert wide.numpoints() == 25  # max(|dx|, |dy|) <= 2
    assert wide.getpoint(4, 2) == 1 and wide.getpoint(4, 3) == 1
    assert wide.getpoint(3, 4) == 0
    radial = _sel().gradient(MaxRng(), 6, 4, 6, 4, SEL_GRADIENT_RADIAL, 0, 3)
    assert radial.getpoint(4, 3) == 1  # d0 == 2 <= 7
    assert wide.getpoint(4, 2) == 1 and radial.getpoint(4, 2) == 0  # d0 == 4


def test_rndcoord_walks_to_the_drawn_member_and_can_remove_it():
    a = _set((1, 1), (3, 3), (5, 5))
    pt = a.rndcoord(SeqRng(1))
    assert pt == (3, 3)
    assert a.numpoints() == 3  # removeit defaults to False
    pt = a.rndcoord(SeqRng(0), removeit=True)
    assert pt == (1, 1)
    assert a.numpoints() == 2
    assert a.getpoint(1, 1) == 0
    # an empty selection draws nothing and answers C's (-1,-1) as None
    assert _sel().rndcoord(SeqRng()) is None


def test_grow_north_east_and_all():
    s = _set((5, 4))
    north = s.grow(SeqRng(), W_NORTH)
    assert _points(north) == [(5, 3), (5, 4)]
    east = s.grow(SeqRng(), W_EAST)
    assert _points(east) == [(5, 4), (6, 4)]
    # W_ANY is all four bits -- the diagonal arms fire whenever both
    # adjacent bits are set (C's own note), so it is the whole 3x3
    allround = s.grow(SeqRng(), W_ANY)
    assert _points(allround) == [
        (4, 3),
        (4, 4),
        (4, 5),
        (5, 3),
        (5, 4),
        (5, 5),
        (6, 3),
        (6, 4),
        (6, 5),
    ]
    # the two-direction mask also grows the diagonal between them
    nw = s.grow(SeqRng(), W_WEST | W_NORTH)
    assert nw.getpoint(4, 3) == 1
    assert nw.getpoint(6, 3) == 0
    # the receiver is untouched (C's wrapper clones)
    assert _points(s) == [(5, 4)]


def test_grow_plateaus_on_a_full_map():
    full = _sel()
    full.clear(1)
    assert full.grow(SeqRng(), W_ANY).numpoints() == WID * HEI


def test_grow_random_spends_exactly_one_rn2_4():
    s = _set((5, 4))
    for preset, dirname, expected in (
        (0, W_NORTH, [(5, 3), (5, 4)]),
        (1, W_SOUTH, [(5, 4), (5, 5)]),
        (2, W_EAST, [(5, 4), (6, 4)]),
        (3, W_WEST, [(4, 4), (5, 4)]),
    ):
        assert random_wdir(SeqRng(preset)) == dirname
        got = s.grow(SeqRng(preset), W_RANDOM)
        assert _points(got) == expected
    # an empty stream is the tripwire: the W_RANDOM grow DOES draw
    with pytest.raises(IndexError):
        s.grow(SeqRng(), W_RANDOM)


# ------------------------------------------------------------
# The filters (selvar.c 223-281)
# ------------------------------------------------------------


def test_percentage_draws_one_rn2_100_per_set_point():
    a = _set((1, 1), (2, 2), (3, 3))
    got = a.percentage(SeqRng(99, 0, 50), 50)
    # 99 < 50 false; 0 < 50 true; 50 < 50 false
    assert _points(got) == [(2, 2)]
    # only SET points draw: an empty selection spends nothing
    assert _sel().percentage(SeqRng(), 50).numpoints() == 0


def _put(m, x, y, typ):
    """m.tiles is [y][x] (the row-major ground); this names the square."""
    m.tiles[y][x] = Tile(typ=typ)


def test_filter_mapchar_matches_terrain_and_the_match_wall_wildcard():
    m = make_map(WID, HEI)
    _put(m, 3, 3, TerrainType.STONE)
    _put(m, 4, 3, TerrainType.STONE)
    _put(m, 2, 1, TerrainType.VWALL)
    _put(m, 5, 5, TerrainType.DOOR)
    whole = _sel()
    whole.clear(1)
    rooms = whole.filter_mapchar(m, TerrainType.ROOM)
    assert rooms.numpoints() == WID * HEI - 4
    assert rooms.getpoint(2, 1) == 0
    walls = whole.filter_mapchar(m, TerrainType.MATCH_WALL)
    # STONE, VWALL (and any other wall type) match; ROOM / DOOR do not
    assert _points(walls) == [(2, 1), (3, 3), (4, 3)]
    doors = whole.filter_mapchar(m, TerrainType.DOOR)
    assert _points(doors) == [(5, 5)]
    # the membership gate: a point not in the receiver stays out
    assert _set((3, 3)).filter_mapchar(m, TerrainType.MATCH_WALL).numpoints() == 1


def test_match_maptyps_is_the_wildcard_table():
    assert match_maptyps(TerrainType.MATCH_WALL, TerrainType.STONE)
    assert match_maptyps(TerrainType.MATCH_WALL, TerrainType.VWALL)
    assert match_maptyps(TerrainType.MATCH_WALL, TerrainType.DBWALL)
    assert not match_maptyps(TerrainType.MATCH_WALL, TerrainType.ROOM)
    assert not match_maptyps(TerrainType.MATCH_WALL, TerrainType.DOOR)
    assert match_maptyps(TerrainType.ROOM, TerrainType.ROOM)
    assert not match_maptyps(TerrainType.ROOM, TerrainType.CORR)
    # C's transparency: MAX_TYPE and anything above it match everything
    assert match_maptyps(TerrainType.MAX_TYPE, TerrainType.ROOM)
    assert match_maptyps(TerrainType.MAX_TYPE, TerrainType.STONE)


def test_filter_mapchar_lit_arms():
    m = make_map(WID, HEI)
    m.tiles[2][4].lit = True
    m.tiles[3][4].lit = False
    m.tiles[4][4].lit = True
    src = _sel().fillrect(4, 2, 4, 4)
    lit = src.filter_mapchar(m, TerrainType.ROOM, 1)
    assert _points(lit) == [(4, 2), (4, 4)]
    dark = src.filter_mapchar(m, TerrainType.ROOM, 0)
    assert _points(dark) == [(4, 3)]
    # lit == -1: an rn2(2) per MATCHING point (one per set point here)
    rolled = src.filter_mapchar(m, TerrainType.ROOM, -1, SeqRng(1, 0, 1))
    assert _points(rolled) == [(4, 2), (4, 4)]
    # lit == -2 (the nhlsel default) ignores the bit and draws nothing
    assert src.filter_mapchar(m, TerrainType.ROOM, -2, SeqRng()).numpoints() == 3


# ------------------------------------------------------------
# The floodfill walk (selvar.c 394-452)
# ------------------------------------------------------------


def _split_map():
    """A 12x8 floor map split in two by a diagonal seam: walls at
    (3,0..2) and (2,3..7).  (2,2) and (3,3) touch only diagonally."""
    m = make_map(WID, HEI)
    for y in range(0, 3):
        m.tiles[y][3].typ = TerrainType.STONE
    for y in range(3, HEI):
        m.tiles[y][2].typ = TerrainType.STONE
    return m


def test_floodfill_stays_on_the_connected_terrain():
    m = _split_map()
    left = _sel().floodfill(m, 2, 2)
    # x = 1 for every row (8) + x = 2 for rows 0..2 (3) = 11
    assert left.numpoints() == 11
    assert left.getpoint(2, 2) == 1
    assert left.getpoint(3, 3) == 0
    assert left.getpoint(1, 7) == 1
    # the flood never enters column 0 (C's isok: x >= 1)
    assert left.getpoint(0, 0) == 0


def test_floodfill_diagonals_cross_the_seam():
    m = _split_map()
    both = _sel().floodfill(m, 2, 2, diagonals=True)
    # left 11 + the right side: x 4..11 (8 cols) x 8 rows + x = 3 for
    # rows 3..7 (5) = 69
    assert both.numpoints() == 11 + 69
    assert both.getpoint(3, 3) == 1


def test_floodfill_predicates_and_the_out_of_bounds_start():
    m = _split_map()
    # floodfillchk_match_accessible: ROOM is accessible, STONE is not
    check = floodfillchk_match_accessible(m)
    assert check(1, 1)
    assert not check(3, 0)
    # the C other predicate also admits a secret door / corridor
    m.tiles[0][3].typ = TerrainType.SDOOR
    m.tiles[0][4].typ = TerrainType.SCORR
    assert check(3, 0) and check(4, 0)
    # a start outside isok: C's l_selection_flood does nothing
    assert _sel().floodfill(m, 0, 0).numpoints() == 0


# ------------------------------------------------------------
# Walk / describe / room / display (selvar.c 725-810)
# ------------------------------------------------------------


def test_iterate_walks_x_major_and_skips_the_border_column():
    s = _set((2, 1), (1, 2), (0, 0))
    assert list(s.iterate()) == [(1, 2), (2, 1)]
    # numpoints() counts the border point (C's count walks the bounds
    # box without the isok filter)
    assert s.numpoints() == 3


def test_size_description_and_is_irregular():
    assert _sel().fillrect(1, 1, 3, 3).size_description() == "square 3 by 3"
    assert _sel().fillrect(1, 1, 5, 3).size_description() == "rectangular 5 by 3"
    holed = _sel().fillrect(1, 1, 3, 3)
    holed.setpoint(2, 2, 0)
    assert holed.is_irregular()
    assert holed.size_description() == "irregularly shaped 3 by 3"
    assert not _sel().fillrect(1, 1, 3, 3).is_irregular()


def test_from_mkroom_selects_the_interior_without_the_edge_squares():
    m = make_map(WID, HEI)
    room = Room(lx=1, ly=1, hx=4, hy=3)
    m.rooms.append(room)
    rmno = m.room_of(room)
    assert rmno == ROOMOFFSET
    for y in range(1, 4):
        for x in range(1, 5):
            m.tiles[y][x].roomno = rmno
    sel = selection_from_mkroom(m, room)
    assert sel.numpoints() == 12
    # an edge square is excluded (C's !levl[x][y].edge gate)
    m.tiles[1][4].edge = True
    assert selection_from_mkroom(m, room).numpoints() == 11
    # C's NULL room falls back to the coder's open room; the port has no
    # ambient coder -> an explicit None is the empty selection
    assert selection_from_mkroom(m, None).numpoints() == 0


def test_force_newsyms_updates_only_the_set_points_memory():
    """C: selection_force_newsyms walks the set points and calls
    newsym_force; the port's display.newsym is the whole update (no
    glyph buffer), so the observable is the hero's memory."""
    from core.vision import vision_recalc

    w = make_world(map=make_map(WID, HEI))
    w.hero.pos = (6, 4)
    vision_recalc(w)  # the hero's could-see array (can_see's input)
    sel = _set((5, 4))
    sel.force_newsyms(w)
    assert w.map.tile_at((5, 4)).glyph != GLYPH_UNEXPLORED
    assert w.map.tile_at((7, 4)).glyph == GLYPH_UNEXPLORED


def test_match_builds_a_selection_of_the_matching_centres():
    """C: nhlsel.c#l_selection_match (681-720) -- a NEW selection over the
    whole map; each set point is a square where the fragment matches
    with its CENTRE there (C's mapfrag_match)."""
    walls = [
        (4, 3),
        (5, 3),
        (6, 3),
        (4, 4),
        (6, 4),
        (4, 5),
        (5, 5),
        (6, 5),
    ]
    m = make_map(WID, HEI, walls=walls)
    sel = _sel().match(m, "www\nw.w\nwww")
    assert list(sel.iterate()) == [(5, 4)]
    # no match at all: the empty selection (C's whole-map bounds sentinel)
    assert _sel().match(m, "#").numpoints() == 0


def test_match_rejects_an_even_fragment_with_cs_message():
    """C's nhl_error(mapfrag_error(mf)): the two fragments C refuses."""
    m = make_map(WID, HEI)
    with pytest.raises(ValueError, match="odd height and width"):
        _sel().match(m, "..\n..")
    with pytest.raises(ValueError, match="center must be valid terrain"):
        _sel().match(m, "xxx")
