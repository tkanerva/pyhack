"""Scroll system: read_scroll() applies the scroll's effect and
returns events (C: doread() + seffects(), src/read.c).

Ported onto the committed systems; the six implemented effects and
their C provenance:

- SCR_BLANK_PAPER     seffect_blank_paper: "blank" feedback; the
                      scroll is NOT used up (C: doread skips useup)
- SCR_ENCHANT_WEAPON  seffect_enchant_weapon (src/read.c) + chwepon
                      (src/wield.c): the +1 / blessed-rnd / spe>=9
                      amount, the soft +/-5 evaporate limit, the glow
                      line, the positive-enchant uncurse, the
                      high-spe vibration clue, and the alter_cost
                      (EF_PAY) reprice of a billed item (4c)
- SCR_ENCHANT_ARMOR   seffect_enchant_armor (src/read.c) + some_armor
                      (src/do_wear.c): the cloak/suit/shirt ->
                      helmet/gloves/boots/shield 1/4-swap pick, the
                      elven vibration/evaporate warning, the (4-s)/2
                      base power + elven/nonmagical/blessed bonuses,
                      the BUC transfer, the cap, and the alter_cost
                      (EF_PAY) reprice of a billed item (4c)
- SCR_DESTROY_ARMOR   seffect_destroy_armor (src/read.c 1325-1397,
                      the unconfused subset) + some_armor /
                      disintegrate_cursed_armor (read.c 1294-1322) on
                      worn.disintegrate_arm / worn.destroy_arm: the
                      cursed-on-cursed vibration + spe loss + the
                      make_stunned stun, the blessed choice collapse
                      (decision 5: the getobj pick becomes the plain
                      first-piece disintegration), the blessed
                      cursed-armor hunt, and the destroy_arm / "Your
                      skin itches." fallback
- SCR_REMOVE_CURSE    seffect_remove_curse (src/read.c 1490-1606,
                      ALL branches): the four You_feel feel lines
                      (the confused / hallucinating arms included);
                      a cursed scroll only disintegrates; the walk
                      gates on ``sblessed || wornmask || LOADSTONE``
                      (coins skipped, the scroll hides itself only
                      when quan == 1); the CONFUSED reader runs C's
                      ``blessorcurse(obj, 2)`` lottery (an already-
                      BUC item returns draw-free) and clears
                      ``bknown`` UNCONDITIONALLY; the unconfused
                      reader uncurses every cursed item -- silently,
                      as C's uncurse() does
- SCR_CONFUSE_MONSTER seffect_confuse_monster (src/read.c 1400-1452):
                      the non-human / cursed direct confusion, the
                      already-confused arms (the purple-glow refresh or
                      the blessed cure), and the umconf hit-charge arm
- SCR_SCARE_MONSTER   seffect_scare_monster (src/read.c 1455-1487):
                      the per-visible-monster wake-and-flee / scare
                      walk, the pet-excluded laugh counter, and the two
                      You_hear tails (the port's MessageEvents -- no
                      sound-effect system)
- SCR_TELEPORTATION   seffect_teleportation -> scrolltele (src/
                      teleport.c), on the walkable floor-tile set
                      (rules.teleport_to_floor -- the same dungeon
                      tile check the demo's trap / monster placement
                      uses)
- SCR_LIGHT           seffect_light (src/read.c 1742-1786) + litroom
                      (read.c 2492-2636): the not-confused arm
                      lights the room (Tile.lit radius 9 blessed /
                      5 plain + the "A lit field surrounds you!" /
                      "You are surrounded by darkness!" lines and the
                      vision recalc; lightdamage's gremlin arm is a
                      named no-op -- no polymorph state), and the
                      CONFUSED reader summons PM_YELLOW_LIGHT (plain /
                      blessed) or PM_BLACK_LIGHT (cursed) around the
                      hero -- the G_GONE species sparkle arm first.
                      The port has no Item.lamplit, so litroom's
                      douse-lamps / bless-artifact-lights walks are
                      named skips; initedog (no tameness) and the
                      gremlins / rogue / Sunsword / Punished arms are
                      named skips too (the module docstring lists
                      them)

- SCR_CREATE_MONSTER seffect_create_monster (src/read.c 1609-1625):
                      the create_critters lottery -- the confused
                      reader calls it with PM_ACID_BLOB, the cursed
                      one merely gets a bigger crowd (1 + 12, plus a
                      lost rn2(73) lottery's rnd(4)), the count as C
                      computes it; the makemon module's create_critters
                      does the spawn walk at the hero's feet and its
                      known answer feeds nothing (no scroll-discovery
                      system, and the appearance layer is the makemon
                      module's named skip).

STUB: the remaining C seffect_* handlers -- taming,
genocide, gold / food detection, identify, magic mapping,
amnesia, fire, earth, punishment, charging, stinking cloud -- raise
NotImplementedError when read (the demo never carries them).  Each lands with the machinery it needs:
(the gold-detection scroll -- ``seffect_gold_detection`` ->
gold_detect, detect.c 335+ -- is NOT a one-liner despite PLAN-INVENT
phase E's note: C's marking is built on the map-object display
machinery -- clear_stale_map / map_object / strange_feeling -- which
the stub ``core.display`` does not have; it lands with that machinery,
like the other detect scrolls in PLAN-SEARCH),
monster generation (create / taming / genocide), the identification
system (identify / magic mapping), the level system (fire / earth /
light / teleport variants), the ball & chain (punishment), ...

Simplifications (documented, not bugs):

- no blind / confused / hallucinating reader variants beyond the ones
  the confuse-monster and remove-curse scrolls read themselves
  (blind / confused / hallucinating); C's `altfeedback` Invisible half
  is a named skip (no invisible state).  C's alternate-outcome
  branches (the confused destroy-armor erodeproof flip, the confused
  armor/weapon erodeproof flip, the cursed-teleport level teleport, ...)
  are dropped
- destroy armor: C's ``gk.known`` bookkeeping (doread's learnscroll /
  trycall split, read.c 636-642) and the blessed scroll's
  "This is a scroll of destroy armor!" disclosure (1374-1375) are
  named skips -- the port's scroll item carries no fine otyp and no
  scroll-discovery system exists, so the demo items are fully known;
  C's ``exercise(A_STR/CON, FALSE)`` on the failure arms is a named
  skip (no exercise system)
- the blessed teleport's controlled destination (C: getpos) collapses
  to the plain random teleport -- the console UI has no prompt
  machinery mid-step
- no conduct / livelog / discovery bookkeeping (makeknown / exercise /
  trycall); demo items are fully known
- enchant weapon: the worm-tooth <-> crysknife transformation, the
  cursed tin-opener weld branch and the artifact / magicbane clues are
  dropped (none of them is in the demo)
- enchant armor: the dragon-scales -> scale-mail merge is dropped (no
  dragon scales in the demo); the elven test is by table name (the
  ported Object row carries no OC_ELVEN flag; every C elven armor is
  named "elven ...")
- remove curse: C's saddle/steed case (1581-1597 -- no steed), the
  `Punished` / `unpunish` and the buried-ball tails (1599-1604 -- no
  ball & chain), the shop water repricing (1554-1555, 1565-1569, 1568
  -- no shop), the `learnscrolltyp` bookkeeping (1575-1576 -- no
  scroll-discovery system) and the uswapwep / uquiver auxiliary-slot
  special cases (1526-1548 -- the port has no quiver) are named skips;
  the wornmask stands in as C's `owornmask & ~(W_BALL | W_ART |
  W_ARTI)` positive mask (the demo's worn bits are the armor /
  accessory / weapon slots); the scroll hides itself from its own scan
  (C skips it when its quantity is 1)
- the `some_armor` / `chwepon` monster-facing C generality is kept
  (functions over `Monster`), so the mon.c port reuses them
- confuse monster: C's `u.umconf` hit-charge counter is ported as the
  field it is (the scroll writes it; the melee drain -- uhitm.c
  1911-1917 / nohandglow 6320-6337 -- lands with the combat wave), so
  the charge confuses nothing on its own in the port yet.  C's
  `hcolor(NH_RED / NH_PURPLE)` colour words are literals here (fixed
  colours, not object-dependent): "glow purple" / "red glow" / "red"

Draw-order discipline: every rng draw is an inline `_rn2()` / the
`rules.roll` rnd() site, in C order, so SeqRng tests audit the C
branches one for one.  No draw happens for a scroll that produces no
effect branch (plain +1 enchants, an unconfused remove curse, blank
paper) -- and the confused remove curse spends its dice through
`mkobj.blessorcurse`, one chance die per gated item plus a second die
only when the flip lands (C's order).
`_rn2()` is the C rn2() — the demo (random.Random) has no rn2, so the
helper falls back to a 0-based `randint`; generated levels and SeqRng call
rn2 directly.
"""

