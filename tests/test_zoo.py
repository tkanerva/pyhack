"""Tests for the zoo family (core.mkroom.fill_zoo and the pickers,
core.mkroom.fill_special_room) -- PLAN-SPECIAL-ROOMS.md phase 2.

What must hold: each zoo room type is stocked in C's shape -- one
monster per stocked square (the court's monarch is placed BEFORE the
counting loop, and makemon() without MM_ADJACENTOK refuses an
occupied square, so that square gains nothing from the loop), the
court's THRONE + a hostile asleep monarch with a mace + the royal
coffers, the ZOO / LEPREHALL gold within the per-square budget
(goldlim = 500 * depth; per square i = sq(dist2(...)) to the door,
i = 5 * depth once i >= goldlim, mkgold(rn1(i, 10)), goldlim -= i;
rn1(i, 10) is rn2(i) + 10 in this tree, so a pile is in [10, i+9]),
the morgue's corpses / chests / graves, the beehive's one queen at
the centre, the anthole's single species, the barracks' squad, the
cockatrice nest's statues and their loot, every monster asleep, the
C level flags set (the C switch has no case for the anthole /
cocknest / leprehall), and the room's floor stays walkable.
"""

from typing import Tuple

from core import mkroom
from core.hacklib import dist2
from core.mklev import add_door, add_room, blank_map, topologize
from core.mkobj import mksobj_at
from core.monst import (
    PM_CAPTAIN,
    PM_FIRE_ANT,
    PM_GIANT_ANT,
    PM_LIEUTENANT,
    PM_SERGEANT,
    PM_SOLDIER,
    PM_SOLDIER_ANT,
)
from core.monst_defs import (
    G_GONE,
    S_CENTAUR,
    S_DRAGON,
    S_GIANT,
    S_GNOME,
    S_GHOST,
    S_HUMANOID,
    S_KOBOLD,
    S_ORC,
    S_TROLL,
    S_WRAITH,
    S_ZOMBIE,
)
from core.objects import O, ObjClass
from core.rnd import Rng
from core.types import (
    NO_MM_FLAGS,
    DoorMask,
    FILL_NORMAL,
    Map,
    Room,
    RoomType,
    TerrainType,
    Tile,
    World,
    space_pos,
)
from conftest import assert_item_locations, make_hero

W, H = 40, 20
LX, LY, HX, HY = 5, 4, 14, 10  # a 10x7 floor: 70 squares
STOCKED = 60  # 70 minus the row under the top-wall door
CENTER = (10, 7)  # the beehive queen square (the room centre)
UNDEAD = (S_GHOST, S_WRAITH, S_ZOMBIE)  # morguemon's depth-5 ladder


def _rng(seed: int = 1) -> Rng:
    return Rng(b"zoo-test:%d" % seed)


def _room_map(door: bool = True) -> Tuple[Map, Room]:
    """A single lit 10x7 room (floor 5..14 by 4..10) with one door on
    the top wall (the shape the other room tests use).  The door tile
    keeps the stamped roomno / edge / lit of the wall it replaces."""
    m = blank_map(W, H)
    room = add_room(m, LX, LY, HX, HY, True, RoomType.OROOM, False)
    topologize(m, room)
    if door:
        wall = m.tiles[LY - 1][LX]
        m.tiles[LY - 1][LX] = Tile(
            typ=TerrainType.DOOR,
            door_mask=DoorMask.CLOSED,
            roomno=wall.roomno,
            edge=wall.edge,
            lit=wall.lit,
        )
        add_door(m, LX, LY - 1, room)
    return m, room


def _world(m: Map, lev: int, birth: int = 0) -> World:
    w = World(map=m)
    w.lev = lev
    w.birth = birth
    w.actors["player"] = make_hero(pos=(1, 1))
    return w


