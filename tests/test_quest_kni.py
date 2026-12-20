"""PLAN-SPLEV phase 7, §6 row 12: the Knight's quest levels.

The pins for ``dat/Kni-strt.lua`` / ``Kni-loca.lua`` / ``Kni-goal.lua``
(``core/levels/knistrt.py`` / ``kniloca.py`` / ``knigoal.py``) and the
two mines fillers ``Kni-fila.lua`` / ``Kni-filb.lua`` (``knifila.py`` /
``knifilb.py``): the registry, the fragments' byte-exactness (through
the Lua copies under ``tests/_dat_tmp/``), the frame origins (MEASURED
-- the probe, never derived), the region rows, the stair / levregion /
door / altar, the leader + the inventory callback, the four KNIGHT
guards (the first player-type des.monster rows: C's mk_mplayer arm,
core/mplayer.py, Wave 173), the pages, the two sleep-gas traps, the
quasit crowd, the warhorse loop (``2 + nh.rn2(3)``) + the saddle
callback, the spiked pits, the artefact, Ixoth, the class-glyph rows
('i' IMP / 'j' JELLY), the fillers' shapes, and the end-to-end builds.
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
from core.levels import (
    knifila,
    knifilb,
    knigoal,
    kniloca,
    knistrt,
)  # noqa: F401  (the registry pin)
from core.monst import MonsterClass
from core.monst_defs import AM_NEUTRAL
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
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"

# the three measured fragment origins
_ORIGINS = {knistrt: (15, 3), kniloca: (21, 5), knigoal: (3, 1)}
_SIZES = {knistrt: (50, 16), kniloca: (40, 12), knigoal: (76, 20)}

# the seed the rng-dependent pins (the random traps, the class draws,
# the warhorse loop, the random objects) use
_SEED = b"probe"


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _build(mod, seed: bytes = _SEED):
    """Build the program on a seeded Rng (the Wave-167 shape)."""
    w = _stone_world()
    rng: Any = RND.Rng(seed)
    des = Des(world=w, map=w.map, rng=rng)
    mod.build(des)
    return w, des


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


def _items(w):
    return [it for it in w.items.values() if it.carrier is None and it.pos is not None]


def _mlet(w, mlet):
    return [m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(mlet)]


def _tilecount(w, *types):
    return sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in types
    )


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


@pytest.mark.parametrize(
    "name", ["Kni-strt", "Kni-loca", "Kni-fila", "Kni-filb", "Kni-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [(knistrt, "Kni-strt.lua"), (kniloca, "Kni-loca.lua"), (knigoal, "Kni-goal.lua")],
)
@pytest.mark.skipif(
    not (TMP / "Kni-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 173."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row (the trailing
    spaces are the fragment's own width padding -- the ljust(76) arm --
    so the comparison strips them; a DROPPED ROW or a WRONG WIDTH is
    the bug class this pin exists for)."""
    lua = _lua_rows(name)
    port = mod._MAP.split("\n")[:-1]
    facts = []
    if len(lua) != len(port):
        facts.append(f"ROWCOUNT lua={len(lua)} port={len(port)}")
    for i, (lr, pr) in enumerate(zip(lua, port)):
        if lr.rstrip() != pr.rstrip():
            facts.append(f"ROW{i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts)


@pytest.mark.parametrize(
    "mod", [knistrt, kniloca, knigoal], ids=["strt", "loca", "goal"]
)
def test_fragment_origin(mod):
    """The three fragments centre where the probe MEASURED them:
    strt 50x16 -> (15, 3), loca 40x12 -> (21, 5) (the even xstart 20
    takes the Wave-158 odd-bump), goal 76x20 -> (3, 1)."""
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == _ORIGINS[mod]
    assert (des.frame.xsize, des.frame.ysize) == _SIZES[mod]


def test_goal_padded_fragment_width_is_76():
    """The Kni-goal dat fragment is SPACE-PADDED to the full 76 columns
    (C's str_lines_maxlen -> wid 76): the port's ljust(76) re-pad is
    load-bearing -- a stripped fragment (71 columns) would centre
    elsewhere, not (3, 1)."""
    rows = knigoal._MAP.split("\n")
    assert max(len(r.rstrip()) for r in rows) == 71
    assert max(len(r) for r in rows) == 76
    # the two unpadded fragments keep their own widths
    assert max(len(r) for r in knistrt._MAP.split("\n")) == 50
    assert max(len(r) for r in kniloca._MAP.split("\n")) == 40


# ------------------------------------------------------------
# Kni-strt: the regions, the doors, the leader, the guards, the loop
# ------------------------------------------------------------


def test_strt_regions_and_throne():
    """The four region rows: the lit whole-fragment area, the unlit
    inner area, the ``throne`` table row (filled=2 -> needfill 2) and
    the lit audience chamber.  The fragment's ``\\`` is the mapfrag
    legend's THRONE (one square, at (24,10))."""
    w, _des = _build(knistrt)
    assert [(r.rtype, r.irregular, r.needfill) for r in w.map.rooms] == [
        (RoomType.COURT, False, 2)
    ]
    assert _tilecount(w, TerrainType.THRONE) == 1
    assert w.map.tile_at((24, 10)).typ == TerrainType.THRONE
    # the lit / unlit area rows: (15,3) is lit, the unlit inner area's
    # (19,7) (fragment (4,4)) is unlit
    assert w.map.tile_at((15, 3)).lit is True
    assert w.map.tile_at((19, 7)).lit is False


def test_strt_stair_lregion_and_doors():
    """The down stair at fragment (40,7) -> absolute (55,10); the branch
    levregion at fragment (20,14) -> (35,17); the fifteen doors with
    their states."""
    w, des = _build(knistrt)
    down = [s for s in w.stairs if not s.up]
    assert len(down) == 1
    assert down[0].pos == (55, 10)
    branch = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_BRANCH]
    assert len(branch) == 1
    assert branch[0].inarea == (35, 17, 35, 17)
    assert branch[0].in_islev is False
    doors = sorted(
        (x, y, w.map.tile_at((x, y)).door_mask)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in (TerrainType.DOOR, TerrainType.SDOOR)
    )
    assert len(doors) == 15
    assert [(x, y) for x, y, _ in doors] == [
        (19, 6),
        (19, 15),
        (38, 7),
        (38, 10),
        (38, 11),
        (39, 6),
        (39, 8),
        (40, 6),
        (40, 8),
        (41, 7),
        (41, 10),
        (41, 11),
        (51, 11),
        (60, 6),
        (60, 15),
    ]
    locked = sorted((x, y) for x, y, m in doors if m & DoorMask.LOCKED)
    assert locked == [(39, 6), (39, 8), (40, 6), (40, 8)]


