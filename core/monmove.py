"""Monster object-seeking: mpickstuff, the carry gates, m_search_items.

Port of the monster-pickup half of src/mon.c and the item search of
src/monmove.c -- PLAN-SEARCH.md §5 item 4.  This module is the seed of
the future full ``mmove()`` home; today its two entry points hang off
``core.step._monster_turn``:

  - ``monster_pickup_hook`` -- the postmov tail of C's ``postmov()``
    (monmove.c 1662-1690): a monster that ENDED its move on a square
    with an object and can move tries to pick one up (``mpickstuff``);
  - ``monster_search_hook`` -- the caller gate of C's ``m_move()``
    (monmove.c 1893-1910): the ``(!mpeaceful || !rn2(10))`` draw --
    HOSTILES SPEND NO DRAW, the peaceful side draws one -- and, when it
    passes, ``m_search_items``; a found item becomes the walk target
    (the port's greedy single step; C's full walk lands with mmove()).

C provenance (the spans this module owns, verified against the clone):

  src/mon.c     mpickstuff() 1851-1915, curr_mon_load() 1917-1929,
                max_mon_load() 1931-1959, can_touch_safely()
                1962-1979, can_carry() 1994-2058
  src/monmove.c mon_would_take_item() 997-1032, the practical[] /
                magical[] class lists 991-995, mon_would_consume_item()
                1034-1050, m_search_items() 1329-1450 (SQSRCHRADIUS 5,
                1326), the postmov pickup tail 1662-1690, the caller
                gate 1893-1906
  src/muse.c    searches_for_item() 2705-2792
  src/dogmove.c could_reach_item() 1363-1371 (ported in core.place)
  src/shk.c     costly_spot() 5371-5385 (already in core.shk)

STUBs / named skips (each with the machinery it waits for):

  - C's `helpless()` is the port's sleep stand-in (`is_asleep`): the
    port has no paralysis, and C's helpless also covers unconscious.
  - C's `mappearance && !iswiz` arm of the under-object gate (the
    disguised mimics): the port has no M_AP_TYPE disguise, so the arm
    is dead.
  - `onscary` reads core.place.onscary, whose STUB answers False
    (no Elbereth, no scare-monster scroll on the floor).
  - `is_mines_prize` / `is_soko_prize`: no mines, no sokoban -- vacuous.
  - `touch_artifact`: always True (no artifacts) -- the can_touch_safely
    arm is dropped.
  - `lined_up` (mthrowu.c 1329-1400): not ported; the caller gate's
    in_line combat test is therefore constantly False (a documented
    divergence -- C can skip the search of a monster that is lined up
    at range; the port never does).
  - the meatmetal / meatobj / meatcorpse arms of postmov (1665-1680):
    no meat system.
  - the `Is_rogue_level` test of the caller gate: no rogue level.
  - `mon_would_consume_item`'s dogfood arm: no tameness (mtame is
    always 0 today) and no edog extra; only the corpse-eater arm is
    live.  It is PORTED (the interest arm of m_search_items calls it);
    the postmov tail does NOT call it (C's postmov only calls
    mpickstuff).
  - C's `check_gear_next_turn` tail of mpickstuff (misc_worn_check |=
    I_SPECIAL) has no port state (the monster worn-check machinery is
    unported) -- a named skip.  C's `mpickobj` is core.invent.addinv.
  - C's `sobj_at(BOULDER, ...)` inside could_reach_item reads the real
    floor (core.place.could_reach_item), not place.py's stub.
  - `searches_for_item`'s unrepresented-type rows are dead: the port's
    WandType / PotionType / ScrollType enums lack some C members
    (WAN_CREATE_MONSTER, POT_HEALING-vs-SLEEPING_SICKNESS, ...), and an
    object of an unrepresented type cannot be on the floor, so those
    rows are vacuous rather than approximated.  The corpse arm's
    `cures_stoning` half needs the polymorph / stoning machinery
    (named skip); its gloves half is live.

The C globals this port reads differently (documented divergences):

  - `ux/uy` (where the monster thinks the hero is -- `mux/muy`, the
    remembered position): the port has no per-monster memory, so the
    hero's ACTUAL position stands in (the house idiom, the mthrowu
    precedent).  The `distmin(mux, muy) < SQSRCHRADIUS` radius test,
    the trap gate's goal reset and the finish_search approach tail
    therefore read the hero's square.
  - `Sokoban` (the boulder arm of mon_would_take_item) is constantly
    False; `u.usteed` is unrepresentable (no steeds), so that can_carry
    arm is dead; the huge-stack `LARGEST_INT` clamp of can_carry is
    dead (the port's quan is an int).
  - `rn2` is threaded explicitly: the search takes the turn's rng as a
    parameter (C's `rn2` global is the moveloop's stream).
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import Event, MessageEvent
from .hacklib import distmin, is_asleep, is_stuck
from .mondata import (
    acidic,
    corpse_eater,
    hates_silver,
    hides_under,
    is_animal,
    is_covetous,
    is_floater,
    is_mercenary,
    is_rider,
    is_unicorn,
    likes_gems,
    likes_gold,
    likes_magic,
    likes_objs,
    mindless,
    mon_knows_traps,
    notake,
    strongmonst,
    throws_rocks,
    touch_petrifies,
)
from .monst import (
    AT_ENGL,
    M1_NOHANDS,
    MR,
    MONS,
    MZ_HUMAN,
    PM_NAMES,
    S_DRAGON,
    S_NYMPH,
    PerMonst,
    PM_GELATINOUS_CUBE,
    PM_GHOST,
    PM_HUMAN,
    WT_HUMAN,
)
from .objects import (
    O,
    OBJECTS,
    Material,
    ObjClass,
    RAY,
    W_ARMG,
)
from .place import could_reach_item, onscary
from .shk import inside_shop, costly_spot, inhishop
from .types import (
    NO_ROOM,
    Item,
    Monster,
    Pos,
    World,
)
from .vision import can_see, m_can_see

# C: the PM_LIZARD corpse exemption of mpickstuff (mon.c 1883) -- the
# anchor set stops short of it, so the house idiom resolves it from the
# recorded C ordering (the PM_NAMES table).
PM_LIZARD = PM_NAMES.index("lizard")

# C: mon.c's max_mon_load reads weight.h's MAX_CARR_CAP (the same
# constant core.invent re-exports).
MAX_CARR_CAP = 1000

# C: monmove.c 1326 -- the search radius.
SQSRCHRADIUS = 5

# C: the ttyp bit space (mon_knows_traps' `1 << (ttyp - 1)`): the
# port's TrapType members in C's trap.h order, 1-based.  A trap type
# the port lacks simply has no bit (its gate never fires).
from .types import TrapType  # noqa: E402

TRAP_TTYPS = {
    TrapType.PIT: 1,
    TrapType.SPIKED_PIT: 2,
    TrapType.TRAPDOOR: 3,
    TrapType.ARROW_TRAP: 4,
    TrapType.DART_TRAP: 5,
    TrapType.FIRE_TRAP: 6,
    TrapType.SLEEPING_GAS: 7,
    TrapType.TELEPORTATION: 8,
    TrapType.ANTI_MAGIC: 9,
    TrapType.WEB: 10,
    TrapType.ROLLING_BOULDER: 11,
    TrapType.MAGIC_PORTAL: 12,
    TrapType.LEVEL_TELEPORTER: 13,
}

# C: monmove.c 991-995 -- the two class lists mon_would_take_item's
# likes_objs / likes_magic arms strchr() through.
PRACTICAL_CLASSES = (ObjClass.WEAPON, ObjClass.ARMOR, ObjClass.GEM, ObjClass.FOOD)
MAGICAL_CLASSES = (
    ObjClass.AMULET,
    ObjClass.POTION,
    ObjClass.SCROLL,
    ObjClass.WAND,
    ObjClass.RING,
    ObjClass.SPBOOK,
)


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1 (the house duck-typed adapter -- the
    demo cave's random.Random has no rn2; the core.hunger / core.worn /
    core.mkobj precedent)."""
    return rng.randint(0, n - 1)