def _claim_and_fill(
    m: Map, room: Room, rtype: RoomType, lev: int, seed: int = 1
) -> World:
    """mkzoo (C's claim: rtype + needfill) and then the end-of-level
    fill_special_room (C: the "Fill all special rooms now" loop)."""
    w = _world(m, lev)
    assert mkroom.mkzoo(m, [], _rng(seed), rtype) is room
    mkroom.fill_special_room(w, _rng(seed), m, [], room, lev)
    return w


def _monsters(w: World, lev: int):
    """The level's monsters standing in the room."""
    return [
        a
        for a in w.actors.values()
        if not a.is_hero
        and a.lev == lev
        and a.pos is not None
        and LX <= a.pos[0] <= HX
        and LY <= a.pos[1] <= HY
    ]


def _items(w: World, lev: int):
    return [it for it in w.items.values() if it.lev == lev]


def _floor_items(w: World, lev: int):
    """The items LYING ON the level (not the ones the room's monsters
    carry -- since PLAN-MAKEMON phase E an armed monster's kit is in
    World.items too, with the monster's level)."""
    return [it for it in w.items.values() if it.lev == lev and it.pos is not None]


def _door_skip(room: Room, sh, sx: int, sy: int) -> bool:
    """C's door-adjacent continue (mkroom.c 332-339): the whole wall
    row / column just inside the room's first door is left unstocked.
    Kept apart from _stocked_square because it is also what decides
    whether the court's pre-placed monarch sits on a stocked square."""
    return bool(
        room.doorct
        and sh is not None
        and (
            (sx == room.lx and sh[0] == sx - 1)
            or (sx == room.hx and sh[0] == sx + 1)
            or (sy == room.ly and sh[1] == sy - 1)
            or (sy == room.hy and sh[1] == sy + 1)
        )
    )


def _stocked_square(m: Map, room: Room, sh, sx: int, sy: int) -> bool:
    """The rectangular-room skip of fill_zoo (C: the !SPACE_POS or
    door-adjacent continue)."""
    if not space_pos(m.tile_at((sx, sy)).typ):
        return False
    return not _door_skip(room, sh, sx, sy)


def _gold_budget(m: Map, room: Room, sh, ld: int):
    """Replay C's ZOO / LEPREHALL budget (mkroom.c fill_zoo) in C's
    square order: per square i = the squared dist2 to the door
    (i = the budget when the room has no door); when i >= goldlim the
    square takes the flat 5 * depth; goldlim -= i.  Returns the i used
    per square (the per-square gold is rn1(i, 10), i.e. in
    [10, i + 9])."""
    budget = 500 * ld
    caps = {}
    for sx in range(room.lx, room.hx + 1):
        for sy in range(room.ly, room.hy + 1):
            if not _stocked_square(m, room, sh, sx, sy):
                continue
            if room.doorct and sh is not None:
                i = dist2((sx, sy), sh) ** 2
            else:
                i = budget
            if i >= budget:
                i = 5 * ld
            budget -= i
            caps[(sx, sy)] = i
    return caps


# ------------------------------------------------------------
# COURT (C: mkroom.c fill_zoo case COURT + mk_zoo_thronemon)
# ------------------------------------------------------------


def test_court_monarch_sits_asleep_on_the_throne_with_a_mace():
    """PLAN-SPECIAL-ROOMS.md phase 2: one THRONE, written at the
    monarch's square AFTER the stocking loop (mkroom.c 420-433), the
    depth's ruler, asleep and hostile, carrying the mace
    ("Give him a sceptre to pound in judgment", 264-272).  At depth 5
    `i = rnd(level_difficulty())` is 1..5, so only the gnome ruler
    (i <= 2) and the dwarf ruler (i <= 5) are reachable -- the elven
    monarch needs i > 5 and the ogre tyrant i > 9."""
    m, room = _room_map()
    w = _claim_and_fill(m, room, RoomType.COURT, 5)
    thrones = [
        (x, y)
        for y in range(H)
        for x in range(W)
        if m.tile_at((x, y)).typ == TerrainType.THRONE
    ]
    assert len(thrones) == 1
    tx, ty = thrones[0]
    # somexyspace() answers any free ROOM square of the rectangle -- it
    # may be in the row under the door that the stocking loop skips
    # (mkroom.c 332-339), so only the rectangle is guaranteed.
    assert LX <= tx <= HX and LY <= ty <= HY
    king = w.monster_at_lev(5, (tx, ty))
    assert king is not None
    assert king.mdata is not None
    assert king.mdata.pmnames[2] in ("gnome ruler", "dwarf ruler")
    assert king.sleeping == 1
    assert not king.mpeaceful
    maces = [it for it in king.inventory if it.otyp == int(O.MACE)]
    assert len(maces) == 1
    assert m.flags.has_court
    assert_item_locations(w)


