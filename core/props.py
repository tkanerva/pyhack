"""Intrinsic / extrinsic properties: the query half of the prop-system
port (the include/prop.h hasprop() macro + the src/intr.c query side;
PLAN-ARMOR.md: the u.uprops[] work that unlocks the core.worn
``<Type>_on()`` / ``<Type>_off()`` side-effect stubs).

The C model is u.uprops[] -- one struct uprop per P_* value with an
active bitmask (UP_INHERENT / UP_EXTRINSIC / UP_ARTIFACT / UP_TEMP /
UP_BLOCKED) kept updated by set_intrinsic() / clear_intrinsic() as
gear is donned and doffed and spells and potions kick in.  pyhack
splits that in two, matching the rest of the port (computed, never
cached -- the uac() style of core.worn, PLAN-ARMOR.md decision 2):

- the *intrinsic* state lives on the hero's `struct you` extra:
  ``you(mon).intrinsics`` (the ``You`` dataclass behind
  ``Monster.you``, PLAN-MONSTER-SPLIT.md Phase 2), a set of
  core.objects.Prop (the UP_INHERENT / UP_TEMP half of C's uprops;
  artifacts have no home in the subset yet).  The set IS the state --
  no per-source counters.  C's `u.uprops[]` is the hero's, so the
  query is hero-only: there is no `mintrinsics` on a monster.
- the *extrinsic* contribution of the worn gear is derived on every
  query: the OBJECTS row oprop of each item carrying a worn mask
  (Item.owornmask) -- the same inventory scan which_armor() uses
  (core.worn).  Donning / doffing needs no property bookkeeping: the
  worn mask changes and the next query agrees.

The derivation follows C's setworn (worn.c 93-128) exactly:

- the extrinsic block is skipped for the ``W_SWAPWEP`` and ``W_QUIVER``
  slots -- a wielded or quivered item grants nothing, whatever its row;
- the ``W_WEP`` slot grants only when the wielded object is a weapon or
  a weapon-tool (``obj->oclass == WEAPON_CLASS || is_weptool(obj)``) --
  so a potion in the hand conveys nothing;
- every other slot (suit, cloak, helmet, shield, gloves, boots, shirt,
  both ring slots, amulet, eyewear) grants unconditionally;
- the one row that conveys a pair: a worn alchemy smock confers
  poison *and* acid resistance (the altprop rule, worn.c 566-575; the
  apron check in mondata.c's Resists_Elem fallback, 188-193), even
  though its ``oc_oprop`` can only say POISON_RES.

Included (implemented and tested, tests/test_props.py):

- ``has_property(world, mon, prop)`` -- C hasprop(): the prop is in
  ``you(mon).intrinsics`` (the hero's ``You`` extra) or is the oprop
  of a worn item;
- ``worn_properties(mon)`` -- the prop set the worn gear conveys
  (the extrinsic half); the scan is over the carrier's inventory,
  like which_armor() (no level state needed).

STUBs / not ported (they come with the systems that need them):

- the UP_BLOCKED bookkeeping (maskprop / unmaskprop / w_blocks) --
  the block interactions (a shield of shock resistance blocking the
  cloak's);
- the per-type ``<Type>_on()`` / ``<Type>_off()`` don/doff side
  effects (the core.worn stubs: the adjust_attrib speed changes, the
  stealth toggle, the recalc) -- the property *queries* work without
  them;
- UP_TEMP (addtimed_intrinsic: the timed prop effects of spells and
  potions) and UP_ARTIFACT (artifact intrinsics) -- needs the spell /
  potion / artifact ports.

Simplifications (documented, not bugs):

- the ``world`` argument of has_property() is accepted for the C
  hasprop()-shaped call sites but unused by the current halves (the
  scan is local to the carrier) -- the future blocked / artifact
  halves that need level state fit the signature without changes;
- a worn item with no fine identity (Item.otyp == 0, the coarse-only
  demo items) conveys no prop -- the oprop comes from the OBJECTS
  row, which needs the fine identity (the test_worn.py _item()
  pattern);
- C records the worn slot bit in u.uprops[p].extrinsic (``wp->w_mask``)
  so two rings of one property coexist; the port asks the same
  question per item, which is equivalent for a single-slot item and
  all the queries that want only "does this prop hold".
"""

from __future__ import annotations

from typing import Set

from .objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    Prop,
    W_ARMC,
    W_QUIVER,
    W_SWAPWEP,
    W_WEP,
)
from .weapon import is_weptool
from .types import (
    Monster,
    World,
    you,
)


