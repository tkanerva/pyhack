"""Pins for core/getpos.py -- the coordinate prompt's data model and
pure helpers (C: src/getpos.c).

What is pinned: the GLOC / GFILTER / GPCOORDS tables, the direction
pair (xytodir / directionname, cmd.c 3855 / 4321), dxdy_to_dist_descr,
coord_desc's five formats, truncate_to_map's diagonal clamping,
cmp_coord_distu's ordering, gloc_filter_classify_glyph + the cmap class
predicates (sym.h), the area filter's flood fill (gloc_filter_init /
floodfill / done), known_vibrating_square_at, gather_locs_interesting's
six classes and gather_locs' nearest-first order, the valid-target
callback (mapxy_valid / getpos_getvalids_selection), and the hilite
state pair (getpos_sethilite / getpos_toggle_hilite_state /
getpos_refresh).
"""

from conftest import make_map, make_monster, make_trap, make_world

from core import getpos
from core.display import back_to_glyph, docrt, glyph_at, map_background
from core.glyph import (
    GLYPH_MONSTER,
    GLYPH_UNEXPLORED,
    Cmap,
    cmap_to_glyph,
    glyph_is_cmap,
    glyph_is_monster,
    glyph_to_cmap,
    is_cmap_corr,
    is_cmap_door,
    is_cmap_drawbridge,
    is_cmap_engraving,
    is_cmap_furniture,
    is_cmap_lava,
    is_cmap_room,
    is_cmap_trap,
    is_cmap_wall,
    is_cmap_water,
    objclass_to_glyph,
)
from core.objects_defs import ObjClass
from core.selection import Selection
from core.types import TerrainType, TrapType
from core.vision import can_see, vision_recalc


def _fill_sight(w) -> None:
    """The all-floor fixture's sight (the test_dogmove pattern)."""
    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _lit_map(width=12, height=8):
    """An all-floor map whose tiles are lit (so back_to_glyph answers
    S_room, not S_stone)."""
    m = make_map(width=width, height=height)
    for x in range(width):
        for y in range(height):
            m.tile_at((x, y)).lit = True
    return m


# ============================================================
# The tables (flag.h / getpos.c 117-134)
# ============================================================


def test_the_location_class_table_is_c_shaped():
    assert getpos.NUM_GLOCS == 6
    assert getpos.NUM_GFILTER == 3
    assert len(getpos.GLOC_DESCR) == getpos.NUM_GLOCS
    assert getpos.GLOC_DESCR[getpos.GLOC_MONS][0] == "any monsters"
    assert getpos.GLOC_DESCR[getpos.GLOC_OBJS][1] == "item"
    assert getpos.GLOC_DESCR[getpos.GLOC_DOOR][2] == "next/previous door or doorway"
    assert (
        getpos.GLOC_DESCR[getpos.GLOC_EXPLORE][3]
        == "locations next to unexplored locations"
    )
    assert getpos.GLOC_DESCR[getpos.GLOC_VALID][1] == "valid location"
    assert getpos.GLOC_FILTERTXT == ("", " in view", " in this area")


def test_the_whatis_coord_codes_are_cs():
    assert (
        getpos.GPCOORDS_NONE,
        getpos.GPCOORDS_MAP,
        getpos.GPCOORDS_COMPASS,
        getpos.GPCOORDS_COMFULL,
        getpos.GPCOORDS_SCREEN,
    ) == ("n", "m", "c", "f", "s")


def test_the_pick_keys_and_their_look_modes_are_cs():
    assert getpos.PICK_KEYS == (".", ",", ";", ":")
    assert (
        getpos.LOOK_TRADITIONAL,
        getpos.LOOK_QUICK,
        getpos.LOOK_ONCE,
        getpos.LOOK_VERBOSE,
    ) == (0, 1, 2, 3)
    assert len(getpos.GLOC_KEYS) == 2 * getpos.NUM_GLOCS
    assert getpos.GLOC_KEYS[2 * getpos.GLOC_MONS] == "m"
    assert getpos.GLOC_KEYS[2 * getpos.GLOC_MONS + 1] == "M"
    assert getpos.GLOC_KEYS[2 * getpos.GLOC_INTERESTING] == "a"
    assert getpos.GLOC_KEYS[2 * getpos.GLOC_VALID + 1] == "Z"
    assert (
        getpos.HiliteState.NORMAL_MAP,
        getpos.HiliteState.GOODPOS_SYMBOL,
        getpos.HiliteState.BACKGROUND,
    ) == (0, 1, 2)


