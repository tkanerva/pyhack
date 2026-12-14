"""Pet movement: dog_move (src/dogmove.c 979-1360) and its goal /
food helpers.

Wave 73: the dog_move pet arm of C's ``m_move()`` (monmove.c 1774-1777)
-- a TAMED monster (``mtmp->mtame``) gets special treatment and runs
``dog_move`` instead of the generic selection loop.  ``mmove`` (core.
monmove) routes here; the returned ``(mmoved, events)`` is C's
``postmov(mtmp, ptr, omx, omy, dog_move(mtmp, after), ...)`` shape --
the port's postmov tail (the door arm + the pickup tail, monmove.c
1509-1690) runs on the result, and the walk arms carry C's postmov
mintrap (1509) themselves (the port's ``check_traps``, Wave 72's
model).

C provenance (the spans this module owns, verified against the clone):

  src/dogmove.c dog_move() 979-1360, dog_goal() 485-649
  src/dog.c     dogfood() 999-1059 (the live subset)
  src/monmove.c the pet arm 1774-1777

The PORT MODEL (the standing rule: C is the ground truth for the
player-observable behaviour; the internal C structures get Pythonic
stand-ins):

  - C's ``edog`` structure (dog.h: hungrytime / mhpmax_penalty /
    apport / whistletime / ogoal / dropdist / droptime) has NO port
    state.  The pet wave ports the dog move SHAPE with the edog reads
    reduced: ``dog_hunger``'s starvation (hungrytime), ``dog_invent``'s
    apport drop-and-fetch lottery, the ``whistletime`` whappr arm and
    the ``ogoal`` memory are NAMED SKIPS (each with its span below).
  - C's ``mtrack`` backtracking arm (1248-1254) is dead (no tracking
    state); the leash arms (1095, 1201-1203, 1239, 1283-1286, 1324-
    1357) are dead (no leash); the steed arms (1018-1023, 497-498) are
    dead (no steeds).
  - C's ``dog_eat`` is the port's ``_m_consume_obj`` stand-in for the
    pet (the corpse-quality gate is ``dogfood``, the eat line and the
    consume are the Wave-70 shape).
  - C's ``best_target`` / ``pet_ranged_attk`` arms (1139-1146, 1275)
    are named skips (the pet's ranged attack needs the throw waves'
    monster-target kit; a pet with no kit draws nothing).
  - C's ``u.usteed`` / ``u.uswallow`` heads (1018-1027) are dead.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import Event, MessageEvent
from .hacklib import dist2, distmin, is_blind
from .mondata import (
    carnivorous,
    flesh_petrifies,
    haseyes,
    herbivorous,
    is_rider,
    resists_ston,
    touch_petrifies,
    vegan,
)
from .monst import M1_SEE_INVIS, MONS, MS_GUARDIAN, MS_LEADER, PM_NAMES
from .objects import O, ObjClass
from .place import could_reach_item
from .types import Item, Monster, Pos, TerrainType, World

# C: dogmove.c 11-12 -- the starvation constants (dog_hunger's arms;
# the port's dog_hunger is a named skip, but the constants document
# the C's DOG_WEAK / DOG_STARVE spans).
DOG_WEAK = 500
DOG_STARVE = 750

# C: dogmove.c 512 -- the goal-search radius (the same SQSRCHRADIUS as
# m_search_items; core.monmove owns its copy, this is dog_goal's own).
SQSRCHRADIUS = 5

# C: mextra.h 161-170 -- the dogfood quality ranking (the lower the
# better).  The port's dogfood returns these ranks.  C's UNDEF is 6
# (NOT -1): a non-food item ranks WORSE than TABU, so dog_goal's
# `otyp > gg.gtyp || otyp == UNDEF` skip (535) rejects it -- the port
# keeps C's ordering exactly (the first draft's UNDEF = -1 made a
# TABU / POISON item the goal; the C-faithful reading is this table).
DOGFOOD = 0
CADAVER = 1
ACCFOOD = 2
MANFOOD = 3
APPORT = 4
POISON = 5
UNDEF = 6
TABU = 7

# C: dogmove.c 1132 / 1136 -- the floating-eye / cube pmidx tests (the
# anchor set stops short of them; the house idiom resolves them from
# the recorded C ordering).
PM_FLOATING_EYE = PM_NAMES.index("floating eye")
PM_GELATINOUS_CUBE = PM_NAMES.index("gelatinous cube")

# C: monst_defs NORMAL_SPEED (the return-attack accumulator's spend
# unit, monmove.c 2105-2117) -- the dogmove return-attack arm reads it.
from .monst_defs import NORMAL_SPEED  # noqa: E402  (import-after-use order)


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1 (the house duck-typed adapter)."""
    return rng.randint(0, n - 1)


