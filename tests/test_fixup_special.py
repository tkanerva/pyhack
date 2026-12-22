"""Wave 196: ``fixup_special``'s level-identity arms (mkmaze.c 569-704),
``baalz_fixup`` (474-566) and the ``gb.bughack`` box the wall passes read.

The pins: the topology predicates the arms read (core.dungeon's
``on_special_proto`` / ``is_medusa_level`` / ``is_stronghold`` /
``is_baal_level``), the two landed flags (the stronghold's graveyard,
the Mine Town's has_town), the baalz arm's delegation and its MEASURED
outcome on the real level program, the ``baalz_fixup`` corner arm on a
synthetic map, and the two ``gb.bughack`` box effects in the wall
passes (wall_cleanup's skip, fix_wall_spines's iswall predicate).
"""

from __future__ import annotations

from typing import Any

from conftest import make_monster, make_world
from core import rnd as RND
from core import splev as S
from core import teleport as T
from core import mkmaze
from core.des import Des
from core.dungeon import (
    find_level,
    init_dungeons,
    is_baal_level,
    is_medusa_level,
    is_stronghold,
    on_special_proto,
)
from core.levels import baalz  # noqa: F401  (the registry)
from core.types import (
    DLevel,
    Map,
    TerrainType,
    Tile,
    W_NONDIGGABLE,
)


class _ZeroRng:
    """Every draw is the low one (the wiring pins)."""

    def rn2(self, x):
        return 0

    def rn1(self, x, y):
        return y

    def rnd(self, x):
        return 1

    def randint(self, a, b):
        return a


def _stone_map(width=80, height=21):
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return Map(tiles)


def _topo_world(seed: bytes = b"topo-probe"):
    """An 80x21 all-STONE world with the real topology (the Wave-187
    shape: init_dungeons, then uz is the level in question)."""
    w = make_world(map=_stone_map())
    init_dungeons(w, RND.Rng(seed))
    return w


def _at(world, proto):
    """The placed DLevel of the proto (find_level's record)."""
    tl = find_level(world, proto)
    assert tl is not None
    return DLevel(dnum=tl.dnum, dlevel=tl.dlevel)


def _counts(m):
    out: dict = {}
    for row in m.tiles:
        for t in row:
            out[t.typ.name] = out.get(t.typ.name, 0) + 1
    return out


# ------------------------------------------------------------
# the topology predicates (dungeon.h's Lcheck macros)
# ------------------------------------------------------------


def test_on_special_proto_answers_the_placed_level():
    w = _topo_world()
    # the probe seed places medusa at (0, 26), the castle at (0, 27),
    # baalz at (1, 9) -- MEASURED (the dungeon.lua placement is seeded)
    assert _at(w, "medusa") == DLevel(dnum=0, dlevel=26)
    assert _at(w, "castle") == DLevel(dnum=0, dlevel=27)
    assert _at(w, "baalz") == DLevel(dnum=1, dlevel=9)
    assert is_medusa_level(w, _at(w, "medusa")) is True
    assert is_stronghold(w, _at(w, "castle")) is True
    assert is_baal_level(w, _at(w, "baalz")) is True
    # ... and each answers False for the others' levels
    assert is_medusa_level(w, _at(w, "castle")) is False
    assert is_stronghold(w, _at(w, "baalz")) is False
    assert is_baal_level(w, _at(w, "medusa")) is False


def test_on_special_proto_defaults_to_the_hero_level_and_a_missing_proto():
    w = _topo_world()
    w.uz = _at(w, "baalz")
    assert is_baal_level(w) is True  # dlev None reads world.uz (C's u.uz)
    assert is_stronghold(w) is False
    # a proto the topology does not carry answers False, never raises
    assert on_special_proto(w, "no-such-level") is False
    # a world with NO topology at all (the demo worlds) answers False
    bare = make_world(map=_stone_map(12, 8))
    assert is_stronghold(bare) is False


# ------------------------------------------------------------
# fixup_special's two landed flags (mkmaze.c 689-690 / 698-699)
# ------------------------------------------------------------


def test_fixup_special_sets_the_stronghold_graveyard():
    w = _topo_world()
    m = w.map
    w.uz = _at(w, "castle")
    S.fixup_special(w, m, _ZeroRng())
    assert m.flags.graveyard is True
    assert m.flags.has_town is False


def test_fixup_special_leaves_the_graveyard_flag_alone_elsewhere():
    w = _topo_world()
    w.uz = _at(w, "baalz")
    S.fixup_special(w, w.map, _ZeroRng())
    assert w.map.flags.graveyard is False


def test_fixup_special_sets_has_town_for_the_mine_town():
    w = _topo_world()
    w.uz = _at(w, "minetn")
    S.fixup_special(w, w.map, _ZeroRng())
    assert w.map.flags.has_town is True
    assert w.map.flags.graveyard is False


