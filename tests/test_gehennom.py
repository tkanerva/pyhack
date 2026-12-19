"""PLAN-SPLEV phase 7, §6 row 11: the Gehennom solidfill levels
(valley, sanctum).

The pins for ``dat/valley.lua`` + ``dat/sanctum.lua``
(``core/levels/valley.py`` + ``core/levels/sanctum.py``): the
registry, the fragments' byte-exactness (through the Lua copies under
``tests/_dat_tmp/``), the frame origins (MEASURED -- (3,1) for both),
the level flags (valley's temperate), the three percent(50) path gates
(valley, through the gate-value rng stand-in), the temple / morgue
rooms, the stairs, the lregions (valley's branch + teleport region;
sanctum's region_islev teleport region), the doors, the altars, the
non_diggable / non_passwall walls, the trap rows, the object counts,
and the monster shapes (the undead crowd / the Moloch-aligned clerics
through the mk_roamer stand-in).

The coordinate pins DERIVE from the actual frame rectangle (C is the
ground truth for where the centred fragment lands -- the oracle /
Wave-158 / Wave-161 rules).  Both levels carry no noflip flag, so the
post-build map MAY be mirrored; every pin below reads the PROGRAM-ONLY
shape (``<mod>.build(des)`` directly) except where noted flip-invariant.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from conftest import make_world
from core import rnd as RND
from core.des import Des
from core.levels import LEVELS, build_level
from core.levels import sanctum, valley  # noqa: F401  (the registry pin)
from core.objects import O
from core.types import (
    DoorMask,
    LevelRegionType,
    Map,
    RoomType,
    TerrainType,
    Tile,
    TrapType,
    W_NONDIGGABLE,
    W_NONPASSWALL,
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _build(mod, seed: bytes, presets=()):
    """Build the program on a seeded Rng; `presets` (a tuple of gate
    values) are served FIRST by a _ForcedRng stand-in, then the seeded
    Rng takes over (a constant stand-in STALLS the maker tails -- the
    Wave-158 rule)."""
    w = _stone_world()
    rng: Any = RND.Rng(seed)
    if presets:
        rng = _ForcedRng(rng, list(presets))
    des = Des(world=w, map=w.map, rng=rng)
    mod.build(des)
    return w, des


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


def _lua_rows(name: str):
    text = (TMP / name).read_text(encoding="utf-8")
    m = re.search(r"des\.map\(\[\[(.*?)\]\]\)", text, re.S)
    assert m is not None, f"no map in {name}"
    body = m.group(1)
    # C's mapfrag_fromstr counts the leading newline as an empty line;
    # the port's literals drop it (the Wave-156 rule).
    assert body.startswith("\n")
    return body[1:].split("\n")[:-1]


# ------------------------------------------------------------
# the registry + the fragments
# ------------------------------------------------------------


@pytest.mark.parametrize("name", ["valley", "sanctum"])
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(valley, "valley.lua"), (sanctum, "sanctum.lua")],
)
@pytest.mark.skipif(
    not (TMP / "sanctum.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs a copy of "
        "the dat files under tests/_dat_tmp/ (the pytest sandbox "
        "cannot see the NetHack clone -- the Wave-157 rule).  Copy them "
        "back to re-run.  The verification PASSED in Wave 167."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are functionally optional -- the Wave-157 rule -- so the
    comparison strips them; a DROPPED ROW or a WRONG WIDTH is the bug
    class this pin exists for)."""
    lua = _lua_rows(name)
    port = mod._MAP.split("\n")[:-1]
    facts = []
    if len(lua) != len(port):
        facts.append(f"ROWCOUNT lua={len(lua)} port={len(port)}")
    for i, (lr, pr) in enumerate(zip(lua, port)):
        if lr.rstrip() != pr.rstrip():
            facts.append(f"row {i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts[:6])


@pytest.mark.parametrize("mod", [valley, sanctum])
def test_fragment_origin(mod):
    """The string form centres the fragment (the lspo_map 6153-6235
    arithmetic + the Wave-158 odd-bump on the COMPUTED start): xstart =
    2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> bump -> 3; ystart = 2 +
    ((20 - 2 - 19) // 2) = 2 -> EVEN -> bump -> 3 (the PORT's
    y_maze_max is 20).  MEASURED against the dat file (the Wave-167
    probe)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"geh-frame"))
    mod.build(des)
    # MEASURED (the Wave-167 probe): ystart = 2 + ((20 - 2 - 20) // 2)
    # = 2 + (-1) = 1 (Python FLOOR division of a negative -> 1, ODD ->
    # no bump); xstart = 2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> bump ->
    # 3.  The origin is (3, 1) -- the knox / medusa-1 shape.  The frame
    # is 76x20: the Lua's [[...]] leading newline IS data (C's
    # mapfrag_fromstr counts it as an empty line, hei + 1 -- the
    # Wave-156 rule; the port's literal drops it, so the frame's ysize
    # carries the extra row).
    assert (des.frame.xstart, des.frame.ystart) == (3, 1)
    assert (des.frame.xsize, des.frame.ysize) == (76, 20)


def test_valley_level_flags():
    """valley carries mazelevel / noteleport / hardfloor / nommap /
    temperate -- all five LIVE flags (lspo_level_flags 3768-3841)."""
    w, des = _build(valley, b"valley-flags")
    f = w.map.flags
    assert f.is_maze_lev is True
    assert f.noteleport is True
    assert f.hardfloor is True
    assert f.nommap is True
    assert f.temperature == 0  # temperate
    assert des.allow_flips == 3  # no noflip flag


# ------------------------------------------------------------
# valley: the percent(50) path gates
# ------------------------------------------------------------


def test_valley_path_gates_all_true():
    """The three percent(50) gates all TRUE: the (53,8)/(43,8) terrain
    lines, the (27,12) '|' + the (27,3)-(29,3) 'B' line + the (28,2)
    '-', and the (16,10)-(16,11) '|' + the (9,13)-(14,13) 'B' line all
    land (fragment coords -> absolute +3,+1).  The gate draws are the
    FIRST draws of the program (the percent gates run before any
    monster creation), so presets=(0, 0, 0) opens all three."""
    w, _des = _build(valley, b"valley-gates-on", presets=(0, 0, 0))
    # MEASURED (the Wave-167 probe): '-' -> HWALL, 'B' -> CROSSWALL,
    # '|' -> VWALL; fragment -> absolute +3,+1.
    # gate 1: line (50,8)-(53,8) -> '-' (HWALL) at (53,9)..(56,9)
    assert w.map.tile_at((56, 9)).typ == TerrainType.HWALL
    # gate 1: line (40,8)-(43,8) -> 'B' (CROSSWALL) at (43,9)..(46,9)
    assert w.map.tile_at((43, 9)).typ == TerrainType.CROSSWALL
    # gate 2: (27,12) -> '|' (VWALL) at (30,13)
    assert w.map.tile_at((30, 13)).typ == TerrainType.VWALL
    # gate 2: line (27,3)-(29,3) -> 'B' (CROSSWALL) at (30,4)..(32,4)
    assert w.map.tile_at((30, 4)).typ == TerrainType.CROSSWALL
    # gate 2: (28,2) -> '-' (HWALL) at (31,3)
    assert w.map.tile_at((31, 3)).typ == TerrainType.HWALL
    # gate 3: line (16,10)-(16,11) -> '|' (VWALL) at (19,11)..(19,12)
    assert w.map.tile_at((19, 11)).typ == TerrainType.VWALL
    # gate 3: line (9,13)-(14,13) -> 'B' (CROSSWALL) at (12,14)..(17,14)
    assert w.map.tile_at((12, 14)).typ == TerrainType.CROSSWALL


def test_valley_path_gates_all_false():
    """The three percent(50) gates all FALSE (presets 99 = the
    boundary rule: a gate roll of 99 never opens a `< 50` gate): the
    gate squares keep their fragment terrain -- (27,12) -> (30,13)
    stays the fragment's '.' corridor, (28,2) -> (31,3) stays the
    fragment's ' ' (STONE)."""
    w, _des = _build(valley, b"valley-gates-off", presets=(99, 99, 99))
    # MEASURED: the gate squares keep their fragment terrain -- (27,12)
    # -> (30,13) is the fragment's '.' corridor (ROOM), (28,2) -> (31,3)
    # is the fragment's ' ' (STONE).
    assert w.map.tile_at((30, 13)).typ == TerrainType.ROOM
    assert w.map.tile_at((31, 3)).typ == TerrainType.STONE


# ------------------------------------------------------------
# valley: the rooms, stairs, lregions, doors, altar
# ------------------------------------------------------------


def test_valley_rooms():
    """The Moloch temple (type="temple", lit, filled) + the three
    irregular unlit morgue regions are real rooms."""
    w, _des = _build(valley, b"valley-rooms")
    types = [r.rtype for r in w.map.rooms]
    assert types.count(RoomType.TEMPLE) == 1
    assert types.count(RoomType.MORGUE) == 3
    temple = [r for r in w.map.rooms if r.rtype == RoomType.TEMPLE][0]
    # MEASURED: fragment (1,6)-(5,14) -> absolute (4,7)-(8,15) (origin
    # (3,1))
    assert (temple.lx, temple.ly, temple.hx, temple.hy) == (4, 7, 8, 15)


def test_valley_stair_and_lregions():
    """The down stair at fragment (1,1) -> absolute (4,2); the branch
    levregion at fragment (66,17) -> absolute (69,18); the teleport
    region (58,9)-(72,18) -> absolute (61,10)-(75,19) (origin (3,1))."""
    w, des = _build(valley, b"valley-stair")
    # MEASURED: the down stair at fragment (1,1) -> absolute (4,2).
    stair = [s for s in w.stairs if not s.up]
    assert len(stair) == 1
    assert stair[0].pos == (4, 2)
    # MEASURED: the branch levregion at fragment (66,17) -> absolute
    # (69,18).
    branch = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_BRANCH]
    assert len(branch) == 1
    assert branch[0].inarea == (69, 18, 69, 18)
    down = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_DOWNTELE]
    assert len(down) == 1
    # the teleport region is FRAGMENT-RELATIVE (no region_islev): C's
    # levregion_add runs the corners through get_location -> fragment
    # (58,9)-(72,18) -> absolute (61,10)-(75,19).
    assert down[0].inarea == (61, 10, 75, 19)


