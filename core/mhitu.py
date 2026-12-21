"""Monster hits the hero (port of src/mhitu.c).

This is the "mhitu" half of monster combat: the pipeline that runs when
a monster attacks the hero.  It is written to the pyhack event model:
the functions here are **producers** -- they decide what happened and
emit `DamageEvent` / `StatusEvent` / `MessageEvent` *intents*, they do
NOT mutate hit points or statuses.  The pure functional core
(``rules.process_events``) consumes those intents and routes them through
the state-mutation choke points (``apply_damage`` is the only place an
actor loses HP; the status setters are the only place a status changes).

Design notes (per the porting guidelines + architecture):

- The attacker is a runtime ``Monster`` that carries a ``PerMonst``
  (``mon.mdata``) -- the attack tables, level and flags come from the
  ``core.monst`` / ``core.mondata`` port.  Monsters without ``mdata``
  (the flat-stat demo monsters) do NOT use this module; they keep the
  simple ``rules.melee_attack`` path.  ``step`` routes a monster->hero
  hit here only when ``mon.mdata is not None``.
- The hero is ``world.hero`` (a ``Monster`` with ``is_hero=True``)
  whose type is ``MONS[PM_HUMAN]`` -- C's ``gy.youmonst.data``, read
  here by ``passiveum`` (whose ``NO_ATK`` slot gives the human hero no
  passive attack) and by ``could_seduce``'s eligibility test.
- Status questions go through the ``core.hacklib`` query functions
  (``is_blind`` / ``is_confused`` / ``can_see`` / ``is_stuck``) -- no raw
  flag reads.
- RNG: the runtime rng duck-type exposes ``.randint(a, b)`` / ``.choice``
  (the core ``Rng`` and the demo ``SeqRng`` / ``random.Random`` all do),
  so C's ``rnd(n)`` / ``d(n, x)`` are rolled via ``_rnd`` / ``_dice``
  below.  This keeps the module deterministic under the existing seeds.

Included (implemented and tested):

- ``adtyp_to_damage`` -- map a C damage type (AD_*) to the game
  ``DamageType``;
- ``getmattk`` -- pick the monster's next attack, applying the
  pure-data substitutions that need no unported state (the
  "two consecutive disease attacks" rule);
- ``mattacku`` -- the main loop: for each of the monster's attacks,
  roll the hit differential (C: ``tmp = AC_VALUE(uac) + 10 + m_lev``,
  -2 if trapped; the effective AC is the computed ``core.worn.uac``,
  and AC_VALUE draws only when it is negative) and dispatch to
  ``hitmu`` / ``missmu`` / ``explmu``;
- ``hitmu`` -- a successful hit: base damage ``d(damn, damd)`` (+ the
  undead-at-midnight extra), the negative-AC damage reduction (read
  from the computed ``core.worn.uac``), the damage type, and any
  disease/confusion/sleep status the attack carries -- emitted as a
  ``DamageEvent`` + ``StatusEvent``s;
- ``missmu`` -- the "misses!" / "just misses!" message;
- ``explmu`` -- an exploder (e.g. yellow light) detonates: the hero is
  blinded / hallucinates / takes elemental damage, and the attacker
  takes the full explosion as self-damage (so it dies);
- ``hitmsg`` -- the "<monster> bites / kicks / hits you" verb message;
- ``could_seduce`` -- the pure seduction-eligibility predicate (0/1/2);
- ``mtrapped_in_pit`` -- scoped trap test (a stuck monster is treated as
  trapped);
- ``passiveum`` -- the hero's passive counterattack; a no-op while the
  hero has no ``mdata`` (it becomes live once the hero can be
  polymorphed into a monster with passive attacks);
- ``magic_negation`` -- how much the hero's worn armour / protection
  negates an incoming magic attack (C: magic_negation): the max a_can
  of the seven worn armour slots (the table's oc2) plus the protection
  increment -- +2 for a worn amulet of guarding, +1 for any other
  Protection source -- capped at 3; the scan reuses
  ``worn.which_armor``.  No live call site yet: hero-facing zaps /
  monster spells are unported, the call sites land with castmu /
  zap-on-hero;
- ``u_slip_free`` -- whether the hero's greased / slippery clothing
  sheds a hug / wrap / brain-drain attack (C: u_slip_free): AT_ENGL
  never slips; the protecting item is the worn cloak, else the suit,
  else the shirt (the helmet for a AD_DRIN attack); it must be greased
  or an oilskin cloak; cursed gear fails 1/3 (``!cursed || rn2(3)``);
  when a greased item protects, the grease wears off 1/2 (``!rn2(2)``)
  and the flag is cleared with a message.  Same "no live call site
  yet" note -- no demo monster hugs / wraps / drains.

STUBs (raise ``NotImplementedError``; the fill-in replaces a stub, not a
call site -- the C API surface stays visible):

- ``gulpmu`` / ``expels`` / ``gulp_blnd_check`` -- swallowing
  (needs the ``u.uswallow`` / ``u.ustuck`` / ``u.uswldtim`` machinery);
- ``gazemu`` -- gazes (needs LOS, stone resistance, polymorph);
- ``doseduce`` / ``mayberem`` -- seduction (needs equipment, money,
  alignment);
- ``mon_avoiding_this_attack`` / ``ranged_attk_available`` -- ranged
  attack availability (needs the ``m_seenres`` bookkeeping; PLAN-BREATH
  phase E's step arm uses the pure ``mondata.ranged_attk`` as its
  stand-in -- C's own reads ``m_seenres``, which ``breamm`` re-checks
  anyway);
- ``cloneu`` -- the gelatinous-cube split (needs the monster-spawn
  machinery);
- ``u_slow_down`` -- intrinsic-speed loss (needs the ability/speed
  system).

Simplifications (documented, not bugs):

- No line-of-sight, hero invisibility, displacement or underwater state
  in the runtime yet, so ``wildmiss`` (attacking the wrong square) and
  the related AC adjustments are not modelled; the monster is assumed
  to see the hero when it is adjacent.  These come with the mon.c /
  vision ports.
- C's ``gm.multi`` (multi-strike) bonus is not modelled (no xN attacks).
- The "weird" contact damage types (drain life, petrify, slow, steal,
  drain-ability, ...) map to plain ``MELEE`` damage here: the damage
  rolls still apply, but the actual drain / petrify / slow / steal
  effects come with their respective ports.
- Because damage is applied by the core *after* the turn's events are
  produced, ``mattacku`` cannot react to an attacker dying mid-turn the
  way C does.  The core subset has no multi-attack monster that kills
  itself in one turn (self-detonators have a single attack), so this
  is unobservable today; it is noted here for the completion pass.

The `SKIP:` ledger (Wave 108 / batch 3, every span verified against
the C clone and `nethack_index/symbols/mhitu.json`):

  SKIP: mhitu.c 104-141 — needs fly-state — mswings_verb / mswings (the winged attacker's "flaps its wings" tail)
  SKIP: mhitu.c 144-159 — needs hallucination — mpoisons_subj (the "poisoned" vs "venomous" subject line)
  SKIP: mhitu.c 162-171 — needs speed-system — u_slow_down (the STUB: intrinsic-speed loss)
  SKIP: mhitu.c 175-261 — needs los-vision — wildmiss (the unotseen / Displaced / Underwater arms; the monster is assumed to see the hero when adjacent)
  SKIP: mhitu.c 263-306 — needs swallow — expels (the STUB: needs u.uswallow / u.ustuck / u.uswldtim)
  SKIP: mhitu.c 309-444 — needs attack-substitution — the getmattk substitution arms beyond the disease pair (energy drain, holder cooldown, barrow-wight weapon, lich cold touch, home-elemental damage)
  SKIP: mhitu.c 447-463 — needs los-vision — calc_mattacku_vars' foundyou / youseeit / ranged halves (the port keeps the range2 test)
  SKIP: mhitu.c 873-877 — needs multi — nomul(0), C's "breamu takes care of displacement"
  SKIP: mhitu.c 878-881 — needs multi — nomul(0), C's "spitmu takes care of displacement"
  SKIP: mhitu.c 1032-1043 — needs disease-state — diseasemu (the diseasem / Disease_chk bookkeeping)
  SKIP: mhitu.c 1046-1085 — needs grease-state — u_slip_free's live call site (the port exists; no demo monster hugs / wraps / drains yet)
  SKIP: mhitu.c 1088-1137 — needs protection-source — magic_negation's generic +1 protection increment (no prop-system Protection source beyond the guarding amulet)
  SKIP: mhitu.c 1143-1267 — needs resistances — hitmu's mdamageu special arms beyond the disease / confusion / sleep statuses (energy drains, silver, jousting, ...)
  SKIP: mhitu.c 1272-1285 — needs swallow — gulp_blnd_check (the STUB)
  SKIP: mhitu.c 1288-1587 — needs swallow — gulpmu (the STUB: the whole swallow / digest sequence)
  SKIP: mhitu.c 1590-1664 — needs resistances — explmu's defended / resists_blnd / ugolemeffects halves (the port applies the blast unconditionally)
  SKIP: mhitu.c 1667-1898 — needs los-vision — gazemu (the STUB: LOS, stone resistance, polymorph)
  SKIP: mhitu.c 1901-1927 — needs mdamageu — mdamageu (the hero's raw-damage entry, with its AD_* status arms)
  SKIP: mhitu.c 1933-1981 — needs gender-state — could_seduce's 2nd return (the wrong-gender nymph answer; the port has no gender mechanic)
  SKIP: mhitu.c 1984-2305 — needs seduction — doseduce (the STUB: equipment, money, alignment)
  SKIP: mhitu.c 2308-2352 — needs seduction — mayberem (the STUB: the equipment machinery)
  SKIP: mhitu.c 2354-2365 — needs resistances — assess_dmg (the resistance-checked damage assessment behind the ranged-attack gates)
  SKIP: mhitu.c 2373-2387 — needs mseenres — ranged_attk_assessed (the m_seenres walk)
  SKIP: mhitu.c 2392-2405 — needs mseenres — mon_avoiding_this_attack (the STUB)
  SKIP: mhitu.c 2412-2425 — needs mseenres — ranged_attk_available (the STUB)
  SKIP: mhitu.c 2434-2613 — needs polymorph — passiveum's stone / disenchant / still-a-monster arms (the human hero has no passive attack today)
  SKIP: mhitu.c 2615-2638 — needs monster-spawn — cloneu (the STUB: the gelatinous-cube split)
"""

