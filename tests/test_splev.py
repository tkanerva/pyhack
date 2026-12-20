"""PLAN-SPLEV phase 6: the `load_special` post passes (core.splev).

The pins for sp_lev.c's load_special (6463-6512) and the passes it calls
-- link_doors_rooms (1121-1142) / set_door_orientation (1041-1085) /
remove_boundary_syms (1015-1038) / map_cleanup (327-356) / solidify_map
(314-323) / flip_level (532-922) / ensure_way_out (5226-5265) -- plus
mkmaze.c's wallification (289-294) and detect.c's premap_detect
(2133-2159).  The rng stand-in is the constant one: these pins test the
WIRING (what moved, what was written, which square), not the stream
arithmetic.
"""

from __future__ import annotations

from conftest import make_map, make_monster, make_world
from core import splev as S
from core.des import Des
from core.display import SVALL
from core.region import Region
from core.selection import Selection
from core.types import (
    W_NONDIGGABLE,
    W_NONPASSWALL,
    ExclusionZone,
    Item,
    LevRegion,
    ObjectType,
    Room,
    ROOMOFFSET,
    Stairway,
    TerrainType,
    Tile,
    Trap,
    TrapType,
)


class _ZeroRng:
    """Every draw is the low one (the wiring pins -- no stream maths)."""

    def rn2(self, x):
        return 0

    def rn1(self, x, y):
        return y

    def rnd(self, x):
        return 1

    def randint(self, a, b):
        return a


class _OneRng:
    """Every draw is the high one (the flip-always control)."""

    def rn2(self, x):
        return 1


def _map(width=12, height=8, walls=()):
    """An all-ROOM grid with the given squares as STONE."""
    return make_map(width, height, walls=walls)


def _stone_map(width=12, height=8):
    """An all-STONE grid (C's wall passes want bare rock around them)."""
    return make_map(
        width, height, walls=[(x, y) for y in range(height) for x in range(width)]
    )


def _put(m, x, y, typ):
    m.tiles[y][x] = Tile(typ=typ)


def _item(item_id, pos):
    return Item(id=item_id, otype=ObjectType.WEAPON, name="dagger", pos=pos)


# ------------------------------------------------------------
# is_doorjoin / set_door_orientation (rm.h 122, sp_lev.c 1041-1085)
# ------------------------------------------------------------


def test_is_doorjoin_is_obstructed_or_irons():
    assert S.is_doorjoin(TerrainType.STONE)
    assert S.is_doorjoin(TerrainType.HWALL)
    assert S.is_doorjoin(TerrainType.IRONBARS)
    # ROOM / CORR are above POOL, so IS_OBSTRUCTED refuses them
    assert not S.is_doorjoin(TerrainType.ROOM)
    assert not S.is_doorjoin(TerrainType.CORR)


def test_set_door_orientation_is_horizontal_against_a_side_wall():
    # C 1064-1075's first test reads IS_WALL / IS_DOOR / SDOOR only --
    # NOT IRONBARS -- so a secret door beside a real wall is horizontal
    m = _stone_map()
    _put(m, 4, 4, TerrainType.SDOOR)
    # C 1084 is `(wleft || wright) && !(wup && wdown)`: the left/right
    # pair must answer, so a wall at (5, 4) -- wright -- does it.  In an
    # ALL-stone map the fallback never runs (every neighbour already
    # answers), which is why this pin needs no room at all.
    _put(m, 5, 4, TerrainType.HWALL)
    S.set_door_orientation(m, 4, 4)
    assert m.tile_at((4, 4)).horizontal is True


def test_set_door_orientation_is_vertical_when_up_and_down_both_answer():
    m = _stone_map()
    _put(m, 4, 4, TerrainType.SDOOR)
    _put(m, 4, 3, TerrainType.HWALL)
    _put(m, 4, 5, TerrainType.HWALL)
    S.set_door_orientation(m, 4, 4)
    # C 1084's `!(wup && wdown)`: both answer -> NOT horizontal
    assert m.tile_at((4, 4)).horizontal is False


