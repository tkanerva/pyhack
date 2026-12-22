"""The dungeon topology (PLAN-SPLEV phase 8, Wave 182).

The topology half of src/dungeon.c: ``init_dungeons`` (the dat/dungeon.lua
records -> the Dungeon rows + the sp_levchn chain + the branch records),
the accessors (depth / ledger_no / dunlev / dunlevs_in_dungeon /
deepest_lev_reached / on_level / find_level / is_special / is_branchlev /
builds_up / level_difficulty) and the predicates (In_quest / In_mines /
In_sokoban / In_hell / In_endgame / In_V_tower / On_W_tower_level /
In_W_tower / In_tutorial / dungeon_branch / at_dgn_entrance).

The pins are SEEDED (the topology is rng-driven: the dungeon chance
gates, the per-level chance gates, the num_dunlevs rolls, the placement
picks and the branch end1 walk all draw), so every pin states its seed.
The probe seed b"topo-probe" is the reference run; the structural pins
(the branch shapes, the depth_start arithmetic, the predicates) hold
across seeds because they read the DATA, not the draws.
"""

from __future__ import annotations

from conftest import make_world
from core import rnd as RND
from core.dungeon import (
    MINES_NAME,
    PLANES_NAME,
    QUEST_NAME,
    SOKOBAN_NAME,
    TOWER_NAME,
    TUTORIAL_NAME,
    at_dgn_entrance,
    builds_up,
    deepest_lev_reached,
    depth,
    dunlev,
    dunlevs_in_dungeon,
    dungeon_branch,
    find_level,
    in_endgame,
    in_hell,
    in_mines,
    in_quest,
    in_sokoban,
    in_tutorial,
    in_v_tower,
    in_w_tower,
    init_dungeons,
    is_branchlev,
    is_special,
    ledger_no,
    level_difficulty,
    on_level,
    on_w_tower_level,
)
from core.dungeon_data import DUNGEONS
from core.types import DLevel, World


def _topo(seed: bytes = b"topo-probe") -> World:
    """A world with the topology built from `seed` (the probe run)."""
    w = make_world()
    init_dungeons(w, RND.Rng(seed))
    return w


def _dnum(w: World, name: str) -> int:
    for i, d in enumerate(w.dungeons):
        if d.name == name:
            return i
    raise AssertionError(f"no dungeon {name!r}")


# ------------------------------------------------------------
# the data (dat/dungeon.lua, the hand-port)
# ------------------------------------------------------------


def test_data_carries_the_nine_dungeons():
    """dat/dungeon.lua's nine records, in the file's order, with the
    Lua's own numbers (the *_data.py convention: the table is C's,
    whole)."""
    assert [d["name"] for d in DUNGEONS] == [
        "The Dungeons of Doom",
        "Gehennom",
        "The Gnomish Mines",
        "The Quest",
        "Sokoban",
        "Fort Ludios",
        "Vlad's Tower",
        "The Elemental Planes",
        "The Tutorial",
    ]
    doom = DUNGEONS[0]
    assert doom["base"] == 25 and doom["range"] == 5
    assert len(doom["branches"]) == 6
    assert len(doom["levels"]) == 5
    # the quest's x- protos (the role substitution is the named skip)
    assert [lv["name"] for lv in DUNGEONS[3]["levels"]] == [
        "x-strt",
        "x-loca",
        "x-goal",
    ]
    # the Sokoban entry (-1 == the bottom level) + the planes (-2)
    assert DUNGEONS[4]["entry"] == -1
    assert DUNGEONS[7]["entry"] == -2
    # the tutorial is unconnected
    assert DUNGEONS[8]["flags"] == ["mazelike", "unconnected"]


# ------------------------------------------------------------
# init_dungeons: the shape (the probe seed)
# ------------------------------------------------------------


