"""Tests for core.worn: the worn data model + AC core (Phase 1 of
PLAN-ARMOR.md) and the donning / doffing half (Phase 2).

The item builder uses the real core.objects table (fine identity), so
the predicates and the ARM_BONUS math are checked against the C values
(a_ac = the table's oc1 = 10 - the macro's ac argument).

Ground truth: `src/do_wear.c` -- `dowear` 2432-2450, `canwearobj`
2029-2206, `accessory_or_armor_on` 2208-2428, `already_wearing`
2010-2020, `on_msg` 75-99, `off_msg` 67-72, `cursed` 1891-1917,
`armor_or_accessory_off` 1771-1829, `dotakeoff` 1831-1855,
`select_off` 2696-2821, `do_takeoff` 2823-2896, `armoroff` 1919-2008,
`take_off` 2899-2987, `doddoremarm` 3020-3057, `find_ac` 2471-2525,
`count_worn_stuff` 1732-1766, `inaccessible_equipment` 3338-3400;
`src/worn.c` -- `setworn` 73-145, `setnotworn` 149-184, `which_armor`
1005-1036, `find_mac` 716-736; `include/hack.h` `ARM_BONUS` 1543-1545
and `AC_VALUE` 1555; `include/you.h` `AC_MAX` 99 (472); `include/prop.h`
the `W_*` bits (101-122) and `include/obj.h` `is_suit`..`is_shield`
280-298 against `enum obj_armor_types` (objclass.h 37-45).

THREE PORT-WIDE RENDERINGS are pinned here instead of being "fixed"
(fixing any one of them in this file alone would contradict the
sibling suites):
  * the port dons / doffs in ONE step with "You are now wearing the
    <name>." / "You were wearing the <name>." where C runs an
    `oc_delay` occupation -- `nomul(-oc_delay)` + "You finish your
    dressing maneuver." (do_wear.c 2395-2399) on the way on and "You
    finish taking off your <simple name>." (1923-1972, chain mail's
    delay is 5) on the way off, printing the "were wearing" line only
    in the no-delay arm (1973-2005);
  * C names the piece through a naming helper -- `an(xname())` in
    `on_msg` (96-97), `doname()` in `off_msg` (71), and
    `cloak_simple_name` / `suit_simple_name` / `helm_simple_name` in
    the refusals (objnam.c 5505-5562: "cloak", never "leather cloak";
    "mail" for any name ending in " mail") -- so C says "a chain
    mail", "a leather cloak", "your cloak and mail"; the port prints
    the item's `name`;
  * `You_cant()` is literally "You can't " (pline.c 403-411) and
    `cursed()` writes a DOUBLE space ("You can't.  It is cursed.",
    1912); the port renders both with "You cannot " and one space.
"""

import itertools
from dataclasses import replace

from core import TakeOffAllCommand, step
from core.objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    W_AMUL,
    W_ARM,
    W_ARMC,
    W_ARMF,
    W_ARMG,
    W_ARMH,
    W_ARMS,
    W_ARMU,
    W_QUIVER,
    W_RING,
    W_RINGL,
    W_RINGR,
    W_SWAPWEP,
    W_WEP,
)
from core.monst import MONS, PM_GOBLIN
from core.types import (
    Item,
    Monster,
    ObjectType,
    you,
)
from core.worn import (
    AC_MAX,
    TAKEOFF_ORDER,
    ac_bonus,
    ac_value,
    arm_bonus,
    armor_slot,
    can_wear,
    count_worn_stuff,
    doddoremarm,
    dotakeoff,
    dowear,
    find_mac,
    inaccessible_equipment,
    is_armor,
    is_boots,
    is_cloak,
    is_gloves,
    is_helmet,
    is_shield,
    is_shirt,
    is_suit,
    is_worn,
    setnotworn,
    setworn,
    uac,
    wearing_armor,
    which_armor,
)
from conftest import SeqRng, make_hero, make_hero_poly, make_monster, make_world

_ids = itertools.count()

# fine oclass -> coarse ObjectType for the Item field
_COARSE = {
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.RING): ObjectType.RING,
    int(ObjClass.AMULET): ObjectType.AMULET,
    int(ObjClass.WEAPON): ObjectType.WEAPON,
}


def _item(
    otyp: ObjType,
    name: str | None = None,
    spe=0,
    quan=1,
    cursed=False,
    owornmask=0,
    bknown=True,
) -> Item:
    """A runtime Item with the fine identity of table row `otyp`,
    marked SEEN up close (Item.dknown, C: observe_object) and BUC-known
    (Item.bknown -- doname's BUC gate, objnam.c 1320): the phase C
    message routing (PLAN-INVENT.md item 4) renders real-otyp items
    through objnam, and an undiscovered object is its bare class word
    or shuffled description -- the fixture would otherwise pin the
    unknown-object rendering by accident.  The TYPE's table state
    (oc_name_known) is the suite's per-test concern; `_add` sets it in
    the world under test."""
    o = OBJECTS[otyp.value]
    oclass = int(o.oclass)
    return Item(
        id=f"it_{next(_ids)}",
        otype=_COARSE[oclass],
        name=name if name is not None else o.name,
        otyp=otyp.value,
        oclass=oclass,
        spe=spe,
        quan=quan,
        cursed=cursed,
        owornmask=owornmask,
        dknown=True,
        bknown=bknown,
    )


def _add(w, mon, item) -> Item:
    """Carry `item` in `mon`'s inventory (and the world registry).

    The item's TYPE is marked discovered and the item seen in the
    world the test is about to use -- the same bookkeeping the core's
    apply_discovery does (C: makeknown + observe_object): the phase C
    message routing (PLAN-INVENT.md item 4) renders real-otyp items
    through objnam, and C's xname reads the REAL name only for a
    discovered type (an undiscovered ring is the bare word "ring",
    objnam.c 905-908), so a fixture that never observed its own item
    would pin the unknown-object rendering by accident.  `_item`
    already sets the item's own ``dknown``; this adds the TYPE's
    table state in `w` (the per-game oc_name_known / oc_encountered
    set the renderers read through objnam's _nn)."""
    item.carrier = mon.id
    mon.inventory.append(item)
    w.items[item.id] = item
    if item.otyp:
        # the TYPE's table state, straight to the world under test
        # (the same bookkeeping apply_discovery does -- C: makeknown +
        # observe_object -- written directly because the item outlives
        # the fixture call and the renderers read the TABLE)
        w.obj_tables.name_known.add(item.otyp)
        w.obj_tables.encountered.add(item.otyp)
    return item


# ------------------------------------------------------------
# the obj.h predicates
# ------------------------------------------------------------


def test_armor_predicates_against_real_rows():
    rows = {
        ObjType.LEATHER_ARMOR: is_suit,
        ObjType.LEATHER_JACKET: is_suit,
        ObjType.GRAY_DRAGON_SCALE_MAIL: is_suit,
        ObjType.HAWAIIAN_SHIRT: is_shirt,
        ObjType.ROBE: is_cloak,
        ObjType.LEATHER_CLOAK: is_cloak,
        ObjType.MUMMY_WRAPPING: is_cloak,
        ObjType.SMALL_SHIELD: is_shield,
        ObjType.LEATHER_GLOVES: is_gloves,
        ObjType.LOW_BOOTS: is_boots,
        ObjType.ELVEN_LEATHER_HELM: is_helmet,
        ObjType.HELMET: is_helmet,
    }
    for otyp, pred in rows.items():
        it = _item(otyp)
        assert is_armor(it), otyp
        assert pred(it), otyp
    # cross-predicates fail
    assert not is_suit(_item(ObjType.ROBE))
    assert not is_cloak(_item(ObjType.CHAIN_MAIL))
    assert not is_shirt(_item(ObjType.LEATHER_ARMOR))
    assert not is_helmet(_item(ObjType.SMALL_SHIELD))
    # non-armor is not armor
    assert not is_armor(_item(ObjType.SHORT_SWORD))
    assert not is_armor(_item(ObjType.RIN_PROTECTION))


