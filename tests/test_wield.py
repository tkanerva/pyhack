"""Tests for core.wield -- the weapon slots (PLAN-DROP.md phases C, D
and E: the W_WEP refactor, quiver and swap, the two-weapon state).

House conventions (tests/test_stacking.py): the item builder uses the
REAL core.objects rows (fine identity), every test asserts the world
state *and* the event list, and ``assert_item_locations`` runs after
every mutation.  The wielded state is the item's W_WEP bit (the old
``Monster.wielded`` field is deleted -- a dangling id is
unrepresentable); ``wield.setuwep`` is the only thing that PUTS a weapon
into it (C's setuwep, wield.c 99-135, is likewise the wrapper over
setworn -- the generic setworn/setnotworn still CLEAR slots).

C ground truth: ``src/wield.c`` -- setuwep (99-135, the
``if (obj == uwep) return;`` is 104-105), empty_handed (158-166),
ready_weapon (168-278), setuqwep/setuswapwep (281-296), ready_ok
(297-332), wield_ok (334-347), dowield (358-462), doswapweapon
(464-506), doquiver_core (515-684), can_twoweapon (765-809),
drop_uswapwep (811-836), set_twoweap (839-846), dotwoweapon (848-869),
uwepgone (877-891), untwoweapon (911-921), welded (1054-1063),
weldmsg (1064-1080); the silent two-weapon clear lives in worn.c 90-91
(setworn, for the object being DISPLACED) and 158-159 (setnotworn).

Reading convention for the assertions below: a quoted line that states a
rule or a reaction ("You cannot wield that!", "Your left hand is
empty.", "You are already bare handed.") is C's own message and was
grep-verified.  A line that merely NAMES an item while a slot changes
("You are now wielding the short sword.", "You now have 3 daggers in
your quiver.", "... (wielded)") is a PORT MODEL: C prints those through
prinv()/doname(), i.e. the inventory line with its letter plus the worn
annotation -- "a - a short sword (weapon in right hand)."
(wield.c 225-227 + objnam.c 1571-1631).  There is no C line to point
at: the two phrases C does use are wield_tool's
``You("now wield %s.", doname(obj))`` (wield.c 749, the #apply path)
and do_wear.c 623-626's "You are wielding ... in your bare hands".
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
from core.types import (
    Item,
    Monster,
    ObjectType,
    you,
)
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
    """PORT MODEL, not a C rule: the hero is handed P_TWO_WEAPON_COMBAT
    at P_SKILLED, which is what the port's can_twoweapon() gates on.

    C's gate is ``could_twoweap(gy.youmonst.data)`` (wield.c 770) = more
    than one of the form's first three attacks is AT_WEAP
    (mondata.h 129-132).  That is a property of the hero's role monster
    row, never a skill: archeologist/barbarian/knight/rogue/samurai/
    tourist/valkyrie have two AT_WEAP attacks, cave dweller/healer/monk/
    cleric/ranger/wizard only one (include/monsters.h 3345-3460).
    P_TWO_WEAPON_COMBAT is the skill that PRICES the dual-wielded attack
    once it is running (weapon.c 1553-1582), not the permission to
    start it."""
    hero = make_hero(**kw)
    skills = Skills()
    skills.skill[int(Skill.P_TWO_WEAPON_COMBAT)] = P_SKILLED
    skills.max_skill[int(Skill.P_TWO_WEAPON_COMBAT)] = P_SKILLED
    you(hero).skills = skills
    return hero


def texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# Phase C -- setuwep is the single writer of W_WEP
# ------------------------------------------------------------


def test_setuwep_sets_and_displaces():
    """C: setuwep -> setworn(obj, W_WEP) clears the displaced object's
    W_WEP bit on the way in (worn.c 84-112), so exactly one item can hold
    the slot; setuwep(NULL) empties it (wield.c 106 + 128-134)."""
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
    """C: `if (obj == uwep) return;` (wield.c 104-105) -- re-wielding
    the held weapon never reaches setworn(), and the silent two-weapon
    clear lives in setworn: it fires only for the object being
    DISPLACED, i.e. when the outgoing holder still carries
    W_WEP/W_SWAPWEP (worn.c 90-91).  Hence C's own comment, "necessary
    to not set gu.unweapon"."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    dagger = _add(w, hero, _item(ObjType.DAGGER))
    setuwep(w, hero, sword)
    setworn(hero, dagger, W_SWAPWEP)
    you(hero).twoweap = True
    setuwep(w, hero, sword)  # the same weapon: C's early return
    assert you(hero).twoweap is True


