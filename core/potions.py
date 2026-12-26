"""Potion system: quaff() applies the potion's effect and returns events.

Ported from the old potion.py.  Simplifications (documented in
ARCHITECTURE.md): effects are keyed by an explicit PotionType, and the
broken blessed/cursed inversion logic from the old PotionActor (which
flipped blessed/cursed on *every* quaff unconditionally) is dropped.
"""

from __future__ import annotations

from typing import Generator, List, Optional

from .detect import object_detect
from .events import DamageEvent, Event, MessageEvent
from .invent import delobj, useup
from .items import cancel_items
from .objects import ObjType
from .objects_defs import ObjClass
from .polymorph import can_polymorph, polyself
from .rules import apply_confusion, apply_damage, heal, put_to_sleep
from .types import DamageType, Item, Monster, ObjectType, PotionType, World

# The C potion rows the port's quaff dispatches.  A table-known otyp
# OUTSIDE this set is a C peffect arm the port has not ported (C's
# switch has no default line: dopot just useups the flask) -- the
# quaff is then a no-op plus the useup, pinned by
# tests/test_potions.py's un-dispatched-row test.  (The port's own
# port-only PotionType members -- SLEEPING_SICKNESS / CANCELLATION /
# INCREASE_AC / SEEING -- live on the PotionType axis, not here.)
_PORT_OTYP_ROWS = frozenset(
    {
        int(ObjType.POT_HEALING),
        int(ObjType.POT_CONFUSION),
        int(ObjType.POT_SLEEPING),
        int(ObjType.POT_SICKNESS),
        int(ObjType.POT_POLYMORPH),
        int(ObjType.POT_OBJECT_DETECTION),
    }
)


def _potion_type_from_otyp(item: Item) -> Optional[PotionType]:
    """The quaff identity of a table-known potion otyp (C: peffects
    switches on otmp->otyp, potion.c 1333+).

    The port's PotionType is a REDUCED list: members map onto C's
    POT_* rows, and C rows with no port effect (POT_SEE_INVISIBLE and
    friends) have no member -- C's peffect_see_invisible arm stays
    unported.  A table-known otyp that is NOT one of the port's
    effect rows (e.g. ObjType.POT_SEE_INVISIBLE) resolves to None --
    the quaff is then a no-op plus useup, exactly the port's
    un-dispatched-arm shape (the port's quaff has no C "unknown
    potion" line to print); a hand-built fixture with no otyp at all
    keeps the standing HEALING default.

    C's dopotion has no confused-reader branch (unlike doread) -- the
    port's quaff agrees."""
    otyp = item.otyp  # C: otmp->otyp
    if otyp is None:
        return None
    if otyp == int(ObjType.POT_OBJECT_DETECTION):
        return PotionType.SEEING
    # Every other row -- an un-ported C arm (POT_SEE_INVISIBLE and the
    # rest of C's peffects switch; C's dopot switch has no default
    # line) -- stays None: the port's PotionType axis is the identity
    # of those quaffs.
    return None


def _dice(rng, n: int, x: int) -> int:
    """C ``d(n, x)``: the sum of ``n`` dice of ``x`` sides (1..x each)."""
    if n <= 0 or x <= 0:
        return 0
    return sum(rng.randint(1, x) for _ in range(n))


def _bcsign(item: Item) -> int:
    """C: bcsign (mkobj.c 1871-1875) -- !!blessed - !!cursed."""
    return (1 if item.blessed else 0) - (1 if item.cursed else 0)


def _find_potion(world: World, monster_id: str, item_id: str) -> Optional[Item]:
    item = world.items.get(item_id)
    if item is None or item.otype != ObjectType.POTION or item.carrier != monster_id:
        return None
    return item


