"""Tests for core.wield -- the weapon slots (PLAN-DROP.md phases C, D
and E: the W_WEP refactor, quiver and swap, the two-weapon state).

House conventions (tests/test_stacking.py): the item builder uses the
REAL core.objects rows (fine identity), every test asserts the world
state *and* the event list, and ``assert_item_locations`` runs after
every mutation.  The wielded state is the item's W_WEP bit (the old
``Monster.wielded`` field is deleted -- a dangling id is
unrepresentable), and ``wield.setuwep`` is its only writer.
"""

import itertools

from core import QuiverCommand, SwapCommand, TwoWeaponCommand, WieldCommand, step
from core.events import MessageEvent
from core.objects import (
    OBJECTS,
    ObjClass,
    ObjType,
    W_ARMG,
    W_ARMS,
    W_QUIVER,
    W_SWAPWEP,
    W_WEP,
)
from core.types import Item, Monster, ObjectType
from core.wield import (
    can_twoweapon,
    doquiver_core,
    doswapweapon,
    dotwoweapon,
    dowield,
    empty_handed,
    ready_ok,
    setuwep,
    twoweap_ok,
    uwepgone,
    welded,
    weldmsg,
)
from core.weapon import P_SKILLED, Skill, Skills
from core.worn import setworn, which_armor
from conftest import SeqRng, assert_item_locations, make_hero, make_world

_ids = itertools.count()

# fine oclass -> coarse ObjectType for the Item field
_COARSE = {
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.WEAPON): ObjectType.WEAPON,
    int(ObjClass.COIN): ObjectType.COIN,
    int(ObjClass.POTION): ObjectType.POTION,
}


def _item(
    otyp: ObjType,
    name: str | None = None,
    quan: int = 1,
    cursed: bool = False,
    owornmask: int = 0,
    oclass: int | None = None,
) -> Item:
    """A runtime Item with the fine identity of table row `otyp`."""
    o = OBJECTS[otyp.value]
    oclass = int(o.oclass) if oclass is None else oclass
    return Item(
        id=f"it_{next(_ids)}",
        otype=_COARSE[oclass],
        name=name if name is not None else o.name,
        otyp=otyp.value,
        oclass=oclass,
        quan=quan,
        cursed=cursed,
        owornmask=owornmask,
    )


def _add(w, mon, item) -> Item:
    """Carry `item` in `mon`'s inventory (and the world registry)."""
    item.carrier = mon.id
    mon.inventory.append(item)
    w.items[item.id] = item
    return item


def _hero_with_skills(**kw) -> Monster:
    """A hero with the P_TWO_WEAPON_COMBAT skill (the gate of
    can_twoweapon -- PLAN-DROP.md decision 10)."""
    hero = make_hero(**kw)
    skills = Skills()
    skills.skill[int(Skill.P_TWO_WEAPON_COMBAT)] = P_SKILLED
    skills.max_skill[int(Skill.P_TWO_WEAPON_COMBAT)] = P_SKILLED
    hero.skills = skills
    return hero


def texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# Phase C -- setuwep is the single writer of W_WEP
# ------------------------------------------------------------


def test_setuwep_sets_and_displaces():
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    axe = _add(w, hero, _item(ObjType.BATTLE_AXE))
    setuwep(w, hero, sword)
    assert sword.owornmask == W_WEP
    assert which_armor(w, hero, W_WEP) is sword
    assert_item_locations(w)
    setuwep(w, hero, axe)  # the displacement: the old wielded loses the bit
    assert sword.owornmask == 0
    assert axe.owornmask == W_WEP
    assert which_armor(w, hero, W_WEP) is axe
    setuwep(w, hero, None)
    assert axe.owornmask == 0
    assert which_armor(w, hero, W_WEP) is None
    assert_item_locations(w)


