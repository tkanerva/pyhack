"""Tests for the stairs system (PLAN-STAIRS.md §6).

House conventions: SeqRng for exact draws, conftest.make_world for
the tiny worlds, assert on the world state AND the event list; the
StairsCommand goes through step() where the wiring is the point.

C ground truth (NetHack 5.0 in ../NetHack; see SESSIONLOG_test_stairs.md):

  * 5.0 has no ``dostairs()`` / ``use_stairs()``: the two commands are
    ``dodown()`` (do.c 1129-1294) and ``doup()`` (do.c 1296-1344), and
    both open with ``set_move_cmd(DIR_DOWN/DIR_UP, 0)``.  The level
    change itself is ``goto_level()`` (do.c 1486), reached through
    ``next_level()`` / ``prev_level()`` (dungeon.c 1506-1554).
  * a staircase is an entry of the ``gs.stairs`` LIST of ``struct
    stairway`` (include/stairs.h 8-15), looked up only by
    ``stairway_at()`` (stairs.c 39-47).  The map tile keeps just ``typ
    == STAIRS`` plus ``ladder`` = LA_UP/LA_DOWN (``mkstairs``, mklev.c
    2199-2200), and that field only chooses the "stairs" vs "ladder"
    wording.  ``core.stairs.rebuild_stairs`` scans the tiles instead,
    i.e. the port goes the opposite way round (C registers the
    stairway first and then stamps the tile), which is why the
    hand-placed-stair worlds below call it.
  * ``generate_stairs`` (mklev.c 2251-2286) makes the DOWN stair unless
    ``Is_botlevel()`` and the UP stair unless ``u.uz.dlevel == 1``,
    both through ``somexyspace()`` -- which accepts only ROOM/CORR/ICE
    (mkroom.c 752-766) -- and ``mktrap`` picks its square the same way
    (mklev.c 2097).  Generation therefore never puts a monster, an
    object or a trap on a stair square.  A monster can still WALK onto
    a stair later, which is the arrival collision C has to handle.
  * arrival: ``goto_level`` puts the hero on the stairway that leads
    back to the level just left (``stairway_find_from``, do.c
    1755-1776), falling back on ``u_on_upstairs()`` / ``u_on_dnstairs()``
    (stairs.c 125-142).  A monster already standing on that square is
    displaced by ``u_collide_m()`` (do.c 1419-1450): ``!rn2(2)`` moves
    the HERO to a spot ``enexto()`` picked and ``next2u()`` accepted
    (distu <= 2, you.h 558), otherwise ``mnexto()`` moves the monster.
  * the held-hero refusal is ``u_stuck_cannot_go()`` (do.c 1109-1127):
    "You are being held/swallowed/engulfed, and cannot go up/down.",
    which answers ECMD_TIME.  "You can't go up here." (do.c 1313-1316)
    and "You can't go down here." (1235-1239) answer ECMD_OK, i.e. a
    FREE action, and ``u_rooted()`` (hack.c 1693-1705) answers ECMD_TIME.

Port models kept in this file (documented as the port's, never
attributed to C, and not "fixed" because the port is what runs):

  * "You are now on level 2 of 3." -- C prints no such line on a level
    change; the depth lives in the status line (botl.c) and the ^O
    overview.
  * the victory ending at the bottom level -- C's endings are
    ASCENDED / ESCAPED / DIED (end.c); the bottom of a dungeon is just
    another level.
  * "10 traps / 9 monsters / no floor items" per generated level: C's
    ``fill_ordinary_room`` (mklev.c 968-1000) gives every ordinary room
    a 1-in-3 monster, a ``!rn2(8 - lev/6)`` trap loop, 1-in-3 gold and
    (1-in-3) a random object.
  * the ``stuck`` timer gate on the stairs: ``dodown`` has NO u.utrap
    check at all and ``doup`` only escapes a pit (``climb_pit``, do.c
    1308-1311); ``goto_level`` even calls ``reset_utrap(FALSE)`` (do.c
    1625) *because* a trapped hero may leave the level.  C's "stuck"
    is u.ustuck, a monster holding you -- that is ``u_stuck_cannot_go``
    above, and it has no timer.
  * "You can't go down here." on the BOTTOM level: ``mkstairs`` refuses
    to build a down stair at the end of a dungeon (mklev.c 2192-2193)
    and ``dodown`` has no bottom-level test, so that state cannot be
    reached in C (only a special level's ``ladder()`` bypasses
    mkstairs, sp_lev.c 4210-4216).
"""

