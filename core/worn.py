"""Worn equipment: the hero's armor slots and the AC computation
(port of src/do_wear.c's AC half + the slot half of src/worn.c /
src/invent.c + the armor macros of include/obj.h + include/prop.h).

The worn state is the C mechanism: every item carries an
``Item.owornmask`` (prop.h bitmask), and the slot occupant is found by
scanning the carrier's inventory for the mask --
``which_armor()``/``setworn()`` over the list, exactly C's
``which_armor()``/``setworn()`` over ``minvent``/``worn[]``.  One
mechanism for hero and (future) monsters; there are no per-slot
fields on the monster.

``Monster.ac`` is the BASE (body) armor class (C: ``mons[u.umonnum].ac``);
the effective AC is computed, never cached: ``uac()`` is C's
``find_ac()`` computation (base - the ARM_BONUS of the seven armor
slots - the spe of worn rings of protection - 2 for a worn amulet of
guarding - intrinsic/spell Protection), clamped to +/-AC_MAX (99,
you.h).  Gear changes and the next query agree by construction.

Included (implemented and tested):

- the obj.h armor predicates (is_armor / is_suit / is_cloak / is_shirt /
  is_helmet / is_shield / is_gloves / is_boots) as otyp-range checks
  over the fine identity (core.objects.OBJECTS keeps the C numbering);
- ``armor_slot`` -- the W_* bit of an armor item from its oc_armcat
  (C: the wornmask() macro, armor branch), 0 for non-armor;
- ``setworn`` / ``setnotworn`` (C worn.c, over the inventory scan),
  ``which_armor`` (C worn.c), ``wearing_armor`` / ``is_worn``
  (C invent.c);
- ``arm_bonus`` (C hack.h ARM_BONUS), ``ac_bonus`` (the find_ac gear
  sum), ``uac`` (C find_ac minus the AC_VALUE randomisation),
  ``find_mac`` (C worn.c find_mac -- the monster-side AC a thrown
  object or a beam has to beat), ``ac_value`` (C hack.h AC_VALUE --
  the single auditable draw for negative AC);
- donning / doffing (Phase 2 of PLAN-ARMOR.md): ``can_wear`` (C
  canwearobj + the accessory checks of accessory_or_armor_on),
  ``dowear`` (C dowear/doputon -> accessory_or_armor_on),
  ``dotakeoff`` (C dotakeoff/doremring -> armor_or_accessory_off +
  the select_off subset);
- erosion / armour destruction (Phase 4 of PLAN-ARMOR.md): the
  ``ERODE_*`` / ``EF_*`` / ``ER_*`` constants and ``MAX_ERODE``
  (obj.h), the material predicates (``is_flammable`` / ``is_rottable``
  / ``is_rustprone`` / ``is_crackable`` / ``is_corrodeable`` /
  ``is_damageable``, obj.h + mkobj.c), ``erosion_matters`` (objnam.c),
  ``is_metallic`` / ``hard_helmet`` (objclass.h / do_wear.c),
  ``obj_erode_type`` (do_wear.c), ``erode_obj`` (the hero-facing
  subset of trap.c: grease protection, the blessed 1/4 resistance,
  the oeroded / oeroded2 counters, destruction at MAX_ERODE with slot
  clearing), ``erode_armor`` (uhitm.c: the rust / acid / rot 5-way
  pick), ``burnarmor`` (trap.c: the fire-trap 5-way pick),
  ``disintegrate_arm`` / ``destroy_arm`` (do_wear.c: the destroy-
  armor scroll -- called from core.scrolls._seffect_destroy_armor).  The
  AC / damage effect of erosion is free: ``arm_bonus`` caps the bonus by
  ``greatest_erosion`` and ``uac`` is computed on every query.
- monster armour (Wave 147 -- PLAN-ARMOR.md §5, the last piece of
  PLAN-MAKEMON phase E): ``m_dowear`` (C worn.c 756-796) +
  ``_m_dowear_type`` (798-1002) -- a monster puts on the best piece of
  each armour category its kit holds (the slot bits go through
  ``setworn``, so ``find_mac`` reads them), with C's form gates, the
  amulet arm, the mummy-wrapping size rule, the horned-form and
  racial-exception gates, the auto-curse, and the ``extra_pref``
  speed-boots bias; plus the obj.h helpers it reads (``is_elven_armor``
  / ``is_flimsy`` / ``wrapping_allowed``).  The only caller is
  makemon's funnel (C 1445, creation=TRUE).
 - the per-type side effects (PLAN-EQUIPMENT phase B wave B1):
   ``toggle_stealth`` / ``toggle_displacement``, the 16
   ``<Type>_on`` / ``<Type>_off`` (Boots / Cloak / Helmet / Gloves /
   Shield / Shirt / Armor / Amulet), ``dragon_armor_handling``,
   ``Armor_gone`` / ``Ring_gone``, ``adj_abon`` (the C
   ``adjust_attrib`` discovery half), ``fingers_or_gloves``, the
   ``cantweararm`` / racial-exception body check, and the
   ``welded`` predicate.

STUBs (raise ``NotImplementedError``; the fill-in replaces a stub, not
a call site -- the C API surface stays visible):

- the per-type ``<Type>_on()`` / ``<Type>_off()`` side effects
  (Boots / Cloak / Helmet / Shield / Shirt / Gloves / Armor / Amulet /
  Ring) landed with PLAN-EQUIPMENT phase B wave B1 (do_wear.c
  105-1189, 1222-1458): the ``_type_on`` / ``_type_off`` dispatch
  runs the per-otyp switch after ``setworn`` / after the slot clear,
  through the phase-A props writers, with the computed-not-cached
  prop derivation (the worn mask is the state).  The ring stealth /
  invisibility tails and the blindfold slot are wave B2;
- ``stop_donning`` -- the multi-turn don/doff occupation
  (PLAN-ARMOR.md phase 5).  The welded-weapon machinery left with
  PLAN-DROP phase C in core.wield (welded / weldmsg), and the 'A'
  take-off-all command (takeoff_order / count_worn_stuff /
  doddoremarm / inaccessible_equipment) landed with PLAN-DROP phase F:
  a one-turn loop over C's takeoff_order, each step a dotakeoff (or
  the C weapon-slot branch), and a cursed item reports and the loop
  continues -- C's doddoremarm does not abort.

Simplifications (documented, not bugs):

- Donning / doffing consumes one turn each (PLAN-ARMOR.md decision 4);
  C's ``oc_delay`` occupations (nomul / set_occupation) are not
  modelled.  Failed commands also consume a turn (consistent with the
  quaff / cast behaviour).
- Ring hand selection: the left hand is filled first, then the right
  (C asks "Which ring-finger, Right or Left?" when both are free; the
  console UI has no prompt machinery).
- Refusal / layering messages quote the WORN item's full name
  ("...over your leather cloak.") where C quotes a simple-name word
  (cloak_simple_name / suit_simple_name).
- The form checks of canwearobj (verysmall / nohands / horns / hooves)
  LANDED with the polymorph wave's phase E (Wave 133; can_wear's
  docstring).  Still dropped, not faked: C's cantweararm / racial-
  exception body checks, the Glib (slippery fingers) and two-weapon
  checks (no intrinsics / twoweap), the foot-trap boots arm and the
  gloves-vs-welded-weapon arms (no welded weapons since PLAN-DROP
  phase C) -- see the SKIP rows at the canwearobj call sites.
- The ``cursed()`` block applies to armor only (C calls cursed() from
  armoroff(); cursed rings are removable in C -- no welded weapons in
  the subset).
- The ``u.uprops[]`` extrinsic / blocked / artifact bookkeeping of C
  setworn() is not modelled (no intrinsic system yet); the AC effect
  of gear is covered by the computed uac().
- Erosion messages (erode_obj) are hero-only: C's vismon / visobj
  branches (monster-carried / floor-item visibility) are dropped, and
  the monster-carried case is unreachable anyway (mon.c port,
  decision 9).  EF_PAY (``costly_alteration``) is accepted but ignored:
  the shop landed with Wave 5's 4a-4d, but ``mkobj.costly_alteration``
  is still unported:
  SKIP: mkobj.c 750-826 — needs shop — the EF_PAY billing (the named skip lives in mkobj's docstring)
  C's early
  ER_NOTHING for a FIRE_RES / ACID_RES hero and the rknown
  identification split of the oerodeproof test are skipped (phase 5 /
  identification ports).

Named skips -- the deferred surface of the STUBs above (every span
verified against nethack_index/symbols/do_wear.json; the prop-system
port replaces each row with code, per PLAN-ARMOR.md decision 7):

SKIP: do_wear.c 1687-1727 -- needs occupation -- stop_donning's multi-turn don/doff abort (the port's don/doff are one-turn; PLAN-ARMOR.md phase 5)
SKIP: do_wear.c 2119-2135 -- needs trap-type -- the foot-trap boots arm (the beartrap / infloor / lava / buried-ball refusal lines)
SKIP: do_wear.c 2143-2154 -- needs welded-weapon -- the Glib and welded-gloves arms (welded machinery left with PLAN-DROP phase C)


Phase-0 residue rows (PLAN-EQUIPMENT phase 0 -- the do_wear.c /
worn.c functions with no row yet, spans verified against
nethack_index/symbols/do_wear.json and worn.json; the ported and
folded names carry no row):

SKIP: do_wear.c 1538-1684 -- needs occupation -- set_wear / donning / doffing / cancel_doff / cancel_don (the multi-turn don/doff; phase C)
SKIP: do_wear.c 1861-1870 -- needs doff-wear -- ia_dotakeoff (the interact take-off callback; phase C)
SKIP: do_wear.c 2016-2020 -- needs doff-wear -- already_wearing2 (the worn-mask gate; phase C)
SKIP: do_wear.c 2527-2627 -- needs doff-wear -- glibr (the slippery-fingers drop; phase C)
SKIP: do_wear.c 2656-2692 -- needs doff-wear -- stuck_ring / unchanger (the item-loss pair; phase C)
SKIP: do_wear.c 2989-3010 -- needs menu -- better_not_take_that_off (the take-off-all refusal; phase C)
SKIP: do_wear.c 3061-3138 -- needs menu -- remarm_swapwep / menu_remarm (the take-off-all menu; phase C)
SKIP: do_wear.c 3403-3461 -- needs doff-wear -- equip_ok / puton_ok / remove_ok (the getobj ok-callbacks; phase C)
SKIP: worn.c 49-69 -- needs worn-gear -- recalc_telepat_range (You.unblind_telepat_range; phase D)
SKIP: worn.c 187-471 -- needs worn-gear -- the slot algebra: allunworn / wearmask_to_obj / wornmask_to_armcat / armcat_to_wornmask / wearslot / check_wornmask_slots (phase D)
SKIP: worn.c 578-712 -- needs worn-gear -- update_mon_extrinsics (Monster.mextrinsics; phase D)
SKIP: worn.c 1039-1051 -- needs worn-gear -- m_lose_armor (phase D)
SKIP: worn.c 1054-1174 -- needs worn-gear -- the bypass list: clear_bypass / clear_bypasses / bypass_obj / bypass_objlist / nxt_unbypassed_obj / nxt_unbypassed_loot (phase D)
SKIP: worn.c 1176-1335 -- needs worn-gear -- mon_break_armor (phase D)
SKIP: worn.c 1376-1417 -- needs worn-gear -- extract_from_minvent (phase D)
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import DiscoveryEvent, Event, MessageEvent
from . import invent
from .items import wielded_of
from .objnam import xname
from .mondata import (
    S_CENTAUR,
    S_MUMMY,
    cantweararm,
    has_horns,
    humanoid,
    is_animal,
    mindless,
    nohands,
    noncorporeal,
    num_horns,
    slithy,
    verysmall,
)
from .monst import PM_NAMES
from .monst_defs import MFAST, MSLOW, MZ_HUGE, MZ_HUMAN, MZ_SMALL
from .objects import (
    ARM_BOOTS,
    ARM_CLOAK,
    ARM_GLOVES,
    ARM_HELM,
    ARM_SHIELD,
    ARM_SHIRT,
    ARM_SUIT,
    FIRST_AMULET,
    LAST_AMULET,
    Material,
    ObjClass,
    OBJECTS,
    ObjType,
    Prop,
    W_AMUL,
    W_ARM,
    W_ARMC,
    W_ARMF,
    W_ARMG,
    W_ARMH,
    W_ARMOR,
    W_ACCESSORY,
    W_ARMS,
    W_ARMU,
    W_QUIVER,
    W_SWAPWEP,
    W_WEAPONS,
    W_RING,
    W_RINGL,
    W_RINGR,
    W_TOOL,
    W_WEP,
)
from .props import (
    add_timeout,
    clear_intrinsic,
    has_property,
    set_timeout,
    timeout_left,
)
from .rings import ring_on, ring_off
from .rules import process_events
from .types import (
    Monster,
    World,
    you,
)
from .weapon import bimanual, greatest_erosion, is_weptool

O = ObjType  # noqa: E741  (the C-style O shorthand for the ObjType table)

# you.h
AC_MAX = 99  # abs(u.uac) <= 99; likewise for monster AC

# C: the ring / amulet otyp ranges (obj.h is_ring / is_amulet)
_RING_FIRST = O.RIN_ADORNMENT.value
_RING_LAST = O.RIN_PROTECTION_FROM_SHAPE_CHAN.value
_AMULET_FIRST = FIRST_AMULET
_AMULET_LAST = LAST_AMULET


# ------------------------------------------------------------
# The armor predicates (C: include/obj.h macros)
# ------------------------------------------------------------


def _otyp(item) -> int:
    """The fine object type (C: otmp->otyp); 0 = not fine."""
    return int(getattr(item, "otyp", 0))


def _range(item, first: ObjType, last: ObjType) -> bool:
    o = _otyp(item)
    return int(first.value) <= o <= int(last.value)


def is_armor(item) -> bool:
    """C: is_armor -- the otyp range ELVEN_LEATHER_HELM ..
    LEVITATION_BOOTS."""
    return _range(item, O.ELVEN_LEATHER_HELM, O.LEVITATION_BOOTS)


def is_suit(item) -> bool:
    """C: is_suit -- the otyp range GRAY_DRAGON_SCALE_MAIL ..
    LEATHER_JACKET (the armor category ARM_SUIT)."""
    return _range(item, O.GRAY_DRAGON_SCALE_MAIL, O.LEATHER_JACKET)


def is_shirt(item) -> bool:
    """C: is_shirt -- the otyp range HAWAIIAN_SHIRT .. T_SHIRT."""
    return _range(item, O.HAWAIIAN_SHIRT, O.T_SHIRT)


def is_cloak(item) -> bool:
    """C: is_cloak -- the otyp range MUMMY_WRAPPING ..
    CLOAK_OF_DISPLACEMENT."""
    return _range(item, O.MUMMY_WRAPPING, O.CLOAK_OF_DISPLACEMENT)


def is_helmet(item) -> bool:
    """C: is_helmet -- the otyp range ELVEN_LEATHER_HELM ..
    HELM_OF_TELEPATHY."""
    return _range(item, O.ELVEN_LEATHER_HELM, O.HELM_OF_TELEPATHY)


def is_shield(item) -> bool:
    """C: is_shield -- the otyp range SMALL_SHIELD ..
    SHIELD_OF_REFLECTION."""
    return _range(item, O.SMALL_SHIELD, O.SHIELD_OF_REFLECTION)


def is_gloves(item) -> bool:
    """C: is_gloves -- the otyp range LEATHER_GLOVES ..
    GAUNTLETS_OF_DEXTERITY."""
    return _range(item, O.LEATHER_GLOVES, O.GAUNTLETS_OF_DEXTERITY)


def is_boots(item) -> bool:
    """C: is_boots -- the otyp range LOW_BOOTS .. LEVITATION_BOOTS."""
    return _range(item, O.LOW_BOOTS, O.LEVITATION_BOOTS)


# ------------------------------------------------------------
# The slot machinery (C: src/worn.c over the inventory)
# ------------------------------------------------------------

# C: the wornmask() macro, armor branch (oc_armcat -> W_* bit)
_ARMCAT_TO_MASK = {
    ARM_SUIT: W_ARM,
    ARM_CLOAK: W_ARMC,
    ARM_HELM: W_ARMH,
    ARM_SHIRT: W_ARMU,
    ARM_BOOTS: W_ARMF,
    ARM_GLOVES: W_ARMG,
    ARM_SHIELD: W_ARMS,
}


def armor_slot(item) -> int:
    """The W_* slot bit of an armor item from its oc_armcat
    (C: the wornmask() macro, armor branch); 0 for non-armor and for
    items without a fine identity."""
    o = _otyp(item)
    if not o or not is_armor(item):
        return 0
    return _ARMCAT_TO_MASK.get(int(OBJECTS[o].subtyp), 0)


def setworn(mon: Monster, item, mask: int) -> None:
    """C: setworn (src/worn.c), over the inventory scan.

    Clears the slot bits of ``mask`` on whatever item in
    ``mon.inventory`` currently wears them (the displaced item), then
    sets them on ``item`` (pass ``None`` to empty the slot).  A
    displaced weapon also ends two-weapon combat, SILENTLY (C: the
    ``u.twoweap`` clear of worn.c 90-91 / 158-159 -- the message, when
    one is due, is the caller's: core.wield.ready_weapon /
    untwoweapon).  The ``u.uprops[]`` extrinsic / blocked / artifact
    side effects of C setworn() are STUBs (the prop-system port).
    """
    if not mask:
        return
    for it in mon.inventory:
        if it.owornmask & mask:
            # C's `u.twoweap` is the HERO's global: a monster has no
            # two-weapon mode (setworn itself serves hero and monsters
            # alike -- PLAN-ARMOR.md decision 1)
            if (
                mon.you is not None
                and you(mon).twoweap
                and (it.owornmask & (W_WEP | W_SWAPWEP))
            ):
                you(mon).twoweap = False  # C: set_twoweap(FALSE), silent
            it.owornmask &= ~mask
    if item is not None:
        item.owornmask |= mask
    # STUB (prop-system port): the u.uprops[p].extrinsic / .blocked
    # updates, w_blocks(), set_artifact_intrinsic(), cancel_doff(),
    # update_inventory(), recalc_telepat_range() of C setworn().


def setnotworn(mon: Monster, item) -> None:
    """C: setnotworn (src/worn.c): clear every worn bit of ``item``
    (called e.g. when a worn item is destroyed)."""
    if item is None:
        return
    if item.owornmask:
        setworn(mon, None, item.owornmask)


def which_armor(world: Optional[World], mon: Monster, mask: int):
    """The item ``mon`` wears in the slot(s) ``mask`` selects (C:
    which_armor, src/worn.c -- the ``minvent`` scan applied uniformly
    to hero and monsters; PLAN-ARMOR.md decision 1).

    ``world`` is currently unused (the scan is over ``mon.inventory``);
    it is ``Optional`` so callers that have no World in scope may pass
    ``None``.
    """
    for it in mon.inventory:
        if it.owornmask & mask:
            return it
    return None


def wearing_armor(mon: Monster) -> bool:
    """C: wearing_armor (src/invent.c) -- any of the seven armor
    slots is occupied."""
    return which_armor(None, mon, W_ARMOR) is not None


def is_worn(item) -> bool:
    """C: is_worn (src/invent.c) -- the item occupies a worn slot
    (armor, accessory or weapon; W_SADDLE has no home in the
    subset)."""
    return bool(item.owornmask & (W_ARMOR | W_ACCESSORY | W_WEAPONS))


# ------------------------------------------------------------
# The AC computation (C: src/do_wear.c find_ac + hack.h ARM_BONUS /
# AC_VALUE)
# ------------------------------------------------------------


def arm_bonus(item) -> int:
    """C: ARM_BONUS (include/hack.h): a_ac + spe -
    min(greatest_erosion, a_ac).  0 for non-armor (C applies the macro
    to worn armor only; this guard keeps the sum well-defined)."""
    o = _otyp(item)
    if not o or not is_armor(item):
        return 0
    a = int(OBJECTS[o].oc1)  # a_ac
    return a + int(getattr(item, "spe", 0)) - min(greatest_erosion(item), a)


def ac_bonus(world: World, mon: Monster) -> int:
    """The AC bonus of everything ``mon`` wears (the gear half of C
    find_ac): the ARM_BONUS of the seven armor slots, plus the spe of
    each worn RIN_PROTECTION ring, plus 2 for a worn amulet of
    guarding."""
    total = 0
    for mask in (W_ARM, W_ARMC, W_ARMH, W_ARMF, W_ARMS, W_ARMG, W_ARMU):
        it = which_armor(world, mon, mask)
        if it is not None:
            total += arm_bonus(it)
    for mask in (W_RINGL, W_RINGR):
        it = which_armor(world, mon, mask)
        if it is not None and _otyp(it) == O.RIN_PROTECTION.value:
            total += int(getattr(it, "spe", 0))
    amul = which_armor(world, mon, W_AMUL)
    if amul is not None and _otyp(amul) == O.AMULET_OF_GUARDING.value:
        total += 2  # fixed amount; main benefit is to MC (C comment)
    return total


def uac(
    world: World, mon: Monster, ublessed: int = 0, uspellprot: Optional[int] = None
) -> int:
    """The effective armor class (C: find_ac, src/do_wear.c): the base
    ``mon.ac`` minus the gear bonus of ``ac_bonus``(), minus
    ``ublessed`` (intrinsic Protection) and ``uspellprot`` (SPE_
    PROTECTION), clamped to +/-AC_MAX.

    Computed on every call and never cached (PLAN-ARMOR.md decision
    2): gear changes and the next query agree by construction.

    ``uspellprot`` is an OVERRIDE, not an addition: C's ``find_ac``
    subtracts ``u.uspellprot`` (do_wear.c 2502) and nothing else, so the
    default (None) reads the hero's ``You.uspellprot`` and a caller that
    passes a value REPLACES that read.  (The old signature defaulted the
    argument to 0 and then ADDED ``You.uspellprot`` to it, so a caller
    that passed a positive count for a hero who had layers of their own
    counted them twice -- and the pin for the natural-AC recovery had to
    pass a negative to cancel it.)  ``cast_protection`` needs no explicit
    value: it asks for ``uac(world, caster)`` and adds ``uspellprot``
    back itself, which is C's own arithmetic (spell.c 1107).

    ``ublessed`` remains 0 until the priest port lands (decision 7).
    """
    if uspellprot is None:
        uspellprot = 0
        if mon.is_hero and mon.you is not None:
            from .types import you

            uspellprot = you(mon).uspellprot
    ac = mon.ac - ac_bonus(world, mon) - ublessed - uspellprot
    if abs(ac) > AC_MAX:
        ac = AC_MAX if ac > 0 else -AC_MAX
    return ac


def find_mac(world: World, mon: Monster) -> int:
    """C: find_mac (src/worn.c 717-736): the armor class an attack has
    to beat -- the monster TYPE's base ``ac`` (C: ``mon->data->ac``)
    minus the ARM_BONUS of the armour it wears, minus the 2 of a worn
    amulet of guarding, clamped to +/-AC_MAX.

    The monster-side twin of ``uac`` (the hero's C find_ac): the same
    gear sum (``ac_bonus``), a different base -- C reads the PerMonst
    row here and ``mons[u.umonnum].ac`` there, and monsters wear no
    rings / Protection.  ``m_dowear`` (Wave 147) dresses a monster
    from its kit, so the gear half is live for every makemon-made
    monster and the answer is its row minus what it wears.
    ``throw.thitmonst``'s to-hit is
    its caller (PLAN-THROW.md; the plan's formula spells find_mac
    out); ``zap_hit`` (PLAN-BREATH) is the next one.  The XP half of
    C ``experience()`` reads the hero-side ``uac`` for the same
    quantity -- the two agree whenever the instance base IS the row,
    which is every generated monster (``makemon`` and
    ``worldgen.demo_monster`` copy ``ac`` from the row).
    """
    base = mon.mdata.ac if mon.mdata is not None else mon.ac
    mac = base - ac_bonus(world, mon)
    if abs(mac) > AC_MAX:
        mac = AC_MAX if mac > 0 else -AC_MAX
    return mac


def ac_value(ac: int, rng) -> int:
    """C: AC_VALUE (include/hack.h): a negative armor class is
    randomly weakened to prevent invulnerability (``-rnd(-AC)``).

    No rng draw when ``ac >= 0`` -- the determinism note of
    PLAN-ARMOR.md: this is the single auditable draw of the defence
    system, made only when the hero has pushed its AC negative.
    """
    if ac >= 0:
        return ac
    return -rng.randint(1, -ac)


# ------------------------------------------------------------
# Monster armour (C: src/worn.c m_dowear 756-796 + m_dowear_type
# 798-1002, extra_pref 1338-1349, racial_exception 1359-1373, and the
# obj.h helpers is_elven_armor 299-302 / is_flimsy 418-420 /
# WrappingAllowed 444-447)
# ------------------------------------------------------------

# C: the species anchors of the m_dowear gates (resolved from PM_NAMES
# at import time -- the house anchor rule, so a typo fails the import
# rather than a level)
_PM_SKELETON = PM_NAMES.index("skeleton")
_PM_HOBBIT = PM_NAMES.index("hobbit")
_PM_WINGED_GARGOYLE = PM_NAMES.index("winged gargoyle")
_PM_MARILITH = PM_NAMES.index("marilith")

# C: is_elven_armor (obj.h 299-302) -- the five elven armour types
_ELVEN_ARMOR = frozenset(
    int(o)
    for o in (
        O.ELVEN_LEATHER_HELM,
        O.ELVEN_MITHRIL_COAT,
        O.ELVEN_CLOAK,
        O.ELVEN_SHIELD,
        O.ELVEN_BOOTS,
    )
)

# C: the W_AMUL arm's three candidates (worn.c 830-832)
_AMULET_CHOICES = frozenset(
    int(o)
    for o in (
        O.AMULET_OF_LIFE_SAVING,
        O.AMULET_OF_REFLECTION,
        O.AMULET_OF_GUARDING,
    )
)


def is_elven_armor(item) -> bool:
    """C: is_elven_armor (include/obj.h 299-302): ELVEN_LEATHER_HELM,
    ELVEN_MITHRIL_COAT, ELVEN_CLOAK, ELVEN_SHIELD or ELVEN_BOOTS."""
    return _otyp(item) in _ELVEN_ARMOR


def is_flimsy(item) -> bool:
    """C: is_flimsy (include/obj.h 418-420): the material is LEATHER or
    lighter (NO_MATERIAL .. LEATHER) or the item is a RUBBER_HOSE.  The
    horned-form helmet gate reads it (worn.c 869-870)."""
    row = _row(item)
    if row is None:
        return False
    return row.material <= Material.LEATHER or _otyp(item) == O.RUBBER_HOSE.value


def wrapping_allowed(ptr) -> bool:
    """C: WrappingAllowed (include/obj.h 444-447): a humanoid of size
    small .. huge that is not noncorporeal, not a centaur and not a
    winged gargoyle / marilith may wear mummy wrappings -- the one
    cloak a monster bigger than human may wear (worn.c 780-785)."""
    return (
        humanoid(ptr)
        and MZ_SMALL <= ptr.msize <= MZ_HUGE
        and not noncorporeal(ptr)
        and ptr.mlet != S_CENTAUR
        and ptr.pmidx not in (_PM_WINGED_GARGOYLE, _PM_MARILITH)
    )


def extra_pref(mon: Monster, item) -> int:
    """C: extra_pref (src/worn.c 1338-1349): the tie-break bias towards
    gear a monster wants for its side effect -- speed boots (20) for a
    monster that is not already fast; everything else is 0.

    C gates on ``mon->permspeed != MFAST`` (the speed state landed
    with mon_adjust_speed -- Wave 221), so a fast monster no longer
    wants a second pair of speed boots.
    """
    if (
        item is not None
        and _otyp(item) == O.SPEED_BOOTS.value
        and mon.permspeed != MFAST
    ):
        return 20
    return 0


# ------------------------------------------------------------
# Monster invisibility / speed (C: src/worn.c 473-564)
# ------------------------------------------------------------


def mon_set_minvis(mon: Monster, *, cursed_potion: bool) -> None:
    """C: worn.c#mon_set_minvis (473-485) -- set the monster's
    permanent invisibility from a cursed / uncursed potion (the
    ``cursed_potion`` flag is C's parameter: a cursed potion of
    invisibility makes the drinker visible again).  Keyword-only: the
    boolean is a double negative read aloud otherwise
    (``mon_set_minvis(mon, cursed_potion=True)``).

    ``perminvis = !cursed_potion`` and, when invisibility is not
    blocked, ``minvis = perminvis``.  C's ``newsym()`` / ``see_wsegs()``
    tail is display-only: the port's display derives a monster's glyph
    from its state, so there is nothing to repaint here (the standing
    ``display`` token's reading).
    """
    mon.perminvis = 0 if cursed_potion else 1
    if not mon.invis_blkd:
        mon.minvis = mon.perminvis


def _wears_speed_boots(mon: Monster) -> bool:
    """C: worn.c 533-538's minvent scan -- a worn item whose
    ``oc_oprop`` is FAST (speed boots) forces ``mspeed = MFAST``."""
    for it in mon.inventory:
        if it.owornmask and OBJECTS[_otyp(it)].oprop == int(Prop.FAST):
            return True
    return False


def mon_adjust_speed(world: World, mon: Monster, adjust: int) -> List[Event]:
    """C: worn.c#mon_adjust_speed (487-564) -- raise or lower a
    monster's permanent speed and recompute its effective speed.

    C's ``switch (adjust)`` (497-531) is a ``match`` on the same codes:
    ``2`` permanent fast (monster creation, silent), ``1`` one step up
    (slow -> normal, else fast), ``0`` a worn-boots recompute only,
    ``-1`` one step down, ``-2`` permanent slow (silent, unused),
    ``-3`` petrification (drop intrinsic fast, keep normal), ``-4``
    green slime (drop fast, silent).  ``mspeed`` is then the worn-boots
    override when the monster wears speed boots, else ``permspeed``.

    The message tail (C 541-563) fires only when the speed actually
    changed (or the petrify arm ran), the monster can move
    (``mdata->mmove``), it is neither frozen nor asleep (the port's
    ``stuck`` / ``sleeping`` stand-ins), and the hero can see it; the
    line is ``Monnam``-framed ("The goblin is slowing down.", C 552 --
    the port's ``_monnam``).  A two-step jump says "much": C's
    ``mspeed + oldspeed == MFAST + MSLOW`` read as the SET
    ``{mspeed, oldspeed} == {MSLOW, MFAST}`` -- the same test without
    depending on the enum values' arithmetic.

    ``gi.in_mklev`` is dead in the port (creation calls this through a
    separate path) and ``learnwand`` rides the unported wand-discovery
    half, so the message is the only observable.  C's ``obj`` parameter
    exists only for that ``learnwand(obj)`` call, so it is not carried.
    """
    from .hacklib import is_asleep, is_stuck

    oldspeed = mon.mspeed
    petrify = False
    give_msg = True
    match adjust:
        case 2:
            mon.permspeed = MFAST
            give_msg = False  # special-case monster creation
        case 1:
            mon.permspeed = 0 if mon.permspeed == MSLOW else MFAST
        case 0:  # just check for worn speed boots
            pass
        case -1:
            mon.permspeed = 0 if mon.permspeed == MFAST else MSLOW
        case -2:
            mon.permspeed = MSLOW
            give_msg = False  # (not currently used)
        case -3:  # petrification: take away intrinsic speed only
            if mon.permspeed == MFAST:
                mon.permspeed = 0
            petrify = True
        case -4:  # green slime
            if mon.permspeed == MFAST:
                mon.permspeed = 0
            give_msg = False
    mon.mspeed = MFAST if _wears_speed_boots(mon) else mon.permspeed
    if not give_msg:
        return []
    if mon.mspeed == oldspeed and not petrify:
        return []
    if mon.mdata is None or mon.mdata.mmove == 0:
        return []
    # C's mfrozen is the port's stuck stand-in (the monmove reading)
    if is_stuck(mon) or is_asleep(mon):
        return []
    if not _canseemon(world, mon):
        return []
    howmuch = "much " if {mon.mspeed, oldspeed} == {MSLOW, MFAST} else ""
    if petrify:
        return [MessageEvent(f"{_monnam(mon)} is slowing down.")]
    if adjust > 0 or mon.mspeed == MFAST:
        return [MessageEvent(f"{_monnam(mon)} is suddenly moving {howmuch}faster.")]
    return [MessageEvent(f"{_monnam(mon)} seems to be moving {howmuch}slower.")]


def _monnam(mon: Monster) -> str:
    """C: Monnam(m) -- "The <name>" (the plural-free sentence form; the
    port has no per-monster knowledge state).  The C caller is a pline
    that starts a sentence, so the article is capitalised (the
    ``core.steed._monnam`` shape)."""
    if mon.is_hero:
        return "You"
    return f"The {mon.name}"


def _canseemon(world: World, mon: Monster) -> bool:
    """C: canseemon(mon) -- the hero can see the monster (the
    core.mcastu._canseemon reading: core.vision's ``can_see`` of the
    monster's square)."""
    from .vision import can_see as vision_can_see

    return vision_can_see(world, mon.pos)


def racial_exception(mon: Monster, item) -> int:
    """C: racial_exception (src/worn.c 1359-1373): 1 when the
    race/object combination is acceptable anyway, 0 otherwise (C's -1
    "unacceptable" arm is empty -- the comment says so).  A hobbit may
    wear elven armour (1366, the LoTR rule).

    C reads ``raceptr(mon)`` -- the monster's race, or the hero's
    polymorph form; the port's ``mon.mdata`` is that row (for a
    polymorphed hero mdata IS the form row)."""
    ptr = mon.mdata
    if ptr is None:
        return 0
    if ptr.pmidx == _PM_HOBBIT and is_elven_armor(item):
        return 1
    return 0


def _m_dowear_type(
    world: World, mon: Monster, flag: int, creation: bool, racialexception: bool
) -> None:
    """C: m_dowear_type (src/worn.c 798-1002): put on the BEST object of
    one armour category (``flag`` is the W_* slot bit).

    The walk (826-903) is C's switch on the slot: the amulet candidates
    (829-842, with C's ``goto outer_break`` for a life-saving or
    reflection amulet), then the armor predicates -- a shirt, a cloak
    (the mummy-wrapping size rule 850-852), a helmet (the opposite-
    alignment priest gate 865-867 and the horned-form flimsy gate
    869-870), a shield, gloves, boots, a suit (the racial-exception
    gate 887-888).  Anything already worn is not a candidate (891-892),
    and the winner is the higher ``ARM_BONUS + extra_pref`` (899-901) --
    the incumbent keeps a tie.

    The put-on half is the port's ``setworn`` (C's 921 / 970-971: the
    displaced item's bit cleared, the new item's set) plus C's
    auto-curse for a helm of opposite alignment or a dunce cap
    (909-910 / 972-973).

    The C side effects that ride this function stay named skips, each
    marked at the site below: the mfrozen guard (813-814), the isminion
    disjunct (866), the m_delay / mfrozen /
    mcanmove wear time (911-922 / 956-960), the ``update_mon_extrinsics``
    calls (962 / 992 -- the prop-system), the artifact-light arms
    (966-967 / 974-991), the !creation "puts on" message block
    (924-955) and its invisible-monster tail (994-1001).
    """
    # C 813-814: if (mon->mfrozen) return; -- the port has no mfrozen /
    # mcanmove pair (a frozen monster is the `stuck` stand-in elsewhere),
    # and the creation call site (makemon) is unfrozen.
    # SKIP: worn.c 813-814 — needs mfrozen — the mfrozen early return of m_dowear_type (no mfrozen / mcanmove pair)
    from .mkobj import curse  # local import: mkobj imports this module
    from .props import has_property  # local import: props imports weapon

    ptr = mon.mdata
    assert ptr is not None  # m_dowear's own gate (C always has mon->data)

    old = which_armor(world, mon, flag)
    if old is not None and old.cursed:
        return  # C 820-821: a cursed piece is never taken off
    if old is not None and flag == W_AMUL and _otyp(old) != O.AMULET_OF_GUARDING.value:
        return  # C 822-823: no amulet is better than life-saving or reflection
    best = old

    for obj in mon.inventory:
        if flag == W_AMUL:
            if obj.oclass != int(ObjClass.AMULET) or _otyp(obj) not in _AMULET_CHOICES:
                continue
            # C 837-841: a guarding amulet is replaced by another guarding
            # one, but a life-saving or reflection amulet wins outright
            # (the goto outer_break)
            if best is None or _otyp(obj) != O.AMULET_OF_GUARDING.value:
                best = obj
                if _otyp(best) != O.AMULET_OF_GUARDING.value:
                    break
            continue  # C 842: the amulet arm skips the armor handling below
        elif flag == W_ARMU:
            if not is_shirt(obj):
                continue
        elif flag == W_ARMC:
            if not is_cloak(obj):
                continue
            # C 850-852: mummy wrapping is the only cloak a monster bigger
            # than human may wear
            if ptr.msize > MZ_HUMAN and _otyp(obj) != O.MUMMY_WRAPPING.value:
                continue
            # C 855-857: an invisible monster avoids a cloak that would
            # un-hide it -- `w_blocks(obj, W_ARMC) == INVIS` is the
            # macro's mummy-wrapping branch (MUMMY_WRAPPING && W_ARMC)
            if (
                mon.minvis
                and _otyp(obj) == O.MUMMY_WRAPPING.value
                and not has_property(world, world.hero, Prop.SEE_INVIS)
                and not creation
            ):
                continue
        elif flag == W_ARMH:
            if not is_helmet(obj):
                continue
            # C 865-867: a priest rejects a helm of opposite alignment
            if _otyp(obj) == O.HELM_OF_OPPOSITE_ALIGNMENT.value and mon.ispriest:
                continue
            # SKIP: worn.c 866 — needs minions — the isminion disjunct of the opposite-alignment helm gate (no isminion field)
            # C 869-870: horns refuse a non-flimsy helmet
            if has_horns(ptr) and not is_flimsy(obj):
                continue
        elif flag == W_ARMS:
            if not is_shield(obj):
                continue
        elif flag == W_ARMG:
            if not is_gloves(obj):
                continue
        elif flag == W_ARMF:
            if not is_boots(obj):
                continue
        elif flag == W_ARM:
            if not is_suit(obj):
                continue
            if racialexception and racial_exception(mon, obj) < 1:
                continue
        # C 891-892: anything already worn is not a candidate
        if obj.owornmask:
            continue
        # C 899-901: the ARM_BONUS + extra_pref comparison keeps the
        # better piece (the incumbent wins a tie)
        if best is not None and (
            arm_bonus(best) + extra_pref(mon, best)
            >= arm_bonus(obj) + extra_pref(mon, obj)
        ):
            continue
        best = obj

    if best is None or best is old:
        return  # C 905-906: nothing new to wear

    # C 909-910: the auto-cursing pieces
    autocurse = (
        _otyp(best) in (O.HELM_OF_OPPOSITE_ALIGNMENT.value, O.DUNCE_CAP.value)
        and not best.cursed
    )
    # C 911-922: the m_delay terms (the cloak re-wear +2 and the
    # displaced piece's oc_delay) -- all of it is the mfrozen write.
    # SKIP: worn.c 911-922 — needs mfrozen — the m_delay terms of the wear delay (no mfrozen / mcanmove pair)
    # C 924-955: the "puts on" message block (creation=FALSE only).
    # SKIP: worn.c 924-955 — needs mon-nam — the !creation puts-on message block (Monnam / distant_name / the autocurse glow line)
    # C 956-960: m_delay += oc_delay; mfrozen = m_delay; mcanmove = 0
    # SKIP: worn.c 956-960 — needs mfrozen — the m_delay -> mfrozen / mcanmove write
    # C 962: update_mon_extrinsics(mon, old, FALSE, creation)
    # SKIP: worn.c 962 — needs worn-gear — update_mon_extrinsics(mon, old, FALSE, creation) on the displaced piece
    # C 966-967: the displaced piece's artifact-light end_burn
    # SKIP: worn.c 966-967 — needs artifact — the displaced piece's artifact-light end_burn (lamplit && artifact_light)
    setworn(mon, best, flag)  # C 970-971: the slot bits on mon and on best
    if autocurse:
        curse(best)  # C 972-973
    # C 974-991: the artifact-light begin_burn + vision_recalc + the
    # four "begins to shine" message arms
    # SKIP: worn.c 974-991 — needs artifact — the artifact-light begin_burn / vision_recalc / the four shines message arms
    # C 992: update_mon_extrinsics(mon, best, TRUE, creation)
    # SKIP: worn.c 992 — needs worn-gear — update_mon_extrinsics(mon, best, TRUE, creation) on the new piece
    # C 994-1001: the invisible-monster tail ("Suddenly you cannot see ...")
    # SKIP: worn.c 994-1001 — needs invisibility — the !creation sawmon ^ canseemon invisible tail


def m_dowear(world: World, mon: Monster, creation: bool = True) -> None:
    """C: m_dowear (src/worn.c 756-796) -- a monster puts on the best
    object of each armour category that it carries.

    The gates (766-773) are C's: a verysmall / nohands / animal monster
    wears nothing, and a mindless one wears nothing either UNLESS a
    mummy or a skeleton is being CREATED (768-772: a mummy's wrappings
    and a skeleton's initial armour).

    Then the categories in C's order (775-795), each through
    ``_m_dowear_type``: amulet; shirt (only while no suit is worn);
    cloak (the cantweararm / WrappingAllowed gate); helmet; shield (not
    while wielding a two-handed weapon -- C's ``MON_WEP`` is the port's
    ``items.wielded_of``); gloves; boots (not for a slithy or centaur
    form); suit -- the last with C's RACE_EXCEPTION argument when the
    monster cannot wear armour at all.

    C's ``mon->misc_worn_check`` is the worn-slot cache; the port reads
    the slot through the inventory scan (``which_armor``, PLAN-ARMOR.md
    decision 1) -- the two reads here are C 778 (a suit already worn)
    and 913 (a cloak over it, inside _m_dowear_type's m_delay).

    ``creation`` is C's boolean: makemon's call (C 1445) passes TRUE --
    no wear messages, no freeze.  That is the port's only caller: C
    1285's ``m_dowear(mtmp, FALSE)`` (the I_SPECIAL lost-gear arm,
    mon.c 1274-1289) needs the worn-slot cache the port does not carry.
    """
    ptr = mon.mdata
    if ptr is None:
        # the flat-stat demo monsters carry no PerMonst row (C always
        # has mon->data; the funnel always sets mdata, so this is the
        # caller-side guard, not a C branch)
        return
    if verysmall(ptr) or nohands(ptr) or is_animal(ptr):
        return  # C 766-767
    # C 768-773: a mindless monster wears nothing -- except a mummy's
    # wrappings and a skeleton's initial armour, when CREATED
    if mindless(ptr) and (
        not creation or (ptr.mlet != S_MUMMY and ptr.pmidx != _PM_SKELETON)
    ):
        return

    _m_dowear_type(world, mon, W_AMUL, creation, False)
    can_wear_armor = not cantweararm(ptr)
    # C 777-779: a shirt only while no suit is worn
    if can_wear_armor and which_armor(world, mon, W_ARM) is None:
        _m_dowear_type(world, mon, W_ARMU, creation, False)
    # C 780-785: WrappingAllowed lets a big humanoid wear mummy wrappings
    if can_wear_armor or wrapping_allowed(ptr):
        _m_dowear_type(world, mon, W_ARMC, creation, False)
    _m_dowear_type(world, mon, W_ARMH, creation, False)
    # C 787-788: no shield while wielding a two-handed weapon
    wep = wielded_of(world, mon.id)
    if wep is None or not bimanual(wep):
        _m_dowear_type(world, mon, W_ARMS, creation, False)
    _m_dowear_type(world, mon, W_ARMG, creation, False)
    # C 790-791: no boots for a slithy or centaur form
    if not slithy(ptr) and ptr.mlet != S_CENTAUR:
        _m_dowear_type(world, mon, W_ARMF, creation, False)
    if can_wear_armor:
        _m_dowear_type(world, mon, W_ARM, creation, False)
    else:
        # C's RACE_EXCEPTION: a hobbit's elven armour (1366)
        _m_dowear_type(world, mon, W_ARM, creation, True)


# ------------------------------------------------------------
# Donning / doffing (Phase 2 of PLAN-ARMOR.md; the don/doff half of
# do_wear.c)
# ------------------------------------------------------------


def _carried(mon: Monster, item_id: str) -> bool:
    return any(it.id == item_id for it in mon.inventory)


def _wear_mask(world: World, mon: Monster, item) -> int:
    """The slot bit ``item`` will take (the armor branch of C's
    wornmask(); rings fill the left hand first -- the documented
    simplification; the amulet has its own bit)."""
    mask = armor_slot(item)
    if mask:
        return mask
    o = _otyp(item)
    if _RING_FIRST <= o <= _RING_LAST:
        if which_armor(world, mon, W_RINGL) is None:
            return W_RINGL
        return W_RINGR
    if _AMULET_FIRST <= o <= _AMULET_LAST:
        return W_AMUL
    if o in (O.LENSES.value, O.BLINDFOLD.value):
        return W_TOOL
    return 0


# C: the already_wearing() slot words (do_wear.c)
_SLOT_NAME = {
    W_ARM: "some armor",
    W_ARMC: "a cloak",
    W_ARMH: "a helmet",
    W_ARMS: "a shield",
    W_ARMG: "gloves",
    W_ARMF: "boots",
    W_ARMU: "a shirt",
}


def can_wear(world: World, mon: Monster, item) -> Optional[str]:
    """Whether ``mon`` may wear ``item`` (C: canwearobj + the
    accessory checks of accessory_or_armor_on).  Returns the refusal
    message, or None if the item may be worn.

    The FORM checks of C's canwearobj landed with the polymorph wave's
    phase E (do_wear.c 2037-2041 / 2075-2081 / 2107-2118): a polymorphed
    hero in a verysmall or nohands form cannot wear ANY armor (C's
    "can't wear any armor in your current form."), a horned form
    refuses a non-flimsy helmet (C's num_horns plural), and a slithy
    or centaur form refuses boots (C's slithy / S_CENTAUR arms).
    C's Upolyd gate is NOT ported: the port's predicate reads are pure,
    so a HUMAN form answers them identically (the human row has no
    horns, feet, slith body or centaur class) -- the arms are written
    as C wrote them and the gate falls out of the form row.

    The remaining C checks stay out of the subset (module docstring):
    the cantweararm / racial-exception body checks (2047-2053), the
    welded-weapon arms (the machinery left with PLAN-DROP phase C),
    the foot-trap boots arm (the trap-type stand-in), the Glib gloves
    arm and the twoweap shield arm.
    """
    # C do_wear.c 2037-2041: the form gate -- a verysmall or nohands
    # form cannot wear any armor at all.  C's Upolyd gate is implicit
    # (the human form passes both predicates; see the docstring).
    form = mon.mdata
    if form is not None and (verysmall(form) or nohands(form)):
        return "You can't wear any armor in your current form."
    if item.owornmask & (W_ARMOR | W_ACCESSORY):
        return "You are already wearing that."

    # C do_wear.c 2047-2056: a cantweararm body refuses a cloak /
    # shirt / suit unless the cloak exception applies (non-mummy
    # cloak on a non-small form, or mummy wrapping on a form that
    # allows wrapping), and only when no racial exception (< 1)
    # rescues it.
    if (
        form is not None
        and (is_cloak(item) or is_shirt(item) or is_suit(item))
        and cantweararm(form)
    ):
        cloak_exception = is_cloak(item) and (
            (_otyp(item) != O.MUMMY_WRAPPING.value and form.msize != MZ_SMALL)
            or (_otyp(item) == O.MUMMY_WRAPPING.value and wrapping_allowed(form))
        )
        if not cloak_exception and racial_exception(mon, item) < 1:
            which = "cloak" if is_cloak(item) else "shirt" if is_shirt(item) else "suit"
            return f"The {which} will not fit on your body."

    mask = armor_slot(item)
    if mask:
        if mask == W_ARM:
            # C's suit branch (do_wear.c 2178-2188) tests the cloak
            # first, then the already-worn suit -- with a cloak on, the
            # "armor over a cloak" line is the answer.
            cloak = which_armor(world, mon, W_ARMC)
            if cloak is not None:
                return f"You cannot wear armor over a {cloak.name}."
            if which_armor(world, mon, W_ARM) is not None:
                return "You are already wearing some armor."
        else:
            if which_armor(world, mon, mask) is not None:
                return f"You are already wearing {_SLOT_NAME[mask]}."
            if mask == W_ARMH and form is not None:
                # C do_wear.c 2075-2081: horns refuse a non-flimsy
                # helmet (the flimsy exception matches polyself's);
                # is_flimsy stays a named skip (no material table on
                # the fixture rows) -- C's horned forms are all
                # MZ_LARGE non-flimsy monsters anyway.
                if has_horns(form):
                    horns = num_horns(form)
                    # C's plur(num_horns(...)): the "horn"/"horns"
                    # word (hacklib's makeplural is the standing drop
                    # -- the word is fixed here, as in the module's
                    # other refusals).
                    horn_word = "horns" if horns != 1 else "horn"
                    return f"The helmet won't fit over your {horn_word}."
            if mask == W_ARMF and form is not None:
                # C do_wear.c 2107-2118: slithy forms have no feet and
                # centaurs have "too many hooves" (C's hard-coded word).
                if slithy(form):
                    return "You have no feet..."
                if form.mlet == S_CENTAUR:
                    return "You have too many hooves to wear boots."
            if mask == W_ARMS:
                wep = wielded_of(world, mon.id)
                if wep is not None and bimanual(wep):
                    return (
                        "You cannot wear a shield while wielding a "
                        "two-handed weapon."
                    )
            if mask == W_ARMU:
                cloak = which_armor(world, mon, W_ARMC)
                if cloak is not None:
                    return f"You can't wear that over your {cloak.name}."
                suit = which_armor(world, mon, W_ARM)
                if suit is not None:
                    return f"You can't wear that over your {suit.name}."
        return None

    o = _otyp(item)
    if _RING_FIRST <= o <= _RING_LAST:
        if (
            which_armor(world, mon, W_RINGL) is not None
            and which_armor(world, mon, W_RINGR) is not None
        ):
            return "There are no more ring-fingers to fill."
        return None
    if _AMULET_FIRST <= o <= _AMULET_LAST:
        if which_armor(world, mon, W_AMUL) is not None:
            return "You are already wearing an amulet."
        return None
    if o in (O.LENSES.value, O.BLINDFOLD.value):
        if which_armor(world, mon, W_TOOL) is not None:
            return "You are already wearing eyewear."
        return None
    return "You cannot wear that!"


def _on_msg(world: World, item, mask: int) -> str:
    """C: on_msg (do_wear.c 76-99), the port's reduced shape.

    C's ring / amulet arm is the add-to-invent feedback
    (`prinv((char *) 0, otmp, 0L)` -- the "a - a ring of X" line with
    the in-use suffix); the port keeps its own "<name> (on left hand)"
    / "<name> (being worn)" lines but routes the NAME through C's
    naming function at this site -- `xname`, which already carries the
    in-use suffix, so the port's hand / neck wording collapses into it
    (PLAN-INVENT.md phase C item 4; the ring arm's C form is the
    prinv listing, not a sentence).  The verbose armor arm is
    `You("are now wearing %s%s.", obj_is_pname ? the(xname) :
    an(xname))` -- the port keeps its "the" article (the pinned
    sentence shape; C's article is an(), recorded in
    tests/test_worn.py), reads the name with the in-use tail SUPPRESSED
    (the sentence itself carries the wearing) and routes it through
    `xname`."""
    if mask & W_RING:
        # C: prinv -> doname -> xname, whose suffix IS the hand word
        return xname(world, item)
    if mask == W_AMUL:
        # C: prinv -> doname -> xname.  C's xname does NOT carry the
        # amulet tail (its worn_suffix switch has no W_AMUL arm -- C
        # says "an amulet of guarding"), and the port's pinned line is
        # "<name> (being worn)", so the tail is the port's own here
        # (the same sentence-carries-the-wearing rule as the armor
        # arm below)
        return _bare_name(world, item) + " (being worn)"
    if mask & W_TOOL:
        # C: prinv (on_msg's W_TOOL arm) -- the port's sentence shape
        return _bare_name(world, item) + " (being worn)"
    return f"You are now wearing the {_bare_name(world, item)}."


def _bare_name(world: World, item) -> str:
    """``xname`` with the in-use tail suppressed: the port's sentence
    shapes ("You are now wearing the X.") carry the wearing themselves,
    and C's own off_msg line reads the unworn name (the slot is
    cleared before off_msg runs, armoroff 1973-2005)."""
    save = item.owornmask
    item.owornmask = 0
    try:
        return xname(world, item)
    finally:
        item.owornmask = save


def _off_msg(world: World, item, mask: int) -> str:
    """C: off_msg (do_wear.c 67-72) -- `You("were wearing %s.",
    doname(otmp))`: ONE of the TWO sites C really uses doname at
    (PLAN-INVENT.md phase C item 4), so the name is the FULL C doname
    (count / article / BUC prefix / erosion words; the demo items keep
    their stored name through doname's decision-8 fallback).  C's
    armoroff clears the slot BEFORE off_msg runs (1973-2005), so C's
    doname carries no in-use tail; the port's caller clears the slot
    first, so doname reads the unworn item itself, and the hand word
    comes from the mask passed in."""
    from .objnam import doname

    name = doname(world, item)
    if mask & W_RING:
        # C's doname carries the hand tail for a ring; the port's
        # reduced spelling keeps its own "(on left hand)" wording
        hand = "left" if (mask & W_RINGL) else "right"
        return f"You were wearing {name} (on {hand} hand)."
    return f"You were wearing {name}."


def _other_worn_prop(world: World, mon: Monster, item, prop: Prop) -> bool:
    """C's ``u.uprops[prop].extrinsic & ~WORN_<slot>`` test: does some
    OTHER worn item (identity ``!= item``) convey ``prop`` through its
    OBJECTS row oprop?  The port keeps no extrinsic mask (PLAN-EQUIPMENT
    decision 3), so the ``oldprop`` gate of every ``<Type>_on`` /
    ``<Type>_off`` is recomputed from the inventory scan -- on / off
    feedback and discovery fire only when the prop was not already
    held from another source."""
    for it in mon.inventory:
        if it is item or not it.owornmask or not it.otyp:
            continue
        if OBJECTS[it.otyp].oprop == int(prop):
            return True
    return False


def _fumble_timed(world: World, mon: Monster) -> bool:
    """C's ``HFumbling & ~TIMEOUT``: the FROMOUTSIDE (untimed)
    fumbling half -- the port keeps no per-source bits (decision 3),
    so the intrinsic set stands in for it.  The TIMED half is read
    separately by ``timeout_left``: the don's guard must not see the
    timer the don itself just started, and the doff's clear must not
    be blocked by it either (C's ``& ~TIMEOUT`` masks the timer out
    of both tests)."""
    return Prop.FUMBLING in you(mon).intrinsics


def _timed_fast(world: World, mon: Monster) -> bool:
    """C's ``HFast & TIMEOUT``: a timed speed source is live."""
    return timeout_left(world, mon, Prop.FAST) > 0


def _very_fast(world: World, mon: Monster) -> bool:
    """C: Very_fast -- FAST holds from a timed source (potion / spell),
    so a worn speed source is the weaker half of the two."""
    return has_property(world, mon, Prop.FAST) and _timed_fast(world, mon)


def _timed_levitation(world: World, mon: Monster) -> bool:
    """C's ``HLevitation``: a timed levitation source is live."""
    return timeout_left(world, mon, Prop.LEVITATION) > 0


def _discover(world: World, item, *, reveal_spe: bool = False) -> List[Event]:
    """C: makeknown(otyp) + the ``known = 1`` AC tail, as a producer:
    the DiscoveryEvent intent, applied by ``process_events`` through
    ``apply_discovery``.  ``reveal_spe`` also sets Item.known (the
    enchantment is evident from the status-line AC)."""
    return [
        DiscoveryEvent(
            otyp=int(item.otyp),
            item_id=item.id,
            mark_known=True,
            reveal_spe=reveal_spe,
        )
    ]


def _known_tail(world: World, item) -> List[Event]:
    """C's ``if (!uarmX->known) { uarmX->known = 1; update_inventory(); }``
    tail of the armor ``<Type>_on`` functions: the worn piece's +/-
    is evident from the status-line AC."""
    if item.known:
        return []
    return _discover(world, item, reveal_spe=True)


def _rnd(rng, n: int) -> int:
    """C: rnd(n) -- 1..n inclusive."""
    return rng.randint(1, n)


def toggle_stealth(world: World, mon: Monster, item, on: bool) -> List[Event]:
    """C: toggle_stealth (do_wear.c 105-140) -- the stealth feedback of
    putting on / taking off a stealth-conferring item (boots / cloak /
    ring).  Fires only when the stealth state actually changes: no
    other worn source (``oldprop``), no intrinsic STEALTH, not blocked
    (the port has no blocked-STEALTH source -- riding's BStealth is a
    named skip).  Discovery (C's makeknown / learnring) rides along
    with the message.  The riding ``x_monnam`` arm is a named skip:
    the port's monster naming is phase E's, not yet landed."""
    if _other_worn_prop(world, mon, item, Prop.STEALTH):
        return []
    if Prop.STEALTH in you(mon).intrinsics:
        return []
    events: List[Event] = _discover(world, item)
    if on:
        if not is_boots(item):
            events.append(MessageEvent("You move very quietly."))
        elif has_property(world, mon, Prop.LEVITATION) or mon.is_flying:
            events.append(MessageEvent("You float imperceptibly."))
        else:
            events.append(MessageEvent("You walk very quietly."))
    else:
        events.append(MessageEvent("Sure are noisy."))
    return events


def toggle_displacement(world: World, mon: Monster, item, on: bool) -> List[Event]:
    """C: toggle_displacement (do_wear.c 147-178) -- the displacement
    feedback.  Fires only when the state actually changes (no other
    worn source, no timed DISPLACED) and the hero can notice: seeing
    (not blind, not swallowed, not invisible) or sensing nearby
    monsters (telepathy / monster detection).  Discovery rides
    along with the message."""
    if _other_worn_prop(world, mon, item, Prop.DISPLACED):
        return []
    if timeout_left(world, mon, Prop.DISPLACED) > 0:
        return []
    # C's !u.uswallow (swallowed) has no state in the port; the
    # blind / invisible halves are the live ones.
    sees_self = not mon.blind and not has_property(world, mon, Prop.INVIS)
    senses = has_property(world, mon, Prop.TELEPAT) or has_property(
        world, mon, Prop.DETECT_MONSTERS
    )
    if not (sees_self or senses):
        return []
    events: List[Event] = _discover(world, item)
    tail = "" if on else " no longer"
    events.append(
        MessageEvent(
            f"You feel that monsters{tail} have difficulty pinpointing your location."
        )
    )
    return events


def _type_on(world: World, mon: Monster, item, mask: int, rng) -> List[Event]:
    """The per-type ``<Type>_on()`` side-effect hook (C: the switch in
    accessory_or_armor_on after setworn(); PLAN-EQUIPMENT phase B).
    Dispatches on the slot mask; the ``<Type>_on`` functions below
    return their message / discovery events and the caller
    (dowear) runs them through process_events."""
    if mask & W_RING:
        return ring_on(world, mon, item)
    if mask & W_TOOL:
        return Blindf_on(world, mon, item, rng)
    if mask & W_AMUL:
        return Amulet_on(world, mon, item, rng)
    if mask & W_ARMF:
        return Boots_on(world, mon, item, rng)
    if mask & W_ARMC:
        return Cloak_on(world, mon, item, rng)
    if mask & W_ARMH:
        return Helmet_on(world, mon, item, rng)
    if mask & W_ARMG:
        return Gloves_on(world, mon, item, rng)
    if mask & W_ARMS:
        return Shield_on(world, mon, item, rng)
    if mask & W_ARMU:
        return Shirt_on(world, mon, item, rng)
    if mask & W_ARM:
        return Armor_on(world, mon, item, rng)
    return []


def _type_off(world: World, mon: Monster, item, mask: int, rng) -> List[Event]:
    """The per-type ``<Type>_off()`` side-effect hook (C: the
    armoroff / Ring_off / Amulet_off switch after the slot is
    cleared).  The caller (dotakeoff) has already cleared the
    owornmask; the ``<Type>_off`` functions read the piece from
    ``item`` and do not re-clear the slot."""
    if mask & W_RING:
        return ring_off(world, mon, item)
    if mask & W_TOOL:
        return Blindf_off(world, mon, item, rng)
    if mask & W_AMUL:
        return Amulet_off(world, mon, item, rng)
    if mask & W_ARMF:
        return Boots_off(world, mon, item, rng)
    if mask & W_ARMC:
        return Cloak_off(world, mon, item, rng)
    if mask & W_ARMH:
        return Helmet_off(world, mon, item, rng)
    if mask & W_ARMG:
        return Gloves_off(world, mon, item, rng)
    if mask & W_ARMS:
        return Shield_off(world, mon, item, rng)
    if mask & W_ARMU:
        return Shirt_off(world, mon, item, rng)
    if mask & W_ARM:
        return Armor_off(world, mon, item, rng)
    return []


def dowear(world: World, mon_id: str, item_id: str, rng) -> List[Event]:
    """Put on an armor, ring or amulet (C: dowear / doputon ->
    accessory_or_armor_on, the one-turn subset).

    The item must be in the carrier's inventory; ``can_wear`` gates it;
    the slot is set by ``setworn``; the message is C's on_msg (the
    prinv-style lines for rings and the amulet).
    """
    mon = world.actors.get(mon_id)
    item = world.items.get(item_id)
    if mon is None or item is None or not _carried(mon, item_id):
        return [MessageEvent("You don't have that.")]
    err = can_wear(world, mon, item)
    if err is not None:
        return [MessageEvent(err)]
    mask = _wear_mask(world, mon, item)
    setworn(mon, item, mask)
    events: List[Event] = [MessageEvent(_on_msg(world, item, mask))]
    events += _type_on(world, mon, item, mask, rng)
    # The ring side effects (core.rings) emit DiscoveryEvent intents; run
    # them through the core choke points (process_events ->
    # apply_discovery) so the object-identity mutation happens in the
    # core, not here (the DamageEvent / StatusEvent pattern).
    return process_events(world, events, rng)


# C: do_wear.c 17-21 -- the 'A' takeoff order.  The leading
# WORN_BLINDF is dropped (the port has no blindfold slot; PLAN-DROP.md
# decision 11), and the weapon slots are the W_* bits of core.objects
# (C's WORN_SHIELD / WORN_GLOVES / ... spell the same bits).
TAKEOFF_ORDER = (
    W_WEP,
    W_ARMS,  # shield
    W_ARMG,  # gloves
    W_RINGL,
    W_RINGR,
    W_ARMC,  # cloak
    W_ARMH,  # helmet
    W_AMUL,  # amulet
    W_ARM,  # suit
    W_ARMU,  # shirt
    W_ARMF,  # boots
    W_SWAPWEP,
    W_QUIVER,
)


def dotakeoff(world: World, mon_id: str, item_id: str, rng) -> List[Event]:
    """Take off an armor, ring or amulet (C: dotakeoff / doremring ->
    armor_or_accessory_off + the select_off subset, the one-turn
    version).

    Layering: a suit under a cloak and a shirt under a suit or cloak
    cannot come off first (C: the suit / shirt branch of
    armor_or_accessory_off).  Cursed armor refuses (C: the cursed()
    check in armoroff).  The gloves-vs-welded-weapon and boot-trap
    checks of select_off are dead in the subset.
    """
    mon = world.actors.get(mon_id)
    item = world.items.get(item_id)
    if mon is None or item is None or not _carried(mon, item_id):
        return [MessageEvent("You don't have that.")]
    if not (item.owornmask & (W_ARMOR | W_ACCESSORY)):
        return [MessageEvent("You are not wearing that.")]
    if item.owornmask & W_ARM:
        cloak = which_armor(world, mon, W_ARMC)
        if cloak is not None:
            return [
                MessageEvent(
                    f"You can't take that off without "
                    f"taking off your {cloak.name} first."
                )
            ]
    if item.owornmask & W_ARMU:
        cloak = which_armor(world, mon, W_ARMC)
        suit = which_armor(world, mon, W_ARM)
        if cloak is not None or suit is not None:
            if cloak is not None and suit is not None:
                why = f"your {cloak.name} and {suit.name}"
            elif cloak is not None:
                why = f"your {cloak.name}"
            else:
                why = f"your {suit.name}"
            return [
                MessageEvent(
                    f"You can't take that off without " f"taking off {why} first."
                )
            ]
    if (item.owornmask & W_ARMOR) and item.cursed:
        return [MessageEvent("You can't. It is cursed.")]
    mask = item.owornmask & (W_ARMOR | W_ACCESSORY)
    # C's order (armoroff 1973-2005): the slot is cleared FIRST and
    # off_msg runs after, so C's doname carries no in-use tail -- the
    # port clears first too, and _off_msg's doname reads the unworn
    # item (the hand word rides the mask the caller holds)
    setworn(mon, None, mask)
    off = _off_msg(world, item, mask)
    events: List[Event] = [MessageEvent(off)]
    events += _type_off(world, mon, item, mask, rng)
    # as in dowear: apply the ring's DiscoveryEvent intents through the
    # core (process_events -> apply_discovery).
    return process_events(world, events, rng)


# ------------------------------------------------------------
# Erosion and armour destruction (Phase 4 of PLAN-ARMOR.md; the
# erode_obj / grease_protect of src/trap.c, the burnarmor of
# src/trap.c, the erode_armor of src/uhitm.c, the obj_erode_type /
# disintegrate_arm / destroy_arm of src/do_wear.c, the material
# predicates of include/obj.h + src/mkobj.c and the erosion_matters
# of src/objnam.c)
# ------------------------------------------------------------

# obj.h
ERODE_NONE = -1
ERODE_BURN = 0
ERODE_RUST = 1
ERODE_ROT = 2
ERODE_CORRODE = 3
ERODE_CRACK = 4  # crystal armor

# obj.h: the ef_flags of erode_obj()
EF_NONE = 0
EF_GREASE = 0x1  # check for a greased object
EF_DESTROY = 0x2  # potentially destroy the object
EF_VERBOSE = 0x4  # print extra messages
EF_PAY = 0x8  # it's the player's fault (costly_alteration: unported, mkobj.c 752)

# obj.h: the return values of erode_obj()
ER_NOTHING = 0  # nothing happened
ER_GREASED = 1  # protected by grease
ER_DAMAGED = 2  # object was damaged in some way
ER_DESTROYED = 3  # object was destroyed

# obj.h: the erosion counters saturate here
MAX_ERODE = 3

# trap.c erode_obj: the message words, indexed by ERODE_* (C: the
# action / msg / bythe arrays; the "s" endings are C's vtense()
# conjugation of every one of these verbs)
_ERODE_ACTION = ("smoulder", "rust", "rot", "corrode", "crack")
_ERODE_MSG = ("burnt", "rusted", "rotten", "corroded", "cracked")
_ERODE_BYTHE = ("heat", "oxidation", "decay", "corrosion", "impact")


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1 (the house rng duck-type exposes
    randint only -- the same adapter core.throw / core.mkobj use)."""
    return rng.randint(0, n - 1)


def _row(item):
    """The table row of the item's fine identity, or None (no fine
    identity -- the item is subject to no erosion)."""
    o = _otyp(item)
    return OBJECTS[o] if o else None


# ------------------------------------------------------------
# The material predicates (C: include/obj.h macros + the
# is_flammable / is_rottable functions of src/mkobj.c)
# ------------------------------------------------------------


def is_flammable(item) -> bool:
    """C: is_flammable (src/mkobj.c): WAX..BONE (LIQUID excluded) and
    PLASTIC; the FIRE_RES property and the wand of fire are not
    flammable.  (C's candle exclusion is dead here: no candle row in
    the table, and erosion_matters() already excludes plain tools.)"""
    row = _row(item)
    if row is None or int(_otyp(item)) == O.WAN_FIRE.value:
        return False
    if row.oprop == int(Prop.FIRE_RES):
        return False
    mat = row.material
    return mat <= Material.WOOD and mat != Material.LIQUID or mat == Material.PLASTIC


def is_rottable(item) -> bool:
    """C: is_rottable (src/mkobj.c): WAX..BONE (LIQUID excluded) and
    DRAGON_HIDE."""
    row = _row(item)
    if row is None:
        return False
    mat = row.material
    return (
        mat <= Material.WOOD and mat != Material.LIQUID or mat == Material.DRAGON_HIDE
    )


def is_rustprone(item) -> bool:
    """C: is_rustprone (include/obj.h): material IRON (includes
    steel)."""
    row = _row(item)
    return row is not None and row.material == Material.IRON


def is_crackable(item) -> bool:
    """C: is_crackable (include/obj.h): GLASS armour (crystal plate
    mail)."""
    row = _row(item)
    return (
        row is not None
        and row.material == Material.GLASS
        and int(row.oclass) == int(ObjClass.ARMOR)
    )


def is_metallic(item) -> bool:
    """C: is_metallic (include/objclass.h 194-196): material IRON..MITHRIL
    (iron through steel / copper / silver / gold / platinum to
    mithril)."""
    row = _row(item)
    return row is not None and Material.IRON <= row.material <= Material.MITHRIL


def hard_helmet(item) -> bool:
    """C: hard_helmet (src/do_wear.c 566-573): a helmet that is
    metallic or crackable -- "hard helms provide better protection
    against falling rocks" (toss_up's less_damage arm, dothrow.c
    1344-1345 / 1374-1391)."""
    if item is None or not is_helmet(item):
        return False
    return is_metallic(item) or is_crackable(item)


def is_corrodeable(item) -> bool:
    """C: is_corrodeable (include/obj.h): material COPPER or IRON."""
    row = _row(item)
    return row is not None and row.material in (Material.COPPER, Material.IRON)


def is_damageable(item) -> bool:
    """C: is_damageable (include/obj.h): subject to any erosion."""
    return (
        is_rustprone(item)
        or is_flammable(item)
        or is_rottable(item)
        or is_corrodeable(item)
        or is_crackable(item)
    )


def erosion_matters(item) -> bool:
    """C: erosion_matters (src/objnam.c): WEAPON / ARMOR / BALL / CHAIN
    are erodeable; TOOL only as a weptool; everything else (potions,
    scrolls, food, ...) never."""
    row = _row(item)
    if row is None:
        return False
    ocls = int(row.oclass)
    if ocls in (
        int(ObjClass.WEAPON),
        int(ObjClass.ARMOR),
        int(ObjClass.BALL),
        int(ObjClass.CHAIN),
    ):
        return True
    if ocls == int(ObjClass.TOOL):
        return is_weptool(item)
    return False


def obj_erode_type(item) -> int:
    """C: obj_erode_type (src/do_wear.c): the ERODE_* type that applies
    to the item, in C's priority order (burn, rust, crack, rot,
    corrode), or ERODE_NONE."""
    if is_flammable(item):
        return ERODE_BURN
    if is_rustprone(item):
        return ERODE_RUST
    if is_crackable(item):
        return ERODE_CRACK
    if is_rottable(item):
        return ERODE_ROT
    if is_corrodeable(item):
        return ERODE_CORRODE
    return ERODE_NONE


def _remove_destroyed(world: World, mon: Optional[Monster], item) -> None:
    """C: the erode_obj destruction branch (remove_worn_item + delobj):
    clear the worn slots, then the single deletion point
    (core.invent.delobj) drops the item from the carrier's inventory
    and the world registry -- contents go with it (C: obfree).  C's
    <Type>_off() side effects stay the no-op STUB hooks (_type_off)."""
    if mon is not None and item.owornmask:
        setworn(mon, None, item.owornmask)
    invent.delobj(world, item.id)


def erode_obj(
    world: World, item, ostr: Optional[str], type: int, ef_flags: int, rng=None
) -> Tuple[List[Event], int]:
    """Erode one item (C: erode_obj, src/trap.c -- the hero-facing
    subset).

    ``type`` is an ERODE_* value; ``ef_flags`` an or-ed EF_* list;
    ``ostr`` an alternate name for the messages (C's xname; the call
    sites pass ``item.name``).  Returns ``(events, code)``: the
    message events and the ER_* result.  The item's ``oeroded`` /
    ``oeroded2`` counter (primary: burn / rust / crack, secondary:
    rot / corrode) goes up one; at MAX_ERODE the item takes the
    EF_DESTROY destruction -- the worn slot is cleared and the item
    leaves the world.  The AC / damage effect is free: ``uac`` and
    ``arm_bonus`` read the erosion on every query (greatest_erosion).

    Subset simplifications (documented, not bugs):

    - No monster / floor visibility: messages are emitted for the
      hero only (C's vismon / visobj branches); floor items are
      silent.  The live call sites (burnarmor / erode_armor /
      destroy-armor) only ever touch the hero, or monsters that carry
      no gear yet.
    - No ``costly_alteration`` (mkobj.c 752, unported -- the shop itself
      landed with Wave 5's 4a-4d): EF_PAY is accepted and ignored.
    - No inventory resistance (the intrinsic system, phase 5): C's
      early ER_NOTHING for a FIRE_RES / ACID_RES hero is skipped.
    - No identification bookkeeping (rknown / update_inventory): the
      C ``oerodeproof && rknown`` split collapses into the plain
      oerodeproof test.
    - The blessed resistance is C's ``!rnl(4)`` at zero luck: one
      draw in 0..3, resist on 0 (one in four).
    """
    if item is None:
        return [], ER_NOTHING
    mon = world.actors.get(item.carrier) if item.carrier else None
    uvictim = mon is world.hero
    name = item.name if ostr is None else ostr
    print_ = (ef_flags & EF_VERBOSE) != 0
    events: List[Event] = []

    is_primary = True
    check_grease = (ef_flags & EF_GREASE) != 0
    crackers = False
    if type == ERODE_BURN:
        vulnerable = is_flammable(item)
        check_grease = False
    elif type == ERODE_RUST:
        vulnerable = is_rustprone(item)
    elif type == ERODE_ROT:
        vulnerable = is_rottable(item)
        check_grease = False
        is_primary = False
    elif type == ERODE_CORRODE:
        vulnerable = is_corrodeable(item)
        is_primary = False
    elif type == ERODE_CRACK:  # crystal armor
        vulnerable = is_crackable(item)
        crackers = True
    else:
        raise ValueError(f"Invalid erosion type in erode_obj: {type}")

    erosion = item.oeroded if is_primary else item.oeroded2

    if check_grease and item.greased:
        events.append(MessageEvent(f"Your {name} is protected by the layer of grease!"))
        # the grease wears off 1/2 of the time it protects (C: !rn2(2))
        if not _rn2(rng, 2):
            item.greased = False
            events.append(MessageEvent("The grease dissolves."))
        return events, ER_GREASED
    if not erosion_matters(item):
        return events, ER_NOTHING
    if not vulnerable or item.oerodeproof:
        if print_ and uvictim:
            events.append(
                MessageEvent(f"Your {name} is not affected by {_ERODE_BYTHE[type]}.")
            )
        return events, ER_NOTHING
    if item.oerodeproof or (item.blessed and not _rn2(rng, 4)):
        if uvictim and (print_ or item.oerodeproof):
            events.append(
                MessageEvent(
                    f"Somehow, your {name} is not affected by the "
                    f"{_ERODE_BYTHE[type]}."
                )
            )
        return events, ER_NOTHING
    if erosion < MAX_ERODE:
        adverb = (
            " completely" if erosion + 1 == MAX_ERODE else " further" if erosion else ""
        )
        if uvictim:
            events.append(MessageEvent(f"Your {name} {_ERODE_ACTION[type]}s{adverb}!"))
        if is_primary:
            item.oeroded += 1
        else:
            item.oeroded2 += 1
        return events, ER_DAMAGED
    if ef_flags & EF_DESTROY:
        if uvictim:
            if crackers:
                events.append(MessageEvent(f"Your {name} shatters!"))
            else:
                events.append(MessageEvent(f"Your {name} {_ERODE_ACTION[type]}s away!"))
        _remove_destroyed(world, mon, item)
        return events, ER_DESTROYED
    if print_ and uvictim:
        events.append(MessageEvent(f"Your {name} looks completely {_ERODE_MSG[type]}."))
    return events, ER_NOTHING


def erode_armor(world: World, mon: Monster, hurt: int, rng) -> List[Event]:
    """C: erode_armor (src/uhitm.c): a rust / acid / rot attack erodes
    one of ``mon``'s worn armour pieces.  C's loop keeps picking a
    random slot (helm / cloak-suit-shirt / shield / gloves / boots)
    until an attempt affects something; the torso tier exits after a
    single attempt, exactly as in C.  A carrier with no worn armour
    gets [] (C's callers guarantee worn gear; the guard keeps the
    loop honest for the subset's bare monsters).  ``hurt`` is the
    ERODE_* type of the attack (ERODE_RUST / ERODE_CORRODE /
    ERODE_ROT).  The unbounded re-roll is capped at
    ``_ERODE_WALK_ROLLS`` (documented divergence)."""
    if not wearing_armor(mon):
        return []
    events: List[Event] = []
    for _ in range(_ERODE_WALK_ROLLS):
        case = _rn2(rng, 5)
        if case == 1:  # cloak, else suit, else shirt: one attempt, done
            target = (
                which_armor(world, mon, W_ARMC)
                or which_armor(world, mon, W_ARM)
                or which_armor(world, mon, W_ARMU)
            )
            if target is not None:
                events += erode_obj(
                    world, target, target.name, hurt, EF_GREASE | EF_VERBOSE, rng
                )[0]
            return events
        mask = {0: W_ARMH, 2: W_ARMS, 3: W_ARMG, 4: W_ARMF}[case]
        target = which_armor(world, mon, mask)
        if target is not None:
            ev, code = erode_obj(world, target, target.name, hurt, EF_GREASE, rng)
            events += ev
            if code != ER_NOTHING:
                return events
        # C: continue the loop while the attempt affected nothing
    return events  # the capped walk gave up (C would still be rolling)


# C's burnarmor / erode_armor loops (trap.c 112 / uhitm.c 136) are
# unbounded: every slot pick that comes up empty or erodes nothing
# (`continue`) re-rolls the 5-way switch forever.  In C that is fine --
# the real Rng varies, so the loop ends with probability 1 -- but a
# scripted test rng that answers every draw alike (conftest.SeqRng's
# presets, or a fall-through helper like the fire tests' FireRng,
# whose randint fallback is the LOW bound 0) would spin forever.  The
# port keeps C's walk and caps the budget at 5 rolls -- one per slot --
# after which the walk gives up (C would still be rolling).  Every
# pinned test exits on the torso case (1), which always returns after
# its attempt whatever the outcome, so the cap changes no pin.
_ERODE_WALK_ROLLS = 5


def burnarmor(world: World, mon: Monster, rng) -> Tuple[List[Event], bool]:
    """C: burnarmor (src/trap.c 88-160): hit by fire (fire trap, lava,
    explosion) -- one random worn piece takes burn damage (C's
    burn_dmg macro: ERODE_BURN + EF_GREASE).  The loop exits when
    something is affected; the torso tier (cloak / suit / shirt)
    always exits after its attempt, as in C.  C's wet-towel drying
    prefix is omitted (no towels in the demo; the mechanics exist in
    weapon.dry_a_towel).  The unbounded re-roll is capped at
    ``_ERODE_WALK_ROLLS`` (documented divergence).  Returns
    ``(events, hit)`` where ``hit`` is C's boolean: TRUE only on the
    torso-tier exit (case 1) -- even when no torso piece was worn,
    the call returns TRUE (C 124-138 falls through to ``return
    TRUE`` regardless); the other tiers return TRUE only when a
    piece was actually affected.  The ``hit`` half is what gates
    ``destroy_items`` / ``ignite_items`` in zhitm / zhitu / explode
    (Wave 223); earlier callers ignored it and read only the
    events.
    """
    events: List[Event] = []
    for _ in range(_ERODE_WALK_ROLLS):
        case = _rn2(rng, 5)
        if case == 1:  # cloak, else suit, else shirt
            target = (
                which_armor(world, mon, W_ARMC)
                or which_armor(world, mon, W_ARM)
                or which_armor(world, mon, W_ARMU)
            )
            if target is not None:
                events, _ = erode_obj(
                    world, target, target.name, ERODE_BURN, EF_GREASE, rng
                )
            return events, True
        mask = (
            W_ARMH
            if case == 0
            else W_ARMS if case == 2 else W_ARMG if case == 3 else W_ARMF
        )
        target = which_armor(world, mon, mask)
        if target is not None:
            ev, code = erode_obj(world, target, target.name, ERODE_BURN, EF_GREASE, rng)
            if code != ER_NOTHING:
                return ev, True
        # C: keep rolling while the attempt affected nothing
    return events, False  # the capped walk gave up (C would still be rolling)


def disintegrate_arm(world: World, mon_id: str, rng, target=None) -> List[Event]:
    """C: disintegrate_arm (src/do_wear.c 3199-3256): the
    destroy-armor scroll and the black dragon's breath disintegrate
    the first armor piece in C's order -- cloak, suit, shirt,
    helmet, gloves, boots, shield -- that fails the resistance check.
    ``target`` is C's ``atmp`` (the piece the caller chose -- the
    cursed-armor hunt's random pick, the blessed choice's getobj
    answer): with a target, ONLY that piece is a candidate
    (maybe_destroy_armor's ``!atmp || atmp == armor``).

    C's maybe_destroy_armor gates on obj_resists(armor, 0, 90): for
    ordinary (non-)artifact gear the check never resists (an artifact
    would resist 90%), so with no artifacts in the subset the first
    worn piece in order (or the target) goes.  The item is unworn and removed (C
    wornarm_destroyed: the <Type>_off() hooks stay the no-op STUBs;
    the glove-loss selftouch has no consumer -- no weapon welding).
    Returns the events; an empty list is C's "could not destroy
    anything" 0.  Live call sites: the destroy-armor scroll
    (core.scrolls.seffect_destroy_armor, Wave 45) and the black
    dragon's breath (zap.zhitu's disintegrate_arm(uarmX) calls,
    zap.c 4492 / 4497-4498 / 4504-4506, Wave 224: the TARGETED
    atmp shape, so the breath's own cascade order is the caller's).
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    # C order + the C messages (the full item name in place of C's
    # simple-name words -- the don/doff simplification)
    for mask, verb in (
        (W_ARMC, "crumbles and turns to dust!"),
        (W_ARM, "turns to dust and falls to the floor!"),
        (W_ARMU, "crumbles into tiny threads and falls apart!"),
        (W_ARMH, "turns to dust and is blown away!"),
        (W_ARMG, "vanish!"),
        (W_ARMF, "disintegrate!"),
        (W_ARMS, "crumbles away!"),
    ):
        it = which_armor(world, mon, mask)
        if it is None or (target is not None and it is not target):
            continue
        # maybe_destroy_armor: no artifact in the subset, so the
        # resistance check (obj_resists(armor, 0, 90)) never fires
        events: List[Event] = [MessageEvent(f"Your {it.name} {verb}")]
        _remove_destroyed(world, mon, it)
        return events
    return []


def destroy_arm(world: World, mon_id: str, rng) -> List[Event]:
    """C: destroy_arm (src/do_wear.c): the (cursed) destroy-armor
    scroll erodes 1..4 random hits on the worn armour: each hit picks
    a random worn piece (C gathers W_ARM, W_ARMC, W_ARMH, W_ARMS,
    W_ARMG, W_ARMF, W_ARMU) and erodes it with its own
    obj_erode_type (EF_PAY | EF_DESTROY), stopping when a piece is
    destroyed.  Non-erodeable pieces (erosion_matters / is_damageable
    / oerodeproof / ERODE_NONE) take no hit.  EF_PAY is accepted but
    ignored (``costly_alteration`` is unported -- the shop landed with
    Wave 5's 4a-4d).  Returns the events; an empty list is C's 0.
    Live call site: the cursed destroy-armor scroll
    (core.scrolls.seffect_destroy_armor, Wave 45).
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    armors = [
        a
        for a in (
            which_armor(world, mon, mask)
            for mask in (W_ARM, W_ARMC, W_ARMH, W_ARMS, W_ARMG, W_ARMF, W_ARMU)
        )
        if a is not None
    ]
    if not armors:
        return []
    hits = _rn2(rng, 4) + 1
    events: List[Event] = []
    for _ in range(hits):
        otmp = armors[_rn2(rng, len(armors))]
        if erosion_matters(otmp) and is_damageable(otmp) and not otmp.oerodeproof:
            erosion = obj_erode_type(otmp)
            if erosion != ERODE_NONE:
                ev, r = erode_obj(
                    world, otmp, otmp.name, erosion, EF_PAY | EF_DESTROY, rng
                )
                events += ev
                if r == ER_DESTROYED:
                    break
    return events


# ------------------------------------------------------------
# ------------------------------------------------------------
# The per-type side effects (PLAN-EQUIPMENT phase B: do_wear.c
# 59-1452).  The <Type>_on functions run AFTER setworn() (the
# caller set the slot); the <Type>_off functions run AFTER the
# caller cleared it.  State changes go through the phase-A
# props writers only; most of the C E<Prop> |= WORN_<slot>
# writes are no-ops here -- the worn mask is the state and
# props.worn_properties derives the prop on every query.
# ------------------------------------------------------------


def fingers_or_gloves(world: World, mon: Monster, check_gloves: bool = True) -> str:
    """C: fingers_or_gloves (do_wear.c 59-65) -- plural "fingers", or
    "gloves" / "gauntlets" when gloves are worn and the caller
    checks."""
    if check_gloves:
        gloves = which_armor(world, mon, W_ARMG)
        if gloves is not None:
            return (
                "gauntlets"
                if _otyp(gloves)
                in (
                    O.GAUNTLETS_OF_FUMBLING,
                    O.GAUNTLETS_OF_POWER,
                    O.GAUNTLETS_OF_DEXTERITY,
                )
                else "gloves"
            )
    return "fingers"


def Boots_on(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Boots_on (do_wear.c 186-259).  The bare-break boots
    (low / iron shoes / high / jumping / kicking) do nothing
    besides the ``known`` tail.  Speed boots: discovery + "You
    feel yourself speed up." unless another worn source or a
    timed FAST already holds (C's ``!oldprop && !(HFast &
    TIMEOUT)``).  Elven boots: the stealth toggle.  Fumble
    boots: a timed fumbling start (``incr_itimeout(&HFumbling,
    rnd(20))``) unless another source already fumbling.
    Levitation boots: the levitation transition (see
    ``_levitation_on``)."""
    otyp = _otyp(item)
    events: List[Event] = []
    if otyp == O.SPEED_BOOTS.value:
        if not _other_worn_prop(world, mon, item, Prop.FAST) and not _timed_fast(
            world, mon
        ):
            events += _discover(world, item)
            events.append(MessageEvent("You feel yourself speed up."))
    elif otyp == O.ELVEN_BOOTS.value:
        events += toggle_stealth(world, mon, item, True)
    elif otyp == O.FUMBLE_BOOTS.value:
        if not _other_worn_prop(world, mon, item, Prop.FUMBLING) and not _fumble_timed(
            world, mon
        ):
            add_timeout(world, mon, Prop.FUMBLING, _rnd(rng, 20))
    elif otyp == O.LEVITATION_BOOTS.value:
        events += _levitation_on(world, mon, item)
    # WATER_WALKING_BOOTS: the spoteffects / wasinwater arms are
    # pool / sink machinery (no world-water state in the port);
    # the computed WWALKING prop is the row's oprop.
    # LOW_BOOTS / IRON_SHOES / HIGH_BOOTS / JUMPING_BOOTS /
    # KICKING_BOOTS: bare breaks in C.
    events += _known_tail(world, item)
    return events


def Boots_off(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Boots_off (do_wear.c 261-323).  Speed boots slow down
    unless very fast (timed FAST).  Fumble boots clear the
    fumbling (intrinsic and timed halves) when no other source
    held it.  Levitation boots: the descent.  Water-walking
    boots: the pool / lava re-check has no terrain model yet
    (named skip); the other boots are bare breaks."""
    otyp = _otyp(item)
    events: List[Event] = []
    if otyp == O.SPEED_BOOTS.value:
        if not _very_fast(world, mon):
            events += _discover(world, item)
            events.append(MessageEvent("You feel yourself slow down."))
    elif otyp == O.ELVEN_BOOTS.value:
        events += toggle_stealth(world, mon, item, False)
    elif otyp == O.FUMBLE_BOOTS.value:
        if not _other_worn_prop(world, mon, item, Prop.FUMBLING) and not _fumble_timed(
            world, mon
        ):
            clear_intrinsic(world, mon, Prop.FUMBLING)
            set_timeout(world, mon, Prop.FUMBLING, 0)
    elif otyp == O.LEVITATION_BOOTS.value:
        events += _levitation_off(world, mon, item)
    # SKIP: do_wear.c 280-291 -- needs hero-terrain -- the WATER_WALKING_BOOTS off arm: pool / lava re-check (spoteffects(TRUE) on water / lava when not levitating / flying)
    return events


def _levitation_on(world: World, mon: Monster, item) -> List[Event]:
    """C: Boots_on / Ring_on levitation arm (do_wear.c 235-248 /
    1306-1315): the levitation transition, guarded by ``!oldprop
    && !HLevitation && !(BLevitation & FROMOUTSIDE)`` -- the port
    has no blocked-levitation state, so the FROMOUTSIDE half is
    the intrinsic-set test."""
    if _other_worn_prop(world, mon, item, Prop.LEVITATION):
        return []
    if _timed_levitation(world, mon) or Prop.LEVITATION in you(mon).intrinsics:
        return []
    events: List[Event] = _discover(world, item)
    events.append(MessageEvent("You suddenly start floating!"))
    return events


def _levitation_off(world: World, mon: Monster, item) -> List[Event]:
    """C: Boots_off / Ring_off_or_gone levitation arm (do_wear.c
    300-311 / 1406-1414): the descent, when levitation was held
    only by the piece just doffed."""
    if _other_worn_prop(world, mon, item, Prop.LEVITATION):
        return []
    if _timed_levitation(world, mon) or Prop.LEVITATION in you(mon).intrinsics:
        return []
    events: List[Event] = _discover(world, item)
    events.append(MessageEvent("You descend to the floor."))
    return events


def Cloak_on(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Cloak_on (do_wear.c 325-380).  Orcish / dwarvish /
    magic-resistance / robe / leather: bare breaks.  Protection:
    discovery only.  Elven: stealth toggle.  Displacement:
    displacement toggle.  Mummy wrapping: when invisible and not
    blind, the "You can no longer see through yourself." /
    "You can see yourself!" line (the newsym display half is a
    named skip).  Invisibility cloak: the "Suddenly you can ...
    yourself." line when no other source held INVIS and the hero
    is not blind.  Oilskin: the fits-tightly line.  Alchemy
    smock: the acid half is ``worn_properties``' altprop (computed),
    nothing to write."""
    otyp = _otyp(item)
    events: List[Event] = []
    if otyp == O.CLOAK_OF_PROTECTION.value:
        events += _discover(world, item)
    elif otyp == O.ELVEN_CLOAK.value:
        events += toggle_stealth(world, mon, item, True)
    elif otyp == O.CLOAK_OF_DISPLACEMENT.value:
        events += toggle_displacement(world, mon, item, True)
    elif otyp == O.MUMMY_WRAPPING.value:
        # C checks HInvis || EInvis (the raw fields) -- the port's
        # has_property would return False here: the wrapping itself
        # blocks INVIS (w_blocks), which is the point of the arm.
        if (
            Prop.INVIS in you(mon).intrinsics
            or timeout_left(world, mon, Prop.INVIS) > 0
            or _other_worn_prop(world, mon, item, Prop.INVIS)
        ) and not mon.blind:
            events.append(
                MessageEvent(
                    "You can no longer see through yourself."
                    if has_property(world, mon, Prop.SEE_INVIS)
                    else "You can see yourself!"
                )
            )
    elif otyp == O.CLOAK_OF_INVISIBILITY.value:
        if not _other_worn_prop(world, mon, item, Prop.INVIS) and not mon.blind:
            events += _discover(world, item)
            events.append(
                MessageEvent(
                    "Suddenly you can see through yourself."
                    if has_property(world, mon, Prop.SEE_INVIS)
                    else "Suddenly you cannot see yourself."
                )
            )
    elif otyp == O.OILSKIN_CLOAK.value:
        events.append(MessageEvent(f"{xname(world, item)} fits very tightly."))
    events += _known_tail(world, item)
    return events


def Cloak_off(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Cloak_off (do_wear.c 382-431).  The stealth /
    displacement toggles, the mummy-wrapping and invisibility
    cloak sight lines (``Invis`` is evaluated after the slot is
    cleared, so the port reads the state the caller left);
    everything else is a bare break."""
    otyp = _otyp(item)
    events: List[Event] = []
    if otyp == O.ELVEN_CLOAK.value:
        events += toggle_stealth(world, mon, item, False)
    elif otyp == O.CLOAK_OF_DISPLACEMENT.value:
        events += toggle_displacement(world, mon, item, False)
    elif otyp == O.MUMMY_WRAPPING.value:
        if has_property(world, mon, Prop.INVIS) and not mon.blind:
            events.append(
                MessageEvent(
                    "You can see through yourself."
                    if has_property(world, mon, Prop.SEE_INVIS)
                    else "You can no longer see yourself."
                )
            )
    elif otyp == O.CLOAK_OF_INVISIBILITY.value:
        if not _other_worn_prop(world, mon, item, Prop.INVIS) and not mon.blind:
            events += _discover(world, item)
            events.append(
                MessageEvent(
                    "Suddenly you can no longer see through yourself."
                    if has_property(world, mon, Prop.SEE_INVIS)
                    else "Suddenly you can see yourself."
                )
            )
    return events


def Helmet_on(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Helmet_on (do_wear.c 433-515).  Fedora: luck +1 when
    the hero is an archaeologist.  Helm of caution: the
    monster-seeing refresh is a display arm (named skip).
    Brilliance: ``adj_abon`` (the INT spe is computed in
    attrib.abon; the discovery half is adj_abon's).  Cornuthaum:
    CHA +-1 computed in attrib.abon; discovery.  Opposite
    alignment: falls through to the dunce-cap arm; the
    alignment change itself is a named skip.  Dunce cap: curse
    + vibrate / glow line + the "like sitting in a corner." /
    "giddy" INT read + the Hallucination line.  The ``known``
    tail runs for every arm."""
    from .attrib import change_luck
    from .role import PM_ARCHEOLOGIST, role_if

    otyp = _otyp(item)
    events: List[Event] = []
    if otyp == O.FEDORA.value:
        if role_if(world, PM_ARCHEOLOGIST):
            change_luck(mon, 1)
    elif otyp == O.HELM_OF_BRILLIANCE.value:
        events += adj_abon(world, mon, item, item.spe)
    elif otyp == O.CORNUTHAUM.value:
        events += _discover(world, item)
    elif otyp in (O.HELM_OF_OPPOSITE_ALIGNMENT.value, O.DUNCE_CAP.value):
        # SKIP: do_wear.c 468-471 -- needs alignment -- the uchangealign() of the opposite-alignment helm (no u.ualign writer; hero_align is a constant)
        events += _dunce_cap_on(world, mon, item)
    # SKIP: do_wear.c 448-450 -- needs display -- the HELM_OF_CAUTION see_monsters() refresh (no monster-seeing display model)
    events += _known_tail(world, item)
    return events


def _dunce_cap_on(world: World, mon: Monster, item) -> List[Event]:
    """C: Helmet_on's DUNCE_CAP arm (do_wear.c 475-504), shared
    with the opposite-alignment helm's fall-through: curse the
    piece, the vibrate / glow line, the INT-tracked feel line,
    and the Hallucination "My brain hurts!" line."""
    from .attrib import A_INT, abase, abon, acurr, atemp
    from .mkobj import curse as _curse

    otyp = _otyp(item)
    events: List[Event] = []
    if not item.cursed:
        if mon.blind:
            events.append(MessageEvent(f"{xname(world, item)} vibrates for a moment."))
        else:
            events.append(
                MessageEvent(f"{xname(world, item)} glows black for a moment.")
            )
        _curse(item)
        if mon.blind:
            item.bknown = False
    if mon.hallucinating:
        events.append(MessageEvent("My brain hurts!"))
    elif otyp == O.DUNCE_CAP.value:
        cur = acurr(mon, A_INT, world)
        if cur <= abase(mon, A_INT) + abon(mon, A_INT, world) + atemp(mon, A_INT):
            events.append(MessageEvent("You feel like sitting in a corner."))
        else:
            events.append(MessageEvent("You feel giddy."))
    else:
        events += _discover(world, item)
    return events


def Helmet_off(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Helmet_off (do_wear.c 517-564).  Fedora: luck -1 for
    the archaeologist.  Cornuthaum: CHA is computed, nothing
    stored.  Brilliance: ``adj_abon`` with the negated spe.
    Opposite alignment: the alignment restore is a named skip.
    Caution / telepathy: the see_monsters refresh is a named
    skip.  Dunce cap: no side effect in the port."""
    from .attrib import change_luck
    from .role import PM_ARCHEOLOGIST, role_if

    otyp = _otyp(item)
    events: List[Event] = []
    if otyp == O.FEDORA.value:
        if role_if(world, PM_ARCHEOLOGIST):
            change_luck(mon, -1)
    elif otyp == O.HELM_OF_BRILLIANCE.value:
        events += adj_abon(world, mon, item, -item.spe)
    # SKIP: do_wear.c 552-557 -- needs alignment -- the HELM_OF_OPPOSITE_ALIGNMENT uchangealign(u.ualignbase[A_CURRENT]) restore
    # SKIP: do_wear.c 542-547 -- needs display -- the HELM_OF_TELEPATHY / HELM_OF_CAUTION see_monsters() refresh on doff
    return events


def Gloves_on(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Gloves_on (do_wear.c 575-603).  Fumble gauntlets: the
    timed fumbling start.  Power gauntlets: discovery.  Dexterity
    gauntlets: ``adj_abon``.  Leather gloves: bare break.  The
    ``known`` tail runs for every arm."""
    otyp = _otyp(item)
    events: List[Event] = []
    if otyp == O.GAUNTLETS_OF_FUMBLING.value:
        if not _other_worn_prop(world, mon, item, Prop.FUMBLING) and not _fumble_timed(
            world, mon
        ):
            add_timeout(world, mon, Prop.FUMBLING, _rnd(rng, 20))
    elif otyp == O.GAUNTLETS_OF_POWER.value:
        events += _discover(world, item)
    elif otyp == O.GAUNTLETS_OF_DEXTERITY.value:
        events += adj_abon(world, mon, item, item.spe)
    events += _known_tail(world, item)
    return events


def Gloves_off(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Gloves_off (do_wear.c 645-702).  Fumble gauntlets
    clear fumbling (as Boots_off).  Power gauntlets: discovery.
    Dexterity gauntlets: ``adj_abon`` negated.  The encumber
    refresh runs last (C's encumber_msg); the Glib cure and the
    wielded-corpse petrification check are named skips."""
    otyp = _otyp(item)
    events: List[Event] = []
    if otyp == O.GAUNTLETS_OF_FUMBLING.value:
        if not _other_worn_prop(world, mon, item, Prop.FUMBLING) and not _fumble_timed(
            world, mon
        ):
            clear_intrinsic(world, mon, Prop.FUMBLING)
            set_timeout(world, mon, Prop.FUMBLING, 0)
    elif otyp == O.GAUNTLETS_OF_POWER.value:
        events += _discover(world, item)
    elif otyp == O.GAUNTLETS_OF_DEXTERITY.value:
        events += adj_abon(world, mon, item, -item.spe)
    from .pickup import encumber_msg

    events += encumber_msg(world)
    # SKIP: do_wear.c 682-683 -- needs glib -- the Glib cure (make_glib(0)) when gloves fall off / are destroyed
    # SKIP: do_wear.c 686-696 -- needs petrification -- the wielded cockatrice corpse check (wielding_corpse) after gloves come off
    return events


def Shield_on(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Shield_on (do_wear.c 704-730): every shield is a bare
    break (the drain / shock / reflection props are the row's
    oprop, computed); only the ``known`` tail does work."""
    return _known_tail(world, item)


def Shield_off(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Shield_off (do_wear.c 732-756): every shield is a bare
    break."""
    return []


def Shirt_on(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Shirt_on (do_wear.c 758-775): every shirt is a bare
    break; only the ``known`` tail does work."""
    return _known_tail(world, item)


def Shirt_off(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Shirt_off (do_wear.c 777-794): every shirt is a bare
    break."""
    return []


def dragon_armor_handling(world: World, mon: Monster, item, puton: bool) -> List[Event]:
    """C: dragon_armor_handling (do_wear.c 797-884): the
    dragon-scale source masks.  Every resistance is the row's
    oprop (computed through the worn mask), so the only live
    work is the blue-scale speed messages; gold's hallucination
    is a named skip.  ``on_purpose`` only gates the corpse
    check (petrification, named skip) and is not threaded."""
    if item is None:
        return []
    otyp = _otyp(item)
    if otyp in (O.BLUE_DRAGON_SCALES.value, O.BLUE_DRAGON_SCALE_MAIL.value):
        if puton:
            if not _very_fast(world, mon):
                return [
                    MessageEvent(
                        "You speed up a bit more."
                        if has_property(world, mon, Prop.FAST)
                        else "You speed up."
                    )
                ]
        if not puton:
            if not _very_fast(world, mon):
                return [MessageEvent("You slow down.")]
    # SKIP: do_wear.c 846-851 -- needs hallucination -- the GOLD_DRAGON_* make_hallucinated() on / off arm
    return []


def Armor_on(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Armor_on (do_wear.c 886-906): the ``known`` tail, then
    the dragon-scale handling.  Gold scales' artifact light is a
    named skip (no artifact system yet)."""
    events: List[Event] = _known_tail(world, item)
    events += dragon_armor_handling(world, mon, item, True)
    # SKIP: do_wear.c 898-904 -- needs artifacts -- the gold dragon scales artifact_light begin_burn / "begin to shine" arm
    return events


def Armor_off(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Armor_off (do_wear.c 908-930): the dragon-scale
    handling; the artifact-light end_burn is a named skip."""
    # SKIP: do_wear.c 922-926 -- needs artifacts -- the artifact_light end_burn / "stop shining" arm
    return dragon_armor_handling(world, mon, item, False)


def Armor_gone(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Armor_gone (do_wear.c 938-960): the armor-loss path
    (destruction / stealing) -- like Armor_off, but the slot is
    emptied with setnotworn (the caller drops the piece) and
    the loss is involuntary.  The dragon handling runs off;
    the artifact-light end_burn is a named skip."""
    # SKIP: do_wear.c 952-956 -- needs artifacts -- the artifact_light end_burn / "stop shining" arm
    return dragon_armor_handling(world, mon, item, False)


def Amulet_on(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Amulet_on (do_wear.c 962-1087).  ESP / life saving /
    poison resistance / reflection / Yendor: bare breaks (the
    props are the row's oprop).  Guarding: discovery.  Restful
    sleep: a timed SLEEPY start (only when the new nap is
    longer than the current timeout, or none).  Flying: the
    flight transition messages.  Change / strangulation /
    magical breathing / unchanging: named skips."""
    otyp = _otyp(item)
    events: List[Event] = []
    if otyp == O.AMULET_OF_GUARDING.value:
        events += _discover(world, item)
    elif otyp == O.AMULET_OF_RESTFUL_SLEEP.value:
        newnap = _rnd(rng, 98) + 2
        oldnap = timeout_left(world, mon, Prop.SLEEPY)
        if newnap < oldnap or oldnap == 0:
            set_timeout(world, mon, Prop.SLEEPY, newnap)
    elif otyp == O.AMULET_OF_FLYING.value:
        events += _flying_on(world, mon, item)
    # SKIP: do_wear.c 978-994 -- needs breathing -- the AMULET_OF_MAGICAL_BREATHING region_danger() poison-gas arm
    # SKIP: do_wear.c 996-999 -- needs slimed -- the AMULET_OF_UNCHANGING make_slimed(0) arm
    # SKIP: do_wear.c 1000-1034 -- needs polymorph -- the AMULET_OF_CHANGE change_sex() / disintegrate arm
    # SKIP: do_wear.c 1036-1046 -- needs strangulation -- the AMULET_OF_STRANGULATION Strangled = 6 arm (no Strangled state in the port)
    return events


def _flying_on(world: World, mon: Monster, item) -> List[Event]:
    """C: Amulet_on's AMULET_OF_FLYING arm (do_wear.c 1056-1076):
    the flight transition when the amulet is the only source
    and the hero was not already flying."""
    if _other_worn_prop(world, mon, item, Prop.FLYING):
        return []
    if Prop.FLYING in you(mon).intrinsics or mon.is_flying:
        return []
    events: List[Event] = _discover(world, item)
    events.append(MessageEvent("You are now in flight."))
    return events


def Amulet_off(world: World, mon: Monster, item, rng) -> List[Event]:
    """C: Amulet_off (do_wear.c 1089-1189).  ESP: the
    monster-seeing refresh is a named skip.  Restful sleep:
    clear the SLEEPY timeout when no other source holds it.
    Flying: the landing message on the flight transition.
    Magical breathing / strangulation: named skips.  The other
    amulets are bare breaks."""
    otyp = _otyp(item)
    events: List[Event] = []
    if otyp == O.AMULET_OF_RESTFUL_SLEEP.value:
        if not _other_worn_prop(world, mon, item, Prop.SLEEPY) and not (
            Prop.SLEEPY in you(mon).intrinsics
        ):
            set_timeout(world, mon, Prop.SLEEPY, 0)
    elif otyp == O.AMULET_OF_FLYING.value:
        events += _flying_off(world, mon, item)
    # SKIP: do_wear.c 1097-1104 -- needs display -- the AMULET_OF_ESP see_monsters() refresh on doff
    # SKIP: do_wear.c 1113-1132 -- needs breathing -- the AMULET_OF_MAGICAL_BREATHING underwater / poison-gas doff arm
    # SKIP: do_wear.c 1134-1147 -- needs strangulation -- the AMULET_OF_STRANGULATION Strangled = 0 / breathe-easily arm
    return events


def _flying_off(world: World, mon: Monster, item) -> List[Event]:
    """C: Amulet_off's AMULET_OF_FLYING arm (do_wear.c 1155-1175):
    the landing message when the amulet was the only flight
    source."""
    if _other_worn_prop(world, mon, item, Prop.FLYING):
        return []
    if Prop.FLYING in you(mon).intrinsics:
        return []
    return [MessageEvent("You land.")]


def _blind(world: World, mon: Monster) -> bool:
    """The port's Blind for the Blindf arms: the timed blindness
    counter (``Monster.blind``) or the BLINDED property (a worn
    blindfold / towel).  This is the Blindf-local reader -- a full
    ``is_blind`` migration is later scope."""
    return mon.blind > 0 or has_property(world, mon, Prop.BLINDED)


def Blindf_on(world: World, mon: Monster, item, rng=None) -> List[Event]:
    """C: Blindf_on (do_wear.c 1460-1492) -- the blindfold slot.
    Unlike every other ``<Type>_on``, Blindf_on calls setworn
    itself (C's exception, 180-183): the caller has NOT set the
    slot yet, so this function sets W_TOOL and then runs the
    blindness transition.  A BLINDFOLD / TOWEL don makes the hero
    blind (the BLINDED oprop, computed); a LENSES don unblinds
    a hero whose only blindness was the previous eyewear.  The
    ball-and-chain ``set_bc`` half and the roleplay-blind conduct
    arm are named skips."""
    already_blind = _blind(world, mon)
    setworn(mon, item, W_TOOL)
    blind_now = _blind(world, mon)
    events: List[Event] = []
    if blind_now and not already_blind:
        events.append(MessageEvent("You can't see any more."))
        # SKIP: do_wear.c 1474-1476 -- needs ball-chain -- the set_bc(0) half when punished (no ball-and-chain state in the port)
    elif already_blind and not blind_now:
        events.append(MessageEvent("You can see!"))
        # SKIP: do_wear.c 1480-1487 -- needs roles -- the uroleplay.blind "For the first time in your life, you can see!" arm
    return events


def Blindf_off(
    world: World, mon: Monster, item, rng=None, was_blind: Optional[bool] = None
) -> List[Event]:
    """C: Blindf_off (do_wear.c 1494-1534).  C reads
    ``was_blind = Blind`` BEFORE clearing the slot; the port's
    callers clear first, so ``was_blind`` is passed in (apply.py
    captures it before its clear).  When ``was_blind`` is None the
    pre-clear state is DERIVED: the timed blindness counter, or the
    BLINDED oprop of a DIFFERENT worn piece (C's ``Blind`` at the
    head of the function, before the setworn).  C's four cases:

    - was blind, still blind after the clear: "You still cannot
      see." -- EXCEPT for LENSES, which cannot have caused the
      blindness (C 1513-1516: silent);
    - not was blind, blind after the clear: "You can't see anything
      now!" (the piece caused the blindness);
    - not blind after the clear, was blind: "You can see again."
      (C 1525-1529's ``gulp_blnd_check`` arm stays a named skip);
    - neither: nothing."""
    if was_blind is None:
        # the pre-clear Blind, reconstructed: the timed counter, or a
        # DIFFERENT worn piece's BLINDED oprop (this piece is out of
        # the slot already)
        was_blind = mon.blind > 0 or _other_worn_prop(world, mon, item, Prop.BLINDED)
    blind_now = _blind(world, mon)
    events: List[Event] = []
    if blind_now:
        if was_blind:
            if _otyp(item) != O.LENSES.value:
                events.append(MessageEvent("You still cannot see."))
        else:
            events.append(MessageEvent("You can't see anything now!"))
            # SKIP: do_wear.c 1520-1523 -- needs ball-chain -- the set_bc(0) half when punished
    elif was_blind:
        # SKIP: do_wear.c 1526 -- needs swallow -- the gulp_blnd_check() gate of the "can see again" arm (no swallow state in the port)
        events.append(MessageEvent("You can see again."))
    return events


def Ring_gone(world: World, mon: Monster, ring, rng=None) -> List[Event]:
    """C: Ring_gone (do_wear.c 1454-1458): the ring-loss path --
    ``Ring_off_or_gone(obj, TRUE)``.  The port's ring_off runs
    after the caller cleared the slot (destroy_arm / theft /
    disintegration); the ``mon`` argument is the carrier
    (Ring_off's carrier lookup)."""
    return ring_off(world, mon, ring)


def welded(item) -> bool:
    """C: welded (do_wear.c): whether a weapon is welded to the
    hero's hand (cursed + the weapon rules).  PLAN-EQUIPMENT
    phase B lands the predicate the gloves / suit gates read:
    a cursed wielded weapon is welded; the demo has no welding
    machinery beyond the curse flag."""
    return bool(item is not None and item.owornmask & W_WEP and item.cursed)


def stop_donning(world: World, mon: Monster) -> List[Event]:
    """STUB (C: stop_donning, do_wear.c 1687-1727): abort a
    multi-turn don/doff.  Needs the oc_delay don/doff occupation
    on top of core.occupation (the occupation machinery itself
    is in; PLAN-ARMOR.md phase 5)."""
    raise NotImplementedError(
        "stop_donning: the multi-turn don/doff occupation is not ported yet"
    )


def inaccessible_equipment(mon: Monster) -> bool:
    """C: inaccessible_equipment (src/do_wear.c): whether the hero's
    equipment is out of reach (swallowed, or in a container the hero
    cannot open).  The swallow machinery is not ported (PLAN-DROP.md
    phase F item 2), so the equipment is always accessible: the named
    predicate answers False instead of raising, and the 'A' command
    never hits a NotImplementedError."""
    return False


def any_worn_armor_ok(item) -> bool:
    """C: any_worn_armor_ok (src/do_wear.c 3480-3485) -- the blessed
    destroy-armor scroll's getobj filter: anything with a W_ARMOR bit
    is suggested (even a covered-up piece -- C's comment), everything
    else is excluded."""
    return item is not None and bool(item.owornmask & W_ARMOR)


def count_worn_armor(mon: Monster) -> int:
    """C: count_worn_armor (src/do_wear.c 3489-3502) -- the number of
    occupied pieces among the seven armor slots (C's uarm / uarmc /
    uarmh / uarms / uarmg / uarmf / uarmu test); the blessed
    destroy-armor scroll's "gets a choice" gate."""
    n = 0
    for mask in (
        W_ARM,
        W_ARMC,
        W_ARMH,
        W_ARMS,
        W_ARMG,
        W_ARMF,
        W_ARMU,
    ):
        if which_armor(None, mon, mask) is not None:
            n += 1
    return n


def adj_abon(world: World, mon: Monster, item, delta: int) -> List[Event]:
    """C: adjust_attrib (src/do_wear.c 1222-1239), the gear half:
    ``ABON(which) += val`` is computed, never stored
    (attrib.abon reads the worn piece's spe on every query), so
    the live half is the discovery -- C calls learnring(obj,
    observable) when the attribute moved (delta != 0) or the
    attribute is not at an extreme.  The port's discovery is the
    DiscoveryEvent intent (makeknown + the item's known flag,
    applied by process_events); the extremeattr check is dropped
    (the port's abilities are unclamped in the gear cases).  Only
    the two spe-gear types call this (helm of brilliance /
    gauntlets of dexterity); ring ability changes go through
    core.rings."""
    if delta == 0:
        return []
    if _otyp(item) in (O.GAUNTLETS_OF_DEXTERITY.value, O.HELM_OF_BRILLIANCE.value):
        return _discover(world, item, reveal_spe=True)
    return []


def count_worn_stuff(mon: Monster, verbose: bool = False) -> int:
    """C: count_worn_stuff (src/do_wear.c 1733-1766), reduced: the
    number of OCCUPIED worn slots -- the seven armor, the two ring
    fingers, the amulet and the three weapon slots (PLAN-DROP.md
    phase F; the 'A' command's "You are not wearing anything." test).
    C's cloak / suit / shirt outermost-only counting serves the
    single-item default of the 'T' menu, which the console answers by
    letter instead; the C WORN_BLINDF slot is dropped."""
    n = 0
    for mask in (
        W_ARM,
        W_ARMC,
        W_ARMH,
        W_ARMS,
        W_ARMG,
        W_ARMF,
        W_ARMU,
        W_RINGL,
        W_RINGR,
        W_AMUL,
        W_WEP,
        W_SWAPWEP,
        W_QUIVER,
    ):
        if which_armor(None, mon, mask) is not None:
            n += 1
    return n


def doddoremarm(world: World, mon_id: str, rng) -> List[Event]:
    """C: doddoremarm (src/do_wear.c 3022-3057) + the take_off() loop
    (2900-2987): the 'A' command -- take off everything, in
    TAKEOFF_ORDER, in ONE turn (PLAN-DROP.md decision 11: C charges
    one turn for the command and loops; the oc_delay occupation is the
    house rule's one turn).

    The weapon slots take C's do_takeoff branches (2831-2846): a
    cursed primary weapon stays on SILENTLY (C reports nothing there);
    the armor / accessory slots go through dotakeoff, whose refusals
    (the cursed "You can't. It is cursed.", the layering lines) are
    REPORTED and the loop CONTINUES -- C's doddoremarm order does not
    abort on a cursed item (the PLAN-DROP.md §6 trap: an early return
    leaves the boots on with no message).  The take_off order puts
    the cloak before the suit and the suit before the shirt, so the
    layering refusals never fire in the loop.
    """
    from . import wield  # local import: wield imports this module

    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    if count_worn_stuff(mon) == 0:
        return [MessageEvent("You are not wearing anything.")]
    events: List[Event] = []
    was_twoweap = you(mon).twoweap
    for mask in TAKEOFF_ORDER:
        item = which_armor(world, mon, mask)
        if item is None:
            continue
        if mask == W_WEP:
            # C: do_takeoff's W_WEP branch (2831-2838)
            if not item.cursed:
                wield.setuwep(world, mon, None)
                if was_twoweap:
                    events.append(
                        MessageEvent("You are no longer wielding either weapon.")
                    )
                else:
                    events.append(
                        MessageEvent(f"You are {wield.empty_handed(world, mon)}.")
                    )
        elif mask == W_SWAPWEP:
            # C: the W_SWAPWEP branch (2839-2843); setworn cleared
            # twoweap silently if it was on (worn.c 90-91)
            wield.setuswapwep(world, mon, None)
            if was_twoweap:
                events.append(
                    MessageEvent("You are no longer wielding two weapons at once.")
                )
            else:
                events.append(
                    MessageEvent("You no longer have a second weapon readied.")
                )
        elif mask == W_QUIVER:
            # C: the W_QUIVER branch (2844-2846)
            wield.setuqwep(world, mon, None)
            events.append(MessageEvent("You no longer have ammunition readied."))
        else:
            events += dotakeoff(world, mon_id, item.id, rng)
    return events