def dogfood(world: World, mon: Monster, item: Item, rng) -> int:
    """C: dog.c#dogfood (999-1059) -- the quality rank of an item of
    food for this monster; the LOWER the better.  Returns the rank
    (UNDEF = not food, APPORT = carry-worthy, TABU / POISON = refuse).

    The live subset (the named skips are in the module docstring):
    the opoisoned head (the port's Item has no opoisoned -- the arm is
    dead, the standing note), the ``obj_resists(obj, 0, 95)`` lottery
    (no artifacts; the port's obj_resists shape -- a roll of 0..94
    RESISTS at the 95% chance), the FOOD_CLASS corpse / egg / tin rows
    (the Rider / flesh-petrifies arms), the carnivore / herbivore
    gate, and the per-otyp switch (the port's food rows: corpse,
    carrot, pancake).  The ghoul arm (1047-1056) is dead for the
    port's fixtures (no ghoul pet) but kept for fidelity.

    ``starving`` reads the edog ``mhpmax_penalty`` (the named skip --
    the port's Monster has no such field), so the starving-pet arms
    are dead; ``mblind`` reads the monster's own blind counter (the
    port's per-monster blindness).
    """
    ptr = mon.mdata
    assert ptr is not None
    # C 1006: the opoisoned arm -- dead (no Item.opoisoned)
    # C 1008-1009: the artifact / obj_resists head -- no artifacts; the
    # obj_resists(0, 95) lottery is C's
    from .mkobj import obj_resists  # local import: mkobj reads no cycle

    if obj_resists(world, item, 0, 95, rng):
        return TABU if item.cursed else APPORT
    # C 1011: the oclass switch -- the port reads the row's class
    row = None
    if item.otyp:
        from .objects import OBJECTS  # local import: objects reads no cycle

        row = OBJECTS[item.otyp]
    if row is None or int(row.oclass) != int(ObjClass.FOOD):
        # C's switch has no arm for a non-food row -> the UNDEF tail
        return UNDEF
    fx = item.corpsenm if item.otyp in (int(O.CORPSE), int(O.TIN), int(O.EGG)) else -1
    fptr = MONS[fx] if fx >= 0 else None
    # C 1021-1022: a Rider corpse is taboo
    if item.otyp == int(O.CORPSE) and fptr is not None and is_rider(fptr):
        return TABU
    # C 1023-1026: a petrifying corpse / egg poisons a non-resister
    if (
        item.otyp in (int(O.CORPSE), int(O.EGG))
        and fptr is not None
        and flesh_petrifies(fptr)
        and not resists_ston(ptr)
    ):
        return POISON
    # C 1035-1036: a non-carnivore / non-herbivore eats food as APPORT
    # (or refuses a cursed one)
    carni = carnivorous(ptr)
    herbi = herbivorous(ptr)
    if not carni and not herbi:
        return UNDEF if item.cursed else APPORT
    # C 1038-1042: the starving / blind arms -- starving is dead (no
    # edog mhpmax_penalty); the blind arm (C 1042's `mblind`) reads the
    # monster's blind counter and is dead for the port's fixtures (a
    # blind pet's carrot arm is the C 1041 comment's case; the port's
    # food rows below do not read mblind yet)
    # C 1047-1056: the ghoul arm -- dead for the port's fixtures (no
    # ghoul pet); the arms below are the generic food rows
    if item.otyp == int(O.CORPSE):
        # C 1058+: the corpse switch -- a vegan corpse is fine for a
        # herbivore; a carnivore eats a non-vegan corpse
        if fptr is not None and vegan(fptr):
            return DOGFOOD if herbi else (ACCFOOD if carni else UNDEF)
        return DOGFOOD if carni else UNDEF
    if item.otyp in (int(O.CARROT), int(O.PANCAKE)):
        return DOGFOOD  # C: the carrot / pancake are the universal dog food
    return UNDEF


