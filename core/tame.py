"""Tameness (C: src/dog.c's tamedog, the scroll-of-taming half).

C's `tamedog()` is the single writer of `Monster.mtame` / the peaceful
conversion and of `Monster.edog` (the pet extra, C's EDOG(mtmp)); its
callers are the thrown-food path (dothrow.c 2327), the scroll
(`seffect_taming` -> maybe_tame, read.c 1045-1064 / 1680-1720), the
music, timeout and spell paths.  This module carries the
SCROLL/CHARM subset (obj is never food here -- C's own scroll arm NULLs
the object after reading its BUC state, dog.c 1154-1158); the food /
dog_eat / edog-hunger halves stay unported and named at every call
site they will matter from.

`tamedog` returns C's boolean: TRUE only when the monster was JUST
tamed (C 1285).  (C's second TRUE return, 1220, is the thrown-food
"pet caught the treat" arm -- unported with the food half.)

Draw discipline: the C draws ride the call sites exactly --
``rnd(10)`` only on the already-tame-below-10 arm (C 1229), nothing
else (the full-moon lottery needs the food object, so it never draws
here).
"""

from __future__ import annotations

from typing import List, Tuple

from . import rules, weapon
from .events import Event, MessageEvent, StatusEvent
from .hacklib import is_hallucinating
from .mondata import attacktype, is_covetous, is_demon, is_human
from .mondata_data import PM_MEDUSA
from .monst_defs import AT_WEAP, M3_WANTSARTI
from .types import DamageType, Monster, World, you


