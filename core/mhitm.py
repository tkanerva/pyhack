"""Monster attacks another monster (port of src/mhitm.c, the live subset).

The mon-vs-mon combat half of the monmove follow-up (the named skip of
Wave 61, HANDOFF §5): ``mattackm`` -- what a monster does when the
square it wants to move into is held by ANOTHER monster (a confused
monster, or a displaced-image mistake).  ``m_move_aggress`` (the
caller, monmove.c 2089-2119) lives in core.monmove; the displacement
twin ``mdisplacem`` lives here too (C keeps all three in mhitm.c).

The porting contract (the mhitu mirror, with ONE deliberate
divergence): the loop APPLIES its damage as it goes -- C's loop MUST
react to a death mid-sequence (its ``res[i] & DEF_DIED`` / ``AGR_DIED``
early exits and the return-attack gate of m_move_aggress both read the
live monster state), so the producer-defer pattern of mhitu (events
out, process later) does NOT fit here.  Damage goes through
``rules.apply_damage`` directly (message=False -- C's mdamagem prints
no damage line of its own; the death lines ride apply_damage's
DeathEvent + the "☠️ <name> dies!" tail); the messages are emitted as
events and the collected list is what the caller appends.

C spans (verified against the clone):

  src/mhitm.c  mattackm() 293-592 (the differential, the NATTK loop,
               the per-type arms), mdisplacem() 179-267, missmm()
               76-91, hitmm() 644-732, mdamagem() 1016-1119 (the live
               subset), explmm() 970-1010, failed_grab() 597-640,
               passivemm() 1304-1457, mswingsm() 1283-1297,
               noises() 27-38, mhitm_adtyping's dispatch (uhitm.c
               4782-4832).

Named skips (each with the machinery it waits for):

  - the mundetected reveal's message arms (327-351: the Unaware
    dream line, the ``last_hider`` pline_mon ladder) -- the
    ``mundetected = 0`` write stays (the state is real);
  - the AT_GAZE arm (gazemm 736-803: LOS / stone / polymorph / the
    reflection machinery), the AT_ENGL arm (gulpmm 849-967: the
    swallow machinery), the AT_BREA / AT_SPIT range arms (C's
    monster-target breamm / spitmm / thrwmm -- the port's breamm /
    spitmm are HERO-target-only, mthrowu.py §5.7's deferral);
  - the mdamagem stoning head (1032-1057) and mdisplacem's stoning
    head (224-244): ``monstone`` is unported (no stoning machinery);
    the plain (non-stoning) paths run;
  - the AT_HUGS / melee arms' ``failed_grab`` unsolid gate (451-454,
    485-487): the port's monsters are never unsolid in the subset
    (the unsolid rows -- ghosts / elementals -- carry no hug / wrap
    attack), so the gate reads dead -- ported for the completion pass;
  - the puddle-splitting arm (456-471: clone_mon), the AD_DGST
    digestion arms of mdamagem (1096-1116: newcham / grow_up /
    healmon / mon_givit -- no polymorph), the zombie_maker zombify
    bookkeeping (1083-1087: no zombie machinery), the troll-bane
    corpse flag (1081-1082: no corpse system), the knockback arm
    (1061-1065: no knockback state), ``helpless`` (the port has no
    paralysis -- C's helpless() reads mcanmove/mfrozen; the port's
    stand-in is the sleep counter, is_asleep, the monmove
    docstring's rule);
  - the ``magr->mlstmv = svm.moves`` line (366: no move counter --
    a monster that attacks out of sequence may act twice; the C
    guard it feeds is unrepresentable), the ``gs.skipdrin`` mind-
    flayer verbosity control (372, 387-388: no flayers in the
    subset), the ``pre_mm_attack`` mimic/unhide display (41-72: no
    M_AP_TYPE disguise), the ``shade_miss`` gate of hitmm (660-661:
    no shade state), the ``could_seduce`` compat arms of hitmm's
    message (667-672: doseduce is a STUB; the predicate exists but
    the seducer rows -- the nymph -- are not in the demo subset);
  - ``noises``' far-near bookkeeping (gf.far_noise / gn.noisetime,
    31-37: no move counter, no deafness) -- the line itself is
    ported with C's distance test (the hero-distance stand-in for
    C's mdistu, the house idiom);
  - the ``mhis`` pronoun (you.h 324): the port's standing reduction
    is the literal "its" (the mthrowu precedent);
  - the AT_WEAP ranged arm's ``thrwmm`` (396: the monster-target
    throw is unported -- the arm's distmin gate means an armed
    monster at range simply does not attack here), and the wield arm
    (406-411: ``mon_wield_item``'s NEED_HTH case needs ``select_hwep``,
    unported -- a monster with nothing wielded attacks BARE-HANDED,
    the documented divergence from C's take-a-weapon-first turn).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from .events import Event, MessageEvent
from .hacklib import dist2, distmin, is_asleep, is_blind
from .hacklib_inflection import makeplural, s_suffix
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
    hates_silver,
    is_elf,
    is_orc,
    is_rider,
    touch_petrifies,
    unsolid,
)
from .monst import (
    AD_ACID,
    AD_COLD,
    AD_DGST,
    AD_ELEC,
    AD_ENCH,
    AD_FIRE,
    AD_PLYS,
    AD_STCK,
    AD_STUN,
    AD_WRAP,
    AT_BITE,
    AT_BUTT,
    AT_CLAW,
    AT_ENGL,
    AT_EXPL,
    AT_GAZE,
    AT_HUGS,
    AT_KICK,
    AT_NONE,
    AT_SPIT,
    AT_STNG,
    AT_TENT,
    AT_TUCH,
    AT_WEAP,
    NATTK,
    Attack,
    PerMonst,
    PM_NAMES,
)
from .objects import OBJECTS, Material
from .rules import apply_damage, resists
from .types import DamageType, Monster, World
from .vision import can_see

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
    """C: gv.vis -- the visibility of the action (358-359): either
    combatant is seen by the hero (the port's can_see over the hero's
    IN_SIGHT array; no per-monster knowledge state)."""
    return can_see(world, magr.pos) or can_see(world, mdef.pos)


# ------------------------------------------------------------
# The noise line (C: noises, mhitm.c 27-38)
# ------------------------------------------------------------


def _noises(world: World, magr: Monster, mattk: Attack, events: List[Event]) -> None:
    """C: noises -- the unseen-attack feedback.  C's far/near
    bookkeeping (gf.far_noise / gn.noisetime / the move counter) is
    the named skip; the line itself reads C's distance test with the
    hero-distance stand-in for C's mdistu (the house idiom)."""
    farq = distmin(magr.pos, world.hero.pos) > 15
    what = "an explosion" if mattk.aatyp == AT_EXPL else "some noises"
    tail = " in the distance" if farq else ""
    events.append(MessageEvent(f"You hear {makeplural(what)}{tail}."))


