"""The monster-armour half: m_dowear (Wave 147).

Ground truth (verified against the clone):

  - src/worn.c m_dowear 756-796: the form gates 766-773 (verysmall /
    nohands / is_animal, then the mindless gate with the mummy /
    skeleton CREATION exception) and the category order 775-795
    (amulet, shirt, cloak, helmet, shield, gloves, boots, suit) with
    its gates (the 778 no-shirt-over-a-suit read, the 780-785
    WrappingAllowed cloak gate, the 787-788 bimanual shield gate, the
    790-791 slithy / centaur boots gate, the RACE_EXCEPTION suit call);
  - src/worn.c m_dowear_type 798-1002: the candidate walk 826-903
    (the switch on the worn mask, the amulet arm's goto outer_break
    837-841, the mummy-wrapping size rule 851, the horns/flimsy helmet
    gate 869-870, the racial-exception gate 887-888, the "already
    worn is not a candidate" 891-892, the ARM_BONUS + extra_pref
    comparison 899-901), the cursed-old / amulet-early-outs 820-823,
    and the put-on 970-973 (the slot bits + the auto-curse);
  - src/worn.c extra_pref 1338-1349 (the speed-boots bias) and
    racial_exception 1359-1373 (the hobbit / elven-armour exception);
  - include/obj.h is_elven_armor 299-302, is_flimsy 418-420,
    WrappingAllowed 444-447;
  - the caller: makemon.c 1445 (`m_dowear(mtmp, TRUE)` after
    m_initinv) -- the funnel's wiring pin is the last test here.

The port's worn state is the ITEM's owornmask (PLAN-ARMOR.md decision
1) -- there is no `misc_worn_check` cache, so C's two reads of it are
the which_armor scan (m_dowear 778 and m_dowear_type 913).  C's other
side effects of this function (the mfrozen wear delay, the update_
mon_extrinsics / artifact-light calls, the !creation messages) are
named skips at the code sites in core/worn.py.

Draw-free: m_dowear spends NO rng die (C's only draws are the
weapon-choice lottos of the caller).  The fixtures below still use no
rng at all.
"""

import itertools

from conftest import make_hero, make_map, make_monster, make_world

from core import makemon
from core.monst import MONS, PM_NAMES
from core.objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    Prop,
    W_AMUL,
    W_ARM,
    W_ARMC,
    W_ARMF,
    W_ARMG,
    W_ARMH,
    W_ARMS,
    W_ARMU,
    W_WEP,
)
from core.rnd import Rng
from core.types import Item, ObjectType
from core.worn import (
    arm_bonus,
    find_mac,
    is_flimsy,
    m_dowear,
    which_armor,
)

_ids = itertools.count()

_COARSE = {
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.WEAPON): ObjectType.WEAPON,
    int(ObjClass.AMULET): ObjectType.AMULET,
}


def _item(
    otyp: ObjType, owornmask: int = 0, cursed: bool = False, spe: int = 0
) -> Item:
    o = OBJECTS[otyp.value]
    oclass = int(o.oclass)
    return Item(
        id=f"it_{next(_ids)}",
        otype=_COARSE[oclass],
        name=o.name,
        otyp=otyp.value,
        oclass=oclass,
        spe=spe,
        cursed=cursed,
        owornmask=owornmask,
        dknown=True,
        bknown=True,
    )


def _add(w, mon, item) -> Item:
    item.carrier = mon.id
    mon.inventory.append(item)
    w.items[item.id] = item
    return item


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw):
    """A monster carrying its PerMonst row (mdata / mnum together)."""
    ptr = _row(kind)
    kw.setdefault("hp", 20)
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("mdata", ptr)
    kw.setdefault("mnum", ptr.pmidx)
    kw.setdefault("name", kind.capitalize())
    return make_monster(kind=kind, pos=pos, **kw)


def _world(monsters=()):
    return make_world(map=make_map(), hero=make_hero(pos=(2, 2)), monsters=monsters)


# ------------------------------------------------------------
# the candidate walk (C: worn.c 826-903) and the put-on (970-973)
# ------------------------------------------------------------