def test_a_dangling_wield_is_unrepresentable():
    """The refactor's point (PLAN-DROP.md decision 2): a destroyed /
    dropped / merged wielded weapon empties the slot by
    construction -- there is no id left to dangle."""
    from core.invent import useup

    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    assert which_armor(w, hero, W_WEP) is sword
    # useup -> useupall -> setnotworn() clears the mask (invent.c
    # 1311-1317).  C's delobj does NOT touch owornmask itself, which is
    # why every destroy path calls setnotworn() first (e.g. trap.c 4507).
    useup(w, "player", sword)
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
    """C: welded(obj) = ``obj == uwep && will_weld(obj)`` (wield.c
    1054-1063) and will_weld = ``cursed && (erodeable_wep || TIN_OPENER)``
    (wield.c 68-72), where erodeable_wep is WEAPON_CLASS, a weptool, a
    heavy iron ball or an iron chain (wield.c 63-66).

    Only the curse half is exercised here -- nothing below pins the
    erodeable_wep list (a cursed potion and a cursed heavy iron ball are
    the two ends of it)."""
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
    # PORT MODEL wording: C's ready_weapon line (wield.c 200-209) also
    # names the hand -- "The short sword welds itself to your dominant
    # right hand!" (URIGHTY ? "dominant right " : "dominant left ",
    # wield.c 206); the port drops that phrase.
    assert texts(ev) == ["The short sword welds itself to your hand!"]
    assert which_armor(w, hero, W_WEP) is sword
    assert_item_locations(w)
    # the bimanual arm is C-exact: the hand becomes
    # makeplural(body_part(HAND)) and the dominant-word is dropped
    # (wield.c 205-208)
    w2 = make_world()
    axe = _add(w2, w2.hero, _item(ObjType.TWO_HANDED_SWORD, cursed=True))
    ev = dowield(w2, "player", axe.id, SeqRng())
    assert texts(ev) == ["The two-handed sword welds itself to your hands!"]


def test_weldmsg_words():
    """C: weldmsg blanks owornmask, prints ``Yobjnam2(obj, "are")`` +
    " welded to your %s!" and restores the mask (wield.c 1064-1080).  The
    hand is NOT pluralised here -- only bimanual() does that -- so the
    singular line is C's verbatim."""
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, cursed=True, owornmask=W_WEP))
    assert texts(weldmsg(w, hero, sword)) == [
        "Your short sword is welded to your hand!"
    ]
    # the stack case is a PORT MODEL: C's Yobjnam2 -> aobjnam prepends
    # the count and cxname/otense pluralise, so C says "Your 3 daggers
    # are welded to your hand!" (objnam.c 2273-2287 + 2560-2575); the
    # port keeps the singular row name and only the verb agrees.
    daggers = _add(w, hero, _item(ObjType.DAGGER, quan=3, owornmask=W_WEP))
    assert texts(weldmsg(w, hero, daggers)) == ["Your dagger are welded to your hand!"]