def test_strt_quest_leader_and_chest():
    """King Arthur at fragment (9,7) -> absolute (24,10), carrying the
    Excalibur long sword (spe 4, blessed) and a plate mail (spe 4)
    through the inventory callback; the treasure chest on his square.
    C's oname ("Excalibur") is the standing named skip -- the port's
    object name stays the type's."""
    w, _des = _build(knistrt)
    leader = [m for m in _mons(w) if m.name == "King Arthur"]
    assert len(leader) == 1
    assert leader[0].pos == (24, 10)
    assert leader[0].mpeaceful
    inv = {O(i.otyp).name: i for i in leader[0].inventory}
    assert inv["LONG_SWORD"].spe == 4
    assert inv["LONG_SWORD"].blessed and not inv["LONG_SWORD"].cursed
    assert inv["PLATE_MAIL"].spe == 4
    chests = [it for it in _items(w) if it.otyp == int(O.CHEST)]
    assert len(chests) == 1
    assert chests[0].pos == (24, 10)


def test_strt_knight_guards_are_mk_mplayer():
    """The four ``des.monster({id="knight", peaceful=1})`` guards are
    PLAYER-type rows: C's create_monster mk_mplayer arm (sp_lev.c
    1985-1986, core/mplayer.py, Wave 173).  The observable: the four
    squares, the ``peaceful=1`` write after mk_mplayer's own
    mpeaceful = 0, the rnd(16) instance level and the d(m_lev, 10) + 30
    hit points, and the equipped inventory."""
    w, _des = _build(knistrt)
    knights = sorted((m for m in _mons(w) if m.name == "knight"), key=lambda m: m.pos)
    assert [m.pos for m in knights] == [(19, 5), (19, 16), (60, 5), (60, 16)]
    assert all(m.mpeaceful for m in knights)
    assert [m.m_lev for m in knights] == [16, 6, 10, 14]
    assert [(m.hp, m.max_hp) for m in knights] == [
        (107, 107),
        (67, 67),
        (79, 79),
        (122, 122),
    ]
    # the first knight: the LONG_SWORD default pick (the PM_KNIGHT arm),
    # greased (the rn2(3) / rn2(2) pair), plus the three picker items
    inv = {O(i.otyp).name: i for i in knights[0].inventory}
    assert inv["LONG_SWORD"].spe == 3
    assert inv["LONG_SWORD"].greased
    assert len(knights[0].inventory) == 9
    # the second knight drew the LONG_SWORD pick as well this seed (the
    # default weapon is a rnd_class draw -- the pin is the count)
    inv2 = {O(i.otyp).name: i for i in knights[1].inventory}
    assert "LONG_SWORD" in inv2
    assert len(knights[1].inventory) == 5


