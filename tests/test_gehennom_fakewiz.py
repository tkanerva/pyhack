"""PLAN-SPLEV phase 9, §6 row 11: the Wizard's fake tower
(fakewiz1, fakewiz2).

The pins for ``dat/fakewiz1.lua`` / ``dat/fakewiz2.lua``
(``core/levels/fakewiz1.py`` / ``fakewiz2.py``): the registry, the
9x9 fragment's byte-exactness, the MEASURED origin (35, 7), the
lregions (the three ``region_islev`` regions with the FRAGMENT-frame
exclude, the teleport region's exclude, fakewiz1's ``portal``
levregion named wizard3), the irregular ordinary room (fakewiz1), the
terrain counts after ``hell_tweaks`` (the random lava pools / the iron
bars), the three named monsters + the maze fill's crowd, the four
board traps, and fakewiz2's ``"`` treasure.

``hell_tweaks`` reads ``u.depth``: the world needs the dungeon topology
(``_hell_world`` -- the Wave-187 ``test_fill_levels`` shape).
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
from core.levels import fakewiz1, fakewiz2  # noqa: F401  (the registry)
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
    """A topology world whose hero stands on a Gehennom level
    (hell_tweaks reads u.depth)."""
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


# ------------------------------------------------------------
# the registry + the fragment
# ------------------------------------------------------------


@pytest.mark.parametrize("name", ["fakewiz1", "fakewiz2"])
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name", [(fakewiz1, "fakewiz1.lua"), (fakewiz2, "fakewiz2.lua")]
)
@pytest.mark.skipif(
    not (TMP / "fakewiz2.lua").exists(),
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


@pytest.mark.parametrize("mod", [fakewiz1, fakewiz2])
def test_origin_is_the_moat_ring(mod):
    """MEASURED (the Wave-189 probe): the 9x9 fragment centres at
    (35, 7) -- the moat ring's 28 ``}`` squares span (36,8)-(42,14),
    i.e. the fragment's rows 1..7 / columns 1..7."""
    w, _des = _build(mod)
    moat = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ == TerrainType.MOAT
    ]
    xs = [x for x, _ in moat]
    ys = [y for _, y in moat]
    assert len(moat) == 28
    assert (min(xs), min(ys), max(xs), max(ys)) == (36, 8, 42, 14)


@pytest.mark.parametrize("mod", [fakewiz1, fakewiz2])
def test_level_flags(mod):
    w, _des = _build(mod)
    assert w.map.flags.is_maze_lev is True
    assert _des.allow_flips == 3


def test_fakewiz1_lregions():
    """The five lregions, MEASURED: the three ``region_islev`` ones
    with the FRAGMENT-frame exclude (0,0,8,8) -> (35,7,43,15); the
    teleport region's exclude (2,2,6,6) -> (37,9,41,13); the portal
    (4,4,4,4) -> (39,11,39,11) named wizard3."""
    w, _des = _build(fakewiz1)
    got = [
        (LevelRegionType(r.rtype), r.inarea, r.delarea, r.rname) for r in w.map.lregions
    ]
    assert got == [
        (LevelRegionType.LR_UPSTAIR, (1, 0, 79, 20), (35, 7, 43, 15), None),
        (LevelRegionType.LR_DOWNSTAIR, (1, 0, 79, 20), (35, 7, 43, 15), None),
        (LevelRegionType.LR_BRANCH, (1, 0, 79, 20), (35, 7, 43, 15), None),
        (LevelRegionType.LR_TELE, (1, 0, 79, 20), (37, 9, 41, 13), None),
        (LevelRegionType.LR_PORTAL, (39, 11, 39, 11), (-1, -1, -1, -1), "wizard3"),
    ]


def test_fakewiz2_lregions():
    """fakewiz2 has no portal levregion (the four regions only)."""
    w, _des = _build(fakewiz2)
    got = [
        (LevelRegionType(r.rtype), r.inarea, r.delarea, r.rname) for r in w.map.lregions
    ]
    assert got == [
        (LevelRegionType.LR_UPSTAIR, (1, 0, 79, 20), (35, 7, 43, 15), None),
        (LevelRegionType.LR_DOWNSTAIR, (1, 0, 79, 20), (35, 7, 43, 15), None),
        (LevelRegionType.LR_BRANCH, (1, 0, 79, 20), (35, 7, 43, 15), None),
        (LevelRegionType.LR_TELE, (1, 0, 79, 20), (37, 9, 41, 13), None),
    ]