def quaff(world: World, monster_id: str, item_id: str, rng) -> List[Event]:
    item = _find_potion(world, monster_id, item_id)
    if item is None:
        return [MessageEvent("You don't have such a potion.")]
    if item.quan <= 0:
        return [MessageEvent("The potion is empty.")]

    actor = world.actors[monster_id]
    ptype = item.potion_type
    if ptype is None and item.otyp is not None:
        # C: dopot(otmp) reaches peffects, whose switch reads otmp->otyp
        # (potion.c 618 / 1333) -- a table-known otyp is the fallback
        # identity.  An un-dispatched C row (POT_SEE_INVISIBLE and the
        # rest of C's switch) STAYS None -- C's switch has no default
        # line, so the quaff is a no-op plus the useup below (no
        # ladder arm matches None).
        ptype = _potion_type_from_otyp(item)
    elif ptype is None:
        # a truly type-less hand-built fixture keeps the standing
        # healing default (the port's shape before the otyp axis).
        ptype = PotionType.HEALING
    events: List[Event] = []
    if ptype == PotionType.HEALING:
        # C: peffect_healing -- 8 + d(4 + 2*bcsign, 4), nxtra 1 unless
        # cursed (potion.c 1118-1125).  healup's overflow arm raises the
        # maximum by nxtra instead of capping (potion.c 1436-1441).
        b = _bcsign(item)
        amount = 8 + _dice(rng, 4 + 2 * b, 4)
        nxtra = 0 if item.cursed else 1
        events += heal(world, monster_id, amount, nxtra=nxtra)
    elif ptype == PotionType.CONFUSION:
        events += apply_confusion(world, monster_id, 20)
    elif ptype == PotionType.SLEEPING_SICKNESS:
        events += put_to_sleep(world, monster_id, 15)
    elif ptype == PotionType.POLYMORPH:
        # C: peffect_polymorph (potion.c 1318) calls polyself(0) on the
        # quaffer -- the REAL polymorph (PLAN-POLYMORPH.md decision 10;
        # the old "Polymorphed <name>" rename is re-grounded per the
        # fidelity rule).  The !can_polymorph gate is C's polyok +
        # placeholder + genocided gate (decision 7).
        if not can_polymorph(world, actor):
            events.append(
                MessageEvent(
                    "You are unaffected."
                    if actor.is_hero
                    else f"{actor.name} is unaffected."
                )
            )
        else:
            events += polyself(world, actor.id, rng)
    elif ptype == PotionType.CANCELLATION:
        events += cancel_items(world, actor)
    elif ptype == PotionType.INCREASE_AC:
        actor.ac -= 1
        events.append(
            MessageEvent(
                "You feel stronger."
                if actor.is_hero
                else f"{actor.name} feels stronger."
            )
        )
    elif ptype == PotionType.SEEING:
        # C: peffect_object_detection (potion.c 954-961) -- the FIRST
        # caller of the landed object_detect core:
        #     if (object_detect(otmp, 0))
        #         return 1;  /* nothing detected */
        #     exercise(A_WIS, TRUE);
        # The detector IS C's otmp (Wave 125: the detector-gated arms
        # of the core -- the do_dknown observation half, 639-641, and
        # the strange_feeling line, gated `if (detector)`, 688-690 --
        # are LIVE), so the port passes the flask itself and prints
        # C's class-0 ladder verbatim ("objects" / the Hallucination
        # "something").  C's exercise(A_WIS, TRUE) tail is the
        # module's standing skip (no attribute-exercise system,
        # PLAN-EXPERIENCE.md); C's return-1 arm now carries
        # strange_feeling's line + the detector's useup for a
        # detector-carrying caller (the empty-flask quaff gate above
        # keeps a fully-drained one out, so the flask is spent exactly
        # once either way).
        if actor.is_hero:
            # C: object_detect(otmp, 0) -- the flask is the detector
            # (a BLESSED one observes everything it sweeps, detect.c
            # 609-611).
            events, _detected = object_detect(world, actor, item)
        else:
            # C's quaff is generic over the drinker, but its pline
            # lines are u.*-shaped ("You detect ..."): the port's
            # object_detect prints the hero line verbatim too, so a
            # NON-hero drinker (no such path in the port yet -- the
            # monster AI never quaffs detection potions) would get the
            # wrong subject.  Left as a no-op rather than print a
            # wrong line; revisit when the monster-AI quaff arm lands.
            pass

    # C: dopot -- the flask is used up (C: useup(otmp): a potion's
    # count is its quan, and the last flask takes the item with it)
    useup(world, monster_id, item)
    return events


# ------------------------------------------------------------
# potionhit (potion.c 1625-1928): a broken potion's contents
# ------------------------------------------------------------


def potionhit_events(
    world: World, mon: Monster, item: Item, how: int, rng
) -> List[Event]:
    """Drive ``potionhit`` through ``rules.run_effects`` and return the
    applied event stream (the plain-function driver for the call sites
    that are not themselves generators: toss_up, thitmonst's potion
    arm, ohitmon, m_throw's hero branch)."""
    from .rules import run_effects

    _value, applied = run_effects(world, potionhit(world, mon, item, how, rng), rng)
    return applied


