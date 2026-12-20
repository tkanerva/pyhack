"""The branch stairs / portals (PLAN-SPLEV phase 8 part 2, Wave 183).

The branch half of the topology wave: C's ``place_branch`` (mklev.c
1694-1751) + ``mkportal`` (mkmaze.c 1463-1479) -- the stairway
record's ``tolev`` (C's ``stway->tolev``, stairs.c 7-24) -- and the
``next_level`` / ``prev_level`` reads of it (dungeon.c 1507-1554),
which the port's ``go_stairs`` carries.  The topology's branch records
+ the BR_* codes come from core.dungeon (``branch_codes``,
correct_branch_type dungeon.c 438-454).

The pins are SEEDED where a draw rides (the topology's chance gates /
placement picks / the branch end1 walk; the generator's own draws), and
STRUCTURAL where the code reads the DATA (the branch records, the
tolev resolution, the go_stairs arms).
"""

from __future__ import annotations

from conftest import make_map, make_world
from core import rnd as RND
from core.dungeon import (
    BR_NO_END1,
    BR_NO_END2,
    BR_PORTAL,
    BR_STAIR,
    branch_codes,
    init_dungeons,
)
from core.mklev import mkportal, place_branch
from core.stairs import go_stairs, goto_level, rebuild_stairs
from core.types import (
    DLevel,
    STAIR_DOWN,
    STAIR_UP,
    TerrainType,
    Tile,
    TrapType,
)


def _topo(seed: bytes = b"branch-probe"):
    """A world with the topology built from `seed` (the test_dungeon
    probe shape)."""
    w = make_world()
    init_dungeons(w, RND.Rng(seed))
    return w


def _put(w, x: int, y: int, typ: TerrainType, stair_dir=None) -> None:
    w.map.tiles[y][x] = Tile(typ=typ, stair_dir=stair_dir)


def _stairs(w):
    return [t for t in w.traps.values() if t.trap_type == TrapType.MAGIC_PORTAL]


# ------------------------------------------------------------
# branch_codes (correct_branch_type, dungeon.c 438-454)
# ------------------------------------------------------------


def test_branch_codes_the_four_types():
    """C 442-451's switch, verbatim: stair -> BR_STAIR; portal ->
    BR_PORTAL; the NO_END codes ride the DIRECTION pair (445-448:
    NO_UP + up -> NO_END1, NO_DOWN + up -> NO_END2)."""
    assert branch_codes("stairs", False) == BR_STAIR
    assert branch_codes("stairs", True) == BR_STAIR
    assert branch_codes("portal", False) == BR_PORTAL
    assert branch_codes("portal", True) == BR_PORTAL
    assert branch_codes("no_up", True) == BR_NO_END1
    assert branch_codes("no_up", False) == BR_NO_END2
    assert branch_codes("no_down", True) == BR_NO_END2
    assert branch_codes("no_down", False) == BR_NO_END1


def test_init_dungeons_stamps_ids_and_codes():
    """C: add_branch's id (branch_id++, 526) + type (correct_branch_
    type, 527) -- the probe topology's branch records carry the
    insertion-order ids and the BR_* codes derived from the dat's
    branchtype + direction fields."""
    w = _topo()
    assert [br.id for br in w.branches] == list(range(len(w.branches)))
    by_name = {br.name: br for br in w.branches}
    # the dat's own types: mines / sokoban are stairs, quest / ludios
    # are portals, gehennom / planes are no_down
    assert by_name["The Gnomish Mines"].brc == BR_STAIR
    assert by_name["Sokoban"].brc == BR_STAIR
    assert by_name["The Quest"].brc == BR_PORTAL
    assert by_name["Fort Ludios"].brc == BR_PORTAL
    assert by_name["Gehennom"].brc in (BR_NO_END1, BR_NO_END2)
    assert by_name["The Elemental Planes"].brc in (BR_NO_END1, BR_NO_END2)


# ------------------------------------------------------------
# place_branch (mklev.c 1694-1751)
# ------------------------------------------------------------