# ============================================================
# The direction pair and the coordinate texts (cmd.c 3855 / 4321,
# getpos.c 556-635)
# ============================================================


def test_xytodir_and_directionname_are_cs():
    for dx, dy, name in (
        (1, 0, "east"),
        (-1, 0, "west"),
        (0, -1, "north"),
        (0, 1, "south"),
        (1, -1, "northeast"),
        (-1, -1, "northwest"),
        (1, 1, "southeast"),
        (-1, 1, "southwest"),
    ):
        assert getpos.directionname(getpos.xytodir(dx, dy)) == name
    # only a unit step is a direction
    assert getpos.xytodir(2, 0) == getpos.DIR_ERR
    assert getpos.xytodir(0, 0) == getpos.DIR_ERR
    assert getpos.directionname(getpos.DIR_ERR) == "invalid"
    assert getpos.directionname(getpos.DIR_DOWN) == "down"
    assert getpos.directionname(getpos.DIR_UP) == "up"
    assert getpos.directionname(10) == "invalid"


def test_dxdy_to_dist_descr_is_here_then_compass_then_distance():
    d = getpos.dxdy_to_dist_descr
    assert d(0, 0) == "here"
    assert d(1, 0) == "east"
    assert d(-1, -1) == "northwest"
    # not a unit step -> the distance form, dy first and then dx
    assert d(2, 0) == "2e"
    assert d(0, 3) == "3s"
    assert d(2, -3) == "3n,2e"
    assert d(-2, 3) == "3s,2w"
    # fulldir spells the compass words out
    assert d(2, -3, True) == "3north,2east"
    assert d(-2, 3, True) == "3south,2west"
    # C's 9999 clamp keeps its buffer safe
    assert d(10000, 0) == "9999e"
    assert d(0, -10000) == "9999n"


def test_coord_desc_has_the_five_whatis_coord_formats():
    w = make_world()  # the hero stands at (6, 4)
    assert getpos.coord_desc(w, 7, 4) == ""
    assert getpos.coord_desc(w, 7, 4, getpos.GPCOORDS_MAP) == "<7,4>"
    assert getpos.coord_desc(w, 7, 4, getpos.GPCOORDS_COMPASS) == "(east)"
    assert getpos.coord_desc(w, 6, 4, getpos.GPCOORDS_COMPASS) == "(here)"
    assert getpos.coord_desc(w, 4, 2, getpos.GPCOORDS_COMPASS) == "(2n,2w)"
    assert getpos.coord_desc(w, 4, 2, getpos.GPCOORDS_COMFULL) == "(2north,2west)"
    # the screen form: map line 0 is screen row 2, map column 1 is column 1
    assert getpos.coord_desc(w, 7, 4, getpos.GPCOORDS_SCREEN) == "[06,07]"


def test_truncate_to_map_clamps_and_eats_the_diagonal_component():
    m = make_map(width=12, height=8)  # x 1..11, y 0..7
    t = getpos.truncate_to_map
    assert t(6, 4, 1, 0, m) == (7, 4)
    assert t(6, 4, 1, 1, m) == (7, 5)
    assert t(6, 4, -1, -1, m) == (5, 3)
    # the right edge drops the x step (and with no y step there is no
    # diagonal to shorten)
    assert t(11, 4, 1, 0, m) == (11, 4)
    assert t(11, 4, 1, 1, m) == (11, 4)
    # the left edge is x == 1: column 0 is the never-drawn border
    assert t(1, 4, -1, 0, m) == (1, 4)
    assert t(1, 4, -1, 1, m) == (1, 4)
    # the bottom / top edges
    assert t(6, 7, 0, 1, m) == (6, 7)
    assert t(6, 7, 1, 1, m) == (6, 7)
    assert t(6, 0, 0, -1, m) == (6, 0)
    assert t(6, 0, -1, -1, m) == (6, 0)


def test_cmp_coord_distu_orders_nearest_then_y_then_x():
    hero = (6, 4)
    c = getpos.cmp_coord_distu
    assert c((6, 4), (7, 4), hero) < 0
    assert c((6, 4), (6, 4), hero) == 0
    # equal distance: the smaller y sorts first, then the smaller x
    assert c((5, 3), (7, 3), hero) < 0
    assert c((5, 5), (5, 3), hero) > 0
    # C's metric is max(|dx|, |dy|): a diagonal is one step away, so the
    # tie-break (y, then x) decides
    assert c((7, 5), (7, 4), hero) == 1
    assert c((7, 5), (5, 5), hero) == 2