from __future__ import annotations

from typing import List, Optional

from . import mkobj
from .events import Event, MessageEvent, StatusEvent
from .hacklib import is_blind, is_confused, is_hallucinating
from .invent import useup
from .items import wielded_of
from .mondata import resists_sleep
from .monst_defs import G_GONE, S_HUMAN
from .objects import (
    ObjClass,
    ObjType,
    W_ARMC,
    W_ARM,
    W_ARMF,
    W_ARMG,
    W_ARMH,
    W_ARMOR,
    W_ACCESSORY,
    W_ARMS,
    W_ARMU,
    W_WEP,
    object_type,
)
from .rules import process_events, roll, teleport_to_floor
from .vision import can_see, do_clear_area, vision_recalc
from .types import (
    MM_NOMSG,
    Item,
    Monster,
    MmFlags,
    NO_MINVENT,
    ObjectType,
    ScrollType,
    World,
)
from . import worn

# C: objclass.h -- the enchantment clamp
SPE_LIM = 99


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1.

    SeqRng / Rng provide rn2 directly; the demo's random.Random does
    not, so the fallback is the 0-based duck-typed randint the port
    already uses everywhere (core.hunger / core.worn / core.mkobj)."""
    return rng.rn2(n) if hasattr(rng, "rn2") else rng.randint(0, n - 1)


def _find_scroll(world: World, monster_id: str, item_id: str) -> Optional[Item]:
    item = world.items.get(item_id)
    if item is None or item.otype != ObjectType.SCROLL or item.carrier != monster_id:
        return None
    return item


def _yname(mon: Monster, item: Item) -> str:
    """C Yname2 / Yobjnam2 phrasing: "Your X" for the hero (the Y
    form is capitalised -- the line is sentence-initial), "name's X"
    for a monster."""
    if mon.is_hero:
        return f"Your {item.name}"
    return f"{mon.name}'s {item.name}"


def _cap_spe(item: Item) -> None:
    """C: cap_spe (src/read.c) -- enchantment clamped to +/-SPE_LIM."""
    if abs(item.spe) > SPE_LIM:
        item.spe = SPE_LIM if item.spe > 0 else -SPE_LIM


def _is_elven(item: Item) -> bool:
    """C: is_elven_armor / is_elven_weapon (obj.h: the OC_ELVEN bit).
    The ported Object row carries no OC_ELVEN flag, and every elven
    armor / weapon of the C table is named "elven ..."; the name test
    over the table row is the exact stand-in for the demo subset."""
    row = object_type(item.otyp)
    return row is not None and row.name.startswith("elven")


def some_armor(world: World, mon: Monster, rng) -> Optional[Item]:
    """C: some_armor (src/do_wear.c) -- the armor an enchant-armor
    scroll targets: the cloak, else the suit, else the shirt; a worn
    helmet, gloves, boots or shield then takes over 1/4 of the time,
    in that order (each C `!rn2(4)` is a 1/4 draw).  None when the
    actor wears no armor at all.

    Draw note: a slot only draws when an earlier slot was already
    selected (C `!otmph` short-circuits) -- the draw order is the
    C order, auditable with SeqRng.
    """
    otmph = (
        worn.which_armor(world, mon, W_ARMC)
        or worn.which_armor(world, mon, W_ARM)
        or worn.which_armor(world, mon, W_ARMU)
    )
    for mask in (W_ARMH, W_ARMG, W_ARMF, W_ARMS):
        otmp = worn.which_armor(world, mon, mask)
        if otmp and (otmph is None or _rn2(rng, 4) == 0):
            # C: !rn2(4) -- 1/4 chance the new slot takes over
            otmph = otmp
    return otmph


def _destroy_wielded(world: World, mon: Monster, weapon: Item) -> None:
    """C: useupall(uwep) -- the weapon disappears; the W_WEP slot
    empties with it: useup -> useupall -> delobj runs setnotworn over
    the worn mask (PLAN-DROP phase C: the old Monster.wielded field
    and its hand-written clear are gone -- the bit is the slot)."""
    useup(world, mon.id, weapon)


# ------------------------------------------------------------
# The seffect_* handlers (C: the seffects() switch, src/read.c)
# ------------------------------------------------------------


def _seffect_blank_paper(world: World, actor: Monster) -> List[Event]:
    """C: seffect_blank_paper: "This scroll seems to be blank."  The
    scroll is NOT consumed (C: doread skips useup for
    SCR_BLANK_PAPER) -- the caller handles that split."""
    return [MessageEvent("This scroll seems to be blank.")]


def _seffect_enchant_weapon(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_enchant_weapon (src/read.c) + chwepon (src/wield.c).

    The amount `s` of enchantment (C's formula, verbatim): -1 for a
    cursed scroll; with a weapon, 0-or-1 (`rn2(spe) == 0`) once the
    weapon is at spe >= 9, `rnd(3 - spe/3)` for a blessed scroll
    (C's truncating division), and the flat 1 otherwise.  chwepon
    applies it: the soft +5/-5 limit can evaporate the weapon (2/3 of
    the time when the sign pushes past it), the glow line, spe += s
    (the cap is the caller's _cap_spe), a positive enchantment
    uncurses, and the high-spe vibration clue.
    """
    weapon = wielded_of(world, mon.id)
    if weapon is None:
        # C: chwepon -> strange_feeling("Your hands twitch." /
        # "itch.") + useup -- the verb follows s's sign: a non-cursed
        # scroll gives amount 1 (twitch), a cursed one -1 (itch)
        return [
            MessageEvent("Your hands itch." if scroll.cursed else "Your hands twitch.")
        ]

    if scroll.cursed:
        s = -1
    elif weapon.spe >= 9:
        # C: (rn2(uwep->spe) == 0) -- usually 0, maybe 1
        s = 1 if _rn2(rng, weapon.spe) == 0 else 0
    elif scroll.blessed:
        # C: rnd(3 - uwep->spe / 3); int() truncates toward zero, as
        # C's integer division does
        s = roll(rng, 3 - int(weapon.spe / 3))
    else:
        s = 1

    events = _chwepon(world, mon, weapon, s, rng)
    _cap_spe(weapon)
    return events


