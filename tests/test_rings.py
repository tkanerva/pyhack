"""Tests for core.rings -- PLAN-RING.md phase 6 (the ring spec).

C ground truth: this tree has NO rings.c -- the ring code lives in
src/do_wear.c (NetHack folded the old rings.c into it):

- ``Ring_on`` (do_wear.c 1241-1344) is the per-ring ``switch``.  Its
  caller ``accessory_or_armor_on`` runs ``setworn(obj, mask)`` ->
  ``Ring_on`` -> ``on_msg(obj)`` (2408-2415), so a ring's effect (and
  any effect message, e.g. ``self_invis_message()`` for
  RIN_INVISIBILITY) happens BEFORE the inventory line.  ``Ring_on``
  opens by unwielding the ring if it happened to be the wielded /
  alternate / quivered weapon (1247-1254) -- a ring is a legal weapon.
- ``Ring_off_or_gone`` (1346-1446) is the takeoff switch; its caller
  ``armor_or_accessory_off`` calls ``off_msg(obj)`` FIRST for a ring
  (1809-1817: "you were wearing a moonstone ring (on right hand)" --
  the hand is still named because the mask has not been cleared yet),
  then ``Ring_off`` (1448-1452).
- ``learnring`` (1192-1220) is the ONE discovery rule.  ``observed`` +
  type unknown + ``ring->dknown`` -> ``makeknown()`` ( =
  ``discover_object(otyp, TRUE, TRUE, TRUE)``, hack.h 1547); observed
  + type already known -> ``observe_object()`` (o_init.c 440-451); and
  then, whenever ``ring->dknown && oc_name_known``, a row with
  ``oc_charged`` sets ``ring->known = 1`` -- the enchantment is
  revealed flat, "might be +0" (1213-1219).  Because that second half
  re-reads ``oc_name_known``, ONE learnring call can both discover the
  type and reveal its enchantment.
- ``adjust_attrib`` (1222-1239) is the ABON half of the three ability
  rings and prints NOTHING (only ``disp.botl``).  The "You feel
  strong!" wording the port reuses is ``adjattrib``'s
  (attrib.c 194-195, with the plusattr[] / minusattr[] tables at
  10-15), which the ring code never calls.
- the 28 ring rows are objects.h 741-827, all built by the ``RING()``
  macro (736-740), which puts the row's property in ``oc_oprop`` and
  the row's ``spec`` in the ``BITS`` chrg slot (oc_charged).  C has no
  FIRST_RING / LAST_RING marker (objects.h only marks the generics,
  amulets, spells and gems), so the port's RING_FIRST / RING_LAST are
  derived from the object-number run.  ``MEAT_RING`` is FOOD_CLASS
  (objects.h 1064), which is why C's "is this a ring?" test is
  ``obj->oclass == RING_CLASS || obj->otyp == MEAT_RING``
  (do_wear.c 2219, 2408).

The architecture under test:

- ``ring_on`` / ``ring_off`` are *producers*: they return events and
  mutate no object-identity state.  The discovery mutation
  (``Item.dknown`` / ``Item.known`` + the per-game ``oc_name_known`` /
  ``oc_encountered``) happens only in the core choke point
  ``rules.apply_discovery``, reached through ``process_events`` (from
  ``worn.dowear`` / ``worn.dotakeoff``) or directly here.
- the ability a worn ring changes is COMPUTED on every query
  (``rules.current_ability``) and a protection ring's AC is read from
  the worn mask by ``worn.uac`` -- neither is cached, so a don/doff and
  the next query agree by construction.
- ``tick_rings`` is the per-turn upkeep ``core.step`` runs for every
  actor, and it draws the rng only when a wearing actually needs a roll
  (the determinism house rule).  The ring of REGENERATION is not here:
  its effect is C's ``regen_hp`` (core.rules.regen_hp).

Ring items are built from the REAL ``core.objects`` rows (``_ring``), so
``is_ring``, ``oprop`` and the ``charged`` flag the discovery reads are
the C values.  A ring whose identity the C code hides behind a shuffled
description (every ring with a ``descr``) starts with
``oc_name_known == 0`` -- ``core.o_init`` enforces that at import time.

Deferred with their systems (not tested here, by design): ring
generation (the mksobj RING branch), the *active* effect of the feel-it
rings (levitation / stealth / invisibility / see-invisible), per-turn
hunger, conflict routing, and the UI wiring of ``ring_name`` (the
console still shows ``Item.name``).  The per-turn POLYMORPH ring is
landed (the polymorph wave's phase D, allmain.c 326-339) and pinned in
tests/test_polymorph.py.

The port renderings this file pins, and where they part company with
C (all of them port-wide, so none is this suite's to change alone):

- **message order.**  C goes setworn -> Ring_on -> on_msg; the port
  emits the inventory line first and the effect message after
  (test_dowear_applies_discovery).
- **the ability-ring feedback.**  C's ring path is silent (see above);
  the port prints the adjattrib wording, "very " whenever |spe| > 1
  (test_attribute_messages).
- **the enchantment.**  C renders it as a PREFIX -- xname's
  ``Sprintf(eos(prefix), "%+d ", obj->spe)`` for a
  ``known && oc_charged`` RING (objnam.c 1502-1504) -- so C says
  "+1 ring of protection".  The port prints a trailing " (+1)" (the
  same convention test_invent.py documents at its 596-600).
- **an unidentified ring's name.**  C: ``!dknown`` -> the bare "ring"
  (objnam.c 905-906), otherwise ``nn`` -> "ring of <name>", ``un`` ->
  "ring called <user name>", else ``Sprintf(buf, "%s ring", dn)`` --
  the STONE description (911-912), so a seen but unidentified ring
  reads "wooden ring" / "iron ring".  The port answers "ring".
- **the per-turn upkeep.**  ``tick_rings`` draws nothing unless a
  wearing needs a roll; the hero's regeneration (C's ``regen_hp``,
  which draws ``rn2(100)`` every turn the hero is hurt, allmain.c
  665-671) is ``core.rules.regen_hp`` and runs in ``step`` -- the ring
  of regeneration is its ``U_CAN_REGEN()`` arm, not a ring tick.
"""

from __future__ import annotations

import itertools
import random

from core import TakeOffCommand, WaitCommand, WearCommand, step
from core.events import DamageEvent, DiscoveryEvent, MessageEvent
from core.monst import MONS, PM_GOBLIN
from core.o_init import typename
from core.objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    Prop,
    W_ARMC,
    W_ARMF,
    W_RING,
    W_RINGL,
    W_RINGR,
    W_WEP,
)
from core.props import has_property, worn_properties
from core.rings import (
    RING_FIRST,
    RING_LAST,
    is_ring,
    learnring,
    ring_name,
    ring_off,
    ring_on,
    tick_rings,
)
from core.rules import apply_discovery, current_ability, process_events, regen_hp
from core.types import (
    Item,
    Monster,
    ObjectType,
    you,
)
from core.uhitm import uhitm
from core.weapon import P_SKILLED, Skill, Skills
from core.worn import _type_off, _type_on, dotakeoff, dowear, uac
from conftest import SeqRng, make_hero, make_world

_ids = itertools.count()


# ------------------------------------------------------------
# fixtures
# ------------------------------------------------------------