def test_init_dungeons_builds_every_dungeon():
    """C: init_dungeons (1215-1330) -- every dungeon of the data is
    placed (the probe seed's chance rolls keep all nine; the port keeps
    the draws), and every "levels" record becomes a prototype."""
    w = _topo()
    assert len(w.dungeons) == 9
    # every proto of every record is placed (the probe seed's
    # per-level chance rolls keep all 37)
    assert len(w.sp_levchn) == 37
    assert len(w.branches) == 7


def test_init_dungeons_doom_numbers():
    """The probe seed's The Dungeons of Doom row: num_dunlevs 27
    (rn1(5, 25)), ledger_start 0, depth_start 1, entry 1, ureached 1
    (C 1089-1092: dungeon 0's markers)."""
    w = _topo()
    d = w.dungeons[0]
    assert d.name == "The Dungeons of Doom"
    assert d.num_dunlevs == 27
    assert d.ledger_start == 0
    assert d.depth_start == 1
    assert d.entry_lev == 1
    assert d.dunlev_ureached == 1


def test_ledger_starts_accumulate():
    """C 1094-1096: every other dungeon's ledger_start is the previous
    dungeon's ledger_start + num_dunlevs (the probe seed's rolls)."""
    w = _topo()
    for i in range(1, len(w.dungeons)):
        prev = w.dungeons[i - 1]
        assert w.dungeons[i].ledger_start == prev.ledger_start + prev.num_dunlevs


def test_entry_levels():
    """C: init_dungeon_set_entry (932-957): the negative entries count
    from the bottom (Sokoban -1 -> the bottom level 4; the planes -2 ->
    level 5), the positive ones clamp, 0 defaults to the top."""
    w = _topo()
    assert w.dungeons[_dnum(w, SOKOBAN_NAME)].entry_lev == 4
    assert w.dungeons[_dnum(w, PLANES_NAME)].entry_lev == 5
    assert w.dungeons[_dnum(w, TOWER_NAME)].entry_lev == 3
    assert w.dungeons[0].entry_lev == 1


# ------------------------------------------------------------
# the placement walk
# ------------------------------------------------------------


def test_placement_is_unique_and_in_range():
    """C: place_level (665-705) -- every placed proto sits on a
    distinct dlevel inside its dungeon's 1..num_dunlevs range."""
    w = _topo()
    seen = set()
    for tl in w.sp_levchn:
        assert (tl.dnum, tl.dlevel) not in seen
        seen.add((tl.dnum, tl.dlevel))
        assert 1 <= tl.dlevel <= w.dungeons[tl.dnum].num_dunlevs


def test_find_level_and_is_special():
    """C: find_level (299-307) / Is_special (1458-1468) -- the proto
    lookup and the placed-level lookup answer the same record."""
    w = _topo()
    oracle = find_level(w, "oracle")
    assert oracle is not None and oracle.proto == "oracle"
    assert find_level(w, "nope") is None
    assert is_special(w, DLevel(oracle.dnum, oracle.dlevel)) is oracle
    assert is_special(w, DLevel(0, 1)) is None


def test_doom_specials_are_placed():
    """The probe seed's main-dungeon placements: rogue 16, oracle 6,
    bigrm 12, medusa 26, castle 27 (the last is the bottom level --
    base -1 -> lmax)."""
    w = _topo()
    got = {tl.proto: tl.dlevel for tl in w.sp_levchn if tl.dnum == 0}
    assert got == {"rogue": 16, "oracle": 6, "bigrm": 12, "medusa": 26, "castle": 27}


def test_fixup_level_locations_rewrites_the_quest_protos():
    """C: dungeon.c 1147-1152 -- the x- prefixed quest protos take the
    hero role's filecode: "x-strt" -> "<filecode>-strt" ("Wiz-strt" for
    the default Wizard) -- the registry stems the quest level programs
    register under.  The rewrite reads World.hero_role, so a Cleric's
    topology carries Pri-* instead."""
    from core.role import PM_CLERIC, ROLES

    w = _topo()
    protos = {tl.proto for tl in w.sp_levchn}
    assert {"Wiz-strt", "Wiz-loca", "Wiz-goal"} <= protos
    assert not [p for p in protos if p.startswith("x-")]
    w2 = make_world()
    w2.hero_role = next(i for i, r in enumerate(ROLES) if r.mnum == PM_CLERIC)
    init_dungeons(w2, RND.Rng(b"topo-probe"))
    protos2 = {tl.proto for tl in w2.sp_levchn}
    assert {"Pri-strt", "Pri-loca", "Pri-goal"} <= protos2
    # the placement is the same (the role is read after the walk)
    assert len(w2.sp_levchn) == len(w.sp_levchn)