def test_m_dowear_wears_the_best_suit():
    """C 899-901: the walk keeps the higher ARM_BONUS, and the loser
    stays in the pack.  find_mac (which reads the worn gear) follows."""
    soldier = _mon("soldier")
    w = _world(monsters=(soldier,))
    poor = _add(w, soldier, _item(ObjType.LEATHER_ARMOR))  # a_ac 2
    best = _add(w, soldier, _item(ObjType.CHAIN_MAIL))  # a_ac 5
    m_dowear(w, soldier, True)
    assert best.owornmask == W_ARM
    assert poor.owornmask == 0
    assert which_armor(w, soldier, W_ARM) is best
    assert find_mac(w, soldier) == soldier.mdata.ac - 5


def test_m_dowear_prefers_the_higher_enchantment():
    """C's ARM_BONUS is a_ac + spe: a +4 leather suit (2 + 4) beats a
    plain chain mail (5) -- the comparison is the BONUS, not a_ac."""
    soldier = _mon("soldier")
    w = _world(monsters=(soldier,))
    chain = _add(w, soldier, _item(ObjType.CHAIN_MAIL))
    blessed_leather = _add(w, soldier, _item(ObjType.LEATHER_ARMOR, spe=4))
    assert arm_bonus(blessed_leather) == 6 and arm_bonus(chain) == 5
    m_dowear(w, soldier, True)
    assert blessed_leather.owornmask == W_ARM
    assert chain.owornmask == 0


def test_m_dowear_wears_each_category_in_c_order():
    """C 775-795: the eight categories, each through m_dowear_type.
    The shirt lands BEFORE the suit is worn -- C's 778 gate reads a
    suit that is already on (the suit's own call is LAST, 793)."""
    soldier = _mon("soldier")
    w = _world(monsters=(soldier,))
    suit = _add(w, soldier, _item(ObjType.LEATHER_ARMOR))
    cloak = _add(w, soldier, _item(ObjType.CLOAK_OF_PROTECTION))
    helm = _add(w, soldier, _item(ObjType.HELMET))
    shield = _add(w, soldier, _item(ObjType.SMALL_SHIELD))
    gloves = _add(w, soldier, _item(ObjType.LEATHER_GLOVES))
    boots = _add(w, soldier, _item(ObjType.LOW_BOOTS))
    shirt = _add(w, soldier, _item(ObjType.HAWAIIAN_SHIRT))
    amulet = _add(w, soldier, _item(ObjType.AMULET_OF_GUARDING))
    m_dowear(w, soldier, True)
    assert amulet.owornmask == W_AMUL
    assert shirt.owornmask == W_ARMU
    assert cloak.owornmask == W_ARMC
    assert helm.owornmask == W_ARMH
    assert shield.owornmask == W_ARMS
    assert gloves.owornmask == W_ARMG
    assert boots.owornmask == W_ARMF
    assert suit.owornmask == W_ARM


def test_m_dowear_skips_the_shirt_when_a_suit_is_already_worn():
    """C 777-779: the W_ARMU call is gated on `!(misc_worn_check &
    W_ARM)` -- a suit that is ALREADY on blocks the shirt (the
    control: the same shirt is worn when the suit is only carried)."""
    soldier = _mon("soldier")
    w = _world(monsters=(soldier,))
    _add(w, soldier, _item(ObjType.LEATHER_ARMOR, owornmask=W_ARM))
    shirt = _add(w, soldier, _item(ObjType.HAWAIIAN_SHIRT))
    m_dowear(w, soldier, True)
    assert shirt.owornmask == 0
    # control: a carried (not worn) suit leaves the shirt arm live
    other = _mon("watchman", id="watchman_1", pos=(9, 4))
    w2 = _world(monsters=(other,))
    _add(w2, other, _item(ObjType.LEATHER_ARMOR))
    shirt2 = _add(w2, other, _item(ObjType.HAWAIIAN_SHIRT))
    m_dowear(w2, other, True)
    assert shirt2.owornmask == W_ARMU


