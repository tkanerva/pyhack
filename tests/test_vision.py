"""Tests for core/vision.py -- the port of src/vision.c.

Vision is an algorithm, so the high-value tests are algorithmic:
clear_path() (the Bresenham line of sight, vision.c 1613-1636 over the
_q1.._q4_path quadrants at 1419-1601) is checked EXHAUSTIVELY against an
independent transcription of those four quadrants on whole maps, and the
could_see field (Algorithm C: view_from / right_side / left_side,
vision.c 1665-2091) against hand-computed tile sets.  The gameplay
wiring (monsters pursuing the hero through step()) is covered in
tests/test_step.py.

Two PORT MODELS this file pins, neither of which is a C rule:

  * the IN_SIGHT decision is C's lit/TEMP_LIT rule (vision.c 703,
    755-784), landed in PLAN-LIGHT phase B2: C keeps two separate bits
    per square (IN_SIGHT / COULD_SEE, vision.h 28-29) and
    vision_recalc() only sets IN_SIGHT where the square is COULD_SEE
    *and* lit or TEMP_LIT (plus the door/wall neighbour rule at
    760-784) -- see test_can_see_matches_could_see_on_a_fully_lit_map.
    The xray/night-vision circle (vision.c 670-698) is still unported.
  * the map is a plain `width` x `height` rectangle of real tiles,
    where C's grid has an unusable column 0 (vision_reset() starts its
    row scan at x = 1 because "location (0,y) is always stone",
    vision.c 228-232).  A source *in* column 0 therefore sees one
    square more here than C's boundary hack (`!scol ? 0 : ...`,
    vision.c 2037-2043) allows -- see
    test_do_clear_area_non_hero_center_runs_view_from.
"""

from core.types import DoorMask, Item, ObjectType, Tile, TerrainType
from core.vision import (
    can_see,
    clear_path,
    could_see,
    do_clear_area,
    m_can_see,
    m_can_see_u,
    set_tile,
    unblock_point,
    vision_recalc,
    vision_reset,
)
from conftest import make_hero, make_map, make_monster, make_world

# ------------------------------------------------------------
# Independent line-of-sight oracle (for the exhaustive tests)
# ------------------------------------------------------------


def _los_tiles(a, b):
    """The tiles C's q?_path() checks STRICTLY BETWEEN a and b -- an
    independent transcription of the C do-while Bresenham (vision.c's
    q1..q4_path), written plainly so it can serve as the reference for
    the ported q?_path functions.

    This is the RASTERIZED line NetHack uses, not the true
    centre-to-centre segment: a shallow line can clip a wall tile's
    corner sliver that the raster never steps into (e.g. (0,0)->(7,2)
    clips (5,2)'s lower-left corner without ever stepping onto it), so
    the true-segment geometry is the wrong oracle.  Corner cutting is
    part of the algorithm: a diagonal step never checks the corner
    tiles.  Endpoints are never checked.
    """
    x, y = a
    tx, ty = b
    if (x, y) == (tx, ty):
        # clear_path() shortcuts the same-square case to TRUE
        # (vision.c 1626-1627); nothing is ever tested.
        return []
    if tx > x:
        sx = 1
        dx = tx - x
    else:
        sx = -1
        dx = x - tx
    if ty < y:  # up (q1 / q2)
        sy = -1
        dy = y - ty
    else:  # down or level (q3 / q4)
        sy = 1
        dy = ty - y
    out = []
    if dy > dx:
        err = 2 * dx - dy
        for _ in range(dy - 1):
            if err >= 0:
                x += sx
                err -= 2 * dy
            y += sy
            err += 2 * dx
            out.append((x, y))
    else:
        err = 2 * dy - dx
        for _ in range(dx - 1):
            if err >= 0:
                y += sy
                err -= 2 * dx
            x += sx
            err += 2 * dy
            out.append((x, y))
    return out


