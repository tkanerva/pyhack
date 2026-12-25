"""PLAN-SPLEV phase 9, §6 row 11: Juiblex' swamp lair (``juiblex``) --
the LAST of the 14 Gehennom dat files.

The pins for ``dat/juiblex.lua`` (``core/levels/juiblex.py`` + the
Wave-194 ``lvlfill_swamp`` port in ``core/des.py``): the registry, the
three fragments' byte-exactness, the MEASURED frames (the 8x5 corner
reaches at (1,15) / (69,3) and the 51x18 lair at (15,3); the frame
STAYS on the lair), the swamp fill counts, the room record + the five
levregions, the ``place`` selection's fountain + mimics, the pools,
the traps / monsters / objects, and the ``shuffle``d registers
(two seeds).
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
from core.levels import juiblex  # noqa: F401  (the registry)
from core.objects import O
from core.types import (
    DLevel,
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


def _build(seed: bytes = b"probe"):
    w = _hell_world()
    rng: Any = RND.Rng(seed)
    des = Des(world=w, map=w.map, rng=rng)
    juiblex.build(des)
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


def _terrain_positions(w, typ):
    return sorted(
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == typ
    )


def test_registry_carries():
    assert "juiblex" in LEVELS


@pytest.mark.skipif(
    not (TMP / "juiblex.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs a copy of "
        "the dat files under tests/_dat_tmp/ (the pytest sandbox "
        "cannot see the NetHack clone -- the Wave-157 rule).  Copy them "
        "back to re-run."
    ),
)
def test_fragments_byte_exact():
    """The three hand-ported literals vs the dat file, row by row
    (the third is the ``des.map([[`` string form)."""
    text = (TMP / "juiblex.lua").read_text(encoding="utf-8")
    lua = []
    for m in re.finditer(r"\[\[(.*?)\]\]", text, re.S):
        body = m.group(1)
        assert body.startswith("\n")
        lua.append(body[1:].split("\n")[:-1])
    assert len(lua) == 3
    port = [juiblex._MAP1, juiblex._MAP2, juiblex._MAP3]
    facts = []
    for k, (lrows, pmap) in enumerate(zip(lua, port)):
        prows = pmap.split("\n")[:-1]
        if len(lrows) != len(prows):
            facts.append(f"frag{k} ROWCOUNT lua={len(lrows)} port={len(prows)}")
        for i, (lr, pr) in enumerate(zip(lrows, prows)):
            if lr.rstrip() != pr.rstrip():
                facts.append(f"frag{k} row {i}: lua={lr!r} port={pr!r}")
            if len(lr) != len(pr):
                facts.append(f"frag{k} row {i} WIDTH lua={len(lr)} port={len(pr)}")
    assert not facts, str(facts[:6])


def test_map_frames_and_origin(monkeypatch):
    """MEASURED: the two 8x5 corner reaches at (1,15) (halign left,
    valign bottom) and (69,3) (right / top) -- only their 7 ``.``
    squares are mapped (the ``x`` squares are MAX_TYPE -> skipped) --
    and the 51x18 lair at (15,3) (the string form -> centered,
    xstart = 2 + (78 - 2 - 51) / 2 = 14 -> the odd-bump -> 15, ystart
    = 2 + (20 - 2 - 18) / 2 = 2 -> the odd-bump -> 3).  The frame
    STAYS on the lair (no contents callback)."""
    from core import des as D

    seen: dict = {"boxes": []}
    real_map = D.map_

    def _map_wrap(des, *a, **k):
        sel = real_map(des, *a, **k)
        pts = list(sel.iterate())
        xs = [x for x, _ in pts]
        ys = [y for _, y in pts]
        seen["boxes"].append(((min(xs), min(ys), max(xs), max(ys)), len(pts)))
        seen["frame"] = (
            des.frame.xstart,
            des.frame.ystart,
            des.frame.xsize,
            des.frame.ysize,
        )
        return sel

    monkeypatch.setattr(D, "map_", _map_wrap)
    _build()
    assert seen["boxes"] == [
        ((3, 16, 6, 18), 7),
        ((71, 4, 74, 6), 7),
        ((18, 4, 63, 19), 118),
    ]
    assert seen["frame"] == (15, 3, 51, 18)


def test_flags_and_terrain():
    """The four flags (mazelevel / shortsighted / noflip -> allow_flips
    0 / temperate -> temperature 0) and the MEASURED swamp fill counts:
    the 1680-square map is MOAT 836 / ROOM 774 / POOL 6 / FOUNTAIN 1
    plus the 63 STONE squares outside the fill (columns 0, 1 and 79)."""
    w, des = _build()
    assert w.map.flags.is_maze_lev is True
    assert w.map.flags.shortsighted is True
    assert w.map.flags.temperature == 0
    assert des.allow_flips == 0
    assert _counts(w) == {
        "FOUNTAIN": 1,
        "MOAT": 836,
        "POOL": 6,
        "ROOM": 774,
        "STONE": 63,
    }


def test_room_and_lregions():
    """The swamp region: the room record (15,3)-(65,19) -- C's
    do_room_or_subroom clamps hiy 20 -> ROWNO-2 = 19 -- with needfill 2;
    the five levregions (the exclude (0,0,50,17) is NOT islev -> the
    fragment frame's (15,3)-(65,20))."""
    w, des = _build()
    rooms = [(r.rtype.name, r.lx, r.ly, r.hx, r.hy, r.needfill) for r in des.map.rooms]
    assert rooms == [("SWAMP", 15, 3, 65, 19, 2)]
    got = [
        (LevelRegionType(r.rtype), r.inarea, r.delarea, r.rname)
        for r in des.map.lregions
    ]
    assert got == [
        (LevelRegionType.LR_DOWNSTAIR, (1, 0, 11, 20), (15, 3, 65, 20), None),
        (LevelRegionType.LR_UPSTAIR, (69, 0, 79, 20), (15, 3, 65, 20), None),
        (LevelRegionType.LR_BRANCH, (1, 0, 11, 20), (15, 3, 65, 20), None),
        (LevelRegionType.LR_UPTELE, (1, 0, 11, 20), (15, 3, 65, 20), None),
        (LevelRegionType.LR_DOWNTELE, (69, 0, 79, 20), (15, 3, 65, 20), None),
    ]


def test_fountain_and_pools():
    """The ``place:rndcoord(1)`` picks (the METHOD form -> removeit):
    the fountain lands on the first removed point -> (61,5) = lair
    fragment (46,2); the six ``P`` pools of the lair fragment."""
    w, _des = _build()
    assert _terrain_positions(w, TerrainType.FOUNTAIN) == [(61, 5)]
    assert _terrain_positions(w, TerrainType.POOL) == [
        (39, 11),
        (40, 10),
        (40, 12),
        (41, 11),
        (58, 9),
        (60, 9),
    ]


def test_monsters_traps_objects():
    """Juiblex at fragment (25,8) -> (40,11), the three lemures, the
    three appear_as giant mimics (the place picks are removed in turn:
    the three remaining points are (19,5) / (19,18) / (61,18)); the six
    traps (2 sleep gas / 2 anti magic / 2 magic) and the 14 floor
    items."""
    w, _des = _build()
    mons = _mons(w)
    assert len(mons) == 33
    named = {(m.name, m.pos) for m in mons}
    assert ("Juiblex", (40, 11)) in named
    assert ("lemure", (58, 11)) in named
    assert ("lemure", (59, 11)) in named
    assert ("lemure", (60, 11)) in named
    mimics = sorted(m.pos for m in mons if m.name == "giant mimic")
    # three from the place selection; the two 'm' class rows now roll
    # their species from the shifted stream (Wave 258: set_mimic_sym
    # runs for every S_MIMIC, C makemon.c 1303-1306) and no longer
    # answer "giant mimic" by name -- the three place picks stand.
    for pos in ((19, 5), (19, 18), (61, 18)):
        assert pos in mimics
    assert len(mimics) == 3
    kinds = [t.trap_type for t in w.traps.values()]
    assert len(kinds) == 6
    assert kinds.count(TrapType.SLEEPING_GAS) == 2
    assert kinds.count(TrapType.ANTI_MAGIC) == 2
    assert kinds.count(TrapType.MAGIC_TRAP) == 2
    floor = _floor(w)
    assert len(floor) == 14
    names = [O(it.otyp).name for it in floor]
    assert names.count("BOULDER") == 3


def test_shuffled_registers_two_seeds():
    """``shuffle({"j","b","P","F"})`` (nhlib.lua's Knuth downward loop):
    the eight fixed-position register rows on two seeds (the species are
    class draws, so the shuffled register picks show through)."""
    fixed = [
        (40, 9),
        (39, 10),
        (41, 10),
        (38, 11),
        (42, 11),
        (39, 12),
        (41, 12),
        (40, 13),
    ]
    w, _des = _build(b"probe")
    got = {m.pos: m.name for m in _mons(w) if m.pos in fixed}
    # Wave 258 re-grounded: the mimic disguise (set_mimic_sym, C
    # makemon.c 1303-1306) shifted the shuffle's class draws -- the
    # MEASURED species on the new stream.
    assert [got[p] for p in fixed] == [
        "ochre jelly",
        "quivering blob",
        "black pudding",
        "lichen",
        "lichen",
        "gray ooze",
        "quivering blob",
        "ochre jelly",
    ]
    w, _des = _build(b"b")
    got = {m.pos: m.name for m in _mons(w) if m.pos in fixed}
    # Wave 258 re-grounded (the second seed of the same shuffle):
    # the MEASURED species on the new (mimic-disguise-shifted) stream.
    assert [got[p] for p in fixed] == [
        "blue jelly",
        "brown mold",
        "quivering blob",
        "gray ooze",
        "green slime",
        "acid blob",
        "red mold",
        "blue jelly",
    ]
