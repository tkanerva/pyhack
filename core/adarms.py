"""The monster-vs-monster attack-type family (port of src/uhitm.c's
``mhitm_ad_*`` arms + the ``mhitm_adtyping`` dispatch, 2280-4832).

This is group 5's biggest remaining system (the ``mhitm-ad`` ledger
token): what an attack's damage TYPE does when a monster hits another
monster.  C's ``mdamagem`` (mhitm.c 1016-1119) rolls the dice, calls
``mhitm_adtyping`` (uhitm.c 4781-4832 -- the adtyp switch), then applies
``mhm->damage``.  Before this wave the port routed EVERY adtyp through a
plain ``DamageEvent``; now the typed arms run and can zero, modify or
add to the damage and emit the status / message intents C's arms speak.

The porting contract (the mhitm EFFECT-YIELDING PRODUCER):
``mhitm_adtyping`` is a GENERATOR.  The arms are PLAIN functions: they
mutate the ``HitmonData`` scratch (``damage`` / ``hitflags`` / ``done``)
and append INTENT events (``MessageEvent`` / ``StatusEvent`` /
``DamageEvent`` / ``DrainLifeEvent`` / ``MonsterStoneEvent`` /
``ErodeArmorEvent``) to the caller's scratch batch; they never write the
world.  ``mhitm_adtyping`` flushes the batch with ``yield from
_apply_now(events)`` at the points where C's arm reads state back (the
kill arms, the poison's resistance re-read).  The driver
(``core.rules.run_effects``) applies each batch through
``process_events`` before the generator resumes.

Scope (Wave 237): the arms that map onto EXISTING event intents --
phys / stck / wrap / plys / slee / conf / halu / stun / rust / corr /
dcay / acid / dise / pest / famn / samu / heal / were / legs / ston /
blnd / drst / drli / deth / ench.  Wave 238 added the elemental trio
fire / cold / elec (uhitm.c 2520-2739's mhitm half) with their two
helpers -- mondata.on_fire (1411-1445) and monmove.golemeffects
(mon.c 5753-5780).  Wave 239 added the two status arms slow (3651-3687)
and tlpt (2858-2955) plus ``mgc_atk_negated``'s ``verbosely`` third
parameter ("avoids harm.", C 90-95): the five ported call sites that
pass TRUE in C (plys 3466, drli 2496, fire 2589, cold 2666, elec 2724)
now speak it.  Wave 240 added the curse arm curs (3014-3096).
The arms that need machinery the port does not have
yet stay NAMED SKIPS (each a ``SKIP:`` ledger row in ``core/uhitm.py``):
drin (eat_brains), dren (the energy system), slim (slime / newcham),
poly (mon_poly), ssex / sedu / sitm (the steal machinery), sgld (item
extraction), dgst (the digestion arms).

Wave 238's two deferred disjuncts (inside the ported elemental arms):
SKIP: uhitm.c 2613 — needs resistances — the ``defended(mdef, AD_FIRE)`` disjunct (the dragon-scales / artifact defends() machinery; the cold 2672 / elec 2730 arms are the same test)
SKIP: uhitm.c 2616 — needs display — the ``shieldeff(mdef->mx, mdef->my)`` flash (the cold 2675 / elec 2733 arms are the same call)

Wave 239's deferred disjunct (inside the ported slow arm):
SKIP: uhitm.c 3659 — needs resistances — the ``defended(mdef, AD_SLOW)`` gate (the dragon-scales / artifact defends() machinery)

Wave 240's deferred disjuncts (inside the ported curs arm):
SKIP: uhitm.c 3088 — needs deafness — the ``!Deaf`` gate around the laughter lines (no deaf state in the port)
SKIP: uhitm.c 3079-3080 — needs pet-sadness — the ``mdef->mtame && !gv.vis`` You(brief_feeling, "strangely sad") line
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Generator, List, Optional

from .events import (
    DamageEvent,
    DrainLifeEvent,
    ErodeArmorEvent,
    Event,
    MessageEvent,
    MonsterStoneEvent,
    StatusEvent,
)
from .hacklib import is_asleep
from .makemon import STRAT_WAITFORU  # noqa: E402
from .mondata import (
    PM_CLAY_GOLEM,
    PM_GREMLIN,
    PM_GHOUL,
    completelyburns,
    completelyrots,
    completelyrusts,
    haseyes,
    is_undead,
    is_were,
    on_fire,
    resists_acid,
    resists_cold,
    resists_elec,
    resists_fire,
    resists_poison,
    resists_ston,
)
from .monst import (
    AD_ACID,
    AD_BLND,
    AD_COLD,
    AD_CONF,
    AD_CORR,
    AD_CURS,
    AD_DCAY,
    AD_ELEC,
    AD_FIRE,
    AD_DETH,
    AD_DISE,
    AD_DRCO,
    AD_DRDX,
    AD_DRST,
    AD_DRLI,
    AD_ENCH,
    AD_FAMN,
    AD_HEAL,
    AD_HALU,
    AD_LEGS,
    AD_PEST,
    AD_PHYS,
    AD_PLYS,
    AD_RUST,
    AD_SAMU,
    AD_SLEE,
    AD_SLOW,
    AD_STCK,
    AD_STON,
    AD_STUN,
    AD_TLPT,
    AD_WRAP,
    AD_WERE,
    AT_CLAW,
    AT_KICK,
    AT_WEAP,
    Attack,
    S_FUNGUS,
    S_HUMAN,
)
from .monst_defs import MSLOW
from .types import DamageType, Monster, World, you

if TYPE_CHECKING:
    from .types import Item


@dataclass
class HitmonData:
    """C: struct mhitm_data -- the monster-vs-monster attack scratch.

    ``damage`` is C's ``mhm->damage`` (the dice mdamagem rolled, which
    the arms may zero / modify / add to); ``hitflags`` is C's
    ``mhm->hitflags`` (the M_ATTK_* bits); ``done`` is C's ``mhm->done``
    (an arm that resolved the attack sets it and mdamagem returns the
    hitflags without applying damage)."""

    damage: int = 0
    hitflags: int = 0
    done: bool = False


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1 (the house duck-typed adapter)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C rnd(n): a roll in 1..n."""
    return rng.randint(1, n)


