"""Monster attacks another monster (port of src/mhitm.c, the live subset).

The mon-vs-mon combat half of the monmove follow-up (the named skip of
Wave 61, HANDOFF §5): ``mattackm`` -- what a monster does when the
square it wants to move into is held by ANOTHER monster (a confused
monster, or a displaced-image mistake).  ``m_move_aggress`` (the
caller, monmove.c 2089-2119) lives in core.monmove; the displacement
twin ``mdisplacem`` lives here too (C keeps all three in mhitm.c).

The porting contract (the EFFECT-YIELDING PRODUCER, PLAN-MHITM-PURE.md):
the loop is DEATH-REACTIVE (C's ``res[i] & DEF_DIED`` / ``AGR_DIED``
early exits and the return-attack gate of m_move_aggress both read the
live monster state), so the producer-defer pattern of mhitu (events
out, process later) does NOT fit here -- and the loop must not write
the world itself either.  ``mattackm`` / ``mdisplacem`` are therefore
GENERATORS:

    def mattackm(world, magr, mdef, rng) -> Generator[List[Event], List[Event], int]

SKIP: mhitm.c 26-38 -- needs move-counter -- the noises() far/near dedup (gf.far_noise / gn.noisetime; the Deaf gate too)
SKIP: mhitm.c 105-172 -- needs bhitpos -- fightm (the confused-monster brawl caller) unported

- the generator yields a batch of INTENT events (messages + the
  state-changing intents ``DamageEvent`` / ``StatusEvent`` /
  ``MonsterStoneEvent`` / ``ErodeArmorEvent`` / ``DisplaceEvent`` /
  ``WieldEvent``);
- the driver ``core.rules.run_effects(world, gen, rng)`` pumps the
  batch through ``process_events`` (the choke points) BEFORE resuming
  the generator, and sends the applied events back;
- after the send the generator may READ the world (the effect is
  applied) -- it never writes it;
- the generator's return value (``StopIteration.value``) is C's
  ``M_ATTK_*`` result bits; ``run_effects`` hands back
  ``(result, events)``, the historical call shape.

The helper ``_apply_now(events)`` is the flush: it yields the pending
batch and clears the scratch list.  Every state-dependent read in the
loop sits AFTER such a flush (C's order), so the draws -- which the
appliers make at the yield point -- stay in C's sequence.

PLAN-MHITM-PURE.md phase 4 landed the RANGED arms: ``core.mthrowu``'s
``breamm`` / ``spitmm`` (with ``m_throw`` / ``ohitmon`` / ``monshoot``
/ ``thrwmu`` / ``return_from_mtoss``) are effect-yielding generators
too, so the AT_BREA / AT_SPIT arms delegate with ``yield from`` (the
scratch batch is flushed first, so the stream order is the old append
order; the driver applies their batches at the yield point, so the
death re-reads see the applied world).  This module has no mutating
callee left -- tests/test_mhitm_purity.py is the gate.

C spans (verified against the clone):

  src/mhitm.c  mattackm() 293-592 (the differential, the NATTK loop,
               the per-type arms), mdisplacem() 179-267, missmm()
               76-91, hitmm() 644-732, mdamagem() 1016-1119 (the live
               subset), explmm() 970-1010, failed_grab() 597-640,
               passivemm() 1304-1457, mswingsm() 1283-1297,
               noises() 26-38, mhitm_adtyping's dispatch (uhitm.c
               4781-4832).  (Wave 106: mdisplacem / mattackm /
               failed_grab / hitmm / gazemm / engulf_target / gulpmm /
               explmm / mdamagem / passivemm / attk_protection spans
               re-derived against nethack_index/symbols/mhitm.json --
               the function-ENTRY lines, each one off the prose's
               span.)

Named skips (each with the machinery it waits for):

  - SKIP: mhitm.c 333-351 -- needs hide-message -- the Unaware dream / last_hider pline_mon reveal arms (the ``mundetected = 0`` write stays -- the state is real);
  - (Wave 64) the AT_GAZE and AT_ENGL arms LIVE (gazemm's live
    subset / the gulpmm shape, the named skips below) and the
    AT_BREA arm lives through the monster-target ``breamm`` half
    (mthrowu.py); (Wave 66) the AT_SPIT arm lives through the
    monster-target ``spitmm`` half (its ``mtarg`` aims the venom at
    ``mdef``; the flight stops at the target through ``ohitmon``,
    mthrowu.py); the AT_WEAP ranged arm's ``thrwmm`` stays deferred
    (its own named skip below);
  - (Wave 67) the mdamagem stoning head (1034-1059) and mdisplacem's
    stoning head (222-243) LIVE through the ``MonsterStoneEvent``
    intent (C's monstone, mon.c 3291-3378 -- the body moved to
    ``core.rules.apply_monstone`` with PLAN-MHITM-PURE.md phase 1): the
    ``attk_protection`` gate, the "turns to stone!" line and the
    statue / rock drop.  The
SKIP: mhitm.c 1046-1049 -- needs poly -- the mdamagem head's poly_when_stoned arm (core.mondata.poly_when_stoned exists; its reader would be a stone-golem conversion the port's genocide state does not model)
SKIP: mhitm.c 224-227 -- needs poly -- mdisplacem's poly_when_stoned arm
SKIP: mon.c 3291-3378 -- needs lifesaving -- monstone's vamp_stone / lifesaved heads (dead: no vampirshifter, no lifesaving state);
  - SKIP: mhitm.c 452-456 -- needs grab-unsolid -- the melee arms' failed_grab gate (dead in the subset: no unsolid row carries a grab attack; ported for the completion pass)
SKIP: mhitm.c 486-487 -- needs grab-unsolid -- the AT_HUGS arms' failed_grab gate;
SKIP: mhitm.c 768-790 -- needs reflection -- gazemm's medusa mon_reflects ladder (no mon_reflects in the port)
SKIP: mhitm.c 791-797 -- needs archon -- gazemm's archon blinding-radiance arm (no archon row in the demo)
  NAMED DIVERGENCE (Wave 257): the gulpmm position swap (900-907) is display bookkeeping only (C's own comment: "needed to keep the display correct") and the port has no display grid; C 909-911's gm.mswallower window IS live (the _gulpmm site below).
SKIP: mhitm.c 513-519 -- needs shade -- the AT_ENGL Shade-futility arm (no shades)
# (Wave 280) mhitm.c 520-523: the AT_ENGL u.usteed arm is LIVE -- a
# steed is never engulfed (strike = 0, no to-hit draw).
SKIP: mhitm.c 916-950 -- needs mintrap -- the defender-/aggressor-death fixups (goodpos / minliquid / mintrap -- no trapped-monster state beyond the ``stuck`` stand-in the ``mtrapped`` gate reads)
SKIP: mhitm.c 875-890 -- needs poly -- the vampirshifter newcham arm (no polymorph)

  - SKIP: mhitm.c 460-473 -- needs clone-mon -- the pudding-splitting arm (clone_mon)
SKIP: mhitm.c 1085-1096 -- needs zombie -- the zombie_maker zombify bookkeeping (the gz.zombify write + the corpse-shape reads)
SKIP: mhitm.c 1083-1084 -- needs corpse -- the troll-bane corpse flag (gm.mkcorpstat_norevive)
SKIP: mhitm.c 1061-1067 -- needs knockback -- the mhitm_knockback arm (uhitm.c 5246-5420; no knockback state)
SKIP: mhitm.c 1104-1105 -- needs lifesaving -- mdamagem's defender-lifesaved re-read (dead: no lifesaving);
  (``helpless`` is the port's sleep stand-in -- C's helpless() reads
  mcanmove/mfrozen; the port's is is_asleep, the monmove
  docstring's rule -- not a deferred arm);
SKIP: mhitm.c 366 -- needs move-counter -- the magr->mlstmv = svm.moves line (a monster that attacks out of sequence may act twice)
SKIP: mhitm.c 663-664 -- needs shade -- the shade_miss gate of hitmm (uhitm.c 2015-2051; no shade state)
SKIP: mhitm.c 666-676 -- needs seduce -- the could_seduce compat arms of hitmm's message (doseduce is a STUB; the seducer rows are not in the demo subset);
  (noises' far/near bookkeeping is the first SKIP row of this list --
    the line itself is ported with C's distance test, the
    hero-distance stand-in for C's mdistu, the house idiom);
  - the ``mhis`` pronoun (hack.h; you.h 324 predates this revision):
    the port's standing reduction is the literal "its" (the mthrowu
    precedent);
SKIP: mthrowu.c 968-1012 -- needs thrwmm -- the AT_WEAP ranged arm (394-405: the monster-target throw is unported; the arm's distmin gate means an armed monster at range simply does not attack here)
SKIP: mhitm.c 411 -- needs weapon-check -- C's possibly_unwield(magr, FALSE) (it only resets weapon_check = NEED_WEAPON, which mon_wield_item already sets)
  The wield arm (406-414) LANDED with Wave 65 (``select_hwep`` + the
  NEED_HTH case of ``mon_wield_item``); C's own comment says the
  NO_WEAPON_WANTED early return (weapon.c 807-808) "actually should
  never happen".
    (Wave 66: the FLIGHT itself stops at the target through
    ``ohitmon`` -- mthrowu.py -- so a hero-thrown or spit missile now
    resolves against a monster square; only ``thrwmm``'s DECISION --
    ``select_rwep`` / ``lined_up`` against a MONSTER target -- stays
    deferred.)
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Generator, List, Optional

from .bhit import closed_door
from .events import (
    DamageEvent,
    DisplaceEvent,
    ErodeArmorEvent,
    Event,
    MessageEvent,
    MonsterStoneEvent,
    StatusEvent,
    WieldEvent,
)
from .hacklib import dist2, distmin, is_asleep, is_blind
from .hacklib_inflection import s_suffix
from .mhitu import (
    M_ATTK_AGR_DIED,
    M_ATTK_AGR_DONE,
    M_ATTK_DEF_DIED,
    M_ATTK_HIT,
    M_ATTK_MISS,
    adtyp_to_damage,
    getmattk,
    mtrapped_in_pit,
)
from .mondata import (
    digests,
    enfolds,
    flaming,
    hates_silver,
    is_elf,
    is_orc,
    is_rider,
    is_whirly,
    passes_walls,
    perceives,
    resists_ston,
    touch_petrifies,
    unsolid,
)
from .monst_defs import MapAppearance, S_MIMIC
from .mondata_data import PM_MEDUSA
from .monst import (
    AD_ACID,
    AD_COLD,
    AD_DRIN,
    AD_DGST,
    AD_ELEC,
    AD_ENCH,
    AD_FIRE,
    AD_PLYS,
    AD_STCK,
    AD_STUN,
    AD_WRAP,
    AT_BITE,
    AT_BOOM,
    AT_BREA,
    AT_BUTT,
    AT_CLAW,
    AT_ENGL,
    AT_EXPL,
    AT_GAZE,
    AT_HUGS,
    AT_KICK,
    AT_MAGC,
    AT_NONE,
    AT_SPIT,
    AT_STNG,
    AT_TENT,
    AT_TUCH,
    AT_WEAP,
    MZ_HUGE,
    NATTK,
    Attack,
    PerMonst,
    PM_NAMES,
)
from .objects import OBJECTS, Material, W_ARMC, W_ARMF, W_ARMG, W_ARMH
from .rules import resists
from .types import DamageType, Monster, Pos, TerrainType, World, is_obstructed, you
from .vision import can_see
from .worn import ERODE_CORRODE, which_armor

if TYPE_CHECKING:
    from .types import Item

# the grid-bug index (C: PM_GRID_BUG -- no PM_* constant is exported for
# it; the house idiom is PM_NAMES.index, the monmove PM_LIZARD precedent)
PM_GRID_BUG = PM_NAMES.index("grid bug")


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1 (the house duck-typed adapter)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C rnd(n): a roll in 1..n."""
    return rng.randint(1, n)


