"""Weapon slots: the hands of the hero (port of src/wield.c,
PLAN-DROP.md wave 6c).

The wielded state is the C mechanism, not a field on the monster:
``Item.owornmask & W_WEP`` (prop.h) marks the primary weapon,
``W_SWAPWEP`` the alternate and ``W_QUIVER`` the readied ammunition,
and the slot occupant is found by the inventory scan
(``core.worn.which_armor``) -- one mechanism for hero and monsters,
exactly as PLAN-ARMOR.md decided for the armor slots.
``setuwep`` is the single writer of ``W_WEP`` (PLAN-DROP.md decision 2
and trap 4: five callers -- dropz, uwepgone, the useup path, the
enchant-weapon scroll, the command -- one writer); the old
``Monster.wielded`` id field is deleted, which makes a dangling
wielded weapon unrepresentable (a consumed / dropped / merged item
empties the slot by construction).

Included (C spans in the function docstrings; the full function map
is PLAN-DROP.md §1.2):

- the writers: ``setuwep`` (wield.c 99-135), ``setuqwep`` (280-287),
  ``setuswapwep`` (289-294);
- the emptyers: ``uwepgone`` / ``uswapwepgone`` / ``uqwepgone``
  (877-908), ``untwoweapon`` (910-919), ``set_twoweap`` (838-846);
- the welding: ``welded`` (1055-1063), ``weldmsg`` (1065-1079), the
  ``will_weld`` macro (68-69);
- the commands: ``dowield`` (359-462), ``doswapweapon`` (465-506),
  ``doquiver_core`` (516-684), ``dotwoweapon`` (849-869);
- the shared paths: ``ready_weapon`` (168-278), ``ready_ok`` (298-332),
  ``wield_ok`` (335-348 + the worn check 448-451), ``can_twoweapon``
  (765-809), ``twoweap_ok`` (the TWOWEAPOK macro, 75-78),
  ``empty_handed`` (157-166), ``drop_uswapwep`` (813-836).

Deliberate divergences (PLAN-DROP.md §5 + the phase notes):

- Wielding is one turn and instantaneous (decision 8): C's
  ``afternmv`` / ``nomul`` bookkeeping of ready_weapon is not
  modelled, and ``dotwoweapon``'s dexterity turn-saver roll (C
  ``rnd(20) > ACURR(A_DEX)``) is dropped with it -- step() always
  advances the turn, the house rule.
- No ``wield_tool`` (§5.5): wielding a pick-axe / lamp / towel has
  tool semantics (apply.c) that do not exist; ``wield_ok`` refuses a
  non-weapon / non-weptool with a refusal instead of allowing C's
  "bashing".
- No ``cant_wield_corpse`` (137-153): the corpse-wielding stoning is
  deferred with the corpse system; a corpse is simply not
  ``twoweap_ok`` and ``wield_ok`` does not single it out.
- No ``retouch_object`` (the cursed-tin-opener weld kludge of
  ready_weapon), no artifacts (the Ogresmasher / Sunsword /
  artifact-light halves of setuwep / ready_weapon), no ``gu.unweapon``
  (the "bare hands" botl flag), no ``flags.pushweapon`` (the
  auto-swap of the old weapon on a re-wield -- options.c), and no
  shop-keeper reaction to wielding a billed weapon (ready_weapon
  260-273; the shop answers through its own hooks).
- The getobj prompts collapse to the console's letter: the
  quiver-confirmation ``ynq`` of dowield (414-447) and doquiver_core
  (581-655) is answered "wield / ready the whole stack" (the C 'y'
  branch), and the split branches (395-407, 552-565) come with
  PLAN-INVENT G's selection (the console never builds a split child).
- ``can_twoweapon``'s first gate stands in for C's
  ``could_twoweap()`` race test with the skill: the hero may
  two-weapon only when ``Skill.P_TWO_WEAPON_COMBAT`` is not
  restricted (decision 10); the Upolyd / Glib / artifact / corpse
  halves are dead in the subset.
- ``ready_ok`` keeps C's SUGGEST / DOWNPLAY shape as a 1 / 0 rank --
  C never EXCLUDEs in it (the worn refusal is the caller's); the menu
  that consumes the rank is PLAN-INVENT G's ``select_many``.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import Event, MessageEvent
from . import invent
from .objects import (
    ObjClass,
    ObjType,
    W_ACCESSORY,
    W_ARMG,
    W_ARMS,
    W_ARMOR,
    W_QUIVER,
    W_SWAPWEP,
    W_WEP,
)
from .types import (
    Item,
    Monster,
    World,
    you,
)
from .weapon import (
    P_ISRESTRICTED,
    Skill,
    ammo_and_launcher,
    bimanual,
    is_ammo,
    is_launcher,
    is_missile,
    is_sword,
    is_weptool,
)
from .worn import is_shield, setworn, which_armor

# the C string constants (wield.c 81-82)
ARE_NO_LONGER_TWOWEAP = "You are no longer using two weapons at once."
CAN_NO_LONGER_TWOWEAP = "You can no longer wield two weapons at once."


def _yname(mon: Monster, item: Item, capital: bool = True) -> str:
    """C's Yname2 / Yobjnam2: "Your X" for the hero (capital for the
    sentence-initial Y form, lowercase for the yobjnam mid-sentence
    form), "name's X" for a monster (the core.scrolls._yname pattern)."""
    if mon.is_hero:
        return f"{'Your' if capital else 'your'} {item.name}"
    return f"{mon.name}'s {item.name}"


# ------------------------------------------------------------
# The slot writers (C: the setu* family -- one writer per slot)
# ------------------------------------------------------------


def setuwep(world: World, mon: Monster, item: Optional[Item]) -> None:
    """C: setuwep (src/wield.c 99-135): the single writer of the
    ``W_WEP`` slot.  ``setworn`` does the displacement (the old
    wielded weapon loses the bit, and two-weapon combat ends SILENTLY
    with it -- C's worn.c 90-91; the message, when one is due, is the
    caller's: ready_weapon / untwoweapon).  The artifact-lighting /
    ``gu.unweapon`` / Ogresmasher halves are dropped (divergences
    above).  Pass ``None`` to empty the hands."""
    if item is not None and item.owornmask & W_WEP:
        return  # C: `if (obj == uwep) return;`
    setworn(mon, item, W_WEP)


def setuqwep(world: World, mon: Monster, item: Optional[Item]) -> None:
    """C: setuqwep (src/wield.c 280-287): the writer of the
    ``W_QUIVER`` slot (the readied ammunition).  C notes that no extra
    handling is needed; pyhack's setworn is the whole job."""
    setworn(mon, item, W_QUIVER)


def setuswapwep(world: World, mon: Monster, item: Optional[Item]) -> None:
    """C: setuswapwep (src/wield.c 289-294): the writer of the
    ``W_SWAPWEP`` slot (the alternate weapon)."""
    setworn(mon, item, W_SWAPWEP)


def clear_slot_offpack(mon: Monster, item: Item) -> None:
    """The OUT-OF-PACK form of the weapon-slot clearing (C: dropz's
    ``setuwep(0)`` / ``setuswapwep(0)`` / ``setuqwep(0)``, wield.c
    809-814, which run after freeinv).  By then the item has left the
    pack, so setworn's inventory scan cannot find it; the bit is
    cleared on the item itself -- the same operation setworn performs
    on the displaced item (C: worn.c 92) -- with the silent
    two-weapon clear (worn.c 90-91).  This is the only direct mask
    write in the module besides setworn's own: the in-pack callers
    (core.drop.drop's pre-clear) go through the setu* writers.
    """
    for mask in (W_WEP, W_SWAPWEP, W_QUIVER):
        if item.owornmask & mask:
            if you(mon).twoweap and mask & (W_WEP | W_SWAPWEP):
                you(mon).twoweap = False  # C: set_twoweap(FALSE), silent
            item.owornmask &= ~mask


# ------------------------------------------------------------
# The emptyers (C: the *gone family + untwoweapon)
# ------------------------------------------------------------


def uwepgone(world: World, mon: Monster) -> None:
    """C: uwepgone (src/wield.c 877-890): the wielded item is gone
    (eaten / stolen / burned away / rotted away / bones) -- empty the
    slot.  A destroyed item already lost its bit through
    core.invent.delobj's setnotworn, so this is the guard C's callers
    use either way.  The lamp half (end_burn) is dropped (no lamp
    system)."""
    if which_armor(world, mon, W_WEP) is not None:
        setuwep(world, mon, None)


def uswapwepgone(world: World, mon: Monster) -> None:
    """C: uswapwepgone (src/wield.c 892-899): the alternate weapon is
    gone -- empty the slot (see uwepgone for the delobj note)."""
    if which_armor(world, mon, W_SWAPWEP) is not None:
        setuswapwep(world, mon, None)


def uqwepgone(world: World, mon: Monster) -> None:
    """C: uqwepgone (src/wield.c 901-908): the quivered ammunition is
    gone -- empty the slot."""
    if which_armor(world, mon, W_QUIVER) is not None:
        setuqwep(world, mon, None)


def set_twoweap(world: World, mon: Monster, on_off: bool) -> None:
    """C: set_twoweap (src/wield.c 838-846): the ``u.twoweap`` state
    setter (the botl flag half is dropped)."""
    you(mon).twoweap = on_off


def untwoweapon(world: World, mon: Monster) -> List[Event]:
    """C: untwoweapon (src/wield.c 910-919): end two-weapon combat
    WITH the message (the silent clear is setworn's, worn.c 90-91 /
    158-159)."""
    if you(mon).twoweap:
        set_twoweap(world, mon, False)
        return [MessageEvent(CAN_NO_LONGER_TWOWEAP)]
    return []


# ------------------------------------------------------------
# The welding (C: will_weld / welded / weldmsg)
# ------------------------------------------------------------


def _will_weld(item: Item) -> bool:
    """C: will_weld (src/wield.c 68-69): a cursed erodeable weapon
    welds to the hand on a wield.  The ``erodeable_wep`` macro's
    heavy-iron-ball / iron-chain / tin-opener rows are not in the
    ported table, so it reduces to the weapon class + the
    weapon-tools."""
    return item.cursed and (item.oclass == int(ObjClass.WEAPON) or is_weptool(item))


def welded(world: World, mon: Monster, item: Item) -> bool:
    """C: welded (src/wield.c 1055-1063): the WIELDED weapon is stuck
    to the hand -- C tests ``obj == uwep`` itself, and the
    ``set_bknown`` is dropped (no belief bookkeeping)."""
    if item is None or item is not which_armor(world, mon, W_WEP):
        return False
    return _will_weld(item)


def weldmsg(world: World, mon: Monster, item: Item) -> List[Event]:
    """C: weldmsg (src/wield.c 1065-1079): "Your X is welded to your
    hand!" -- plural hands for a two-handed weapon (C's
    bimanual(makeplural) half) and C's Yobjnam2 verb conjugation by
    ``quan`` ("is" / "are").  C's doname-suffix suppression (the
    savewornmask kludge) has no consumer: pyhack's message reads the
    bare name."""
    hand = "hands" if bimanual(item) else "hand"
    verb = "are" if item.quan > 1 else "is"
    return [MessageEvent(f"{_yname(mon, item)} {verb} welded to your {hand}!")]


# ------------------------------------------------------------
# The hands wording (C: empty_handed)
# ------------------------------------------------------------


def empty_handed(world: World, mon: Monster) -> str:
    """C: empty_handed (src/wield.c 157-166): the hands wording for
    "You are %s." -- gloves imply hands.  The polymorph half
    ("not wielding anything" for paws / no hands) is dead without
    polymorph."""
    if which_armor(world, mon, W_ARMG) is not None:
        return "empty handed"
    return "bare handed"


# ------------------------------------------------------------
# The gates (C: TWOWEAPOK / wield_ok / ready_ok /
# bimanual-shield / can_twoweapon)
# ------------------------------------------------------------


def twoweap_ok(item: Item) -> bool:
    """C: TWOWEAPOK (src/wield.c 75-78): a two-weapon candidate is a
    weapon that is no launcher / ammo / missile, or a weapon-tool."""
    if item.oclass == int(ObjClass.WEAPON):
        return not (is_launcher(item) or is_ammo(item) or is_missile(item))
    return is_weptool(item)


def bimanual_shield_conflict(world: World, mon: Monster, item) -> bool:
    """C's ``uarms && bimanual()`` test, one home for the two callers
    (PLAN-DROP.md phase C item 4):

    - ``item`` is a two-handed weapon and a shield is worn -- C
      ready_weapon (wield.c 186-190), "You cannot wield a two-handed
      ... while wearing a shield.";
    - ``item`` is a shield and the wielded weapon is two-handed -- C
      canwearobj (do_wear.c 2096-2098), "You cannot wear a shield
      while wielding a two-handed weapon".
    """
    if is_shield(item):
        wep = which_armor(world, mon, W_WEP)
        return wep is not None and bimanual(wep)
    return bimanual(item) and which_armor(world, mon, W_ARMS) is not None


def wield_ok(world: World, mon: Monster, item: Item) -> Optional[str]:
    """C: wield_ok (src/wield.c 335-348) + dowield's worn check
    (448-451): the refusal gate shared by the console and dowield --
    returns the refusal, or None when the item may be wielded.

    C's getobj-filter shape (SUGGEST / EXCLUDE / DOWNPLAY) collapses
    to refusals (the console picks by letter -- the menu is
    PLAN-INVENT G).  C's weptool allowance (wield_tool) is dropped
    with it (divergence above): a coin is C's EXCLUDE, a worn piece of
    gear is C's "You cannot wield that!", and everything that is not a
    weapon or a weapon-tool is refused.
    """
    if item.oclass == int(ObjClass.COIN):
        return "You can't wield that."
    if item.owornmask & (W_ARMOR | W_ACCESSORY):
        return "You cannot wield that!"
    if not (item.oclass == int(ObjClass.WEAPON) or is_weptool(item)):
        return "You can't wield that."
    return None


def ready_ok(world: World, mon: Monster, item: Optional[Item]) -> int:
    """C: ready_ok (src/wield.c 298-332): the quiver menu's ranker --
    1 for C's GETOBJ_SUGGEST, 0 for GETOBJ_DOWNPLAY.  C never
    EXCLUDEs here (the worn refusal is the caller's, doquiver_core);
    the menu that consumes the rank is PLAN-INVENT G's select_many, so
    today the console picks by letter and this is the C mapping kept
    in place (and testable) for it.  ``item`` None is C's hands entry
    ('-'), which empties the quiver."""
    quiver = which_armor(world, mon, W_QUIVER)
    if item is None:
        return 1 if quiver is not None else 0
    wep = which_armor(world, mon, W_WEP)
    swap = which_armor(world, mon, W_SWAPWEP)
    # C: downplay the wielded item (and the two-weapon alternate)
    # unless it is a stack worth splitting
    if item is wep or (item is swap and you(mon).twoweap):
        return 0 if item.quan == 1 else 1
    if is_ammo(item):
        # C: ammo is suggested only with its launcher readied
        if (wep is not None and ammo_and_launcher(item, wep)) or (
            swap is not None and ammo_and_launcher(item, swap)
        ):
            return 1
        return 0
    if is_launcher(item):
        return 0
    if item.oclass in (int(ObjClass.WEAPON), int(ObjClass.COIN)):
        return 1
    return 0


def can_twoweapon(world: World, mon: Monster, rng=None) -> List[Event]:
    """C: can_twoweapon (src/wield.c 765-809): may the hero two-weapon?
    Returns ``[]`` when yes, and the refusal -- plus the side effects,
    a cursed alternate weapon is DROPPED (C 802-805) -- when no.

    The gate order is C's; the first gate stands in for C's
    ``could_twoweap()`` race test with the skill the port gives the
    hero (decision 10): ``Skill.P_TWO_WEAPON_COMBAT`` must not be
    restricted.  The Upolyd / Glib / artifact / corpse halves are dead
    in the subset (divergence above).

    ``rng`` only matters on the cursed-alternate branch, where the off
    hand drops the weapon (``drop_uswapwep`` -> ``dropx`` ->
    ``place_object`` -> ``obj_no_longer_held``).
    """
    wep = which_armor(world, mon, W_WEP)
    swap = which_armor(world, mon, W_SWAPWEP)
    hero_skills = you(mon).skills
    if (
        hero_skills is None
        or hero_skills.skill[int(Skill.P_TWO_WEAPON_COMBAT)] == P_ISRESTRICTED
    ):
        return [MessageEvent("You aren't able to use two weapons at once.")]
    if wep is None or swap is None:
        # C: "your hands are empty" / "your left hand is empty" /
        # "your right hand is empty"
        if wep is None and swap is None:
            return [MessageEvent("Your hands are empty.")]
        which_hand = "left" if wep is not None else "right"
        return [MessageEvent(f"Your {which_hand} hand is empty.")]
    if not twoweap_ok(wep) or not twoweap_ok(swap):
        otmp = wep if not twoweap_ok(wep) else swap
        plural = otmp.quan > 1
        which = "primary" if otmp is wep else "secondary"
        verb = "aren't" if plural else "isn't a"
        suffix = "s" if plural else ""
        return [
            MessageEvent(f"{_yname(mon, otmp)} {verb} suitable {which} weapon{suffix}.")
        ]
    if bimanual(wep) or bimanual(swap):
        otmp = wep if bimanual(wep) else swap
        return [MessageEvent(f"{_yname(mon, otmp)} isn't one-handed.")]
    if which_armor(world, mon, W_ARMS) is not None:
        return [MessageEvent("You can't use two weapons while wearing a shield.")]
    if swap.cursed:
        # C: the Glib || uswapwep->cursed branch -- drop it
        return drop_uswapwep(world, mon, rng)
    return []


# ------------------------------------------------------------
# The shared unwield -> wield path (C: ready_weapon)
# ------------------------------------------------------------


def ready_weapon(
    world: World, mon: Monster, item: Optional[Item]
) -> Tuple[List[Event], bool]:
    """C: ready_weapon (src/wield.c 168-278): the shared unwield ->
    wield path (the "separated function so swapping works easily").
    ``item`` None is the hands entry: unwield, or refuse the redundant
    "already bare-handed" attempt.  Returns ``(events, changed)`` --
    ``changed`` is C's ``uwep != oldwep`` (doswapweapon's restore
    branch tests it).

    The one-turn subset (divergences above): the ``retouch_object`` /
    corpse / artifact halves are out, the prinv line becomes the
    house-style "You are now wielding the X." (the C "a +0 short
    sword (weapon in right hand)" comes with objnam phase C), and the
    twoweap-off line (C 231-237) follows the SILENT setworn clear:
    "are no longer" when the new weapon could still two-weapon, "can
    no longer" when it cannot.
    """
    old_wep = which_armor(world, mon, W_WEP)
    was_twoweap = you(mon).twoweap
    if item is None:
        if old_wep is not None:
            setuwep(world, mon, None)
            return [MessageEvent(f"You are {empty_handed(world, mon)}.")], True
        return [MessageEvent(f"You are already {empty_handed(world, mon)}.")], False
    # C: the two-handed / shield refusal (wield.c 186-190)
    if bimanual_shield_conflict(world, mon, item):
        word = (
            "sword"
            if is_sword(item)
            else "axe" if item.otyp == int(ObjType.BATTLE_AXE) else "weapon"
        )
        return (
            [
                MessageEvent(
                    f"You cannot wield a two-handed {word} while wearing " "a shield."
                )
            ],
            False,
        )
    events: List[Event] = []
    if _will_weld(item):
        # C: the weld line (196-209) -- the weapon IS wielded after it
        hand = "hands" if bimanual(item) else "hand"
        verb = "welds itself" if item.quan == 1 else "weld themselves"
        events.append(MessageEvent(f"The {item.name} {verb} to your {hand}!"))
    else:
        events.append(MessageEvent(f"You are now wielding the {item.name}."))
    setuwep(world, mon, item)
    if was_twoweap and not you(mon).twoweap:
        if twoweap_ok(item) and not bimanual(item):
            events.append(MessageEvent(ARE_NO_LONGER_TWOWEAP))
        else:
            events.append(MessageEvent(CAN_NO_LONGER_TWOWEAP))
    return events, True


# ------------------------------------------------------------
# The commands (C: dowield / doswapweapon / doquiver_core /
# dotwoweapon / drop_uswapwep)
# ------------------------------------------------------------


def dowield(world: World, mon_id: str, item_id: Optional[str], rng) -> List[Event]:
    """C: dowield (src/wield.c 359-462): the ``w`` command -- wield
    ``item_id`` (or None for the hands entry: unwield).

    The branch order is C's: already-wielded (381), the welded current
    weapon (387), the alternate-weapon delegation (412-413), the
    quivered weapon (414-447), the worn / coin / non-weapon refusals
    (wield_ok), then ready_weapon + untwoweapon (453-459).  The
    getobj split / unsplit branches (395-407) come with PLAN-INVENT G;
    the quiver-confirmation prompt (414-447) collapses to wielding the
    whole readied stack (divergence above); the cantwield race half
    (368) is dead (no polymorph); the pushweapon option (457) is
    unported (options.c).
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    item = world.items.get(item_id) if item_id is not None else None
    if item_id is not None and (item is None or item.carrier != mon_id):
        return [MessageEvent("You don't have that.")]
    wep = which_armor(world, mon, W_WEP)
    if item is not None and item is wep:
        return [MessageEvent("You are already wielding that!")]
    if wep is not None and welded(world, mon, wep):
        # C: the weldmsg refusal (387-388); the reset_remarm half is
        # dead (no interrupted don/doff occupation)
        return weldmsg(world, mon, wep)
    if item is not None:
        if item is which_armor(world, mon, W_SWAPWEP):
            return doswapweapon(world, mon_id, rng)
        if item is which_armor(world, mon, W_QUIVER):
            # C: the confirmation prompt is dropped -- the whole stack
            # is readied away (wield.c 447)
            setuqwep(world, mon, None)
        err = wield_ok(world, mon, item)
        if err is not None:
            return [MessageEvent(err)]
    events, _changed = ready_weapon(world, mon, item)
    events += untwoweapon(world, mon)  # C: 459 (a no-op once setworn cleared it)
    return events


def doswapweapon(world: World, mon_id: str, rng) -> List[Event]:
    """C: doswapweapon (src/wield.c 465-506): the ``x`` command --
    exchange the W_WEP and W_SWAPWEP slots.

    The flow is C's: the welded refusal, unready the alternate,
    ready_weapon the alternate into the main slot (its refusal leaves
    the main weapon where it was and restores the alternate), then the
    old main weapon becomes the new alternate (or "You have no
    secondary weapon readied."), and the two-weapon state is re-checked
    (502-503).  The cantwield race half (473) is dead.
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    wep = which_armor(world, mon, W_WEP)
    if wep is not None and welded(world, mon, wep):
        return weldmsg(world, mon, wep)
    swap = which_armor(world, mon, W_SWAPWEP)
    setuswapwep(world, mon, None)  # C: "Unwield your current secondary weapon"
    events, changed = ready_weapon(world, mon, swap)
    if not changed:
        # C: `if (uwep == oldwep)` -- the wield failed, restore
        setuswapwep(world, mon, swap)
    else:
        setuswapwep(world, mon, wep)
        if wep is not None:
            events.append(MessageEvent(invent.doname(mon, wep)))
        else:
            events.append(MessageEvent("You have no secondary weapon readied."))
    if you(mon).twoweap:
        # C: `if (u.twoweap && !can_twoweapon()) untwoweapon();`
        refusal = can_twoweapon(world, mon, rng)
        if refusal:
            events += refusal
            events += untwoweapon(world, mon)
    return events


def dowieldquiver(
    world: World, mon_id: str, item_id: Optional[str], rng
) -> List[Event]:
    """C: dowieldquiver (src/wield.c 509-513): the ``Q`` command --
    ``doquiver_core`` with the "ready" verb; the item comes from the
    console's letter (C's getobj prompt is the plan's select_many)."""
    return doquiver_core(world, mon_id, item_id, rng)


def doquiver_core(
    world: World, mon_id: str, item_id: Optional[str], rng
) -> List[Event]:
    """C: doquiver_core (src/wield.c 516-684), the "ready" verb:
    ready ``item_id`` for firing (``Q`` / the throw wave's ``f``
    refill).  ``item_id`` None is the hands entry: empty the quiver.

    The branch order is C's: empty (542-551), already readied (566-569),
    worn (570-572), the wielded weapon (573-615: unwield it first), the
    alternate weapon (616-655: unready it first), then setuqwep + the
    "You now have X in your quiver." line (657-668, C's prinv with the
    "(at the ready)" tail) and the was_uwep / twoweap-off messages
    (675-682).  The split / confirmation ``ynq`` prompts are dropped
    (divergence above): readying a stack takes the whole stack.
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    quiver = which_armor(world, mon, W_QUIVER)
    if item_id is None:
        if quiver is not None:
            setuqwep(world, mon, None)
            return [MessageEvent("You now have no ammunition readied.")]
        return [MessageEvent("You already have no ammunition readied!")]
    item = world.items.get(item_id)
    if item is None or item.carrier != mon_id:
        return [MessageEvent("You don't have that.")]
    if item is quiver:
        return [MessageEvent("That ammunition is already readied!")]
    if item.owornmask & (W_ARMOR | W_ACCESSORY):
        # C: `You("cannot %s that!", verb)` with verb "ready"
        return [MessageEvent("You cannot ready that!")]
    events: List[Event] = []
    wep = which_armor(world, mon, W_WEP)
    swap = which_armor(world, mon, W_SWAPWEP)
    was_twoweap = you(mon).twoweap
    was_uwep = False
    if item is wep:
        if welded(world, mon, wep):
            return weldmsg(world, mon, wep)
        # C: setuwep(0) + untwoweapon (613-614)
        setuwep(world, mon, None)
        events += untwoweapon(world, mon)
        was_uwep = True
    elif item is swap:
        # C: setuswapwep(0) + untwoweapon (653-654)
        setuswapwep(world, mon, None)
        events += untwoweapon(world, mon)
    setuqwep(world, mon, item)
    # C's prinv line, reduced: the article is hand-written for the
    # singular (PLAN-INVENT phase C's objnam will own it), the stack
    # count is the doname half WITHOUT the worn suffix -- C's prinv
    # says "(at the ready)" / "(in quiver)", not "(wielded)"; "You now
    # have 15 arrows in your quiver." (PLAN-DROP.md phase D pins the
    # stack form)
    if item.quan > 1:
        from .hacklib_inflection import makeplural

        name = f"{item.quan} {makeplural(item.name)}"
    else:
        name = f"the {item.name}"
    events.append(MessageEvent(f"You now have {name} in your quiver."))
    # C: the quiver is a convenience slot -- ordinarily no time; the
    # unwield / twoweap-off halves cost the turn (670-682).  pyhack's
    # step() always advances the turn (the house rule), so the split
    # is unobservable; the messages keep C's order.
    if was_uwep:
        events.append(MessageEvent(f"You are now {empty_handed(world, mon)}."))
    elif was_twoweap and not you(mon).twoweap:
        events.append(MessageEvent(ARE_NO_LONGER_TWOWEAP))
    return events


def dotwoweapon(world: World, mon_id: str, rng) -> List[Event]:
    """C: dotwoweapon (src/wield.c 849-869): the ``#twoweapon`` toggle
    (the console's ``X`` key -- no extended commands in the port).

    The off path is ECMD_OK in C and the on path's dexterity roll
    (``rnd(20) > ACURR(A_DEX)``) is C's turn-saver; pyhack's step()
    always advances the turn (the house rule), so the roll is dropped
    and every branch costs one.  A refusal (can_twoweapon) is a turn
    too -- the house rule for failed commands.
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    if you(mon).twoweap:
        set_twoweap(world, mon, False)
        return [MessageEvent("You switch to your primary weapon.")]
    refusal = can_twoweapon(world, mon, rng)
    if refusal:
        return refusal
    set_twoweap(world, mon, True)
    return [MessageEvent("You begin two-weapon combat.")]


def drop_uswapwep(world: World, mon: Monster, rng=None) -> List[Event]:
    """C: drop_uswapwep (src/wield.c 813-836): the cursed alternate
    weapon leaves the hand -- the message, then ``dropx`` (the drop
    wave's C function, called here as in C).  The Glib half (the
    non-cursed "slips from your left hand") is dead (no slippery
    fingers); the cursed half is live through can_twoweapon.  The
    hand is the LEFT one (C's comment: the alternate is one-handed
    by construction, hence the off hand).

    ``rng`` goes to ``dropx`` -> ``place_object``, whose
    ``obj_no_longer_held`` is the crysknife reversion (a cursed
    crysknife in the off hand comes off the hand, not out of a pack).
    """
    obj = which_armor(world, mon, W_SWAPWEP)
    if obj is None:
        return []
    if you(mon).twoweap:
        # C: "Your left hand spasms and drops your X!" (yobjnam, the
        # lowercase-its form)
        events: List[Event] = [
            MessageEvent(
                f"Your left hand spasms and drops {_yname(mon, obj, capital=False)}!"
            )
        ]
    else:
        # C: "Your X evades your grasp and drops from your left hand!"
        evade = "evades" if obj.quan == 1 else "evade"
        drop_verb = "drops" if obj.quan == 1 else "drop"
        events = [
            MessageEvent(
                f"{_yname(mon, obj)} {evade} your grasp and {drop_verb} "
                "from your left hand!"
            )
        ]
    from . import drop  # local import: drop imports this module

    events += drop.dropx(world, mon, obj, rng)
    return events