def _dice(rng, n: int, x: int) -> int:
    """C d(n, x): the sum of n dice of x sides."""
    if n <= 0 or x <= 0:
        return 0
    return sum(rng.randint(1, x) for _ in range(n))


def _monnam(m: Monster) -> str:
    """C: Monnam(m) -- "the <name>" for a wild monster."""
    if m.is_hero:
        return "you"
    return f"the {m.name}"


def _mon_nam(m: Monster) -> str:
    """C: mon_nam(mdef) -- the hero reads "you"; a monster "it"."""
    if m.is_hero:
        return "you"
    return "it"


def _s_suffix(name: str) -> str:
    """C: s_suffix -- "the <name>'s"."""
    if name.endswith("s"):
        return f"{name}'"
    return f"{name}'s"


def _apply_now(events: List[Event]) -> Generator[List[Event], List[Event], None]:
    """Flush the pending intent batch to the driver (the mhitm idiom):
    yields the batch (cleared) and resumes only after the driver has
    applied it, so the read that follows sees the applied world."""
    yield events
    events.clear()


def _waitforu_clear(mdef: Monster) -> None:
    """C: ``mdef->mstrategy &= ~STRAT_WAITFORU`` -- the strategy bit the
    status arms clear.  The port writes it directly (the monmove idiom:
    mstrategy is a plain field, not a choke point)."""
    mdef.mstrategy &= ~STRAT_WAITFORU


def mgc_atk_negated(
    world: World,
    magr: Monster,
    mdef: Monster,
    rng,
    verbosely: bool = False,
    events: Optional[List[Event]] = None,
) -> bool:
    """C: mhitm_mgc_atk_negated (uhitm.c 74-99), the monster-vs-monster
    half: a cancelled attacker negates; else the target's magic_negation
    armour protection rolls ``rn2(10) >= 3 * armpro``.  The port's
    ``magic_negation`` (mhitu.py) reads the worn-slot a_can; monsters
    wear nothing in the subset, so armpro is 0 and C's roll never
    negates -- the roll is still spent (C's draw order).

    ``verbosely`` is C's third parameter (Wave 239): a NEGATED attack
    then speaks "avoids harm." (C 90-95) -- "You avoid harm." when the
    defender is the hero, else the ``gv.vis && canseemon(mdef)`` line
    (the port's ``can_see`` of the defender's square).  The message
    lands in the caller's ``events`` scratch batch.  C's mcan arm
    (83-84) returns BEFORE the message, so a cancelled attacker never
    speaks it."""
    from .mhitu import magic_negation  # local import: mhitu imports us

    if not magr.is_hero and magr.mcan:
        return True  # C 83-84: a cancelled attacker negates (no draw)
    armpro = magic_negation(mdef)
    negated = not (_rn2(rng, 10) >= 3 * armpro)  # C 86-87
    if negated and verbosely and events is not None:
        if mdef.is_hero:
            events.append(MessageEvent("You avoid harm."))  # C 91-92
        else:
            from .vision import can_see  # local import

            if can_see(world, mdef.pos):
                events.append(MessageEvent(f"{_monnam(mdef)} avoids harm."))  # C 93-94
    return negated


# ------------------------------------------------------------
# the arms (C: mhitm_ad_*, the mhitm half; plain functions)
# ------------------------------------------------------------