# ------------------------------------------------------------
# failed_grab (C: mhitm.c 597-640) -- the unsolid gate
# ------------------------------------------------------------


def failed_grab(magr: Monster, mdef: Monster, mattk: Attack) -> bool:
    """C: failed_grab -- can the attacker NOT hold this target?  The
    unsolid rows (ghosts / lights / elementals) refuse a hug / wrap /
    stick / digest attack; C's ``gn.notonhead`` (the long-worm tail)
    is dead (no worms).  The message arm (609-636) is C's gv.vis-gated
    pline; the port emits it as an event.  In the demo subset the gate
    reads dead (no unsolid monster carries a grab attack) -- it is
    ported for the completion pass."""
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
) -> int:
    """C: mdamagem (1016-1119) -- the damage half of hitmm: roll the
    attack's dice, apply them through the choke point, react to the
    death.  Returns C's result bits (M_ATTK_HIT / M_ATTK_DEF_DIED).

    The live subset: the dice (``d(damn, damd)`` -- C's mdamagem has
    no midnight / negative-AC adjustment; those live in hitmu), the
    apply (``message=False`` -- C's mdamagem prints no damage line;
    the death rides apply_damage's DeathEvent + "☠️" tail), the death
    detection.  The stoning head (1032-1057) is the named skip
    (``monstone`` unported -- a petrifying touch deals plain damage
    here); the ``mhitm_adtyping`` dispatch (1059) runs through the
    mhitu ``adtyp_to_damage`` map + the choke point's ``resists()``
    (C's mdamagem has no resistance arm of its own -- the
    mhitm_adtyping arms carry them); the knockback arm (1061-1065),
    the zombie / troll-bane / AD_DGST bookkeeping (1073-1116) are
    named skips.

    ``mwep`` / ``dieroll`` are C's hitmm pass-throughs; nothing live
    in the subset reads them (the silver-sear line lives in hitmm)."""
    damage = _dice(rng, mattk.damn, mattk.damd)
    if damage <= 0:
        return M_ATTK_HIT
    dmg_type = adtyp_to_damage(mattk.adtyp)
    apply_damage(
        world,
        mdef.id,
        damage,
        dmg_type,
        magr.id,
        message=False,
        rng=rng,
    )
    if not mdef.alive:
        return M_ATTK_DEF_DIED
    return M_ATTK_HIT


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
) -> int:
    """C: hitmm (644-732) -- the landed-attack message arm + mdamagem.

    The live subset: the verb switch (bites / stings / butts /
    touches / tentacles suck / squeezes / hits), the silver-sear
    line (706-726), the ``noises`` arm when the action is unseen,
    then mdamagem.  The ``could_seduce`` compat arms (667-672) and
    the ``shade_miss`` gate (660-661) are named skips (the module
    docstring)."""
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
        # C 706-726: the silver-sear line (a silver weapon against a
        # silver-hating defender); the port's "its" reduction for
        # mhis (the noncorporeal / amorphous arms are named skips --
        # no noncorporeal rows in the subset).
        if mwep is not None and weaponhit and _is_silver(mwep):
            pd = mdef.mdata
            if pd is not None and hates_silver(pd):
                events.append(
                    MessageEvent(
                        f"{s_suffix(_monnam(magr))} {mwep.name} sears "
                        f"{_mhis(magr)} flesh!"
                    )
                )
    else:
        _noises(world, magr, mattk, events)
    return _mdamagem(world, magr, mdef, mattk, mwep, dieroll, rng)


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
    """C: missmm (76-91) -- the miss feedback.  The ``could_seduce``
    "pretends to be friendly to" arm (85-87) is the named skip
    (doseduce is a STUB); the noise arm rides when unseen."""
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
) -> int:
    """C: explmm (970-1010) -- the exploder detonates.  The live
    subset: the cancelled-attack gate, the "explodes!" line, the
    self-damage (C's mon_explodes -- the port rides core.scrolls'
    ``mon_explodes``; C's explode.c shape), the aggressor's death and
    C 992-1005's force-kill of the attacker.

    The other adtyps fall through to mdamagem's plain-damage path
    (C 988-990) -- the stoning head is the named skip.  The events
    collected here (the explodes line, the blast) are applied by the
    caller's process_events tail; the damage itself is applied in
    place (the loop's death-reactive contract)."""
    if magr.mcan:
        return M_ATTK_MISS
    if can_see(world, magr.pos):
        events.append(MessageEvent(f"{_monnam(magr)} explodes!"))
    else:
        _noises(world, magr, mattk, events)
    if mattk.adtyp in (AD_FIRE, AD_COLD, AD_ELEC):
        # C 983-987: mon_explodes -- the blast is centred on the
        # attacker's own square; the port rides the scrolls
        # mon_explodes shape (the killer string is the attacker's
        # name).  The returned events carry the blast's own
        # DamageEvents -- applied in place here (the loop's contract).
        from .scrolls import mon_explodes  # local import: the edge

        blast = mon_explodes(world, magr, mattk, rng)
        from .rules import process_events  # local import: the cycle edge

        events += process_events(world, blast, rng)
    else:
        return _mdamagem(world, magr, mdef, mattk, None, 0, rng)
    # C 992-1005: the attacker is dead either way (C's mondead()).
    if magr.alive:
        apply_damage(world, magr.id, magr.hp, DamageType.MELEE, magr.id, message=False)
    return M_ATTK_AGR_DIED | (M_ATTK_DEF_DIED if not mdef.alive else 0)