def test_set_door_orientation_falls_back_to_the_implicit_wall():
    # the fallback arm needs a neighbour that is a DOORJOIN but NOT a
    # wall / door / sdoor -- IRONBARS is exactly that (rm.h 122's
    # `IS_OBSTRUCTED(typ) || typ == IRONBARS`, while C 1064-1075 tests
    # IS_WALL / IS_DOOR / SDOOR only).  Without the fallback the die
    # would answer FALSE; with it, horizontal.
    m = _map()
    _put(m, 4, 4, TerrainType.SDOOR)
    _put(m, 5, 4, TerrainType.IRONBARS)
    S.set_door_orientation(m, 4, 4)
    assert m.tile_at((4, 4)).horizontal is True


# ------------------------------------------------------------
# shared_with_room / maybe_add_door / link_doors_rooms (1088-1142)
# ------------------------------------------------------------


def test_link_doors_rooms_links_a_door_inside_the_room():
    m = _stone_map()
    room = Room(lx=4, ly=3, hx=6, hy=5)
    m.rooms.append(room)
    # stamp the room's floor the way topologize does
    for y in range(3, 6):
        for x in range(4, 7):
            _put(m, x, y, TerrainType.ROOM)
            m.tile_at((x, y)).roomno = ROOMOFFSET
    # a door in the room's wall ring -- inside_room's rectangle
    # (lx-1..hx+1 by ly-1..hy+1) reaches it
    _put(m, 5, 2, TerrainType.DOOR)

    S.link_doors_rooms(m)
    assert (5, 2) in room.doors
    assert (5, 2) in m.doors


def test_link_doors_rooms_sets_the_secret_door_orientation_on_the_way():
    # C 1130-1133: a door the MAP...ENDMAP section wrote without an
    # explicit DOOR directive still gets its horizontal bit here
    m = _stone_map()
    _put(m, 4, 4, TerrainType.SDOOR)
    _put(m, 5, 4, TerrainType.HWALL)  # a wall to the RIGHT
    S.link_doors_rooms(m)
    assert m.tile_at((4, 4)).horizontal is True


def test_shared_with_room_is_false_for_the_rooms_own_inside():
    m = _stone_map()
    room = Room(lx=4, ly=3, hx=6, hy=5)
    m.rooms.append(room)
    # the square carries the room's number AND is not an edge -> C 1095
    # answers FALSE straight away
    for y in range(3, 6):
        for x in range(4, 7):
            m.tile_at((x, y)).roomno = ROOMOFFSET
    assert not S.shared_with_room(m, 5, 4, room)


# ------------------------------------------------------------
# remove_boundary_syms (1015-1038)
# ------------------------------------------------------------


def test_remove_boundary_syms_clears_a_des_written_crosswall():
    m = _stone_map()
    _put(m, 4, 4, TerrainType.CROSSWALL)
    S.remove_boundary_syms(m, {(4, 4)})
    assert m.tile_at((4, 4)).typ == TerrainType.ROOM


def test_remove_boundary_syms_leaves_a_crosswall_the_des_never_wrote():
    m = _stone_map()
    _put(m, 4, 4, TerrainType.CROSSWALL)
    S.remove_boundary_syms(m, set())
    # the gate is the SpLev_Map bit, not the terrain
    assert m.tile_at((4, 4)).typ == TerrainType.CROSSWALL


def test_remove_boundary_syms_is_a_no_op_without_a_crosswall():
    m = _stone_map()
    _put(m, 4, 4, TerrainType.HWALL)
    # C's has_bounds scan is over the whole map: with no CROSSWALL
    # anywhere the clearing walk never runs
    S.remove_boundary_syms(m, set())
    assert m.tile_at((4, 4)).typ == TerrainType.HWALL


# ------------------------------------------------------------
# map_cleanup (327-356) / solidify_map (314-323)
# ------------------------------------------------------------


def test_map_cleanup_deletes_a_trap_on_lava_and_an_undestroyable_stays():
    m = _map()
    _put(m, 3, 3, TerrainType.LAVAPOOL)
    w = make_world(map=m)
    w.traps["t_rock"] = Trap(
        id="t_rock", trap_type=TrapType.BEAR_TRAP, pos=(3, 3), lev=1
    )
    w.traps["t_magic"] = Trap(
        id="t_magic", trap_type=TrapType.MAGIC_TRAP, pos=(3, 3), lev=1
    )
    S.map_cleanup(w, m)
    assert "t_rock" not in w.traps
    assert "t_magic" in w.traps