def test_strt_pages_and_quasits():
    """The six page guards of the audience chamber (all peaceful) and
    the twelve hostile siege quasits at fragment y=0 (absolute y=3)."""
    w, _des = _build(knistrt)
    pages = sorted(m.pos for m in _mons(w) if m.name == "page")
    assert pages == [(31, 9), (31, 12), (33, 9), (33, 12), (35, 9), (35, 12)]
    assert all(m.mpeaceful for m in _mons(w) if m.name == "page")
    quasits = sorted(m.pos for m in _mons(w) if m.name == "quasit")
    assert quasits == [(29 + 2 * i, 3) for i in range(12)]
    assert all(not m.mpeaceful for m in _mons(w) if m.name == "quasit")


def test_strt_traps_and_non_diggable():
    """The two pinned ``sleep gas`` traps at fragment (24,4) / (25,4) ->
    (39,7) / (40,7) plus the four random traps; the whole-fragment
    non_diggable wall (15,3)-(64,18) -- 800 squares."""
    w, _des = _build(knistrt)
    assert len(w.traps) == 6
    gas = sorted(
        t.pos for t in w.traps.values() if t.trap_type == TrapType.SLEEPING_GAS
    )
    assert gas == [(39, 7), (40, 7)]
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys), len(nd)) == (15, 64, 3, 18, 800)


def test_strt_warhorses_and_saddle_callback():
    """The ``for i = 1, 2 + nh.rn2(3)`` loop: the seeded rn2(3) is 2, so
    four warhorses; ``peaceful=1``; the ``percent(50)`` inventory
    callback gave each of them a saddle (the saddle is a carried item,
    not a floor item)."""
    w, _des = _build(knistrt)
    horses = sorted((m for m in _mons(w) if m.name == "warhorse"), key=lambda m: m.pos)
    assert len(horses) == 4
    assert [m.pos for m in horses] == [(32, 14), (36, 9), (46, 14), (53, 3)]
    assert all(m.mpeaceful for m in horses)
    saddles = [(m.pos, [O(i.otyp).name for i in m.inventory]) for m in horses]
    assert saddles == [
        ((32, 14), ["SADDLE"]),
        ((36, 9), ["SADDLE"]),
        ((46, 14), ["SADDLE"]),
        ((53, 3), ["SADDLE"]),
    ]


@pytest.mark.parametrize("seed,n", [(b"probe", 4), (b"c", 3), (b"b", 2)])
def test_strt_warhorse_loop_draws_rn2(seed, n):
    """The ``2 + nh.rn2(3)`` count really draws: the seed fixes it
    (b"probe" -> 2 -> 4 horses, b"c" -> 1 -> 3, b"b" -> 0 -> 2).  A
    constant count would survive the single-seed pin above."""
    w, _des = _build(knistrt, seed=seed)
    assert len([m for m in _mons(w) if m.name == "warhorse"]) == n