def test_fixup_special_sets_the_graveyard_for_the_quest_cleric():
    """C: mkmaze.c 686-688 -- ``else if (Role_if(PM_CLERIC) &&
    In_quest(&u.uz))`` sets the level's graveyard flag (less chance for
    undead corpses lured from the lower morgues).  The arm comes before
    the stronghold / baalz ones, and reads the hero's role (the port's
    role_if on World.hero_role)."""
    from core.role import PM_CLERIC, ROLES

    w = _topo_world()
    w.uz = _at(w, "Wiz-strt")  # the default Wizard's quest start
    S.fixup_special(w, w.map, _ZeroRng())
    assert w.map.flags.graveyard is False  # a Wizard gets none
    w.hero_role = next(i for i, r in enumerate(ROLES) if r.mnum == PM_CLERIC)
    S.fixup_special(w, w.map, _ZeroRng())
    assert w.map.flags.graveyard is True
    # ... and only inside the Quest: a Cleric on a plain special level
    # (oracle: no identity arm of its own) gets no graveyard
    w.map.flags.graveyard = False
    w.uz = _at(w, "oracle")
    S.fixup_special(w, w.map, _ZeroRng())
    assert w.map.flags.graveyard is False


def test_fixup_special_has_town_needs_the_town_flag():
    # the mines' END level is a special level TOO, but its record
    # carries no TOWN flag (minetn's does: flags = "town")
    w = _topo_world()
    w.uz = _at(w, "minend")
    S.fixup_special(w, w.map, _ZeroRng())
    assert w.map.flags.has_town is False


# ------------------------------------------------------------
# the baalz arm (mkmaze.c 691-693 -> baalz_fixup)
# ------------------------------------------------------------


def test_fixup_special_baalz_arm_delegates_to_baalz_fixup(monkeypatch):
    w = _topo_world()
    w.uz = _at(w, "baalz")
    calls = []
    real = mkmaze.baalz_fixup

    def wrap(world, map_, rng):
        calls.append((world, map_, rng))
        real(world, map_, rng)

    monkeypatch.setattr(mkmaze, "baalz_fixup", wrap)
    rng: Any = _ZeroRng()
    S.fixup_special(w, w.map, rng)
    assert len(calls) == 1
    assert calls[0][0] is w and calls[0][1] is w.map and calls[0][2] is rng


def test_fixup_special_baalz_arm_is_the_only_caller(monkeypatch):
    # a non-baalz level does NOT run baalz_fixup
    w = _topo_world()
    w.uz = _at(w, "castle")
    calls = []
    monkeypatch.setattr(mkmaze, "baalz_fixup", lambda *a: calls.append(a))
    S.fixup_special(w, w.map, _ZeroRng())
    assert calls == []


def test_baalz_arm_measured_on_the_level_program(monkeypatch):
    """The MEASURED outcome on the real ``baalz`` program (the probe
    seed, no flip): the bughack box (30, 6, 75, 16), the delarea
    (68, 8, 68, 14), the padded wallification box (28, 4, 77, 18), the
    two temporary pools turned into HWALL, the terrain counts, and the
    boxes reset to C's "no box" value afterwards."""
    w = _topo_world()
    w.uz = _at(w, "baalz")
    rng: Any = RND.Rng(b"probe")
    des = Des(world=w, map=w.map, rng=rng)
    baalz.build(des)
    assert _counts(w.map)["POOL"] == 2
    seen: dict = {}
    real = S.wallification

    def wrap(map_, x1, y1, x2, y2):
        seen["inarea"] = S.BUGHACK.inarea
        seen["delarea"] = S.BUGHACK.delarea
        seen["args"] = (x1, y1, x2, y2)
        seen["pools"] = (
            map_.tile_at((68, 8)).typ,
            map_.tile_at((68, 14)).typ,
        )
        real(map_, x1, y1, x2, y2)

    monkeypatch.setattr(S, "wallification", wrap)
    S.fixup_special(w, w.map, rng)
    assert seen["inarea"] == (30, 6, 75, 16)
    assert seen["delarea"] == (68, 8, 68, 14)
    assert seen["args"] == (28, 4, 77, 18)
    # C 512-517: the two temporary pools became HWALL before the
    # wallification ran
    assert seen["pools"] == (TerrainType.HWALL, TerrainType.HWALL)
    assert _counts(w.map) == {
        "BLCORNER": 9,
        "BRCORNER": 8,
        "DOOR": 1,
        "HWALL": 121,
        "IRONBARS": 2,
        "ROOM": 473,
        "SDOOR": 4,
        "STAIRS": 1,
        "STONE": 1017,
        "TDWALL": 4,
        "TLCORNER": 9,
        "TLWALL": 5,
        "TRCORNER": 8,
        "TRWALL": 4,
        "TUWALL": 4,
        "VWALL": 10,
    }
    # C 542-557: the corner fixup's condition does not hold on this
    # level (TLWALL above a TDWALL, TLWALL below a TUWALL), so the two
    # boxes' own squares keep the wallification's answer
    assert w.map.tile_at((68, 8)).typ == TerrainType.TLWALL
    assert w.map.tile_at((68, 9)).typ == TerrainType.TDWALL
    assert w.map.tile_at((68, 14)).typ == TerrainType.TLWALL
    assert w.map.tile_at((68, 13)).typ == TerrainType.TUWALL
    # C 559-565: the boxes are reset to the map's COLNO / ROWNO
    assert S.BUGHACK.inarea == (80, 21, 0, 0)
    assert S.BUGHACK.delarea == (80, 21, 0, 0)