def test_m_dowear_refuses_a_shield_while_wielding_a_two_handed_weapon():
    """C 787-788: `!MON_WEP(mon) || !bimanual(MON_WEP(mon))` -- the
    port's MON_WEP is items.wielded_of (the W_WEP bit).  The control
    (a one-handed weapon) leaves the shield slot open."""
    soldier = _mon("soldier")
    w = _world(monsters=(soldier,))
    axe = _add(w, soldier, _item(ObjType.BATTLE_AXE, owornmask=W_WEP))
    assert axe.owornmask & W_WEP
    shield = _add(w, soldier, _item(ObjType.SMALL_SHIELD))
    m_dowear(w, soldier, True)
    assert shield.owornmask == 0
    # control: a dagger is not bimanual
    other = _mon("watchman", id="watchman_1", pos=(9, 4))
    w2 = _world(monsters=(other,))
    _add(w2, other, _item(ObjType.DAGGER, owornmask=W_WEP))
    shield2 = _add(w2, other, _item(ObjType.SMALL_SHIELD))
    m_dowear(w2, other, True)
    assert shield2.owornmask == W_ARMS


def test_m_dowear_keeps_a_cursed_piece():
    """C 820-821: a worn CURSED piece is never displaced."""
    soldier = _mon("soldier")
    w = _world(monsters=(soldier,))
    cursed_suit = _add(
        w, soldier, _item(ObjType.LEATHER_ARMOR, owornmask=W_ARM, cursed=True)
    )
    better = _add(w, soldier, _item(ObjType.PLATE_MAIL))
    m_dowear(w, soldier, True)
    assert cursed_suit.owornmask == W_ARM
    assert better.owornmask == 0


def test_m_dowear_amulet_arm():
    """C 822-823 + 829-842: a worn amulet other than a guarding one
    ends the whole arm (no amulet beats life-saving or reflection),
    while a worn GUARDING amulet is replaced by a life-saving one --
    the amulet arm's ``goto outer_break``."""
    soldier = _mon("soldier")
    w = _world(monsters=(soldier,))
    guarding = _add(w, soldier, _item(ObjType.AMULET_OF_GUARDING, owornmask=W_AMUL))
    life = _add(w, soldier, _item(ObjType.AMULET_OF_LIFE_SAVING))
    m_dowear(w, soldier, True)
    assert life.owornmask == W_AMUL
    assert guarding.owornmask == 0
    # any OTHER worn amulet blocks the arm outright
    other = _mon("watchman", id="watchman_1", pos=(9, 4))
    w2 = _world(monsters=(other,))
    esp = _add(w2, other, _item(ObjType.AMULET_OF_ESP, owornmask=W_AMUL))
    life2 = _add(w2, other, _item(ObjType.AMULET_OF_LIFE_SAVING))
    m_dowear(w2, other, True)
    assert life2.owornmask == 0
    assert esp.owornmask == W_AMUL


def test_m_dowear_extra_pref_biases_speed_boots():
    """C 899-901 + extra_pref 1338-1349: the speed-boots bias (20)
    outweighs a better pair -- the pin carries its own tripwire: the
    high boots' ARM_BONUS is the HIGHER one, so only the bias makes
    the speed boots win."""
    soldier = _mon("soldier")
    w = _world(monsters=(soldier,))
    high = _add(w, soldier, _item(ObjType.HIGH_BOOTS))  # a_ac 2
    speed = _add(w, soldier, _item(ObjType.SPEED_BOOTS))  # a_ac 1 (+20)
    assert arm_bonus(high) == 2 and arm_bonus(speed) == 1
    m_dowear(w, soldier, True)
    assert speed.owornmask == W_ARMF
    assert high.owornmask == 0


