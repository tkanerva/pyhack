"""The stairs system: the multi-level dungeon, go down with '>' and
up with '<' (C: the cmd.c entries for '>' / '<' -> dodown() / doup()).

Port of the NetHack 5.0 C stairs (demo subset; the design and the
documented simplifications are PLAN-STAIRS.md):
  src/stairs.c   the stairway list (world.stairs, C: gs.stairs) + the
                 u_on_* placement helpers
  src/do.c       dodown() / doup() -> go_stairs(), the transition
                 goto_level(), the arrival collision u_collide_m()
  src/dungeon.c  next_level() / prev_level() (1507-1554) -- the
                 destination is the stairway's stway->tolev; a world
                 WITHOUT a topology keeps the linear world.lev +/- 1
                 derivation (the pre-phase-8 shape)
  src/mklev.c    mkstairs() / generate_stairs() -- the stair half
                 lives in core.worldgen.generate_level; the BRANCH
                 stair / portal (place_branch mklev.c 1694-1751 +
                 mkportal mkmaze.c 1463-1479) lives in core.mklev and
                 writes the stairway's tolev through the generation
                 list (phase 8 part 2)

Stairs are TERRAIN (Tile.typ == STAIRS + Tile.stair_dir, C:
levl[x][y].typ == STAIRS + the levl[x][y].ladder LA_UP/LA_DOWN mask)
plus per-level STAIRWAY RECORDS (world.stairs), rebuilt on every
level entry (rebuild_stairs scans the map's STAIRS tiles -- the demo
equivalent of the stairway_add calls in mkstairs / restore.c, after
the stairway_free_all of goto_level).  Levels are generated on first
visit (worldgen.generate_level, C: mklev()) and kept in memory
afterwards (world.levels, the getlev() equivalent: "coming back up"
restores everything exactly).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Iterable, List, Optional

from .events import Event, GameOverEvent, LevelChangeEvent, MessageEvent
from .ball import placebc, punished, unplacebc
from .hacklib import is_stuck
from .types import (
    DLevel,
    Branch,
    Monster,
    Pos,
    STAIR_UP,
    Stairway,
    TerrainType,
    World,
)
from .vision import vision_recalc, vision_reset

# local import (cycle: dungeon <- stairs would cycle through worldgen;
# the branch readers are pure topology functions): Is_branchlev +
# on_level, the tolev resolution of rebuild_stairs / go_stairs
from .dungeon import is_branchlev, on_level


def rebuild_stairs(world: World) -> None:
    """Rebuild world.stairs from the current level's STAIRS tiles.

    C: the gs.stairs list holds only the current level's stairways --
    stairway_free_all() in goto_level, re-added by the stairway_add
    calls of mkstairs (new level) / getlev's restore (old level).
    The demo rebuilds it by scanning the map (the stair_dir carries
    the up/down half of the C record).

    When the world carries a topology (world.dungeons), every staircase
    gets its C stway->tolev (phase 8 part 2), resolved PER STAIRCASE
    the way C's own callers do (C's gs.stairs is rebuilt on every
    level entry and every record carries its own dest):

      - the BRANCH staircase: the branch record whose end1 or end2 IS
        this level (Is_branchlev, dungeon.c 1474-1484) -- the
        staircase leads to the branch's OTHER end (C's mkstairs passes
        the branch's dest to stairway_add, mklev.c 2162-2201; C's
        stairway_find_from, do.c 1614-1629, reads the SAME pairing on
        the way back up);
      - a PLAIN staircase: the linear dlevel +/- 1 derivation in the
        CURRENT dungeon (C's mklev's own up / down mkstairs calls pass
        the hero's level).

    A level that IS a branch end has BOTH kinds: the branch staircase
    (the one place_branch made) AND the regular stairs -- the branch
    pairing applies to the branch staircase only.  The port cannot tell
    the two apart from the tile alone (C's records know), so the
    branch pairing rides the staircase in the branch's OWN direction
    (C 1737-1738: goes_up = end1_up on end1, !end1_up on end2 -- the
    end1_up False branch's staircase goes DOWN, its True branch's goes
    UP).  The demo's hand-built stairs (the fixed level-1 down
    staircase) and the generated regular stairs keep the linear answer
    -- the named divergence at the site.
    """
    stairs: List[Stairway] = []
    topo = bool(world.dungeons)
    br: Optional[Branch] = None
    if topo:
        br = is_branchlev(world, DLevel(dnum=world.uz.dnum, dlevel=world.lev))
    for y in range(world.map.height):
        for x in range(world.map.width):
            tile = world.map.tiles[y][x]
            if tile.typ == TerrainType.STAIRS:
                up = tile.stair_dir == STAIR_UP
                stair = Stairway(pos=(x, y), up=up)
                if topo:
                    stair = replace(stair, tolev=_stair_tolev(world, br, up))
                stairs.append(stair)
            elif tile.typ == TerrainType.LADDER:
                # C: stairway_add's isladder half (des.ladder, sp_lev.c
                # 4201-4217)
                stair = Stairway(
                    pos=(x, y), up=tile.stair_dir == STAIR_UP, is_ladder=True
                )
                if topo:
                    stair = replace(stair, tolev=_stair_tolev(world, br, stair.up))
                stairs.append(stair)
    world.stairs = stairs


def stairway_find_dir(stairs: Iterable[Stairway], up: bool) -> Optional[Stairway]:
    """C: stairway_find_dir (stairs.c 78-86) -- the first stairway in the
    generation list going the given direction (None when there is none).

    C walks the gs.stairs linked list and answers the first record whose
    ``up`` matches; the port's world.stairs is the list in the same
    order.
    """
    for stair in stairs:
        if stair.up == up:
            return stair
    return None


def _stair_tolev(world: World, br: Optional[Branch], up: bool) -> Optional[DLevel]:
    """The staircase's destination (C: stway->tolev), resolved per
    staircase: the branch pairing when this staircase IS the branch's
    (the up one on end1 when end1_up, the down one on end2 -- the
    branch's own direction), else the linear derivation (dlevel +/- 1
    in the current dungeon, C's mklev up / down mkstairs)."""
    if br is not None:
        on_end1 = on_level(world.uz, DLevel(br.dnum1, br.dlevel1))
        is_branch_stair = (on_end1 and up == br.end1_up) or (
            not on_end1 and up != br.end1_up
        )
        if is_branch_stair:
            if on_end1:
                return DLevel(br.dnum2, br.dlevel2)
            return DLevel(br.dnum1, br.dlevel1)
    dlevel = world.lev + 1 if not up else world.lev - 1
    if 1 <= dlevel <= world.max_lev:
        return DLevel(dnum=world.uz.dnum, dlevel=dlevel)
    return None


def _stairway_at(world: World, pos: Pos) -> Optional[Stairway]:
    """C: stairway_at -- the staircase under the hero, if any."""
    for s in world.stairs:
        if s.pos == pos:
            return s
    return None


def _monster_at(world: World, pos: Pos) -> Optional[Monster]:
    """The live NON-hero monster on `pos` on the current level.

    C: m_at -- the hero is not in the monster list, so at the hero's
    own tile World.monster_at (an actor scan) cannot be used.
    """
    for m in world.actors.values():
        if m.alive and not m.is_hero and m.lev == world.lev and m.pos == pos:
            return m
    return None


def _free_adjacent(world: World, pos: Pos) -> List[Pos]:
    """Walkable, unoccupied tiles on the Chebyshev-1 ring of `pos`
    (C: enexto / mnexto; the demo ring -- C's mnexto searches a wider
    ring, PLAN-STAIRS.md §4)."""
    opts: List[Pos] = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            p = (pos[0] + dx, pos[1] + dy)
            if world.map.is_walkable(p) and _monster_at(world, p) is None:
                opts.append(p)
    return opts


def _u_collide_m(world: World, mon: Monster, rng) -> None:
    """C: do.c u_collide_m -- a monster shares the hero's arrival
    spot.  50/50 (C: rn2(2), demo: rng.randint(1, 2)): even -> move
    the hero to a random free adjacent tile (C: enexto + next2u),
    odd -> move the monster to a random free adjacent tile (C:
    mnexto, the demo ring).  If the monster still shares the tile
    after the move it is dropped (C: rloc then m_into_limbo; the
    demo has no limbo -- alive=False, no message, PLAN-STAIRS.md §4).
    """
    moved = False
    if rng.randint(1, 2) % 2 == 0:
        opts = _free_adjacent(world, world.hero.pos)
        if opts:
            world.hero.pos = rng.choice(opts)
            moved = True
    if not moved:
        opts = _free_adjacent(world, mon.pos)
        if opts:
            mon.pos = rng.choice(opts)
    if _monster_at(world, world.hero.pos) is not None:
        mon.alive = False


def goto_level(world: World, target, at_stairs: bool, rng) -> List[Event]:
    """C: do.c goto_level (demo subset) -- the level transition.

    Order mirrors C: (1) the on_level / range guard, (2) save the
    old level (park it in world.levels -- C's savelev writes the
    level file; the demo keeps the object), (3) set the level (C: u.uz,
    which the generators read as the depth), (4) first visit ->
    generate (C: mklev()) else take the parked map back (C:
    getlev()), (5) rebuild the stairways (C: stairway_free_all +
    re-add), (6) hero placement on the matching
    staircase (C: u_on_dnstairs when going up, u_on_upstairs when
    going down -- the stairs back toward the level you came from),
    (7) the arrival collision (C: u_collide_m), (8) the vision
    reset + recalc (C: vision_reset + docrt), (9) the events
    (LevelChangeEvent + the C message lines, verbatim).

    Everything else in the C goto_level (endgame / quest / knox
    branches, the mysterious force, regions, timers, migration,
    shops, fall damage, auto-pickup) is out of scope
    (PLAN-STAIRS.md §4/§5).
    """
    events: List[Event] = []
    # C: if (on_level(newlevel, &u.uz)) return; the stair checks of
    # go_stairs keep the destination in range -- this is the belt
    # C: newlevel is a d_level (dnum + dlevel); the port accepts the
    # DLevel form (the branch-aware transitions, next_level / prev_level
    # dungeon.c 1507-1554) AND the plain dlevel (the demo / mklev
    # callers -- the pre-phase-8 shape, dnum stays world.uz.dnum).
    if isinstance(target, DLevel):
        target_lev = target.dlevel
        target_dnum = target.dnum
    else:
        target_lev = target
        target_dnum = world.uz.dnum
    if not 1 <= target_lev <= world.max_lev or (
        target_dnum == world.uz.dnum and target_lev == world.lev
    ):
        return events

    # local import: core.worldgen imports this module (rebuild_stairs)
    from .worldgen import generate_level

    old_lev = world.lev
    up = target_lev < old_lev
    # C: goto_level's do.c 1649 -- update_mlstmv() BEFORE savelev
    # (1657): "current monsters are becoming inactive".  The stamp is
    # what lets the revisit catchup below measure the time away.
    from .monmove import update_mlstmv  # local import: cycle (monmove <- stairs)

    update_mlstmv(world)
    if punished(world):
        # C: do.c 1624 -- the ball and chain come off the map before the
        # level is saved (they are placed again on arrival, 1820-1821)
        unplacebc(world)
    world.levels[old_lev] = world.map  # C: savelev
    # C sets u.uz BEFORE it makes the level (`u.uz.dlevel = newlevel...`
    # then the getlev()-fails-so-mklev() path), which matters because the
    # level generators read the depth: rndmonst_adj()s difficulty band,
    # mkgolds amount and mkobjs erosion all go through
    # rules.level_difficulty(), and that is the level being *built*.
    # Without this the first visit to level N would be stocked as if it
    # were level N-1.
    world.lev = target_lev
    # C: u.uz = newlevel (the topology pair, dungeon.h 27-30) -- the
    # branch transitions move the dnum WITH the dlevel (phase 8 part
    # 2).  world.lev stays the CURRENT dungeon's dlevel (every level
    # keyed system -- world.levels, the actors, the traps -- keys on
    # the plain number; the port's stand-in for C's per-dungeon level
    # arrays, named divergence).
    world.uz = DLevel(dnum=target_dnum, dlevel=target_lev)
    world.hero.lev = target_lev
    # C: do.c 1685-1692 -- the deepest level reached marker (the
    # dungeon's dunlev_ureached, read by deepest_lev_reached / the
    # amulet difficulty arm): a NON-builds-up dungeon records the
    # MAXIMUM dlevel reached; a builds-up dungeon records the MINIMUM
    # (the deepest point of the climb).  The port updates it on every
    # level entry (C updates it in goto_level's own tail); the
    # builds_up read goes through core.dungeon (the topology's own
    # predicate -- imported lazily: stairs <- dungeon would cycle).
    if world.dungeons:
        from .dungeon import builds_up

        d = world.dungeons[world.uz.dnum]
        if not builds_up(world, world.uz):
            if target_lev > d.dunlev_ureached:
                d.dunlev_ureached = target_lev
        else:
            if d.dunlev_ureached == 0 or target_lev < d.dunlev_ureached:
                d.dunlev_ureached = target_lev
    first_visit = target_lev not in world.levels
    m = world.levels.get(target_lev)
    if m is None:
        m = generate_level(world, target_lev, rng)  # C: mklev()
    else:
        del world.levels[target_lev]  # C: getlev()
        # C: the restore.c 1238-1254 getlev loop -- "regenerate
        # monsters while on another level": every monster of the level
        # being taken back catches up for the elapsed time
        # (mon_catchup_elapsed_time, dog.c 630-727).  C's elapsed is
        # `svm.moves - svo.omoves` (restore.c 1143); the port's move
        # clock is the per-monster `lastmove` (update_mlstmv stamped
        # it on the way out), gated by C's own `mlstmv < moves - 1`
        # (dog.c 494's shape).  C's pet hunger-clock shift
        # (restore.c 1252-1253, `EDOG->hungrytime -= elapsed`) rides
        # first, in C's order.
        # SKIP: restore.c 1256-1258 — needs poly — restore_cham (PLAN-CATCHUP.md §2)
        # SKIP: restore.c 1260-1261 — needs revisit-stream — the hider's re-hide rnd(10) lottery (a draw per monster per revisit would move every pinned stream; PLAN-CATCHUP.md §2)
        elapsed = world.turn - 1
        for parked in world.actors.values():
            if parked.is_hero or not parked.alive or parked.lev != target_lev:
                continue
            if parked.edog is not None and parked.edog.hungrytime:
                parked.edog.hungrytime -= elapsed  # C 1252-1253
            nmv = elapsed - parked.lastmove
            if nmv > 0:
                from .monmove import mon_catchup_elapsed_time

                mon_catchup_elapsed_time(world, parked, nmv, rng)
    world.map = m

    rebuild_stairs(world)

    if at_stairs:
        # C: u_on_dnstairs (going up) / u_on_upstairs (going down) --
        # the destination's staircase back toward the level you came
        # from.  The matching stair always exists in the main dungeon
        # (the C stairway_find_from reverse lookup is unneeded,
        # PLAN-STAIRS.md §2.4).
        want_up = not up
        stair = next((s for s in world.stairs if s.up == want_up), None)
        assert stair is not None, "no matching staircase on the new level"
        world.hero.pos = stair.pos
        world.stairs = [
            replace(s, traversed=True) if s is stair else s for s in world.stairs
        ]  # C: u_traversed

    # C: if ((mtmp = m_at(u.ux, u.uy)) != 0) u_collide_m(mtmp);
    mon = _monster_at(world, world.hero.pos)
    if mon is not None:
        _u_collide_m(world, mon, rng)

    if punished(world):
        # C: do.c 1820-1821 -- the ball and chain are put back down on
        # the new level (they were unplaced by the level change)
        placebc(world)

    # C: vision_reset() + docrt() (the full recalc)
    vision_reset(world)
    vision_recalc(world)

    events.append(LevelChangeEvent(lev=target_lev, first_visit=first_visit))
    # the C message lines, verbatim (the demo log keeps them plain)
    events.append(
        MessageEvent("You climb up the stairs." if up else "You descend the stairs.")
    )
    if first_visit:
        events.append(
            MessageEvent(f"You are now on level {target_lev} of {world.max_lev}.")
        )
    # C: do.c 2003 -- the stair landing is a pickup(1) square too:
    # spoteffects' autopickup + look tail (hack.c 3381's twin), so
    # gold lying on the arrival square is taken silently and the look
    # line rides the same events (PLAN-PICKUP phase F, Wave 40).
    # C's other goto_level tails (regions, migration, fall damage
    # above) are out of scope (PLAN-STAIRS.md §4/§5).
    from .pickup import after_hero_move  # local import: cycle (pickup <- worldgen)

    events += after_hero_move(world, rng)
    # the demo's goal: the bottom level is the win (decision 4.8)
    if target_lev == world.max_lev:
        world.over = True
        events.append(
            GameOverEvent(
                victory=True, reason="You have reached the bottom of the " "dungeon!"
            )
        )
    return events


def go_stairs(world: World, up: bool, rng) -> List[Event]:
    """C: do.c dodown() (up=False, the '>' command) / doup()
    (up=True, the '<' command) -- the demo subset: the stair lookup
    + the refusals, then the transition through C's next_level /
    prev_level (dungeon.c 1507-1554): the destination is the
    stairway's stway->tolev; a world WITHOUT a topology keeps the
    linear world.lev +/- 1 derivation (the pre-phase-8 shape).

    A refused stair command still consumes a turn (house rule:
    step() always advances the turn -- C distinguishes ECMD_OK from
    ECMD_TIME, pyhack does not, same as the scroll port).
    """
    hero = world.hero
    stair = _stairway_at(world, hero.pos)
    # C: doup refuses on !stway || !stway->up; dodown's plain refusal
    # (the hole / trap door / autodig branches are dropped, §4)
    if up:
        if stair is None or not stair.up:
            return [MessageEvent("You can't go up here.")]
    else:
        if stair is None or stair.up:
            return [MessageEvent("You can't go down here.")]
    # C: u_stuck_cannot_go
    if is_stuck(hero):
        return [MessageEvent("You are stuck and can't use the stairs.")]
    if up:
        # C: prev_level (1528-1554) -- the up-dungeon-branch arm
        # (1537-1547): an up staircase whose tolev is in ANOTHER
        # dungeon takes the branch; the level-1 escape check
        # (done(ESCAPED), 1541-1542) is the endgame, unported (the
        # amulet / escape do not exist yet); the port's stand-in
        # refuses the transition instead.
        if stair.tolev is not None and stair.tolev.dnum != world.uz.dnum:
            if (
                world.uz.dnum == 0
                and world.uz.dlevel == 1
                and not _u_have_amulet(world)
            ):
                # C: done(ESCAPED) -- the port refuses (named at the
                # site: the endgame is out of scope)
                return [MessageEvent("You can't go up here.")]
            return goto_level(world, stair.tolev, True, rng)
        target = world.lev - 1
        if not 1 <= target <= world.max_lev:
            return [MessageEvent("You can't go up here.")]
        return goto_level(world, target, True, rng)
    # C: next_level (1507-1525) -- the tolev arm (1516-1519): the
    # destination is the staircase's tolev; the linear arm (1520-1524)
    # is dlevel + 1 in the current dungeon.
    if stair.tolev is not None:
        return goto_level(world, stair.tolev, True, rng)
    target = world.lev + 1
    if not 1 <= target <= world.max_lev:
        # C: the bottom level has no down stairs and level 1 no up
        # stairs, so the lookup above already refuses in the main
        # dungeon; this keeps the guard total for constructed worlds
        return [MessageEvent("You can't go down here.")]
    return goto_level(world, target, True, rng)


def _u_have_amulet(world: World) -> bool:
    """C: u.uhave.amulet -- the amulet of Yendor does not exist yet
    (the endgame is out of scope), so the port answers False (the
    prev_level escape-check's stand-in, named at the site)."""
    return False