def dog_goal(
    world: World, mon: Monster, after: int, udist: int, rng
) -> Tuple[int, Pos]:
    """C: dogmove.c#dog_goal (485-649) -- the dog's goal and its
    desire to approach the hero.  Returns ``(appr, goal)`` -- C's
    ``gg.gtyp / gg.gx / gg.gy`` globals become the returned goal and
    C's return value becomes `appr`.

    The live subset: the food scan (the SQSRCHRADIUS window, the
    dogfood rank, the cursed skip, the could_reach_item gate), the
    follow-player arm (the udist / mflee / confused arms, the stairs /
    dog-food-in-pack closers, the IS_ROOM / rn2(4) arm), and the
    ``mconf -> appr = 0`` tail.

    The named skips: the ``ogoal`` memory (624-641 -- the dog walks to
    a remembered hero square; the port has no per-monster memory), the
    ``do_clear_area`` FARAWAY walk (630-641 -- dead with ogoal), the
    ``in_masters_sight`` / ``dog_has_minvent`` gates (552-561 -- the
    apport goal arm is dead, no edog), the steed head (497-498 -- no
    steeds), the magic-portal closer (594-604 -- dead, no portals).
    """
    hero = world.hero
    goal: Pos = hero.pos  # C's gg.gx / gg.gy default: the hero
    # C 516-517: gg.gtyp = UNDEF -- "no goal as yet"; a real food rank
    # (0..5) beats it, UNDEF (6) / TABU (7) never do (C 535's skip).
    best_rank = UNDEF
    x, y = mon.pos
    min_x = max(1, x - SQSRCHRADIUS)
    max_x = min(world.map.width - 1, x + SQSRCHRADIUS)
    min_y = max(0, y - SQSRCHRADIUS)
    max_y = min(world.map.height - 1, y + SQSRCHRADIUS)
    for item in world.items.values():
        if item.pos is None or item.lev != world.lev:
            continue
        nx, ny = item.pos
        if not (min_x <= nx <= max_x and min_y <= ny <= max_y):
            continue
        otyp = dogfood(world, mon, item, rng)
        # C 535: skip inferior goals (an UNDEF / TABU item is never a
        # goal; the cursed skip below rejects a cursed food)
        if otyp > best_rank or otyp == UNDEF:
            continue
        # C 538-540: avoid cursed items (the starving arm is dead -- no
        # edog mhpmax_penalty)
        if item.cursed:
            continue
        # C 542-544: skip unreachable goals
        if not could_reach_item(world, mon, (nx, ny)):
            continue
        # C 545-551: a real food goal replaces the running best
        if otyp < MANFOOD:
            if otyp < best_rank or dist2((nx, ny), (x, y)) < dist2(goal, (x, y)):
                goal = (nx, ny)
                best_rank = otyp
    # C 568-608: the follow-player arm -- when no food goal was set
    # (gtyp == UNDEF) or the goal is not DOGFOOD / APPORT (and the dog
    # is not hungry -- the hungrytime arm is dead, no edog), the goal
    # IS the hero and appr is computed
    if best_rank == UNDEF or (best_rank != DOGFOOD and best_rank != APPORT):
        goal = hero.pos
        if after and udist <= 4:
            # C 573-574: the `u_at(gg.gx, gg.gy)` abort -- the hero is
            # on the goal square and the dog is close: abort the move
            return -2, goal
        # C 575: appr = (udist >= 9) ? 1 : (mflee) ? -1 : 0
        appr = 1 if udist >= 9 else (-1 if mon.mflee else 0)
        if udist > 1:
            # C 576-580: the IS_ROOM / rn2(4) arm -- C's IS_ROOM(typ)
            # is the TERRAIN test `(typ) >= ROOM` (rm.h 126: ROOM,
            # STAIRS, furniture..), NOT the roomno field; the port
            # reads the hero's square's terrain.  The whappr / apport
            # arms are dead (no edog)
            tile = world.map.tile_at(hero.pos)
            if tile.typ >= TerrainType.ROOM or not _rn2(rng, 4):
                appr = 1
        # C 584-606: the stairs / dog-food-in-pack closers -- the
        # stairs arm reads the hero's tile (C's On_stairs: a STAIRS
        # terrain), the dog-food arm reads the hero's pack (the port's
        # inventory), the portal arm is dead (no magic portals)
        if appr == 0:
            if world.map.tile_at(hero.pos).typ == TerrainType.STAIRS:
                appr = 1
            else:
                for it in hero.inventory:
                    if dogfood(world, mon, it, rng) == DOGFOOD:
                        appr = 1
                        break
    else:
        appr = 1  # C 608: gtyp != UNDEF -- a food goal is approached
    # C 609-610: the confused tail
    if mon.confused:
        appr = 0
    return appr, goal