# ------------------------------------------------------------
# the branch records
# ------------------------------------------------------------


def test_branch_shapes():
    """C: add_branch (513-536) -- the seven branch records: end1 in
    the parent (The Dungeons of Doom for the six main-dungeon branches,
    Gehennom for Vlad's Tower), end2 in the branch dungeon at its
    entry level; the direction / type fields read the Lua's own
    (Sokoban up+stair, the Quest portal, Gehennom no_down, the planes
    up+no_down, Vlad up+stair)."""
    w = _topo()
    by_name = {br.name: br for br in w.branches}
    assert set(by_name) == {
        "The Gnomish Mines",
        "Sokoban",
        "The Quest",
        "Fort Ludios",
        "Gehennom",
        "The Elemental Planes",
        "Vlad's Tower",
    }
    sok = by_name["Sokoban"]
    assert sok.dnum1 == 0 and sok.dnum2 == _dnum(w, SOKOBAN_NAME)
    assert sok.dlevel2 == 4  # the branch dungeon's entry level
    assert sok.end1_up is True and sok.btype == "stair"
    quest = by_name["The Quest"]
    assert quest.btype == "portal" and quest.end1_up is False
    geh = by_name["Gehennom"]
    assert geh.btype == "no_down" and geh.dnum2 == _dnum(w, "Gehennom")
    planes = by_name["The Elemental Planes"]
    assert planes.btype == "no_down" and planes.end1_up is True
    vlad = by_name["Vlad's Tower"]
    assert vlad.dnum1 == _dnum(w, "Gehennom") and vlad.end1_up is True


def test_is_branchlev():
    """C: Is_branchlev (1474-1484) -- the branch record whose end1 or
    end2 IS the level."""
    w = _topo()
    sok = next(br for br in w.branches if br.name == "Sokoban")
    assert is_branchlev(w, DLevel(sok.dnum1, sok.dlevel1)) is sok
    assert is_branchlev(w, DLevel(sok.dnum2, sok.dlevel2)) is sok
    assert is_branchlev(w, DLevel(0, 2)) is None


def test_dungeon_branch():
    """C: dungeon_branch (1880-1897) -- the branch's end2."""
    w = _topo()
    sok = next(br for br in w.branches if br.name == "Sokoban")
    assert dungeon_branch(w, sok) == DLevel(sok.dnum2, sok.dlevel2)


# ------------------------------------------------------------
# depth_start (init_dungeon_set_depth 959-994)
# ------------------------------------------------------------


def test_depth_starts():
    """C: init_dungeon_set_depth (959-994) -- the depth of the top of
    the dungeon via its branch: from_depth + (-1 / 1 / 0 for an up /
    down stair / portal) - (entry_lev - 1).  The probe seed's answers:
    Sokoban 3 (the branch end1 on depth 7, up -> 7 - 1 - (4 - 1)),
    the Quest 13 (portal -> 13 + 0 - 0), the planes -5 (the dummy
    level's shift, C 1181-1192)."""
    w = _topo()
    assert w.dungeons[_dnum(w, SOKOBAN_NAME)].depth_start == 3
    assert w.dungeons[_dnum(w, QUEST_NAME)].depth_start == 13
    assert w.dungeons[_dnum(w, "Fort Ludios")].depth_start == 18
    assert w.dungeons[_dnum(w, TOWER_NAME)].depth_start == 33
    assert w.dungeons[_dnum(w, PLANES_NAME)].depth_start == -5
    # the unconnected tutorial keeps 1 (C 1108-1109)
    assert w.dungeons[_dnum(w, TUTORIAL_NAME)].depth_start == 1


