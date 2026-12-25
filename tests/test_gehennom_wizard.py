"""PLAN-SPLEV phase 9, §6 row 11: the Wizard's tower (wizard1-3).

The pins for ``dat/wizard1.lua`` .. ``wizard3.lua``
(``core/levels/wizard1.py`` .. ``wizard3.py``): the registry, the
29x13 fragments' byte-exactness, the MEASURED origin (25, 5), the
terrain counts after ``hell_tweaks``, the lregions / rooms / ladders /
doors / walls / monsters / traps, the morgue SECRET-door contents
callback (wizard1, mask D_SECRET), wizard3's portal levregion named
fakewiz1 + the arrival-chamber secret door, and the protected-area
capture (769 points: 405 outside bounds2 + 364 fragment squares).

``hell_tweaks`` reads ``u.depth``: the world needs the dungeon topology
(the Wave-187 ``_hell_world`` shape).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from conftest import make_world
from core import rnd as RND
from core.des import Des
from core.dungeon import init_dungeons
from core.levels import LEVELS
from core.levels import wizard1, wizard2, wizard3  # noqa: F401  (the registry)
from core.objects import O
from core.types import (
    DLevel,
    DoorMask,
    LevelRegionType,
    Map,
    TerrainType,
    Tile,
    TrapType,
    W_NONDIGGABLE,
    W_NONPASSWALL,
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"


def _stone_world(width=80, height=21):
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _hell_world(seed: bytes = b"topo-probe", dlevel: int = 3):
    w = _stone_world()
    init_dungeons(w, RND.Rng(seed))
    dnum = next(i for i, d in enumerate(w.dungeons) if d.name == "Gehennom")
    w.uz = DLevel(dnum=dnum, dlevel=dlevel)
    return w


def _build(mod, seed: bytes = b"probe"):
    w = _hell_world()
    rng: Any = RND.Rng(seed)
    des = Des(world=w, map=w.map, rng=rng)
    mod.build(des)
    return w, des


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


def _floor(w):
    return [it for it in w.items.values() if it.carrier is None and it.pos is not None]


def _counts(w):
    out: dict = {}
    for row in w.map.tiles:
        for t in row:
            out[t.typ.name] = out.get(t.typ.name, 0) + 1
    return out


def _lua_rows(name: str):
    text = (TMP / name).read_text(encoding="utf-8")
    m = re.search(r"map = \[\[(.*?)\]\]", text, re.S)
    assert m is not None, f"no map in {name}"
    body = m.group(1)
    assert body.startswith("\n")
    return body[1:].split("\n")[:-1]


def _wall_points(w, flag):
    return [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & flag
    ]


def _bbox(points):
    xs = [x for x, _ in points]
    ys = [y for _, y in points]
    return (min(xs), min(ys), max(xs), max(ys))


def _doors(w):
    return sorted(
        (x, y, w.map.tile_at((x, y)).door_mask)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in (TerrainType.DOOR, TerrainType.SDOOR)
    )


# ------------------------------------------------------------
# the registry + the fragments
# ------------------------------------------------------------


@pytest.mark.parametrize("name", ["wizard1", "wizard2", "wizard3"])
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(wizard1, "wizard1.lua"), (wizard2, "wizard2.lua"), (wizard3, "wizard3.lua")],
)
@pytest.mark.skipif(
    not (TMP / "wizard3.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs a copy of "
        "the dat files under tests/_dat_tmp/ (the pytest sandbox "
        "cannot see the NetHack clone -- the Wave-157 rule).  Copy them "
        "back to re-run."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row."""
    lua = _lua_rows(name)
    port = mod._MAP.split("\n")[:-1]
    facts = []
    if len(lua) != len(port):
        facts.append(f"ROWCOUNT lua={len(lua)} port={len(port)}")
    for i, (lr, pr) in enumerate(zip(lua, port)):
        if lr.rstrip() != pr.rstrip():
            facts.append(f"row {i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts[:6])


@pytest.mark.parametrize("mod", [wizard1, wizard2, wizard3])
def test_origin_and_flags(mod):
    """MEASURED: the 29x13 fragments centre at (25, 5) (xstart = 2 +
    (78 - 2 - 29) / 2 = 25; ystart = 2 + (20 - 2 - 13) / 2 = 4 -> the
    odd-bump -> 5); the level flags mazelevel / noteleport / hardfloor."""
    w, _des = _build(mod)
    assert w.map.flags.is_maze_lev is True
    assert w.map.flags.noteleport is True
    assert w.map.flags.hardfloor is True
    assert _des.allow_flips == 3


def test_wizard1_origin_through_the_moat():
    """wizard1's moat ring (28 ``}`` squares) spans (38,7)-(44,13) --
    the fragment's rows 2..8 / columns 13..19 -> origin (25, 5)."""
    w, _des = _build(wizard1)
    moat = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.MOAT
    ]
    assert len(moat) == 28
    assert _bbox(moat) == (38, 7, 44, 13)