import random

from core import MoveCommand, StairsCommand, WaitCommand, step
from core.events import (
    GameOverEvent,
    LevelChangeEvent,
    MessageEvent,
    TrapTriggeredEvent,
)
from core.objects import ObjClass
from core.rules import apply_stuck
from core.stairs import go_stairs, rebuild_stairs
from core.types import (
    Item,
    Monster,
    ObjectType,
    Pos,
    STAIR_DOWN,
    STAIR_UP,
    Stairway,
    TerrainType,
    Tile,
    Trap,
    TrapType,
)
from core.worldgen import LEVEL1_DN_STAIRS, generate_level, new_world
from conftest import SeqRng, make_hero, make_map, make_world

# ------------------------------------------------------------
# worldgen plumbing
# ------------------------------------------------------------


def test_new_world_is_multi_level():
    """The demo world is three levels deep, starts on level 1, and
    carries the C stair set for a first level: a DOWN stair only.

    (C: ``generate_stairs``, mklev.c 2263-2285 -- the up stair is
    skipped when ``u.uz.dlevel == 1``, and ``mkstairs`` also refuses a
    down stair on the bottom level, so depth 1 has exactly one stair.
    A new hero is placed by ``u_on_upstairs()`` in ``newgame``
    (allmain.c 825-826), which finds no up stair on depth 1 and falls
    back to ``u_on_rndspot()``; the fixed (20, 10) start and the
    LEVEL1_DN_STAIRS square are the port's stand-ins for that.)
    """
    w = new_world(random.Random(42), levels=3)
    assert w.lev == 1
    assert w.max_lev == 3
    assert w.levels == {}
    assert w.hero.pos == (20, 10)
    tile = w.map.tile_at(LEVEL1_DN_STAIRS)
    assert tile.typ == TerrainType.STAIRS
    assert tile.stair_dir == STAIR_DOWN
    # level 1: the single fixed down stairs, NO up stairs
    # (C: dlevel == 1 -> no upstairs, mklev.c 2274)
    assert w.stairs == [Stairway(pos=LEVEL1_DN_STAIRS, up=False)]


def test_generate_level_deterministic_and_stairs():
    """Two same-seed descents produce the same level 2: same tiles,
    same stair positions (up + down, distinct), same trap / monster
    positions.

    The two C rules being pinned are ``generate_stairs`` (mklev.c
    2251-2286: up AND down are generated on any level that is neither
    depth 1 nor the bottom, in *different* rooms where possible) and
    ``somexyspace`` (mkroom.c 752-766: only ROOM/CORR/ICE is offered,
    so a stair -- or any other furniture square -- can never receive a
    monster, an object or a trap during generation; ``mktrap`` uses
    ``somexyspace`` too, mklev.c 2097).

    The trap / monster counts and ``items == []`` are the PORT's
    generator: C's ``fill_ordinary_room`` (mklev.c 968-1000) rolls a
    1-in-3 monster, a ``!rn2(8 - lev/6)`` trap loop, 1-in-3 gold and a
    1-in-3 random object per ordinary room."""

    def descend():
        w = new_world(random.Random(42), levels=3)
        w.hero.pos = LEVEL1_DN_STAIRS
        step(w, StairsCommand(up=False), random.Random(42))
        assert w.lev == 2
        tiles = [[(t.typ, t.stair_dir) for t in row] for row in w.map.tiles]
        up = [s.pos for s in w.stairs if s.up]
        dn = [s.pos for s in w.stairs if not s.up]
        traps = {t.id: (t.pos, t.trap_type) for t in w.traps.values() if t.lev == 2}
        mons = {
            m.id: (m.pos, m.name)
            for m in w.actors.values()
            if not m.is_hero and m.lev == 2
        }
        items = [it.id for it in w.items.values() if it.lev == 2 and it.pos is not None]
        return tiles, up, dn, traps, mons, items

    a = descend()
    b = descend()
    assert a == b
    tiles, up, dn, traps, mons, items = a
    # level 2 (neither level 1 nor the bottom) has BOTH stairs
    assert len(up) == 1 and len(dn) == 1 and up[0] != dn[0]
    for pos, want in ((up[0], STAIR_UP), (dn[0], STAIR_DOWN)):
        assert tiles[pos[1]][pos[0]] == (TerrainType.STAIRS, want)
    # port generator constants (C draws these per room, see docstring)
    assert len(traps) == 10
    assert len(mons) == 9
    # C's somexyspace() gate: no trap and no generated monster on a stair
    assert not any(pos in (up[0], dn[0]) for pos, _ in traps.values())
    assert not any(pos in (up[0], dn[0]) for pos, _ in mons.values())
    assert items == []