def _dice(rng, n: int, x: int) -> int:
    """C d(n, x): the sum of n dice of x sides (1..x each)."""
    if n <= 0 or x <= 0:
        return 0
    return sum(rng.randint(1, x) for _ in range(n))


def _apply_now(events: List[Event]) -> Generator[List[Event], List[Event], None]:
    """Flush the pending intent batch to the driver.

    Yields the batch (the ``events`` scratch list, cleared) and resumes
    only after ``core.rules.run_effects`` has pumped it through
    ``process_events`` -- so the read that follows a ``yield from
    _apply_now(events)`` sees the applied world.  This is the ONLY
    yield point the mhitm helpers need (PLAN-MHITM-PURE.md §4.4).
    An empty scratch list yields nothing (a free call).

    Every generator RETURN flushes first (``yield from
    _apply_now(events)`` before the ``return``): the scratch list is
    the only place a message can wait, and a generator that returned
    with a pending line would drop it."""
    if not events:
        return
    batch = list(events)
    events.clear()
    yield batch


# ------------------------------------------------------------
# The message helpers (C: Monnam / mon_nam / mhis / mon_nam_too)
# ------------------------------------------------------------


def _monnam(m: Monster) -> str:
    """C: Monnam(m) -- "the <name>" for a wild monster (the port has
    no per-monster knowledge state; the mthrowu precedent)."""
    if m.is_hero:
        return "you"
    return f"the {m.name}"


def _mon_nam(m: Monster, aggr: Optional[Monster] = None) -> str:
    """C: mon_nam(mdef) -- the hero reads "you"; the C "himself" /
    "it" pronoun shape reduces to the literal "it" for monsters (the
    mthrowu "its" precedent -- the same-kind aggressor/defender pair
    is the case C special-cases, and both readings are "it")."""
    if m.is_hero:
        return "you"
    return "it"


def _mon_nam_too(mdef: Monster, magr: Monster) -> str:
    """C: mon_nam_too -- mon_nam plus the "too" suffix when both
    monsters are the same kind (the C "himself, too" shape)."""
    base = _mon_nam(mdef)
    if (
        base != "you"
        and magr is not None
        and magr.mdata is not None
        and mdef.mdata is not None
        and magr.mdata.pmidx == mdef.mdata.pmidx
    ):
        return f"{base}, too"
    return base


def _mhis(m: Monster) -> str:
    """C: mhis(m) -- the port's standing reduction is the literal
    "its" (the mthrowu.py precedent; mhis / pronoun_gender are
    unported)."""
    return "its"


def _helpless(m: Monster) -> bool:
    """C: helpless(m) -- the port's sleep stand-in (the monmove
    docstring's rule: no paralysis in the subset)."""
    return is_asleep(m)


def _gv_vis(world: World, magr: Monster, mdef: Monster) -> bool:
    """C: gv.vis -- the visibility of the action.  C has TWO shapes:
    mattackm 358-359 (EITHER combatant seen) and mdisplacem 222 (BOTH
    seen -- the displacement is only observable when both are).  The
    port's can_see over the hero's IN_SIGHT array stands in for C's
    cansee && canspotmon; no per-monster knowledge state."""
    return can_see(world, magr.pos) or can_see(world, mdef.pos)


# ------------------------------------------------------------
# The noise line (C: noises, mhitm.c 27-38)
# ------------------------------------------------------------


def _noises(world: World, magr: Monster, mattk: Attack, events: List[Event]) -> None:
    """C: noises (26-38) -- the unseen-attack feedback.
    SKIP: mhitm.c 30-36 -- needs move-counter -- the far_noise dedup (farq != gf.far_noise || svm.moves - gn.noisetime > 10; the Deaf gate too)
    SKIP: mhitm.c 30 -- needs deafness -- C's !Deaf gate (the port has no deaf state)
    The line itself reads C's distance test with the hero-distance
    stand-in for C's mdistu (the house idiom)."""
    farq = distmin(magr.pos, world.hero.pos) > 15
    # C 34-36: You_hear("%s%s.", aatyp == AT_EXPL ? "an explosion"
    # : "some noises", farq ? " in the distance" : "").  The port's
    # makeplural is C's (it pluralizes the HEAD of a compound --
    # "noises" is ALREADY plural, so C's makeplural leaves it alone;
    # the port's makeplural("some noises") would double the s -- the
    # C string is fixed here, the pluralization is C's own no-op).
    what = "an explosion" if mattk.aatyp == AT_EXPL else "some noises"
    tail = " in the distance" if farq else ""
    events.append(MessageEvent(f"You hear {what}{tail}."))


# ------------------------------------------------------------
# failed_grab (C: mhitm.c 597-640) -- the unsolid gate
# ------------------------------------------------------------


def failed_grab(magr: Monster, mdef: Monster, mattk: Attack) -> bool:
    """C: failed_grab (596-640) -- can the attacker NOT hold this
    target?  The unsolid rows (ghosts / lights / elementals) refuse a
    hug / wrap / stick / digest attack.
    SKIP: mhitm.c 603 -- needs worm-tail -- C's gn.notonhead disjunct (the long-worm tail; no worms)
    SKIP: mhitm.c 609-636 -- needs grab-unsolid -- the "passes right through" pline arm (dead in the demo subset: no unsolid monster carries a grab attack; ported for the completion pass -- the port emits no line, the gate itself is live).
    """
    if mdef.mdata is None:
        return False
    if not unsolid(mdef.mdata):
        return False
    if not (
        mattk.aatyp == AT_HUGS
        or mattk.adtyp == AD_WRAP
        or mattk.adtyp == AD_STCK
        or mattk.adtyp == AD_DGST
    ):
        return False
    verb = "grab"
    if mattk.adtyp == AD_DGST:
        verb = "gulp"
    elif mattk.adtyp == AD_STCK:
        verb = "adhere"
    # C 609-636: the pline arm -- "<mon> can't <verb> <defender>"
    # (gv.vis-gated in C; the port collects it like every message).
    _ = verb
    return True


# ------------------------------------------------------------
# mdamagem (C: mhitm.c 1016-1119) -- the damage application
# ------------------------------------------------------------


