"""Tests for core.props: the intrinsic / extrinsic property model.

C has no ``has_property()`` function.  A property query is one of the
per-property macros in ``include/youprop.h``, and the two-source shape
is the same for every one of them

    #define HFire_resistance u.uprops[FIRE_RES].intrinsic
    #define EFire_resistance u.uprops[FIRE_RES].extrinsic
    #define Fire_resistance (HFire_resistance || EFire_resistance)
                            /* youprop.h 25-28 */

i.e. "has the intrinsic, or wears something that conveys it".  The
port keeps the same two halves behind one query,
``has_property(world, mon, prop)``:

- the intrinsic half is ``mon.intrinsics``, a set of
  ``core.objects.Prop`` (C packs the same bit into
  ``u.uprops[].intrinsic`` together with the FROMEXPER / FROMRACE /
  FROMOUTSIDE bits and the TIMEOUT counter, prop.h 133-140; the set
  only needs "yes", *where* an intrinsic came from is other suites'
  business);
- the extrinsic half is the worn gear, read at query time off
  ``Item.owornmask`` (C ``obj->owornmask``) plus the table row's single
  ``oprop`` (C ``oc_oprop``, objclass.h 88).

The C bookkeeping for the extrinsic half is
``setworn`` / ``setnotworn`` (src/worn.c 73-184), which walks the
``worn[]`` slot table (W_ARM .. W_ARMU, W_RINGL / W_RINGR, W_WEP,
W_SWAPWEP, W_QUIVER, W_AMUL, W_TOOL, W_BALL, W_CHAIN; worn.c 18-35)
and does, per slot,

    p = objects[obj->otyp].oc_oprop;
    u.uprops[p].extrinsic |= wp->w_mask;      /* wear,   worn.c 123-125 */
    u.uprops[p].extrinsic &= ~wp->w_mask;     /* remove, worn.c 168-169 */

Five consequences, each pinned by a test below:

1. **one property per item.**  ``oc_oprop`` is a single ``uchar``, so a
   row names one property or none -- the elven cloak's STEALTH is its
   whole contribution.  The one documented exception is the alchemy
   smock, whose apron confers poison *and* acid resistance although the
   row can only say POISON_RES (``altprop``, worn.c 566-575;
   mondata.c 188-193).
2. **the bit recorded is the SLOT, not the property.**  That is how two
   rings granting the same resistance coexist, and why taking one off
   leaves the other's bit standing.
3. **property #0 means "none"** (prop.h 11: "Property #0 is not
   used").  A row with ``oc_oprop`` 0 -- orcish cloak, mummy wrapping --
   only ever touches ``u.uprops[0].extrinsic``, which nothing queries.
4. **not every slot grants.**  The whole block is skipped for
   ``W_SWAPWEP`` and ``W_QUIVER``, and ``W_WEP`` grants only when the
   wielded object is ``WEAPON_CLASS`` or a weapon-tool ("Prevent
   getting/blocking intrinsics from wielding potions, through the
   quiver, etc.", worn.c 115-128).  Both states are reachable:
   ``wield_ok`` / ``ready_ok`` merely *downplay* a non-weapon instead of
   excluding it (wield.c 336-348, 299-332).
5. **the hero's elemental resistances are re-checked against the pack
   at query time.**  ``Resists_Elem`` (mondata.c 128-197) falls back to
   a scan of ``gi.invent`` for ``(owornmask & (W_ARMOR | W_ACCESSORY
   | W_WEP-if-a-weapon | W_SWAPWEP-if-twoweap))`` with a matching
   ``oc_oprop``, plus the worn alchemy smock, plus
   ``defends_when_carried`` artifacts.  So the port's scan-the-pack
   model is C's own fallback path, not an invention -- and it is why a
   merely *carried* ordinary item conveys nothing while a carried
   artifact can (``set_artifact_intrinsic``, artifact.c 711-745, also
   sets extrinsic bits under the W_ART mask).

Deliberately out of scope here (a port cut, not C):

- C's ``blocked`` half.  ``w_blocks`` (worn.c 37-44) lets three worn
  things *take a property away*: a mummy wrapping blocks INVIS, a
  cornuthaum blocks CLAIRVOYANT for a non-wizard (its own CLAIRVOYANT
  row is a wizard-only gift), and the Eyes of the Overworld block
  BLINDED.  The queries that care are ``(...) && !B<prop>``
  (youprop.h 92, 182, 198, 210).
- monsters get a much cruder model in C: ``mintrinsics`` /
  ``mextrinsics`` are 16-bit masks whose low 8 bits mirror
  ``mons[].mresists`` and are tested through ``mon_resistancebits()``
  (monst.h 124-125, 284-285), so only the elemental properties are even
  representable (``res_to_mr``, prop.h 25-26); ``update_mon_extrinsics``
  (worn.c 578-684) special-cases INVIS and FAST and ignores
  CLAIRVOYANT / STEALTH / TELEPAT entirely.  ``has_property`` is one
  rule for hero and monster.

``core.props`` is optional: ``pytest.importorskip`` keeps the rest of
the suite collectible while the module is absent.
"""