def test_bottom_level_has_up_stairs_only_and_victory():
    """The bottom level has only the up stairs (C: ``generate_stairs``
    skips the down stair when ``Is_botlevel()``, mklev.c 2263-2272),
    and the port ends the demo game there.

    The ending is a PORT model: C's ``done()`` hows are ASCENDED /
    ESCAPED / DIED / ... (end.c 49-60) and reaching the bottom of a
    dungeon is an ordinary level change -- there is no "reached the
    bottom of the dungeon" ending, and no C message with that text.
    """
    w = new_world(random.Random(42), levels=3)
    w.hero.pos = LEVEL1_DN_STAIRS
    step(w, StairsCommand(up=False), random.Random(42))  # -> level 2
    dn = next(s.pos for s in w.stairs if not s.up)
    w.hero.pos = dn
    ev = step(w, StairsCommand(up=False), random.Random(42))  # -> level 3
    assert w.lev == 3
    # the bottom level (C: Is_botlevel) has only the up stairs
    assert any(s.up for s in w.stairs)
    assert not any(not s.up for s in w.stairs)
    assert any(
        isinstance(e, LevelChangeEvent) and e.lev == 3 and e.first_visit for e in ev
    )
    go = [e for e in ev if isinstance(e, GameOverEvent)]
    assert go and go[0].victory
    assert go[0].reason == "You have reached the bottom of the dungeon!"
    assert w.over
    # no further commands after the game is over
    assert step(w, StairsCommand(up=True), SeqRng()) == []


# ------------------------------------------------------------
# go_stairs / step (the command goes through step, not just direct
# calls -- the wiring is the point)
# ------------------------------------------------------------


def test_descend_and_climb_back():
    """'<' and '>' really change level, land the hero on the right
    staircase and spend one turn each.

    C messages (both ``flags.verbose``-gated, do.c 1766-1771 and
    1804-1807): "You descend the stairs." going down and "You climb up
    the stairs." coming up (a ladder says "ladder" instead).  "You are
    now on level 2 of 3." has no C counterpart -- the depth is a status
    line (botl.c), so that event is the port's rendering.

    The hero lands on the stairway leading back (``stairway_find_from``,
    do.c 1755-1776; ``u_on_upstairs``/``u_on_dnstairs`` are only the
    fallback when the destination has no such stairway).  That the
    left-behind level is "parked" with its monsters is C's savelev/free
    cycle (do.c 1657); note that C's ``keepdogs(FALSE)`` (do.c
    1630-1631) migrates pets *adjacent to the hero* to the new level,
    which the port does not model -- hence "all 9 stayed behind".
    """
    w = new_world(random.Random(42), levels=3)
    w.hero.pos = LEVEL1_DN_STAIRS
    ev = step(w, StairsCommand(up=False), random.Random(42))
    assert w.lev == 2
    assert w.hero.lev == 2
    # the hero arrives on the destination's UP stairs (C: the stairway
    # back to u.uz0, stairway_find_from / u_on_upstairs, do.c 1773-1780)
    up = next(s.pos for s in w.stairs if s.up)
    assert w.hero.pos == up
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert "You descend the stairs." in texts
    assert "You are now on level 2 of 3." in texts
    assert any(
        isinstance(e, LevelChangeEvent) and e.lev == 2 and e.first_visit for e in ev
    )
    assert w.turn == 1
    # level 1 is parked with its monsters still there
    assert set(w.levels) == {1}
    assert sum(1 for m in w.actors.values() if not m.is_hero and m.lev == 1) == 9
    # climb back up from the up stairs
    ev = step(w, StairsCommand(up=True), random.Random(42))
    assert w.lev == 1
    assert w.hero.pos == LEVEL1_DN_STAIRS
    assert w.hero.lev == 1
    texts = [e.text for e in ev if isinstance(e, MessageEvent)]
    assert "You climb up the stairs." in texts
    # the return is not a first visit: no level-number line
    lvc = [e for e in ev if isinstance(e, LevelChangeEvent)]
    assert lvc == [LevelChangeEvent(lev=1, first_visit=False)]
    assert "You are now on level 1 of 3." not in texts
    # level 2 is parked now, its state intact
    assert set(w.levels) == {2}
    assert sum(1 for m in w.actors.values() if not m.is_hero and m.lev == 2) == 9