def tamedog(
    world: World,
    mon: Monster,
    givemsg: bool = False,
    rng=None,
    blessed_scroll: bool = False,
) -> bool:
    """C: tamedog (src/dog.c 1146-1286), the scroll / charm subset.

    `obj` is always the NULL the C scroll arm leaves (dog.c 1157), so
    the frozen halving (1161-1162) runs with the port's frozen
    stand-in (`stuck`) and the full-moon lottery (1180-1182) is
    gated off with it.  The thrown-food arms stay deferred:
    SKIP: dog.c 1197-1223 -- needs throw-food -- the catch-and-eat arm (the thrown-food caller, dothrow.c 2327, is the wave that carries a real `obj`)
    SKIP: dog.c 1265-1272 -- needs throw-food -- the post-tame devour arm (same caller)

    The gates, in C's order:

    - the Medusa / M3_WANTSARTI / quest-leader refusal (1167-1170,
      1254-1255) -- C's `mtmp->iswiz` reader is vacuous (the Wizard of
      Yendor is not in the port's monster table) and the port has no
      quest, so the leader check folds into the structure gate;
    - the givemsg "seems more amiable." line (1173-1177) -- the only
      C caller with TRUE is the thrown-food path, so the scroll never
      spends it (read.c's every call site passes FALSE);
    - `mpeaceful = 1` + `set_malign` (1178-1179);
    - the flee clears (1185-1186);
    - the u.ustuck release:
      SKIP: dog.c 1188-1194 — needs grab — the expels / unstuck release (no grab state on a pet's attacker in the port);
    - the already-tame-below-10 lottery (1228-1237): `rnd(10)` and
      only while tame < 10, the blessed +2 capped at 10, FALSE either
      way;
    - the shopkeeper arm (1238-1242): pacify, never tame -- C calls
      `make_happy_shk(mtmp, FALSE)`; the port's `make_happy_shk`
      carries no givemsg parameter (its "calms down" / "returns to its
      shop" lines ride unconditionally), so the events are COLLECTED
      AND DROPPED here -- the scroll's own tail line ("The
      neighborhood is ... friendlier.") is what the player reads, and
      C's givemsg=FALSE would suppress exactly these lines anyway;
    - the canmove / structure gate (1244-1252): the port has no
      mcanmove / mfrozen pair (a frozen monster is the `stuck`
      stand-in, the scare scroll's precedent), so the gate reads
      `stuck`; isgd / isminion have no field (the port's mextra set is
      priest + shopkeeper only) and the dogfood / quest-leader arms
      are vacuous without the food object / a quest.

    The tame itself (1257-1263): the edog extra IS ported (PLAN-MONSTER-
    SPLIT.md Phase 1) -- the if-none-then-newedog alloc, then the initedog
    live half (the WAKE ran above; the hunger clock, the apport seed and
    the fresh-pet memory seeds).  The AT_WEAP re-wield
    tail (1281-1284) is C's: `weapon_check = NEED_HTH_WEAPON` +
    `mon_wield_item` (its wield line is that module's own named vision
    divergence).
    """
    events: List[Event] = []
    ptr = mon.mdata
    if ptr is not None:
        if ptr.pmidx == PM_MEDUSA or bool(ptr.mflags3 & M3_WANTSARTI):
            # C 1167-1170: "aren't even made peaceful"
            return False

    # C 1161-1162: reduce the frozen counter (the `stuck` stand-in)
    if mon.stuck:
        mon.stuck = (mon.stuck + 1) // 2
    # C 1164-1165: wake_nearto(mx, my, 1) -- the monster's own square
    if mon.sleeping:
        mon.sleeping = 0
        events.append(StatusEvent(mon.id, "wake", 0))

    # C 1178-1179: at least peaceful, and the alignment is re-scored.
    # C's set_malign asserts its data row; a flat-stat demo monster
    # has none, and its malign stays 0 (C's zeromonst default).
    mon.mpeaceful = True
    if ptr is not None:
        from .makemon import set_malign

        set_malign(world, mon)

    # C 1185-1186: no longer afraid
    mon.mflee = 0
    mon.mfleetim = 0

    # C 1228-1237: an already-tame pet under 10 might get TAMER
    if mon.mtame and mon.mtame < 10:
        if mon.mtame < _rnd(rng, 10):  # C: rnd(10)
            mon.mtame += 1
        if blessed_scroll:
            mon.mtame += 2
            if mon.mtame > 10:
                mon.mtame = 10
        return False  # C 1236: didn't JUST get tamed

    # C 1238-1242: pacify the shopkeeper, never tame him
    if mon.isshk:
        from .shk import make_happy_shk

        make_happy_shk(world, mon)  # C: make_happy_shk(mtmp, FALSE)
        return False

    # C 1244-1252: the structure gate (mcanmove reads the `stuck`
    # stand-in; the isgd / isminion / dogfood / quest-leader arms are
    # vacuous -- no state, no food, no quest)
    if (
        mon.stuck
        or (ptr is not None and is_covetous(ptr))
        or (ptr is not None and is_human(ptr))
        or (
            ptr is not None
            and is_demon(ptr)
            and world.hero.mdata is not None
            and is_demon(world.hero.mdata)
        )
    ):
        return False

    # C 1257-1263: the pet extension -- `initedog(mtmp, TRUE)`'s live
    # half (dog.c 44-77): the peace / wake ran above, and the edog
    # hunger clock is raised to at least `moves + 1000` -- a freshly
    # tamed pet never starves in the first 1000 turns (an
    # already-higher clock from an earlier taming survives, C's `max`
    # shape, dog.c 73-76), and the apport seed (dog.c 60 --
    # ACURR(A_CHA), the port's rules.current_ability of the hero; the
    # dog_invent drop-and-fetch lottery reads it, Wave 79), and the
    # fresh-pet memory seeds (dog.c 61 / 63-64: whistletime = 0, the
    # (-1, -1) "force error if used before set" sentinel -- the port's
    # ogoal None, Wave 80).  The edog extra is ALLOCATED here (the C
    # newedog called from tamedog when the pet has none) -- a re-tamed
    # pet keeps its existing extra, as C's `if (!has_edog(mtmp))`
    # leaves it alone.  initedog's
    # OTHER writes are dead or already done: the mtame floor (10
    # domestic / 5 wild, dog.c 49-51) is a NAMED SKIP -- the port's
    # Wave-68 pin keeps `mtame = 1` (the C's `max(minimumtame, mtame)`
    # on a fresh monster would write 10 for a domestic row; the port's
    # tameness scale stays the pinned 1..10 lottery range), the
    # mpeaceful / wake ran above, and the rest of the `everything` half
    # (droptime / dropdist / abuse / revivals / mhpmax_penalty) is the
    # unported edog tail (all zero here, the C's own fresh-init values
    # except mhpmax_penalty = 0, which the port's default matches).
    mon.mtame = 1
    mon.sleeping = 0
    mon.meating = 0  # C 57: mtmp->meating = 0
    if mon.edog is None:
        # C 1258-1259: newedog() -- allocate the extra (the port's
        # stand-in for C's EDOG(mtmp) alloc + memset; parentmid is the
        # C clobber-detection field, which the port does not carry)
        from .types import Edog

        mon.edog = Edog()
    # C 58-59: edogp->droptime = 0 / edogp->dropdist = 10000 -- the
    # port's Edog dataclass defaults ARE these seeds (Wave 82);
    # written here anyway so a re-tamed pet's stale drop memory is
    # reset exactly as C's initedog resets it
    mon.edog.droptime = 0
    mon.edog.dropdist = 10000
    mon.edog.whistletime = 0  # C 61: edogp->whistletime = 0
    mon.edog.ogoal = None  # C 63-64: ogoal = (-1, -1) -- the port's unset
    minhungry = world.turn + 1000
    if mon.edog.hungrytime < minhungry:
        mon.edog.hungrytime = minhungry
    # C 60: edogp->apport = ACURR(A_CHA) -- the port reads the hero's
    # computed charisma (the standing ACURR rule: the edog field is
    # seeded from the HERO's ability, C's own read)
    from .rules import current_ability

    mon.edog.apport = current_ability(world.hero, "cha")

    # C 1281-1284: a weapon-attacking pet readies a h2H weapon
    if ptr is not None and attacktype(ptr, AT_WEAP):
        mon.weapon_check = weapon.NEED_HTH_WEAPON
        from .mthrowu import mon_wield_item

        mon_wield_item(world, mon)

    if givemsg and _canspotmon(world, mon):
        # C 1274-1276: the thrown-food caller only
        events.append(
            MessageEvent(
                f"{mon.name} seems quite "
                f"{'approachable' if is_hallucinating(world.hero) else 'friendly'}."
            )
        )
    return True


