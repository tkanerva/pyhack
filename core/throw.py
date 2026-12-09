"""The hero's throw: src/dothrow.c (PLAN-THROW.md phases B, C and D).

The `t` command: the item leaves the pack (a stack splits, one object
flies), the projectile walks the line (core.bhit, the shared walker of
phase A), it stops at a wall / a monster / the edge of its range, it
resolves a hit that is *not* melee (thitmonst's to-hit, the table's
wsdam damage), and it lands on the floor where it can be picked up
again.  The monster half (src/mthrowu.c) is phase G's core/mthrowu.py.

Function map (the C spans are dothrow.c's; the deferred functions name
their phase in PLAN-THROW.md §1.1):

- ``dothrow`` (351-376): ok_to_throw -> the item (C's getobj("throw",
  throw_ok): the console resolved it, ``item_id`` carries it) ->
  throw_obj with the command's direction;
- ``ok_to_throw`` (296-313): the notake / nohands refusals + the
  encumbrance check (NAMED SKIP, §5.14);
- ``throw_ok`` (316-348): the getobj filter, as a pure verdict
  (C's only EXCLUDE is the NULL item, so every carried item is a
  candidate; the ladder's suggest / downplay ranking is data until
  C's getobj menu lands, PLAN-INVENT G);
- ``throw_obj`` (86-293): the refusals in C's order, the multishot
  block (C 171-260: the skill / role / race / crossbow rules, the
  ``rnd(multishot)`` draw, the ``shotlimit`` clamp), the volley /
  count line (C 263-268) and the volley loop (C 271-284: one split
  per shot, the slot clear on the whole-object arm, freeinv,
  throwit, the projected-hp abort -- decision 13);
- ``_multishot`` (171-260): the volley-count block in C's order --
  the entry gate (``quan > 1`` and the launcher / weapon-class rule,
  the Confusion / Stunned term out), the skill ladder (the
  P_SKILL(weapon_type) switch), the weakmultishot dexterity rule
  (``ACURR(A_DEX) <= 6``), the crossbow-strength rule (C's human
  threshold 18), the ``rnd(multishot)`` draw, the ``quan`` and
  ``shotlimit`` clamps;
- ``multishot_class_bonus`` (38-83): the per-role volley bonus table
  (the port has no role selection yet -- the table is data, the
  hero's role reads None and the default arm answers);
- ``throwit`` (1510-1905): the dz == 0 flight -- the range from
  strength and weight, bhit, the monster hand-off, the landing
  (place_object + stackobj, the drop chain's shape);
- ``_throwit_dz``: phase B's MINIMAL dz != 0 landings (the missile
  lands on the thrower's own square with C's own line) until phase E's
  toss_up / hitfloor replace them;
- ``throwit_mon_hit`` (1482-1507): the walk-to-hit hand-off;
- ``thitmonst`` (2066-2362): the to-hit, the damage, the miss line --
  the weapon / ammo / HEAVY_IRON_BALL / BOULDER branches (the egg /
  pie / venom / potion arms are phase E/F's and take C's final else
  until then);
- ``tmiss`` (2006-2023): the miss line + the 1/3 wake (the volley
  ordinal rides ``mshot_xname``: "the 2nd arrow");
- ``omon_adj`` (1968-2003): the target's size / sleep / immobilized /
  object adjustments;
- ``throwit_return`` (1460-1466): folded into the returns (decision 4
  -- the value IS the exit);
- ``endmultishot`` (589-601): the "you stop throwing" early-cancel
  line, emitted by the volley loop's projected-hp abort;
- ``autoquiver`` (380-442): the `f` refill -- with an empty quiver,
  ready the best ammo / missile / throwable the pack holds (C's four
  candidates and its pick order; the dknown / artifact / sling /
  aklys arms are named skips); phase D;
- ``find_launcher`` (446-465): a launcher for ammo in the pack,
  avoiding cursed items (C's bknown arms reduce to the curse field);
  phase D.  Ported for the plan's record; C's only caller is
  dofire's fireassist re-queue (571), which the command queue would
  consume -- §3.14's "reports, does not re-queue";
- ``dofire`` (468-586): the `f` command -- the quiver, the
  autoquiver refill with its "You ready the X." feedback, the
  doquiver_core fallback behind the console's ``f<letter>``, and
  then throw_obj (582); the fireassist arms are out with the command
  queue (§3.14); phase D.

The two mutation channels (PLAN-THROW.md decision 5), exactly as
drop / pickup / uhitm use them: item movement (splitobj / freeinv /
place_object / stackobj) through core.invent + core.mkobj, the single
writers; hit-points out as DamageEvent intents, applied by
rules.process_events (step runs the dothrow events through it -- the
uhitm / mhitu producer pattern).  There is no hmon to call
(``core.uhitm`` has the C-port producer and ``hmon_hitmon`` only as a
raising stub), so thitmonst EMITS its DamageEvent / MessageEvent
intents and never touches hp.

The phase-0 needs this module stands on (PLAN-THROW.md §7, the
"landed" half):

- PLAN-INVENT A: ``invent.freeinv`` (the pack half), the ``Item.quan``
  / ``owt`` / ``invlet`` / ``carrier`` state;
- PLAN-INVENT B: ``invent.stackobj`` (the landing merge -- the second
  caller after core.drop.dropz);
- PLAN-MKOBJ A/B: ``mkobj.splitobj`` (one off the stack -- the child
  is free, the parent keeps its letter), ``mkobj.place_object`` (the
  floor writer);
- PLAN-DROP C: the weapon slots -- ``wield.setuwep`` / ``setuswapwep``
  / ``setuqwep`` (the only writers) + ``worn.which_armor`` +
  ``drop.canletgo`` (the throw gate, word "throw");
- phase A: ``bhit.bhit`` (the walker), ``BhitType.THROWN_WEAPON``;
- phase 0: ``weapon.throwing_weapon``, ``invent.mshot_xname``,
  ``hero.mdata = MONS[PM_HUMAN]`` (what dmgval reads), the ``owt``
  stamp (what the range reads);
- the tables: ``weapon.{is_ammo, is_weptool, is_launcher,
  ammo_and_launcher, matching_launcher, greatest_erosion, weapon_type,
  hitval, dmgval, weapon_hit_bonus, Skills, BOLT_LIM}`` (core.weapon),
  ``mondata.{notake, nohands, throws_rocks}``, ``hacklib.distmin``,
  ``rules.current_ability`` (the computed STR / DEX), ``is_pool``
  (core.types).

Deliberate divergences (the port's own; the C-level ones are
PLAN-THROW.md §5):

- **A single throw prints "You throw the X."**  C prints nothing for
  a one-shot throw (its "You shoot N X." / "You throw N X." line is
  the multishot / shotlimit feedback, gated on
  ``multishot > 1 || shotlimit > 0``, C 263-268); the port prints the
  drop family's cousin line so the turn is visible in the log.  The C
  line stands in for it exactly where C prints it (a volley, or a
  prefixed throw), with C's own verb ("shoot" for ammo with its
  launcher wielded) and its own singular/plural pick.
- **Every refusal spends a turn** (the house rule of PLAN-DROP
  decision 11 / the WieldCommand docstring): C's ECMD_OK / ECMD_TIME
  / ECMD_CANCEL split does not exist in step -- one command is one
  turn, the listing commands excepted.
- **The dz != 0 halves are minimal landings** until phase E (see
  _throwit_dz): the item lands on the thrower's own square with C's
  own line, no draw, no damage.
- **The named skips inside the ported spans** (each with its C span):
  ok_to_throw's check_capacity (310; §5.14, PLAN-INVENT D); throw_obj's
  throw_gold (107-115; phase H -- a coin stack splits like any other
  stack until then), the MJOLLNIR arms (117-127; no artifacts),
  the multishot block's Role_if / Race_if terms and
  ``multishot_class_bonus``'s role table (148-220; the port has no
  role selection and no race -- the hero's role reads None, the
  default arm answers: no bonus, not weak), the Fumbling / Stunned
  terms (148-150, 171; no such property / field -- the Confusion
  half IS read, ``is_confused``), the quest-artifact
  launcher bonus (211-216; no artifacts), the gnome crossbow-strength
  threshold (228-232; no race -- the 18 is C's human one),
  u_wipe_engr (151; the engrave module has no wipe), the bare-handed
  cockatrice instapetrify (152-163; no throw-petrify), the welded
  check (165-168; canletgo's second arm already refuses it),
  encumber_msg (285; §5.14); throwit's cursed / greased slip
  (1528-1549; phase H), the stamina drop (1551-1562; §5.14), the
  swallow / boomerang branches (1571-1613; §5.4 / phase H), the uball
  caps (1628-1633 / 1670-1671; no ball), the levitation recoil
  (1652-1660 / 1682-1684; no levitation), the MJOLLNIR / tethered
  range (1664-1669; phase H), the underwater cap (1673-1674), the
  breaktest / breakobj landing (1836-1849; phase F), the splash lines
  (1850-1859), the shopkeeper-snatch / check_shop_obj / ship_object
  halves (1865-1878; §5.3), container_impact_dmg (1884-1888),
  drop_ball / newsym (1895-1900); thitmonst's Luck / u.uhitinc /
  polyd base terms (2092-2093; no luck property, no hit-inc rings, no
  polymorph -- ``find_mac`` IS read, through ``worn.find_mac``),
  check_caitiff (2210; no alignment / caitiff bookkeeping), the
  orc-vs-elf (2131-2133), the guaranteed_hit swallow (2134-2136), the
  gem-to-unicorn (2143-2155; §5.5), the special_obj_hits_leader
  (2157-2206; no quest), the exercise() calls (no skill exercise),
  the artifact spec_abon (2223-2237), should_mulch_missile (2278-2283;
  phase F), passive_obj (2284; no passive objects).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import invent, mkobj, weapon, wield
from .bhit import BhitType, bhit
from .drop import canletgo, flooreffects
from .events import DamageEvent, Event, MessageEvent, StatusEvent
from .hacklib import distmin, is_confused, is_stuck, ordin
from .hacklib_inflection import makeplural
from .mondata import nohands, notake, throws_rocks
from .monst_defs import MZ_MEDIUM
from .objects import OBJECTS, ObjClass, ObjType, Skill
from .rules import current_ability
from .types import DamageType, Item, Monster, World, is_pool
from .weapon import P_EXPERT, P_SKILLED, Skills
from .worn import W_ARMG, W_QUIVER, W_SWAPWEP, W_WEP, find_mac, which_armor

O = ObjType  # noqa: E741 -- short alias for table lookups


# ------------------------------------------------------------
# The C roll shapes (the uhitm adapter pattern: the demo's
# random.Random has no C rolls, randint is the one stream)
# ------------------------------------------------------------


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return rng.randint(1, n)


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1."""
    return rng.randint(0, n - 1)


