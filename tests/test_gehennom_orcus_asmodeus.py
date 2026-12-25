"""PLAN-SPLEV phase 9, §6 row 11: Orcus' ghost town + Asmodeus' lair
(``orcus``, ``asmodeus``).

The pins for ``dat/orcus.lua`` + ``dat/asmodeus.lua``
(``core/levels/orcus.py`` + ``core/levels/asmodeus.py``): the registry,
the fragments' byte-exactness, the MEASURED origins (orcus (33,3) for
the 45x17 ``right``/``center`` fragment; asmodeus (15,5) + (35,9) for
the ``half-left``/``half-right`` pair), the terrain counts after
``hell_tweaks``, the lregions / rooms / stairs / altar / doors / traps
/ monsters / objects, the ``math.random(0, 1)`` magic-marker gate (two
seeds) and the protected-area captures (orcus 1170 = 405 + 765;
asmodeus 817 = 405 + 252 + 165 - 5 overlap).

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
from core.levels import asmodeus, orcus  # noqa: F401  (the registry)
from core.objects import O
from core.types import (
    DLevel,
    DoorMask,
    LevelRegionType,
    Map,
    TerrainType,
    Tile,
    TrapType,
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


def _lua_maps(name: str):
    """Every ``map = [[...]]`` fragment of a dat file, rows split (the
    Lua's leading newline is data -- the Wave-156 rule -- and the port
    drops it, so it is stripped here)."""
    text = (TMP / name).read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"map\s*=\s*\[\[(.*?)\]\]", text, re.S):
        body = m.group(1)
        assert body.startswith("\n")
        out.append(body[1:].split("\n")[:-1])
    return out


def _doors(w):
    return sorted(
        (x, y, w.map.tile_at((x, y)).door_mask)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in (TerrainType.DOOR, TerrainType.SDOOR)
    )


def _bbox(points):
    xs = [x for x, _ in points]
    ys = [y for _, y in points]
    return (min(xs), min(ys), max(xs), max(ys))


def _capture(monkeypatch, mod, seed: bytes = b"probe"):
    """Build ``mod`` while recording what ``des.map`` returned (the
    fragment selections) and what ``hell_tweaks`` received."""
    from core import des as D
    from core import nhlib

    seen: dict = {"boxes": []}
    real_map = D.map_
    real_tw = nhlib.hell_tweaks

    def _map_wrap(des, *a, **k):
        sel = real_map(des, *a, **k)
        pts = list(sel.iterate())
        seen["boxes"].append((_bbox(pts), len(pts)))
        return sel

    def _tw_wrap(des, sel):
        seen["prot"] = sel.numpoints()
        seen["prot_c"] = sel.getpoint(40, 10)
        return real_tw(des, sel)

    monkeypatch.setattr(D, "map_", _map_wrap)
    monkeypatch.setattr(nhlib, "hell_tweaks", _tw_wrap)
    w, des = _build(mod, seed)
    return w, des, seen


# ------------------------------------------------------------
# the registry + the fragments
# ------------------------------------------------------------


@pytest.mark.parametrize("name", ["orcus", "asmodeus"])
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name,attrs",
    [
        (orcus, "orcus.lua", ["_MAP"]),
        (asmodeus, "asmodeus.lua", ["_MAP1", "_MAP2"]),
    ],
)
@pytest.mark.skipif(
    not (TMP / "orcus.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs a copy of "
        "the dat files under tests/_dat_tmp/ (the pytest sandbox "
        "cannot see the NetHack clone -- the Wave-157 rule).  Copy them "
        "back to re-run."
    ),
)
def test_fragment_byte_exact(mod, name, attrs):
    """The hand-ported literal vs the dat file, row by row."""
    lua = _lua_maps(name)
    assert len(lua) == len(attrs)
    facts = []
    for attr, lrows in zip(attrs, lua):
        port = getattr(mod, attr).split("\n")[:-1]
        if len(lrows) != len(port):
            facts.append(f"{attr} ROWCOUNT lua={len(lrows)} port={len(port)}")
        for i, (lr, pr) in enumerate(zip(lrows, port)):
            if lr.rstrip() != pr.rstrip():
                facts.append(f"{attr} row {i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts[:6])


def test_orcus_fragment_origin(monkeypatch):
    """MEASURED: the 45x17 ``right``/``center`` fragment at (33,3)
    (xstart = x_maze_max - wid - 1 = 32 -> the odd-bump -> 33; ystart
    = 2 + (20 - 2 - 17) / 2 = 2 -> the odd-bump -> 3); all 765 squares
    are map squares (no MAX_TYPE column in this fragment)."""
    _w, _des, seen = _capture(monkeypatch, orcus)
    assert seen["boxes"] == [((33, 3, 77, 19), 765)]


def test_asmodeus_fragment_origins(monkeypatch):
    """MEASURED: asmo1 the 21x12 ``half-left``/``center`` fragment at
    (15,5) (xstart = 2 + (78 - 2 - 21) / 4 = 2 + 13 = 15, odd -> no
    bump; ystart = 2 + (20 - 2 - 12) / 2 = 5, odd); asmo2 the 33x5
    ``half-right``/``center`` fragment at (35,9) (xstart = 2 + ((78 -
    2 - 33) * 3) / 4 = 2 + 32 = 34 -> the odd-bump -> 35; ystart = 2 +
    (20 - 2 - 5) / 2 = 8 -> the odd-bump -> 9)."""
    _w, _des, seen = _capture(monkeypatch, asmodeus)
    assert seen["boxes"] == [((15, 5, 35, 16), 252), ((35, 9, 67, 13), 165)]


# ------------------------------------------------------------
# orcus
# ------------------------------------------------------------


def test_orcus_flags_and_terrain():
    """The flags (mazelevel / shortsighted, no noflip) and the MEASURED
    ``probe``-seed terrain counts after ``hell_tweaks``.

    Wave 201 re-grounded: a long worm created by the maze fill now
    draws its tail exactly as C does (makemon.c 1405-1409), so the
    level's own draw stream shifted and the counts are the new
    measurement.  Wave 261 re-grounded again: the mkobj genesis roll
    (C 886-887) spends one rn2(100) per poisonable weapon, which flips
    ``flip_level_rnd``'s coin (the level comes out vertical-flipped:
    the IRONBARS column joins the count)."""
    w, des = _build(orcus)
    assert w.map.flags.is_maze_lev is True
    assert w.map.flags.shortsighted is True
    assert des.allow_flips == 3
    assert _counts(w) == {
        "ALTAR": 1,
        "DOOR": 16,
        "HWALL": 432,
        "IRONBARS": 110,
        "ROOM": 838,
        "STAIRS": 1,
        "STONE": 217,
        "VWALL": 65,
    }


def test_orcus_rooms_lregions_altar_stair():
    """The three special-room records (the morgue (55,15)-(58,19) and
    the two shops), the three ``region_islev`` lregions, the sanctum
    altar (no temple room -> mask 0, C: create_altar 2477) at (57,10)
    and the down stair at (66,18) = fragment (33,15)."""
    w, des = _build(orcus)
    rooms = [(r.rtype.name, r.lx, r.ly, r.hx, r.hy, r.needfill) for r in des.map.rooms]
    assert rooms == [
        ("MORGUE", 55, 15, 58, 19, 1),
        ("SHOPBASE", 65, 12, 70, 15, 1),
        ("SHOPBASE", 45, 3, 48, 7, 1),
    ]
    got = [
        (LevelRegionType(r.rtype), r.inarea, r.delarea, r.rname)
        for r in des.map.lregions
    ]
    assert got == [
        (LevelRegionType.LR_UPSTAIR, (1, 0, 12, 20), (20, 1, 70, 20), None),
        (LevelRegionType.LR_BRANCH, (1, 0, 12, 20), (20, 1, 70, 20), None),
        (LevelRegionType.LR_TELE, (1, 0, 12, 20), (20, 1, 70, 20), None),
    ]
    altars = [
        (x, y, w.map.tile_at((x, y)).altarmask)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.ALTAR
    ]
    assert altars == [(57, 10, 0)]
    assert sorted((s.pos, s.up) for s in w.stairs if not s.is_ladder) == [
        ((66, 18), False)
    ]


def test_orcus_doors():
    """16 door squares (the 16 dat rows all land): the ``nodoor`` rows
    at (36,8)/(46,11) carry mask 0, the ``open`` rows ISOPEN and the
    ``closed`` rows CLOSED."""
    w, _des = _build(orcus)
    doors = _doors(w)
    assert len(doors) == 16
    assert (36, 8, DoorMask(0)) in doors
    assert (46, 11, DoorMask(0)) in doors
    assert (36, 11, DoorMask.ISOPEN) in doors
    assert (56, 5, DoorMask.CLOSED) in doors
    assert (74, 8, DoorMask.CLOSED) in doors
    assert (74, 11, DoorMask.ISOPEN) in doors


def test_orcus_traps_monsters():
    """The 8 dat traps + the 13 that the mazewalk's
    ``fill_empty_maze`` stocks -> 31 (Wave 201's re-grounding: the
    long-worm tail draws shifted the maze fill); the monster crowd:
    Orcus at fragment (33,15) -> (66,18), the seven named companions,
    the 23 random companions and the five random rows (60 monsters
    with the fill's own -- Wave 261's genesis roll re-shuffled the
    maze stock)."""
    w, _des = _build(orcus)
    assert len(w.traps) == 31
    kinds = [t.trap_type for t in w.traps.values()]
    for kind in (
        TrapType.SPIKED_PIT,
        TrapType.SLEEPING_GAS,
        TrapType.ANTI_MAGIC,
        TrapType.FIRE_TRAP,
        TrapType.MAGIC_TRAP,
    ):
        assert kind in kinds, kind
    # the 8 dat rows: 1 spiked pit / 1 sleep gas / 1 anti magic / 3 fire /
    # 2 magic (the fill's own traps add to these counts)
    assert kinds.count(TrapType.FIRE_TRAP) >= 3
    assert kinds.count(TrapType.MAGIC_TRAP) >= 2
    assert kinds.count(TrapType.SPIKED_PIT) >= 1
    mons = _mons(w)
    assert len(mons) == 60
    named = {(m.name, m.pos) for m in mons}
    assert ("Orcus", (66, 18)) in named
    assert ("human zombie", (65, 18)) in named  # companion row (32,15)
    assert ("shade", (65, 17)) in named
    assert ("shade", (65, 19)) in named
    assert ("vampire", (68, 19)) in named
    assert ("vampire", (68, 17)) in named
    assert ("vampire leader", (69, 17)) in named
    assert ("vampire leader", (69, 18)) in named


def test_orcus_magic_marker_gate_two_seeds():
    """``if math.random(0, 1) == 1`` (= rn2(2)): the ``probe`` seed
    takes the magic-marker arm, the ``b`` seed the magic-lamp arm (the
    two-seed guard against a constant pick -- the Wave-173 rule).
    Wave 261 re-grounded the ``b`` seed: the mkobj genesis roll
    shifted the stream past the coin (the ``b`` build now lands the
    marker arm too), so the lamp arm's seed is ``s1`` (measured --
    the guard's two-seed shape is kept)."""
    w, _des = _build(orcus, b"probe")
    names = {O(it.otyp).name for it in _floor(w)}
    assert "MAGIC_MARKER" in names
    assert "MAGIC_LAMP" not in names
    w, _des = _build(orcus, b"s1")
    names = {O(it.otyp).name for it in _floor(w)}
    assert "MAGIC_LAMP" in names
    assert "MAGIC_MARKER" not in names