def _mdamagem(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mwep: Optional["Item"],
    dieroll: int,
    rng,
    events: List[Event],
    skipdrin: bool = False,
) -> Generator[List[Event], List[Event], "tuple[int, bool]"]:
    """C: mdamagem (1016-1119) -- the damage half of hitmm: roll the
    attack's dice, YIELD the damage intent to the driver (which applies
    it through the choke point), then react to the death it reads back
    off the world.  Returns C's result bits (M_ATTK_HIT / M_ATTK_DEF_DIED).

    The live subset: the dice (``d(damn, damd)`` -- C's mdamagem has
    no midnight / negative-AC adjustment; those live in hitmu), the
    stoning head (1034-1059 -- Wave 67: ``touch_petrifies(pd)`` or the
    medusa AD_DGST arm, gated on ``!resists_ston(magr)`` and C's
    ``attk_protection`` worn-slot test; the line, then ``monstone``,
    then the death bits), the apply (``message=False`` -- C's mdamagem
    prints no damage line; the death rides apply_damage's DeathEvent +
    "☠️" tail), the death detection.
    SKIP: mhitm.c 1046-1049 -- needs poly -- the stoning head's poly_when_stoned arm (the mon_to_stone golem-conversion return)
    The ``mhitm_adtyping`` dispatch (1061) runs through
    ``core.adarms.mhitm_adtyping`` (Wave 237 -- the ported mhitm_ad_*
    arms zero / modify / add to the rolled dice and emit C's status /
    message intents); the arms C does not dispatch yet keep their
    ``mhitm-ad`` SKIP rows in ``core/uhitm.py's`` ledger
    (C's mdamagem has no resistance arm of its own -- the
    mhitm_adtyping arms carry them);
    SKIP: mhitm.c 1061-1067 -- needs knockback -- the mhitm_knockback arm (uhitm.c 5246-5420)
    SKIP: mhitm.c 1083-1084 -- needs corpse -- the troll-bane corpse flag (gm.mkcorpstat_norevive)
    SKIP: mhitm.c 1085-1096 -- needs zombie -- the zombie_maker zombify bookkeeping
    SKIP: mhitm.c 1080-1082 -- needs swallowed-monster -- the shared-square death re-place (see gulpmm's swap row)
    SKIP: mhitm.c 1117 -- needs lifesaving -- the mdef-lifesaved early return (dead: no lifesaving).
    Wave 247 landed the AD_DGST post-death chain (1098-1116) as
    ``core.adarms._digestion_tail`` -- its own named rows
    (``cham`` / ``prop-system``) live in that module's docstring.

    ``mwep`` / ``dieroll`` are C's hitmm pass-throughs; the stoning
    head reads ``mwep`` (a wielded weapon gives the same protection as
    gloves, C 1039-1040) -- the silver-sear line lives in hitmm."""
    damage = _dice(rng, mattk.damn, mattk.damd)
    # C 1034-1059: the stoning head -- runs INDEPENDENT of the dice
    # value (C rolls at 1027, the head at 1034); the petrifying touch
    # or the medusa's digestion turn the aggressor to stone before any
    # damage lands.  The poly_when_stoned arm (1046-1049) is the named
    # skip (no polymorph machinery).
    pd = mdef.mdata
    madat = magr.mdata
    if (
        pd is not None
        and madat is not None
        and (touch_petrifies(pd) or (mattk.adtyp == AD_DGST and pd.pmidx == PM_MEDUSA))
        and not resists_ston(magr)
    ):
        # C 1035-1036: the protector / worn-items read.  C's
        # ``misc_worn_check`` is the worn-slot cache; the port's
        # stand-in is the worn-slot MASK scan of ``which_armor`` over
        # the pack (the worn.py idiom).  The wielded weapon counts as
        # gloves (1039-1040).
        protector = attk_protection(mattk.aatyp)
        wornitems = (
            (which_armor(world, magr, W_ARMG) is not None) * W_ARMG
            + (which_armor(world, magr, W_ARMC) is not None) * W_ARMC
            + (which_armor(world, magr, W_ARMF) is not None) * W_ARMF
            + (which_armor(world, magr, W_ARMH) is not None) * W_ARMH
        )
        if mwep is not None:
            wornitems |= W_ARMG
        if protector == 0 or (protector != -1 and wornitems & protector != protector):
            # C 1046-1049: the poly_when_stoned arm -- the module docstring's row
            if _gv_vis(world, magr, mdef):
                # C 1048-1049: the "turns to stone!" line (the gv.vis
                # gate; the module's vision divergence: can_see stands
                # in for canspotmon) -- the line rides the same batch
                # as the stone intent, so it lands before the kill
                events.append(MessageEvent(f"{_monnam(magr)} turns to stone!"))
            events.append(MonsterStoneEvent(target=magr.id))
            yield from _apply_now(events)
            # C 1053-1054: the lifesaved arm is dead (no lifesaving
            # state) -- the aggressor is ALWAYS dead here; C's
            # ``magr->mtame && !gv.vis`` "peculiarly sad" You() is
            # hero-addressed (the pet-sadness wave reads it)
            return M_ATTK_AGR_DIED, skipdrin
    # C 1059: the typed attack arms (core.adarms.mhitm_adtyping) run on
    # the rolled dice -- they may zero, modify or add to the damage and
    # emit the status / message intents C's arms speak.  The mhm scratch
    # carries C's struct mhitm_data (damage / hitflags / done).
    from .adarms import HitmonData, mhitm_adtyping  # local import

    # C 1024-1030: the scratch is INITIALISED PER ATTACK (hitflags =
    # MISS) -- the skipdrin flag C keeps in gs is reset here (C 372's
    # gs.skipdrin = FALSE lives in mattackm, which re-uses this scratch
    # across the attack loop; Wave 245)
    mhm = HitmonData(damage=damage)
    yield from mhitm_adtyping(world, magr, mattk, mdef, mhm, rng, events)
    # C 1067-1068: an arm that resolved the attack returns its flags
    if mhm.done:
        return mhm.hitflags or M_ATTK_HIT, skipdrin
    if mhm.damage <= 0:
        # C 1070-1071: the zero-damage arms (the DRIN MISS / the
        # noncorporeal / mindless exits) -- C returns mhm.hitflags
        # (MISS for those arms, C 3297's eat_brains result); the
        # skipdrin the arm set rides back to the loop (C 387-388)
        yield from _apply_now(events)  # the hit line still rides
        return mhm.hitflags or M_ATTK_HIT, mhm.skipdrin
    dmg_type = adtyp_to_damage(mattk.adtyp)
    # C 1073: the damage is an INTENT -- the driver's process_events
    # applies it through apply_damage (message=False: C's mdamagem
    # prints no damage line; the death lines ride its DeathEvent + the
    # "☠️ <name> dies!" tail, which the driver collects at the yield)
    events.append(
        DamageEvent(
            target=mdef.id, amount=mhm.damage, damage_type=dmg_type, source=magr.id
        )
    )
    yield from _apply_now(events)
    if not mdef.alive:
        # C's monkilled / DEF_DIED early exit (C 1091-1094: a
        # lifesaved defender returns hitflags; the port has no
        # lifesaving, and an AGR_DIED flag combines with DEF_DIED)
        tail_flags = 0
        agr_died = M_ATTK_AGR_DIED if mhm.hitflags == 2 else 0  # C 1093-1094
        early = False
        if mattk.adtyp == AD_DGST:
            # C 1096-1116: the AD_DGST post-death chain (Wave 247 --
            # the newcham / grow_up / healmon arms)
            from .adarms import _digestion_tail  # local import

            tail_flags, agr_died, early = yield from _digestion_tail(
                world, magr, mdef, mattk, rng, events
            )
            if early:
                # C 1106-1107: the wraith arm RETURNS here -- "dont
                # grow up twice" (the unconditional grow_up below is
                # skipped)
                return M_ATTK_DEF_DIED | agr_died | tail_flags, mhm.skipdrin
        # C 1115-1116: DEF_DIED | (grow_up(magr, mdef) ? 0 : AGR_DIED)
        # -- the UNCONDITIONAL growth tail: EVERY monster kill through
        # mdamagem feeds the eater experience.  C's ternary reads the
        # NULL (the G_GENOD growth death, the flat-stat no-row
        # reduction, the dead-eater arm) -- the _ad_sedu_mhitm idiom
        # (adarms.py's grow_up site): a NULL grows the AGR_DIED bit.
        from .makemon import grow_up

        _ptr, grow_events = grow_up(world, magr, mdef, rng)
        events += grow_events
        if _ptr is None:
            agr_died |= M_ATTK_AGR_DIED
        if agr_died:
            return M_ATTK_DEF_DIED | agr_died | tail_flags, mhm.skipdrin
        return M_ATTK_DEF_DIED | tail_flags, mhm.skipdrin
    # C 1118: the AGR_DIED flag survives the non-kill (the Rider
    # extra-damage arm, eat.c 743)
    if mhm.hitflags == 2:  # M_ATTK_AGR_DIED
        return M_ATTK_AGR_DIED, mhm.skipdrin
    return M_ATTK_HIT, mhm.skipdrin


# ------------------------------------------------------------
# pre_mm_attack (C: mhitm.c 40-72) -- the per-attack un-hide head
# ------------------------------------------------------------


def _pre_mm_attack(
    world: World, magr: Monster, mdef: Monster, events: List[Event]
) -> None:
    """C: pre_mm_attack (40-72) -- the un-hide / un-mimic head every
    monster-vs-monster attack runs (hitmm 657, missmm 81): a disguised
    combatant (either side) is un-mimicked, a merely-hidden one has its
    ``mundetected`` cleared -- EVEN when the hero cannot see it happen
    (C 45-46's comment: the formerly concealed monster is now in
    action).

    C's display tail (62-71: the map_invisible / newsym pair per
    combatant under gv.vis) is the port's standing display no-op --
    seemimic carries its own newsym.  The mundetected clear rides the
    ``reveal`` StatusEvent (the rules choke point; it clears only
    ``mundetected``, never calls seemimic -- C's separate writes stay
    separate)."""
    from .monmove import seemimic  # local import: monmove imports mhitm lazily

    for actor in (mdef, magr):
        if actor.m_ap_type and actor.m_ap_type != int(MapAppearance.M_AP_MONSTER):
            seemimic(world, actor)
        elif actor.mundetected:
            # the mundetected clear rides the ``reveal`` intent (the
            # rules choke point applies it; the module's purity gate
            # forbids the in-place write -- tests/test_mhitm_purity.py)
            events.append(StatusEvent(target=actor.id, effect="reveal"))


# ------------------------------------------------------------
# hitmm (C: mhitm.c 644-732) -- the message + mdamagem
# ------------------------------------------------------------


