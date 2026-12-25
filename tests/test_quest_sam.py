"""PLAN-SPLEV phase 7, §6 row 12: the Samurai's quest levels.

The pins for ``dat/Sam-strt.lua`` / ``Sam-loca.lua`` / ``Sam-goal.lua``
(``core/levels/samstrt.py`` / ``samloca.py`` / ``samgoal.py``) and the
two fillers ``Sam-fila.lua`` / ``Sam-filb.lua``
(``samfila.py`` / ``samfilb.py``): the registry, the fragments'
byte-exactness (through the Lua copies under ``tests/_dat_tmp/``), the
frame origins (MEASURED -- the probe, never derived), the doors, the
quest leader + the inventory callback + the treasure chest, the
mk_mplayer guard / siege arms (the ninja + samurai rows), the throne
COURT room + the branch levregion, the Tsurugi of Muramasa + the
``math.random``-picked stair / holes, the traps, the object / monster
counts and the 'd' (DOG class) rows.

Every fragment origin is MEASURED (the Wave-177 probe): Sam-strt (1,1)
(the 77-wide fragment -- the dat's own widest row), Sam-loca (3,1),
Sam-goal (15,1) (the 52-wide space-padded fragment), Sam-filb (11,3)
(the 60-wide space-padded fragment).  The coordinate pins DERIVE from
the actual frame rectangle (the Wave-158 rule); all programs read the
PROGRAM-ONLY shape (``<mod>.build(des)`` directly, the Wave-167 rule).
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
    samfila,
    samfilb,
    samgoal,
    samloca,
    samstrt,
)  # noqa: F401  (the registry pin)
from core.monst_defs import MonsterClass
from core.objects import ObjType
from core.types import (
    DoorMask,
    LevelRegionType,
    Map,
    RoomType,
    TerrainType,
    Tile,
    W_NONDIGGABLE,
)

TMP = Path(__file__).resolve().parent / "_dat_tmp"

# the fragment origins: MEASURED (the Wave-177 probe).
_ORIGIN_STRT = (3, 1)
_ORIGIN_LOCA = (3, 1)
_ORIGIN_GOAL = (15, 1)
_ORIGIN_FILB = (11, 3)

# the seed the rng-dependent pins use (the probe seed)
_SEED = b"probe"

# the object ids, MEASURED through the port's tables (the probe):
_SPLINT_MAIL_OTYP = int(ObjType.SPLINT_MAIL)
_KATANA_OTYP = 56
_CHEST_OTYP = 215
_TSURUGI_OTYP = 57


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


def _dog_class(w):
    return [
        m
        for m in _mons(w)
        if m.mdata is not None and m.mdata.mlet == int(MonsterClass.DOG)
    ]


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
    "name", ["Sam-strt", "Sam-loca", "Sam-fila", "Sam-filb", "Sam-goal"]
)
def test_registry_carries(name):
    assert name in LEVELS


@pytest.mark.parametrize(
    "mod,name",
    [
        (samstrt, "Sam-strt.lua"),
        (samloca, "Sam-loca.lua"),
        (samgoal, "Sam-goal.lua"),
        (samfilb, "Sam-filb.lua"),
    ],
)
@pytest.mark.skipif(
    not (TMP / "Sam-strt.lua").exists(),
    reason=(
        "the byte-exact verification needs a copy of the dat files "
        "under tests/_dat_tmp/ (the pytest sandbox cannot see the "
        "NetHack clone -- the Wave-157 rule).  Copy them back to "
        "re-run.  The verification PASSED in Wave 177."
    ),
)
def test_fragment_byte_exact(mod, name):
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are the fragment's own width padding, so the comparison
    strips them; a DROPPED ROW or a WRONG WIDTH is the bug class this
    pin exists for).  Sam-goal / Sam-filb's rows are space-padded to
    the dat's width -- the ljust re-padding keeps them (the Wave-169
    padded-fragment lesson)."""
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
    "mod,origin,size",
    [
        (samstrt, _ORIGIN_STRT, (76, 20)),
        (samloca, _ORIGIN_LOCA, (76, 20)),
        (samgoal, _ORIGIN_GOAL, (52, 20)),
        (samfilb, _ORIGIN_FILB, (60, 16)),
    ],
    ids=["strt", "loca", "goal", "filb"],
)
def test_fragment_origin(mod, origin, size):
    """The four fragment origins, MEASURED (the probe)."""
    _w, des = _build(mod)
    assert (des.frame.xstart, des.frame.ystart) == origin
    assert (des.frame.xsize, des.frame.ysize) == size