def maybe_tame(world: World, mon: Monster, scroll, rng) -> Tuple[int, List[Event]]:
    """C: maybe_tame (src/read.c 1043-1064): the scroll's per-monster
    result -- +1 tamed / made peaceful, -1 an angry ex-peaceful, 0
    nothing happened.

    Returns C's (res, events) pair: the result (+1 / -1 / 0) and the
    pline stream C's maybe_tame speaks inlined (C's setmangry anger
    lines -- the walk folds them ahead of its tail line).  The cursed
    arm (1050-1053, Wave 144): ``setmangry(mtmp, FALSE)`` runs and
    C's ``was_peaceful && !mpeaceful`` -1 arm goes LIVE.  C's
    setmangry takes NO rng here, so its peacefuls_respond tail
    answers the arm FALSE (the no-die reading -- a documented
    draw-order divergence, the Wave-140 precedent).  The blessed arm
    (1054-1062): C's `resist(mtmp, sobj->oclass, 0, NOTELL)` routes
    SCROLL_CLASS to the SLEEP_RES bit (att.c, the scare scroll's
    precedent), so a sleep-resister resists the scroll and is NOT
    tamed; the shopkeeper exception (`|| mtmp->isshk`, 1057) runs
    tamedog anyway -- its pacify arm is the point (C 1055-1056's
    comment).  The return compares C's saved `was_peaceful` /
    `was_tame` against the post-tamedog state.
    """
    was_tame = mon.mtame
    was_peaceful = mon.mpeaceful
    if scroll.cursed:
        from .monmove import (
            setmangry,
        )  # local import: monmove imports this module lazily

        anger = setmangry(
            world, mon, via_attack=False
        )  # C 1051: no rng (the no-die reading)
        if was_peaceful and not mon.mpeaceful:
            return -1, anger  # C 1052-1053: the -1 arm (LIVE since Wave 144)
        return 0, anger
    events: List = []
    if not _resists_scroll(world, mon) or mon.isshk:
        tamedog(
            world,
            mon,
            givemsg=False,
            rng=rng,
            blessed_scroll=bool(scroll.blessed),
        )
        if (not was_peaceful and mon.mpeaceful) or was_tame != mon.mtame:
            return 1, events
    return 0, events