import pytest

# the module under test: skip (not fail) when core/props.py is absent
pytest.importorskip(
    "core.props", reason="the prop-system port is not in yet " "(PLAN-ARMOR.md)"
)

from core.objects import OBJECTS, ObjClass, ObjType, Prop  # noqa: E402
from core.objects import (  # noqa: E402
    W_ARMC,
    W_ARMH,
    W_QUIVER,
    W_RINGL,
    W_RINGR,
    W_TOOL,
    W_WEP,
)
from core.props import (  # noqa: E402
    FROM_EXP,
    FROM_FORM,
    FROM_INTR,
    FROM_LYCN,
    FROM_NONE,
    FROM_ROLE,
    TIMEOUT_MAX,
    add_timeout,
    clear_intrinsic,
    from_what,
    has_property,
    hero_displaced,
    innately,
    is_innate,
    set_intrinsic,
    set_timeout,
    tick_prop_timers,
    timeout_left,
    w_blocks,
    what_blocks,
)
from core.types import (  # noqa: E402
    Item,
    ObjectType,
    you,
)
from conftest import make_world  # noqa: E402

# fine oclass -> coarse ObjectType for the Item field (test_worn.py)
_COARSE = {
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.RING): ObjectType.RING,
    int(ObjClass.TOOL): ObjectType.TOOL,
    int(ObjClass.AMULET): ObjectType.AMULET,
}


def _item(otyp: ObjType, owornmask: int = 0, id: str = "") -> Item:
    """A runtime Item with the fine identity of table row ``otyp``."""
    o = OBJECTS[otyp.value]
    oclass = int(o.oclass)
    return Item(
        id=id or f"it_{otyp.name.lower()}",
        otype=_COARSE[oclass],
        name=o.name,
        otyp=otyp.value,
        oclass=oclass,
        owornmask=owornmask,
    )


def _prop(otyp: ObjType) -> Prop:
    """The single property the table row conveys (C: ``oc_oprop``)."""
    return Prop(OBJECTS[otyp.value].oprop)


def _add(w, mon, item) -> Item:
    """Carry ``item`` in ``mon``'s inventory (and the world registry)."""
    item.carrier = mon.id
    mon.inventory.append(item)
    w.items[item.id] = item
    return item


def test_carried_but_not_worn_gives_nothing():
    """Merely carrying an ordinary object conveys nothing: no slot bit is
    set, and C's inventory fallback scans only ``owornmask & (W_ARMOR |
    W_ACCESSORY | ...)`` (mondata.c 178-195).  A carried *artifact* is the
    exception -- ``defends_when_carried`` there, and W_ART in
    ``set_artifact_intrinsic`` (artifact.c 711-745).
    """
    w = make_world()
    hero = w.hero
    # the row really does convey FIRE_RES, so the assertion below is not
    # vacuous (objects.h 792-794: RING("fire resistance", ..., FIRE_RES))
    assert _prop(ObjType.RIN_FIRE_RESISTANCE) == Prop.FIRE_RES
    ring = _add(w, hero, _item(ObjType.RIN_FIRE_RESISTANCE))
    assert ring.owornmask == 0
    assert not has_property(w, hero, Prop.FIRE_RES)


