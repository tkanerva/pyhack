"""PLAN-SPLEV phase 7, §6 row 9: knox (Croesus's Fort Knox).

The pins for ``dat/knox.lua`` (``core/levels/knox.py``): the registry,
the fragment's byte-exactness (through the Lua copy under
``tests/_dat_tmp/``), the frame origin (MEASURED -- (3,1)), the portal
branch + the two teleport regions, the throne room (the Croesus
variant pin, the irregular zoo + barracks rooms, the arrival_room), the
treasure vault (60 gold piles, the 1/4 spiked-pit / land-mine trap
gates at their boundaries), the entry secret door (the SDOOR), the
doors, the crowd shapes, and the twelve corner-room gems.

The coordinate pins DERIVE from the actual frame rectangle (C is the
ground truth for where the centred fragment lands -- the oracle /
Wave-158 / Wave-161 rules).  knox carries no noflip, so the post-build
map MAY be mirrored; every pin below reads the PROGRAM-ONLY shape
(``castle.build(des)`` directly) except the vault / doors / gems pins,
which are flip-invariant by construction.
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
from core.levels import knox  # noqa: F401  (the registry pin needs it)
from core.objects import O
from core.types import (
    NO_ROOM,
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


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state: C's map is rock
    before the fill)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _build(seed: bytes, presets=()):
    """Build the program on a seeded Rng; `presets` (a tuple of draw
    values) are served FIRST by a _ForcedRng stand-in, then the seeded
    Rng takes over (a constant stand-in STALLS the maker tails -- the
    Wave-158 rule)."""
    w = _stone_world()
    rng: Any = RND.Rng(seed)
    if presets:
        rng = _ForcedRng(rng, list(presets))
    des = Des(world=w, map=w.map, rng=rng)
    knox.build(des)
    return w, des


def _mons(w):
    return [m for m in w.actors.values() if not m.is_hero]


def _lua_rows(name: str = "knox.lua"):
    text = (TMP / name).read_text(encoding="utf-8")
    m = re.search(r"des\.map\(\[\[(.*?)\]\]\)", text, re.S)
    assert m is not None, f"no map in {name}"
    body = m.group(1)
    # C's mapfrag_fromstr counts the leading newline as an empty line;
    # the port's literals drop it (the Wave-156 rule).
    assert body.startswith("\n")
    return body[1:].split("\n")[:-1]


# ------------------------------------------------------------
# the registry + the fragment
# ------------------------------------------------------------


def test_registry_carries_knox():
    assert "knox" in LEVELS


@pytest.mark.skipif(
    not (TMP / "knox.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs a copy of "
        "dat/knox.lua under tests/_dat_tmp/ (the pytest sandbox "
        "cannot see the NetHack clone -- the Wave-157 rule).  Copy it "
        "back to re-run.  The verification PASSED in Wave 165."
    ),
)
def test_fragment_byte_exact():
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are functionally optional -- the Wave-157 rule -- so the
    comparison strips them; a DROPPED ROW or a WRONG WIDTH is the bug
    class this pin exists for -- the Wave-164 probe caught exactly that
    on castle row 0)."""
    lua = _lua_rows()
    port = knox._MAP.split("\n")[:-1]
    facts = []
    if len(lua) != len(port):
        facts.append(f"ROWCOUNT lua={len(lua)} port={len(port)}")
    for i, (lr, pr) in enumerate(zip(lua, port)):
        if lr.rstrip() != pr.rstrip():
            facts.append(f"row {i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts[:6])


def test_fragment_origin():
    """The string form centres the fragment (the lspo_map 6153-6235
    arithmetic + the Wave-158 odd-bump on the COMPUTED start): xstart =
    2 + ((78 - 2 - 76) // 2) = 2 -> EVEN -> bump -> 3; ystart = 2 +
    ((20 - 2 - 20) // 2) = 1 (ODD, no bump; no overflow: 1 + 20 = 21).
    MEASURED against the dat file (the Wave-165 probe)."""
    w = _stone_world()
    des = Des(world=w, map=w.map, rng=RND.Rng(b"knox-frame"))
    knox.build(des)
    assert (des.frame.xstart, des.frame.ystart) == (3, 1)
    assert (des.frame.xsize, des.frame.ysize) == (76, 20)


def test_level_init_solidfill():
    """The solidfill shell IS ported (the Wave-156 arm): the caller's
    all-STONE slate comes out carved -- the fragment's corridors are
    ROOM, the walls stay wall-typed, and column 1 (outside C's
    lvlfill_solid walk from x = 2) keeps its STONE."""
    w, des = _build(b"knox-init")
    # a corridor square: fragment (40,16) -> absolute (43,17)
    assert w.map.tile_at((43, 17)).typ == TerrainType.ROOM
    # column 1 is outside the fill's walk (x = 2..78)
    assert w.map.tile_at((1, 10)).typ == TerrainType.STONE
    assert w.map.flags.is_maze_lev is True
    assert w.map.flags.noteleport is True
    assert des.allow_flips == 3  # knox carries no noflip flag


# ------------------------------------------------------------
# the lregions
# ------------------------------------------------------------


def test_lregions():
    """The portal arrival point (a single-square branch levregion at
    fragment (8,16) -> absolute (11,17)) + the two teleport regions
    (fragment (6,15)-(9,16) -> absolute (9,16)-(12,17)); every region
    here is FRAGMENT-RELATIVE (no region_islev -- C's levregion_add
    runs the corners through get_location)."""
    w, des = _build(b"knox-regions")
    branch = [r for r in des.map.lregions if r.rtype == LevelRegionType.LR_BRANCH]
    assert len(branch) == 1
    assert branch[0].inarea == (11, 17, 11, 17)
    tele = [
        r
        for r in des.map.lregions
        if r.rtype in (LevelRegionType.LR_UPTELE, LevelRegionType.LR_DOWNTELE)
    ]
    assert len(tele) == 2
    up = [r for r in tele if r.rtype == LevelRegionType.LR_UPTELE]
    down = [r for r in tele if r.rtype == LevelRegionType.LR_DOWNTELE]
    assert up[0].inarea == (9, 16, 12, 17)
    assert down[0].inarea == (9, 16, 12, 17)


def test_nondiggable_whole_fragment():
    """The whole-fragment non_diggable wall: area(0,0,75,19) ->
    absolute (3,1)-(78,20) clamped to the map (height 21 -> y 1..20).
    THE mutation pin: neuter the non_diggable write and this fails."""
    w, _des = _build(b"knox-nd")
    nd = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tile_at((x, y)).wall_info & W_NONDIGGABLE
    ]
    xs = [x for x, _ in nd]
    ys = [y for _, y in nd]
    assert (min(xs), max(xs), min(ys), max(ys)) == (3, 78, 1, 20)