def test_wielding_the_welded_weapon_refuses():
    """C: the `welded(uwep)` test sits after the `wep == uwep` one and
    before any slot change, and weldmsg names the WELDED weapon (uwep),
    not the one that was asked for (wield.c 381-392)."""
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
    """The wield line is a PORT MODEL ("You are now wielding the short
    sword."): C prints the inventory line through prinv() (wield.c
    225-227).  The two "bare handed" reactions are C's verbatim --
    ready_weapon's `!wep` branch (wield.c 175-183)."""
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    ev = dowield(w, "player", sword.id, SeqRng())
    assert texts(ev) == ["You are now wielding the short sword."]
    assert which_armor(w, hero, W_WEP) is sword
    assert_item_locations(w)
    # the hands entry (C: HANDS_SYM '-', i.e. the 'w-' answer; getobj
    # hands back &hands_obj and dowield turns it into wep = NULL,
    # wield.c 410-411): unwield, which costs a turn because a weapon
    # left the hand
    ev = dowield(w, "player", None, SeqRng())
    assert texts(ev) == ["You are bare handed."]
    assert sword.owornmask == 0
    assert which_armor(w, hero, W_WEP) is None
    # the redundant unwield
    ev = dowield(w, "player", None, SeqRng())
    assert texts(ev) == ["You are already bare handed."]


def test_empty_handed_words():
    """C: empty_handed() is gloved -> "empty handed", else humanoid ->
    "bare handed", else "not wielding anything" (wield.c 157-166).  The
    third arm is for paws / no hands and is not reachable from these hero
    fixtures."""
    w = make_world()
    hero = w.hero
    assert empty_handed(w, hero) == "bare handed"
    gloves = _add(w, hero, _item(ObjType.LEATHER_GLOVES, owornmask=W_ARMG))
    assert empty_handed(w, hero) == "empty handed"
    assert gloves.owornmask == W_ARMG


def test_dowield_refusal_table():
    """C's refusal order (wield.c 358-462): `wep == uwep` -> "You are
    already wielding that!", then `welded(uwep)` -> weldmsg, then a worn
    slot -> "You cannot wield that!" (wield.c 448-450)."""
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    # already wielding
    setuwep(w, hero, sword)
    assert texts(dowield(w, "player", sword.id, SeqRng())) == [
        "You are already wielding that!"
    ]
    # a worn piece of gear: any W_ARMOR bit gets C's "cannot wield
    # that!" (W_ARMG is 0x10 in C, prop.h 105 -- inside W_ARMOR)
    gloves = _add(w, hero, _item(ObjType.LEATHER_GLOVES, owornmask=W_ARMG))
    assert texts(dowield(w, "player", gloves.id, SeqRng())) == [
        "You cannot wield that!"
    ]
    # a coin: C's wield_ok EXCLUDES it (wield.c 341-342), so getobj
    # itself answers -- "You cannot wield gold." (invent.c 2007-2014);
    # a generic excluded object would get "That is a silly thing to
    # wield." (decl.c 43).  "You can't wield that." is the port's
    # single rendering of both.
    gold = _add(w, hero, _item(ObjType.GOLD_PIECE, oclass=int(ObjClass.COIN)))
    assert texts(dowield(w, "player", gold.id, SeqRng())) == ["You can't wield that."]
    # a non-weapon, non-weptool: PORT MODEL.  C's wield_ok only
    # DOWNPLAYS it (wield.c 344-347 -> GETOBJ_DOWNPLAY), ready_weapon
    # wields it happily and setuwep marks gu.unweapon so that melee says
    # "you begin bashing" (wield.c 128-134); the flat refusal is the
    # port's own (PLAN-DROP §5.5), not C's wield_tool (that is the
    # #rub / #apply path, wield.c 686-764).
    potion = _add(w, hero, _item(ObjType.POT_HEALING))
    assert texts(dowield(w, "player", potion.id, SeqRng())) == ["You can't wield that."]
    # not carried: C's getobj says "You don't have that object."
    # (invent.c 2058-2059); the port shortens it
    assert texts(dowield(w, "player", "nope", SeqRng())) == ["You don't have that."]
    assert_item_locations(w)