class _RngLike:
    """Adapt the runtime ``randint`` rng to ``core.weapon``'s RngLike
    (dmgval's base die and the extra-damage rolls) -- every draw
    falls through to the same stream the module already rolls."""

    def __init__(self, rng):
        self._r = rng

    def rnd(self, n: int) -> int:
        return self._r.randint(1, n)

    def rn2(self, n: int) -> int:
        return self._r.randint(0, n - 1)

    def d(self, n: int, x: int) -> int:
        return sum(self._r.randint(1, x) for _ in range(n))


# ------------------------------------------------------------
# The fire command (C: autoquiver / find_launcher / dofire,
# dothrow.c 380-586; phase D)
# ------------------------------------------------------------


def find_launcher(mon: Monster, ammo: Optional[Item]) -> Optional[Item]:
    """C: find_launcher (dothrow.c 446-465): a launcher for ``ammo``
    in the pack, avoiding known cursed items; None when there is no
    match.

    C's ``bknown`` (belief) arms collapse to the port's one curse
    field: C skips an item known to be cursed and prefers a known-
    blessed match over an unknown one; the port skips a ``cursed``
    item outright and has no blessed bookkeeping, so the first
    non-cursed match wins (C's ``oX`` fallback).  ``ammo`` None is
    C's NULL guard.
    """
    if ammo is None:
        return None
    for otmp in mon.inventory:
        if otmp.cursed:
            continue
        if weapon.ammo_and_launcher(ammo, otmp):
            return otmp
    return None