def test_m_dowear_horns_refuse_a_non_flimsy_helmet():
    """C 869-870: `has_horns(ptr) && !is_flimsy(obj)` -- the horned
    devil (a horned, non-animal, hand-having species) refuses the iron
    helmet but takes the leather one (is_flimsy: material LEATHER)."""
    devil = _mon("horned devil")
    w = _world(monsters=(devil,))
    iron = _add(w, devil, _item(ObjType.HELMET))
    assert not is_flimsy(iron)
    m_dowear(w, devil, True)
    assert iron.owornmask == 0
    flimsy = _add(w, devil, _item(ObjType.ELVEN_LEATHER_HELM))
    assert is_flimsy(flimsy)
    m_dowear(w, devil, True)
    assert flimsy.owornmask == W_ARMH


def test_m_dowear_auto_curses_the_dunce_cap_and_the_opposite_helm():
    """C 909-910 + 972-973: a dunce cap / helm of opposite alignment is
    cursed as it goes on -- and a PRIEST keeps its own alignment's helm
    (865-867)."""
    soldier = _mon("soldier")
    w = _world(monsters=(soldier,))
    cap = _add(w, soldier, _item(ObjType.DUNCE_CAP))
    m_dowear(w, soldier, True)
    assert cap.owornmask == W_ARMH
    assert cap.cursed
    # the priest's opposite-alignment gate
    priest = _mon("soldier", id="priest_0", pos=(9, 4))
    priest.ispriest = True
    w2 = _world(monsters=(priest,))
    opp = _add(w2, priest, _item(ObjType.HELM_OF_OPPOSITE_ALIGNMENT))
    m_dowear(w2, priest, True)
    assert opp.owornmask == 0 and not opp.cursed
    # the control: a non-priest wears it and it auto-curses
    layman = _mon("watchman", id="watchman_1", pos=(10, 4))
    w3 = _world(monsters=(layman,))
    opp2 = _add(w3, layman, _item(ObjType.HELM_OF_OPPOSITE_ALIGNMENT))
    m_dowear(w3, layman, True)
    assert opp2.owornmask == W_ARMH and opp2.cursed


# ------------------------------------------------------------
# the form gates (C: worn.c 766-773) and the size / race gates
# ------------------------------------------------------------


def test_m_dowear_refuses_the_verysmall_nohands_and_animal_forms():
    """C 766-767: verysmall / nohands / is_animal wear nothing.  Each
    fixture carries an amulet of guarding -- the W_AMUL call is
    unconditional, so the gate is the ONLY thing that stops the
    amulet from being worn (a strengthened pin: the mutation that
    deletes one gate term must show the amulet move)."""
    for kind in ("homunculus", "white unicorn", "minotaur"):
        mon = _mon(kind)
        w = _world(monsters=(mon,))
        amulet = _add(w, mon, _item(ObjType.AMULET_OF_GUARDING))
        m_dowear(w, mon, True)
        assert amulet.owornmask == 0, kind
    # control: the same amulet is worn by a plain humanoid
    soldier = _mon("soldier")
    w2 = _world(monsters=(soldier,))
    amulet2 = _add(w2, soldier, _item(ObjType.AMULET_OF_GUARDING))
    m_dowear(w2, soldier, True)
    assert amulet2.owornmask == W_AMUL


def test_m_dowear_mindless_gate_and_the_creation_exceptions():
    """C 768-773: a mindless monster wears nothing at all -- except a
    MUMMY (S_MUMMY) or a SKELETON (PM_SKELETON) being CREATED.  The
    human zombie (mlet S_ZOMBIE, mindless, hands, not an animal) is
    the arm's own pin: it stays empty even at creation."""
    # a human mummy: worn only when created (the creation=FALSE arm)
    mummy = _mon("human mummy")
    w = _world(monsters=(mummy,))
    wrapping = _add(w, mummy, _item(ObjType.MUMMY_WRAPPING))
    m_dowear(w, mummy, False)
    assert wrapping.owornmask == 0
    m_dowear(w, mummy, True)
    assert wrapping.owornmask == W_ARMC
    # a skeleton: mindless, but PM_SKELETON -- allowed at creation
    skel = _mon("skeleton", id="skeleton_1", pos=(9, 4))
    w2 = _world(monsters=(skel,))
    suit = _add(w2, skel, _item(ObjType.LEATHER_ARMOR))
    m_dowear(w2, skel, True)
    assert suit.owornmask == W_ARM
    # a human zombie: mindless, neither mummy nor skeleton -- nothing
    zombie = _mon("human zombie", id="zombie_1", pos=(10, 4))
    w3 = _world(monsters=(zombie,))
    suit2 = _add(w3, zombie, _item(ObjType.LEATHER_ARMOR))
    m_dowear(w3, zombie, True)
    assert suit2.owornmask == 0