def dog_move(
    world: World, mon: Monster, rng, after: int = 0
) -> Tuple[int, List[Event]]:
    """C: dogmove.c#dog_move (979-1360) -- the pet's turn.  Returns
    ``(mmoved, events)`` -- C's MMOVE_* return code and the collected
    messages.  The caller (``mmove``) runs the postmov tail on the
    result.

    The live subset (the named skips are in the module docstring):
    the udist head (1016-1027 -- the steed / swallowed arms dead), the
    dog_invent eat head (1033-1038 -- the eat half is live, the apport
    half a named skip), the dog_goal call (1044-1046), the allowflags /
    mfndpos scan (1064-1065), the uncursedcnt pre-count (1071-1080),
    the should_displace pre-compute (1082-1083), the selection loop
    (1089-1269 -- the ALLOW_M attack arm with C's balk weight, the
    floating-eye / cube / petrifying skips, the ALLOW_MDISP
    displacement arm, the trap-avoid arm, the dogfood eat-and-move
    arm, the cursed-item avoid arm, the C 1256-1266 selection
    disjunction), and the newdogpos move (1278-1323 -- the ALLOW_U
    attack, the move + the do_eat tail + the postmov tail).
    """
    from .monmove import (  # local import: monmove imports this lazily
        ALLOW_M,
        ALLOW_MDISP,
        ALLOW_TRAPS,
        ALLOW_U,
        MMOVE_DIED,
        MMOVE_DONE,
        MMOVE_MOVED,
        MMOVE_NOTHING,
        _postmov_door,
        _should_displace,
        _undesirable_disp,
        mfndpos,
        mon_allowflags,
        monster_pickup_hook,
    )
    from .mhitm import mattackm  # local import: mhitm reads no cycle
    from .mhitu import M_ATTK_AGR_DIED, M_ATTK_DEF_DIED, M_ATTK_HIT
    from .traps import check_traps, t_at  # local import: traps reads no cycle

    hero = world.hero
    events: List[Event] = []
    # C 1006-1009: the non-pet head -- the caller gates on mtame, so
    # this is unreachable for the port (the impossible() arm)
    # C 1011-1014: the dog_hunger starvation head -- named skip (no
    # edog hungrytime)
    omx, omy = mon.pos
    udist = distmin(mon.pos, hero.pos)
    # C 1018-1023: the steed arms -- dead (no steeds)
    if not udist:
        # C 1024-1027: the swallowed-monster arm -- dead (no u.uswallow)
        return MMOVE_NOTHING, events
    # C 1033-1038: the dog_invent head -- the eat half is live (the
    # port's _m_consume_obj stand-in); the apport drop / fetch half is
    # a named skip (no edog).  A pet that eats on its square spends its
    # move (C's j == 1 -> newdogpos with no move).
    eat_events, ate = _dog_eat_on_square(world, mon, rng)
    events += eat_events
    if ate:
        return MMOVE_DONE, events
    # C 1040-1042: the whappr arm -- dead (no edog whistletime)
    # C 1044-1046: the dog_goal call
    appr, goal = dog_goal(world, mon, after, udist, rng)
    if appr == -2:
        return MMOVE_NOTHING, events
    # C 1048-1056: the Conflict arm -- dead (no conflict)
    # C 1064-1065: the allowflags + candidate scan
    allowflags = mon_allowflags(world, mon)
    poss, info = mfndpos(world, mon, allowflags)
    # C 1071-1080: the uncursedcnt pre-count -- the cursed-item avoid
    # arm's denominator (the port counts the uncursed, non-monster
    # squares; the monster-square skip mirrors C 1075-1076)
    uncursedcnt = 0
    for i, pos in enumerate(poss):
        blocker = world.monster_at(pos)
        if (
            blocker is not None
            and not blocker.is_hero
            and not (info[i] & ALLOW_M or info[i] & ALLOW_MDISP)
        ):
            continue
        if _cursed_object_at(world, pos):
            continue
        uncursedcnt += 1
    # C 1082-1083: the should_displace pre-compute
    better_with_displacing = _should_displace(world, mon, poss, info, goal)
    # C 1085-1269: the selection loop
    chcnt = 0  # C 1085
    chi = -1  # C 1086
    nix, niy = omx, omy  # C 1029-1030 (the newdogpos init)
    nidist = dist2((nix, niy), goal)  # C 1087's GDIST(nix, niy)
    do_eat = False
    eat_item: Optional[Item] = None
    for i, pos in enumerate(poss):
        # C 1094-1096: the leash arm -- dead (no leash)
        # C 1098-1100: the guardian-angel arm -- dead (no minions)
        # C 1102: the ranged_only flag -- dead (the best_target arm is
        # a named skip; a ranged-only foe is never skipped here)
        blocker = world.monster_at(pos)
        if blocker is not None and not blocker.is_hero and info[i] & ALLOW_M:
            # C 1104-1172: the ALLOW_M attack arm
            mtmp2 = blocker
            # C 1121: the balk weight -- the pet's audacity based on its
            # fraction of max HP
            ptr = mon.mdata
            assert ptr is not None
            balk = mon.m_lev + ((5 * mon.hp) // mon.max_hp) - 2
            mdef_ptr = mtmp2.mdata
            mdef_lev = mdef_ptr.mlevel if mdef_ptr is not None else 0
            if mdef_lev >= balk or mtmp2.mtame:
                # C 1123-1124: the level / both-tame skips (Conflict dead)
                continue
            # C 1126-1129: the low-HP / guardian / leader peaceful skip
            # (the max_passive_dmg arm is dead -- no passive damage
            # model; the MS_GUARDIAN / MS_LEADER arms read the row)
            if (
                (mon.hp * 4 < mon.max_hp)
                or (mdef_ptr is not None and mdef_ptr.msound == MS_GUARDIAN)
                or (mdef_ptr is not None and mdef_ptr.msound == MS_LEADER)
            ) and mtmp2.mpeaceful:
                continue
            # C 1132-1143: the floating-eye / cube / petrifying skips --
            # the ranged-only arms are dead (best_target is a named
            # skip), so a skip is a full skip (the `continue`)
            if (
                mdef_ptr is not None
                and mdef_ptr.pmidx == PM_FLOATING_EYE
                and _rn2(rng, 10)
                and not is_blind(mon)
                and haseyes(ptr)
                and not is_blind(mtmp2)
                and not bool(mdef_ptr.mflags1 & M1_SEE_INVIS)
            ):
                continue
            if (
                mdef_ptr is not None
                and mdef_ptr.pmidx == PM_GELATINOUS_CUBE
                and _rn2(rng, 10)
            ):
                continue
            if (
                mdef_ptr is not None
                and touch_petrifies(mdef_ptr)
                and not resists_ston(ptr)
            ):
                continue
            # C 1148-1149: the `after` arm -- the port's `after` is 0
            # (the dochug caller's shape), so this never fires
            if after:
                return MMOVE_NOTHING, events
            # C 1151-1153: the attack (gb.bhitpos / gn.notonhead are
            # dead -- no long worms; the target is the monster's square)
            mstatus, atk_events = mattackm(world, mon, mtmp2, rng)
            events += atk_events
            # C 1156-1157: the aggressor died
            if mstatus & M_ATTK_AGR_DIED:
                return MMOVE_DIED, events
            # C 1159-1170: the return attack -- the port's m_move_aggress
            # shape (the movement accumulator gate); C's gate here is
            # `rn2(4) && mtmp2->mlstmv != svm.moves && !onscary &&
            # monnear` (the mlstmv / onscary / monnear arms are dead /
            # the port's accumulator gate stands in)
            if (
                (mstatus & (M_ATTK_HIT | M_ATTK_DEF_DIED)) == M_ATTK_HIT
                and _rn2(rng, 4)
                and mtmp2.movement > _rn2(rng, NORMAL_SPEED)
            ):
                if mtmp2.movement > NORMAL_SPEED:
                    mtmp2.movement -= NORMAL_SPEED
                else:
                    mtmp2.movement = 0
                ret_status, ret_events = mattackm(world, mtmp2, mon, rng)
                events += ret_events
                # C 1168-1169: the defender (the original aggressor) died
                if ret_status & M_ATTK_DEF_DIED:
                    return MMOVE_DIED, events
            # C 1171: the attack ended the move
            return MMOVE_DONE, events
        if blocker is not None and not blocker.is_hero and info[i] & ALLOW_MDISP:
            # C 1173-1182: the ALLOW_MDISP displacement arm
            if better_with_displacing and not _undesirable_disp(world, mon, pos):
                from .mhitm import mdisplacem  # local import

                disp_events: List[Event] = []
                mstatus = mdisplacem(world, mon, blocker, False, rng, disp_events)
                events += disp_events
                if mstatus & M_ATTK_DEF_DIED:
                    return MMOVE_DIED, events
                return MMOVE_NOTHING, events
        # C 1184-1188: the kicked / soko avoid arms -- dead (no kicked
        # monster state, no sokoban)
        # C 1190-1212: the trap-avoid arm -- a pet avoids a SEEN trap
        # square (the 1/40 step-on-anyway coin is C's `rn2(40)`; the
        # port keeps it).  The leash whimper arm is dead (no leash).
        trap = t_at(world, pos)
        if trap is not None and info[i] & ALLOW_TRAPS and trap.seen:
            if _rn2(rng, 40):
                continue
        # C 1216-1236: the dogfood eat-and-move arm -- a pet walks onto
        # a food square and eats it (the `goto newdogpos` shape: the eat
        # is deferred to after the move, C 1320-1323)
        food_item = _dog_food_candidate(world, mon, pos, rng)
        if food_item is not None:
            nix, niy = pos
            chi = i
            do_eat = True
            eat_item = food_item
            # C 1233: the `goto newdogpos` -- break out of the scan with
            # the food square as the target
            break
        # C 1239-1241: the cursed-item avoid arm -- a pet keeps looking
        # when it saw a cursed item and has an uncursed alternative
        if _cursed_object_at(world, pos) and uncursedcnt > 0 and _rn2(rng, 13):
            continue
        # C 1243-1254: the mtrack backtracking arm -- dead (no tracking
        # state)
        # C 1256-1266: the selection disjunction
        ndist = dist2(pos, goal)
        j = (ndist - nidist) * appr
        if (
            (j == 0 and not _rn2(rng, chcnt + 1))
            or j < 0
            or (
                j > 0
                and (
                    (omx == nix and omy == niy and not _rn2(rng, 3))
                    or not _rn2(rng, 12)
                )
            )
        ):
            nix, niy = pos
            nidist = ndist
            if j < 0:
                chcnt = 0
            chi = i
    # C 1275-1276: the pet_ranged_attk tail -- dead (no pet kit; the
    # arm is a named skip)
    # C 1278-1358: the newdogpos tail
    if nix != omx or niy != omy:
        # C 1282-1290: the ALLOW_U attack arm -- the pet attacks the hero
        if chi >= 0 and info[chi] & ALLOW_U:
            # C 1283-1286: the leash break-loose arm -- dead (no leash)
            from .mhitu import mattacku  # local import: mhitu reads no cycle
            from .rules import process_events

            attack_events = process_events(world, mattacku(world, mon.id, rng), rng)
            events += attack_events
            return MMOVE_DONE, events
        # C 1291-1294: the region / dig weapon arms -- dead (no regions,
        # no dig weapons)
        # C 1296-1323: the move (remove_monster / place_monster are the
        # port's actor.pos assignment); the cursemsg line is dead (the
        # port's cursed avoid has no reluctant-step message)
        from .vision import can_see  # local import: vision reads no cycle

        wasseen = can_see(world, mon.pos)  # C 1297: the canseemon pre-read
        mon.pos = (nix, niy)
        # C 1315: the mon_track_add -- dead (no tracking state)
        if do_eat and eat_item is not None:
            # C 1320-1323: the deferred eat -- the pet eats the food it
            # walked onto (the port's _m_consume_obj stand-in)
            eat_events, died = _m_consume_pet_food(world, mon, eat_item, rng, wasseen)
            events += eat_events
            if died:
                return MMOVE_DIED, events
        # C 1358: the move tail -- the postmov mintrap (C 1509) IS the
        # port's check_traps; the door arm + the pickup tail follow
        # (C's postmov order)
        events += check_traps(world, mon.id, rng)
        events += _postmov_door(world, mon, rng)
        tail_events, tail_status = monster_pickup_hook(world, mon, rng)
        events += tail_events
        if tail_status:
            return MMOVE_DIED, events
        return MMOVE_MOVED, events
    # C 1324-1357: the leash kludge arm -- dead (no leash)
    return MMOVE_MOVED, events


def _cursed_object_at(world: World, pos: Pos) -> bool:
    """C: cursed_object_at(nx, ny) -- is there a cursed object on the
    floor at `pos`?  The port scans the floor pile."""
    for item in world.items_at(pos):
        if item.cursed:
            return True
    return False


def _dog_food_candidate(world: World, mon: Monster, pos: Pos, rng) -> Optional[Item]:
    """C 1216-1236's dogfood test for a candidate square: the best
    food-grade item the pet could eat there (the lower the rank the
    better; the cursed-concealing food is still eaten -- C's comment).
    Returns None when no food is on the square."""
    best: Optional[Item] = None
    best_rank = MANFOOD + 1
    for item in world.items_at(pos):
        rank = dogfood(world, mon, item, rng)
        if rank < best_rank and rank < MANFOOD:
            best = item
            best_rank = rank
    return best


def _dog_eat_on_square(world: World, mon: Monster, rng) -> Tuple[List[Event], bool]:
    """C 1033-1038's dog_invent eat half: a pet standing on food eats
    it (the port's `_m_consume_obj` stand-in).  Returns
    ``(events, ate)`` -- `ate` is C's j == 1 (the eat counts as the
    dog's move)."""
    for item in world.items_at(mon.pos):
        rank = dogfood(world, mon, item, rng)
        if rank < MANFOOD:
            events, _died = _m_consume_pet_food(world, mon, item, rng, True)
            return events, True
    return [], False


def _m_consume_pet_food(
    world: World, mon: Monster, item: Item, rng, wasseen: bool
) -> Tuple[List[Event], bool]:
    """The pet's eat of a food item (C's dog_eat stand-in): the eat
    line (the cansee-gated shape) + the Wave-70 consume.  Returns
    ``(events, died)``."""
    from .monmove import _m_consume_obj  # local import: same module family
    from .vision import can_see  # local import: vision reads no cycle

    events: List[Event] = []
    if wasseen or can_see(world, mon.pos):
        events.append(MessageEvent(f"The {mon.name} eats {item.name}!"))
    consume_events, died = _m_consume_obj(world, mon, item, rng)
    events += consume_events
    return events, died