def _test_maps():
    maps = [
        make_world(),  # open 12x8
        make_world(map=make_map(walls=((4, 3), (4, 4), (5, 2), (7, 5), (8, 3)))),
        make_world(
            map=make_map(width=5, height=5, walls=((2, 0), (2, 1), (2, 3), (2, 4))),
            hero=make_hero(pos=(0, 2)),
        ),
    ]
    # a closed door in an otherwise stone column
    wdoor = make_world(
        map=make_map(walls=[(5, y) for y in range(1, 8)]), hero=make_hero(pos=(2, 4))
    )
    set_tile(wdoor, (5, 4), Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED))
    maps.append(wdoor)
    return maps


def test_clear_path_matches_reference_exhaustively():
    """Every tile pair on several maps: clear_path() must agree with
    the independent transcription of C's q?_path() (every tile the
    rasterized line steps through, strictly between the endpoints,
    is clear).  C's `is_clear(row, col)` is just `viz_clear_rows[col]`
    (vision.c 1162), i.e. "this square does not block" -- the table
    vision_reset() digs out of the terrain, the boulders and the
    light-blocking monsters (vision.c 228-261), which is the same
    `map.viz_clear` read here."""
    for w in _test_maps():
        vision_reset(w)
        tiles = [(x, y) for y in range(w.map.height) for x in range(w.map.width)]
        for a in tiles:
            for b in tiles:
                blocked = any(not w.map.viz_clear[y][x] for (x, y) in _los_tiles(a, b))
                assert clear_path(w, a, b) == (not blocked), (a, b, _los_tiles(a, b))


def test_clear_path_trivial_cases():
    w = make_world()
    vision_reset(w)
    assert clear_path(w, (6, 4), (6, 4))  # same point: always clear
    assert clear_path(w, (6, 4), (7, 4))  # adjacent: nothing between
    assert clear_path(w, (7, 4), (6, 4))  # symmetric
    set_tile(w, (7, 4), Tile(typ=TerrainType.STONE))
    assert not clear_path(w, (6, 4), (8, 4))  # wall strictly between
    assert clear_path(w, (6, 4), (7, 4))  # wall at the ENDPOINT: visible
    assert clear_path(w, (7, 4), (8, 4))  # endpoints are never checked


# ------------------------------------------------------------
# Algorithm C (the hero's could_see field)
# ------------------------------------------------------------


def test_algorithm_c_wall_with_gap():
    """Hand-computed field of view: a stone column x=2 with a single
    gap at (2,2), hero at the left edge (0,2).  The hero sees the left
    half, the wall faces, the gap row straight through -- and nothing
    on the right half above/below the gap row.

    That is Algorithm C at work (view_from() with range 0, i.e. no
    circle -- vision_recalc() 624-626 -- then right_side()/left_side()
    1665-1985).  The wall faces come in because the far side of an
    opening is marked as seen up to right_ptrs[]/left_ptrs[] (the "jump
    to the far side of a stone wall" arms, 1711-1741 / 1893-1911),
    while a raster stops at the first wall square (q?_path's is_clear
    test) -- which is why the gap row reaches x=4 and the others stop at
    the wall.

        . . # . .
        . . # . .
        @ . . . .
        . . # . .
        . . # . .
    """
    w = make_world(
        map=make_map(width=5, height=5, walls=((2, 0), (2, 1), (2, 3), (2, 4))),
        hero=make_hero(pos=(0, 2)),
    )
    vision_recalc(w)
    expected = {
        (0, 0),
        (1, 0),
        (2, 0),
        (0, 1),
        (1, 1),
        (2, 1),
        (0, 2),
        (1, 2),
        (2, 2),
        (3, 2),
        (4, 2),
        (0, 3),
        (1, 3),
        (2, 3),
        (0, 4),
        (1, 4),
        (2, 4),
    }
    got = {(x, y) for y in range(5) for x in range(5) if could_see(w, (x, y))}
    assert got == expected