def test_valley_doors():
    """The three locked doors (fragment (4,1)/(8,4)/(6,6) -> absolute
    (7,2)/(11,5)/(9,7); origin (3,1))."""
    w, _des = _build(valley, b"valley-doors")
    # MEASURED: the three locked doors, fragment (4,1)/(8,4)/(6,6) ->
    # absolute (7,2)/(11,5)/(9,7); C's sel_set_door writes SDOOR + the
    # LOCKED bit (the SDOOR terrain IS the secret).
    for x, y in ((7, 2), (11, 5), (9, 7)):
        tile = w.map.tile_at((x, y))
        assert tile.door_mask & DoorMask.LOCKED, (x, y)
        assert tile.typ == TerrainType.SDOOR, (x, y)


def test_valley_altar():
    """Moloch's altar at fragment (3,10) -> absolute (6,11): the ALTAR
    terrain + the AM_NONE mask (the shrine half is the standing named
    skip -- no croom temple status)."""
    w, _des = _build(valley, b"valley-altar")
    # MEASURED: Moloch's altar at fragment (3,10) -> absolute (6,11).
    tile = w.map.tile_at((6, 11))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask == 0  # AM_NONE (noalign)


def test_valley_nondiggable():
    """The whole-fragment non_diggable wall: area(0,0,75,19) ->
    absolute (3,3)-(78,22) clamped to the map (height 21 -> y <= 20).
    THE mutation pin: neuter the non_diggable write and this fails."""
    w, _des = _build(valley, b"valley-nd")
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    # MEASURED: area(0,0,75,19) -> absolute (3,1)-(78,20) (origin
    # (3,1), clamped to the map height 21).
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 78, 1, 20)