def _ring(otyp: ObjType, spe: int = 0, owornmask: int = 0, name=None) -> Item:
    """A runtime Item with the fine identity of the ring table row
    `otyp` (so ``is_ring`` / ``oprop`` / ``charged`` are the C values).

    ``dknown`` / ``bknown`` are True: the suite's fixtures are objects
    the hero has seen up close AND knows the BUC state of (doname's
    BUC gate, objnam.c 1320), and the phase C message routing
    (PLAN-INVENT.md item 4) renders a real-otyp item through objnam --
    an UNseen ring is the bare word "ring" (objnam.c 905-908's !dknown
    arm), which would make every message pin below an unknown-object
    pin.  The
    TYPE's table state (oc_name_known) is the WORLD's and is NOT set
    here: `_add` registers it (``known=True`` by default; the
    discovery tests pass ``known=False``)."""
    row = OBJECTS[otyp.value]
    return Item(
        id=f"ring_{next(_ids)}",
        otype=ObjectType.RING,
        name=name if name is not None else f"ring of {row.name}",
        otyp=otyp.value,
        oclass=int(ObjClass.RING),
        spe=spe,
        owornmask=owornmask,
        dknown=True,
    )


def _armor(otyp: ObjType, owornmask: int = 0) -> Item:
    """A runtime Item with the fine identity of an armour row (only the
    worn-mask dispatch of core.worn needs one); ``dknown`` for the
    same reason as ``_ring`` (the phase C routing renders the real
    name only for a seen object)."""
    row = OBJECTS[otyp.value]
    return Item(
        id=f"armor_{next(_ids)}",
        otype=ObjectType.ARMOR,
        name=row.name,
        otyp=otyp.value,
        oclass=int(ObjClass.ARMOR),
        owornmask=owornmask,
        dknown=True,
    )


def _add(w, mon, item, known: bool = True) -> Item:
    """Carry `item` in `mon`'s inventory (and the world registry).

    The item is marked SEEN up close (Item.dknown, C: observe_object)
    when it is not already: the phase C message routing (PLAN-
    INVENT.md item 4) renders real-otyp items through objnam, and an
    undiscovered ring is the bare word "ring".  With `known` (the
    default) the TYPE's discovered state is registered too -- the same
    bookkeeping apply_discovery does (C: makeknown), because the
    renderers read the TABLE through objnam's _nn.  `known=False`
    keeps a discovery test's world clean: the suite's learnring /
    ring_name tests pin the not-yet-known state and would all break
    if every carried ring arrived pre-known."""
    item.carrier = mon.id
    mon.inventory.append(item)
    w.items[item.id] = item
    if item.otyp and not item.dknown:
        item.dknown = True
    if item.otyp and not item.bknown:
        item.bknown = True
    if known and item.otyp:
        w.obj_tables.name_known.add(item.otyp)
        w.obj_tables.encountered.add(item.otyp)
    return item


def _discover(w, otyp: ObjType, item_id=None) -> None:
    """Learn the type the way the core does (through apply_discovery)."""
    apply_discovery(
        w,
        DiscoveryEvent(
            otyp=otyp.value,
            item_id=item_id,
            mark_known=True,
            mark_encountered=True,
        ),
    )


class CountingRng:
    """A SeqRng that counts its draws (the per-turn determinism audit)."""

    def __init__(self, *values):
        self._values = list(values)
        self.draws = 0

    def randint(self, a, b):
        self.draws += 1
        return self._values.pop(0)

    def choice(self, seq):
        self.draws += 1
        return self._values.pop(0)

    def shuffle(self, seq):
        self.draws += 1


class CountingRandom:
    """random.Random behind a draw counter (the step() audit)."""

    def __init__(self, seed):
        self._inner = random.Random(seed)
        self.draws = 0

    def randint(self, a, b):
        self.draws += 1
        return self._inner.randint(a, b)

    def choice(self, seq):
        self.draws += 1
        return self._inner.choice(seq)

    def shuffle(self, seq):
        self.draws += 1
        self._inner.shuffle(seq)


def _typed_goblin() -> Monster:
    data = MONS[PM_GOBLIN]
    assert data is not None
    return Monster(
        id="gob_0",
        name=data.pmnames[2],
        pos=(7, 4),
        hp=8,
        max_hp=8,
        ac=data.ac,
        mdata=data,
    )


def _hero_with_sword(**kw):
    """The demo hero's weapon wiring (test_uhitm's helper): the short
    sword wielded, P_SKILLED with it, ulevel 1 / ustr 12 / udex 12 -> the
    to-hit bonus is weapon_hit_bonus(+2) + abon(12,12,1)(+1) + 0 = +3."""
    hero = make_hero(**kw)
    you(hero).ulevel, you(hero).ustr, you(hero).udex = 1, 12, 12
    skills = Skills()
    skills.skill[int(Skill.P_SHORT_SWORD)] = P_SKILLED
    skills.max_skill[int(Skill.P_SHORT_SWORD)] = P_SKILLED
    you(hero).skills = skills
    sword = Item(
        id="sword_0",
        otype=ObjectType.WEAPON,
        name="short sword",
        otyp=ObjType.SHORT_SWORD.value,
        oclass=int(ObjClass.WEAPON),
        owornmask=W_WEP,  # PLAN-DROP phase C: the bit is the wield
    )
    hero.inventory.append(sword)
    return hero, sword


# ------------------------------------------------------------
# A. The discovery contract (the headline)
# ------------------------------------------------------------


def test_ring_on_is_a_pure_producer():
    """The KEY architectural test: ring_on DECIDES, the core APPLIES.

    The ring is a +1 ring of protection: C's Ring_on (do_wear.c 1334-1342)
    takes ``observable = (obj->spe != 0)`` -> learnring(obj, TRUE), whose
    first half makeknown()s the type and whose second half then sees the
    freshly-set oc_name_known and sets ring->known -- so ``reveal_spe``
    and ``mark_known`` come out of the SAME learnring call (1213-1219).
    do_wear.c 1247-1254 also unwields the ring first when it was the
    wielded / alternate / quivered weapon; ring_on here is a pure
    producer, so that half belongs to the caller (setworn).
    """
    w = make_world()
    hero = w.hero
    # a ring NOT carried through _add and NOT pre-observed: this test
    # pins that ring_on mutates nothing, so the fixture must leave the
    # discovery state alone (the _add helper marks carried items seen --
    # C: observe_object -- and _ring sets dknown for the message pins;
    # this test wants the UNKNOWN state, so it clears the flag)
    ring = _ring(ObjType.RIN_PROTECTION, spe=1)
    ring.dknown = False
    ring.carrier = hero.id
    hero.inventory.append(ring)
    w.items[ring.id] = ring

    ev = ring_on(w, hero, ring)
    assert len(ev) == 1
    assert isinstance(ev[0], DiscoveryEvent)
    d = ev[0]
    assert d.otyp == ring.otyp
    assert d.item_id == ring.id
    assert d.mark_known is True
    assert d.mark_encountered is True
    assert d.reveal_spe is True

    # nothing mutated: not the item, not the object table
    assert ring.dknown is False
    assert ring.known is False
    assert ring.otyp not in w.obj_tables.name_known
    assert ring.otyp not in w.obj_tables.encountered

    # the core applies it (no further events: a discovery is silent)
    assert process_events(w, ev, SeqRng()) == []
    assert ring.dknown is True
    assert ring.known is True  # a charged ring whose type is now known
    assert ring.otyp in w.obj_tables.name_known
    assert ring.otyp in w.obj_tables.encountered