def test_map_cleanup_deletes_an_engraving_on_a_pool():
    from core.types import Engraving

    m = _map()
    _put(m, 3, 3, TerrainType.WATER)
    m.tile_at((3, 3)).engr = Engraving(text="Elbereth")
    w = make_world(map=m)
    S.map_cleanup(w, m)
    assert m.tile_at((3, 3)).engr is None


def test_map_cleanup_leaves_dry_ground_alone():
    m = _map()
    w = make_world(map=m)
    w.traps["t_rock"] = Trap(
        id="t_rock", trap_type=TrapType.BEAR_TRAP, pos=(3, 3), lev=1
    )
    S.map_cleanup(w, m)
    assert "t_rock" in w.traps


def test_solidify_map_marks_only_the_unwritten_stone():
    m = _stone_map()
    _put(m, 4, 4, TerrainType.ROOM)
    S.solidify_map(m, {(5, 5)})
    # both property bits land on the untouched rock
    assert m.tile_at((3, 3)).wall_info == W_NONDIGGABLE | W_NONPASSWALL
    # the square the des layer wrote keeps its state
    assert m.tile_at((5, 5)).wall_info == 0
    # and a ROOM square is not a stwall, so it is never marked either
    assert m.tile_at((4, 4)).wall_info == 0


# ------------------------------------------------------------
# the wall predicates (mkmaze.c 44-73)
# ------------------------------------------------------------


def test_iswall_is_false_out_of_bounds_and_false_for_stone():
    m = _map()
    assert not S.iswall(m, -1, 3)
    assert not S.iswall(m, 3, 3)  # ROOM is not a wall (IS_WALL)
    _put(m, 6, 3, TerrainType.LAVAWALL)
    _put(m, 7, 3, TerrainType.WATER)
    _put(m, 8, 3, TerrainType.IRONBARS)
    _put(m, 9, 3, TerrainType.SDOOR)
    _put(m, 10, 3, TerrainType.STONE)
    assert S.iswall(m, 6, 3)
    assert S.iswall(m, 7, 3)
    assert S.iswall(m, 8, 3)
    assert S.iswall(m, 9, 3)
    assert not S.iswall(m, 10, 3)  # STONE is NOT a wall


def test_iswall_or_stone_is_true_out_of_bounds():
    m = _map()
    assert S.iswall_or_stone(m, -1, 3)  # out of bounds IS stone
    _put(m, 6, 3, TerrainType.STONE)
    assert S.iswall_or_stone(m, 6, 3)
    assert S.is_solid(m, -1, 3)
    assert not S.is_solid(m, 3, 3)  # ROOM is not solid


# ------------------------------------------------------------
# extend_spine / wall_cleanup / fix_wall_spines (165-294)
# ------------------------------------------------------------


def test_extend_spine_refuses_when_the_perpendicular_pair_is_solid():
    # locale[3][3] indexed [column][row]; all wall/stone
    all_ws = [[True] * 3 for _ in range(3)]
    # east (dx=1) reads locale[1][0] / [1][2] / [2][0] / [2][2] -- all
    # wall/stone -> do NOT extend
    assert S.extend_spine(all_ws, True, 1, 0) == 0
    # with a ROOM at locale[1][0] (column 1, row 0) it DOES extend
    gap = [[True] * 3 for _ in range(3)]
    gap[1][0] = False
    assert S.extend_spine(gap, True, 1, 0) == 1
    # no wall in that direction at all -> 0 (C 189-191)
    assert S.extend_spine(all_ws, False, 1, 0) == 0


def test_wall_cleanup_turns_a_buried_wall_into_rock():
    m = _stone_map()
    _put(m, 4, 4, TerrainType.HWALL)
    S.wall_cleanup(m, 1, 0, 11, 7)
    assert m.tile_at((4, 4)).typ == TerrainType.STONE