def test_worn_ring_gives_extrinsic_and_removal_takes_it_away():
    """Wearing ORs the slot bit in, taking off clears exactly that bit
    (worn.c 123-125 / 168-169).  W_RINGL is 0x00020000 (prop.h 118).
    """
    w = make_world()
    hero = w.hero
    ring = _add(w, hero, _item(ObjType.RIN_FIRE_RESISTANCE))
    ring.owornmask = W_RINGL
    assert has_property(w, hero, Prop.FIRE_RES)
    ring.owornmask = 0
    assert not has_property(w, hero, Prop.FIRE_RES)


def test_two_rings_of_one_property_are_tracked_per_slot():
    """The extrinsic word stores the SLOT, not the property, so two rings
    of fire resistance are independent: clearing W_RINGL leaves W_RINGR's
    contribution standing (worn.c 96-98, 168-169).
    """
    w = make_world()
    hero = w.hero
    left = _add(w, hero, _item(ObjType.RIN_FIRE_RESISTANCE, W_RINGL, "it_fire_l"))
    right = _add(w, hero, _item(ObjType.RIN_FIRE_RESISTANCE, W_RINGR, "it_fire_r"))
    assert has_property(w, hero, Prop.FIRE_RES)
    left.owornmask = 0
    assert has_property(w, hero, Prop.FIRE_RES)  # the right ring still answers
    right.owornmask = 0
    assert not has_property(w, hero, Prop.FIRE_RES)


def test_worn_cloak_gives_its_own_property_only():
    """``CLOAK("elven cloak", "faded pall", 0, 1, STEALTH, ...)``
    (objects.h 615-616): the row's power is STEALTH, and ``oc_oprop`` is
    one ``uchar``, so STEALTH is all the cloak can ever convey.
    """
    w = make_world()
    hero = w.hero
    assert _prop(ObjType.ELVEN_CLOAK) == Prop.STEALTH
    _add(w, hero, _item(ObjType.ELVEN_CLOAK, owornmask=W_ARMC))
    assert has_property(w, hero, Prop.STEALTH)
    assert not has_property(w, hero, Prop.FIRE_RES)
    assert not has_property(w, hero, Prop.COLD_RES)


def test_worn_cloak_of_displacement_answers_hero_displaced():
    """The EXTRINSIC half of C's Displaced (youprop.h 202-204:
    ``HDisplaced || EDisplaced``) -- the cloak's ``oc_oprop`` is
    DISPLACED, read through the same worn scan as every other query.

    This is the reader-side check for the four arms that landed in
    Wave 286: ``set_apparxy``'s ``notthere`` term, the mcastu message
    ladder, the priest's and the shopkeeper's "displaced image"
    lines all call ``hero_displaced``, so the WORN route has to answer
    -- ``has_property`` is ``prop in you(mon).intrinsics or prop in
    worn_properties(mon)`` (props.py), and the query is the state: no
    counter to clear when the cloak comes off."""
    w = make_world()
    hero = w.hero
    assert _prop(ObjType.CLOAK_OF_DISPLACEMENT) == Prop.DISPLACED
    assert hero_displaced(w) is False  # a fresh hero is not displaced
    cloak = _add(w, hero, _item(ObjType.CLOAK_OF_DISPLACEMENT))
    assert hero_displaced(w) is False  # carrying it is not wearing it
    cloak.owornmask = W_ARMC
    assert hero_displaced(w) is True
    # the query is the state: taking the cloak off withdraws it
    cloak.owornmask = 0
    assert hero_displaced(w) is False
    assert has_property(w, hero, Prop.DISPLACED) is False


def test_worn_row_without_a_property_conveys_nothing():
    """Property #0 is "not used" (prop.h 11).  The orcish cloak's row is
    ``CLOAK("orcish cloak", ..., 0, ...)`` (objects.h 617-619), so wearing
    it only ever touches ``u.uprops[0].extrinsic`` -- it must not answer
    for some real property by accident.
    """
    w = make_world()
    hero = w.hero
    assert OBJECTS[ObjType.ORCISH_CLOAK.value].oprop == 0
    _add(w, hero, _item(ObjType.ORCISH_CLOAK, owornmask=W_ARMC))
    assert not has_property(w, hero, Prop.FIRE_RES)
    assert not has_property(w, hero, Prop.STEALTH)