def test_wielding_a_two_handed_with_a_shield_refuses():
    """C: `uarms && bimanual(wep)` -> "You cannot wield a two-handed %s
    while wearing a shield." with is_sword ? "sword" : BATTLE_AXE ?
    "axe" : "weapon" (wield.c 186-190) -- both lines here are C's."""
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
    """C: the `wep == uswapwep` branch returns doswapweapon()
    (wield.c 412-413); the `wep == uquiver` branch empties the quiver
    slot and falls through to the wield (wield.c 414-444), after a ynq()
    confirmation the port answers 'y' for (whole stack kept)."""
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
    # (the wield line itself is the port's prinv() stand-in)
    assert texts(ev) == ["You are now wielding the arrow."]


def test_wielding_turns_off_twoweap():
    """C: wielding a new primary makes setworn() clear u.twoweap silently
    (worn.c 90-91, for the displaced uwep); ready_weapon then prints
    are_no_longer_twoweap when the NEW weapon is TWOWEAPOK and not
    bimanual, can_no_longer_twoweap otherwise (wield.c 231-237);
    dowield's own untwoweapon() (wield.c 459) is silent by then."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    dagger = _add(w, hero, _item(ObjType.DAGGER))
    setuwep(w, hero, sword)
    setworn(hero, dagger, W_SWAPWEP)
    you(hero).twoweap = True
    # a two-handed weapon: the "can no longer" line
    twoh = _add(w, hero, _item(ObjType.TWO_HANDED_SWORD))
    ev = dowield(w, "player", twoh.id, SeqRng())
    assert texts(ev) == [
        "You are now wielding the two-handed sword.",
        "You can no longer wield two weapons at once.",
    ]
    assert you(hero).twoweap is False
    # a one-handed weapon: the "are no longer" line
    you(hero).twoweap = True
    mace = _add(w, hero, _item(ObjType.MACE))
    ev = dowield(w, "player", mace.id, SeqRng())
    assert texts(ev) == [
        "You are now wielding the mace.",
        "You are no longer using two weapons at once.",
    ]
    assert you(hero).twoweap is False
    assert_item_locations(w)


def test_step_wields_through_the_command():
    """Turn cost: C's ready_weapon returns ECMD_TIME both for a
    successful wield (wield.c 193-195) and for unwielding (wield.c 180),
    while the redundant "already bare handed" answer returns ECMD_OK
    (wield.c 181-182) -- hence exactly one turn per real change."""
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD))
    turn0 = w.turn
    ev = step(w, WieldCommand(sword.id), SeqRng())
    assert which_armor(w, hero, W_WEP) is sword
    assert w.turn == turn0 + 1
    assert texts(ev) == ["You are now wielding the short sword."]
    ev = step(w, WieldCommand(), SeqRng())  # the hands entry ('-')
    assert which_armor(w, hero, W_WEP) is None
    assert w.turn == turn0 + 2
    assert_item_locations(w)


# ------------------------------------------------------------
# Phase D -- quiver and swap
# ------------------------------------------------------------


def test_doquiver_readies_and_unreadies():
    """The "no ammunition readied" pair is C's verbatim (wield.c
    543-550); the "You now have 15 arrows in your quiver." line is the
    port's stand-in for C's prinv() of the readied stack (wield.c
    657-662), including its "(at the ready)" annotation."""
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
    """C: "That ammunition is already readied!" (wield.c 567-570),
    "You cannot %s that!" with verb == "ready" (wield.c 571-573), and
    getobj's own "You don't have that object." (invent.c 2058-2059; the
    port shortens it)."""
    w = make_world()
    hero = w.hero
    arrows = _add(w, hero, _item(ObjType.ARROW, quan=3, owornmask=W_QUIVER))
    assert texts(doquiver_core(w, "player", arrows.id, SeqRng())) == [
        "That ammunition is already readied!"
    ]
    shield = _add(w, hero, _item(ObjType.SMALL_SHIELD, owornmask=W_ARMS))
    assert texts(doquiver_core(w, "player", shield.id, SeqRng())) == [
        "You cannot ready that!"
    ]
    assert texts(doquiver_core(w, "player", "nope", SeqRng())) == [
        "You don't have that."
    ]
    assert_item_locations(w)


def test_doquiver_the_wielded_unwields_first():
    """C: the `newquiver == uwep` branch (wield.c 573-615) unwields it
    (setuwep(NULL) + untwoweapon()) before the quivering step; the item
    line comes from `quivering:` (wield.c 657-662) and only THEN does the
    `was_uwep` wrap-up print "You are now %s." (wield.c 676-678) -- which
    is why the two lines are in this order.  The split / confirmation
    prompts are collapsed to the whole-stack answer."""
    w = make_world()
    hero = w.hero
    daggers = _add(w, hero, _item(ObjType.DAGGER, quan=3, owornmask=W_WEP))
    ev = doquiver_core(w, "player", daggers.id, SeqRng())
    assert which_armor(w, hero, W_WEP) is None
    assert which_armor(w, hero, W_QUIVER) is daggers
    assert texts(ev) == [
        "You now have 3 daggers in your quiver.",
        "You are now bare handed.",
    ]
    assert_item_locations(w)


def test_doquiver_the_swap_unreadies_first():
    """C: the `newquiver == uswapwep` branch (wield.c 616-655) empties the
    alternate slot and untwoweapon()s before the item line."""
    w = make_world()
    hero = w.hero
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    ev = doquiver_core(w, "player", dagger.id, SeqRng())
    assert which_armor(w, hero, W_SWAPWEP) is None
    assert which_armor(w, hero, W_QUIVER) is dagger
    assert texts(ev) == ["You now have the dagger in your quiver."]
    assert_item_locations(w)


def test_doquiver_refuses_the_welded():
    """C: the welded check lives inside the `newquiver == uwep` branch,
    ahead of the confirmation (wield.c 575-581), and its return code is
    ECMD_TIME only while uwep's curse is still unknown."""
    w = make_world()
    hero = w.hero
    cursed = _add(w, hero, _item(ObjType.SHORT_SWORD, cursed=True, owornmask=W_WEP))
    ev = doquiver_core(w, "player", cursed.id, SeqRng())
    assert texts(ev) == ["Your short sword is welded to your hand!"]
    assert which_armor(w, hero, W_WEP) is cursed
    assert which_armor(w, hero, W_QUIVER) is None
    assert_item_locations(w)