def _chwepon(world: World, mon: Monster, weapon: Item, s: int, rng) -> List[Event]:
    """C: chwepon (src/wield.c), the scroll subset (the no-weapon
    branch is handled by the caller, as in C's structure)."""
    # C: the soft limit -- a weapon pushed past +5 (or under -5) by
    # the sign of the enchantment evaporates, 2/3 of the time
    if ((weapon.spe > 5 and s >= 0) or (weapon.spe < -5 and s < 0)) and _rn2(
        rng, 3
    ) != 0:
        # C: rn2(3) != 0 -> useupall(uwep)
        name = _yname(mon, weapon)
        _destroy_wielded(world, mon, weapon)
        return [
            MessageEvent(f"{name} violently glows for a while " f"and then evaporates.")
        ]

    # C: the glow line (xtime: |s| == 1 -> "moment", else "while";
    # s == 0 -> "violently glow")
    xtime = "moment" if s * s == 1 else "while"
    verb = "violently glows" if s == 0 else "glows"
    name = _yname(mon, weapon)
    events: List[Event] = [MessageEvent(f"{name} {verb} for a {xtime}.")]

    weapon.spe += s
    if s > 0 and weapon.cursed:
        weapon.cursed = False  # C: chwepon uncurses on a positive enchant
    # C: alter_cost (wield.c) -- an enchanted item on a shop bill is
    # repriced (the EF_PAY half, core.shk); a no-op when not billed
    from .shk import alter_cost

    alter_cost(world, weapon, 0)

    # C: the elven / high-spe vibration clue (elven short-circuits the
    # draw, as C's is_elven_weapon test does)
    if weapon.spe > 5 and (_is_elven(weapon) or _rn2(rng, 7) == 0):
        # C: !rn2(7) -- 1/7 for the non-elven case
        events.append(MessageEvent(f"{name} suddenly vibrates " f"unexpectedly."))
    return events