# ------------------------------------------------------------
# the throne room + Croesus
# ------------------------------------------------------------


def _croesus(w):
    return [m for m in _mons(w) if m.name == "Croesus"]


def test_croesus_moved_up_variant():
    """The percent(50) TRUE branch (the Lua's if-arm): Croesus at
    fragment (43,10) -> absolute (46,11), NO terrain rewrites (the
    throne square keeps its '\\' and the (46,12) '.'), and the entry
    secret door does NOT open."""
    w, _des = _build(b"knox-throne-a", presets=(0,))
    cro = _croesus(w)
    assert len(cro) == 1
    assert cro[0].pos == (46, 11)
    assert cro[0].mpeaceful is False  # C: peaceful = 0
    # the throne square keeps the fragment's '\\'
    assert w.map.tile_at((46, 11)).typ == TerrainType.THRONE
    # the entry secret door did NOT open: (47,09) -> (50,10) is wall
    assert w.map.tile_at((50, 10)).typ == TerrainType.VWALL


def test_croesus_default_variant():
    """The percent(50) FALSE branch (the Lua's else-arm): Croesus at
    fragment (43,09) -> absolute (46,10); the two terrain rewrites run
    -- (46,10) becomes '\\', (46,11) becomes '.' (both are ALREADY the
    fragment's terrain: C rewrites them to the same values, so the
    observable is the throne square's typ, pinned above)."""
    w, _des = _build(b"knox-throne-b", presets=(99,))
    cro = _croesus(w)
    assert len(cro) == 1
    assert cro[0].pos == (46, 10)
    assert w.map.tile_at((46, 10)).typ == TerrainType.THRONE
    assert w.map.tile_at((46, 11)).typ == TerrainType.ROOM