def test_can_see_matches_could_see_on_a_fully_lit_map():
    """A fully lit map: can_see() == could_see() exactly.

    C: the two are different bits (vision.h 28-29) and vision_recalc()
    sets IN_SIGHT only for (a) squares inside the night/xray-vision
    circles (u.nv_range starts at 1, u_init.c 1019; vision.c 670-698)
    and (b) COULD_SEE squares that are `lit` or carry light.c's
    TEMP_LIT bit (755-756, 786-787), plus the one-sided wall/door hack
    at 760-784.  The PLAN-LIGHT phase B2 switch-over landed (b): with
    every tile lit, every COULD_SEE cell is IN_SIGHT too (the wall
    tiles here are STONE, so the 760-784 neighbour rule does not
    bite).  Both queries return the raw bit (IN_SIGHT / COULD_SEE),
    so compare as booleans."""
    m = make_map(width=5, height=5, walls=((2, 0), (2, 1), (2, 3), (2, 4)))
    for row in m.tiles:
        for tile in row:
            tile.lit = True
    w = make_world(map=m, hero=make_hero(pos=(0, 2)))
    vision_recalc(w)
    for y in range(5):
        for x in range(5):
            assert bool(can_see(w, (x, y))) == bool(could_see(w, (x, y)))


def test_hero_view_follows_the_hero():
    w = make_world(map=make_map(walls=((7, 5),)))
    vision_recalc(w)
    assert could_see(w, (9, 4))  # clear line of sight along row 4
    w.hero.pos = (9, 6)  # (step() moves the hero this way)
    vision_recalc(w)
    assert could_see(w, (9, 6))  # own tile
    assert could_see(w, (8, 6))  # adjacent
    # the raster from (9,6) back to (6,4) steps through (7,5), the wall
    assert not could_see(w, (6, 4))  # old spot, now behind the wall


# ------------------------------------------------------------
# Blocking: doors, boulders
# ------------------------------------------------------------
def test_closed_door_blocks_sight_and_open_door_does_not():
    """C: does_block() (vision.c 153-202) blocks a DOOR only while
    `doormask & (D_CLOSED | D_LOCKED | D_TRAPPED)` (166-169); IS_DOOR is
    not IS_OBSTRUCTED (DOOR = 23 is past POOL, rm.h 119) and an open
    door carries D_ISOPEN, so it is see-through.  C maintains the tables
    incrementally at the transition: the hero's open is
    `doormask = D_ISOPEN; ... recalc_block_point()` (lock.c 913-915),
    the close is `doormask = D_CLOSED; ... block_point()`
    (lock.c 1041-1043), a monster's is recalc_block_point()
    (monmove.c 1528-1536).  The port's set_tile() is that step."""
    walls = [(5, y) for y in range(1, 8)]
    w = make_world(map=make_map(walls=walls), hero=make_hero(pos=(2, 4)))
    set_tile(w, (5, 4), Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED))
    vision_recalc(w)
    assert could_see(w, (4, 4))  # up to the door
    assert could_see(w, (5, 4))  # the door itself (endpoint)
    assert not could_see(w, (6, 4))  # behind the closed door
    set_tile(w, (5, 4), Tile(typ=TerrainType.DOOR, door_mask=DoorMask.ISOPEN))
    vision_recalc(w)
    assert could_see(w, (6, 4))  # through the open door
    assert could_see(w, (10, 4))


def test_door_sight_blocking_follows_the_doormask():
    """The blocking half of does_block()'s door test, one mask bit at a
    time (vision.c 167-168): D_CLOSED, D_LOCKED and D_TRAPPED block,
    every other door state is a gap you can see through.  Only states C
    really produces are used -- a trapped door is also closed or locked
    (mklev's dosdoor, sp_lev.c 1730-1735), never merely trapped."""
    walls = [(5, y) for y in range(1, 8)]
    doors = (
        (DoorMask(0), False),  # D_NODOOR: an empty doorway
        (DoorMask.BROKEN, False),  # chewed/dug away (hack.c 805)
        (DoorMask.ISOPEN, False),
        (DoorMask.CLOSED, True),
        (DoorMask.LOCKED, True),
        (DoorMask.CLOSED | DoorMask.TRAPPED, True),
        (DoorMask.LOCKED | DoorMask.TRAPPED, True),
    )
    for mask, blocks in doors:
        w = make_world(map=make_map(walls=walls), hero=make_hero(pos=(2, 4)))
        set_tile(w, (5, 4), Tile(typ=TerrainType.DOOR, door_mask=mask))
        vision_recalc(w)
        assert could_see(w, (5, 4)), mask  # the door square itself is seen
        assert could_see(w, (6, 4)) != blocks, mask