def autoquiver(world: World, mon: Monster) -> None:
    """C: autoquiver (dothrow.c 380-442): the `f` refill -- with an
    empty quiver, ready the best throwable the pack holds.  An
    occupied quiver returns untouched (C 385-386), and a pack with
    nothing appropriate leaves it empty too (the caller's refusal).

    The scan keeps C's four candidates -- ``oammo`` (ammo matched with
    the wielded launcher), ``omissile`` (a hand missile), ``altammo``
    (ammo matched with the ALTERNATE weapon) and ``omisc`` (a
    mismatched ammo / throwable) -- and the pick order is C's too
    (432-439: oammo > omissile > altammo > omisc).

    The named skips inside the scan, each with its C span:

    - the ``!otmp->dknown`` gate (390): C skips unseen objects --
      the port's ``Item.dknown`` exists but hand-built items carry
      it False, and the discovery system owns it (PLAN-INVENT), so
      the scan reads everything carried;
    - the ``!otmp->oartifact`` gate (390): no artifacts;
    - the rock / flint / glass-gem ``uslinging()`` arms (392-404):
      the port has no sling, so the rock ladder reduces to ``omisc``
      (C's own else-of-slinging), and the known-name gates ride with
      the dknown skip above;
    - the ``AKLYS`` continue (424-425): a throw-and-return weapon is
      not an autoquiver candidate until phase H's tether; C's own
      comment says the boomerang arm above already took it.
    """
    if which_armor(world, mon, W_QUIVER) is not None:
        return  # C: `if (uquiver) return;`
    wep = which_armor(world, mon, W_WEP)
    swap = which_armor(world, mon, W_SWAPWEP)
    oammo: Optional[Item] = None
    omissile: Optional[Item] = None
    altammo: Optional[Item] = None
    omisc: Optional[Item] = None
    for otmp in mon.inventory:
        if otmp.owornmask:
            continue  # C: skip worn / artifact / unseen (named above)
        if otmp.otyp == int(O.ROCK):
            # C's rock / flint / glass-gem ladder, the sling arms out:
            # a rock is C's omisc (the else of `uslinging()`)
            if not omisc:
                omisc = otmp
        elif otmp.oclass == int(ObjClass.GEM):
            # C: skip non-rock gems -- ammo, but the player selects
            # them explicitly
            continue
        elif weapon.is_ammo(otmp):
            if weapon.ammo_and_launcher(otmp, wep):
                oammo = otmp
            elif weapon.ammo_and_launcher(otmp, swap):
                altammo = otmp
            else:
                # C: mismatched ammo (no better than an ordinary weapon)
                if not omisc:
                    omisc = otmp
        elif weapon.is_missile(otmp):
            omissile = otmp
        elif otmp.oclass == int(ObjClass.WEAPON) and weapon.throwing_weapon(otmp):
            # C: an ordinary throwable weapon; the P_DAGGER arm's
            # `!omissile` guard is dead (the is_missile arm above
            # already fills omissile for a dart), so it reduces to
            # C's own arms
            if otmp.otyp == int(O.AKLYS):
                continue  # phase H: the throw-and-return weapon
            elif not omisc:
                omisc = otmp
    # C's pick order (432-439)
    choice = oammo or omissile or altammo or omisc
    if choice is not None:
        wield.setuqwep(world, mon, choice)