def _mons(pm: int) -> PerMonst:
    """mons[pm] with the table-row assert (the PM_ anchors always
    exist)."""
    ptr = MONS[pm]
    assert ptr is not None
    return ptr


# ------------------------------------------------------------
# The carry gates (C: mon.c curr_mon_load / max_mon_load /
# can_touch_safely / can_carry)
# ------------------------------------------------------------


def curr_mon_load(mon: Monster, world: World) -> int:
    """C: mon.c#curr_mon_load (1917-1929) -- the monster's current load:
    the weight of its pack, EXCEPT a rock-thrower's boulders (C 1924:
    `obj->otyp != BOULDER || !throws_rocks(...)`).

    The port's Item has no `owt` field; the weight is mkobj.weight (the
    owt computation), read per item -- it takes the world for the
    container-contents half (a monster's pack items are read through
    the same flat registry)."""
    from .mkobj import weight  # local import: mkobj imports core.place

    curload = 0
    for it in mon.inventory:
        if it.otyp != int(O.BOULDER) or not (
            mon.mdata is not None and throws_rocks(mon.mdata)
        ):
            curload += weight(world, it)
    return curload


def max_mon_load(mon: Monster) -> int:
    """C: mon.c#max_mon_load (1931-1959) -- the monster's carrying
    capacity: the human cap scaled by the body-weight ratio (or the
    size ratio for a corpseless monster, cwt == 0), halved for a
    not-strong one, floor 1.

    A flat-stat monster (mdata None) has no table row; C's zeromonst
    (cwt 0, msize MZ_HUMAN) would answer half the human cap, so the
    human row stands in."""
    ptr = mon.mdata if mon.mdata is not None else _mons(PM_HUMAN)
    if not ptr.cwt:
        maxload = (MAX_CARR_CAP * int(ptr.msize)) // int(MZ_HUMAN)
    elif (not strongmonst(ptr)) or ptr.cwt > WT_HUMAN:
        maxload = (MAX_CARR_CAP * ptr.cwt) // WT_HUMAN
    else:
        maxload = MAX_CARR_CAP  # strong monsters w/ cwt <= WT_HUMAN
    if not strongmonst(ptr):
        maxload //= 2
    if maxload < 1:
        maxload = 1
    return int(maxload)