# ------------------------------------------------------------
# armor_slot (the wornmask macro, armor branch)
# ------------------------------------------------------------


def test_armor_slot_maps_armcat_to_mask():
    expect = {
        ObjType.CHAIN_MAIL: W_ARM,
        ObjType.LEATHER_JACKET: W_ARM,
        ObjType.LEATHER_CLOAK: W_ARMC,
        ObjType.ROBE: W_ARMC,
        ObjType.HELMET: W_ARMH,
        ObjType.SMALL_SHIELD: W_ARMS,
        ObjType.LEATHER_GLOVES: W_ARMG,
        ObjType.LOW_BOOTS: W_ARMF,
        ObjType.HAWAIIAN_SHIRT: W_ARMU,
    }
    for otyp, mask in expect.items():
        assert armor_slot(_item(otyp)) == mask, otyp
    assert armor_slot(_item(ObjType.RIN_PROTECTION)) == 0
    assert armor_slot(_item(ObjType.AMULET_OF_GUARDING)) == 0


# ------------------------------------------------------------
# arm_bonus (C ARM_BONUS)
# ------------------------------------------------------------


def test_arm_bonus():
    """C: ``ARM_BONUS(obj)`` = ``a_ac + spe - min(greatest_erosion(obj),
    a_ac)`` (hack.h 1543-1545); ``greatest_erosion`` is the MAX of
    ``oeroded`` and ``oeroded2`` (obj.h 126), so rust and corrosion cost
    the same AC and the penalty can never exceed ``a_ac``.

    The rows (objects.h 422-427: ``a_ac = 10 - ac``): leather armor 2,
    chain mail 5, plate mail 7 (objects.h 577-599)."""
    # a_ac (the table's oc1 = 10 - ac): leather 2 / chain 5 / plate 7
    assert arm_bonus(_item(ObjType.LEATHER_ARMOR)) == 2
    assert arm_bonus(_item(ObjType.CHAIN_MAIL)) == 5
    assert arm_bonus(_item(ObjType.PLATE_MAIL)) == 7
    # +N enchantment (spe) adds on
    assert arm_bonus(_item(ObjType.CHAIN_MAIL, spe=3)) == 8
    # negative enchantment subtracts
    assert arm_bonus(_item(ObjType.CHAIN_MAIL, spe=-2)) == 3
    # erosion caps the bonus at a_ac - erosion
    it = _item(ObjType.CHAIN_MAIL)
    it.oeroded = 4
    assert arm_bonus(it) == 1
    it2 = _item(ObjType.CHAIN_MAIL)
    it2.oeroded = 9  # min(greatest_erosion, a_ac)
    assert arm_bonus(it2) == 0
    # a non-armor row keeps a_ac in the SAME union slot as the weapon
    # hit bonus, which is 0 for a short sword (objects.h 114-119, 244-246)
    assert arm_bonus(_item(ObjType.SHORT_SWORD)) == 0


# ------------------------------------------------------------
# ac_bonus (the gear half of find_ac)
# ------------------------------------------------------------


def test_ac_bonus_sums_the_seven_slots():
    """C: ``find_ac`` subtracts one ``ARM_BONUS`` per worn slot -- in its
    own order arm, cloak, helm, boots, shield, gloves, shirt (do_wear.c
    2478-2491); the sum is order-independent, so the loop below is the
    same number.  The a_ac of each row: chain mail 5, elven cloak 1,
    helmet 1 (ac 9), small shield 1, leather gloves 1, low boots 1 and
    the Hawaiian shirt 0 (objects.h 444-701)."""
    w = make_world()
    hero = w.hero
    slots = [
        (W_ARM, ObjType.CHAIN_MAIL, 5),
        (W_ARMC, ObjType.ELVEN_CLOAK, 1),
        (W_ARMH, ObjType.HELMET, 1),
        (W_ARMS, ObjType.SMALL_SHIELD, 1),
        (W_ARMG, ObjType.LEATHER_GLOVES, 1),
        (W_ARMF, ObjType.LOW_BOOTS, 1),
        (W_ARMU, ObjType.HAWAIIAN_SHIRT, 0),
    ]
    total = 0
    for mask, otyp, bonus in slots:
        _add(w, hero, _item(otyp, owornmask=mask))
        total += bonus
        assert ac_bonus(w, hero) == total, (mask, otyp)


def test_ac_bonus_protection_rings():
    w = make_world()
    hero = w.hero
    _add(w, hero, _item(ObjType.RIN_PROTECTION, spe=2, owornmask=W_RINGL))
    right = _add(w, hero, _item(ObjType.RIN_PROTECTION, spe=1, owornmask=W_RINGR))
    assert ac_bonus(w, hero) == 3
    # a negative-spe protection ring worsens AC
    right.spe = -1
    assert ac_bonus(w, hero) == 1
    # a non-protection ring gives nothing
    w2 = make_world()
    _add(w2, w2.hero, _item(ObjType.RIN_ADORNMENT, spe=9, owornmask=W_RINGL))
    assert ac_bonus(w2, w2.hero) == 0


def test_ac_bonus_amulet_of_guarding():
    w = make_world()
    hero = w.hero
    _add(w, hero, _item(ObjType.AMULET_OF_GUARDING, owornmask=W_AMUL))
    assert ac_bonus(w, hero) == 2
    # another amulet type gives nothing
    w2 = make_world()
    _add(w2, w2.hero, _item(ObjType.AMULET_OF_ESP, owornmask=W_AMUL))
    assert ac_bonus(w2, w2.hero) == 0


# ------------------------------------------------------------
# uac (C find_ac) and ac_value (C AC_VALUE)
# ------------------------------------------------------------


def test_uac_full_set_and_clamp():
    """C: ``find_ac`` (do_wear.c 2471-2525) starts from the hero's FORM,
    ``mons[u.umonnum].ac`` (2475), not from ``u.uac`` (which it writes),
    subtracts ``u.ublessed`` only while ``HProtection & INTRINSIC``
    (2500-2501) and ``u.uspellprot`` unconditionally (2502), then caps
    ``abs(uac)`` at ``AC_MAX`` = 99 (2472, you.h 472).

    The fixture's flat ``ac`` is the port's stand-in for that base (a
    PM_HUMAN row is 10, so the two agree at 10); the clamp cases below
    only exist because the port reads the flat field."""
    w = make_world(hero=make_hero(ac=10))
    hero = w.hero
    full = [
        (W_ARM, ObjType.CHAIN_MAIL),  # 5
        (W_ARMC, ObjType.ELVEN_CLOAK),  # 1
        (W_ARMH, ObjType.HELMET),  # 1
        (W_ARMS, ObjType.SMALL_SHIELD),  # 1
        (W_ARMG, ObjType.LEATHER_GLOVES),  # 1
        (W_ARMF, ObjType.LOW_BOOTS),  # 1
        (W_ARMU, ObjType.HAWAIIAN_SHIRT),  # 0
    ]
    for mask, otyp in full:
        _add(w, hero, _item(otyp, owornmask=mask))
    assert uac(w, hero) == 0  # 10 - 10
    # the ublessed / uspellprot arguments (ublessed stays 0 until the
    # priest port lands).  uspellprot is an OVERRIDE (C's find_ac
    # subtracts u.uspellprot and nothing else): passing a value replaces
    # the hero's own You.uspellprot read instead of adding to it.
    assert uac(w, hero, ublessed=2, uspellprot=1) == -3
    you(hero).uspellprot = 2
    assert uac(w, hero) == -2
    # an explicit 0 IS the natural AC -- and the hero's 2 layers are
    # replaced, not stacked on top of a positive argument
    assert uac(w, hero, uspellprot=0) == 0
    assert uac(w, hero, uspellprot=5) == -5
    # clamp to +/-AC_MAX (the clamp step, unit-tested)
    w2 = make_world(hero=make_hero(ac=200))
    assert uac(w2, w2.hero) == AC_MAX
    w3 = make_world(hero=make_hero(ac=-200))
    assert uac(w3, w3.hero) == -AC_MAX