def _branch_world():
    """A topology world with one hand-made branch record (the probe
    seed's own branch bases move with the seed; the structural pins
    need a fixed record)."""
    w = _topo()
    w.uz = DLevel(dnum=0, dlevel=3)
    w.lev = 3
    w.branches = [
        type(w.branches[0])(
            name="test-branch",
            dnum1=0,
            dnum2=2,
            dlevel1=3,
            dlevel2=1,
            end1_up=False,
            btype="stairs",
            brc=BR_STAIR,
        )
    ]
    return w


def test_place_branch_makes_the_stair_with_its_tolev():
    """C 1736-1743: on end1, ``goes_up = br->end1_up`` -- with
    end1_up FALSE the stair goes DOWN to end2 (the pin reads C's arm,
    not the intuitive "down-branch makes a down stair" reading)."""
    w = _branch_world()
    m = make_map(12, 8)
    w.map = m
    stairs = []
    traps = []
    rng = RND.Rng(b"branch-stair")
    place_branch(w, m, stairs, traps, rng, 3, 5, 4)
    assert w.made_branch is True
    assert len(stairs) == 1
    st = stairs[0]
    assert st.pos == (5, 4)
    assert st.up is False  # end1_up False -> goes_up = end1_up = False
    assert st.tolev == DLevel(dnum=2, dlevel=1)  # C: stairway_add's dest
    assert m.tiles[4][5].typ == TerrainType.STAIRS
    assert m.tiles[4][5].stair_dir == STAIR_DOWN


def test_place_branch_on_end2_makes_the_up_stair_to_end1():
    """C 1721-1729 + 1737-1738: on end2 the stair goes UP
    (!end1_up) and leads to end1."""
    w = _branch_world()
    # the generation level IS the record's end2 (2, 1)
    w.uz = DLevel(dnum=2, dlevel=1)
    w.lev = 1
    m = make_map(12, 8)
    w.map = m
    stairs = []
    rng = RND.Rng(b"branch-stair")
    place_branch(w, m, stairs, [], rng, 1, 6, 3)
    assert len(stairs) == 1
    st = stairs[0]
    assert st.up is True  # on end2: goes_up = !end1_up = True
    assert st.tolev == DLevel(dnum=0, dlevel=3)  # end1


def test_place_branch_portal_arm():
    """C 1731-1735: a BR_PORTAL branch makes a MAGIC_PORTAL trap whose
    dst is the destination d_level (mkportal, mkmaze.c 1463-1479) --
    NOT a staircase."""
    w = _branch_world()
    w.branches[0].brc = BR_PORTAL
    w.branches[0].btype = "portal"
    m = make_map(12, 8)
    w.map = m
    stairs = []
    rng = RND.Rng(b"branch-portal")
    place_branch(w, m, stairs, [], rng, 3, 5, 4)
    assert w.made_branch is True
    assert stairs == []  # no staircase
    portals = _stairs(w)
    assert len(portals) == 1
    assert portals[0].pos == (5, 4)
    assert portals[0].dst == DLevel(dnum=2, dlevel=1)
    assert m.tiles[4][5].typ == TerrainType.ROOM  # the trap is not terrain


def test_place_branch_made_branch_guard():
    """C 1709-1710 + 1744-1750: the second call is a no-op even when
    no stairwell was made (one branch per level)."""
    w = _branch_world()
    w.branches[0].brc = BR_PORTAL
    m = make_map(12, 8)
    w.map = m
    rng = RND.Rng(b"branch-guard")
    place_branch(w, m, [], [], rng, 3, 5, 4)
    place_branch(w, m, [], [], rng, 3, 7, 6)  # the second call
    assert len(_stairs(w)) == 1  # the second call added nothing
    assert w.made_branch is True