def test_wizard3_origin_through_the_moat():
    """wizard3's moat ring spans (33,9)-(39,15) -> origin (25, 5)."""
    w, _des = _build(wizard3)
    moat = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.MOAT
    ]
    assert len(moat) == 28
    assert _bbox(moat) == (33, 9, 39, 15)


def test_wizard3_arrival_chamber_secret_door():
    """The arrival chamber's ``percent(50)`` contents callback: the
    room is (45,11)-(51,16); MEASURED on the ``probe`` seed the gate
    failed with wall = "north" -> the door square (45,10) and the mask
    keeps the D_SECRET bit (C's create_door write, sp_lev.c 1805)."""
    w, des = _build(wizard3)
    rooms = [(r.lx, r.ly, r.hx, r.hy) for r in des.map.rooms]
    assert (45, 11, 51, 16) in rooms
    assert (45, 10, DoorMask.SECRET) in _doors(w)


# ------------------------------------------------------------
# wizard1
# ------------------------------------------------------------


def test_wizard1_terrain_and_walls():
    """The MEASURED ``probe``-seed terrain counts + the four
    non_diggable / non_passwall areas (bbox (25,5)-(52,17), 283
    squares each).

    Wave 201 re-grounded: the long-worm tail draws (makemon.c
    1405-1409) shifted the level's draw stream."""
    w, _des = _build(wizard1)
    assert _counts(w) == {
        "HWALL": 635,
        "LADDER": 1,
        "LAVAPOOL": 97,
        "MOAT": 28,
        "ROOM": 635,
        "SDOOR": 8,
        "STONE": 217,
        "VWALL": 59,
    }
    nd = _wall_points(w, W_NONDIGGABLE)
    assert len(nd) == 283
    assert _bbox(nd) == (25, 5, 52, 17)
    np_ = _wall_points(w, W_NONPASSWALL)
    assert len(np_) == 283
    assert _bbox(np_) == (25, 5, 52, 17)


def test_wizard1_lregions_rooms_ladder():
    """The four lregions (three ``region_islev`` with the fragment-frame
    exclude (0,0,28,12) -> (25,5,53,17); the teleport exclude
    (0,0,27,12) -> (25,5,52,17)), the morgue + arrival room, the down
    ladder at fragment (6,5) -> (31,10)."""
    w, des = _build(wizard1)
    got = [
        (LevelRegionType(r.rtype), r.inarea, r.delarea, r.rname)
        for r in des.map.lregions
    ]
    assert got == [
        (LevelRegionType.LR_UPSTAIR, (1, 0, 79, 20), (25, 5, 53, 17), None),
        (LevelRegionType.LR_DOWNSTAIR, (1, 0, 79, 20), (25, 5, 53, 17), None),
        (LevelRegionType.LR_BRANCH, (1, 0, 79, 20), (25, 5, 53, 17), None),
        (LevelRegionType.LR_TELE, (1, 0, 79, 20), (25, 5, 52, 17), None),
    ]
    rooms = [(r.rtype.name, r.lx, r.ly, r.hx, r.hy) for r in des.map.rooms]
    assert rooms == [("MORGUE", 37, 6, 45, 14), ("OROOM", 26, 6, 35, 16)]
    ladders = [s for s in w.stairs if s.is_ladder]
    assert [(s.pos, s.up) for s in ladders] == [((31, 10), False)]


def test_wizard1_monsters_doors_traps():
    """The Wizard of Yendor asleep at fragment (16,5) -> (41,10), the
    hell hound / vampire lord pair, the 8 SDOOR squares (the 7 'S'
    fragment squares + the morgue secret door at (41,15) with the
    D_SECRET mask), the 4 board traps and a 9-trap total (Wave 201's
    re-grounding: the long-worm tail draws shifted the fill)."""
    w, _des = _build(wizard1)
    mons = {(m.name, m.pos, m.sleeping) for m in _mons(w)}
    assert ("Wizard of Yendor", (41, 10), 1) in mons
    assert ("hell hound", (40, 10), 0) in mons
    assert ("vampire leader", (42, 10), 0) in mons
    assert len(_mons(w)) == 28
    doors = _doors(w)
    assert (41, 15, DoorMask.SECRET) in doors
    assert len(doors) == 8
    boards = sorted(
        t.pos for t in w.traps.values() if t.trap_type == TrapType.SQKY_BOARD
    )
    assert boards == [(40, 10), (41, 9), (41, 11), (42, 10)]
    assert len(w.traps) == 9


def test_wizard1_book_of_the_dead():
    """The local treasure: ``des.object("Book of the Dead", 16, 05)``
    at fragment (16,5) -> (41,10) and the ``ruby`` loot row somewhere."""
    w, _des = _build(wizard1)
    got = {(O(it.otyp).name, it.pos) for it in _floor(w)}
    assert ("SPE_BOOK_OF_THE_DEAD", (41, 10)) in got
    assert any(name == "RUBY" for name, _pos in got)


# ------------------------------------------------------------
# wizard2
# ------------------------------------------------------------