def test_m_dowear_wrapping_is_the_only_cloak_above_human_size():
    """C 850-852 + WrappingAllowed (obj.h 444-447): a monster bigger
    than human may wear mummy wrappings but no other cloak -- the
    hill giant (humanoid, MZ_HUGE) is humanoid enough to reach the
    cloak arm (the 780-785 gate) and big enough to refuse the cloak."""
    giant = _mon("hill giant")
    w = _world(monsters=(giant,))
    cloak = _add(w, giant, _item(ObjType.CLOAK_OF_PROTECTION))
    wrap = _add(w, giant, _item(ObjType.MUMMY_WRAPPING))
    m_dowear(w, giant, True)
    assert wrap.owornmask == W_ARMC
    assert cloak.owornmask == 0


def test_m_dowear_invisible_monster_refuses_the_mummy_wrapping():
    """C 855-857: `mon->minvis && w_blocks(obj, W_ARMC) == INVIS &&
    !See_invisible && !creation` -- an invisible monster avoids a mummy
    wrapping (the macro's mummy-wrapping branch is the only one the
    W_ARMC mask can hit).  creation=TRUE (the new-mummy arm) still
    wears it, and a hero with See_invisible sees through the wrapping."""
    giant = _mon("hill giant", minvis=1)
    w = _world(monsters=(giant,))
    wrap = _add(w, giant, _item(ObjType.MUMMY_WRAPPING))
    m_dowear(w, giant, False)
    assert wrap.owornmask == 0  # refused: invisible, hero cannot see invisible
    m_dowear(w, giant, True)  # creation=TRUE: the new-mummy arm wears it
    assert wrap.owornmask == W_ARMC

    giant2 = _mon("hill giant", minvis=1)
    w2 = make_world(
        map=make_map(),
        hero=make_hero(pos=(2, 2), intrinsics={Prop.SEE_INVIS}),
        monsters=(giant2,),
    )
    wrap2 = _add(w2, giant2, _item(ObjType.MUMMY_WRAPPING))
    m_dowear(w2, giant2, False)
    assert wrap2.owornmask == W_ARMC  # See_invisible lifts the gate


def test_m_dowear_racial_exception_allows_a_hobbits_elven_armour():
    """C 792-795's RACE_EXCEPTION + racial_exception 1359-1373: a
    hobbit cannot wear armour (cantweararm), but the elven suit is
    allowed -- the plain leather one is not."""
    hobbit = _mon("hobbit")
    w = _world(monsters=(hobbit,))
    plain = _add(w, hobbit, _item(ObjType.LEATHER_ARMOR))
    m_dowear(w, hobbit, True)
    assert plain.owornmask == 0
    elven = _add(w, hobbit, _item(ObjType.ELVEN_MITHRIL_COAT))
    m_dowear(w, hobbit, True)
    assert elven.owornmask == W_ARM


# ------------------------------------------------------------
# the funnel's wiring (C: makemon.c 1445)
# ------------------------------------------------------------


def test_makemon_wears_the_kits_armour():
    """C 1445: the funnel calls m_dowear(TRUE) right after m_initinv,
    so the armour a soldier's kit made is WORN -- and find_mac reads
    it (the monster's AC drops below its row's)."""
    w = _world()
    mon = makemon.makemon(w, Rng(b"dowear-pin"), _row("soldier"), (3, 3), int(0))
    assert mon is not None
    worn = [
        it
        for it in mon.inventory
        if it.owornmask & (W_ARM | W_ARMH | W_ARMS | W_ARMG | W_ARMF | W_ARMU | W_ARMC)
    ]
    assert worn, [it.name for it in mon.inventory]
    assert find_mac(w, mon) < mon.mdata.ac