from __future__ import annotations

from typing import Generator, List, Optional, Tuple

from .events import DamageEvent, Event, MessageEvent, StatusEvent
from .hacklib import can_see, distmin, is_hallucinating, is_stuck
from .mondata import is_animal, is_demon, is_undead, is_were
from .monst import (
    AD_ACID,
    AD_BLND,
    AD_COLD,
    AD_CONF,
    AD_DISE,
    AD_DISN,
    AD_DRIN,
    AD_ELEC,
    AD_FIRE,
    AD_FAMN,
    AD_HALU,
    AD_MAGM,
    AD_PHYS,
    AD_PEST,
    AD_SITM,
    AD_SLEE,
    AD_SEDU,
    AD_SSEX,
    AD_STUN,
    AD_DRST,
    AD_WRAP,
    AT_BITE,
    AT_BOOM,
    AT_BREA,
    AT_BUTT,
    AT_CLAW,
    AT_ENGL,
    AT_EXPL,
    AT_HUGS,
    AT_KICK,
    AT_MAGC,
    AT_NONE,
    AT_SPIT,
    AT_STNG,
    AT_TENT,
    AT_TUCH,
    AT_WEAP,
    NATTK,
    Attack,
    DmgType,
    PerMonst,
    PM_WOOD_NYMPH,
    distance_atk_type,
)
from .objects import (
    OBJECTS,
    ObjType,
    W_AMUL,
    W_ARM,
    W_ARMC,
    W_ARMF,
    W_ARMG,
    W_ARMH,
    W_ARMS,
    W_ARMU,
)
from .types import DamageType, Monster, World, you
from .worn import ERODE_CORRODE, ac_value, erode_armor, uac, which_armor