def test_wizard2_terrain_rooms_ladders_doors():
    """The MEASURED terrain counts, the arrival room (26,6)-(51,16) +
    the ZOO (34,8)-(42,14), the ladder pair (up (37,6) = fragment
    (12,1); down (39,16) = fragment (14,11)) and the two closed doors
    ((40,7) = fragment (15,2); (36,15) = fragment (11,10))."""
    w, des = _build(wizard2)
    assert _counts(w) == {
        "HWALL": 625,
        "IRONBARS": 56,
        "LADDER": 2,
        "LAVAPOOL": 79,
        "ROOM": 641,
        "SDOOR": 12,
        "STONE": 217,
        "VWALL": 48,
    }
    rooms = [(r.rtype.name, r.lx, r.ly, r.hx, r.hy) for r in des.map.rooms]
    assert rooms == [("OROOM", 26, 6, 51, 16), ("ZOO", 34, 8, 42, 14)]
    ladders = sorted((s.pos, s.up) for s in w.stairs if s.is_ladder)
    assert ladders == [((37, 6), True), ((39, 16), False)]
    doors = _doors(w)
    assert (40, 7, DoorMask.CLOSED) in doors
    assert (36, 15, DoorMask.CLOSED) in doors


def test_wizard2_walls_are_non_diggable_and_non_passable():
    w, _des = _build(wizard2)
    nd = _wall_points(w, W_NONDIGGABLE)
    assert len(nd) == 364
    assert _bbox(nd) == (25, 5, 52, 17)
    assert len(_wall_points(w, W_NONPASSWALL)) == 364


# ------------------------------------------------------------
# wizard3
# ------------------------------------------------------------


def test_wizard3_terrain_lregions_rooms():
    """wizard3's five lregions (adds the portal named fakewiz1 at
    fragment (25,11) -> (50,16)), the morgue / beehive / arrival room
    rects and the up ladder at fragment (11,7) -> (36,12).

    Wave 261 re-grounded the counts: the mkobj genesis roll (C
    886-887) shifted the stream past ``flip_level_rnd``'s coin -- the
    level comes out vertical-flipped (the lava pool counts move)."""
    w, des = _build(wizard3)
    assert _counts(w) == {
        "HWALL": 651,
        "LADDER": 1,
        "LAVAPOOL": 77,
        "MOAT": 28,
        "ROOM": 647,
        "SDOOR": 6,
        "STONE": 217,
        "VWALL": 53,
    }
    got = [
        (LevelRegionType(r.rtype), r.inarea, r.delarea, r.rname)
        for r in des.map.lregions
    ]
    assert got == [
        (LevelRegionType.LR_UPSTAIR, (1, 0, 79, 20), (25, 5, 53, 17), None),
        (LevelRegionType.LR_DOWNSTAIR, (1, 0, 79, 20), (25, 5, 53, 17), None),
        (LevelRegionType.LR_BRANCH, (1, 0, 79, 20), (25, 5, 53, 17), None),
        (LevelRegionType.LR_TELE, (1, 0, 79, 20), (25, 5, 52, 17), None),
        (LevelRegionType.LR_PORTAL, (50, 16, 50, 16), (-1, -1, -1, -1), "fakewiz1"),
    ]
    rooms = [(r.rtype.name, r.lx, r.ly, r.hx, r.hy) for r in des.map.rooms]
    assert rooms == [
        ("MORGUE", 32, 8, 40, 16),
        ("BEEHIVE", 42, 11, 43, 16),
        ("OROOM", 45, 11, 51, 16),
    ]
    ladders = [s for s in w.stairs if s.is_ladder]
    assert [(s.pos, s.up) for s in ladders] == [((36, 12), True)]


def test_wizard3_closed_door_and_monsters():
    """``des.door("closed", 18, 05)`` -> (43,10) mask CLOSED; the 'L'
    row (a demilich on the probe seed) at fragment (10,7) -> (35,12) and
    the vampire lord at (12,7) -> (37,12)."""
    w, _des = _build(wizard3)
    assert w.map.tile_at((43, 10)).door_mask == DoorMask.CLOSED
    mons = {(m.name, m.pos) for m in _mons(w)}
    assert ("demilich", (35, 12)) in mons
    assert ("vampire leader", (37, 12)) in mons
    assert len(_mons(w)) == 20


# ------------------------------------------------------------
# the protected area (the Wave-190 capture pin shape)
# ------------------------------------------------------------


@pytest.mark.parametrize("mod", [wizard1, wizard2, wizard3])
def test_wizard_protected_area(monkeypatch, mod):
    """``protected = bounds2.negate() | map_sel``: bounds2 is the same
    mazegrid rectangle (1275 points -> 405 outside) and map_sel is the
    29x13 fragment MINUS its 13 ``x`` squares = 364 -> 769.  The
    capture pins the argument hell_tweaks receives."""
    from core import nhlib

    seen: dict = {}
    real = nhlib.hell_tweaks

    def _wrap(des, sel):
        seen["n"] = sel.numpoints()
        seen["centre"] = sel.getpoint(41, 10)
        return real(des, sel)

    monkeypatch.setattr(nhlib, "hell_tweaks", _wrap)
    _build(mod)
    assert seen["n"] == 769, (mod.__name__, seen["n"])
    assert seen["centre"] == 1, mod.__name__