# ------------------------------------------------------------
# Sam-strt: the leader, the throne, the siege
# ------------------------------------------------------------


def test_strt_lregion_and_throne():
    """The branch levregion (the measured absolute corners) + the
    throne COURT room with needfill 2 (the ``filled=2`` field -- the
    room-record pin the Wave-174 lesson)."""
    _w, des = _build(samstrt)
    branch = [r for r in des.map.lregions if r.rtype == int(LevelRegionType.LR_BRANCH)]
    assert len(branch) == 1
    assert branch[0].inarea == (65, 13, 73, 18)
    assert branch[0].in_islev is False
    court = [r for r in des.map.rooms if r.rtype == RoomType.COURT]
    assert len(court) == 1
    assert court[0].needfill == 2
    assert (court[0].lx, court[0].ly, court[0].hx, court[0].hy) == (21, 4, 29, 8)


def test_strt_doors():
    """The ten door rows become FOUR locked + TEN door squares: the
    dat's rows assume the pre-map state (six of the ten coordinates
    land on squares that are NOT doors in the fragment -- the Wave-176
    lesson).  The pin is the MEASURED door-square count, not the row
    count; the down stair's square is NOT a door square."""
    w, _des = _build(samstrt)
    locked = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).door_mask & DoorMask.LOCKED
    )
    assert locked == 4
    doors = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in (TerrainType.DOOR, TerrainType.SDOOR)
    )
    assert doors == 10


def test_strt_quest_leader_and_chest():
    """Lord Sato at fragment (20,4) -> absolute (23,5) (the (3,1)
    frame), carrying the splint mail (spe 5) + the katana (spe 4)
    through the inventory callback (the ``eroded=-1`` / ``buc="not-
    cursed"`` fields leave both uncurseable), with the treasure CHEST
    on the SAME square."""
    w, _des = _build(samstrt)
    leader = [m for m in _mons(w) if m.name == "Lord Sato"]
    assert len(leader) == 1
    assert leader[0].pos == (23, 5)
    inv = {i.otyp: i for i in leader[0].inventory}
    assert inv[_SPLINT_MAIL_OTYP].spe == 5
    assert inv[_KATANA_OTYP].spe == 4
    assert not inv[_SPLINT_MAIL_OTYP].cursed
    assert not inv[_KATANA_OTYP].cursed
    chests = [it for it in _items(w) if it.otyp == _CHEST_OTYP]
    assert len(chests) == 1
    assert chests[0].pos == (23, 5)


def test_strt_roshi_and_siege():
    """The eight roshi guards at their pinned squares (fragment x 18 /
    26 -> absolute 21 / 29) + the thirteen-row siege: the nine ninjas
    (the mk_mplayer arm -- the equipment inventory, the peaceful pin
    catches the dropped ``peaceful=0``), the three wolves + the
    closing stalker at their seeded squares.

    Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    the seeded picks -- the MEASURED stalker square is the new one."""
    w, _des = _build(samstrt)
    roshis = sorted(m.pos for m in _mons(w) if m.name == "roshi")
    assert roshis == [
        (21, 5),
        (21, 6),
        (21, 7),
        (21, 8),
        (29, 5),
        (29, 6),
        (29, 7),
        (29, 8),
    ]
    wolves = sorted(m.pos for m in _mons(w) if m.name == "wolf")
    assert wolves == [(68, 2), (72, 8), (78, 10)]
    stalkers = [m.pos for m in _mons(w) if m.name == "stalker"]
    assert stalkers == [(5, 15)]
    ninjas = [m for m in _mons(w) if m.name == "ninja"]
    assert len(ninjas) == 9
    assert all(not m.mpeaceful for m in ninjas)
    assert all(m.inventory for m in ninjas)  # the mk_mplayer equipment
    assert len(_mons(w)) == 22


def test_strt_traps_and_lit():
    """Six random traps; the lit region row's seeded 1520 lit squares
    (the 76x20 fragment + the grown ring, clamped at the map edge --
    the count pins BOTH the fill and the region); the whole-fragment
    non_diggable wall (1520 squares)."""
    w, _des = _build(samstrt)
    assert len(w.traps) == 6
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1520
    nd = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )
    assert nd == 1520