# ------------------------------------------------------------
# find_mac (C worn.c -- the monster-side AC)
# ------------------------------------------------------------


def test_find_mac_reads_the_row_and_the_worn_armour():
    """C: find_mac (src/worn.c 717-736) -- the AC an attack has to beat
    on a monster: the PerMonst ROW's base ac (C's ``mon->data->ac``,
    not the instance field), minus the ARM_BONUS of what it wears and
    the amulet of guarding's fixed 2, clamped to +/-AC_MAX.

    C walks the monster's ``minvent`` and takes only the objects whose
    ``owornmask`` intersects ``mon->misc_worn_check`` (721-724); rings
    and eyewear are not used by monsters (738-740), so in C the only
    extras are the armor slots plus the amulet of guarding.

    Nothing dresses a monster yet (``m_dowear`` is a stub in the port),
    so a bare monster answers its row today -- but the gear half is
    already the real one, so the day monsters wear their kits
    (PLAN-ARMOR.md §5) the to-hit follows without a second edit."""
    w = make_world()
    # the row, not the instance field: a flat `ac` on a monster with a
    # PerMonst type is the demo's melee shortcut, not its body AC
    goblin = make_monster(mdata=MONS[PM_GOBLIN], ac=0)
    assert MONS[PM_GOBLIN].ac == 10
    assert find_mac(w, goblin) == 10
    # worn armour raises the AC the attacker has to beat
    _add(w, goblin, _item(ObjType.LEATHER_ARMOR, owornmask=W_ARM))
    assert arm_bonus(_item(ObjType.LEATHER_ARMOR)) == 2
    assert find_mac(w, goblin) == 10 - 2
    # the amulet of guarding's -2 (C's fixed amount, not ARM_BONUS)
    _add(w, goblin, _item(ObjType.AMULET_OF_GUARDING, owornmask=W_AMUL))
    assert find_mac(w, goblin) == 10 - 2 - 2
    # a monster with no PerMonst row (the flat-stat demo kind) answers
    # its own base ac -- and the clamp is the hero half's
    w2 = make_world()
    assert find_mac(w2, make_monster()) == 7  # the flat goblin
    assert find_mac(w2, make_monster(ac=200)) == AC_MAX
    assert find_mac(w2, make_monster(ac=-200)) == -AC_MAX


def test_ac_value_positive_is_identity_without_draw():
    rng = SeqRng(7, 8)
    assert ac_value(0, rng) == 0
    assert ac_value(13, rng) == 13
    assert rng._values == [7, 8]  # no draw


def test_ac_value_negative_rolls():
    assert ac_value(-2, SeqRng(2)) == -2
    assert ac_value(-2, SeqRng(1)) == -1
    assert ac_value(-1, SeqRng(1)) == -1


# ------------------------------------------------------------
# the slot machinery (setworn / which_armor / wearing_armor)
# ------------------------------------------------------------


def test_setworn_which_armor_wearing_armor():
    w = make_world()
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL))
    assert which_armor(w, hero, W_ARM) is None
    assert not wearing_armor(hero)
    assert not is_worn(mail)

    setworn(hero, mail, W_ARM)
    assert mail.owornmask == W_ARM
    assert which_armor(w, hero, W_ARM) is mail
    assert wearing_armor(hero)
    assert is_worn(mail)

    # replacing: the old mask is cleared from the displaced item
    jacket = _add(w, hero, _item(ObjType.LEATHER_JACKET))
    setworn(hero, jacket, W_ARM)
    assert mail.owornmask == 0
    assert jacket.owornmask == W_ARM
    assert which_armor(w, hero, W_ARM) is jacket
    assert len([it for it in hero.inventory if it.owornmask & W_ARM]) == 1

    # emptying the slot
    setworn(hero, None, W_ARM)
    assert jacket.owornmask == 0
    assert which_armor(w, hero, W_ARM) is None
    assert not wearing_armor(hero)

    # rings / amulets are accessories, not armor: `wearing_armor` is the
    # 7 armor slots only (invent.c 2148-2153) while `is_worn` is
    # W_ARMOR|W_ACCESSORY|W_SADDLE|W_WEAPONS (2155-2161 -- so C calls a
    # wielded weapon "worn" too)
    ring = _add(w, hero, _item(ObjType.RIN_PROTECTION))
    amul = _add(w, hero, _item(ObjType.AMULET_OF_GUARDING))
    setworn(hero, ring, W_RINGL)
    setworn(hero, amul, W_AMUL)
    # PORT MODEL: the hero branch of C's which_armor() answers only the 7
    # armor slots and calls impossible() for anything else (worn.c
    # 1008-1027); the port reuses the minvent scan of its monster branch
    assert which_armor(w, hero, W_RING) is ring
    assert which_armor(w, hero, W_AMUL) is amul
    assert not wearing_armor(hero)
    assert is_worn(ring) and is_worn(amul)

    # setnotworn clears every bit of a gone item
    setworn(hero, mail, W_ARM)
    setnotworn(hero, mail)
    assert mail.owornmask == 0


def test_worn_scan_reuses_for_monsters():
    """PORT MODEL: the same scan works for a non-hero carrier (future
    monster armour -- PLAN-ARMOR.md decision 1).

    In C a monster has no ``uac`` at all: its AC is ``find_mac()``
    (``mon->data->ac`` minus the worn ``ARM_BONUS``, worn.c 716-736) and
    ``find_ac``/``u.uac`` belong to the hero.  The flat ``ac`` read here
    is the demo monster's, which C simply does not have."""
    w = make_world()
    mon = Monster(id="m1", name="Orc", pos=(7, 4), hp=10, max_hp=10, ac=5)
    w.actors["m1"] = mon
    mail = _add(w, mon, _item(ObjType.CHAIN_MAIL))
    setworn(mon, mail, W_ARM)
    assert which_armor(w, mon, W_ARM) is mail
    assert uac(w, mon) == 5 - 5  # base minus the chain bonus


# ------------------------------------------------------------
# can_wear (C canwearobj + the accessory checks)
# ------------------------------------------------------------