def test_wearing_marks_seen():
    """Any ring, after dowear (which applies the event), is seen.

    C's Ring_on has nothing to say about a resistance ring -- it is one
    of the bare ``break`` cases (do_wear.c 1267-1276) -- so no discovery
    fires there.  "Seen" is the port's model of obj->dknown +
    oc_encountered: an unseen RING_CLASS object starts with dknown 0
    (clear_dknown, mkobj.c 828-848) and observe_object() (o_init.c
    440-451) is what turns it on.
    """
    w = make_world()
    ring = _add(w, w.hero, _ring(ObjType.RIN_FIRE_RESISTANCE))
    dowear(w, "player", ring.id, SeqRng())
    assert ring.dknown is True
    assert ring.owornmask & W_RING
    assert ring.otyp in w.obj_tables.encountered


def test_learnring_branches():
    """C's learnring branches, as emitted flags AND post-apply state.

    learnring (do_wear.c 1192-1220) has exactly two halves:

    1. ``if (observed)``: type already known -> observe_object(ring)
       (dknown = 1, oc_encountered, NO makeknown); type unknown but the
       ring is dknown -> makeknown(otyp) (known + encountered + the
       wisdom exercise).  The ``#if 0`` arm means an unobserved ring is
       never discovered here.
    2. ``if (ring->dknown && oc_name_known)``: a charged row sets
       ring->known = 1.

    So case 2 keeps mark_known True only as an idempotent request: C's
    observe_object passes mark_as_known = FALSE (o_init.c 449), which is
    a no-op anyway because the type is already known.  Case 3's
    mark_encountered is the port's "worn is seen" convention -- C's
    learnring does nothing at all for an unobserved ring whose type is
    unknown.
    """
    # observed + type unknown -> the type is discovered
    w = make_world()
    ring = _add(w, w.hero, _ring(ObjType.RIN_PROTECTION, spe=1), known=False)
    ev = learnring(w, w.hero, ring, observed=True)
    assert len(ev) == 1
    assert ev[0].mark_known is True
    assert ev[0].mark_encountered is True
    process_events(w, ev, SeqRng())
    assert ring.otyp in w.obj_tables.name_known
    assert ring.dknown is True

    # observed + type ALREADY known -> idempotent (the type stays known,
    # the item is still marked seen)
    w2 = make_world()
    ring2 = _add(w2, w2.hero, _ring(ObjType.RIN_PROTECTION, spe=1), known=False)
    _discover(w2, ObjType.RIN_PROTECTION)
    ev = learnring(w2, w2.hero, ring2, observed=True)
    assert ev[0].mark_known is True
    process_events(w2, ev, SeqRng())
    assert ring2.dknown is True
    assert [t for t in w2.obj_tables.disco if t == ring2.otyp] == [ring2.otyp]

    # NOT observed (a passive ring) + type unknown -> seen only
    w3 = make_world()
    ring3 = _add(w3, w3.hero, _ring(ObjType.RIN_WARNING), known=False)
    ev = learnring(w3, w3.hero, ring3, observed=False)
    assert ev[0].mark_known is False
    assert ev[0].mark_encountered is True
    process_events(w3, ev, SeqRng())
    assert ring3.dknown is True
    assert ring3.otyp not in w3.obj_tables.name_known


def test_enchantment_revealed_only_for_charged_known():
    """learnring's second half (do_wear.c 1213-1219): the enchantment of
    a CHARGED ring is revealed once the ring is dknown and its type
    known -- and the comment there stresses "might be +0", so the test
    is about oc_charged, never about spe != 0.

    ``oc_charged`` is the RING macro's chrg slot (objects.h 736-740),
    i.e. the row's ``spec``: exactly six rows have it (adornment, gain
    strength, gain constitution, increase accuracy, increase damage,
    protection).  Only four of those ever reach learnring -- C's
    Ring_on gives the two increase rings no learnring call at all
    (1325-1330), so their enchantment is never revealed.
    """
    # a charged ring (protection) seen + type known -> Item.known
    w = make_world()
    ring = _add(w, w.hero, _ring(ObjType.RIN_PROTECTION, spe=2))
    _discover(w, ObjType.RIN_PROTECTION)
    ev = learnring(w, w.hero, ring, observed=False)
    assert ev[0].mark_known is True
    assert ev[0].reveal_spe is True
    process_events(w, ev, SeqRng())
    assert ring.known is True

    # ...but a charged ring whose TYPE is still unknown keeps it hidden
    w2 = make_world()
    ring2 = _add(w2, w2.hero, _ring(ObjType.RIN_PROTECTION, spe=2), known=False)
    ev = learnring(w2, w2.hero, ring2, observed=False)
    assert ev[0].mark_known is False
    assert ev[0].reveal_spe is False
    process_events(w2, ev, SeqRng())
    assert ring2.known is False

    # a NON-charged ring never reveals an enchantment there is none of
    w3 = make_world()
    ring3 = _add(w3, w3.hero, _ring(ObjType.RIN_FIRE_RESISTANCE))
    _discover(w3, ObjType.RIN_FIRE_RESISTANCE)
    ev = learnring(w3, w3.hero, ring3, observed=False)
    assert ev[0].reveal_spe is False
    process_events(w3, ev, SeqRng())
    assert ring3.known is False
    assert OBJECTS[ObjType.RIN_FIRE_RESISTANCE.value].charged == 0


def test_apply_discovery_is_idempotent():
    """A second identical DiscoveryEvent inserts nothing.

    discover_object (o_init.c 453-494) is gated on
    ``(!oc_name_known && mark_as_known) || (!oc_encountered &&
    mark_as_encountered) || (Samurai && Japanese_item_name())``, so once
    the type is known AND encountered the whole block -- the disco[]
    insert included -- is skipped.
    """
    w = make_world()
    ring = _add(w, w.hero, _ring(ObjType.RIN_GAIN_STRENGTH, spe=1), known=False)
    ev = learnring(w, w.hero, ring, observed=True)
    apply_discovery(w, ev[0])
    snap = (
        set(w.obj_tables.name_known),
        set(w.obj_tables.encountered),
        list(w.obj_tables.disco),
    )
    assert apply_discovery(w, ev[0]) == []
    assert (
        set(w.obj_tables.name_known),
        set(w.obj_tables.encountered),
        list(w.obj_tables.disco),
    ) == snap
    assert ring.dknown is True and ring.known is True


def test_apply_discovery_looks_item_up_by_id():
    """An event naming an item that is not in the world still updates the
    table and touches no item (C's makeknown is type-level).

    makeknown(x) is ``discover_object(x, TRUE, TRUE, TRUE)`` (hack.h
    1547) -- it takes the object TYPE index, not the object.  (The one
    object-level half is observe_object, which also sets obj->dknown and
    skips generic objects and a hallucinating hero, o_init.c 447.)
    """
    w = make_world()
    e = DiscoveryEvent(
        otyp=ObjType.RIN_WARNING.value,
        item_id="not_in_the_world",
        mark_known=True,
        mark_encountered=True,
        reveal_spe=True,
    )
    assert apply_discovery(w, e) == []
    assert ObjType.RIN_WARNING.value in w.obj_tables.name_known
    assert "not_in_the_world" not in w.items