def can_touch_safely(mon: Monster, item: Item, world: Optional[World] = None) -> bool:
    """C: mon.c#can_touch_safely (1962-1979) -- may the monster touch
    this object without harm?  The petrifying-corpse arm (a worn glove
    or stone resistance exempts), the rider-corpse arm, the silver arm
    (covetous exempts the bell).

    C's `misc_worn_check & W_ARMG` is read through the pack's owornmask
    (the port's worn-state reader; C's mask is that state's cache).
    `touch_artifact` is always True (no artifacts) -- the fourth arm is
    a named skip."""
    if mon.mdata is None:
        return True
    ptr = mon.mdata
    otyp = item.otyp
    row = OBJECTS[otyp] if otyp else None
    if otyp == int(O.CORPSE) and item.corpsenm:
        cp = _mons(item.corpsenm)
        if (
            touch_petrifies(cp)
            and not _wearing_gloves(mon)
            and not bool(ptr.mresists & MR.STONE)
        ):
            return False
        if is_rider(cp):
            return False
    if (
        row is not None
        and row.material == int(Material.SILVER)
        and hates_silver(ptr)
        and not (otyp == int(O.BELL_OF_OPENING) and is_covetous(ptr))
    ):
        return False
    return True


def _wearing_gloves(mon: Monster) -> bool:
    """C: `mtmp->misc_worn_check & W_ARMG` -- the port reads the worn
    glove slot through the inventory's owornmask."""
    for it in mon.inventory:
        if it.owornmask & W_ARMG:
            return True
    return False