# ------------------------------------------------------------
# Attack outcome codes (C: M_ATTK_* in hack.h / mhitm.h)
# ------------------------------------------------------------

M_ATTK_MISS = 0
M_ATTK_HIT = 1
M_ATTK_AGR_DIED = 2
M_ATTK_DEF_DIED = 4
M_ATTK_AGR_DONE = 8


# ------------------------------------------------------------
# C damage type (AD_*) -> game DamageType
# ------------------------------------------------------------

_AD_TO_DAMAGE = {
    AD_PHYS: DamageType.MELEE,
    AD_MAGM: DamageType.MAGIC_MISSILE,
    AD_FIRE: DamageType.FIRE,
    AD_COLD: DamageType.COLD,
    AD_SLEE: DamageType.SLEEP,
    AD_STUN: DamageType.SLEEP,
    AD_ELEC: DamageType.LIGHTNING,
    AD_ACID: DamageType.ACID,
    AD_DISN: DamageType.CANCELLATION,
    AD_DRST: DamageType.POISON,
    AD_DISE: DamageType.POISON,
}


def adtyp_to_damage(adtyp: DmgType) -> DamageType:
    """Map a C damage type (AD_*) to the game's ``DamageType``.

    The game model has a coarser damage vocabulary than the C ``AD_*``
    set; the table above is the faithful fit.  The "weird" contact
    effects (drain, petrify, slow, steal, ...) fall back to ``MELEE`` --
    their damage rolls still apply, but the full mechanics come with
    their respective ports (see the module docstring).
    """
    return _AD_TO_DAMAGE.get(adtyp, DamageType.MELEE)