def test_wielded_or_quivered_item_conveys_nothing():
    """worn.c 115-128: the extrinsic block is skipped for ``W_SWAPWEP`` and
    ``W_QUIVER``, and for ``W_WEP`` unless the object is a weapon or a
    weapon-tool.  Both are reachable states for a ring -- wield_ok and
    ready_ok only downplay a non-weapon (wield.c 336-348, 299-332).
    """
    for mask in (W_WEP, W_QUIVER):
        w = make_world()
        hero = w.hero
        _add(w, hero, _item(ObjType.RIN_FIRE_RESISTANCE, mask))
        assert not has_property(w, hero, Prop.FIRE_RES), mask
    # control: the very same row in a ring slot does answer True
    w2 = make_world()
    _add(w2, w2.hero, _item(ObjType.RIN_FIRE_RESISTANCE, W_RINGL))
    assert has_property(w2, w2.hero, Prop.FIRE_RES)


def test_worn_apron_gives_both_of_its_resistances():
    """The one row that conveys two properties: an alchemy smock's
    ``oc_oprop`` can only say POISON_RES (objects.h 630-632), but a worn
    apron confers acid resistance as well -- ``altprop`` in worn.c
    566-575 and the explicit W_ARMC test in mondata.c 188-193.
    """
    w = make_world()
    hero = w.hero
    assert OBJECTS[ObjType.ALCHEMY_SMOCK.value].oprop == 6  # POISON_RES
    _add(w, hero, _item(ObjType.ALCHEMY_SMOCK, owornmask=W_ARMC))
    assert has_property(w, hero, Prop.POISON_RES)
    assert has_property(w, hero, Prop.ACID_RES)
    assert not has_property(w, hero, Prop.FIRE_RES)


def test_intrinsic_needs_no_item():
    """The query is an OR of the two halves (youprop.h 28), so an
    intrinsic alone answers True and keeps answering after the extrinsic
    item goes away.  ``You.intrinsics`` (behind ``Monster.you``,
    core/types.py) is a plain Prop set (C keeps the same bit in
    ``u.uprops[].intrinsic`` with the FROM* / TIMEOUT bits alongside).
    """
    w = make_world()
    hero = w.hero
    assert you(hero).intrinsics == set()  # a fresh hero has none
    assert not has_property(w, hero, Prop.COLD_RES)
    you(hero).intrinsics = {Prop.COLD_RES}
    assert has_property(w, hero, Prop.COLD_RES)
    # + an extrinsic from gear and back: the intrinsic never blinks
    ring = _add(w, hero, _item(ObjType.RIN_FIRE_RESISTANCE, W_RINGL))
    assert has_property(w, hero, Prop.FIRE_RES)
    ring.owornmask = 0
    assert not has_property(w, hero, Prop.FIRE_RES)
    assert has_property(w, hero, Prop.COLD_RES)


# ------------------------------------------------------------
# PLAN-EQUIPMENT phase A1: the write half
# ------------------------------------------------------------


def test_set_and_clear_intrinsic():
    """The untimed intrinsic half, through the writers (the
    ``u.uprops[p].intrinsic |= INTRINSIC`` write).  ``clear_intrinsic``
    is idempotent."""
    w = make_world()
    hero = w.hero
    assert not has_property(w, hero, Prop.FIRE_RES)
    set_intrinsic(w, hero, Prop.FIRE_RES)
    assert has_property(w, hero, Prop.FIRE_RES)
    clear_intrinsic(w, hero, Prop.FIRE_RES)
    assert not has_property(w, hero, Prop.FIRE_RES)
    clear_intrinsic(w, hero, Prop.FIRE_RES)  # idempotent