def _ad_phys(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_phys (3980-4200), the mhitm half: a weapon hit adds
    ``dmgval(mwep, mdef)``; a kick at a thick-skinned defender does no
    damage.  The non-weapon arms keep the dice mdamagem already rolled
    (the plain-damage path)."""
    # C 4130-4134: the weapon is only read for a WEAP / CLAW attack
    mwep: Optional["Item"] = None
    if mattk.aatyp in (AT_WEAP, AT_CLAW):
        from .mthrowu import mon_wielded  # local import

        mwep = mon_wielded(world, magr)
    if mwep is not None:
        # C 4145-4150: the petrifying-corpse stone arm is the stoning
        # head's job (mdamagem 1034-1059); the weapon damage adds here.
        from .uhitm import _RngLike  # local import: the weapon dmgval adapter
        from .weapon import dmgval  # local import

        pd = mdef.mdata
        if pd is not None:
            mhm.damage += dmgval(mwep, pd, _RngLike(rng))
        if mhm.damage < 1:
            mhm.damage = 1  # C 4156-4157
    elif mattk.aatyp == AT_KICK and mdef.mdata is not None:
        from .mondata import thick_skinned  # local import

        if thick_skinned(mdef.mdata):
            mhm.damage = 0  # C 4138-4141


def _ad_stck(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_stck (3305-3334), the mhitm half: a negated magic
    attack does no damage (the stick / grab state is the hero-side
    arm, not this one)."""
    if mgc_atk_negated(world, magr, mdef, rng):
        mhm.damage = 0  # C 3331-3332


def _ad_wrap(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_wrap (3336-3428), the mhitm half: a cancelled
    attacker does no damage; a zero-damage wrap that is seen speaks the
    "brushes against" line (the grab / coil state is hero-side)."""
    if magr.mcan:
        mhm.damage = 0  # C 3420-3421
    if not mhm.damage:
        from .vision import can_see  # local import

        if can_see(world, magr.pos) or can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"{_monnam(magr)} brushes against {_mon_nam(mdef)}.")
            )  # C 3423-3426


def _ad_plys(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_plys (3430-3476), the mhitm half: a 1-in-3 freeze of
    a mobile defender -- the "is frozen by" line + paralyze_monst (the
    port's frozen stand-in is the ``stuck`` counter)."""
    if not is_asleep(mdef) and not _rn2(rng, 3):
        if not mgc_atk_negated(world, magr, mdef, rng, True, events):
            from .vision import can_see  # local import

            if can_see(world, mdef.pos):
                events.append(
                    MessageEvent(f"{_monnam(mdef)} is frozen by {_monnam(magr)}.")
                )  # C 3467-3472
            events.append(
                StatusEvent(target=mdef.id, effect="stuck", duration=_rnd(rng, 10))
            )  # C: paralyze_monst(mdef, rnd(10))
            _waitforu_clear(mdef)


def _ad_slee(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_slee (3478-3522), the mhitm half: sleep an awake
    defender -- the "is put to sleep by" line + the sleep status.  C
    rolls sleep_monst twice (the second roll is the real one); the port
    rolls the duration once (the doubled roll is a no-op on the result).
    """
    if not is_asleep(mdef):
        from .mondata import resists_sleep  # local import

        pd = mdef.mdata
        if pd is None or not resists_sleep(pd):
            from .vision import can_see  # local import

            if can_see(world, mdef.pos):
                events.append(
                    MessageEvent(f"{_monnam(mdef)} is put to sleep by {_monnam(magr)}.")
                )  # C 3512-3517
            events.append(
                StatusEvent(target=mdef.id, effect="sleep", duration=_rnd(rng, 10))
            )  # C: sleep_monst(mdef, rnd(10), -1)
            _waitforu_clear(mdef)


def _ad_tlpt(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_tlpt (2858-2955), the mhitm half: a cancelled
    attacker, a lethal blow or a teleport-restricted level says
    nothing (C's short-circuit order); else a negated attack speaks the
    helper's "avoids harm." and the arm's "is not affected."; else the
    defender is teleported (rloc, no message) and the "suddenly
    disappears!" line is spoken when it was in sight before and is not
    after.  C's ``mhm->damage >= mdef->mhp`` tail (2948-2952) is DEAD
    code: the 2930 disjunct tests the same condition first, so the
    else-branch can only be reached with damage < mhp -- the port does
    not carry the unreachable clamp (a lethal blow short-circuits the
    arm whole: no roll, no teleport, no message)."""
    if magr.mcan or mhm.damage >= mdef.hp:
        return  # C 2930-2931: no negation message
    from .teleport import rloc, tele_restrict  # local import
    from .vision import can_see  # local import

    restricted, restr_events = tele_restrict(world, mdef)
    if restricted:
        events += restr_events  # C's tele_restrict "mysterious force" line
        return
    if mgc_atk_negated(world, magr, mdef, rng, True, events):  # C 2932
        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"{_monnam(mdef)} is not affected.")
            )  # C 2933-2934
        return
    was_seen = can_see(world, mdef.pos)  # C 2937 (canspotmon)
    name = _monnam(mdef)  # C 2941-2942: the name before the move
    _waitforu_clear(mdef)  # C 2943
    events += rloc(world, mdef, rng, msg=False)  # C 2944 (RLOC_NOMSG)
    if was_seen and not can_see(world, mdef.pos) and mdef.id != you(world.hero).usteed:
        events.append(MessageEvent(f"{name} suddenly disappears!"))  # C 2946-2947
    # C 2948-2952's clamp is unreachable (the 2930 disjunct already
    # returned for damage >= mhp) -- documented, not ported.


def _ad_slow(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_slow (3651-3687), the mhitm half: a non-negated slow
    attack drops the defender one speed step (mon_adjust_speed(-1)),
    clears its STRAT_WAITFORU strategy bit and -- when the speed really
    changed and the defender is in sight -- speaks the "slows down."
    line.  C's ``defended(mdef, AD_SLOW)`` gate (3659) is the deferred
    ``resistances`` machinery (the module docstring row); the negation
    roll is spent BEFORE it (C's draw order).  The damage rides (C's
    mhm is UNUSED)."""
    negated = mgc_atk_negated(world, magr, mdef, rng)  # C 3657 (FALSE)
    if negated or mdef.mspeed == MSLOW:
        return  # C 3678
    oldspeed = mdef.mspeed
    from .worn import mon_adjust_speed  # local import

    events += mon_adjust_speed(world, mdef, -1)  # C 3681
    _waitforu_clear(mdef)  # C 3682
    if mdef.mspeed != oldspeed:
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):
            events.append(MessageEvent(f"{_monnam(mdef)} slows down."))  # C 3683-3684


def _ad_conf(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_conf (3689-3726), the mhitm half: confuse an
    unconfused defender -- the "looks confused" line + the confusion
    status."""
    if not magr.mcan and not mdef.confused and not magr.mspec_used:
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"{_monnam(mdef)} looks confused.")
            )  # C 3720-3722
        events.append(StatusEvent(target=mdef.id, effect="confusion", duration=1))
        _waitforu_clear(mdef)