def test_court_stocks_one_asleep_hostile_monster_per_square():
    """C: courtmon() per square, MM_ASLEEP | MM_NOGRP, and a peaceful
    answer is turned hostile (mpeaceful = 0 + set_malign)."""
    m, room = _room_map()
    w = _claim_and_fill(m, room, RoomType.COURT, 5)
    mons = _monsters(w, 5)
    # The monarch is placed first (mk_zoo_thronemon, 296-303) and the
    # loop's own makemon() at that square returns 0 ("Does monster
    # already exist at the position?", makemon.c 1193-1200, and
    # MM_ASLEEP | MM_NOGRP carries no MM_ADJACENTOK).  So the count is
    # the 60 stocked squares plus the monarch when somexyspace() landed
    # it outside them (the door-adjacent row).
    thrones = [
        (x, y)
        for y in range(H)
        for x in range(W)
        if m.tile_at((x, y)).typ == TerrainType.THRONE
    ]
    assert len(thrones) == 1
    skipped = _door_skip(room, room.doors[0], thrones[0][0], thrones[0][1])
    assert len(mons) == STOCKED + (1 if skipped else 0)
    assert all(mn.sleeping == 1 for mn in mons)
    assert all(not mn.mpeaceful for mn in mons)
    assert all(mn.mdata is not None for mn in mons)


def test_court_gets_the_royal_coffers():
    """C: a chest with spe = 2 ("so it can be found later") carrying
    rn1(50 * depth, 10) gold, on a free square in the room (mkroom.c
    421-433).  The chest itself is mksobj_at(..., init=TRUE), so it may
    already hold the random box loot -- and since a box's loot may
    itself be a coin pile (boxiprobs[]' COIN_CLASS row, mkobj.c 48-56),
    the royal gold MERGES into it rather than being appended:
    add_to_container is the merge point (mkobj.c 2700-2703)."""
    m, room = _room_map()
    w = _claim_and_fill(m, room, RoomType.COURT, 5)
    chests = [
        it
        for it in _floor_items(w, 5)
        if it.otyp == int(O.CHEST) and LX <= it.pos[0] <= HX and LY <= it.pos[1] <= HY
    ]
    assert len(chests) == 1
    chest = chests[0]
    assert chest.spe == 2
    coins = [
        w.items[child_id]
        for child_id in chest.contents
        if w.items[child_id].otyp == int(O.GOLD_PIECE)
    ]
    assert len(coins) == 1  # the royal gold, merged with any box coins
    # rn1(50 * 5, 10) is rn2(250) + 10, i.e. 10..259 -- but a merged
    # pile can also carry the chest's OWN coin row (quan = rnd(ld + 2) *
    # rnd(75) = up to 7 * 75 here, mkobj.c 360-363), so 259 is only the
    # bound when the box loot had no coins.
    assert 10 <= coins[0].quan <= 259 + 7 * 75
    assert_item_locations(w)


# ------------------------------------------------------------
# ZOO / LEPREHALL (C: the gold budget)
# ------------------------------------------------------------