def test_depth_and_ledger():
    """C: depth (1441-1445) / ledger_no (1386-1390) / dunlev
    (1335-1339) / dunlevs_in_dungeon (1342-1346) / on_level
    (1449-1454)."""
    w = _topo()
    assert depth(w, DLevel(0, 1)) == 1
    assert depth(w, DLevel(0, 27)) == 27
    assert ledger_no(w, DLevel(0, 1)) == 1
    assert ledger_no(w, DLevel(2, 1)) == w.dungeons[2].ledger_start + 1
    assert dunlev(w, DLevel(0, 5)) == 5
    assert dunlevs_in_dungeon(w, DLevel(0, 1)) == w.dungeons[0].num_dunlevs
    assert on_level(DLevel(0, 1), DLevel(0, 1))
    assert not on_level(DLevel(0, 1), DLevel(1, 1))


def test_deepest_lev_reached():
    """C: deepest_lev_reached (1349-1382) -- the hero's depth: dungeon
    0's ureached starts at 1 (C 1092); the other dungeons are 0 until
    entered, so the answer is the main dungeon's depth."""
    w = _topo()
    assert deepest_lev_reached(w) == 1
    # the noquest arm (C 1372: skip the Quest) -- the Quest is unplaced
    # here, so both answers agree
    assert deepest_lev_reached(w, noquest=True) == 1


# ------------------------------------------------------------
# builds_up + level_difficulty
# ------------------------------------------------------------


def test_builds_up():
    """C: builds_up (1487-1504): a multi-level dungeon answers
    entry_lev == num_dunlevs (Sokoban 4 == 4 -> True; the planes 5 != 6
    -> False); a single-level dungeon answers its branch's end1_up
    (Fort Ludios: 1 level, the portal's end1_up False -> False)."""
    w = _topo()
    assert builds_up(w, DLevel(_dnum(w, SOKOBAN_NAME), 4)) is True
    assert builds_up(w, DLevel(_dnum(w, PLANES_NAME), 5)) is False
    assert builds_up(w, DLevel(_dnum(w, "Fort Ludios"), 1)) is False


def test_level_difficulty_is_the_depth_plus_builds_up():
    """C: level_difficulty (2037-2095): depth(&u.uz) + the builds_up
    adjustment (2053-2054: 2 * (entry_lev - dlevel + 1)).  The hero on
    the main dungeon's level 1 -> 1; on Sokoban's bottom (entry 4,
    depth_start 3, builds up) -> the depth is depth_start + dlevel - 1
    = 6, so the answer is 6 + 2*(4-4+1) = 8 (C's worked example's
    shape: the depth + the builds-up extra)."""
    w = _topo()
    assert level_difficulty(w) == 1
    w.uz = DLevel(_dnum(w, SOKOBAN_NAME), 4)
    assert level_difficulty(w) == 8
    # the unadjusted arm: the planes' level 5 (not builds_up,
    # depth_start -5) -> -1
    w.uz = DLevel(_dnum(w, PLANES_NAME), 5)
    assert level_difficulty(w) == -1


# ------------------------------------------------------------
# the predicates
# ------------------------------------------------------------


def test_predicates():
    """C: In_quest (1859-1863) / In_mines (1866-1870) / In_sokoban
    (dungeon.h 236) / In_hell (1952-1956) / In_endgame (dungeon.h
    227-231) / In_V_tower (1917-1921) / In_tutorial (fixup's
    tutorial_dnum, 1179) -- the dnum tests, read through world.uz."""
    w = _topo()
    assert not in_quest(w) and not in_mines(w) and not in_sokoban(w)
    assert not in_hell(w) and not in_endgame(w) and not in_v_tower(w)
    assert not in_tutorial(w)
    w.uz = DLevel(_dnum(w, QUEST_NAME), 1)
    assert in_quest(w) and not in_mines(w)
    w.uz = DLevel(_dnum(w, MINES_NAME), 1)
    assert in_mines(w) and not in_quest(w)
    w.uz = DLevel(_dnum(w, SOKOBAN_NAME), 1)
    assert in_sokoban(w)
    w.uz = DLevel(_dnum(w, "Gehennom"), 1)
    assert in_hell(w) and not in_sokoban(w)
    w.uz = DLevel(_dnum(w, PLANES_NAME), 1)
    assert in_endgame(w) and not in_hell(w)
    w.uz = DLevel(_dnum(w, TOWER_NAME), 1)
    assert in_v_tower(w) and not in_endgame(w)
    w.uz = DLevel(_dnum(w, TUTORIAL_NAME), 1)
    assert in_tutorial(w) and not in_v_tower(w)