def test_doswapweapon_exchanges_the_slots():
    """C: doswapweapon (wield.c 464-506) empties the alternate slot,
    ready_weapon(oldswap)s, and only when that actually took stores the
    old primary as the new alternate and prinv()s it."""
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    ev = doswapweapon(w, "player", SeqRng())
    assert which_armor(w, hero, W_WEP) is dagger
    assert which_armor(w, hero, W_SWAPWEP) is sword
    # PORT MODEL annotation: C's prinv() of the new alternate renders
    # "(alternate weapon; not wielded)" (objnam.c 1623-1631) -- a
    # W_SWAPWEP item only says "(wielded in <hand> hand)" while
    # u.twoweap is on, so C never prints "short sword (wielded)" here
    assert "short sword (wielded)" in texts(ev)  # the new alternate's prinv line
    assert_item_locations(w)


def test_doswapweapon_with_no_secondary():
    """C: x with only the main weapon unwields it (ready_weapon(NULL) ->
    "You are bare handed.") and then moves it to the alternate slot,
    because `uwep == oldwep` no longer holds (wield.c 483-497).  The
    "(wielded)" annotation is the same port stand-in as above."""
    w = make_world()
    hero = w.hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    ev = doswapweapon(w, "player", SeqRng())
    assert which_armor(w, hero, W_WEP) is None
    assert which_armor(w, hero, W_SWAPWEP) is sword
    assert "short sword (wielded)" in texts(ev)
    assert_item_locations(w)


def test_doswapweapon_with_nothing():
    """C: the `uwep == oldwep` branch (wield.c 491-493) -- with both slots
    empty that is NULL == NULL, so nothing changed and no
    secondary-weapon line is printed (C prints it only after a real
    swap, wield.c 494-500)."""
    w = make_world()
    ev = doswapweapon(w, "player", SeqRng())
    assert texts(ev) == ["You are already bare handed."]
    assert which_armor(w, w.hero, W_WEP) is None
    assert which_armor(w, w.hero, W_SWAPWEP) is None
    assert_item_locations(w)


