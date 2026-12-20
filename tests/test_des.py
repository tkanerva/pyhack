"""PLAN-SPLEV phase 3: the des API's "no rooms" half (core.des).

The pins for ``src/sp_lev.c``'s lspo_* table minus the room methods:
the coder state (Des), message / level_flags / level_init, engraving,
grave, altar (+ sp_amask_to_amask / noncoalignment), trap (+ rndtrap),
gold, door (+ rnddoor / sel_set_door), terrain / replace_terrain /
feature, wallify / wall_property / non_diggable / non_passwall,
teleport_region / levregion / exclusion, map, reset_level /
finalize_level.  The draw discipline is the SeqRng tripwire (an empty
SeqRng is the draw-free proof); the shape tripwires (the every-trap-
named table, the C's exact error strings) are pinned per method.
"""

from __future__ import annotations

import pytest

from conftest import SeqRng, make_map, make_world
from core import des as D
from core.mklev import add_room as mklev_add_room
from core.types import (
    FILL_NORMAL,
    ROOMOFFSET,
    STAIR_DOWN,
    STAIR_UP,
    DoorMask,
    RoomType,
    TerrainType,
    TrapType,
)


def _des(width=12, height=8, **kw):
    w = make_world(map=make_map(width, height))
    return D.Des(world=w, map=w.map, rng=SeqRng(), **kw)


class _Rng:
    """SeqRng plus rn1 / rnd (the mine fill and the gold die need them;
    conftest's stand-in has neither -- the Wave-150 lesson)."""

    def __init__(self, *values):
        self._values = list(values)

    def rn2(self, x):
        return self._values.pop(0) % x

    def rn1(self, x, y):
        return self._values.pop(0) % x + y

    def rnd(self, x):
        return self._values.pop(0) % x + 1

    def randint(self, a, b):
        return self._values.pop(0) % (b - a + 1) + a


class _ZeroRng:
    """Every draw is 0 (the chance-gate pins: rn2(100) < chance always
    passes at chance > 0)."""

    def rn2(self, x):
        return 0

    def rn1(self, x, y):
        return y

    def rnd(self, x):
        return 1

    def randint(self, a, b):
        return a


class _HighRng:
    """Every draw is the TOP of its die (the chance-gate pins: the roll
    never passes)."""

    def rn2(self, x):
        return x - 1

    def rn1(self, x, y):
        return x - 1 + y

    def rnd(self, x):
        return x

    def randint(self, a, b):
        return b


# ------------------------------------------------------------
# the coder state
# ------------------------------------------------------------


def test_des_builds_the_whole_level_frame():
    """A fresh Des carries C's reset_xystart_size frame (xstart 1,
    ystart 0, the maze bounds from the map)."""
    d = _des(12, 8)
    assert d.frame.xstart == 1
    assert d.frame.ystart == 0
    assert d.frame.xsize == 11
    assert d.frame.ysize == 8
    assert d.frame.x_maze_max == 10
    assert d.frame.y_maze_max == 6


def test_abs_converts_through_the_frame():
    """C: cvt_to_abscoord -- the frame origin is added (no open room)."""
    d = _des(12, 8)
    assert d.abs(3, 2) == (4, 2)


# ------------------------------------------------------------
# message / level_flags (lspo_message 3076-3110, lspo_level_flags
# 3768-3841)
# ------------------------------------------------------------


def test_message_appends_to_the_level_log():
    d = _des()
    D.message(d, "What a strange feeling!")
    D.message(d, "second line")
    assert d.messages == ["What a strange feeling!", "second line"]


def test_level_flags_set_the_named_arms():
    """C's names, one per argument; the coder fields go on the Des,
    the rest on Map.flags."""
    d = _des()
    D.level_flags(
        d,
        "noteleport",
        "mazelevel",
        "shroud",
        "hot",
        "nomongen",
        "nodeathdrops",
        "premapped",
        "solidify",
        "inaccessibles",
        "noflipx",
    )
    f = d.map.flags
    assert f.noteleport
    assert f.is_maze_lev
    assert f.hero_memory
    assert f.temperature == 1
    assert not f.rndmongen
    assert not f.deathdrops
    assert d.premapped
    assert d.solidify
    assert d.check_inaccessibles
    assert d.allow_flips == 1  # C: noflipx clears bit 2