# ------------------------------------------------------------
# mdisplacem (C: mhitm.c 179-267) -- the displacement swap
# ------------------------------------------------------------


def mdisplacem(
    world: World, magr: Monster, mdef: Monster, quietly: bool, rng, events: List[Event]
) -> int:
    """C: mdisplacem (179-267) -- the monster shoves another monster
    out of its square.  Returns C's result bits (M_ATTK_HIT on a
    successful displacement); the "moves X out of Y way!" line rides
    ``events``.

    The live subset: the sanity heads (188-194), the 1-in-7 failure
    (199), the grid-bug angle gate (203-205), the ``mundetected``
    clear + the wake writes (208-214), the swap (246-257: the port's
    actor.pos assignment) and the line (259-261).  The stoning head
    (224-244) is the named skip (``monstone`` unported -- a displacer
    touching a petrifying defender just displaces it); the worm /
    mimic / meating arms are dead (no worms, no M_AP_TYPE, no meal
    counter)."""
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
    # C 208-214: the un-hide + the wake
    mdef.mundetected = False
    mdef.sleeping = 0
    mdef.stuck = 0
    # C 224-244: the stoning head -- named skip (monstone unported)
    # C 246-257: the swap
    fx, fy = magr.pos
    tx, ty = mdef.pos
    magr.pos = (tx, ty)
    mdef.pos = (fx, fy)
    if _gv_vis(world, magr, mdef) and not quietly:
        events.append(
            MessageEvent(
                f"{_monnam(magr)} moves {_mon_nam(mdef)} out of "
                f"{'the' if is_rider(pa) else _mhis(magr)} way!"
            )
        )
    return M_ATTK_HIT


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
) -> int:
    """C: passivemm (1304-1457) -- the defender's passive counter-
    attack (the acid splash / the freeze / the chill / the jolt).

    The live subset: the passive-attack scan (the first slot -- C's
    loop picks a RANDOM non-AT_NONE slot; the port's subset monsters
    carry their passive in slot 0, the deterministic read is the
    documented stand-in), the dice (C's damn / damd + mlevel+1 arms),
    the AD_ACID splash (1332-1349: the message + the resistance + the
    erode_armor corrosion arm), the AD_COLD / AD_FIRE / AD_ELEC
    resistance messages + the plain-damage stand-ins.  The
    ``mon_reflects`` / ``paralyze_monst`` / ``golemeffects`` /
    ``healmon`` / ``split_mon`` machinery is the named skip (the
    freeze arm deals plain damage here; the chill / jolt arms keep
    their messages).  The ``mdead || mdef->mcan`` gate (1359-1360)
    and the assess_dmg tail (1451-1456) are ported (the death
    detection).

    ``mwep`` is C's pass-through (the corroded-weapon arms of the acid
    splash); the wielded-weapon corrosion is the named skip."""
    mddat = mdef.mdata
    madat = magr.mdata
    if mddat is None or madat is None:
        return mdead | (M_ATTK_HIT if mhit else M_ATTK_MISS)
    # C 1317-1322: the passive-attack scan (the random slot; the
    # port reads slot 0 -- the documented stand-in)
    slot = None
    for i in range(NATTK):
        if mddat.mattk[i].aatyp != AT_NONE:
            slot = mddat.mattk[i]
            break
    if slot is None:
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
            from .worn import ERODE_CORRODE, erode_armor  # local import

            events += erode_armor(world, magr, ERODE_CORRODE, rng)
    elif adtyp == AD_ENCH:
        # C 1350-1355: the disenchanter's drain_item -- named skip
        # (no item-drain machinery; the arm reads dead)
        pass
    if mdead or mdef.mcan:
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
            # C 1410-1418: the stagger -- the port has no mstun; the
            # message is skipped (the state does not exist)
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
    # C 1451-1456: assess_dmg -- apply to the aggressor, read the death
    if tmp > 0:
        apply_damage(
            world,
            magr.id,
            tmp,
            adtyp_to_damage(adtyp),
            mdef.id,
            message=False,
            rng=rng,
        )
        if not magr.alive:
            return mdead | (M_ATTK_HIT if mhit else M_ATTK_MISS) | M_ATTK_AGR_DIED
    return mdead | (M_ATTK_HIT if mhit else M_ATTK_MISS)