# ============================================================
# The glyph class predicates and the classifier (sym.h, getpos.c 340-361)
# ============================================================


def test_the_cmap_class_predicates_are_cs_ranges():
    assert is_cmap_wall(Cmap.S_stone) and is_cmap_wall(Cmap.S_trwall)
    assert not is_cmap_wall(Cmap.S_ndoor)
    assert is_cmap_room(Cmap.S_room) and is_cmap_room(Cmap.S_darkroom)
    assert is_cmap_corr(Cmap.S_corr) and is_cmap_corr(Cmap.S_litcorr)
    # C's is_cmap_corr stops at S_litcorr: the room engraving is NOT one
    assert not is_cmap_corr(Cmap.S_engrcorr)
    assert is_cmap_engraving(Cmap.S_engrcorr)
    assert is_cmap_door(Cmap.S_vodoor) and is_cmap_door(Cmap.S_hcdoor)
    assert is_cmap_drawbridge(Cmap.S_vodbridge)
    assert is_cmap_drawbridge(Cmap.S_hcdbridge)
    assert is_cmap_furniture(Cmap.S_upstair) and is_cmap_furniture(Cmap.S_fountain)
    assert is_cmap_water(Cmap.S_pool) and is_cmap_water(Cmap.S_water)
    assert is_cmap_lava(Cmap.S_lava) and is_cmap_lava(Cmap.S_lavawall)
    assert is_cmap_trap(Cmap.S_arrow_trap) and is_cmap_trap(Cmap.S_trapped_chest)
    assert not is_cmap_trap(int(Cmap.S_trapped_chest) + 1)


def test_glyph_to_cmap_and_the_monster_sentinel():
    assert glyph_to_cmap(cmap_to_glyph(Cmap.S_corr)) == Cmap.S_corr
    # a non-cmap glyph answers S_stone (the glyph_to_objclass fallback)
    assert glyph_to_cmap(GLYPH_UNEXPLORED) == Cmap.S_stone
    assert glyph_is_monster(GLYPH_MONSTER)
    assert not glyph_is_monster(GLYPH_UNEXPLORED)
    assert not glyph_is_cmap(GLYPH_MONSTER)


def test_gloc_filter_classify_glyph_classifies_the_terrain():
    g = cmap_to_glyph
    classify = getpos.gloc_filter_classify_glyph
    assert classify(g(Cmap.S_room)) == 1
    assert classify(g(Cmap.S_altar)) == 1  # furniture is floor
    assert classify(g(Cmap.S_vwall)) == 2
    assert classify(g(Cmap.S_tree)) == 2
    assert classify(g(Cmap.S_corr)) == 3
    assert classify(g(Cmap.S_pool)) == 4
    assert classify(g(Cmap.S_lava)) == 5
    # doors, traps and the non-cmap glyphs are none of the classes
    assert classify(g(Cmap.S_ndoor)) == 0
    assert classify(g(Cmap.S_arrow_trap)) == 0
    assert classify(GLYPH_UNEXPLORED) == 0
    assert classify(GLYPH_MONSTER) == 0


# ============================================================
# glyph_at (display.c 2519-2523) -- what the map SHOWS
# ============================================================


def test_glyph_at_shows_a_visible_monster_else_the_memory():
    w = make_world(monsters=[make_monster("goblin", pos=(8, 4))])
    _fill_sight(w)
    assert glyph_at(w, (8, 4)) == GLYPH_MONSTER
    # an empty square answers the memory (still unexplored here)
    assert glyph_at(w, (3, 1)) == GLYPH_UNEXPLORED
    map_background(w, (3, 1))
    assert glyph_at(w, (3, 1)) == back_to_glyph(w, (3, 1))


def test_glyph_at_needs_sight_for_the_monster():
    w = make_world(monsters=[make_monster("goblin", pos=(8, 4))])
    # no vision_recalc: nothing is in sight, so no monster shows
    assert glyph_at(w, (8, 4)) == GLYPH_UNEXPLORED


# ============================================================
# gather_locs_interesting / gather_locs (getpos.c 437-554)
# ============================================================


