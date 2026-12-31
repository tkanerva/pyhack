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

Included with PLAN-EQUIPMENT phase A1 (the write half):

- the writers ``set_intrinsic`` / ``clear_intrinsic`` over the
  intrinsic set and ``set_timeout`` / ``add_timeout`` /
  ``timeout_left`` over ``You.prop_timers`` (C's set_itimeout /
  incr_itimeout), plus ``tick_prop_timers`` (nh_timeout's property
  loop);
- ``w_blocks`` -- the three-case block macro (worn.c 38-44),
  evaluated in ``has_property`` on every query, computed not cached;
- the source query ``innately`` / ``is_innate`` / ``from_what``
  (attrib.c 863-1001) over the role / race innate tables;
- the ``artifact_properties`` hook (phase G1 fills it; empty today).

STUBs / not ported (they come with the systems that need them):

- the per-type ``<Type>_on()`` / ``<Type>_off()`` don/doff side
  effects (the core.worn stubs: the adjust_attrib speed changes, the
  stealth toggle, the recalc) -- the property *queries* work without
  them;
- the UP_ARTIFACT contribution -- ``artifact_properties`` is the
  empty hook until phase G1's artifact table lands.

Simplifications (documented, not bugs):

- the ``world`` argument of has_property() is used by the
  ``w_blocks`` half (the cornuthaum's Role_if(PM_WIZARD) gate) and
  kept for the C hasprop()-shaped call sites.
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

from typing import List, Optional, Set, Tuple

from .objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    Prop,
    W_ARMC,
    W_ARMH,
    W_QUIVER,
    W_SWAPWEP,
    W_TOOL,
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


# C: TIMEOUT (prop.h 135) -- the timeout field of an intrinsic is
# clamped to 0x00ffffff (up to 16 million turns).
TIMEOUT_MAX = 0x00FFFFFF


def _timeout_clamp(val: int) -> int:
    """C: itimeout (potion.c 55-64) -- force ``val`` into the valid
    timeout range: >= TIMEOUT_MAX caps at TIMEOUT_MAX, < 1 zeroes."""
    if val >= TIMEOUT_MAX:
        return TIMEOUT_MAX
    if val < 1:
        return 0
    return val


def set_intrinsic(world: World, mon: Monster, prop: Prop) -> None:
    """C: the ``u.uprops[p].intrinsic |= INTRINSIC`` write -- the
    untimed intrinsic half: ``prop`` joins ``you(mon).intrinsics``.

    C has no set_intrinsic() function in this tree; the intrinsic
    bit is written directly (``u.uprops[p].intrinsic |= ...``) by the
    callers.  The port's writer is the one place the set changes, so
    phase B's <Type>_on hooks never touch ``you(mon).intrinsics``
    directly (PLAN-EQUIPMENT decision 2)."""
    you(mon).intrinsics.add(Prop(prop))


def clear_intrinsic(world: World, mon: Monster, prop: Prop) -> None:
    """C: the ``u.uprops[p].intrinsic &= ~INTRINSIC`` write -- the
    untimed intrinsic half leaves: ``prop`` leaves
    ``you(mon).intrinsics`` (idempotent)."""
    you(mon).intrinsics.discard(Prop(prop))


def set_timeout(world: World, mon: Monster, prop: Prop, val: int) -> None:
    """C: set_itimeout (potion.c 74-79) -- set the timeout field of
    ``prop`` to ``val``, clamped by itimeout.  A value clamped to 0
    removes the timer entry."""
    prop = Prop(prop)
    clamped = _timeout_clamp(val)
    timers = you(mon).prop_timers
    if clamped:
        timers[prop] = clamped
    else:
        timers.pop(prop, None)


def add_timeout(world: World, mon: Monster, prop: Prop, incr: int) -> None:
    """C: incr_itimeout (potion.c 82-86) -- increment the timeout
    field of ``prop`` by ``incr``, clamped by itimeout_incr (the
    current timeout masked to TIMEOUT first, then the increment
    added, then clamped)."""
    prop = Prop(prop)
    timers = you(mon).prop_timers
    current = timers.get(prop, 0) & TIMEOUT_MAX
    set_timeout(world, mon, prop, current + incr)


def timeout_left(world: World, mon: Monster, prop: Prop) -> int:
    """C: ``(u.uprops[p].intrinsic & TIMEOUT)`` -- the turns left on
    ``prop``'s timed intrinsic, 0 when none."""
    return you(mon).prop_timers.get(Prop(prop), 0) & TIMEOUT_MAX


def tick_prop_timers(world: World, mon: Monster) -> List[Tuple[Prop, int]]:
    """C: nh_timeout's property loop (timeout.c 587-948) -- every
    ``prop_timers`` entry counts down by one turn; an entry reaching 0
    drops out.  Returns the ``(prop, remaining)`` pairs that expired
    this tick, in the order they were stored, so the caller (the
    upkeep, PLAN-STATE phase A) can print the "no longer <prop>"
    lines.  A2b-1 reconciled the legacy potion names into this same map:
    HInvis/INVIS, HSee_invisible/SEE_INVIS, HFast/FAST, HLevitation/LEVITATION
    and HDetect_monsters/DETECT_MONSTERS are not separate counters.  The generic
    map is ready for A2b-2's nh_timeout wiring; supported expiry arms remain a
    separate step."""
    timers = you(mon).prop_timers
    expired: List[Tuple[Prop, int]] = []
    for prop in list(timers):
        remaining = timers[prop] - 1
        if remaining <= 0:
            del timers[prop]
            expired.append((prop, remaining))
        else:
            timers[prop] = remaining
    return expired


# C: w_blocks (worn.c 37-44) -- the three-case macro.  The Eyes of
# the Overworld is ART_EYES_OF_THE_OVERWORLD (artilist.h, index 27 --
# the phase-G1 artifact_data re-grounds this literal).
ART_EYES_OF_THE_OVERWORLD = 27


def w_blocks(world: World, item, mask: int) -> Optional[Prop]:
    """C: w_blocks(o, m) (worn.c 38-44) -- which property a worn item
    blocks, if any.  Three cases only (PLAN-EQUIPMENT decision 1):

    - MUMMY_WRAPPING worn as a cloak (``mask & W_ARMC``) blocks
      INVIS;
    - CORNUTHAUM worn as a helmet (``mask & W_ARMH``) blocks
      CLAIRVOYANT -- but not for a Wizard (Role_if(PM_WIZARD);
      C's comment: monsters don't have clairvoyance, so the role
      dependency has no significant effect on their use);
    - the artifact Eyes of the Overworld worn as eyewear
      (``mask & W_TOOL``) blocks BLINDED.

    Returns the blocked Prop, or None when the item blocks nothing.
    C caches the answer in ``u.uprops[p].blocked``; the port
    evaluates it inside has_property on every query (computed, not
    cached)."""
    from .role import PM_WIZARD, role_if

    otyp = int(item.otyp) if item.otyp else 0
    if otyp == int(ObjType.MUMMY_WRAPPING) and mask & W_ARMC:
        return Prop.INVIS
    if (
        otyp == int(ObjType.CORNUTHAUM)
        and mask & W_ARMH
        and not role_if(world, PM_WIZARD)
    ):
        return Prop.CLAIRVOYANT
    if item.oartifact == ART_EYES_OF_THE_OVERWORLD and mask & W_TOOL:
        return Prop.BLINDED
    return None


def artifact_properties(mon: Monster) -> Set[Prop]:
    """The UP_ARTIFACT half of has_property: the props an artifact
    conveys (C: set_artifact_intrinsic, artifact.c 715-893, over the
    artifact's spfx / cspfx).  Phase A lands the hook; phase G1
    fills it from the generated artifact table.  No artifacts exist
    in the port yet, so the answer is always empty."""
    return set()


def _blocked_props(world: World, mon: Monster) -> Set[Prop]:
    """Every prop some worn item of ``mon`` blocks (the union of
    w_blocks over the worn inventory)."""
    blocked: Set[Prop] = set()
    for it in mon.inventory:
        if not it.owornmask or not it.otyp:
            continue
        prop = w_blocks(world, it, it.owornmask)
        if prop is not None:
            blocked.add(prop)
    return blocked


def has_property(world: World, mon: Monster, prop: Prop) -> bool:
    """C: hasprop() -- whether ``mon`` has the property ``prop``:

    - the untimed intrinsic half: ``prop in you(mon).intrinsics``;
    - the timed intrinsic half: ``you(mon).prop_timers[prop] > 0``;
    - the extrinsic half: the prop is the oprop of a worn item;
    - the artifact half: ``artifact_properties(mon)`` (empty until
      phase G1);

    minus a ``w_blocks`` block: a prop conveyed by any source is
    dropped when a worn item blocks it (C's ``... && !B<prop>``
    terms, youprop.h 92 / 182 / 198 / 210).

    Carrying an item does not count -- only worn gear (the
    Item.owornmask bits), exactly C's extrinsic bookkeeping.
    """
    prop = Prop(prop)
    if prop in _blocked_props(world, mon):
        return False
    return (
        prop in you(mon).intrinsics
        or timeout_left(world, mon, prop) > 0
        or prop in worn_properties(mon)
        or prop in artifact_properties(mon)
    )


# ------------------------------------------------------------
# The source query (attrib.c 855-1001)
# ------------------------------------------------------------

# C: attrib.c 853-860 -- the FROM_* source classification reasons.
FROM_NONE = 0
FROM_ROLE = 1  # from experience at level 1
FROM_RACE = 2
FROM_INTR = 3  # intrinsically (eating some corpse or prayer reward)
FROM_EXP = 4  # from experience for some level > 1
FROM_FORM = 5
FROM_LYCN = 6


def innately(world: World, mon: Monster, prop: Prop) -> int:
    """C: innately (attrib.c 863-877) -- which source granted the
    property ``prop`` innately, as a FROM_* reason.

    The port's property model keeps no per-source bits on the
    intrinsic field (one set of Prop, PLAN-ARMOR.md decision 2), so
    the FROMOUTSIDE / FROMFORM arms of C read the same state the
    query uses: FROMOUTSIDE is "in the intrinsic set but not granted
    by a level table" and FROMFORM is "polymorphed into a form that
    carries the prop".  The level-table arms (FROMEXPER / FROMRACE)
    read core.attrib.check_innate_abil (the role / race innate
    tables, attrib.c 788-851).  Precedence is C's: level 1 role,
    then level 1+ race, then outside, then form."""
    from .attrib import FROMEXPER, FROMRACE, check_innate_abil
    from .rules import is_polymorphed

    prop = Prop(prop)
    row = check_innate_abil(world, prop, FROMEXPER)
    if row is not None:
        return FROM_ROLE if row.level == 1 else FROM_EXP
    if check_innate_abil(world, prop, FROMRACE) is not None:
        return FROM_RACE
    if prop in you(mon).intrinsics and not is_polymorphed(mon):
        return FROM_INTR
    if is_polymorphed(mon) and prop in you(mon).intrinsics:
        return FROM_FORM
    return FROM_NONE


def is_innate(world: World, mon: Monster, prop: Prop) -> int:
    """C: is_innate (attrib.c 879-900) -- the prop source query, with
    the caller's specificity tweaks over innately():

    - DRAIN_RES while a lycanthrope (``u.ulycn`` is a monster) is
      FROM_LYCN, not the form generic;
    - FAST while Very_fast (a timed FAST or a worn FAST) is FROM_NONE
      -- "can't become very fast innately";
    - JUMPING for a Knight whose extrinsic half is empty is FROM_ROLE
      (the knight's intrinsic jumping is limited, the extrinsic is
      more versatile, so C ignores innateness when equipment claims
      it);
    - BLINDED on an eyeless hero (no haseyes) and BLND_RES granted
      by the form are FROM_FORM.

    Returns a FROM_* reason (FROM_NONE when the prop is not innate).
    """
    from .mondata import haseyes
    from .role import PM_KNIGHT, role_if

    prop = Prop(prop)
    if prop == Prop.DRAIN_RES and you(mon).ulycn >= 0:
        return FROM_LYCN
    if prop == Prop.FAST and (
        timeout_left(world, mon, Prop.FAST) > 0 or Prop.FAST in worn_properties(mon)
    ):
        return FROM_NONE
    innateness = innately(world, mon, prop)
    if innateness != FROM_NONE:
        return innateness
    if (
        prop == Prop.JUMPING
        and role_if(world, PM_KNIGHT)
        and not (
            Prop.JUMPING in worn_properties(mon)
            or timeout_left(world, mon, Prop.JUMPING) > 0
        )
    ):
        return FROM_ROLE
    if (prop == Prop.BLINDED and mon.mdata is not None and not haseyes(mon.mdata)) or (
        prop == Prop.BLND_RES and innately(world, mon, prop) == FROM_FORM
    ):
        return FROM_FORM
    return FROM_NONE


def from_what(world: World, mon: Monster, prop: Prop) -> str:
    """C: from_what (attrib.c 904-1001) -- the "because of ..." suffix
    naming the most significant source of ``prop``, or "" when the
    source is not one of the named ones.

    The port carries no wizard/debug gate (C only answers in wizard
    mode) and no roleplay blind/deaf, ucreamed or FAST special cases
    (no state for them), so the ladder runs: innateness
    (FROM_ROLE / FROM_RACE -> " innately", FROM_INTR ->
    " intrinsically", FROM_EXP -> " because of your experience",
    FROM_LYCN -> " due to your lycanthropy", FROM_FORM -> " from your
    creature form"), then a worn item conveying the prop
    (" because of <item>"), then the blocking arms for negative
    indices (attrib.c 977-997: BLINDED -> the Eyes of the
    Overworld, INVIS -> the mummy wrapping, CLAIRVOYANT -> the
    cornuthaum).  The item name is the OBJECTS row name (the port
    has no ysimple_name)."""
    prop = Prop(prop)
    if prop.value < 0:
        return ""
    innateness = is_innate(world, mon, prop)
    if innateness in (FROM_ROLE, FROM_RACE):
        return " innately"
    if innateness == FROM_INTR:
        return " intrinsically"
    if innateness == FROM_EXP:
        return " because of your experience"
    if innateness == FROM_LYCN:
        return " due to your lycanthropy"
    if innateness == FROM_FORM:
        return " from your creature form"
    for it in mon.inventory:
        if not it.owornmask or not it.otyp:
            continue
        if OBJECTS[it.otyp].oprop == prop.value:
            return " because of %s" % OBJECTS[it.otyp].name
    return ""


def what_blocks(world: World, mon: Monster, prop: Prop) -> str:
    """C: from_what's negative-index half (attrib.c 977-997) -- the
    "because of <blocker>" suffix for a blocked property, "" when no
    worn item blocks it."""
    for it in mon.inventory:
        if not it.owornmask or not it.otyp:
            continue
        if w_blocks(world, it, it.owornmask) == prop:
            return " because of %s" % OBJECTS[it.otyp].name
    return ""


__all__ = [
    "FROM_EXP",
    "FROM_FORM",
    "FROM_INTR",
    "FROM_LYCN",
    "FROM_NONE",
    "FROM_RACE",
    "FROM_ROLE",
    "TIMEOUT_MAX",
    "add_timeout",
    "artifact_properties",
    "clear_intrinsic",
    "from_what",
    "has_property",
    "hero_displaced",
    "hero_invis",
    "innately",
    "is_innate",
    "set_intrinsic",
    "set_timeout",
    "tick_prop_timers",
    "timeout_left",
    "w_blocks",
    "what_blocks",
    "worn_properties",
]