def _seffect_enchant_armor(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_enchant_armor (src/read.c) + some_armor (src/
    do_wear.c), the non-confused subset."""
    armor = some_armor(world, mon, rng)
    if armor is None:
        # C: strange_feeling("Your skin glows then fades.") + useup
        return [MessageEvent("Your skin glows then fades.")]

    row = object_type(armor.otyp)
    elven = _is_elven(armor)
    sblessed, scursed = scroll.blessed, scroll.cursed

    # C: elven armor vibrates warningly when enchanted beyond a limit
    # (elven 5, else 3) -- checked against the raw spe, signed by the
    # scroll, and it evaporates when the roll says so (C: rn2(s) != 0)
    s = -armor.spe if scursed else armor.spe
    if s > (5 if elven else 3) and _rn2(rng, s) != 0:
        name = _yname(mon, armor)
        worn.setnotworn(mon, armor)  # C: remove_worn_item
        useup(world, mon.id, armor)  # C: useup(otmp)
        return [
            MessageEvent(f"{name} violently glows for a while, " f"then evaporates.")
        ]

    # C: the base power -- 2 for spe -1..+0, 1 for +1..+2, 0 for
    # +3..+4, ...; C's (4 - s) / 2 is a truncating division
    s = int((4 - s) / 2)
    # C: elven / nonmagical armor is easier to enchant; blessed
    # scrolls are more effective
    if elven:
        s += 1
    if not row.magic:
        s += 1
    if sblessed:
        s += 1
    if s <= 0:
        s = 0
        if armor.spe > 0 and _rn2(rng, armor.spe) == 0:
            # C: !rn2(otmp->spe) -- the rare +1 (draw only when spe > 0)
            s = 1
    else:
        s = roll(rng, s)
    if s > 11:
        s = 11  # C: "unlikely but possible: avoids an overflow later"
    if scursed:
        s = -s

    # C: the glow line, then the BUC transfer, then spe += s
    xtime = "moment" if s * s <= 1 else "while"
    verb = "violently glows" if s == 0 else "glows"
    name = _yname(mon, armor)
    events: List[Event] = [MessageEvent(f"{name} {verb} for a {xtime}.")]
    if scursed and not armor.cursed:
        armor.cursed = True  # C: curse(otmp)
    elif sblessed and not armor.blessed:
        armor.blessed = True  # C: bless(otmp)
    elif not scursed and armor.cursed:
        armor.cursed = False  # C: uncurse(otmp)
    armor.spe += s
    _cap_spe(armor)
    # C: alter_cost (read.c) -- an enchanted item on a shop bill is
    # repriced (the EF_PAY half, core.shk); a no-op when not billed
    from .shk import alter_cost

    alter_cost(world, armor, 0)

    # C: the trailing "suddenly vibrate unexpectedly." clue (elven
    # short-circuits the draw, as C does)
    if armor.spe > (5 if elven else 3) and (elven or _rn2(rng, 7) == 0):
        events.append(MessageEvent(f"{name} suddenly vibrates " f"unexpectedly."))
    return events


def _seffect_destroy_armor(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_destroy_armor (src/read.c 1325-1397), the unconfused
    subset (the confused erodeproof flip is the module's named
    simplification).

    The target piece is C's ``some_armor(&gy.youmonst)`` -- the SAME
    pick the enchant-armor scroll uses (the cloak, else the suit, else
    the shirt, with the 1/4 slot take-overs).

    Cursed scroll + cursed piece (1354-1362): the vibration line, the
    ``spe >= -6`` degradation (spe -1; adj_abon's ABON half is
    computed, its makeknown half is worn.adj_abon), and
    ``make_stunned((HStun & TIMEOUT) + rn1(10, 10))`` -- the port's
    stun is a turn counter, so the C's-timeout addend drops and the
    duration is the single ``rn1(10, 10)`` draw (10..19 turns).

    Cursed scroll with a piece that is NOT cursed (1363): C calls
    ``disintegrate_arm(otmp)`` -- the TARGETED shape (only otmp is a
    candidate); the port passes the same target.  Cursed scroll with
    no piece at all: C's ``disintegrate_arm(NULL)`` would destroy
    anything worn, but some_armor answered NULL precisely because
    nothing is worn -- the port's guard keeps it a no-op.

    Non-cursed scroll (1367-1396), in C's gate order: the blessed
    choice (``otmp && blessed && count_worn_armor() > 1``) is C's
    getobj prompt -- decision 5 collapse: the pick has no port
    widget, and every piece is destroyable in the no-artifact subset,
    so the walk collapses to the plain (untargeted) disintegration of
    C's first-piece order.  A blessed scroll WITHOUT the choice (one
    piece or fewer worn) runs C's cursed-armor hunt (1294-1322 -- a
    RANDOM cursed piece, ``armors[rn2(idx)]``, C's gather order
    suit, cloak, helm, shield, gloves, boots, shirt); failing that,
    and the non-blessed scroll, ``destroy_arm()`` -- whose 0 answer
    is C's ``strange_feeling(sobj, "Your skin itches.")`` + useup
    (the caller's useup handles the scroll; C's exercise arms are
    named skips).
    """
    otmp = some_armor(world, mon, rng)

    if scroll.cursed:
        if otmp is not None and otmp.cursed:
            # C: pline("%s.", Yobjnam2(otmp, "vibrate"))
            events: List[Event] = [MessageEvent(f"{_yname(mon, otmp)} vibrates.")]
            if otmp.spe >= -6:  # C: otmp->spe >= -6
                otmp.spe += -1
                # C: adj_abon(otmp, -1) -- ABON is computed, so this
                # is the makeknown half (a worn GoD / HoB learns)
                worn.adj_abon(otmp)
            # C: make_stunned((HStun & TIMEOUT) + rn1(10, 10), TRUE)
            # -- the port's stun is a turn counter; the duration is
            # C's rn1(10, 10) = rn2(10) + 10 (10..19), the C's-timeout
            # addend dropped.  The StatusEvent rides the choke point:
            # process_events routes it to rules.apply_stun, which
            # applies the counter AND prints C's make_stunned talk
            # line ("You stagger...").
            events.append(StatusEvent(mon.id, "stun", _rn2(rng, 10) + 10))
            return process_events(world, events, rng)
        # C: disintegrate_arm(otmp) -- the TARGETED shape (maybe_destroy_
        # armor's `!atmp || atmp == armor`); with no piece at all C's
        # NULL call finds nothing (some_armor answered NULL because
        # nothing is worn), so the port's guard is a no-op too.
        if otmp is None:
            return []
        return worn.disintegrate_arm(world, mon.id, rng, target=otmp)

    # C: the blessed choice gate (otmp && blessed && count > 1) is the
    # getobj prompt -- decision 5 collapse (see the docstring)
    if scroll.blessed and worn.count_worn_armor(mon) > 1:
        return worn.disintegrate_arm(world, mon.id, rng)

    if scroll.blessed:
        cursed_armors = _cursed_armors(world, mon)
        if cursed_armors:
            # C: disintegrate_cursed_armor (1294-1322) -- a RANDOM
            # cursed piece; C's armors[] gather order is
            # suit, cloak, helm, shield, gloves, boots, shirt.
            idx = _rn2(rng, len(cursed_armors))
            target = cursed_armors[idx]
            return worn.disintegrate_arm(world, mon.id, rng, target=target)

    # C: destroy_arm() -- the 0 answer is strange_feeling("Your skin
    # itches.") + useup (potion.c 1461-1476); the caller's useup
    # consumes the scroll either way.
    events = worn.destroy_arm(world, mon.id, rng)
    if not events:
        events.append(MessageEvent("Your skin itches."))
    return events


def _cursed_armors(world: World, mon: Monster) -> List[Item]:
    """C: disintegrate_cursed_armor's gather (src/read.c 1300-1314):
    the cursed pieces among the seven armor slots, in C's armors[]
    order -- suit, cloak, helm, shield, gloves, boots, shirt."""
    out: List[Item] = []
    for mask in (
        W_ARM,
        W_ARMC,
        W_ARMH,
        W_ARMS,
        W_ARMG,
        W_ARMF,
        W_ARMU,
    ):
        it = worn.which_armor(world, mon, mask)
        if it is not None and it.cursed:
            out.append(it)
    return out


def _seffect_confuse_monster(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_confuse_monster (src/read.c 1400-1452).

    C's gates, in order:

    - non-human species OR a cursed scroll (1409-1412): outright
      confusion -- C's ``You_feel("confused.")`` when not already
      confused, then ``make_confused(HConfusion + rnd(100), FALSE)``
      (the timeout ADDS; the port passes the absolute sum through
      rules.apply_confusion's max()).  C's talk is FALSE, so nothing
      else prints.
    - already confused (1413-1424): a NON-blessed scroll refreshes --
      "Your hands begin to glow purple." (the tingle arm for the
      blind) + another ``HConfusion + rnd(100)``; a BLESSED scroll
      CURES -- "A red glow surrounds your head." (the faint-buzz arm)
      + ``make_confused(0L, TRUE)``, whose talk half is C's "You feel
      less confused now." (rules.apply_confusion's clear arm).
    - not confused (1425-1450): NO confusion is applied at all -- the
      scroll loads C's ``u.umconf``, the melee hit-charge counter
      (insight.c 1633: "a counter rather than a timeout"): +3 for the
      scroll class, plus ``rnd(2)`` (non-blessed) or ``rn1(8, 2)``
      (blessed), floored to 1 once umconf >= 40.  The line is the red
      glow ladder (the umconf arms distinguish "begin to glow" /
      "intensifies" / "a" / "an even more").  The counter's drain
      (uhitm.c) is the combat wave's.

    The port's ``hands`` is C's ``makeplural(body_part(HAND))`` -- the
    hero always has two hands in the subset, so "hands" verbatim.
    ``altfeedback = Blind || Invisible``: the Invisible half is the
    module's named skip (no invisible state); the blind half is live.
    """
    sblessed, scursed = scroll.blessed, scroll.cursed
    confused = is_confused(mon)
    altfeedback = is_blind(mon)

    # C: gy.youmonst.data->mlet != S_HUMAN || scursed -- a non-human
    # (a monster reader, or a polymorphed hero) is confused outright;
    # so is ANY cursed scroll.  A flat-stat demo monster carries no
    # mdata, so it takes this arm too (C's data is never NULL).
    mlet = mon.mdata.mlet if mon.mdata is not None else None
    if mlet != S_HUMAN or scursed:
        events: List[Event] = []
        if not confused:
            # C: You_feel("confused.") -> "You feel confused."
            events.append(MessageEvent("You feel confused."))
        # C: make_confused(HConfusion + rnd(100), FALSE) -- the
        # timeout adds; rnd(100) == _rn2(rng, 100) + 1 (the house
        # draw discipline), and rules.apply_confusion's max() over the
        # absolute sum reproduces set_itimeout's overwrite
        events.append(
            StatusEvent(mon.id, "confusion", mon.confused + _rn2(rng, 100) + 1)
        )
        return process_events(world, events, rng)

    if confused:
        if not sblessed:
            # C: 1414-1418 -- the refresh: the glow line (tingle when
            # blind) + another rnd(100)
            events = [
                MessageEvent(
                    "Your hands tingle."
                    if altfeedback
                    else "Your hands begin to glow purple."
                )
            ]
            events.append(
                StatusEvent(mon.id, "confusion", mon.confused + _rn2(rng, 100) + 1)
            )
            return process_events(world, events, rng)
        # C: 1419-1424 -- the blessed cure: the head line +
        # make_confused(0L, TRUE); the talk line is apply_confusion's
        # clear arm ("You feel less confused now.")
        return process_events(
            world,
            [
                MessageEvent(
                    "A faint buzz surrounds your head."
                    if altfeedback
                    else "A red glow surrounds your head."
                ),
                StatusEvent(mon.id, "confusion", 0),
            ],
            rng,
        )

    # C: 1425-1450 -- the hit-charge arm: no confusion is applied; the
    # scroll loads u.umconf (the melee drain lands with the combat
    # wave).  C's incr starts at 3 for the SCROLL_CLASS -- the port
    # only calls this for scrolls, so the class term is the constant.
    if not sblessed:
        if altfeedback:
            msg = "Your hands tingle even more." if mon.umconf else "Your hands tingle."
        elif not mon.umconf:
            msg = "Your hands begin to glow red."
        else:
            msg = "The red glow of your hands intensifies."
        events = [MessageEvent(msg)]
        incr = 3 + _rn2(rng, 2) + 1  # C: 3 + rnd(2)
    else:
        if altfeedback:
            msg = (
                "Your hands tingle even more sharply."
                if mon.umconf
                else "Your hands tingle very sharply."
            )
        else:
            msg = (
                "Your hands glow an even more brilliant red."
                if mon.umconf
                else "Your hands glow a brilliant red."
            )
        events = [MessageEvent(msg)]
        incr = 3 + _rn2(rng, 8) + 2  # C: 3 + rn1(8, 2) = 3 + rn2(8) + 2
    # C: after a while, repeated uses become less effective
    if mon.umconf >= 40:
        incr = 1
    mon.umconf += incr
    return events


def _seffect_scare_monster(world: World, mon: Monster, scroll: Item) -> List[Event]:
    """C: seffect_scare_monster (src/read.c 1455-1487).

    The per-monster walk (C's fmon list -> the port's actor map; C's
    DEADMONSTER skip is the port's `alive` filter, the level filter is
    the port's flat-list discipline -- only THIS level's monsters
    answer the scroll):

    - a hero who CAN see the monster (C's `cansee(mx, my)`):
      - confused reader OR cursed scroll: the WAKE arm (1468-1470) --
        C clears mflee / mfrozen / msleeping and sets mcanmove.  The
        port has no mfrozen / mcanmove pair (a frozen monster is the
        `stuck` stand-in, kick.ghitm's precedent), so the wake clears
        mflee, sleeping and stuck; mcanmove = 1 has no field to write.
      - else the monster must not resist sleep (C's
        `resist(mtmp, sobj->oclass, 0, NOTELL)` -- the oclass is
        SCROLL_CLASS and C's resist() routes that class to the
        SLEEPRES bit, att.c 2040+): a sleeper resists and stays put;
        otherwise `monflee(mtmp, 0, FALSE, FALSE)` -- the port's
        monflee subset with C's fleetime 0: the UNTIMED flee (`!first
        || !mflee` is always true for first == FALSE, so the body runs;
        `!fleetime` zeroes mfleetim; fleemsg FALSE so NO "turns to
        flee" line prints), then mflee = 1.  C's ustuck release, the
        Vrock gas cloud and the mon_track_clear are named skips.
      - `!mtmp->mtame`: ct++ -- "pets don't laugh at you".  The port
        has no tameness (no mpar / pet field), so every visible
        monster counts (the named skip: with no pets in the tree the
        arms are indistinguishable).

    The tail (1477-1486): a SCARE scroll (C's `otyp == SCR_SCARE_
    MONSTER` -- the port's only caller) ALWAYS speaks, even with an
    empty room (ct == 0): the confused / cursed reader hears the sad
    wailing, the sane one the maniacal laughter, and the location word
    follows ct ("close by" with witnesses, "in the distance" without).
    C's Soundeffect pair is a named skip (no sound-effect system); the
    You_hear lines are the port's MessageEvents.

    The whole walk and tail are DRAW-FREE (no rng parameter -- C
    spends none); a bare test world sees everything once `step` has
    run `vision_recalc` (C's moveloop recalc runs before rhack too).
    """
    scursed = scroll.cursed
    confused = is_confused(mon)
    ct = 0
    for other in world.actors.values():
        if other.is_hero or not other.alive:
            continue  # C: DEADMONSTER; the hero is not on C's fmon list
        if other.lev != world.lev:
            continue  # C: fmon is the CURRENT level's monster list
        if not can_see(world, other.pos):
            continue  # C: cansee(mtmp->mx, mtmp->my)
        if confused or scursed:
            # C: mflee = mfrozen = msleeping = 0; mcanmove = 1
            other.mflee = 0
            other.mfleetim = 0
            other.sleeping = 0
            other.stuck = 0
        elif not _resists_scare(other):
            _monflee_untimed(other)
        # C: if (!mtmp->mtame) ct++ -- the port has no tameness (skip)
        ct += 1  # "pets don't laugh at you": no pets exist to exclude
    wail = confused or scursed
    events: List[Event] = [
        MessageEvent(
            f"You hear {'sad wailing' if wail else 'maniacal laughter'} "
            f"{'in the distance' if not ct else 'close by'}."
        )
    ]
    return events


def _resists_scare(mon: Monster) -> bool:
    """C: resist(mtmp, SCROLL_CLASS, 0, NOTELL) (att.c) -- the sleep
    resistance IS the scare resistance (the oclass routes to the
    SLEEPRES bit).  A flat-stat demo monster carries no mdata; C's
    data is never NULL, and the demo kinds all sleep-resist nothing,
    so the False default is C's answer for them."""
    if mon.mdata is None:
        return False
    return resists_sleep(mon.mdata)


def _monflee_untimed(mon: Monster) -> None:
    """C: monflee(mtmp, 0, FALSE, FALSE) (monmove.c 462-530), the
    scroll's fleetime-0 subset: `!first` makes the body run, `!fleetime`
    zeroes mfleetim (C: "don't lose untimed scare"), fleemsg FALSE
    prints NOTHING, mflee = 1.  C's u.ustuck release / Vrock gas cloud /
    mon_track_clear are named skips."""
    mon.mfleetim = 0
    mon.mflee = 1


def _seffect_remove_curse(world: World, mon: Monster, scroll: Item, rng) -> List[Event]:
    """C: seffect_remove_curse (src/read.c 1490-1606), ALL branches.

    The feel line (C's You_feel, pline.c 388-400 -- "You feel" + the
    arm): the sane reader "like someone is helping you.", the confused
    one "like you need some help.", the hallucinating one "in touch
    with the Universal Oneness." / "the power of the Force against
    you!" (the four-way gate 1500-1504; the port has no monster
    feel-line -- C's You_feel is you-only, so a monster reader would
    print the same you-line; the demo never reads one).

    A cursed scroll only disintegrates (1506-1508, the whole walk is
    the else); otherwise the inventory walk (C's nxto-preserving loop,
    1515-1579 -- the port's snapshot list is safe: blessorcurse / an
    uncurse move nothing between items):

    - COIN_CLASS items are skipped (1517-1519, "gold isn't subject to
      cursing and blessing");
    - the scroll hides itself from its own scan only when its quantity
      is 1 (1520-1523, the perm_invent discipline -- a stack stays on
      the list);
    - wornmask (C's `owornmask & ~(W_BALL | W_ART | W_ARTI)`, the
      demo's positive armor / accessory / weapon mask) gates the
      unconfused walk together with the scroll's own BUC: the item is
      eligible when ``sblessed || wornmask || LOADSTONE`` (1550-1553;
      C's in-use-leash arm a named skip -- no leash).  C's uswapwep /
      uquiver auxiliary-slot arms (1526-1548) are named skips (no
      quiver); C's gate is C's answer for the demo's items.

    The arms (1557-1577):

    - the CONFUSED reader: `blessorcurse(obj, 2)` (mkobj.c 1856-1869 --
      an already-BUC item returns BEFORE either die, draw-free; else
      one 1-in-2 chance die and, when it lands, a second 1-in-2 die --
      0 curses, 1 blesses), then ``obj->bknown = 0`` UNCONDITIONALLY
      (1559-1561 -- even when the lottery did nothing); the shop water
      repricing a named skip (no shop);
    - the unconfused reader: `uncurse(obj)` -- silently (mkobj.c
      1837-1852) -- for a cursed item; the `learnscrolltyp` bookkeeping
      (1575-1576) a named skip (no scroll discovery).

    The saddle/steed arm (1580-1597), the `Punished` / `unpunish` and
    the buried-ball tails (1599-1604) and `update_inventory` (1605) are
    named skips (no steed, no ball & chain, no display system).
    """
    confused = is_confused(mon)
    if is_hallucinating(mon):
        feel = (
            "the power of the Force against you!"
            if confused
            else "in touch with the Universal Oneness."
        )
    else:
        feel = (
            "like you need some help." if confused else "like someone is helping you."
        )
    events: List[Event] = [MessageEvent(f"You feel {feel}")]
    if scroll.cursed:
        events.append(MessageEvent("The scroll disintegrates."))
        return events
    sblessed = scroll.blessed
    for item in mon.inventory:
        # C 1517-1519: gold is not subject to cursing and blessing
        if item.oclass == int(ObjClass.COIN):
            continue
        # C 1520-1523: hide this scroll from itself so a known blessed
        # scroll does not lose its bknown when confused -- but only a
        # stack of one
        if item is scroll and item.quan == 1:
            continue
        # C 1524: wornmask = owornmask & ~(W_BALL | W_ART | W_ARTI) --
        # the demo's worn bits are the armor / accessory / weapon slots
        wornmask = item.owornmask & (W_ARMOR | W_ACCESSORY | W_WEP)
        # C 1550-1553: sblessed || wornmask || LOADSTONE (the in-use
        # leash arm a named skip -- no leash)
        is_loadstone = item.otyp == int(ObjType.LOADSTONE)
        if not (sblessed or wornmask or is_loadstone):
            continue
        if confused:
            # C 1557-1566: the lottery + the unconditional bknown clear
            mkobj.blessorcurse(rng, item, 2)
            item.bknown = False
        elif item.cursed:
            # C 1567-1570: uncurse(), silent; the learnscrolltyp half
            # (1575-1576) a named skip
            mkobj.uncurse(item)
    return events


def _seffect_light(world: World, mon: Monster, scroll: Item, rng) -> List[Event]:
    """C: seffect_light (src/read.c 1742-1786).

    Not confused (1749-1756): ``litroom(!scursed, sobj)`` lights or
    darkens the room, then a NON-cursed scroll calls
    ``lightdamage(sobj, TRUE, 5)`` -- which bites ONLY a gremlin-form
    hero (zap.c 3038-3070); the port has no polymorph state, so the
    call is the named no-op (C's ``gk.known = TRUE`` on its answer is
    bookkeeping, also skipped).

    Confused (1757-1784): the light- summon lottery.  A cursed scroll
    calls in PM_BLACK_LIGHT, any other the PM_YELLOW_LIGHT; when that
    species is G_GONE (genocide -- C's ``svm.mvitals[pm].mvflags &
    G_GONE``) the lights merely sparkle.  Otherwise C makes
    ``rn1(2, 3) + sblessed * 2`` lights AT the hero's square
    (``MM_EDOG | NO_MINVENT | MM_NOMSG``) and, when the hero can spot
    any of them, says "Lights appear all around you!".  The
    per-light ``initedog`` (no tameness -- a named skip; C's own
    comment says the point is tame lights that will not explode, and
    the port has no explosion either), ``msleeping = 0`` (the port's
    lights are born awake), and ``newsym`` (the display refresh; the
    renderer redraws every frame) are named skips.  ``mcan = TRUE``
    IS applied -- C's cancelled-lights state, and the field exists.

    Draw order (C's, auditable with SeqRng): the ``rn1(2, 3)`` count
    first, then per makemon -- the gender roll (``rn2(2)`` for the
    neuter light rows), then ``newmonhp``'s ``d(1, 8)``.  The walk is
    otherwise draw-free; C's ``makemon`` NULL answer (no legal square)
    just skips that light.
    """
    events: List[Event] = []
    if not is_confused(mon):
        events += litroom(world, mon, on=not scroll.cursed, scroll=scroll)
        # C: lightdamage(sobj, TRUE, 5) -- the gremlin-form arm only
        # (zap.c 3049); no polymorph state in the port, so it is a
        # no-op and its gk.known half with it.
        return events

    from .makemon import makemon
    from .monst import MONS, PM_BLACK_LIGHT, PM_YELLOW_LIGHT

    pm = PM_BLACK_LIGHT if scroll.cursed else PM_YELLOW_LIGHT
    # C: svm.mvitals[pm].mvflags & G_GONE -- a genocided species
    # cannot be summoned
    if world.mon_state.mvitals[pm].mvflags & G_GONE:
        return [MessageEvent("Tiny lights sparkle in the air momentarily.")]
    numlights = _rn2(rng, 2) + 3 + (2 if scroll.blessed else 0)  # rn1(2, 3)
    sawlights = False
    for _ in range(numlights):
        ptr = MONS[pm]
        assert ptr is not None  # the light rows are in the table
        light = makemon(world, rng, ptr, mon.pos, MmFlags.EDOG | NO_MINVENT | MM_NOMSG)
        if light is None:
            continue  # C: the makemon NULL -- no legal square
        light.mcan = True
        if _mon_visible(world, light):
            sawlights = True  # C: canspotmon(mon) -- see the note below
    if sawlights:
        events.append(MessageEvent("Lights appear all around you!"))
    return events


def _mon_visible(world: World, mon: Monster) -> bool:
    """C: canspotmon -- the port's stand-in is ``display.mon_visible``
    ("the hero can see the square"), imported lazily the way
    detect.findit's does (the display layer reads the vision matrix;
    scrolls must not import it at module scope -- the one-way import
    rules)."""
    from .display import mon_visible

    return mon_visible(world, mon)


def litroom(
    world: World, mon: Monster, on: bool, scroll: Optional[Item] = None
) -> List[Event]:
    """C: litroom (src/read.c 2492-2636), the scroll subset.

    ``on`` lights the room, False (the cursed scroll) darkens it.  The
    radius is 9 for a BLESSED scroll, 5 otherwise (C's
    ``do_clear_area(u.ux, u.uy, blessed_effect ? 9 : 5, set_lit, ...)``
    -- both radii exist in the port's vision).  The message lines:

    - darkening (2504-2542): C's carried-lamp dousing walk is a named
      skip (the port's Item has no ``lamplit`` field, so ``still_lit``
      is always 0 and the "The ambient light seems dimmer." arm is
      unreachable); the ``u.uswallow`` "darker in here" arm is skipped
      (no engulfment state); the sighted answer is "You are
      surrounded by darkness!".
    - lighting (2543-2567): the blessed artifact-light walk a named
      skip (no Sunsword / gold scales); the uswallow arms skipped;
      the sighted line is "A lit field surrounds you!" (the ``no_op``
      "briefly " arm is unreachable -- no underwater / water level).

    The C after that: the ``Punished`` ball-and-chain arms (2578,
    2616-2617 -- no ball & chain), the rogue-level whole-room loop and
    the Sunsword spot-light arm (2581-2600 -- no rogue level, no
    artifacts) are named skips, so the port always takes the
    ``do_clear_area`` branch.  C's ``vision_recalc(2)`` (2613) is the
    port's ``vision_recalc`` -- the port's vision treats everything
    lit (the no-light-sources STUB), so the visible effect here is
    the message lines plus the ``Tile.lit`` bookkeeping ``set_lit``
    does.  C's ``gv.vision_full_recalc`` flag and the ``gremlins``
    list walk (2620-2634 -- the light-damages-gremlins tail that
    pairs with lightdamage) are named skips: no gremlin list exists.
    """
    blessed_effect = scroll is not None and scroll.blessed
    events: List[Event] = []
    if on:
        # C 2564-2567: the sighted "A lit field surrounds you!" line
        # (the swallowed arms above it are named skips; the no_op
        # "briefly " arm is unreachable -- no underwater / water level)
        if not is_blind(mon):
            events.append(MessageEvent("A lit field surrounds you!"))
    else:
        # C 2530-2542: still_lit is always 0 (no lamplit walk) and
        # there is no uswallow state, so the sighted answer is the
        # plain darkness line
        if not is_blind(mon):
            events.append(MessageEvent("You are surrounded by darkness!"))
    # C 2602-2603: do_clear_area(radius 9 blessed / 5 plain) with
    # set_lit -- the port's set_lit writes Tile.lit (+ waslit through
    # the newsym bookkeeping) for every square in the area
    _clear_lit(world, mon, 9 if blessed_effect else 5, on)
    # C 2612-2613: the sighted vision recalculation (the port's
    # vision_recalc is the control-0 path; the control-2 redraw half
    # is the renderer's docrt)
    if not is_blind(mon):
        vision_recalc(world)
    return events


def _clear_lit(world: World, mon: Monster, radius: int, on: bool) -> None:
    """C's ``do_clear_area(..., set_lit, on ? &is_lit : 0)``: mark
    ``Tile.lit`` for on, clear it for off, over the hero's clear-line-
    of-sight area.  (C's set_lit also updates the waslit / vision
    bookkeeping per square; the port's vision treats everything lit --
    the no-light-sources STUB -- so the lit flag is the state.)"""

    def set_lit(x: int, y: int, arg: object) -> None:
        world.map.tiles[y][x].lit = bool(arg)

    do_clear_area(world, mon.pos, radius, set_lit, on)


def _seffect_create_monster(
    world: World, mon: Monster, scroll: Item, rng
) -> List[Event]:
    """C: seffect_create_monster (src/read.c 1609-1625).

    The count: ``1 + ((confused || scursed) ? 12 : 0) + ((sblessed ||
    rn2(73)) ? 0 : rnd(4))``.  The ``rn2(73)`` lottery is evaluated
    ONLY on the plain scroll (a blessed one short-circuits and adds
    nothing); a losing roll adds ``rnd(4)`` (1..4).  The confused
    reader calls create_critters with ``&mons[PM_ACID_BLOB]`` --
    the acid blobs are the only thing it can create; the cursed
    reader merely gets a bigger crowd of random monsters.

    The effect prints NOTHING and applies no status of its own: the
    monsters simply appear (C's "a monster appears" layer is the
    makemon module's named skip -- MM_NOMSG is effectively always on),
    and C's ``gk.known = TRUE`` is scroll-discovery bookkeeping the
    port has no system for (a named skip).  ``create_critters`` does
    the spawn walk and answers whether the hero SAW any of them."""
    from .makemon import create_critters
    from .monst import MONS, PM_ACID_BLOB

    confused = is_confused(mon)
    cnt = 1 + (12 if (confused or scroll.cursed) else 0)
    if not (scroll.blessed or _rn2(rng, 73) == 0):
        cnt += roll(rng, 4)  # C: rnd(4)
    ptr = None
    if confused:
        ptr = MONS[PM_ACID_BLOB]
        assert ptr is not None  # the acid blob row is in the table
    create_critters(world, rng, cnt, ptr, False)
    # C: if (create_critters(...)) gk.known = TRUE; -- no scroll-
    # discovery system, so the flag has no port destination
    return []


def _seffect_teleportation(world: World, mon: Monster, rng) -> List[Event]:
    """C: seffect_teleportation (src/read.c) -> scrolltele (src/
    teleport.c).  The demo is single-level: the cursed / confused
    "level teleport" and the blessed scroll's controlled (getpos)
    destination both collapse to the plain random teleport on the
    walkable floor-tile set (rules.teleport_to_floor -- the same
    dungeon tile check the demo's trap / monster placement uses)."""
    return teleport_to_floor(world, mon.id, rng)


# ------------------------------------------------------------
# The command entry point (C: doread)
# ------------------------------------------------------------


def read_scroll(world: World, monster_id: str, item_id: str, rng) -> List[Event]:
    """C: doread (src/read.c): read a scroll and apply its effect.

    The scroll is consumed except SCR_BLANK_PAPER (C: doread skips
    useup for it).  Returns the events (the "you read the scroll"
    line, the effect's message lines, and any status / teleport
    events the effect produces).
    """
    item = _find_scroll(world, monster_id, item_id)
    if item is None:
        return [MessageEvent("You don't have such a scroll.")]
    st = item.scroll_type
    if st is None:
        return [MessageEvent("You have nothing to read.")]

    actor = world.actors[monster_id]
    if st is ScrollType.BLANK_PAPER:
        # C: no "you read the scroll" line, no useup
        return _seffect_blank_paper(world, actor)

    # C: the "you read the scroll" line, suppressed (nodisappear) for
    # the effects that describe the scroll's fate -- a cursed remove
    # curse in the subset
    nodisappear = st is ScrollType.REMOVE_CURSE and item.cursed
    events: List[Event] = [
        MessageEvent(
            "You read the scroll."
            if nodisappear
            else "As you read the scroll, it disappears."
        )
    ]
    if st is ScrollType.ENCHANT_WEAPON:
        events += _seffect_enchant_weapon(world, actor, item, rng)
    elif st is ScrollType.ENCHANT_ARMOR:
        events += _seffect_enchant_armor(world, actor, item, rng)
    elif st is ScrollType.DESTROY_ARMOR:
        events += _seffect_destroy_armor(world, actor, item, rng)
    elif st is ScrollType.REMOVE_CURSE:
        events += _seffect_remove_curse(world, actor, item, rng)
    elif st is ScrollType.CONFUSE_MONSTER:
        events += _seffect_confuse_monster(world, actor, item, rng)
    elif st is ScrollType.SCARE_MONSTER:
        events += _seffect_scare_monster(world, actor, item)
    elif st is ScrollType.TELEPORTATION:
        events += _seffect_teleportation(world, actor, rng)
    elif st is ScrollType.LIGHT:
        events += _seffect_light(world, actor, item, rng)
    elif st is ScrollType.CREATE_MONSTER:
        events += _seffect_create_monster(world, actor, item, rng)
    else:
        # STUB: the C seffect_<name> port (see the module docstring)
        raise NotImplementedError(
            f"the scroll of {st.name.lower().replace('_', ' ')} is not "
            f"ported yet (C: src/read.c seffects())"
        )
    useup(world, monster_id, item)  # C: useup(otmp)
    return events
