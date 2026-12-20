"""PLAN-SPLEV phase 9, §6 row 11: Baalzebub's lair (``baalz``).

The pins for ``dat/baalz.lua`` (``core/levels/baalz.py``): the
registry, the fragment's byte-exactness (the space-padded 49-wide
rows), the MEASURED origin (29, 5) and the FRAME STAYING on the
fragment (C's lspo_map resets it only for a contents callback), the
solidfill shell + the two flags, the terrain counts, the three
``region_islev`` lregions, the ``non_diggable`` selection, the locked
door / SDOOR rows, the down stair, the two ``P`` pools, the traps and
the monsters / objects.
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
from core.levels import baalz  # noqa: F401  (the registry)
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


def _build(seed: bytes = b"probe"):
    w = _hell_world()
    rng: Any = RND.Rng(seed)
    des = Des(world=w, map=w.map, rng=rng)
    baalz.build(des)
    return w, des


def _counts(w):
    out: dict = {}
    for row in w.map.tiles:
        for t in row:
            out[t.typ.name] = out.get(t.typ.name, 0) + 1
    return out


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


def _floor(w):
    return [it for it in w.items.values() if it.carrier is None and it.pos is not None]


def _doors(w):
    return sorted(
        (x, y, w.map.tile_at((x, y)).door_mask)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in (TerrainType.DOOR, TerrainType.SDOOR)
    )


def test_registry_carries():
    assert "baalz" in LEVELS


@pytest.mark.skipif(
    not (TMP / "baalz.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs a copy of "
        "the dat files under tests/_dat_tmp/ (the pytest sandbox "
        "cannot see the NetHack clone -- the Wave-157 rule).  Copy them "
        "back to re-run."
    ),
)
def test_fragment_byte_exact():
    """The hand-ported literal (ljust(49)-padded) vs the dat file."""
    text = (TMP / "baalz.lua").read_text(encoding="utf-8")
    m = re.search(r"map\s*=\s*\[\[(.*?)\]\]", text, re.S)
    assert m is not None
    body = m.group(1)
    assert body.startswith("\n")
    lua = body[1:].split("\n")[:-1]
    port = baalz._MAP.split("\n")[:-1]
    facts = []
    if len(lua) != len(port):
        facts.append(f"ROWCOUNT lua={len(lua)} port={len(port)}")
    for i, (lr, pr) in enumerate(zip(lua, port)):
        if lr.rstrip() != pr.rstrip():
            facts.append(f"row {i}: lua={lr!r} port={pr!r}")
        if len(lr) != len(pr):
            facts.append(f"row {i} WIDTH lua={len(lr)} port={len(pr)}")
    assert not facts, str(facts[:6])


def test_origin_and_frame_stays_on_fragment(monkeypatch):
    """MEASURED: the 49x13 ``right``/``center`` fragment at (29, 5)
    (xstart = x_maze_max - wid - 1 = 78 - 49 - 1 = 28 -> the odd-bump
    -> 29; ystart = 2 + (20 - 2 - 13) / 2 = 4 -> the odd-bump -> 5),
    all 637 squares mapped, and ``des.frame`` STILL (29, 5, 49, 13)
    after the call (no contents callback -> C's reset_xystart_size is
    not run)."""
    from core import des as D

    seen: dict = {}
    real_map = D.map_

    def _map_wrap(des, *a, **k):
        sel = real_map(des, *a, **k)
        pts = list(sel.iterate())
        xs = [x for x, _ in pts]
        ys = [y for _, y in pts]
        seen["bbox"] = (min(xs), min(ys), max(xs), max(ys))
        seen["n"] = len(pts)
        seen["frame"] = (
            des.frame.xstart,
            des.frame.ystart,
            des.frame.xsize,
            des.frame.ysize,
        )
        return sel

    monkeypatch.setattr(D, "map_", _map_wrap)
    _build()
    assert seen["bbox"] == (29, 5, 77, 17)
    assert seen["n"] == 637
    assert seen["frame"] == (29, 5, 49, 13)


def test_flags_and_terrain():
    """The solidfill shell (fg " " -> STONE, lit 0) + the corrmaze flag,
    and the MEASURED ``probe``-seed terrain counts."""
    w, des = _build()
    assert w.map.flags.is_maze_lev is True
    assert w.map.flags.corrmaze is True
    assert des.allow_flips == 3
    assert _counts(w) == {
        "DOOR": 1,
        "HWALL": 255,
        "IRONBARS": 2,
        "POOL": 2,
        "ROOM": 473,
        "SDOOR": 4,
        "STAIRS": 1,
        "STONE": 911,
        "VWALL": 31,
    }


def test_lregions_and_nondiggable():
    """The three ``region_islev`` lregions (inarea (1,0,15,20), the
    exclude (15,1,70,16)) and the ``non_diggable`` selection: the
    fragment frame's (0,0)-(47,12) -> (29,5)-(76,17), 624 wall squares
    (the right-most column stays diggable -- C's own comment)."""
    w, des = _build()
    got = [
        (LevelRegionType(r.rtype), r.inarea, r.delarea, r.rname)
        for r in des.map.lregions
    ]
    assert got == [
        (LevelRegionType.LR_UPSTAIR, (1, 0, 15, 20), (15, 1, 70, 16), None),
        (LevelRegionType.LR_BRANCH, (1, 0, 15, 20), (15, 1, 70, 16), None),
        (LevelRegionType.LR_TELE, (1, 0, 15, 20), (15, 1, 70, 16), None),
    ]
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    assert len(nd) == 624
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), min(ys), max(xs), max(ys)) == (29, 5, 76, 17)


def test_doors_stair_and_pools():
    """The locked door at fragment (0,6) -> (29,11) plus the four
    fragment ``S`` squares (SDOOR, mask 0); the down stair at fragment
    (44,6) -> (73,11); the two ``P`` pools at (68,8) / (68,14)."""
    w, _des = _build()
    doors = _doors(w)
    assert doors == [
        (29, 11, DoorMask.LOCKED),
        (39, 11, DoorMask(0)),
        (58, 10, DoorMask(0)),
        (63, 13, DoorMask(0)),
        (71, 11, DoorMask(0)),
    ]
    assert sorted((s.pos, s.up) for s in w.stairs if not s.is_ladder) == [
        ((73, 11), False)
    ]
    pools = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.POOL
    ]
    assert sorted(pools) == [(68, 8), (68, 14)]


def test_traps_monsters_objects():
    """The 7 dat traps + the 19 the mazewalk's ``fill_empty_maze``
    stocks -> 26; Baalzebub at fragment (35,6) -> (64,11) and the
    named monsters; 17 monsters; 65 floor items."""
    w, _des = _build()
    assert len(w.traps) == 26
    kinds = [t.trap_type for t in w.traps.values()]
    assert kinds.count(TrapType.FIRE_TRAP) == 4
    assert kinds.count(TrapType.MAGIC_TRAP) == 3
    assert kinds.count(TrapType.ANTI_MAGIC) == 2
    mons = _mons(w)
    assert len(mons) == 17
    named = {(m.name, m.pos) for m in mons}
    assert ("Baalzebub", (64, 11)) in named
    assert ("ghost", (66, 12)) in named  # fragment (37,7)
    assert ("horned devil", (61, 10)) in named  # fragment (32,5)
    assert ("barbed devil", (67, 12)) in named  # fragment (38,7)
    floor = _floor(w)
    assert len(floor) == 65
    names = {O(it.otyp).name for it in floor}
    assert "BOULDER" in names