def test_setuwep_is_a_no_op_for_the_current_weapon():
    """C: `if (obj == uwep) return;` -- re-wielding the held weapon
    must not clear two-weapon combat (the silent setworn clear only
    fires on a displacement)."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    dagger = _add(w, hero, _item(ObjType.DAGGER))
    setuwep(w, hero, sword)
    setworn(hero, dagger, W_SWAPWEP)
    hero.twoweap = True
    setuwep(w, hero, sword)  # the same weapon: C's early return
    assert hero.twoweap is True


def test_a_dangling_wield_is_unrepresentable():
    """The refactor's point (PLAN-DROP.md decision 2): a destroyed /
    dropped / merged wielded weapon empties the slot by
    construction -- there is no id left to dangle."""
    from core.invent import useup

    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    assert which_armor(w, hero, W_WEP) is sword
    useup(w, "player", sword)  # delobj's setnotworn clears the mask
    assert sword.owornmask == 0
    assert which_armor(w, hero, W_WEP) is None
    assert_item_locations(w)
    # and uwepgone is the guard C's callers use either way: a no-op
    # once the slot is empty
    uwepgone(w, hero)
    assert which_armor(w, hero, W_WEP) is None


def test_wielded_of_reads_the_mask():
    from core.items import wielded_of

    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    assert wielded_of(w, "player") is sword
    assert wielded_of(w, "no_such_monster") is None
    setworn(hero, None, W_WEP)
    assert wielded_of(w, "player") is None


# ------------------------------------------------------------
# Phase C -- welding
# ------------------------------------------------------------


def test_welded_is_curse_and_erodeable():
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, cursed=True, owornmask=W_WEP))
    assert welded(w, hero, sword) is True
    # not wielded: no welding
    free = _add(w, hero, _item(ObjType.SHORT_SWORD, cursed=True))
    assert welded(w, hero, free) is False
    # uncursed: no welding
    plain = _add(w, hero, _item(ObjType.SHORT_SWORD))
    setuwep(w, hero, plain)
    assert welded(w, hero, plain) is False


def test_welding_wields_with_the_weld_message():
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, cursed=True))
    ev = dowield(w, "player", sword.id, SeqRng())
    assert texts(ev) == ["The short sword welds itself to your hand!"]
    assert which_armor(w, hero, W_WEP) is sword
    assert_item_locations(w)
    # the two-handed plural (C: makeplural(body_part(HAND)))
    w2 = make_world()
    axe = _add(w2, w2.hero, _item(ObjType.TWO_HANDED_SWORD, cursed=True))
    ev = dowield(w2, "player", axe.id, SeqRng())
    assert texts(ev) == ["The two-handed sword welds itself to your hands!"]


def test_weldmsg_words():
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, cursed=True, owornmask=W_WEP))
    assert texts(weldmsg(w, hero, sword)) == [
        "Your short sword is welded to your hand!"
    ]
    darts = _add(w, hero, _item(ObjType.DAGGER, quan=3, owornmask=W_WEP))
    assert texts(weldmsg(w, hero, darts)) == ["Your dagger are welded to your hand!"]


def test_wielding_the_welded_weapon_refuses():
    w = make_world()
    hero = w.hero
    cursed = _add(w, hero, _item(ObjType.SHORT_SWORD, cursed=True, owornmask=W_WEP))
    dagger = _add(w, hero, _item(ObjType.DAGGER))
    ev = dowield(w, "player", dagger.id, SeqRng())
    assert texts(ev) == ["Your short sword is welded to your hand!"]
    assert which_armor(w, hero, W_WEP) is cursed  # unchanged
    assert_item_locations(w)


# ------------------------------------------------------------
# Phase C -- dowield / ready_weapon
# ------------------------------------------------------------


def test_dowield_wields_and_unwields():
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    ev = dowield(w, "player", sword.id, SeqRng())
    assert texts(ev) == ["You are now wielding the short sword."]
    assert which_armor(w, hero, W_WEP) is sword
    assert_item_locations(w)
    # the hands entry (C: the lone `w`): unwield
    ev = dowield(w, "player", None, SeqRng())
    assert texts(ev) == ["You are bare handed."]
    assert sword.owornmask == 0
    assert which_armor(w, hero, W_WEP) is None
    # the redundant unwield
    ev = dowield(w, "player", None, SeqRng())
    assert texts(ev) == ["You are already bare handed."]


def test_empty_handed_words():
    w = make_world()
    hero = w.hero
    assert empty_handed(w, hero) == "bare handed"
    gloves = _add(w, hero, _item(ObjType.LEATHER_GLOVES, owornmask=W_ARMG))
    assert empty_handed(w, hero) == "empty handed"
    assert gloves.owornmask == W_ARMG


def test_dowield_refusal_table():
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    # already wielding
    setuwep(w, hero, sword)
    assert texts(dowield(w, "player", sword.id, SeqRng())) == [
        "You are already wielding that!"
    ]
    # a worn piece of gear (C's "You cannot wield that!")
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=0x2))
    assert texts(dowield(w, "player", cloak.id, SeqRng())) == ["You cannot wield that!"]
    # a coin (C's GETOBJ_EXCLUDE)
    gold = _add(w, hero, _item(ObjType.GOLD_PIECE, oclass=int(ObjClass.COIN)))
    assert texts(dowield(w, "player", gold.id, SeqRng())) == ["You can't wield that."]
    # a non-weapon, non-weptool (PLAN-DROP.md §5.5: refused, C's
    # wield_tool allowance is dropped)
    potion = _add(w, hero, _item(ObjType.POT_HEALING))
    assert texts(dowield(w, "player", potion.id, SeqRng())) == ["You can't wield that."]
    # not carried
    assert texts(dowield(w, "player", "nope", SeqRng())) == ["You don't have that."]
    assert_item_locations(w)


def test_wielding_a_two_handed_with_a_shield_refuses():
    w = make_world()
    hero = w.hero
    shield = _add(w, hero, _item(ObjType.SMALL_SHIELD, owornmask=W_ARMS))
    twoh = _add(w, hero, _item(ObjType.TWO_HANDED_SWORD))
    ev = dowield(w, "player", twoh.id, SeqRng())
    assert texts(ev) == ["You cannot wield a two-handed sword while wearing a shield."]
    assert twoh.owornmask == 0  # not wielded
    assert shield.owornmask == W_ARMS
    assert_item_locations(w)
    # the axe word (C: is_sword ? sword : BATTLE_AXE ? axe : weapon)
    axe = _add(w, hero, _item(ObjType.BATTLE_AXE))
    ev = dowield(w, "player", axe.id, SeqRng())
    assert texts(ev) == ["You cannot wield a two-handed axe while wearing a shield."]


def test_dowield_delegates_to_swap_and_quiver():
    """C: the `wep == uswapwep` branch returns doswapweapon(); the
    `wep == uquiver` branch readies the stack away and wields it (the
    confirmation prompt collapsed to the 'y' answer)."""
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    ev = dowield(w, "player", dagger.id, SeqRng())
    # the swap: the dagger is now the primary, the sword the alternate
    assert which_armor(w, hero, W_WEP) is dagger
    assert which_armor(w, hero, W_SWAPWEP) is sword
    assert_item_locations(w)
    # the quiver: wielding the readied stack un-readies it
    w2 = make_world()
    arrows = _add(w2, w2.hero, _item(ObjType.ARROW, quan=3, owornmask=W_QUIVER))
    ev = dowield(w2, "player", arrows.id, SeqRng())
    assert which_armor(w2, w2.hero, W_WEP) is arrows
    assert which_armor(w2, w2.hero, W_QUIVER) is None
    assert texts(ev) == ["You are now wielding the arrow."]


def test_wielding_turns_off_twoweap():
    """C: dowield -> ready_weapon's twoweap-off line + untwoweapon
    (the silent clear is setworn's)."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    dagger = _add(w, hero, _item(ObjType.DAGGER))
    setuwep(w, hero, sword)
    setworn(hero, dagger, W_SWAPWEP)
    hero.twoweap = True
    # a two-handed weapon: the "can no longer" line
    twoh = _add(w, hero, _item(ObjType.TWO_HANDED_SWORD))
    ev = dowield(w, "player", twoh.id, SeqRng())
    assert texts(ev) == [
        "You are now wielding the two-handed sword.",
        "You can no longer wield two weapons at once.",
    ]
    assert hero.twoweap is False
    # a one-handed weapon: the "are no longer" line
    hero.twoweap = True
    mace = _add(w, hero, _item(ObjType.MACE))
    ev = dowield(w, "player", mace.id, SeqRng())
    assert texts(ev) == [
        "You are now wielding the mace.",
        "You are no longer using two weapons at once.",
    ]
    assert hero.twoweap is False
    assert_item_locations(w)


def test_step_wields_through_the_command():
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    turn0 = w.turn
    ev = step(w, WieldCommand(sword.id), SeqRng())
    assert which_armor(w, hero, W_WEP) is sword
    assert w.turn == turn0 + 1
    assert texts(ev) == ["You are now wielding the short sword."]
    ev = step(w, WieldCommand(), SeqRng())  # the lone-`w` unwield
    assert which_armor(w, hero, W_WEP) is None
    assert w.turn == turn0 + 2
    assert_item_locations(w)


# ------------------------------------------------------------
# Phase D -- quiver and swap
# ------------------------------------------------------------


def test_doquiver_readies_and_unreadies():
    w = make_world()
    hero = w.hero
    arrows = _add(w, hero, _item(ObjType.ARROW, quan=15))
    ev = doquiver_core(w, "player", arrows.id, SeqRng())
    assert which_armor(w, hero, W_QUIVER) is arrows
    assert texts(ev) == ["You now have 15 arrows in your quiver."]
    assert_item_locations(w)
    ev = doquiver_core(w, "player", None, SeqRng())  # the hands entry
    assert which_armor(w, hero, W_QUIVER) is None
    assert texts(ev) == ["You now have no ammunition readied."]
    ev = doquiver_core(w, "player", None, SeqRng())
    assert texts(ev) == ["You already have no ammunition readied!"]
    assert_item_locations(w)


def test_doquiver_refusals():
    w = make_world()
    hero = w.hero
    arrows = _add(w, hero, _item(ObjType.ARROW, quan=3, owornmask=W_QUIVER))
    assert texts(doquiver_core(w, "player", arrows.id, SeqRng())) == [
        "That ammunition is already readied!"
    ]
    cloak = _add(w, hero, _item(ObjType.LEATHER_CLOAK, owornmask=W_ARMS))
    assert texts(doquiver_core(w, "player", cloak.id, SeqRng())) == [
        "You cannot ready that!"
    ]
    assert texts(doquiver_core(w, "player", "nope", SeqRng())) == [
        "You don't have that."
    ]
    assert_item_locations(w)


def test_doquiver_the_wielded_unwields_first():
    """C: the `newquiver == uwep` branch (573-615): unwield it first,
    then ready it (the split / confirmation prompts collapsed to the
    whole-stack answer)."""
    w = make_world()
    hero = w.hero
    darts = _add(w, hero, _item(ObjType.DAGGER, quan=3, owornmask=W_WEP))
    ev = doquiver_core(w, "player", darts.id, SeqRng())
    assert which_armor(w, hero, W_WEP) is None
    assert which_armor(w, hero, W_QUIVER) is darts
    assert texts(ev) == [
        "You now have 3 daggers in your quiver.",
        "You are now bare handed.",
    ]
    assert_item_locations(w)


def test_doquiver_the_swap_unreadies_first():
    w = make_world()
    hero = w.hero
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    ev = doquiver_core(w, "player", dagger.id, SeqRng())
    assert which_armor(w, hero, W_SWAPWEP) is None
    assert which_armor(w, hero, W_QUIVER) is dagger
    assert texts(ev) == ["You now have the dagger in your quiver."]
    assert_item_locations(w)


def test_doquiver_refuses_the_welded():
    w = make_world()
    hero = w.hero
    cursed = _add(w, hero, _item(ObjType.SHORT_SWORD, cursed=True, owornmask=W_WEP))
    ev = doquiver_core(w, "player", cursed.id, SeqRng())
    assert texts(ev) == ["Your short sword is welded to your hand!"]
    assert which_armor(w, hero, W_WEP) is cursed
    assert which_armor(w, hero, W_QUIVER) is None
    assert_item_locations(w)


def test_doswapweapon_exchanges_the_slots():
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    ev = doswapweapon(w, "player", SeqRng())
    assert which_armor(w, hero, W_WEP) is dagger
    assert which_armor(w, hero, W_SWAPWEP) is sword
    assert "short sword (wielded)" in texts(ev)  # the new alternate's prinv line
    assert_item_locations(w)


def test_doswapweapon_with_no_secondary():
    """C: x with only the main weapon unwields it and moves it to the
    alternate slot (the oldwep becomes the new uswapwep)."""
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    ev = doswapweapon(w, "player", SeqRng())
    assert which_armor(w, hero, W_WEP) is None
    assert which_armor(w, hero, W_SWAPWEP) is sword
    assert "short sword (wielded)" in texts(ev)
    assert_item_locations(w)


def test_doswapweapon_with_nothing():
    """C: the `uwep == oldwep` branch -- nothing changed, so no
    secondary-weapon line (C prints it only when the swap actually
    happened)."""
    w = make_world()
    ev = doswapweapon(w, "player", SeqRng())
    assert texts(ev) == ["You are already bare handed."]
    assert which_armor(w, w.hero, W_WEP) is None
    assert which_armor(w, w.hero, W_SWAPWEP) is None
    assert_item_locations(w)


def test_doswapweapon_refuses_the_welded():
    w = make_world()
    hero = w.hero
    cursed = _add(w, hero, _item(ObjType.SHORT_SWORD, cursed=True, owornmask=W_WEP))
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    ev = doswapweapon(w, "player", SeqRng())
    assert texts(ev) == ["Your short sword is welded to your hand!"]
    assert which_armor(w, hero, W_WEP) is cursed
    assert which_armor(w, hero, W_SWAPWEP) is dagger
    assert_item_locations(w)


def test_step_runs_swap_and_quiver():
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    turn0 = w.turn
    step(w, SwapCommand(), SeqRng())
    assert which_armor(w, hero, W_WEP) is dagger
    assert which_armor(w, hero, W_SWAPWEP) is sword
    assert w.turn == turn0 + 1
    arrows = _add(w, hero, _item(ObjType.ARROW, quan=2))
    step(w, QuiverCommand(arrows.id), SeqRng())
    assert which_armor(w, hero, W_QUIVER) is arrows
    assert w.turn == turn0 + 2
    step(w, QuiverCommand(), SeqRng())  # the empty-quiver entry
    assert which_armor(w, hero, W_QUIVER) is None
    assert w.turn == turn0 + 3
    assert_item_locations(w)


def test_ready_ok_ranks_like_c():
    """C: ready_ok (wield.c 298-332) -- the quiver menu ranker (1 =
    suggest, 0 = downplay), kept in place for PLAN-INVENT G's menu."""
    w = make_world()
    hero = w.hero
    bow = _add(w, hero, _item(ObjType.BOW))
    arrows = _add(w, hero, _item(ObjType.ARROW, quan=3))
    gold = _add(w, hero, _item(ObjType.GOLD_PIECE, oclass=int(ObjClass.COIN)))
    dagger = _add(w, hero, _item(ObjType.DAGGER))
    setuwep(w, hero, bow)
    # ammo with the launcher readied: suggested
    assert ready_ok(w, hero, arrows) == 1
    # ammo without it: downplayed
    setuwep(w, hero, None)
    assert ready_ok(w, hero, arrows) == 0
    # the launcher itself: downplayed
    setuwep(w, hero, bow)
    assert ready_ok(w, hero, bow) == 0
    # the wielded single: downplayed; the wielded stack: suggested
    setuwep(w, hero, dagger)
    assert ready_ok(w, hero, dagger) == 0
    darts = _add(w, hero, _item(ObjType.DAGGER, quan=2))
    setuwep(w, hero, darts)
    assert ready_ok(w, hero, darts) == 1
    # the hands entry: downplayed with an empty quiver, suggested
    # once it is filled
    assert ready_ok(w, hero, None) == 0
    setworn(hero, arrows, W_QUIVER)
    assert ready_ok(w, hero, None) == 1
    # a coin and a plain weapon: suggested (C's WEAPON / COIN row)
    assert ready_ok(w, hero, gold) == 1
    assert ready_ok(w, hero, dagger) == 1


# ------------------------------------------------------------
# Phase E -- the two-weapon state
# ------------------------------------------------------------


def test_can_twoweapon_gate_table():
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    assert can_twoweapon(w, hero) == []  # the happy path
    # the skill gate (C's could_twoweap race test, decision 10)
    hero2 = make_hero()
    w2 = make_world(hero=hero2)
    _add(w2, hero2, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w2, hero2, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    assert texts(can_twoweapon(w2, hero2)) == [
        "You aren't able to use two weapons at once."
    ]
    # the hands (C's three wordings)
    w3 = make_world(hero=_hero_with_skills())
    assert texts(can_twoweapon(w3, w3.hero)) == ["Your hands are empty."]
    hero3 = w3.hero
    _add(w3, hero3, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    assert texts(can_twoweapon(w3, hero3)) == ["Your left hand is empty."]
    _add(w3, hero3, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    assert can_twoweapon(w3, hero3) == []
    setworn(hero3, None, W_WEP)
    assert texts(can_twoweapon(w3, hero3)) == ["Your right hand is empty."]
    # a launcher is not a suitable primary (TWOWEAPOK)
    w4 = make_world(hero=_hero_with_skills())
    hero4 = w4.hero
    _add(w4, hero4, _item(ObjType.BOW, owornmask=W_WEP))
    _add(w4, hero4, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    assert texts(can_twoweapon(w4, hero4)) == [
        "Your bow isn't a suitable primary weapon."
    ]
    # a two-handed weapon is not one-handed
    w5 = make_world(hero=_hero_with_skills())
    hero5 = w5.hero
    _add(w5, hero5, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w5, hero5, _item(ObjType.TWO_HANDED_SWORD, owornmask=W_SWAPWEP))
    assert texts(can_twoweapon(w5, hero5)) == [
        "Your two-handed sword isn't one-handed."
    ]
    # the shield
    w6 = make_world(hero=_hero_with_skills())
    hero6 = w6.hero
    _add(w6, hero6, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w6, hero6, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    _add(w6, hero6, _item(ObjType.SMALL_SHIELD, owornmask=W_ARMS))
    assert texts(can_twoweapon(w6, hero6)) == [
        "You can't use two weapons while wearing a shield."
    ]
    assert_item_locations(w)
    assert_item_locations(w2)
    assert_item_locations(w3)
    assert_item_locations(w4)
    assert_item_locations(w5)
    assert_item_locations(w6)


def test_cursed_alternate_drops_out_of_the_hand():
    """C: the can_twoweapon cursed branch -> drop_uswapwep (the
    message + the dropx)."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    dagger = _add(w, hero, _item(ObjType.DAGGER, cursed=True, owornmask=W_SWAPWEP))
    ev = can_twoweapon(w, hero)
    assert texts(ev) == ["Your dagger evades your grasp and drops from your left hand!"]
    assert which_armor(w, hero, W_SWAPWEP) is None
    assert dagger.pos == hero.pos  # on the floor, through dropx
    assert_item_locations(w)
    # the already-two-weaponing wording (C: the spasms line)
    w2 = make_world()
    hero2 = _hero_with_skills()
    w2.actors["player"] = hero2
    _add(w2, hero2, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    d2 = _add(w2, hero2, _item(ObjType.DAGGER, cursed=True, owornmask=W_SWAPWEP))
    hero2.twoweap = True
    ev = can_twoweapon(w2, hero2)
    assert texts(ev) == ["Your left hand spasms and drops your dagger!"]
    assert d2.pos == hero2.pos
    assert_item_locations(w2)


def test_dotwoweapon_toggles():
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    assert hero.twoweap is False
    ev = dotwoweapon(w, "player", SeqRng())
    assert hero.twoweap is True
    assert texts(ev) == ["You begin two-weapon combat."]
    ev = dotwoweapon(w, "player", SeqRng())
    assert hero.twoweap is False
    assert texts(ev) == ["You switch to your primary weapon."]
    assert_item_locations(w)


def test_dotwoweapon_refusal_is_reported():
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    ev = dotwoweapon(w, "player", SeqRng())
    assert hero.twoweap is False
    assert texts(ev) == ["Your left hand is empty."]


def test_setworn_clears_twoweap_silently():
    """C: worn.c 90-91 / 158-159 -- the SILENT clear (the message is
    the caller's).  A destroyed alternate ends two-weapon combat with
    no line of its own."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    hero.twoweap = True
    from core.invent import delobj

    delobj(w, dagger.id)
    assert hero.twoweap is False
    assert sword.owornmask == W_WEP  # the primary is untouched
    assert_item_locations(w)


def test_step_toggles_twoweap():
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    turn0 = w.turn
    ev = step(w, TwoWeaponCommand(), SeqRng())
    assert hero.twoweap is True
    assert w.turn == turn0 + 1
    assert texts(ev) == ["You begin two-weapon combat."]
    ev = step(w, TwoWeaponCommand(), SeqRng())
    assert hero.twoweap is False
    assert w.turn == turn0 + 2


def test_twoweap_ok_table():
    assert twoweap_ok(_item(ObjType.SHORT_SWORD)) is True
    assert twoweap_ok(_item(ObjType.DAGGER)) is True
    assert twoweap_ok(_item(ObjType.TWO_HANDED_SWORD)) is True
    # launcher / ammo / missile: not two-weaponable
    assert twoweap_ok(_item(ObjType.BOW)) is False
    assert twoweap_ok(_item(ObjType.ARROW)) is False
    assert twoweap_ok(_item(ObjType.DART)) is False