# POTHIT_* (obj.h 475-478): HERO_BASH 0, HERO_THROW 1,
# MONST_THROW 2, OTHER_THROW 3.  ``your_fault = (how <=
# POTHIT_HERO_THROW)`` (1).
POTHIT_HERO_BASH = 0
POTHIT_HERO_THROW = 1
POTHIT_MONST_THROW = 2
POTHIT_OTHER_THROW = 3
#
# The function is an effect-yielding producer (the mhitm protocol):
# it yields intents and the driver (``rules.run_effects``) applies
# them before the switch resumes, so the death reads below a damage
# yield see applied state.  The item is consumed at the end (C's
# ``obfree(obj, (struct obj *) 0)``, 1927) via ``invent.delobj`` --
# callers that re-read the object afterwards must not.
#
# Named skips inside the switch (the ledger, anchored here):
#   SKIP: potion.c 1645-1651 — needs mon-worn-gear — the saddle-hit lottery's ``misc_worn_check & W_SADDLE`` head (which_armor is the stand-in)
#   SKIP: potion.c 1675-1676 — needs wake — the ``rn2(5) && mon->mhp > 1 && !hit_saddle`` shard-damage ``mon->mhp--``
#   SKIP: potion.c 1680-1681 — needs display — the ``Tobjnam(obj, "evaporate")`` line (the port's naming)
#   SKIP: potion.c 1685-1688 — needs zap-explode — the hero oil ``explode_oil`` arm (lamplit only)
#   SKIP: potion.c 1910-1911 — needs display — the ``else if (obj->dknown && cansee(tx, ty))`` trycall half of the potionbreathe tail
#   SKIP: potion.c 1913-1926 — needs shop-billing — the ``*u.ushops && obj->unpaid`` shop arm
#   SKIP: potion.c 1823-1825 — needs monster-blind — the ``mon_perma_blind`` gate of the BLINDNESS arm
#   SKIP: potion.c 1783-1800 — needs invisibility — the POT_INVISIBILITY arm's ``map_invisible`` / ``canspotmon`` halves
#   SKIP: potion.c 1727-1903 — needs display — the ``wake_nearto`` / ``shieldeff`` / ``monstseesu`` display halves of the monster switch
#   SKIP: potion.c 1743-1744 — needs pestilence — the ``PM_PESTILENCE`` ``goto do_illness`` arm (no pestilence row)
#   SKIP: potion.c 1759-1766 — needs pestilence — the SICKNESS arm's ``dmgtype(AD_DISE) / dmgtype(AD_PEST)`` disjuncts
#   SKIP: potion.c 1831-1864 — needs blessings — the POT_WATER ``mon_hates_blessings`` / gremlin ``split_mon`` / iron-golem rust arms
#   SKIP: potion.c 1885-1886 — needs bhitm — the monster POT_POLYMORPH arm (``bhitm(mon, obj)``; the port's _zap_polymorph shape)
#   SKIP: potion.c 1690-1692 — needs display — the hero POT_POLYMORPH ``You_feel`` line + ``polyself`` (Unchanging / Antimagic gates)
#   SKIP: potion.c 1694-1703 — needs display — the hero POT_ACID ``This burns`` line + ``losehp`` (Maybe_Half_Phys)
#   SKIP: potion.c 1715-1726 — needs saddle-glow — the saddle ``H2Opotion_dip`` arm (the water-damage half)
#   SKIP: potion.c 1802-1807 — needs sleep — the SLEEPING arm's ``sleep_monst`` + ``slept_monst`` tail
#   SKIP: potion.c 1809-1815 — needs mfrozen — the PARALYSIS arm's ``paralyze_monst`` (mcanmove / mfrozen pair)
#   SKIP: potion.c 1817-1820 — needs speed-system — the POT_SPEED ``mon_adjust_speed(mon, 1, obj)`` arm
#   SKIP: potion.c 1778-1782 — needs resistances — the CONFUSION / BOOZE ``resist(mon, POTION_CLASS, 0, NOTELL)`` gate
#   SKIP: potion.c 1749-1758 — needs healmon — the do_healing arm's ``healmon(mon, mon->mhpmax, 0)`` + ``mcureblindness``
#   SKIP: potion.c 1870-1883 — needs acid — the monster POT_ACID ``resists_acid`` / ``resist`` / ``monkilled`` arms
#   SKIP: potion.c 1866-1869 — needs zap-explode — the monster POT_OIL ``explode_oil`` arm


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)`` through the 0-based ``randint(0, n - 1)`` house rule."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: 1..n."""
    return _rn2(rng, n) + 1


def _d(rng, n: int, x: int) -> int:
    """C ``d(n, x)``: the sum of ``n`` dice of ``x`` sides (1..x each)."""
    if n <= 0 or x <= 0:
        return 0
    return sum(rng.randint(1, x) for _ in range(n))


def _healmon(world: World, mon: Monster, amt: int, overheal: int = 0) -> int:
    """C: healmon (mon.c 4605-4623) -- the monster-side heal.

    ``mhp + amt > mhpmax + overheal`` caps at ``mhpmax += overheal``;
    else ``mhp += amt`` and ``mhpmax`` grows to meet it.  Returns the
    hp gained.  (The hero arm routes through ``healup`` -- the port's
    ``rules.heal`` -- and is not called here.)"""
    oldhp = mon.hp
    if mon.hp + amt > mon.max_hp + overheal:
        mon.max_hp += overheal
        mon.hp = mon.max_hp
    else:
        mon.hp += amt
        if mon.hp > mon.max_hp:
            mon.max_hp = mon.hp
    return mon.hp - oldhp


def _mcureblindness(mon: Monster, verbos: bool) -> None:
    """C: mcureblindness (muse.c 2872-2880) -- restore sight."""
    if not mon.mcansee:
        mon.mcansee = 1
        mon.mblinded = 0
        # C's verbos + haseyes line ("X can see again.") rides the
        # display half (named skip, potion.c 1727-1903's family).