def worn_properties(mon: Monster) -> Set[Prop]:
    """The props the worn gear conveys (C: the u.uprops[p].extrinsic
    counters, derived from the worn masks on every query).

    The scan is over ``mon.inventory`` for the Item.owornmask bits --
    the which_armor() mechanism (core.worn): armor, accessories and
    the wielded weapon alike.  An item with a fine identity
    (Item.otyp) contributes its OBJECTS row oprop (0 = conveys
    nothing) -- but only through the slots C gives for it: the
    ``W_WEP`` slot needs a weapon or weapon-tool, and the
    ``W_SWAPWEP`` / ``W_QUIVER`` slots never give anything.
    """
    props: Set[Prop] = set()
    for it in mon.inventory:
        if not it.owornmask or not it.otyp:
            continue
        mask = it.owornmask
        # C (worn.c 93-128): a slot mask with only W_SWAPWEP / W_QUIVER
        # bits is skipped whole -- the item is only in a never-granting
        # slot.
        mask &= ~(W_SWAPWEP | W_QUIVER)
        if not mask:
            continue
        if mask & W_WEP and not (
            int(it.oclass) == int(ObjClass.WEAPON) or is_weptool(it)
        ):
            # C: "Prevent getting/blocking intrinsics from wielding
            # potions" -- a wielded non-weapon conveys nothing (the
            # weapon-tool exception is is_weptool's job).
            mask &= ~W_WEP
            if not mask:
                continue
        p = OBJECTS[it.otyp].oprop
        if p:
            props.add(Prop(p))
        # the alchemy smock: a worn apron confers poison AND acid
        # resistance (worn.c's altprop 566-575 / mondata.c's apron
        # check 188-193) even though oc_oprop can only say POISON_RES
        if it.otyp == int(ObjType.ALCHEMY_SMOCK) and it.owornmask & W_ARMC:
            props.add(Prop.POISON_RES)
            props.add(Prop.ACID_RES)
    return props


def hero_invis(world: World) -> bool:
    """C: Invis (include/youprop.h 198) -- ``(HInvis || EInvis) &&
    !BInvis``: the hero is invisible when an INTRINSIC (the polymorph
    into an invisible form, polymorph.py 264; a potion) or a WORN item
    (the ring / cloak of invisibility -- the OBJECTS row's oprop)
    conveys ``Prop.INVIS``.

    The state IS this query -- the port stores no invisibility
    counter: ``you(hero).intrinsics`` carries the intrinsic half and
    ``worn_properties`` the extrinsic one (the computed-not-cached
    style of has_property).  C's BInvis (the blocked bit) is the
    UP_BLOCKED bookkeeping the port has not got, so the !BInvis term
    is vacuously true.

    The readers: core.shk's u_entered_shop "senses your presence" head
    and block_door's "senses your motion", and core.vision's
    m_can_see_u (C's ``!Invis || perceives(m->data)``)."""
    return has_property(world, world.hero, Prop.INVIS)


def hero_displaced(world: World) -> bool:
    """C: Displaced (include/youprop.h 202-204) -- ``(HDisplaced ||
    EDisplaced)``: the hero's displaced image shows instead of the hero
    when an INTRINSIC (the shimmering dragon armor, eat.c 1271-1273's
    timed ``incr_itimeout(&HDisplaced, d(6, 6))``) or a WORN item
    (the cloak / scales of displacement -- the OBJECTS row's oprop)
    conveys ``Prop.DISPLACED``.

    As with ``hero_invis`` the state IS this query: ``you(hero)
    .intrinsics`` carries the intrinsic half and ``worn_properties``
    the extrinsic one.  The readers are core.monmove's ``set_apparxy``
    (monmove.c 2220), core.mcastu's ``cursetxt`` / ``castmu`` /
    ``mcast_summon_mons`` / ``mcast_insects`` message arms and the
    priest / shopkeeper ``monnear`` attack lines."""
    return has_property(world, world.hero, Prop.DISPLACED)


def has_property(world: World, mon: Monster, prop: Prop) -> bool:
    """C: hasprop() -- whether ``mon`` has the property ``prop``: in
    ``you(mon).intrinsics`` (the hero's You extra -- the inherent /
    temp half, e.g. a potion of cold resistance or a species trait) or
    conveyed by worn gear (the extrinsic half, e.g. a worn ring of
    fire resistance).

    Carrying an item does not count -- only worn gear (the
    Item.owornmask bits), exactly C's extrinsic bookkeeping.
    """
    prop = Prop(prop)
    return prop in you(mon).intrinsics or prop in worn_properties(mon)


__all__ = ["has_property", "hero_displaced", "hero_invis", "worn_properties"]