def _stair_world(hero_pos=(6, 4)):
    """A 12x8 all-floor world with a single down stair at (6, 3);
    max_lev 2 so a descent would generate.

    The port derives the stairway list from the map tile here, which is
    the reverse of C: ``mkstairs`` calls ``stairway_add()`` and then
    stamps ``levl[x][y].typ = STAIRS`` / ``ladder = LA_DOWN`` (mklev.c
    2197-2200), and every query goes through ``stairway_at()``
    (stairs.c 39-47).  Hand-placing the tile and rebuilding is the
    port's shortcut for that pair of writes, not a C-reachable state on
    its own."""
    m = make_map()
    m.tiles[3][6] = Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_DOWN)
    w = make_world(map=m, hero=make_hero(pos=hero_pos))
    w.max_lev = 2
    rebuild_stairs(w)
    return w


def test_no_stairs_at_the_hero_tile_refuses():
    """With no stairway underfoot both commands refuse and nothing is
    generated.

    C: ``dodown`` looks the square up with ``stairway_at(u.ux, u.uy)``
    (do.c 1147) and, finding nothing (and no seen pit/hole to plunge
    into, no ``flags.autodig`` pick to dig with), prints
    ``You_cant("go down here%s.")`` and returns **ECMD_OK** -- a free
    action, no turn (do.c 1229-1239).  ``doup`` prints
    ``You_cant("go up here.")`` on the same ECMD_OK arm (1313-1316).
    (On a VIBRATING_SQUARE the down line grows a " yet", do.c 1235-1237,
    which the port does not model.)
    """
    w = _stair_world()  # the hero at (6, 4), the stair at (6, 3)
    ev = step(w, StairsCommand(up=False), SeqRng())
    assert w.lev == 1
    assert w.hero.pos == (6, 4)
    assert w.levels == {}  # no level generated
    assert not any(isinstance(e, LevelChangeEvent) for e in ev)
    assert any(
        isinstance(e, MessageEvent) and e.text == "You can't go down here." for e in ev
    )
    ev = step(w, StairsCommand(up=True), SeqRng())
    assert w.lev == 1
    assert not any(isinstance(e, LevelChangeEvent) for e in ev)
    assert any(
        isinstance(e, MessageEvent) and e.text == "You can't go up here." for e in ev
    )


def test_up_on_the_level_one_down_stairs_refused():
    """Standing on a DOWN stair, '<' refuses.

    C: ``doup``'s first stair test is ``if (!stway || (stway &&
    !stway->up))`` -- one arm covers both "no stair" and "wrong
    direction" -- printing "You can't go up here." and returning
    ECMD_OK (do.c 1313-1316).  Depth 1 never has an up stair anyway
    (mklev.c 2274).
    """
    w = _stair_world(hero_pos=(6, 3))
    ev = step(w, StairsCommand(up=True), SeqRng())
    assert w.lev == 1
    assert w.levels == {}
    assert not any(isinstance(e, LevelChangeEvent) for e in ev)
    assert any(
        isinstance(e, MessageEvent) and e.text == "You can't go up here." for e in ev
    )


def test_down_on_the_bottom_level_refused():
    """A down stair on the BOTTOM level still refuses '>'.

    This state is unreachable in C: ``mkstairs`` returns early when
    ``dunlev(&u.uz) == dunlevs_in_dungeon(&u.uz)`` for a down stair
    (mklev.c 2192-2193), so generation never leaves one there, and
    ``dodown`` has no bottom-level test -- its refusals are about the
    hero, not the depth.  The message the port prints here is therefore
    its own guard, matching the wording of the "no stair underfoot" arm
    (do.c 1235-1239).
    """
    w = _stair_world(hero_pos=(6, 3))
    w.lev = 2  # the bottom (max_lev is 2)
    w.hero.lev = 2
    ev = step(w, StairsCommand(up=False), SeqRng())
    assert w.lev == 2
    assert w.levels == {}
    assert not any(isinstance(e, LevelChangeEvent) for e in ev)
    assert any(
        isinstance(e, MessageEvent) and e.text == "You can't go down here." for e in ev
    )