def _resist(world: World, mon: Monster, oclass: int, damage: int, tell: bool, rng) -> bool:
    """C: resist (zap.c 6114-6170) -- the mr lottery.

    ``alev`` from the oclass (POTION_CLASS 6, WAND_CLASS 12, TOOL /
    WEAPON 10, SCROLL 9, RING 5, else ``u.ulevel``); ``dlev`` the
    monster's level capped at 50 / floored at 1.  Resisted when
    ``rn2(100 + alev - dlev) < mon->data->mr``.  On resist the damage
    halves (``(damage + 1) // 2``) and applies.  The ``tell`` /
    ``shieldeff_mon`` display half is a named skip."""
    if mon.mdata is None:
        return False
    alev = 6  # POTION_CLASS (the only oclass potionhit passes)
    dlev = mon.m_lev
    if dlev > 50:
        dlev = 50
    elif dlev < 1:
        dlev = 1
    resisted = _rn2(rng, 100 + alev - dlev) < mon.mdata.mr
    if resisted:
        damage = (damage + 1) // 2
    if damage:
        mon.hp -= damage
    return resisted


def _sleep_monst(world: World, mon: Monster, amt: int, how: int, rng) -> bool:
    """C: sleep_monst (mhitm.c 1223-1246) -- return 1 if affected.

    ``resists_sleep`` / ``defended(AD_SLEE)`` / ``resist(how)`` gates,
    then the mcanmove freeze: ``mfrozen = min(amt + mfrozen, 127)``
    and ``mcanmove = 0``."""
    from . import mondata as _mondata

    if mon.mdata is not None and _mondata.resists_sleep(mon.mdata):
        return False
    if how >= 0 and _resist(world, mon, how, 0, False, rng):
        return False
    if mon.mcanmove:
        amt += mon.mfrozen
        if amt > 0:
            mon.mcanmove = 0
            mon.mfrozen = min(amt, 127)
        else:
            mon.sleeping = 1
        return True
    return False


def _paralyze_monst(mon: Monster, amt: int) -> None:
    """C: paralyze_monst (mhitm.c 1210-1219) -- the freeze."""
    if amt > 127:
        amt = 127
    mon.mcanmove = 0
    mon.mfrozen = amt
    mon.meating = 0
    # C's ``mstrategy &= ~STRAT_WAITFORU`` rides the strategy half
    # (named skip, potion.c 1727-1903's family).


def _wakeup(mon: Monster, via_attack: bool) -> None:
    """C: wakeup (mon.c 4342-4372) -- clear the sleep, anger on attack.

    Reduced to the port's state: ``sleeping = 0`` (the C clear reads
    through ``finish_meating`` / ``seemimic`` / ``growl`` /
    ``setmangry`` -- named skip, potion.c 1727-1903's family).  C's
    wakeup touches ONLY ``msleeping``: the freeze (``mcanmove`` /
    ``mfrozen``) and the confusion (``mconf``) the switch just set
    survive it."""
    mon.sleeping = 0
    if via_attack:
        mon.mpeaceful = False
        mon.mavenge = True


def _killed(world: World, mon: Monster, rng) -> None:
    """C: killed (mon.c 3477) -- the monster dies (the port's
    apply_damage death path, message=False: the caller speaks)."""
    if mon.alive and mon.hp <= 0:
        apply_damage(world, mon.id, 0, DamageType.MELEE, "", message=False, rng=rng)
        mon.alive = False


def _monkilled(world: World, mon: Monster, rng) -> None:
    """C: monkilled (mon.c 3382) -- the monster dies (the port's
    apply_damage death path, message=False: the caller speaks)."""
    if mon.alive and mon.hp <= 0:
        apply_damage(world, mon.id, 0, DamageType.MELEE, "", message=False, rng=rng)
        mon.alive = False


# C: potion.c 1478-1485 -- the bottle-name tables (ROLL_FROM picks a
# random entry; the port's SeqRng / random.Random draw reads the
# table by index, the same shape as the other ROLL_FROM tables).
_BOTTLENAMES = ("bottle", "phial", "flagon", "carafe", "flask", "jar", "vial")
_HBOTTLENAMES = (
    "jug", "pitcher", "barrel", "tin", "bag", "box", "glass", "beaker",
    "tumbler", "vase", "flowerpot", "pan", "thingy", "mug", "teacup",
    "teapot", "keg", "bucket", "thermos", "amphora", "wineskin", "parcel",
    "bowl", "ampoule",
)


def _bottlename(world: World, rng) -> str:
    """C: bottlename (potion.c 1488-1494) -- a random bottle name."""
    table = _HBOTTLENAMES if world.hero.hallucinating else _BOTTLENAMES
    return table[_rn2(rng, len(table))]


def _hero_form(world: World) -> Optional[object]:
    """C: ``gy.youmonst.data`` -- the hero's PerMonst row (``None``
    when the hero carries none, the flat-stat fixture shape)."""
    return world.hero.mdata


def _half_gas_damage(world: World) -> bool:
    """C: Half_gas_damage (youprop.h 405-406) -- a wet towel worn as
    eyewear (``ublindf`` with ``otyp == TOWEL && spe > 0``).  The port
    has no blindfold slot (PLAN-DROP.md drops WORN_BLINDF); the worn
    eyewear scan is the W_TOOL half, the same stand-in detect.py's
    fund uses."""
    from .objects_defs import W_TOOL

    for item in world.hero.inventory:
        if (
            item.owornmask & W_TOOL
            and item.otyp == int(ObjType.TOWEL)
            and item.spe > 0
        ):
            return True
    return False


