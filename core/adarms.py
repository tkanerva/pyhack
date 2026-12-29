"""The monster-vs-monster attack-type family (port of src/uhitm.c's
``mhitm_ad_*`` arms + the ``mhitm_adtyping`` dispatch, 2280-4832).

This is group 5's biggest remaining system (the ``mhitm-ad`` ledger
token): what an attack's damage TYPE does when a monster hits another
monster.  C's ``mdamagem`` (mhitm.c 1016-1119) rolls the dice, calls
``mhitm_adtyping`` (uhitm.c 4781-4832 -- the adtyp switch), then applies
``mhm->damage``.  Before this wave the port routed EVERY adtyp through a
plain ``DamageEvent``; now the typed arms run and can zero, modify or
add to the damage and emit the status / message intents C's arms speak.

Wave 242 added the slime arm slim (3525-3600, the mhitm half) over the
newcham machinery (the forced PM_GREEN_SLIME shape, C's ncflags
reduction); Wave 243 the energy-drain arm dren (2417-2442, the mhitm
half) with its helper xdrainenergym (mhitm.c 1459-1470, the
mspec_used drain limit + the magic / breath attack gate).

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
now speak it.  Wave 240 added the curse arm curs (3014-3096); Wave 241 the polymorph
arm poly (3728-3774, the mhitm half) with ``mon_poly`` (mhitm.c
1121-1207) as ``_mon_poly``.
Wave 245 added the brain-eating arm drin (3167-3303, ALL THREE halves:
the uhitm hero-eats half over the new ``core/eat.py`` ``eat_brains``,
eat.c 606-759; the mhitu half with its helmet ``rn2(8)`` block, the
Half-physical halving + ``mdamageu``, the DUNCE_CAP-gated
``eat_brains``, ``adjattrib(A_INT, -rnd(2))`` and the two ``!rn2(5)``
tails; the mhitm half over ``eat_brains``' mhitm arm) with the
``HitmonData.skipdrin`` field (C's ``gs.skipdrin``, read by
mattackm's loop gate at mhitm.c 387-388).
Wave 247 added the digestion arm dgst (uhitm.c 4491-4567, ALL THREE
halves: the uhitm / mhitu halves zero the damage; the mhitm half is the
Rider-fatal head, the Burrrrp! + wake tail, the full-hp damage, the
corpse_chance gate over the new local ``corpse_chance`` (mon.c
3184-3254, the non-swallowed half) and the pet-nutrition chain) with
its post-death siblings ``_digestion_tail`` (mhitm.c 1096-1116, the
newcham / grow_up / healmon chain, wired into ``core.mhitm.
_mdamagem``) and ``grow_up``'s first port caller (makemon.c 2050).

The arms that need machinery the port does not have
yet stay NAMED SKIPS (each a ``SKIP:`` ledger row in ``core/uhitm.py``):
ssex / sedu / sitm (the steal machinery).

Wave 238's two deferred disjuncts (inside the ported elemental arms):
SKIP: uhitm.c 2613 — needs resistances — the ``defended(mdef, AD_FIRE)`` disjunct (the dragon-scales / artifact defends() machinery; the cold 2672 / elec 2730 arms are the same test)
SKIP: uhitm.c 2616 — needs display — the ``shieldeff(mdef->mx, mdef->my)`` flash (the cold 2675 / elec 2733 arms are the same call)

Wave 239's deferred disjunct (inside the ported slow arm):
SKIP: uhitm.c 3659 — needs resistances — the ``defended(mdef, AD_SLOW)`` gate (the dragon-scales / artifact defends() machinery)

Wave 240's deferred disjuncts (inside the ported curs arm):
SKIP: uhitm.c 3088 — needs deafness — the ``!Deaf`` gate around the laughter lines (no deaf state in the port)
SKIP: uhitm.c 3079-3080 — needs pet-sadness — the ``mdef->mtame && !gv.vis`` You(brief_feeling, "strangely sad") line

Wave 241's deferred disjuncts (inside the ported poly arm / ``_mon_poly``):
SKIP: mhitm.c 1152-1153 — needs display — the resists_magm shieldeff_mon flash (the standing ``display`` token; the cold 2675 / elec 2733 arms are the same call)
SKIP: mhitm.c 1154-1156 — needs resistances — the ``resist(mdef, WAND_CLASS, 0, TELL)`` general-magic-resistance lottery (the mr table read + the TELL flash; C's resist() ALSO spends an ``rn2(100 + alev - dlev)`` draw -- zap.c 6114 -- so a real game's draw stream diverges after this branch)
SKIP: mhitm.c 1157-1158 — needs cham — the ``mdef->cham == NON_PM`` / ``pm_to_cham`` system-shock gate (the port carries no per-monster ``cham`` field; the gate rides the row's shapeshifter flag instead)
SKIP: mhitm.c 1193 — needs noteleport — ``_mon_poly``'s ``tele_restrict(magr)`` guard around the attacker's ``rloc`` (the port's rloc is a plain random relocate)
SKIP: muse.c 3049-3057 — needs slime — ``munslime``'s fire-breather self-burn escape (the port has no slime state; the arm is dead until the slime system lands)
SKIP: mhitm.c 3736-3763 — needs hero-weapon — the arm's uhitm / mhitu halves (the ported arms are the mhitm family; the hero-hit dispatches live in core/uhitm.py's hitum and core/mhitu.py)

Wave 242's deferred disjuncts (inside the ported slim arm):
SKIP: uhitm.c 3553-3574 — needs hero-weapon — the arm's mhitu half (a slime attacker hitting the hero; the mdef == youmonst dispatches live in core/mhitu.py)
SKIP: uhitm.c 3583 — needs vision — the ncflags canseemon(mdef) half of the visibility test (C's gv.vision_full_recalc && mcansee; the port stands on the hero IN_SIGHT can_see alone -- no per-monster knowledge state)

Wave 245's deferred disjuncts (inside the ported drin arm):
SKIP: uhitm.c 3204-3212 — needs mdefend — the uhitm half's m_slips_free roll and the defender-helmet rn2(8) block (the standing mdefend row, uhitm.c 2055-2093)
SKIP: uhitm.c 3213-3220 — needs lifesaving — the uhitm half's lifsav amulet read + the consumed-amulet skipdrin tail (the port has no lifesaving state; the amulet can never disappear)
SKIP: uhitm.c 3225 — needs resistances — the mhitu half's defends(AD_DRIN, uwep) disjunct (the dragon-scales / artifact defends() machinery; the standing resistances token)
SKIP: uhitm.c 3265 — needs spells — the mhitu half's losespells() call (the spellbook / spell-loss system; the standing `spells` token)
SKIP: uhitm.c 3299-3301 — needs lifesaving — the mhitm half's lifsav amulet read + the consumed-amulet skipdrin tail (same as the uhitm half's)

Wave 247's deferred disjuncts (inside the ported dgst arm + ``_digestion_tail``):
SKIP: uhitm.c 4530-4534 — needs setvoice — the ``SetVoice`` Burrrrp! sound-effect draw (no sound queue)
SKIP: uhitm.c 4538-4539 — needs lifesaving — the ``mlifesaver(mdef)`` read (the port has no lifesaving state)
SKIP: mon.c 3197-3202 — needs lich-quests — ``corpse_chance``'s Vlad / LICH dust arm
SKIP: mon.c 3246-3247 — needs level-specific-nocorpse — ``corpse_chance``'s LEVEL_SPECIFIC_NOCORPSE gate
SKIP: mhitm.c 1099-1100 — needs cham — ``_digestion_tail``'s shapeshifter-revert arm (the port carries no ``cham`` field)
SKIP: mhitm.c 1111 — needs prop-system — ``_digestion_tail``'s ``mon_givit`` arm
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
from .hacklib import is_asleep, is_blind, is_hallucinating
from .makemon import STRAT_WAITFORU  # noqa: E402
from .mondata import (
    PM_CLAY_GOLEM,
    PM_FAMINE,
    PM_GREMLIN,
    PM_GHOUL,
    PM_PESTILENCE,
    attacktype,
    bigmonst,
    completelyburns,
    completelyrots,
    completelyrusts,
    has_head,
    haseyes,
    is_mplayer,
    is_rider,
    is_undead,
    is_were,
    on_fire,
    resists_acid,
    resists_cold,
    resists_elec,
    resists_fire,
    resists_poison,
    resists_ston,
    slimeproof,
    verysmall,
)
from .objects import Prop
from .monst import (
    AD_ACID,
    AD_BLND,
    AD_COLD,
    AD_CONF,
    AD_CORR,
    AD_CURS,
    AD_DCAY,
    AD_DGST,
    AD_ELEC,
    AD_FIRE,
    AD_DETH,
    AD_DISE,
    AD_DRCO,
    AD_DRDX,
    AD_DRST,
    AD_DRLI,
    AD_DREN,
    AD_DRIN,
    AD_ENCH,
    AD_FAMN,
    AD_HEAL,
    AD_HALU,
    AD_LEGS,
    AD_PEST,
    AD_PHYS,
    AD_PLYS,
    AD_POLY,
    AD_RUST,
    AD_SAMU,
    AD_SEDU,
    AD_SITM,
    AD_SLEE,
    AD_SGLD,
    AD_SLIM,
    AD_SLOW,
    AD_SSEX,
    AD_STCK,
    AD_STON,
    AD_STUN,
    AD_TLPT,
    AD_WRAP,
    AD_WERE,
    MONS,
    PM_NAMES,
    AT_BOOM,
    AT_BREA,
    AT_CLAW,
    AT_ENGL,
    AT_KICK,
    AT_MAGC,
    AT_WEAP,
    G_FREQ,
    G_NOCORPSE,
    Attack,
    S_FUNGUS,
    S_HUMAN,
    S_NYMPH,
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
    # C: gs.skipdrin -- the mind-flayer verbosity / death control
    # (uhitm.c 3194 / 3228 / 3253 / 3283; read by mattackm's loop at
    # mhitm.c 387-388).  C keeps it in the global game state; the port
    # carries it on the per-attack scratch (the mattackm loop resets it
    # per attack, C's gs.skipdrin = FALSE at 372).
    skipdrin: bool = False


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
        if pd is None or not resists_sleep(mdef):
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
    """C: mhitm_ad_stun (4387-4422), all three halves.

    - the mhitm half (4410-4421): a cancelled attacker does nothing; else
      the "staggers for a moment" line (the stagger-verb ladder, C
      4415-4416: ``makeplural(stagger(pd, "stagger"))``) + the stun
      status, then the plain physical damage;
    - the mhitu half (4403-4409): ``!magr->mcan && !rn2(4)`` stuns the
      hero (C's ``make_stunned((HStun & TIMEOUT) + damage)``) and halves
      the damage.  The LIVE hero path is ``core.mhitu.hitmu`` (it does
      not route through this dispatch); this branch keeps the dispatch
      C-faithful for direct calls.  ONE rn2(4) draw;
    - the uhitm half (4394-4402) is DEAD in the port (the hero-attack
      side's ``damageum`` is a STUB, uhitm.py -- the standing
      ``hero-weapon`` row); C's line would read
      ``makeplural(stagger(pd, "stagger"))`` too."""
    if mdef.is_hero:
        # C 4403-4409: the mhitu half (the hitmsg half already rode in
        # hitmu's own line)
        if not magr.mcan and not _rn2(rng, 4):
            mhm.damage //= 2  # C 4408
            events.append(
                StatusEvent(target=mdef.id, effect="stun", duration=mhm.damage)
            )
        return
    if magr.mcan:
        return
    from .hacklib_inflection import makeplural  # local import
    from .mondata import stagger  # local import
    from .vision import can_see  # local import

    pd = mdef.mdata
    if can_see(world, mdef.pos):
        verb = makeplural(stagger(pd, "stagger")) if pd is not None else "staggers"
        events.append(MessageEvent(f"{_monnam(mdef)} {verb} for a moment."))
    # C 4417: mdef->mstun = 1 -- the bare write; the port's StatusEvent
    # carries the apply_stun "staggers..." line (the documented
    # replacement, apply_stun's docstring)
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

    if pd is not None and resists_acid(mdef):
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
    if pd is not None and resists_fire(mdef):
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
    if pd is not None and resists_cold(mdef):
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
    if pd is not None and resists_elec(mdef):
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
    """C: mhitm_ad_ston (4202-4262).  The mhitu half (``mdef.is_hero``,
    4212-4253): the hit line, the 1/3 hiss ladder (the cancelled-attacker
    cough / the hallucination kiss / the "hissing!" / "seems to grimace."
    lines) and the ``!rn2(10) || moonphase == NEW_MOON`` glare roll that
    runs ``do_stone_u`` (uhitm.c 3923-3942 -- the port's, Wave 244); a
    successful glare sets ``M_ATTK_HIT`` + ``done``.  The mhitm half:
    do_stone_mon -- a non-stone-resistant defender turns to stone
    (MonsterStoneEvent) and dies; the attack is resolved (done)."""
    if mdef.is_hero:
        from .mhitu import hitmsg  # local import: mhitu imports us

        events.append(hitmsg(magr, mattk))  # C 4214
        if _rn2(rng, 3) == 0:  # C 4215: the !rn2(3) hiss roll
            if magr.mcan:  # C 4216-4218: the cancelled-attacker cough
                events.append(
                    MessageEvent(f"a cough from {_mon_nam(magr)}!")
                )  # C 4217-4218 (the !Deaf gate: no deaf state)
            else:
                if is_hallucinating(world.hero) and not is_blind(world.hero):
                    # C 4220-4224: the hallucination kiss (the
                    # se_cockatrice_hiss soundeffect is the display
                    # no-op; You_hear handles Deaf)
                    events.append(MessageEvent("hissing."))
                    events.append(
                        MessageEvent(
                            f"{_monnam(magr)} appears to be blowing you a kiss..."
                        )
                    )
                else:
                    events.append(
                        MessageEvent(f"{_s_suffix(magr.name)} hissing!")
                    )  # C 4225-4226 (the !Deaf gate: no deaf state)
                # C 4245-4250: the glare roll -- C's `||` evaluates
                # the rn2(10) draw FIRST even on a new moon (the new
                # moon only decides the OUTCOME, not the draw);
                # a cancelled attacker never reaches here
                if _rn2(rng, 10) == 0 or world.moonphase == 0:
                    from .uhitm import do_stone_u  # local import

                    if do_stone_u(world, magr, events, rng):
                        from .mhitu import M_ATTK_HIT  # local import

                        mhm.hitflags = M_ATTK_HIT  # C 4247
                        mhm.done = True
                        yield from _apply_now(events)
                        return
        return
    if magr.mcan:
        return
    pd = mdef.mdata
    if pd is not None and not resists_ston(mdef):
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
    if pd is not None and resists_poison(mdef):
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


def _mon_poly(
    world: World,
    magr: Monster,
    mdef: Monster,
    dmg: int,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], int]:
    """C: mon_poly (mhitm.c 1121-1207), the MONSTER-vs-MONSTER half --
    the wave-241 port.  C's order: ``resists_magm(mdef)`` (the shield
    flash is the standing ``display`` row) -> ``resist(mdef, WAND_CLASS,
    0, TELL)`` (the general magic-resistance lottery is the standing
    ``resistances`` row) -> the ``!rn2(25)`` system shock: the "shudders!"
    line, ``dmg += (mhpmax + 1) / 2`` and the whole of it lands on the
    defender (C's own ``mhp -= dmg`` -- the lethal DamageEvent idiom of
    the rust / decay kill arms; C's monkilled / xkilled tail rides
    ``done(DIED)`` with no line, the port's death tail) -> else
    ``newcham(mdef, NULL, NO_NC_FLAGS)": on success the "turns into" /
    "freakish metamorphosis" line (the port's ``was_seen`` / ``verbosely``
    reduction: the name prefix is ``_monnam``) and, when the ATTACKER can
    teleport, its ``rloc(magr, RLOC_MSG)`` (C's ``tele_restrict`` / hero
    ``tele()`` halves are dead -- the attacker is always a monster);
    else the ``nothing_happens`` tail (verbose-gated -- C's
    ``flags.verbose`` reads FALSE in the port).  The system-shock arm's
    ``mdef->cham`` gate (1157-1158) is the standing ``cham`` row: the
    port has no per-monster cham field, so ``pm_to_cham(monsndx(data))``
    (the row's shapeshifter flag) carries the gate.  C's 1127-1145 hero
    (youmonst) arm is the ``hero-weapon`` row (the mhitu / uhitm callers
    never reach this module)."""
    from .mondata import can_teleport, resists_magm
    from .mhitm import _gv_vis  # local import: mhitm imports us

    pd = mdef.mdata
    if pd is not None and resists_magm(mdef):
        # C 1150-1153: magic resistance -- the shieldeff flash is the
        # named skip (the display token); C falls through to the tail
        # and returns the dice UNTOUCHED (the blow rides).
        return dmg
    before = _monnam(mdef)  # C 1149: Strcpy(Before, Monnam(mdef))
    if _rn2(rng, 25) == 0 and pm_to_cham_gate(mdef):  # C 1157-1159
        # the cham gate (C 1157-1159): no cham field in the port, so the
        # row's shapeshifter flag carries ``pm_to_cham != NON_PM``.
        if _gv_vis(world, magr, mdef):
            events.append(MessageEvent(f"{before} shudders!"))  # C 1162-1163
        dmg += (mdef.max_hp + 1) // 2  # C 1165: system shock
        # C 1166-1167: the shock damage lands on the defender NOW
        # (mhp -= dmg -- the dice PLUS the shock half, NOT a forced
        # kill) and the attack's own dice are zeroed; C's DEADMONSTER
        # -> monkilled(mdef, "", AD_RBRE) tail (1168-1173) kills with
        # no line -- the port rides the DamageEvent (apply_damage's
        # death tail speaks when it IS lethal).
        events.append(
            DamageEvent(
                target=mdef.id,
                amount=dmg,
                damage_type=DamageType.MELEE,
                source=magr.id,
            )
        )
        yield from _apply_now(events)
        return 0
    from .polymorph import newcham  # local import: polymorph imports us
    from .vision import can_see  # local import

    was_seen = can_see(world, mdef.pos)  # C 1176 (the port's knowledge stand-in)
    # C 1174: newcham(mdef, NULL, NO_NC_FLAGS) -- the random-shape
    # monster polymorph; the port's show_msg is FALSE (C's arm speaks
    # its own line below, 1175-1188).
    events += newcham(world, mdef.id, rng, show_msg=False)
    changed = mdef.mdata is not pd  # C's newcham-returned-true test
    if changed:
        # C 1177: verbosely = flags.verbose || !was_seen -- the port's
        # flags.verbose is ALWAYS on (the standing no-options rule), so
        # verbosely is TRUE and the freakish wording always runs.
        verbosely = True
        freaky = " undergoes a freakish metamorphosis"
        if was_seen:  # C 1179: canspotmon(mdef)
            events.append(  # C 1180-1184
                MessageEvent(
                    f"{before}{freaky if verbosely else ''}"
                    f"{' and' if verbosely else ''} turns into {_indef(mdef)}."
                )
            )
        elif magr.is_hero:  # C 1185-1187 (was_seen || magr == youmonst)
            events.append(
                MessageEvent(
                    f"{before}{freaky}{' and disappears' if was_seen else ''}."
                )
            )
        dmg = 0  # C 1189: the transformation absorbs the blow
        pa = magr.mdata
        if pa is not None and can_teleport(pa):  # C 1190-1195
            # C 1193: the tele_restrict guard around the attacker's rloc
            # (SKIP: mhitm.c 1193 -- needs noteleport -- C's noteleport_level
            # gate; the port's rloc is a plain random relocate)
            from .teleport import rloc  # local import

            events += rloc(world, magr, rng, msg=True)  # C: RLOC_MSG
    # C 1201-1204: when a transformation has happened, the attacker
    # cannot attack again for a turn or two (the poly cooldown); not
    # enforced for the poly'd hero (C's magr != &gy.youmonst test --
    # the attacker is always a monster in this module).
    if changed and magr.mdata is not None:
        magr.mspec_used += _rnd(rng, 2)  # C 1204: rnd(2)
    # C 1196-1199: the nothing_happens tail -- C gates it on
    # flags.verbose, FALSE in the port (the module's no-flag rule).
    return dmg


def pm_to_cham_gate(mdef: Monster) -> bool:
    """C's system-shock cham gate (mhitm.c 1157-1159): ``mdef->cham ==
    NON_PM && (mdef->mcan || pm_to_cham(monsndx(mdef->data)) != NON_PM)``
    -- the port carries no per-monster ``cham`` field (the standing
    ``cham`` row), so the row's shapeshifter flag carries the gate; the
    ``mcan`` disjunct rides ``mdef.mcan``."""
    from .mondata import pm_to_cham  # local import

    pd = mdef.mdata
    if pd is None:
        return False
    return mdef.mcan or pm_to_cham(pd.pmidx) != -1


def _indef(m: Monster) -> str:
    """C: x_monnam(mdef, ARTICLE_A, ...) with SUPPRESS_NAME | IT |
    INVISIBLE -- "a <name>" (the port's monname + the an() helper; an()
    already carries the article, so NO extra name)."""
    from .hacklib_inflection import an

    return an(m.name)


def _ad_slim(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_slim (3525-3600), the mhitm half: ``negated =
    mhitm_mgc_atk_negated(magr, mdef, FALSE)`` (the negation rn2(10) is
    ALWAYS spent, C 3530); then ``!rn2(4) && !slimeproof(pd)`` (3579):
    ``munslime(mdef, FALSE)`` is a no-op in the port (no slime state),
    so the forced ``newcham(mdef, &mons[PM_GREEN_SLIME], ncflags)`` runs
    -- C's ``gv.vis && canseemon(mdef)`` NC_SHOW_MSG flag rides the
    port's can_see-of-the-defender stand-in (the named ``vision`` row) --
    then the WAITFORU clear (3587), the death re-reads (3592-3595: a
    newcham cannot kill here, but C tests the world after the change),
    M_ATTK_HIT (3588) and the zeroed damage (3596).  C's uhitm
    (3533-3552) and mhitu (3553-3574) halves are the standing
    ``hero-weapon`` row (this module is the monster-vs-monster family).
    The arm YIELDS (the newcham's message batch flushes before C's
    death re-reads at 3592-3595 -- the mhitm idiom)."""
    negated = mgc_atk_negated(world, magr, mdef, rng, False)  # C 3530
    if negated:
        return  # C 3577-3578: physical damage only
    pd = mdef.mdata
    if pd is None:
        return
    if _rn2(rng, 4) != 0:  # C 3579: the !rn2(4) gate -- ALWAYS spent
        return
    if slimeproof(pd):
        return
    from .polymorph import newcham  # local import: polymorph imports us
    from .vision import can_see  # local import

    slime = MONS[PM_NAMES.index("green slime")]  # C's &mons[PM_GREEN_SLIME]
    assert slime is not None
    # C 3583-3585: the ncflags visibility test -- the port's show_msg is
    # the hero's can_see of the defender's square (C's mcansee half is
    # the named vision row).
    events += newcham(world, mdef.id, rng, slime, show_msg=can_see(world, mdef.pos))
    # C 3587: the transformed defender no longer waits for you.
    _waitforu_clear(mdef)
    yield from _apply_now(events)  # C reads the world back at 3592-3595
    # C 3592-3595: the death re-reads (the newcham cannot kill here, but
    # C tests the world after the change; the bits are the driver's).
    from .mhitu import M_ATTK_AGR_DIED, M_ATTK_DEF_DIED, M_ATTK_HIT  # local import

    if not magr.alive:  # C 3592-3593
        mhm.hitflags |= M_ATTK_AGR_DIED
    if not mdef.alive:  # C 3594-3595
        mhm.hitflags |= M_ATTK_DEF_DIED
    mhm.hitflags |= M_ATTK_HIT  # C 3588: set inside C's success arm
    mhm.damage = 0  # C 3596


def _xdrainenergym(
    world: World, mdef: Monster, givemsg: bool, rng, events: List[Event]
) -> None:
    """C: xdrainenergym (mhitm.c 1459-1470) -- the energy drain applied
    to a MONSTER target: while ``mspec_used < 20`` (the drain limit) and
    the defender carries a magic or breath attack, ``mspec_used +=
    d(2, 2)`` and (when ``givemsg``) the "seems lethargic." line.  The
    port writes ``mspec_used`` directly (the monmove idiom: a plain
    field, not a choke point) -- C's Pw / spellbook side of the drain
    is the hero's ``energy`` system (the named ``energy`` row)."""
    pd = mdef.mdata
    if pd is None or mdef.mspec_used >= 20:
        return  # C 1463: the drain limit
    if not (attacktype(pd, AT_MAGC) or attacktype(pd, AT_BREA)):
        return  # C 1464-1465: only magic / breath attackers drain
    mdef.mspec_used += _dice(rng, 2, 2)  # C 1466: d(2, 2)
    if givemsg:
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):
            events.append(MessageEvent(f"{_monnam(mdef)} seems lethargic."))  # C 1468


def _ad_dren(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> None:
    """C: mhitm_ad_dren (2417-2442), the mhitm half: ``negated =
    mhitm_mgc_atk_negated(magr, mdef, FALSE)`` (the negation rn2(10) is
    ALWAYS spent, C 2422); then ``!negated && !rn2(4)`` (2437 -- the
    gate roll is SPENT ONLY when the attacker is NOT negated,
    C evaluates left to right and short-circuits) runs
    ``xdrainenergym(mdef, gv.vis && canspotmon(mdef) && aatyp !=
    AT_ENGL)`` (2438-2439); the damage is ALWAYS zeroed (2440).  C's
    uhitm (2424-2428) and mhitu (2429-2434) halves are the standing
    ``hero-weapon`` row (this module is the monster-vs-monster family)."""
    negated = mgc_atk_negated(world, magr, mdef, rng, False)  # C 2422
    if not negated and _rn2(rng, 4) == 0:  # C 2437: the !rn2(4) gate
        _xdrainenergym(
            world,
            mdef,
            mattk.aatyp != AT_ENGL,  # C 2438-2439: the givemsg gate
            rng,
            events,
        )
    mhm.damage = 0  # C 2440: the damage is ALWAYS zeroed


def _ad_drin(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_drin (3167-3303) -- the mind flayer's brain-eating
    arm, ALL THREE halves (Wave 245: this is the last arm whose
    machinery the port has -- eat_brains, eat.c 606-759, lives in
    ``core.eat``).

    The uhitm half (3185-3221, the hero flayer eats a monster):
    ``!has_head`` -> "doesn't seem harmed." + ``skipdrin`` + the
    green-slime "suck in some slime" arm (dead: no slime state);
    the ``m_slips_free`` / helmet ``rn2(8)`` block arms are the
    standing ``mdefend`` row (2055-2093) and the ``lifsav`` re-read
    the standing ``lifesaving`` token; then ``eat_brains`` runs and
    the amulet-consumed ``skipdrin`` tail is dead (no lifesaving).

    The mhitu half (3222-3271, a flayer hits the hero): hitmsg, the
    ``defends || !has_head`` "don't seem harmed." (the port's
    ``defends`` does not exist -- the standing ``resistances`` row;
    ``u_slip_free`` IS ported, no draw when ungreased), the helmet
    ``rn2(8)`` block (drawn ONLY when a helm is worn -- C's
    ``uarmh && rn2(8)``), the Half-physical halving + ``mdamageu``
    (the port's apply_damage; the damage is zeroed so the dice do not
    ride twice), then the DUNCE_CAP-gated ``eat_brains`` (the
    mortality skipdrin is dead -- no mortality counter),
    ``adjattrib(A_INT, -rnd(2), FALSE)`` and the two ``!rn2(5)``
    tails (``losespells`` is the standing spellbook row; the port's
    ``drain_weapon_skill`` is ``weapon.drain_weapon_skill``).  C's
    ``has_head(pd)`` reads the HERO's row (C's ``pd = mdef->data``).

    The mhitm half (3272-3302): ``!has_head`` -> "doesn't seem
    harmed." + ``skipdrin`` + the zeroed damage; the helmet block
    (the ``misc_worn_check`` stand-in is ``which_armor``); then
    ``eat_brains(magr, mdef, gv.vis, &mhm->damage)`` with its
    result into ``mhm.hitflags`` and the amulet ``skipdrin`` tail
    (dead -- no lifesaving)."""
    if magr.is_hero:
        yield from _ad_drin_uhitm(world, magr, mdef, mattk, mhm, rng, events)
    elif mdef.is_hero:
        yield from _ad_drin_mhitu(world, magr, mdef, mattk, mhm, rng, events)
    else:
        yield from _ad_drin_mhitm(world, magr, mdef, mattk, mhm, rng, events)


def _ad_drin_uhitm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C 3185-3221: the hero mind flayer eats a monster's brain."""
    if mdef.mdata is not None and not has_head(mdef.mdata):
        # C 3189-3202: "doesn't seem harmed." + the skipdrin + the
        # green-slime arm (dead: no slime state -- the named divergence)
        events.append(MessageEvent(f"{mdef.name} doesn't seem harmed."))
        mhm.skipdrin = True  # C 3194
        mhm.damage = 0  # C 3195
        return
    # C 3204-3205: m_slips_free -- the standing mdefend row (2055-2093)
    # C 3207-3212: the helmet rn2(8) block -- the standing mdefend row
    # C 3213-3214: the lifsav read -- dead (no lifesaving state)
    from .eat import eat_brains  # local import: eat imports nothing cyclic

    yield from eat_brains(world, magr, mdef, True, rng, mhm, events)
    # C 3218-3220: the amulet-consumed skipdrin tail is dead (the port
    # has no lifesaving -- which_armor's amulet can never disappear)


def _ad_drin_mhitu(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C 3222-3271: a mind flayer tentacles the hero's brain.  C's
    draw order: the slip-free roll (ungreased: NO draw), the helmet
    ``rn2(8)`` (spent ONLY when a helm is worn -- ``uarmh && rn2(8)``),
    then the DUNCE_CAP-gated eat_brains (its rnd(10) + tails), then
    ``adjattrib(A_INT, -rnd(2))``, then the two ``!rn2(5)`` rolls.
    The mdamageu (C 3244) applies the rolled dice HERE in the port --
    the apply_damage choke point -- and the damage is zeroed so the
    dice do not ride mdamagem's apply below (C 3245)."""
    from .mhitu import hitmsg, u_slip_free

    events.append(hitmsg(magr, mattk))  # C 3224
    pd = mdef.mdata
    if (pd is not None and not has_head(pd)) or _drin_defended(world, mdef, mattk):
        # C 3225-3231: "don't seem harmed." + the attacker skipdrin
        events.append(MessageEvent("You don't seem harmed."))
        mhm.skipdrin = True  # C 3228
        mhm.damage = 0  # the dice do not ride (the arm resolved itself)
        return
    slipped, slip_events = u_slip_free(world, magr, mattk, rng)  # C 3232
    events += slip_events
    if slipped:
        mhm.damage = 0
        yield from _flush_scratch(events)
        return
    from .objects import O, W_ARMH
    from .worn import which_armor

    uarmh = which_armor(world, world.hero, W_ARMH)
    if uarmh is not None and _rn2(rng, 8) == 0:
        # C 3235-3240: the helmet blocks (the draw is spent ONLY when a
        # helm is worn -- C's ``uarmh && rn2(8)``)
        events.append(
            MessageEvent(f"Your {uarmh.name} blocks the attack to your head.")
        )
        mhm.damage = 0
        yield from _flush_scratch(events)
        return
    # C 3241-3245: the Half-physical halving + mdamageu.  C's mdamageu
    # (mhitu.c 4834-4884) is the hero damage application -- the port's
    # damageum / apply_damage machinery is NOT ported for the mhitu
    # arms yet (the standing `damageum` row), so the port DEFERS the
    # application: the dice ride the scratch (mhm.damage) and the
    # production _mdamagem applies them through the choke point below
    # the dispatch (the C 3245 zeroing is dropped -- the dice are the
    # only dose).  message=False: the hitmsg line already spoke.
    from .props import has_property

    if has_property(world, world.hero, Prop.HALF_PHDAM):
        mhm.damage = (mhm.damage + 1) // 2  # C 3242-3243
    if uarmh is None or int(uarmh.otyp) != int(O.DUNCE_CAP):
        # C 3247-3261: the DUNCE_CAP gate around eat_brains.  C passes
        # dmg_p = NULL -- the extra damage is drawn but DISCARDED (the
        # port threads a THROWAWAY scratch); the mortality skipdrin
        # tail is dead (no mortality counter); the M_ATTK_MISS early
        # return (3259-3260) skips the Int drain + the tails -- the
        # port's eat_brains speaks it through hitflags (MISS == 0)
        throwaway = HitmonData()
        from .eat import eat_brains  # local import: eat imports nothing cyclic

        yield from eat_brains(world, magr, mdef, True, rng, throwaway, events)
        if throwaway.hitflags == 0:
            # C 3259-3260: the M_ATTK_MISS early return (the mindless /
            # noncorporeal case -- the hero is never mindless, but the
            # port's eat_brains speaks the result through hitflags)
            yield from _flush_scratch(events)
            return
    # C 3262-3263: the Int drain (adjattrib speaks its own line)
    from .attrib import A_INT, adjattrib

    _ok, adj_events = adjattrib(world, A_INT, -_rnd(rng, 2), 0, rng)
    events += adj_events
    if not _rn2(rng, 5):
        # C 3264-3267: losespells -- the standing spellbook row (the
        # skipdrin still rides: C sets it inside the arm)
        mhm.skipdrin = True
    if not _rn2(rng, 5):
        # C 3268-3271: drain_weapon_skill(rnd(2))
        mhm.skipdrin = True
        from .weapon import drain_weapon_skill

        skills = you(world.hero).skills
        if skills is not None:
            for msg in drain_weapon_skill(skills, _rnd(rng, 2), rng):
                events.append(MessageEvent(msg))
    yield from _flush_scratch(events)


def _ad_drin_mhitm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C 3272-3302: a monster flayer eats another monster's brain."""
    pd = mdef.mdata
    if pd is not None and not has_head(pd):
        # C 3276-3285: "doesn't seem harmed." + the skipdrin + the
        # zeroed damage (the green-slime arm is the named divergence)
        from .vision import can_see  # local import

        if can_see(world, mdef.pos):
            events.append(MessageEvent(f"{mdef.name} doesn't seem harmed."))
        mhm.damage = 0  # C 3280
        mhm.skipdrin = True  # C 3283
        return
    from .objects import W_ARMH
    from .worn import which_armor

    helm = which_armor(world, mdef, W_ARMH)
    if helm is not None and _rn2(rng, 8) == 0:
        # C 3286-3293: the "helmet blocks" line (the gv.vis &&
        # canspotmon gate -- the port's can_see stand-in)
        from .vision import can_see  # local import

        if can_see(world, magr.pos) and can_see(world, mdef.pos):
            events.append(
                MessageEvent(
                    f"{mdef.name}'s helmet blocks {magr.name}'s attack "
                    f"to {mdef.name} head."
                )
            )
        mhm.damage = 0  # C: the attack lands no damage
        yield from _flush_scratch(events)
        return
    # C 3294-3295: the lifsav read -- dead (no lifesaving state)
    from .eat import eat_brains  # local import
    from .mhitm import _gv_vis  # local import: the gv.vis stand-in

    yield from eat_brains(
        world, magr, mdef, _gv_vis(world, magr, mdef), rng, mhm, events
    )
    # C 3299-3301: the amulet-consumed skipdrin tail is dead (no
    # lifesaving -- the standing token)


def _drin_defended(world: World, mdef: Monster, mattk: Attack) -> bool:
    """C: defends(AD_DRIN, uwep) -- the dragon-scales / artifact
    defends() machinery the port does not have (the standing
    ``resistances`` row); always False here."""
    del world, mdef, mattk
    return False


def _flush_scratch(events: List[Event]) -> Generator[List[Event], List[Event], None]:
    """Yield the pending batch to the driver (the mhitm idiom)."""
    yield events
    events.clear()


def _ad_sgld(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_sgld (2789-2855) -- the gold-stealing arm (the
    leprechaun; Wave 246), ALL THREE halves over the new ``core.steal``
    (steal.c's gold half).

    The uhitm half (2797-2814, the hero steals a monster's gold):
    ``findgold(mdef->minvent)``; a found pile is extracted and goes in
    through ``merge_choice`` / the ``inv_cnt(FALSE) < invlet_basic``
    room test (the knapsack-full refusal drops it on the floor); then
    ``exercise(A_DEX, TRUE)`` ALWAYS (even with no gold) and the damage
    is zeroed.

    The mhitu half (2815-2821, a leprechaun hits the hero): ``hitmsg``,
    the same-mlet guard (no draw, no theft), then the ``!mcan``
    ``stealgold``.

    The mhitm half (2822-2854): ``damage = 0`` FIRST; the ``mcan``
    return; ``findgold(mdef->minvent)`` -- no gold, plain return;
    extract + ``addinv(magr)``; the ``STRAT_WAITFORU`` clear; the name
    snapshot BEFORE the move; the ``gv.vis && canseemon(mdef)`` "steals
    some gold from it." line; then the ``!tele_restrict`` tail: the
    ``couldspot`` snapshot, ``M_ATTK_AGR_DONE``, ``rloc(RLOC_NOMSG)``
    and the "suddenly disappears!" line.  C sets ONLY hitflags (not
    ``done``) -- the port does the same: the arm zeroes the damage, so
    ``_mdamagem``'s zero-damage path returns ``hitflags or
    M_ATTK_HIT``, which carries the AGR_DONE bit (mattackm's loop gate
    reads it)."""
    if magr.is_hero:
        yield from _ad_sgld_uhitm(world, magr, mdef, mattk, mhm, rng, events)
    elif mdef.is_hero:
        yield from _ad_sgld_mhitu(world, magr, mdef, mattk, mhm, rng, events)
    else:
        yield from _ad_sgld_mhitm(world, magr, mdef, mattk, mhm, rng, events)


def _ad_sgld_uhitm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C 2797-2814: the hero grabs a monster's gold."""
    from .attrib import A_DEX, exercise
    from .drop import dropy
    from .invent import addinv, findgold, invlet_basic, merge_choice
    from .pickup import inv_cnt

    mongold = findgold(mdef.inventory)  # C 2799
    if mongold is not None:
        mongold.carrier = None  # C 2802: obj_extract_self
        mongold.pos = None
        mdef.inventory.remove(mongold)  # C: the extract unlinks the chain
        if (
            merge_choice(magr.inventory, mongold) is not None  # C 2803
            or inv_cnt(magr) < invlet_basic  # C 2804
        ):
            addinv(world, magr.id, mongold)  # C 2805
            events.append(MessageEvent("Your purse feels heavier."))  # C 2806
        else:
            # C 2808-2810: the knapsack-full refusal
            events.append(
                MessageEvent(
                    f"You grab {mdef.name}'s gold, but find no room in "
                    "your knapsack."
                )
            )
            events += dropy(world, magr, mongold, rng)  # C 2810
    events += exercise(world, A_DEX, True, rng)  # C 2813: ALWAYS
    mhm.damage = 0  # C 2814
    yield from _flush_scratch(events)


def _ad_sgld_mhitu(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C 2815-2821: a leprechaun hits the hero and may steal gold."""
    from .mhitu import hitmsg
    from .steal import stealgold

    events.append(hitmsg(magr, mattk))  # C 2817
    pd = mdef.mdata
    pa = magr.mdata
    if pd is not None and pa is not None and pd.mlet == pa.mlet:
        yield from _flush_scratch(events)
        return  # C 2818-2819: the same-mlet guard (no theft)
    if not magr.mcan:  # C 2820
        events += stealgold(world, magr, rng)
    yield from _flush_scratch(events)


def _ad_sgld_mhitm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C 2822-2854: one leprechaun steals another's gold -- the
    mhitm-tail template (the ``_ad_tlpt`` shape: direct rloc, no
    scratch flush; C's arm never reads state back through a yield)."""
    from .invent import addinv, findgold
    from .teleport import rloc, tele_restrict

    mhm.damage = 0  # C 2826: FIRST
    if magr.mcan:  # C 2827-2828
        return
    gold = findgold(mdef.inventory)  # C 2833
    if gold is None:
        return  # C 2835-2836: no gold, plain return
    gold.carrier = None  # C 2837: obj_extract_self
    gold.pos = None
    mdef.inventory.remove(gold)  # C: the extract unlinks the chain
    addinv(world, magr.id, gold)  # C 2838: add_to_minv
    _waitforu_clear(mdef)  # C 2840
    buf = _monnam(magr)  # C 2841: the name BEFORE the move
    from .mhitm import _gv_vis
    from .vision import can_see

    if _gv_vis(world, magr, mdef) and can_see(world, mdef.pos):
        # C 2842-2844: mon_nam(mdef) -- under the canseemon gate the
        # defender is ALWAYS spotted, so C's x_monnam(ARTICLE_THE) never
        # answers "it" (do_it needs !canspotmon, do_name.c 863/876); the
        # rendering is "the <name>" (the adarms _monnam shape).
        events.append(
            MessageEvent(f"{buf} steals some gold from {_monnam(mdef)}.")
        )  # C 2842-2844
    restricted, restr_events = tele_restrict(world, magr)  # C 2845
    if restricted:
        events += restr_events
        return
    couldspot = can_see(world, magr.pos)  # C 2846 (canspotmon)
    mhm.hitflags |= 8  # C 2848: M_ATTK_AGR_DONE
    events += rloc(world, magr, rng, msg=False)  # C 2849 (RLOC_NOMSG)
    if couldspot and not can_see(world, magr.pos):  # C 2851-2852
        events.append(MessageEvent(f"{buf} suddenly disappears!"))
    yield from _flush_scratch(events)


def _ad_sedu(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_sedu (uhitm.c 4622-4748) -- the seduction / theft arm
       (the seducer family; Wave 248), ALL THREE halves.

       The uhitm half (4629-4632, the hero steals a monster's item):
       ``steal_it(mdef, mattk)`` + ``damage = 0`` -- ``steal_it`` is a
       port STUB (uhitm.py:1297), so the half is ``damage = 0`` + the
       named skip (the docstring row below).

       The mhitu half (4633-4693, a seducer hits the hero): the
       ``steal()``-machinery ladder (the animal hitmsg / the seduce-brag
       arm / the mcan seduce-fail arm / the ``steal(magr, buf)`` switch)
       -- ``steal()`` is steal.c 342-614, NOT ported (named skip); the
       half is ``damage = 0`` + the skip.

       The mhitm half (4694-4747) is FULLY PORTABLE and is the wave:
       - the ``magr->mcan`` return (4698-4699);
       - the ``mdef->minvent`` scan (4701-4703): the first item, NON-
         CURSED when ``magr->mtame`` (C's ``!magr->mtame || !obj->cursed``);
       - the ``x_monnam(mdef, ARTICLE_THE, 0, 0, FALSE)`` name snapshot
         (4711-4712 -- the port's ``_monnam``: "the <name>");
    - the saddle-dismount arm (4714-4716): ``u.usteed == mdef &&
         obj == which_armor(mdef, W_SADDLE)`` -> ``dismount_steed(
         DISMOUNT_POLY)`` (the port's ``current_steed`` / ``which_armor``
         / ``dismount_steed(world, DISMOUNT_POLY, rng)``);
       - the three-write extract (4717): ``extract_from_minvent(mdef, obj,
         TRUE, FALSE)`` -- the port's ``carrier = None`` + ``pos = None``
         + the explicit ``inventory.remove`` (the Wave-246 idiom);
       - the ``gv.vis`` ``doname(obj)`` snapshot (4719-4720) BEFORE the
         move (C's comment: add_to_minv might free obj);
       - ``add_to_minv(magr)`` (4721) -> the port's ``addinv``;
       - the ``gv.vis && canseemon(mdef)`` "steals %s from %s!" line
         (4722-4725);
       - ``possibly_unwield(mdef, FALSE)`` (4726) ->
         ``core.mthrowu.possibly_unwield``;
       - ``mdef->mstrategy &= ~STRAT_WAITFORU`` (4727) ->
         ``_waitforu_clear``;
       - ``mselftouch(mdef, NULL, FALSE)`` (4728) ->
         ``yield from core.traps.mselftouch`` (the petrifying-corpse
         self-touch; the seducer's stolen cockatrice corpse);
       - the ``DEADMONSTER(mdef)`` arm (4729-4735): ``M_ATTK_DEF_DIED |
         (grow_up(magr, mdef) ? 0 : M_ATTK_AGR_DIED)`` + done -- the
         port's ``grow_up`` returns ``(Optional[PerMonst], events)``, so
         C's ternary maps to ``ptr is None`` -> AGR_DIED;
       - the ``S_NYMPH && !tele_restrict`` rloc tail (4736-4744): the
         ``couldspot`` snapshot, ``M_ATTK_AGR_DONE``, ``rloc(RLOC_NOMSG)``
         and the "suddenly disappears!" line;
       - ``damage = 0`` LAST (4746).

       C's dispatch sends AD_SITM AND AD_SEDU both here (the case
       fallthrough, mhitm_adtyping 4798-4799)."""
    if magr.is_hero:
        yield from _ad_sedu_uhitm(world, magr, mdef, mattk, mhm, rng, events)
    elif mdef.is_hero:
        yield from _ad_sedu_mhitu(world, magr, mdef, mattk, mhm, rng, events)
    else:
        yield from _ad_sedu_mhitm(world, magr, mdef, mattk, mhm, rng, events)


def _ad_sedu_uhitm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C 4629-4632: the hero's seduction / theft attack against a
    monster.  ``steal_it(mdef, mattk)`` is a port STUB (uhitm.py:1297;
    the theft machinery), so the live half is ``damage = 0`` + the
    named skip below."""
    # SKIP: uhitm.c 4629-4632 — needs seduction — the uhitm half's steal_it(mdef, mattk) (the theft machinery)
    mhm.damage = 0  # C 4632
    yield from _flush_scratch(events)


def _ad_sedu_mhitu(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C 4633-4693: a seducer hits the hero and may steal from the
    purse.  The whole half is the ``steal()``-machinery ladder (the
    animal hitmsg / the seduce-brag arm / the mcan seduce-fail arm /
    the ``steal(magr, buf)`` switch); ``steal()`` is steal.c 342-614,
    NOT ported, so the live half is ``damage = 0`` + the named skip
    below."""
    # SKIP: uhitm.c 4633-4693 — needs seduction — the mhitu half's steal()-machinery ladder (steal.c 342-614)
    # SKIP: steal.c 342-614 — needs seduction — steal()'s item-theft ladder (the mhitu half's switch body)
    mhm.damage = 0  # C: the half's damage is zeroed with the theft
    yield from _flush_scratch(events)


def _ad_sedu_mhitm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C 4694-4747: one seducer steals another's carried item -- the
    mhitm half, fully live (see ``_ad_sedu``)."""
    from .invent import addinv
    from .mhitm import _gv_vis
    from .objnam import doname
    from .objects import W_SADDLE
    from .teleport import rloc, tele_restrict
    from .vision import can_see
    from .worn import which_armor

    if magr.mcan:  # C 4698-4699
        return
    # C 4701-4703: the minvent scan -- the first item, non-cursed if
    # magr is tame.  The port's inventory IS the carrier list, so the
    # scan walks it in order.
    obj = None
    for it in mdef.inventory:
        if not magr.mtame or not it.cursed:  # C 4702
            obj = it
            break
    if obj is not None:
        # C 4711-4712: the x_monnam(mdef, ARTICLE_THE, 0, 0, FALSE)
        # name snapshot (the port's _monnam: "the <name>")
        mdefnambuf = _monnam(mdef)
        # C 4714-4716: the saddle-dismount arm
        from .steed import DISMOUNT_POLY, current_steed, dismount_steed

        if current_steed(world) is mdef and which_armor(world, mdef, W_SADDLE) is obj:
            events += dismount_steed(world, DISMOUNT_POLY, rng)
            yield from _apply_now(events)
        # C 4717: extract_from_minvent(mdef, obj, TRUE, FALSE) -- the
        # three-write extract idiom (the Wave-246 shape)
        obj.carrier = None
        obj.pos = None
        mdef.inventory.remove(obj)
        # C 4719-4720: the gv.vis doname(obj) snapshot BEFORE the move
        # (C's comment: add_to_minv might free obj)
        onambuf = doname(world, obj) if _gv_vis(world, magr, mdef) else ""
        addinv(world, magr.id, obj)  # C 4721: add_to_minv(magr)
        buf = _monnam(magr)  # C 4722: Strcpy(buf, Monnam(magr))
        if _gv_vis(world, magr, mdef) and can_see(world, mdef.pos):  # C 4723
            events.append(  # C 4724
                MessageEvent(f"{buf} steals {onambuf} from {mdefnambuf}!")
            )
        # C 4726: possibly_unwield(mdef, FALSE)
        from .mthrowu import possibly_unwield

        possibly_unwield(world, mdef)
        _waitforu_clear(mdef)  # C 4727
        # C 4728: mselftouch(mdef, NULL, FALSE) -- the petrifying-
        # corpse self-touch (the seducer's stolen cockatrice corpse)
        from .traps import mselftouch

        yield from _apply_now(events)
        yield from mselftouch(world, mdef, None, False, rng)
        if not mdef.alive:  # C 4729: DEADMONSTER(mdef)
            from .makemon import grow_up

            _ptr, grow_events = grow_up(world, magr, mdef, rng)  # C 4731
            events += grow_events
            mhm.hitflags |= 4  # C 4730: M_ATTK_DEF_DIED
            if _ptr is None:  # C 4731: grow_up(...) ? 0 : AGR_DIED
                mhm.hitflags |= 2  # M_ATTK_AGR_DIED
            mhm.done = True  # C 4733
            yield from _flush_scratch(events)
            return
        pa = magr.mdata
        if pa is not None and pa.mlet == S_NYMPH:  # C 4736: S_NYMPH
            restricted, restr_events = tele_restrict(world, magr)  # C 4736
            if not restricted:
                events += restr_events
                couldspot = can_see(world, magr.pos)  # C 4737 (canspotmon)
                mhm.hitflags |= 8  # C 4739: M_ATTK_AGR_DONE
                events += rloc(world, magr, rng, msg=False)  # C 4740 (RLOC_NOMSG)
                if couldspot and not can_see(world, magr.pos):  # C 4742
                    events.append(MessageEvent(f"{buf} suddenly disappears!"))
    mhm.damage = 0  # C 4746: LAST
    yield from _flush_scratch(events)


def _ad_ssex(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_ssex (uhitm.c 4750-4779) -- the sex-change arm, PURE
    DELEGATION to ``mhitm_ad_sedu`` in all three branches.  The only
    divergence is the mhitu ``SYSOPT_SEDUCE`` arm (4761-4769): the port
    has no sysopt machinery, so that arm is a named skip (the standing
    ``seduction`` token).  C's uhitm (4754-4758) and mhitm (4773-4778)
    arms delegate and return when the sedu half set ``done``; the port
    does the same."""
    if magr.is_hero:
        # C 4754-4758: the uhitm arm -- delegate to sedu
        yield from _ad_sedu(world, magr, mdef, mattk, mhm, rng, events)
        if mhm.done:
            return
    elif mdef.is_hero:
        # C 4759-4772: the mhitu arm.  C's SYSOPT_SEDUCE branch
        # (4761-4769) is a named skip (no sysopt machinery); the
        # default (SYSOPT_SEDUCE off / the port's standing) delegates.
        # SKIP: uhitm.c 4761-4769 — needs seduction — the mhitu half's SYSOPT_SEDUCE could_seduce / doseduce arm (the port has no sysopt machinery)
        yield from _ad_sedu(world, magr, mdef, mattk, mhm, rng, events)
        if mhm.done:
            return
    else:
        # C 4773-4778: the mhitm arm -- delegate to sedu
        yield from _ad_sedu(world, magr, mdef, mattk, mhm, rng, events)
        if mhm.done:
            return


def _ad_dgst(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_dgst (uhitm.c 4491-4567) -- the digestion arm (the
    green-slime gulp and friends; Wave 247), ALL THREE halves.

    The uhitm / mhitu halves (4499-4504) just zero the damage (the
    digestion is a monster-vs-monster effect; the hero halves deal no
    damage).

    The mhitm half (4506-4566):
    - the Rider-fatal head (4511-4529): eating a Rider (or its corpse)
      kills the EATER -- the gv.vis-gated belch / cough / vomit line,
      the ``mondied(magr)`` forced kill (the eat.py _forced_kill shape),
      the lifesaved MISS return (dead: the standing ``lifesaving``
      token), the ``mtame && !gv.vis`` queasy You() (the port has no
      brief_feeling reader -- named below) and ``M_ATTK_AGR_DIED``;
    - the Burrrrp! tail (4530-4535): the ``SetVoice`` sound-effect draw
      is the standing ``setvoice`` row; the ``flags.verbose && !Deaf``
      gates are inert (the port has no deaf state and the verbose flag
      defaults on), so the line itself is LIVE;
    - ``wake_nearto(magr->mx, magr->my, 2 * 2)`` (4535) -- the port's
      ``wake_nearto_core`` with C's SQUARED distance (4);
    - ``mhm->damage = mdef->mhp`` (4536): the digestion deals the
      defender's FULL current hp (the kill rides _mdamagem's apply);
    - the ``mlifesaver(mdef)`` read (4538-4539): dead (no lifesaving);
    - the ``corpse_chance(mdef, magr, TRUE)`` gate (4541-4543) over the
      local ``corpse_chance`` below (mon.c 3184-3254, the non-swallowed
      half -- the AT_BOOM spore arm explodes through the death hook,
      which apply_damage already runs; the lottery is the port's);
    - the pet-nutrition chain (4545-4565): ``mtame && !isminion &&
      !(mvflags & G_NOCORPSE)`` -- the virtual corpse
      (``mksobj(CORPSE, FALSE, subject=monsndx)`` -- C's
      ``corpsenm != NON_PM`` short-circuit), ``dog_nutrition``, the
      ``meating`` quartering, the nutrit halving and the
      ``EDOG->hungrytime += nutrit`` EdogEvent (the dealloc_obj is a
      GC no-op -- the virtual corpse never registered)."""
    if magr.is_hero or mdef.is_hero:
        mhm.damage = 0  # C 4501 / 4504
        yield from _flush_scratch(events)
        return
    yield from _ad_dgst_mhitm(world, magr, mdef, mattk, mhm, rng, events)


def _ad_dgst_mhitm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C 4506-4566: the mhitm half (see ``_ad_dgst``)."""
    from .mhitm import _gv_vis

    pd = mdef.mdata
    if pd is not None and is_rider(pd):
        # C 4511-4529: eating a Rider is fatal for the EATER
        if _gv_vis(world, magr, mdef):
            # C 4512-4518: the canseemon(magr) gate (the port's
            # standing can_see reading) + the pline_mon ladder
            if pd.pmidx == PM_FAMINE:
                word = "belches feebly, shrivels up and dies"
            elif pd.pmidx == PM_PESTILENCE:
                word = "coughs spasmodically and collapses"
            else:
                word = "vomits violently and drops dead"
            events.append(MessageEvent(f"{magr.name} {word}!"))
        # C 4519: mondied(magr) -- the port's forced-kill shape
        from .eat import _forced_kill

        yield from _apply_now(events)
        events += _forced_kill(world, magr, mdef)
        yield from _apply_now(events)
        if magr.alive:
            # C 4520-4523: lifesaved -- dead (the standing lifesaving
            # token: no amulet can disappear)
            mhm.hitflags = 0  # C: M_ATTK_MISS
            mhm.done = True
            return
        if magr.mtame and not _gv_vis(world, magr, mdef):
            # C 4524-4525: the queasy You() -- the port has no
            # brief_feeling reader (the pet-sadness prose divergence)
            pass
        mhm.hitflags = 2  # C 4526: M_ATTK_AGR_DIED
        mhm.done = True  # C 4527
        return
    # C 4530-4533: the Burrrrp! -- the SetVoice draw is the standing
    # setvoice row; the verbose / Deaf gates are inert, the line lives
    events.append(MessageEvent("Burrrrp!"))
    # C 4535: wake_nearto(magr->mx, magr->my, 2 * 2) -- SQUARED
    from .monmove import wake_nearto_core

    events += wake_nearto_core(world, magr.pos, 4)
    # C 4536: the digestion deals the defender's FULL current hp
    mhm.damage = mdef.hp
    # C 4538-4539: the mlifesaver read -- dead (no lifesaving)
    # C 4541-4543: the corpse_chance gate.  C 4542 passes
    # was_swallowed=TRUE (the digester swallowed mdef) and re-reads
    # DEADMONSTER(magr) -- the contained blast could have killed the
    # eater (the port's re-read sees the pre-flush state: the swallowed
    # AT_BOOM arm's damage rides the event batch, so the re-read is a
    # C-faithful bookkeeping arm here, not an observable one).
    yield from _apply_now(events)
    chance, chance_events = corpse_chance(world, mdef, magr, rng, was_swallowed=True)
    events += chance_events
    if not chance or not magr.alive:  # C 4542: || DEADMONSTER(magr)
        yield from _flush_scratch(events)
        return
    # C 4545-4565: the pet-nutrition chain (the virtual corpse).
    # C 4550 reads the EATER's isminion (magr->isminion), not the
    # victim's row flag -- a god-sent minion eater gets no nutrition.
    if (
        magr.mtame
        and pd is not None
        and not magr.isminion
        and not (world.mon_state.mvitals[pd.pmidx].mvflags & G_NOCORPSE)
    ):
        from .dogmove import dog_nutrition, edog
        from .events import EdogEvent
        from .mkobj import set_corpsenm
        from .objects import O

        victim = pd.pmidx  # C 4549: monsndx(pd)
        # C 4552: mksobj(CORPSE, FALSE, FALSE) -- init=False; the port
        # passes the victim so C's random-subject lottery is never
        # spent (C's corpsenm != NON_PM short-circuit, mkobj.c
        # 1204-1209).  The dealloc_obj is a GC no-op: the virtual
        # corpse never registered in World.items.
        from .mkobj import mksobj

        corpse = mksobj(world, rng, int(O.CORPSE), init=False, subject=victim)
        set_corpsenm(world, corpse, victim)  # C 4555
        nutrit = dog_nutrition(world, magr, corpse)  # C 4556 (writes meating)
        # C 4559-4561: only 50% nutrition, 25% of normal eating time
        if magr.meating > 1:
            magr.meating = (magr.meating + 3) // 4
        if nutrit > 1:
            nutrit //= 2
        # C 4564: EDOG(magr)->hungrytime += nutrit -- the EdogEvent
        # through the choke point (the applier asserts the pet extra)
        events.append(
            EdogEvent(
                target=magr.id,
                field="hungrytime",
                value=edog(magr).hungrytime + nutrit,
            )
        )
    yield from _flush_scratch(events)


def corpse_chance(
    world: World,
    mon: Monster,
    magr: Optional[Monster],
    rng,
    was_swallowed: bool = False,
) -> "tuple[bool, List[Event]]":
    """C: corpse_chance (mon.c 3184-3254) -- TRUE if a corpse might be
    dropped.

    ``was_swallowed`` is C's third parameter (the digestion caller's
    TRUE -- uhitm.c 5070, the mhitm dgst arm 4542); the mswallower
    fallback (C 3194-3195) fills in ``magr`` + ``was_swallowed`` for
    the gas spore boom when the caller passes no killer.

    The live arms, in C's order:
    - the Vlad / LICH dust arm (3197-3202): a NAMED SKIP (no lich
      quest rows -- the row lives in this module's docstring block);
    - the AT_BOOM spore arm (3204-3241): the NON-swallowed path's
      explosion already ran through ``rules.apply_damage``'s death hook
      (``scrolls.monster_death_effects`` -- the same C funnel), so the
      hook answers FALSE without re-drawing; C's swallowed arms
      (3214-3236) are LIVE (Wave 252: the spore dying inside an
      engulfer is CONTAINED -- the hero branch speaks "There is an
      explosion in your stomach!" + the half-physical ``losehp``; the
      monster engulfer hears "an explosion.", takes the full ``tmp``
      and answers with the "rips open!" / "seems to have indigestion."
      ladder).  The CONTAINMENT reaches the death hook through
      ``World.suppress_boom``: C's funnel answers FALSE WITHOUT
      calling mon_explodes, and the port's hook fires BEFORE the
      caller's corpse_chance runs, so the swallowed-arm driver sets
      the flag AROUND the forced kill (the C mswallower window) and
      the hook reads + clears it.
    - the LEVEL_SPECIFIC_NOCORPSE gate (3246-3247): a NAMED SKIP (no
      level-specific corpse table);
    - the corpse lottery (3249-3253): the always-TRUE row
      (``bigmonst || lizard`` without the mcloned gate -- the port has
      no mcloned field -- ``|| is_golem || is_mplayer || is_rider ||
      isshk``), else ``2 + ((geno & G_FREQ) < 2) + verysmall`` and
      ``!rn2(tmp)``.

    The non-swallowed path spends ONE draw: the corpse lottery's
    ``rn2(tmp)`` (the AT_BOOM die belongs to the death hook, which runs
    its own blast draw).  The swallowed AT_BOOM arm instead spends C's
    ``d(damn, damd)`` die ONCE (the die it would have spent had the
    blast not been contained).
    """
    from .monst import is_golem, monname
    from .monst_defs import FEMALE, NEUTRAL

    pd = mon.mdata
    if pd is None:
        return False, []
    # C 3194-3195: gm.mswallower fills in magr + was_swallowed for the
    # gas spore boom (the mswallower is set around the forced kill --
    # the gulpum AD_DGST arm, the _engulf_mhitm shape)
    if magr is None and world.mswallower:
        msw = world.actors.get(world.mswallower)
        if msw is not None and msw.mdata is not None and attacktype(msw.mdata, AT_ENGL):
            magr, was_swallowed = msw, True
    # C 3197-3202: the Vlad / LICH dust arm -- named skip
    for mattk in pd.mattk:
        if mattk.aatyp == AT_BOOM:
            if was_swallowed and magr is not None:
                # C 3207-3212: the dice (the spore's row is damn=4,
                # damd=6).  C rolls them for BOTH arms (the non-swallowed
                # arm's tmp is then WASTED -- mon_explodes re-rolls its
                # own, explode.c 1029-1037); the port spends the die ONLY
                # on the swallowed arm (the non-swallowed blast rides the
                # death hook's own roll -- the standing draw-free
                # reduction the spore pins ground).
                if mattk.damn:
                    tmp = _dice(rng, mattk.damn, mattk.damd)
                elif mattk.damd:
                    tmp = _dice(rng, pd.mlevel + 1, mattk.damd)
                else:
                    tmp = 0
                # C 3214-3236: the CONTAINED explosion -- the usual
                # blast is suppressed (the spore dies inside the
                # engulfer); the die above IS C's spend
                if magr.is_hero:
                    events: List[Event] = []
                    events.append(
                        MessageEvent("There is an explosion in your stomach!")
                    )
                    # C 3219-3220: svk.killer.name = "<mon> explosion"
                    # (s_suffix(pmname(mdat, Mgender(mon))))
                    kname = f"{_s_suffix(monname(pd, FEMALE if mon.female else NEUTRAL))} explosion"
                    # C 3221-3222: losehp(Maybe_Half_Phys(tmp), ...).
                    # C's losehp has NO Invulnerable gate (that arm is
                    # explode.c 608-610's, not this one) -- the damage
                    # rides the MELEE stand-in (the spore's blast is
                    # AD_PHYS, the port's unresisted physical); the
                    # life-tube OPTION halving of Maybe_Half_Phys is
                    # the standing named skip (the explode_monster
                    # precedent), so the port's amount is the plain
                    # half-up of tmp.
                    events.append(
                        DamageEvent(
                            target=magr.id,
                            amount=(tmp + 1) // 2,
                            damage_type=DamageType.MELEE,
                            source=kname,
                        )
                    )
                    return False, events
                # C 3223-3234: the monster engulfer's arm
                events = []
                from .mcastu import _you_hear

                hear = _you_hear(world, "an explosion.")
                if hear is not None:
                    events.append(hear)
                # C 3225: magr->mhp -= tmp (C's raw write; the port
                # rides the DamageEvent intent -- the spore's blast is
                # AD_PHYS, so the port's MELEE stand-in carries it)
                events.append(
                    DamageEvent(
                        target=magr.id,
                        amount=tmp,
                        damage_type=DamageType.MELEE,
                        source="spore explosion",
                    )
                )
                # C 3226-3227: mondied(magr) -- the death hook already
                # ran through the driver's pump; C's lifesaved re-read
                # (3228) and the "rips open!" pline (3229-3230, gated
                # on canspotmon, which fails for a DEAD monster) are
                # dead in the port (no lifesaving state)
                if magr.alive:
                    from .mcastu import _canseemon, _monnam

                    if _canseemon(world, magr):
                        # C 3231-3233: pline_mon(magr, "%s seems to
                        # have indigestion.", Monnam(magr))
                        events.append(
                            MessageEvent(f"{_monnam(magr)} seems to have indigestion.")
                        )
                return False, events
            # C 3238-3239: the spore exploded through the death hook
            return False, []
    # C 3246-3247: LEVEL_SPECIFIC_NOCORPSE -- named skip
    from .mondata_data import PM_LIZARD

    if (
        (bigmonst(pd) or pd.pmidx == PM_LIZARD)
        or is_golem(pd)
        or is_mplayer(pd)
        or is_rider(pd)
        or mon.isshk
    ):
        return True, []  # C 3249-3251
    tmp = 2 + int((pd.geno & G_FREQ) < 2) + int(verysmall(pd))  # C 3252
    return not _rn2(rng, tmp), []  # C 3253


def _digestion_tail(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], "tuple[int, int, bool]"]:
    """C: mdamagem's AD_DGST post-death chain (mhitm.c 1096-1116) --
    the checks that run after ``monkilled(mdef)`` to give better
    message ordering (C's own comment).  Returns C's result bits as a
    ``(tail_flags, agr_died, early)`` triple: the caller ORs the bits
    into its own ``M_ATTK_DEF_DIED`` return; ``early`` is the wraith
    arm's "dont grow up twice" signal (C 1106-1107 RETURNS before the
    unconditional grow_up at 1116 -- the caller must skip it).

    The arms, in C's order (all read ``pd`` == mdef's row -- C 1101's
    ``pd`` is mdamagem's defender pointer):
    - the cham revert (1099-1100): a NAMED SKIP (the port carries no
      per-monster ``cham`` field -- the docstring's row);
    - the green-slime arm (1101-1102): ``!slimeproof(pa)`` -- the
      eater becomes a green slime (``newcham`` with NC_SHOW_MSG);
    - the wraith arm (1103-1107): ``grow_up(magr, NULL)`` (the
      corpse-arm draws) then the EARLY return -- "dont grow up twice"
      -- ``M_ATTK_DEF_DIED | (DEADMONSTER(magr) ? AGR_DIED : 0)`` (C
      1106-1107's ``!DEADMONSTER(magr) ? 0 : M_ATTK_AGR_DIED``; the
      port marks the grower dead directly, the grow_up G_GENOD
      precedent);
    - the nurse arm (1108-1109): ``healmon(magr, mhpmax, 0)`` -- the
      port's ``rules.heal`` (message=False: C's healmon speaks no
      line at full health through healup's own gate);
    - ``mon_givit`` (1111): a NAMED SKIP (the prop system).
    """
    from .monst_defs import PM_NURSE, PM_WRAITH

    pd = mdef.mdata
    pa = magr.mdata
    tail = 0
    agr_died = 0
    early = False
    if pd is None:
        yield from _flush_scratch(events)
        return tail, agr_died, early
    green_slime = PM_NAMES.index("green slime")
    if pd.pmidx == green_slime and not (pa is not None and slimeproof(pa)):
        # C 1101-1102: the eater turns into a green slime (C passes
        # &mons[PM_GREEN_SLIME] as newcham's mntmp -- the forced form,
        # NOT the random-shape request)
        from .polymorph import newcham

        slime = MONS[green_slime]
        events += newcham(world, magr.id, rng, slime, show_msg=True)
        yield from _flush_scratch(events)
    elif pd.pmidx == PM_WRAITH:
        # C 1103-1107: the wraith corpse grows the eater up (the
        # corpse arm: the rnd(8) draw), then the EARLY return --
        # "dont grow up twice": C never reaches the unconditional
        # grow_up at 1116 (the caller reads ``early``)
        from .makemon import grow_up

        _ptr, grow_events = grow_up(world, magr, None, rng)
        events += grow_events
        yield from _flush_scratch(events)
        tail |= 4  # M_ATTK_DEF_DIED
        if not magr.alive:
            # C 1107: DEADMONSTER(magr) -- the grow-up death (C's
            # DEADMONSTER reads the hp; the port marks alive directly,
            # the grow_up G_GENOD precedent)
            agr_died |= 2  # M_ATTK_AGR_DIED
        early = True
        return tail, agr_died, early
    elif pd.pmidx == PM_NURSE:
        # C 1108-1109: the nurse corpse heals the eater to full
        from .rules import heal

        events += heal(world, magr.id, magr.max_hp, message=False)
        yield from _flush_scratch(events)
    # C 1111: mon_givit -- named skip (prop-system)
    yield from _flush_scratch(events)
    return tail, agr_died, early


def _ad_poly(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mhm: HitmonData,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], None]:
    """C: mhitm_ad_poly (3728-3774), the mhitm half: ``negated =
    mhitm_mgc_atk_negated(magr, mdef, FALSE) || magr->mspec_used`` (C
    3733-3734 -- the negation roll is ALWAYS spent, mspec_used ORs in
    after); else when ``damage < mhp`` (3766) the attack is the
    polymorph itself: ``mon_poly``'s return value becomes the damage
    (0 on a transformation / shock -- the blow is absorbed) and the arm
    sets ``done`` + hitflags (M_ATTK_HIT, plus M_ATTK_DEF_DIED when the
    shock killed).  C's uhitm (3736-3750) / mhitu (3751-3763) halves are
    the standing ``hero-weapon`` row (this module is the monster-vs-
    monster family)."""
    negated = mgc_atk_negated(world, magr, mdef, rng, False) or bool(
        magr.mspec_used
    )  # C 3733-3734
    if mhm.damage < mdef.hp and not negated:  # C 3766
        from .mhitu import M_ATTK_DEF_DIED, M_ATTK_HIT  # local import

        dmg = yield from _mon_poly(world, magr, mdef, mhm.damage, rng, events)
        mhm.damage = dmg  # C 3767: mon_poly's return IS the damage
        if not mdef.alive:  # C 3768-3769: DEADMONSTER -> DEF_DIED
            mhm.hitflags |= M_ATTK_DEF_DIED
        mhm.hitflags |= M_ATTK_HIT  # C 3770
        mhm.done = True  # C 3771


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
    elif adtyp == AD_POLY:
        yield from _ad_poly(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_SLIM:
        yield from _ad_slim(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_DREN:
        _ad_dren(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_DRIN:
        yield from _ad_drin(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_SGLD:
        yield from _ad_sgld(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_DGST:
        yield from _ad_dgst(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp in (AD_SITM, AD_SEDU):
        # C 4798-4799: AD_SITM AND AD_SEDU both dispatch to
        # mhitm_ad_sedu (the case fallthrough -- Wave 248)
        yield from _ad_sedu(world, magr, mdef, mattk, mhm, rng, events)
    elif adtyp == AD_SSEX:
        yield from _ad_ssex(world, magr, mdef, mattk, mhm, rng, events)
    # the named-skip arms (C dispatches them; the port leaves the dice):
    #   AD_MAGM / AD_DISN / AD_SPC* (no arms).
    # Each stays a ``SKIP:`` ledger row in core/uhitm.py's docstring.


__all__ = [
    "HitmonData",
    "mhitm_adtyping",
    "mgc_atk_negated",
]