def test_port_stuck_timer_blocks_the_stairs():
    """The port's ``stuck`` (trap) timer refuses both stair commands.

    PORT MODEL: C has no such gate.  ``dodown`` never reads
    ``u.utrap``; ``doup`` reads it only to escape a pit (``climb_pit``,
    do.c 1308-1311); and ``goto_level`` calls ``reset_utrap(FALSE)``
    (do.c 1625) precisely because a trapped hero is allowed to leave
    the level.  C's "stuck" is ``u.ustuck`` -- a monster holding you --
    whose refusal is ``u_stuck_cannot_go()``: "You are being held, and
    cannot go down." / "... swallowed ..." / "... engulfed ..."
    (do.c 1109-1127), answered with ECMD_TIME (do.c 1221-1222).  The
    port's message is its own wording; the type docstring of
    ``Monster.stuck`` ("turns of stuck remaining (web / pit)") confirms
    it is the u.utrap counter, not u.ustuck.
    """
    w = _stair_world(hero_pos=(6, 3))
    apply_stuck(w, "player", 10, message=False)
    ev = step(w, StairsCommand(up=False), SeqRng())
    assert w.lev == 1
    assert w.levels == {}
    assert not any(isinstance(e, LevelChangeEvent) for e in ev)
    assert any(
        isinstance(e, MessageEvent)
        and e.text == "You are stuck and can't use the stairs."
        for e in ev
    )


def test_asleep_hero_ignores_the_stairs_command():
    """A sleeping hero never acts -- so no level change, no roll.

    C: ``fall_asleep()`` is ``nomul(<negative>)`` (timeout.c 951-973)
    and ``moveloop_core`` only calls ``rhack()`` when ``gm.multi >= 0``
    (allmain.c 516-538), so while asleep no command is read *at all*;
    the turn passes and the queued '>' is simply never executed.  The
    port's ``Monster.sleeping`` counter is the stand-in for that
    negative ``multi``.
    """
    w = _stair_world(hero_pos=(6, 3))
    w.hero.sleeping = 1
    ev = step(w, StairsCommand(up=False), SeqRng())
    assert w.lev == 1
    assert w.levels == {}
    assert not any(isinstance(e, LevelChangeEvent) for e in ev)


# ------------------------------------------------------------
# the arrival collision (C: u_collide_m) -- go_stairs direct, with
# a pre-parked level 2 so the descent draws only the collision roll
# ------------------------------------------------------------


def _stair_pos(m, want_dir) -> Pos:
    for y in range(m.height):
        for x in range(m.width):
            t = m.tiles[y][x]
            if t.typ == TerrainType.STAIRS and t.stair_dir == want_dir:
                return (x, y)
    raise AssertionError("no stair of the wanted direction")


def _free_adjacent(m, pos: Pos):
    out = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            p = (pos[0] + dx, pos[1] + dy)
            if m.in_bounds(p) and m.is_walkable(p):
                out.append(p)
    return out


def _world_on_the_level1_stairs(monster_on_arrival: bool):
    """A 3-level world with the hero at the level-1 down stair and a
    PRE-GENERATED (parked) level 2.  Parking is the C *revisit* case:
    ``goto_level`` generates a level only on its first arrival
    (``mklev()``, do.c 1700-1708) and otherwise reloads it from its
    level file (``getlev``, do.c 1709-1720), which reseeds the rng
    (``reseed_random``, rnd.c 288-295) rather than replaying the
    map-making draws.  With level 2 already parked, the whole descent
    below draws nothing but ``u_collide_m``'s ``rn2(2)``."""
    w = new_world(random.Random(42), levels=3)
    w.hero.pos = LEVEL1_DN_STAIRS
    m2 = generate_level(w, 2, random.Random(1234))
    w.levels[2] = m2  # parked: the descent below draws nothing
    up_pos = _stair_pos(m2, STAIR_UP)
    if monster_on_arrival:
        w.actors["goblin_l2"] = Monster(
            id="goblin_l2", name="Goblin", pos=up_pos, hp=8, max_hp=8, ac=7, lev=2
        )
    return w, m2, up_pos