def test_doswapweapon_refuses_the_welded():
    """C: the welded test is the first thing doswapweapon does, before
    either slot is touched (wield.c 477-480)."""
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
    """The swap costs a turn (ready_weapon's ECMD_TIME).  The quiver
    commands do NOT cost one in C -- doquiver_core returns ECMD_OK unless
    it unwielded the primary or ended two-weapon combat (wield.c
    670-683) -- so charging a turn per command is a PORT MODEL."""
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
    """C: ready_ok (wield.c 297-332) is a getobj callback.  Its answers
    are GETOBJ_SUGGEST == 2, GETOBJ_DOWNPLAY == 1 and GETOBJ_EXCLUDE ==
    -3 (hack.h 511-539 -- 5.0 puts the exclusions on the negative side),
    so the port's own pair (1 = suggest, 0 = downplay) is a PORT MODEL;
    what has to match is the ORDER of C's branches: the hands entry on
    uquiver, a wielded single downplayed (a wielded STACK suggested),
    ammo only with a matching launcher, launchers downplayed, then
    WEAPON/COIN suggested and everything else downplayed."""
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
    # a loose launcher is downplayed by the is_launcher() branch
    # (wield.c 313-314), NOT by the wielded test -- with uwep empty this
    # is the only reason a WEAPON_CLASS object is not suggested
    assert ready_ok(w, hero, bow) == 0
    # obj == uwep gives the same answer for the wrong reason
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
    """C: can_twoweapon (wield.c 765-809) answers TRUE/FALSE and prints
    the reason; the branches in order are could_twoweap -> "<Roles>
    aren't able to use two weapons at once.", a missing weapon -> "Your
    {hands are |left |right }hand ... empty.", a non-TWOWEAPOK weapon ->
    "isn't a suitable {primary|secondary} weapon", bimanual -> "isn't
    one-handed", uarms -> "You can't use two weapons while wearing a
    shield.", arti_speak refusal, cant_wield_corpse, and finally
    Glib/cursed -> drop_uswapwep.

    PORT MODEL: the return value here is a list of events ([], not TRUE)
    and the could_twoweap gate is keyed off the P_TWO_WEAPON_COMBAT skill
    (see _hero_with_skills); C would name the hero's role in plural
    ("Valkyries aren't able ...") where the port says "You ..."."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    assert can_twoweapon(w, hero) == []  # the happy path
    # the could_twoweap gate (C: the form's attack table, NOT a skill;
    # PORT MODEL: the port reads the P_TWO_WEAPON_COMBAT skill)
    hero2 = make_hero()
    w2 = make_world(hero=hero2)
    _add(w2, hero2, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w2, hero2, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    assert texts(can_twoweapon(w2, hero2)) == [
        "You aren't able to use two weapons at once."
    ]
    # the hands (C's three wordings, wield.c 777-784: the primary is the
    # RIGHT hand, so a lone uswapwep complains about the right one)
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
    # a two-handed weapon IS TWOWEAPOK, so it is the bimanual() branch
    # that answers (wield.c 791-793)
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
    """C: the `Glib || uswapwep->cursed` branch (wield.c 802-806) calls
    drop_uswapwep (wield.c 811-836), which picks its line by state: not
    cursed (a Glib hand) -> "Your <obj> slips from your left hand!",
    cursed and not yet dual-wielding -> "Your <obj> evades your grasp and
    drops from your left hand!", cursed while u.twoweap -> "Your left
    hand spasms and drops your <obj>!" -- the two asserted here.  dropx
    empties the slot itself through dropz (do.c 786-814)."""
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
    you(hero2).twoweap = True
    ev = can_twoweapon(w2, hero2)
    assert texts(ev) == ["Your left hand spasms and drops your dagger!"]
    assert d2.pos == hero2.pos
    assert_item_locations(w2)


def test_dotwoweapon_toggles():
    """C: dotwoweapon (wield.c 848-869) -- "You switch to your primary
    weapon." + set_twoweap(FALSE) on the way off (ECMD_OK), and
    can_twoweapon() + "You begin two-weapon combat." on the way on, where
    the turn cost is `rnd(20) > ACURR(A_DEX)`; PORT MODEL: the port draws
    nothing (the SeqRng here is empty) and does not charge the DEX roll."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    assert you(hero).twoweap is False
    ev = dotwoweapon(w, "player", SeqRng())
    assert you(hero).twoweap is True
    assert texts(ev) == ["You begin two-weapon combat."]
    ev = dotwoweapon(w, "player", SeqRng())
    assert you(hero).twoweap is False
    assert texts(ev) == ["You switch to your primary weapon."]
    assert_item_locations(w)