# ------------------------------------------------------------
# B. Ability rings (computed, never cached)
# ------------------------------------------------------------


def test_current_ability_is_computed():
    """The ability a worn ring changes is recomputed from the worn mask.

    C's counterpart is adjust_attrib (do_wear.c 1222-1239) /
    Ring_off_or_gone (1415-1423): ``ABON(which) += val`` on the way on and
    ``ABON(which) -= obj->spe`` on the way off, i.e. the bonus lives in
    ABON and ACURR reads base + bonus at query time -- two worn rings of
    gain strength really do add (there is one ABON per attribute, not one
    per hand).  C also clamps the total (ACURR's STR18(100) cap and
    attrib.c's ATTRMAX) and skips learnring when the value is stuck at a
    limit (``extremeattr``); the port has no cap, which no assertion here
    reaches (base 12 + spe).
    """
    w = make_world()
    hero = w.hero
    assert current_ability(hero, "str") == 12
    assert current_ability(hero, "con") == 12
    assert current_ability(hero, "cha") == 12

    left = _add(w, hero, _ring(ObjType.RIN_GAIN_STRENGTH, spe=2, owornmask=W_RINGL))
    assert current_ability(hero, "str") == 14
    right = _add(w, hero, _ring(ObjType.RIN_GAIN_STRENGTH, spe=2, owornmask=W_RINGR))
    assert current_ability(hero, "str") == 16  # the second worn ring adds on

    left.owornmask = 0  # doffed
    assert current_ability(hero, "str") == 14
    right.owornmask = 0
    assert current_ability(hero, "str") == 12

    # a CARRIED (unworn) ring contributes nothing
    carried = _add(w, hero, _ring(ObjType.RIN_GAIN_STRENGTH, spe=5))
    assert carried.owornmask == 0
    assert current_ability(hero, "str") == 12

    # the other two ability rings
    con = _add(w, hero, _ring(ObjType.RIN_GAIN_CONSTITUTION, spe=1, owornmask=W_RINGL))
    cha = _add(w, hero, _ring(ObjType.RIN_ADORNMENT, spe=1, owornmask=W_RINGR))
    assert current_ability(hero, "con") == 13
    assert current_ability(hero, "cha") == 13
    assert current_ability(hero, "str") == 12  # they do not leak
    con.owornmask = cha.owornmask = 0

    # an unknown ability is a programming error, not a silent 0
    try:
        current_ability(hero, "luck")
    except ValueError:
        pass
    else:  # pragma: no cover - the assertion IS the test
        raise AssertionError("current_ability accepted an unknown ability")


def test_attribute_messages():
    """The don/doff feedback wording C uses for an attribute change.

    The text is C's, but from the OTHER function: adjattrib prints
    ``You_feel("%s%s!", (incr > 1 || incr < -1) ? "very " : "",
    attrstr)`` (attrib.c 194-195) with attrstr from plusattr[] /
    minusattr[] (attrib.c 10-15: strong/weak, smart/stupid, wise/foolish,
    agile/clumsy, tough/fragile, charismatic/repulsive).  So "very " is
    for |incr| > 1, i.e. |spe| >= 2.

    The ring path itself never prints this: do_wear.c's ``adjust_attrib``
    (1222-1239) only bumps ABON and sets disp.botl, and Ring_off's
    ability cases (1415-1423) call it with ``-obj->spe``.  The port's
    ring_on/ring_off emit the adjattrib line, which is a port rendering.

    A NEGATIVE spe is a legal object, not a test fiction: mksobj gives a
    charged ring ``rn2(2) ? rne(3) : -rne(3)`` and curses it 4 times in
    5 (mkobj.c 1128-1142), so ``spe = -1`` is a real cursed ring of gain
    strength -- and Ring_on's ``adjust_attrib(obj, A_STR, obj->spe)``
    makes it weaken you while worn.
    """
    rows = [
        (ObjType.RIN_GAIN_STRENGTH, 1, "You feel strong!", "You feel weak!"),
        (ObjType.RIN_GAIN_STRENGTH, 2, "You feel very strong!", "You feel very weak!"),
        (ObjType.RIN_GAIN_STRENGTH, -1, "You feel weak!", "You feel strong!"),
        (ObjType.RIN_GAIN_CONSTITUTION, 1, "You feel tough!", "You feel fragile!"),
        (
            ObjType.RIN_ADORNMENT,
            2,
            "You feel very charismatic!",
            "You feel very repulsive!",
        ),
    ]
    for otyp, spe, on_msg, off_msg in rows:
        w = make_world()
        ring = _add(w, w.hero, _ring(otyp, spe=spe))
        on = [e.text for e in ring_on(w, w.hero, ring) if isinstance(e, MessageEvent)]
        assert on == [on_msg], (otyp, spe)
        off = [e.text for e in ring_off(w, w.hero, ring) if isinstance(e, MessageEvent)]
        assert off == [off_msg], (otyp, spe)

    # spe 0 moves nothing -> no message at all, and the ring is seen only
    # (C: Ring_on's non-protection ability cases go through adjust_attrib,
    # whose observable is FALSE when ACURR does not move, so learnring is
    # called with observed = FALSE and discovers nothing)
    w = make_world()
    flat = _add(w, w.hero, _ring(ObjType.RIN_GAIN_STRENGTH, spe=0), known=False)
    ev = ring_on(w, w.hero, flat)
    assert [e for e in ev if isinstance(e, MessageEvent)] == []
    assert [e for e in ev if isinstance(e, DiscoveryEvent)][0].mark_known is False
    process_events(w, ev, SeqRng())
    assert flat.dknown is True
    assert flat.otyp not in w.obj_tables.name_known


def test_str_ring_feeds_to_hit():
    """The core.uhitm integration point: a worn ring of gain strength
    feeds abon() (weapon.c 949-989) through current_ability.

    C's to-hit target is find_roll_to_hit (uhitm.c 364-427):
    ``1 + abon() + find_mac(mtmp) + u.uhitinc + luck/3 + u.ulevel +
    hitval(weapon) + weapon_hit_bonus(weapon)``, and hitum() hits when
    ``rnd(20) < tmp`` (781).  abon's strength breakpoint is **17**
    (str < 17 -> sbon 0, 17..18/49 -> 1, 18/50..18/99 -> 2, weapon.c
    962-973), plus the ``u.ulevel < 3`` kludge (977), so with DEX 12 and
    ulevel 1 abon goes 1 -> 2 when the +5 ring takes STR 12 -> 17.  The
    short sword at P_SKILLED adds weapon_hit_bonus +2 (1571-1573) and
    hitval +0 (spe 0, oc_hitbon 0; weapon.c 148-187).  The port models
    the roll as ``dieroll <= 20 - AC + bonuses`` (see test_uhitm.py's
    bare-handed 20 - 10 == 10), which is its own framing; what this test
    is about is the +1 the worn ring contributes.
    """
    # without the ring: threshold = 20 - 10 + 3 = 13 -> a 14 misses
    hero, sword = _hero_with_sword()
    w = make_world(hero=hero)
    w.items[sword.id] = sword
    gob = _typed_goblin()
    w.actors[gob.id] = gob
    assert current_ability(hero, "str") == 12
    # the miss line reads can_see(): this bare fixture has no vision
    # matrix, so C's "miss it." arm runs (uhitm.c 5210-5211); the
    # trailing preset is the Wave-273 passive live-half rn2(3) gate
    assert uhitm(w, gob.id, SeqRng(14, 3)) == [MessageEvent("🛡️ You miss it.")]

    # with a +5 STR ring: STR 17 -> abon +1 more -> threshold 14 -> hits
    hero2, sword2 = _hero_with_sword()
    w2 = make_world(hero=hero2)
    w2.items[sword2.id] = sword2
    _add(w2, hero2, _ring(ObjType.RIN_GAIN_STRENGTH, spe=5, owornmask=W_RINGL))
    gob2 = _typed_goblin()
    w2.actors[gob2.id] = gob2
    assert current_ability(hero2, "str") == 17
    # roll 14 (hit), the exercise rn2(19), the 1d6 damage die (3) and
    # the known_hitum flee rn2(25); hmon_hitmon_dmg_recalc adds the
    # P_SKILLED weapon_dam_bonus +1 and dbon(17) +1 -> 5.  The trailing
    # preset is the Wave-273 passive live-half rn2(3) gate.
    ev = uhitm(w2, gob2.id, SeqRng(14, 0, 3, 1, 3))
    assert any(isinstance(e, DamageEvent) and e.amount == 5 for e in ev)