# ------------------------------------------------------------
# baalz_fixup on a synthetic map: the box, the corner arm, rloc
# ------------------------------------------------------------


def _synthetic_baalz_map():
    """A 12x8 all-STONE map with the four W_NONDIGGABLE walls that
    make baalz_fixup's box (3,4)/(8,4) on the middle row -> x1 4, x2 7,
    and (4,2)/(4,6) in column 4 -> y1 3, y2 5), plus the two POOL
    marks at (5,3) and (6,5)."""
    m = _stone_map(12, 8)
    for pos in ((3, 4), (8, 4), (4, 2), (4, 6)):
        m.tile_at(pos).wall_info |= W_NONDIGGABLE
    m.tile_at((5, 3)).typ = TerrainType.POOL
    m.tile_at((6, 5)).typ = TerrainType.POOL
    return m


def test_baalz_fixup_box_pools_and_corner_arm(monkeypatch):
    """The synthetic shape: the box is installed for the wallification
    call (which the test replaces), the two pools are HWALL by then,
    and the two REAR-LEG corner fixups (C 542-557) fire: TLWALL ->
    BRCORNER with a TUWALL below becoming HWALL, TRWALL -> TLCORNER
    with a TDWALL above becoming HWALL."""
    m = _synthetic_baalz_map()
    w = make_world(map=m)
    seen: dict = {}
    real_wall = S.wallification

    def fake_wall(map_, x1, y1, x2, y2):
        seen["args"] = (x1, y1, x2, y2)
        seen["inarea"] = S.BUGHACK.inarea
        seen["delarea"] = S.BUGHACK.delarea
        seen["pools"] = (
            map_.tile_at((5, 3)).typ,
            map_.tile_at((6, 5)).typ,
        )
        # the wallification's own output (C's shapes the corner arm
        # is written for): a TLWALL over a TUWALL, and a TRWALL over a
        # TDWALL
        map_.tile_at((5, 3)).typ = TerrainType.TLWALL
        map_.tile_at((5, 4)).typ = TerrainType.TUWALL
        map_.tile_at((6, 5)).typ = TerrainType.TRWALL
        map_.tile_at((6, 4)).typ = TerrainType.TDWALL

    monkeypatch.setattr(S, "wallification", fake_wall)
    mkmaze.baalz_fixup(w, m, _ZeroRng())
    assert seen == {
        "args": (2, 1, 9, 7),
        "inarea": (4, 3, 7, 5),
        "delarea": (5, 3, 6, 5),
        "pools": (TerrainType.HWALL, TerrainType.HWALL),
    }
    assert m.tile_at((5, 3)).typ == TerrainType.BRCORNER
    assert m.tile_at((5, 4)).typ == TerrainType.HWALL
    assert m.tile_at((6, 5)).typ == TerrainType.TLCORNER
    assert m.tile_at((6, 4)).typ == TerrainType.HWALL
    del real_wall
    # the reset (C 559-565) uses the MAP's own COLNO / ROWNO
    assert S.BUGHACK.inarea == (12, 8, 0, 0)
    assert S.BUGHACK.delarea == (12, 8, 0, 0)


def test_baalz_fixup_trwall_becomes_blcorner(monkeypatch):
    """The other arm of C 544's ternary: a TRWALL over a TUWALL becomes
    BLCORNER (and a TLWALL over a TDWALL becomes TRCORNER, C 553)."""
    m = _synthetic_baalz_map()
    w = make_world(map=m)

    def fake_wall(map_, x1, y1, x2, y2):
        map_.tile_at((5, 3)).typ = TerrainType.TRWALL
        map_.tile_at((5, 4)).typ = TerrainType.TUWALL
        map_.tile_at((6, 5)).typ = TerrainType.TLWALL
        map_.tile_at((6, 4)).typ = TerrainType.TDWALL

    monkeypatch.setattr(S, "wallification", fake_wall)
    mkmaze.baalz_fixup(w, m, _ZeroRng())
    assert m.tile_at((5, 3)).typ == TerrainType.BLCORNER
    assert m.tile_at((6, 5)).typ == TerrainType.TRCORNER