def test_gather_locs_puts_the_hero_first_and_sorts_nearest_first():
    w = make_world(
        monsters=[
            make_monster("goblin", pos=(8, 4)),
            make_monster("orc", pos=(6, 6)),
        ]
    )
    _fill_sight(w)
    locs = getpos.gather_locs(w, getpos.GLOC_MONS)
    # the hero's own square is always in the list and always first
    assert locs[0] == (6, 4)
    # (8,4) and (6,6) are both two steps away: the smaller y comes first
    assert locs == [(6, 4), (8, 4), (6, 6)]


def test_gather_locs_objects_are_the_remembered_object_glyphs():
    m = make_map()
    m.tile_at((3, 1)).glyph = objclass_to_glyph(ObjClass.SCROLL)
    # the port's object block is per class: the ROCK class's glyph is how
    # C's boulder / rock exclusion reads
    m.tile_at((4, 1)).glyph = objclass_to_glyph(ObjClass.ROCK)
    w = make_world(map=m)
    assert getpos.gather_locs(w, getpos.GLOC_OBJS) == [(6, 4), (3, 1)]


def test_gather_locs_doors_find_the_doorway_symbols():
    m = make_map()
    m.tile_at((3, 1)).glyph = cmap_to_glyph(Cmap.S_vodoor)
    m.tile_at((4, 1)).glyph = cmap_to_glyph(Cmap.S_ndoor)  # a broken doorway
    m.tile_at((5, 1)).glyph = cmap_to_glyph(Cmap.S_room)
    w = make_world(map=m)
    assert getpos.gather_locs(w, getpos.GLOC_DOOR) == [(6, 4), (3, 1), (4, 1)]


def test_gather_locs_explore_needs_an_unexplored_neighbour():
    m = make_map()
    m.tile_at((3, 1)).glyph = cmap_to_glyph(Cmap.S_room)
    w = make_world(map=m)
    # the neighbours are still unexplored (the default memory)
    assert (3, 1) in getpos.gather_locs(w, getpos.GLOC_EXPLORE)
    # with every square explored, nothing is an explore target
    for x in range(m.width):
        for y in range(m.height):
            m.tile_at((x, y)).glyph = cmap_to_glyph(Cmap.S_room)
            m.tile_at((x, y)).seenv = 0xFF
    assert getpos.gather_locs(w, getpos.GLOC_EXPLORE) == [(6, 4)]


def test_gather_locs_interesting_skips_walls_rooms_and_unexplored():
    w = make_world()
    # every square's memory is unexplored: only the hero's own spot
    assert getpos.gather_locs(w, getpos.GLOC_INTERESTING) == [(6, 4)]
    # a remembered wall is not interesting
    w.map.tile_at((3, 1)).glyph = cmap_to_glyph(Cmap.S_vwall)
    assert getpos.gather_locs(w, getpos.GLOC_INTERESTING) == [(6, 4)]
    # a fountain is
    w.map.tile_at((4, 1)).glyph = cmap_to_glyph(Cmap.S_fountain)
    assert getpos.gather_locs(w, getpos.GLOC_INTERESTING) == [(6, 4), (4, 1)]


def test_the_view_filter_limits_the_targets_to_what_the_hero_sees():
    w = make_world()
    w.map.tile_at((3, 1)).glyph = cmap_to_glyph(Cmap.S_fountain)
    # no vision_recalc: nothing is in sight, so only the hero's spot
    assert getpos.gather_locs(w, getpos.GLOC_INTERESTING, getpos.GFILTER_VIEW) == [
        (6, 4)
    ]
    _fill_sight(w)
    assert can_see(w, (3, 1))
    assert getpos.gather_locs(w, getpos.GLOC_INTERESTING, getpos.GFILTER_VIEW) == [
        (6, 4),
        (3, 1),
    ]


def test_gather_locs_monsters_skip_a_long_worms_tail_squares():
    from core import worm as worm_mod
    from core.monst import MONS
    from core.monst_defs import PM_LONG_WORM
    from core.types import Wseg

    ptr = MONS[PM_LONG_WORM]
    wm = make_monster(
        "long_worm",
        pos=(8, 4),
        mdata=ptr,
        mnum=ptr.pmidx,
        hp=20,
        max_hp=20,
        ac=ptr.ac or 10,
        m_lev=5,
    )
    w = make_world(monsters=[wm])
    _fill_sight(w)
    wm.wormno = worm_mod.get_wormno(w)
    worm_mod.initworm(w, wm, 0)
    # hang two tail segments behind the head: (7, 5) -> (8, 5) -> head
    slot = w.worms[wm.wormno]
    node = slot.head
    for sq in ((8, 5), (7, 5)):
        seg = Wseg(wx=sq[0], wy=sq[1])
        seg.nseg = node
        node = seg
    slot.tail = node
    _fill_sight(w)
    # the head's square is a monster target, the tail squares are not
    # (C excludes the two long-worm-tail glyphs, getpos.c 458-460)
    assert getpos.gather_locs(w, getpos.GLOC_MONS) == [(6, 4), (8, 4)]
    # an interesting sweep still finds them (a tail is not wall / room)
    assert (8, 5) in getpos.gather_locs(w, getpos.GLOC_INTERESTING)


