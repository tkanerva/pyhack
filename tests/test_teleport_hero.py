"""Tests for the hero teleport half (Wave 204): core.teleport's
tele_jump_ok / teleok / collect_coords / safe_teleds / teleds /
scrolltele / tele_trap / level_tele_trap / level_tele /
random_teleport_level / dotele / u_teleport_mon / tele_restrict.

C spans: teleport.c 386-417 (tele_jump_ok), 420-445 (teleok),
578-713 (collect_coords), 716-770 (safe_teleds), 447-573 (teleds),
848-915 (scrolltele), 1491-1535 (tele_trap), 1537-1571
(level_tele_trap), 1164-1441 (level_tele), 2190-2258
(random_teleport_level), 1033-1162 (dotele), 2261-2292
(u_teleport_mon), 30-47 (noteleport_level), 1949-1959 (tele_restrict).

The draw budgets are the point: safe_teleds' ``rnd(COLNO - 1)`` +
``rn2(ROWNO)`` pair per random try, the 40-try limit and the
collect_coords shuffle's ``rn2(n)`` loop are all pinned.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_trap, make_world

from core.events import MessageEvent, TrapDestroyedEvent
from core.objects import Prop
from core.teleport import (
    CC_INCL_CENTER,
    CC_RING_PAIRS,
    CC_SKIP_INACCS,
    CC_SKIP_MONS,
    CC_UNSHUFFLED,
    TELEDS_TELEPORT,
    collect_coords,
    dotele,
    get_level,
    lev_by_name,
    level_tele_trap,
    noteleport_level,
    random_teleport_level,
    safe_teleds,
    scrolltele,
    scrolltele_prompt,
    tele,
    tele_jump_ok,
    tele_restrict,
    tele_trap,
    teleds,
    teleok,
    teleport_control_prompt,
    teleport_pet,
    u_teleport_mon,
)
from core.getpos import GetposResult
from core.types import (
    DLevel,
    Dungeon,
    Item,
    ObjectType,
    ScrollType,
    TerrainType,
    Tile,
    TrapType,
    you,
)


class RecRng:
    """An rng that records draws and always answers `value`."""

    def __init__(self, value=0):
        self.value = value
        self.calls = []

    def randint(self, a, b):
        self.calls.append((a, b))
        return self.value

    def choice(self, seq):
        return self.value


def _world(hero=None, monsters=(), traps=(), map_=None):
    return make_world(
        map=map_,
        hero=hero or make_hero(pos=(6, 4)),
        monsters=monsters,
        traps=traps,
    )


def _msgs(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# tele_jump_ok (teleport.c 386-417)
# ------------------------------------------------------------


def test_tele_jump_ok_blocks_crossing_the_nogo_box():
    w = _world()
    w.map.dndest_nogo = (2, 1, 4, 2)
    assert tele_jump_ok(w, 3, 1, 3, 2) is True  # inside -> inside
    assert tele_jump_ok(w, 7, 4, 8, 5) is True  # outside -> outside
    assert tele_jump_ok(w, 3, 1, 7, 4) is False  # inside -> outside
    assert tele_jump_ok(w, 7, 4, 3, 1) is False  # outside -> inside


def test_tele_jump_ok_reads_the_updest_box_too():
    w = _world()
    w.map.updest_nogo = (1, 1, 3, 3)
    assert tele_jump_ok(w, 2, 2, 9, 5) is False
    assert tele_jump_ok(w, 9, 5, 2, 2) is False
    assert tele_jump_ok(w, 9, 5, 8, 4) is True


def test_tele_jump_ok_no_box_is_no_restriction():
    w = _world()
    assert tele_jump_ok(w, 1, 0, 10, 7) is True


# ------------------------------------------------------------
# teleok (teleport.c 420-445)
# ------------------------------------------------------------


def test_teleok_allows_the_hero_own_square_but_not_a_monsters():
    """C's goodpos(x, y, &gy.youmonst, 0): the hero's own square is
    allowed (mtmp == &gy.youmonst skips the u_at test) and a square
    holding a monster is refused (goodpos's m_at test)."""
    gob = make_monster("goblin", pos=(3, 3), lev=1)
    w = _world(monsters=[gob])
    assert teleok(w, SeqRng(), 6, 4, False) is True
    assert teleok(w, SeqRng(), 3, 3, False) is False
    assert teleok(w, SeqRng(), 5, 4, False) is True


def test_teleok_refuses_a_trap_square_unless_trapok():
    w = _world(traps=[make_trap(TrapType.PIT, pos=(2, 2))])
    assert teleok(w, SeqRng(), 2, 2, False) is False
    assert teleok(w, SeqRng(), 2, 2, True) is True


def test_teleok_vibrating_square_and_pit_while_levitating():
    w = _world(traps=[make_trap(TrapType.VIBRATING_SQUARE, pos=(2, 2))])
    assert teleok(w, SeqRng(), 2, 2, False) is True

    w2 = _world(traps=[make_trap(TrapType.PIT, pos=(2, 2))])
    you(w2.hero).intrinsics.add(Prop.LEVITATION)
    assert teleok(w2, SeqRng(), 2, 2, False) is True


# ------------------------------------------------------------
# collect_coords (teleport.c 578-713)
# ------------------------------------------------------------


def _small_world():
    m = make_map(width=5, height=5)
    return make_world(map=m, hero=make_hero(pos=(2, 2)))


def test_collect_coords_unshuffled_ring_order():
    w = _small_world()
    out = collect_coords(w, SeqRng(), 2, 2, 1, CC_UNSHUFFLED)
    # C's ring walk: the top and bottom rows left to right, then the
    # left and right columns between them
    assert out == [(1, 1), (2, 1), (3, 1), (1, 2), (3, 2), (1, 3), (2, 3), (3, 3)]


def test_collect_coords_incl_center_starts_at_ring_zero():
    w = _small_world()
    out = collect_coords(w, SeqRng(), 2, 2, 1, CC_UNSHUFFLED | CC_INCL_CENTER)
    assert out[0] == (2, 2)
    assert len(out) == 9


def test_collect_coords_skips_monsters_and_inaccessible():
    from core.types import TrapType  # noqa: F401

    gob = make_monster("goblin", pos=(1, 1), lev=1)
    m = make_map(width=5, height=5)
    m.tiles[1][3] = Tile(typ=TerrainType.STONE)  # (3, 1) stone
    w = make_world(map=m, hero=make_hero(pos=(2, 2)), monsters=[gob])
    out = collect_coords(
        w, SeqRng(), 2, 2, 1, CC_UNSHUFFLED | CC_SKIP_MONS | CC_SKIP_INACCS
    )
    assert (1, 1) not in out  # the goblin
    assert (3, 1) not in out  # stone (!ZAP_POS)
    assert (2, 1) in out


def test_collect_coords_shuffle_spends_one_draw_per_outer_entry():
    """C's shuffle loop: while n > 1 { k = rn2(n); ...; ++passcc; --n; }
    -- n-1 rn2 draws for a pass of n entries."""
    w = _small_world()
    rng = RecRng(0)
    out = collect_coords(w, rng, 2, 2, 1, 0)
    assert len(out) == 8
    assert len(rng.calls) == 7  # n = 8..2
    assert rng.calls[0] == (0, 7)  # rn2(8)
    assert rng.calls[-1] == (0, 1)  # rn2(2)


def test_collect_coords_ring_pairs_shuffles_the_pair_together():
    """CC_RING_PAIRS: rings 1 and 2 are shuffled as ONE pass."""
    w = _small_world()
    rng = RecRng(0)
    out = collect_coords(w, rng, 2, 2, 2, CC_RING_PAIRS)
    # rings 1 and 2 are ONE pass: n - 1 draws for the n collected squares
    assert len(rng.calls) == len(out) - 1
    assert rng.calls[0] == (0, len(out) - 1)


# ------------------------------------------------------------
# safe_teleds (teleport.c 716-770) / teleds (447-573)
# ------------------------------------------------------------


def test_safe_teleds_random_try_lands():
    w = _world()
    ok, events = safe_teleds(w, SeqRng(2, 1), TELEDS_TELEPORT)
    assert ok is True
    assert w.hero.pos == (3, 1)  # rnd(COLNO-1)=3, rn2(ROWNO)=1
    assert "You materialize in a different location!" in _msgs(events)


def test_safe_teleds_tries_forty_times_then_the_ring_list():
    """The 40 random tries: 2 draws each.  When every try fails the
    shuffled ring list takes over (CC_RING_PAIRS | CC_SKIP_MONS |
    CC_SKIP_INACCS) and the single floor square is picked."""
    m = make_map(width=4, height=4)
    for y in range(4):
        for x in range(4):
            m.tiles[y][x] = Tile(typ=TerrainType.STONE)
    m.tiles[2][2] = Tile(typ=TerrainType.ROOM)  # the only floor
    w = make_world(map=m, hero=make_hero(pos=(1, 1)))
    rng = RecRng(0)  # x = 0 + 1 = 1, y = 0 -> stone: all 40 tries fail
    ok, events = safe_teleds(w, rng, TELEDS_TELEPORT)
    assert ok is True
    assert w.hero.pos == (2, 2)
    # 40 tries x 2 draws; the single-entry ring list spends no shuffle draw
    assert len(rng.calls) == 80
    assert "You materialize in a different location!" in _msgs(events)


def test_safe_teleds_fails_when_the_level_is_full():
    m = make_map(width=4, height=4)
    for y in range(4):
        for x in range(4):
            m.tiles[y][x] = Tile(typ=TerrainType.STONE)
    m.tiles[2][2] = Tile(typ=TerrainType.ROOM)
    gob = make_monster("goblin", pos=(2, 2), lev=1)
    w = make_world(map=m, hero=make_hero(pos=(1, 1)), monsters=[gob])
    ok, events = safe_teleds(w, RecRng(0), TELEDS_TELEPORT)
    assert ok is False
    assert events == []


def test_safe_teleds_remembers_a_trap_spot_as_a_last_resort():
    m = make_map(width=4, height=4)
    for y in range(4):
        for x in range(4):
            m.tiles[y][x] = Tile(typ=TerrainType.STONE)
    m.tiles[2][2] = Tile(typ=TerrainType.ROOM)
    w = make_world(
        map=m,
        hero=make_hero(pos=(1, 1)),
        traps=[make_trap(TrapType.PIT, pos=(2, 2))],
    )
    ok, events = safe_teleds(w, RecRng(0), TELEDS_TELEPORT)
    assert ok is True
    assert w.hero.pos == (2, 2)  # the trap spot, C's backupspot


def test_teleds_materialize_same_location_message():
    w = _world()
    ev = teleds(w, SeqRng(), 6, 4, TELEDS_TELEPORT)
    assert "You materialize in the same location!" in _msgs(ev)


def test_teleds_resets_the_stuck_counter():
    w = _world()
    w.hero.stuck = 7
    teleds(w, SeqRng(), 3, 3, TELEDS_TELEPORT)
    assert w.hero.stuck == 0  # C 487: reset_utrap(FALSE)


def test_teleds_moves_the_steed_with_the_hero():
    steed = make_monster("goblin", pos=(6, 4), lev=1)
    steed.id = "steed_0"
    hero = make_hero(pos=(6, 4))
    you(hero).usteed = steed.id
    w = make_world(hero=hero, monsters=[steed])
    teleds(w, SeqRng(), 4, 2, TELEDS_TELEPORT)
    assert w.hero.pos == (4, 2)
    assert steed.pos == (4, 2)  # u_on_newpos moves the steed


# ------------------------------------------------------------
# scrolltele / tele (848-915) and the noteleport gate (30-47)
# ------------------------------------------------------------


def test_scrolltele_noteleport_refusal():
    w = _world()
    w.map.flags.noteleport = True
    assert noteleport_level(w, w.hero) is True
    ev = scrolltele(w, SeqRng(), None)
    assert _msgs(ev) == ["A mysterious force prevents you from teleporting!"]
    assert w.hero.pos == (6, 4)


def test_scrolltele_teleports_the_hero():
    w = _world()
    ev = scrolltele(w, SeqRng(2, 1), None)
    assert w.hero.pos == (3, 1)
    assert "You materialize in a different location!" in _msgs(ev)


def test_tele_is_scrolltele_without_a_scroll():
    w = _world()
    ev = tele(w, SeqRng(2, 1))
    assert w.hero.pos == (3, 1)
    assert "You materialize in a different location!" in _msgs(ev)


# ------------------------------------------------------------
# the controlled teleport (Wave 217: scrolltele_prompt + the coord
# argument -- teleport.c 872-905)
# ------------------------------------------------------------


def _tele_scroll(blessed=False):
    return Item(
        id="tele_0",
        otype=ObjectType.SCROLL,
        name="scroll of teleportation",
        scroll_type=ScrollType.TELEPORTATION,
        blessed=blessed,
    )


def test_scrolltele_prompt_needs_teleport_control_or_a_blessed_scroll():
    """C 872: the controlled-teleport gate -- Teleport_control or a
    blessed scroll, and the hero not stunned.  A plain scroll with no
    intrinsic answers None (no getpos is asked)."""
    w = _world()
    assert scrolltele_prompt(w, _tele_scroll()) is None
    assert scrolltele_prompt(w) is None
    assert scrolltele_prompt(w, _tele_scroll(blessed=True)) == (
        "Where do you want to be teleported?"
    )
    you(w.hero).intrinsics.add(Prop.TELEPORT_CONTROL)
    assert scrolltele_prompt(w) == "Where do you want to be teleported?"
    w.hero.stunned = 3
    assert scrolltele_prompt(w, _tele_scroll(blessed=True)) is None


def test_scrolltele_prompt_names_the_steed():
    """C 879-882: the ``whobuf`` -- "you" or "you and <steed>"."""
    steed = make_monster("goblin", pos=(6, 4), lev=1)
    steed.id = "steed_0"
    steed.name = "pony"
    hero = make_hero(pos=(6, 4))
    you(hero).usteed = "steed_0"
    w = make_world(hero=hero, monsters=[steed])
    assert scrolltele_prompt(w, _tele_scroll(blessed=True)) == (
        "Where do you and the pony want to be teleported?"
    )


def test_scrolltele_controlled_destination_is_the_getpos_answer():
    """C 896-901: a teleok square is the destination -- teleds moves
    the hero there (no safe_teleds draw at all: the empty SeqRng is
    the tripwire)."""
    w = _world()
    res = GetposResult(result=0, x=2, y=2)
    ev = scrolltele(w, SeqRng(), _tele_scroll(blessed=True), res)
    assert w.hero.pos == (2, 2)
    assert "You materialize in a different location!" in _msgs(ev)


def test_scrolltele_aborted_prompt_does_not_teleport():
    """C 892-893: an aborted getpos (result < 0) returns without
    teleporting -- the hero stays put."""
    w = _world()
    res = GetposResult(result=-1, x=-10, y=-10)
    ev = scrolltele(w, SeqRng(), _tele_scroll(blessed=True), res)
    assert w.hero.pos == (6, 4)
    assert ev == []


def test_scrolltele_refused_answer_says_sorry_then_teleports():
    """C 896-903: teleok refuses the answer -- "Sorry..." and the
    random teleport (safe_teleds) still runs."""
    m = make_map(width=12, height=8, walls=[(2, 2)])
    w = make_world(map=m, hero=make_hero(pos=(6, 4)))
    res = GetposResult(result=0, x=2, y=2)  # a wall: teleok refuses
    ev = scrolltele(w, SeqRng(2, 1), _tele_scroll(blessed=True), res)
    assert "Sorry..." in _msgs(ev)
    assert w.hero.pos == (3, 1)  # the safe_teleds answer


def test_scrolltele_stunned_hero_ignores_the_answer():
    """C 872: the Stunned gate -- a stunned hero cannot control the
    teleport, so the getpos answer is ignored and safe_teleds runs."""
    w = _world()
    w.hero.stunned = 5
    res = GetposResult(result=0, x=2, y=2)
    ev = scrolltele(w, SeqRng(2, 1), _tele_scroll(blessed=True), res)
    assert w.hero.pos == (3, 1)  # not (2, 2)
    assert "Sorry..." not in _msgs(ev)


def test_tele_restrict_reports_the_noteleport_gate():
    w = _world()
    assert tele_restrict(w, w.hero) == (False, [])
    w.map.flags.noteleport = True
    restricted, events = tele_restrict(w, w.hero)
    assert restricted is True
    assert events == []  # the hero's square is not in view


# ------------------------------------------------------------
# tele_trap (1491-1535) / level_tele_trap (1537-1571)
# ------------------------------------------------------------


def test_tele_trap_antimagic_wrenching_sensation():
    w = _world(traps=[make_trap(TrapType.TELEPORTATION, pos=(6, 4))])
    you(w.hero).intrinsics.add(Prop.ANTIMAGIC)
    ev = tele_trap(w, list(w.traps.values())[0], SeqRng())
    assert _msgs(ev) == ["You feel a wrenching sensation."]
    assert w.hero.pos == (6, 4)


def test_tele_trap_teleports_the_hero():
    w = _world(traps=[make_trap(TrapType.TELEPORTATION, pos=(6, 4))])
    ev = tele_trap(w, list(w.traps.values())[0], SeqRng(2, 1))
    assert w.hero.pos == (3, 1)
    assert "You materialize in a different location!" in _msgs(ev)


def test_level_tele_trap_destroys_the_trap_and_confuses():
    trap = make_trap(TrapType.LEVEL_TELEPORTER, pos=(6, 4))
    w = _world(traps=[trap])
    # rn2(5) == 0 -> random_teleport_level answers the current depth ->
    # the "shudder for a moment" arm (no level change on the demo world)
    ev = level_tele_trap(w, trap, SeqRng(0))
    assert _msgs(ev)[0] == "You step onto a level teleport trap!"
    assert any(isinstance(e, TrapDestroyedEvent) for e in ev)
    assert "You shudder for a moment." in _msgs(ev)
    assert "You feel disoriented." in _msgs(ev)
    assert w.hero.confused == 3  # make_confused((HConfusion & TIMEOUT) + 3)


# ------------------------------------------------------------
# level_tele / random_teleport_level (1164-1441 / 2190-2258)
# ------------------------------------------------------------


def test_random_teleport_level_early_out_returns_the_current_depth():
    w = _world()
    # rn2(5) == 0 -> cur_depth
    assert random_teleport_level(w, SeqRng(0)) == 1


def test_random_teleport_level_skips_the_current_depth():
    w = _world()
    w.dungeons = [Dungeon(name="The Dungeons of Doom", num_dunlevs=10, depth_start=1)]
    w.uz = DLevel(dnum=0, dlevel=4)
    # rn2(5) != 0 (preset 1), then rn2(4 + 3 - 1) = rn2(6): preset 3 ->
    # nlev = 3 + 1 = 4 == cur_depth -> bumped to 5.
    assert random_teleport_level(w, SeqRng(1, 3)) == 5


def test_random_teleport_level_clamps_to_the_dungeon_bottom():
    w = _world()
    w.dungeons = [Dungeon(name="The Dungeons of Doom", num_dunlevs=5, depth_start=1)]
    w.uz = DLevel(dnum=0, dlevel=4)
    # rn2(5) != 0, rn2(6) = 4 -> nlev = 5 (> cur), clamped to max_depth 5;
    # on the bottom level (dlevel 4 != 5) no rnd(3) draw.
    assert random_teleport_level(w, SeqRng(1, 4)) == 5


def test_level_tele_disoriented_in_sokoban():
    w = _world()
    w.sokoban_dnum = 3
    w.uz = DLevel(dnum=3, dlevel=1)
    from core.teleport import level_tele

    ev = level_tele(w, SeqRng())
    assert _msgs(ev) == ["You feel very disoriented for a moment."]


# ------------------------------------------------------------
# dotele (1033-1162)
# ------------------------------------------------------------


def test_dotele_without_teleportation_intrinsic_is_refused():
    w = _world()
    ev = dotele(w, SeqRng())
    assert _msgs(ev) == ["You are not able to teleport at will."]
    assert w.hero.pos == (6, 4)


def test_dotele_with_the_intrinsic_teleports_and_pays_energy():
    w = _world()
    you(w.hero).intrinsics.add(Prop.TELEPORT)
    you(w.hero).uen = 100
    ev = dotele(w, SeqRng(2, 1))
    assert w.hero.pos == (3, 1)
    assert you(w.hero).uen == 50  # 5 * 10 (C's 5 * spellev(SPE_TELEPORT_AWAY))
    assert "You materialize in a different location!" in _msgs(ev)


def test_dotele_too_weak_from_hunger():
    w = _world()
    you(w.hero).intrinsics.add(Prop.TELEPORT)
    you(w.hero).uhunger = 10
    ev = dotele(w, SeqRng())
    assert _msgs(ev) == ["You are too weak from hunger to teleport."]


# ------------------------------------------------------------
# the controlled level teleport (PLAN-ITEMS phase P: teleport.c
# 1190-1291's getlin arm, lev_by_name / get_level)
# ------------------------------------------------------------


def test_teleport_control_prompt_needs_the_intrinsic_and_no_stun():
    """C 1190: (Teleport_control && !Stunned) || wizard -- the port has
    no wizard mode, so the arm is the intrinsic half."""
    w = _world()
    assert teleport_control_prompt(w) is None
    you(w.hero).intrinsics.add(Prop.TELEPORT_CONTROL)
    assert teleport_control_prompt(w) == "To what level do you want to teleport?"
    w.hero.stunned = 3
    assert teleport_control_prompt(w) is None


def test_lev_by_name_matches_a_placed_special_level():
    """C 2145: find_level's proto walk -- a placed special level's name
    answers its depth; anything else answers 0."""
    from core.types import TopoLevel

    w = _world()
    w.sp_levchn = [TopoLevel(proto="oracle", dnum=0, dlevel=2)]
    assert lev_by_name(w, "oracle") == 2  # depth_start 1 + dlevel 2 - 1
    assert lev_by_name(w, "nowhere") == 0


def test_lev_by_name_matches_a_branch_name():
    """C 2158-2160: find_branch's walk -- the branch record's name
    answers the branch's depth; a name that matches nothing answers 0."""
    from core.types import Branch

    w = _world()
    w.dungeons = [
        Dungeon(name="The Dungeons of Doom", num_dunlevs=10, depth_start=1),
        Dungeon(name="Gnomish Mines", num_dunlevs=5, depth_start=10),
    ]
    w.branches = [Branch(name="Gnomish Mines", dnum1=0, dlevel1=1, dnum2=1, dlevel2=3)]
    # the branch's own depth: depth_start 10 + dlevel 3 - 1 = 12
    assert lev_by_name(w, "gnomish mines") == 12
    assert lev_by_name(w, "nowhere") == 0


def test_get_level_translates_a_depth():
    """C 1812-1856: the depth -> (dnum, dlevel) pair; beyond the
    bottom clamps to the last level (C 1823-1825)."""
    w = _world()
    w.dungeons = [Dungeon(name="The Dungeons of Doom", num_dunlevs=10, depth_start=1)]
    w.uz = DLevel(dnum=0, dlevel=4)
    assert get_level(w, 1) == DLevel(dnum=0, dlevel=1)
    assert get_level(w, 5) == DLevel(dnum=0, dlevel=5)
    assert get_level(w, 99) == DLevel(dnum=0, dlevel=10)  # clamped


def test_level_tele_controlled_destination_changes_level():
    """C 1190-1291 + 1417: the getlin answer names the level; the
    controlled arm goes there instead of rolling."""
    import random

    w = _world()
    w.dungeons = [Dungeon(name="The Dungeons of Doom", num_dunlevs=10, depth_start=1)]
    w.max_lev = 10
    w.uz = DLevel(dnum=0, dlevel=1)
    from core.teleport import level_tele

    ev = level_tele(w, random.Random(42), destination="3")
    assert w.uz == DLevel(dnum=0, dlevel=3)
    assert any("descend" in m or "climb" in m for m in _msgs(ev))


def test_level_tele_controlled_miss_falls_to_the_random_arm():
    """C 1247-1250: a miss (lev_by_name 0, atoi 0) re-asks in C's loop;
    the port asks once and falls to random_teleport_level."""
    w = _world()
    w.dungeons = [Dungeon(name="The Dungeons of Doom", num_dunlevs=10, depth_start=1)]
    w.uz = DLevel(dnum=0, dlevel=1)
    from core.teleport import level_tele

    # rn2(5) == 0 -> the random arm answers the current depth -> shudder
    ev = level_tele(w, SeqRng(0), destination="nowhere")
    assert _msgs(ev) == ["You shudder for a moment."]
    assert w.uz == DLevel(dnum=0, dlevel=1)


def test_dotele_level_teleporter_trigger_runs_level_tele_trap():
    """C 1046-1053: the "Trigger it?" y_n -- 'y' runs level_tele_trap
    (the trap is destroyed, the confusion tail follows); 'n' / None
    falls through to the horizontal teleport."""
    from core.types import TrapType

    trap = make_trap(TrapType.LEVEL_TELEPORTER, pos=(6, 4))
    trap.seen = True
    w = _world(traps=[trap])
    you(w.hero).intrinsics.add(Prop.TELEPORT_CONTROL)
    # rn2(5) == 0 -> the random arm answers the current depth -> shudder
    ev = dotele(w, SeqRng(0), trigger=True)
    assert _msgs(ev)[0] == "You step onto a level teleport trap!"
    # the trap's destruction is the TrapDestroyedEvent (the choke point
    # applies it -- the port's producer pattern, not a direct deltrap)
    assert any(isinstance(e, TrapDestroyedEvent) and e.trap_id == trap.id for e in ev)
    # 'n': the fall-through to the horizontal teleport (no intrinsic -> refusal)
    w2 = _world(traps=[make_trap(TrapType.LEVEL_TELEPORTER, pos=(6, 4), id="t2")])
    w2.traps["t2"].seen = True
    ev = dotele(w2, SeqRng(), trigger=False)
    assert _msgs(ev) == ["You are not able to teleport at will."]


def test_dotele_controlled_destination_needs_the_intrinsic_gate():
    """C 1074-1087: the Teleportation intrinsic gate runs BEFORE the
    controlled arm -- no intrinsic, no level teleport."""
    w = _world()
    you(w.hero).intrinsics.add(Prop.TELEPORT_CONTROL)
    ev = dotele(w, SeqRng(), destination="3")
    assert _msgs(ev) == ["You are not able to teleport at will."]
    assert w.uz == DLevel(dnum=0, dlevel=1)


# ------------------------------------------------------------
# u_teleport_mon (2261-2292) / teleport_pet (785-810)
# ------------------------------------------------------------


def test_u_teleport_mon_moves_the_monster_by_rloc():
    mon = make_monster("goblin", pos=(8, 4), lev=1)
    w = _world(monsters=[mon])
    ok, events = u_teleport_mon(w, mon, True, SeqRng(2, 1))
    assert ok is True
    assert mon.pos == (3, 1)  # rloc's rnd(COLNO-1) + 1, rn2(ROWNO)


def test_u_teleport_mon_priest_in_temple_resists():
    mon = make_monster("goblin", pos=(8, 4), lev=1)
    mon.ispriest = True
    w = _world(monsters=[mon])
    # a temple room over (8, 4): Room(rtype=TEMPLE) is read via map.room_at
    from core.types import Room, RoomType

    room = Room(
        lx=7, ly=3, hx=9, hy=5, rtype=RoomType.TEMPLE, orig_rtype=RoomType.TEMPLE
    )
    w.map.rooms = [room]
    w.map.tile_at((8, 4)).roomno = 3  # ROOMOFFSET + index 0
    ok, events = u_teleport_mon(w, mon, True, SeqRng())
    assert ok is False
    assert _msgs(events) == ["Goblin resists your magic!"]
    assert mon.pos == (8, 4)


def test_teleport_pet_refuses_a_steed():
    steed = make_monster("goblin", pos=(6, 4), lev=1)
    steed.id = "steed_0"
    hero = make_hero(pos=(6, 4))
    you(hero).usteed = steed.id
    w = make_world(hero=hero, monsters=[steed])
    assert teleport_pet(w, steed, False) is False
    gob = make_monster("goblin", pos=(3, 3), lev=1)
    assert teleport_pet(w, gob, False) is True