def test_zoo_gold_stays_within_the_per_square_budget():
    """The fiddly part (the plan): goldlim = 500 * depth; per square
    i = the squared dist2 to the door, i = 5 * depth once i >=
    goldlim, mkgold(rn1(i, 10)), goldlim -= i.  Replayed in C's
    square order, every pile is within [10, i + 9] of its square's
    i -- and the ZOO picker is C's NULL, so every square also carries
    the anymon-path monster."""
    m, room = _room_map()
    ld = 5
    w = _claim_and_fill(m, room, RoomType.ZOO, ld)
    caps = _gold_budget(m, room, room.doors[0], ld)
    assert len(caps) == STOCKED
    gold = {it.pos: it for it in _floor_items(w, ld) if it.otyp == int(O.GOLD_PIECE)}
    assert len(gold) == STOCKED  # one pile per stocked square
    for pos, cap in caps.items():
        assert 10 <= gold[pos].quan <= cap + 9
    mons = _monsters(w, ld)
    assert len(mons) == STOCKED
    assert all(mn.sleeping == 1 for mn in mons)
    assert m.flags.has_zoo
    assert_item_locations(w)


def test_zoo_without_a_door_takes_the_flat_budget_per_square():
    """C: a doorless room takes i = goldlim per square, which is >=
    goldlim, so every square gets the flat rn1(5 * depth, 10) and the
    whole floor (70 squares -- there is no door row to skip) is
    stocked.  The claim is written by hand: pick_room() would only
    take a doorless room 1 in 5."""
    m, room = _room_map(door=False)
    ld = 5
    w = _world(m, ld)
    room.rtype = RoomType.ZOO
    room.needfill = FILL_NORMAL
    mkroom.fill_special_room(w, _rng(), m, [], room, ld)
    gold = [it for it in _floor_items(w, ld) if it.otyp == int(O.GOLD_PIECE)]
    assert len(gold) == 70
    assert all(10 <= it.quan <= 5 * ld + 9 for it in gold)
    assert m.flags.has_zoo
    assert_item_locations(w)


def test_leprehall_gets_leprechauns_and_the_zoo_gold():
    m, room = _room_map()
    ld = 5
    w = _claim_and_fill(m, room, RoomType.LEPREHALL, ld)
    mons = _monsters(w, ld)
    assert len(mons) == STOCKED
    assert all(mn.mdata is not None for mn in mons)
    assert all(mn.mdata.pmnames[2] == "leprechaun" for mn in mons)
    caps = _gold_budget(m, room, room.doors[0], ld)
    gold = {it.pos: it for it in _floor_items(w, ld) if it.otyp == int(O.GOLD_PIECE)}
    assert len(gold) == STOCKED
    for pos, cap in caps.items():
        assert 10 <= gold[pos].quan <= cap + 9
    assert all(mn.sleeping == 1 for mn in mons)
    # LEPREHALL shares ZOO's gold budget but has no case in either flag
    # switch (mkroom.c 420-451, sp_lev.c 2779-2804).
    assert not m.flags.has_zoo
    assert_item_locations(w)


# ------------------------------------------------------------
# MORGUE (C: fill_zoo case MORGUE + morguemon)
# ------------------------------------------------------------


def test_morgue_gets_corpses_chests_graves_and_undead():
    """PLAN-SPECIAL-ROOMS.md phase 2: the per-square rolls -- a corpse
    1 in 5, a chest or large box 1 in 10 ("lots of treasure buried
    with dead"), a grave 1 in 5 (the GRAVE terrain through
    make_grave) -- and one undead per square (at depth 5 the
    morguemon ladder is ghost / wraith / zombie; the demon and the
    vampire rungs need hd > 10 / > 8).

    The corpse / chest assertions span three seeds: each square has its
    own 1-in-10 roll, and an undead's kit (PLAN-MAKEMON phase E) draws
    from the same stream, so a single seed's pile is a coin flip on the
    chest.  What must hold on *every* seed is the undead population and
    the graves; what must hold over three is that the treasure rolls fire
    at all.
    """
    chest_seen = corpse_seen = False
    for seed in (1, 2, 3):
        m, room = _room_map()
        w = _claim_and_fill(m, room, RoomType.MORGUE, 5, seed=seed)
        mons = _monsters(w, 5)
        assert len(mons) == STOCKED
        assert all(mn.sleeping == 1 for mn in mons)
        assert all(mn.mdata is not None for mn in mons)
        assert all(mn.mdata.mlet in UNDEAD for mn in mons)
        items = _floor_items(w, 5)
        corpse_seen = corpse_seen or any(it.otyp == int(O.CORPSE) for it in items)
        chest_seen = chest_seen or any(
            it.otyp in (int(O.CHEST), int(O.LARGE_BOX)) for it in items
        )
        graves = sum(
            1
            for y in range(H)
            for x in range(W)
            if m.tile_at((x, y)).typ == TerrainType.GRAVE
        )
        assert graves > 0
        assert m.flags.has_morgue
        assert_item_locations(w)
    assert corpse_seen, "1 square in 5 buries a corpse"
    assert chest_seen, "1 square in 10 buries a chest"