def test_can_wear_table():
    """C: `canwearobj` (do_wear.c 2029-2206) plus the accessory half of
    `accessory_or_armor_on` (2214-2353).  Per-category refusals, in C's
    order: helmet 2070-2083 (`already_wearing(an(helm_simple_name(uarmh)))`),
    shield 2084-2101, boots 2102-2137, gloves 2138-2156, shirt 2157-2170,
    cloak 2171-2177, suit 2178-2188; the ring's "no more ring-fingers" is
    2258-2262 and the amulet's is 2318-2322.

    Two nouns are C's naming helpers, not the item's name: a worn HELMET
    is reported through `helm_simple_name`, which says "helm" for
    anything hard (objnam.c 5545-5562), and a worn suit is just "some
    armor" (2185)."""
    w = make_world()
    hero = w.hero
    # bare hero: everything is fine
    for otyp in (
        ObjType.LEATHER_ARMOR,
        ObjType.LEATHER_CLOAK,
        ObjType.HELMET,
        ObjType.SMALL_SHIELD,
        ObjType.LEATHER_GLOVES,
        ObjType.LOW_BOOTS,
        ObjType.HAWAIIAN_SHIRT,
        ObjType.RIN_PROTECTION,
        ObjType.AMULET_OF_GUARDING,
    ):
        assert can_wear(w, hero, _item(otyp)) is None, otyp

    # fill every slot
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC))
    _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    _add(w, hero, _item(ObjType.HELMET, owornmask=W_ARMH))
    _add(w, hero, _item(ObjType.SMALL_SHIELD, owornmask=W_ARMS))
    _add(w, hero, _item(ObjType.LEATHER_GLOVES, owornmask=W_ARMG))
    _add(w, hero, _item(ObjType.LOW_BOOTS, owornmask=W_ARMF))
    _add(w, hero, _item(ObjType.HAWAIIAN_SHIRT, owornmask=W_ARMU))
    _add(w, hero, _item(ObjType.RIN_PROTECTION, owornmask=W_RINGL))
    _add(w, hero, _item(ObjType.RIN_ADORNMENT, owornmask=W_RINGR))
    _add(w, hero, _item(ObjType.AMULET_OF_GUARDING, owornmask=W_AMUL))

    # C tests uarmc BEFORE uarm for a suit (do_wear.c 2178-2188), so with
    # a leather cloak on the answer is the "armor over a cloak" line and
    # the "some armor" arm is unreachable (see the last block)
    assert (
        can_wear(w, hero, _item(ObjType.LEATHER_ARMOR))
        == "You cannot wear armor over a leather cloak."
    )
    assert (
        can_wear(w, hero, _item(ObjType.LEATHER_CLOAK))
        == "You are already wearing a cloak."
    )
    assert (
        can_wear(w, hero, _item(ObjType.HELMET)) == "You are already wearing a helmet."
    )
    assert (
        can_wear(w, hero, _item(ObjType.SMALL_SHIELD))
        == "You are already wearing a shield."
    )
    assert (
        can_wear(w, hero, _item(ObjType.LEATHER_GLOVES))
        == "You are already wearing gloves."
    )
    assert (
        can_wear(w, hero, _item(ObjType.LOW_BOOTS)) == "You are already wearing boots."
    )
    assert (
        can_wear(w, hero, _item(ObjType.HAWAIIAN_SHIRT))
        == "You are already wearing a shirt."
    )
    assert (
        can_wear(w, hero, _item(ObjType.RIN_PROTECTION))
        == "There are no more ring-fingers to fill."
    )
    assert (
        can_wear(w, hero, _item(ObjType.AMULET_OF_GUARDING))
        == "You are already wearing an amulet."
    )
    # non-wearable
    assert can_wear(w, hero, _item(ObjType.SHORT_SWORD)) == "You cannot wear that!"
    # an item that is already worn itself -- C's already_wearing(c_that_)
    # ends with '!' (do_wear.c 2010-2014); the port always uses '.'
    assert can_wear(w, hero, cloak) == "You are already wearing that."

    # the suit-vs-suit arm (do_wear.c 2183-2185) needs a free cloak slot
    w2 = make_world()
    _add(w2, w2.hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    assert (
        can_wear(w2, w2.hero, _item(ObjType.LEATHER_ARMOR))
        == "You are already wearing some armor."
    )


def test_can_wear_layering():
    """C: canwearobj's suit branch says ``You("cannot wear armor over a
    %s.", cloak_simple_name(uarmc))`` (2181) and the shirt branch
    ``You_cant("wear that over your %s.", (uarm && !uarmc) ? c_armor :
    cloak_simple_name(uarmc))`` (2164-2166) -- note ``c_armor`` is the
    bare word "armor" and ``cloak_simple_name`` answers "cloak" for a
    leather cloak (objnam.c 5526-5543), so C's two lines read "...over a
    cloak." / "...over your armor." / "...over your cloak."; the port
    prints the item's name instead (a naming helper, not a rule)."""
    w = make_world()
    hero = w.hero
    # a suit over a cloak
    _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC))
    assert (
        can_wear(w, hero, _item(ObjType.CHAIN_MAIL))
        == "You cannot wear armor over a leather cloak."
    )
    # a shirt under a cloak / a suit
    assert (
        can_wear(w, hero, _item(ObjType.HAWAIIAN_SHIRT))
        == "You can't wear that over your leather cloak."
    )
    w2 = make_world()
    _add(w2, w2.hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    assert (
        can_wear(w2, w2.hero, _item(ObjType.HAWAIIAN_SHIRT))
        == "You can't wear that over your chain mail."
    )


def test_can_wear_shield_vs_two_handed_weapon():
    w = make_world()
    hero = w.hero
    twoh = _add(w, hero, _item(ObjType.TWO_HANDED_SWORD))
    setworn(hero, twoh, W_WEP)  # PLAN-DROP phase C: the bit is the wield
    assert (
        can_wear(w, hero, _item(ObjType.SMALL_SHIELD))
        == "You cannot wear a shield while wielding a two-handed weapon."
    )
    # a one-handed weapon does not block the shield
    w2 = make_world()
    one = _add(w2, w2.hero, _item(ObjType.SHORT_SWORD))
    setworn(w2.hero, one, W_WEP)
    assert can_wear(w2, w2.hero, _item(ObjType.SMALL_SHIELD)) is None


# ------------------------------------------------------------
# dowear (C dowear/doputon -> accessory_or_armor_on)
# ------------------------------------------------------------


def test_dowear_suit():
    """PORT MODEL, one step and one line: C's `accessory_or_armor_on`
    wears the suit immediately but then runs `nomul(-oc_delay)` -- 5 turns
    for chain mail (objects.h 577-579) -- so the player sees "You finish
    your dressing maneuver." (do_wear.c 2395-2399) instead of the
    `on_msg` line, which is `You("are now wearing %s", an(xname(obj)))`
    ("a chain mail", 96-97) and only fires for zero-delay armor.

    The AC is C's: 10 - ARM_BONUS(chain mail) = 5 (find_ac 2478-2479)."""
    w = make_world(hero=make_hero(ac=10))
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL))
    ev = dowear(w, "player", mail.id, SeqRng())
    assert [e.text for e in ev] == ["You are now wearing the chain mail."]
    assert mail.owornmask == W_ARM
    assert which_armor(w, hero, W_ARM) is mail
    assert uac(w, hero) == 5


def test_dowear_rejects_without_mutating():
    w = make_world(hero=make_hero(ac=10))
    hero = w.hero
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK))
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL))
    dowear(w, "player", cloak.id, SeqRng())
    # the suit is blocked by the cloak; nothing mutates
    ev = dowear(w, "player", mail.id, SeqRng())
    assert [e.text for e in ev] == ["You cannot wear armor over a leather cloak."]
    assert mail.owornmask == 0
    assert uac(w, hero) == 9
    # a floor item is not "had"
    floor = _item(ObjType.HELMET)
    floor.pos = (7, 4)
    w.items[floor.id] = floor
    ev = dowear(w, "player", floor.id, SeqRng())
    assert [e.text for e in ev] == ["You don't have that."]