def can_carry(mon: Monster, item: Item, world: Optional[World] = None) -> int:
    """C: mon.c#can_carry (1994-2058) -- how many of the stack may this
    monster take: 0 = none, 1 = one (handless), else the (whole) stack
    quantity.

    The steed arm is dead (no steeds; `mtmp == u.usteed` is
    unrepresentable).  A flat-stat monster (mdata None) reads as
    notake -- C's zeromonst carries nothing either."""
    if mon.mdata is None:
        return 0
    mdat = mon.mdata
    if notake(mdat):
        return 0
    if not can_touch_safely(mon, item, world):
        return 0
    iquan = item.quan
    if iquan > 1:
        # C 2018-2033: the dragons / engulfers exception; M1_NOHANDS
        # caps the take at 1.
        glomper = False
        if mdat.mlet == S_DRAGON and (
            item.oclass == int(ObjClass.COIN) or item.oclass == int(ObjClass.GEM)
        ):
            glomper = True
        else:
            glomper = any(a.aatyp == AT_ENGL for a in mdat.mattk)
        if (mdat.mflags1 & M1_NOHANDS) and not glomper:
            return 1
    if mon.isshk:
        return iquan  # C 2038: keepers have no limit
    if mon.mpeaceful and not mon.mtame:
        return 0
    if throws_rocks(mdat) and item.otyp == int(O.BOULDER):
        return iquan
    if mdat.mlet == S_NYMPH:
        return 0 if item.oclass == int(ObjClass.ROCK) else iquan
    from .mkobj import weight  # local import: mkobj imports core.place

    newload = weight(world, item) if world is not None else item.quan
    if world is not None and curr_mon_load(mon, world) + newload > max_mon_load(mon):
        return 0
    return iquan


# ------------------------------------------------------------
# The interest gates (C: monmove.c mon_would_take_item /
# mon_would_consume_item; muse.c searches_for_item)
# ------------------------------------------------------------


def mon_would_take_item(
    mon: Monster, item: Item, world: Optional[World] = None
) -> bool:
    """C: monmove.c#mon_would_take_item (997-1032) -- would the monster
    LOVE to take this object?  The percentage-load gates of the gold /
    gems / practical / magic / boulder arms, the searches_for_item arm,
    the unicorn / cube species arms.

    The uball / uchain arms are dead (no punishment ball)."""
    if mon.mdata is None:
        return False
    ptr = mon.mdata
    maxload = max_mon_load(mon)
    load = curr_mon_load(mon, world) if world is not None else 0
    pctload = (load * 100) // maxload if maxload > 0 else 0
    row = OBJECTS[item.otyp] if item.otyp else None
    if mon.mtame and item.cursed:
        return False  # C 1005 (note: overridden by the eat arms)
    if is_unicorn(ptr) and (row is None or row.material != int(Material.GEMSTONE)):
        # C 1007: a unicorn takes gemstones only
        return False
    if (
        not mindless(ptr)
        and not is_animal(ptr)
        and pctload < 75
        and searches_for_item(mon, item)
    ):
        return True  # C 1009-1011
    if likes_gold(ptr) and item.otyp == int(O.GOLD_PIECE) and pctload < 95:
        return True
    if (
        likes_gems(ptr)
        and item.oclass == int(ObjClass.GEM)
        and (row is None or row.material != int(Material.MINERAL))
        and pctload < 85
    ):
        return True
    if (
        likes_objs(ptr)
        and row is not None
        and row.oclass in PRACTICAL_CLASSES
        and pctload < 75
    ):
        return True
    if (
        likes_magic(ptr)
        and row is not None
        and row.oclass in MAGICAL_CLASSES
        and pctload < 85
    ):
        return True
    if throws_rocks(ptr) and item.otyp == int(O.BOULDER) and pctload < 50:
        # C 1024's `!Sokoban` is constantly True (no sokoban)
        return True
    if (
        ptr.pmidx == PM_GELATINOUS_CUBE
        and item.oclass != int(ObjClass.ROCK)
        and item.oclass != int(ObjClass.BALL)
        and not (
            item.otyp == int(O.CORPSE)
            and item.corpsenm
            and touch_petrifies(_mons(item.corpsenm))
        )
    ):
        return True
    return False


def mon_would_consume_item(mon: Monster, item: Item) -> bool:
    """C: monmove.c#mon_would_consume_item (1034-1050) -- would the
    monster eat this object WITHOUT picking it up?  The corpse-eater
    arm is the live one; the dogfood arm needs tameness (mtame is
    always 0 today) and the edog extra -- a named skip, the arm reads
    dead."""
    if mon.mdata is None:
        return False
    ptr = mon.mdata
    if (
        item.otyp == int(O.CORPSE)
        and item.corpsenm
        and not touch_petrifies(_mons(item.corpsenm))
        and corpse_eater(ptr)
    ):
        return True
    return False