def test_set_timeout_clamps_and_add_timeout_accumulates():
    """set_timeout is set_itimeout (potion.c 74-79): the itimeout
    clamp caps at TIMEOUT_MAX and zeroes below 1.  add_timeout is
    incr_itimeout (82-86): itimeout_incr masks the current timeout
    to TIMEOUT then adds the increment, then clamps."""
    w = make_world()
    hero = w.hero
    set_timeout(w, hero, Prop.FAST, 10)
    assert timeout_left(w, hero, Prop.FAST) == 10
    assert has_property(w, hero, Prop.FAST)
    add_timeout(w, hero, Prop.FAST, 5)
    assert timeout_left(w, hero, Prop.FAST) == 15
    add_timeout(w, hero, Prop.FAST, TIMEOUT_MAX)  # clamps, does not overflow
    assert timeout_left(w, hero, Prop.FAST) == TIMEOUT_MAX
    set_timeout(w, hero, Prop.FAST, 0)
    assert timeout_left(w, hero, Prop.FAST) == 0
    assert not has_property(w, hero, Prop.FAST)
    set_timeout(w, hero, Prop.FAST, -3)
    assert timeout_left(w, hero, Prop.FAST) == 0


def test_tick_prop_timers_counts_down_and_expires():
    """tick_prop_timers is nh_timeout's property loop (timeout.c
    587-948): one turn per entry, expiry at zero, and the expired
    (prop, remaining) pair is reported in storage order."""
    w = make_world()
    hero = w.hero
    set_timeout(w, hero, Prop.FAST, 2)
    set_timeout(w, hero, Prop.INVIS, 1)
    # the INVIS timer (1) expires on the first tick; FAST (2) survives
    assert tick_prop_timers(w, hero) == [(Prop.INVIS, 0)]
    assert timeout_left(w, hero, Prop.FAST) == 1
    assert timeout_left(w, hero, Prop.INVIS) == 0
    expired = tick_prop_timers(w, hero)
    assert expired == [(Prop.FAST, 0)], expired
    assert timeout_left(w, hero, Prop.FAST) == 0
    assert timeout_left(w, hero, Prop.INVIS) == 0


def test_potion_legacy_names_share_the_canonical_property_timer():
    """PLAN-STATE A2b-1: HInvis/HFast/HLevitation/HSee_invisible/
    HDetect_monsters are the same u.uprops[p] TIMEOUT fields as prop_timers.
    Direct legacy-name state must therefore be migrated through set_timeout,
    not kept as a second counter.
    """
    w = make_world()
    hero = w.hero
    for prop, legacy_name in (
        (Prop.INVIS, "HInvis"),
        (Prop.SEE_INVIS, "HSee_invisible"),
        (Prop.FAST, "HFast"),
        (Prop.LEVITATION, "HLevitation"),
        (Prop.DETECT_MONSTERS, "HDetect_monsters"),
    ):
        set_timeout(w, hero, prop, 3)
        assert timeout_left(w, hero, prop) == 3, legacy_name
        assert you(hero).prop_timers[prop] == 3, legacy_name
        assert has_property(w, hero, prop), legacy_name


def test_mixed_potion_spell_equipment_timers_accumulate_once():
    """C incr_itimeout accumulates every source in one intrinsic field.
    A spell's INVIS timer and a later potion must share it, not hide one
    source behind a separate legacy counter.  Worn gear remains independent
    extrinsic state and is not counted as another timer.
    """
    w = make_world()
    hero = w.hero
    set_timeout(w, hero, Prop.INVIS, 20)  # WAN_MAKE_INVISIBLE precedent
    add_timeout(w, hero, Prop.FAST, 10)  # equipment / spell precedent
    add_timeout(w, hero, Prop.FAST, 7)  # speed_up / peffect_speed precedent
    assert timeout_left(w, hero, Prop.INVIS) == 20
    assert timeout_left(w, hero, Prop.FAST) == 17
    assert you(hero).prop_timers == {
        Prop.INVIS: 20,
        Prop.FAST: 17,
    }