def test_place_branch_no_branch_is_a_noop():
    """C 1709: ``!br`` -- a level that is not a branch end gets
    nothing (and made_branch stays FALSE: C's flag is per-level, the
    port's World field is reset by makelevel)."""
    w = _topo()
    w.uz = DLevel(dnum=0, dlevel=3)
    w.lev = 3
    w.branches = []
    m = make_map(12, 8)
    w.map = m
    rng = RND.Rng(b"branch-none")
    place_branch(w, m, [], [], rng, 3, 5, 4)
    assert w.made_branch is False
    assert _stairs(w) == []


def test_place_branch_no_room_level_skips():
    """C's find_branch_room mazexy arm (1668-1669) is the phase-9 maze
    gap; the port's stand-in skips the placement on a no-room level
    (named at the site) -- and made_branch stays FALSE (C's flag is
    set only when the placement RUNS)."""
    w = _branch_world()
    m = make_map(12, 8)
    w.map = m
    rng = RND.Rng(b"branch-noroom")
    place_branch(w, m, [], [], rng, 3, 0, 0)
    assert w.made_branch is False


def test_mkportal_refuses_stair_and_door_squares():
    """C's maketrap NULL arm (mkmaze.c 1470-1472, the impossible
    "portal on top of portal?"): a portal on a stair / door square is
    refused (the port's mktrap does not gate, so the gate is in
    mkportal -- the splev._maketrap shape)."""
    w = make_world()
    m = make_map(12, 8)
    w.map = m
    rng = RND.Rng(b"mkportal")
    _put(w, 3, 3, TerrainType.STAIRS, STAIR_DOWN)
    assert mkportal(w, rng, 3, 3, 2, 1) is None
    _put(w, 5, 3, TerrainType.DOOR)
    assert mkportal(w, rng, 5, 3, 2, 1) is None
    trap = mkportal(w, rng, 7, 3, 2, 1)
    assert trap is not None
    assert trap.dst == DLevel(dnum=2, dlevel=1)
    assert trap.trap_type == TrapType.MAGIC_PORTAL


# ------------------------------------------------------------
# rebuild_stairs' tolev (the stway->tolev reads)
# ------------------------------------------------------------


def test_rebuild_stairs_resolves_tolev_on_a_branch_end():
    """C: the branch staircase on a branch-end level leads to the
    branch's OTHER end (Is_branchlev's record).  The branch pairing
    rides the branch's OWN direction (C 1737-1738: end1_up False ->
    the end1 branch staircase goes DOWN); EVERY staircase in that
    direction carries the pairing -- the port cannot tell the branch
    stair from the regular one on the tile alone (the named divergence
    at rebuild_stairs' site; C's records know)."""
    w = _branch_world()  # branch (0,3) <-> (2,1); uz = (0,3)
    m = make_map(12, 8)
    w.map = m
    w.max_lev = 5
    _put(w, 5, 4, TerrainType.STAIRS, STAIR_DOWN)  # the branch end1 stair
    _put(w, 8, 4, TerrainType.STAIRS, STAIR_DOWN)  # a plain stair
    rebuild_stairs(w)
    by_pos = {s.pos: s for s in w.stairs}
    # BOTH down staircases carry the branch pairing: the port cannot
    # tell the branch stair from the regular one on the tile alone
    # (the named divergence -- C's records know), so the direction
    # match rides every staircase in the branch's direction
    assert by_pos[(5, 4)].tolev == DLevel(dnum=2, dlevel=1)
    assert by_pos[(8, 4)].tolev == DLevel(dnum=2, dlevel=1)


def test_rebuild_stairs_branch_stair_rides_the_direction():
    """The mirror: with end1_up TRUE the branch pairing rides the UP
    staircase on end1 (C 1737: goes_up = end1_up); the DOWN one keeps
    the linear answer (the direction match is the branch's own)."""
    w = _branch_world()
    w.branches[0].end1_up = True
    m = make_map(12, 8)
    w.map = m
    w.max_lev = 5
    _put(w, 5, 4, TerrainType.STAIRS, STAIR_UP)  # the branch end1 stair
    _put(w, 8, 4, TerrainType.STAIRS, STAIR_DOWN)  # the opposite direction
    rebuild_stairs(w)
    by_pos = {s.pos: s for s in w.stairs}
    assert by_pos[(5, 4)].tolev == DLevel(dnum=2, dlevel=1)
    assert by_pos[(8, 4)].tolev == DLevel(dnum=0, dlevel=4)  # linear