# ------------------------------------------------------------
# C. Protection ring (the AC is free via worn.uac)
# ------------------------------------------------------------


def test_protection_ring_moves_ac():
    """A ring of protection's spe comes off AC through find_ac
    (do_wear.c 2492-2495: ``if (uleft && uleft->otyp == RIN_PROTECTION)
    uac -= uleft->spe;`` and the same for uright).

    That is a RECOMPUTATION from the two ring slots, never a cached
    total, and Ring_on's RIN_PROTECTION arm calls find_ac only when
    ``obj->spe != 0`` (1338-1341) -- which is why the port reads the AC
    off the worn mask on every query and why a +0 ring changes nothing.
    """
    w = make_world(hero=make_hero(ac=10))
    hero = w.hero
    left = _add(w, hero, _ring(ObjType.RIN_PROTECTION, spe=2))
    assert uac(w, hero) == 10
    assert [e.text for e in dowear(w, "player", left.id, SeqRng())] == [
        "ring of protection (on left hand)"
    ]
    assert uac(w, hero) == 8

    right = _add(w, hero, _ring(ObjType.RIN_PROTECTION, spe=1))
    dowear(w, "player", right.id, SeqRng())
    assert uac(w, hero) == 7

    dotakeoff(w, "player", left.id, SeqRng())
    assert uac(w, hero) == 9
    dotakeoff(w, "player", right.id, SeqRng())
    assert uac(w, hero) == 10

    # a spe 0 protection ring: no AC change, seen only (C: observed =
    # spe != 0)
    w2 = make_world(hero=make_hero(ac=10))
    flat = _add(w2, w2.hero, _ring(ObjType.RIN_PROTECTION, spe=0), known=False)
    dowear(w2, "player", flat.id, SeqRng())
    assert uac(w2, w2.hero) == 10
    assert flat.dknown is True
    assert flat.otyp not in w2.obj_tables.name_known


def test_two_protection_rings_stack():
    """Two rings of protection each subtract their own spe (find_ac
    2492-2495 walks uleft and uright separately), so 2 + 1 comes off a
    base 10 -> 7.

    The row's oc_oprop is PROTECTION, whose other half is the +1 MC
    (objects.h 758-761: wearing a second ring, or one ring plus a cloak
    of protection, does not give a second MC boost) -- the AC stacks,
    the magic cancellation does not.  Only the AC is asserted here (the
    port has no MC model).
    """
    w = make_world(hero=make_hero(ac=10))
    hero = w.hero
    # known=False: this test pins the disco[] bookkeeping of the
    # discovery itself, so the type must start unknown
    left = _add(
        w, hero, _ring(ObjType.RIN_PROTECTION, spe=2, owornmask=W_RINGL), known=False
    )
    right = _add(
        w, hero, _ring(ObjType.RIN_PROTECTION, spe=1, owornmask=W_RINGR), known=False
    )
    # the discovery fires once per hand (one DiscoveryEvent per ring),
    # while the type is learned only once
    ev_l = [e for e in ring_on(w, hero, left) if isinstance(e, DiscoveryEvent)]
    ev_r = [e for e in ring_on(w, hero, right) if isinstance(e, DiscoveryEvent)]
    assert [e.item_id for e in ev_l] == [left.id]
    assert [e.item_id for e in ev_r] == [right.id]
    process_events(w, ev_l + ev_r, SeqRng())
    assert [t for t in w.obj_tables.disco if t == left.otyp] == [left.otyp]
    assert left.dknown and right.dknown
    # 2 + 1 = 3 off the base 10
    assert uac(w, hero) == 7


# ------------------------------------------------------------
# D. Per-turn effects (tick_rings)
# ------------------------------------------------------------


def test_regen_is_not_ticked_by_tick_rings():
    """The ring of regeneration is NOT a ``tick_rings`` effect: C's ring
    is the ``Regeneration`` arm of ``regen_hp()``'s ``U_CAN_REGEN()``
    (allmain.c 628-671), so ``core.rules.regen_hp`` owns it (one home
    per C function).

    C's regen_hp (631-686) for a non-polymorphed hero:
    ``if (u.uhp < u.uhpmax && (encumbrance_ok || U_CAN_REGEN())) {
    heal = (u.ulevel + ACURR(A_CON)) > rn2(100);  if (U_CAN_REGEN())
    heal += 1;  ...}``, with ``U_CAN_REGEN()`` = ``Regeneration ||
    (Sleepy && u.usleep)`` (628).  So the rn2(100) is spent on EVERY
    hurt turn (with or without the ring) and the ring adds a GUARANTEED
    +1 to that roll: 1 or 2 hp a turn, never 0.  tests/test_rules.py
    pins the regen_hp half; what this test pins is that tick_rings
    leaves the hero's hp alone -- the old port healed +1 here, which
    would have double-counted once regen_hp landed.
    """
    w = make_world(hero=make_hero(hp=10))
    hero = w.hero
    hero.hp = 5
    _add(w, hero, _ring(ObjType.RIN_REGENERATION, owornmask=W_RINGL))
    assert tick_rings(w, "player", SeqRng()) == []
    assert hero.hp == 5


def test_regen_ring_adds_a_guaranteed_point():
    """The worn ring's effect is ``regen_hp``'s guaranteed +1 (C 668-669
    via ``Regeneration`` in ``U_CAN_REGEN()``, 628): a MISSED roll still
    heals 1 and a made roll heals 2 -- 1 or 2 hp a turn, never 0.

    The ring is the row's oprop (RIN_REGENERATION -> Prop.REGENERATION)
    read on every query through the worn mask (core.props), the same
    computed-never-cached mechanism as the AC of a protection ring.
    """
    w = make_world(hero=make_hero(hp=10))
    hero = w.hero
    hero.hp = 5  # max_hp 10
    ring = _add(w, hero, _ring(ObjType.RIN_REGENERATION, owornmask=W_RINGL))
    assert OBJECTS[ring.otyp].oprop == Prop.REGENERATION
    assert regen_hp(w, SeqRng(99)) == []  # roll misses
    assert hero.hp == 6  # ...the ring's +1 lands anyway
    assert regen_hp(w, SeqRng(0)) == []  # roll hits
    assert hero.hp == 8  # ...for 1 (roll) + 1 (ring)