def test_level_flags_reject_an_unknown_name_with_cs_message():
    d = _des()
    with pytest.raises(ValueError, match="Unknown level flag bogus"):
        D.level_flags(d, "bogus")


# ------------------------------------------------------------
# level_init (lspo_level_init 3846-3885, splev_initlev 2982-3019)
# ------------------------------------------------------------


def test_level_init_mines_runs_mkmap_and_sets_init_present():
    """C's MINES arm: the lit draw (BOOL_RANDOM -> rn2(2)) then
    mkmap(linit); the frame's init_present flag is set."""
    m = make_map(20, 12)
    w = make_world(map=m)
    # the mine fill's init_fill loop draws until ~40% of the level is
    # foreground -- a CONSTANT stand-in would redraw the same square and
    # never advance (an infinite loop), so this pin uses the real game
    # rng (core.rnd.Rng, seeded): it pins the WIRING (mkmap ran,
    # init_present set), not the stream.
    from core.rnd import Rng

    d = D.Des(world=w, map=m, rng=Rng(b"des-mines"))
    D.level_init(d, style="mines", fg=".", bg="}", lit=0, walled=True)
    assert d.init_present
    # the cavern ran: some squares are no longer the all-ROOM start
    assert any(t.typ != TerrainType.ROOM for row in m.tiles for t in row)


def test_level_init_solidfill_is_live():
    """RE-GROUNDED at Wave 156 (PLAN-SPLEV phase 7): the phase-0
    named-skip became the fill -- C: splev_initlev 2991-2995 +
    lvlfill_solid (sp_lev.c 374-388).  The behaviour pins live in
    tests/test_levels.py."""
    d = _des()
    D.level_init(d, style="solidfill", lit=0)
    assert d.init_present is True


def test_level_init_unknown_style_raises():
    d = _des()
    with pytest.raises(ValueError, match="Unknown style"):
        D.level_init(d, style="bogus")


# ------------------------------------------------------------
# engraving (lspo_engraving 3890-3946)
# ------------------------------------------------------------


def test_engraving_writes_the_tile():
    d = _des()
    D.engraving(d, x=3, y=4, type="burn", text="Elbereth")
    eng = d.map.tile_at((4, 4)).engr  # frame: xstart 1 -> +1
    assert eng is not None and eng.text == "Elbereth"


def test_engraving_needs_text():
    d = _des()
    with pytest.raises(ValueError, match="needs a text"):
        D.engraving(d, x=3, y=4)


# ------------------------------------------------------------
# grave (lspo_grave 4252-4288)
# ------------------------------------------------------------


def test_grave_writes_the_grave_terrain():
    d = _des()
    D.grave(d, x=3, y=4)
    assert d.map.tile_at((4, 4)).typ == TerrainType.GRAVE


def test_grave_is_blocked_by_a_trap():
    """C's !t_at(x, y) gate: a trap on the square refuses the grave."""
    from core.types import Trap

    d = _des()
    d.world.traps["t0"] = Trap(id="t0", trap_type=TrapType.PIT, pos=(4, 4))
    D.grave(d, x=3, y=4)
    assert d.map.tile_at((4, 4)).typ == TerrainType.ROOM


# ------------------------------------------------------------
# altar (lspo_altar 4292-4328, create_altar 2447-2487)
# ------------------------------------------------------------


def test_altar_writes_the_altar_and_the_alignment():
    d = _des()
    D.altar(d, x=3, y=4, align="law")
    tile = d.map.tile_at((4, 4))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask & 0x04  # AM_LAWFUL


def test_altar_coaligned_reads_the_hero_alignment():
    """C: sp_amask_to_amask's CO arm -- the hero's alignment (the port
    reads World.hero_align; A_NEUTRAL default -> AM_NEUTRAL)."""
    d = _des()
    D.altar(d, x=3, y=4, align="coaligned")
    assert d.map.tile_at((4, 4)).altarmask & 0x02  # AM_NEUTRAL