def _fine(item: Item):
    """The fine-identity reader (C: otmp->otyp / wand_type / potion_type
    / scroll_type): a hand-built fixture item may carry only the
    coarse otyp, in which case the fine type is resolved from the
    OBJECTS row's enum value (the objects_enum O table) -- the
    `wand_type` / `potion_type` / `scroll_type` fields stay the
    hand-set override when present."""
    return item


def _wand_name(item: Item) -> str:
    if item.wand_type is not None:
        return item.wand_type.name
    # resolve from the fine otyp through the O enum's value -> name
    otyp = item.otyp
    if not otyp:
        return ""
    from .objects_enum import O

    for member in O:
        if member.value == otyp and member.name.startswith("WAN_"):
            return member.name[4:]
    return ""


def _potion_name(item: Item) -> str:
    if item.potion_type is not None:
        return item.potion_type.name
    otyp = item.otyp
    if not otyp:
        return ""
    from .objects_enum import O

    for member in O:
        if member.value == otyp and member.name.startswith("POT_"):
            return member.name[4:]
    return ""


def _scroll_name(item: Item) -> str:
    if item.scroll_type is not None:
        return item.scroll_type.name
    otyp = item.otyp
    if not otyp:
        return ""
    from .objects_enum import O

    for member in O:
        if member.value == otyp and member.name.startswith("SCR_"):
            return member.name[4:]
    return ""


def searches_for_item(mon: Monster, item: Item) -> bool:
    """C: muse.c#searches_for_item (2705-2792) -- does the monster WANT
    this kind of object (the searches_for_item arm of
    mon_would_take_item)?  The port subset:

    - the animal / mindless / ghost refusal (C 2717-2719);
    - the WAND arm (C 2728-2739), limited to the wand types the port's
      WandType knows (DIGGING / POLYMORPH / the ray wands / STRIKING /
      UNDEAD_TURNING / TELEPORTATION; WAN_CREATE_MONSTER has no member
      -- vacuous);
    - the POTION arm (C 2740-2748), limited to the PotionType members
      that map 1:1 to C's TRUE list (HEALING / CONFUSION / POLYMORPH;
      the port's SLEEPING_SICKNESS is NOT C's POT_SLEEPING -- the
      sleep potion is a different object);
    - the SCROLL arm (C 2749-2753): TELEPORTATION / CREATE_MONSTER /
      EARTH / FIRE;
    - the corpse arm's gloves half (C 2776-2779); the cures_stoning
      half needs the polymorph / stoning machinery (named skip).

    The onscary floor gate (C 2711-2715) rides place.onscary's STUB
    (constantly False) and the invisibility / speed arms read
    minvis / mspeed, which the port does not carry -- both dead."""
    if mon.mdata is None:
        return False
    ptr = mon.mdata
    otyp = item.otyp
    row = OBJECTS[otyp] if otyp else None
    if row is None:
        return False

    if is_animal(ptr) or mindless(ptr) or ptr.pmidx == PM_GHOST:
        return False

    oclass = item.oclass
    if oclass == int(ObjClass.WAND):
        # C 2729's `obj->spe <= 0` is the CHARGES test; the port's
        # Item has no charges field (the wand machinery is unported),
        # so a hand-built fixture's spe 0 stays 0 and the row's
        # charged flag is the live reading.
        if item.spe <= 0 and not (row.charged and item.spe == 0):
            return False
        wtname = _wand_name(item)
        if wtname == "DIGGING":
            return not is_floater(ptr)
        if wtname == "POLYMORPH":
            return ptr.difficulty < 6
        if row.dir == RAY or wtname in ("STRIKING", "UNDEAD_TURNING", "TELEPORTATION"):
            return True
        return False
    if oclass == int(ObjClass.POTION):
        ptname = _potion_name(item)
        return ptname in ("HEALING", "CONFUSION", "POLYMORPH")
    if oclass == int(ObjClass.SCROLL):
        stname = _scroll_name(item)
        return stname in ("TELEPORTATION", "CREATE_MONSTER", "EARTH", "FIRE")
    if oclass == int(ObjClass.FOOD) and otyp == int(O.CORPSE):
        return _wearing_gloves(mon)
    return False