def test_teleport_tick():
    """The ring of teleportation's per-turn 1-in-85 (allmain.c 309:
    ``if (Teleportation && !rn2(85)) tele();``, inside the
    ``!u.uinvulnerable`` block).

    The port rolls a 1-BASED ``randint(1, 85)``-style chance, not rn2: the
    preset that fires is 1 and the preset that misses is 85 (SeqRng.rn2
    would map 85 to 0, i.e. the opposite).  C's message is not
    "teleport": teleds() prints ``You("materialize in %s location!",
    ...)`` (teleport.c 545-547), so the text asserted here is the port's.
    """
    w = make_world()
    hero = w.hero
    _add(w, hero, _ring(ObjType.RIN_TELEPORTATION, owornmask=W_RINGL))
    # Wave 204: teleport_to_floor is C's tele() now (scrolltele ->
    # safe_teleds): the draws after the 1-in-85 roll are safe_teleds'
    # rnd(COLNO - 1) and rn2(ROWNO) pair -- presets 2 and 3 land (3, 3).
    ev = tick_rings(w, "player", SeqRng(1, 2, 3))
    assert hero.pos == (3, 3)
    assert any(
        isinstance(e, MessageEvent)
        and e.text == "You materialize in a different location!"
        for e in ev
    )
    # a miss (C: !rn2(85) failing) -> no move, no event
    w2 = make_world()
    h2 = w2.hero
    _add(w2, h2, _ring(ObjType.RIN_TELEPORTATION, owornmask=W_RINGL))
    start = h2.pos
    assert tick_rings(w2, "player", SeqRng(85)) == []
    assert h2.pos == start


def test_tick_rings_draws_only_when_needed():
    """The determinism house rule: tick_rings draws only for a wearing
    that needs a roll.

    C's moveloop draws ``rn2(85)`` per turn for the teleport ring (never
    when the hero lacks Teleportation -- the ``&&`` short-circuits,
    allmain.c 309).  (The other draw C's once-per-turn block makes --
    regen_hp's ``rn2(100)`` while the hero is hurt, allmain.c 665-671 --
    lives in ``core.rules.regen_hp``, not in tick_rings; the hero here
    is at full hp anyway.)  So tick_rings spends 0 draws for a ring-less
    hero and exactly 1 for a teleport ring on a miss.
    """
    # a ring-less hero: zero draws (the ring-less demo path)
    w = make_world()
    rng = CountingRng()
    assert tick_rings(w, "player", rng) == []
    assert rng.draws == 0
    # with a teleport ring: exactly ONE draw (the 1-in-85 roll) on a miss
    _add(w, w.hero, _ring(ObjType.RIN_TELEPORTATION, owornmask=W_RINGL))
    rng = CountingRng(85)
    tick_rings(w, "player", rng)
    assert rng.draws == 1


def test_hunger_is_a_stub():
    """The deferred system: tick_rings does nothing (and draws nothing)
    for RIN_HUNGER, while the worn mask still conveys the property.

    C reads the HUNGER property in gethungry (eat.c 3166-3240 -- the
    ``rn2(20)`` accessorytime, HUNGER costs a point on the even half,
    and the same block bills a worn RING OF REGENERATION too,
    3199-3201); the port consumes it in core.hunger.tick_hunger,
    not here, so this ring's own tick draws nothing.

    RE-GROUNDED (the fidelity rule): this test used to pin RIN_POLYMORPH
    as a stub too -- the polymorph wave's phase D landed the arm
    (allmain.c 326-339's ``Polymorph && !rn2(100)`` -> polyself), and
    the ring's pins live in tests/test_polymorph.py now.
    """
    for otyp in (ObjType.RIN_HUNGER,):
        w = make_world()
        hero = w.hero
        _add(w, hero, _ring(otyp, owornmask=W_RINGL))
        before = (hero.pos, hero.hp, you(hero).uhunger)
        rng = CountingRng()
        assert tick_rings(w, "player", rng) == []
        assert rng.draws == 0
        assert (hero.pos, hero.hp, you(hero).uhunger) == before
        prop = OBJECTS[otyp.value].oprop
        assert prop  # the row does convey something
        assert has_property(w, hero, Prop(prop))
        assert Prop(prop) in worn_properties(hero)


# ------------------------------------------------------------
# E. The passive / feel-it rings
# ------------------------------------------------------------

_PASSIVE_RINGS = (
    ObjType.RIN_POISON_RESISTANCE,
    ObjType.RIN_FIRE_RESISTANCE,
    ObjType.RIN_COLD_RESISTANCE,
    ObjType.RIN_SHOCK_RESISTANCE,
    ObjType.RIN_FREE_ACTION,
    ObjType.RIN_SLOW_DIGESTION,
    ObjType.RIN_SUSTAIN_ABILITY,
    ObjType.RIN_AGGRAVATE_MONSTER,
    ObjType.RIN_CONFLICT,
    ObjType.RIN_WARNING,
    ObjType.RIN_SEARCHING,
    ObjType.RIN_REGENERATION,
    ObjType.RIN_TELEPORTATION,
    ObjType.RIN_LEVITATION,
    ObjType.RIN_STEALTH,
)


def test_passive_ring_conveys_its_prop():
    """The 15 "feel-it" / resistance rows convey their oc_oprop while worn.

    C: ``setworn`` ORs the row's oc_oprop with the W_RINGL / W_RINGR slot
    bit into ``u.uprops[prop].extrinsic`` (worn.c 71-184), and every
    youprop.h query is ``Wearing || intrinsic`` (the Fire_resistance
    shape), so carried != worn and the two hands are independent slots.
    The property is the RING macro's ``power`` argument (objects.h
    741-827), which is what the port's OBJECTS[] row carries as oprop.
    """
    for otyp in _PASSIVE_RINGS:
        prop = OBJECTS[otyp.value].oprop
        assert prop, otyp  # every row in the list conveys something
        w = make_world()
        hero = w.hero
        ring = _add(w, hero, _ring(otyp))
        assert not has_property(w, hero, Prop(prop)), otyp  # carried != worn
        ring.owornmask = W_RINGL
        assert has_property(w, hero, Prop(prop)), otyp
        ring.owornmask = 0
        assert not has_property(w, hero, Prop(prop)), otyp