def test_fakewiz1_irregular_room():
    """The irregular ordinary region (4,3)-(6,6) -> a REAL room record
    (the Wave-181 irregular-ordinary arm): MEASURED rect (38,10)-(40,12);
    fakewiz2 (no region row) has none."""
    w, _des = _build(fakewiz1)
    assert [(r.rtype.name, r.lx, r.ly, r.hx, r.hy) for r in w.map.rooms] == [
        ("OROOM", 38, 10, 40, 12)
    ]
    w2, _des2 = _build(fakewiz2)
    assert w2.map.rooms == []


@pytest.mark.parametrize(
    "mod,expected",
    [
        (
            fakewiz1,
            {
                "HWALL": 613,
                "LAVAPOOL": 204,
                "MOAT": 28,
                "ROOM": 616,
                "STONE": 217,
                "VWALL": 2,
            },
        ),
        (
            fakewiz2,
            {
                "HWALL": 424,
                "IRONBARS": 218,
                "LAVAPOOL": 127,
                "MOAT": 28,
                "ROOM": 664,
                "STONE": 217,
                "VWALL": 2,
            },
        ),
    ],
)
def test_terrain_counts_after_hell_tweaks(mod, expected):
    """The MEASURED ``probe``-seed counts AFTER hell_tweaks: the
    mazegrid's HWALL grid, the fragment's 28 MOAT + 2 VWALL, the pools
    / the iron-bars walls, the maze fill's ROOM squares and the 217
    outside STONE squares."""
    w, _des = _build(mod)
    assert _counts(w) == expected


def test_fakewiz1_monsters_and_traps():
    """The three named monsters (the 'L' class row -> a lich at
    fragment (4,4) -> (39,11); the vampire lord at (3,4) -> (38,11);
    the kraken at (6,6) -> (41,13)), the four board traps at fragment
    (4,3)/(4,5)/(3,4)/(5,4), and the maze fill's crowd (21 more)."""
    w, _des = _build(fakewiz1)
    named = {
        ("lich", (39, 11)),
        ("vampire leader", (38, 11)),
        ("kraken", (41, 13)),
    }
    got = {(m.name, m.pos) for m in _mons(w)}
    assert named <= got
    assert len(_mons(w)) == 24
    boards = sorted(
        t.pos for t in w.traps.values() if t.trap_type == TrapType.SQKY_BOARD
    )
    assert boards == [(38, 11), (39, 10), (39, 12), (40, 11), (49, 5), (69, 5)]


def test_fakewiz2_treasure():
    """fakewiz2's ``des.object("\\"", 04, 04)``: the 1-char class glyph
    is a random AMULET-class draw -- MEASURED on the ``probe`` seed:
    the amulet of unchanging at (39, 11)."""
    w, _des = _build(fakewiz2)
    got = sorted((O(it.otyp).name, it.pos) for it in _floor(w))
    assert ("AMULET_OF_UNCHANGING", (39, 11)) in got


def test_fakewiz_protected_area(monkeypatch):
    """``protected = bounds2:negate() | des.map(...)`` is the argument
    to hell_tweaks: the fragment's squares ARE protected (the
    ``| map_sel`` half), so the tweak pools never overwrite the tower.
    MEASURED: bounds2 is 75 x 17 = 1275 points, so the protected set
    is 1680 - 1275 + 81 = 486 (the ``| map_sel`` mutation leaves 405)."""
    from core import nhlib

    seen: dict = {}
    real = nhlib.hell_tweaks

    def _wrap(des, sel):
        seen["n"] = sel.numpoints()
        seen["centre"] = sel.getpoint(39, 11)
        seen["moat"] = sel.getpoint(36, 8)
        return real(des, sel)

    monkeypatch.setattr(nhlib, "hell_tweaks", _wrap)
    for mod in (fakewiz1, fakewiz2):
        seen.clear()
        _build(mod)
        assert seen["centre"] == 1, mod.__name__
        assert seen["moat"] == 1, mod.__name__
        assert seen["n"] == 486, (mod.__name__, seen["n"])