def test_dotwoweapon_refusal_is_reported():
    """C: a failed can_twoweapon() falls out of dotwoweapon with ECMD_OK
    (wield.c 868) -- the failed toggle is free and u.twoweap stays
    FALSE."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    ev = dotwoweapon(w, "player", SeqRng())
    assert you(hero).twoweap is False
    assert texts(ev) == ["Your left hand is empty."]


def test_setworn_clears_twoweap_silently():
    """C: worn.c 90-91 (setworn) and 158-159 (setnotworn) clear u.twoweap
    with NO message (the caller prints the explanation).  A destroyed
    alternate therefore ends two-weapon combat with no line of its own --
    but note that C's delobj only extracts and frees the object
    (invent.c 1429-1462); the destroy paths call setnotworn() first (e.g.
    trap.c 4507), which is the half the port folds into delobj."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    sword = _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    dagger = _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    you(hero).twoweap = True
    from core.invent import delobj

    delobj(w, dagger.id)
    assert you(hero).twoweap is False
    assert sword.owornmask == W_WEP  # the primary is untouched
    assert_item_locations(w)


def test_step_toggles_twoweap():
    """The turn costs are a PORT MODEL: C charges one for switching
    two-weapon combat ON only when `rnd(20) > ACURR(A_DEX)` (wield.c 866)
    and never for switching it OFF (wield.c 853-858)."""
    w = make_world()
    hero = _hero_with_skills()
    w.actors["player"] = hero
    _add(w, hero, _item(ObjType.SHORT_SWORD, owornmask=W_WEP))
    _add(w, hero, _item(ObjType.DAGGER, owornmask=W_SWAPWEP))
    turn0 = w.turn
    ev = step(w, TwoWeaponCommand(), SeqRng())
    assert you(hero).twoweap is True
    assert w.turn == turn0 + 1
    assert texts(ev) == ["You begin two-weapon combat."]
    ev = step(w, TwoWeaponCommand(), SeqRng())
    assert you(hero).twoweap is False
    assert w.turn == turn0 + 2


def test_twoweap_ok_table():
    """C: TWOWEAPOK(obj) = WEAPON_CLASS ? !(is_launcher || is_ammo ||
    is_missile) : is_weptool (wield.c 75-78), with is_launcher being
    P_BOW..P_CROSSBOW, is_ammo -P_CROSSBOW..-P_BOW and is_missile
    -P_BOOMERANG..-P_DART (obj.h 235-248).  A two-handed sword IS
    TWOWEAPOK -- can_twoweapon rejects it later by bimanual()."""
    assert twoweap_ok(_item(ObjType.SHORT_SWORD)) is True
    assert twoweap_ok(_item(ObjType.DAGGER)) is True
    assert twoweap_ok(_item(ObjType.TWO_HANDED_SWORD)) is True
    # launcher / ammo / missile: not two-weaponable
    assert twoweap_ok(_item(ObjType.BOW)) is False
    assert twoweap_ok(_item(ObjType.ARROW)) is False
    assert twoweap_ok(_item(ObjType.DART)) is False