def test_feelit_rings_discover_on_wear():
    """The four "you can feel it" rings are discovered by wearing them.

    C: each Ring_on arm calls learnring(obj, TRUE), but ONLY when the
    effect is actually observable -- and the guards differ per ring
    (do_wear.c 1282-1314):
      * RIN_STEALTH -> toggle_stealth(), which learns only if there was
        no other stealth source (``!oldprop && !HStealth && !BStealth``,
        115-119);
      * RIN_INVISIBILITY -> ``!oldprop && !HInvis && !BInvis && !Blind``
        (a hero who is already invisible learns nothing new);
      * RIN_SEE_INVISIBLE -> ``Invis && !oldprop && !HSee_invisible &&
        !Blind`` -- it is the *transparency* that is observable, so a
        VISIBLE hero wearing one discovers nothing;
      * RIN_LEVITATION -> ``!oldprop && !HLevitation &&
        !(BLevitation & FROMOUTSIDE)``.
    The port discovers unconditionally.  PLAN-EQUIPMENT phase B
    wave B2 landed the STEALTH / INVISIBILITY / SEE_INVISIBLE
    feedback lines, so those wear paths print the effect line
    too; the props themselves are the worn mask's oprop (computed),
    so ``hero.intrinsics`` stays empty.  Levitation's float_up /
    float_down is still a stub.
    """
    for otyp in (
        ObjType.RIN_LEVITATION,
        ObjType.RIN_STEALTH,
        ObjType.RIN_INVISIBILITY,
        ObjType.RIN_SEE_INVISIBLE,
    ):
        w = make_world()
        hero = w.hero
        ring = _add(w, hero, _ring(otyp))
        ev = dowear(w, "player", ring.id, SeqRng())
        # the discovery is real (C: learnring(obj, TRUE), subject to the
        # per-ring guard in the docstring)
        assert ring.dknown is True, otyp
        assert ring.otyp in w.obj_tables.name_known, otyp
        # the props ride the worn mask, never the intrinsic set
        assert not you(hero).intrinsics, otyp
        msgs = [e for e in ev if isinstance(e, MessageEvent)]
        if otyp == ObjType.RIN_STEALTH.value:
            assert "You move very quietly." in [e.text for e in msgs], otyp
        elif otyp == ObjType.RIN_INVISIBILITY.value:
            assert "Suddenly you are transparent, but there!" in [
                e.text for e in msgs
            ], otyp
        assert hero.pos == (6, 4)


def test_ring_range():
    """The port's ring range vs C's class test.

    C has no FIRST_RING / LAST_RING: it asks
    ``obj->oclass == RING_CLASS || obj->otyp == MEAT_RING``
    (do_wear.c 2219, 2408).  So RING_FIRST / RING_LAST are port constants
    (the RIN_ADORNMENT..RIN_PROTECTION_FROM_SHAPE_CHAN run, objects.h
    741-827 -- 28 rows), and the three negative cases are port-internal
    too: _ring() builds a coarse RING-class item with a foreign or zero
    otyp, which C (class-based) would call a ring but the port (row-based)
    rejects.  C's one exception is the meat ring, a FOOD_CLASS row
    (objects.h 1064) that C still accepts as a ring.
    """
    assert is_ring(_ring(ObjType.RIN_ADORNMENT))
    assert is_ring(_ring(ObjType.RIN_PROTECTION))
    assert is_ring(_ring(ObjType.RIN_PROTECTION_FROM_SHAPE_CHAN))
    assert not is_ring(_ring(ObjType.AMULET_OF_GUARDING))
    assert not is_ring(_ring(ObjType.CHAIN_MAIL))
    # an item with no fine identity (the coarse demo object) is no ring
    coarse = Item(id="coarse_0", otype=ObjectType.RING, name="ring")
    assert coarse.otyp == 0
    assert not is_ring(coarse)
    assert RING_FIRST == ObjType.RIN_ADORNMENT.value
    assert RING_LAST == ObjType.RIN_PROTECTION_FROM_SHAPE_CHAN.value


# ------------------------------------------------------------
# F. Naming (ring_name -- the RING_CLASS half of objnam xname)
# ------------------------------------------------------------


def test_ring_name_unknown():
    """An UNSEEN ring is the bare "ring" (objnam.c 904-906:
    ``if (!dknown) Strcpy(buf, "ring");``).  See test_ring_name_reads_the_table
    for the seen-but-unidentified case, which C names differently.
    """
    w = make_world()
    # NOT through _add: the helper marks the carried item's TYPE
    # discovered (the phase C renderers need the real name), and this
    # test pins the UNSEEN rendering -- the ring is carried by hand
    ring = _ring(ObjType.RIN_PROTECTION, spe=1)
    ring.dknown = False  # _ring marks seen for the message pins
    ring.carrier = w.hero.id
    w.hero.inventory.append(ring)
    w.items[ring.id] = ring
    assert ring_name(w, ring) == "ring"
    assert ring.otyp not in w.obj_tables.name_known


def test_ring_name_type_known():
    """The type known -> ``Sprintf(buf, "ring of %s", actualn)``
    (objnam.c 907-908); ``actualn`` is OBJ_NAME's name, i.e. the
    objects.h name column ("protection").  Nothing of the enchantment
    appears while obj->known is clear.
    """
    w = make_world()
    ring = _add(w, w.hero, _ring(ObjType.RIN_PROTECTION, spe=1))
    _discover(w, ObjType.RIN_PROTECTION, ring.id)
    assert ring_name(w, ring) == "ring of protection"


def test_ring_name_reveals_enchantment():
    """A known CHARGED ring shows its spe (objnam.c 1502-1504:
    ``if (known && objects[obj->otyp].oc_charged)
    Sprintf(eos(prefix), "%+d ", obj->spe);`` -- the %+d also renders a
    negative spe as "-2", and a +0 ring as "+0").

    C puts that token in the PREFIX buffer, so C's string is
    "+1 ring of protection"; the port appends " (+1)" instead, the
    convention test_invent.py documents at 596-600.  A non-charged row
    never gets the token however well known it is (oc_charged is 0).
    """
    w = make_world()
    ring = _add(w, w.hero, _ring(ObjType.RIN_PROTECTION, spe=1))
    _discover(w, ObjType.RIN_PROTECTION, ring.id)
    ring.known = True  # the discovery's reveal_spe (charged + type known)
    assert ring_name(w, ring) == "ring of protection (+1)"
    ring.spe = -2
    assert ring_name(w, ring) == "ring of protection (-2)"
    # a non-charged ring shows no (+N) even when "known"
    w2 = make_world()
    fire = _add(w2, w2.hero, _ring(ObjType.RIN_FIRE_RESISTANCE))
    _discover(w2, ObjType.RIN_FIRE_RESISTANCE, fire.id)
    fire.known = True
    assert ring_name(w2, fire) == "ring of fire resistance"


def test_ring_name_reads_the_table():
    """The name comes from the per-game table, and the description is a
    SEPARATE column (C: OBJ_DESCR / obj_descr[], objclass.h 190-191).

    C's four arms for RING_CLASS (objnam.c 904-913) are ``!dknown`` ->
    "ring", ``oc_name_known`` -> "ring of <name>", ``oc_uname`` ->
    "ring called <name>", else ``Sprintf(buf, "%s ring", dn)`` -- the
    stone description, so a ring that HAS been seen but not identified
    reads "wooden ring" / "iron ring" (a fresh RING_CLASS object is
    created with dknown 0 by clear_dknown, mkobj.c 828-848, and xname
    turns it on via observe_object when not blind, objnam.c 627-628).
    The port collapses both unidentified cases to the bare "ring"; the
    description itself is available (typename() reads it), which is what
    the first half of this test pins.
    """
    w = make_world()
    ring = _add(w, w.hero, _ring(ObjType.RIN_PROTECTION), known=False)
    descr = typename(w.obj_tables, ring.otyp)
    assert descr is not None
    assert descr == w.obj_tables.descr[ring.otyp]
    assert ring_name(w, ring) == "ring"

    _discover(w, ObjType.RIN_PROTECTION, ring.id)
    assert typename(w.obj_tables, ring.otyp) == OBJECTS[ring.otyp].name
    assert ring_name(w, ring) == "ring of protection"