def test_known_vibrating_square_needs_the_invocation_pos_and_a_seen_trap(monkeypatch):
    w = make_world(traps=[make_trap(TrapType.VIBRATING_SQUARE, pos=(3, 1), id="vib_0")])
    # not the invocation position -> False even with the trap there
    assert getpos.known_vibrating_square_at(w, 3, 1) is False
    monkeypatch.setattr(
        getpos, "invocation_pos", lambda world, map_, pos: pos == (3, 1)
    )
    # the trap is there, but the hero has not seen it yet
    assert getpos.known_vibrating_square_at(w, 3, 1) is False
    w.traps["vib_0"].seen = True
    assert getpos.known_vibrating_square_at(w, 3, 1) is True
    # the invocation position without a trap on it
    assert getpos.known_vibrating_square_at(w, 4, 1) is False


# ============================================================
# The valid-target callback and the hilite state (getpos.c 40-115)
# ============================================================


def test_the_valid_target_callback_gates_mapxy_valid_and_gather_locs():
    w = make_world()
    assert getpos.mapxy_valid(w, 3, 1) is False

    def valid(x, y):
        return (x, y) == (3, 1)

    getpos.getpos_sethilite(w, None, valid)
    assert getpos.mapxy_valid(w, 3, 1) is True
    assert getpos.mapxy_valid(w, 4, 1) is False
    assert getpos.gather_locs(w, getpos.GLOC_VALID) == [(6, 4), (3, 1)]
    # GLOC_VALID without a callback falls through to GLOC_INTERESTING
    getpos.getpos_sethilite(w, None, None)
    assert getpos.mapxy_valid(w, 3, 1) is False
    assert getpos.gather_locs(w, getpos.GLOC_VALID) == [(6, 4)]


def test_the_hilite_state_toggles_between_two_states():
    w = make_world()
    calls = []
    getpos.getpos_sethilite(w, lambda on: calls.append(on), None)
    assert w.getpos_state.hilite_state == getpos.HiliteState.NORMAL_MAP
    getpos.getpos_toggle_hilite_state(w)
    assert w.getpos_state.hilite_state == getpos.HiliteState.GOODPOS_SYMBOL
    assert calls == [True]
    getpos.getpos_toggle_hilite_state(w)
    assert w.getpos_state.hilite_state == getpos.HiliteState.NORMAL_MAP
    assert calls == [True, False]


def test_the_hilite_state_has_three_modes_with_background_colours():
    w = make_world()
    calls = []
    getpos.getpos_sethilite(w, lambda on: calls.append(on), lambda x, y: True, True)
    # the background-colour option makes BACKGROUND the default state
    assert w.getpos_state.hilite_state == getpos.HiliteState.BACKGROUND
    assert w.getpos_state.default_hilite_state == getpos.HiliteState.BACKGROUND
    getpos.getpos_toggle_hilite_state(w, True)  # BACKGROUND -> NORMAL_MAP
    assert w.getpos_state.hilite_state == getpos.HiliteState.NORMAL_MAP
    getpos.getpos_toggle_hilite_state(w, True)  # NORMAL_MAP -> GOODPOS_SYMBOL
    assert w.getpos_state.hilite_state == getpos.HiliteState.GOODPOS_SYMBOL
    assert calls == [True]


def test_getpos_refresh_drops_the_temporary_symbol():
    w = make_world()
    calls = []
    getpos.getpos_sethilite(w, lambda on: calls.append(on), lambda x, y: True)
    getpos.getpos_toggle_hilite_state(w)  # -> GOODPOS_SYMBOL, callback True
    assert calls == [True]
    getpos.getpos_refresh(w)
    assert calls == [True, False]
    assert w.getpos_state.hilite_state == getpos.HiliteState.NORMAL_MAP