# ------------------------------------------------------------
# BEEHIVE (C: fill_zoo case BEEHIVE)
# ------------------------------------------------------------


def test_beehive_has_exactly_one_queen_at_the_centre():
    """C: the queen square is the room's centre (tx = lx +
    (hx - lx + 1) / 2, ty = ly + (hy - ly + 1) / 2, mkroom.c 305-316), a
    killer bee on every other stocked square, royal jelly 1 in 3 on the
    FLOOR (mksobj_at(LUMP_OF_ROYAL_JELLY, sx, sy, TRUE, FALSE), 392-396
    -- a carried jelly would be a kit item, not this roll)."""
    m, room = _room_map()
    w = _claim_and_fill(m, room, RoomType.BEEHIVE, 5)
    mons = _monsters(w, 5)
    assert len(mons) == STOCKED
    assert all(mn.sleeping == 1 for mn in mons)
    queen = w.monster_at_lev(5, CENTER)
    assert queen is not None
    assert queen.mdata is not None
    assert queen.mdata.pmnames[2] == "queen bee"
    killers = [mn for mn in mons if mn is not queen]
    assert all(mn.mdata is not None for mn in killers)
    assert all(mn.mdata.pmnames[2] == "killer bee" for mn in killers)
    assert any(it.otyp == int(O.LUMP_OF_ROYAL_JELLY) for it in _floor_items(w, 5))
    assert m.flags.has_beehive
    assert_item_locations(w)


# ------------------------------------------------------------
# ANTHOLE (C: fill_zoo case ANTHOLE + antholemon)
# ------------------------------------------------------------


def test_anthole_is_single_species_with_food():
    """PLAN-SPECIAL-ROOMS.md phase 2: the ant species is the level's
    (antholemon: indx = ubirthday % 3 + depth, then (indx + trycnt) % 3
    switches 0 -> soldier ant, 1 -> fire ant, default -> giant ant,
    mkroom.c 501-527; draw-free, so the per-square calls agree), food 1
    in 3 on the FLOOR (mkobj_at(FOOD_CLASS, ...), 414-417), and C sets
    no level flag for the anthole (the flag switch has no case)."""
    m, room = _room_map()
    w = _claim_and_fill(m, room, RoomType.ANTHOLE, 5)
    mons = _monsters(w, 5)
    assert len(mons) == STOCKED
    # birth 0, depth 5: (0 + 5) % 3 == 2 -- the giant ant
    assert all(mn.mdata is not None for mn in mons)
    assert all(mn.mdata.pmnames[2] == "giant ant" for mn in mons)
    assert all(mn.sleeping == 1 for mn in mons)
    assert any(it.oclass == int(ObjClass.FOOD) for it in _floor_items(w, 5))
    assert not m.flags.has_zoo
    assert_item_locations(w)


