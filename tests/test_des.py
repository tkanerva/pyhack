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
from core.types import (
    DoorMask,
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


def test_level_init_solidfill_is_a_named_skip():
    d = _des()
    with pytest.raises(NotImplementedError, match="lvlfill_solid"):
        D.level_init(d, style="solidfill")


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


def test_door_without_coordinates_is_a_named_skip():
    d = _des()
    with pytest.raises(NotImplementedError, match="create_door"):
        D.door(d, state="closed")


# ------------------------------------------------------------
# stair / ladder (named skips)
# ------------------------------------------------------------


def test_stair_and_ladder_are_named_skips():
    d = _des()
    with pytest.raises(NotImplementedError, match="l_create_stairway"):
        D.stair(d, dir="down")
    with pytest.raises(NotImplementedError, match="l_create_stairway"):
        D.ladder(d, dir="up")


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


# ------------------------------------------------------------
# reset_level (lspo_reset_level 6002-6020)
# ------------------------------------------------------------


def test_reset_level_wipes_the_map_back_to_rock():
    d = _des()
    D.grave(d, x=3, y=4)
    D.reset_level(d)
    assert all(t.typ == TerrainType.STONE for row in d.map.tiles for t in row)