def test_boulder_blocks_sight_until_moved():
    """C: "Boulders block light" -- does_block() walks the square's
    object chain for a BOULDER (vision.c 181-184), so it is a per-square
    fact, not a terrain one.  C keeps the table in step with the pile:
    place_object() blocks a square that had no boulder yet (mkobj.c
    2346-2349) and remove_object() runs recalc_block_point() for a
    departing boulder (mkobj.c 2522-2533), which is unblock_point()
    (vision.c 899-907)."""
    w = make_world()
    boulder = Item(id="boulder_0", otype=ObjectType.BOULDER, name="Boulder", pos=(7, 4))
    w.items["boulder_0"] = boulder
    vision_reset(w)
    vision_recalc(w)
    assert could_see(w, (7, 4))  # the boulder tile: endpoint, visible
    assert not could_see(w, (8, 4))  # behind the boulder
    boulder.pos = None  # picked up
    unblock_point(w, (7, 4))
    vision_recalc(w)
    assert could_see(w, (8, 4))


# ------------------------------------------------------------
# Monster sight
# ------------------------------------------------------------


def test_corner_cut_line_of_sight():
    """A single diagonal step never checks the corner: the goblin at
    (7,3) is visible from the hero's (6,4) even with a wall at (7,4),
    because no square lies strictly between the two (q1_path has an
    empty loop), while the goblin at (9,4) is not -- that raster steps
    onto the wall at (7,4).

    C's m_canseeu(m) is `(!Invis || perceives(m)) && !Underwater &&
    couldsee(m->mx, m->my)` (vision.h 45-53): the HERO's could-see
    field read at the monster's square, not a raster from the monster.
    The header states the assumption that the two agree ("Assumes that
    if the hero has a clear line of sight to the monster's location and
    the hero is visible, then monster can see the hero").  The port
    also folds in the monster's own blindness -- see the next test."""
    w = make_world(map=make_map(walls=((7, 4),)), monsters=[make_monster(pos=(7, 3))])
    vision_recalc(w)
    assert m_can_see_u(w, w.actors["goblin_0"])

    w2 = make_world(map=make_map(walls=((7, 4),)), monsters=[make_monster(pos=(9, 4))])
    vision_recalc(w2)
    assert not m_can_see_u(w2, w2.actors["goblin_0"])


def test_blind_monster_cannot_see():
    """PORT MODEL: the port's m_can_see()/m_can_see_u() test the
    monster's own blindness.  C does not -- m_cansee() is plain
    clear_path() and m_canseeu() reads the hero's could-see field
    (vision.h 42-53), both documented as assuming "the monster is not
    blind" -- so every caller supplies the missing `mtmp->mcansee &&`
    itself (monmove.c 181, priest.c 206, vault.c 1286, shk.c 4975,
    mon.c 4185).  A blind monster therefore still passes C's macros; it
    is the fused helper that answers no here."""
    w = make_world(monsters=[make_monster(pos=(8, 4), blind=3)])
    vision_recalc(w)
    goblin = w.actors["goblin_0"]
    assert not m_can_see_u(w, goblin)
    assert not m_can_see(w, goblin, (6, 4))


def test_a_blind_hero_could_still_see_but_sees_nothing():
    """C: vision.c's blind branch (548-583) -- view_from() still fills
    the could-see array ("so that monsters can see you, even if you
    can't see them") but nothing is marked IN_SIGHT, so can_see()
    answers no everywhere, the hero's own square included.

    The display then falls back on memory: newsym() draws the live
    square only `if (cansee(x, y))` and otherwise jumps to its
    show_mem arm (display.c 953, 1094-1096), and levl[].glyph is "what
    the hero thinks is there" (rm.h 160).  The port's display layer
    reads can_see() instead (tests/test_display.py)."""
    m = make_map()
    for row in m.tiles:
        for tile in row:
            tile.lit = True
    w = make_world(map=m, monsters=[make_monster(pos=(8, 4))])
    vision_recalc(w)
    assert can_see(w, (7, 4))
    assert m_can_see_u(w, w.actors["goblin_0"])

    w.hero.blind = 3
    vision_recalc(w)
    assert not can_see(w, (7, 4))
    assert could_see(w, (7, 4))  # the line of sight is still there
    assert m_can_see_u(w, w.actors["goblin_0"])