def test_dowear_rings_fill_left_then_right():
    """PORT MODEL, the choice of hand: C only picks a hand for you when
    one is already full -- `if (uleft) mask = RIGHT_RING; else if (uright)
    mask = LEFT_RING; else` ask "Which ring-finger, Right or Left?"
    (do_wear.c 2264-2288).  Left-first is the port's answer to that
    prompt.

    The AC is C's: `find_ac` subtracts `uleft->spe` and `uright->spe`
    separately for RIN_PROTECTION (2492-2495), so two +1 rings give
    10 - 1 - 1 = 8.  The printed name is the fixture's own (the port's
    `(+1)` spelling); C prefixes the enchantment, "+1 ring of
    protection", and appends the worn-hand suffix " (on left hand)"
    (objnam.c 1496-1504).

    The full-hand refusal is C's verbatim: `There("are no more %s%s to
    fill.", "ring-", "fingers")` (2258-2262)."""
    w = make_world(hero=make_hero(ac=10))
    hero = w.hero
    # the rings are DISCOVERED (the phase C routing, PLAN-INVENT.md
    # item 4, renders the C name of a seen object); the table row's
    # name is "protection" and C's RING xname arm is "ring of X"
    # (objnam.c 905-912), so the C-faithful line is "ring of
    # protection (on left hand)" -- the port's old "(+1)" fixture
    # spelling is replaced by C's own rendering, the +N riding the
    # name only when identified; the fixture's bknown keeps the
    # implicit-uncursed prefix on the don't-know-the-enchantment
    # state (doname's BUC gate, objnam.c 1320)
    r1 = _add(w, hero, _item(ObjType.RIN_PROTECTION, spe=1))
    r2 = _add(w, hero, _item(ObjType.RIN_PROTECTION, spe=1))
    ev = dowear(w, "player", r1.id, SeqRng())
    assert [e.text for e in ev] == ["ring of protection (on left hand)"]
    ev = dowear(w, "player", r2.id, SeqRng())
    assert [e.text for e in ev] == ["ring of protection (on right hand)"]
    assert uac(w, hero) == 8  # 10 - 2
    # no more fingers
    r3 = _add(w, hero, _item(ObjType.RIN_PROTECTION, spe=1))
    ev = dowear(w, "player", r3.id, SeqRng())
    assert [e.text for e in ev] == ["There are no more ring-fingers to fill."]
    assert uac(w, hero) == 8


def test_dowear_amulet():
    """The amulet arm of C's on_msg is the prinv add-to-invent line;
    the port keeps its "<name> (being worn)" shape with the C-faithful
    name (PLAN-INVENT.md phase C item 4): a discovered AMULET_OF_
    GUARDING reads "amulet of guarding" (objnam.c 660-676's amulet
    arm, nn -> actualn -- the port's worn_suffix spells the C tail
    "(being worn)" for the amulet slot; C says "(around neck)")."""
    w = make_world(hero=make_hero(ac=10))
    hero = w.hero
    amul = _add(w, hero, _item(ObjType.AMULET_OF_GUARDING))
    ev = dowear(w, "player", amul.id, SeqRng())
    assert [e.text for e in ev] == ["amulet of guarding (being worn)"]
    assert amul.owornmask == W_AMUL
    assert uac(w, hero) == 8


# ------------------------------------------------------------
# dotakeoff (C dotakeoff/doremring -> armor_or_accessory_off)
# ------------------------------------------------------------


def test_dotakeoff_suit():
    """PORT MODEL, one step and one line: chain mail's `oc_delay` is 5, so
    C's `armoroff` takes the delayed arm -- `nomul(-oc_delay)` and "You
    finish taking off your mail." (`suit_simple_name`, do_wear.c
    1923-1972) -- and never reaches `off_msg`'s "You were wearing %s."
    (67-72, 1973-2005), which is the zero-delay line and says "a chain
    mail" (`doname`).

    The phase C routing (PLAN-INVENT.md item 4) makes off_msg's name
    the FULL C doname -- and this fixture's chain mail is an
    unidentified ARMOR piece, so C's implicit-uncursed arm (objnam.c
    1330-1350: ARMOR / RING take "uncursed" EVEN when identified) says
    "an uncursed chain mail"; the port keeps its "the" article shape
    and C's prefix words (the same re-grounding the wave recorded for
    the pickup / eat lines).

    The AC is C's: nothing is worn any more, so `find_ac` is the bare
    10."""
    w = make_world(hero=make_hero(ac=10))
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    assert uac(w, hero) == 5
    ev = dotakeoff(w, "player", mail.id, SeqRng())
    assert [e.text for e in ev] == ["You were wearing an uncursed chain mail."]
    assert mail.owornmask == 0
    assert uac(w, hero) == 10


def test_dotakeoff_layering():
    """C: `armor_or_accessory_off` refuses a suit while a cloak is on and a
    shirt while a cloak or a suit is on (do_wear.c 1777-1798), building
    the list from `cloak_simple_name(uarmc)` and `suit_simple_name(uarm)`
    -- so C's line is "...taking off your cloak first." / "...your cloak
    and mail first." ("mail" for any name ending in " mail", objnam.c
    5505-5523).  The port print the item names; same rule, other noun."""
    w = make_world(hero=make_hero(ac=10))
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC))
    shirt = _add(w, hero, _item(ObjType.HAWAIIAN_SHIRT, owornmask=W_ARMU))
    # the suit is under the cloak
    ev = dotakeoff(w, "player", mail.id, SeqRng())
    assert [e.text for e in ev] == [
        "You can't take that off without taking off " "your leather cloak first."
    ]
    assert mail.owornmask == W_ARM
    # the shirt is under both
    ev = dotakeoff(w, "player", shirt.id, SeqRng())
    assert [e.text for e in ev] == [
        "You can't take that off without taking off "
        "your leather cloak and chain mail first."
    ]
    # the cloak itself comes off -- the full C doname (the uncursed
    # ARMOR prefix; see test_dotakeoff_suit)
    ev = dotakeoff(w, "player", cloak.id, SeqRng())
    assert [e.text for e in ev] == ["You were wearing an uncursed leather cloak."]
    # the shirt is still under the suit
    ev = dotakeoff(w, "player", shirt.id, SeqRng())
    assert [e.text for e in ev] == [
        "You can't take that off without taking off " "your chain mail first."
    ]
    # now the suit comes off...
    assert [e.text for e in dotakeoff(w, "player", mail.id, SeqRng())] == [
        "You were wearing an uncursed chain mail."
    ]
    # ...and the shirt (now under nothing) -- a SHIRT is not an
    # accessory the implicit-uncursed arm names?  It IS ARMOR class,
    # so the prefix rides it too (C 1330-1350)
    assert [e.text for e in dotakeoff(w, "player", shirt.id, SeqRng())] == [
        "You were wearing an uncursed Hawaiian shirt."
    ]


def test_dotakeoff_cursed_armor_refuses():
    """C: `select_off`'s basic curse check calls `cursed(otmp)` (do_wear.c
    2780-2786 -> 1891-1917), which reports `You("can't.  %s cursed.",
    ...)` -- note the DOUBLE space, and "They are cursed." for boots,
    gloves, lenses and stacks (1901-1912) -- and leaves the takeoff mask
    empty, so `armor_or_accessory_off` answers ECMD_OK without a turn
    (1800-1803).  The port renders it with one space."""
    w = make_world()
    hero = w.hero
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC, cursed=True))
    ev = dotakeoff(w, "player", cloak.id, SeqRng())
    assert [e.text for e in ev] == ["You can't. It is cursed."]
    assert cloak.owornmask == W_ARMC  # still on


def test_dotakeoff_not_worn_or_not_carried():
    w = make_world()
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL))
    ev = dotakeoff(w, "player", mail.id, SeqRng())
    assert [e.text for e in ev] == ["You are not wearing that."]
    # a floor item is not "had" (even if it claims a worn mask)
    floor = _item(ObjType.HELMET, owornmask=W_ARMH)
    floor.pos = (7, 4)
    w.items[floor.id] = floor
    ev = dotakeoff(w, "player", floor.id, SeqRng())
    assert [e.text for e in ev] == ["You don't have that."]


# ------------------------------------------------------------
# Phase F of PLAN-DROP.md -- the 'A' take-off-all command
# ------------------------------------------------------------