def _hitmm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mwep: Optional["Item"],
    dieroll: int,
    rng,
    events: List[Event],
    skipdrin: bool = False,
) -> Generator[List[Event], List[Event], "tuple[int, bool]"]:
    """C: hitmm (644-732) -- the landed-attack message arm + mdamagem.

    The live subset: the verb switch (bites / stings / butts /
    touches / tentacles suck / squeezes / hits), the silver-sear
    line (707-727), the ``noises`` arm when the action is unseen,
    then mdamagem.  Returns ``(result, skipdrin)`` -- C's
    ``gs.skipdrin`` rides back to the mattackm loop (Wave 245).  C 657:
    the ``pre_mm_attack`` un-hide head runs FIRST (Wave 259).
    SKIP: mhitm.c 663-664 -- needs shade -- the shade_miss gate (uhitm.c 2015-2051)
    SKIP: mhitm.c 666-676 -- needs seduce -- the could_seduce compat arms (doseduce is a STUB)
    SKIP: mhitm.c 683-686 -- needs grab-hold -- C's AT_HUGS ``magr == u.ustuck`` squeeze fall-through (the port's squeeze verb is unconditional)
    SKIP: mhitm.c 693-695 -- needs artifact -- the weapon-hit arms' oartifact special-case (the port always says "hits")
    SKIP: mhitm.c 708-727 -- needs pronoun -- the silver line's s_suffix("its own flesh") same-monster arm (the port's "it" reduction; the noncorporeal / amorphous arms are dead -- no such rows in the subset)
    """
    _pre_mm_attack(world, magr, mdef, events)
    vis = _gv_vis(world, magr, mdef)
    aatyp = mattk.aatyp
    if vis:
        weaponhit = aatyp == AT_WEAP or (aatyp == AT_CLAW and mwep is not None)
        verb = "hits"
        if aatyp == AT_BITE:
            verb = "bites"
        elif aatyp == AT_STNG:
            verb = "stings"
        elif aatyp == AT_BUTT:
            verb = "butts"
        elif aatyp == AT_TUCH:
            verb = "touches"
        elif aatyp == AT_TENT:
            verb = f"{s_suffix(_monnam(magr))} tentacles suck"
        elif aatyp == AT_HUGS:
            verb = "squeezes"
        events.append(
            MessageEvent(f"{_monnam(magr)} {verb} {_mon_nam_too(mdef, magr)}.")
        )
        # C 707-727: the silver-sear line (a silver weapon against a
        # silver-hating defender).  The port's reductions: the
        # noncorporeal / amorphous arms are named skips (no such rows
        # in the subset -- the plain "<defender> flesh" shape runs);
        # C's s_suffix(mdef_name) "its flesh" reads the same under the
        # "it" pronoun reduction.
        if mwep is not None and weaponhit and _is_silver(mwep):
            pd = mdef.mdata
            if pd is not None and hates_silver(pd):
                events.append(
                    MessageEvent(
                        f"{s_suffix(_monnam(magr))} {mwep.name} sears "
                        f"{_mon_nam(mdef)} flesh!"
                    )
                )
    else:
        _noises(world, magr, mattk, events)
    return (
        yield from _mdamagem(
            world, magr, mdef, mattk, mwep, dieroll, rng, events, skipdrin
        )
    )


def _is_silver(item: "Item") -> bool:
    """C: objects[mwep->otyp].oc_material == SILVER."""
    row = OBJECTS[int(item.otyp)] if item.otyp else None
    return row is not None and row.material == Material.SILVER


# ------------------------------------------------------------
# missmm (C: mhitm.c 76-91)
# ------------------------------------------------------------


def _missmm(
    world: World, magr: Monster, mdef: Monster, mattk: Attack, events: List[Event]
) -> None:
    """C: missmm (75-91) -- the miss feedback.  C 81: the
    ``pre_mm_attack`` un-hide head runs FIRST (Wave 259).
    SKIP: mhitm.c 85-88 -- needs seduce -- the "pretends to be friendly to" arm (doseduce is a STUB)
    The noise arm rides when unseen."""
    _pre_mm_attack(world, magr, mdef, events)
    if _gv_vis(world, magr, mdef):
        events.append(
            MessageEvent(f"{_monnam(magr)} misses {_mon_nam_too(mdef, magr)}.")
        )
    else:
        _noises(world, magr, mattk, events)


# ------------------------------------------------------------
# explmm (C: mhitm.c 970-1010) -- the exploding monster
# ------------------------------------------------------------


def _explmm(
    world: World, magr: Monster, mdef: Monster, mattk: Attack, events: List[Event], rng
) -> Generator[List[Event], List[Event], int]:
    """C: explmm (970-1010) -- the exploder detonates.  The live
        subset: the cancelled-attack gate, the "explodes!" line, the
        defender's damage (mdamagem), C 992-1005's force-kill of the
        aggressor (C's mondead -- the port's apply_damage of its full hp
        is the shape).

    SKIP: mhitm.c 988-994 -- needs mon-explodes-typed -- the FIRE / COLD / ELEC arms (C's mon_explodes, explode.c 1022-1071, the elemental blast centred on the attacker; the port's scrolls mon_explodes is the AD_PHYS death-blast shape, so every adtyp rides mdamagem's plain-damage path)
    SKIP: mhitm.c 997 -- needs leash -- the was_leashed bookkeeping (the "leash falls slack" line)
    SKIP: mhitm.c 996-1006 -- needs corpse -- C's mondead (mon.c 3085-3182) with its corpse_chance hook (3185-3254); the port's forced kill is a full-hp DamageEvent
    SKIP: mhitm.c 1008-1009 -- needs pet-sadness -- the mtame melancholy You(brief_feeling) line
        The events collected here (the explodes line) are collected like
        every message; the damage is a yielded INTENT and the driver applies
        it at the yield point (the loop's death-reactive contract)."""
    if magr.mcan:
        yield from _apply_now(events)
        return M_ATTK_MISS
    if can_see(world, magr.pos):
        events.append(MessageEvent(f"{_monnam(magr)} explodes!"))
    else:
        _noises(world, magr, mattk, events)
    # C 983-990: the FIRE/COLD/ELEC arms are mon_explodes (the
    # elemental blast centred on the attacker); the port's scrolls
    # ``mon_explodes`` is the AD_PHYS death-blast shape (no type
    # parameter), so the elemental in-combat detonation is the named
    # skip -- every adtyp rides mdamagem's plain-damage path (the
    # defender takes the attack's dice; the attacker's own blast does
    # not fire).
    result, _skipdrin = yield from _mdamagem(
        world, magr, mdef, mattk, None, 0, rng, events
    )
    # C 992-1005: kill off the aggressor if the damage did not (C's
    # mondead(); the port's forced kill is a DamageEvent of its full hp
    # -- the life-saved arm is dead, no lifesaving state).
    if not (result & M_ATTK_AGR_DIED) and magr.alive:
        events.append(
            DamageEvent(
                target=magr.id,
                amount=magr.hp,
                damage_type=DamageType.MELEE,
                source=magr.id,
            )
        )
        yield from _apply_now(events)
        if magr.alive:
            return result  # life saved (documented: the port has none)
        result |= M_ATTK_AGR_DIED
    return result | (M_ATTK_DEF_DIED if not mdef.alive else 0)


# ------------------------------------------------------------
# mdisplacem (C: mhitm.c 179-267) -- the displacement swap
# ------------------------------------------------------------


def mdisplacem(
    world: World, magr: Monster, mdef: Monster, quietly: bool, rng
) -> Generator[List[Event], List[Event], int]:
    """C: mdisplacem (179-267) -- the monster shoves another monster
    out of its square.  An effect-yielding producer (the mhitm
    generator protocol): yields intent batches, the driver
    (``core.rules.run_effects``) applies them, and the RETURN value is
    C's result bits (M_ATTK_MISS / the M_ATTK_HIT of a successful
    displacement -- NOT MMOVE_MOVED; C's m_move caller maps it).  The
    "moves X out of Y way!" line rides the yielded stream.

    The live subset: the sanity heads (187-195), the 1-in-7 failure
    (199), the grid-bug angle gate (203-205), the ``mundetected``
    clear + the seemimic arm (208-211, Wave 259) + the wake writes
    (206-214 -- ``StatusEvent`` intents) + ``finish_meating`` (215), the
    stoning head (222-243 -- Wave 67: ``touch_petrifies(pd) &&
    !resists_ston(magr)`` + the bare-hands ``which_armor(W_ARMG)``
    gate; the "tries to move ..." line + "turns to stone!" +
    ``MonsterStoneEvent``, the poly arm named skip), the swap (246-259:
    a ``DisplaceEvent``) and the line (261-263, reading the POST-swap
    positions).
    SKIP: mhitm.c 246-251 -- needs worm-tail -- the worm remove / random tail re-place (no worms)
    SKIP: mhitm.c 258-259 -- needs region -- the update_monster_region pair (no region machinery)
    SKIP: mhitm.c 264-266 -- needs newsym -- the newsym pair + flush_screen (the port has no display flush)
    """
    events: List[Event] = []
    if magr is None or mdef is None or magr is mdef:
        return M_ATTK_MISS
    pa = magr.mdata
    pd = mdef.mdata
    if pa is None or pd is None:
        return M_ATTK_MISS
    if world.monster_at(magr.pos) is not magr or world.monster_at(mdef.pos) is not mdef:
        return M_ATTK_MISS
    # C 199: the 1-in-7 failure
    if not _rn2(rng, 7):
        return M_ATTK_MISS
    # C 203: grid bugs cannot displace at an angle
    if (
        pa.pmidx == PM_GRID_BUG
        and magr.pos[0] != mdef.pos[0]
        and magr.pos[1] != mdef.pos[1]
    ):
        return M_ATTK_MISS
    # C 206-214: the un-hide + the wake -- three intents; the driver
    # applies them (process_events' status choke point) before the
    # rest of the displacement reads the world
    events.append(StatusEvent(target=mdef.id, effect="reveal"))
    events.append(StatusEvent(target=mdef.id, effect="wake"))
    events.append(StatusEvent(target=mdef.id, effect="unstick"))
    yield from _apply_now(events)
    # C 210-211: a disguised defender is un-mimicked when displaced
    # (Wave 259); C 215: the meal counter ends with the displacement
    if mdef.m_ap_type and mdef.m_ap_type != int(MapAppearance.M_AP_MONSTER):
        from .monmove import seemimic  # local import: monmove imports mhitm lazily

        seemimic(world, mdef)
    from .dogmove import finish_meating  # local import: dogmove reads no cycle

    finish_meating(world, mdef)
    # C 222-243: the stoning head -- a petrifying defender turns the
    # displacer to stone unless it wears gloves (C's
    # ``!which_armor(magr, W_ARMG)``; the poly_when_stoned arm is the
    # named skip).  The port reads the worn slot through the
    # which_armor scan (the mdamagem head's shape).
    if touch_petrifies(pd) and not resists_ston(magr):
        if which_armor(world, magr, W_ARMG) is None:
            if not quietly and can_see(world, magr.pos):
                # C 229-236: the "tries to move ..." line (gv.vis --
                # the BOTH-seen shape of 222) then "turns to stone!"
                if can_see(world, mdef.pos):
                    events.append(
                        MessageEvent(
                            f"{_monnam(magr)} tries to move {_mon_nam(mdef)} "
                            f"out of {'the' if is_rider(pa) else _mhis(magr)} way."
                        )
                    )
                events.append(MessageEvent(f"{_monnam(magr)} turns to stone!"))
            events.append(MonsterStoneEvent(target=magr.id))
            yield from _apply_now(events)
            # C 237-241: the lifesaved arm is dead (no lifesaving
            # state); C's pet-sadness You() is hero-addressed
            return M_ATTK_AGR_DIED
    # C 246-257: the swap -- a DisplaceEvent intent; the driver applies
    # it and the line below reads the POST-swap positions (C's order)
    events.append(DisplaceEvent(actor=magr.id, other=mdef.id))
    yield from _apply_now(events)
    # C 222: the displacement's gv.vis is the BOTH-seen shape (not
    # mattackm's either-seen one); the port's can_see stands in.
    if can_see(world, magr.pos) and can_see(world, mdef.pos) and not quietly:
        events.append(
            MessageEvent(
                f"{_monnam(magr)} moves {_mon_nam(mdef)} out of "
                f"{'the' if is_rider(pa) else _mhis(magr)} way!"
            )
        )
    yield from _apply_now(events)
    return M_ATTK_HIT


