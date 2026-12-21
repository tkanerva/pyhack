"""Attribute modification (port of src/attrib.c).

The six characteristics (Str / Int / Wis / Dex / Con / Cha) and the
machinery that moves them: ``adjattrib`` (the one adjuster), the
exercise system (``exercise`` / ``exerper`` / ``exerchk`` -- C's "law of
diminishing returns"), strength gain and loss (``gainstr`` / ``losestr``
/ ``poison_strdmg`` / ``poisontell``), luck (``change_luck`` /
``stone_luck`` / ``set_moreluck``), the hp-max family (``minuhpmax`` /
``setuhpmax`` / ``adjuhploss``) and the alignment record (``adjalign``).

State (``You``, C: struct you): the six BASE values keep their own
fields (``ustr`` / ``uint`` / ``uwis`` / ``udex`` / ``ucon`` / ``ucha``
-- C's ``ABASE(x)`` == ``u.acurr.a[x]``); the parallel arrays are
``amax`` (the peak reached, C ``u.amax.a[]``), ``aexe`` (the exercise
accumulation, ``u.aexe.a[]``), ``atemp`` (the temporary penalty,
``u.atemp.a[]``) and ``atime`` (its countdown, ``u.atime.a[]``).  C's
``ABON(x)`` -- the worn-gear bonus -- is COMPUTED (the worn ability
ring's ``spe``, the ``core.worn.uac`` style), never cached; ``acurr``
sums the three exactly as C's ``acurr()`` does.

C provenance (src/attrib.c, 34 functions).  Ported here: ``adjattrib``
116-199, ``gainstr`` 202-217, ``losestr`` 220-270, ``poison_strdmg``
273-278, ``poisontell`` 293-313, ``change_luck`` 410-418, ``stone_luck``
422-437, ``set_moreluck`` 440-451, ``restore_attrib`` 454-484,
``exercise`` 488-518, ``exerper`` 520-584, ``exerchk`` 597-677,
``rnd_attr`` 681-692, ``init_attr_role_redist`` 698-719, ``init_attr``
722-737 (Wave 209: the role table landed in Wave 208),
``redist_attr`` 739-760, ``vary_init_attr`` 763-776, ``minuhpmax``
1146-1152, ``setuhpmax`` 1156-1176, ``adjuhploss`` 1181-1194, ``acurr``
1199-1241, ``acurrstr`` 1244-1262, ``extremeattr`` 1267-1293,
``adjalign`` 1297-1316.

Elsewhere / deferred:

- ``newhp`` (1079-1142) lives in ``core.experience`` -- the level-up is
  its only caller and the experience module owns that path (one home
  per C function);
- ``poisoned`` (316-408) waits for the poison system (the ``poison``
  token): it needs the killer-name machinery, ``shieldeff``, the
  ``done(POISONING)`` death and the caller sites;
- the role / race ability tables and the role-table initialisers wait
  for role selection (the ``roles`` token);
- ``uchangealign`` (1319-1362) waits for the alignment system (the
  ``alignment`` token).

Simplifications (documented, not bugs):

- ``ATTRMIN`` / ``ATTRMAX`` are the HUMAN race row (3 / 18 for all six,
  C's ``gu.urace.attrmin`` / ``attrmax``): the race table is
  ``role.c``'s, unported.  ``ATTRMAX``'s Upolyd arm (``uasmon_maxStr``)
  is the polymorphed-form strength cap, part of the same role/race
  data -- the polymorph form's ``ustr`` clamp in core.polymorph already
  stands in for it.
- ``flags.verbose`` is always on (no options system): ``adjattrib``'s
  "as you can get" line is unconditional, as are the other
  ``flags.verbose`` gates.
- ``acurr``'s OGRESMASHER (A_CON -> 25) arm needs the artifact system
  (``u_wield_art``); the Artifact gear does not exist yet.
- ``acurr``'s A_CON/A_CHA special cases read the hero's own form
  (``mon.mdata`` / ``mon.mnum``) -- the monster half is the same read.
- ``setuhpmax``'s Upolyd branch (``u.mhmax`` / ``u.mh``) collapses onto
  the port's ONE hp pair (Monster.hp / max_hp; PLAN-POLYMORPH.md).
- ``losestr``'s ``losehp`` is ``rules.apply_damage`` (the only way an
  actor loses hit points) -- with ``message=False``, as C's ``losehp``
  prints nothing itself.
- ``adjalign``'s ``adj_erinys(newabuse)`` (the demon-lord summons) is
  not ported -- it needs the demon-lord / furies machinery.
- ``exercise``'s ``encumber_msg`` is called when the metric it reads is
  A_STR or A_CON, exactly C's condition (C also gates on
  ``svm.moves > 0``, which is always true at the per-turn call site).
- ``restore_attrib``'s ``u.uhs >= WEAK`` reads the port's HungerState
  enum; the ``Wounded_legs`` half is the WOUNDED_LEGS property.

Ledger rows for what src/attrib.c still defers:

  SKIP: attrib.c 316-408 — needs poison — poisoned() (the killer-name / shieldeff / done(POISONING) machinery)
  SKIP: attrib.c 778-786 — needs roles — postadjabil (the HWarning / HSee_invisible see_monsters hook)
  SKIP: attrib.c 788-815 — needs roles — role_abil (the per-role innate ability table)
  SKIP: attrib.c 817-851 — needs roles — check_innate_abil (the role / race innate scan)
  SKIP: attrib.c 863-877 — needs roles — innately (the FROM_* source classification)
  SKIP: attrib.c 879-900 — needs roles — is_innate (the prop source query)
  SKIP: attrib.c 904-1001 — needs roles — from_what (the "because of ..." suffix)
  SKIP: attrib.c 1005-1074 — needs roles — adjabil (the level-up / level-loss intrinsic grants)
  SKIP: attrib.c 1226-1227 — needs artifacts — acurr's A_CON 25 (u_wield_art(ART_OGRESMASHER))
  SKIP: attrib.c 1281-1282 — needs artifacts — extremeattr's A_CON lolimit (u_wield_art(ART_OGRESMASHER))
  SKIP: attrib.c 1319-1362 — needs alignment — uchangealign (conversion / helm of opposite alignment)
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import Event, MessageEvent
from .hacklib import (
    is_confused,
    is_hallucinating,
    is_stunned,
    sgn,
)
from .monst import PM_NAMES
from .monst_defs import S_NYMPH
from .objects import O, Prop, W_ARMG, W_ARMH, W_RING
from .role import ROLES
from .types import DamageType, HungerState, Monster, World, you

# the PM anchors resolved from PM_NAMES at import time (the minion /
# steed pattern: the tables' neutral names are C's enum spellings)
PM_AMOROUS_DEMON = PM_NAMES.index("amorous demon")

# ------------------------------------------------------------
# Constants (include/attrib.h, include/you.h)
# ------------------------------------------------------------

# C: attrib.h 10-19 -- the six characteristics (the ordering is C's).
A_STR, A_INT, A_WIS, A_DEX, A_CON, A_CHA = range(6)
A_MAX = 6

# C: attrib.c 486 -- tune value for exercise gains.
AVAL = 50

# C: you.h 465-468.
LUCKADD = 3
LUCKMAX = 10
LUCKMIN = -10

# C: the race table's attrmin / attrmax (role.c -- unported): the demo
# hero is a human, whose row is 3 / 18 for every characteristic.
ATTRMIN = 3
ATTRMAX = 18

# the STR19(25) cap of acurr() -- "strength" in the 19..125 encoding.
STRMAX = 125

# C: attrib.c 10-21 -- the gain / loss adjectives and the attribute names.
PLUSATTR = ("strong", "smart", "wise", "agile", "tough", "charismatic")
MINUSATTR = ("weak", "stupid", "foolish", "clumsy", "fragile", "repulsive")
ATTRNAME = (
    "strength",
    "intelligence",
    "wisdom",
    "dexterity",
    "constitution",
    "charisma",
)

# C: attrib.c 588-595 -- the exercise / abuse text, in attribute order.
EXERTEXT = (
    ("exercising diligently", "exercising properly"),  # Str
    (None, None),  # Int
    ("very observant", "paying attention"),  # Wis
    ("working on your reflexes", "working on reflexes lately"),  # Dex
    ("leading a healthy life-style", "watching your health"),  # Con
    (None, None),  # Cha
)


def STR18(x: int) -> int:
    """C: STR18(x) -- the 18/xx encoding."""
    return 18 + x


def STR19(x: int) -> int:
    """C: STR19(x) -- the 19..25 encoding."""
    return 100 + x


# ------------------------------------------------------------
# The attribute fields: C's ABASE / AMAX / AEXE / ATEMP / ATIME
# ------------------------------------------------------------

# C's u.acurr.a[] is six named fields on You (the pre-existing shape).
_ABASE_FIELD = {
    A_STR: "ustr",
    A_INT: "uint",
    A_WIS: "uwis",
    A_DEX: "udex",
    A_CON: "ucon",
    A_CHA: "ucha",
}

# the string keys of the rules.current_ability / ACURR call sites.
ABILITY_INDEX = {
    "str": A_STR,
    "int": A_INT,
    "wis": A_WIS,
    "dex": A_DEX,
    "con": A_CON,
    "cha": A_CHA,
}

# C: the do_wear.c RIN_* -> adjust_attrib(A_*, spe) cases.
_RING_ABILITY = {
    int(O.RIN_GAIN_STRENGTH): A_STR,
    int(O.RIN_GAIN_CONSTITUTION): A_CON,
    int(O.RIN_ADORNMENT): A_CHA,
}


def abase(mon: Monster, i: int) -> int:
    """C: ABASE(i) -- the base (non-worn) value of characteristic ``i``."""
    return int(getattr(you(mon), _ABASE_FIELD[i]))


def set_abase(mon: Monster, i: int, value: int) -> None:
    setattr(you(mon), _ABASE_FIELD[i], value)


def amax(mon: Monster, i: int) -> int:
    """C: AMAX(i) -- the peak value characteristic ``i`` has reached."""
    return you(mon).amax[i]


def set_amax(mon: Monster, i: int, value: int) -> None:
    you(mon).amax[i] = value


def aexe(mon: Monster, i: int) -> int:
    """C: AEXE(i) -- the exercise / abuse accumulation."""
    return you(mon).aexe[i]


def set_aexe(mon: Monster, i: int, value: int) -> None:
    you(mon).aexe[i] = value


def atemp(mon: Monster, i: int) -> int:
    """C: ATEMP(i) -- the temporary adjustment (hunger's -1 STR, ...)."""
    return you(mon).atemp[i]


def set_atemp(mon: Monster, i: int, value: int) -> None:
    you(mon).atemp[i] = value


def atime(mon: Monster, i: int) -> int:
    """C: ATIME(i) -- the countdown of a temporary adjustment."""
    return you(mon).atime[i]


def set_atime(mon: Monster, i: int, value: int) -> None:
    you(mon).atime[i] = value


def abon(mon: Monster, i: int) -> int:
    """C: ABON(i) -- the worn-gear bonus of characteristic ``i``.

    COMPUTED on every query (the core.worn.uac style): the spe of every
    WORN ability ring (RIN_GAIN_STRENGTH / RIN_GAIN_CONSTITUTION /
    RIN_ADORNMENT), never cached -- donning / doffing changes the worn
    mask (Item.owornmask) and the next query agrees.
    """
    total = 0
    for it in mon.inventory:
        if it.owornmask & W_RING and _RING_ABILITY.get(it.otyp) == i:
            total += it.spe
    return total


def luck(mon: Monster) -> int:
    """C: the Luck macro -- u.uluck + u.moreluck."""
    return you(mon).uluck + you(mon).moreluck


def _worn_otyp(mon: Monster, mask: int) -> Optional[int]:
    """The otyp of the item worn in the ``mask`` slot, or None."""
    for it in mon.inventory:
        if it.owornmask & mask:
            return int(it.otyp)
    return None


# ------------------------------------------------------------
# acurr / acurrstr / extremeattr (attrib.c 1199-1293)
# ------------------------------------------------------------


def acurr(mon: Monster, i: int) -> int:
    """C: acurr(chridx) -- the EFFECTIVE value of characteristic ``i``:
    ABON + ATEMP + ABASE, plus C's special cases (gauntlets of power
    pin STR at 125, a dunce cap pins Int / Wis at 6, a nymph / amorous
    demon hero has CHA 18, Ogresmasher pins CON at 25).

    The value is CLAMPED: STR to 3..125 (the 19..125 encoding), the
    other five to 3..25.  ``rules.current_ability`` is this function's
    string-keyed front door.
    """
    tmp = abon(mon, i) + atemp(mon, i) + abase(mon, i)
    result = 0

    if i == A_STR:
        if tmp >= STR19(25) or _worn_otyp(mon, W_ARMG) == int(O.GAUNTLETS_OF_POWER):
            return STR19(25)
        return max(tmp, 3)
    elif i == A_CHA:
        nymph_form = mon.mdata is not None and mon.mdata.mlet == S_NYMPH
        if tmp < 18 and (nymph_form or mon.mnum == PM_AMOROUS_DEMON):
            result = 18
    elif i == A_CON:
        # C: u_wield_art(ART_OGRESMASHER) -> 25 -- the artifact system is
        # unported (the `artifacts` token), so the case cannot fire.
        pass
    elif i in (A_INT, A_WIS):
        if _worn_otyp(mon, W_ARMH) == int(O.DUNCE_CAP):
            result = 6

    if result == 0:  # none of the special cases applied
        result = 25 if tmp >= 25 else 3 if tmp <= 3 else tmp
    return result


def acurrstr(mon: Monster) -> int:
    """C: acurrstr() -- condense the 3..125 STR value into the 3..25
    scale the formulas read (18/01..18/31 -> 19, 18/32..18/81 -> 20,
    18/82..18/100 and 19..21 -> 21, 22..25 -> 22..25)."""
    str_ = acurr(mon, A_STR)
    if str_ <= STR18(0):  # <= 18
        return max(str_, 3)
    if str_ <= STR19(21):  # <= 121
        return 19 + str_ // 50
    return min(str_, 125) - 100


def extremeattr(mon: Monster, attrindx: int) -> bool:
    """C: extremeattr(attrindx) -- whether the value matches its max
    (or, for the pinning items, its min): the "no visible effect"
    check of an unID'd worn item."""
    lolimit, hilimit = 3, 25
    if attrindx == A_STR:
        hilimit = STR19(25)
        if _worn_otyp(mon, W_ARMG) == int(O.GAUNTLETS_OF_POWER):
            lolimit = hilimit
    elif attrindx == A_CON:
        # C: u_wield_art(ART_OGRESMASHER) -> lolimit = hilimit; the
        # artifact system is unported (the `artifacts` token).
        pass
    if attrindx in (A_INT, A_WIS):
        if _worn_otyp(mon, W_ARMH) == int(O.DUNCE_CAP):
            hilimit = lolimit = 6
    curval = acurr(mon, attrindx)
    return curval == lolimit or curval == hilimit


# ------------------------------------------------------------
# adjattrib (attrib.c 116-199)
# ------------------------------------------------------------


def adjattrib(
    world: World, ndx: int, incr: int, msgflg: int, rng
) -> Tuple[bool, List[Event]]:
    """C: adjattrib(ndx, incr, msgflg) -- adjust characteristic ``ndx``
    by ``incr``; returns C's boolean (did the effective value change)
    and the messages as events.

    ``msgflg``: positive => no message; zero => message; negative =>
    conditional (message only when a change is made).  Every successful
    change resets the exercise accumulation (AEXE) and re-runs
    ``encumber_msg`` for STR / CON.
    """
    events: List[Event] = []
    hero = world.hero
    from .props import has_property

    if has_property(world, hero, Prop.FIXED_ABIL) or not incr:
        return False, events

    if ndx in (A_INT, A_WIS) and _worn_otyp(hero, W_ARMH) == int(O.DUNCE_CAP):
        if msgflg == 0:
            events.append(
                MessageEvent("Your cap constricts briefly, then relaxes again.")
            )
        return False, events

    old_acurr = acurr(hero, ndx)
    old_abase = abase(hero, ndx)
    old_amax = amax(hero, ndx)
    set_abase(hero, ndx, old_abase + incr)
    if incr > 0:
        if abase(hero, ndx) > amax(hero, ndx):
            set_amax(hero, ndx, abase(hero, ndx))
            if amax(hero, ndx) > ATTRMAX:
                set_abase(hero, ndx, ATTRMAX)
                set_amax(hero, ndx, ATTRMAX)
        attrstr = PLUSATTR[ndx]
        abonflg = abon(hero, ndx) < 0
    else:  # incr is negative
        if abase(hero, ndx) < ATTRMIN:
            # the base has dropped below the minimum: reduce the PEAK
            # instead, by an average of half the excess (C 166-170)
            decr = _rn2(rng, ATTRMIN - abase(hero, ndx) + 1)
            set_abase(hero, ndx, ATTRMIN)
            set_amax(hero, ndx, amax(hero, ndx) - decr)
            if amax(hero, ndx) < ATTRMIN:
                set_amax(hero, ndx, ATTRMIN)
        attrstr = MINUSATTR[ndx]
        abonflg = abon(hero, ndx) > 0

    if acurr(hero, ndx) == old_acurr:
        if msgflg == 0:  # C: && flags.verbose (always on here)
            if abase(hero, ndx) == old_abase and amax(hero, ndx) == old_amax:
                events.append(
                    MessageEvent(
                        f"You're {'currently' if abonflg else 'already'} "
                        f"as {attrstr} as you can get."
                    )
                )
            else:
                events.append(
                    MessageEvent(
                        f"Your innate {ATTRNAME[ndx]} has "
                        f"{'improved' if incr > 0 else 'declined'}."
                    )
                )
        return False, events

    # any successful change resets the abuse / exercise level
    set_aexe(hero, ndx, 0)
    if msgflg <= 0:
        very = "very " if (incr > 1 or incr < -1) else ""
        events.append(MessageEvent(f"You feel {very}{attrstr}!"))
    if ndx in (A_STR, A_CON):
        from .pickup import encumber_msg

        events += encumber_msg(world)
    return True, events


# ------------------------------------------------------------
# gainstr / losestr / poison_strdmg / poisontell (202-313)
# ------------------------------------------------------------


def gainstr(world: World, otmp, incr: int, givemsg: bool, rng) -> List[Event]:
    """C: gainstr(otmp, incr, givemsg) -- strength gain (the potion of
    gain ability / the unicorn horn's arm).  ``incr`` 0 draws the
    amount: below 18 a ``rn2(4) ? 1 : rnd(6)``, below 18/85 a
    ``rnd(10)``, else 1.  A cursed ``otmp`` flips the sign."""
    hero = world.hero
    num = incr
    if not num:
        if abase(hero, A_STR) < 18:
            num = 1 if _rn2(rng, 4) else _rnd(rng, 6)
        elif abase(hero, A_STR) < STR18(85):
            num = _rnd(rng, 10)
        else:
            num = 1
    cursed = otmp is not None and otmp.cursed
    _, events = adjattrib(
        world, A_STR, -num if cursed else num, -1 if givemsg else 1, rng
    )
    return events


def losestr(world: World, num: int, knam: Optional[str], k_format, rng) -> List[Event]:
    """C: losestr(num, knam, k_format) -- strength loss, may kill.

    While the base STR is pushed below the minimum the excess is paid
    in HP damage (``rn1(4, 3)`` per point, C 232-237); the max HP is
    then reduced (never below ``minuhpmax(1)``), and the remaining
    ``num`` goes through ``adjattrib``.

    ``knam`` / ``k_format`` are C's killer-reason pair: the port's
    DeathEvent carries the source string only, so ``knam`` is the
    killer name (the default "terminal frailty" when empty).
    """
    events: List[Event] = []
    hero = world.hero
    from .rules import apply_damage, is_polymorphed

    uhpmin = minuhpmax(hero, 1)
    waspolyd = is_polymorphed(hero)
    ustr = abase(hero, A_STR) - num
    if num <= 0 or abase(hero, A_STR) < ATTRMIN:
        return events  # C: impossible() arm

    dmg = 0
    while ustr < ATTRMIN:
        ustr += 1
        num -= 1
        dmg += _rn1(rng, 4, 3)  # 3..6 per point of excess loss
    if dmg:
        # in case damage is fatal and the caller supplied no reason
        if not knam:
            knam = "terminal frailty"
        events += apply_damage(
            world, hero.id, dmg, DamageType.MELEE, knam, message=False
        )
        if is_polymorphed(hero):
            # still poly'd: reduce the form's max HP, never below 1
            setuhpmax(world, hero, max(hero.max_hp - dmg, 1), False)
        elif not waspolyd:
            # not polymorphed now and didn't rehumanize: reduce uhpymax,
            # never below uhpmin
            if hero.max_hp > uhpmin:
                setuhpmax(world, hero, max(hero.max_hp - dmg, uhpmin), False)
    # 'num' could have been reduced to 0 in the minimum-strength loop
    if num > 0 and (is_polymorphed(hero) or not waspolyd):
        _, ev = adjattrib(world, A_STR, -num, 1, rng)
        events += ev
    return events


def poison_strdmg(
    world: World, strloss: int, dmg: int, knam: Optional[str], k_format, rng
) -> List[Event]:
    """C: poison_strdmg(strloss, dmg, knam, k_format) -- combined
    strength loss and damage from some poisons."""
    from .rules import apply_damage

    hero = world.hero
    events = losestr(world, strloss, knam, k_format, rng)
    events += apply_damage(
        world, hero.id, dmg, DamageType.POISON, knam or "poison", message=False
    )
    return events


def poisontell(world: World, typ: int, exclaim: bool) -> List[Event]:
    """C: poisontell(typ, exclaim) -- the feedback for attribute loss
    due to poisoning ("You feel weaker!" / "Your brain is on fire.")."""
    hero = world.hero
    tails = {
        A_STR: ("You feel ", "weaker"),
        A_INT: ("Your ", "brain is on fire"),
        A_WIS: ("Your ", "judgement is impaired"),
        A_DEX: ("Your ", "muscles won't obey you"),
        A_CON: ("You feel ", "very sick"),
        A_CHA: ("You ", "break out in hives"),
    }
    prefix, msg = tails[typ]
    # the fixed-value phrasings (gauntlets of power / Ogresmasher's CON)
    if typ == A_STR and acurr(hero, A_STR) == STR19(25):
        msg = "innately weaker"
    elif typ == A_CON and acurr(hero, A_CON) == 25:
        msg = "sick inside"
    return [MessageEvent(f"{prefix}{msg}{'!' if exclaim else '.'}")]


# ------------------------------------------------------------
# Luck (410-451)
# ------------------------------------------------------------


def change_luck(mon: Monster, n: int) -> None:
    """C: change_luck(n) -- add ``n`` to the hero's luck, clamped to
    LUCKMIN..LUCKMAX."""
    you(mon).uluck += n
    if you(mon).uluck < 0 and you(mon).uluck < LUCKMIN:
        you(mon).uluck = LUCKMIN
    if you(mon).uluck > 0 and you(mon).uluck > LUCKMAX:
        you(mon).uluck = LUCKMAX


def confers_luck(item) -> bool:
    """C: confers_luck(obj) (artifact.c 526-533) -- a luckstone (or a
    luck-conferring artifact: the artifact system is unported)."""
    return int(item.otyp) == int(O.LUCKSTONE)


def stone_luck(mon: Monster, include_uncursed: bool = True) -> int:
    """C: stone_luck(include_uncursed) -- the sign of the luck stones
    carried (blessed +1 each, cursed -1 each; uncursed count only when
    ``include_uncursed``)."""
    bonchance = 0
    for it in mon.inventory:
        if confers_luck(it):
            if it.cursed:
                bonchance -= it.quan
            elif it.blessed or include_uncursed:
                bonchance += it.quan
    return sgn(bonchance)


def set_moreluck(mon: Monster) -> None:
    """C: set_moreluck() -- recompute the luckstone bonus (C's
    ``u.moreluck``: LUCKADD with a luckstone, -LUCKADD with a cursed
    one, 0 otherwise)."""
    luckbon = stone_luck(mon, True)
    carrying_stone = any(confers_luck(it) for it in mon.inventory)
    if not luckbon and not carrying_stone:
        you(mon).moreluck = 0
    elif luckbon >= 0:
        you(mon).moreluck = LUCKADD
    else:
        you(mon).moreluck = -LUCKADD


# ------------------------------------------------------------
# restore_attrib (454-484)
# ------------------------------------------------------------


def restore_attrib(world: World, rng=None) -> List[Event]:
    """C: restore_attrib() -- the ATEMP countdown (C marks the routine
    "not used": moveloop called it every turn but ATIME is never set
    non-zero by the current game -- kept for the C shape).

    Draw-free.  Returns the encumber_msg events when anything moved."""
    hero = world.hero
    from .props import has_property

    moved = False
    for i in range(A_MAX):
        equilibrium = (
            -1
            if (i == A_STR and int(you(hero).uhs) >= int(HungerState.WEAK))
            or (i == A_DEX and has_property(world, hero, Prop.WOUNDED_LEGS))
            else 0
        )
        if atemp(hero, i) != equilibrium and atime(hero, i) != 0:
            set_atime(hero, i, atime(hero, i) - 1)
            if atime(hero, i) == 0:
                set_atemp(hero, i, atemp(hero, i) + (-1 if atemp(hero, i) > 0 else 1))
                moved = True
                if atemp(hero, i):
                    set_atime(hero, i, 100 // acurr(hero, A_CON))
    if moved:
        from .pickup import encumber_msg

        return encumber_msg(world)
    return []


# ------------------------------------------------------------
# The exercise system (486-677)
# ------------------------------------------------------------


def exercise(world: World, i: int, inc_or_dec: bool, rng) -> List[Event]:
    """C: exercise(i, inc_or_dec) -- one exercise (TRUE) or abuse
    (FALSE) tick of characteristic ``i``.

    The law of diminishing returns (part I): the accumulation is only
    touched while ``abs(AEXE(i)) < AVAL``; a gain rolls ``rn2(19) >
    ACURR(i)`` (harder at higher values), a loss ``-rn2(2)`` (even at
    all levels).  Int and Cha cannot be exercised; a polymorphed hero
    can only exercise Wis.

    Draws exactly one draw per call (unless the AVAL cap or a gate
    returns first).  The STR / CON calls re-run ``encumber_msg`` (C's
    ``svm.moves > 0`` gate is always true at the per-turn call site).
    """
    hero = world.hero
    from .rules import is_polymorphed

    if i in (A_INT, A_CHA):
        return []  # can't exercise these
    if is_polymorphed(hero) and i != A_WIS:
        return []

    if abs(aexe(hero, i)) < AVAL:
        if inc_or_dec:
            set_aexe(
                hero, i, aexe(hero, i) + (1 if _rn2(rng, 19) > acurr(hero, i) else 0)
            )
        else:
            set_aexe(hero, i, aexe(hero, i) - _rn2(rng, 2))
    if i in (A_STR, A_CON):
        from .pickup import encumber_msg

        return encumber_msg(world)
    return []


def exerper(world: World, rng) -> List[Event]:
    """C: exerper() -- the periodic accumulations: the hunger / encum-
    brance checks every 10th move, the status checks every 5th.

    (The Monk role's Wis exercise arms are the role system's -- the
    `roles` token.)
    """
    events: List[Event] = []
    hero = world.hero
    from .invent import (
        EXT_ENCUMBER,
        HVY_ENCUMBER,
        MOD_ENCUMBER,
        near_capacity,
    )
    from .props import has_property

    moves = world.turn + 1  # C's svm.moves for the turn being played

    if not moves % 10:
        # hunger checks (C computes the state from u.uhunger)
        h = you(hero).uhunger
        if h > 1000:
            hs = HungerState.SATIATED
        elif h > 150:
            hs = HungerState.NOT_HUNGRY
        elif h > 50:
            hs = HungerState.HUNGRY
        elif h > 0:
            hs = HungerState.WEAK
        else:
            hs = HungerState.FAINTING
        if hs == HungerState.SATIATED:
            events += exercise(world, A_DEX, False, rng)
        elif hs == HungerState.NOT_HUNGRY:
            events += exercise(world, A_CON, True, rng)
        elif hs == HungerState.WEAK:
            events += exercise(world, A_STR, False, rng)
        elif hs in (HungerState.FAINTING, HungerState.FAINTED):
            events += exercise(world, A_CON, False, rng)

        # encumbrance checks
        cap = near_capacity(hero)
        if cap == MOD_ENCUMBER:
            events += exercise(world, A_STR, True, rng)
        elif cap == HVY_ENCUMBER:
            events += exercise(world, A_STR, True, rng)
            events += exercise(world, A_DEX, False, rng)
        elif cap == EXT_ENCUMBER:
            events += exercise(world, A_DEX, False, rng)
            events += exercise(world, A_CON, False, rng)

    if not moves % 5:
        # status checks
        if has_property(world, hero, Prop.CLAIRVOYANT):
            events += exercise(world, A_WIS, True, rng)
        if has_property(world, hero, Prop.REGENERATION):
            events += exercise(world, A_STR, True, rng)
        if has_property(world, hero, Prop.SICK) or has_property(
            world, hero, Prop.VOMITING
        ):
            events += exercise(world, A_CON, False, rng)
        if is_confused(hero) or is_hallucinating(hero):
            events += exercise(world, A_WIS, False, rng)
        if (
            (has_property(world, hero, Prop.WOUNDED_LEGS) and you(hero).usteed is None)
            or has_property(world, hero, Prop.FUMBLING)
            or is_stunned(hero)
        ):
            events += exercise(world, A_DEX, False, rng)
    return events


def exerchk(world: World, rng) -> List[Event]:
    """C: exerchk() -- the per-turn attribute check (allmain.c 357).

    Runs ``exerper`` every turn; when ``moves >= next_attrib_check``
    (World.next_attrib_check, C's svc.context.next_attrib_check, first
    set to 600) and the hero is not multi-acting, rolls each
    accumulated characteristic against the law of diminishing returns
    (part III): ``rn2(AVAL) > abs(ax) * 2/3`` (Wis: ``abs(ax)``) skips
    the change; a success is ``adjattrib(i, +-1, -1)`` plus the
    "You must have been ..." line.  The accumulation then halves
    (``(abs(ax) / 2) * mod_val``) and the next check is
    ``rn1(200, 800)`` moves away.
    """
    events: List[Event] = []
    hero = world.hero
    from .rules import is_polymorphed

    events += exerper(world, rng)

    moves = world.turn + 1
    if moves >= world.next_attrib_check and world.occupation is None:
        for i in range(A_MAX):
            ax = aexe(hero, i)
            if not ax:
                continue  # nothing to do here (Int / Cha always land here)
            mod_val = sgn(ax)
            lolim = ATTRMIN
            hilim = min(ATTRMAX, 18)
            skip = False
            if ax < 0:
                if abase(hero, i) <= lolim:
                    skip = True
            elif abase(hero, i) >= hilim:
                skip = True
            if not skip and is_polymorphed(hero) and i != A_WIS:
                skip = True  # can't exercise non-Wisdom while polymorphed
            if not skip:
                lim = abs(ax) if i == A_WIS else abs(ax) * 2 // 3
                if _rn2(rng, AVAL) > lim:
                    skip = True
            if not skip:
                changed, ev = adjattrib(world, i, mod_val, -1, rng)
                events += ev
                if changed:
                    ax = 0  # a successful change zeroes the accumulation
                    events.append(
                        MessageEvent(
                            f"You {'must have been' if mod_val > 0 else 'haven’t been'} "
                            f"{EXERTEXT[i][0 if mod_val > 0 else 1]}."
                        )
                    )
            # the accumulation halves (C's platform-independent form)
            set_aexe(hero, i, (abs(ax) // 2) * mod_val)
        world.next_attrib_check += _rn1(rng, 200, 800)
    return events


# ------------------------------------------------------------
# The attribute initialisers (681-776)
# ------------------------------------------------------------


def rnd_attr(world: World, rng) -> int:
    """C: rnd_attr() (attrib.c 681-692) -- a random characteristic
    index, weighted by the role's attr distribution (gu.urole.
    attrdist); A_MAX when the roll falls past the last bucket."""
    x = _rn2(rng, 100)
    dist = ROLES[world.hero_role].attrdist
    i = 0
    while i < A_MAX:
        x -= dist[i]
        if x < 0:
            break
        i += 1
    return i


def init_attr_role_redist(world: World, rng, np: int, addition: bool) -> int:
    """C: init_attr_role_redist() (attrib.c 698-719) -- add or
    subtract |np| points from random attributes (the base AND the peak
    move together).  Returns the left-over points."""
    hero = world.hero
    tryct = 0
    adj = 1 if addition else -1
    while (np > 0 if addition else np < 0) and tryct < 100:
        i = rnd_attr(world, rng)
        if i >= A_MAX or (
            abase(hero, i) >= ATTRMAX if addition else abase(hero, i) <= ATTRMIN
        ):
            tryct += 1
            continue
        tryct = 0
        set_abase(hero, i, abase(hero, i) + adj)
        set_amax(hero, i, amax(hero, i) + adj)
        np -= adj
    return np


def init_attr(world: World, rng, np: int) -> None:
    """C: init_attr(np) (attrib.c 722-737) -- allocate the hero's
    initial characteristics: every attribute starts at the role's
    attrbase (base and peak), then the leftover points are
    distributed (up, then down if we went over)."""
    hero = world.hero
    base = ROLES[world.hero_role].attrbase
    for i in range(A_MAX):
        set_abase(hero, i, base[i])
        set_amax(hero, i, base[i])
        set_atemp(hero, i, 0)
        set_atime(hero, i, 0)
        np -= base[i]

    np = init_attr_role_redist(world, rng, np, True)
    # if we went over, remove points
    init_attr_role_redist(world, rng, np, False)


def redist_attr(world: World, rng) -> None:
    """C: redist_attr() -- the polymorph attribute redistribution: each
    non-Int/Wis peak moves by ``rn2(5) - 2`` (clamped to ATTRMIN..ATTRMAX)
    and the base follows proportionally."""
    hero = world.hero
    for i in range(A_MAX):
        if i in (A_INT, A_WIS):
            continue  # polymorphing doesn't change your mind
        tmp = amax(hero, i)
        set_amax(hero, i, amax(hero, i) + (_rn2(rng, 5) - 2))
        if amax(hero, i) > ATTRMAX:
            set_amax(hero, i, ATTRMAX)
        if amax(hero, i) < ATTRMIN:
            set_amax(hero, i, ATTRMIN)
        set_abase(hero, i, abase(hero, i) * amax(hero, i) // tmp)
        if abase(hero, i) < ATTRMIN:
            set_abase(hero, i, ATTRMIN)


def vary_init_attr(world: World, rng) -> List[Event]:
    """C: vary_init_attr() -- the minor starting variation: each
    characteristic has a 1-in-20 chance of a `rn2(7) - 2` adjustment
    (biased), then the peak is pulled down to the base if it was
    lowered."""
    events: List[Event] = []
    hero = world.hero
    for i in range(A_MAX):
        if not _rn2(rng, 20):
            xd = _rn2(rng, 7) - 2
            _, ev = adjattrib(world, i, xd, 1, rng)
            events += ev
            if abase(hero, i) < amax(hero, i):
                set_amax(hero, i, abase(hero, i))
    return events


# ------------------------------------------------------------
# The hp-max family (1146-1194)
# ------------------------------------------------------------


def minuhpmax(mon: Monster, altmin: int) -> int:
    """C: minuhpmax(altmin) -- the floor for the hero's max HP: the
    level, or ``altmin`` when that is higher (life saving: 10)."""
    if altmin < 1:
        altmin = 1
    return max(you(mon).ulevel, altmin)


def setuhpmax(world: World, mon: Monster, newmax: int, even_when_polyd: bool) -> None:
    """C: setuhpmax(newmax, even_when_polyd) -- update the hero's max
    HP (and clamp the current HP to it), keeping ``uhppeak``.

    The port keeps ONE hp pair (Monster.hp / max_hp; the polymorph
    module's decision), so C's Upolyd ``u.mhmax`` / ``u.mh`` branch
    collapses onto the same write.
    """
    from .rules import is_polymorphed

    if not is_polymorphed(mon) or even_when_polyd:
        if newmax != mon.max_hp:
            mon.max_hp = newmax
            if mon.max_hp > you(mon).uhppeak:
                you(mon).uhppeak = mon.max_hp
        if mon.hp > mon.max_hp:
            mon.hp = mon.max_hp
    else:  # Upolyd: the one hp pair stands in for u.mhmax / u.mh
        if newmax != mon.max_hp:
            mon.max_hp = newmax
        if mon.hp > mon.max_hp:
            mon.hp = mon.max_hp


def adjuhploss(world: World, mon: Monster, loss: int, olduhp: int) -> int:
    """C: adjuhploss(loss, olduhp) -- called after setuhpmax() when
    damage is pending: if the max-HP reduction already cut the current
    HP, recalculate the pending loss so it is not counted twice.  Never
    below 1."""
    if mon.hp < olduhp:
        loss -= olduhp - mon.hp
    return max(loss, 1)


# ------------------------------------------------------------
# The alignment record (1297-1316)
# ------------------------------------------------------------


def adjalign(world: World, n: int) -> None:
    """C: adjalign(n) -- move the hero's alignment record by ``n``,
    bounded above by ALIGNLIM (C 1311-1315); a negative move also
    raises the ``abuse`` counter.

    C's ``adj_erinys(newabuse)`` (the demon-lord summons that ride a
    growing abuse count) is not ported (no demon-lord machinery).
    """
    hero = world.hero
    if n == 0:
        return
    newalign = you(hero).ualign_record + n
    if n < 0:
        newabuse = you(hero).ualign_abuse - n
        if newalign < you(hero).ualign_record:
            you(hero).ualign_record = newalign
        if newabuse > you(hero).ualign_abuse:
            you(hero).ualign_abuse = newabuse
            # C: adj_erinys(newabuse) -- no demon-lord system yet
    elif newalign > you(hero).ualign_record:
        you(hero).ualign_record = newalign
        lim = alignlim(world)
        if you(hero).ualign_record > lim:
            you(hero).ualign_record = lim


def alignlim(world: World) -> int:
    """C: ALIGNLIM (align.h 17) -- the alignment-record ceiling:
    10 + svm.moves / 200."""
    return 10 + (world.turn + 1) // 200


# ------------------------------------------------------------
# RNG adapters (the port's 0-based house rule)
# ------------------------------------------------------------


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return _rn2(rng, n) + 1


def _rn1(rng, n: int, off: int) -> int:
    """C ``rn1(n, off)``: rn2(n) + off."""
    return _rn2(rng, n) + off


__all__ = [
    "A_STR",
    "A_INT",
    "A_WIS",
    "A_DEX",
    "A_CON",
    "A_CHA",
    "A_MAX",
    "AVAL",
    "LUCKADD",
    "LUCKMAX",
    "LUCKMIN",
    "ATTRMIN",
    "ATTRMAX",
    "STR18",
    "STR19",
    "ABILITY_INDEX",
    "abase",
    "set_abase",
    "amax",
    "set_amax",
    "aexe",
    "set_aexe",
    "atemp",
    "set_atemp",
    "atime",
    "set_atime",
    "abon",
    "luck",
    "acurr",
    "acurrstr",
    "extremeattr",
    "adjattrib",
    "gainstr",
    "losestr",
    "poison_strdmg",
    "poisontell",
    "change_luck",
    "confers_luck",
    "stone_luck",
    "set_moreluck",
    "restore_attrib",
    "exercise",
    "exerper",
    "exerchk",
    "rnd_attr",
    "init_attr_role_redist",
    "init_attr",
    "redist_attr",
    "vary_init_attr",
    "minuhpmax",
    "setuhpmax",
    "adjuhploss",
    "adjalign",
    "alignlim",
]