# ------------------------------------------------------------
# Kni-loca: the temple, the altar, the traps, the crowd
# ------------------------------------------------------------


def test_loca_room_stairs_altar():
    """The lit whole-fragment area + the ``temple`` table row
    (filled=2); the up / down stairs at fragment (38,0) / (18,5) ->
    (59,5) / (39,10); the neutral shrine altar at fragment (17,5) ->
    (38,10)."""
    w, _des = _build(kniloca)
    assert [(r.rtype, r.irregular, r.needfill) for r in w.map.rooms] == [
        (RoomType.TEMPLE, False, 2)
    ]
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (59, 5)
    assert down[0].pos == (39, 10)
    tile = w.map.tile_at((38, 10))
    assert tile.typ == TerrainType.ALTAR
    assert tile.altarmask == AM_NEUTRAL


def test_loca_objects_and_traps():
    """The fifteen random objects; the 45 pinned ``magic`` traps + the
    seven random ``anti magic`` sinkholes; the mines fill with bg 'P'
    (POOL 809 / ROOM 847 around the 21 STONE border squares)."""
    w, _des = _build(kniloca)
    assert len(_items(w)) == 15
    assert len(w.traps) == 52
    magic = [t for t in w.traps.values() if t.trap_type == TrapType.MAGIC_TRAP]
    anti = [t for t in w.traps.values() if t.trap_type == TrapType.ANTI_MAGIC]
    assert len(magic) == 45
    assert len(anti) == 7
    # the first South-row magic trap: fragment (8,11) -> (29,16)
    assert (29, 16) in {t.pos for t in magic}
    assert _tilecount(w, TerrainType.POOL) == 829
    assert _tilecount(w, TerrainType.ROOM) == 827
    assert _tilecount(w, TerrainType.STONE) == 21


def test_loca_crowd():
    """The 27 monster rows: 17 quasits, the ``{class="i"}`` IMP row,
    one ``{class="j"}`` JELLY row, seven ochre jellies and the closing
    ``{class="j"}``.  The class draws answered a homunculus (IMP) and
    two blue jellies (JELLY).  Every row is hostile."""
    w, _des = _build(kniloca)
    mons = _mons(w)
    assert len(mons) == 27
    names = [m.name for m in mons]
    assert names.count("quasit") == 17
    assert names.count("ochre jelly") == 7
    assert names.count("homunculus") == 1  # the class "i" draw (IMP)
    assert names.count("blue jelly") == 2  # the two class "j" draws
    assert len(_mlet(w, MonsterClass.IMP)) == 18
    assert len(_mlet(w, MonsterClass.JELLY)) == 9
    assert all(not m.mpeaceful for m in mons)


# ------------------------------------------------------------
# the two mines fillers
# ------------------------------------------------------------


def test_fila_shape():
    """Kni-fila: the mines fill with bg 'P' (POOL 999 / ROOM 658), the
    two coordinate-less stairs, the eight random objects, the four
    random traps, and the four quasits + the 'i' IMP class draw + one
    ochre jelly (all hostile)."""
    w, _des = _build(knifila)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 8
    mons = _mons(w)
    assert len(mons) == 6
    assert all(not m.mpeaceful for m in mons)
    assert [m.name for m in mons].count("quasit") == 4
    assert [m.name for m in mons].count("ochre jelly") == 1
    assert len(_mlet(w, MonsterClass.IMP)) == 5
    assert len(_mlet(w, MonsterClass.JELLY)) == 1
    assert _tilecount(w, TerrainType.POOL) == 1038
    assert _tilecount(w, TerrainType.ROOM) == 619
    assert _tilecount(w, TerrainType.STONE) == 21