def test_entry_secret_door():
    """The entry percent(50) gate (the third gate): TRUE opens the
    secret door -- fragment (47,09) -> absolute (50,10) becomes SDOOR
    with D_SECRET (the (47,10) -> (50,11) '|' rewrite is the fragment's
    own wall, so it is not observable); FALSE leaves both squares as
    wall.  The gate sits BELOW the two throne gates in the draw order,
    so a preset stream of [0, 0] (both throne gates TRUE) + [0] (the
    door gate TRUE) lands on it."""
    w, _des = _build(b"knox-door-on", presets=(0, 0, 0))
    # C's sel_set_door (4657-4672) picks the SDOOR terrain from the
    # D_SECRET bit and STRIPS it before the write (the port's
    # _set_door, 1124-1131), so the tile carries SDOOR + a zero
    # doormask -- the SDOOR terrain IS the secret.
    assert w.map.tile_at((50, 10)).typ == TerrainType.SDOOR
    assert w.map.tile_at((50, 10)).door_mask == DoorMask(0)
    assert w.map.tile_at((50, 11)).typ == TerrainType.VWALL

    w2, _des2 = _build(b"knox-door-off", presets=(0, 0, 99))
    assert w2.map.tile_at((50, 10)).typ == TerrainType.VWALL


# ------------------------------------------------------------
# the rooms
# ------------------------------------------------------------


def test_zoo_and_barracks_rooms():
    """The irregular lit zoo ({3,10}-{7,13}) + the irregular barracks
    ({62,3}-{71,4}) + the throne room (type="throne") + the arrival
    chamber (arrival_room) are real rooms; the treasury's ordinary
    region is NOT (C's room_not_needed arm)."""
    w, _des = _build(b"knox-rooms")
    types = [r.rtype for r in w.map.rooms]
    assert types.count(RoomType.ZOO) == 1
    assert types.count(RoomType.BARRACKS) == 1
    assert types.count(RoomType.COURT) == 1
    # the zoo room is irregular and its interior is lit
    zoo = [r for r in w.map.rooms if r.rtype == RoomType.ZOO][0]
    assert zoo.irregular is True
    # the flood stayed inside the chamber: the (08,10) corridor's '.'
    # (fragment (08,10) -> absolute (11,11)) is walled off from the zoo
    # interior by the (08,11) DOOR square (absolute (11,12)).  The
    # corridor's east wall (absolute (12,11)) is the zoo's ring (C's
    # flood_fill_rm anyroom wall ring marks it, mkmap.c 180-195: edge +
    # a NO_ROOM wall becomes the room's), so the corridor's own roomno
    # is NO_ROOM while the door square carries the zoo's roomno + the
    # edge bit.  MEASURED (the Wave-165 probe).
    assert w.map.tile_at((12, 11)).typ == TerrainType.ROOM
    assert w.map.tile_at((12, 11)).roomno == NO_ROOM
    assert w.map.tile_at((11, 12)).typ == TerrainType.DOOR
    assert w.map.tile_at((11, 12)).edge is True
    assert w.map.tile_at((11, 12)).roomno != NO_ROOM
    # the zoo's interior is lit
    assert w.map.tile_at((7, 14)).lit is True


def test_arrival_chamber_is_a_room():
    """The arrival chamber (fragment (6,15)-(9,16) -> absolute
    (9,16)-(12,17)) is a real (ordinary) room -- C's arrival_room kludge
    keeps an unfilled OROOM on the room list."""
    w, _des = _build(b"knox-arrival")
    found = [
        r
        for r in w.map.rooms
        if r.rtype == RoomType.OROOM and r.lx <= 9 <= r.hx and r.ly <= 16 <= r.hy
    ]
    assert len(found) >= 1