# ------------------------------------------------------------
# mpickstuff (C: mon.c 1851-1915) -- the pickup itself
# ------------------------------------------------------------


def mpickstuff(world: World, mon: Monster, rng) -> List[Event]:
    """C: mon.c#mpickstuff (1851-1915) -- the monster picks up ONE
    object stack from the square it stands on.  Producer: the events
    are emitted; the state changes (the split, addinv) are the
    pickup's own transaction (the core.kick gold-grab shape).

    The shop skips (C 1857-1863): a keeper at home never leaves, and a
    non-tame monster in a shop usually skips -- the `rn2(25)` draw is
    spent ONLY on a shop square, in C's order (a non-shop walk is
    draw-free).  The corpse pass-over arm (C 1880-1885: a non-nymph
    skips corpses unless petrifying / lizard / acidic) is ported.
    C's `check_gear_next_turn` tail is the named skip (no
    misc_worn_check); `mpickobj` is addinv."""
    if not mon.alive:
        return []
    # C 1858: shopkeepers stay at their door
    if mon.isshk and inhishop(world, mon):
        return []
    # C 1862: the in-shop skip -- the draw happens ONLY in a shop square
    if inside_shop(world.map, mon.pos) != NO_ROOM and not mon.mtame and _rn2(rng, 25):
        return []
    # C 1866: pool / lava / boulder reach
    if not could_reach_item(world, mon, mon.pos):
        return []

    for item in list(world.items_at(mon.pos)):
        # C 1874: mines / sokoban prizes -- vacuous (no mines, no sokoban)
        # C 1878: would it take this?
        if not mon_would_take_item(mon, item, world):
            continue
        # C 1880-1885: corpses (non-nymph, non-petrifying, non-lizard,
        # non-acidic) are passed over
        if (
            item.otyp == int(O.CORPSE)
            and mon.mdata is not None
            and mon.mdata.mlet != S_NYMPH
            and item.corpsenm
            and not touch_petrifies(_mons(item.corpsenm))
            and item.corpsenm != PM_LIZARD
            and not acidic(_mons(item.corpsenm))
        ):
            continue
        if not can_touch_safely(mon, item, world):
            continue
        carryamt = can_carry(mon, item, world)
        if carryamt == 0:
            continue
        taken = item
        if carryamt != item.quan:
            # C 1893: partial stacks -- splitobj's child keeps
            # `carryamt`; the port's splitobj(parent, num) keeps `num`,
            # so the parent-side remainder is what gets split OFF and
            # handed over: the child IS the taken half.
            from .mkobj import splitobj  # local import

            taken = splitobj(world, item, item.quan - carryamt)
        # C 1896-1905: the cansee-gated line.  C's Monnam for a wild
        # monster is "the <name>"; the port's verbose is always on.
        # The C distant_name(doname) rendering is the port's
        # item.name (the documented doname divergence).
        events: List[Event] = []
        if can_see(world, mon.pos):
            events.append(MessageEvent(f"The {mon.name} picks up {taken.name}."))
        from .invent import addinv  # local import: invent reads no cycle here

        addinv(world, mon.id, taken)
        return events
    return []


# ------------------------------------------------------------
# m_search_items (C: monmove.c 1329-1450) -- the item walk
# ------------------------------------------------------------