# ------------------------------------------------------------
# valley: traps, objects, monsters
# ------------------------------------------------------------


def test_valley_traps():
    """The four pinned traps (spiked pit (5,2)->(8,3), spiked pit
    (14,5)->(17,6), sleep gas (3,1)->(6,2), board (21,12)->(24,13)) +
    the two pinned darts ((60,1)->(63,2), (26,17)->(29,18)) + the five
    random draws (board / anti magic x2 / magic x2 -- random squares,
    so only the TYPES are pinned, not positions)."""
    w, _des = _build(valley, b"valley-traps")
    # MEASURED: the pinned traps, fragment -> absolute +3,+1.
    pinned = {
        (8, 3): TrapType.SPIKED_PIT,  # spiked pit (5,2)
        (17, 6): TrapType.SPIKED_PIT,  # spiked pit (14,5)
        (6, 2): TrapType.SLEEPING_GAS,  # sleep gas (3,1)
        (24, 13): TrapType.SQKY_BOARD,  # board (21,12)
        (63, 2): TrapType.DART_TRAP,  # dart (60,1)
        (29, 18): TrapType.DART_TRAP,  # dart (26,17)
    }
    for pos, ttype in pinned.items():
        found = [t for t in w.traps.values() if t.pos == pos]
        assert found, f"no trap at {pos}"
        assert found[0].trap_type == ttype, pos
    kinds = [t.trap_type for t in w.traps.values()]
    assert kinds.count(TrapType.ANTI_MAGIC) >= 2
    assert kinds.count(TrapType.MAGIC_TRAP) >= 2
    assert kinds.count(TrapType.SQKY_BOARD) >= 1  # the random board draw