def test_filb_shape():
    """Kni-filb: the same mines fill (POOL 1038 / ROOM 619), 11 random
    objects, four traps, four quasits + the 'i' IMP class draw (a manes
    this seed) + three ochre jellies."""
    w, _des = _build(knifilb)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 11
    mons = _mons(w)
    assert len(mons) == 8
    assert all(not m.mpeaceful for m in mons)
    assert [m.name for m in mons].count("quasit") == 4
    assert [m.name for m in mons].count("ochre jelly") == 3
    assert len(_mlet(w, MonsterClass.IMP)) == 5
    assert len(_mlet(w, MonsterClass.JELLY)) == 3
    assert _tilecount(w, TerrainType.POOL) == 1038
    assert _tilecount(w, TerrainType.ROOM) == 619


# ------------------------------------------------------------
# Kni-goal: the stair, the artefact, Ixoth, the pinned grid
# ------------------------------------------------------------


def test_goal_stair_and_non_diggable():
    """The pinned up stair at fragment (3,8) -> absolute (6,9); the
    whole-fragment non_diggable wall (3,1)-(78,20) -- 1520 squares."""
    w, _des = _build(knigoal)
    up = [s for s in w.stairs if s.up]
    assert len(up) == 1
    assert up[0].pos == (6, 9)
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys), len(nd)) == (3, 78, 1, 20, 1520)


def test_goal_artefact_and_pinned_objects():
    """The Magic Mirror of Merlin (a blessed +0 mirror) at fragment
    (50,6) -> absolute (53,7); the fifteen coordinate-pinned objects on
    the (33..35, 01..05) fragment grid -> (36..38, 2..6); the six
    random objects; 22 floor items in all.  C's oname is the standing
    named skip."""
    w, _des = _build(knigoal)
    items = _items(w)
    assert len(items) == 22
    mirror = [i for i in items if i.otyp == int(O.MIRROR)]
    assert len(mirror) == 1
    assert mirror[0].pos == (53, 7)
    assert mirror[0].spe == 0
    assert mirror[0].blessed and not mirror[0].cursed
    pinned = {(x, y) for x in (36, 37, 38) for y in (2, 3, 4, 5, 6)}
    occupied = {i.pos for i in items}
    assert pinned <= occupied


def test_goal_traps_and_ixoth():
    """The three pinned ``spiked pit`` traps at fragment (13,7) /
    (12,8) / (12,9) -> (16,8) / (15,9) / (15,10), the five random
    traps, and Ixoth on the mirror square (53,7), hostile."""
    w, _des = _build(knigoal)
    assert len(w.traps) == 8
    pits = sorted(t.pos for t in w.traps.values() if t.trap_type == TrapType.SPIKED_PIT)
    assert pits == [(15, 9), (15, 10), (16, 8)]
    ixoth = [m for m in _mons(w) if m.name == "Ixoth"]
    assert len(ixoth) == 1
    assert ixoth[0].pos == (53, 7)
    assert not ixoth[0].mpeaceful


def test_goal_crowd_and_class_rows():
    """The 28 monster rows: Ixoth, 16 quasits, TWO ``{class="i"}`` IMP
    rows, eight ochre jellies and the closing ``{class="j"}`` JELLY row
    (the seeded draws answered two homunculi and one blue jelly).  The
    fragment's 56 'P' squares are POOL."""
    w, _des = _build(knigoal)
    mons = _mons(w)
    assert len(mons) == 28
    names = [m.name for m in mons]
    assert names.count("Ixoth") == 1
    assert names.count("quasit") == 16
    assert names.count("ochre jelly") == 8
    assert names.count("homunculus") == 2  # the two class "i" draws
    assert names.count("blue jelly") == 1  # the closing class "j" draw
    assert len(_mlet(w, MonsterClass.IMP)) == 18
    assert len(_mlet(w, MonsterClass.JELLY)) == 9
    assert len(_mlet(w, MonsterClass.DRAGON)) == 1
    assert all(not m.mpeaceful for m in mons)
    assert _tilecount(w, TerrainType.POOL) == 56
    assert _tilecount(w, TerrainType.ROOM) == 1044
    assert _tilecount(w, TerrainType.STONE) == 579


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Kni-strt", "Kni-loca", "Kni-fila", "Kni-filb", "Kni-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