# ------------------------------------------------------------
# G. Don/doff wiring & the event stream
# ------------------------------------------------------------


def test_type_on_off_dispatch_rings():
    """The per-class on/off hooks: rings go to the ring pair, everything
    else to the (stub) armor / amulet / eyewear ones.

    C dispatches in accessory_or_armor_on (do_wear.c 2358-2425): armor
    sets ga.afternmv to Armor_on / Helmet_on / Gloves_on / Boots_on /
    Shield_on / Cloak_on / Shirt_on and runs it after the oc_delay
    (2395-2403), a ring is ``setworn(obj, mask); Ring_on(obj);``
    (2408-2411), amulets and eyewear have Amulet_on / Blindf_on do their
    own setworn.  Rings carry oc_delay 0 (the RING macro's dly slot,
    objects.h 736-740), so they are always instant.
    """
    w = make_world()
    hero = w.hero
    ring = _add(w, hero, _ring(ObjType.RIN_GAIN_STRENGTH, spe=1))
    assert _type_on(w, hero, ring, W_RINGL, SeqRng()) == ring_on(w, hero, ring)
    assert _type_off(w, hero, ring, W_RINGL, SeqRng()) == ring_off(w, hero, ring)
    # PLAN-EQUIPMENT phase B: armor gear dispatches to its own hook --
    # a leather cloak is a bare break in C, but Cloak_on's !known tail
    # still fires (the +/--from-AC discovery): one DiscoveryEvent
    cloak = _add(w, hero, _armor(ObjType.LEATHER_CLOAK, owornmask=W_ARMC))
    assert len(_type_on(w, hero, cloak, W_ARMC, SeqRng())) == 1
    assert _type_off(w, hero, cloak, W_ARMC, SeqRng()) == []
    # and a speed boot dispatches to Boots_on (not a no-op)
    boots = _add(w, hero, _armor(ObjType.SPEED_BOOTS, owornmask=W_ARMF))
    assert any(
        getattr(e, "text", "") == "You feel yourself speed up."
        for e in _type_on(w, hero, boots, W_ARMF, SeqRng())
    )


def test_dowear_applies_discovery():
    """A +2 ring of gain strength, worn: type discovered, spe revealed,
    STR up.

    C: accessory_or_armor_on -> setworn -> Ring_on (adjust_attrib:
    ABON(A_STR) += 2, observable -> learnring(obj, TRUE), which makeknown()s
    the type and then sees oc_charged -> ring->known = 1) -> on_msg (the
    inventory line).  C prints NOTHING from adjust_attrib -- the STR
    change is the status line -- so the only C line here is
    "a - ring of gain strength (on left hand)".

    The port emits both, inventory line first; the "You feel very
    strong!" wording is adjattrib's (attrib.c 194-195), which the ring
    path never calls, and C's on_msg (prinv) would prefix the invlet.
    """
    w = make_world()
    hero = w.hero
    ring = _add(w, hero, _ring(ObjType.RIN_GAIN_STRENGTH, spe=2))
    ev = dowear(w, "player", ring.id, SeqRng())
    # the DiscoveryEvent is consumed by the core, not returned
    assert [e.text for e in ev] == [
        "ring of gain strength (on left hand)",
        "You feel very strong!",
    ]
    assert not [e for e in ev if isinstance(e, DiscoveryEvent)]
    assert ring.dknown is True
    assert ring.known is True
    assert ring.otyp in w.obj_tables.name_known
    assert current_ability(hero, "str") == 14


def test_dowear_dotakeoff_round_trip():
    """Wear then doff a protection ring through step() (WearCommand /
    TakeOffCommand): the AC goes down then back and the discovery state
    is consistent.

    The doff line is C's: armor_or_accessory_off calls off_msg(obj)
    BEFORE Ring_off (1809-1817), and off_msg is
    ``You("were wearing %s.", doname(otmp))`` (67-72) -- the C comment
    there spells the intent out as "you were wearing a moonstone ring
    (on right hand)", i.e. the hand is still named.  do_name's doname
    carries no article in C; the port's "the" is its own rendering.

    The phase C routing (PLAN-INVENT.md item 4) makes off_msg's name
    the FULL C doname: the ring is identified by the wear (the
    DiscoveryEvent above), so C's doname reads "a ring of protection"
    (objnam.c 905-912's ring-of arm; the RING arm takes "uncursed"
    only while unidentified, 1341-1343) under the port's "the" shape,
    with the port's "(on left hand)" hand word.  The ring is carried
    discovered AND identified (the ``_add`` default plus the item's
    ``known``): C's newgame starts the hero's own gear identified
    (u_init's ini_inv), so the doff line's doname reads the identified
    ring-of arm -- no "uncursed" prefix (1341-1343's arm fires only
    while unidentified).
    """
    w = make_world(hero=make_hero(ac=10))
    ring = _add(w, w.hero, _ring(ObjType.RIN_PROTECTION, spe=1))
    ring.known = True  # C's newgame: the hero's own gear is identified
    assert uac(w, w.hero) == 10

    ev = step(w, WearCommand(ring.id), CountingRandom(3))
    assert uac(w, w.hero) == 9
    assert any(
        isinstance(e, MessageEvent) and e.text == "ring of protection (on left hand)"
        for e in ev
    )
    assert ring.dknown is True and ring.known is True
    assert ring.otyp in w.obj_tables.name_known

    ev = step(w, TakeOffCommand(ring.id), CountingRandom(3))
    assert uac(w, w.hero) == 10
    assert ring.owornmask == 0
    # the full C doname (phase C item 4): the ring is a RING, and
    # C's implicit-uncursed arm fires for a ring EVEN when
    # identified (objnam.c 1341-1343) -- the port's "the" article
    # shape keeps C's prefix words
    assert any(
        isinstance(e, MessageEvent)
        and e.text == "You were wearing an uncursed ring of protection (on left hand)."
        for e in ev
    )


# ------------------------------------------------------------
# H. Determinism / regression
# ------------------------------------------------------------


def test_an_unworn_ring_costs_no_draws():
    """A ring in the pack that is not on a finger changes nothing -- not
    the state and not one rng draw (the seeded-suite guard).

    C agrees on the property half: only uleft / uright are read by
    find_ac (2492-2495) and setworn only touches the handed slots, so a
    carried ring conveys nothing.  The draw count is the port's
    determinism rule (see test_tick_rings_draws_only_when_needed); a full
    hit-point hero makes even C's regen_hp roll unnecessary (allmain.c
    291-296 only calls it while hurt).
    """
    w1 = make_world()
    w2 = make_world()
    _add(w2, w2.hero, _ring(ObjType.RIN_TELEPORTATION))  # carried, NOT worn
    r1, r2 = CountingRandom(42), CountingRandom(42)
    e1 = step(w1, WaitCommand(), r1)
    e2 = step(w2, WaitCommand(), r2)
    assert [type(e) for e in e1] == [type(e) for e in e2]
    assert r1.draws == r2.draws == 0