def test_w_tower_predicates():
    """C: On_W_tower_level (1924-1930) / In_W_tower (1933-1949) -- the
    Wizard of Yendor's tower levels (the wizard1..3 + fakewiz1..2
    protos), read through the placed protos (is_special)."""
    w = _topo()
    # the hero is on the main dungeon's level 1 (not a special)
    assert not on_w_tower_level(w) and not in_w_tower(w)
    wizard1 = find_level(w, "wizard1")
    w.uz = DLevel(wizard1.dnum, wizard1.dlevel)
    assert on_w_tower_level(w) and in_w_tower(w)
    fakewiz1 = find_level(w, "fakewiz1")
    w.uz = DLevel(fakewiz1.dnum, fakewiz1.dlevel)
    assert on_w_tower_level(w) and not in_w_tower(w)
    castle = find_level(w, "castle")
    w.uz = DLevel(castle.dnum, castle.dlevel)
    assert not on_w_tower_level(w) and not in_w_tower(w)


def test_at_dgn_entrance():
    """C: at_dgn_entrance (1907-1914) -- the hero at the entrance of a
    dungeon (its entry level)."""
    w = _topo()
    mines = _dnum(w, MINES_NAME)
    assert not at_dgn_entrance(w, mines)
    w.uz = DLevel(mines, w.dungeons[mines].entry_lev)
    assert at_dgn_entrance(w, mines)
    assert not at_dgn_entrance(w, -1)
    assert not at_dgn_entrance(w, 99)


# ------------------------------------------------------------
# the goto_level wiring (the uz pair + the ureached marker)
# ------------------------------------------------------------


def test_goto_level_keeps_uz_and_ureached():
    """C: do.c 1682-1692 -- goto_level moves u.uz with world.lev and
    updates the dungeon's dunlev_ureached (the non-builds-up arm
    records the MAXIMUM)."""
    from core.stairs import goto_level
    from core.types import STAIR_DOWN, STAIR_UP, Map, Tile, TerrainType

    w = _topo(b"goto-probe")

    def _level(with_up: bool) -> Map:
        tiles = [[Tile(typ=TerrainType.ROOM) for _ in range(12)] for _ in range(8)]
        m = Map(tiles)
        m.tiles[0][0] = Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_DOWN)
        if with_up:
            m.tiles[0][1] = Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_UP)
        return m

    w.map = _level(False)
    w.levels[2] = _level(True)
    w.max_lev = 2
    # the hero starts on level 1 (the probe world's uz)
    goto_level(w, 2, False, RND.Rng(b"goto-probe"))
    assert w.uz == DLevel(0, 2)
    assert w.dungeons[0].dunlev_ureached == 2
    goto_level(w, 1, True, RND.Rng(b"goto-probe"))
    assert w.uz == DLevel(0, 1)
    # the non-builds-up arm keeps the MAXIMUM (C 1686-1687)
    assert w.dungeons[0].dunlev_ureached == 2


def test_rules_level_difficulty_delegates():
    """The rules helper (the one depth reader) delegates to the
    topology when the world carries one, and keeps the linear answer
    otherwise (the demo / mklev worlds)."""
    from core.rules import level_difficulty as rules_difficulty

    w = _topo()
    assert rules_difficulty(w) == level_difficulty(w)
    plain = make_world()
    plain.lev = 7
    assert rules_difficulty(plain) == 7