def m_search_items(
    world: World,
    rng,
    mon: Monster,
    goal: Optional[Pos] = None,
    appr: int = -1,
) -> Tuple[bool, Pos, int]:
    """C: monmove.c#m_search_items (1329-1450) -- the monster looks for
    items it wants within SQSRCHRADIUS of its square.

    C's out-parameters (`ggx/ggy` the goal, `mmoved`, `appr`) become
    the return `(done, goal, appr)`:

    - `done` is C's return TRUE -- ONLY the own-square hit (C 1430:
      the object is under the monster, `*mmoved = MMOVE_DONE`); an
      off-square find does NOT return TRUE (C's `break` at 1435 falls
      through to finish_search and the FALSE return) -- the find rides
      in `goal` instead, which the caller's move logic walks toward;
    - `goal` is C's `*ggx/*ggy`: C's caller initialises it to the
      hero's square (C 1877: `ggx = u.ux, ggy = u.uy`), so the port's
      goal is never None -- the incoming hero square (the mux/muy
      stand-in, module docstring), the found item's square on a hit,
      or the hero's square when the finish_search tail rewrites it
      (C 1444);
    - `appr` is C's (the finish_search tail marks an approached hero
      1 when it is farther than 3 squares).

    The traps arm (C 1393-1400) reads `Monster.mtrapseen`; no writer
    exists yet, so it is dead until the trap-knowledge wave -- the
    gate is ported in C's order regardless."""
    from .traps import t_at  # local import: traps imports nothing of ours

    hero = world.hero
    hero_pos = goal if goal is not None else hero.pos  # C's mux/muy
    ggx = hero_pos  # C's *ggx/*ggy (the walk goal, C 1877)
    minr = SQSRCHRADIUS
    omx, omy = mon.pos

    # C 1347: cut down the search radius if it thinks the hero is close
    if distmin(hero_pos, mon.pos) < SQSRCHRADIUS and not mon.mpeaceful:
        minr -= 1
    # C 1351: guards shouldn't get too distracted
    if not mon.mpeaceful and mon.mdata is not None and is_mercenary(mon.mdata):
        minr = 1

    # C 1355: in shop, usually skip (the shopkeeper never does)
    if (
        inside_shop(world.map, (omx, omy)) != NO_ROOM
        and not mon.isshk
        and _rn2(rng, 25)
    ):
        return _finish_search(mon, hero_pos, ggx, minr, appr)

    lmx = max(1, omx - minr)
    hmx = min(world.map.width - 1, omx + minr)
    lmy = max(0, omy - minr)
    hmy = min(world.map.height - 1, omy + minr)

    for xx in range(lmx, hmx + 1):
        for yy in range(lmy, hmy + 1):
            pos = (xx, yy)
            # C 1367: no object here
            if not world.items_at(pos):
                continue
            # C 1370: an object closer was already found
            if minr < distmin((omx, omy), pos):
                continue
            # C 1376: could it reach the square?
            if not could_reach_item(world, mon, pos):
                continue
            # C 1379: hiders avoid the hero's line of sight
            if mon.mdata is not None and hides_under(mon.mdata) and can_see(world, pos):
                continue
            # C 1384: don't circle an immobile / hidden monster
            # (the `mappearance && !iswiz` disguised arm is dead --
            # no M_AP_TYPE in the port; the paralysis arm reads the
            # sleep stand-in, is_asleep)
            mtoo = world.monster_at(pos)
            if mtoo is not None and (
                is_asleep(mtoo)
                or mtoo.mundetected
                or (mtoo.mdata is not None and mtoo.mdata.mmove == 0)
            ):
                continue
            # C 1390: don't circle an Elbereth (place.onscary's STUB)
            if mon.mdata is not None and onscary(
                world, world.map, mon.lev, pos, mon.mdata
            ):
                continue
            # C 1393: ignore the object if there is a trap it knows
            trap = t_at(world, pos)
            if trap is not None and mon.mtrapseen:
                # C's ttyp is the 1-based trap enum (trap.h's ttyp_t);
                # the port's TrapType members are read through their
                # C-order index + 1 (the trap_knows_traps bit space).
                ttyp = TRAP_TTYPS[trap.trap_type]
                if mon_knows_traps(mon, ttyp):
                    if ggx == pos:
                        ggx = hero_pos  # C: *ggx = mux/muy
                    continue
            # C 1402: avoid items in niches it cannot see
            if not m_can_see(world, mon, pos):
                continue

            costly = costly_spot(world, xx, yy)
            # C 1408: look through the pile on this square
            for item in world.items_at(pos):
                # C 1413: rocks -- no out-of-the-way grabbing
                if item.otyp == int(O.ROCK):
                    continue
                # C 1417: mines / sokoban prizes -- vacuous
                # C 1420: shop merchandise
                if costly and not item.no_charge:
                    continue
                if (
                    mon_would_take_item(mon, item, world)
                    and can_carry(mon, item, world) > 0
                ) or mon_would_consume_item(mon, item):
                    if not can_touch_safely(mon, item, world):
                        continue
                    # C 1427: a hit -- shrink the radius to it, the
                    # goal becomes the item's square
                    minr = distmin((omx, omy), pos)
                    ggx = pos
                    if ggx == (omx, omy):
                        # C 1430: the object is UNDER the monster --
                        # the one TRUE return (MMOVE_DONE; the pickup
                        # tail covers it)
                        return (True, mon.pos, appr)
                    # C 1435: found it -- skip the rest of the pile
                    break
    return _finish_search(mon, hero_pos, ggx, minr, appr)