def test_nh_timeout_counts_each_reconciled_property_once():
    """Once reconciled, the generic countdown decrements one C timeout per
    property per turn.  This pin exercises tick_prop_timers directly; A2b-2
    still wires its supported expiry arms into nh_timeout.
    """
    w = make_world()
    hero = w.hero
    set_timeout(w, hero, Prop.INVIS, 2)
    set_timeout(w, hero, Prop.SEE_INVIS, 1)
    set_timeout(w, hero, Prop.FAST, 1)
    assert tick_prop_timers(w, hero) == [
        (Prop.SEE_INVIS, 0),
        (Prop.FAST, 0),
    ]
    assert timeout_left(w, hero, Prop.INVIS) == 1
    assert not has_property(w, hero, Prop.SEE_INVIS)
    assert not has_property(w, hero, Prop.FAST)
    assert tick_prop_timers(w, hero) == [(Prop.INVIS, 0)]
    assert not has_property(w, hero, Prop.INVIS)


def test_w_blocks_mummy_wrapping_blocks_invis():
    """w_blocks (worn.c 38-40): a MUMMY_WRAPPING worn as a cloak
    blocks INVIS -- through has_property, not a cached bit.  The
    intrinsic INVIS is dropped while the wrapping is worn, and
    returns when the wrapping comes off (computed, not cached)."""
    w = make_world()
    hero = w.hero
    set_intrinsic(w, hero, Prop.INVIS)
    wrap = _add(w, hero, _item(ObjType.MUMMY_WRAPPING, W_ARMC))
    assert w_blocks(w, wrap, W_ARMC) == Prop.INVIS
    assert not has_property(w, hero, Prop.INVIS)
    wrap.owornmask = 0
    assert has_property(w, hero, Prop.INVIS)
    # the cloak-mask gate: the wrapping worn in any other slot blocks
    # nothing
    assert w_blocks(w, wrap, W_ARMH) is None


def test_w_blocks_cornuthaum_blocks_clairvoyant_for_non_wizards():
    """w_blocks (worn.c 40-41): a CORNUTHAUM worn as a helmet blocks
    CLAIRVOYANT unless Role_if(PM_WIZARD).  make_world's hero_role
    defaults to ROLE_WIZARD, so the block is off there;
    the pin checks the gate by asserting the mask half and the
    non-wizard answer through a bare world whose hero_role is not
    wizard."""

    w = make_world()
    hero = w.hero
    set_intrinsic(w, hero, Prop.CLAIRVOYANT)
    helm = _add(w, hero, _item(ObjType.CORNUTHAUM, W_ARMH))
    assert w_blocks(w, helm, W_ARMH) is None  # wizard: no block
    assert has_property(w, hero, Prop.CLAIRVOYANT)
    # the same item, same mask, a non-wizard hero: blocked
    w2 = make_world()
    w2.hero_role = 0  # the Archaeologist, not the Wizard
    h2 = w2.hero
    helm2 = _add(w2, h2, _item(ObjType.CORNUTHAUM, W_ARMH))
    assert w_blocks(w2, helm2, W_ARMH) == Prop.CLAIRVOYANT
    set_intrinsic(w2, h2, Prop.CLAIRVOYANT)
    assert not has_property(w2, h2, Prop.CLAIRVOYANT)


def test_w_blocks_eyes_of_the_overworld_blocks_blinded():
    """w_blocks (worn.c 42-44): the artifact Eyes of the Overworld
    worn as eyewear (W_TOOL) blocks BLINDED.  Item.oartifact carries
    the ART_EYES_OF_THE_OVERWORLD index (27, phase G1 re-grounds it);
    the mask gate is W_TOOL."""
    w = make_world()
    hero = w.hero
    lenses = _add(w, hero, _item(ObjType.LENSES, W_TOOL))
    lenses.oartifact = 27
    assert w_blocks(w, lenses, W_TOOL) == Prop.BLINDED
    assert w_blocks(w, lenses, W_ARMC) is None
    set_intrinsic(w, hero, Prop.BLINDED)
    assert not has_property(w, hero, Prop.BLINDED)
    lenses.owornmask = 0
    assert has_property(w, hero, Prop.BLINDED)


def test_artifact_properties_hook_is_empty_today():
    """The UP_ARTIFACT half is phase G1's fill; the hook exists and
    answers empty until then."""
    from core.props import artifact_properties

    w = make_world()
    assert artifact_properties(w.hero) == set()