def seffect_taming(world: World, mon: Monster, scroll, rng) -> List[Event]:
    """C: seffect_taming (src/read.c 1680-1720): the scroll of taming
    / charm monster effect.

    The confused reader's wider net (C's `bd = confused ? 5 : 1`): the
    scan walks the (2*bd+1)^2 neighbourhood around the hero, x outer /
    y inner (C's i / j loops), the `isok` gate the map's bounds; C's
    `m_at` never answers the hero, so every port `monster_at` hit is
    filtered with `is_hero` (the standing lesson) -- and the hero's own
    square (i == 0, j == 0) is scanned too: C's `|| (!i && !j &&
    (mtmp = u.usteed) != 0)` reads the steed there (Wave 280, LIVE:
    the port's `monster_at` answers the hero on that square, so the
    walk falls back to `you(mon).usteed` when it does).

    The tail (1710-1719): no result -- "Nothing interesting happens."
    with no candidate, "Nothing interesting seems to happen." with one
    (the scroll reached something and nothing changed); a result --
    "The neighborhood is / seems / is / seems un- / -friendlier." (C's
    `pline_The` capitalises; the `is` / `seems` half reads the
    VISIBLE results, the friendly / unfriendly half the TOTAL).
    SKIP: read.c 1717-1718 — needs scroll-discovery — the `gk.known = TRUE` bookkeeping (no scroll-discovery system).
    """
    confused = mon.confused > 0
    bd = 5 if confused else 1
    candidates = 0
    results = 0
    vis_results = 0
    events: List = []  # C's pline stream (the setmangry anger lines ride it, Wave 144)
    # C 1686-1688: the swallowed reader's single candidate is u.ustuck
    # itself -- Wave 251: LIVE (the swallow state).
    if you(mon).uswallow:
        stuck_id = you(mon).ustuck
        stuck = world.actors.get(stuck_id or "") if stuck_id is not None else None
        if stuck is not None and not stuck.is_hero:
            candidates = 1
            res, tame_events = maybe_tame(world, stuck, scroll, rng)
            events.extend(tame_events)
            results = res
            if _canspotmon(world, stuck):
                vis_results = res
        if not results:
            events.append(
                MessageEvent(
                    "Nothing interesting "
                    f"{'happens' if not candidates else 'seems to happen'}."
                )
            )
            return events
        events.append(
            MessageEvent(
                f"The neighborhood {'is' if vis_results else 'seems'} "
                f"{'un' if results < 0 else ''}friendlier."
            )
        )
        return events
    for i in range(-bd, bd + 1):
        for j in range(-bd, bd + 1):
            pos = (mon.pos[0] + i, mon.pos[1] + j)
            if not world.map.in_bounds(pos):
                continue  # C: isok
            mtmp = world.monster_at(pos)
            if mtmp is None or mtmp.is_hero:
                # C 1700-1701: m_at answers monsters only; on the hero's
                # own square (i == 0, j == 0) the steed is the candidate
                if i == 0 and j == 0 and you(mon).usteed is not None:
                    steed = world.actors.get(you(mon).usteed or "")
                    if steed is None or steed.is_hero:
                        continue
                    mtmp = steed
                else:
                    continue
            candidates += 1
            # C 1703-1706: maybe_tame's pline stream (C's setmangry
            # anger lines -- Wave 144) rides the walk's event stream
            # BEFORE the tail line
            res, tame_events = maybe_tame(world, mtmp, scroll, rng)
            events.extend(tame_events)
            results += res
            if _canspotmon(world, mtmp):
                vis_results += res
    if not results:
        events.append(
            MessageEvent(
                "Nothing interesting "
                f"{'happens' if not candidates else 'seems to happen'}."
            )
        )
        return events
    events.append(
        MessageEvent(
            f"The neighborhood {'is' if vis_results else 'seems'} "
            f"{'un' if results < 0 else ''}friendlier."
        )
    )
    return events


def _resists_scroll(world: World, mon: Monster) -> bool:
    """C: resist(mtmp, SCROLL_CLASS, 0, NOTELL) (att.c) -- the scroll
    class routes to the SLEEP_RES bit (the scare scroll's
    `_resists_scare` precedent).  A flat-stat demo monster carries no
    mdata; C's data is never NULL and the demo kinds sleep-resist
    nothing."""
    return rules.resists(mon, DamageType.SLEEP, world)


def _canspotmon(world: World, mon: Monster) -> bool:
    """C: canspotmon(mtmp) -- the monster is on the current level and
    the hero can see it.  The port reads the hero's own vision matrix
    (`vision.can_see`'s IN_SIGHT bit; C's blind / hallucination readers
    fold into it)."""
    from .vision import can_see

    return mon.lev == world.lev and can_see(world, mon.pos)


def _rnd(rng, x: int) -> int:
    """C rnd(x) (1..x): SeqRng / Rng carry randint; the demo's
    random.Random does too (the 1-based house form)."""
    return rng.randint(1, x)


__all__ = ["tamedog", "maybe_tame", "seffect_taming"]