# ------------------------------------------------------------
# The stoning heads (Wave 67): attk_protection (C: mhitm.c 1474-1512).
# monstone (C: mon.c 3291-3378) MOVED to core.rules.apply_monstone (the
# MonsterStoneEvent applier, PLAN-MHITM-PURE.md phase 1) -- this module
# only reads the protection and yields the intent.
# ------------------------------------------------------------


def attk_protection(aatyp: int) -> int:
    """C: attk_protection (mhitm.c 1474-1512) -- which armor slot
    protects against an attack type (the stoning head's gate).  The
    masks are C's worn-slot bits; ~0 means "no defense needed"."""
    if aatyp in (AT_NONE, AT_SPIT, AT_EXPL, AT_BOOM, AT_GAZE, AT_BREA, AT_MAGC):
        return -1  # C: ~0L -- special case; no defense needed
    if aatyp in (AT_CLAW, AT_TUCH, AT_WEAP):
        return W_ARMG  # caller needs to check for a wielded weapon
    if aatyp == AT_KICK:
        return W_ARMF
    if aatyp == AT_BUTT:
        return W_ARMH
    if aatyp == AT_HUGS:
        return W_ARMC | W_ARMG  # both slots must be protected
    # C: AT_BITE / AT_STNG / AT_ENGL / AT_TENT / default
    return 0  # no defense available


# monstone itself lived here until PLAN-MHITM-PURE.md phase 1; it is now
# core.rules.apply_monstone (the MonsterStoneEvent applier -- the choke
# point home for a mutation three modules need).


# ------------------------------------------------------------
# passivemm (C: mhitm.c 1304-1457) -- the defender's passive attack
# ------------------------------------------------------------


def _passivemm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mhit: bool,
    mdead: int,
    mwep: Optional["Item"],
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], int]:
    """C: passivemm (1304-1457) -- the defender's passive counter-
    attack (the acid splash / the freeze / the chill / the jolt).

    The live subset: the passive-attack scan (the FIRST AT_NONE slot --
    C's table stores the passive there; C's loop picks a RANDOM such
    slot, the port's deterministic first-slot read is the documented
    stand-in; the all-zero NO_ATK filler reads as no passive), the
    dice (C's damn / damd + mlevel+1 arms),
    the AD_ACID splash (1333-1350: the message + the resistance + the
    erode_armor corrosion arm), the AD_COLD / AD_FIRE / AD_ELEC
    resistance messages + the plain-damage stand-ins.  The ``mdead ||
    mdef->mcan`` gate (1359-1360) and the assess_dmg tail (1451-1456)
    are ported (the death detection).
    SKIP: mhitm.c 1352 -- needs item-drain -- the AD_ENCH drain_item arm (zap.c 1395-1469; no item-drain machinery)
    SKIP: mhitm.c 1350 -- needs acid-weapon-damage -- the acid_damage(MON_WEP(magr)) corrosion roll (trap.c 4620-4657)
    SKIP: mhitm.c 1333-1341 -- needs liquid-namer -- C's hliquid("acid") message arm (the port's plain "acid")
    SKIP: mhitm.c 1366-1372 -- needs paralyze -- the floating-eye gaze-reflection sub-arm (mon_reflects; no reflection)
    SKIP: mhitm.c 1373-1382 -- needs paralyze -- the cube freeze arm's paralyze_monst (mhitm.c 1209-1219; the port deals plain damage; the tmp > 127 clamp too)
    SKIP: mhitm.c 1385-1394 -- needs golem -- the AD_COLD arm's golemeffects + healmon(tmp/2) + split_mon (potion.c 2872-2915)
    SKIP: mhitm.c 1404-1410 -- needs golem -- the AD_FIRE arm's golemeffects
    SKIP: mhitm.c 1412-1418 -- needs golem -- the AD_ELEC arm's golemeffects
    SKIP: mhitm.c 1424-1428 -- needs mon-death -- C's assess_dmg monkilled hook (mon.c 3085-3182; the port's apply_damage DeathEvent)
    ``mwep`` is C's pass-through (the corroded-weapon arms of the acid
    splash); the wielded-weapon corrosion is the named skip."""
    mddat = mdef.mdata
    madat = magr.mdata
    if mddat is None or madat is None:
        yield from _apply_now(events)
        return mdead | (M_ATTK_HIT if mhit else M_ATTK_MISS)
    # C 1317-1322: the passive-attack scan -- the loop breaks on the
    # FIRST AT_NONE slot (the passive lives there: C's table stores the
    # passive in a NONE-aatyp row; NO_ATK is the all-zero filler, so
    # the first NONE is the passive when one exists).  C picks a
    # RANDOM such slot; the port reads the FIRST (the documented
    # stand-in -- the subset rows carry one passive each).
    slot = None
    for i in range(NATTK):
        if mddat.mattk[i].aatyp == AT_NONE:
            slot = mddat.mattk[i]
            break
    if slot is None:
        yield from _apply_now(events)
        return mdead | (M_ATTK_HIT if mhit else M_ATTK_MISS)
    if slot.damn == 0 and slot.damd == 0:
        # the all-zero NO_ATK filler: no passive attack at all
        yield from _apply_now(events)
        return mdead | (M_ATTK_HIT if mhit else M_ATTK_MISS)
    if slot.damn:
        tmp = _dice(rng, slot.damn, slot.damd)
    elif slot.damd:
        tmp = _dice(rng, mddat.mlevel + 1, slot.damd)
    else:
        tmp = 0
    adtyp = slot.adtyp
    if adtyp == AD_ACID:
        # C 1332-1349: the splash
        if mhit and not _rn2(rng, 2):
            splash_msg = (
                f"{_monnam(magr)} is splashed by {s_suffix(_mon_nam(mdef))} acid!"
            )
            if resists(magr, DamageType.ACID, world):
                if can_see(world, magr.pos):
                    events.append(MessageEvent(f"{_monnam(magr)} is not affected."))
                tmp = 0
            else:
                events.append(MessageEvent(splash_msg))
        else:
            tmp = 0
        # C 1345-1348: the erode / acid-damage weapon arms are named
        # skips (no wielded-weapon corrosion in the subset); the
        # erode_armor arm (1345-1346) reads the worn armour.
        if not _rn2(rng, 30):
            # C 1345-1346: the erode_armor arm is an INTENT; the driver
            # applies it (the worn.py choke point) before the passive
            # reads the world again
            events.append(ErodeArmorEvent(target=magr.id, kind=ERODE_CORRODE))
            yield from _apply_now(events)
    elif adtyp == AD_ENCH:
        # C 1350-1355: the disenchanter's drain_item -- named skip
        # (no item-drain machinery; the arm reads dead)
        pass
    if mdead or mdef.mcan:
        yield from _apply_now(events)
        return mdead | (M_ATTK_HIT if mhit else M_ATTK_MISS)
    # C 1363-1449: the rn2(3) gate + the adtyp arms
    if _rn2(rng, 3):
        if adtyp == AD_PLYS:
            # the freeze: the port deals plain damage (the
            # paralyze_monst machinery is the named skip)
            if can_see(world, magr.pos):
                events.append(MessageEvent(f"{_monnam(magr)} is frozen by it."))
        elif adtyp == AD_COLD:
            if resists(magr, DamageType.COLD, world):
                if can_see(world, magr.pos):
                    events.append(MessageEvent(f"{_monnam(magr)} is mildly chilly."))
                tmp = 0
            elif can_see(world, magr.pos):
                events.append(MessageEvent(f"{_monnam(magr)} is suddenly very cold!"))
        elif adtyp == AD_STUN:
            # C 1410-1418: the stagger -- the port's stunned counter IS
            # the mstun stand-in (Wave 275): a stunned aggressor wobbles
            # (the stagger-verb ladder) and loses no damage.  The stun
            # write rides the StatusEvent intent (the mhitm purity
            # gate: no in-place Monster field writes)
            if not magr.stunned:
                events.append(StatusEvent(magr.id, "stun", 1, message=False))
                if can_see(world, magr.pos):
                    from .hacklib_inflection import makeplural
                    from .mondata import stagger

                    verb = (
                        "staggers"
                        if madat is None
                        else makeplural(stagger(madat, "stagger"))
                    )
                    events.append(MessageEvent(f"{_monnam(magr)} {verb}..."))
            tmp = 0
        elif adtyp == AD_FIRE:
            if resists(magr, DamageType.FIRE, world):
                if can_see(world, magr.pos):
                    events.append(MessageEvent(f"{_monnam(magr)} is mildly warmed."))
                tmp = 0
            elif can_see(world, magr.pos):
                events.append(MessageEvent(f"{_monnam(magr)} is suddenly very hot!"))
        elif adtyp == AD_ELEC:
            if resists(magr, DamageType.LIGHTNING, world):
                if can_see(world, magr.pos):
                    events.append(MessageEvent(f"{_monnam(magr)} is mildly tingled."))
                tmp = 0
            elif can_see(world, magr.pos):
                events.append(
                    MessageEvent(f"{_monnam(magr)} is jolted with electricity!")
                )
        else:
            tmp = 0
    else:
        tmp = 0
    # C 1451-1456: assess_dmg -- apply to the aggressor (the subtraction
    # runs even at tmp == 0 in C; the port's apply_damage no-ops on a
    # non-positive amount, so the guard keeps the streams identical),
    # read the death.  C's return is (mdead | mhit | AGR_DIED) where
    # mhit is the ORIGINAL hit bit -- the passivemm never ORs in a bare
    # M_ATTK_HIT of its own (the caller's res[i] keeps its hit bit).
    if tmp > 0:
        events.append(
            DamageEvent(
                target=magr.id,
                amount=tmp,
                damage_type=adtyp_to_damage(adtyp),
                source=mdef.id,
            )
        )
        yield from _apply_now(events)
        if not magr.alive:
            return mdead | M_ATTK_AGR_DIED
    yield from _apply_now(events)
    return mdead | (M_ATTK_HIT if mhit else M_ATTK_MISS)