def test_getpos_getvalids_selection_marks_the_valid_squares():
    sel = Selection(12, 8)
    getpos.getpos_getvalids_selection(sel, lambda x, y: (x, y) == (3, 1))
    assert sel.getpoint(3, 1) == 1
    assert sel.numpoints() == 1
    # C's loop starts at x = 1: column 0 is never marked
    sel2 = Selection(12, 8)
    getpos.getpos_getvalids_selection(sel2, lambda x, y: x == 0)
    assert sel2.numpoints() == 0
    # a missing selection or callback is a no-op
    getpos.getpos_getvalids_selection(None, lambda x, y: True)
    getpos.getpos_getvalids_selection(sel, None)


# ============================================================
# The area filter's flood fill (getpos.c 340-419)
# ============================================================


def test_the_area_filter_is_inert_without_the_area_filter():
    w = make_world()
    getpos.gloc_filter_init(w)
    assert w.getpos_state.gloc_filter_map is None


def _seen_world_with_a_pool_column():
    """A lit all-floor map whose column x=10 is water, every square in
    sight (so the flood's seenv gate passes)."""
    m = _lit_map()
    for y in range(m.height):
        m.tile_at((10, y)).typ = TerrainType.POOL
    w = make_world(map=m)
    _fill_sight(w)
    docrt(w)
    return w


def test_the_area_filter_floods_only_the_same_terrain_class():
    w = _seen_world_with_a_pool_column()
    getpos.gloc_filter_init(w, getpos.GFILTER_AREA)
    sel = w.getpos_state.gloc_filter_map
    assert sel is not None
    # the hero's floor area reaches (9, 4) but not across the pool column
    assert sel.getpoint(6, 4) == 1
    assert sel.getpoint(9, 4) == 1
    assert sel.getpoint(10, 4) == 0
    assert sel.getpoint(11, 4) == 0
    # the pool column itself floods from its own square
    getpos.gloc_filter_floodfill(w, 10, 4)
    sel = w.getpos_state.gloc_filter_map
    assert sel is not None
    assert sel.getpoint(10, 4) == 1
    assert sel.getpoint(10, 0) == 1
    assert sel.getpoint(9, 4) == 0
    # gloc_filter_done drops the selection
    getpos.gloc_filter_done(w)
    assert w.getpos_state.gloc_filter_map is None


def test_the_area_filter_keeps_unseen_squares_out():
    w = _seen_world_with_a_pool_column()
    # (9, 4) has never been seen (seenv 0) -> never part of the area
    w.map.tile_at((9, 4)).seenv = 0
    getpos.gloc_filter_init(w, getpos.GFILTER_AREA)
    sel = w.getpos_state.gloc_filter_map
    assert sel is not None
    assert sel.getpoint(8, 4) == 1
    assert sel.getpoint(9, 4) == 0


def test_the_area_filter_starts_on_the_doorways_far_side():
    m = _lit_map()
    m.tile_at((5, 4)).typ = TerrainType.DOOR  # the hero's own square
    m.tile_at((6, 4)).typ = TerrainType.POOL  # the side he is stepping to
    w = make_world(map=m)
    w.hero.pos = (5, 4)
    _fill_sight(w)
    docrt(w)
    # a step east: the flood starts on (6, 4) -- the pool on the far side
    getpos.gloc_filter_init(w, getpos.GFILTER_AREA, 1, 0)
    sel = w.getpos_state.gloc_filter_map
    assert sel is not None
    assert sel.getpoint(6, 4) == 1
    assert sel.getpoint(4, 4) == 0
    # with no direction C's own TODO leaves the selection empty
    getpos.gloc_filter_done(w)
    getpos.gloc_filter_init(w, getpos.GFILTER_AREA, 0, 0)
    sel = w.getpos_state.gloc_filter_map
    assert sel is not None
    assert sel.numpoints() == 0


def test_the_area_filter_gather_uses_the_hero_area():
    w = _seen_world_with_a_pool_column()
    # a remembered fountain far away, outside the hero's floor area
    w.map.tile_at((11, 4)).glyph = cmap_to_glyph(Cmap.S_fountain)
    locs = getpos.gather_locs(w, getpos.GLOC_INTERESTING, getpos.GFILTER_AREA)
    assert (11, 4) not in locs
    # (GLOC_INTERESTING is filtered by the area too -- the hero's square
    # is always in the list)
    assert locs[0] == (6, 4)
    # the selection is dropped after the gather
    assert w.getpos_state.gloc_filter_map is None