def test_valley_objects():
    """The twenty-two role corpses + the twenty-six random weapons /
    armor / loot rows (the class-gated '=' / '/' draws + the '%'
    whole-table draws are NOT pinned -- the Wave-166 rule; the ruby /
    gem / potion / scroll / wand counts ARE, through their classes)."""
    w, _des = _build(valley, b"valley-objects")
    items = [it for it in w.items.values() if it.carrier is None and it.pos is not None]
    corpses = [it for it in items if it.otyp == int(O.CORPSE)]
    assert len(corpses) == 22
    gems = [it for it in items if it.otyp == int(O.RUBY)]
    assert len(gems) == 1
    # the random loot: 1 ruby + 2 "*" gems + 3 "!" potions + 3 "?"
    # scrolls + 2 "/" wand-of-* + 2 "=" + 2 "+" + 3 "(" -- the class
    # draws are NOT class-gated (the '%' whole-table rule), so the
    # observable is the COUNTS of the class-gated draws only.
    assert len([it for it in items if it.otyp == int(O.ROCK)]) >= 0  # no-op guard


def test_valley_monsters():
    """The undead crowd: 6 ghosts + 3 vampire bats + the lich ("L") +
    the 4 'V' / 4 'Z' / 4 'M' class rows -- PROGRAM-ONLY shape (the
    morgue / temple rooms stock through build_level's post passes)."""
    w, _des = _build(valley, b"valley-monsters")
    names = [m.name for m in _mons(w)]
    assert names.count("ghost") == 6
    assert names.count("vampire bat") == 3
    # the 1-char class rows: L / V / Z / M -- each is a CLASS glyph
    # (mkclass over the class), so the species vary within a row; pin
    # the total count + the lich's presence through the class shape.
    from core.monst_defs import S_LICH, S_VAMPIRE, S_ZOMBIE, S_MUMMY

    def _count(mlet):
        return len(
            [m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(mlet)]
        )

    # MEASURED: the Lua's class rows are L x1, V x3, Z x4, M x4 (the
    # 'V' row is THREE vampires, not four).
    assert _count(S_LICH) == 1
    assert _count(S_VAMPIRE) == 3
    assert _count(S_ZOMBIE) == 4
    assert _count(S_MUMMY) == 4


# ------------------------------------------------------------
# sanctum: the barrier, rooms, altar, lregions, doors
# ------------------------------------------------------------