def test_takeoff_order_is_c_s_order_minus_the_blindfold():
    """C: `takeoff_order[]` (do_wear.c 17-21) is WORN_BLINDF, W_WEP,
    WORN_SHIELD, WORN_GLOVES, LEFT_RING, RIGHT_RING, WORN_CLOAK,
    WORN_HELMET, WORN_AMUL, WORN_ARMOR, WORN_SHIRT, WORN_BOOTS,
    W_SWAPWEP, W_QUIVER, 0 -- and WORN_BLINDF is `W_TOOL` (prop.h 159),
    the one bit the port's tuple drops because `ublindf` is not modelled.

    The order is NOT the W_* bit order: it is the disrobing order, outer
    layer first (cloak, then suit, then shirt) so a four-item 'A' can
    proceed without ever covering a piece it has not removed yet; `take_off`
    picks the first set bit of this array each turn (2917-2921)."""
    assert TAKEOFF_ORDER == (
        W_WEP,
        W_ARMS,
        W_ARMG,
        W_RINGL,
        W_RINGR,
        W_ARMC,
        W_ARMH,
        W_AMUL,
        W_ARM,
        W_ARMU,
        W_ARMF,
        W_SWAPWEP,
        W_QUIVER,
    )
    assert TAKEOFF_ORDER.index(W_ARMC) < TAKEOFF_ORDER.index(W_ARM)
    assert TAKEOFF_ORDER.index(W_ARM) < TAKEOFF_ORDER.index(W_ARMU)


def test_count_worn_stuff_counts_the_occupied_slots():
    """PORT MODEL: C's `count_worn_stuff` (do_wear.c 1732-1766) is a void
    function that fills two counters -- `Narmorpieces` = helmet, shield,
    gloves, boots plus ONE of cloak/suit/shirt (the outermost, 1747-1754)
    and `Naccessories` = left ring, right ring, amulet, blindfold -- and
    it never counts `uwep` / `uswapwep` / `uquiver`.  The port's single
    "occupied slot" total, which includes the wielded sword, is its own
    shape (the same name does not carry the same contract)."""
    w = make_world()
    hero = w.hero
    assert count_worn_stuff(hero) == 0
    _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    _add(w, hero, _item(ObjType.RIN_PROTECTION, owornmask=W_RINGL))
    _add(w, hero, _item(ObjType.AMULET_OF_GUARDING, owornmask=W_AMUL))
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    assert count_worn_stuff(hero) == 4


def test_inaccessible_equipment_is_always_false():
    """PORT STUB: C's `inaccessible_equipment(obj, verb,
    only_if_known_cursed)` (do_wear.c 3338-3400) is the COVERING check
    used by dip / grease / `takeoff_ok` -- a suit under a cloak, a shirt
    under a suit and/or cloak, a ring under gloves, each gated by
    `BLOCKSACCESS` (always, unless `only_if_known_cursed`) and each
    printing "You need to take off your X to Y your Z."  It has nothing
    to do with swallowing; the port has no covering check yet, so its
    hero-only stand-in answers False (PLAN-DROP.md phase F item 2 keeps
    the 'A' command from raising)."""
    w = make_world()
    assert inaccessible_equipment(w.hero) is False


def test_doddoremarm_takes_off_four_in_one_turn():
    """PORT MODEL, one turn: C's 'A' (`doddoremarm`, do_wear.c 3020-3057)
    charges NO turn for the command itself -- it returns ECMD_OK with the
    comment "the time ... is already completely accounted for in
    take_off()" (3052-3056) -- because `take_off` is a multi-turn
    occupation that unwears ONE item per pass (2906-2921) and adds
    `objects[otyp].oc_delay` for each (2975-2976: chain mail 5, low boots
    2, helmet 1, leather cloak 0) plus the cloak-swap kludge when a suit
    comes off under a cloak (2941-2942).  Four pieces are therefore many
    turns in C, and the loop ends with "You finish disrobing." (2927).

    Each `off_msg` line is C's (`take_off` calls it after every item,
    2911-2912), with C's article "a" instead of the port's "the" (67-72).
    """
    w = make_world(hero=make_hero(ac=10))
    hero = w.hero
    mail = _add(w, hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC))
    helm = _add(w, hero, _item(ObjType.HELMET, owornmask=W_ARMH))
    boots = _add(w, hero, _item(ObjType.LOW_BOOTS, owornmask=W_ARMF))
    turn0 = w.turn
    ev = step(w, TakeOffAllCommand(), SeqRng())
    # PORT MODEL: C charges the oc_delay occupation, not this one command
    assert w.turn == turn0 + 1
    for it in (mail, cloak, helm, boots):
        assert it.owornmask == 0, it.name
    assert uac(w, hero) == 10
    # C's off_msg lines (`take_off` calls it after every item,
    # 2911-2912), the full C doname since PLAN-INVENT.md item 4 --
    # every piece here is ARMOR class, so the implicit-uncursed prefix
    # (C 1330-1350) rides all four; the port keeps its "the" article
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You were wearing an uncursed leather cloak." in texts
    assert "You were wearing an uncursed helmet." in texts
    assert "You were wearing an uncursed chain mail." in texts
    assert "You were wearing an uncursed pair of low boots." in texts
    # ...and in takeoff_order: cloak, helmet, armor, boots (do_wear.c 17-21)
    assert (
        texts.index("You were wearing an uncursed leather cloak.")
        < texts.index("You were wearing an uncursed helmet.")
        < texts.index("You were wearing an uncursed chain mail.")
        < texts.index("You were wearing an uncursed pair of low boots.")
    )
    assert count_worn_stuff(hero) == 0