def test_rebuild_stairs_linear_without_topology():
    """The demo / mklev worlds keep the pre-phase-8 shape: tolev stays
    None (the linear world.lev +/- 1 derivation lives in go_stairs)."""
    w = make_world()
    w.max_lev = 5
    w.lev = 2
    _put(w, 5, 4, TerrainType.STAIRS, STAIR_UP)
    rebuild_stairs(w)
    assert w.stairs[0].tolev is None


# ------------------------------------------------------------
# go_stairs: the next_level / prev_level reads (dungeon.c 1507-1554)
# ------------------------------------------------------------


def test_go_stairs_down_takes_the_tolev():
    """C: next_level (1516-1519) -- the destination is the staircase's
    tolev: a down staircase on a branch end1 leads to end2."""
    w = _branch_world()
    m = make_map(12, 8)
    w.map = m
    w.max_lev = 5
    _put(w, 5, 4, TerrainType.STAIRS, STAIR_DOWN)
    rebuild_stairs(w)
    w.hero.pos = (5, 4)
    go_stairs(w, False, RND.Rng(b"go-down"))
    assert w.uz == DLevel(dnum=2, dlevel=1)


def test_go_stairs_up_takes_the_branch_tolev():
    """C: prev_level (1537-1547) -- an UP staircase whose tolev is in
    another dungeon takes the branch (the up-dungeon-branch arm)."""
    w = _branch_world()
    w.branches[0].end1_up = True  # the branch builds UP from end1
    w.branches[0].brc = BR_STAIR
    m = make_map(12, 8)
    w.map = m
    w.max_lev = 5
    # end1's stair goes UP (end1_up True); the hero stands on it
    _put(w, 5, 4, TerrainType.STAIRS, STAIR_UP)
    rebuild_stairs(w)
    w.hero.pos = (5, 4)
    go_stairs(w, True, RND.Rng(b"go-up"))
    assert w.uz == DLevel(dnum=2, dlevel=1)


def test_go_stairs_up_level1_branch_refuses():
    """C: prev_level's level-1 escape check (1541-1542, done(ESCAPED))
    -- the port's stand-in REFUSES the transition (the endgame is out
    of scope, named at the site)."""
    w = _branch_world()
    w.uz = DLevel(dnum=0, dlevel=1)
    w.lev = 1
    w.branches[0].dlevel1 = 1
    w.branches[0].end1_up = True
    m = make_map(12, 8)
    w.map = m
    w.max_lev = 5
    _put(w, 5, 4, TerrainType.STAIRS, STAIR_UP)
    rebuild_stairs(w)
    w.hero.pos = (5, 4)
    events = go_stairs(w, True, RND.Rng(b"go-escape"))
    assert w.uz == DLevel(dnum=0, dlevel=1)  # refused
    assert any("can't go up" in str(e) for e in events)


def test_goto_level_moves_the_dnum_with_the_dlevel():
    """C: u.uz = newlevel -- the branch transition moves the dnum WITH
    the dlevel (the DLevel target form); the plain-int form keeps the
    dnum (the pre-phase-8 callers)."""
    w = _topo()
    w.max_lev = 5
    w.lev = 3
    w.uz = DLevel(dnum=0, dlevel=3)
    goto_level(w, DLevel(dnum=2, dlevel=1), False, RND.Rng(b"goto-dnum"))
    assert w.uz == DLevel(dnum=2, dlevel=1)
    goto_level(w, 2, True, RND.Rng(b"goto-dnum"))
    assert w.uz.dnum == 2  # the plain form keeps the dnum
    assert w.uz.dlevel == 2