# ------------------------------------------------------------
# the treasure vault
# ------------------------------------------------------------


def test_vault_gold():
    """60 treasure squares (fragment (21,8)-(35,11) -> absolute
    (24,9)-(38,12)), each carrying a gold pile of 600..900 (C: 600 +
    math.random(0, 300)).  Flip-invariant (the vault is not mirrored
    onto itself: the mirrored rectangle would be (41,9)-(55,12), the
    fortress core)."""
    w, _des = _build(b"knox-vault")
    piles = []
    for it in w.items.values():
        if it.carrier is not None or it.pos is None:
            continue
        if it.otyp == int(O.GOLD_PIECE):
            piles.append(it)
    assert len(piles) == 60
    amounts = [it.quan for it in piles]
    assert all(600 <= a <= 900 for a in amounts), str(
        sorted(a for a in amounts if not (600 <= a <= 900))[:6]
    )
    inside = [it for it in piles if 24 <= it.pos[0] <= 38 and 9 <= it.pos[1] <= 12]
    assert len(inside) == 60


def test_vault_traps():
    """The 1/4 trap gate per square (C: math.random(0,2) == 0) with the
    1/2 spiked-pit / land-mine split inside: every trap sits on a vault
    square; the boundary preset rule -- a forced gate roll of 1 (NOT
    0) opens NO trap, 0 opens one."""
    w, _des = _build(b"knox-traps-a")
    kinds = [t.trap_type for t in w.traps.values()]
    assert all(k in (TrapType.SPIKED_PIT, TrapType.LANDMINE) for k in kinds)
    assert 0 < len(kinds) < 60  # ~25% of 60, but a seeded draw may vary
    for t in w.traps.values():
        assert 24 <= t.pos[0] <= 38 and 9 <= t.pos[1] <= 12

    # the boundary: force every trap-gate roll to 1 (never 0) -> no trap
    w2, _des2 = _build(b"knox-traps-b", presets=(1,) * 400)
    assert not w2.traps


# ------------------------------------------------------------
# the doors
# ------------------------------------------------------------


def test_doors():
    """The eleven des.door calls (fragment -> absolute +3,+1): the
    closed / open / locked states land on their squares.  Flip-
    invariant (the door squares are not mirrored onto door squares:
    the mirrored set would be (13,15)...(72,14), none of which is a
    door square of the original set -- e.g. (13,15) is corridor '.',
    (72,14) is wall)."""
    w, _des = _build(b"knox-doors")
    states = {
        (9, 15): DoorMask.CLOSED,  # closed, 06,14
        (12, 4): DoorMask.CLOSED,  # closed, 09,03
        (66, 6): DoorMask.ISOPEN,  # open, 63,05
        (69, 6): DoorMask.ISOPEN,  # open, 66,05
        (71, 9): DoorMask.ISOPEN,  # open, 68,08
        (11, 12): DoorMask.LOCKED,  # locked, 08,11
        (71, 12): DoorMask.ISOPEN,  # open, 68,11
        (66, 15): DoorMask.CLOSED,  # closed, 63,14
        (69, 15): DoorMask.CLOSED,  # closed, 66,14
        (7, 4): DoorMask.CLOSED,  # closed, 04,03
        (7, 10): DoorMask.CLOSED,  # closed, 04,09
    }
    for pos, mask in states.items():
        tile = w.map.tile_at(pos)
        assert tile.door_mask & mask, f"{pos}: {tile.door_mask!r} != {mask!r}"
        assert tile.typ in (TerrainType.DOOR, TerrainType.SDOOR), pos


# ------------------------------------------------------------
# the crowd
# ------------------------------------------------------------


def test_crowd():
    """The sixteen soldiers + the lieutenant, the stone giant, the four
    'D' dragons (mkclass over S_DRAGON), and the four moat eels --
    PROGRAM-ONLY shape (the zoo / barracks / throne rooms stock through
    build_level's fill_special_room tail)."""
    w, _des = _build(b"knox-crowd")
    names = [m.name for m in _mons(w)]
    assert names.count("soldier") == 16
    assert "lieutenant" in names
    assert "stone giant" in names
    assert names.count("giant eel") == 4
    from core.monst_defs import S_DRAGON

    dragons = [
        m for m in _mons(w) if m.mdata is not None and m.mdata.mlet == int(S_DRAGON)
    ]
    assert len(dragons) == 4
    # Croesus (the program's one)
    assert len(_croesus(w)) == 1