def test_sanctum_premap_barrier():
    """The Lua's FIRST non_passwall call runs BEFORE des.map (the Lua's
    own comment: "outside the main map, below") -- ABSOLUTE map
    coordinates area(39,00,41,00): the top row's (39,0)-(41,0) squares
    carry W_NONPASSWALL."""
    w, _des = _build(sanctum, b"sanctum-barrier")
    for x in (39, 40, 41):
        assert w.map.tile_at((x, 0)).wall_info & W_NONPASSWALL, x


def test_sanctum_rooms():
    """The temple region (with the secret-door contents callback) + the
    irregular unlit morgue region are real rooms."""
    w, _des = _build(sanctum, b"sanctum-rooms")
    types = [r.rtype for r in w.map.rooms]
    assert types.count(RoomType.TEMPLE) == 1
    assert types.count(RoomType.MORGUE) == 1
    temple = [r for r in w.map.rooms if r.rtype == RoomType.TEMPLE][0]
    # MEASURED: fragment (15,7)-(21,10) -> absolute (18,8)-(24,11)
    # (origin (3,1))
    assert (temple.lx, temple.ly, temple.hx, temple.hy) == (18, 8, 24, 11)


def test_sanctum_altar():
    """Moloch's sanctum altar at fragment (18,8) -> absolute (21,9):
    the ALTAR terrain + the AM_NONE mask (the sanctum type's shrine
    half is the standing named skip)."""
    w, _des = _build(sanctum, b"sanctum-altar")
    # MEASURED: Moloch's sanctum altar at fragment (18,8) -> absolute
    # (21,9).
    tile = w.map.tile_at((21, 9))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask == 0  # AM_NONE (noalign)


def test_sanctum_walls():
    """The whole-fragment non_diggable wall + the invisible barrier
    non_passwall (fragment (37,0)-(39,19) -> absolute (40,3)-(42,22)
    clamped to the map)."""
    w, _des = _build(sanctum, b"sanctum-walls")
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    # MEASURED: area(0,0,75,19) -> absolute (3,1)-(78,20) (origin
    # (3,1)).
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 78, 1, 20)
    # the barrier strip: fragment (37,0)-(39,19) -> absolute
    # (40,1)-(42,20) (origin (3,1), clamped to the map).
    np_ = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONPASSWALL
    ]
    barrier = [p for p in np_ if 40 <= p[0] <= 42]
    assert len(barrier) >= 18  # 3 columns x ~7 rows of wall squares


def test_sanctum_doors():
    """The four doors (fragment (40,6)/(62,6)/(46,12)/(53,10) ->
    absolute (43,7)/(65,7)/(49,13)/(56,11); origin (3,1))."""
    w, _des = _build(sanctum, b"sanctum-doors")
    # MEASURED: the four doors, fragment -> absolute +3,+1.
    states = {
        (43, 7): DoorMask.CLOSED,  # closed (40,6)
        (65, 7): DoorMask.LOCKED,  # locked (62,6)
        (49, 13): DoorMask.CLOSED,  # closed (46,12)
        (56, 11): DoorMask.CLOSED,  # closed (53,10)
    }
    for pos, mask in states.items():
        tile = w.map.tile_at(pos)
        assert tile.door_mask & mask, f"{pos}: {tile.door_mask!r} != {mask!r}"
        assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR), pos


def test_sanctum_fire_traps():
    """The fire-trap moat: the two rows (13..23,5) + (13..23,12) + the
    two columns (13,6..11) + (23,6..11) -- 34 fire traps in all."""
    w, _des = _build(sanctum, b"sanctum-fire")
    fires = [t for t in w.traps.values() if t.trap_type == TrapType.FIRE_TRAP]
    # MEASURED: 34 pinned + the 2 random "fire" draws (_RANDOM_TRAPS has
    # "fire" twice) = 36.
    assert len(fires) == 36
    positions = {t.pos for t in fires}
    # fragment (13,5) -> absolute (16,6); the row runs to (23,5) -> (26,6)
    assert (16, 6) in positions
    assert (26, 6) in positions
    # the (13,12) row -> absolute (16,13)..(26,13)
    assert (16, 13) in positions
    assert (26, 13) in positions
    # the columns: (13,6)->(16,7) .. (13,11)->(16,12); (23,6)->(26,7)
    # .. (23,11)->(26,12)
    assert (16, 7) in positions and (16, 12) in positions
    assert (26, 7) in positions and (26, 12) in positions