def test_wall_cleanup_leaves_a_wall_with_an_open_neighbour():
    m = _stone_map()
    _put(m, 4, 4, TerrainType.HWALL)
    _put(m, 5, 4, TerrainType.ROOM)
    S.wall_cleanup(m, 1, 0, 11, 7)
    assert m.tile_at((4, 4)).typ == TerrainType.HWALL


def test_fix_wall_spines_leaves_a_free_standing_wall_alone():
    # C 284's `if (bits)`: a lone wall in bare rock has bits == 0, so
    # its type is LEFT ALONE.  spine_array[0] is VWALL but is never
    # read -- the mutation that drops the gate rewrites it to VWALL.
    m = _stone_map()
    _put(m, 4, 4, TerrainType.HWALL)
    S.fix_wall_spines(m, 1, 0, 11, 7)
    assert m.tile_at((4, 4)).typ == TerrainType.HWALL


def test_fix_wall_spines_extends_a_spine_onto_a_gap():
    # C 278-281's four bits are N << 3 | S << 2 | E << 1 | W.  locale is
    # indexed [column][row] (C 266-275): the SOUTH extension of the wall
    # at (5, 4) reads locale[0][1] / [2][1] (the west and east
    # neighbours, both walls here) and locale[0][ny] / [2][ny] with
    # ny = 1 + dy = 2 -- the two SOUTH diagonals.  The west one is a ROOM
    # (an OPEN square), so the spine EXTENDS -> the S bit (4); the WEST
    # extension reads its own pair: the east neighbour is a wall and the
    # south-east diagonal is a wall, but the north-west diagonal is open
    # STONE==wall_or_stone... so the W bit (1) sits too -> bits == 5 ->
    # spine_array[5] == TRCORNER.
    #
    # Wave 196 RE-GROUNDING: the port's locale used to be built
    # row-major (locale[row][col]) while C's is [column][row], so this
    # pin measured the transposed answer.  C's reading of the OLD
    # scenario (a wall at (4, 4) with a wall north and a ROOM south) is
    # bits == 0 -- the HWALL is left alone -- which the second half of
    # this test pins as the control.
    m = _stone_map()
    _put(m, 5, 4, TerrainType.HWALL)
    _put(m, 4, 4, TerrainType.HWALL)
    _put(m, 6, 4, TerrainType.HWALL)
    _put(m, 5, 5, TerrainType.HWALL)
    _put(m, 6, 5, TerrainType.HWALL)
    _put(m, 4, 5, TerrainType.ROOM)
    S.fix_wall_spines(m, 1, 0, 11, 7)
    # the pre-existing walls are rewritten in the same pass; the pin is
    # the CENTRE square's own bits (5)
    assert m.tile_at((5, 4)).typ == TerrainType.TRCORNER

    # the control: C's own "a wall with a wall north and a ROOM south"
    # gives bits == 0, so the type is LEFT ALONE (C 284)
    m2 = _stone_map()
    _put(m2, 4, 4, TerrainType.HWALL)
    _put(m2, 4, 3, TerrainType.HWALL)
    _put(m2, 4, 5, TerrainType.ROOM)
    S.fix_wall_spines(m2, 1, 0, 11, 7)
    assert m2.tile_at((4, 4)).typ == TerrainType.HWALL


def test_wallification_runs_cleanup_then_spines():
    m = _stone_map()
    _put(m, 4, 4, TerrainType.HWALL)  # buried -> rock
    _put(m, 7, 4, TerrainType.HWALL)  # beside an open square -> wall
    _put(m, 8, 4, TerrainType.ROOM)
    S.wallification(m, 1, 0, 11, 7)
    assert m.tile_at((4, 4)).typ == TerrainType.STONE
    assert m.tile_at((7, 4)).typ == TerrainType.HWALL


# ------------------------------------------------------------
# get_level_extends (mkmaze.c 1353-1427)
# ------------------------------------------------------------


def test_get_level_extends_widens_over_the_whole_map():
    m = _map()
    # an all-ROOM map is non-stone on its first column, so C's
    # `nonwall || !is_maze_lev` arm answers TRUE and the box is the
    # whole map
    assert S.get_level_extends(m) == (0, 0, 11, 7)