def test_baalz_fixup_relocates_a_monster_on_the_pool_square(monkeypatch):
    m = _synthetic_baalz_map()
    mon = make_monster(kind="goblin", pos=(5, 3), lev=1)
    w = make_world(map=m, monsters=[mon])
    moved = []

    def fake_wall(map_, x1, y1, x2, y2):
        map_.tile_at((5, 3)).typ = TerrainType.TLWALL
        map_.tile_at((5, 4)).typ = TerrainType.TUWALL
        map_.tile_at((6, 5)).typ = TerrainType.TRWALL
        map_.tile_at((6, 4)).typ = TerrainType.TDWALL

    def fake_rloc(world, mon_, rng, msg=True):
        moved.append((mon_.id, msg))
        return []

    monkeypatch.setattr(S, "wallification", fake_wall)
    monkeypatch.setattr(T, "rloc", fake_rloc)
    mkmaze.baalz_fixup(w, m, _ZeroRng())
    # C 546-547: m_at(x, y) then rloc(mtmp, RLOC_ERR|RLOC_NOMSG) --
    # the port's msg=False is the NOMSG half
    assert moved == [("goblin_0", False)]


def test_baalz_fixup_ironbars_eyes_lose_their_nondiggable_wall(monkeypatch):
    """C 518-531: an IRONBARS square inside the box clears the
    W_NONDIGGABLE bit of the wall in front of it (and of the one behind
    that) -- the "novelty effect" that lets you dig the beetle's eyes."""
    m = _synthetic_baalz_map()
    m.tile_at((5, 3)).typ = TerrainType.IRONBARS
    m.tile_at((4, 3)).wall_info |= W_NONDIGGABLE
    m.tile_at((3, 3)).wall_info |= W_NONDIGGABLE
    w = make_world(map=m)
    monkeypatch.setattr(S, "wallification", lambda *a: None)
    mkmaze.baalz_fixup(w, m, _ZeroRng())
    assert not (m.tile_at((4, 3)).wall_info & W_NONDIGGABLE)
    assert not (m.tile_at((3, 3)).wall_info & W_NONDIGGABLE)
    # the far side of the bars (x + 1) is untouched
    assert m.tile_at((6, 3)).wall_info == 0


# ------------------------------------------------------------
# the gb.bughack box in the two wall passes (mkmaze.c 211-214 / 261-265)
# ------------------------------------------------------------


def test_wall_cleanup_skips_the_bughack_box(monkeypatch):
    m = _stone_map(12, 8)
    m.tile_at((4, 4)).typ = TerrainType.HWALL  # buried: surrounded by rock
    monkeypatch.setattr(S, "BUGHACK", S.BugHack(inarea=(4, 4, 4, 4)))
    S.wall_cleanup(m, 1, 0, 11, 7)
    assert m.tile_at((4, 4)).typ == TerrainType.HWALL
    # the control: with C's "no box" value the same wall IS cleaned
    monkeypatch.setattr(S, "BUGHACK", S.BugHack())
    S.wall_cleanup(m, 1, 0, 11, 7)
    assert m.tile_at((4, 4)).typ == TerrainType.STONE


def test_fix_wall_spines_reads_iswall_inside_the_bughack_box(monkeypatch):
    """C 261-265: inside the box the location predicate is ``iswall`` --
    rock does NOT count -- so the rock beside the wall reads as a gap
    and the spine extends (bits 4 -> VWALL).  Outside the box
    ``iswall_or_stone`` counts the rock as wall and the same shape is
    left alone (bits 0)."""
    m = _stone_map(12, 8)
    m.tile_at((5, 4)).typ = TerrainType.HWALL
    m.tile_at((5, 5)).typ = TerrainType.HWALL
    monkeypatch.setattr(S, "BUGHACK", S.BugHack(inarea=(5, 4, 5, 4)))
    S.fix_wall_spines(m, 1, 0, 11, 7)
    assert m.tile_at((5, 4)).typ == TerrainType.VWALL

    m2 = _stone_map(12, 8)
    m2.tile_at((5, 4)).typ = TerrainType.HWALL
    m2.tile_at((5, 5)).typ = TerrainType.HWALL
    monkeypatch.setattr(S, "BUGHACK", S.BugHack())
    S.fix_wall_spines(m2, 1, 0, 11, 7)
    assert m2.tile_at((5, 4)).typ == TerrainType.HWALL