def test_orcus_protected_area(monkeypatch):
    """``protected = bounds2:negate() | orcus1``: bounds2 is the same
    mazegrid rectangle (1275 points -> 405 outside) and map_sel the
    45x17 fragment (765) -> 1170."""
    _w, _des, seen = _capture(monkeypatch, orcus)
    assert seen["prot"] == 1170
    assert seen["prot_c"] == 1


# ------------------------------------------------------------
# asmodeus
# ------------------------------------------------------------


def test_asmodeus_flags_and_terrain():
    """The flag (mazelevel; no noflip) and the MEASURED ``probe``-seed
    terrain counts after ``hell_tweaks``."""
    w, des = _build(asmodeus)
    assert w.map.flags.is_maze_lev is True
    assert des.allow_flips == 3
    assert _counts(w) == {
        "DOOR": 4,
        "HWALL": 693,
        "IRONBARS": 28,
        "LAVAPOOL": 11,
        "ROOM": 691,
        "SDOOR": 3,
        "STAIRS": 1,
        "STONE": 217,
        "VWALL": 32,
    }


def test_asmodeus_lregions_and_no_rooms():
    """The three ``region_islev`` lregions (between the two maps) and
    the NO room records: the contents' ``des.region(selection.area(...),
    "unlit")`` is C's argc==2 arm (lspo_region 5623-5641), which only
    writes the lit flags."""
    w, des = _build(asmodeus)
    assert des.map.rooms == []
    got = [
        (LevelRegionType(r.rtype), r.inarea, r.delarea, r.rname)
        for r in des.map.lregions
    ]
    assert got == [
        (LevelRegionType.LR_UPSTAIR, (1, 0, 6, 20), (6, 1, 70, 16), None),
        (LevelRegionType.LR_BRANCH, (1, 0, 6, 20), (6, 1, 70, 16), None),
        (LevelRegionType.LR_TELE, (1, 0, 6, 20), (6, 1, 70, 16), None),
    ]