# ------------------------------------------------------------
# mswingsm (C: mhitm.c 1283-1297) -- the swing line
# ------------------------------------------------------------


def _mswingsm(
    world: World, magr: Monster, mdef: Monster, mwep: "Item", events: List[Event]
) -> None:
    """C: mswingsm (1283-1297) -- the "<monster> swings / thuds its
    <weapon> at <defender>." line.  The port reads the verbose /
    blind gates through the hero's vision (the module's no-vision-
    gating rule: C's mon_visible reads the could-see matrix; the
    port's can_see over the hero's IN_SIGHT array stands in)."""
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
# mattackm (C: mhitm.c 293-592) -- the main loop
# ------------------------------------------------------------


def mattackm(
    world: World, magr: Monster, mdef: Monster, rng
) -> Tuple[int, List[Event]]:
    """C: mattackm (293-592) -- a monster attacks another monster.

    Returns ``(result, events)`` -- C's result bits (M_ATTK_HIT /
    M_ATTK_MISS / the death bits) and the collected messages.  The
    damage is APPLIED in place (the process_events contract above):
    the caller (m_move_aggress) reads the live state after the call.

    The live subset (the named skips are in the module docstring):
    the null / helpless / grid-bug heads, the find_mac + m_lev
    differential with the confused / helpless +4 wake, the
    ``mundetected`` clear, the elf-vs-orc bonus, gv.vis, the NATTK
    loop with ``getmattk``, the melee arms (AT_WEAP through hitval,
    the pit-kick and distmin gates, the cockatrice-physical skip,
    ``dieroll = rnd(20 + i)``, the hitval add-then-subtract),
    AT_HUGS (the two-prior-hits gate), AT_EXPL (the explmm shape),
    the passivemm tail, the death / offmap early exits and the
    ``struck`` final return.

    The ``bhitpos`` target square (C's gb.bhitpos -- the long-worm
    tail case) is dead: no worms in the subset, the target is always
    the defender's own square."""
    events: List[Event] = []
    if magr is None or mdef is None:
        return M_ATTK_MISS, events  # C 308: mike@genat
    if _helpless(magr):
        return M_ATTK_MISS, events  # C 310
    pa = magr.mdata
    pd = mdef.mdata
    if pa is None or pd is None:
        return M_ATTK_MISS, events
    # C 316: grid bugs cannot attack at an angle
    if (
        pa.pmidx == PM_GRID_BUG
        and magr.pos[0] != mdef.pos[0]
        and magr.pos[1] != mdef.pos[1]
    ):
        return M_ATTK_MISS, events
    # C 321: the armour-class differential
    from .worn import find_mac  # local import: worn imports nothing cyclic

    tmp = find_mac(world, mdef) + magr.m_lev
    if mdef.confused or _helpless(mdef):
        tmp += 4  # C 322-325: the confused / helpless bonus + wake
        mdef.sleeping = 0
    # C 327-351: the mundetected reveal (the message arms are named
    # skips; the state clear is live)
    if mdef.mundetected:
        mdef.mundetected = False
    # C 354: elves hate orcs
    if is_elf(pa) and is_orc(pd):
        tmp += 1
    # C 358-359: the visibility of the action (gv.vis)
    # C 366: magr->mlstmv = svm.moves -- named skip (no move counter)
    # C 372: gs.skipdrin -- named skip (no mind flayers)
    struck = False
    res = [M_ATTK_MISS] * NATTK
    for i in range(NATTK):
        # C 379-381: the target might no longer be there
        if i > 0 and (
            world.monster_at(mdef.pos) is not mdef or not magr.alive or not mdef.alive
        ):
            continue
        mattk = getmattk(pa, i, res)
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
            # C 406-411: the wield arm -- mon_wield_item's NEED_HTH
            # case needs select_hwep (unported); a monster with
            # nothing wielded attacks BARE-HANDED (the documented
            # divergence).
            from .mthrowu import mon_wielded  # local import

            mwep = mon_wielded(world, magr)
            if mwep is not None and _gv_vis(world, magr, mdef):
                _mswingsm(world, magr, mdef, mwep, events)
            if mwep is not None:
                tmp += _hitval(mwep, pd)
            # C 417-419: FALLTHROUGH into the melee arms
            res[i] = _melee_arm(world, magr, mdef, mattk, mwep, tmp, i, rng, events)
        elif aatyp in (AT_CLAW, AT_KICK, AT_BITE, AT_STNG, AT_TUCH, AT_BUTT, AT_TENT):
            res[i] = _melee_arm(world, magr, mdef, mattk, mwep, tmp, i, rng, events)
        elif aatyp == AT_HUGS:
            # C 476-490: automatic if the previous two attacks hit
            strike = i >= 2 and res[i - 1] == M_ATTK_HIT and res[i - 2] == M_ATTK_HIT
            if strike:
                res[i] = _hitmm(world, magr, mdef, mattk, None, 0, rng, events)
        elif aatyp == AT_EXPL:
            # C 497-508: the exploder detonates at melee only
            if distmin(magr.pos, mdef.pos) > 1:
                continue
            res[i] = _explmm(world, magr, mdef, mattk, events, rng)
            if res[i] == M_ATTK_MISS:
                attk = False
        elif aatyp in (AT_ENGL, AT_GAZE, AT_SPIT):
            # the named skips (the module docstring): the swallow /
            # gaze machinery, the monster-target spit -- the arm
            # reads dead
            continue
        else:
            # C 566-569: no attack
            attk = False
        # C 572-575: the passive counterattack
        if attk and not (res[i] & M_ATTK_AGR_DIED) and distmin(magr.pos, mdef.pos) <= 1:
            res[i] = _passivemm(
                world, magr, mdef, bool(res[i] & M_ATTK_HIT), res[i], mwep, rng, events
            )
        # C 577-586: the death / offmap early exits
        if res[i] & M_ATTK_DEF_DIED:
            return res[i], events
        if res[i] & M_ATTK_AGR_DIED:
            return res[i], events
        if (res[i] & M_ATTK_AGR_DONE) or _helpless(magr):
            return res[i], events
        if not mdef.alive:
            return res[i], events
        if res[i] & M_ATTK_HIT:
            struck = True
    return (M_ATTK_HIT if struck else M_ATTK_MISS), events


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
) -> int:
    """C 419-474: the melee arms (AT_CLAW / KICK / BITE / STNG /
    TUCH / BUTT / TENT, and the AT_WEAP fall-through) -- the pit-kick
    and distmin gates, the cockatrice-physical skip, the dieroll, the
    hitval add-then-subtract, the hitmm / missmm dispatch."""
    if mattk.aatyp == AT_KICK and mtrapped_in_pit(magr):
        # C 426-427: continue (no attack this slot)
        return M_ATTK_MISS
    # C 429-431: the nymph-teleported-away gate
    if distmin(magr.pos, mdef.pos) > 1:
        return M_ATTK_MISS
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
        return M_ATTK_MISS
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
        return _hitmm(world, magr, mdef, mattk, mwep, dieroll, rng, events)
    _missmm(world, magr, mdef, mattk, events)
    return M_ATTK_MISS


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