def _ad_halu(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_halu (3896-3921), the mhitm half: a seeing, eyed
    defender is confused (C sets ``mdef->mconf = 1`` -- the
    hallucination attack's monster-side effect IS confusion) and takes no
    damage."""
    mhm.damage = 0
    pd = mdef.mdata
    if not magr.mcan and pd is not None and haseyes(pd) and not is_asleep(mdef):
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):
            word = "more confused" if mdef.confused else "confused"
            events.append(MessageEvent(f"{_monnam(mdef)} looks {word}."))  # C 3913-3915
        events.append(StatusEvent(target=mdef.id, effect="confusion", duration=1))
        _waitforu_clear(mdef)


def _ad_stun(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_stun (4387-4422), the mhitm half: a cancelled
    attacker does nothing; else the "staggers for a moment" line + the
    stun status, then the plain physical damage."""
    if magr.mcan:
        return
    from .vision import can_see  # local import

    if can_see(world, mdef.pos):
        events.append(
            MessageEvent(f"{_monnam(mdef)} staggers for a moment.")
        )  # C 4414-4416
    events.append(StatusEvent(target=mdef.id, effect="stun", duration=1))
    _waitforu_clear(mdef)
    # C 4418: mhitm_ad_phys -- the plain damage rides (no weapon arm)


def _ad_rust(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_rust (2280-2335), the mhitm half: an iron golem falls
    to pieces (killed); else the armour erodes (ERODE_RUST) and the
    attack does no damage."""
    if magr.mcan:
        return
    pd = mdef.mdata
    if pd is not None and completelyrusts(pd):
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"{_monnam(mdef)} falls to pieces!")
            )  # C 2317-2319
        events.append(
            DamageEvent(
                target=mdef.id,
                amount=mdef.hp,
                damage_type=DamageType.MELEE,
                source=magr.id,
            )
        )  # C: monkilled(mdef, 0, AD_RUST)
        yield from _apply_now(events)
        mhm.hitflags = 4  # M_ATTK_DEF_DIED | (grow_up ? 0 : M_ATTK_AGR_DIED)
        mhm.done = True
        return
    events.append(ErodeArmorEvent(target=mdef.id, kind=1))  # ERODE_RUST
    _waitforu_clear(mdef)
    # C 2333-2334: the eroding attack itself does NO damage -- the
    # rolled dice must not ride _mdamagem's plain path
    mhm.damage = 0


def _ad_corr(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_corr (2337-2360), the mhitm half: the armour corrodes
    (ERODE_CORRODE) and the attack does no damage."""
    if magr.mcan:
        return
    events.append(ErodeArmorEvent(target=mdef.id, kind=3))  # ERODE_CORRODE
    _waitforu_clear(mdef)
    mhm.damage = 0  # C 2358


def _ad_dcay(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_dcay (2362-2415), the mhitm half: a wood / leather
    golem falls to pieces (killed); else the armour rots (ERODE_ROT) and
    the attack does no damage."""
    if magr.mcan:
        return
    pd = mdef.mdata
    if pd is not None and completelyrots(pd):
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"{_monnam(mdef)} falls to pieces!")
            )  # C 2397-2399
        events.append(
            DamageEvent(
                target=mdef.id,
                amount=mdef.hp,
                damage_type=DamageType.MELEE,
                source=magr.id,
            )
        )  # C: monkilled(mdef, 0, AD_DCAY)
        yield from _apply_now(events)
        mhm.hitflags = 4  # M_ATTK_DEF_DIED | AGR_DIED
        mhm.done = True
        return
    events.append(ErodeArmorEvent(target=mdef.id, kind=2))  # ERODE_ROT
    _waitforu_clear(mdef)
    mhm.damage = 0  # C 2413


def _ad_acid(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_acid (2741-2786), the mhitm half: a cancelled
    attacker does no damage; an acid-resistant defender is "covered but
    harmless" (no damage); else the "covered in acid! It burns!" lines.
    The 1-in-30 armour corrosion rides (ERODE_CORRODE); the weapon
    corrosion (acid_damage) is a named skip (no wielded-weapon
    corrosion)."""
    if magr.mcan:
        mhm.damage = 0
        return
    pd = mdef.mdata
    from .vision import can_see  # local import

    if pd is not None and resists_acid(pd):
        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(
                    f"{_monnam(mdef)} is covered in acid, but it seems harmless."
                )
            )  # C 2773-2776
        mhm.damage = 0
    elif can_see(world, mdef.pos):
        events.append(
            MessageEvent(f"{_monnam(mdef)} is covered in acid!")
        )  # C 2777-2778
        events.append(MessageEvent("It burns it!"))  # C 2779
    if not _rn2(rng, 30):
        events.append(ErodeArmorEvent(target=mdef.id, kind=3))  # ERODE_CORRODE
        yield from _apply_now(events)
    # C 2783-2784: the acid_damage(MON_WEP(mdef)) arm is a named skip


def _ad_fire(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_fire (2520-2623), the mhitm half: a negated magic
    attack does no damage; a paper / straw golem burns completely
    (monkilled -- the attack resolves, done); a fire-resistant defender
    is "doesn't seem to burn" and takes no damage (golemeffects still
    runs); else the "is on fire!" line (on_fire's phrase).  The
    pack-destroying collateral rides ``destroy_items`` (added to the
    attack's own damage) and the pack is ignited (``ignite_items`` --
    a documented no-op in the port).

    The two deferred disjuncts (``defended(mdef, AD_FIRE)`` -- the
    dragon-scales / artifact machinery -- and the ``shieldeff`` display
    flash) are the module docstring's ledger rows."""
    orig_dmg = mhm.damage
    if mgc_atk_negated(world, magr, mdef, rng, True, events):
        mhm.damage = 0  # C 2590-2591
        return
    pd = mdef.mdata
    from .vision import can_see  # local import

    if pd is not None and can_see(world, mdef.pos):
        events.append(
            MessageEvent(f"{_monnam(mdef)} is {on_fire(pd, mattk)}!")
        )  # C 2593-2594
    if pd is not None and completelyburns(pd):
        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"{_monnam(mdef)} burns completely!")
            )  # C 2598-2601
        events.append(
            DamageEvent(
                target=mdef.id,
                amount=mdef.hp,
                damage_type=DamageType.FIRE,
                source=magr.id,
            )
        )  # C 2602: monkilled(mdef, (char *) 0, AD_FIRE)
        yield from _apply_now(events)
        if mdef.alive:
            # C 2603-2607: the lifesaved defender -- the port has no
            # lifesaving (the standing `lifesaving` token), so this
            # branch is dead; the shape is kept
            mhm.hitflags = 0  # M_ATTK_MISS
            mhm.done = True
            return
        # C 2608-2609: M_ATTK_DEF_DIED | (grow_up(...) ? 0 : AGR_DIED)
        mhm.hitflags = 4
        mhm.done = True
        return
    if pd is not None and resists_fire(pd):
        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"The fire doesn't seem to burn {_mon_nam(mdef)}!")
            )  # C 2614-2615
        # C 2616: shieldeff(mdef->mx, mdef->my) -- the display flash is
        # the module docstring's `display` ledger row
        from .monmove import golemeffects  # local import: cycle-free at call time

        events += golemeffects(world, mdef, AD_FIRE, mhm.damage)  # C 2617
        mhm.damage = 0  # C 2618
    yield from _apply_now(events)
    from .destroy import destroy_items, ignite_items  # local import

    extra = yield from destroy_items(world, mdef, AD_FIRE, orig_dmg, rng)  # C 2620
    mhm.damage += extra
    events += ignite_items(world, mdef, rng)  # C 2621
    yield from _apply_now(events)


def _ad_cold(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_cold (2625-2681), the mhitm half: a negated magic
    attack does no damage; the "is covered in frost!" line; a
    cold-resistant defender is "doesn't seem to chill" and takes no
    damage (golemeffects runs); the pack-destroying collateral rides
    ``destroy_items``.  The ``defended`` / ``shieldeff`` disjuncts are
    the module docstring's ledger rows."""
    orig_dmg = mhm.damage
    if mgc_atk_negated(world, magr, mdef, rng, True, events):
        mhm.damage = 0  # C 2666-2667
        return
    pd = mdef.mdata
    from .vision import can_see  # local import

    if can_see(world, mdef.pos):
        events.append(
            MessageEvent(f"{_monnam(mdef)} is covered in frost!")
        )  # C 2670-2671
    if pd is not None and resists_cold(pd):
        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"The frost doesn't seem to chill {_mon_nam(mdef)}!")
            )  # C 2673-2674
        # C 2675: shieldeff -- the display flash (the `display` row)
        from .monmove import golemeffects  # local import: cycle-free at call time

        events += golemeffects(world, mdef, AD_COLD, mhm.damage)  # C 2676
        mhm.damage = 0  # C 2677
    yield from _apply_now(events)
    from .destroy import destroy_items  # local import

    extra = yield from destroy_items(world, mdef, AD_COLD, orig_dmg, rng)  # C 2679
    mhm.damage += extra