def test_antholemon_rotates_past_genocided_species():
    """C: the chosen species rotates (up to the other two) when
    genocided or extinct; all three gone answers None (C: NULL)."""
    m = blank_map(W, H)
    w = _world(m, 5)
    assert mkroom.antholemon(w).pmnames[2] == "giant ant"  # (0 + 5) % 3
    w.mon_state.mvitals[PM_GIANT_ANT].mvflags |= G_GONE
    assert mkroom.antholemon(w).pmnames[2] == "soldier ant"  # (5+1) % 3
    w.mon_state.mvitals[PM_SOLDIER_ANT].mvflags |= G_GONE
    assert mkroom.antholemon(w).pmnames[2] == "fire ant"  # (5+2) % 3
    w.mon_state.mvitals[PM_FIRE_ANT].mvflags |= G_GONE
    assert mkroom.antholemon(w) is None


# ------------------------------------------------------------
# BARRACKS / COCKNEST (C: fill_zoo case BARRACKS / COCKNEST)
# ------------------------------------------------------------


def test_barracks_gets_the_squad_and_the_payroll():
    """C: squadmon() per square over the squadprob[] table (soldier
    80 / sergeant 15 / lieutenant 4 / captain 1, mkroom.c 817-846) --
    but the draw is sel_prob = rnd(80 + level_difficulty()) and the pick
    is the first cumulative cpro > sel_prob, so at depth 5 (sel_prob
    1..85) only the soldier (cpro 80) and the sergeant (cpro 95) are
    reachable -- plus a chest or large box 1 in 20 on the FLOOR ("the
    payroll and some loot", 397-401), flags.has_barracks."""
    m, room = _room_map()
    w = _claim_and_fill(m, room, RoomType.BARRACKS, 5)
    mons = _monsters(w, 5)
    assert len(mons) == STOCKED
    assert all(mn.mdata is not None for mn in mons)
    assert all(mn.mdata.pmnames[2] in ("soldier", "sergeant") for mn in mons)
    assert all(mn.sleeping == 1 for mn in mons)
    assert any(it.otyp in (int(O.CHEST), int(O.LARGE_BOX)) for it in _floor_items(w, 5))
    assert m.flags.has_barracks
    assert_item_locations(w)


def test_cocknest_gets_statues_with_loot():
    """C: a cockatrice per square; a statue 1 in 3 on the FLOOR, each
    stuffed with rn2(5) random objects (mk_tt_object + mkobj
    RANDOM_CLASS through add_to_container, which MERGES, plus the owt
    recount, mkroom.c 402-413), and no level flag at all."""
    m, room = _room_map()
    w = _claim_and_fill(m, room, RoomType.COCKNEST, 5)
    mons = _monsters(w, 5)
    assert len(mons) == STOCKED
    assert all(mn.mdata is not None for mn in mons)
    assert all(mn.mdata.pmnames[2] == "cockatrice" for mn in mons)
    statues = [it for it in _floor_items(w, 5) if it.otyp == int(O.STATUE)]
    assert statues
    assert any(it.contents for it in statues)  # at least one is stuffed
    assert all(mn.sleeping == 1 for mn in mons)
    # C's fill_zoo flag switch (mkroom.c 420-451) and fill_special_room's
    # (sp_lev.c 2779-2804) have no COCKNEST case.
    assert not (
        m.flags.has_zoo
        or m.flags.has_court
        or m.flags.has_morgue
        or m.flags.has_beehive
        or m.flags.has_barracks
        or m.flags.has_vault
    )
    assert_item_locations(w)


# ------------------------------------------------------------
# fill_special_room (C: sp_lev.c 2732 -- the dispatcher)
# ------------------------------------------------------------


def test_fill_special_room_refuses_ordinary_and_unclaimed_rooms():
    """C: OROOM / THEMEROOM and needfill == FILL_NONE return before
    the stocking AND before the flag switch (no monsters, no flags,
    sp_lev.c 2746-2748).  (C's third value, FILL_LVFLAGS = 2, skips
    the stocking but STILL runs the flag switch -- mkroom.h 94-101,
    sp_lev.c 2750-2804; core.types carries only FILL_NONE /
    FILL_NORMAL, so that arm has no port spelling.)"""
    m, room = _room_map()
    w = _world(m, 5)
    mkroom.fill_special_room(w, _rng(), m, [], room, 5)  # the OROOM
    assert not _monsters(w, 5)
    assert not m.flags.has_zoo
    room.rtype = RoomType.ZOO  # claimed, but needfill stays FILL_NONE
    mkroom.fill_special_room(w, _rng(), m, [], room, 5)
    assert not _monsters(w, 5)
    assert not m.flags.has_zoo