# ------------------------------------------------------------
# mswingsm (C: mhitm.c 1283-1297) -- the swing line
# ------------------------------------------------------------


def _mswingsm(
    world: World, magr: Monster, mdef: Monster, mwep: "Item", events: List[Event]
) -> None:
    """C: mswingsm (1282-1297) -- the "<monster> swings / thuds its
    <weapon> at <defender>." line.  The port reads the verbose /
    blind gates through the hero's vision (the module's no-vision-
    gating rule: C's mon_visible reads the could-see matrix; the
    port's can_see over the hero's IN_SIGHT array stands in).
    SKIP: mhitm.c 1290-1291 -- needs weapon-group -- the "one of" quan>1 arm (the port has no stack counts)
    SKIP: mhitm.c 1288 -- needs artifact -- the is_art(otemp, ART_SNICKERSNEE) exclusion (no artifacts)
    """
    if is_blind(world.hero) or not can_see(world, magr.pos):
        return
    from .weapon import is_pole  # local import: weapon imports nothing cyclic

    bash = is_pole(mwep) and dist2(magr.pos, mdef.pos) <= 2
    verb = "thuds" if bash else "swings"
    events.append(
        MessageEvent(
            f"{_monnam(magr)} {verb} {_mhis(magr)} {mwep.name} at " f"{_mon_nam(mdef)}."
        )
    )


# ------------------------------------------------------------
# gazemm (C: mhitm.c 736-803) -- the gaze attack
# ------------------------------------------------------------


def _gazemm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    events: List[Event],
    rng,
) -> Generator[List[Event], List[Event], int]:
    """C: gazemm (736-803) -- the gaze (the pyrolisk's fire gaze,
    Baalzebub's stun gaze; Wave 64's live subset).

    C's order: the seemimic head (746-747, Wave 259) + the
    ``mundetected`` clear (750), the gv.vis "X gazes at
    <defender>..." line (752-758; C's canspotmon(mdef) arm reduces
    to the mon_nam -- the "something" arm is the un-spotted shape
    the port's can_see stand-in does not model), the gate (760-766:
    ``magr.mcan || !mdef->mcansee || !magr->mcansee || (magr->minvis
    && !perceives(mdef->data)) || mdef->msleeping`` -- C's archon arm
    (761) is the named skip: no archon row) -> "but nothing happens."
    + M_ATTK_MISS, else the mdamagem tail (802; C's medusa mon_reflects
    ladder 768-790 and archon arm 791-797 are named skips -- the module
    docstring).

    The port's ``is_blind`` reads each monster's own blind counter
    (the port's per-actor blindness; C's ``mcansee`` is the same
    state per monster)."""
    # C 746-747: a disguised defender is un-mimicked by the gaze
    # (C's own comment: already done in pre_mm_attack and shouldn't be
    # needed here -- kept verbatim, Wave 259)
    if (
        mdef.mdata is not None
        and mdef.mdata.mlet == S_MIMIC
        and mdef.m_ap_type != int(MapAppearance.M_AP_NOTHING)
    ):
        from .monmove import seemimic  # local import: monmove imports mhitm lazily

        seemimic(world, mdef)
    # C 750: the mundetected clear -- a StatusEvent intent, flushed now
    # so the early M_ATTK_MISS gate below cannot drop it
    events.append(StatusEvent(target=mdef.id, effect="reveal"))
    yield from _apply_now(events)
    vis = _gv_vis(world, magr, mdef)
    if vis:
        events.append(MessageEvent(f"{_monnam(magr)} gazes at {_mon_nam(mdef)}..."))
    if (
        magr.mcan
        or is_blind(mdef)
        or is_blind(magr)
        or (magr.minvis and mdef.mdata is not None and not perceives(mdef.mdata))
        or _helpless(mdef)
    ):
        # C 760-763's gate (the archon arm is the named skip)
        if vis:
            events.append(MessageEvent("but nothing happens."))
        yield from _apply_now(events)
        return M_ATTK_MISS
    result, _skipdrin = yield from _mdamagem(
        world, magr, mdef, mattk, None, 0, rng, events
    )
    return result


# ------------------------------------------------------------
# gulpmm (C: mhitm.c 849-967) -- the engulf attempt (live subset)
# ------------------------------------------------------------


def _engulfing_u_mhero(world: World, magr: Monster) -> bool:
    """C: engulfing_u(magr) (monst.h 261: ``u.uswallow && (u.ustuck ==
    (magr))``) -- is ``magr`` the engulfer that holds the hero right
    now?  C's mattackm AT_ENGL arm (525-527) refuses a second engulf
    attempt through it.  Wave 251: LIVE (the swallow state landed in
    Wave 250)."""
    from .types import you  # local import: mhitm keeps types out of its header

    hero = world.hero
    if not you(hero).uswallow:
        return False
    return you(hero).ustuck == magr.id


def _engulf_target(world: World, magr: Monster, mdef: Monster) -> bool:
    """C: engulf_target (807-845): may the aggressor swallow the
    defender?  The live subset: the size gate (813-817: a huge
    defender, or a defender bigger than the non-whirly aggressor),
    the ``mtrapped`` gate (820 -- the port's ``stuck`` stand-in,
    mhitu ``mtrapped_in_pit``'s precedent) and the two terrain gates
    (828-842: the defender's and the aggressor's squares must be
    passable -- obstructed / closed door / tree).
    SKIP: mhitm.c 828 -- needs ironbars -- C's IRONBARS arm of the defender-square gate (dead: no generator makes iron bars)
    SKIP: mhitm.c 839 -- needs ironbars -- C's IRONBARS arm of the aggressor-square gate (dead, same reason)
    The uatk / udef youmonst arms (C 811 / 828-842) are LIVE as of
    Wave 250 (the hero is the defender of ``gulpmu``'s engulf and the
    aggressor of ``gulpum``'s): ``magr.is_hero`` / ``mdef.is_hero``
    pick C's ``Passes_walls`` (the hero's polymorph flag) over the
    row's ``passes_walls``; the ``u.ux / u.uy`` reads are the hero's
    ``pos``.  C's ``passes_walls(mdef->data)`` read reduces to the
    port's ``mondata.passes_walls``.
    """
    pd = mdef.mdata
    pa = magr.mdata
    if pd is None or pa is None:
        return False
    # C 815-817: the size gate
    if pd.msize >= MZ_HUGE or (pa.msize < pd.msize and not is_whirly(pa)):
        return False
    # C 820: the trapped gate (the port's stuck stand-in)
    if magr.stuck or mdef.stuck:
        return False
    # C 828-835: the defender's square must be enterable (C's udef arm
    # reads the hero's Passes_walls -- the port's is_polymorphed stand-in)
    if not passes_walls(pd) and _inhospitable(world, mdef.pos, pa):
        return False
    # C 836-842: the aggressor's square must be enterable too
    if not passes_walls(pa) and _inhospitable(world, magr.pos, pd):
        return False
    return True


def _inhospitable(world: World, pos: Pos, other: PerMonst) -> bool:
    """C's IS_OBSTRUCTED || closed_door || IS_TREE arm of
    engulf_target (the IRONBARS arm is dead -- no generator makes
    iron bars, mthrowu.py §5.10).  ``other`` rides only for C's
    whirly-specific IRONBARS reads, which are dead."""
    if not world.map.in_bounds(pos):
        return True
    typ = world.map.tile_at(pos).typ
    return is_obstructed(typ) or closed_door(world, pos) or typ == TerrainType.TREE