def _ad_elec(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_elec (2683-2739), the mhitm half: a negated magic
    attack does no damage; the "gets zapped!" line; a shock-resistant
    defender is "zap doesn't shock" and takes no damage (golemeffects
    runs); the pack-destroying collateral rides ``destroy_items``.  The
    ``defended`` / ``shieldeff`` disjuncts are the module docstring's
    ledger rows."""
    orig_dmg = mhm.damage
    if mgc_atk_negated(world, magr, mdef, rng, True, events):
        mhm.damage = 0  # C 2724-2725
        return
    pd = mdef.mdata
    from .vision import can_see  # local import

    if can_see(world, mdef.pos):
        events.append(MessageEvent(f"{_monnam(mdef)} gets zapped!"))  # C 2728-2729
    if pd is not None and resists_elec(pd):
        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"The zap doesn't shock {_mon_nam(mdef)}!")
            )  # C 2731-2732
        # C 2733: shieldeff -- the display flash (the `display` row)
        from .monmove import golemeffects  # local import: cycle-free at call time

        events += golemeffects(world, mdef, AD_ELEC, mhm.damage)  # C 2734
        mhm.damage = 0  # C 2735
    yield from _apply_now(events)
    from .destroy import destroy_items  # local import

    extra = yield from destroy_items(world, mdef, AD_ELEC, orig_dmg, rng)  # C 2737
    mhm.damage += extra


def _ad_dise(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_dise (4592-4619), the mhitm half: a fungus / ghoul /
    defended defender takes no disease damage (the plain damage rides
    for everyone else)."""
    pd = mdef.mdata
    if pd is not None:
        if pd.mlet == S_FUNGUS or pd.pmidx == PM_GHOUL or _dise_defended(mdef):
            mhm.damage = 0


def _dise_defended(mdef: Monster) -> bool:
    """C: defended(mdef, AD_DISE) -- the worn-gear disease protection.
    Monsters wear nothing in the subset, so this is always False (the
    named-skip shape: the artifact defends() machinery is unported)."""
    return False


def _ad_pest(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_pest (3807-3834), the mhitm half: treated the same as
    an AD_DISE attack (C rewrites the adtyp and delegates)."""
    alt = Attack(mattk.aatyp, AD_DISE, mattk.damn, mattk.damd)
    _ad_dise(world, magr, mdef, alt, mhm, rng, events)


def _ad_famn(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_famn (3776-3805), the mhitm half: a monster that does
    not eat takes no damage (the plain damage rides for eaters)."""
    pd = mdef.mdata
    if pd is not None:
        from .mondata import carnivorous, herbivorous, metallivorous  # local

        if not (carnivorous(pd) or herbivorous(pd) or metallivorous(pd)):
            mhm.damage = 0


def _ad_samu(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_samu (4569-4589), the mhitm half: no damage (the
    samurai / quest-nemesis attack is a hero-side steal arm)."""
    mhm.damage = 0


def _ad_heal(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_heal (4295-4385), the mhitm half: the plain physical
    damage (the nurse's heal arm is hero-side)."""
    # C 4381: mhitm_ad_phys -- the plain damage rides


def _ad_were(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_were (4264-4293), the mhitm half: the plain physical
    damage (the lycanthrope bite is hero-side)."""
    # C 4289: mhitm_ad_phys -- the plain damage rides


def _ad_legs(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_legs (4424-4489), the mhitm half: a cancelled
    attacker does no damage; else the plain physical damage (the leg
    wounding is hero-side)."""
    if magr.mcan:
        mhm.damage = 0
        return
    # C 4485: mhitm_ad_phys -- the plain damage rides


def _ad_ston(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_ston (4202-4262), the mhitm half: do_stone_mon -- a
    non-stone-resistant defender turns to stone (MonsterStoneEvent) and
    dies; the attack is resolved (done)."""
    if magr.mcan:
        return
    pd = mdef.mdata
    if pd is not None and not resists_ston(pd):
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"{_monnam(mdef)} turns to stone!")
            )  # C 3961-3962
        events.append(MonsterStoneEvent(target=mdef.id))
        yield from _apply_now(events)
        mhm.hitflags = 4  # M_ATTK_DEF_DIED | AGR_DIED
        mhm.done = True
        return
    mhm.damage = 1 if mattk.adtyp != AD_STON else 0  # C 3977


def _ad_blnd(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_blnd (2957-3012), the mhitm half: a seeing, eyed
    defender is blinded -- the "is blinded" line + the blind status; the
    attack does no damage.  C's can_blnd gate reduces to the haseyes +
    not-already-blind test (the worn-gear / gaze arms are hero-side)."""
    pd = mdef.mdata
    from .vision import can_see  # local import

    if pd is not None and haseyes(pd) and mdef.blind <= 0:
        if can_see(world, mdef.pos):
            events.append(MessageEvent(f"{_monnam(mdef)} is blinded."))  # C 2992-3001
        events.append(
            StatusEvent(
                target=mdef.id,
                effect="blind",
                duration=_dice(rng, mattk.damn, mattk.damd),
            )
        )  # C 3002-3006: d(damn, damd) + mblinded, capped at 127
        _waitforu_clear(mdef)
    mhm.damage = 0  # C 3009-3010


def _ad_drst(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_drst (3121-3165) + mhitm_really_poison (3103-3119),
    the mhitm half: a 1-in-8 poison -- the "<agr>'s poison was applied!"
    line, then the resistance check (the "poison doesn't seem to affect"
    line) or ``damage += rn1(10, 6)`` (the "poison was deadly..." line
    when it exceeds the defender's hp)."""
    if mgc_atk_negated(world, magr, mdef, rng) or _rn2(rng, 8):
        return
    from .vision import can_see  # local import

    if can_see(world, magr.pos):
        events.append(
            MessageEvent(f"{_s_suffix(_monnam(magr))} poison was applied!")
        )  # C 3107-3109 (mpoisons_subj reduces to "poison")
    pd = mdef.mdata
    if pd is not None and resists_poison(pd):
        if can_see(world, mdef.pos) and can_see(world, magr.pos):
            events.append(
                MessageEvent(f"The poison doesn't seem to affect {_mon_nam(mdef)}.")
            )  # C 3111-3113
    else:
        mhm.damage += _rnd(rng, 10) + 5  # C: rn1(10, 6) = 6..15
        if mhm.damage >= mdef.hp and can_see(world, mdef.pos):
            events.append(MessageEvent("The poison was deadly..."))  # C 3116-3117


def _ad_drli(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_drli (2444-2518), the mhitm half: a 1-in-3 life
    drain (or always, for Death's touch) -- the "becomes weaker!" line,
    the ``d(2, 6)`` damage, then the DrainLifeEvent (the max-hp
    reduction floored at m_lev + 1, the m_lev decrement, the level-0
    outright kill -- core.rules.apply_drain_life)."""
    is_death = mattk.adtyp == AD_DETH
    if is_death or (
        not _rn2(rng, 3)
        and not _drli_resisted(mdef)
        and not mgc_atk_negated(world, magr, mdef, rng, True, events)
    ):
        if not is_death:
            mhm.damage = _dice(rng, 2, 6)  # C 2498
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):
            events.append(
                MessageEvent(f"{_monnam(mdef)} becomes weaker!")
            )  # C 2499-2500
        # C 2501-2512: the level drain -- the max-hp reduction (floored
        # at m_lev + 1), the m_lev decrement and the level-0 outright
        # kill are the DrainLifeEvent intent (core.rules.apply_drain_life)
        events.append(DrainLifeEvent(target=mdef.id, damage=mhm.damage, source=magr.id))
        yield from _apply_now(events)
        mhm.damage = 0  # C 2474: the damage is already inflicted


def _drli_resisted(mdef: Monster) -> bool:
    """C: resists_drli(mdef) || defended(mdef, AD_DRLI).  The port's
    DRAIN_RES is a named skip (polymorph.py 59), so this reads the
    monster's mresists -- no DRLI bit exists, so it is always False
    (the documented shape)."""
    return False


def _ad_deth(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_deth (3836-3894), the mhitm half: an undead target
    takes halved damage; else the normal damage -- then the drain-life
    delegation (C's mhitm_deth label)."""
    pd = mdef.mdata
    if pd is not None and is_undead(pd) and mhm.damage > 1:
        mhm.damage = _rnd(rng, mhm.damage // 2)  # C 3889-3890
    yield from _ad_drli(world, magr, mdef, mattk, mhm, rng, events)


def _ad_ench(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_ench (3602-3649), the mhitm half: "there's no
    msomearmor() function, so just do damage" -- the plain damage rides
    (the disenchanter's drain_item arm is a named skip)."""


def _ad_curs(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_curs (3014-3096), the mhitm half: a gremlin's curse
    does nothing in daylight (3061-3062); else, when the attacker is
    not cancelled and ``rn2(10)`` fires, the defender is cancelled
    (``mdef.mcan = True``), its STRAT_WAITFORU bit is cleared (3065), a
    werecreature turns (``were_change``, 3066-3067), a clay golem is
    destroyed (the "Some writing vanishes..." + "is destroyed!" lines,
    3070-3073, then C's ``mondied``) and anything else draws the unseen
    laugh / "<X> chuckles." line (3088-3093).  C's ``!Deaf`` gate
    (3088) is the standing ``deafness`` token, the ``mtame`` gloom line
    (3079-3080) the standing ``pet-sadness`` token, and C's
    ``!DEADMONSTER`` lifesave arm (3075-3078) is dead in the port (the
    standing ``lifesaving`` token)."""
    pd = mdef.mdata
    pa = magr.mdata
    if pa is not None and pa.pmidx == PM_GREMLIN and not world.night:
        return  # C 3061-3062
    if magr.mcan or _rn2(rng, 10):
        return  # C 3063
    mdef.mcan = True  # C 3064: cancelled regardless of lifesave
    _waitforu_clear(mdef)  # C 3065
    if pd is not None and is_were(pd) and pd.mlet != S_HUMAN:
        from .were import were_change  # local import

        events += were_change(world, mdef.id, rng)  # C 3066-3067
    if pd is not None and pd.pmidx == PM_CLAY_GOLEM:
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):  # C 3069 (gv.vis && canseemon)
            events.append(
                MessageEvent(
                    f"Some writing vanishes from {_s_suffix(_monnam(mdef))} head!"
                )
            )  # C 3070-3071
            events.append(MessageEvent(f"{_monnam(mdef)} is destroyed!"))  # C 3072
        events.append(
            DamageEvent(
                target=mdef.id,
                amount=mdef.hp,
                damage_type=DamageType.MELEE,
                source=magr.id,
            )
        )  # C 3074: mondied(mdef)
        yield from _apply_now(events)
        # C 3075-3078's !DEADMONSTER lifesave arm is dead in the port
        # (the standing `lifesaving` token); C 3079-3080's mtame gloom
        # line is the pet-sadness ledger row.
        mhm.hitflags = 4  # M_ATTK_DEF_DIED | (grow_up ? 0 : M_ATTK_AGR_DIED)
        mhm.done = True
        return
    from .mhitm import _gv_vis  # local import
    from .vision import can_see  # local import

    if not _gv_vis(world, magr, mdef):  # C 3089 (the !Deaf gate is the row)
        events.append(MessageEvent("You hear laughter."))  # C 3090
    elif can_see(world, magr.pos):
        events.append(MessageEvent(f"{_monnam(magr)} chuckles."))  # C 3092


# ------------------------------------------------------------
# the dispatch (C: mhitm_adtyping, uhitm.c 4781-4832)
# ------------------------------------------------------------


def mhitm_adtyping(
    world: World,
    magr: Monster,
    mattk: Attack,
    mdef: Monster,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_adtyping (4781-4832) -- the adtyp switch.  Dispatches to
    the monster-vs-monster arms; an unmapped adtyp leaves the damage
    untouched (C's default zeroes it -- the port keeps the dice for the
    plain-damage path, so an unmapped type deals its plain damage)."""
    adtyp = mattk.adtyp
    if adtyp == AD_PHYS:
        _ad_phys(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_STCK:
        _ad_stck(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_WRAP:
        yield from _apply_now(events)
        _ad_wrap(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_PLYS:
        _ad_plys(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_SLEE:
        _ad_slee(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_CONF:
        _ad_conf(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_HALU:
        _ad_halu(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_STUN:
        _ad_stun(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_RUST:
        yield from _ad_rust(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_CORR:
        _ad_corr(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_DCAY:
        yield from _ad_dcay(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_ACID:
        yield from _ad_acid(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_FIRE:
        yield from _ad_fire(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_COLD:
        yield from _ad_cold(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_ELEC:
        yield from _ad_elec(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_DISE:
        _ad_dise(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_PEST:
        _ad_pest(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_FAMN:
        _ad_famn(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_SAMU:
        _ad_samu(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_HEAL:
        _ad_heal(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp in (AD_DRST, AD_DRDX, AD_DRCO):
        _ad_drst(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_DRLI:
        yield from _ad_drli(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_DETH:
        yield from _ad_deth(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_STON:
        yield from _ad_ston(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_BLND:
        _ad_blnd(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_LEGS:
        _ad_legs(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_ENCH:
        _ad_ench(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_WERE:
        _ad_were(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_SLOW:
        _ad_slow(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_TLPT:
        _ad_tlpt(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_CURS:
        yield from _ad_curs(world, magr, mdef, mattk, mhm, rng, events)
    # the named-skip arms (C dispatches them; the port leaves the dice):
    #   AD_DREN (the energy system), AD_SLIM (slime / newcham),
    #   AD_POLY (mon_poly), AD_SSEX / AD_SEDU / AD_SITM (the steal
    #   machinery), AD_SGLD (item extraction), AD_DGST (the digestion
    #   arms), AD_DRIN (eat_brains),
    #   AD_MAGM / AD_DISN / AD_SPC* (no arms).
    # Each stays a ``SKIP:`` ledger row in core/uhitm.py's docstring.


__all__ = [
    "HitmonData",
    "mhitm_adtyping",
    "mgc_atk_negated",
]