def test_vault_gets_gold_per_square_and_the_flag():
    """C: the VAULT branch -- every square of the room gets
    rn1(|lev| * 100, 51) gold (no monsters, no terrain change),
    flags.has_vault.  The branch makes the vault room type useful
    before vault.c's create_vault lands (the plan's phase 5)."""
    m, room = _room_map()
    lev = 3
    w = _world(m, lev)
    room.rtype = RoomType.VAULT
    room.needfill = FILL_NORMAL
    mkroom.fill_special_room(w, _rng(), m, [], room, lev)
    gold = [it for it in _items(w, lev) if it.otyp == int(O.GOLD_PIECE)]
    assert len(gold) == 70  # the whole floor rectangle, one pile each
    assert all(51 <= it.quan <= abs(lev) * 100 + 50 for it in gold)
    assert not _monsters(w, lev)
    assert m.flags.has_vault
    assert_item_locations(w)


# ------------------------------------------------------------
# mkundead (C: mkroom.c 455 -- the signature S32 got wrong)
# ------------------------------------------------------------


def test_mkundead_raises_a_swarm_and_sets_the_graveyard():
    """C: (level_difficulty() + 1) / 10 + rnd(5) undead (1..5 at
    depth 5), each a morguemon() on an enexto() square, and the
    level's graveyard flag ("reduced chance for undead corpse")."""
    m, room = _room_map()
    w = _world(m, 5)
    mkroom.mkundead(w, _rng(), m, 5, CENTER, False, NO_MM_FLAGS)
    mons = _monsters(w, 5)
    assert 1 <= len(mons) <= 5
    for mn in mons:
        assert mn.mdata is not None
        assert mn.mdata.mlet in UNDEAD
        # an enexto square: a king-move neighbour of the raise point
        assert max(abs(mn.pos[0] - CENTER[0]), abs(mn.pos[1] - CENTER[1])) == 1
    assert m.flags.graveyard
    assert_item_locations(w)


def test_mkundead_with_revive_skips_a_corpsed_square():
    """PORT MODEL of the revive() half.  C's per-attempt guard is
    `!revive_corpses || !(otmp = sobj_at(CORPSE, cc.x, cc.y)) ||
    !revive(otmp, FALSE)` (mkroom.c 466-473), and revive() CONSUMES
    the corpse and puts a monster of its corpsenm on the square
    (zap.c 1011-1035), so C ends with undead present either way -- only
    the maker differs (revive(), not makemon()).  The port stops at
    "counts as revived" and spawns nothing, so a corpse on every
    neighbour square leaves the level with no new undead.

    What is C either way: the graveyard flag is set after the loop,
    unconditionally (mkroom.c 474), and enexto() never answers <mm>
    itself (it tries that square only under GP_ALLOW_XY, which
    NO_MM_FLAGS lacks, teleport.c 242-275), so every candidate is one
    of the eight neighbours."""
    m, room = _room_map()
    w = _world(m, 5)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx or dy:
                mksobj_at(
                    w,
                    _rng(),
                    int(O.CORPSE),
                    (CENTER[0] + dx, CENTER[1] + dy),
                    5,
                )
    mkroom.mkundead(w, _rng(), m, 5, CENTER, True, NO_MM_FLAGS)
    assert not _monsters(w, 5)
    assert m.flags.graveyard
    assert_item_locations(w)


# ------------------------------------------------------------
# the pickers (C: mkroom.c)
# ------------------------------------------------------------