def dofire(
    world: World,
    mon_id: str,
    item_id: Optional[str],
    dx: int,
    dy: int,
    dz: int,
    rng,
    shotlimit: int = 0,
) -> List[Event]:
    """C: dofire (dothrow.c 468-586): the `f` command -- fire the
    quiver, not the pack.  The shape is C's:

    - ``ok_to_throw`` first (498; the port's shotlimit / multi reset
      is the command value, phase C's rule);
    - ``obj = uquiver`` (501).  C's throw-and-return opening
      (506-509, the wielded aklys / Mjollnir over ammo) is phase H's
      and is named, not ported;
    - no quiver: ``autoquiver`` fills it and the "You ready: X."
      feedback line (529-540); C's ``flags.autoquiver`` off branch
      (511-528 -- the polearm / bullwhip apply, the fireassist swap
      re-queue) is out: the port has no option system, no polearm and
      no command queue (PLAN-THROW.md §3.14 -- a fireassist that
      cannot re-queue REPORTS, it does not do), so the empty-quiver
      branch always runs the autoquiver;
    - still nothing: the console's ``f<letter>`` spelling answers
      C's doquiver_core fallback (543-555 -- the console resolves the
      item, readying it through ``doquiver_core``, and the throw
      follows in the same command); a bare ``f`` with nothing to
      autoquiver gets C's refusal line (538) and no prompt, which is
      C's own behaviour with ``flags.autoquiver`` on;
    - ``throw_obj(obj, shotlimit)`` (582), with C's ECMD_OK/ECMD_TIME
      split gone into the house rule (one command, one turn).  C's
      fireassist arms (557-580: the auto-wield / auto-swap re-queue
      for quivered ammo, the ``use_pole`` of a wielded polearm) are
      out with the command queue and the polearm (PLAN-THROW.md
      §3.14 -- the port reports, it does not re-queue): quivered ammo
      whose launcher is not wielded takes ``throw_obj``'s own by-hand
      path (the halved range and the "by hand" line, C 1637-1650).
      The quiver slot is NOT pre-cleared here: C's ``throw_obj``
      clears it through the volley loop's whole-object arm (275-279)
      once the last missile splits off, in C's own order.

    ``item_id`` is the console's ``f<letter>`` answer: C's quiver
    first (501), the getobj answer only as the doquiver_core fallback
    -- so a letter that names the quivered item is simply C's
    already-readied case.
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    refusal = ok_to_throw(mon)
    if refusal is not None:
        return [MessageEvent(refusal)]
    obj = which_armor(world, mon, W_QUIVER)
    if obj is None:
        # C 529-540: the autoquiver fills the quiver
        autoquiver(world, mon)
        obj = which_armor(world, mon, W_QUIVER)
        if obj is not None:
            # C's prinv feedback (535), "less verbose": C clears the
            # W_QUIVER bit around the name so doname's worn tail
            # ("(wielded)" in the port) drops out (534-536), through
            # the slot's single writer both ways -- no draw, no
            # message, the bit is back before the throw
            wield.setuqwep(world, mon, None)
            name = invent.doname(mon, obj)
            wield.setuqwep(world, mon, obj)
            return [MessageEvent(f"You ready the {name}.")] + throw_obj(
                world, mon, obj, shotlimit, dx, dy, dz, rng
            )
        # C 538: "You have nothing appropriate for your quiver." --
        # C prints it and falls through to the doquiver_core prompt
        # (543-555); the port's bare `f` stops at the refusal, and the
        # `f<letter>` spelling IS the prompt's answer, asked below
        if item_id is None:
            return [MessageEvent("You have nothing appropriate for your quiver.")]
        return _dofire_prompt(world, mon, item_id, dx, dy, dz, rng, shotlimit)
    if item_id is not None:
        # C's doquiver_core fallback never runs with a quiver filled
        # (544's `if (!obj)`); the console's letter is then C's
        # already-readied item -- the throw goes from the quiver
        pass
    return throw_obj(world, mon, obj, shotlimit, dx, dy, dz, rng)


def _dofire_prompt(
    world: World,
    mon: Monster,
    item_id: str,
    dx: int,
    dy: int,
    dz: int,
    rng,
    shotlimit: int,
) -> List[Event]:
    """C 543-555, the dofire half of the console's ``f<letter>``:
    ``doquiver_core("fire")`` -- the console already ran the getobj
    half and carries the letter's item, so this is C's ready-the-
    chosen-missile step (its own feedback line and slot moves ride
    ``doquiver_core``), then the throw from the freshly readied
    quiver.  A stale / missing id is C's getobj refusal; a failed
    ready (C's ECMD_REFUSE) is C's 551 early return."""
    from .wield import doquiver_core  # local import: wield owns the slot writers

    item = world.items.get(item_id)
    if item is None or item.carrier != mon.id:
        return [MessageEvent("You don't have that.")]
    events = doquiver_core(world, mon.id, item_id, rng)
    quiver = which_armor(world, mon, W_QUIVER)
    if quiver is None:
        # C: res != ECMD_OK && res != ECMD_TIME -- the ready failed
        return events
    return events + throw_obj(world, mon, quiver, shotlimit, dx, dy, dz, rng)


# ------------------------------------------------------------
# The gates (C: ok_to_throw / throw_ok, dothrow.c 296-348)
# ------------------------------------------------------------


def ok_to_throw(mon: Monster) -> Optional[str]:
    """C: ok_to_throw (dothrow.c 296-313): the refusals before the
    getobj prompt -- ``notake`` (the type cannot hold) and ``nohands``
    (the type has no hands).  The hero is a human (MONS[PM_HUMAN],
    phase 0) so neither flag arm can fire in the port; they read the
    row anyway, as C reads gy.youmonst.data.

    NAMED SKIP (PLAN-THROW.md §5.14): C's third gate,
    ``check_capacity()`` (dothrow.c 310), needs the encumbrance
    machinery (``near_capacity`` / ``calc_capacity`` / ``weight_cap``)
    that is PLAN-INVENT D's and does not exist, so the "you are
    carrying too much to throw" refusal cannot fire yet.  PLAN-INVENT
    D deletes this note.
    """
    if mon.mdata is not None:
        if notake(mon.mdata):
            return "You are physically incapable of throwing or shooting anything."
        if nohands(mon.mdata):
            return "You can't throw or shoot without hands."
    return None


def throw_ok(world: World, mon: Monster, item: Item) -> str:
    """C: throw_ok (dothrow.c 316-348): the getobj filter of the `t`
    prompt, as a pure verdict -- "suggest" (C GETOBJ_SUGGEST) or
    "downplay" (C GETOBJ_DOWNPLAY).

    C's only GETOBJ_EXCLUDE is the NULL item, so every carried item is
    a candidate and the console's letter entry never needs this
    function to refuse; the day C's getobj menu lands (PLAN-INVENT G)
    the ladder ranks it.  The arms, in C's order:

    - the known-to-be-welded (C's ``bknown && welded`` -- the port has
      no belief bookkeeping, the welded check stands alone): downplay;
    - a throw-and-return weapon (C's AutoReturn: the boomerang, the
      WIELDED aklys -- the Mjollnir arm is out, no artifacts):
      suggest;
    - the single weapon in the hand (uwep, or the two-weapon's
      uswapwep): downplay;
    - coins: suggest (throw_gold, phase H);
    - weapons: suggest (unless slinging -- C's ``!uslinging()`` half);
    - gems while slinging (C's ``uslinging()`` half): suggest;
    - a boulder for a rock-thrower (``throws_rocks``): suggest.

    Everything else downplays.
    """
    wep = which_armor(world, mon, W_WEP)
    if item.owornmask & W_WEP and wield.welded(world, mon, item):
        return "downplay"
    if item.otyp == int(O.BOOMERANG) or (
        item.otyp == int(O.AKLYS) and item.owornmask & W_WEP
    ):
        return "suggest"
    swap = which_armor(world, mon, W_SWAPWEP)
    if item.quan == 1 and item is wep:
        return "downplay"
    if item.quan == 1 and item is swap and mon.twoweap:
        return "downplay"
    if item.oclass == int(ObjClass.COIN):
        return "suggest"
    slinging = wep is not None and weapon.weapon_type(wep) == int(Skill.P_SLING)
    if not slinging and item.oclass == int(ObjClass.WEAPON):
        return "suggest"
    if slinging and item.oclass == int(ObjClass.GEM):
        return "suggest"
    if (
        mon.mdata is not None
        and throws_rocks(mon.mdata)
        and item.otyp == int(O.BOULDER)
    ):
        return "suggest"
    return "downplay"


# ------------------------------------------------------------
# The command (C: dothrow, dothrow.c 351-376)
# ------------------------------------------------------------


def dothrow(
    world: World,
    mon_id: str,
    item_id: Optional[str],
    dx: int,
    dy: int,
    dz: int,
    rng,
    shotlimit: int = 0,
) -> List[Event]:
    """C: dothrow (dothrow.c 351-376): the `t` command -- ok_to_throw,
    the item (C's getobj("throw", throw_ok): the console resolved it,
    ``item_id`` carries it -- the console's bare-`t` prompt is the
    getobj half, PLAN-THROW.md §3.7) and then throw_obj with the
    direction the command carries (C's getdir half; the prompt order
    item -> direction completes BEFORE the core runs, which is what
    makes C's unsplit_stack restore unreachable).

    ``shotlimit`` is C's gc.command_count (the ``3t`` prefix): C reads
    it out of the command global in ok_to_throw, the port receives the
    value (decision 12 / §5.15 -- values, not globals).  Phase C
    clamps the volley to it (``_multishot``) and voices it through C's
    count line ("You throw 1 dagger." -- the line's gate is
    ``multishot > 1 || shotlimit > 0``, so a prefixed throw of one is
    voiced; an unprefixed single throw keeps the port's own line).
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    item = world.items.get(item_id) if item_id is not None else None
    if item is None or item.carrier != mon_id:
        return [MessageEvent("You don't have that.")]
    refusal = ok_to_throw(mon)
    if refusal is not None:
        return [MessageEvent(refusal)]
    return throw_obj(world, mon, item, shotlimit, dx, dy, dz, rng)


# ------------------------------------------------------------
# The throw (C: throw_obj, dothrow.c 86-293 -- the single-shot half)
# ------------------------------------------------------------


def throw_obj(
    world: World,
    mon: Monster,
    item: Item,
    shotlimit: int,
    dx: int,
    dy: int,
    dz: int,
    rng,
) -> List[Event]:
    """C: throw_obj (dothrow.c 86-293): the refusals in C's order, the
    multishot block (C 171-260, in ``_multishot``), the volley / count
    line (C 263-268) and the volley loop (C 271-284).

    C's unsplit_stack restore (288-292) is unreachable: every refusal
    above the split leaves the stack whole, and the direction is
    resolved by the console before the command runs (see dothrow).
    The named skips inside the span are in the module docstring.

    The slot clear is C's order (drop.py's in-pack form) and C's
    whole-object arm only (C 275-279): the setu* writers (the only
    writers) run while the item is still in the pack, BEFORE the line
    and the freeinv -- the split child carries no mask (splitobj's
    owornmask == 0), so a counted throw leaves the parent's slot
    alone.  C's ``remove_worn_item`` clears the three weapon slots;
    the W_ARMOR / W_ACCESSORY item was refused by canletgo above.

    The volley loop's projected-hp abort is the PORT's (decision 13):
    C's loop keeps throwing past a dead target (the remaining missiles
    may hit whatever is behind); the port tracks projected hp -- the
    ``mhitu`` ``hero_hp`` trick -- and stops the moment the target is
    provably dead, through ``endmultishot``.
    """
    # C 107-115: the gold branch (throw_gold, phase H): a coin stack
    # splits like any other stack until then -- one coin flies
    refusal = canletgo(world, mon, item, "throw")
    if refusal is not None:
        return [MessageEvent(refusal)]
    # C 117-127: the MJOLLNIR arms (no artifacts: Item.oartifact is
    # accepted and always 0 -- named, not ported); the boulder half of
    # "It's too heavy." is the hero's type question (throws_rocks)
    if item.otyp == int(O.BOULDER) and (
        mon.mdata is None or not throws_rocks(mon.mdata)
    ):
        return [MessageEvent("It's too heavy.")]
    # C 133-136: the direction is the command's; a zero triple is the
    # "at yourself" refusal
    if not dx and not dy and not dz:
        return [MessageEvent("You cannot throw an object at yourself.")]
    # C 170: the wet towel dries (silent -- C's verbose is FALSE)
    if weapon.is_wet_towel(item):
        weapon.dry_a_towel(item, -1, False)
    # C 171-260: the multishot block (the volley count, in C's order)
    wep = which_armor(world, mon, W_WEP)
    multishot = _multishot(world, mon, item, wep, shotlimit, rng)
    shooting = weapon.ammo_and_launcher(item, wep)
    # C 263-268: the volley / count line, before the loop (C's xname
    # carries no worn tail, so C's order is safe; the PORT's
    # single-shot line below is built after the slot clear, for its
    # tail -- the divergence the module docstring names)
    line: Optional[str] = None
    if multishot > 1 or shotlimit > 0:
        # C 243-248: singular(obj, xname) for a one-missile volley,
        # the plural xname otherwise (C's own singular / plural pick)
        name = item.name if multishot == 1 else makeplural(item.name)
        line = f"You {'shoot' if shooting else 'throw'} {multishot} {name}."
    # C 271-284: the volley loop -- one split per shot, the slot clear
    # on the whole-object arm, freeinv, throwit; the projected-hp
    # abort is the PORT's (decision 13)
    events: List[Event] = []
    projected: Dict[str, int] = {}
    obj: Optional[Item] = item
    flyer: Item
    announced = False
    for shot in range(1, multishot + 1):
        if obj is not None and obj.quan > 1:
            # C 271-273: one off the stack (the child is free; the
            # parent keeps its letter and the rest)
            flyer = mkobj.splitobj(world, obj, 1)
        else:
            assert obj is not None, "the shotlimit clamp keeps multishot <= quan"
            flyer = obj
            # C 275-279: the slot clear (in-pack form, C's order)
            if flyer.owornmask & W_WEP:
                wield.setuwep(world, mon, None)
            if flyer.owornmask & W_SWAPWEP:
                wield.setuswapwep(world, mon, None)
            if flyer.owornmask & W_QUIVER:
                wield.setuqwep(world, mon, None)
            obj = None
        if not announced:
            if line is None:
                # the PORT's single-shot line (divergence, module
                # docstring): after the slot clear, so it has no
                # "(weapon in hand)" tail
                line = f"You throw the {invent.doname(mon, flyer)}."
            events.append(MessageEvent(line))
            announced = True
        invent.freeinv(world, mon.id, flyer)
        shot_events = throwit(
            world, mon, flyer, dx, dy, dz, rng, shot=shot, shots=multishot
        )
        events += shot_events
        # decision 13: the projected hp -- C's loop would keep
        # throwing past the corpse; the port stops when the target is
        # provably dead, through endmultishot
        for e in shot_events:
            if isinstance(e, DamageEvent):
                projected[e.target] = (
                    projected.get(e.target, world.actors[e.target].hp) - e.amount
                )
        if any(hp <= 0 for hp in projected.values()):
            events += endmultishot(shot, multishot, shooting)
            break
    # C 285: encumber_msg -- PLAN-INVENT D (§5.14), named
    return events


# ------------------------------------------------------------
# The flight (C: throwit, dothrow.c 1510-1905)
# ------------------------------------------------------------


def throwit(
    world: World,
    mon: Monster,
    item: Item,
    dx: int,
    dy: int,
    dz: int,
    rng,
    shot: int = 0,
    shots: int = 0,
) -> List[Event]:
    """C: throwit (dothrow.c 1510-1905): the flight.  Phase B is the
    ``dz == 0`` half (the range from strength and weight, bhit, the
    monster hand-off, the landing) plus the minimal dz landings (see
    _throwit_dz).  The named skips inside the span are in the module
    docstring; the ones worth repeating at the call site:

    - the cursed / greased slip (1528-1549) and the stamina drop
      (1551-1562) are phase H / §5.14 -- until then the direction is
      the command's and the grip never fails;
    - the levitation recoil (1652-1660) is out with levitation (§5.2
      keeps the range halving WITH the levitation port);
    - the landing is the drop chain's (dropz's shape): flooreffects
      (the registry may eat the item) -> place_object -> stackobj (the
      floor pile absorbs it -- the item's id may be gone when this
      returns).  C's breaktest / breakobj sits before the
      flooreffects (1836-1849) and is phase F's.  C also calls
      obj_no_longer_held right here (1864, before a shopkeeper or a
      monster can snatch the missile); the port's place_object makes
      that call itself (mkobj.c 2345), and since the reversion is
      idempotent the one call gives C's answer -- a thrown crysknife
      lands as a worm tooth.

    The in-flight object is a parameter, never a global (decision 4):
    the walker returns the Flight, the caller keeps the item.

    ``shot`` / ``shots`` are C's ``gm.m_shot.i`` / ``.n`` -- the volley
    counter the miss line's ordinal reads (C reads the global;
    §5.12/§5.15 make it a value).  0 / <=1 means "no volley": the
    plain name.
    """
    if dz != 0:
        # C 1581-1601: the dz branches -- phase B's minimal landings
        # until phase E's toss_up / hitfloor replace them
        return _throwit_dz(world, mon, item, dz, rng)
    wep = which_armor(world, mon, W_WEP)
    # C 1615-1618: the range from strength (crossbows are independent)
    crossbowing = (
        wep is not None
        and weapon.ammo_and_launcher(item, wep)
        and weapon.weapon_type(wep) == int(Skill.P_CROSSBOW)
    )
    urange = (18 if crossbowing else current_ability(mon, "str")) // 2
    # C 1619-1635: the weight half (the owt stamp of phase 0 is what
    # keeps this a real weight -- the owt == 0 trap of PLAN-THROW.md
    # §6, pinned in tests/test_throw.py)
    divisor = 100 if item.otyp == int(O.HEAVY_IRON_BALL) else 40
    range_ = max(urange - item.owt // divisor, 1)
    events: List[Event] = []
    if weapon.is_ammo(item):
        # C 1637-1650: the launcher half
        if weapon.ammo_and_launcher(item, wep):
            if crossbowing:
                range_ = weapon.BOLT_LIM
            else:
                range_ += 1
        elif item.oclass != int(ObjClass.GEM):
            range_ //= 2
            events.append(
                MessageEvent(
                    "You aren't wielding a "
                    f"{weapon.skill_name(weapon.weapon_type(item))}, so you "
                    f"throw your {weapon.weapon_descr(item)} by hand."
                )
            )
    # C 1662-1663: a boulder is a giant's range
    if item.otyp == int(O.BOULDER):
        range_ = 20
    # C 1676-1679: the walk (the shared walker, phase A)
    flight = bhit(world, mon.pos, (dx, dy), range_, BhitType.THROWN_WEAPON)
    if flight.target is not None:
        # C 1703-1706: the monster hand-off
        hit_events, gone = throwit_mon_hit(
            world, mon, item, flight.target, rng, shot, shots
        )
        events += hit_events
        if gone:
            # C: thitmonst consumed the missile (should_mulch_missile,
            # phase F) -- throwit_return(TRUE), no landing
            return events
    # C 1836-1901: the landing (phase F's breakage sits before the
    # flooreffects; the registry is the shared home)
    x, y = flight.pos
    if flooreffects(world, item, x, y, "fall"):
        return events  # the item is gone (C: throwit_return(TRUE))
    mkobj.place_object(world, item, (x, y), mon.lev, rng)
    invent.stackobj(world, item)  # the floor pile may eat it (the id may go)
    return events


def _throwit_dz(world: World, mon: Monster, item: Item, dz: int, rng) -> List[Event]:
    """The ``dz != 0`` halves, PHASE B's minimal landings.

    C's real halves are phase E's: ``toss_up`` (1256-1426: the
    ceiling, the ``rn2(5)`` hitsroof draw, the egg / potion / boomerang
    specials, the damage to the hero, monster_yields) and ``hitfloor``
    (606-647: the IS_SOFT / altar / surface() line, hero_breaks).
    Until then both axes do the least C-faithful thing that consumes
    the turn honestly: the missile lands on the thrower's own square,
    with C's own line for what the hero sees --

    - ``dz > 0`` (C: hitfloor, verbosely): "The X hits the floor."
      (C's surface() answer for the floor; the IS_SOFT arm lands with
      no line, as C's dropy half).  The port tests ``is_pool`` for it,
      which is the only IS_SOFT terrain the demo / generators make on
      a walkable square today (ROOM is soft too, but that IS the floor
      line); ice / cloud / air / corridor squares would print the line
      C suppresses until phase E's real hitfloor -- a named, not a
      silent, gap;
    - ``dz < 0`` (C: toss_up, the hitsroof && !breaktest arm): "The X
      hits the ceiling, then falls back on top of your head." (C's
      line for the non-breaking object; the breakage / damage / potion
      arms are phase E/F's).

    No rng draw of its own (C's ``rn2(5)`` hitsroof roll arrives with
    toss_up), no damage (the falling-object damage is toss_up's, phase
    E); the ``rng`` is only handed on to ``place_object``'s
    ``obj_no_longer_held`` (a proofed crysknife's 1-in-10).
    """
    pos = mon.pos
    if dz > 0:
        events: List[Event] = []
        if not is_pool(world.map.tile_at(pos).typ):
            events.append(MessageEvent(f"The {item.name} hits the floor."))
    else:
        events = [
            MessageEvent(
                f"The {item.name} hits the ceiling, then falls back "
                "on top of your head."
            )
        ]
    if flooreffects(world, item, pos[0], pos[1], "fall"):
        return events
    mkobj.place_object(world, item, pos, mon.lev, rng)
    invent.stackobj(world, item)
    return events


# ------------------------------------------------------------
# The hit resolution (C: throwit_mon_hit / thitmonst / tmiss /
# omon_adj, dothrow.c 1482-1507 / 2066-2362 / 2006-2023 / 1968-2003)
# ------------------------------------------------------------


def throwit_mon_hit(
    world: World,
    mon: Monster,
    item: Item,
    target: Monster,
    rng,
    shot: int = 0,
    shots: int = 0,
) -> Tuple[List[Event], bool]:
    """C: throwit_mon_hit (dothrow.c 1482-1507): the hand-off from the
    walk to the hit resolution.  C's two C branches the port skips,
    named: the shopkeeper-catch (the ``isshk && OBJ_MINVENT`` half --
    the hero's throw never arrives from a monster's pack) and
    ``hot_pursuit`` (the shop police, §5.3); the snuff_candle line
    (1491) is named (no candle snuffing).

    Returns (events, gone): gone is True when thitmonst consumed the
    missile.  Phase B's should_mulch_missile is not in yet (phase F),
    so the missile never disappears on a hit and the caller always
    lands it.

    ``shot`` / ``shots`` ride through to thitmonst's miss line --
    C's mshot_xname reads the volley state out of the ``gm.m_shot``
    global; §5.12 makes it a value.
    """
    return thitmonst(world, mon, target, item, rng, shot, shots)


def thitmonst(
    world: World,
    mon: Monster,
    target: Monster,
    item: Item,
    rng,
    shot: int = 0,
    shots: int = 0,
) -> Tuple[List[Event], bool]:
    """C: thitmonst (dothrow.c 2066-2362): the projectile hit -- the
    to-hit, the damage, the miss line.  Phase B is the weapon / ammo /
    HEAVY_IRON_BALL / BOULDER branches; the egg / cream pie / venom /
    potion / befriend / guaranteed_hit arms (2314-2359) land with
    phases E/F (the breakage and the effect systems), and until then
    they take C's final else -- the miss line (2357-2359).

    There is no hmon to call (PLAN-THROW.md §4 phase B item 1):
    core.uhitm has the C-port producer and ``hmon_hitmon`` only as a
    raising stub, so this function EMITS its DamageEvent /
    MessageEvent intents (the uhitm / mhitu producer pattern) and step
    runs them through rules.process_events -- the damage goes through
    the apply_damage choke point, never a direct hp write.

    The to-hit, in C's order, with the named skips:

    - the base (2092-2093): ``-1 + find_mac(mon) + ulevel`` -- the
      Luck / u.uhitinc / polyd terms are out (no luck property, no
      hit-inc rings, no polymorph), but ``find_mac`` is the C
      function (src/worn.c 717-736) through ``worn.find_mac``: the
      target's PerMonst row ``ac`` minus the armour it wears.  It is
      worth a lot -- a bare goblin's row is 10 -- and it is the same
      quantity ``uhitm._weapon_attack`` reads for melee
      (``mon.mdata.ac``), so a thrown and a swung dagger now agree;
    - the dex ladder (2094-2101): ``current_ability(mon, "dex")``
      (base + the worn ability rings);
    - the distance (2107-2110): ``3 - distmin``, clamped at -4;
    - the gloves (2113-2128): ported (the four glove rows exist; the
      C default impossible() is unreachable -- the port's table has
      only those four);
    - ``omon_adj`` (2130): the size / sleep / immobilized / object
      arms;
    - the orc-vs-elf (2131-2133), the guaranteed_hit swallow
      (2134-2136), the gem-to-unicorn (2143-2155; §5.5), the
      special_obj_hits_leader (2157-2206; no quest) and
      ``check_caitiff`` (2210; no alignment / caitiff record) arms are
      out.

    The die: C's ``dieroll = rnd(20)`` (2208), the hit is
    ``tmp >= dieroll``.  The damage is ``dmgval(item, target.mdata)``
    -- the table's wsdam with the ±spe of the enchantment, C's hmon
    half reduced to its value (the per-attack specials and the
    should_mulch_missile consume -- the latter phase F -- are named).
    """
    assert target.mdata is not None, (
        "thitmonst: the target has no PerMonst row (production monsters "
        "always do -- tests pass make_monster(mdata=MONS[...]))"
    )
    tmp = -1 + mon.ulevel + find_mac(world, target)
    dex = current_ability(mon, "dex")
    if dex < 4:
        tmp -= 3
    elif dex < 6:
        tmp -= 2
    elif dex < 8:
        tmp -= 1
    elif dex >= 14:
        tmp += dex - 14
    disttmp = 3 - distmin(mon.pos, target.pos)
    if disttmp < -4:
        disttmp = -4
    tmp += disttmp
    # C 2113-2128: gloves are a hindrance to proper use of bows
    gloves = which_armor(world, mon, W_ARMG)
    wep = which_armor(world, mon, W_WEP)
    if (
        gloves is not None
        and wep is not None
        and weapon.weapon_type(wep) == int(Skill.P_BOW)
    ):
        if gloves.otyp == int(O.GAUNTLETS_OF_POWER):
            tmp -= 2
        elif gloves.otyp == int(O.GAUNTLETS_OF_FUMBLING):
            tmp -= 3
        # LEATHER_GLOVES / GAUNTLETS_OF_DEXTERITY: no adjustment (C's
        # two break arms)
    adj, events = omon_adj(world, target, item, True, rng)
    tmp += adj
    dieroll = _rnd(rng, 20)
    if (
        item.oclass == int(ObjClass.WEAPON)
        or weapon.is_weptool(item)
        or item.oclass == int(ObjClass.GEM)
    ):
        if weapon.is_ammo(item):
            # C 2217-2238: the ammo adjustments
            if not weapon.ammo_and_launcher(item, wep):
                tmp -= 4
            else:
                tmp += wep.spe - weapon.greatest_erosion(wep)
                skills = mon.skills if mon.skills is not None else weapon.Skills()
                tmp += weapon.weapon_hit_bonus(
                    skills, wep, twoweap=mon.twoweap, in_hands=True
                )
                # C 2223-2237: the artifact spec_abon and the elf /
                # samurai bow halves (no artifacts, no role) -- named
        else:
            # C 2239-2249: the thrown non-ammo weapon
            if item.otyp == int(O.BOOMERANG):
                tmp += 4
            elif weapon.throwing_weapon(item):
                tmp += 2
            else:
                # C 2244: `obj == gt.thrownobj` -- everything that
                # reaches here was thrown (no kick in the port)
                tmp -= 2
            skills = mon.skills if mon.skills is not None else weapon.Skills()
            tmp += weapon.weapon_hit_bonus(
                skills, item, twoweap=mon.twoweap, in_hands=False
            )
        if tmp >= dieroll:
            events += _hit_line(mon, target, item, rng)
        else:
            events += tmiss(item, target, True, rng, shot, shots, item.otyp)
        return events, False
    if item.otyp == int(O.HEAVY_IRON_BALL) or item.otyp == int(O.BOULDER):
        # C 2291-2312: the ball and the boulder (the exercise(A_STR)
        # half is named -- no skill exercise in the port)
        if tmp >= dieroll:
            events += _hit_line(mon, target, item, rng)
        else:
            events += tmiss(item, target, True, rng, shot, shots, item.otyp)
        return events, False
    # C 2314-2359: the egg / cream pie / venom / potion / befriend /
    # guaranteed_hit arms -- phases E/F (the breakage and the effect
    # systems); the port's answer is C's final else
    events += tmiss(item, target, True, rng, shot, shots, item.otyp)
    return events, False


def _hit_line(mon: Monster, target: Monster, item: Item, rng) -> List[Event]:
    """The hit: C's hmon (mon.c) reduced to its value -- the damage
    and the line.  ``dmgval`` is the table's wsdam with the ±spe of
    the enchantment (the hero is the PerMonst it is asked against, the
    phase-0 ``hero.mdata`` row).  C's per-attack specials (the silver
    sears, the erosion line, the worm cut) and the should_mulch_missile
    consume (phase F) are named in thitmonst's docstring.
    """
    assert target.mdata is not None  # thitmonst asserted it
    dmg = weapon.dmgval(item, target.mdata, _RngLike(rng))
    events: List[Event] = [
        MessageEvent(f"The {item.name} hits the {target.name} for {dmg} damage.")
    ]
    if dmg > 0:
        events.append(
            DamageEvent(
                target=target.id,
                amount=dmg,
                damage_type=DamageType.MELEE,
                source=mon.id,
            )
        )
    return events


def tmiss(
    item: Item,
    target: Monster,
    maybe_wakeup: bool,
    rng,
    shot: int = 0,
    shots: int = 0,
    otyp: Optional[int] = None,
) -> List[Event]:
    """C: tmiss (dothrow.c 2006-2023): the miss line + the wake roll.

    C's canseemon / M_AP_TYPE halves (the "it" vs "the goblin" wording
    for a mimic or an unseen target) are out -- no mimic in the port,
    so the line is C's ``miss()`` shape: "The X misses the Y."  The
    name is ``mshot_xname(item, shot, shots)`` -- phase C's volley
    ordinal rides it ("the 2nd arrow"; §5.12: C reads the volley out
    of the ``gm.m_shot`` global, the port passes a value).  ``otyp``
    is C's ``gm.m_shot.o`` -- the volley's otyp, which the name only
    carries when the flying missile is the SAME row as the volleyed
    stack (objnam.c 1091); the default None never matches, so a
    hand-built call keeps the plain name.

    The wake (2020-2021): C draws ``rn2(3)`` unconditionally when
    maybe_wakeup and wakes the target on the 1/3; the draw stays in
    C's position (the SeqRng suites count it), the state change rides
    the StatusEvent (the "wake" effect -- rules._apply_status_event
    clears the sleep counter; C's wakeup anger / mavenge bookkeeping
    is named).
    """
    volley = shots if (otyp is None or otyp == int(item.otyp)) else 0
    name = invent.mshot_xname(item, shot, volley)
    # C's miss() shape: The(missile) ... mon_nam(mon) -- "the Goblin".
    # C's The() (objnam.c 2263-2269 -> the() 2210-2213) strips a
    # leading "the " and capitalises, so the volley ordinal's own
    # article is not doubled ("The 1st dagger", not "The the 1st").
    subject = "The " + name[4:] if name.startswith("the ") else f"The {name}"
    events: List[Event] = [MessageEvent(f"{subject} misses the {target.name}.")]
    if maybe_wakeup and _rn2(rng, 3) == 0:
        events.append(StatusEvent(target=target.id, effect="wake", duration=0))
    return events


def omon_adj(
    world: World,
    target: Monster,
    item: Item,
    mon_notices: bool,
    rng,
) -> Tuple[int, List[Event]]:
    """C: omon_adj (dothrow.c 1968-2003): the target's size, sleep,
    immobilization and the object's own to-hit, as (bonus, events).

    The immobilized arm (1980-1986): C's mcanmove / mfrozen freeze is
    the port's stuck counter (web / pit); the 1/10 un-freeze (C's
    ``!rn2(10)`` -> mcanmove = 1) rides the StatusEvent (the
    "unstick" effect -- the counter clears in rules._apply_status_
    event), and the draw only under C's guards (the target is frozen,
    can move, and the thrower notices -- a mmove == 0 creature is
    never un-frozen, and the +4 bonus is still there).

    The object arm (1988-2001): the heavy iron ball +2 (C's
    ``obj != uball`` -- no ball in the port, so always +2), the
    boulder +6, and the weapon / weptool / gem classes the object's
    ``hitval`` (C's default arm).
    """
    mdata = target.mdata
    assert mdata is not None, "omon_adj: the target has no PerMonst row"
    tmp = int(mdata.msize) - int(MZ_MEDIUM)
    events: List[Event] = []
    if target.sleeping > 0:
        tmp += 2
    if is_stuck(target) or mdata.mmove == 0:
        tmp += 4
        if mon_notices and mdata.mmove > 0 and _rn2(rng, 10) == 0:
            events.append(StatusEvent(target=target.id, effect="unstick", duration=0))
    if item.otyp == int(O.HEAVY_IRON_BALL):
        tmp += 2  # C: obj != uball -- no ball in the port
    elif item.otyp == int(O.BOULDER):
        tmp += 6
    elif (
        item.oclass == int(ObjClass.WEAPON)
        or weapon.is_weptool(item)
        or item.oclass == int(ObjClass.GEM)
    ):
        tmp += weapon.hitval(
            item, mdata, in_pool=is_pool(world.map.tile_at(target.pos).typ)
        )
    return tmp, events


__all__ = [
    "autoquiver",
    "dofire",
    "dothrow",
    "endmultishot",
    "find_launcher",
    "ok_to_throw",
    "omon_adj",
    "throw_obj",
    "throw_ok",
    "throwit",
    "throwit_mon_hit",
    "thitmonst",
    "tmiss",
]


# ------------------------------------------------------------
# The volley count (C: the multishot block inside throw_obj,
# dothrow.c 171-260; phase C)
# ------------------------------------------------------------


def _multishot(
    world: World,
    mon: Monster,
    item: Item,
    wep: Optional[Item],
    shotlimit: int,
    rng,
) -> int:
    """C: the multishot block (dothrow.c 171-260), in C's order.

    The entry gate (173-178): ``quan > 1`` (one object can never
    volley), and ammo needs its launcher wielded while any other
    stackable WEAPON_CLASS object qualifies (C's
    ``matching_launcher(obj, uwep)`` / ``oclass == WEAPON_CLASS``);
    the ``Confusion || Stunned`` term is read for the half that
    exists (``is_confused``; the port has no stunned property --
    named skip).  The count then walks C's ladder:

    - the skill bonus (180-192): P_SKILL(weapon_type(obj)) -- expert
      is +1 and falls through to skilled's +1, basic or unskilled is
      nothing, and weakmultishot suppresses the +1; the port's
      weakmultishot is the dexterity rule alone (``ACURR(A_DEX) <=
      6``; the Role_if wizard / cleric / healer / tourist terms are
      named skips -- the port has no role selection);
    - ``multishot_class_bonus`` (194; C 38-83): NAMED SKIP -- the
      port has no role selection (the hero's role reads None, C's
      default arm: no bonus), so it is not called;
    - the race bow / quest-artifact arms (197-220): NAMED SKIP -- no
      race, no artifacts;
    - the crossbow-strength rule (223-232): a crossbow volley at
      C's human threshold (``ACURRSTR < 18``; the gnome 16 is a named
      skip -- no race) spends one extra ``rnd(multishot)`` draw --
      C's own double draw for that arm, kept so the draw stream stays
      C's;
    - the final ``rnd(multishot)`` (234), the ``quan`` clamp (235-236)
      and the ``shotlimit`` clamp (237-238).

    The ``rnd(1)`` fact of this tree (rnd.c 60-64: RND() has no
    shortcut for x == 1) is why a stack throw is NOT draw-free in C
    even when the volley comes out one -- the draw below stays at
    C's call site (the SeqRng suites count it).
    """
    multishot = 1
    if item.quan <= 1:
        return multishot
    if weapon.is_ammo(item):
        if not weapon.matching_launcher(item, wep):
            return multishot
    elif item.oclass != int(ObjClass.WEAPON):
        return multishot
    if is_confused(mon):
        return multishot  # C's Stunned term is a named skip
    weakmultishot = current_ability(mon, "dex") <= 6
    skills = mon.skills if mon.skills is not None else Skills()
    level = skills.skill[weapon.weapon_type(item)]
    if level == P_EXPERT:
        multishot += 1
        # C falls through to the skilled arm
        if not weakmultishot:
            multishot += 1
    elif level == P_SKILLED:
        if not weakmultishot:
            multishot += 1
    skill = OBJECTS[int(item.otyp)].subtyp
    if (
        multishot > 1
        and skill == -int(Skill.P_CROSSBOW)
        and weapon.ammo_and_launcher(item, wep)
        and current_ability(mon, "str") < 18
    ):
        multishot = _rnd(rng, multishot)
    multishot = _rnd(rng, multishot)
    if multishot > item.quan:
        multishot = item.quan
    if shotlimit > 0 and multishot > shotlimit:
        multishot = shotlimit
    return multishot


def endmultishot(shot: int, multishot: int, shooting: bool) -> List[MessageEvent]:
    """C: endmultishot (dothrow.c 589-601): the early-cancel line of
    the volley loop's projected-hp abort (decision 13 -- C's own loop
    keeps throwing past a dead target; the port stops when the target
    is provably dead).  C's guard ``gm.m_shot.i < gm.m_shot.n`` is
    the loop's ``shot < multishot`` -- a cancel on the last shot
    prints nothing and resets nothing; C's verbose half is always
    true here (the hero acts, not the dungeon), and its
    svc.context.mon_moving half is a named skip that never fires for
    the hero.
    """
    if shot < multishot:
        return [
            MessageEvent(
                f"You stop {'firing' if shooting else 'throwing'} after "
                f"the {shot}{ordin(shot)} "
                f"{'shot' if shooting else 'toss'}."
            )
        ]
    return []