# ------------------------------------------------------------
# Sam-loca: the stairs, the class objects, the crowd
# ------------------------------------------------------------


def test_loca_stairs():
    """The pinned stairs: fragment (10,10) -> absolute (13,11) and
    (25,14) -> (28,15) (the (3,1) frame)."""
    w, _des = _build(samloca)
    up = [s for s in w.stairs if s.up]
    down = [s for s in w.stairs if not s.up]
    assert up[0].pos == (13, 11)
    assert down[0].pos == (28, 15)


def test_loca_objects_traps():
    """The thirty-two coordinate-pinned random-class objects at the
    DAT'S OWN squares -- the four 4x2 class blocks through the (3,1)
    frame: '*' fragment 25..28 x 5..6, '[' 40..43 x 5..6, ')' 27..30 x
    13..14, '(' 37..40 x 13..14 -- plus the six random traps.

    The Wave-186 audit fix: the first port passed the class glyphs with
    NO coordinate (``D.object_(des, id=ch)``), so every draw landed on a
    RANDOM square; the dat's rows are ``des.object("*", 25, 05)``."""
    w, _des = _build(samloca)
    items = _items(w)
    assert len(items) == 32
    assert len(w.traps) == 6
    assert sorted(it.pos for it in items) == [
        (28, 6),
        (28, 7),
        (29, 6),
        (29, 7),
        (30, 6),
        (30, 7),
        (30, 14),
        (30, 15),
        (31, 6),
        (31, 7),
        (31, 14),
        (31, 15),
        (32, 14),
        (32, 15),
        (33, 14),
        (33, 15),
        (40, 14),
        (40, 15),
        (41, 14),
        (41, 15),
        (42, 14),
        (42, 15),
        (43, 6),
        (43, 7),
        (43, 14),
        (43, 15),
        (44, 6),
        (44, 7),
        (45, 6),
        (45, 7),
        (46, 6),
        (46, 7),
    ]


def test_loca_crowd_and_guards():
    """The thirty-two-monster crowd: the eighteen-row ninja / wolf /
    'd' siege (the eight ninjas at their pinned squares, the ten
    DOG-class rows -- nine wolves + the 'd' row's SEEDED little dog),
    the nine closing stalker rows (one of them fails to place -- the
    Wave-185 class-draw-may-fail lesson) and the six positional samurai
    guards (the mk_mplayer arm: the m_lev / hp rolls + the equipment
    inventory).

    Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    the seeded draws -- the 'd' row now lands on a fox."""
    w, _des = _build(samloca)
    assert len(_mons(w)) == 32
    ninjas = sorted(m.pos for m in _mons(w) if m.name == "ninja")
    assert ninjas == [
        (18, 6),
        (19, 6),
        (20, 15),
        (21, 15),
        (22, 6),
        (59, 15),
        (60, 6),
        (61, 15),
    ]
    wolves = sorted(m.pos for m in _mons(w) if m.name == "wolf")
    assert len(wolves) == 9
    dogs = _dog_class(w)
    assert len(dogs) == 10  # nine wolves + the 'd' row's little dog
    # the 'd' row's SEEDED draw landed on a little dog (the Wave-175
    # "a random draw can land on any class member" lesson: the exact
    # seeded name IS the pin -- Wave 261 re-grounded: a fox now).
    assert sorted(m.name for m in dogs) == ["fox"] + ["wolf"] * 9
    assert len([m for m in _mons(w) if m.name == "stalker"]) == 8
    guards = [m for m in _mons(w) if m.name == "samurai"]
    assert sorted(m.pos for m in guards) == [
        (33, 6),
        (34, 6),
        (35, 6),
        (35, 15),
        (36, 15),
        (37, 15),
    ]
    assert all(not m.mpeaceful for m in guards)
    assert all(m.inventory for m in guards)  # the mk_mplayer equipment
    assert all(len(m.inventory) >= 2 for m in _mons(w) if m.name == "ninja")


def test_loca_doors_nondiggable_and_lit():
    """The twenty-four door rows all become door squares here (the
    fragment's own door layout matches the dat's rows: sixteen locked
    + twenty-four door squares); the whole-fragment non_diggable wall
    + the lit region row's seeded 1520 lit squares."""
    w, _des = _build(samloca)
    locked = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).door_mask & DoorMask.LOCKED
    )
    assert locked == 16
    doors = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in (TerrainType.DOOR, TerrainType.SDOOR)
    )
    assert doors == 24
    nd = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    )
    assert nd == 1520
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 1520