def test_arrival_collision_even_moves_the_hero():
    """``!rn2(2)`` is TRUE when the draw is 0, and then the HERO is the
    one who steps aside.

    C ``u_collide_m`` (do.c 1436-1440):
    ``if (!rn2(2) && enexto(&cc, u.ux, u.uy, gy.youmonst.data) &&
    next2u(cc.x, cc.y)) u_on_newpos(cc.x, cc.y); else mnexto(...)``.
    SeqRng(2) makes rn2(2) return 0 (2 % 2), so this is the hero arm;
    the second preset is the square ``enexto`` would have rolled (in C
    that roll is a shuffled ring scan, and ``next2u`` allows anything
    within distu <= 2 -- you.h 558).  The monster keeps the stairs.
    """
    w, m2, up_pos = _world_on_the_level1_stairs(True)
    p = _free_adjacent(m2, up_pos)[0]
    mon = w.actors["goblin_l2"]
    ev = go_stairs(w, False, SeqRng(2, p))
    assert w.lev == 2
    assert w.hero.pos == p
    assert mon.pos == up_pos
    assert mon.alive
    assert any(
        isinstance(e, MessageEvent) and e.text == "You descend the stairs." for e in ev
    )


def test_arrival_collision_odd_moves_the_monster():
    """``rn2(2) != 0`` takes the ``else`` arm: the MONSTER is moved by
    ``mnexto(mtmp, RLOC_NOMSG)`` (do.c 1440) and the hero keeps the
    stairs.

    mnexto (mon.c 3960-3991) is ``enexto`` + ``rloc_to``: it wants a
    free adjacent square but "might place monst on far side of a wall
    or boulder", so the port's preset adjacent tile is the common case,
    not a guarantee.
    """
    w, m2, up_pos = _world_on_the_level1_stairs(True)
    p = _free_adjacent(m2, up_pos)[0]
    mon = w.actors["goblin_l2"]
    ev = go_stairs(w, False, SeqRng(1, p))
    assert w.lev == 2
    assert w.hero.pos == up_pos
    assert mon.pos == p
    assert mon.alive
    assert any(
        isinstance(e, MessageEvent) and e.text == "You descend the stairs." for e in ev
    )


# ------------------------------------------------------------
# cross-level isolation
# ------------------------------------------------------------


def test_cross_level_isolation():
    """On level 2: a wait does not tick / move level-1 monsters, and
    a level-1 actor is never returned from monster_at (decision 3).

    C has only one level in memory: ``goto_level`` writes the level out
    (``savelev``, do.c 1657) and the monsters of the old level are not
    in ``fmon`` at all, so ``m_at()`` can never see one -- and nothing
    on the new level can tick them.  (Pets adjacent to the hero are the
    exception and travel along: ``keepdogs(FALSE)``, do.c 1630-1631,
    which the port does not model.)
    """
    w = new_world(random.Random(42), levels=3)
    w.hero.pos = LEVEL1_DN_STAIRS
    step(w, StairsCommand(up=False), random.Random(42))
    assert w.lev == 2
    l1 = [
        (m.id, m.pos, m.stuck, m.sleeping)
        for m in w.actors.values()
        if not m.is_hero and m.lev == 1
    ]
    assert len(l1) == 9
    for m in (m for m in w.actors.values() if not m.is_hero and m.lev == 1):
        found = w.monster_at(m.pos)
        # a level-2 monster may share the coordinate, never the actor
        assert found is None or found.lev == 2
    step(w, WaitCommand(), random.Random(42))
    l1_after = [
        (m.id, m.pos, m.stuck, m.sleeping)
        for m in w.actors.values()
        if not m.is_hero and m.lev == 1
    ]
    assert l1_after == l1