# ------------------------------------------------------------
# RNG adapters (C rnd/d over the runtime rng.randint duck-type)
# ------------------------------------------------------------


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return rng.randint(1, n)


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1."""
    return rng.randint(0, n - 1)


def _dice(rng, n: int, x: int) -> int:
    """C ``d(n, x)``: the sum of ``n`` dice of ``x`` sides (1..x each).

    ``d(0, x)`` is 0 (and ``d(n, 0)`` is 0), matching C."""
    if n <= 0 or x <= 0:
        return 0
    return sum(rng.randint(1, x) for _ in range(n))


# ------------------------------------------------------------
# Attack selection (C: getmattk)
# ------------------------------------------------------------


def getmattk(mdat: PerMonst, indx: int, prev_result: List[int]) -> Attack:
    """Select the monster's next attack (C: getmattk), possibly
    substituting for its usual one.

    Only the substitutions that need no unported state are implemented:
    a monster must not land two consecutive disease / hunger attacks on
    the same turn, so if the previous attack already hit and this one is
    the same disease / hunger type, it becomes a stun attack.  The other
    C branches (energy-scaled drain, holder/engulfer cooldown,
    barrow-wight weapon forcing, lich cold-touch, home-elemental double
    damage) need hero energy / per-instance monster state / artifacts /
    resistances and are deferred with those ports.
    """
    attk = mdat.mattk[indx]
    if (
        indx > 0
        and prev_result[indx - 1] > M_ATTK_MISS
        and attk.adtyp in (AD_DISE, AD_PEST, AD_FAMN)
        and attk.adtyp == mdat.mattk[indx - 1].adtyp
    ):
        return Attack(attk.aatyp, AD_STUN, attk.damn, attk.damd)
    return attk


# ------------------------------------------------------------
# Message helpers
# ------------------------------------------------------------


def _hit_verb(mattk: Attack) -> str:
    """The verb for a hit message by attack type (C: hitmsg switch)."""
    aatyp = mattk.aatyp
    if aatyp == AT_BITE:
        return "bites"
    if aatyp == AT_KICK:
        return "kicks"
    if aatyp == AT_STNG:
        return "stings"
    if aatyp == AT_BUTT:
        return "butts"
    if aatyp == AT_TUCH:
        return "touches you"
    if aatyp == AT_TENT:
        return "tentacles suck your brain"
    if aatyp in (AT_EXPL, AT_BOOM):
        return "explodes"
    return "hits"


def hitmsg(mon: Monster, mattk: Attack) -> MessageEvent:
    """The "<monster> <verb>" line for a landed attack (C: hitmsg).

    C's hitmsg also has a seduction branch and an " again" suffix for
    repeated similar attacks; the seduction line is deferred with
    ``doseduce`` (STUB) and the " again" suffix is dropped (the console
    log already shows each hit).  The damage amount is not in the line
    (C shows it in the status line); it is carried by the accompanying
    ``DamageEvent``.
    """
    verb = _hit_verb(mattk)  # "touches you" already includes the object
    return MessageEvent(f"{mon.name} {verb}!")


def could_seduce(magr: Monster, mdef: Monster, mattk: Optional[Attack]) -> int:
    """Returns 0 if seduction is impossible, 1 if fine, 2 if wrong
    gender for a nymph (C: could_seduce).

    Pure predicate over the two monsters' ``PerMonst`` types.  Only
    nymphs / the amorous demon seduce in the core subset; everything
    else returns 0.  The actual seduction *effect* (``doseduce``) is a
    STUB, so this is provided for the message logic and the future port.
    """
    if magr.mdata is None or mdef.mdata is None:
        return 0
    pagr = magr.mdata
    if is_animal(pagr):
        return 0
    adtyp = mattk.adtyp if mattk is not None else AD_SEDU
    if adtyp == AD_SSEX:
        adtyp = AD_SEDU
    # nymphs (S_NYMPH) and the amorous demon are the seducers; only the
    # wood nymph is in the core subset
    if pagr.pmidx != PM_WOOD_NYMPH:
        return 0
    if adtyp not in (AD_SEDU, AD_SITM):
        return 0
    return 1


# ------------------------------------------------------------
# Trap test (C: mtrapped_in_pit) -- scoped
# ------------------------------------------------------------


def mtrapped_in_pit(mon: Monster) -> bool:
    """True iff the monster is trapped in a (spiked) pit (C:
    mtrapped_in_pit).

    The runtime has no "monster standing in an active pit" state (traps
    trigger and are consumed), so a stuck monster (web / pit) is treated
    as trapped.  This is the -2-to-hit and the "can't kick" proxy.
    """
    return is_stuck(mon)


# ------------------------------------------------------------
# A hit (C: hitmu) -- produces events, returns (events, damage)
# ------------------------------------------------------------


def hitmu(
    world: World, mdat: PerMonst, mon: Monster, hero: Monster, mattk: Attack, rng
) -> Tuple[List[Event], int]:
    """The monster's attack landed on the hero (C: hitmu).

    Returns ``(events, damage)``: the ``DamageEvent`` / ``MessageEvent``
    / ``StatusEvent`` intents to emit, and the raw damage dealt (so the
    caller can stop producing further attacks once the hero is down).
    No state is mutated here -- ``process_events`` applies the events.
    """
    events: List[Event] = []

    # base damage d(damn, damd); undead at midnight deal it twice
    # (C: midnight(), here World.midnight -- game state, read from the
    # world like any other, not a parameter)
    dmg = _dice(rng, mattk.damn, mattk.damd)
    if world.midnight and is_undead(mdat):
        dmg += _dice(rng, mattk.damn, mattk.damd)

    # negative armor class reduces damage instead of fully protecting
    # (C: hitmu reads the computed u.uac, not the base body AC)
    hero_ac = uac(world, hero)
    if dmg and hero_ac < 0:
        dmg -= _rnd(rng, -hero_ac)
        if dmg < 1:
            dmg = 1

    events.append(hitmsg(mon, mattk))
    if dmg > 0:
        events.append(
            DamageEvent(
                target=hero.id,
                amount=dmg,
                damage_type=adtyp_to_damage(mattk.adtyp),
                source=mon.id,
            )
        )

    # status the attack carries (C: make_sick / make_confused / ...)
    if mattk.adtyp in (AD_DRST, AD_DISE):
        events.append(StatusEvent(hero.id, "poison", _rnd(rng, 20)))
    elif mattk.adtyp == AD_CONF:
        events.append(StatusEvent(hero.id, "confusion", _dice(rng, 3, 4)))
    elif mattk.adtyp == AD_SLEE:
        events.append(StatusEvent(hero.id, "sleep", _rnd(rng, 10)))

    # the hero's passive counterattack (a no-op until the hero can be a
    # monster with passive attacks, i.e. polymorph)
    events += passiveum(world, mdat, hero, mon, mattk, rng)

    return events, dmg


# ------------------------------------------------------------
# A miss (C: missmu)
# ------------------------------------------------------------


def missmu(mon: Monster, mattk: Attack, nearmiss: bool = False) -> List[Event]:
    """The monster missed the hero (C: missmu)."""
    word = "just " if nearmiss else ""
    return [MessageEvent(f"🛡️ {mon.name} {word}misses you!")]


# ------------------------------------------------------------
# Explosion (C: explmu)
# ------------------------------------------------------------


def explmu(
    world: World, mon: Monster, hero: Monster, mattk: Attack, rng
) -> List[Event]:
    """The monster explodes in the hero's face (C: explmu).

    The hero is affected by the blast (blinded / hallucinating /
    elemental damage depending on the damage type) and the attacker takes
    the full blast as self-damage -- which is what kills an exploder.
    """
    # a cancelled exploder doesn't go off (C: if (mtmp->mcan) return)
    if getattr(mon, "mcan", 0):
        return []
    power = _dice(rng, mattk.damn, mattk.damd)
    events: List[Event] = [hitmsg(mon, mattk)]

    adtyp = mattk.adtyp
    if adtyp == AD_BLND and can_see(hero):
        events.append(StatusEvent(hero.id, "blind", power))
    elif adtyp == AD_HALU and not is_hallucinating(hero):
        events.append(StatusEvent(hero.id, "hallucination", power))
    elif adtyp in (AD_FIRE, AD_COLD, AD_ELEC):
        events.append(
            DamageEvent(
                target=hero.id,
                amount=power,
                damage_type=adtyp_to_damage(adtyp),
                source=mon.id,
            )
        )
    # the exploder dies: it takes the whole blast as self-damage
    events.append(
        DamageEvent(
            target=mon.id,
            amount=power,
            damage_type=adtyp_to_damage(adtyp),
            source=mon.id,
        )
    )
    return events


# ------------------------------------------------------------
# Passive counterattack (C: passiveum) -- scoped
# ------------------------------------------------------------


def passiveum(
    world: World, mdat: PerMonst, hero: Monster, mon: Monster, mattk: Attack, rng
) -> List[Event]:
    """The hero's passive counterattack, if it is a monster with one
    (C: passiveum).

    The hero's type is `MONS[PM_HUMAN]`, whose only non-weapon attack
    slot is `NO_ATK` (`Attack(NONE, PHYS, 0, 0)`): the scan below finds
    it, ``damn`` and ``damd`` are both 0 so no dice are rolled, and the
    PHYS damage type matches none of the branches -- a human hero has
    no passive attack, and the function draws nothing.  The structure
    is in place for the acid / stone / disenchant passive cases that
    become live once the hero can be polymorphed into such a monster.
    """
    olduasmon = hero.mdata
    if olduasmon is None:
        return []
    oldu = None
    for a in olduasmon.mattk:
        if a.aatyp in (AT_NONE, AT_BOOM):
            oldu = a
            break
    if oldu is None:
        return []
    if oldu.damn:
        tmp = _dice(rng, oldu.damn, oldu.damd)
    elif oldu.damd:
        tmp = _dice(rng, olduasmon.mlevel + 1, oldu.damd)
    else:
        tmp = 0
    events: List[Event] = []
    if oldu.adtyp == AD_ACID and not is_undead(mdat):
        if _rnd(rng, 2) == 1:
            events.append(MessageEvent(f"{mon.name} is splashed by your acid!"))
            if tmp:
                events.append(
                    DamageEvent(
                        target=mon.id,
                        amount=tmp,
                        damage_type=DamageType.ACID,
                        source=hero.id,
                    )
                )
        # the hero's acid corrodes the attacker's worn armour 1/30 (C:
        # passiveum AD_ACID -> erode_armor(mtmp, ERODE_CORRODE)); the
        # draw happens in every acid case, as in C.  C's 1/6
        # acid_damage(MON_WEP(mtmp)) weapon branch is dead in the subset
        # (monsters carry no weapons).
        if not _rn2(rng, 30):
            events += erode_armor(world, mon, ERODE_CORRODE, rng)
    # AD_STON / AD_ENCH and the "still a monster" (polymorph) branch are
    # deferred with those systems.
    return events


# ------------------------------------------------------------
# The main entry point (C: mattacku)
# ------------------------------------------------------------


def mattacku(
    world: World, mon_id: str, rng
) -> Generator[List[Event], List[Event], None]:
    """The monster attacks the hero (C: mattacku).

    Runs the monster's full attack sequence against the hero.  An
    EFFECT-YIELDING PRODUCER (the mhitm generator protocol,
    PLAN-MHITM-PURE.md phase 4): it YIELDS the event *intents*
    (messages, damage, statuses) and the driver
    (``rules.run_effects``) applies each batch before the loop resumes;
    the ranged arms delegate with ``yield from`` to the mthrowu
    generators (``breamu`` / ``spitmu`` / ``thrwmu``).  Monsters without
    a ``PerMonst`` type (``mon.mdata is None``) are not handled here;
    they use the simple melee path in ``step``.
    """
    mon = world.actors[mon_id]
    hero = world.hero
    if mon.mdata is None or not mon.alive or not hero.alive:
        return
    mdat: PerMonst = mon.mdata

    # C: calc_mattacku_vars (mhitu.c 446-463): range2 = !monnear(mtmp,
    # mux, muy) -- the monster is NOT adjacent to the (remembered)
    # hero.  PLAN-THROW.md phase G item 1: the melee attacks are gated
    # on it (C 803 / 825 / 840 / 845), and AT_WEAP routes to thrwmu at
    # range (C 883-886).  The remembered position is the live one
    # (divergence 13).  Without this gate a distant AT_WEAP monster
    # claws the hero through the room (PLAN-THROW.md section 6's trap).
    range2 = distmin(mon.pos, hero.pos) != 1

    # hit differential (C: mattacku): AC_VALUE(uac) + 10 + monster
    # level, -2 if the monster is trapped.  The effective AC is the
    # computed core.worn.uac (base - worn gear), and AC_VALUE makes the
    # single auditable draw only when it is negative (the
    # PLAN-ARMOR.md determinism note).  No LOS / Invis / displacement in
    # the runtime, so the "can't see you" and "multi-strike"
    # adjustments are omitted.
    tmp = ac_value(uac(world, hero), rng) + 10 + mdat.mlevel
    if is_stuck(mon):
        tmp -= 2
    if tmp <= 0:
        tmp = 1

    # C 726-741: a demon or a were-creature may summon help before it
    # swings (only when not cancelled and not at range).  summonmu is a
    # plain producer -- it calls makemon (a world mutation) and answers
    # its messages -- so its batch rides the next yield.
    # SKIP: mhitu.c 729 — needs polymorph — the mtmp->cham == NON_PM disjunct (no cham field)
    if not mon.mcan and not range2 and (is_demon(mdat) or is_were(mdat)):
        already_fleeing = mon.mflee != 0
        summon_events = summonmu(world, mon, True, rng)
        if summon_events:
            yield summon_events
        # a were-creature might have changed to beast form and become
        # afraid (C 734-739): the attack round is over
        if mon.mflee and not already_fleeing:
            return
        if mon.mdata is not None:
            mdat = mon.mdata

    prev = [M_ATTK_MISS] * NATTK
    # C stops the attack loop once the hero is down (mhitu.c 768-930 has
    # no "hero died" test because mdamageu() never returns).  The driver
    # (run_effects) applies every batch at the yield point, so hero.hp is
    # the APPLIED hp at the top of each iteration: the loop reads it live.
    # (No shadow projection: a local ledger would drift the moment
    # apply_damage answers a resistance -- the DamageEvent is swallowed
    # and the real hp never moves.)

    for i in range(NATTK):
        # The dead-hero gate is checked PER ATTACK, not only at entry:
        # C's mdamageu -> done_in_by never returns, so a fatal first
        # claw ends the round.  The gate reads the hero's HP (C's
        # u.uhp < 1), not the alive flag: the polymorph wave's
        # decision-6 arm rehumanizes a form-death at 1 hp -- a hero
        # that SURVIVES its form death is hp 1, ALIVE, and must not be
        # clawed again the same round; a 0-hp hero is C's done(DIED)
        # state either way.  The `rehumanized` flag (the form-death
        # rehumanize's "the round is over" signal) ends the loop too.
        if hero.hp <= 0 or (hero.you is not None and you(hero).rehumanized):
            break
        mattk = getmattk(mdat, i, prev)
        aatyp = mattk.aatyp
        if aatyp in (AT_NONE, AT_BOOM):
            continue
        if distance_atk_type(aatyp):
            if aatyp == AT_BREA and range2:
                # C 873-877: the monster breathes at range -- breamu
                # (mthrowu.c 1274-1278, PLAN-BREATH phase E).
                # SKIP: mhitu.c 876 — needs multi — nomul(0), C's "breamu takes care of displacement"
                # breamu is an effect-yielding generator
                # (PLAN-MHITM-PURE.md phase 4): the delegated batches
                # are applied by the driver at the yield point, so the
                # beam's events ride this stream once.
                from .mthrowu import breamu  # local import: the mhitu

                # <-> mthrowu edge stays one-way at import time

                result = yield from breamu(world, mon, mattk, rng)
                prev[i] = result
                continue
            if aatyp == AT_SPIT and range2:
                # C 878-881: the monster spits at range -- spitmu
                # (spitmm, the mthrowu.c port, phase H item 1).
                # SKIP: mhitu.c 881 — needs multi — nomul(0), C's "spitmu takes care of displacement" (no movement multipliers)
                from .mthrowu import spitmu  # local import: the mhitu

                # <-> mthrowu edge stays one-way at import time

                yield from spitmu(world, mon, mattk, rng)
                prev[i] = M_ATTK_HIT  # C: sum[i] = spitmu(...) returns
                # M_ATTK_HIT when the venom flew; the port's spitmu is a
                # generator returning nothing, and the substitution
                # bookkeeping (getmattk disease/hunger) never reads
                # SPIT, so HIT is the conservative default C's loop
                # itself does not distinguish here.
                continue
            if aatyp == AT_MAGC:
                # C 926-931: the AT_MAGC arm -- buzzmu at range,
                # castmu at melee (the mcastu.c port, Wave 198).
                # ``foundyou`` is the port's assume-sighted stand-in
                # (calc_mattacku_vars' LO5 half stays a named skip).
                from .mcastu import buzzmu, castmu

                if range2:
                    result = yield from buzzmu(world, mon, mattk, rng)
                else:
                    result = yield from castmu(world, mon, mattk, True, True, rng)
                prev[i] = result
                continue
            # the gaze arm is not ported yet (a STUB); AT_GAZE rides
            # the vision / polymorph ports
            continue
        if aatyp in (AT_CLAW, AT_KICK, AT_BITE, AT_STNG, AT_TUCH, AT_BUTT, AT_TENT):
            if range2:
                # C 803-804: the melee forms need adjacency
                continue
        if aatyp == AT_EXPL:
            if range2:
                continue  # C 840: an exploder detonates at melee only
            yield explmu(world, mon, hero, mattk, rng)
            break  # an explosion ends the attack sequence
        if aatyp == AT_ENGL:
            continue  # C 845 gates it on !range2 too; swallowing is
            # a STUB either way
            # SKIP: mhitu.c 845-846 — needs swallow — the AT_ENGL dispatch arm (gulpmu is a STUB)
        if aatyp == AT_HUGS:
            if range2:
                continue  # C 825: (!range2 && ...)
            # automatic only if the previous two attacks both hit (C)
            if not (i >= 2 and prev[i - 1] == M_ATTK_HIT and prev[i - 2] == M_ATTK_HIT):
                continue
        if aatyp == AT_KICK and mtrapped_in_pit(mon):
            continue
        if aatyp == AT_WEAP and range2:
            # C 883-886: the monster's ranged attack -- thrwmu (the
            # mthrowu.c port).  At melee (range2 false) C's weapon arm
            # (894-918, the hitval-adjusted melee) stands in as the
            # generic melee hit test below until the mon.c wave.
            from .mthrowu import thrwmu  # local import: the mhitu <->

            # mthrowu edge stays one-way at import time

            yield from thrwmu(world, mon, rng)
            continue

        # The dead-hero gate is checked PER ATTACK, not only at entry:
        # C's mdamageu -> done_in_by never returns, so a fatal first
        # claw ends the round.  The gate reads the hero's HP (C's
        # u.uhp < 1), not the alive flag: the polymorph wave's
        # decision-6 arm rehumanizes a form-death at 1 hp -- a hero
        # that SURVIVES its form death is hp 1, ALIVE, and must not be
        # clawed again the same round; a 0-hp hero is C's done(DIED)
        # state either way.
        if hero.hp <= 0:
            break
        # the hit roll + the damage dice are drawn BEFORE the yield
        # (C's mhitu draws them inline), so the driver's apply step
        # (which runs the form-death rehumanize) cannot interleave
        # between them -- the Wave-127 draw-order lesson, in the
        # generator's own frame.
        j = _rnd(rng, 20 + i)
        hit = tmp > j
        if hit:
            prev[i] = M_ATTK_HIT
            hit_events, _dmg = hitmu(world, mdat, mon, hero, mattk, rng)
            yield hit_events
        else:
            prev[i] = M_ATTK_MISS
            yield missmu(mon, mattk, nearmiss=(tmp == j))
        # the round ends once the hero's form has been rehumanized
        # (the polymorph wave's decision-6 arm): C's mdamageu ->
        # done_in_by never returns, so the fatal claw ends the round
        # -- the rehumanize IS the port's "the round is over" signal
        # for a form-death (the hero SURVIVES at 1 hp, but the round
        # is done; a second claw the same turn would be C's
        # post-done() attack).
        # the flag rides the hero's `You` extra (a hand-built Monster
        # fixture may carry no extra at all -- the getattr guard).
        if hero.you is not None and you(hero).rehumanized:
            break

    return


# ------------------------------------------------------------
# STUBs -- the C API surface, filled by the named ports
# ------------------------------------------------------------


def gulpmu(
    world: World, mon: Monster, hero: Monster, mattk: Attack, rng
) -> List[Event]:
    """STUB (C: gulpmu): the monster swallows the hero (or digests him
    if already swallowed).  Needs the swallow machinery (u.uswallow /
    u.ustuck / u.uswldtim) -- the mon.c / swallow port."""
    raise NotImplementedError("gulpmu: swallowing is not ported yet")


def expels(
    mon: Monster, hero: Monster, mdat: PerMonst, message: bool = True
) -> List[Event]:
    """STUB (C: expels): the swallower releases the hero.  Needs the
    swallow machinery -- the mon.c / swallow port."""
    raise NotImplementedError("expels: the swallow machinery is not ported yet")


def gulp_blnd_check(world: World, mon: Monster, hero: Monster) -> bool:
    """STUB (C: gulp_blnd_check): whether an engulfing blindness should
    take effect right now (e.g. when the blindfold comes off).  Needs
    the swallow machinery."""
    raise NotImplementedError("gulp_blnd_check: swallowing is not ported yet")


def gazemu(
    world: World, mon: Monster, hero: Monster, mattk: Attack, rng
) -> List[Event]:
    """STUB (C: gazemu): the monster's gaze attack.  Needs line-of-sight,
    stone resistance and polymorph -- the vision / polymorph ports."""
    raise NotImplementedError("gazemu: gazes are not ported yet")


def doseduce(
    world: World, mon: Monster, hero: Monster, mattk: Optional[Attack]
) -> List[Event]:
    """STUB (C: doseduce): the seduction sequence (the nymph / amorous
    demon undresses and drains the hero).  Needs equipment, money and
    alignment -- the do_wear / money / align ports."""
    raise NotImplementedError("doseduce: seduction is not ported yet")


def mayberem(mon: Monster, hero: Monster, item, what: str) -> None:
    """STUB (C: mayberem): the seducer tries to remove a piece of the
    hero's armor.  Needs the equipment machinery -- the do_wear port."""
    raise NotImplementedError("mayberem: seduction is not ported yet")


