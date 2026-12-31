"""The mind flayer's tentacle-attack side effects (port of src/eat.c's
``eat_brains``, 606-759, plus the ``mhitm_ad_drin`` uhitm arm's
player-eats half, uhitm.c 3185-3221 / eat.c 664-696).

``eat_brains`` is an EFFECT-YIELDING GENERATOR PRODUCER (the mhitm
protocol): it mutates the caller's scratch ``mhm`` (the ``HitmonData``
of core.adarms -- C's ``dmg_p`` IS ``mhm->damage``; ``mhm.hitflags``
carries C's ``mhm->hitflags`` -- the arm's result bits; ``mhm.skipdrin``
carries C's ``gs.skipdrin``) and appends intent events to the caller's
scratch batch; it never writes the world.  The driver
(``core.rules.run_effects``) applies each yielded batch before the
generator resumes, so the death re-reads below see the applied world.
``mattackm``'s loop reads the scratch back for the C 387-388 skipdrin
gate and the C 1067-1118 result bits.

C's draw order is preserved: ``rnd(10)`` (the extra damage) is drawn AT
ENTRY -- BEFORE every branch -- so EVERY path spends it (the mindless /
noncorporeal exits do not refund it).  The hero-eats branch's hunger
recovery (``morehungry(-rnd(30))`` + the Int recovery) draws in C's
order too.

The porting reductions (each documented at its site):

- the ``DEADMONSTER(magr)`` head (C 620-622) is dead: C's own comment
  says the callers ought to avoid it, and the port's mattackm loop
  returns on an AGR_DIED result before the next attack slot;
- the hero-eats conduct bookkeeping (``eating_conducts``,
  ``maybe_cannibal``, eat.c 668 / 696) is deferred -- the port has no
  conduct system;
- the hero-eats Rider arm's ``done(DIED)`` (C 674-681) is the port's
  forced kill (the apply_damage of the full hp, the ``_explmm`` shape);
- the monster-eats-hero brainlessness arm (C 698-725) has no lifesaving
  state to consult (the standing ``lifesaving`` token), so the plain
  "last thought fades away." arm runs;
- the pet-nutrition tail's ``mconf = 0`` (C 755) clears the confusion
  counter directly (the ``_waitforu_clear`` idiom -- a plain field);
- the mhitm Rider arm's ``mondied(magr)`` (C 739) is the port's
  forced-kill shape (the ``_explmm`` precedent);
- the mhitu call site's ``(int *) 0`` dmg_p (uhitm.c 3249) is a
  THROWAWAY scratch (the extra damage is drawn but discarded -- C's
  mdamagem never sees it; the port threads a scratch HitmonData that
  the caller never reads).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Generator, List, Tuple

from .events import EdogEvent, Event, MessageEvent, MonsterStoneEvent, StatusEvent
from .mondata import flesh_petrifies, is_minion, is_rider, mindless, noncorporeal
from .types import DamageType, Monster, World, you

if TYPE_CHECKING:
    from .adarms import HitmonData


# C tintxts[] (eat.c 137-159).  Only txt is needed by tin_variety_txt;
# nut / fodder / greasy remain data of the eating system.
TINTXTS = (
    "rotten",  # ROTTEN_TIN = 0
    "homemade",
    "soup made from",
    "french fried",
    "pickled",
    "boiled",
    "smoked",
    "dried",
    "deep fried",
    "szechuan",
    "broiled",
    "stir fried",
    "sauteed",
    "candied",
    "pureed",
    "",  # sentinel; TTSZ - 1 is excluded by C's loop
)


def tin_variety_txt(text: str) -> Tuple[int, int]:
    """C: tin_variety_txt (eat.c 1409-1426).

    Returns ``(consumed_length, tin_variety)``.  A variety match requires a
    following space and consumes its trailing space; no match returns
    ``(0, -1)``.  Spinach is handled by the caller using objnam's
    TIN_SPINACH (2); RANDOM_TIN (-2) is a separate caller state.
    """
    for k, txt in enumerate(TINTXTS[:-1]):
        n = len(txt)
        if len(text) > n and text[:n].lower() == txt.lower() and text[n] == " ":
            return n + 1, k
    return 0, -1


def _rnd(rng, n: int) -> int:
    """C rnd(n): a roll in 1..n (the house duck-typed adapter)."""
    return rng.randint(1, n)


def _s_suffix(name: str) -> str:
    """C s_suffix -- "the <name>'s"."  (the adarms reduction: the port's
    monster names are plain nouns, no leading article.)"""
    if name.endswith("s"):
        return f"{name}'"
    return f"{name}'s"


def eat_brains(
    world: World,
    magr: Monster,
    mdef: Monster,
    visflag: bool,
    rng,
    mhm: "HitmonData",
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: eat_brains (eat.c 606-759) -- the side effects of the mind
    flayer's tentacle attack.  ``mhm`` is C's ``&mhm`` (C's ``dmg_p``
    is ``mhm->damage``; ``mhm.hitflags`` carries C's ``mhm->hitflags``
    -- the arm's result bits; ``mhm.skipdrin`` carries C's
    ``gs.skipdrin``).  The hero-eats branch (C 664-696) folds the
    uhitm arm's call-site tail (uhitm.c 3216: the hunger + Int
    recovery) -- the port keeps one home per C function
    (ARCHITECTURE.md item 9)."""
    pd = mdef.mdata
    # C 616: the extra damage is drawn AT ENTRY -- every path spends it
    xtra_dmg = _rnd(rng, 10)
    # C 620-622: the DEADMONSTER(magr) head is dead (the port's
    # mattackm returns on AGR_DIED before the next slot; C's comment:
    # callers ought to avoid it).
    give_nutrit = False
    if pd is not None and noncorporeal(pd):
        # C 624-628: no side-effects can occur -- the arm's result is
        # M_ATTK_MISS (C 3297's hitflags = the result)
        if visflag:
            if mdef.is_hero:
                events.append(MessageEvent("Your brain is unharmed."))
            else:
                events.append(
                    MessageEvent(f"{_s_suffix(mdef.name)} brain is unharmed.")
                )
        mhm.hitflags = 0  # C: M_ATTK_MISS
        return
    # C 629-636: the three message arms
    if magr.is_hero:
        events.append(MessageEvent(f"You eat {mdef.name}'s brain!"))
    elif mdef.is_hero:
        events.append(MessageEvent("Your brain is eaten!"))
    elif visflag:
        # C 634: canspotmon(mdef) -- the port's can_see stand-in
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):
            events.append(MessageEvent(f"{_s_suffix(mdef.name)} brain is eaten!"))
    # C 638-662: the flesh-petrifies arm (a medusa's brain turns the
    # flayer to stone)
    if pd is not None and flesh_petrifies(pd):
        if magr.is_hero:
            # C 642-645: the hero petrifies (the !Stone_resistance &&
            # !Stoned gate -- the port's stoned field IS the state; the
            # port has no Stone_resistance prop yet).  C's make_stoned
            # does NOT kill; the port's Stoned state does not either
            # (the expiry death rides rules._tick_stoned).
            if not magr.stoned:
                # C 644-645: make_stoned(5L, 0, KILLED_BY_AN, pmname) --
                # the Wave-244 misnamed-payload idiom: the delayed
                # killer's name rides StatusEvent.message (a str where
                # the flag is a bool) via object.__setattr__; the router
                # reads it back with isinstance(e.message, str)
                intent = StatusEvent(
                    target=magr.id, effect="stone", duration=5
                )  # C 644-645: make_stoned(5L, 0, KILLED_BY_AN, pmname)
                object.__setattr__(intent, "message", mdef.name)  # type: ignore
                events.append(intent)
            return
        # C 647-660: the attacker turns to stone (mind flayers have no
        # poly_when_stoned / Stone_resistance -- no gate)
        from .vision import can_see  # local import

        if visflag and can_see(world, magr.pos):
            events.append(MessageEvent(f"{magr.name} turns to stone!"))
        events.append(MonsterStoneEvent(target=magr.id))
        yield from _flush(events)
        if magr.alive:
            # C 652-654: life-saved -- dead in the port (no lifesaving
            # state; the standing lifesaving token)
            mhm.hitflags = 0  # C: M_ATTK_MISS
            return
        if magr.mtame and not visflag:
            # C 656-658: the brief_feeling sadness line
            events.append(
                MessageEvent("You have a sad thought for a moment, then it passes.")
            )
        mhm.hitflags = 2  # C: M_ATTK_AGR_DIED
        return
    if magr.is_hero:
        # C 664-696: the player mind flayer eats a brain.  The conduct
        # bookkeeping (eating_conducts / maybe_cannibal) is the deferred
        # named skip (no conduct system in the port).
        if pd is not None and mindless(pd):
            # C 669-672: no extra harm inflicted upon target
            from .vision import can_see  # local import

            if can_see(world, mdef.pos):
                events.append(MessageEvent(f"{mdef.name} doesn't notice."))
            mhm.hitflags = 0  # C: M_ATTK_MISS
            return
        if pd is not None and is_rider(pd):
            # C 673-681: ingesting a Rider's brain is fatal -- the
            # port's forced kill (the apply_damage of the full hp, the
            # _explmm shape)
            events.append(MessageEvent("Ingesting that is fatal."))
            yield from _flush(events)
            events += _forced_kill(world, magr, mdef)
            yield from _flush(events)
            mhm.damage += xtra_dmg  # C 681: the Rider takes extra damage
            return
        # C 682-693: the hunger + Int recovery + the WIS exercise
        from .attrib import A_INT, A_WIS, abase, amax, exercise, set_abase
        from .hunger import morehungry

        events += morehungry(world, magr.id, -_rnd(rng, 30), rng)  # C 683
        if abase(magr, A_INT) < amax(magr, A_INT):
            # C 684-690: recover lost Int (never above the current max)
            set_abase(
                magr, A_INT, min(abase(magr, A_INT) + _rnd(rng, 4), amax(magr, A_INT))
            )
        events += exercise(world, A_WIS, True, rng)  # C 691
        mhm.damage += xtra_dmg  # C 692
        return
    if mdef.is_hero:
        # C 698-728: the monster mind flayer eats the hero's brain.  The
        # caller handles the Int / memory loss (the arm's tail).
        mhm.hitflags = 1  # C: M_ATTK_HIT -- eat_brains' result on the
        # success path (C 616's `result = M_ATTK_HIT`; the mhitu call
        # site reads it at 3259's M_ATTK_MISS check)
        if you(mdef).uint <= 3:
            # C 703-725: the brainlessness death -- the port has no
            # lifesaving, so the plain arm runs (the standing token)
            events.append(MessageEvent("Your last thought fades away."))
            yield from _flush(events)
            events += _forced_kill(world, mdef, magr)
            return
        give_nutrit = True  # C 726: in case a conflicted pet does this
        from .attrib import A_WIS, exercise

        events += exercise(world, A_WIS, False, rng)  # C 727
        return
    # C 730-750: monster against monster
    if pd is not None and mindless(pd):
        # C 734-737
        from .vision import can_see  # local import

        if visflag and can_see(world, mdef.pos):
            events.append(MessageEvent(f"{mdef.name} doesn't notice."))
        mhm.hitflags = 0  # C: M_ATTK_MISS
        return
    if pd is not None and is_rider(pd):
        # C 738-743: mondied(magr) -- the port's forced-kill shape (the
        # _explmm precedent)
        yield from _flush(events)
        events += _forced_kill(world, magr, mdef)
        yield from _flush(events)
        if not magr.alive:
            mhm.hitflags = 2  # C: M_ATTK_AGR_DIED
        mhm.damage += xtra_dmg  # C 743: regardless of the death
        return
    # C 744-750: the plain extra damage + the killing-blow line
    mhm.damage += xtra_dmg
    give_nutrit = True
    from .vision import can_see  # local import

    if mhm.damage >= mdef.hp and visflag and can_see(world, mdef.pos):
        # C 747-749: the killing-blow line
        events.append(
            MessageEvent(f"{_s_suffix(mdef.name)} last thought fades away...")
        )
    # C 753-756: the pet nutrition tail
    if give_nutrit and magr.mtame and magr.edog is not None and not _is_minion(magr):
        events.append(
            EdogEvent(
                target=magr.id,
                field="hungrytime",
                value=magr.edog.hungrytime + _rnd(rng, 60),
            )
        )  # C 754
        magr.confused = 0  # C 755: mconf = 0 (the direct-write idiom)


def _forced_kill(world: World, victim: Monster, killer: Monster) -> List[Event]:
    """C: monkilled / mondied / done(DIED) -- the port's forced kill
    (the apply_damage of the full hp; the _explmm precedent).  The
    events are the caller's to flush."""
    from .rules import apply_damage  # local import

    return apply_damage(world, victim.id, victim.hp, DamageType.MELEE, killer.id)


def _is_minion(magr: Monster) -> bool:
    """C: magr->isminion -- the port's stand-in (the minion monsters'
    rows carry M2_MINION; C's per-instance flag has no port field)."""
    pd = magr.mdata
    return pd is not None and is_minion(pd)


def _flush(events: List[Event]) -> Generator[List[Event], List[Event], None]:
    """Yield the pending batch to the driver (the mhitm idiom: the
    driver applies it through process_events before the producer
    resumes)."""
    yield events
    events.clear()


__all__ = ["eat_brains"]