def _breathe_ability(world: World, item: Item, rng) -> List[Event]:
    """C: potionbreathe 1950-1976 (RESTORE / GAIN_ABILITY).  Cursed:
    the smell / eyes-sting ladder (breathless / haseyes, eyecount for
    the plural).  Otherwise ``i = rn2(A_MAX)`` and walk ``ABASE(i) <
    AMAX(i)`` raising, stopping on the first raise unless blessed."""
    from . import mondata as _mondata
    from .attrib import A_MAX, abase, amax, set_abase
    from .hacklib_inflection import makeplural, vtense

    hero = world.hero
    if item.cursed:
        if hero.mdata is not None and not _mondata.breathless(hero.mdata):
            return [MessageEvent("Ulch!  That potion smells terrible!")]
        if hero.mdata is not None and _mondata.haseyes(hero.mdata):
            eyes = "eye"  # C: body_part(EYE) -- "eye" for the human hero
            if _mondata.eyecount(hero.mdata) != 1:
                eyes = makeplural(eyes)
            return [MessageEvent(f"Your {eyes} {vtense(eyes, 'sting')}!")]
        return []
    i = _rn2(rng, A_MAX)
    for _ in range(A_MAX):
        if abase(hero, i) < amax(hero, i):
            set_abase(hero, i, abase(hero, i) + 1)
            if not item.blessed:
                return []  # C: isdone = !(obj->blessed)
        i = (i + 1) % A_MAX
    return []


def _breathe_heal(world: World, rng) -> List[Event]:
    """C: potionbreathe 1977-2006 (FULL / EXTRA / HEALING fallthrough).
    ``+1`` hp (the poly form's ``mh`` and the human ``uhp`` -- the
    port's one ``hp`` field, capped at ``max_hp``), ``cureblind`` by
    BUC (FULL always, EXTRA unless cursed, HEALING if blessed), then
    ``exercise(A_CON, TRUE)``.  C's ``make_blinded(0L, !u.ucreamed)`` /
    ``make_deaf`` cure-blind half has no port state (named skip)."""
    from .attrib import A_CON, exercise

    hero = world.hero
    # SKIP: potion.c 2001-2004 — needs prop-system — the cureblind ``make_blinded(0L, !u.ucreamed)`` / ``make_deaf(0L, TRUE)`` half (no ucreamed / deaf state)
    if hero.hp < hero.max_hp:
        hero.hp += 1
    return exercise(world, A_CON, True, rng)