def summonmu(world: World, mon: Monster, youseeit: bool, rng) -> List[Event]:
    """C: summonmu (mhitu.c 955-1030) -- a demon or were-creature calls
    for help against the hero.

    A demon has a 1-in-16 chance (1-in-10 in Gehennom) of msummon
    (core.minion; the balrog and the amorous demon never call).  A
    were-creature re-runs the moon gate by hand (new_were, core.were --
    Protection_from_shape_changers blocks only the human -> beast
    direction) and then has a 1-in-10 chance of a were_summon horde.

    The caller (mattacku, C 726-741) has already checked the not-
    cancelled / not-at-range gates.  ``youseeit`` is C's argument; the
    port's mattacku passes its assume-sighted stand-in (True).
    """
    from .mondata import is_demon, is_human, is_were

    mdat = mon.mdata
    events: List[Event] = []
    if mdat is None:
        return events

    if is_demon(mdat):
        # C 966-972: a demon's chance to call for help; no such thing as
        # a demon were creature, so we're done either way
        from .dungeon import in_hell
        from .minion import PM_AMOROUS_DEMON, PM_BALROG, msummon

        if mdat.pmidx not in (PM_BALROG, PM_AMOROUS_DEMON):
            if not _rn2(rng, 10 if in_hell(world) else 16):
                events += msummon(world, mon.id, rng)
        return events

    if is_were(mdat):
        # C 974-985: the moon gate, repeated here for clarity (the same
        # criteria core.were.were_change uses)
        from .objects_defs import Prop
        from .props import has_property
        from .were import new_were, were_summon

        protected = has_property(world, world.hero, Prop.PROT_FROM_SHAPE_CHANGERS)
        if is_human(mdat):
            if not protected and not _rn2(rng, 5 - (2 if world.night else 0)):
                events += new_were(world, mon.id, rng, mon_moving=True)
        else:
            if protected or not _rn2(rng, 30):
                events += new_were(world, mon.id, rng, mon_moving=True)
        mdat = mon.mdata
        if mdat is None:
            return events

        # C 987-1027: maybe summon compatible critters (not blocked by
        # Protection_from_shape_changers)
        if not _rn2(rng, 10):
            from .hacklib_inflection import an, makeplural

            genericwere = "creature"
            if youseeit:
                events.append(MessageEvent(f"the {mon.name} summons help!"))
            got = were_summon(world, mdat, False, rng)
            numhelp, numseen = got.total, got.visible
            genericwere = got.generic
            if youseeit:
                if numhelp > 0:
                    if numseen == 0:
                        events.append(MessageEvent("You feel hemmed in."))
                else:
                    events.append(MessageEvent("But none comes."))
            else:
                # SKIP: mhitu.c 1007-1010 — needs sound — the !Deaf growl_sound line (no sound library)
                # SKIP: mhitu.c 1007-1010 — needs deafness — the Deaf from_nowhere disjunct
                from_nowhere = ""
                if numhelp > 0:
                    if numseen < 1:
                        events.append(MessageEvent("You feel hemmed in."))
                    else:
                        if numseen == 1:
                            buf = f"{an(genericwere)} appears"
                        else:
                            buf = f"{makeplural(genericwere)} appear"
                        events.append(
                            MessageEvent(f"{buf[:1].upper()}{buf[1:]}{from_nowhere}!")
                        )
        return events
    return events