def test_get_level_extends_of_an_all_stone_map_is_an_empty_box():
    m = _stone_map()
    minx, miny, maxx, maxy = S.get_level_extends(m)
    # C answers -1,-1 .. COLNO,ROWNO when nothing is found; the port's
    # walk runs out of bounds and answers an EMPTY box (min > max),
    # which flip_level's clamp turns into a no-op
    assert minx > maxx and miny > maxy


# ------------------------------------------------------------
# flip_level (532-922) / flip_level_rnd (966-982)
# ------------------------------------------------------------


def test_flip_level_transposes_top_with_bottom():
    m = _map()
    w = make_world(map=m)
    w.items["it"] = _item("it", (3, 1))
    mon = make_monster(kind="goblin", pos=(3, 6))
    w.actors[mon.id] = mon
    S.flip_level(w, m, 1)
    # C's FlipY over (miny=0 .. maxy=7): y=1 -> 6, y=6 -> 1
    assert w.items["it"].pos == (3, 6)
    assert w.actors[mon.id].pos == (3, 1)


def test_flip_level_transposes_left_with_right():
    m = _map()
    w = make_world(map=m)
    w.items["it"] = _item("it", (2, 3))
    S.flip_level(w, m, 2)
    # minx clamps to 1 (C 559-560), so C's FlipX reads
    # (maxx=11 - 2) + 1 = 10
    assert w.items["it"].pos == (10, 3)


def test_flip_level_spares_column_zero():
    m = _map()
    w = make_world(map=m)
    w.items["it0"] = _item("it0", (0, 3))
    S.flip_level(w, m, 2)
    # C's flip walk starts at minx, which is clamped to 1: column 0 (the
    # off-limits border, isok) is never touched
    assert w.items["it0"].pos == (0, 3)


def test_flip_level_moves_the_stairs_and_replaces_the_frozen_row():
    m = _map()
    w = make_world(map=m)
    w.stairs = [Stairway(pos=(3, 2), up=True)]
    S.flip_level(w, m, 1)
    # Stairway is a FROZEN dataclass (C's stairway is a mutable list
    # node), so the flip rebuilds the list
    assert w.stairs[0].pos == (3, 5)
    assert w.stairs[0].up is True


def test_flip_level_moves_the_map_tiles_together():
    m = _stone_map()
    _put(m, 3, 2, TerrainType.ROOM)
    _put(m, 3, 5, TerrainType.WATER)
    w = make_world(map=m)
    S.flip_level(w, m, 1)
    # C 827-829's struct rm swap: the two squares traded places
    assert m.tile_at((3, 5)).typ == TerrainType.ROOM
    assert m.tile_at((3, 2)).typ == TerrainType.WATER


def test_flip_level_moves_the_regions_rooms_doors_and_exclusions():
    m = _map()
    w = make_world(map=m)
    w.regions = [Region(squares=frozenset({(3, 1), (4, 1)}))]
    room = Room(lx=2, ly=1, hx=4, hy=2)
    m.rooms.append(room)
    m.doors.append((3, 1))
    ez = ExclusionZone(zonetype=0, lx=2, ly=1, hx=4, hy=2)
    m.exclusions.append(ez)
    S.flip_level(w, m, 1)
    assert w.regions[0].squares == frozenset({(3, 6), (4, 6)})
    assert (room.lx, room.ly, room.hx, room.hy) == (2, 5, 4, 6)
    assert m.doors[0] == (3, 6)
    assert (ez.lx, ez.ly, ez.hx, ez.hy) == (2, 5, 4, 6)


def test_flip_level_flips_the_level_regions_boxes():
    m = _map()
    w = make_world(map=m)
    m.lregions = [LevRegion(inarea=(2, 1, 4, 2), delarea=(2, 1, 4, 2), rtype=4)]
    S.flip_level(w, m, 1)
    # C 699-715: y1 / y2 flip and are re-ordered
    assert m.lregions[0].inarea == (2, 5, 4, 6)