def test_an_invisible_hero_is_seen_only_by_a_perceiving_monster():
    """C: m_canseeu(m) (vision.h 50-53) -- ``(!Invis || perceives(m->data))``.
    core.props.hero_invis is C's Invis (the intrinsic Prop.INVIS or a
    worn item's oprop); perceives() is the monster's M1_SEE_INVIS."""
    from core.objects_defs import Prop
    from core.types import you

    w = make_world(monsters=[make_monster(pos=(8, 4))])
    vision_recalc(w)
    goblin = w.actors["goblin_0"]
    assert m_can_see_u(w, goblin)
    you(w.hero).intrinsics.add(Prop.INVIS)
    assert not m_can_see_u(w, goblin)

    from core.mondata import _pm
    from core.monst import MONS

    seer = make_monster(
        kind="master mind flayer",
        pos=(8, 4),
        hp=30,
        max_hp=30,
        ac=5,
        mdata=MONS[_pm("master mind flayer")],
    )
    w2 = make_world(monsters=[seer])
    vision_recalc(w2)
    you(w2.hero).intrinsics.add(Prop.INVIS)
    assert m_can_see_u(w2, w2.actors["master mind flayer_0"])


# ------------------------------------------------------------
# do_clear_area (the area-of-effect engine)
# ------------------------------------------------------------


def test_do_clear_area_hero_centered_uses_circle_offsets():
    """Radius 2 has the CIRCLE_DATA offsets (2, 2, 1) per row dy
    (circle_data[]/circle_start[] at vision.c 24-70; MAX_RADIUS is 15,
    vision.h 71).  The hero-centered branch walks that box and keeps a
    square only `if (couldsee(x, y))` (do_clear_area 2130-2146), which
    an open map never refuses; C panics outside 1..MAX_RADIUS and clamps
    min_x to 1, so it never reports column 0."""
    w = make_world()
    seen = []
    do_clear_area(w, (6, 4), 2, lambda x, y, a: seen.append((x, y)), None)
    expected = {
        (4, 4),
        (5, 4),
        (6, 4),
        (7, 4),
        (8, 4),
        (4, 3),
        (5, 3),
        (6, 3),
        (7, 3),
        (8, 3),
        (4, 5),
        (5, 5),
        (6, 5),
        (7, 5),
        (8, 5),
        (5, 2),
        (6, 2),
        (7, 2),
        (5, 6),
        (6, 6),
        (7, 6),
    }
    assert set(seen) == expected


def test_do_clear_area_non_hero_center_runs_view_from():
    """Not centered on the hero: C forwards the whole job to view_from()
    with the range circle as `limits` (do_clear_area 2113-2116), so the
    answer is the Algorithm C raster rather than a couldsee() filter.
    The corners of the 5x5 box are cut (dy=2 has offset 1).

    PORT MODEL at the map edge: C's column 0 is not a real square (the
    row scan starts at x=1 with `block = TRUE`, vision.c 228-232), so
    C's view_from from (0,0) answers seven tiles -- it loses (0,2),
    which is neither the source nor adjacent.  The port's map is a full
    rectangle of tiles, so (0,2) is reported too."""
    w = make_world()
    seen = []
    do_clear_area(w, (0, 0), 2, lambda x, y, a: seen.append((x, y)), None)
    expected = {(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2)}
    assert set(seen) == expected


def test_do_clear_area_respects_walls():
    """The hero-centered circle minus what couldsee() refuses.  The wall
    face itself is visible because view_from() begins the source row at
    left_ptrs[] -- "the first blocked point" (vision_reset 241-242) --
    not at the first open square, so (4,4) is could-see and (3,4),
    directly behind it, is not."""
    walls = [(4, y) for y in range(2, 7)]
    w = make_world(map=make_map(walls=walls))
    seen = []
    do_clear_area(w, (6, 4), 3, lambda x, y, a: seen.append((x, y)), None)
    assert (4, 4) in seen  # the wall face itself is visible
    assert (3, 4) not in seen  # behind the wall: not visible
    assert not any(x == 3 for x, y in seen)