def potionbreathe(
    world: World, item: Item, rng
) -> Generator[List[Event], List[Event], None]:
    """C: potionbreathe (potion.c 1932-2118) -- vapours inhaled by
    the hero, or getting in his eyes.  An effect-yielding producer:
    the exercise / nomul / you_were delegations yield their events
    (the driver applies them before the switch resumes), the hp
    writes are direct (C's ``u.uhp++`` / ``u.mh++`` / sickness
    ``u.uhp -= 5`` floors -- no message, no cap dance).

    ``switch (Half_gas_damage ? TOWEL : obj->otyp)``: the wet-towel
    head prints the harmless line and breaks (the naming half --
    ``makeknown`` / ``trycall`` at 2111-2115 -- is a named skip).

    Named skips inside the switch (the ledger, anchored here):
    - INVISIBILITY (2033-2040): the ``!Blind && !Invis`` ``kn++`` /
      See_invisible line -- the port's hero invisibility is a
      computed prop, not a counter.
    - BLINDNESS (2071-2079): ``make_blinded(itimeout_incr(BlindedTimeout, rnd(5)))``
      + the vision_clears line -- no hero blind timeout state.
    - SPEED (2065-2070): ``incr_itimeout(&HFast, rnd(5))`` -- no hero
      fast timeout state (the exercise(A_DEX, TRUE) IS live).
    - WATER (2080-2091): the gremlin ``split_mon`` arm (no split_mon
      home) -- the lycanthropy arms ARE live (you_unwere / you_were).
    """
    from . import mondata as _mondata
    from .attrib import A_CON, A_DEX, exercise
    from .hack import nomul
    from .hacklib import is_confused
    from .rules import apply_confusion
    from .objects_defs import Prop
    from .props import has_property
    from .role import PM_HEALER, role_if
    from .rules import is_polymorphed

    hero = world.hero
    otyp = item.otyp
    if _half_gas_damage(world):
        yield [MessageEvent("Some vapor passes harmlessly around you.")]
        return
    if otyp in (int(ObjType.POT_RESTORE_ABILITY), int(ObjType.POT_GAIN_ABILITY)):
        yield _breathe_ability(world, item, rng)
        return
    if otyp in (
        int(ObjType.POT_FULL_HEALING),
        int(ObjType.POT_EXTRA_HEALING),
        int(ObjType.POT_HEALING),
    ):
        yield _breathe_heal(world, rng)
        return
    if otyp == int(ObjType.POT_SICKNESS):
        if not role_if(world, PM_HEALER):
            if hero.hp <= 5:
                hero.hp = 1
            else:
                hero.hp -= 5
            yield exercise(world, A_CON, False, rng)
        return
    if otyp == int(ObjType.POT_HALLUCINATION):
        yield [MessageEvent("You have a momentary vision.")]
        return
    if otyp in (int(ObjType.POT_CONFUSION), int(ObjType.POT_BOOZE)):
        if not is_confused(hero):
            yield [MessageEvent("You feel somewhat dizzy.")]
        # C: make_confused(itimeout_incr(HConfusion, rnd(5)), FALSE) --
        # the port's apply_confusion adds (max()) the absolute duration
        yield apply_confusion(world, hero.id, _rnd(rng, 5))
        return
    if otyp == int(ObjType.POT_PARALYSIS):
        if not has_property(world, hero, Prop.FREE_ACTION):
            yield [MessageEvent("Something seems to be holding you.")]
            yield nomul(world, -_rnd(rng, 5))
            world.multi_reason = "frozen by a potion"
            yield exercise(world, A_DEX, False, rng)
        else:
            yield [MessageEvent("You stiffen momentarily.")]
        return
    if otyp == int(ObjType.POT_SLEEPING):
        if not has_property(world, hero, Prop.FREE_ACTION) and not has_property(
            world, hero, Prop.SLEEP_RES
        ):
            yield [MessageEvent("You feel rather tired.")]
            yield nomul(world, -_rnd(rng, 5))
            world.multi_reason = "sleeping off a magical draught"
            yield exercise(world, A_DEX, False, rng)
        else:
            yield [MessageEvent("You yawn.")]
            _mondata.monstseesu(world, _mondata.M_SEEN_SLEEP)
        return
    if otyp == int(ObjType.POT_INVISIBILITY):
        # SKIP: potion.c 2033-2040 — needs invisibility — the ``!Blind && !Invis`` ``kn++`` / See_invisible line (the port's hero invisibility is a computed prop, not a counter)
        return
    if otyp == int(ObjType.POT_SPEED):
        if not has_property(world, hero, Prop.FAST):
            yield [MessageEvent("Your knees seem more flexible now.")]
        # SKIP: potion.c 2068 — needs prop-system — ``incr_itimeout(&HFast, rnd(5))`` (no hero fast timeout)
        yield exercise(world, A_DEX, True, rng)
        return
    if otyp == int(ObjType.POT_BLINDNESS):
        # SKIP: potion.c 2071-2079 — needs prop-system — ``make_blinded(itimeout_incr(BlindedTimeout, rnd(5)))`` + the vision_clears line (no hero blind timeout state)
        return
    if otyp == int(ObjType.POT_WATER):
        # SKIP: potion.c 2081-2082 — needs splitting — the gremlin ``split_mon`` arm
        from .monst_defs import LOW_PM
        from .types import you
        from .were import you_unwere, you_were

        from .mondata_data import PM_GREMLIN

        if hero.mdata is not None and hero.mdata.pmidx == PM_GREMLIN:
            pass  # the split_mon arm (named skip above)
        elif you(hero).ulycn >= LOW_PM:
            if item.blessed and hero.mdata is not None and _mondata.is_were(hero.mdata):
                yield you_unwere(world, hero.id, False, rng)
            elif item.cursed and not is_polymorphed(hero):
                yield you_were(world, hero.id, rng)
        return
    if otyp in (int(ObjType.POT_ACID), int(ObjType.POT_POLYMORPH)):
        yield exercise(world, A_CON, False, rng)
        return
    # C's commented-out arm (2096-2105): GAIN_LEVEL / GAIN_ENERGY /
    # LEVITATION / FRUIT_JUICE / MONSTER_DETECTION / OBJECT_DETECTION /
    # OIL fall through to the naming tail -- no effect.
    # SKIP: potion.c 2111-2115 — needs display — the naming tail (``makeknown`` when kn, else ``trycall``; the port has no dknown naming)
    return