def test_flip_level_is_a_no_op_for_a_zero_mask():
    m = _map()
    w = make_world(map=m)
    w.items["it"] = _item("it", (3, 1))
    S.flip_level(w, m, 0)
    assert w.items["it"].pos == (3, 1)


def test_flip_level_rnd_flips_both_axes_when_both_rolls_hit():
    m = _map()
    w = make_world(map=m)
    w.items["it"] = _item("it", (3, 1))
    S.flip_level_rnd(w, m, 3, _OneRng())
    # c == 3: one flip_level call, y then x.  minx clamps to 1 and
    # maxx to 11, so FlipX(3) == (11 - 3) + 1 == 9
    assert w.items["it"].pos == (9, 6)


def test_flip_level_rnd_flips_nothing_when_both_rolls_miss():
    m = _map()
    w = make_world(map=m)
    w.items["it"] = _item("it", (3, 1))
    S.flip_level_rnd(w, m, 3, _ZeroRng())
    assert w.items["it"].pos == (3, 1)


def test_flip_encoded_dir_bits_transposes_both_axes():
    # C 498-514: the flp & 1 arm swaps (1,7) (2,6) (3,5); the flp & 2
    # arm swaps (1,3) (0,4) (7,5)
    assert S.flip_encoded_dir_bits(0, 0b1010) == 0b1010
    assert S.flip_encoded_dir_bits(1, 0b00000010) == 0b10000000
    assert S.flip_encoded_dir_bits(2, 0b00000010) == 0b00001000


# ------------------------------------------------------------
# generate_way_out_method / ensure_way_out (5155-5265)
# ------------------------------------------------------------


def _two_rooms(sealed_room_x=5):
    """A 12x8 stone map with a REACHABLE 3x3 room at x 1..3, y 1..3 and
    a SEALED one at x `sealed_room_x`..+2, y 1..3, a real WALL column at
    x = sealed_room_x - 1 between them.

    C's secret-door arm needs BOTH halves (sp_lev.c 5180-5185): the wall
    at (x - 1, y) must be OUTSIDE the reachable region AND the square
    beyond it at (x - 2, y) must be INSIDE it.  The wall column is a
    HWALL because IS_WALL excludes STONE (and IRONBARS at 22 > DBWALL);
    with sealed_room_x = 5 the far side is (3, 1), the reachable room's
    own floor.
    """
    m = _stone_map()
    for y in range(1, 4):
        for x in list(range(1, 4)) + list(range(sealed_room_x, sealed_room_x + 3)):
            _put(m, x, y, TerrainType.ROOM)
    for y in range(1, 4):
        _put(m, sealed_room_x - 1, y, TerrainType.HWALL)
    return m


def test_generate_way_out_makes_a_secret_door_through_the_wall():
    m = _two_rooms()
    w = make_world(map=m)
    ov = Selection(m.width, m.height)
    for y in range(1, 4):
        for x in range(1, 4):
            ov.set(x, y, 1)
    assert S.generate_way_out_method(w, m, _ZeroRng(), 5, 1, ov)
    # rndcoord's first set point is the top-left of the pocket's bounds
    # (5, 1).  C's FOUR arms run in order (+1, 0) / (-1, 0) / (0, +1) /
    # (0, -1); the FIRST one whose wall is outside `ov` AND whose far
    # side is inside it wins.  (+1, 0) reads (6, 1), the pocket's own
    # floor (not a wall); (-1, 0) reads the HWALL at (4, 1) -- outside
    # `ov` -- and its far side (3, 1) IS in `ov`, so (4, 1) becomes an
    # SDOOR.
    assert m.tile_at((4, 1)).typ == TerrainType.SDOOR
    assert m.tile_at((5, 1)).typ == TerrainType.ROOM


