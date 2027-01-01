"""The dungeon topology (PLAN-SPLEV phase 8): C's ``d_level`` -> the
dat/dungeon.lua records -> the level programs.

Port of src/dungeon.c's topology half (PLAN-SPLEV.md phase 8's
``dungeon.c subset``):

  - ``init_dungeons`` (dungeon.c 1215-1330) and its readers
    (init_dungeon_dungeons 996-1118, init_dungeon_levels 796-864,
    init_dungeon_branches 866-930, init_dungeon_set_entry 932-957,
    init_dungeon_set_depth 959-994, init_level 565-595,
    possible_places 597-626, pick_level 631-643, place_level
    665-705, level_range 379-412, find_branch 310-337, parent_dnum
    345-365, parent_dlevel 414-436, correct_branch_type 438-454,
    add_branch 513-536, add_level 544-563),
  - the accessors: ``dunlev`` 1335-1339, ``dunlevs_in_dungeon``
    1342-1346, ``deepest_lev_reached`` 1349-1382, ``ledger_no``
    1386-1390, ``depth`` 1441-1445, ``on_level`` 1449-1454,
    ``Is_special`` 1458-1468, ``Is_branchlev`` 1474-1484,
    ``builds_up`` 1487-1504, ``dname_to_dnum`` 283-295,
    ``find_level`` 299-307, ``level_difficulty`` 2037-2095,
  - the predicates: ``In_quest`` 1859-1863, ``In_mines`` 1866-1870,
    ``In_hell`` 1952-1956, ``In_sokoban`` (dungeon.h 236),
    ``In_endgame`` (dungeon.h 227-231), ``In_V_tower`` 1917-1921,
    ``On_W_tower_level`` 1924-1930, ``In_W_tower`` 1933-1949,
    ``dungeon_branch`` 1880-1897, ``at_dgn_entrance`` 1907-1914,
  - ``fixup_level_locations`` (1132-1193): the dnum constants, the
    quest protos' x- rewrite (the hero role's filecode) and the dummy
    level's depth_start shift.

WHAT IS NOT HERE (each a named skip at its site):

  - the knox branch reposition (fixup_level_locations' floating-Knox
    arm, 1143-1171 + mk_knox_portal mklev.c 2628-2663: the Ludios
    portal is planted in the level the hero stands on, 2/3 of the time
    deferred) -- the SKIP row below;
  - the ``ledger_to_dnum`` / ``ledger_to_dlev`` half (1412-1437,
    re-tokenised from ``save-format`` in PLAN-SAVE-RESTORE phase D:
    the ``save_dungeon`` / ``restore_dungeon`` half (148-206 /
    210-263) closed by deletion, the pickle being the serialiser) --
    the SKIP row below;
  - the ``#wizwhere`` / mapseen / overview half (print_dungeon and
    friends, 2250-3739) -- out of scope (the display wave).

The branch STAIRS / portals themselves (``place_branch`` mklev.c
1694-1751 + mklev's branch-stair half 1381-1390 + ``mkportal``
mkmaze.c 1463-1479 + the ``stway->tolev`` reads of next_level /
prev_level dungeon.c 1507-1554) LANDED in phase 8 part 2: they live in
core.mklev (place_branch / mkportal) and core.stairs (the tolev-driven
go_stairs), reading the branch records + the BR_* codes this module
derives (``branch_codes``).

The topology is DATA + pure functions over the World: ``init_dungeons``
takes the rng (C's global) as a parameter, every predicate reads
``world.uz`` / ``world.dungeons`` / ``world.sp_levchn``.  The demo and
mklev worlds keep the pre-phase-8 linear behaviour: dnum 0 IS The
Dungeons of Doom, ``depth`` / ``level_difficulty`` reduce to
``world.lev``, and ``world.uz`` tracks ``world.lev`` (stairs.
goto_level keeps the pair in step).

Draw-order notes (the C order, kept):

  - the dungeon chance gate (C 1022) draws BEFORE the dungeon's levels
    and branches are read;
  - the per-level chance gates (init_level 572) draw per prototype, in
    record order;
  - the branch end1 walk (parent_dlevel 426-434) draws rn2(num) + the
    do-while's per-iteration branch scan (the scan itself draws
    nothing);
  - the num_dunlevs rolls (C 1084-1087) draw AFTER the levels and
    branches of the SAME dungeon are read;
  - the placement picks (place_level 687) draw per attempt, in the
    backtracking order.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from .role import ROLES
from .types import (
    D_ALIGN_CHAOTIC,
    D_ALIGN_LAWFUL,
    D_ALIGN_NEUTRAL,
    D_ALIGN_NONE,
    Branch,
    DLevel,
    Dungeon,
    HELLISH,
    MAZELIKE,
    MAXLEVEL,
    ROGUELIKE,
    TOWN,
    TopoLevel,
    UNCONNECTED,
    World,
)

# C: MAXDUNGEON (dungeon.h 32) -- the topology's dungeon cap; C's
# init_dungeons panics past it (1282-1283), the port raises.
MAXDUNGEON = 16

# C: get_dgn_flags' flagstrs table (dungeon.c 747-752) -- the
# dat/dungeon.lua "flags" strings to the dungeon.h 46-50 bits.
_FLAG_STR_BITS: Dict[str, int] = {
    "town": TOWN,
    "hellish": HELLISH,
    "mazelike": MAZELIKE,
    "roguelike": ROGUELIKE,
    "unconnected": UNCONNECTED,
}

# C: get_dgn_align's table (dungeon.c 783-788): the alignment strings
# to the D_ALIGN_* codes.  "unaligned" / "noalign" BOTH answer
# D_ALIGN_NONE (C's dgnaligns2i maps both to 0).
_ALIGN_STR: Dict[str, int] = {
    "unaligned": D_ALIGN_NONE,
    "noalign": D_ALIGN_NONE,
    "lawful": D_ALIGN_LAWFUL,
    "neutral": D_ALIGN_NEUTRAL,
    "chaotic": D_ALIGN_CHAOTIC,
}

# C: fixup_level_locations' dnum constants (dungeon.c 1175-1179) --
# the dungeons the topology names by name.
QUEST_NAME = "The Quest"
SOKOBAN_NAME = "Sokoban"
MINES_NAME = "The Gnomish Mines"
TOWER_NAME = "Vlad's Tower"
TUTORIAL_NAME = "The Tutorial"
HELL_NAME = "Gehennom"
PLANES_NAME = "The Elemental Planes"

# C: init_dungeon_branches' brdirstr / brtypes tables (872-878).
_BR_TYPES: Dict[str, str] = {
    "stair": "stair",
    "portal": "portal",
    "no_down": "no_down",
    "no_up": "no_up",
}


# ------------------------------------------------------------
# The data readers (get_dgn_flags / get_dgn_align shapes)
# ------------------------------------------------------------


def _read_flags(rec: Dict) -> int:
    """C: get_dgn_flags (dungeon.c 743-778) -- the "flags" field: a
    string or an array of strings, OR-ed into the flag bits.  An
    unknown string is C's impossible() -- the port raises (a typo'd
    flag is a data bug, not a runtime condition)."""
    flags = rec.get("flags")
    if flags is None:
        return 0
    if isinstance(flags, str):
        flags = [flags]
    out = 0
    for name in flags:
        bit = _FLAG_STR_BITS.get(name)
        if bit is None:
            raise ValueError(f"unknown dungeon flag {name!r}")
        out |= bit
    return out


def _read_align(rec: Dict) -> int:
    """C: get_dgn_align (dungeon.c 780-794) -- the "alignment" field:
    one of unaligned / noalign / lawful / neutral / chaotic (default
    "unaligned"); both "unaligned" and "noalign" answer D_ALIGN_NONE."""
    return _ALIGN_STR.get(rec.get("alignment", "unaligned"), D_ALIGN_NONE)


def _read_chance(rec: Dict) -> int:
    """C: get_table_int_opt(L, "chance", 100) (init_dungeon_dungeons
    1014; init_level 572's per-level roll reads the same field)."""
    return int(rec.get("chance", 100))


def _read_num_dunlevs(rec: Dict, rng: Any) -> int:
    """C: init_dungeon_dungeons 1084-1087 -- num_dunlevs is
    ``rn1(range, base)`` when the record carries a range, else the
    base.  C clamps to MAXLEVEL (1114-1115)."""
    base = int(rec.get("base", 0))
    rand = int(rec.get("range", 0))
    n = rng.rn1(rand, base) if rand else base
    if n > MAXLEVEL:
        n = MAXLEVEL
    return n


def _read_entry(rec: Dict, num_dunlevs: int) -> int:
    """C: init_dungeon_set_entry (932-957) -- the entry level: a
    negative entry counts from the bottom (-1 == the bottom level),
    a positive one is clamped to num_dunlevs, 0 defaults to the top."""
    entry = int(rec.get("entry", 0))
    if entry < 0:
        e = num_dunlevs + entry + 1
        return e if e > 0 else 1
    if entry > 0:
        return min(entry, num_dunlevs)
    return 1


# ------------------------------------------------------------
# init_dungeons (dungeon.c 1215-1330)
# ------------------------------------------------------------


def init_dungeons(world: World, rng: Any) -> None:
    """C: init_dungeons (dungeon.c 1215-1330) -- read the topology
    (core.dungeon_data.DUNGEONS, the hand-port of dat/dungeon.lua),
    build the ``Dungeon`` rows + the special-level chain + the branch
    records, and run C's per-dungeon init (init_dungeon_dungeons
    996-1118) in C's order:

      1. the dungeon's chance gate (C 1022: ``!wizard && chance &&
         chance <= rn2(100)`` drops the dungeon; the port keeps the
         DRAW -- the seeded roll is part of the topology's shape),
      2. the level prototypes (init_dungeon_levels 796-864: one
         prototype per "levels" record, each chance-gated -- init_level
         565-595 rolls ``chance <= rn2(100)``),
      3. the branch RECORDS (init_dungeon_branches 866-930: the name /
         base / range / type / direction / chainlevel fields -- the
         end1 / end2 placement happens in step 5),
      4. the per-game numbers (num_dunlevs, ledger_start, entry_lev),
      5. the placement walk (place_level 665-705: possible_places +
         pick_level, the backtracking search) THEN the branch records'
         end1 / end2 (add_branch 513-536, reached through
         init_dungeon_set_depth 959-994 -- C's own order: the depth
         computation is the add_branch caller),
      6. depth_start (init_dungeon_set_depth 959-994),
      7. fixup_level_locations (1132-1193).

    C's ``pd`` (proto_dungeon) scratch is a local here (the C wart of
    a shared scratch struct is not carried).  Every rn2 / rn1 draw of
    the topology rides ``rng`` in C's order (the module docstring's
    draw-order notes).

    ``save_dungeon`` / ``restore_dungeon`` (148-263) closed by
    deletion in PLAN-SAVE-RESTORE phase D: the pickle is the
    serialiser (core/save.py: SaveGame / save_game / restore_game).

    SKIP: dungeon.c 1412-1437 — needs visited-levels — ledger_to_dnum / ledger_to_dlev: the ledgerno-to-(dnum, dlevel) read over world.dungeons, waiting on the visited-level / mapseen state its callers (lev_by_name's VISITED gate, print_dungeon / mapseen selection) read through
    """
    from .dungeon_data import DUNGEONS

    world.dungeons = []
    world.sp_levchn = []
    world.branches = []
    for dngidx, rec in enumerate(DUNGEONS):
        # -- 1. the dungeon's own chance gate (C 1022-1031)
        chance = _read_chance(rec)
        if chance and chance <= rng.rn2(100):
            # C: "IGNORING <name>" -- the dungeon is dropped; the
            # ledger offset does NOT advance (C: svn.n_dgns-- and the
            # next dungeon reuses the slot -- 1094-1096's accumulation
            # skips the dropped one).
            continue
        # -- 2. the level prototypes (init_dungeon_levels 796-864)
        protos: List[Optional[TopoLevel]] = []
        for lev_rec in rec.get("levels", []):
            lev_chance = _read_chance(lev_rec)
            if lev_chance <= rng.rn2(100):
                # C: init_level 572-573 -- the prototype is dropped
                # (no s_level allocated); place_level skips it
                protos.append(None)
                continue
            flags = _read_flags(lev_rec) | _read_flags(rec)
            protos.append(
                TopoLevel(
                    proto=str(lev_rec["name"]),
                    dnum=dngidx,
                    dlevel=0,  # C 582: "for now" -- place_level fills it
                    boneid=str(lev_rec.get("bonetag", "")),
                    flags=flags,
                    rndlevs=int(lev_rec.get("range", 0)),
                    base_dlevel=int(lev_rec.get("base", 1)),
                    chain=str(lev_rec.get("chainlevel", "")),
                    chance=lev_chance,
                    town=bool(flags & TOWN),
                    hellish=bool(flags & HELLISH),
                    maze_like=bool(flags & MAZELIKE),
                    rogue_like=bool(flags & ROGUELIKE),
                    # C 588-591: the level's own alignment, else the
                    # dungeon's
                    align=_read_align(lev_rec) or _read_align(rec),
                )
            )
        # -- 3. the branch RECORDS (init_dungeon_branches 866-930):
        # the fields only -- C's add_branch (the end1 / end2
        # placement) runs in step 5, reached through
        # init_dungeon_set_depth (C's own order: the depth computation
        # is the add_branch caller, 966).  The record carries the
        # branch's own fields; end1 / end2 stay 0 until then.
        br_recs: List[Dict] = list(rec.get("branches", []))
        # -- 4. the per-game numbers (init_dungeon_dungeons 1051-1115)
        num_dunlevs = _read_num_dunlevs(rec, rng)
        dgn = Dungeon(
            name=str(rec["name"]),
            bonetag=str(rec.get("bonetag", "")),
            protofile=str(rec.get("protofile", "")),
            lvlfill=str(rec.get("lvlfill", "")),
            themerms=str(rec.get("themerooms", "")),
            align=_read_align(rec),
            flags=_read_flags(rec),
            base=int(rec.get("base", 0)),
            rand=int(rec.get("range", 0)),
            chance=chance,
            num_dunlevs=num_dunlevs,
            entry_lev=_read_entry(rec, num_dunlevs),
        )
        # C 1089-1098: dungeon 0's ledger starts at 0 / depth at 1 /
        # ureached 1; every other dungeon's ledger_start is the
        # PREVIOUS dungeon's ledger_start + num_dunlevs.  C reads the
        # PREVIOUS dungeon's row through ``dngidx - 1`` -- the RAW
        # index (a dropped dungeon's slot is skipped by C's own
        # svn.n_dgns-- + slot-reuse, so the raw index IS the previous
        # PLACED dungeon's slot); the port keeps the same read (the
        # raw index answers -1's slot only when a dungeon was dropped
        # AND the next one is placed -- C's own shape).
        if dngidx == 0:
            dgn.ledger_start = 0
            dgn.depth_start = 1
            dgn.dunlev_ureached = 1
        else:
            prev = world.dungeons[dngidx - 1]
            dgn.ledger_start = prev.ledger_start + prev.num_dunlevs
            dgn.dunlev_ureached = 0
        # C 1108-1112: the unconnected dungeons keep depth_start 1;
        # every other dungeon's depth_start comes from its branch
        # (init_dungeon_set_depth 959-994).
        world.dungeons.append(dgn)
        # -- 5. the placement walk (place_level 665-705) + add_level
        # (544-563): the placed protos join the sp_levchn chain.
        _place_protos(world, protos, rng)
        # -- 5b. the branch records' end1 / end2 (add_branch 513-536,
        # reached through init_dungeon_set_depth 959-994 -- C's own
        # order: the depth computation is the add_branch caller).  C's
        # add_branch runs per branch of THIS dungeon here (the depth's
        # connecting end; the OTHER branches' add_branch runs in
        # fixup_level_locations' pass -- the port keeps ONE pass, C's
        # observable order: every branch record is complete before the
        # depth computation and the fixup).
        for br_rec in br_recs:
            # C 526: branch_id++ -- the id IS the insertion order, so
            # the port reads the list length at insert time (the
            # records are appended in record order).
            world.branches.append(
                _make_branch(
                    rng,
                    world,
                    br_rec,
                    dngidx,
                    rec,
                    protos,
                    DUNGEONS,
                    branch_id=len(world.branches),
                )
            )
        # -- 6. depth_start (init_dungeon_set_depth 959-994)
        if dgn.is_unconnected:
            dgn.depth_start = 1
        elif dngidx:
            dgn.depth_start = _depth_start_via_branch(world, dgn)
    # -- 7. fixup_level_locations (1132-1193)
    _fixup_level_locations(world)


def _make_branch(
    rng: Any,
    world: World,
    br_rec: Dict,
    dngidx: int,
    rec: Dict,
    protos: List[Optional[TopoLevel]],
    dungeons_data: List[Dict],
    branch_id: int,
) -> Branch:
    """C: init_dungeon_branches (866-930) + add_branch (513-536) --
    one branch record:

      - end1 in the PARENT dungeon (C 528-529: parent_dnum /
        parent_dlevel -- the dungeon that OWNS the branch record; for
        the dat data every branch is owned by The Dungeons of Doom,
        dnum 0), at the branch's base -- chained through
        ``chainlevel`` when set (level_range's chain arm, 388-393),
        then the parent_dlevel walk (426-434: rn2(num) + the
        do-while's branch-collision scan);
      - end2 in the BRANCH dungeon (C 530-531) at its entry level
        (init_dungeon_set_entry over the branch dungeon's record).

    The chain arm reads the chain level's PLACED dlevel; the port's
    placement walk places the protos in record order, so a chained
    base is resolved against the CURRENT placement state (the dat
    data forces the order: the oracle is placed before the Sokoban /
    Quest branches' bases are read).  The branch dungeon's row does
    not exist yet (it is built later in the same loop); C's add_branch
    reads the prototype scratch the same way, so the port computes the
    branch dungeon's num_dunlevs / entry_lev from its record with the
    same pure formulas -- WITHOUT a draw (C's add_branch rolls
    nothing: parent_dlevel's rn2 is the only branch draw, and the
    branch dungeon's own num_dunlevs roll happens in the main loop
    later, with the real draw).
    """
    name = str(br_rec["name"])
    btype = _BR_TYPES.get(str(br_rec.get("branchtype", "stair")), "stair")
    end1_up = str(br_rec.get("direction", "down")) == "up"
    # -- end1: the parent dungeon (C's parent_dnum: the dungeon that
    # owns the branch record -- the dat data's owner is The Dungeons
    # of Doom, dnum 0) at the branch's base
    parent_dnum = _dnum_by_name(dungeons_data, rec["name"])
    base = int(br_rec.get("base", 1))
    chain = str(br_rec.get("chainlevel", ""))
    if chain:
        chained = _find_proto(protos, chain)
        if chained is None:
            # C: init_dungeon_branches 918-920's panic("Could not
            # chain branch %s to level %s")
            raise ValueError(f"Could not chain branch {name} to level {chain}")
        # C 393 (level_range's chain arm): base += the chain level's
        # dlevel.  The port reads the chain level's PLACED dlevel from
        # the current placement state (the placement walk has not run
        # yet for this dungeon -- the chained proto is placed in the
        # SAME walk; C's own order has the same shape: the branch
        # records are read before place_level runs, and the chain
        # level's dlevel is filled by place_level's FIRST pass -- the
        # port's stand-in resolves the chain against the protos list
        # and, when the chain proto is not placed yet, falls back to
        # the chain proto's base (C's tmpdungeon read of the
        # UNPLACED prototype -- the same answer the unplaced
        # placeholder gives).
        base += _chain_dlevel(protos, chain)
    # C: parent_dlevel's walk (426-434): the start pick + the
    # branch-collision scan.  The port keeps the draw; the scan reads
    # the branch records built so far (the world.branches list).
    num = _branch_range_count(world, parent_dnum, base, int(br_rec.get("range", 0)))
    start = rng.rn2(num)
    base = _parent_dlevel_walk(world, parent_dnum, base, num, start)
    # -- end2: the branch dungeon's entry level
    br_dnum = _dnum_by_name(dungeons_data, name)
    if br_dnum < 0:
        raise ValueError(f"unknown branch dungeon {name!r}")
    br_rec2 = dungeons_data[br_dnum]
    br_num = _read_num_dunlevs_noroll(br_rec2)
    brc = branch_codes(btype, end1_up)
    return Branch(
        name=name,
        # C 526: new_branch->id = branch_id++ (the insertion order)
        id=branch_id,
        dnum1=parent_dnum,
        dnum2=br_dnum,
        dlevel1=base,
        dlevel2=_read_entry(br_rec2, br_num),
        end1_up=end1_up,
        btype=btype,
        brc=brc,
        chainlevel=chain,
    )


def branch_codes(btype: str, end1_up: bool) -> int:
    """C: correct_branch_type (dungeon.c 438-454) + the BR_* codes
    (dungeon.h 91-96).

    C's table (878) maps the dat strings through TBR_*: "stair" ->
    TBR_STAIR, "portal" -> TBR_PORTAL, "no_down" -> TBR_NO_DOWN, "no_up"
    -> TBR_NO_UP; correct_branch_type (438-454) then reads ``tbr->up``
    (the direction) to pick the NO_END code (C 445-448, verbatim):

      - TBR_NO_UP   + up   -> BR_NO_END1   (no stair from end1 up)
      - TBR_NO_UP   + down -> BR_NO_END2
      - TBR_NO_DOWN + up   -> BR_NO_END2
      - TBR_NO_DOWN + down -> BR_NO_END1

    (The first draft had the two arms mirrored -- the C read corrected
    it; the direction pair is what selects the code.)
    """
    if btype == "portal":
        return BR_PORTAL
    if btype == "no_up":
        return BR_NO_END1 if end1_up else BR_NO_END2
    if btype == "no_down":
        return BR_NO_END2 if end1_up else BR_NO_END1
    return BR_STAIR


# C: the BR_* branch-type codes (dungeon.h 91-96)
BR_STAIR = 0
BR_NO_END1 = 1
BR_NO_END2 = 2
BR_PORTAL = 3


def _chain_dlevel(protos: List[Optional[TopoLevel]], chain: str) -> int:
    """The chain level's dlevel for level_range's chain arm (C 393:
    ``base += levtmp->dlevel.dlevel``).  C reads the PLACED s_level;
    the port's placement walk has not run yet for this dungeon, so
    the answer is the chain proto's PLACEHOLDER (0) when it is not
    placed yet -- C's own order has the same shape (the branch
    records are read before place_level runs; the chain level's
    dlevel is filled by place_level's first pass, and C's add_branch
    reads ``pd->final_lev[chain]`` -- the UNPLACED prototype -- whose
    dlevel is 0 "for now" (init_level 582)).  The port keeps C's
    order: the placeholder 0."""
    for p in protos:
        if p is not None and p.proto == chain and p.dlevel:
            return p.dlevel
    return 0


def _branch_range_count(world: World, parent_dnum: int, base: int, rand: int) -> int:
    """C: level_range's count arm for the BRANCH's base (parent_dlevel
    421-423's level_range call): the parent dungeon's num_dunlevs
    bounds the run (the port's stand-in: the parent's row may not be
    built yet -- the dat data's parent is The Dungeons of Doom, whose
    row is built in the same iteration AFTER the branches; the port
    reads the CURRENT world.dungeons, falling back to the base when
    the parent is not there yet)."""
    if 0 <= parent_dnum < len(world.dungeons):
        lmax = world.dungeons[parent_dnum].num_dunlevs
    else:
        lmax = base + max(rand, 0)
    if rand == -1:
        return lmax - base + 1
    if rand:
        if base + rand - 1 > lmax:
            return lmax - base + 1
        return rand
    return 1


def _parent_dlevel_walk(
    world: World, parent_dnum: int, base: int, num: int, start: int
) -> int:
    """C: parent_dlevel's do-while walk (426-434): start at rn2(num),
    then scan forward (wrapping) for a level WITHOUT an existing
    branch end1 / end2 in the parent dungeon; stop when the scan comes
    back to the start.  The scan reads ``svb.branches`` (C 430-433);
    the port reads ``world.branches`` (the records built so far)."""
    i = start
    while True:
        i += 1
        if i >= num:
            i = 0
        clash = False
        for br in world.branches:
            if (br.dnum1 == parent_dnum and br.dlevel1 == base + i) or (
                br.dnum2 == parent_dnum and br.dlevel2 == base + i
            ):
                clash = True
                break
        if not clash or i == start:
            return base + i


def _read_num_dunlevs_noroll(rec: Dict) -> int:
    """The branch helper's read of the branch dungeon's prototype
    number (C's add_branch reads pd->tmpdungeon[], the UNROLLED
    prototype base -- the branch dungeon's own num_dunlevs roll
    happens in the main loop later, with the real draw).  The answer
    is the record's base (the rand only moves the dungeon's DEPTH,
    and the branch's end2 is the entry LEVEL, not the depth)."""
    base = int(rec.get("base", 0))
    return base if base else 1


def _find_proto(protos: List[Optional[TopoLevel]], name: str) -> Optional[TopoLevel]:
    """The named proto of the CURRENT dungeon's prototype list (the
    chainlevel lookup; C reads ``pd->final_lev[chain]`` -- the placed
    s_level -- whose dlevel is 0 "for now" until place_level runs)."""
    for tl in protos:
        if tl is not None and tl.proto == name:
            return tl
    return None


def _dnum_by_name(dungeons_data: List[Dict], name: str) -> int:
    """C: dname_to_dnum's shape over the DATA (the branch helper's
    branch-dungeon lookup; the World-form is _dname_to_dnum)."""
    for i, rec in enumerate(dungeons_data):
        if str(rec["name"]) == name:
            return i
    return -1


def _depth_start_via_branch(world: World, dgn: Dungeon) -> int:
    """C: init_dungeon_set_depth (959-994) -- the depth of the top of
    the dungeon via its branch:

        depth of branch from the parent dungeon
        + -1 or 1 depending on an up or down stair or 0 if portal
        - (entry depth - 1)

    The branch record's end1 lives in the PARENT dungeon (C 969-975:
    the connecting end is the one NOT in this dungeon); the port reads
    the placed branch whose end2 lands in ``dgn``."""
    my_dnum = _dnum_by_name_data(world, dgn.name)
    for br in world.branches:
        if br.dnum2 != my_dnum:
            continue
        # C 969-975: end1 is in the parent (br.dnum1 != my_dnum for
        # every data branch; a self-branch would read end2)
        from_depth = depth(world, DLevel(br.dnum1, br.dlevel1))
        from_up = br.end1_up
        step = 0 if br.btype == "portal" else (-1 if from_up else 1)
        return from_depth + step - (dgn.entry_lev - 1)
    # C: the branch is missing (add_branch's panic) -- the port keeps
    # C's default (the unconnected arm's 1) rather than aborting
    return 1


def _dnum_by_name_data(world: World, name: str) -> int:
    for i, d in enumerate(world.dungeons):
        if d.name == name:
            return i
    return -1


def _place_protos(world: World, protos: List[Optional[TopoLevel]], rng: Any) -> None:
    """C: place_level (665-705) + possible_places (597-626) +
    pick_level (631-643) + add_level (544-563) -- the backtracking
    placement walk over one dungeon's prototypes: for every proto
    (record order), find the possible dlevels (level_range 379-412:
    the base / range / chain rules, the already-placed levels marked
    off), pick one at random (rn2(npossible), the nth TRUE entry),
    recurse; on failure mark the choice off and try the next.  The
    placed protos join ``world.sp_levchn`` (C's add_level)."""
    placed: List[TopoLevel] = []
    if not _place_walk(world, protos, rng, placed, 0):
        # C: init_dungeons 1303-1304's panic("couldn't place levels")
        raise ValueError("init_dungeon: couldn't place levels")
    world.sp_levchn.extend(placed)


def _place_walk(
    world: World,
    protos: List[Optional[TopoLevel]],
    rng: Any,
    placed: List[TopoLevel],
    idx: int,
) -> bool:
    """C: place_level's recursion (665-705)."""
    if idx >= len(protos):
        return True
    lev = protos[idx]
    if lev is None:
        # C 680-682: "No level created for this prototype, goto next."
        return _place_walk(world, protos, rng, placed, idx + 1)
    # C: possible_places (597-626) -- the boolean map of valid dlevels
    map_ = [False] * (MAXLEVEL + 1)
    count, start = _level_range(world, lev, placed)
    for i in range(start, start + count):
        if 1 <= i <= MAXLEVEL:
            map_[i] = True
    # C 618-623: mark off the already-placed levels of THIS dungeon
    for p in placed:
        if map_[p.dlevel]:
            map_[p.dlevel] = False
            count -= 1
    # C: the pick loop (686-699)
    while count > 0:
        lev.dlevel = _pick_level(map_, rng.rn2(count))
        placed.append(lev)
        if _place_walk(world, protos, rng, placed, idx + 1):
            return True
        placed.pop()
        map_[lev.dlevel] = False
        count -= 1
    return False


def _level_range(
    world: World, lev: TopoLevel, placed: List[TopoLevel]
) -> Tuple[int, int]:
    """C: level_range (379-412) -- (count, adjusted_base):

      - chain set: relative to a special level -- base += the chain
        level's dlevel (the port reads the placed protos of the same
        name; the chain arm of _make_branch resolved the same way),
      - base < 0: from the END of the dungeon (base = lmax + base + 1),
      - randc == -1: base to the end of the dungeon,
      - randc: clamped so the run does not exceed the dungeon,
      - randc == 0: one choice.

    C's ``dgn`` argument (the dungeon's num_dunlevs) is read through
    the proto's own dnum (the port's TopoLevel carries it)."""
    lmax = world.dungeons[lev.dnum].num_dunlevs
    base = lev.base_dlevel
    if lev.chain:
        # C 388-393: the chain level's dlevel (the port: the placed
        # proto of the same name in the CURRENT dungeon, else the
        # placeholder 0 -- the placement walk places protos in record
        # order, so a chained proto placed LATER reads 0; the dat
        # data's chains (oracle -> Sokoban / Quest, wizard1 ->
        # wizard2 / wizard3) all name protos placed EARLIER)
        for p in placed:
            if p.proto == lev.chain:
                base += p.dlevel
                break
    elif base < 0:
        # C 396-397: from end of dungeon
        base = lmax + base + 1
    if base < 1 or base > lmax:
        # C 400-401: panic("level_range: base value out of range") --
        # the port raises (a data bug must not pass silently)
        raise ValueError(
            f"level_range: base value out of range ({base} for {lev.proto})"
        )
    randc = lev.rndlevs
    if randc == -1:
        # C 405-406: from base to end of dungeon
        return (lmax - base + 1), base
    if randc:
        # C 408-409: make sure we don't run off the end of the dungeon
        if base + randc - 1 > lmax:
            return (lmax - base + 1), base
        return randc, base
    # C 411: only one choice
    return 1, base


def _pick_level(map_: List[bool], nth: int) -> int:
    """C: pick_level (631-643) -- the nth TRUE entry (C's rn2
    0-based); C panics when the map runs out, the port raises."""
    for i in range(1, MAXLEVEL + 1):
        if map_[i]:
            if not nth:
                return i
            nth -= 1
    raise ValueError("pick_level: ran out of valid levels")


def _fixup_level_locations(world: World) -> None:
    """C: fixup_level_locations (1132-1193) -- resolve the dnum
    constants (quest / sokoban / mines / tower / tutorial) and apply
    the two fixups.

    SKIP: dungeon.c 1143-1171 — needs portal — the level_map resolution's knox branch (the floating Knox entrance's mk_knox_portal reposition, mklev.c 2628-2663 -- the knox level program is a phase-9 gap, the reposition lands with it)

    The two fixups:

      - the x- prefix (C 1147-1152): the quest levels' protos are
        rewritten to <role filecode> + the name's tail ("Hea-strt" ..
        "Wiz-goal") -- the registry stems the 13 quest level programs
        register under.  C walks level_map and calls find_level; the
        port walks the sp_levchn chain it already holds (the same
        records) and rewrites every proto that still carries the "x-"
        prefix;
      - the dummy level's depth_start shift (C 1181-1192): the whole
        reason for the dummy level is to make earth read depth -1
        instead of 0.

    The dnum constants are resolved through dname_to_dnum; the port
    caches them on the World (the -1 default answers False for every
    In_* predicate until the topology is built).
    """
    world.quest_dnum = _dname_to_dnum(world, QUEST_NAME)
    world.sokoban_dnum = _dname_to_dnum(world, SOKOBAN_NAME)
    world.mines_dnum = _dname_to_dnum(world, MINES_NAME)
    world.tower_dnum = _dname_to_dnum(world, TOWER_NAME)
    world.tutorial_dnum = _dname_to_dnum(world, TUTORIAL_NAME)
    # C 1147-1152: the quest protos take the hero role's filecode --
    # "x-strt" -> "Wiz-strt" (gu.urole.filecode + the name's tail)
    filecode = ROLES[world.hero_role].filecode
    for tl in world.sp_levchn:
        if tl.proto.startswith("x-"):
            tl.proto = filecode + tl.proto[1:]
    # C 1182-1192: the dummy surface level's depth_start shift
    dummy = find_level(world, "dummy")
    if dummy is not None:
        i = dummy.dnum
        if dunlevs_in_dungeon(world, DLevel(i, dummy.dlevel)) > (
            1 - world.dungeons[i].depth_start
        ):
            world.dungeons[i].depth_start -= 1


def _dname_to_dnum(world: World, name: str) -> int:
    """C: dname_to_dnum (283-295) -- the dungeon number for a name;
    -1 when the topology does not carry it (C panics; the port's
    predicates read -1 as "not placed" -- the demo worlds have no
    topology at all)."""
    for i, d in enumerate(world.dungeons):
        if d.name == name:
            return i
    return -1


# ------------------------------------------------------------
# The accessors (dungeon.c 1335-1554)
# ------------------------------------------------------------


def dunlev(world: World, lev: DLevel) -> int:
    """C: dunlev (1335-1339) -- the level number WITHIN the dungeon
    (the dlevel field itself)."""
    return lev.dlevel


def dunlevs_in_dungeon(world: World, lev: DLevel) -> int:
    """C: dunlevs_in_dungeon (1342-1346) -- the number of levels of
    the dungeon (num_dunlevs)."""
    return world.dungeons[lev.dnum].num_dunlevs


def deepest_lev_reached(world: World, noquest: bool = False) -> int:
    """C: deepest_lev_reached (1349-1382) -- the deepest depth reached
    in the game (the 'noquest' arm skips the Quest dungeon: from the
    player's point of view the Quest is going back "home", C 1358-
    1366's comment)."""
    ret = 0
    for i, d in enumerate(world.dungeons):
        if noquest and i == world.quest_dnum:
            continue
        if d.dunlev_ureached == 0:
            continue
        tmp = DLevel(i, d.dunlev_ureached)
        if depth(world, tmp) > ret:
            ret = depth(world, tmp)
    return ret


def ledger_no(world: World, lev: DLevel) -> int:
    """C: ledger_no (1386-1390) -- the bookkeeping level number for
    comparisons and save/restore."""
    return lev.dlevel + world.dungeons[lev.dnum].ledger_start


def depth(world: World, lev: DLevel) -> int:
    """C: depth (1441-1445) -- the depth of a level: the dungeon's
    depth_start + the dlevel - 1."""
    return world.dungeons[lev.dnum].depth_start + lev.dlevel - 1


def on_level(a: DLevel, b: DLevel) -> bool:
    """C: on_level (1449-1454) -- are two d_levels the same?"""
    return a.dnum == b.dnum and a.dlevel == b.dlevel


def find_level(world: World, name: str) -> Optional[TopoLevel]:
    """C: find_level (299-307) -- the special level with the given
    proto name (the sp_levchn walk; C's strcmpi -- the port's data is
    all-lowercase, so the exact match is C's answer)."""
    for tl in world.sp_levchn:
        if name == tl.proto:
            return tl
    return None


def is_special(world: World, lev: DLevel) -> Optional[TopoLevel]:
    """C: Is_special (1458-1468) -- the special-level record of a
    placed level, or None."""
    for tl in world.sp_levchn:
        if on_level(lev, DLevel(tl.dnum, tl.dlevel)):
            return tl
    return None


def on_special_proto(world: World, proto: str, dlev: Optional[DLevel] = None) -> bool:
    """C: Lcheck(x, &<level>) (dungeon.h 106-137) -- is the level the one
    the topology placed for the dat level program ``proto``?

    C compares against the d_level globals ``fixup_level_locations``
    (dungeon.c 1143-1146) resolved from level_map's names ("medusa",
    "castle", "baalz", ...); the port answers the same question through
    find_level (the proto's placed d_level).  ``dlev`` is the level to
    test; None is the hero's own (world.uz), which is what C's macros
    read.  A proto that is not placed answers False (the demo worlds
    carry no topology).
    """
    tl = find_level(world, proto)
    if tl is None:
        return False
    if dlev is None:
        dlev = world.uz
    return on_level(dlev, DLevel(tl.dnum, tl.dlevel))


def is_medusa_level(world: World, dlev: Optional[DLevel] = None) -> bool:
    """C: Is_medusa_level (dungeon.h 118) -- the medusa chain's level
    (level_map's "medusa", dungeon.c 721)."""
    return on_special_proto(world, "medusa", dlev)


def is_stronghold(world: World, dlev: Optional[DLevel] = None) -> bool:
    """C: Is_stronghold (dungeon.h 130) -- the castle (level_map's
    "castle", dungeon.c 715)."""
    return on_special_proto(world, "castle", dlev)


def is_baal_level(world: World, dlev: Optional[DLevel] = None) -> bool:
    """C: Is_baal_level (dungeon.h 123) -- Baalzebub's lair (level_map's
    "baalz", dungeon.c 713)."""
    return on_special_proto(world, "baalz", dlev)


def is_branchlev(world: World, lev: DLevel) -> Optional[Branch]:
    """C: Is_branchlev (1474-1484) -- the branch record whose end1 or
    end2 IS this level, or None."""
    for br in world.branches:
        if on_level(lev, DLevel(br.dnum1, br.dlevel1)) or on_level(
            lev, DLevel(br.dnum2, br.dlevel2)
        ):
            return br
    return None


def builds_up(world: World, lev: DLevel) -> bool:
    """C: builds_up (1487-1504) -- does the branch build UP?  A
    multi-level dungeon answers entry_lev == num_dunlevs; a
    single-level dungeon answers its branch's end1_up."""
    dptr = world.dungeons[lev.dnum]
    if dptr.num_dunlevs > 1:
        return dptr.entry_lev == dptr.num_dunlevs
    # C 1496-1503: single-level branch -- find the branch connection
    # that connects this dungeon from a parent and answer end1_up.
    for br in world.branches:
        if on_level(lev, DLevel(br.dnum2, br.dlevel2)):
            return br.end1_up
    # C: impossible("builds_up: can't find branch for dungeon %d") --
    # the port answers False (the unconnected / standalone dungeons)
    return False


def level_difficulty(world: World) -> int:
    """C: level_difficulty (2037-2095) -- the difficulty of the hero's
    current level.

    The port's arms (the endgame / amulet arms are out of scope, named
    at the site):

      - In_endgame: C adds u.ulevel/2 to the sanctum's depth -- the
        endgame planes are phase 10 (out of scope, PLAN-SPLEV §6 row
        13), so the arm is not ported;
      - u.uhave.amulet: C answers deepest_lev_reached(FALSE) -- the
        amulet does not exist yet (the endgame), so the arm is not
        ported;
      - the EAggravate_monster doubling (2091-2093): the ring's
        aggravate flag is not ported yet (the rings wave).

    The ported arm is C's else: ``depth(&u.uz)`` plus the builds_up
    adjustment (2053-2054) -- the extra effort of going down to the
    entrance and then up (C's worked example: Sokoban's entry on
    dungeon level 9, the hero on sokoban level 8 -> 8 + 2*(8-8+1) =
    10).
    """
    res = depth(world, world.uz)
    if builds_up(world, world.uz):
        res += 2 * (world.dungeons[world.uz.dnum].entry_lev - world.uz.dlevel + 1)
    return res


# ------------------------------------------------------------
# The predicates (dungeon.c 1859-1993, dungeon.h 227-236)
# ------------------------------------------------------------


def in_quest(world: World) -> bool:
    """C: In_quest (1859-1863) -- is the hero in The Quest?"""
    return world.uz.dnum == world.quest_dnum


def in_mines(world: World) -> bool:
    """C: In_mines (1866-1870) -- is the hero in The Gnomish Mines?"""
    return world.uz.dnum == world.mines_dnum


def in_sokoban(world: World) -> bool:
    """C: In_sokoban (dungeon.h 236: ``u.uz.dnum == sokoban_dnum``) --
    is the hero in Sokoban?"""
    return world.uz.dnum == world.sokoban_dnum


def in_hell(world: World) -> bool:
    """C: In_hell (1952-1956) -- is the hero in Gehennom?"""
    return world.uz.dnum == _dname_to_dnum(world, HELL_NAME)


def invocation_lev(world: World, dlev: Optional[DLevel] = None) -> bool:
    """C: Invocation_lev (dungeon.c 2027-2032) -- is the level the
    invocation level (Gehennom's second-to-last level, where the
    vibrating square is)?

    C: ``In_hell(lev) && lev->dlevel == dungeons[lev->dnum].num_dunlevs
    - 1``.  Read by ``u.invocation_level`` (nhlua.c 2018-2019) -- the
    hellfill filler's vibrating-square arm (core/levels/hellfill.py) --
    and by core.mkmaze.makemaz, which asks about the level it is
    BUILDING (C passes the d_level; the hero may still stand on another
    level).  ``dlev`` is that C argument; None is the hero's own level
    (world.uz)."""
    if dlev is None:
        dlev = world.uz
    if dlev.dnum != _dname_to_dnum(world, HELL_NAME):
        return False
    return dlev.dlevel == world.dungeons[dlev.dnum].num_dunlevs - 1


def in_endgame(world: World) -> bool:
    """C: In_endgame (dungeon.h 227-231) -- is the hero on one of the
    Elemental Planes (the astral / water / fire / air / earth levels)?"""
    return world.uz.dnum == _dname_to_dnum(world, PLANES_NAME)


def in_v_tower(world: World) -> bool:
    """C: In_V_tower (1917-1921) -- is the hero in Vlad's Tower?"""
    return world.uz.dnum == world.tower_dnum


def on_w_tower_level(world: World) -> bool:
    """C: On_W_tower_level (1924-1930) -- is the hero on the Wizard of
    Yendor's tower levels (the wizard1..3 + fakewiz1..2 protos)?  The
    port answers through the placed protos (is_special)."""
    tl = is_special(world, world.uz)
    if tl is None:
        return False
    return tl.proto in ("wizard1", "wizard2", "wizard3", "fakewiz1", "fakewiz2")


def in_w_tower(world: World) -> bool:
    """C: In_W_tower (1933-1949) -- is the hero inside the Wizard of
    Yendor's tower?  C's test is the fakewiz1 / fakewiz2 levels' dnum
    (the tower's own levels are the wizard1..3 chain); the port
    answers through the placed protos."""
    tl = is_special(world, world.uz)
    if tl is None:
        return False
    return tl.proto in ("wizard1", "wizard2", "wizard3")


def in_tutorial(world: World) -> bool:
    """C: the tutorial's dnum test (fixup_level_locations'
    tutorial_dnum, 1179)."""
    return world.uz.dnum == world.tutorial_dnum


def is_knox(world: World, dlev: Optional[DLevel] = None) -> bool:
    """C: Is_knox (dungeon.h 135) = Lcheck(x, &knox_level) -- is the level
    the one the topology placed for the ``knox`` level program (Fort
    Ludios)?

    ``knox_level`` is the placed proto; the port answers through
    on_special_proto (the is_medusa_level / is_stronghold shape).  A
    world without a topology (the demo cave) answers False."""
    return on_special_proto(world, "knox", dlev)


def single_level_branch(world: World, lev: Optional[DLevel] = None) -> bool:
    """C: single_level_branch (dungeon.c 1978-1985) -- is ``lev`` the only
    level in its branch?  C's own TODO: it assumes Fort Ludios is the only
    such branch, so the answer is Is_knox(lev) and nothing else."""
    return is_knox(world, lev)


def endgamelevelname(indx: int) -> str:
    """C: endgamelevelname (dungeon.c 3421-3448) -- the name of an endgame
    level: -5 is the Astral Plane, -1..-4 the four Elemental Planes (the
    printed order is Earth / Air / Fire / Water for -1..-4), and anything
    else C's own ``unknown plane #%d``."""
    if indx == -5:
        return "Astral Plane"
    planename = {-4: "Water", -3: "Fire", -2: "Air", -1: "Earth"}.get(indx)
    if planename is not None:
        return f"Plane of {planename}"
    return f"unknown plane #{indx}"


def dungeon_branch(world: World, br: Branch) -> DLevel:
    """C: dungeon_branch (1880-1897) -- the branch's end2 (the branch
    dungeon's entry level)."""
    return DLevel(br.dnum2, br.dlevel2)


def at_dgn_entrance(world: World, dnum: int) -> bool:
    """C: at_dgn_entrance (1907-1914) -- is the hero at the entrance
    of dungeon ``dnum`` (its entry level)?"""
    if dnum < 0 or dnum >= len(world.dungeons):
        return False
    return world.uz.dnum == dnum and world.uz.dlevel == world.dungeons[dnum].entry_lev


__all__ = [
    "BR_STAIR",
    "BR_NO_END1",
    "BR_NO_END2",
    "BR_PORTAL",
    "branch_codes",
    "QUEST_NAME",
    "SOKOBAN_NAME",
    "MINES_NAME",
    "TOWER_NAME",
    "TUTORIAL_NAME",
    "HELL_NAME",
    "PLANES_NAME",
    "init_dungeons",
    "dunlev",
    "dunlevs_in_dungeon",
    "deepest_lev_reached",
    "ledger_no",
    "depth",
    "on_level",
    "find_level",
    "is_special",
    "on_special_proto",
    "is_medusa_level",
    "is_stronghold",
    "is_baal_level",
    "is_branchlev",
    "builds_up",
    "level_difficulty",
    "in_quest",
    "in_mines",
    "in_sokoban",
    "in_hell",
    "invocation_lev",
    "in_endgame",
    "in_v_tower",
    "on_w_tower_level",
    "in_w_tower",
    "in_tutorial",
    "is_knox",
    "single_level_branch",
    "endgamelevelname",
    "dungeon_branch",
    "at_dgn_entrance",
]