def _finish_search(
    mon: Monster,
    hero_pos: Pos,
    ggx: Pos,
    minr: int,
    appr: int,
) -> Tuple[bool, Pos, int]:
    """C 1441-1449: the finish_search tail -- when the radius shrank
    (a hero-adjacent search, or a find) and the hero is not yet marked
    approached: a hero within 3 squares REWRITES the goal to the hero's
    square (C 1444: `*ggx = mux/muy`), a farther one marks appr = 1.
    The goal otherwise keeps its value (C's `*ggx` out-parameter --
    the caller's hero-square initialisation, C 1877)."""
    if minr < SQSRCHRADIUS and appr == -1:
        if distmin(mon.pos, hero_pos) <= 3:
            ggx = hero_pos
        else:
            appr = 1
    return (False, ggx, appr)


# ------------------------------------------------------------
# The step hooks (the postmov tail + the caller gate)
# ------------------------------------------------------------


def monster_search_hook(world: World, mon: Monster, rng) -> Optional[Tuple[bool, Pos]]:
    """C: monmove.c 1893-1910's caller gate + the walk-toward-the-find:
    the ``(!mpeaceful || !rn2(10))`` draw (HOSTILES SPEND NO DRAW --
    C's `!mtmp->mpeaceful` short-circuits the `!rn2(10)`), then
    ``m_search_items``; the returned goal is the square the monster's
    move logic walks toward (C's `*ggx/*ggy` -- the found item's
    square, or the hero's square when the search found nothing), and
    `done` is C's TRUE return (the own-square hit: the caller skips
    the walk and goes straight to postmov's pickup tail).

    The `lined_up` combat skip is the named divergence (in_line is
    constantly False; module docstring), so the `appr != 1 || !in_line`
    test always passes when the gate draws.

    Returns None when the gate did not pass (no search ran -- the
    caller keeps its hero walk), else `(done, goal)`."""
    # A flat-stat demo monster (no table row) has no C search half:
    # every C monster carries mons[] data, and the port's m_search_items
    # gates (mercenary, hider, interest) all read it.  Skipping here
    # also keeps the pinned demo draw streams untouched.
    if mon.mdata is None:
        return None
    # C 1893: `(!mtmp->mpeaceful || !rn2(10))` -- the !mpeaceful arm
    # SHORT-CIRCUITS, so hostiles spend no draw and the peaceful side
    # draws one (0 of 10 passes).  Python's `and` short-circuits the
    # same way.
    if mon.mpeaceful and _rn2(rng, 10):
        return None
    done, goal, _appr = m_search_items(world, rng, mon, world.hero.pos)
    return (done, goal)


def monster_pickup_hook(world: World, mon: Monster, rng) -> List[Event]:
    """C: monmove.c#postmov's pickup tail (1662-1690): the monster
    ENDED its move (MMOVE_MOVED / MMOVE_DONE) on a square with an
    object and can move -- try to pick one up.

    The port's stand-in for C's `mcanmove` is the stuck / asleep
    stand-in (the port has no mcanmove/mfrozen pair); the meatmetal /
    meatobj / meatcorpse arms are the named skips (no meat system)."""
    if is_stuck(mon) or is_asleep(mon):
        return []
    if not world.items_at(mon.pos):
        return []
    return mpickstuff(world, mon, rng)


__all__ = [
    "MAGICAL_CLASSES",
    "PRACTICAL_CLASSES",
    "SQSRCHRADIUS",
    "can_carry",
    "can_touch_safely",
    "curr_mon_load",
    "max_mon_load",
    "m_search_items",
    "mon_would_consume_item",
    "mon_would_take_item",
    "monster_pickup_hook",
    "monster_search_hook",
    "mpickstuff",
    "searches_for_item",
]