def _gulpmm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    rng,
    events: List[Event],
) -> Generator[List[Event], List[Event], int]:
    """C: gulpmm (849-967) -- the live subset (the module docstring
    names the dead arms): the engulf_target gate (858-859), the
    gv.vis "X swallows / encloses / engulfs it." line (861-867),
    C 909-911's mswallower window around the mdamagem (912) -- the
    CONTAINMENT of a swallowed AT_BOOM defender's blast rides
    ``World.suppress_boom`` (the port's death hook fires BEFORE the
    caller's ``corpse_chance``, the uhitm._engulf_mhitm precedent) --
    and the BOTH-ALIVE restore shape (951-964).
    NAMED DIVERGENCE (Wave 257): C's position swap (894-907) is
    display bookkeeping only (C's own comment: "needed to keep the
    display correct"); the port has no display grid, so the two
    monsters never actually share a square here.
    SKIP: mhitm.c 916-950 -- needs mintrap -- the defender-/aggressor-death fixups (goodpos / minliquid / mintrap -- with no swap there is nothing to fix; the module docstring's row)
    The module docstring's rows carry the rest: the vampirshifter arm
    (875-890).  The snuff loop (868-871, PLAN-LIGHT phase E2) is LIVE:
    a non-flaming aggressor snuffs the defender's pack through
    ``apply.snuff_lit`` (``flaming(magr->data)`` is the gate)."""
    if not _engulf_target(world, magr, mdef):
        yield from _apply_now(events)
        return M_ATTK_MISS
    vis = _gv_vis(world, magr, mdef)
    if vis:
        # C 862-866: digests / enfolds pick the verb
        pa = magr.mdata
        verb = "swallows"
        if pa is not None:
            if digests(pa):
                verb = "swallows"
            elif enfolds(pa):
                verb = "encloses"
            else:
                verb = "engulfs"
        events.append(MessageEvent(f"{_monnam(magr)} {verb} {_mon_nam(mdef)}."))
    # C 868-871: the snuff loop (PLAN-LIGHT phase E2) -- a flaming
    # swallower does not snuff; otherwise every lit object in the
    # swallowed monster's pack snuffs through apply.snuff_lit.  The
    # loop walks a snapshot of the pack: snuffing never removes the
    # item, but a later end_burn read must see the pack as it was
    # (C's chain walk is likewise read-then-advance).
    if magr.mdata is not None and not flaming(magr.mdata):
        from .apply import snuff_lit as _snuff_lit

        for _obj in list(mdef.inventory):
            _ev, _snuffed = _snuff_lit(world, _obj)
            if _snuffed:
                events += _ev
    # C 875-890: the vampirshifter arm -- named skip (no polymorph)
    # C 894-907: the position swap -- NAMED DIVERGENCE (display
    # bookkeeping only; no display grid, the docstring's row)
    # C 909-911: gm.mswallower = magr ("corpse_chance() wants this")
    # -- LIVE: the port's death hook fires BEFORE the caller's
    # corpse_chance, so a CONTAINED blast (a spore dying inside the
    # engulfer) rides World.suppress_boom around the forced kill (the
    # uhitm._engulf_mhitm precedent) and the hook reads + clears it;
    # both are reset unconditionally so neither can linger past the
    # window.
    world.mswallower = magr.id
    world.suppress_boom = True
    try:
        status, _skipdrin = yield from _mdamagem(
            world, magr, mdef, mattk, None, 0, rng, events
        )
    finally:
        world.mswallower = None  # C 911: gm.mswallower = 0
        world.suppress_boom = False
    if status & (M_ATTK_AGR_DIED | M_ATTK_DEF_DIED):
        # C 915-950: both-died / defender-died / aggressor-died --
        # the fixups are the swap's; named skips (the docstring)
        yield from _apply_now(events)
        return status
    # C 951-964: both alive -- the regurgitation line (C's cansee is
    # the port's gv.vis stand-in); the monsters never moved
    if vis:
        pa = magr.mdata
        verb = "regurgitated"
        if pa is not None:
            if digests(pa):
                verb = "regurgitated"
            elif enfolds(pa):
                verb = "released"
            else:
                verb = "expelled"
        events.append(MessageEvent(f"{_monnam(mdef)} is {verb}!"))
    yield from _apply_now(events)
    return status


# ------------------------------------------------------------
# mattackm (C: mhitm.c 293-592) -- the main loop
# ------------------------------------------------------------