def test_generate_way_out_needs_the_wall_to_be_outside_the_region():
    # the CONTROL: `ov` also carries the wall column, so C's
    # `!selection_getpoint(x - 1, y, ov)` refuses every candidate wall
    m = _two_rooms()
    w = make_world(map=m)
    ov = Selection(m.width, m.height)
    for y in range(1, 4):
        for x in list(range(1, 4)) + [4]:
            ov.set(x, y, 1)
    assert S.generate_way_out_method(w, m, _ZeroRng(), 5, 1, ov)
    # no secret door anywhere on the level
    assert not any(
        m.tile_at((x, y)).typ == TerrainType.SDOOR for y in range(8) for x in range(12)
    )
    # and the way out is a trap in the sealed pocket instead
    assert any(t.pos[0] in range(5, 8) for t in w.traps.values())


def test_generate_way_out_falls_back_to_a_trapdoor_when_no_wall_works():
    # the wall column is two squares from the reachable region, so
    # neither half of C's test can be satisfied and the hole / trapdoor
    # arm is the only one left
    m = _two_rooms(sealed_room_x=7)
    w = make_world(map=m)
    ov = Selection(m.width, m.height)
    for y in range(1, 4):
        for x in range(1, 4):
            ov.set(x, y, 1)
    assert S.generate_way_out_method(w, m, _ZeroRng(), 7, 1, ov)
    traps = list(w.traps.values())
    assert len(traps) == 1
    assert traps[0].pos == (7, 1)
    # C 5208's `rn2(2) ? HOLE : TRAPDOOR`; the zero rng answers 0, so
    # the ELSE arm (TRAPDOOR) is the one that lands
    assert traps[0].trap_type == TrapType.TRAPDOOR


def test_ensure_way_out_floods_from_the_stairs_first():
    m = _two_rooms()
    w = make_world(map=m)
    # the stairs stand in the REACHABLE room, so the stairs seed reaches
    # it but not the sealed one beyond the wall column
    w.stairs = [Stairway(pos=(2, 2), up=True)]
    S.ensure_way_out(w, m, _ZeroRng())
    # the pass opened a way out of the sealed room (the same (-1, 0) arm)
    assert m.tile_at((4, 1)).typ == TerrainType.SDOOR


def test_merge_region_adds_the_flooded_squares_to_the_region():
    # C's selection_floodfill(ov, ...) ADDS to the caller's selection;
    # the port's Selection.floodfill returns a NEW one, so this seam is
    # the whole difference.  It is pinned directly because dropping the
    # merge in `ensure_way_out` makes that pass LOOP FOREVER (the
    # region never grows, so every scan finds the same square) -- a
    # hang is not a pin, so the seam gets its own.
    m = _map()
    dst = Selection(m.width, m.height)
    src = dst.floodfill(m, 3, 3, True, lambda x, y: True)
    assert src.getpoint(3, 3)
    assert not dst.getpoint(3, 3)
    S._merge_region(dst, src)
    assert dst.getpoint(3, 3)
    assert dst.getpoint(4, 3)  # diagonals=True reaches it


def test_ensure_way_out_terminates_when_the_level_is_already_open():
    m = _map()
    w = make_world(map=m)
    w.stairs = [Stairway(pos=(3, 3), up=True)]
    # the whole level is one accessible region, so C's `ret` stays TRUE
    # on the first scan and the pass writes nothing
    S.ensure_way_out(w, m, _ZeroRng())
    assert w.traps == {}
    assert not any(
        m.tile_at((x, y)).typ == TerrainType.SDOOR for y in range(8) for x in range(12)
    )


# ------------------------------------------------------------
# fixup_special (mkmaze.c 569-704)
# ------------------------------------------------------------


def test_fixup_special_records_the_teleport_destinations_and_clears():
    m = _map()
    w = make_world(map=m)
    m.lregions = [
        LevRegion(inarea=(2, 1, 4, 2), delarea=(2, 1, 4, 2), rtype=5),
        LevRegion(inarea=(6, 3, 8, 4), delarea=(6, 3, 8, 4), rtype=6),
    ]
    S.fixup_special(w, m, _ZeroRng())
    assert m.updest == (2, 1, 4, 2)  # LR_UPTELE
    assert m.dndest == (6, 3, 8, 4)  # LR_DOWNTELE
    assert m.lregions == []


def test_fixup_special_leaves_the_destinations_at_c_none_when_there_are_none():
    m = _map()
    w = make_world(map=m)
    S.fixup_special(w, m, _ZeroRng())
    assert m.updest == (0, 0, 0, 0)
    assert m.dndest == (0, 0, 0, 0)


