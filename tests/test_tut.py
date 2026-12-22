"""PLAN-SPLEV phase 7, §6 row 3: the tutorial level programs.

The pins for ``dat/tut-1.lua`` and ``dat/tut-2.lua``
(``core/levels/tut1.py`` / ``tut2.py``): the registry, the fragments'
byte-exactness (pinned here through the Lua copies under
``tests/_dat_tmp/`` -- the pytest sandbox cannot see the NetHack
clone), the level flags, the lit / unlit region arms, the frame-
relative coordinate walk (the engraving / trap / stair positions), the
``percent(50)`` coin flips at their BOUNDARY (the Wave-156/157 rule),
the shuffled trap block, and tut-2's fully deterministic shape.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from conftest import make_world
from core import des as D
from core import rnd as RND
from core.engrave import E_BURN
from core.levels import LEVELS, build_level
from core.levels import tut1, tut2
from core.types import DoorMask, Map, TerrainType, Tile, TrapType

TMP = Path(__file__).resolve().parent / "_dat_tmp"


def _stone_world(width=80, height=21):
    """An all-STONE world (the pre-level_init state)."""
    tiles = [[Tile(typ=TerrainType.STONE) for _ in range(width)] for _ in range(height)]
    return make_world(map=Map(tiles))


def _run(seed: bytes, name: str):
    w = _stone_world()
    rng = RND.Rng(seed)
    d = build_level(w, w.map, rng, name)
    return w, d


def _run_as(seed: bytes, name: str, hero_role: int):
    """The same build with a chosen hero role (C's gu.urole)."""
    w = _stone_world()
    w.hero_role = hero_role
    rng = RND.Rng(seed)
    d = build_level(w, w.map, rng, name)
    return w, d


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


@pytest.mark.parametrize("name", ["tut-1", "tut-2"])
def test_registry_carries_the_tutorials(name):
    assert name in LEVELS


@pytest.mark.skipif(
    not (TMP / "tut-1.lua").exists(),
    reason=(
        "the byte-exact verification is ONE-TIME: it needs copies of "
        "dat/tut-1.lua / tut-2.lua under tests/_dat_tmp/ (the pytest "
        "sandbox cannot see the NetHack clone -- the Wave-157 rule). "
        "Copy them back to re-run.  The verification PASSED for both "
        "fragments in Wave 158."
    ),
)
@pytest.mark.parametrize("name,module", [("tut-1.lua", tut1), ("tut-2.lua", tut2)])
def test_fragment_byte_exact(name, module):
    """The hand-ported _MAP vs the dat file, row by row (trailing
    spaces are functionally optional -- the Wave-157 rule -- so the
    comparison strips them; a DROPPED ROW or a WRONG WIDTH is the bug
    class this pin exists for)."""
    lua = _lua_rows(name)
    port = module._MAP.split("\n")[:-1]
    facts = []
    if len(lua) != len(port):
        facts.append(f"ROWCOUNT lua={len(lua)} port={len(port)}")
    for i, (lr, pr) in enumerate(zip(lua, port)):
        if lr.rstrip() != pr.rstrip():
            facts.append(f"row {i}: lua={lr!r} port={pr!r}")
    assert not facts, str(facts[:6])


# ------------------------------------------------------------
# tut-1: the shape
# ------------------------------------------------------------


def test_tut1_level_flags():
    """mazelevel / noflip / nomongen / nodeathdrops / noautosearch."""
    w, d = _run(b"tut-flags", "tut-1")
    assert w.map.flags.is_maze_lev is True
    assert d.allow_flips == 0
    assert w.map.flags.rndmongen is False
    assert w.map.flags.deathdrops is False
    assert w.map.flags.noautosearch is True


def test_tut1_lit_region_and_unlit_match():
    """The lit area(1,1,73,16) (grown W_ANY), then the '#' and ' '
    matches unlit -- the dark corridor row stays dark."""
    w, _d = _run(b"tut-lit", "tut-1")
    # inside the lit region (absolute coords; the region is bigger
    # than the fragment, C's own shape)
    assert w.map.tile_at((40, 4)).lit is True
    # the unlit match("#") arm: the fragment's '#' squares (row 7's
    # '######' corridor at fragment y 7 -> absolute y 10) stay dark
    assert w.map.tile_at((15, 10)).lit is False


def test_tut1_engraving_frame_relative():
    """des.engraving({coord={9,3}}) is FRAME-RELATIVE (the centred
    fragment's origin is (3,3)), and the default-key rendering lands
    ('h j k l' -- cmd.c's reset_commands movement string)."""
    w, _d = _run(b"tut-engr", "tut-1")
    engr = w.map.tile_at((12, 6)).engr
    assert engr is not None
    assert engr.text == "Move around with h j k l"
    assert engr.type == E_BURN or engr.type == 2  # engrave


def test_tut1_trap_positions_frame_relative():
    """The magic portal at coord (4,4) -> absolute (7,7); seen=True."""
    w, _d = _run(b"tut-trap", "tut-1")
    portal = [t for t in w.traps.values() if t.trap_type == TrapType.MAGIC_PORTAL]
    assert (7, 7) in [t.pos for t in portal]
    assert any(t.seen for t in portal)
    # the trap count: 7 magic portals + 4 shuffle traps + 1 web + 1
    # trap door = 13 -- but the stair's square kills a trap when it
    # overlaps (C: create_trap / l_create_stairway 4197-4198)
    assert len(w.traps) >= 12


def test_tut1_monsters():
    """lichen / yellow mold / wolf at pinned coordinates, all typed."""
    w, _d = _run(b"tut-mons", "tut-1")
    mons = [m for m in w.actors.values() if m.id != "player"]
    assert len(mons) == 3
    assert all(m.mdata is not None for m in mons)
    positions = sorted(m.pos for m in mons)
    # (23,15) (26,2) (29,2) frame-relative -> +3,+3 absolute
    assert positions == sorted([(26, 18), (29, 5), (32, 5)])


def test_tut1_stair():
    """des.stair({dir='down', coord={58,10}}) -> absolute (61,13),
    down."""
    w, _d = _run(b"tut-stair", "tut-1")
    assert len(w.stairs) == 1
    s = w.stairs[0]
    assert s.pos == (61, 13)
    assert s.up is False


def test_tut1_role_gates_read_the_role_table():
    """C: nhlua.c 2006-2008 -- ``u.role`` is ``gu.urole.name.m``.  The
    Knight gate engraves the jump hint at (12,1) (absolute (15,4)); the
    Monk gate makes the armor at (19,14) (absolute (22,17)) leather
    gloves instead of leather armor."""
    from core.role import PM_KNIGHT, PM_MONK, ROLE_WIZARD, ROLES

    def index(pm: int) -> int:
        return next(i for i, r in enumerate(ROLES) if r.mnum == pm)

    # the Wizard (the default hero): neither gate fires
    w, _d = _run(b"tut-role-w", "tut-1")
    assert w.map.tile_at((15, 4)).engr is None
    armor = [it for it in w.items.values() if it.pos == (22, 17)]
    assert armor and armor[0].name == "leather armor"
    # the Knight: the engraving lands
    w, _d = _run_as(b"tut-role-k", "tut-1", index(PM_KNIGHT))
    engr = w.map.tile_at((15, 4)).engr
    assert engr is not None and engr.text == "Knights can jump with 'j'"
    # the Monk: leather gloves instead of leather armor
    w, _d = _run_as(b"tut-role-m", "tut-1", index(PM_MONK))
    armor = [it for it in w.items.values() if it.pos == (22, 17)]
    assert armor and armor[0].name == "leather gloves"
    assert ROLE_WIZARD == 12  # the demo hero's role index (the default)


def test_tut1_rock_quantities_in_band():
    """The five rock piles carry math.random(a,b) quantities -- the
    nhlib shim is INCLUSIVE on both ends (nhlua.c 934-947)."""
    w, _d = _run(b"tut-rocks", "tut-1")
    rocks = [it for it in w.items.values() if it.quan > 1 and it.carrier is None]
    assert rocks
    for it in rocks:
        assert 10 <= it.quan <= 99


def test_tut1_doors_written():
    """The closed door at (2,6) -> absolute (5,9); the locked door at
    (5,10) -> (8,13)."""
    w, _d = _run(b"tut-doors", "tut-1")
    t = w.map.tile_at((5, 9))
    assert t.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert t.door_mask == DoorMask.CLOSED
    t2 = w.map.tile_at((8, 13))
    assert t2.typ in (TerrainType.DOOR, TerrainType.SDOOR)
    assert t2.door_mask == DoorMask.LOCKED


# ------------------------------------------------------------
# tut-1: the percent(50) coin flips (the boundary rule)
# ------------------------------------------------------------


class _SeqRng:
    """The recording stand-in (test_levels.py's shape): presets then a
    fixed value, the full duck-type."""

    def __init__(self, presets, base):
        self._presets = list(presets)
        self._base = base
        self.calls: list = []

    def _draw(self, name, a, b):
        self.calls.append((name, a, b))
        if self._presets:
            return self._presets.pop(0)
        return self._base

    def rn2(self, x):
        return self._draw("rn2", x, 0)

    def rn1(self, x, y):
        return self._draw("rn1", x, y)

    def rnd(self, x):
        return self._draw("rnd", x, 0)

    def d(self, n, x):
        return self._draw("d", n, x)

    def randint(self, a, b):
        return self._draw("randint", a, b)

    def shuffle(self, seq):
        self._draw("shuffle", len(seq), 0)
        # C's nhlib shuffle draws math.random(i) for i = len..2; the
        # stand-in keeps it deterministic (no reordering needed for
        # the gate pins)


def _tut1_to_door_gate(rng):
    """Run ONLY the head through the first coin flip: level_init +
    flags + map + lit region + the fixed engravings / doors / traps up
    to the (10,9) coin flip.  The full program's tail (the makers'
    random walks) can stall a constant rng (the Wave-156 rule)."""
    w = _stone_world()
    d = D.Des(world=w, map=w.map, rng=rng)
    D.level_init(d, style="solidfill", fg=" ", lit=0)
    D.level_flags(d, "mazelevel", "noflip", "nomongen", "nodeathdrops", "noautosearch")
    D.map_(d, tut1._MAP)
    D.region(d, _sel(d).area(1, 1, 73, 16), "lit")
    D.non_diggable(d)
    D.teleport_region(d, region=(9, 3, 9, 3))
    # the first coin flip of the program (the (10,9) door)
    state = "locked" if tut1._percent(d, 50) else "closed"
    D.door(d, coord=(10, 9), state=state)
    return w, state


def _sel(des):
    from core.selection import Selection

    return Selection(des.map.width, des.map.height)


def test_tut1_coin_flip_below_boundary_is_locked():
    """percent(50) passes at 49 -> locked."""
    _w, state = _tut1_to_door_gate(_SeqRng([49], base=49))
    assert state == "locked"


def test_tut1_coin_flip_boundary_is_closed():
    """The BOUNDARY roll (50) FAILS (50 !< 50) -> closed.  The
    ``<`` -> ``<=`` mutation answers locked on exactly this preset,
    so this pin IS the operator distinguisher (the Wave-156/157 rule).
    """
    _w, state = _tut1_to_door_gate(_SeqRng([50], base=50))
    assert state == "closed"


# ------------------------------------------------------------
# tut-2: the deterministic shape
# ------------------------------------------------------------


def test_tut2_flags_and_map():
    w, d = _run(b"tut2-flags", "tut-2")
    assert w.map.flags.is_maze_lev is True
    assert d.allow_flips == 0
    # the 14-wide fragment centres at xstart 33 (2 + (78-2-14)//2,
    # odd-bump -> 33), ystart 7 (2 + (19-2-8)//2 = 6, odd-bump -> 7);
    # the fragment's room floor (its row 1) lands at absolute y 8
    assert w.map.tile_at((40, 8)).typ == TerrainType.ROOM


def test_tut2_stair_engraving_trap():
    """up stair at (2,2) -> (35,9) on the centred (33,7) frame; the
    burn engraving at (1,1) -> (34,8) renders the default 'up' key
    '<'; the portal at (11,5) -> (44,12), seen."""
    w, _d = _run(b"tut2-shape", "tut-2")
    assert len(w.stairs) == 1
    s = w.stairs[0]
    assert s.pos == (35, 9)
    assert s.up is True
    engr = w.map.tile_at((34, 8)).engr
    assert engr is not None
    assert engr.text == "Use '<' to go up the stairs"
    assert engr.type == E_BURN
    traps = list(w.traps.values())
    assert len(traps) == 1
    assert traps[0].pos == (44, 12)
    assert traps[0].trap_type == TrapType.MAGIC_PORTAL
    assert traps[0].seen is True


def test_tut2_non_diggable():
    w, _d = _run(b"tut2-nondig", "tut-2")
    from core.types import W_NONDIGGABLE

    assert w.map.tile_at((40, 8)).wall_info & W_NONDIGGABLE