def test_doddoremarm_a_cursed_item_reports_and_the_loop_continues():
    """PLAN-DROP.md phase F test 4 + the §6 trap: a cursed cloak stops
    at that item WITH its refusal line, and the rest still comes off
    (nothing aborts -- an early return would leave the boots on with no
    message).

    C reaches that outcome at SELECTION time: `menu_remarm` lists every
    is_worn item and runs `select_off` on each pick (do_wear.c
    3126-3133), so the cursed cloak is refused by `cursed()` with "You
    can't.  It is cursed." (2780-2786, 1891-1917) and never joins the
    takeoff mask, while the other picks do.
    """
    w = make_world()
    hero = w.hero
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC, cursed=True))
    helm = _add(w, hero, _item(ObjType.HELMET, owornmask=W_ARMH))
    boots = _add(w, hero, _item(ObjType.LOW_BOOTS, owornmask=W_ARMF))
    ev = doddoremarm(w, "player", SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You can't. It is cursed." in texts  # the cloak's report
    assert cloak.owornmask == W_ARMC  # the cursed item stays on
    assert helm.owornmask == 0 and boots.owornmask == 0  # the rest came off
    # a suit UNDER the cursed cloak stays too, and C does report it --
    # but with select_off's own line, not armor_or_accessory_off's
    # layering line (that one belongs to the 'T' command alone):
    # `You("cannot %s to take off %s.", "remove your cloak", the(xname))
    # -> "You cannot remove your cloak to take off the chain mail."
    # (do_wear.c 2758-2777; the layering wording is 1777-1798)
    w2 = make_world()
    mail = _add(w2, w2.hero, _item(ObjType.CHAIN_MAIL, owornmask=W_ARM))
    cloak2 = _add(
        w2, w2.hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMC, cursed=True)
    )
    boots2 = _add(w2, w2.hero, _item(ObjType.LOW_BOOTS, owornmask=W_ARMF))
    ev = doddoremarm(w2, "player", SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert mail.owornmask == W_ARM  # still under the cursed cloak
    assert cloak2.owornmask == W_ARMC
    assert boots2.owornmask == 0  # the unlayered rest came off
    # the port's rendering of select_off's refusal above
    assert (
        "You can't take that off without taking off your leather cloak first." in texts
    )


def test_doddoremarm_the_weapon_slots_take_c_s_branches():
    """C: the do_takeoff weapon branches (do_wear.c 2831-2846) -- the
    unwield line (`You("are %s.", empty_handed())`, "You are bare
    handed." for a gloveless humanoid, wield.c 158-166), the
    alternate-weapon line and the quiver line.

    A cursed primary stays on, but NOT silently: `select_off` runs the
    same `cursed()` check as for armor, so the hero is told "You can't.
    It is cursed." (2780-2786 -> 1891-1917, where a wielded weapon is
    tested with `welded()`), and `do_takeoff`'s own `if (!cursed(uwep))`
    (2832) is only the belt-and-braces re-check."""
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    arrows = _add(w, hero, _item(ObjType.ARROW, quan=3, owornmask=W_QUIVER))
    ev = doddoremarm(w, "player", SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You are bare handed." in texts
    assert "You no longer have a second weapon readied." in texts
    assert "You no longer have ammunition readied." in texts
    assert sword.owornmask == 0 and dagger.owornmask == 0 and arrows.owornmask == 0
    # the cursed primary: no unwield and no "bare handed" line (C's
    # refusal message is the select_off one above)
    w2 = make_world()
    cursed = _add(w2, w2.hero, _item(ObjType.SHORT_SWORD, cursed=True, owornmask=W_WEP))
    boots2 = _add(w2, w2.hero, _item(ObjType.LOW_BOOTS, owornmask=W_ARMF))
    ev = doddoremarm(w2, "player", SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert cursed.owornmask == W_WEP  # still on
    assert boots2.owornmask == 0  # the rest came off
    assert "You are bare handed." not in texts  # no unwield happened


def test_doddoremarm_wearing_nothing():
    w = make_world()
    ev = doddoremarm(w, "player", SeqRng())
    assert [e.text for e in ev if hasattr(e, "text")] == [
        "You are not wearing anything."
    ]


def test_doddoremarm_ends_twoweap_combat():
    """The twoweap half of C's do_takeoff (do_wear.c 2827-2843):
    `setuwep()` clears `u.twoweap` through `setworn` (worn.c 90-91) and
    the branch reports either "You are no longer wielding either
    weapon." or (with the alternate) "You ... no longer wielding two
    weapons at once.", both keyed off `was_twoweap`.

    PORT MODEL, the second line: C's `was_twoweap` is a LOCAL of
    `do_takeoff` (2827), and `take_off` handles one item per pass
    (2906-2921), so by the W_SWAPWEP pass `u.twoweap` is already FALSE
    and C says "You no longer have a second weapon readied." (2841-2843).
    The port takes `was_twoweap` once for the whole 'A' loop, which is
    why both of the two-weapon lines appear."""
    w = make_world()
    hero = w.hero
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    you(hero).twoweap = True
    ev = doddoremarm(w, "player", SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert you(hero).twoweap is False
    assert "You are no longer wielding either weapon." in texts  # the primary
    assert "You are no longer wielding two weapons at once." in texts  # the alternate


# ------------------------------------------------------------
# the FORM checks of canwearobj (the polymorph wave's phase E:
# do_wear.c 2037-2041 / 2075-2081 / 2107-2118)
# ------------------------------------------------------------


def _poly_form(mnum: int, *, size=None):
    """A polymorphed hero in form `mnum` (the form row and the row
    index set together -- test_polymorph's module-docstring rule).
    The centaur anchor has no PM_ constant in mondata_data; the
    PM_NAMES index IS the C order (the _pm() recipe there).

    `size` REPLACES the form's size column (a documented fixture
    divergence -- the form row is otherwise C's): the port's verysmall
    gate (C 2037) runs BEFORE C's Upolyd gates, and the port's pure
    predicates answer a HUMAN form the same, so a slithy / horned
    anchor whose C row is nohands+MZ_SMALL (the snake) would be
    refused by the whole-form gate before its own arm could answer.
    The override isolates the arm; the C-exact rows are pinned by the
    nohands / verysmall tests.  (`nohands` is NOT touched: the snake
    stays nohands -- the port's nohands gate is the divergence C does
    not have there; the slithy arm is still pinned by the refusal
    line and the helmet-is-fine half.)"""
    hero = make_hero_poly(mnum=mnum)
    if size is not None:
        hero.mdata = replace(hero.mdata, msize=size)
    return hero


def test_can_wear_verysmall_form_blocks_any_armor():
    """C do_wear.c 2037-2041: `verysmall(gy.youmonst.data)` refuses
    ALL armor -- the gate is FIRST, before the already-wearing check.
    A leprechaun form (MZ_TINY) cannot put on a ring or an amulet
    either; the refusal is C's "You can't wear any armor in your
    current form.  (the C line's quote is dropped here -- the
    docstring's closing triple must not collide with it)"""
    from core.monst_defs import PM_LEPRECHAUN

    w = make_world(hero=_poly_form(PM_LEPRECHAUN))
    hero = w.hero
    for otyp in (
        ObjType.LOW_BOOTS,
        ObjType.HELMET,
        ObjType.RIN_PROTECTION,
        ObjType.AMULET_OF_GUARDING,
    ):
        assert (
            can_wear(w, hero, _item(otyp))
            == "You can't wear any armor in your current form."
        ), otyp


def test_can_wear_nohands_form_blocks_any_armor():
    """C do_wear.c 2037-2041: the nohands half of the same gate.  The
    giant beetle form (MZ_LARGE, M1_NOHANDS) is refused -- the verysmall
    arm cannot be what answers (the beetle is big), so the nohands
    predicate is pinned on its own.  The OTHER side: a hand-bearing
    form (the kobold, MZ_SMALL, M1_HUMANOID) passes -- the refusal
    must not fire for it."""
    from core.monst_defs import MZ_LARGE, PM_GIANT_BEETLE, PM_KOBOLD

    # the nohands arm: a LARGE nohands form is refused (the verysmall
    # arm cannot be what answers).  The giant beetle row IS nohands
    # and MZ_LARGE already -- the size override is belt-and-braces
    # (the _poly_form note).
    w = make_world(hero=_poly_form(PM_GIANT_BEETLE, size=MZ_LARGE))
    assert (
        can_wear(w, w.hero, _item(ObjType.LOW_BOOTS))
        == "You can't wear any armor in your current form."
    )
    # the human side of the gate: a kobold form (MZ_SMALL, has hands)
    # passes -- the refusal must NOT fire
    w2 = make_world(hero=_poly_form(PM_KOBOLD))
    assert can_wear(w2, w2.hero, _item(ObjType.LOW_BOOTS)) is None


def test_can_wear_horned_form_refuses_helmet():
    """C do_wear.c 2075-2081: `Upolyd && has_horns(...) &&
    !is_flimsy(otmp)` -> `pline_The("%s won't fit over your horn%s.",
    helm_simple_name(otmp), plur(num_horns(...)))`.  The minotaur has
    TWO horns (mondata.num_horns) and the port renders the line with
    its fixed-word shape (the module's standing naming-helper drop):
    "The helmet won't fit over your horns."  The other slots are
    unaffected -- the arm is the helmet's own."""
    from core.mondata_data import PM_MINOTAUR  # the horn-arm anchor
    from core.monst_defs import MZ_HUMAN

    w = make_world(hero=_poly_form(PM_MINOTAUR, size=MZ_HUMAN))
    hero = w.hero
    assert (
        can_wear(w, hero, _item(ObjType.HELMET))
        == "The helmet won't fit over your horns."
    )
    # the flimsy exception stays a named skip: even the lightest helmet
    # row is refused (is_flimsy has no table read yet -- marked in
    # can_wear's horn arm)
    assert (
        can_wear(w, hero, _item(ObjType.ELVEN_LEATHER_HELM))
        == "The helmet won't fit over your horns."
    )
    # boots are fine on a horned form (the arms are per-slot)
    assert can_wear(w, hero, _item(ObjType.LOW_BOOTS)) is None


def test_can_wear_slithy_form_has_no_feet():
    """C do_wear.c 2107-2110: `Upolyd && slithy(...)` ->
    `You("have no feet...")` (C's hard-coded FOOT, not
    body_part()).  The snake form (the test_polymorph snake anchor)
    is the slithy row -- BUT its C row is M1_NOHANDS too, and the
    port's whole-form gate (2037-2041) answers EVERY item for a
    nohands form, so the slithy arm is UNREACHABLE for the snake in
    the port (C's Upolyd gate would have skipped the whole-form gate
    and let the slithy arm answer -- the divergence the _poly_form
    note records).  What is pinned: the nohands gate answers the
    slithy form's boots, and the slithy predicate itself stays C's
    (mondata.slithy)."""
    from core.monst_defs import MZ_HUMAN, PM_SNAKE
    from core.mondata import slithy

    w = make_world(hero=_poly_form(PM_SNAKE, size=MZ_HUMAN))
    hero = w.hero
    assert (
        can_wear(w, hero, _item(ObjType.LOW_BOOTS))
        == "You can't wear any armor in your current form."
    )
    # the predicate itself is C's (the arm's gate would answer if the
    # whole-form gate ever grew C's Upolyd condition)
    assert slithy(hero.mdata)


def test_can_wear_centaur_form_has_too_many_hooves():
    """C do_wear.c 2111-2118: the S_CENTAUR arm -- `You("have too many
    hooves to wear %s.", c_boots)` with C's hard-coded "hooves"
    (the comment: makeplural(body_part(FOOT)) would say "rear
    hooves").  The port's boots word is C's c_boots = "boots"."""
    from core.monst import PM_NAMES

    plains_centaur = PM_NAMES.index("plains centaur")
    w = make_world(hero=_poly_form(plains_centaur))
    hero = w.hero
    assert (
        can_wear(w, hero, _item(ObjType.LOW_BOOTS))
        == "You have too many hooves to wear boots."
    )
    assert can_wear(w, hero, _item(ObjType.HELMET)) is None


# ------------------------------------------------------------
# mon_set_minvis / mon_adjust_speed (Wave 221; worn.c 473-564)
# ------------------------------------------------------------


def _typed_mon(**kw):
    """A typed monster (a real PerMonst row, so the mmove gate is
    live) for the speed / invisibility helpers."""
    from core.monst import MONS, PM_GOBLIN

    mon = make_monster(kind="goblin", pos=(8, 4), lev=1)
    # a real makemon monster's name is monname(ptr) -- lowercase; the
    # conftest fixture capitalises it, which would hide a missing
    # Monnam article in a message pin (Wave 227's review finding)
    mon.name = "goblin"
    mon.mdata = MONS[PM_GOBLIN]
    mon.mnum = PM_GOBLIN
    for key, value in kw.items():
        setattr(mon, key, value)
    return mon


def _sighted_world(mon):
    from core.vision import vision_recalc

    w = make_world(hero=make_hero(pos=(6, 4)), monsters=[mon])
    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]
    return w


def test_mon_set_minvis_makes_the_monster_permanently_invisible():
    from core.worn import mon_set_minvis

    mon = _typed_mon()
    mon_set_minvis(mon, cursed_potion=False)
    assert mon.perminvis == 1 and mon.minvis == 1


def test_mon_set_minvis_cursed_potion_restores_visibility():
    from core.worn import mon_set_minvis

    mon = _typed_mon(perminvis=1, minvis=1)
    mon_set_minvis(mon, cursed_potion=True)
    assert mon.perminvis == 0 and mon.minvis == 0


def test_mon_set_minvis_leaves_minvis_when_blocked():
    from core.worn import mon_set_minvis

    mon = _typed_mon(invis_blkd=1)
    mon_set_minvis(mon, cursed_potion=False)
    assert mon.perminvis == 1 and mon.minvis == 0


def test_mon_adjust_speed_haste_steps_up_and_says_so():
    from core.worn import MFAST, mon_adjust_speed

    mon = _typed_mon()
    w = _sighted_world(mon)
    events = mon_adjust_speed(w, mon, 1)
    assert (mon.permspeed, mon.mspeed) == (MFAST, MFAST)
    assert [e.text for e in events] == ["The goblin is suddenly moving faster."]


def test_mon_adjust_speed_from_slow_only_reaches_normal_speed():
    from core.worn import mon_adjust_speed

    mon = _typed_mon(permspeed=1, mspeed=1)
    w = _sighted_world(mon)
    mon_adjust_speed(w, mon, 1)
    assert (mon.permspeed, mon.mspeed) == (0, 0)


def test_mon_adjust_speed_slow_steps_down_and_says_so():
    from core.worn import mon_adjust_speed

    mon = _typed_mon(permspeed=2, mspeed=2)
    w = _sighted_world(mon)
    events = mon_adjust_speed(w, mon, -1)
    assert (mon.permspeed, mon.mspeed) == (0, 0)
    assert [e.text for e in events] == ["The goblin seems to be moving slower."]


def test_mon_adjust_speed_two_step_jump_says_much():
    from core.worn import MFAST, mon_adjust_speed

    # worn.c 545-546: "much" when oldspeed + mspeed == MFAST + MSLOW.
    # A slow (1) monster wearing speed boots: +1 sends permspeed to
    # normal (0) but the boots force mspeed to fast (2): 1 + 2 == 3.
    mon = _typed_mon(permspeed=1, mspeed=1)
    mon.inventory.append(_item(ObjType.SPEED_BOOTS, owornmask=W_ARMS))
    w = _sighted_world(mon)
    events = mon_adjust_speed(w, mon, 1)
    assert (mon.permspeed, mon.mspeed) == (0, MFAST)
    assert [e.text for e in events] == ["The goblin is suddenly moving much faster."]


def test_mon_adjust_speed_is_silent_when_the_change_is_unseen():
    from core.worn import mon_adjust_speed

    mon = _typed_mon()
    w = make_world(hero=make_hero(pos=(6, 4)), monsters=[mon])
    events = mon_adjust_speed(w, mon, 1)
    assert events == []
    assert (mon.permspeed, mon.mspeed) == (2, 2)


def test_mon_adjust_speed_is_silent_when_asleep():
    from core.worn import mon_adjust_speed

    mon = _typed_mon(sleeping=3)
    w = _sighted_world(mon)
    events = mon_adjust_speed(w, mon, 1)
    assert events == []
    assert (mon.permspeed, mon.mspeed) == (2, 2)


def test_mon_adjust_speed_worn_speed_boots_force_fast():
    from core.worn import MFAST, mon_adjust_speed

    mon = _typed_mon(permspeed=0, mspeed=0)
    boots = _item(ObjType.SPEED_BOOTS, owornmask=W_ARMS)
    mon.inventory.append(boots)
    w = _sighted_world(mon)
    mon_adjust_speed(w, mon, 0)
    assert mon.permspeed == 0 and mon.mspeed == MFAST


def test_mon_adjust_speed_petrify_drops_fast_but_keeps_normal():
    from core.worn import mon_adjust_speed

    mon = _typed_mon(permspeed=2, mspeed=2)
    w = _sighted_world(mon)
    events = mon_adjust_speed(w, mon, -3)
    assert (mon.permspeed, mon.mspeed) == (0, 0)
    assert [e.text for e in events] == ["The goblin is slowing down."]


def test_extra_pref_wants_speed_boots_only_when_not_fast():
    from core.worn import MFAST, extra_pref

    boots = _item(ObjType.SPEED_BOOTS)
    mon = _typed_mon()
    assert extra_pref(mon, boots) == 20
    mon.permspeed = MFAST
    assert extra_pref(mon, boots) == 0
    assert extra_pref(mon, _item(ObjType.LOW_BOOTS)) == 0