def _potionhit_breathe(world: World, mon: Monster, item: Item, distance: int, rng) -> List[Event]:
    """C: the potionbreathe tail (potion.c 1906-1911) -- the hero
    inhales the vapours when close (``distance == 0`` or ``distance
    < 3`` with the DEX gate) and the hero is not breathless or has
    eyes; the ``else if (obj->dknown && cansee(tx, ty))`` trycall
    half is a named skip (the port's cansee / dknown display)."""
    from . import mondata as _mondata
    from .attrib import A_DEX, acurr
    from .rules import run_effects

    if mon.is_hero:
        hero = world.hero
        # C: (!breathless(gy.youmonst.data) || haseyes(gy.youmonst.data))
        if hero.mdata is not None and _mondata.breathless(hero.mdata) and not _mondata.haseyes(hero.mdata):
            return []
        if distance == 0 or (
            distance < 3 and not _rn2(rng, (1 + acurr(hero, A_DEX)) // 2)
        ):
            _value, applied = run_effects(world, potionbreathe(world, item, rng), rng)
            return applied
    return []


def potionhit(
    world: World, mon: Monster, item: Item, how: int, rng
) -> Generator[List[Event], List[Event], None]:
    """C: potionhit (potion.c 1625-1928) -- a broken potion hits a
    monster (which might be the hero); ``obj`` is always used up.

    An effect-yielding producer: yields event batches, the driver
    applies them before the switch resumes.  ``how`` is a POTHIT_*
    constant (BASH 0, HERO_THROW 1, MONST_THROW 2, OTHER_THROW 3);
    ``your_fault = (how <= POTHIT_HERO_THROW)`` (1) gates the
    ``angermon`` wake and the ``killed`` / ``monkilled`` death pick.

    The three victim classes, in C's order:

    - ``isyou`` (the hero): the crash line + ``losehp`` of
      ``Maybe_Half_Phys(rnd(2))``, then the hero switch (OIL /
      POLYMORPH / ACID).
    - ``hit_saddle`` (a worn saddle, the ``!rn2(10)`` lottery, or the
      holy-water ``rnl(10) > 7 && cursed`` / ``rnl(10) < 4 &&
      blessed`` / ``!rn2(3)`` lottery): the saddle switch (WATER /
      POLYMORPH).
    - else (the monster switch): HEALING / EXTRA_HEALING /
      FULL_HEALING / RESTORE_ABILITY / GAIN_ABILITY (do_healing),
      SICKNESS, CONFUSION / BOOZE, INVISIBILITY, SLEEPING,
      PARALYSIS, SPEED, BLINDNESS, WATER, OIL, ACID, POLYMORPH.
    """
    from . import mondata as _mondata
    from .objects_defs import W_SADDLE
    from .worn import which_armor

    botlnam = _bottlename(world, rng)
    isyou = mon.is_hero
    your_fault = how <= 1  # POTHIT_HERO_THROW
    tx, ty = mon.pos
    # C: distance = distu(tx, ty) -- the port reads 0 (same-square;
    # the potionbreathe gate's distance == 0 arm always fires).
    distance = 0
    hit_saddle = False
    saddle = None
    if not isyou:
        # C 1645-1651: the saddle lottery
        saddle = which_armor(world, mon, W_SADDLE)
        if saddle is not None and (
            not _rn2(rng, 10)
            or (
                item.otyp == int(ObjType.POT_WATER)
                and (
                    (_rn2(rng, 10) > 7 and item.cursed)
                    or (_rn2(rng, 10) < 4 and item.blessed)
                    or not _rn2(rng, 3)
                )
            )
        ):
            hit_saddle = True
        # C 1653-1674: the crash line (cansee gate -- the port speaks
        # unconditionally; the display half is a named skip)
        if hit_saddle and saddle is not None:
            yield [MessageEvent(f"The {botlnam} crashes on the {mon.name}'s saddle and breaks into shards.")]
        elif mon.mdata is not None and _mondata.has_head(mon.mdata):
            yield [MessageEvent(f"The {botlnam} crashes on the {mon.name}'s head and breaks into shards.")]
        else:
            yield [MessageEvent(f"The {botlnam} crashes on the {mon.name} and breaks into shards.")]
        # C 1675-1676: the shard damage
        if _rn2(rng, 5) and mon.hp > 1 and not hit_saddle:
            mon.hp -= 1
    else:
        # C 1633-1641: the hero crash line + losehp
        yield [MessageEvent(f"The {botlnam} crashes on your head and breaks into shards.")]
        # C's losehp(Maybe_Half_Phys(rnd(2))) -- Maybe_Half_Phys is
        # the half-damage token; the port's apply_damage shape
        yield [
            DamageEvent(
                target=mon.id,
                amount=_rnd(rng, 2),
                damage_type=DamageType.MELEE,
                source=mon.id,
            )
        ]

    # C 1680-1681: the evaporate line (named skip)
    # SKIP: potion.c 1680-1681 — needs display — the ``Tobjnam(obj, "evaporate")`` line

    if isyou:
        otyp = item.otyp
        if otyp == int(ObjType.POT_OIL):
            # SKIP: potion.c 1685-1688 — needs zap-explode — the hero oil ``explode_oil`` arm (lamplit only)
            pass
        elif otyp == int(ObjType.POT_POLYMORPH):
            # SKIP: potion.c 1689-1693 — needs display — the hero POT_POLYMORPH ``You_feel`` line + ``polyself`` (Unchanging / Antimagic gates)
            pass
        elif otyp == int(ObjType.POT_ACID):
            # SKIP: potion.c 1694-1703 — needs display — the hero POT_ACID ``This burns`` line + ``losehp`` (Maybe_Half_Phys)
            pass
    elif hit_saddle and saddle is not None:
        # C 1706-1726: the saddle switch
        if item.otyp == int(ObjType.POT_WATER):
            # SKIP: potion.c 1715-1720 — needs saddle-glow — the ``H2Opotion_dip`` arm
            pass
        elif item.otyp == int(ObjType.POT_POLYMORPH):
            pass  # C 1721-1723: "Do we allow the saddle to polymorph?" -- no
    else:
        # C 1727-1903: the monster switch
        angermon = your_fault
        otyp = item.otyp
        if otyp in (
            int(ObjType.POT_FULL_HEALING),
            int(ObjType.POT_EXTRA_HEALING),
            int(ObjType.POT_HEALING),
            int(ObjType.POT_RESTORE_ABILITY),
            int(ObjType.POT_GAIN_ABILITY),
        ):
            # C 1731-1758: do_healing (the FULL / EXTRA / HEALING
            # fallthrough sets cureblind from the BUC state)
            cureblind = False
            if otyp == int(ObjType.POT_FULL_HEALING):
                cureblind = True
            elif otyp == int(ObjType.POT_EXTRA_HEALING):
                if not item.cursed:
                    cureblind = True
            elif otyp == int(ObjType.POT_HEALING):
                if item.blessed:
                    cureblind = True
            # C 1743-1744: the PM_PESTILENCE goto do_illness (named skip)
            if mon.mdata is not None and mon.hp < mon.max_hp:
                _healmon(world, mon, mon.max_hp, 0)
            if cureblind:
                _mcureblindness(mon, True)
            angermon = False
        elif otyp == int(ObjType.POT_SICKNESS):
            # C 1759-1777: the illness arm
            if mon.mdata is not None and mon.hp > 2:
                mon.hp //= 2
        elif otyp in (int(ObjType.POT_CONFUSION), int(ObjType.POT_BOOZE)):
            # C 1778-1782: the confusion arm (resist gate)
            if not _resist(world, mon, int(ObjClass.POTION), 0, False, rng):
                mon.mconf = True
        elif otyp == int(ObjType.POT_INVISIBILITY):
            # C 1783-1801: the invisibility arm (map_invisible /
            # canspotmon halves named)
            sawit = mon.minvis == 0  # canspotmon stand-in: visible
            cursed_potion = item.cursed
            angermon = bool(mon.minvis and cursed_potion)
            from .worn import mon_set_minvis

            mon_set_minvis(mon, cursed_potion=cursed_potion)
            if sawit and mon.minvis:
                yield [MessageEvent(f"The {mon.name} briefly seems to be transparent.")]
            elif not sawit and not mon.minvis:
                yield [MessageEvent(f"The {mon.name} appears!")]
        elif otyp == int(ObjType.POT_SLEEPING):
            # C 1802-1807: the sleep arm
            if _sleep_monst(world, mon, _rnd(rng, 12), int(ObjClass.POTION), rng):
                yield [MessageEvent(f"The {mon.name} falls asleep.")]
        elif otyp == int(ObjType.POT_PARALYSIS):
            # C 1809-1815: the paralysis arm
            if mon.mcanmove:
                _paralyze_monst(mon, _rnd(rng, 25))
        elif otyp == int(ObjType.POT_SPEED):
            # C 1817-1820: the speed arm
            angermon = False
            from .worn import mon_adjust_speed

            yield mon_adjust_speed(world, mon, 1)
        elif otyp == int(ObjType.POT_BLINDNESS):
            # C 1821-1830: the blindness arm (the mon_perma_blind gate
            # is a named skip -- the port has no perma-blind state)
            if mon.mdata is not None and _mondata.haseyes(mon.mdata):
                btmp = 64 + _rn2(rng, 32) + _rn2(rng, 32) * (not _resist(world, mon, int(ObjClass.POTION), 0, False, rng))
                btmp += mon.mblinded
                mon.mblinded = min(btmp, 127)
                mon.mcansee = 0
        elif otyp == int(ObjType.POT_WATER):
            # C 1831-1864: the water arm (hates_blessings / gremlin /
            # iron golem halves named)
            pass
        elif otyp == int(ObjType.POT_OIL):
            # C 1866-1869: the oil arm
            pass
        elif otyp == int(ObjType.POT_ACID):
            # C 1870-1883: the acid arm
            if mon.mdata is not None and not _mondata.resists_acid(mon.mdata) and not _resist(world, mon, int(ObjClass.POTION), 0, False, rng):
                mon.hp -= _d(rng, 2 if item.cursed else 1, 4 if item.blessed else 8)
                if mon.hp <= 0:
                    if your_fault:
                        _killed(world, mon, rng)
                    else:
                        _monkilled(world, mon, rng)
        elif otyp == int(ObjType.POT_POLYMORPH):
            # C 1885-1886: the bhitm arm (named skip)
            pass
        # C 1898-1903: the wake / sleep tail
        if mon.alive:
            if angermon:
                _wakeup(mon, True)
            else:
                mon.sleeping = 0

    # C 1906-1911: the potionbreathe tail
    yield _potionhit_breathe(world, mon, item, distance, rng)

    # C 1913-1926: the shop arm (named skip)
    # C 1927: obfree -- the potion is used up
    delobj(world, item.id)