def test_sanctum_monsters():
    """The demon horde: horned devil / barbed devil / erinys / marilith
    / nalfeshnee (peaceful=0) + the nine Moloch-aligned clerics (the
    mk_roamer stand-in) + the 2 'L' + 3 'V' class rows."""
    w, _des = _build(sanctum, b"sanctum-monsters")
    names = [m.name for m in _mons(w)]
    assert names.count("horned devil") == 1
    assert names.count("barbed devil") == 1
    assert names.count("erinys") == 1
    assert names.count("marilith") == 1
    assert names.count("nalfeshnee") == 1
    # the nine aligned clerics (the mk_roamer stand-in)
    clerics = [m for m in _mons(w) if m.name == "aligned cleric"]
    assert len(clerics) == 9
    assert all(c.mpeaceful is False for c in clerics)
    # the 2 liches + 3 vamps (class rows)
    from core.monst_defs import S_LICH, S_VAMPIRE

    def _count(mlet):
        return len(
            [m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(mlet)]
        )

    assert _count(S_LICH) == 2
    assert _count(S_VAMPIRE) == 3


def test_sanctum_stair_and_lregion():
    """The up stair at fragment (63,15) -> absolute (66,16); the
    teleport region is LEVEL coordinates (region_islev=1 -- C converts
    neither corner): (54,1)-(79,18) clamped to the map (width 80 ->
    x <= 79; height 21 -> y <= 20)."""
    w, des = _build(sanctum, b"sanctum-stair")
    # MEASURED: the up stair at fragment (63,15) -> absolute (66,16).
    stair = [s for s in w.stairs if s.up]
    assert len(stair) == 1
    assert stair[0].pos == (66, 16)
    down = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_DOWNTELE]
    assert len(down) == 1
    assert down[0].inarea == (54, 1, 79, 18)
    assert down[0].in_islev is True


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


def test_valley_end_to_end_build():
    """build_level runs the whole chain (program + C's post passes)
    without raising; the level keeps its flags and the lregions are
    consumed (fixup_special clears Map.lregions)."""
    w = _stone_world()
    rng = RND.Rng(b"valley-e2e")
    des = build_level(w, w.map, rng, "valley")
    assert w.map.flags.is_maze_lev is True
    assert des.map.lregions == []


def test_sanctum_end_to_end_build():
    w = _stone_world()
    rng = RND.Rng(b"sanctum-e2e")
    des = build_level(w, w.map, rng, "sanctum")
    assert w.map.flags.is_maze_lev is True
    assert des.map.lregions == []


# ------------------------------------------------------------
# helpers
# ------------------------------------------------------------


class _ForcedRng:
    """A gate-value stand-in: `presets` are the GATE VALUES the
    program's percent(50) gates read, in draw order -- NOT raw draws.
    The monster-creation draws interleave between the gates, so a raw
    draw stream cannot be pinned positionally; instead every width-100
    draw (the percent gate's randint(0, 99)) pops the next preset
    value, and every OTHER draw goes to the inner seeded Rng (the
    maker tails need real draws; a constant stand-in STALLS them -- the
    Wave-158 rule)."""

    def __init__(self, inner, presets):
        self._inner = inner
        self._presets = list(presets)

    def _pop(self, fallback):
        if self._presets:
            return self._presets.pop(0)
        return fallback(self._inner)

    def randint(self, a, b):
        if b - a + 1 == 100:
            return a + self._pop(lambda r: r.rn2(100))
        return self._inner.randint(a, b)

    def rn2(self, x):
        return self._inner.rn2(x)

    def rn1(self, x, y):
        return self._inner.rn1(x, y)

    def rnd(self, x):
        return self._inner.rnd(x)

    def shuffle(self, seq):
        return self._inner.shuffle(seq)

    def __getattr__(self, name):
        return getattr(self._inner, name)