# ------------------------------------------------------------
# the corner-room gems
# ------------------------------------------------------------


def test_corner_gems():
    """The twelve des.object gem piles in the four corner towers
    (fragment -> absolute +3,+1: the diamonds at (22,7)-(24,7) etc).
    Flip-invariant (the mirrored tower rectangles land on the mirrored
    corners, which are plain corridor / wall, not the gem squares --
    e.g. (55,7) is the fragment's '|' wall)."""
    w, _des = _build(b"knox-gems")
    gems = [
        it
        for it in w.items.values()
        if it.carrier is None
        and it.pos is not None
        and it.otyp in (int(O.DIAMOND), int(O.EMERALD), int(O.RUBY), int(O.AMETHYST))
    ]
    assert len(gems) == 12
    positions = sorted(it.pos for it in gems)
    expected = sorted(
        [(22, 7), (23, 7), (24, 7), (22, 14), (23, 14), (24, 14)]
        + [(49, 7), (50, 7), (51, 7), (49, 14), (50, 14), (51, 14)]
    )
    assert positions == expected


def test_vault_entrance_gate():
    """The third percent(50) gate (the vault entrance): TRUE writes the
    SDOOR at fragment (36,10) -> absolute (39,11) (the (36,09) ->
    (39,10) '|' rewrite is the fragment's own wall -- not observable);
    FALSE leaves both squares wall.  The gate is the FOURTH gate in the
    draw order (throne x2, entry door, vault entrance), so the presets
    pin the three gates before it."""
    w, _des = _build(b"knox-vault-door-on", presets=(99, 99, 99, 0))
    # the SDOOR terrain IS the secret (the D_SECRET bit is stripped by
    # _set_door before the write -- the entry-door pin's note)
    assert w.map.tile_at((39, 11)).typ == TerrainType.SDOOR
    assert w.map.tile_at((39, 11)).door_mask == DoorMask(0)
    assert w.map.tile_at((39, 10)).typ == TerrainType.VWALL

    w2, _des2 = _build(b"knox-vault-door-off", presets=(99, 99, 99, 99))
    assert w2.map.tile_at((39, 11)).typ == TerrainType.VWALL


# ------------------------------------------------------------
# the end-to-end shape (post-build)
# ------------------------------------------------------------


def test_end_to_end_build():
    """build_level runs the whole chain (program + C's post passes)
    without raising; the level keeps its flags and the portal branch is
    recorded (fixup_special consumes Map.lregions)."""
    w = _stone_world()
    rng = RND.Rng(b"knox-e2e")
    des = build_level(w, w.map, rng, "knox")
    assert w.map.flags.is_maze_lev is True
    assert des.map.lregions == []  # fixup_special consumed them


# ------------------------------------------------------------
# helpers
# ------------------------------------------------------------


class _ForcedRng:
    """A gate-value stand-in: `presets` are the GATE VALUES the
    program's percent(50) / trap gates read, in draw order -- NOT raw
    draws.  The monster-creation draws interleave between the gates
    (Croesus / soldier / giant / eel / dragon makemon walks), so a raw
    draw stream cannot be pinned positionally; instead every width-100
    draw (the percent gate's randint(0, 99)) and every width-3 draw
    (the trap gate's rn2(3), C: math.random(0,2)) pops the next preset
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
        if x == 3:
            return self._pop(lambda r: r.rn2(3))
        return self._inner.rn2(x)

    def rn1(self, x, y):
        return self._inner.rn1(x, y)

    def rnd(self, x):
        return self._inner.rnd(x)

    def shuffle(self, seq):
        return self._inner.shuffle(seq)

    def __getattr__(self, name):
        return getattr(self._inner, name)