def test_innately_reads_the_role_and_race_tables():
    """innately (attrib.c 863-877) over check_innate_abil: a role's
    level-1 row is FROM_ROLE, a level>1 row is FROM_EXP, a race row is
    FROM_RACE.  The demo hero is a Wizard (PM_WIZARD); its table's
    first row is not the one probed, so this probes a fresh world
    re-roled to the Barbarian (POISON_RES at level 1, FAST at 7)."""
    from core.role import ROLES
    from core.monst_data import PM_NAMES

    w = make_world()
    w.hero_role = ROLES.index(
        next(r for r in ROLES if r.mnum == PM_NAMES.index("barbarian"))
    )
    hero = w.hero
    set_intrinsic(w, hero, Prop.POISON_RES)
    assert innately(w, hero, Prop.POISON_RES) == FROM_ROLE
    # FAST at level 7: above the hero's level, so no row covers it yet
    assert innately(w, hero, Prop.FAST) == FROM_NONE
    from core.types import you

    you(hero).ulevel = 7
    assert innately(w, hero, Prop.FAST) == FROM_EXP


def test_innately_intrinsic_and_form_ladder():
    """The FROMOUTSIDE / FROMFORM arms: an intrinsic set outside the
    level tables is FROM_INTR while human; polymorphed, the same set
    is FROM_FORM (C's precedence: outside before form)."""

    w = make_world()
    hero = w.hero
    set_intrinsic(w, hero, Prop.FIRE_RES)
    assert innately(w, hero, Prop.FIRE_RES) == FROM_INTR
    # polymorphed (mdata is a non-human row -- rules.is_polymorphed's
    # test): the same intrinsic answers FROM_FORM
    from core.monst import MONS
    from core.monst_data import PM_NAMES

    hero.mdata = MONS[PM_NAMES.index("goblin")]
    assert innately(w, hero, Prop.FIRE_RES) == FROM_FORM


def test_is_innate_lycanthropy_drain():
    """is_innate (attrib.c 884-886): DRAIN_RES while a lycanthrope
    (u.ulycn is a monster) is FROM_LYCN, not the form generic."""
    from core.types import you

    w = make_world()
    hero = w.hero
    assert is_innate(w, hero, Prop.DRAIN_RES) == FROM_NONE
    you(hero).ulycn = 100  # any monster index: a were-form
    assert is_innate(w, hero, Prop.DRAIN_RES) == FROM_LYCN


def test_is_innate_fast_is_never_innate_while_very_fast():
    """is_innate (attrib.c 887-888): FAST while Very_fast (a timed
    FAST or a worn FAST) is FROM_NONE -- "can't become very fast
    innately"."""
    w = make_world()
    hero = w.hero
    set_timeout(w, hero, Prop.FAST, 5)
    assert is_innate(w, hero, Prop.FAST) == FROM_NONE
    clear_intrinsic(w, hero, Prop.FAST)
    assert is_innate(w, hero, Prop.FAST) == FROM_NONE


def test_from_what_ladder():
    """from_what (attrib.c 904-1001): the most significant source
    names itself; a worn item conveying the prop is "because of
    <item>"; an un-sourced prop is ""."""
    from core.role import ROLES
    from core.monst_data import PM_NAMES

    w = make_world()
    w.hero_role = ROLES.index(
        next(r for r in ROLES if r.mnum == PM_NAMES.index("barbarian"))
    )
    hero = w.hero
    set_intrinsic(w, hero, Prop.POISON_RES)
    assert from_what(w, hero, Prop.POISON_RES) == " innately"
    _add(w, hero, _item(ObjType.RIN_FIRE_RESISTANCE, W_RINGL))
    assert (
        from_what(w, hero, Prop.FIRE_RES) == " because of fire resistance"
    )  # the OBJECTS row name (no ysimple_name)
    assert from_what(w, hero, Prop.COLD_RES) == ""


def test_what_blocks_names_the_blocker():
    """from_what's negative-index half (attrib.c 986-989): the mummy
    wrapping blocking INVIS names itself."""
    w = make_world()
    hero = w.hero
    _add(w, hero, _item(ObjType.MUMMY_WRAPPING, W_ARMC))
    assert what_blocks(w, hero, Prop.INVIS) == " because of mummy wrapping"
    assert what_blocks(w, hero, Prop.FIRE_RES) == ""