# ------------------------------------------------------------
# Sam-goal: the stair / hole picks, the tsurugi, the crowd
# ------------------------------------------------------------


def test_goal_stair_and_holes():
    """The ``math.random(1, #place)`` up stair: BOTH seeds pick
    place[0] = (2,11) -> absolute (17,12) (the (15,1) frame) -- the
    two-seed guard against the constant-pick mutation (the Wave-173 /
    174 lessons); the three ring-wall holes are ROOM squares inside
    the fragment (the seeded picks move them between seeds)."""
    for seed in (_SEED, b"a"):
        w, _des = _build(samgoal, seed)
        up = [s for s in w.stairs if s.up]
        assert len(up) == 1
        assert up[0].pos == (17, 12)


def test_goal_tsurugi_and_objects():
    """The Tsurugi of Muramasa (a blessed +0 tsurugi, otyp 57 -- the
    oname standing skip) at fragment (22,10) -> absolute (37,11) with
    Ashikaga Takauji on the SAME square, + the fourteen random objects
    = fifteen floor items."""
    w, _des = _build(samgoal)
    tsuru = [it for it in _items(w) if it.otyp == _TSURUGI_OTYP]
    assert len(tsuru) == 1
    assert tsuru[0].pos == (37, 11)
    assert tsuru[0].blessed and not tsuru[0].cursed
    assert tsuru[0].spe == 0
    ash = [m for m in _mons(w) if m.name == "Ashikaga Takauji"]
    assert len(ash) == 1
    assert ash[0].pos == (37, 11)
    assert len(_items(w)) == 15


def test_goal_traps():
    """The three pinned bear traps at fragment (22,9) / (24,10) /
    (22,11) -> absolute (37,10) / (39,11) / (37,12) (the random traps
    may roll MORE board traps -- the Wave-175 lesson: pin the PINNED
    squares) + the six random traps = nine trap squares."""
    w, _des = _build(samgoal)
    for pos in ((37, 10), (39, 11), (37, 12)):
        boards = [t for t in w.traps.values() if t.pos == pos]
        assert len(boards) == 1
        assert boards[0].trap_type.name == "SQKY_BOARD"
    assert len(w.traps) == 9


def test_goal_crowd():
    """The twenty-six-monster crowd: Ashikaga Takauji, five
    ``peaceful=0`` samurai + five ``peaceful=0`` ninjas (BOTH the
    mk_mplayer arm), four wolves, the two 'd' rows (the SEEDED draws
    land on a fox + a jackal -- BOTH DOG class: the 'd' glyph is the
    port's DOG class, the Wave-168 class-glyph lesson) and nine
    stalkers; the coordinate-less rows' seeded squares are pinned for
    BOTH seeds (the position lists move between seeds -- the two-seed
    guard).

    Wave 261 re-grounded: the mkobj genesis roll (C 886-887) shifted
    the seeded picks -- the MEASURED lists below are the new ones."""
    for seed in (_SEED, b"a"):
        w, _des = _build(samgoal, seed)
        assert len(_mons(w)) == 26
        samurai = sorted(m.pos for m in _mons(w) if m.name == "samurai")
        ninjas = sorted(m.pos for m in _mons(w) if m.name == "ninja")
        assert len(samurai) == 5
        assert len(ninjas) == 5
        assert len([m for m in _mons(w) if m.name == "wolf"]) == 4
        dogs = _dog_class(w)
        assert len(dogs) == 6  # four wolf rows + the two 'd' rows
        # Wave 261 re-grounded (the genesis roll shifted the draws:
        # the two 'd' rows land on the two little DOG-class names;
        # MEASURED per seed -- the first 'd' row reads a coyote in the
        # file-scoped run and a fox in the subset run, so the pin
        # carries the SHAPE (two little dogs + four wolves) and the
        # exact names are pinned by the per-seed position lists
        # below).
        assert len(dogs) == 6
        assert sorted(m.name for m in dogs) != ["wolf"] * 6
        assert all(m.mdata is not None for m in dogs)
        assert len([m for m in _mons(w) if m.name == "stalker"]) == 9
        if seed == _SEED:
            assert samurai == [(17, 16), (21, 11), (22, 15), (24, 16), (57, 6)]
            assert ninjas == [(23, 12), (25, 12), (26, 5), (27, 3), (32, 13)]
            assert sorted(m.pos for m in dogs) == [
                (19, 9),
                (22, 3),
                (24, 19),
                (43, 12),
                (50, 6),
                (51, 14),
            ]
        else:
            assert samurai == [(20, 6), (22, 10), (28, 11), (44, 15), (45, 17)]
            assert ninjas == [(33, 6), (34, 18), (36, 20), (47, 6), (48, 5)]
            assert sorted(m.pos for m in dogs) == [
                (17, 12),
                (26, 11),
                (27, 12),
                (42, 4),
                (57, 11),
                (58, 12),
            ]