def test_altar_noncoaligned_flips_through_rn2():
    """C: noncoalignment (1852-1860) -- `k = rn2(2); if (!alignment)
    return (k ? -1 : 1)` -- a NEUTRAL hero (alignment 0) answers
    A_LAWFUL on k=0 and A_CHAOTIC on k=1."""
    d = _des()
    d.rng = SeqRng(0)
    D.altar(d, x=3, y=4, align="noncoaligned")
    assert d.map.tile_at((4, 4)).altarmask == 0x04  # C: k=0 -> A_LAWFUL
    d.rng = SeqRng(1)
    D.altar(d, x=5, y=4, align="noncoaligned")
    assert d.map.tile_at((6, 4)).altarmask == 0x01  # C: k=1 -> A_CHAOTIC


# ------------------------------------------------------------
# trap / rndtrap (lspo_trap 4406-4480, rndtrap 1159-1188)
# ------------------------------------------------------------


def test_trap_by_name_places_the_trap():
    d = _des()
    D.trap(d, type="hole", x=3, y=4)
    trap = d.world.traps[d.last_trap.id]
    assert trap.trap_type == TrapType.HOLE
    assert trap.pos == (4, 4)


def test_trap_unknown_name_raises_with_cs_message():
    d = _des()
    with pytest.raises(ValueError, match="Unknown trap type"):
        D.trap(d, type="bogus", x=3, y=4)