def test_traps_and_items_filtered_by_level():
    """A level-1 trap / item at (7,4) is invisible from level 2 (no
    trigger, not in items_at) and live again after returning.

    C keeps the traps (``svl.level.traplist``) and the floor objects
    (``svl.level.objlist``) per level; both are saved with the level on
    the way out (savelev, do.c 1657) and restored by ``getlev``, so a
    level-2 hero standing on (7,4) has no trap there to trigger and no
    object there to see.  The two SeqRng presets are the port's own
    trap rolls (its trigger chance, then the damage); C's damage for
    the fall is ``losehp(Maybe_Half_Phys(rnd(adj_pit ? 3 : 6)),
    "fell into a pit", ...)`` plus ``set_utrap(rn1(6, 2), TT_PIT)``
    (trap.c 1923, 1953-1956).

    The step back onto (7,4) rides the after-a-move hook (PLAN-PICKUP
    decision 8 / phase F, Wave 40): the armor's class is ARMOR, outside
    the default ``pickup_types`` "$", so it is NOT auto-picked and stays
    on the floor (the pit's 10-turn ``stuck`` does not move it either).
    The fixture carries its REAL oclass: C's floor objects always do --
    the oclass-0 RANDOM placeholder's glyph is C's '\0', which
    ``strchr`` matches, so a class-less hand-built item would ride
    autopickup's placeholder arm (a fixture bug, not a port one).
    """
    m1 = make_map()
    m1.tiles[3][6] = Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_DOWN)
    it = Item(
        id="armor_1",
        otype=ObjectType.ARMOR,
        name="leather armor",
        oclass=int(ObjClass.ARMOR),
        pos=(7, 4),
        lev=1,
    )
    w = make_world(
        map=m1,
        hero=make_hero(pos=(6, 3)),
        traps=[Trap(id="trap_l1", trap_type=TrapType.PIT, pos=(7, 4), lev=1)],
        items=[it],
    )
    w.max_lev = 2
    rebuild_stairs(w)
    assert w.items_at((7, 4)) == [it]
    # onto level 2 (a plain floor map, parked by hand)
    m2 = make_map()
    w.levels[2] = m2
    w.map = m2
    w.lev = 2
    w.hero.lev = 2
    rebuild_stairs(w)
    assert w.items_at((7, 4)) == []
    # standing on the level-1 trap's coordinates: no trigger, no roll
    w.hero.pos = (6, 4)
    ev = step(w, MoveCommand(1, 0), SeqRng())
    assert w.hero.pos == (7, 4)
    assert not w.traps["trap_l1"].triggered
    assert not any(isinstance(e, TrapTriggeredEvent) for e in ev)
    # back on level 1: the same tile DOES trigger (the rolls are pinned)
    w.levels[2] = w.map
    w.map = m1
    w.lev = 1
    w.hero.lev = 1
    w.hero.pos = (6, 4)
    rebuild_stairs(w)
    ev = step(w, MoveCommand(1, 0), SeqRng(1, 3))  # 1 <= 30; pit 1d6=3
    assert w.hero.pos == (7, 4)
    assert w.traps["trap_l1"].triggered
    assert any(isinstance(e, TrapTriggeredEvent) for e in ev)
    assert w.items_at((7, 4)) == [it]
    # the armor is NOT auto-picked (class ARMOR is outside the default
    # pickup_types "$", Wave 40); the look line rides the same events
    assert it.carrier is None and it.pos == (7, 4)
    assert any(isinstance(e, MessageEvent) and "leather armor" in e.text for e in ev)


# ------------------------------------------------------------
# integration: the whole game with the stairs
# ------------------------------------------------------------


def test_full_game_with_stairs_is_deterministic():
    """Same seed + same commands => the same game, including the lazy
    level-2 generation on the shared rng stream (the test_demo
    pattern, extended with the stairs).

    The lazy generation matches C's shape: ``goto_level`` calls
    ``mklev()`` itself on the first arrival of a level (do.c 1700-1708),
    so the map-making draws happen mid-transition, on the live ``rn2``
    stream; only a *revisit* is reloaded from the level file
    (``getlev``, do.c 1709-1720) and draws nothing.
    """

    def play():
        rng = random.Random(42)
        w = new_world(rng, levels=3)
        out = []
        cmds = (
            [MoveCommand(0, -1)] * 8
            + [StairsCommand(up=False)]
            + [MoveCommand(1, 0), MoveCommand(0, 1), WaitCommand()]
            + [StairsCommand(up=True)]
            + [WaitCommand()]
        )
        for cmd in cmds:
            out.extend(step(w, cmd, rng))
        return (
            w.lev,
            w.hero.pos,
            w.turn,
            {m.id: (m.hp, m.pos, m.alive, m.lev) for m in w.actors.values()},
            [repr(e) for e in out],
        )

    assert play() == play()
