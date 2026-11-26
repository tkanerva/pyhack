"""The hero's throw: the single-shot path of src/dothrow.c (PLAN-THROW.md
phase B).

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
- ``throw_obj`` (86-293): the single-shot half -- the refusals in C's
  order, the split, the slot clear, the line, the flight (the
  multishot block, C 171-260, is phase C's: the count is fixed at 1);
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
- ``tmiss`` (2006-2023): the miss line + the 1/3 wake;
- ``omon_adj`` (1968-2003): the target's size / sleep / immobilized /
  object adjustments;
- ``throwit_return`` (1460-1466): folded into the returns (decision 4
  -- the value IS the exit).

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
  a one-shot throw (its "You throw N X." line is the multishot /
  shotlimit feedback); the port prints the drop family's cousin line
  so the turn is visible in the log.  With a ``shotlimit`` > 0 the C
  line ("You throw 1 dagger.") stands in for it.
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

from typing import List, Optional, Tuple

from . import invent, mkobj, weapon, wield
from .bhit import BhitType, bhit
from .drop import canletgo, flooreffects
from .events import DamageEvent, Event, MessageEvent, StatusEvent
from .hacklib import distmin, is_stuck
from .mondata import nohands, notake, throws_rocks
from .monst_defs import MZ_MEDIUM
from .objects import ObjClass, ObjType, Skill
from .rules import current_ability
from .types import DamageType, Item, Monster, World, is_pool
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
            return (
                "You are physically incapable of throwing or shooting anything."
            )
        if nohands(mon.mdata):
            return "You cannot throw or shoot without hands."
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
    value (decision 12 / §5.15 -- values, not globals).  Phase B fixes
    the multishot count at 1, so the limit clamps nothing yet; what
    reaches through is the message C prints for a prefixed throw
    ("You throw 1 dagger.").  Phase C wires the prefix in the console
    and the multishot block in throw_obj.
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
    """C: throw_obj (dothrow.c 86-293), the single-shot half (phase B):
    the refusals in C's order, the split, the slot clear, the line,
    the flight.

    The multishot block (C 171-260: the skill / role / race /
    crossbow rules and the ``rnd(multishot)`` draw) is phase C's; until
    then the count is 1 and ``shotlimit`` clamps nothing.  C's
    unsplit_stack restore (288-292) is unreachable: every refusal
    above the split leaves the stack whole, and the direction is
    resolved by the console before the command runs (see dothrow).
    The named skips inside the span are in the module docstring.

    The slot clear is C's order (drop.py's in-pack form): the setu*
    writers (the only writers) run while the item is still in the
    pack, BEFORE the line and the freeinv -- the split child carries
    no mask (splitobj's owornmask == 0), so a counted throw leaves the
    parent's slot alone.  C's ``remove_worn_item`` clears the three
    weapon slots; the W_ARMOR / W_ACCESSORY item was refused by
    canletgo above.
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
    # C 171-260: the multishot block -- phase C; the count is 1
    line: Optional[str] = None
    if shotlimit > 0:
        # C 263-268: the prefixed throw's line (multishot == 1 here)
        line = f"You throw 1 {item.name}."
    if item.quan > 1:
        # C 271-273: one off the stack (the child is free; the parent
        # keeps its letter and the rest)
        flyer = mkobj.splitobj(world, item, 1)
    else:
        flyer = item
        # C 275-279: the slot clear (in-pack form, C's order)
        if flyer.owornmask & W_WEP:
            wield.setuwep(world, mon, None)
        if flyer.owornmask & W_SWAPWEP:
            wield.setuswapwep(world, mon, None)
        if flyer.owornmask & W_QUIVER:
            wield.setuqwep(world, mon, None)
    if line is None:
        # the port's single-shot line (divergence, module docstring):
        # after the slot clear, so it has no "(weapon in hand)" tail
        line = f"You throw the {invent.doname(mon, flyer)}."
    # C 280-284: the flight (freeinv first -- the item is loose the
    # moment it leaves the chain)
    invent.freeinv(world, mon.id, flyer)
    events: List[Event] = [MessageEvent(line)]
    events += throwit(world, mon, flyer, dx, dy, dz, rng)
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
        hit_events, gone = throwit_mon_hit(world, mon, item, flight.target, rng)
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
    """
    return thitmonst(world, mon, target, item, rng)


def thitmonst(
    world: World,
    mon: Monster,
    target: Monster,
    item: Item,
    rng,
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
            events += tmiss(item, target, True, rng)
        return events, False
    if item.otyp == int(O.HEAVY_IRON_BALL) or item.otyp == int(O.BOULDER):
        # C 2291-2312: the ball and the boulder (the exercise(A_STR)
        # half is named -- no skill exercise in the port)
        if tmp >= dieroll:
            events += _hit_line(mon, target, item, rng)
        else:
            events += tmiss(item, target, True, rng)
        return events, False
    # C 2314-2359: the egg / cream pie / venom / potion / befriend /
    # guaranteed_hit arms -- phases E/F (the breakage and the effect
    # systems); the port's answer is C's final else
    events += tmiss(item, target, True, rng)
    return events, False


def _hit_line(
    mon: Monster, target: Monster, item: Item, rng
) -> List[Event]:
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
) -> List[Event]:
    """C: tmiss (dothrow.c 2006-2023): the miss line + the wake roll.

    C's canseemon / M_AP_TYPE halves (the "it" vs "the goblin" wording
    for a mimic or an unseen target) are out -- no mimic in the port,
    so the line is C's ``miss()`` shape: "The X misses the Y."  (The
    name is ``mshot_xname``'s fragment, whose volley-ordinal half is
    phase C's.)

    The wake (2020-2021): C draws ``rn2(3)`` unconditionally when
    maybe_wakeup and wakes the target on the 1/3; the draw stays in
    C's position (the SeqRng suites count it), the state change rides
    the StatusEvent (the "wake" effect -- rules._apply_status_event
    clears the sleep counter; C's wakeup anger / mavenge bookkeeping
    is named).
    """
    name = invent.mshot_xname(item)  # phase B: no volley -- the plain name
    # C's miss() shape: The(missile) ... mon_nam(mon) -- "the Goblin"
    events: List[Event] = [MessageEvent(f"The {name} misses the {target.name}.")]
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
            events.append(
                StatusEvent(target=target.id, effect="unstick", duration=0)
            )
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
    "dothrow",
    "ok_to_throw",
    "omon_adj",
    "throw_obj",
    "throw_ok",
    "throwit",
    "throwit_mon_hit",
    "thitmonst",
    "tmiss",
]