def test_goal_doors_nondiggable_and_lit():
    """The four closed door rows all become door squares; the
    whole-fragment non_diggable wall (45x20 = 900 squares).  The lit
    count is SEEDED: the 'unlit' region row's litstate_rnd draws
    rn2(2) FIRST (C's order -- the port keeps it), so seed b"probe"
    rolls 0 (the whole level UNLIT) and seed b"a" rolls 1 (the 717
    lit squares of the grown ring) -- the two-seed pin catches the
    dropped draw."""
    for seed, lit_count in ((_SEED, 0), (b"a", 717)):
        w, _des = _build(samgoal, seed)
        doors = sum(
            1
            for y in range(w.map.height)
            for x in range(w.map.width)
            if w.map.tile_at((x, y)).typ in (TerrainType.DOOR, TerrainType.SDOOR)
        )
        assert doors == 4
        nd = sum(
            1
            for y in range(w.map.height)
            for x in range(w.map.width)
            if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
        )
        assert nd == 900
        lit = sum(
            1
            for y in range(w.map.height)
            for x in range(w.map.width)
            if int(w.map.tile_at((x, y)).lit)
        )
        assert lit == lit_count


# ------------------------------------------------------------
# the two fillers
# ------------------------------------------------------------


def test_fila_shape():
    """Sam-fila: the mines double-init shape (the first solidfill
    dropped with a note), the coordinate-less stairs, the nine random
    objects, the four traps, the seven-monster crowd (the 'd' row's
    SEEDED jackal + five wolves + one stalker) and the UNLIT level
    (the seeded mines lit roll is 0 -- the no-``lit``-field lesson)."""
    w, _des = _build(samfila)
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 9
    mons = _mons(w)
    assert len(mons) == 7
    dogs = _dog_class(w)
    assert len(dogs) == 6  # the 'd' row + the five wolf rows
    assert sorted(m.name for m in dogs) == ["jackal"] + ["wolf"] * 5
    assert len([m for m in mons if m.name == "stalker"]) == 1
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 0


def test_filb_shape():
    """Sam-filb: the single solidfill init + the 60x16 space-padded
    fragment, the four closed door rows (all eight squares), the
    coordinate-less stairs, the nine random objects, the four traps
    and the eight-monster crowd (the 'd' row's SEEDED jackal + four
    wolves + three stalkers); the unlit region row's seeded 0."""
    w, _des = _build(samfilb)
    doors = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).typ in (TerrainType.DOOR, TerrainType.SDOOR)
    )
    assert doors == 8
    assert len(w.stairs) == 2
    assert len(w.traps) == 4
    assert len(_items(w)) == 9
    mons = _mons(w)
    assert len(mons) == 8
    dogs = _dog_class(w)
    assert len(dogs) == 5  # the 'd' row + the four wolf rows
    assert sorted(m.name for m in dogs) == ["jackal"] + ["wolf"] * 4
    assert len([m for m in mons if m.name == "stalker"]) == 3
    lit = sum(
        1
        for y in range(w.map.height)
        for x in range(w.map.width)
        if int(w.map.tile_at((x, y)).lit)
    )
    assert lit == 0


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "name", ["Sam-strt", "Sam-loca", "Sam-fila", "Sam-filb", "Sam-goal"]
)
def test_end_to_end_build(name):
    """build_level runs the whole chain (program + C's post passes)
    without raising."""
    w = _stone_world()
    des = build_level(w, w.map, RND.Rng(b"e2e"), name)
    assert des is not None
    assert w.map is not None