def u_slip_free(
    world: World, mon: Monster, mattk: Attack, rng
) -> Tuple[bool, List[Event]]:
    """Whether the hero's greased / slippery clothing sheds a hug / wrap /
    brain-drain attack (C: u_slip_free, src/mhitu.c).

    ``mon`` is the ATTACKING monster (the subject of the slip-off message);
    the defender is the hero (C's u_slip_free is hero-specific, reading the
    u* globals -- here the hero's worn gear via which_armor).  Returns
    ``(slipped, events)``: ``slipped`` is True when the attack is shed and
    ``events`` holds the slip-off message plus, when a greased item's grease
    wears off, the "The grease wears off." line.  The greased flag is
    cleared in place (item equipment state, like the owornmask the don/doff
    paths set).

    No live call site yet (no demo monster hugs / wraps / drains); the call
    sites land with the monster-hug port.
    """
    # greased armor does not protect against AT_ENGL+AD_WRAP
    if mattk.aatyp == AT_ENGL:
        return False, []

    hero = world.hero
    # cloak, else suit, else shirt -- the C uarmc ? uarmc : uarm / uarmu
    obj = which_armor(None, hero, W_ARMC)
    if obj is None:
        obj = which_armor(None, hero, W_ARM)
    if obj is None:
        obj = which_armor(None, hero, W_ARMU)
    # a brain-drain (tentacle) attack is parried by the helmet, not the
    # body armour (C: if (mattk->adtyp == AD_DRIN) obj = uarmh)
    if mattk.adtyp == AD_DRIN:
        obj = which_armor(None, hero, W_ARMH)

    # greased (or oilskin) gear makes the monster slip off; the protection
    # might fail (1/3) when the gear is cursed (C: !obj->cursed || rn2(3))
    if (
        obj is not None
        and (obj.greased or obj.otyp == ObjType.OILSKIN_CLOAK.value)
        and (not obj.cursed or _rn2(rng, 3))
    ):
        verb = (
            "slips off of"
            if mattk.adtyp == AD_WRAP
            else "grabs you, but cannot hold onto"
        )
        adjective = "greased" if obj.greased else "slippery"
        events: List[Event] = [
            MessageEvent(f"{mon.name} {verb} your {adjective} {obj.name}!")
        ]
        # the grease wears off 1/2 of the time it protects (C: !rn2(2))
        if obj.greased and not _rn2(rng, 2):
            obj.greased = False
            events.append(MessageEvent("The grease wears off."))
        return True, events
    return False, []