def test_courtmon_ladder_tracks_depth():
    """C: i = rn2(60) + rn2(3 * depth), then a ladder of `i >`
    thresholds that answer mkclass(S_DRAGON/GIANT/TROLL/CENTAUR/ORC),
    the fixed PM_BUGBEAR / PM_HOBGOBLIN rows, or mkclass(S_GNOME /
    S_KOBOLD) (mkroom.c 792-815).  At depth 5 i is 0..73, so the
    centaur (76+), troll (86+), giant (96+) and dragon (101+) rungs
    are out of i's reach and the answers are mkclass(S_ORC) (61+),
    PM_BUGBEAR (46..60), PM_HOBGOBLIN (31..45), mkclass(S_GNOME)
    (16..30) and mkclass(S_KOBOLD) (0..15).  Four mlets come out of
    that, because this tree's hobgoblin row is S_ORC (monsters.h 734)
    and the bugbear's is S_HUMANOID (494).  At depth 24 i is 0..130,
    so every rung is live and the dragon rung (about 1 draw in 9) does
    come out.

    mkclass() can answer NULL when a class has no genocidable member
    left; C's court then goes through `makemon(NULL, ...)` = a random
    anymon (makemon.c 1212-1230), and the port models that as a None
    answer -- hence the None guard below.  That is a PORT MODEL: C's
    mkclass() has no lower difficulty bound (only maxmlev = depth / 2
    for the montoostrong break, makemon.c 1944-1947), so a low rung
    never answers NULL just for being weak."""
    w5 = _world(blank_map(W, H), 5)
    seen5 = set()
    for s in range(300):
        pm = mkroom.courtmon(w5, _rng(s))
        assert pm is not None
        seen5.add(pm.mlet)
    assert seen5 == {S_ORC, S_HUMANOID, S_GNOME, S_KOBOLD}
    w24 = _world(blank_map(W, H), 24)
    seen24 = set()
    for s in range(400):
        pm = mkroom.courtmon(w24, _rng(s))
        if pm is not None:
            seen24.add(pm.mlet)
    assert S_DRAGON in seen24
    assert seen24 <= {
        S_DRAGON,
        S_GIANT,
        S_TROLL,
        S_CENTAUR,
        S_ORC,
        S_HUMANOID,
        S_GNOME,
        S_KOBOLD,
    }


def test_squadmon_answers_the_squad_and_none_when_gone():
    """C: the walk over squadprob[] (the cumulative cpro > sel_prob
    test, sel_prob = rnd(80 + depth)), and the G_GONE test answers
    NULL (mkroom.c 826-847).  At depth 5 the draw is rnd(85), so only
    soldier / sergeant are reachable; with all four squad types
    genocided, NULL is the only answer."""
    m = blank_map(W, H)
    w = _world(m, 5)
    names = set()
    for s in range(100):
        pm = mkroom.squadmon(w, _rng(s))
        assert pm is not None
        names.add(pm.pmnames[2])
    assert names <= {"soldier", "sergeant"}
    for mndx in (PM_SOLDIER, PM_SERGEANT, PM_LIEUTENANT, PM_CAPTAIN):
        w.mon_state.mvitals[mndx].mvflags |= G_GONE
    for s in range(50):
        assert mkroom.squadmon(w, _rng(s)) is None


# ------------------------------------------------------------
# the structural one (the plan)
# ------------------------------------------------------------


def test_the_room_stays_walkable_after_the_fill():
    """PLAN-SPECIAL-ROOMS.md phase 2: the fill adds monsters and
    objects (and the court's THRONE, the morgue's GRAVE) but the
    room's floor stays walkable terrain and the door stays a door."""
    for rtype in (RoomType.ZOO, RoomType.COURT, RoomType.MORGUE):
        m, room = _room_map()
        _claim_and_fill(m, room, rtype, 5)
        for sx in range(LX, HX + 1):
            for sy in range(LY, HY + 1):
                typ = m.tile_at((sx, sy)).typ
                assert typ in (
                    TerrainType.ROOM,
                    TerrainType.THRONE,
                    TerrainType.GRAVE,
                ), (rtype, sx, sy, typ)
        assert m.tile_at((LX, LY - 1)).typ == TerrainType.DOOR