def mattackm(
    world: World, magr: Monster, mdef: Monster, rng
) -> Generator[List[Event], List[Event], int]:
    """C: mattackm (293-592) -- a monster attacks another monster.

    An EFFECT-YIELDING PRODUCER (the mhitm generator protocol): it
    yields intent batches, the driver (``core.rules.run_effects``)
    applies each through ``process_events`` before the loop resumes,
    and the RETURN value (``StopIteration.value``) is C's result bits
    (M_ATTK_HIT / M_ATTK_MISS / the death bits).  ``run_effects`` hands
    the caller ``(result, events)`` -- the historical call shape; the
    caller reads the live state after the drive.

    The live subset (the named skips are in the module docstring):
    the null / helpless / grid-bug heads, the find_mac + m_lev
    differential with the confused / helpless +4 wake, the
    ``mundetected`` clear, the elf-vs-orc bonus, gv.vis, the NATTK
    loop with ``getmattk``, the melee arms (AT_WEAP through hitval,
    the pit-kick and distmin gates, the cockatrice-physical skip,
    ``dieroll = rnd(20 + i)``, the hitval add-then-subtract),
    AT_HUGS (the two-prior-hits gate), AT_EXPL (the explmm shape),
    the passivemm tail, the death early exits and the ``struck``
    final return.
    SKIP: mhitm.c 583-584 -- needs offmap -- the mon_offmap early exit (mstate MON_OFF_MAP_BITS; the port has no offmap monster state)
    SKIP: mhitm.c 298-302 -- needs conflict -- C's resist_conflict / u.ustuck / engulfing_u heads of fightm (the caller the port folds into monmove; the module docstring's fightm row)
    SKIP: mhitm.c 132-160 -- needs bhitpos -- fightm's return-attack / movement bookkeeping (the confused-monster brawl caller is unported -- the module docstring's row)
    SKIP: mhitm.c 399-403 -- needs thrwmm -- the ranged arm's death re-reads (the deferred thrwmm means no ranged strike can happen to re-read; see the mthrowu.c 968-1012 row)
    The ``bhitpos`` target square (C's gb.bhitpos -- the long-worm
    tail case) is dead: no worms in the subset, the target is always
    the defender's own square."""
    events: List[Event] = []
    if magr is None or mdef is None:
        return M_ATTK_MISS  # C 308: mike@genat
    if _helpless(magr):
        return M_ATTK_MISS  # C 310
    pa = magr.mdata
    pd = mdef.mdata
    if pa is None or pd is None:
        return M_ATTK_MISS
    # C 316: grid bugs cannot attack at an angle
    if (
        pa.pmidx == PM_GRID_BUG
        and magr.pos[0] != mdef.pos[0]
        and magr.pos[1] != mdef.pos[1]
    ):
        return M_ATTK_MISS
    # C 321: the armour-class differential
    from .worn import find_mac  # local import: worn imports nothing cyclic

    tmp = find_mac(world, mdef) + magr.m_lev
    if mdef.confused or _helpless(mdef):
        tmp += 4  # C 322-325: the confused / helpless bonus + wake
        events.append(StatusEvent(target=mdef.id, effect="wake"))
    # C 327-351: the mundetected reveal (the message arms are named
    # skips; the state clear is an intent)
    if mdef.mundetected:
        events.append(StatusEvent(target=mdef.id, effect="reveal"))
    if events:
        # the head's writes are intents: the driver applies them before
        # the loop's first decision reads the world (C's order)
        yield from _apply_now(events)
    # C 354: elves hate orcs
    if is_elf(pa) and is_orc(pd):
        tmp += 1
    # C 358-359: the visibility of the action (gv.vis)
    # C 366: magr->mlstmv = svm.moves -- named skip (no move counter)
    # C 372: gs.skipdrin = FALSE -- the mind-flayer verbosity control.
    # C keeps it in the global game state (gs); the port carries it on
    # the per-attack scratch (the adarms HitmonData.skipdrin field --
    # one home per C variable, ARCHITECTURE.md item 9).  C's arms SET
    # it (uhitm.c 3194 / 3228 / 3283) and the loop gate at 387-388
    # reads it; C's per-attack reset (1024-1030 initialises the scratch
    # fresh) is the port's ``skipdrin = False`` below.
    struck = False
    res = [M_ATTK_MISS] * NATTK
    skipdrin = False
    for i in range(NATTK):
        # C 379-381: the target might no longer be there
        if i > 0 and (
            world.monster_at(mdef.pos) is not mdef or not magr.alive or not mdef.alive
        ):
            continue
        mattk = getmattk(pa, i, res)
        # C 387-388: the skipdrin verbosity control -- once a mind
        # flayer's DRIN attack has been deflected (a headless target),
        # the remaining tentacle-for-DRIN slots are skipped (the line
        # would repeat; the flayer would look stupid)
        if skipdrin and mattk.aatyp == AT_TENT and mattk.adtyp == AD_DRIN:
            continue
        skipdrin = False  # C 372's per-attack reset (the arms may set it)
        mwep: Optional["Item"] = None
        attk = True
        res[i] = M_ATTK_MISS
        aatyp = mattk.aatyp
        if aatyp == AT_WEAP:
            # C 394-405: the ranged arm -- thrwmm (the monster-target
            # throw) is unported; the distmin gate means an armed
            # monster at range simply does not attack here (the
            # named skip).
            if distmin(magr.pos, mdef.pos) > 1:
                continue
            # C 406-411: the wield arm -- a monster without a wielded
            # weapon (or still pending a selection) spends this attack
            # slot wielding one; a NONZERO mon_wield_item return means
            # the wield consumed the attack (C's `return M_ATTK_MISS`).
            # The decision is pure (``decide_wield``); the two writes
            # ride a WieldEvent the driver applies before the read.
            from . import weapon as weapon_mod  # local import
            from .mthrowu import decide_wield, mon_wielded  # local

            if (
                magr.weapon_check == weapon_mod.NEED_WEAPON
                or mon_wielded(world, magr) is None
            ):
                obj, after_check, spent = decide_wield(
                    world, magr, weapon_mod.NEED_HTH_WEAPON
                )
                events.append(
                    WieldEvent(
                        target=magr.id,
                        item_id=obj.id if obj is not None else None,
                        weapon_check=after_check,
                    )
                )
                yield from _apply_now(events)
                if spent:
                    return M_ATTK_MISS
            mwep = mon_wielded(world, magr)
            if mwep is not None and _gv_vis(world, magr, mdef):
                _mswingsm(world, magr, mdef, mwep, events)
            if mwep is not None:
                tmp += _hitval(mwep, pd)
            # C 417-419: FALLTHROUGH into the melee arms
            res[i], skipdrin = yield from _melee_arm(
                world, magr, mdef, mattk, mwep, tmp, i, rng, events, skipdrin
            )
        elif aatyp in (AT_CLAW, AT_KICK, AT_BITE, AT_STNG, AT_TUCH, AT_BUTT, AT_TENT):
            res[i], skipdrin = yield from _melee_arm(
                world, magr, mdef, mattk, mwep, tmp, i, rng, events, skipdrin
            )
        elif aatyp == AT_HUGS:
            # C 476-490: automatic if the previous two attacks hit
            strike = i >= 2 and res[i - 1] == M_ATTK_HIT and res[i - 2] == M_ATTK_HIT
            if strike:
                res[i], skipdrin = yield from _hitmm(
                    world, magr, mdef, mattk, None, 0, rng, events, skipdrin
                )
        elif aatyp == AT_EXPL:
            # C 498-509: the exploder detonates at melee only
            if distmin(magr.pos, mdef.pos) > 1:
                continue
            res[i] = yield from _explmm(world, magr, mdef, mattk, events, rng)
            if res[i] == M_ATTK_MISS:
                attk = False
        elif aatyp == AT_GAZE:
            # C 492-496: the gaze (Wave 64: gazemm's live subset)
            res[i] = yield from _gazemm(world, magr, mdef, mattk, events, rng)
        elif aatyp == AT_ENGL:
            # C 510-536: the engulf attempt (Wave 64: the live subset
            # -- the shade arm stays dead; the engulfing_u arm landed
            # in Wave 251; the u.usteed arm landed in Wave 280)
            # C 518-521: a steed is never engulfed -- strike = 0, NO
            # to-hit draw (the distance gate does not run either)
            if you(world.hero).usteed is not None and mdef.id == you(world.hero).usteed:
                continue
            # C 522-524: the D distance gate
            if distmin(magr.pos, mdef.pos) > 1:
                continue
            # C 525-527: an engulfer already holding the hero does NOT
            # attempt another engulf -- strike = 0, NO to-hit draw
            # (Wave 251: LIVE; engulfing_u reads the hero's swallow
            # state against the ATTACKER).
            if _engulfing_u_mhero(world, magr):
                pass
            # C 528-535: the to-hit + the grab gate + gulpmm
            elif tmp > _rnd(rng, 20 + i):
                if failed_grab(magr, mdef, mattk):
                    pass  # C 530: the purple worm can't swallow the unsolid
                else:
                    res[i] = yield from _gulpmm(world, magr, mdef, mattk, rng, events)
            else:
                _missmm(world, magr, mdef, mattk, events)
        elif aatyp in (AT_BREA, AT_SPIT):
            # C 538-564: the ranged arms (Wave 64: the breath half
            # lives through the monster-target breamm; Wave 66: the
            # spit half lives through the monster-target spitmm).
            # PLAN-MHITM-PURE.md phase 4: both producers are
            # EFFECT-YIELDING GENERATORS now, so the delegation is a
            # ``yield from`` -- the driver applies their batches at the
            # yield point (the death re-reads below see the applied
            # world).  The pending scratch batch is flushed FIRST so
            # the stream order is the old append order.
            if distmin(magr.pos, mdef.pos) <= 1:
                # C 560-563: ranged attacks are not allowed at point
                # blank range -- no attack this slot
                attk = False
            elif aatyp == AT_BREA:
                from .mthrowu import M_ATTK_MISS as _MT_MISS  # local import
                from .mthrowu import breamm  # local import

                yield from _apply_now(events)
                mmtmp = yield from breamm(world, magr, mattk, rng, mtarg=mdef)
                # C 552-559: we don't really know if we hit or not;
                # pretend we did.  The port's breamm returns the same
                # two constants, so the death re-reads are direct.
                strike = mmtmp != _MT_MISS
                if strike:
                    res[i] |= M_ATTK_HIT
                if not mdef.alive:
                    res[i] = M_ATTK_DEF_DIED
                if not magr.alive:
                    res[i] |= M_ATTK_AGR_DIED
            else:
                # C 550: spitmm(magr, mattk, mdef) -- the monster-
                # target half (Wave 66); the venom's flight stops at
                # the target through ohitmon (mthrowu.py) and the
                # whole flight is a generator (`yield from`).
                from .mthrowu import spitmm  # local import

                yield from _apply_now(events)
                yield from spitmm(world, magr, mattk, rng, mtarg=mdef)
                # C 552-559: we don't really know if we hit or not;
                # pretend we did.  The death re-reads are direct --
                # the same shape as the breamm arm above.
                res[i] |= M_ATTK_HIT
                if not mdef.alive:
                    res[i] = M_ATTK_DEF_DIED
                if not magr.alive:
                    res[i] |= M_ATTK_AGR_DIED
        else:
            # C 566-569: no attack
            attk = False
        # (the damage / death events were collected by the driver at the
        # yield points -- the old module-level collector is gone)
        # C 572-575: the passive counterattack
        if attk and not (res[i] & M_ATTK_AGR_DIED) and distmin(magr.pos, mdef.pos) <= 1:
            res[i] = yield from _passivemm(
                world, magr, mdef, bool(res[i] & M_ATTK_HIT), res[i], mwep, rng, events
            )
        # C 577-586: the death / offmap early exits (the scratch batch
        # -- any pending line of this slot -- rides before the return)
        if res[i] & M_ATTK_DEF_DIED:
            yield from _apply_now(events)
            return res[i]
        if res[i] & M_ATTK_AGR_DIED:
            yield from _apply_now(events)
            return res[i]
        if (res[i] & M_ATTK_AGR_DONE) or _helpless(magr):
            yield from _apply_now(events)
            return res[i]
        if not mdef.alive:
            yield from _apply_now(events)
            return res[i]
        if res[i] & M_ATTK_HIT:
            struck = True
    yield from _apply_now(events)
    return M_ATTK_HIT if struck else M_ATTK_MISS


def _melee_arm(
    world: World,
    magr: Monster,
    mdef: Monster,
    mattk: Attack,
    mwep: Optional["Item"],
    tmp: int,
    i: int,
    rng,
    events: List[Event],
    skipdrin: bool = False,
) -> Generator[List[Event], List[Event], "tuple[int, bool]"]:
    """C 419-474: the melee arms (AT_CLAW / KICK / BITE / STNG /
    TUCH / BUTT / TENT, and the AT_WEAP fall-through) -- the pit-kick
    and distmin gates, the cockatrice-physical skip, the dieroll, the
    hitval add-then-subtract, the hitmm / missmm dispatch.  Returns
    ``(result, skipdrin)`` -- C's ``gs.skipdrin`` rides back to the
    mattackm loop (Wave 245; the DRIN arm sets it, C 3194 / 3228 /
    3283).  C's ``gs`` is a global; the port threads the flag
    explicitly (no global state, ARCHITECTURE.md item 9).
    SKIP: mhitm.c 438 -- needs conflict -- C's ``!Conflict`` disjunct of the cockatrice-physical gate (the port has no conflict state -- the confused disjunct is ported)
    SKIP: mhitm.c 452-456 -- needs grab-unsolid -- the unsolid && failed_grab strike gate (the module docstring's row; dead in the demo subset)
    """
    if mattk.aatyp == AT_KICK and mtrapped_in_pit(magr):
        # C 426-427: continue (no attack this slot)
        yield from _apply_now(events)
        return M_ATTK_MISS, skipdrin
    # C 429-431: the nymph-teleported-away gate
    if distmin(magr.pos, mdef.pos) > 1:
        yield from _apply_now(events)
        return M_ATTK_MISS, skipdrin
    # C 436-440: the cockatrice-physical skip (a monster with a
    # weapon will not attack a petrifying defender physically)
    pd = mdef.mdata
    if (
        not magr.confused
        and mwep is not None
        and mattk.aatyp != AT_WEAP
        and pd is not None
        and touch_petrifies(pd)
    ):
        yield from _apply_now(events)
        return M_ATTK_MISS, skipdrin
    dieroll = _rnd(rng, 20 + i)  # C 441
    strike = tmp > dieroll
    if mwep is not None:
        # C 444-445: the hitval subtract (the add happened in the
        # AT_WEAP arm; the non-weapon arms never added it -- C's
        # `if (mwep) tmp -= hitval(...)` runs for every melee arm,
        # so the subtract is only balanced when the weapon was
        # wielded through the AT_WEAP fall-through)
        tmp -= _hitval(mwep, pd) if pd is not None else 0
    if strike:
        result, skipdrin = yield from _hitmm(
            world, magr, mdef, mattk, mwep, dieroll, rng, events, skipdrin
        )
        return result, skipdrin
    _missmm(world, magr, mdef, mattk, events)
    yield from _apply_now(events)
    return M_ATTK_MISS, skipdrin


def _hitval(mwep: "Item", pm: PerMonst) -> int:
    """C: hitval(mwep, mdef) -- the weapon's to-hit bonus against the
    defender's type (the port's weapon.hitval; the in_pool map query
    is dead -- no pools)."""
    from .weapon import hitval  # local import

    return hitval(mwep, pm)


__all__ = [
    "mattackm",
    "mdisplacem",
    "failed_grab",
]