def magic_negation(mon: Monster) -> int:
    """How much the hero's worn armour / protection negates an incoming
    magic attack (C: magic_negation, src/mhitu.c).

    The max a_can of the seven worn armour slots (the table's oc2), plus the
    protection increment -- +2 for a worn amulet of guarding, +1 for any
    other Protection source -- capped at 3 (C: ``if (mc > 3) mc = 3``).
    The slot scan reuses ``worn.which_armor`` over the carrier's inventory
    (PLAN-ARMOR.md decision 1).

    C gates the increment on an existing Protection source (EProtection /
    the high cleric's innate Protection).  The subset has no other
    Protection source (the prop-system port, PLAN-ARMOR.md phase 5), so a
    WORN amulet of guarding counts as the protection source itself and adds
    +2 on its own; the generic +1 path is kept for when the other sources
    land.  No live call site yet (hero-facing zaps / monster spells are
    unported); the call sites land with castmu / zap-on-hero.
    """
    mc = 0
    for mask in (W_ARM, W_ARMC, W_ARMH, W_ARMF, W_ARMS, W_ARMG, W_ARMU):
        it = which_armor(None, mon, mask)
        if it is not None and it.otyp:
            acan = int(OBJECTS[it.otyp].oc2)  # a_can
            if acan > mc:
                mc = acan
    amul = which_armor(None, mon, W_AMUL)
    via_amul = amul is not None and amul.otyp == ObjType.AMULET_OF_GUARDING.value
    gotprot = False  # other Protection sources: the prop-system port
    if gotprot or via_amul:
        mc += 2 if via_amul else 1
        if mc > 3:
            mc = 3
    return mc


def mon_avoiding_this_attack(mon: Monster, attkidx: int) -> bool:
    """STUB (C: mon_avoiding_this_attack): whether the monster is
    avoiding a particular attack because it has seen the hero resist
    it.  Needs the ``m_seenres`` bookkeeping -- the mon.c port."""
    raise NotImplementedError("mon_avoiding_this_attack: not ported yet")


def ranged_attk_available(mon: Monster) -> bool:
    """STUB (C: ranged_attk_available): whether the monster has a range
    attack it will actually use.  Needs the ``m_seenres`` bookkeeping."""
    raise NotImplementedError("ranged_attk_available: not ported yet")


def cloneu(world: World, mon: Monster, rng) -> Optional[str]:
    """STUB (C: cloneu): a gelatinous cube splits, leaving a clone.
    Needs the monster-spawn machinery -- the mon.c port.  Returns the
    new monster's id, or None."""
    raise NotImplementedError("cloneu: monster spawning is not ported yet")


def u_slow_down(hero: Monster) -> List[Event]:
    """STUB (C: u_slow_down): the hero's intrinsic speed is taken away.
    Needs the ability / speed system."""
    raise NotImplementedError("u_slow_down: the speed system is not ported yet")