def test_asmodeus_doors_and_stair():
    """The four dat doors (asmo1's closed/locked/closed at (19,8) /
    (33,9) / (33,13) and asmo2's closed at (67,11)) plus the three
    fragment ``S`` squares (SDOOR, mask 0); the down stair at (28,12)
    = asmo1 fragment (13,7)."""
    w, _des = _build(asmodeus)
    doors = _doors(w)
    assert len(doors) == 7
    assert (19, 8, DoorMask.CLOSED) in doors
    assert (33, 9, DoorMask.LOCKED) in doors
    assert (33, 13, DoorMask.CLOSED) in doors
    assert (67, 11, DoorMask.CLOSED) in doors
    assert (29, 7, DoorMask(0)) in doors  # the fragment S (row 2, col 14)
    assert sorted((s.pos, s.up) for s in w.stairs if not s.is_ladder) == [
        ((28, 12), False)
    ]


def test_asmodeus_traps_monsters(monkeypatch):
    """The 10 dat traps + the 9 the asmo2 mazewalk's fill stocks -> 19;
    Asmodeus at asmo1 fragment (12,7) -> (27,12); the three ``"&"``
    class rows are DEMON class and the ``"V"`` rows VAMPIRE class."""
    w, _des = _build(asmodeus)
    assert len(w.traps) == 19
    kinds = [t.trap_type for t in w.traps.values()]
    assert kinds.count(TrapType.ANTI_MAGIC) == 2
    assert kinds.count(TrapType.FIRE_TRAP) == 4
    assert kinds.count(TrapType.MAGIC_TRAP) == 4
    at = {t.pos: t.trap_type for t in w.traps.values()}
    assert at.get((20, 7)) == TrapType.SPIKED_PIT  # fragment (5,2)
    assert at.get((23, 11)) == TrapType.FIRE_TRAP  # fragment (8,6)
    mons = _mons(w)
    assert len(mons) == 15
    named = {(m.name, m.pos) for m in mons}
    assert ("Asmodeus", (27, 12)) in named
    assert ("ghost", (26, 12)) in named  # asmo1 fragment (11,7)
    assert ("horned devil", (25, 10)) in named  # fragment (10,5)
    # the class rows: 3 DEMON + 3 VAMPIRE (+ the fill's own monsters)
    from core.monst import MonsterClass

    vamps = [
        m
        for m in mons
        if m.mdata is not None and m.mdata.mlet == int(MonsterClass.VAMPIRE)
    ]
    assert len(vamps) >= 3


def test_asmodeus_protected_area(monkeypatch):
    """``protected = bounds2:negate() | asmo1 | asmo2``: 405 outside
    bounds2 + 252 (asmo1) + 165 (asmo2) - the 5-square overlap in
    column 35 (asmo1's x=35 column rows 9..13) -> 817."""
    _w, _des, seen = _capture(monkeypatch, asmodeus)
    assert seen["prot"] == 817
    assert seen["prot_c"] == 1