# ------------------------------------------------------------
# premap_detect (detect.c 2133-2159)
# ------------------------------------------------------------


def test_premap_detect_maps_every_square_and_every_trap():
    m = _map()
    w = make_world(map=m)
    w.traps["t"] = Trap(id="t", trap_type=TrapType.BEAR_TRAP, pos=(3, 3), lev=1)
    S.premap_detect(w, m)
    assert m.tile_at((3, 3)).seenv == SVALL
    assert m.tile_at((3, 3)).waslit is True
    # C 2141: the walk starts at x = 1, so column 0 is never premaped
    assert m.tile_at((0, 3)).seenv != SVALL
    assert w.traps["t"].seen is True


def test_premap_detect_clears_a_secret_door_wall_info():
    m = _map()
    _put(m, 4, 4, TerrainType.SDOOR)
    m.tile_at((4, 4)).wall_info = W_NONPASSWALL
    w = make_world(map=m)
    S.premap_detect(w, m)
    # C 2147-2148: rm.h -- the doormask / wall_info overload
    assert m.tile_at((4, 4)).wall_info == 0


# ------------------------------------------------------------
# load_special (6463-6512)
# ------------------------------------------------------------


def test_load_special_runs_the_passes_in_c_order():
    m = _stone_map()
    # a room the des layer cut, with a door in its wall ring
    room = Room(lx=4, ly=3, hx=6, hy=5)
    m.rooms.append(room)
    for y in range(3, 6):
        for x in range(4, 7):
            _put(m, x, y, TerrainType.ROOM)
            m.tile_at((x, y)).roomno = ROOMOFFSET
    _put(m, 5, 2, TerrainType.DOOR)
    _put(m, 5, 6, TerrainType.DOOR)

    w = make_world(map=m)
    d = Des(world=w, map=m, rng=_ZeroRng())
    d.splev_map.add((5, 2))
    S.load_special(w, m, _ZeroRng(), d)
    # link_doors_rooms ran: the door inside the room's rectangle is
    # linked to it (C 1135-1140)
    assert (5, 2) in room.doors
    # fixup_special ran: the region list is cleared
    assert m.lregions == []


def test_load_special_solidifies_when_the_flag_is_set():
    m = _stone_map()
    w = make_world(map=m)
    d = Des(world=w, map=m, rng=_ZeroRng())
    d.solidify = True
    d.splev_map.add((5, 5))
    S.load_special(w, m, _ZeroRng(), d)
    assert m.tile_at((4, 4)).wall_info & W_NONDIGGABLE
    assert m.tile_at((5, 5)).wall_info == 0


def test_load_special_premaps_when_the_flag_is_set():
    m = _map()
    w = make_world(map=m)
    d = Des(world=w, map=m, rng=_ZeroRng())
    d.premapped = True
    S.load_special(w, m, _ZeroRng(), d)
    assert m.tile_at((3, 3)).seenv == SVALL


def test_load_special_skips_wallification_for_a_corrmaze_level():
    m = _stone_map()
    # a BURIED wall: wallification's cleanup would turn it to rock, so
    # corrmaze (C 6489's skip) must leave it alone
    _put(m, 4, 4, TerrainType.HWALL)
    _put(m, 8, 4, TerrainType.ROOM)
    w = make_world(map=m)
    m.flags.corrmaze = True
    d = Des(world=w, map=m, rng=_ZeroRng())
    S.load_special(w, m, _ZeroRng(), d)
    assert m.tile_at((4, 4)).typ == TerrainType.HWALL


def test_load_special_wallifies_a_normal_level():
    m = _stone_map()
    _put(m, 4, 4, TerrainType.HWALL)
    _put(m, 8, 4, TerrainType.ROOM)
    w = make_world(map=m)
    d = Des(world=w, map=m, rng=_ZeroRng())
    S.load_special(w, m, _ZeroRng(), d)
    # the CONTROL for the corrmaze pin: the same wall IS buried
    assert m.tile_at((4, 4)).typ == TerrainType.STONE