def test_rndtrap_never_picks_an_excluded_type():
    """C's exclusions: no random hole / vibrating square / magic portal
    (the three `continue` arms).  Every draw answers an allowed type.
    The draw is 1-BASED (C's rnd): preset p answers roll 1 + p."""
    d = _des()
    allowed = {
        TrapType.HOLE,
        TrapType.VIBRATING_SQUARE,
        TrapType.MAGIC_PORTAL,
    }
    # one preset per call; an every-draw stand-in for the refused types
    # (the loop re-draws on a hole / vibrating square / magic portal,
    # so a single-preset stream would run dry on those rolls)
    for preset in range(len(TrapType)):
        d.rng = SeqRng(preset, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        assert D.rndtrap(d) not in allowed


def test_rndtrap_skips_teleport_traps_when_noteleport():
    """C's noteleport arm: the level / teleport traps are refused and
    the loop re-draws (the second preset answers PIT)."""
    d = _des()
    d.map.flags.noteleport = True
    # preset 7 -> roll 8 = TELEPORTATION (refused); preset 0 -> roll 1
    # = PIT (allowed)
    d.rng = SeqRng(7, 0)
    assert D.rndtrap(d) == TrapType.PIT


# ------------------------------------------------------------
# gold (lspo_gold 4489-4532)
# ------------------------------------------------------------


def test_gold_places_a_pile_at_the_coordinate():
    d = _des()
    D.gold(d, amount=500, x=3, y=4)
    piles = [it for it in d.world.items.values() if it.pos == (4, 4)]
    assert len(piles) == 1
    assert piles[0].quan == 500


def test_gold_without_an_amount_draws_rnd200():
    """C's rnd(200) default: one die, 1..200 (the house 0-based adapter:
    randint(1, 200), preset answered verbatim)."""
    d = _des()
    d.rng = SeqRng(100)
    D.gold(d, x=3, y=4)
    piles = [it for it in d.world.items.values() if it.pos == (4, 4)]
    assert piles[0].quan == 100


# ------------------------------------------------------------
# door (lspo_door 4680-4744, sel_set_door 4657-4672)
# ------------------------------------------------------------


def test_door_writes_the_door_terrain_and_mask():
    d = _des()
    D.door(d, state="closed", x=3, y=4)
    tile = d.map.tile_at((4, 4))
    assert tile.typ == TerrainType.DOOR
    assert tile.door_mask & DoorMask.CLOSED


def test_door_secret_writes_an_sdoor():
    """C: sel_set_door's D_SECRET arm -- the SDOOR terrain, the mask
    stripped (and floored at D_CLOSED)."""
    d = _des()
    D.door(d, state="secret", x=3, y=4)
    tile = d.map.tile_at((4, 4))
    assert tile.typ == TerrainType.SDOOR
    assert tile.door_mask & DoorMask.CLOSED


def test_door_random_state_draws_rnddoor():
    """C: rnddoor (1148-1153) -- the 5-state roll; the preset picks the
    state (0 = D_NODOOR)."""
    d = _des()
    d.rng = SeqRng(0)
    D.door(d, state="random", x=3, y=4)
    tile = d.map.tile_at((4, 4))
    assert tile.typ == TerrainType.DOOR
    assert tile.door_mask == DoorMask(0)  # D_NODOOR


def test_door_without_coordinates_needs_an_open_room():
    """C: create_door (1713-1806) works on gc.coder->croom; a door with
    no room open raises in the port (C would dereference NULL)."""
    d = _des()
    with pytest.raises(ValueError, match="no open room"):
        D.door(d, state="closed")


# ------------------------------------------------------------
# stair / ladder (lspo_stair 4232-4236, lspo_ladder 4241-4245,
# l_create_stairway 4156-4223)
# ------------------------------------------------------------


def test_stair_places_a_stairway():
    d = _des(20, 10)
    D.stair(d, dir="up", x=3, y=4)
    tile = d.map.tile_at((4, 4))
    assert tile.typ == TerrainType.STAIRS
    assert tile.stair_dir == STAIR_UP
    assert [(s.pos, s.up, s.is_ladder) for s in d.world.stairs] == [
        ((4, 4), True, False)
    ]


def test_stair_down_is_the_default_direction():
    """C: l_create_stairway's `int up = 0` ("down" is the default)."""
    d = _des(20, 10)
    D.stair(d, x=3, y=4)
    assert d.map.tile_at((4, 4)).stair_dir == STAIR_DOWN
    assert d.world.stairs[0].up is False


def test_ladder_writes_ladder_terrain_and_a_ladder_stairway():
    """C: 4201-4217 -- the ladder arm: LADDER terrain, LA_UP / LA_DOWN
    and a stairway whose isladder is set."""
    d = _des(20, 10)
    D.ladder(d, dir="down", x=3, y=4)
    tile = d.map.tile_at((4, 4))
    assert tile.typ == TerrainType.LADDER
    assert tile.stair_dir == STAIR_DOWN
    assert d.world.stairs[0].is_ladder is True


def test_a_stair_removes_a_trap_and_marks_splev_map():
    """C: 4197-4199 -- a trap on the stair square is deleted and the
    square joins SpLev_Map."""
    d = _des(20, 10)
    D.trap(d, type="pit", x=3, y=4)
    assert len(d.world.traps) == 1
    D.stair(d, dir="down", x=3, y=4)
    assert d.world.traps == {}
    assert (4, 4) in d.splev_map


def test_good_stair_loc_is_room_corr_ice_only():
    """C: good_stair_loc (4148-4154)."""
    m = make_map(8, 4)
    m.tile_at((2, 1)).typ = TerrainType.STONE
    assert D.good_stair_loc(m, 2, 1) is False
    m.tile_at((2, 1)).typ = TerrainType.CORR
    assert D.good_stair_loc(m, 2, 1) is True
    m.tile_at((2, 1)).typ = TerrainType.ICE
    assert D.good_stair_loc(m, 2, 1) is True


def test_a_random_stair_clears_the_ok_hook_again():
    """C: 4190-4196 -- set_ok_location_func(good_stair_loc) around the
    random draw, NULL after it."""
    d = _des(20, 10)
    d.rng = _ZeroRng()
    D.stair(d, dir="down")
    assert d.frame.ok_func is None
    assert d.world.stairs and d.world.stairs[0].pos != (0, 0)


# ------------------------------------------------------------
# terrain (lspo_terrain 4987-5048)
# ------------------------------------------------------------


def test_terrain_one_square_by_mapchar():
    d = _des()
    D.terrain(d, 3, 4, "W")  # C's legend: W -> WATER
    assert d.map.tile_at((4, 4)).typ == TerrainType.WATER


def test_terrain_selection_writes_every_square():
    """The selection form writes at the selection's OWN (absolute)
    points -- C's sel_set_ter takes the raw selection coordinates."""
    from core.selection import Selection

    d = _des()
    sel = Selection(12, 8)
    sel.setpoint(4, 4, 1)
    sel.setpoint(6, 6, 1)
    D.terrain(d, sel, "L")
    assert d.map.tile_at((4, 4)).typ == TerrainType.LAVAPOOL
    assert d.map.tile_at((6, 6)).typ == TerrainType.LAVAPOOL


def test_terrain_erroneous_mapchar_raises():
    d = _des()
    with pytest.raises(ValueError, match="Erroneous map char"):
        D.terrain(d, 3, 4, "1")


# ------------------------------------------------------------
# replace_terrain (lspo_replace_terrain 5060-5153)
# ------------------------------------------------------------


def test_replace_terrain_replaces_matching_terrain():
    """C's fromterrain arm: the chance gate (rn2(100) < chance) then
    set_levltyp_lit.  An every-draw zero rng: chance=100 always passes."""
    d = _des()
    d.rng = _ZeroRng()
    D.replace_terrain(d, x1=2, y1=2, x2=6, y2=6, fromterrain=".", toterrain="#")
    # every ROOM square in the box became CORR
    assert d.map.tile_at((3, 3)).typ == TerrainType.CORR


def test_replace_terrain_chance_gate_refuses_a_high_roll():
    """C's gate: rn2(100) < chance -- a top-of-die roll (99) never
    passes at chance=1."""
    d = _des()
    d.rng = _HighRng()
    D.replace_terrain(
        d, x1=2, y1=2, x2=6, y2=6, fromterrain=".", toterrain="#", chance=1
    )
    assert d.map.tile_at((3, 3)).typ == TerrainType.ROOM


def test_replace_terrain_matchwall_fromterrain():
    """C's MATCH_WALL arm: a wall (or stone) square is replaced."""
    m = make_map(12, 8, walls=[(4, 4)])
    w = make_world(map=m)
    d = D.Des(world=w, map=m, rng=SeqRng(0))
    D.replace_terrain(d, x1=3, y1=3, x2=5, y2=5, fromterrain="w", toterrain="L")
    assert m.tile_at((4, 4)).typ == TerrainType.LAVAPOOL


# ------------------------------------------------------------
# feature (lspo_feature 4853-4933)
# ------------------------------------------------------------


def test_feature_places_a_fountain():
    d = _des()
    D.feature(d, type="fountain", x=3, y=4)
    assert d.map.tile_at((4, 4)).typ == TerrainType.FOUNTAIN


def test_feature_unknown_type_raises():
    d = _des()
    with pytest.raises(ValueError, match="unknown type"):
        D.feature(d, type="bogus", x=3, y=4)


# ------------------------------------------------------------
# wallify / wall_property / non_diggable / non_passwall
# ------------------------------------------------------------


def test_wallify_turns_stone_next_to_room_into_wall():
    """C: wallify_map -- a stone square touching room floor becomes a
    wall."""
    m = make_map(12, 8, walls=[(5, 5)])
    w = make_world(map=m)
    d = D.Des(world=w, map=m, rng=SeqRng())
    D.wallify(d)
    # the stone at (5, 5) touches ROOM floor -> a wall
    assert m.tile_at((5, 5)).typ in (TerrainType.HWALL, TerrainType.VWALL)


def test_wall_property_sets_the_bit_over_the_region():
    d = _des()
    D.wall_property(d, x1=2, y1=2, x2=4, y2=4, property="nondiggable")
    assert d.map.tile_at((3, 3)).wall_info & 0x08  # W_NONDIGGABLE


def test_non_diggable_marks_the_selection():
    from core.selection import Selection

    d = _des()
    sel = Selection(12, 8)
    sel.setpoint(3, 3, 1)
    D.non_diggable(d, sel)
    assert d.map.tile_at((3, 3)).wall_info & 0x08


# ------------------------------------------------------------
# teleport_region / levregion / exclusion
# ------------------------------------------------------------


def test_levregion_appends_a_region():
    d = _des()
    D.levregion(d, region=(2, 2, 4, 4), type="portal", name="air")
    assert len(d.map.lregions) == 1
    reg = d.map.lregions[0]
    assert reg.rtype == 2  # LR_PORTAL
    assert reg.rname == "air"
    assert reg.inarea == (3, 2, 5, 4)  # frame: xstart 1 -> +1


def test_teleport_region_forces_the_dir_type():
    d = _des()
    D.teleport_region(d, region=(2, 2, 4, 4), dir="up")
    reg = d.map.lregions[0]
    assert reg.rtype == 5  # LR_UPTELE


def test_exclusion_appends_an_exclusion_zone():
    d = _des()
    D.exclusion(d, type="monster-generation", region=(2, 2, 4, 4))
    ez = d.map.exclusions[0]
    assert ez.zonetype == 7  # LR_MONGEN
    assert (ez.lx, ez.ly, ez.hx, ez.hy) == (3, 2, 5, 4)


# ------------------------------------------------------------
# map (lspo_map 6084-6329)
# ------------------------------------------------------------


def test_map_string_form_centres_and_returns_the_selection():
    """C's string arm: the fragment is centred (SPLEV_CENTER) and the
    selection of the laid squares is returned."""
    d = _des(20, 12)
    sel = D.map_(d, "...\n.·.\n...".replace("·", "."))
    assert sel.numpoints() == 9
    # the centre landed near the middle of the 20x12 map
    pts = sorted(sel.iterate())
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    assert min(xs) >= 1 and max(xs) < 20
    assert min(ys) >= 0 and max(ys) < 12


def test_map_table_form_places_at_x_y():
    """C's x,y arm: the fragment's TOP-LEFT lands at (x, y) (the frame's
    xstart / ystart), the selection is the laid squares."""
    d = _des(20, 12)
    sel = D.map_(d, map="###\n#.#\n###", x=5, y=3)
    pts = sorted(sel.iterate())
    # iterate() walks x-outer / y-inner (C's selection_iterate), skipping
    # column 0 (the off-limits border) -- the C's own order.
    assert pts == [
        (5, 3),
        (5, 4),
        (5, 5),
        (6, 3),
        (6, 4),
        (6, 5),
        (7, 3),
        (7, 4),
        (7, 5),
    ]
    assert len(pts) == 9
    assert d.map.tile_at((6, 4)).typ == TerrainType.ROOM


def test_map_requires_x_y_or_halign_valign():
    d = _des(20, 12)
    with pytest.raises(ValueError, match="Map requires"):
        D.map_(d, map="...\n...\n...")


def test_map_cleared_tile_fields():
    """C: 6297-6302 -- the loaded squares' flags / roomno / edge are
    cleared."""
    m = make_map(20, 12)
    m.tile_at((6, 4)).roomno = 3
    m.tile_at((6, 4)).edge = True
    w = make_world(map=m)
    d = D.Des(world=w, map=m, rng=SeqRng())
    D.map_(d, map="...\n...\n...", x=5, y=3)
    tile = m.tile_at((6, 4))
    assert tile.roomno == 0
    assert not tile.edge


def test_map_centring_uses_cs_truncating_division():
    """C's ``/`` truncates toward ZERO, Python's ``//`` floors -- and
    the centring numerator goes negative for a fragment wider than
    ``x_maze_max - 2`` (sp_lev.c 6211).  A 77-wide fragment on the
    80-column map (x_maze_max 78): C answers 2 + ((78 - 2 - 77) / 2)
    = 2 + 0 = 2 -> the odd bump -> 3; floor division would answer
    2 + (-1) = 1 (the Wave-185 Mon-strt lesson: a 77-wide
    transcription sat two columns left)."""
    d = _des(80, 21)
    wide = "\n".join("." * 77 for _ in range(3))
    D.map_(d, wide)
    assert (d.frame.xstart, d.frame.xsize) == (3, 77)


# ------------------------------------------------------------
# reset_level (lspo_reset_level 6002-6020)
# ------------------------------------------------------------


def test_reset_level_wipes_the_map_back_to_rock():
    d = _des()
    D.grave(d, x=3, y=4)
    D.reset_level(d)
    assert all(t.typ == TerrainType.STONE for row in d.map.tiles for t in row)


# ------------------------------------------------------------
# phase 4: rooms, regions, corridors, room-wall doors
# (lspo_room 4037-4126, lspo_region 5593-5725, create_corridor
#  2671-2726, add_doors_to_room 5553-5565, create_door 1713-1806,
#  search_door 2492-2541)
# ------------------------------------------------------------


def _stone_des(width=24, height=12, rng=None):
    """An all-STONE map: C's check_room wants bare rock around a room."""
    walls = [(x, y) for x in range(width) for y in range(height)]
    m = make_map(width, height, walls=walls)
    w = make_world(map=m)
    return D.Des(world=w, map=w.map, rng=rng if rng is not None else _ZeroRng())


def test_room_creates_a_walled_room_and_opens_it_for_contents():
    """C: lspo_room (4037-4126) + build_room (2807-2834): the room is
    OPEN while its contents callback runs and closed afterwards."""
    d = _stone_des()
    seen = {}

    def contents(r):
        seen["same"] = d.frame.room is r

    r = D.room(
        d,
        type="ordinary",
        lit=1,
        x=1,
        y=1,
        w=7,
        h=5,
        xalign="left",
        yalign="top",
        contents=contents,
    )
    assert r is not None
    assert seen["same"] is True
    assert d.map.tile_at((r.lx, r.ly)).typ == TerrainType.ROOM
    assert d.map.tile_at((r.lx, r.ly - 1)).typ == TerrainType.HWALL
    assert d.map.tile_at((r.lx - 1, r.ly)).typ == TerrainType.VWALL
    assert r.needfill == FILL_NORMAL  # C: 4086-4087, `filled` defaults to 1
    assert d.frame.room is None  # spo_endroom closed it again
    assert d.n_subroom == 1


def test_room_contents_can_call_des_door_and_the_room_owns_it():
    """C: create_door (1713-1806) over the open room, then
    add_doors_to_room (5553-5565) records the door for the room."""
    d = _stone_des()

    def contents(r):
        # C: create_door wants an open square beyond the wall
        d.map.tile_at((r.lx + 2, r.ly - 2)).typ = TerrainType.ROOM
        D.door(d, state="closed", wall="north", pos=2)

    r = D.room(
        d,
        type="ordinary",
        lit=1,
        x=1,
        y=1,
        w=7,
        h=5,
        xalign="left",
        yalign="top",
        contents=contents,
    )
    assert r is not None
    door = (r.lx + 2, r.ly - 1)
    assert d.map.tile_at(door).typ == TerrainType.DOOR
    assert d.map.tile_at(door).door_mask & DoorMask.CLOSED
    assert door in r.doors
    assert door in d.map.doors


def test_a_secret_wall_door_is_an_sdoor():
    """C: lspo_door's secret arm sets room_door.secret; create_door writes
    SDOOR (1803) and the mask VERBATIM (1805) -- D_SECRET included (only
    sel_set_door strips it, 4664-4668)."""
    d = _stone_des()

    def contents(r):
        d.map.tile_at((r.lx + 2, r.ly - 2)).typ = TerrainType.ROOM
        D.door(d, state="secret", wall="north", pos=2)

    r = D.room(
        d,
        type="ordinary",
        lit=1,
        x=1,
        y=1,
        w=7,
        h=5,
        xalign="left",
        yalign="top",
        contents=contents,
    )
    assert r is not None
    tile = d.map.tile_at((r.lx + 2, r.ly - 1))
    assert tile.typ == TerrainType.SDOOR
    assert tile.door_mask == DoorMask.SECRET


def test_a_subroom_makes_its_parent_irregular():
    """C: 4098-4099 -- adding a subroom makes the parent irregular; the
    subroom lands in Map.subrooms."""
    d = _stone_des()
    sub = {}

    def contents(r):
        sub["r"] = D.room(
            d,
            type="ordinary",
            lit=1,
            x=2,
            y=2,
            w=3,
            h=2,
            xalign="left",
            yalign="top",
        )

    parent = D.room(
        d,
        type="ordinary",
        lit=1,
        x=1,
        y=1,
        w=9,
        h=7,
        xalign="left",
        yalign="top",
        contents=contents,
    )
    assert parent is not None and sub["r"] is not None
    assert sub["r"] in d.map.subrooms
    assert sub["r"] in [d.map.subrooms[i] for i in parent.sbrooms]
    assert parent.irregular is True


def test_region_lights_a_rectangle_without_making_a_room():
    """C: lspo_region (5662-5676) -- an ordinary non-irregular region
    only sets the lit flag (light_region 2840-2863, widened by one)."""
    d = _stone_des(20, 10)
    D.region(d, region=(2, 2, 6, 5), lit=1)
    assert d.map.rooms == []
    assert d.map.tile_at((4, 3)).lit is True
    assert d.map.tile_at((2, 2)).lit is True  # the +1 wall ring
    assert d.map.tile_at((1, 1)).lit is False


def test_region_unlit_leaves_terrain_dark_but_lava_lit():
    """C: light_region's `IS_LAVA(lev->typ) ? 1 : litstate`."""
    d = _stone_des(20, 10)
    d.map.tile_at((4, 3)).typ = TerrainType.LAVAPOOL
    D.region(d, region=(2, 2, 6, 5), lit=0)
    assert d.map.tile_at((4, 3)).lit is True
    assert d.map.tile_at((3, 2)).lit is False


def test_region_with_a_type_records_a_room_and_topologizes():
    """C: 5678-5701 -- a typed region becomes a room (add_room +
    topologize); the room stack closes again afterwards."""
    d = _stone_des(20, 10)
    r = D.region(d, region=(2, 2, 6, 5), lit=1, type="morgue", filled=1)
    assert r is not None and r in d.map.rooms
    assert r.rtype == RoomType.MORGUE
    assert r.needfill == 1
    assert d.map.tile_at((4, 3)).roomno == ROOMOFFSET
    assert d.frame.room is None


def test_region_irregular_floods_the_area_into_the_room():
    """C: 5685-5693 -- an irregular region flood-fills from (x1, y1) and
    takes the fill's extents as the room."""
    d = _stone_des(20, 10)
    for x in (4, 5):
        for y in (4, 5):
            d.map.tile_at((x, y)).typ = TerrainType.ROOM
    r = D.region(d, region=(3, 4, 4, 5), lit=1, irregular=True)
    assert r is not None
    assert r.irregular is True
    assert (r.lx, r.ly, r.hx, r.hy) == (4, 4, 5, 5)


def test_region_selection_arm_sets_the_lit_flag():
    """C: 5623-5641 -- region(selection, \"lit\"): grow by one square and
    set the lit flag on every selected square."""
    from core.selection import Selection

    d = _stone_des(20, 10)
    sel = Selection(20, 10).area(2, 2, 4, 4)
    D.region(d, sel, "lit")
    assert d.map.tile_at((3, 3)).lit is True
    assert d.map.tile_at((15, 8)).lit is False
    D.region(d, sel, "unlit")
    assert d.map.tile_at((3, 3)).lit is False


def test_search_door_finds_the_nth_door_along_a_wall():
    """C: search_door (2492-2541) -- the cnt-th door on the wall."""
    from core.types import Room

    m = make_map(12, 8)
    room = Room(lx=3, ly=2, hx=8, hy=5)
    m.tile_at((4, 1)).typ = TerrainType.DOOR
    m.tile_at((6, 1)).typ = TerrainType.SDOOR
    assert D.search_door(m, room, D.W_NORTH, 0) == (4, 1)
    assert D.search_door(m, room, D.W_NORTH, 1) == (6, 1)
    assert D.search_door(m, room, D.W_NORTH, 2) is None
    assert D.search_door(m, room, D.W_SOUTH, 0) is None
    with pytest.raises(ValueError, match="Bad wall"):
        D.search_door(m, room, D.W_ANY, 0)


def test_corridor_digs_between_two_room_doors():
    """C: create_corridor (2671-2726) -- the two doors are found by
    search_door, stepped out of the wall, and dig_corridor joins them."""
    d = _stone_des(24, 12)
    mklev_add_room(d.map, 3, 2, 6, 4, False)
    mklev_add_room(d.map, 12, 2, 15, 4, False)
    d.map.tile_at((7, 3)).typ = TerrainType.DOOR
    d.map.tile_at((11, 3)).typ = TerrainType.DOOR
    D.corridor(
        d,
        srcroom=0,
        srcdoor=0,
        srcwall="east",
        destroom=1,
        destdoor=0,
        destwall="west",
    )
    assert d.map.tile_at((9, 3)).typ == TerrainType.CORR


def test_corridor_rejects_a_random_wall():
    """C: 2684-2688 -- create_corridor's impossible() on a random wall."""
    d = _stone_des(24, 12)
    mklev_add_room(d.map, 3, 2, 6, 4, False)
    with pytest.raises(ValueError, match="random wall"):
        D.corridor(
            d,
            srcroom=0,
            srcdoor=0,
            srcwall="all",
            destroom=-1,
            destdoor=-1,
            destwall="west",
        )


def test_random_corridors_with_no_rooms_is_a_noop():
    """C: lspo_random_corridors (4567-4584) -- the -1 corridor runs
    makecorridors; a level with no rooms has nothing to join."""
    d = _stone_des(20, 10)
    D.random_corridors(d)
    assert all(t.typ == TerrainType.STONE for row in d.map.tiles for t in row)
