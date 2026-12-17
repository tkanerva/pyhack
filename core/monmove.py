"""Monster walking and object-seeking: mmove, mfndpos, mpickstuff.

Port of C's ``m_move()`` (src/monmove.c 1716-2077), the candidate scan
``mfndpos`` / ``mon_allowflags`` (src/mon.c) and the monster-pickup
half of src/mon.c -- the full-mmove wave (Wave 61) on the seed of
Wave 60 (PLAN-SEARCH.md §5 item 4).  ``mmove`` is the entry point
``core.step._monster_turn`` runs for a typed monster; the two hooks
hang off it / the step's wander tail:

  - ``mmove`` -- C's ``m_move()``: the approach computation
    (1859-1880), the item search hook (1893-1910), the candidate scan
    + selection loop (1920-1985), the post-move gates (1988-2015),
    the move + the postmov door arm (1519-1621) and the pickup tail;
  - ``monster_pickup_hook`` -- the postmov tail of C's ``postmov()``
    (monmove.c 1662-1690): a monster that ENDED its move on a square
    with an object and can move tries to pick one up (``mpickstuff``);
  - ``monster_search_hook`` -- the caller gate of C's ``m_move()``
    (monmove.c 1893-1910): the ``(!mpeaceful || !rn2(10))`` draw --
    HOSTILES SPEND NO DRAW, the peaceful side draws one -- and, when it
    passes, ``m_search_items``; the returned goal becomes the walk
    target (C's ``*ggx/*ggy``) and the finish tail may rewrite appr.

C provenance (the spans this module owns, verified against the clone):

  src/mon.c     mpickstuff() 1851-1915, curr_mon_load() 1917-1929,
                max_mon_load() 1931-1959, can_touch_safely()
                1962-1979, can_carry() 1994-2058, mon_allowflags()
                2068-2131, mfndpos() 2144-2387, meatbox() 1358-1387,
                m_consume_obj() 1397-1458, meatmetal() 1468-1534,
                meatobj() 1538-1654, meatcorpse() 1661-1727
  src/monmove.c m_move() 1716-2077, the approach computation
                1859-1880, the selection loop 1927-1985, the
                post-move gates 1988-2015, postmov()'s door arm
                1519-1621, mon_would_take_item() 997-1032, the
                practical[] / magical[] class lists 991-995,
                mon_would_consume_item() 1034-1050, m_search_items()
                1329-1450 (SQSRCHRADIUS 5, 1326), the postmov pickup
                tail 1662-1690, the caller gate 1893-1906
  src/muse.c    searches_for_item() 2705-2792
  src/trap.c    m_harmless_trap() 1106-1190 (the live subset)
  src/dogmove.c could_reach_item() 1363-1371 (ported in core.place)
  src/shk.c     costly_spot() 5371-5385 (already in core.shk)

STUBs / named skips (each with the machinery it waits for):

  - C's `helpless()` is the port's sleep stand-in (`is_asleep`): the
    port has no paralysis, and C's helpless also covers unconscious.
  - C's `mm_aggression` / `mm_2way_aggression` (mon.c 2392-2452):
    dead -- the aggression rows are the zombie-maker-vs-zombie-form
    pair (no zombie machinery) and the purple-worm-vs-shrieker pair
    (no worms), so `ALLOW_M` is never set by them; the ALLOW_M bit
    the port produces comes only from the confused flag's ALLOW_ALL
    and the pet (mtame) arm.  `m_move_aggress` / `mattackm` /
    `m_move_aggress` / `mattackm` / `mdisplacem` LANDED with Wave 62
    (core.mhitm); the return-attack accumulator gate reads
    `Monster.movement`, which `refill_movement` (Wave 63, this module)
    refills once per round -- `mcalcmove` (mon.c 1126-1168) is ported
    here, the MSLOW/MFAST/steed arms named-skipped.
  - C's `m_balks_at_approaching` (monmove.c 1180-1224) is named-skipped
    as a whole: its live half needs `ranged_attk_available` (a STUB in
    core.mhitu) and the monster-wielded-weapon arms (launcher+ammo /
    polearm / autoreturn).  appr starts at C's 1859 value and keeps it
    through the 1867-1874 arms; the -1 (keep-away) and -2 (preferred
    range) outcomes are not produced.  The leppie_avoidance arm
    (1876) is dead (no leprechauns) and the can_track arm (1882-1890)
    has no port tracking state.
  - C's special-move arms of m_move: the dog_move PET arm (1774-1777)
    LANDED with Wave 73 (`dog_move` / `dog_goal` / `dogfood` / the
    eat-and-carry subset below), the covetous ATTACK arm (1780-1805)
    LANDED with Wave 74 (`_covetous_intruder` below) and the
    shk/gd/pri arm (1808-1829) LANDED with Wave 75 (the dispatch below;
    `shk_move` lives in core.shk, `pri_move` / `move_special` in
    core.priest -- the gd / vault-guard disjunct is DEAD: the port's
    Monster has no isgd field and there are no vaults) and the tengu
    teleport arm (1843-1851) LANDED with Wave 76 (the dispatch below;
    `rloc` / `rloc_to` / `rloc_pos_ok` / `mnexto` live in
    core.teleport -- C's `tele_restrict` gate is DEAD: no
    noteleport_level).
  - C's worm / boulder / dig / garlic / bars / region / sanctuary arms
    of the selection block (1941-1946, 1955-1967, 2041-2047) and of
    mfndpos: no worms, no boulders, no digging, no garlic, no iron
    bars, no regions.  The unicorn avoid arm reads `noteleport_level`
    (no such level) -- the NOTONL flag it sets is therefore never
    consulted (mfndpos's NOTONL gate is dead).
  - `m_move`'s trapped-monster mintrap head (1735-1744) LANDED with
    Wave 72 (the head runs core.traps.mintrap -- the port's counter
    model replaces C's persistent mtrapped / rn2(40) escape lottery;
    the named skips are in core.traps.mintrap's docstring).  C's
    postmov mintrap (1509) stays the port's check_traps (the 30%
    stand-in).  `itsstuck` (1989) reads the port's stuck stand-in.
  - the meat system (postmov 1662-1690's meatmetal / meatobj /
    meatcorpse arms) LANDED with Wave 70 (below); what is NOT ported of
    it: `finish_meating` (its live readers are the mimic disguise and
    the dog meal, both named skips -- `Monster.meating` is stock and
    ticked, nothing else reads it), `meatbox`'s ICE_BOX / floor-effects
    half (the contents spill to the floor through the port's
    `flooreffects` / `place_object`; C's icebox rot is the cold-future
    wave), the `polyfood` / `mlevelgain` / `slimer` / `deadmimic` /
    `quickmimic` arms of `m_consume_obj` (no polymorph, no grow_up,
    no mimic machinery -- the `mstoning` and `mhealup` arms and the
    weight heal ARE live), `revive_corpse` (no Rider revival),
    `mon_givit` (no gift arm), the pyrolisk-egg explode (the egg's
    corpsenm is never set to PM_PYROLISK -- typed eggs are later),
    `touch_artifact` (always True -- no artifacts; the standing skip),
    `is_mines_prize` / `is_soko_prize` (vacuous, the standing note).
  - C's `mappearance && !iswiz` arm of the under-object gate (the
    disguised mimics): the port has no M_AP_TYPE disguise, so the arm
    is dead.
  - C's postmov MKoT disarm (1538-1547, `btrapped &&
    has_magic_key(mtmp)`) is DEAD -- no artifacts (artifact.c 2790,
    the Master Key of Thievery row).  The UNLOCK arm (1554-1575) and
    the UNLOCKDOOR half of `mon_allowflags` / `m_move`'s `can_unlock`
    (1768-1769) LANDED with Wave 77 (`monhaskey` below; the
    iswiz disjunct is dead -- no wizard-of-Yendor fixture; the
    is_rider disjunct is live for a real Rider).  The trapped-door
    sub-arms of the unlock / open / smash arms (C 1560-1562 /
    1578-1580 / 1602-1604, `mb_trapped`) stay named skips: the port
    has no trapped-door monster explosion (no `Monster.mstun`, no
    monster `wake_nearto`).
  - `onscary` reads core.place.onscary, whose STUB answers False
    (no Elbereth, no scare-monster scroll on the floor).
  - `is_mines_prize` / `is_soko_prize`: no mines, no sokoban -- vacuous.
  - `touch_artifact`: always True (no artifacts) -- the can_touch_safely
    arm is dropped.
  - the caller gate's in_line combat test (1894-1897) LANDED:
    `lined_up` itself lives in core.mthrowu (1329-1401, ported
    earlier); the gate reads it through `m_lined_up` and C's range
    term (`throws_rocks ? 20 : ACURRSTR / 2 + 1`).  C reads
    `gy.youmonst.data` for the throws_rocks arm -- the HERO's row (a
    C quirk: the monster is the one throwing rocks); the port reads
    the hero's flat `ustr` (the standing ACURRSTR rule, core.kick's
    precedent, no STR18 wrapping).  The boulder-ignoring arms of
    `m_lined_up` (1381-1392) are their own named skips in mthrowu.
  - the `Is_rogue_level` test of the caller gate: no rogue level.
  - `mon_would_consume_item`'s dogfood arm (C 1044-1047) LANDED
    with Wave 93 (the SKIP_AUDIT §1 #3 close): `world` + `rng` are
    threaded through (dogfood spends the obj_resists(0, 95) lottery),
    C's `has_edog()` is the port's `dogmove.has_edog(mon)` /
    `Monster.edog is not None` and C's `EDOG(mtmp)->hungrytime <=
    svm.moves` reads `Edog.hungrytime <= world.turn`.  The arm is
    LIVE only through the direct m_search_items callers -- C's own
    m_move routes a pet to dog_move (1774-1777) BEFORE the search
    gate, so a pet never reaches the search in C or in the port.
  - the pet's own state: Waves 78-82 landed the edog half --
    Edog.hungrytime / mhpmax_penalty / apport / whistletime /
    ogoal / dropdist / droptime behind ``Monster.edog``, plus
    Monster.meating, dogmove.dog_hunger /
    dog_invent / dog_eat / best_target / pet_ranged_attk and the
    initedog seeds (core.tame).  The catchup machinery LANDED with
    the catchup wave (PLAN-CATCHUP.md): `set_mon_lastmove` /
    `update_mlstmv` / `mon_catchup_elapsed_time` (dog.c 630-727) --
    the level-revisit hook is core.stairs' getlev half.  The
    tracking wave LANDED (PLAN-TRACK.md): the `mtrack` memory
    (`Monster.mtrack` + `mon_track_add` / `mon_track_clear` /
    `can_track`) with the m_move goal rewrite (1882-1890) and the
    backtracking lottery (1961-1967); the hero's footprint track is
    core.track.  Still unported of C's dog code: the leash arms (no
    leash) and `mon_arrive`'s migration half (no migrating
    monsters).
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

from .events import Event, MessageEvent, MonsterStoneEvent
from .hacklib import dist2, distmin, is_asleep, is_blind, is_stuck
from .mondata import (
    acidic,
    amorphous,
    corpse_eater,
    flesh_petrifies,
    hates_silver,
    hides_under,
    is_animal,
    is_covetous,
    is_floater,
    is_giant,
    is_mercenary,
    is_rider,
    is_unicorn,
    likes_gems,
    likes_gold,
    likes_magic,
    likes_objs,
    metallivorous,
    mindless,
    mon_knows_traps,
    nohands,
    notake,
    passes_walls,
    resists_ston,
    slimeproof,
    strongmonst,
    throws_rocks,
    touch_petrifies,
    unique_corpstat,
    vegan,
    verysmall,
)
from .monst import (
    AT_ENGL,
    M1_NOEYES,
    M1_NOHANDS,
    MR,
    MONS,
    MZ_HUMAN,
    PM_NAMES,
    S_BAT,
    S_DRAGON,
    S_LIGHT,
    S_NYMPH,
    PerMonst,
    PM_GELATINOUS_CUBE,
    PM_GHOST,
    PM_HUMAN,
    PM_STALKER,
    WT_HUMAN,
)

# C: monmove.c 1843's PM_TENGU -- the anchor lives in core.mondata_data
# (the standing PM-anchor lesson: not every PM_ is re-exported by core.monst)
from .mondata_data import PM_TENGU  # noqa: E402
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
    DoorMask,
    Item,
    Monster,
    Pos,
    World,
    is_door,
    you,
)
from .vision import can_see, m_can_see, m_can_see_u, recalc_block_point
from .worn import is_metallic, is_rustprone  # C: worn imports nothing of ours

# C: permonst.h 80 -- NORMAL_SPEED (the m_move_aggress return-attack
# accumulator's spend unit, monmove.c 2105-2117); core.monst_defs owns
# the constant (the experience.py precedent).
from .monst_defs import NORMAL_SPEED  # noqa: E402  (import-after-use order)

# C: the PM_LIZARD corpse exemption of mpickstuff (mon.c 1883) -- the
# anchor set stops short of it, so the house idiom resolves it from the
# recorded C ordering (the PM_NAMES table).
PM_LIZARD = PM_NAMES.index("lizard")

# C: mon.c meatmetal's PM_RUST_MONSTER tests (1482 / 1489) and the
# mhealup macro's PM_NURSE (obj.h 326) -- the same anchor-set gap (the
# standing PM-names lesson).
PM_RUST_MONSTER = PM_NAMES.index("rust monster")
PM_NURSE = PM_NAMES.index("nurse")

# C: mon.c's max_mon_load reads weight.h's MAX_CARR_CAP (the same
# constant core.invent re-exports).
MAX_CARR_CAP = 1000

# C: hack.h 1338-1342 -- the m_move() return codes.  The port's
# ``mmove`` returns the same integers (the step caller reads them).
MMOVE_NOTHING = 0
MMOVE_MOVED = 1
MMOVE_DIED = 2
MMOVE_DONE = 3
MMOVE_NOMOVES = 4

# C: mfndpos.h -- the allowflags bit space (the live subset only; the
# dead bits -- ALLOW_TM / ALLOW_BARS / ALLOW_DIG / NOGARLIC -- are not
# set by any ported arm, so they get no constant).
ALLOW_MDISP = 0x1000  # can displace a monster out of its way
ALLOW_TRAPS = 0x20000  # can enter traps
ALLOW_U = 0x40000  # can attack you
ALLOW_M = 0x80000  # can attack other monsters
ALLOW_ALL = ALLOW_U | ALLOW_M | ALLOW_TRAPS  # C: mfndpos.h 15
NOTONL = 0x200000  # avoids the direct line to you (dead -- no unicorn
# level flag to set it through)
OPENDOOR = 0x400000  # opens closed doors
UNLOCKDOOR = 0x800000  # unlocks locked doors (the monhaskey half)
BUSTDOOR = 0x1000000  # breaks any doors
ALLOW_ROCK = 0x2000000  # pushes rocks (dead -- no boulders)
ALLOW_WALL = 0x4000000  # walks through walls
ALLOW_SANCT = 0x20000000  # enters temples (dead -- no sanctuary check)
ALLOW_SSM = 0x40000000  # ignores scare monster (onscary's STUB)

# C: monmove.c 1326 -- the search radius.
SQSRCHRADIUS = 5

# C: the ttyp bit space (mon_knows_traps' `1 << (ttyp - 1)`).  The table
# itself lives in core.traps (the trap writers read it too); re-exported
# here for the three trap-knowledge gates below.
from .traps import TRAP_TTYPS  # noqa: E402,F401  (re-export; the local

# imports inside the search / mfndpos arms keep the runtime cycle clear)
from .types import TrapType  # noqa: E402,F401  (the harmless-trap table

# and the search gates read it; was imported alongside the old table)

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


def mon_would_consume_item(
    mon: Monster, item: Item, world: Optional[World] = None, rng=None
) -> bool:
    """C: monmove.c#mon_would_consume_item (1034-1050) -- would the
    monster eat this object WITHOUT picking it up?

    C's two arms, in C's order: the corpse-eater arm (1040-1042) and
    the dogfood arm (1044-1047, Wave 93's SKIP_AUDIT §1 #3 close):
    ``mtame && has_edog && (ftyp = dogfood(mtmp, otmp)) < MANFOOD &&
    (ftyp < ACCFOOD || EDOG(mtmp)->hungrytime <= svm.moves)``.  The
    dogfood call spends C's obj_resists(0, 95) lottery, so the arm
    needs the turn's `rng`; C's `has_edog()` is the port's
    `dogmove.has_edog(mon)` (C's comment: "not guardian angel") and
    C's `svm.moves` is the port's `world.turn`.  C's `ftyp` short-
    circuit order is kept verbatim: the MANFOOD rejection costs NO
    die beyond dogfood's own, and the hungrytime test runs ONLY for
    an ACCFOOD rank (the `ftyp < ACCFOOD` disjunct).  The `world` /
    `rng` defaults keep a world-free caller (the corpse-eater arm
    needs neither) working."""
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
    # C 1044-1047: the dogfood arm (Wave 93)
    if world is None or rng is None or not mon.mtame:
        return False
    from .dogmove import MANFOOD, ACCFOOD, dogfood, edog, has_edog

    if not has_edog(mon):
        return False
    ftyp = dogfood(world, mon, item, rng)
    if ftyp >= MANFOOD:
        return False
    if ftyp < ACCFOOD:
        return True
    # ftyp == ACCFOOD: C's `EDOG(mtmp)->hungrytime <= svm.moves`
    return edog(mon).hungrytime <= world.turn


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

    The traps arm (C 1393-1400) reads `Monster.mtrapseen`, whose
    writers landed with Wave 69 (core.traps.mons_see_trap and the
    check_traps trigger arm -> core.mondata.mon_learns_traps), so the
    gate is live for a monster that has seen a trap -- the gate is
    ported in C's order regardless.

    The pile's interest test (C 1423-1426) runs BOTH gates: the
    take-half (mon_would_take_item + can_carry) and the consume-half
    (mon_would_consume_item, whose dogfood arm -- Wave 93 -- spends
    the turn's rng through dogfood's obj_resists lottery)."""
    from .traps import t_at  # local import: traps imports nothing of ours

    hero = world.hero
    # C's mux/muy (the hero's remembered position -- the port's
    # standing stand-in is the hero's ACTUAL square) and C's *ggx/*ggy
    # (the walk goal) are SEPARATE: the tracking wave's arm (C
    # 1882-1890) rewrites ggx BEFORE the gate, and the search reads
    # mux/muy for the radius test (1347) and the finish rewrite
    # (1444).  The `goal` parameter is the incoming ggx; hero_pos
    # stays the hero's square.
    hero_pos = hero.pos  # C's mux/muy (the standing stand-in)
    ggx = goal if goal is not None else hero_pos  # C's *ggx/*ggy (1877)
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
                ) or mon_would_consume_item(mon, item, world, rng):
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
# The meat system (C: mon.c meatbox / m_consume_obj / meatmetal /
# meatobj / meatcorpse; the postmov arms monmove.c 1662-1690)
# ------------------------------------------------------------


# C: mon.c 1389-1391's mstoning(obj) macro -- an ofood whose subject is
# a monster that petrifies on touch (the cockatrice corpse / egg).
# C: obj.h 318's ofood(o): CORPSE || EGG || TIN.


def _ofood(item: Item) -> bool:
    return item.otyp in (int(O.CORPSE), int(O.EGG), int(O.TIN))


def _mstoning(item: Item) -> bool:
    """C: the mstoning macro (mon.c 1389-1391)."""
    from .mkobj import is_ismnum  # local import: mkobj reads no cycle

    if not _ofood(item):
        return False
    if not is_ismnum(item.corpsenm):
        return False
    ptr = MONS[item.corpsenm]
    assert ptr is not None
    return bool(flesh_petrifies(ptr))


def _mhealup(item: Item) -> bool:
    """C: obj.h 326's mhealup(obj): ofood && corpsenm == PM_NURSE."""
    return _ofood(item) and item.corpsenm == PM_NURSE


def _is_organic(item: Item) -> bool:
    """C: objclass.h 193's is_organic(otmp): material <= WOOD."""
    row = OBJECTS[item.otyp] if item.otyp else None
    return row is not None and row.material <= int(Material.WOOD)


def _meatbox(world: World, mon: Monster, item: Item, rng) -> List[Event]:
    """C: mon.c#meatbox (1358-1387) -- the contents of an eaten
    container: a gelatinous cube ENGULFS them (mpickobj -> addinv),
    everything else spills them onto the floor (the cansee-gated spill
    line, then flooreffects / place_object per item).

    The ICE_BOX rot arm (C 1378-1379, removed_from_icebox) is dead (the
    cold machinery is unported); the port's flooreffects registry is
    empty today, so the spill always lands."""
    from .drop import flooreffects  # local import: drop reads no cycle
    from .invent import addinv  # local import
    from .mkobj import place_object, weight  # local import

    if not item.contents:
        return []
    engulf_contents = (
        mon.mdata is not None and mon.mdata.pmidx == PM_GELATINOUS_CUBE
    )  # C 1361
    x, y = mon.pos
    events: List[Event] = []
    if not engulf_contents and can_see(world, (x, y)):
        # C 1371-1375: "%s contents spill out onto the %s."
        from .throw import surface  # local import: throw reads no cycle

        events.append(
            MessageEvent(
                f"The {item.name}'s contents spill out onto the "
                f"{surface(world.map.tile_at((x, y)).typ)}."
            )
        )
    for child_id in list(item.contents):
        child = world.items.get(child_id)
        if child is None:
            continue
        item.contents.remove(child_id)  # C: obj_extract_self
        child.pos = None
        child.carrier = None
        if engulf_contents:
            addinv(world, mon.id, child)  # C 1381: mpickobj (slurp)
        elif not flooreffects(world, child, x, y, ""):
            # C 1383-1384: the item lands unless the floor takes it away
            place_object(world, child, (x, y), mon.lev, rng)
    item.owt = weight(world, item)
    return events


def _m_consume_obj(
    world: World, mon: Monster, item: Item, rng
) -> Tuple[List[Event], bool]:
    """C: mon.c#m_consume_obj (1397-1458) -- the monster consumes an
    object.  Returns ``(events, died)`` -- `died` is C's DEADMONSTER
    re-read (the mstoning arm's monstone can kill; the callers check it
    at mon.c 1523 / 1635 / 1715).

    The live subset: the non-pet weight heal (C 1402-1403 --
    ``healmon(mtmp, oc_weight, 0)``, the unit weight from the table, the
    port's rules.heal with nxtra=0 is the same cap-at-max shape), the
    container contents (``_meatbox``), the mhealup full heal (C
    1447-1448), the carrot / mhealup blindness cure (C 1449-1450,
    ``mcureblindness``'s blind clear) and the mstoning arm (C
    1437-1445: the poly_when_stoned head is dead -- no polymorph -- so
    the arm reduces to ``!resists_ston`` + the "turns to stone!" line +
    ``monstone``, which KILLS via the port's forced-kill shape).

    The named skips (each with its C span): the uball / uchain arms
    (1407-1411 -- no punishment ball), deadmimic / quickmimic
    (1417-1419 / 1451-1452 -- no mimic machinery), the polyfood /
    slimer newcham arm (1421 / 1427-1431 -- no polymorph), the
    mlevelgain grow_up arm (1422 / 1432-1436), the pyrolisk-egg
    explode (1453-1454 -- typed eggs are later, a generic egg's
    corpsenm is NON_PM) and mon_givit (1455-1456 -- no gift arm).
    ``touch_artifact`` never fires (no artifacts)."""
    from .invent import delobj  # local import
    from .rules import heal  # local import: rules reads no cycle here

    events: List[Event] = []
    ispet = bool(mon.mtame)
    # C 1402-1403: non-pet -- heal up to the object's UNIT weight
    # (C's `objects[otmp->otyp].oc_weight`, the table row -- NOT the
    # stack's mkobj.weight, which multiplies by quan)
    if not ispet and mon.hp < mon.max_hp:
        events += heal(world, mon.id, OBJECTS[item.otyp].weight, message=False)
    if item.contents:
        # C 1405-1406: Has_contents -> meatbox
        events += _meatbox(world, mon, item, rng)
    # C 1407-1411: the uball / uchain arms -- DEAD (no punishment ball)
    healup = _mhealup(item)
    eyes = item.otyp == int(O.CARROT)
    mstone = _mstoning(item)
    delobj(world, item.id)  # C 1426: munch
    # SKIP: mon.c 1427-1436 — needs poly — the poly / slimer / grow arms
    if mstone:
        # SKIP: mon.c 1437-1445 — needs poly — the poly_when_stoned head
        if mon.mdata is not None and not resists_ston(mon.mdata):
            if can_see(world, mon.pos):
                # C 1441-1443's vis (canseemon) -- the port reads the
                # hero's view (the mpickstuff line convention)
                events.append(MessageEvent(f"The {mon.name} turns to stone!"))
            from .rules import process_events  # local import: rules reads no cycle

            # C 1444: monstone(mon) -- the MonsterStoneEvent intent,
            # applied by the choke point (core.rules.apply_monstone)
            events += process_events(world, [MonsterStoneEvent(target=mon.id)], rng)
    if healup:
        # C 1447-1448: healmon(mtmp, mhpmax, 0) -- the full heal
        events += heal(world, mon.id, mon.max_hp, message=False)
    if (eyes or healup) and is_blind(mon):
        # C 1449-1450: mcureblindness's blind clear (the wake / message
        # halves are the display no-ops)
        mon.blind = 0
    return events, not mon.alive


def meatmetal(world: World, mon: Monster, rng) -> Tuple[List[Event], int]:
    """C: mon.c#meatmetal (1468-1534) -- a metallivorous monster eats
    the topmost METAL object on its square.  Returns
    ``(events, res)`` -- C's 0 / 1 / 2 (2 = DEADMONSTER after the
    consume; the postmov caller turns that into MMOVE_DIED).

    The live subset, in C's order: the pet early return (1475-1476 --
    a pet's eating is dog.c's, unported), the floor walk with the skip
    gates (1482-1486: the rust-monster is_rustprone test, the
    strangulation amulet / slow-digestion ring skips, the poisoned
    skip -- ``Item`` has no ``opoisoned``, that disjunct is dead), the
    metallic / !obj_resists(5, 95) / touch_artifact gate (1487 --
    touch_artifact always True), the rust-monster spit-out arm
    (1489-1507: the "eats" line, ``oerodeproof = 0``, the "spits out in
    disgust" line -- ``mstun = 1`` is a NAMED SKIP, no monster-stun
    field or reader), the eat arm (1508-1529: the cansee-gated "eats"
    line, the crunching hear line, ``meating = owt / 2 + 1``,
    ``m_consume_obj``, the DEADMONSTER -> 2 re-read, the ``rnd(25) <
    3`` rock-pile tail) and the return 1."""
    from .mkobj import mksobj_at, obj_resists  # local import

    if mon.mdata is None:
        return [], 0  # C's every monster carries mons[] data
    ptr = mon.mdata
    # C 1475: a pet's eating is handled in dog.c (unported)
    if mon.mtame:
        return [], 0
    for item in list(world.items_at(mon.pos)):
        # C 1482-1486: the indigestible / choking / inappropriate skips
        # (the opoisoned disjunct is dead -- no Item.opoisoned)
        if (ptr.pmidx == PM_RUST_MONSTER and not is_rustprone(item)) or item.otyp in (
            int(O.AMULET_OF_STRANGULATION),
            int(O.RIN_SLOW_DIGESTION),
        ):
            continue
        if not (is_metallic(item) and not obj_resists(world, item, 5, 95, rng)):
            continue  # C 1487: touch_artifact always True (no artifacts)
        if ptr.pmidx == PM_RUST_MONSTER and item.oerodeproof:
            # C 1489-1507: the spit-out arm (the mstun write is a named
            # skip -- no monster-stun field)
            events: List[Event] = []
            if can_see(world, mon.pos):
                events.append(MessageEvent(f"The {mon.name} eats {item.name}!"))
            item.oerodeproof = False  # C 1499: the rustproofing is gone
            if can_see(world, mon.pos):
                events.append(
                    MessageEvent(f"The {mon.name} spits {item.name} out in disgust!")
                )
            else:
                events.append(MessageEvent("You hear a crunching sound."))
            return events, 0  # C: the loop CONTINUES (no return in the arm)
        # C 1508-1529: the eat arm
        events = []
        if can_see(world, mon.pos):
            events.append(MessageEvent(f"The {mon.name} eats {item.name}!"))
        else:
            events.append(MessageEvent("You hear a crunching sound."))
        # C 1521: `meating = otmp->owt / 2 + 1` -- the port reads the
        # weight through mkobj.weight (the curr_mon_load convention: a
        # hand-built fixture's owt may be stale / zero)
        from .mkobj import weight as _weight  # local import

        mon.meating = _weight(world, item) // 2 + 1
        consume_events, died = _m_consume_obj(world, mon, item, rng)
        events += consume_events
        if died:
            # C 1523-1524: DEADMONSTER -> 2 (postmov: MMOVE_DIED)
            return events, MMOVE_DIED
        # C 1526-1527: the left-behind pile (rnd(25) < 3)
        if _rn2(rng, 25) < 3:
            mksobj_at(world, rng, int(O.ROCK), mon.pos, mon.lev)
        return events, 1
    return [], 0


def meatobj(world: World, mon: Monster, rng) -> Tuple[List[Event], int]:
    """C: mon.c#meatobj (1538-1654) -- the gelatinous cube's arm
    (despite the comment, it assumes nothing about the eater): organic
    objects are DEVOURED, inedible ones ENGULFED (into the pack), the
    untouchables are neither.  Returns ``(events, res)`` -- C's 0 / 1
    (the ``!ptr ? 2 : 1`` polymorph arm is a named skip, so 2 is
    unreachable; the caller's ``>= 2`` check stays).

    The live subset: the pet early return (1547-1548), the walk over a
    SNAPSHOT of the pile (C's ``otmp2 = otmp->nexthere`` -- the port
    copies the list because the loop deletes / packs items), the
    untouchable list (1576-1588: the petrifying corpse against a
    non-stone-resistant eater, the ROCK_CLASS, the scare-monster
    scroll -- the uball / uchain disjuncts are dead), the engulf arm
    (1591-1613: ``!is_organic || obj_resists(5, 95) || ...`` -- the
    draw is spent ONLY on an organic candidate (C's ``||``
    short-circuit); the amulet / ring / mstoning / slime-glob disjuncts
    are live, ``touch_artifact`` and ``opoisoned`` dead), the slurp
    (``mpickobj`` -> addinv) and the ecount buffer lines (1608-1611),
    the devour arm (1616-1638: the cansee-gated "eats" line or the
    slurping hear line, ``m_consume_obj``) and the ecount tail
    (1646-1652).

    The named skips: the mines / sokoban prizes (1559 -- vacuous), the
    Rider-corpse revive arm (1563-1573 -- no revive_corpse; a Rider
    corpse is therefore SKIPPED, C's ``!revived_it`` continue), the
    YUM YUM scroll arm (1626-1628 -- no labeled-scroll discovery here),
    the ``ptr != original_ptr`` polymorph re-read (1636-1638) and the
    minvis newsym tail (1642-1643, display no-op)."""
    from .invent import addinv  # local import
    from .mkobj import obj_resists  # local import: mkobj reads no cycle

    if mon.mdata is None:
        return [], 0
    # C 1547: a pet's eating is handled in dog.c (unported)
    if mon.mtame:
        return [], 0
    count = 0
    ecount = 0
    buf = ""  # C 1545's buf[0] = '\0' -- the ecount==1 engulf line
    events: List[Event] = []
    # C 1553: the chain walk with the nexthere saved up front
    for item in list(world.items_at(mon.pos)):
        # C 1559: mines / sokoban prizes -- vacuous (no mines, no sokoban)
        # C 1563-1573: the Rider-corpse arm -- revive_corpse is unported;
        # C's !revived_it continue is the faithful reading (a Rider
        # corpse is neither eaten nor engulfed)
        if item.otyp == int(O.CORPSE) and item.corpsenm >= 0:
            cp = MONS[item.corpsenm]
            if cp is not None and is_rider(cp):
                continue
        # C 1576-1588: the untouchable list (the uball / uchain
        # disjuncts are dead -- no punishment ball)
        if (
            (
                item.otyp == int(O.CORPSE)
                and item.corpsenm >= 0
                and touch_petrifies(_mons(item.corpsenm))
                and mon.mdata is not None
                and not resists_ston(mon.mdata)
            )
            or item.oclass == int(ObjClass.ROCK)
            or item.otyp == int(O.SCR_SCARE_MONSTER)
        ):
            continue
        if (
            not _is_organic(item)
            # C 1595-1596: the amulet / ring skips (redundant with the
            # material test, ported for the record)
            or item.otyp
            in (
                int(O.AMULET_OF_STRANGULATION),
                int(O.RIN_SLOW_DIGESTION),
            )
            # C 1600: the mstoning glob (the cockatrice egg)
            or (_mstoning(item) and not resists_ston(mon.mdata))
            # C 1601-1602: the green slime glob against a non-slimeproof
            # eater (touch_artifact / opoisoned disjuncts dead)
            or (
                item.otyp == int(O.GLOB_OF_GREEN_SLIME)
                and mon.mdata is not None
                and not slimeproof(mon.mdata)
            )
            # C 1591: the obj_resists(5, 95) lottery -- LAST disjunct so
            # C's `||` short-circuit holds (an organic, unresisting
            # candidate spends exactly the one draw; a non-organic one
            # spends none)
            or obj_resists(world, item, 5, 95, rng)
        ):
            # C 1603-1613: the engulf arm
            ecount += 1
            if ecount == 1:
                buf = f"The {mon.name} engulfs {item.name}."
            elif ecount == 2:
                buf = f"The {mon.name} engulfs several objects."
            addinv(world, mon.id, item)  # C 1612-1613: extract + mpickobj
        else:
            # C 1616-1638: the devour arm
            count += 1
            if can_see(world, mon.pos):
                events.append(MessageEvent(f"The {mon.name} eats {item.name}!"))
                # C 1626-1628: the YUM YUM scroll arm -- named skip
            else:
                events.append(MessageEvent("You hear a slurping sound."))
            consume_events, _died = _m_consume_obj(world, mon, item, rng)
            events += consume_events
            # C 1636-1638: the polymorph re-read -- dead (no polymorph)
    if ecount > 0:
        # C 1646-1652: the ecount tail -- the buffered line when seen,
        # the hear line otherwise
        if can_see(world, mon.pos) and buf:
            events.append(MessageEvent(buf))
        else:
            events.append(
                MessageEvent(
                    "You hear "
                    + (
                        "a slurping sound."
                        if ecount == 1
                        else "several slurping sounds."
                    )
                )
            )
    return events, (1 if (count > 0 or ecount > 0) else 0)


def meatcorpse(world: World, mon: Monster, rng) -> Tuple[List[Event], int]:
    """C: mon.c#meatcorpse (1661-1727) -- a corpse-eater (purple worm,
    ghoul, piranha) eats ONE corpse off its square.  Returns
    ``(events, res)`` -- C's 0 / 1 (the polymorph re-read at 1717-1718
    is a named skip, so 2 is unreachable).

    The live subset: the pet early return (1669-1670), the corpse walk
    (C's ``sobj_at(CORPSE, ...)`` -- the port filters the pile), the
    vegan / flesh-petrifies skips (1679-1682), the ``quan > 1`` split
    (1697-1698: ``splitobj(otmp, 1L)`` -- the port's splitobj returns
    the single child, the parent keeps the rest), the cansee+canseemon
    line or the masticating hear line (1700-1712), ``m_consume_obj``
    (1714) and the return 1 (ONE corpse per call, C 1724).

    The named skips: the Rider-revive arm (1683-1695 -- no
    revive_corpse; a Rider corpse is SKIPPED, C's ``!revived_it``
    continue) and the minvis newsym tail (1721-1722, display no-op)."""
    if mon.mdata is None:
        return [], 0
    # C 1669: a pet's eating is handled in dog.c (unported)
    if mon.mtame:
        return [], 0
    from .mkobj import splitobj  # local import

    for item in list(world.items_at(mon.pos)):
        if item.otyp != int(O.CORPSE):
            continue  # C 1673: sobj_at(CORPSE, ...) -- skips the globs
        corpsepm = MONS[item.corpsenm] if item.corpsenm >= 0 else None
        if corpsepm is None:
            continue
        # C 1679-1682: the vegan / harmful-corpse skips
        if vegan(corpsepm) or (
            flesh_petrifies(corpsepm) and not resists_ston(mon.mdata)
        ):
            continue
        # C 1683-1695: the Rider-revive arm -- revive_corpse is
        # unported; C's !revived_it continue is the faithful reading
        if is_rider(corpsepm):
            continue
        if item.quan > 1:
            # C 1697-1698: eat ONE of the stack
            item = splitobj(world, item, 1)
        events: List[Event] = []
        if can_see(world, mon.pos) and m_can_see_u(world, mon):
            events.append(MessageEvent(f"The {mon.name} eats {item.name}!"))
        else:
            events.append(MessageEvent("You hear a masticating sound."))
        consume_events, _died = _m_consume_obj(world, mon, item, rng)
        events += consume_events
        # C 1716-1718: the polymorph re-read -- dead (no polymorph)
        return events, 1
    return [], 0


# ------------------------------------------------------------
# The step hooks (the caller gate) + the full mmove()
# ------------------------------------------------------------


def monhaskey(mon: Monster, for_unlocking: bool) -> bool:
    """C: monmove.c#monhaskey (94-103) -- whether the monster carries a
    locking/unlocking tool.  ``for_unlocking`` TRUE credits the credit
    card (C's comment: "true => credit card ok"); the skeleton key and
    the lock pick count either way.  The pack scan is C's `m_carrying`
    (mthrowu.c 1404-1414 -- the port's core.mthrowu copy; local import:
    the mthrowu <-> monmove cycle is broken at the call site).
    DRAW-FREE (C's m_carrying walks the pack, no die)."""
    from .mthrowu import m_carrying  # local import: mthrowu imports monmove

    if for_unlocking and m_carrying(mon, int(O.CREDIT_CARD)) is not None:
        return True
    return (
        m_carrying(mon, int(O.SKELETON_KEY)) is not None
        or m_carrying(mon, int(O.LOCK_PICK)) is not None
    )


def mon_allowflags(world: World, mon: Monster) -> int:
    """C: mon.c#mon_allowflags (2068-2131) -- the flag set the
    candidate scan (``mfndpos``) runs with.  The live subset:

    - `mtame` -> ALLOW_M | ALLOW_TRAPS | ALLOW_SANCT | ALLOW_SSM;
      `mpeaceful` -> ALLOW_SANCT | ALLOW_SSM; else ALLOW_U.
    - `passes_walls` -> ALLOW_ROCK | ALLOW_WALL;
    - `is_giant` (the doorbuster) -> BUSTDOOR;
    - `can_open = !(nohands || verysmall)` -> OPENDOOR;
    - `can_unlock = (can_open && monhaskey(mon, TRUE)) || iswiz ||
      is_rider` -> UNLOCKDOOR (Wave 77 -- the monhaskey half is live;
      the iswiz disjunct is dead -- the port's Monster has no iswiz
      field; the is_rider disjunct is live for a real Rider).

    The Conflict / isshk / ispriest / is_minion / is_human / is_undead
    / unicorn NOTONL arms are dead (no conflict, the shopkeeper and
    priest keep their own move code, no minions in the subset, no
    unicorn level flag; the SSM / SANCT bits read place.onscary's STUB
    and the dead sanctuary gate)."""
    ptr = mon.mdata
    if ptr is None:
        return 0  # C's zeromonst never reaches mon_allowflags
    allowflags = 0
    can_open = not (nohands(ptr) or verysmall(ptr))
    if (can_open and monhaskey(mon, True)) or is_rider(ptr):
        allowflags |= UNLOCKDOOR
    if mon.mtame:
        allowflags |= ALLOW_M | ALLOW_TRAPS | ALLOW_SANCT | ALLOW_SSM
    elif mon.mpeaceful:
        allowflags |= ALLOW_SANCT | ALLOW_SSM
    else:
        allowflags |= ALLOW_U
    if mon.isshk:
        allowflags |= ALLOW_SSM
    if passes_walls(ptr):
        allowflags |= ALLOW_ROCK | ALLOW_WALL
    if is_giant(ptr):
        allowflags |= BUSTDOOR
    if can_open:
        allowflags |= OPENDOOR
    return allowflags


def mfndpos(world: World, mon: Monster, flag: int) -> Tuple[List[Pos], List[int]]:
    """C: mon.c#mfndpos (2144-2387) -- the 3x3 candidate scan around
    the monster.  Returns `(poss, info)`; `info[i]` carries the
    ALLOW_* bits of candidate i (C's `mfp.info[i]`).

    The live subset: the door gate (closed / locked doors need
    OPENDOOR; the amorphous arm lets a jelly through without one), the
    trap-knowledge gate (`m_harmless_trap`'s live arms -- the
    sleep / fire / anti-magic resistances, the amorphous / clinger /
    webmaker exemptions, the statue / magic-trap always-harmless
    arms; the floor_trigger / check_in_air arm is dead -- no flying
    monsters in the subset), the hero square (ALLOW_U) and the
    monster square (dead: C's ALLOW_M / ALLOW_MDISP arms need
    mattackm -- a monster-occupied square is NOT a candidate).

    The `mconf` arm (2204-2207: ALLOW_ALL, clear NOTONL) and the
    `!mcansee` SSM arm (2208-2209) are ported.  The eel / swimmer / /
    lava / poison-gas / garlic / boulder / bars / sanctuary / Elbereth
    / tight-squeeze / NOTONL arms are dead (module docstring)."""
    from .traps import t_at  # local import: traps imports nothing of ours

    ptr = mon.mdata
    assert ptr is not None  # the caller gates on mdata
    x, y = mon.pos
    if mon.confused:
        # C 2204: a confused monster may take ANY adjacent square
        flag |= ALLOW_ALL
        flag &= ~NOTONL
    if is_blind(mon):
        # C 2208: a blind monster ignores scare monsters
        flag |= ALLOW_SSM
    hero = world.hero
    hero_pos = hero.pos  # C's mux/muy (no per-monster memory)
    poss: List[Pos] = []
    info: List[int] = []
    for nx in range(max(0, x - 1), min(world.map.width - 1, x + 1) + 1):
        for ny in range(max(0, y - 1), min(world.map.height - 1, y + 1) + 1):
            if nx == x and ny == y:
                continue
            pos = (nx, ny)
            tile = world.map.tile_at(pos)
            thrudoor = bool(flag & (ALLOW_WALL | BUSTDOOR))  # C 2176
            if is_door(tile.typ):
                # C 2236-2243: the door is refused when it is closed
                # and the monster lacks OPENDOOR, or locked and it
                # lacks UNLOCKDOOR -- unless the monster is amorphous
                # (it flows under) or may pass walls / bust doors
                # (thrudoor).
                if not (amorphous(ptr) or thrudoor) and (
                    (tile.door_mask & DoorMask.CLOSED and not flag & OPENDOOR)
                    or (tile.door_mask & DoorMask.LOCKED and not flag & UNLOCKDOOR)
                ):
                    continue
            elif not world.map.is_walkable(pos):
                # the port's accessibility stand-in for C's
                # IS_OBSTRUCTED / IS_WATERWALL / LAVAWALL gates (the
                # pool / lava arms above are dead)
                continue
            cinfo = 0
            if pos == hero_pos:
                # C 2288: the hero's square (the mux/muy stand-in is
                # the same square -- the one test)
                if not flag & ALLOW_U:
                    continue
                cinfo |= ALLOW_U
            else:
                other = world.monster_at(pos)
                if other is not None and not other.is_hero:
                    # C 2304-2321: a monster-occupied square needs
                    # ALLOW_M (attack) or ALLOW_MDISP (displace).
                    # C's mmflag = flag | mm_aggression(...): the
                    # aggression rows are dead (the zombie_maker pair
                    # -- no zombie machinery; the purple-worm-vs-
                    # shrieker pair -- no worms), so ALLOW_M never
                    # fires from them; the bit comes from the caller's
                    # flag (the confused ALLOW_ALL / the pet mtame arm)
                    # alone.  C 2310-2314: a TAMED defender needs
                    # ALLOW_TM -- dead (no ALLOW_TM producer).
                    mmflag = flag | _mm_aggression(mon, other)
                    if mmflag & ALLOW_M:
                        cinfo |= ALLOW_M
                    else:
                        # C 2316: `flag &= ~ALLOW_MDISP` -- the flag
                        # never carries it (mon.c 2115-2118's #if 0),
                        # so the candidate's bit comes from
                        # mm_displacement alone
                        if _mm_displacement(mon, other):
                            cinfo |= ALLOW_MDISP
                        else:
                            continue
            trap = t_at(world, pos)
            if trap is not None:
                # C 2358-2374: the trap arm -- a harmful trap the
                # monster KNOWS its type of is refused; a harmful
                # trap it does not know is taken (and marked
                # ALLOW_TRAPS); a HARMLESS trap is neither avoided nor
                # marked (C's comment).
                if not (flag & ALLOW_TRAPS) and not _mon_harmless_trap(
                    world, mon, trap
                ):
                    if mon_knows_traps(mon, TRAP_TTYPS[trap.trap_type]):
                        continue
                    cinfo |= ALLOW_TRAPS
            poss.append(pos)
            info.append(cinfo)
    return poss, info


def _should_displace(
    world: World, mon: Monster, poss: List[Pos], info: List[int], goal: Pos
) -> bool:
    """C: monmove.c#should_displace (1070-1103) -- is displacing the
    BEST route?  The shortest pure-displacement square beats the
    shortest non-displacement square (or there is no alternative).
    The ``undesirable_disp`` gate of C 1087 runs here too (the port's
    live subset: the trap-knowledge arm; the cursed-object / rock /
    water arms are dead -- no cursed floor items in the scan, the
    candidate scan already refused inaccessible squares)."""
    shortest_with = -1
    shortest_without = -1
    count_without = 0
    for pos, cinfo in zip(poss, info):
        ndist = dist2(pos, goal)
        blocker = world.monster_at(pos)
        if (
            blocker is not None
            and not blocker.is_hero
            and (cinfo & ALLOW_MDISP)
            and not (cinfo & ALLOW_M)
            and not _undesirable_disp(world, mon, pos)
        ):
            if shortest_with == -1 or ndist < shortest_with:
                shortest_with = ndist
        else:
            if shortest_without == -1 or ndist < shortest_without:
                shortest_without = ndist
            count_without += 1
    return shortest_with > -1 and (
        shortest_with < shortest_without or not count_without
    )


def _undesirable_disp(world: World, mon: Monster, pos: Pos) -> bool:
    """C: monmove.c#undesirable_disp (2279-2314) -- the live subset:
    the trap-knowledge arm (a monster that KNOWS the trap's type
    avoids displacing onto it; C's rn2(40) coin is a named skip -- no
    move counter to gate it on, the knowledge test runs alone) and
    the inaccessible-square arm (the port's map stand-in; the pool /
    water arms are dead -- no pools)."""
    from .traps import t_at  # local import: traps imports nothing of ours

    trap = t_at(world, pos)
    if trap is not None and mon_knows_traps(mon, TRAP_TTYPS[trap.trap_type]):
        return True
    if not world.map.is_walkable(pos):
        return True
    return False


def _mm_aggression(magr: Monster, mdef: Monster) -> int:
    """C: mon.c#mm_aggression (2433-2452) -- DEAD in the port: its
    live rows are the pet-vs-pet refusal (no pet fights -- returns 0,
    which the caller's flag-or already covers) and the two aggression
    pairs (the zombie-maker-vs-zombie-form -- no zombie machinery;
    the purple-worm-vs-shrieker -- no worms), so the function
    contributes nothing.  Ported as the empty shape for the completion
    pass (the mm_2way_aggression tower / stronghold arms are dead with
    it)."""
    return 0


def _mm_displacement(magr: Monster, mdef: Monster) -> int:
    """C: mon.c#mm_displacement (2456-2477) -- may ``magr`` shove
    ``mdef`` out of its square?  The live subset: the displacer gate
    (the attacker IS a displacer and the defender either is not or is
    weaker by level), the size gate (riders move anything; others,
    same size or smaller), the trapped-defender gate (the port's
    stuck stand-in -- C's ``mdef->mtrapped``; the worm arm is dead,
    no worms).  C's NODIAG grid-bug arm is dead (no grid bugs in the
    port's monster tables)."""
    from .mondata import is_displacer  # local import: mondata imports nothing cyclic

    pa = magr.mdata
    pd = mdef.mdata
    if pa is None or pd is None:
        return 0
    if not is_displacer(pa):
        return 0
    if is_displacer(pd) and magr.m_lev <= mdef.m_lev:
        return 0
    if is_stuck(mdef):
        return 0
    if not is_rider(pa) and pa.msize < pd.msize:
        return 0
    return ALLOW_MDISP


def _mon_harmless_trap(world: World, mon: Monster, trap) -> bool:
    """C: trap.c#m_harmless_trap (1106-1190) -- the live subset: the
    sleep / fire / anti-magic resistance arms, the web arm's
    amorphous / webmaker exemptions, the pit / trapdoor clinger
    exemption, the statue / magic-trap always-harmless arms.  The
    floor_trigger / check_in_air head (1112) is dead (no flying
    monsters); the bear-trap / rust-trap / rolling-boulder arms are
    vacuous (those trap types are not in the port's TrapType); the
    ARROW / DART / teleport traps are never harmless (C's bare
    `break`)."""
    ptr = mon.mdata
    assert ptr is not None
    from .mondata import (
        is_clinger,
        resists_fire,
        resists_magm,
        resists_sleep,
        webmaker,
    )

    tt = trap.trap_type
    if tt in (TrapType.SLEEPING_GAS,):
        return bool(resists_sleep(ptr))
    if tt == TrapType.FIRE_TRAP:
        return bool(resists_fire(ptr))
    if tt == TrapType.ANTI_MAGIC:
        return bool(resists_magm(ptr))
    if tt == TrapType.WEB:
        return bool(amorphous(ptr) or webmaker(ptr))
    if tt in (TrapType.PIT, TrapType.SPIKED_PIT, TrapType.TRAPDOOR):
        return bool(is_clinger(ptr))
    return False


def _appr_computation(world: World, mon: Monster, rng) -> int:
    """C: monmove.c 1859-1874 -- the approach mode: 1 (approach),
    -1 (flee) or 0 (random / confused).

    - 1859: `mflee ? -1 : 1`;
    - 1860-1861: confused -> 0 (the whole block is skipped);
    - 1867: blind -> 0 (the `should_see` arm is dead -- the port has
      no hero-invisibility / gold-disguise state, so `should_see &&`
      Invis never fires);
    - 1871: a peaceful non-shopkeeper -> 0;
    - 1872-1873: a stalker / bat / light DRAWS rn2(3) -- the draw
      order fact: the peaceable arm SHORT-CIRCUITS first (a peaceful
      bat spends no draw), and the stalker arm short-circuits on the
      pmidx test.

    C's 1876-1880 tail (leppie_avoidance, m_balks_at_approaching) is
    the named skip (module docstring); appr keeps its value above."""
    if mon.mflee:
        # C 1859's appr = -1; the flee walk runs through the same
        # selection loop with appr == -1 (the !nearer arm, 1971)
        return -1
    if mon.confused:
        return 0
    if is_blind(mon):
        return 0
    if mon.mpeaceful and not mon.isshk:
        return 0
    if (
        (mon.mdata is not None and mon.mdata.pmidx == PM_STALKER)
        or (mon.mdata is not None and mon.mdata.mlet == S_BAT)
        or (mon.mdata is not None and mon.mdata.mlet == S_LIGHT)
    ) and not _rn2(rng, 3):
        return 0
    return 1


def wake_nearto_core(
    world: World, pos: Pos, distance: int, petcall: bool = False
) -> List[Event]:
    """C: mon.c#wake_nearto_core (4383-4408) -- wake up monsters near a
    location WITHOUT angering them.  `distance` is SQUARED (C 4390:
    ``dist2(...) < distance``); the port's standing wake convention.

    The live subset: the dead skip, the distance gate, the wake
    (C's ``wake_msg`` + ``msleeping = 0`` -- the port's standing wake
    StatusEvent through ``process_events``, the scrolls
    ``_wake_nearto`` precedent), the ``STRAT_WAITMASK`` meditation
    clear (4395-4396 -- C's G_UNIQ guard; the port's STRAT constants
    are core.makemon's and NO reader exists, the clear is
    unobservable), and the PETCALL arm (4397-4404, Wave 80): a
    non-minion ``mtame`` pet in range answers the whistle --
    ``whistletime = world.turn`` (C's ``svm.moves``), which dog_move's
    whappr arm (dogmove.c 1040) then reads for 5 turns.  C's
    ``mon_track_clear`` (4403) rides the petcall arm (the tracking
    wave, PLAN-TRACK.md).

    Named skips: C's ``mfrozen`` carve-out (4391-4392 -- the port's
    wake effect clears only ``sleeping``, the standing
    ``process_events`` model), C's ``svc.context.mon_moving`` guard
    (4397 -- the port has no monster-move context: the caller's
    ``petcall`` flag IS the C-faithful reading, TRUE only from the
    whistle), ``wake_msg``'s "<name> wakes up." line (the display
    module's own gate -- the standing display skip), the G_UNIQ
    meditation guard's observable half (no STRAT reader) and C's
    ``disturb_buried_zombies`` tail (4407 -- no buried zombies).

    The ONLY caller today is C's ``wake_nearby(TRUE)`` shape (apply.c
    491 / 505 -- the magic whistle); the whistle application itself is
    unported, so the wave lands the writer with its own entry point.
    DRAW-FREE."""
    from .events import StatusEvent  # local import: events reads no cycle
    from .rules import process_events  # local import: rules reads no cycle

    events: List[Event] = []
    for other in world.actors.values():
        if other.is_hero or not other.alive or other.lev != world.lev:
            continue
        # C 4390: the distance gate (distance == 0 wakes EVERYONE)
        if distance != 0 and dist2(other.pos, pos) >= distance:
            continue
        # C 4391-4394: wake_msg + msleeping = 0 -- the port's wake
        # StatusEvent through the choke point
        events += process_events(
            world,
            [StatusEvent(target=other.id, effect="wake", duration=0)],
            rng=None,
        )
        # C 4395-4396: the meditation wake -- the G_UNIQ guard reads the
        # monster's row; the STRAT bit itself has no reader (named skip)
        if other.mdata is not None and not unique_corpstat(other.mdata):
            from .makemon import STRAT_WAITMASK

            other.mstrategy &= ~STRAT_WAITMASK
        # C 4397-4404: the petcall arm -- ONLY a petcall wake stamps
        # the whistle time (C's svc.context.mon_moving guard is dead in
        # the port; the caller's petcall flag stands in)
        if petcall and other.mtame:
            from .dogmove import edog  # local import: dogmove imports monmove
            from .mondata import is_minion  # local import: mondata is safe

            if other.mdata is not None and not is_minion(other.mdata):
                edog(other).whistletime = world.turn
            # C 4403: mon_track_clear -- the pet's backtracking memory
            # is forgotten on the whistle
            mon_track_clear(other)
    return events


def mmove(world: World, mon: Monster, rng) -> Tuple[int, List[Event]]:
    """C: monmove.c#m_move (1716-2077) -- the full monster walk: the
    approach computation (1859-1880), the item search hook (1893-1910,
    the caller gate C's own m_move runs -- the step's pre-search moved
    here), the candidate scan (``mfndpos`` with ``mon_allowflags``),
    the selection loop (1927-1985), the post-move gates (1988-2015),
    the move + the postmov door arm (2053-2055, 1519-1621) and the
    postmov pickup tail (1662-1690).

    Returns ``(mmoved, events)`` -- C's return code (the MMOVE_*
    constants) and the collected messages.  The caller (step) runs
    ``check_traps`` for the MMOVE_MOVED case (C's postmov mintrap, 1509,
    is the port's trap wave's business).

    The selection loop's draw structure is C's exactly: the FIRST
    candidate is selected UNCONDITIONALLY (C 1976's
    ``mmoved == MMOVE_NOTHING``), and after that the confused
    (appr == 0) branch draws ``!rn2(++chcnt)`` PER CANDIDATE.  The
    `u_at` gate (2012) returns MMOVE_NOTHING with no move.  A
    monster-occupied target square is not a candidate (the dead
    mattackm arms; the selection then picks a different square).

    The door arm of postmov (1519-1621) fires when the monster ENDED
    its move on a door: amorphous flows under, a closed door with
    OPENDOOR opens ("The <name> opens a door."), UNLOCKDOOR (a locking
    tool in the pack -- `monhaskey`, Wave 77) unlocks AND opens a
    locked door ("The <name> unlocks and opens a door."), and a still
    closed / locked door (the doorbuster) smashes down with the
    `rn2(2)` broken-vs-no-door draw.  C's `msg_mon_movement`
    (2055) is a named skip (the a11y.mon_movement option is off by
    default; the port has no verbosity option)."""
    if mon.mdata is None:
        # flat-stat demo monster: the pre-mmove random walk (the old
        # greedy step's fallback); C's every monster carries mons[] data
        return MMOVE_NOTHING, []
    # C 1735-1744: the trapped-monster mintrap head (Wave 72) -- C's
    # gate is `mtmp->mtrapped`; the port's stand-in is the stuck counter
    # (the standing rule).  The head triggers the trap under the
    # monster's feet (core.traps.mintrap, the port's 30% stand-in);
    # a death reports MMOVE_DIED (C 1738-1740's Trap_Killed_Mon arm)
    # and a still-caught monster stands still (C 1742-1743's
    # Trap_Caught_Mon arm -> MMOVE_NOTHING; the port's outcome is
    # read off the stuck counter the effect just set).  C's 1745 ptr
    # re-read (mintrap can polymorph) is dead -- no polymorph.
    # mintrap is an EFFECT-YIELDING PRODUCER (PLAN-TRAP-PURE.md): the
    # driver applies every batch BEFORE it returns, so the alive /
    # stuck reads below see the applied world -- the reaction the
    # driver exists for.
    if is_stuck(mon):
        from .rules import run_effects  # the generator driver
        from .traps import mintrap  # local import: traps imports no cycle

        _, head_events = run_effects(world, mintrap(world, mon, rng), rng)
        if not mon.alive:
            return MMOVE_DIED, head_events
        if is_stuck(mon):
            # still in the trap: C's Trap_Caught_Mon arm
            return MMOVE_NOTHING, head_events
    # C 1747-1752: the meating arm IS ported -- a feeding monster
    # stands still and digests (the counter is ticked by the step's
    # mon_regen digest arm AND here is C's own decrement site; the
    # port ticks once, in the step, and reads the arm here)
    if mon.meating:
        return MMOVE_DONE, []
    hero = world.hero
    # C 1774-1777: the PET special treatment (Wave 73) -- a tamed
    # monster runs dog_move (dogmove.c 979-1360) and its result goes
    # through postmov (the port's tail: the door arm + the pickup tail;
    # C's postmov mintrap 1509 IS the port's check_traps inside the
    # walk arms).  C's `after` extra-fast parameter is 0 in the port
    # (the dochug caller's shape).
    if mon.mtame:
        from .dogmove import dog_move  # local import: dogmove imports monmove

        return dog_move(world, mon, rng, 0)
    events: List[Event] = []  # C 1782's hoisted local (the port declares
    # at first use; the walk tail below reuses the same name)
    # C 1780-1805: the covetous special treatment -- a greedy monster
    # (M3_COVETOUS) that sees another monster ON its remembered goal
    # square within attacking distance attacks THAT monster instead of
    # walking.  C's goal is `mtmp->mgoal` (the per-monster memory the
    # leprechaun's gold search writes; Monster.mgoal landed with Wave
    # 74 and no writer sets it yet, so it stays None and
    # _covetous_intruder falls back to the hero's actual square -- the
    # standing mux/muy stand-in).  The intruder head runs BEFORE the
    # approach computation (C's order: 1780 sits before 1859).
    # C 1785's mgoal reads the per-monster goal memory; the head's
    # goal is the hero's actual square at this point of C's order (the
    # search has not run yet, so C's mux/muy IS the hero's square).
    intruder = _covetous_intruder(world, mon)
    if intruder is not None:
        from .mhitm import mattackm  # local import: mhitm imports no cycle
        from .mhitu import M_ATTK_AGR_DIED
        from .rules import run_effects  # the generator driver

        mstatus, atk_events = run_effects(
            world, mattackm(world, mon, intruder, rng), rng
        )
        events += atk_events
        # C 1798-1799: the aggressor died mid-attack
        if mstatus & M_ATTK_AGR_DIED:
            return MMOVE_DIED, events
        # C 1800-1802: mmoved = MMOVE_MOVED, straight through postmov --
        # the port's postmov shape: the door arm + the pickup tail (the
        # walk arms carry them themselves, the dog_move pattern).  C's
        # postmov mintrap (1509) does NOT run here: C's postmov's mintrap
        # is gated on the monster having MOVED (the walk-onto trigger);
        # the covetous attack arm never moved (the dog_move arms carry
        # the same shape).  C's gb.bhitpos / gn.notonhead writes are
        # dead (the long-worm tail case; mattackm's docstring records
        # the same skip).
        events += _postmov_door(world, mon, rng)
        tail_events, tail_status = monster_pickup_hook(world, mon, rng)
        events += tail_events
        if tail_status:
            return MMOVE_DIED, events
        return MMOVE_MOVED, events
    # C 1808-1829: the shk / gd / pri special treatment (Wave 75) --
    # a shopkeeper or a priest runs its own move code (shk.c's
    # shk_move / priest.c's pri_move, both walking through priest.c's
    # shared move_special) and C's return code translates: -2 ->
    # MMOVE_DIED, -1 -> mmoved = MMOVE_NOTHING and BREAK (the keeper
    # followed the hero outside its shop -- the generic walk below
    # takes over), 0 / 1 -> postmov with MMOVE_NOTHING / MMOVE_MOVED.
    # C's gd (vault guard) disjunct is DEAD: the port's Monster has no
    # isgd field and there are no vaults.  C's postmov mintrap (1509)
    # runs ONLY for the MOVED case (C 1472's gate -- the walk-onto
    # trigger); the port's postmov shape for it: check_traps, the door
    # arm, the pickup tail (the covetous / dog_move arms' shape).
    if mon.isshk or mon.ispriest:
        from .priest import pri_move  # local import: priest imports monmove lazily
        from .shk import shk_move

        if mon.isshk:
            xm, arm_events = shk_move(world, mon, rng)
        else:
            xm, arm_events = pri_move(world, mon, rng)
        if xm == -2:
            # C 1814-1815: died making the attack (the -2 already
            # carries its applied events)
            return MMOVE_DIED, arm_events
        if xm == -1:
            # C 1816-1818: shk follow hero outside shop -- the generic
            # walk below takes over (break)
            events += arm_events
        elif xm == 1:
            # C 1825-1827: postmov with MMOVE_MOVED -- the port shape:
            # the walk-onto trap trigger, the door arm, the pickup tail
            events += arm_events
            from .rules import run_effects
            from .traps import check_traps

            _, trap_events = run_effects(world, check_traps(world, mon.id, rng), rng)
            events += trap_events
            events += _postmov_door(world, mon, rng)
            tail_events, tail_status = monster_pickup_hook(world, mon, rng)
            events += tail_events
            if tail_status:
                return MMOVE_DIED, events
            return MMOVE_MOVED, events
        else:
            # C 1823-1827: postmov with MMOVE_NOTHING -- C's postmov
            # gates the trap + door arms on MMOVE_MOVED (C 1472), and
            # the pickup tail on MOVED || DONE (C 1662), so nothing
            # runs: the arm's own events are the turn's
            events += arm_events
            return MMOVE_NOTHING, events
    # C 1831-1840: the MAIL_DAEMON arm -- dead (MAIL_STRUCTURES off).
    # C 1843-1851: the tengu teleport arm (Wave 76) -- a tengu that
    # wins the `!rn2(5)` draw and is not cancelled teleports away
    # (core.teleport.rloc / mnexto, the Wave-76 machinery) and its
    # turn ends through postmov.  C's `tele_restrict` gate is DEAD
    # (noteleport_level: no such level -- the standing unicorn note).
    # C's draw order: the `PM_TENGU` test SHORT-CIRCUITS first (a
    # non-tengu spends NO draw), then the `rn2(5)` lottery, then
    # `mcan` (a cancelled tengu spends the rn2(5) draw and keeps its
    # square -- C 1843's disjunction order).
    if (
        mon.mdata is not None
        and mon.mdata.pmidx == PM_TENGU
        and not _rn2(rng, 5)
        and not mon.mcan
    ):
        from .rules import run_effects
        from .teleport import mnexto, rloc  # local import: no cycle
        from .traps import check_traps  # local import: traps imports no cycle

        if mon.hp < 7 or mon.mpeaceful or not _rn2(rng, 2):
            # C 1845-1846: weak / peaceful / half the time -- rloc
            events += rloc(world, mon, rng)
        else:
            # C 1847-1848: strong and angry -- next to the hero
            events += mnexto(world, mon, rng)
        # C 1849-1851: postmov with MMOVE_MOVED -- the port shape:
        # the walk-onto trap trigger, the door arm, the pickup tail
        # (the shk/gd/pri xm==1 arm's shape).
        _, trap_events = run_effects(world, check_traps(world, mon.id, rng), rng)
        events += trap_events
        events += _postmov_door(world, mon, rng)
        tail_events, tail_status = monster_pickup_hook(world, mon, rng)
        events += tail_events
        if tail_status:
            return MMOVE_DIED, events
        return MMOVE_MOVED, events
    # C 1859-1874: the approach computation -- BEFORE the search gate
    # (C's order: appr is computed at 1859-1880, the search runs at
    # 1893-1910 and may REWRITE appr through m_search_items' finish
    # tail, C 1441-1449).
    appr = _appr_computation(world, mon, rng)
    # C 1882-1890: the tracking goal rewrite -- a monster that did
    # NOT see the hero (C's should_see: dead in the port, no
    # light-source state, so the arm is always live for a tracker)
    # walks toward the hero's last FOOTPRINT instead of the hero.  C's
    # arm sits BEFORE the search gate (1908) and rewrites the SAME
    # ggx/ggy the search reads, so the port threads the track goal
    # through monster_search_hook's goal parameter (C's *ggx
    # out-parameter) and the search's goal answers ride on it.  The
    # draw-free gettrack (track.c 41-58) answers None when no
    # footprint is near the monster.
    from .track import gettrack  # local import: track reads no cycle

    track_goal: Optional[Pos] = None
    if can_track(mon.mdata):
        track_goal = gettrack(world, mon.pos[0], mon.pos[1])
    # C 1893-1910: the item search hook (the caller gate) -- the
    # peaceful side's rn2(10) draw, then m_search_items; a found item
    # becomes the walk goal, the own-square hit (done) skips the walk
    # and goes straight to the pickup tail.  C's ggx/ggy at the gate
    # are the track-rewritten goal when one exists.
    search = monster_search_hook(
        world, mon, rng, appr, track_goal if track_goal is not None else hero.pos
    )
    if search is not None and search[0]:
        # C 1430's MMOVE_DONE caller: postmov runs from the search hit
        # too, so the meat arms run here as well (C 1662's
        # `mmoved == MMOVE_MOVED || mmoved == MMOVE_DONE`)
        tail_events, _tail_status = monster_pickup_hook(world, mon, rng)
        return MMOVE_DONE, tail_events
    if search is not None:
        _done, goal, appr = search
    elif track_goal is not None:
        goal = track_goal
    else:
        goal = hero.pos  # C 1877: the caller's mux/muy init
    # C 1920: the candidate flag set
    flag = mon_allowflags(world, mon)
    poss, info = mfndpos(world, mon, flag)
    omx, omy = mon.pos  # C 1855-1856's omx/omy (the tracking writer 2064)
    if not poss:
        # C 1928-1932: no candidates -- the defensive-item arms are
        # dead (no monster use-item machinery); MMOVE_NOMOVES
        return MMOVE_NOMOVES, []
    # C 1936-1985: the selection loop.  nidist starts at the monster's
    # OWN square's distance to the goal (C's nix/niy init, 1918-1919);
    # the first candidate is selected unconditionally (1976's
    # `mmoved == MMOVE_NOTHING`).
    chcnt = 0  # C 1933
    mmoved = MMOVE_NOTHING  # C 1929
    chi = -1  # C 1935
    nix, niy = mon.pos  # C 1918-1919
    nidist = dist2(mon.pos, goal)  # C 1936
    # C 1947-1948: should_displace -- displacement is a LAST RESORT:
    # the pure-displacement squares (ALLOW_MDISP without ALLOW_M) are
    # skipped unless the displacement route is the nearest one.
    better_with_displacing = _should_displace(world, mon, poss, info, goal)
    for i, pos in enumerate(poss):
        # C 1950: the avoid / NOTONL arm -- dead (no unicorn level)
        # C 1955: m_avoid_kicked_loc -- dead (no kicked-monster state)
        blocker = world.monster_at(pos)
        if blocker is not None and not blocker.is_hero:
            # C 1958-1960: a monster-occupied square is skipped when
            # it carries ALLOW_MDISP but NOT ALLOW_M (a pure
            # displacement square) UNLESS should_displace says the
            # displacement route is the best one.  An ALLOW_M square
            # (the attack arm) is a FULL candidate.  The is_hero
            # filter: C's MON_AT never holds the player (the port's
            # monster_at scans the actor map INCLUDING the hero --
            # the HANDOFF's m_at-filter lesson).
            if info[i] & ALLOW_M:
                pass  # a full candidate (the attack arm)
            elif not better_with_displacing or _undesirable_disp(world, mon, pos):
                continue
        if appr != 0:
            # C 1961-1967: the mtrack avoid arm -- a candidate square
            # the monster just left is skipped by the
            # `rn2(4 * (cnt - j))` lottery.  C's guard is
            # `jcnt = min(MTSZ, cnt - 1)` (1934) -- the walk reads at
            # most that many memory slots; the die is spent ONLY on a
            # remembered square, and a ZERO roll falls through to the
            # next slot (C's nested if -- the square is skipped when
            # ANY matching slot rolls nonzero).  C's `goto nxti`
            # (1966) skips the WHOLE candidate: the port's `break`
            # leaves the memory loop, so the skip rides a flag.
            skip_sq = False
            for j in range(min(MTSZ, len(poss) - 1)):
                if j >= len(mon.mtrack):
                    # C's zeroed slots never match a live square
                    break
                if pos == mon.mtrack[j] and _rn2(rng, 4 * (len(poss) - j)):
                    skip_sq = True
                    break
            if skip_sq:
                continue  # C 1966: nxti -- the candidate is skipped
        ndist = dist2(pos, goal)  # C 1969
        nearer = ndist < nidist
        # C 1971-1976's disjunction, in C's short-circuit order (the
        # appr == -2 preferred-range arm is dead -- m_balks is skipped):
        pick = False
        if appr == 1 and nearer:
            pick = True
        elif appr == -1 and not nearer:
            pick = True
        elif appr == 0:
            # C 1972: `!rn2(++chcnt)` -- the PRE-INCREMENT happens at
            # draw time (every confused candidate draws exactly once;
            # the first two disjuncts are false for appr == 0).  The
            # first candidate's die is rn2(1) == 0, so the first
            # confused candidate is ALWAYS selected -- the same fact
            # the appr != 0 arms get from 1976.
            chcnt += 1
            pick = not _rn2(rng, chcnt)
        if not pick and mmoved == MMOVE_NOTHING:
            # C 1976: the first selection is unconditional
            pick = True
        if pick:
            nix, niy = pos  # C 1977-1978
            nidist = ndist  # C 1979
            chi = i  # C 1980
            mmoved = MMOVE_MOVED  # C 1981
    if mmoved == MMOVE_NOTHING:
        # C 1988-2065: nothing selected (no nearer square for an
        # approacher): the unicorn teleport arm is dead; MMOVE_NOTHING
        return MMOVE_NOTHING, []
    # C 1989: `!u_at(nix, niy) && itsstuck(mtmp)` -- MMOVE_DONE, no
    # move (the port's stuck stand-in; C's m_digweapon_check arm 1992
    # is dead: no dig weapons).  The !u_at guard reads the mux/muy
    # stand-in (the hero's actual square).
    if (nix, niy) != hero.pos and is_stuck(mon):
        return MMOVE_DONE, []
    # C 2008-2011: an ALLOW_U candidate attacks the HERO's square --
    # the target becomes the hero (the mux/muy stand-in)
    if info[chi] & ALLOW_U:
        nix, niy = hero.pos
    # C 2012-2015: the hero's square -- NO MOVE (MMOVE_NOTHING; the
    # melee is the step's adjacent-attack arm's business)
    if (nix, niy) == hero.pos:
        return MMOVE_NOTHING, []
    # C 2023-2025: the ALLOW_M / mux-muy attack arms -- m_move_aggress
    # (the confused-monster or displaced-image attack; the mux/muy
    # stand-in is the hero's actual square -- C's per-monster mux/muy
    # memory has no port state, so the mux-muy disjunct is dead).  The
    # ALLOW_M bit is set only by the confused flag's ALLOW_ALL and by
    # pets (mtame) -- the aggression pairs (zombie maker, purple worm)
    # are dead (no zombies, no worms), so in practice a confused
    # monster attacks the monster in its target square here.
    if info[chi] & ALLOW_M:
        return m_move_aggress(world, mon, (nix, niy), rng)  # C 2023-2025
    # C 2027-2039: the ALLOW_MDISP arm -- the displacement swap
    if info[chi] & ALLOW_MDISP:
        from .mhitm import mdisplacem  # local import: mhitm imports nothing cyclic
        from .mhitu import M_ATTK_AGR_DIED, M_ATTK_DEF_DIED, M_ATTK_HIT
        from .rules import run_effects  # the generator driver

        other = world.monster_at((nix, niy))
        assert other is not None  # ALLOW_MDISP implies m_at() is !Null
        mstatus, events_disp = run_effects(
            world, mdisplacem(world, mon, other, False, rng), rng
        )
        if mstatus & (M_ATTK_AGR_DIED | M_ATTK_DEF_DIED):
            return MMOVE_DIED, events_disp
        if mstatus & M_ATTK_HIT:
            return MMOVE_MOVED, events_disp
        return MMOVE_DONE, events_disp
    # C 2041-2047: the region / boulder arms -- dead (no regions).
    # C 2053-2055: the move (remove_monster / place_monster are the
    # port's actor.pos assignment; msg_mon_movement is a named skip)
    mon.pos = (nix, niy)
    # C 2064: the tracking memory -- the square the monster just left
    # goes onto its mtrack (the tracking wave, PLAN-TRACK.md)
    mon_track_add(mon, (omx, omy))
    # C 1509: postmov's mintrap -- the port's walk-onto trigger IS
    # check_traps (the 30% stand-in, the module docstring's named
    # model); its events precede the door arm's (C's order: the trap
    # fires at 1509, the door arm runs at 1519+).  The death / off-map
    # arms (1510-1516) are the caller's: step.py reads the dead
    # monster off the events it applies.
    from .rules import run_effects  # the generator driver
    from .traps import check_traps  # local import: traps imports no cycle

    _, trap_events = run_effects(world, check_traps(world, mon.id, rng), rng)
    events += trap_events
    events += _postmov_door(world, mon, rng)
    # C 1662-1690: the postmov pickup tail -- the meat arms first, then
    # mpickstuff; a meat arm's death reports MMOVE_DIED (C 1667-1680's
    # early returns)
    tail_events, tail_status = monster_pickup_hook(world, mon, rng)
    events += tail_events
    if tail_status:
        return MMOVE_DIED, events
    return MMOVE_MOVED, events


def mcalcmove(mon: Monster, rng, m_moving: bool = True) -> int:
    """C: mcalcmove (src/mon.c 1126-1168) -- the movement points a
    monster earns for one round.

    The MSLOW / MFAST arms (1138-1146: the slow halving -- 1/3 lost
    below NORMAL_SPEED, 2/3 above -- and the fast +2/3) are named
    skips: the port carries no per-monster speed modifier (no
    Monster.mspeed -- C's mspeed is written only by slow-monster / haste
    monsters, all unported), so every monster reads its base
    ``mdata.mmove``.  The steed gallop arm (1148-1153) is dead (no
    steeds -- u.usteed is unrepresentable, the standing note).

    The ``m_moving`` arm (1155-1166) IS ported: the speed is randomly
    rounded to a multiple of NORMAL_SPEED (``mmove_adj = mmove % 12``;
    the remainder survives on a ``rn2(12) < mmove_adj`` draw).  A
    speed of 12+ is already a multiple of 12, so the draw is spent
    anyway (the port keeps C's unconditional draw -- the tripwire for
    the draw-order tests); a flat-stat demo monster (mdata None) has no
    table speed and earns nothing (the refill loop skips it -- C's
    every monster carries a mons[] row).

    One rng draw when ``m_moving`` and the monster has a table row."""
    if mon.mdata is None:
        # the flat-stat demo model: no table speed, and NO draw (C's
        # every monster carries a mons[] row, so C always draws)
        return 0
    mmove = mon.mdata.mmove
    if m_moving:
        # C 1162-1165: the random rounding (the MSLOW/MFAST adjustments
        # would fold in here once the speed modifier lands)
        mmove_adj = mmove % NORMAL_SPEED
        mmove -= mmove_adj
        if _rn2(rng, NORMAL_SPEED) < mmove_adj:
            mmove += NORMAL_SPEED
    return mmove


def refill_movement(world: World, rng) -> None:
    """C: allmain.c 231-235 -- the end-of-round movement ration: for
    every monster, ``mtmp->movement += mcalcmove(mtmp, TRUE)``.

    C runs the loop only when BOTH the hero and the monsters are out of
    steam (223: ``!monscanmove && u.umovement < NORMAL_SPEED``), i.e.
    once per game round; the port's step() is one round per call and
    the monster budget gate is unported (every monster acts once per
    turn -- the documented port model, tests/test_step.py's header), so
    the refill runs unconditionally at the end of every hero turn.
    The dead-monster / off-map zeroing arms (mon.c 1239-1251) zero the
    accumulator but never skip the refill itself: C's loop walks
    fmon unconditionally (234's comment -- dead monsters are purged at
    the end of their previous round, not here), so a dead monster
    still draws and accumulates.  Draw-free for flat-stat monsters."""
    for mon in world.actors.values():
        if mon.is_hero or mon.mdata is None:
            # C's fmon NEVER holds the player (the standing monster_at
            # lesson); the flat-stat demo monsters keep their model
            continue
        mon.movement += mcalcmove(mon, rng, True)  # C 235: fmon walk


def _covetous_intruder(world: World, mon: Monster) -> Optional[Monster]:
    """C: monmove.c 1783-1793 -- the covetous arm's intruder head.

    A covetous monster whose GOAL square holds another monster within
    attacking distance (``dist2 <= 2`` -- C's 5.0 fix, the old
    ``< 2`` disallowed the diagonal adjacency) attacks that monster
    instead of walking.  The goal is ``Monster.mgoal`` when it is set
    (the field landed with Wave 74; no writer sets it yet), else the
    hero's actual square -- the standing mux/muy stand-in (the module
    docstring's divergence note); C's ``isok(tx, ty)`` guard is the
    standing in-bounds rule.

    Returns the intruder (a NON-self monster on the goal square) or
    None -- a flat-stat monster (no table row) is never covetous, and
    with no goal memory the arm stays dormant for the demo fixtures.
    C's ``gb.bhitpos`` / ``gn.notonhead`` writes (1794-1795) are the
    long-worm tail case, dead with mattackm's own skip."""
    ptr = mon.mdata
    if ptr is None or not is_covetous(ptr):
        return None
    # C 1783-1784: `mtmp->mgoal` -- the per-monster goal memory (the
    # gold a leprechaun covets); no writer yet, so the field stays None
    # and the hero's actual square stands in (the standing mux/muy
    # stand-in -- the module docstring's divergence note).
    tx, ty = mon.mgoal if mon.mgoal is not None else world.hero.pos
    intruder = world.monster_at((tx, ty))
    if intruder is not None and not intruder.is_hero and intruder is not mon:
        if dist2(mon.pos, (tx, ty)) > 2:
            # C 1793's `<= 2` (the 5.0 fix, 1791-1792's comment)
            return None
        return intruder
    # the goal square holds no monster (or only the hero / self):
    # C's monster_at never holds the player -- the port's actor map
    # does, and the is_hero filter keeps the arm dormant (the standing
    # m_at-filter lesson); the intruder != mtmp test (1790) is C's own.
    return None


def m_move_aggress(
    world: World, mon: Monster, pos: Pos, rng
) -> Tuple[int, List[Event]]:
    """C: monmove.c#m_move_aggress (2089-2119) -- the monster attacks
    the monster in its target square.  Returns ``(mstatus, events)`` --
    C's MMOVE_DIED (the aggressor died attacking) or MMOVE_DONE, and
    the combat's messages.

    The live subset: the ``m_at`` head (gb.bhitpos / gn.notonhead are
    dead -- no long worms; the target is the monster's own square),
    ``mattackm``, the AGR_DIED / death early exit, the return-attack
    arm (2105-2117: ``(res & (HIT|DEF_DIED)) == HIT && rn2(4) &&
    mtmp2->movement > rn2(NORMAL_SPEED)`` -- the defender's movement
    accumulator is spent, then it counter-attacks; DEF_DIED ->
    MMOVE_DIED).

    The return-attack gate reads ``Monster.movement``, refilled once
    per round by ``refill_movement`` (Wave 63's mcalcmove); a monster
    that acted last round usually carries a full ration and the gate
    fires -- the same shape as C (a zeroed accumulator cannot pass)."""
    from .mhitm import mattackm  # local import: mhitm imports nothing of ours
    from .rules import run_effects  # the generator driver

    mtmp2 = world.monster_at(pos)
    events: List[Event] = []  # C 2090's local
    mstatus = 0  # C 2093: M_ATTK_MISS
    if mtmp2 is not None and not mtmp2.is_hero:
        mstatus, atk_events = run_effects(world, mattackm(world, mon, mtmp2, rng), rng)
        events += atk_events
    from .mhitu import M_ATTK_AGR_DIED, M_ATTK_DEF_DIED, M_ATTK_HIT

    if (mstatus & M_ATTK_AGR_DIED) or not mon.alive:
        # C 2102-2103: the aggressor died
        return MMOVE_DIED, events
    # C 2105-2117: the return attack -- the defender (the stationary
    # monster) counter-attacks when it landed a clean hit and its
    # movement accumulator allows it (refill_movement keeps it stocked;
    # a monster that never earned a ration still cannot pass).
    if (
        mtmp2 is not None
        and not mtmp2.is_hero
        and (mstatus & (M_ATTK_HIT | M_ATTK_DEF_DIED)) == M_ATTK_HIT
        and _rn2(rng, 4)
        and mtmp2.movement > _rn2(rng, NORMAL_SPEED)
    ):
        if mtmp2.movement > NORMAL_SPEED:
            mtmp2.movement -= NORMAL_SPEED
        else:
            mtmp2.movement = 0
        ret_status, ret_events = run_effects(
            world, mattackm(world, mtmp2, mon, rng), rng
        )
        events += ret_events
        # C 2115-2116: the defender is the ORIGINAL aggressor now --
        # its death is MMOVE_DIED
        if ret_status & M_ATTK_DEF_DIED:
            return MMOVE_DIED, events
    return MMOVE_DONE, events


def _postmov_door(world: World, mon: Monster, rng) -> List[Event]:
    """C: monmove.c#postmov's door arm (1519-1621) -- the monster ENDED
    its move on a door square: the amorphous flow-under, the unlock
    (UNLOCKDOOR, Wave 77), the open (OPENDOOR) and the smash-down
    (doorbuster) arms.  `UnblockDoor` (1528-1536) is the doormask
    write + `recalc_block_point` + `vision_recalc`; the port writes
    the mask and recalculates the block point (the step's monster
    phase already refreshed the sight).

    The trapped-door arms (the MKoT disarm, mb_trapped) are dead (no
    artifacts, no monster explosion); C's `canseeit` ladder reads the
    port's `can_see`
    (the hero's view) for the see/hear lines and `m_can_see_u` for the
    monster-visibility half of C's `canspotmon` (the house idiom --
    the port has no per-monster knowledge state).

    The shop repair damage (1618-1620) is a named skip (the shop
    damage billing wave)."""
    pos = mon.pos
    if not world.map.in_bounds(pos):
        return []
    tile = world.map.tile_at(pos)
    if not is_door(tile.typ):
        return []
    ptr = mon.mdata
    assert ptr is not None
    if passes_walls(ptr):
        # C 1521: `!passes_walls(ptr)` -- a wall-walker does not need
        # to open doors (the door arm is skipped for it)
        return []
    mask = tile.door_mask
    btrapped = bool(mask & DoorMask.TRAPPED)  # C 1524
    flags = mon_allowflags(world, mon)
    canseeit = can_see(world, pos)  # C 1467: the canseeit init
    if amorphous(ptr) and mask & (DoorMask.LOCKED | DoorMask.CLOSED):
        # C 1548-1553: the amorphous flow-under (no door change).  The
        # verb: C reads fog cloud / S_LIGHT as "flows", everything
        # else amorphous "oozes" (the port has no fog cloud; the
        # S_LIGHT arm is dead -- no light monster is amorphous).
        if canseeit and m_can_see_u(world, mon):
            verb = "flows" if ptr.mlet == S_LIGHT else "oozes"
            return [MessageEvent(f"The {mon.name} {verb} under the door.")]
        return []
    if mask & DoorMask.LOCKED and flags & UNLOCKDOOR:
        # C 1554-1575: the UNLOCK arm -- a monster carrying a locking
        # tool (UNLOCKDOOR: monhaskey or a Rider) unlocks AND opens the
        # locked door.  UnblockDoor's mask: `!btrapped ? D_ISOPEN :
        # D_NODOOR` (a trapped door is REMOVED -- C's mb_trapped
        # explosion then runs; the port keeps the mask write and the
        # named-skip shape of the open arm: no explosion, no death
        # check, no message on the trapped path).  C's MKoT disarm
        # head (1538-1547, has_magic_key) is dead -- no artifacts.
        tile.door_mask = DoorMask(0) if btrapped else DoorMask.ISOPEN
        recalc_block_point(world, pos)
        if btrapped:
            return []
        if canseeit and m_can_see_u(world, mon):
            return [MessageEvent(f"The {mon.name} unlocks and opens a door.")]
        if canseeit:
            return [MessageEvent("You see a door unlock and open.")]
        return []
    if mask == DoorMask.CLOSED and flags & OPENDOOR:
        # C 1576-1592: open the door (UnblockDoor: the doormask write
        # + recalc_block_point; the trapped sub-arm's mb_trapped is
        # dead -- no monster explosion; C's MKoT disarm head above
        # already cleared the TRAPPED bit for a key-holder)
        tile.door_mask = DoorMask(0) if btrapped else DoorMask.ISOPEN
        recalc_block_point(world, pos)
        if canseeit and m_can_see_u(world, mon):
            return [MessageEvent(f"The {mon.name} opens a door.")]
        if canseeit:
            return [MessageEvent("You see a door open.")]
        return []
    elif mask & (DoorMask.LOCKED | DoorMask.CLOSED):
        # C 1593-1621: the doorbuster arm (mfndpos only let it here:
        # BUSTDOOR / thrudoor).  The mask: `btrapped || (locked &&
        # !rn2(2))` -- D_NODOOR (the door is REMOVED) on the true arm,
        # D_BROKEN otherwise; the die is spent ONLY on a locked door
        # (C's `D_LOCKED &&` short-circuit).  The shop repair damage
        # (1618-1620) is a named skip.
        # (a CLOSED door without OPENDOOR also lands here -- C's mfndpos
        # refuses that square to a non-doorbuster, so the arm is only
        # reachable by a BUSTDOOR / thrudoor monster in C.)
        b = btrapped or (mask & DoorMask.LOCKED and not _rn2(rng, 2))
        tile.door_mask = DoorMask(0) if b else DoorMask.BROKEN
        recalc_block_point(world, pos)
        if canseeit and m_can_see_u(world, mon):
            return [MessageEvent(f"The {mon.name} smashes down a door.")]
        if canseeit:
            return [MessageEvent("You see a door crash open.")]
        return []
    return []


def monster_search_hook(
    world: World, mon: Monster, rng, appr: int = -1, goal: Optional[Pos] = None
) -> Optional[Tuple[bool, Pos, int]]:
    """C: monmove.c 1893-1906's caller gate + the walk-toward-the-find:
    the ``(!mpeaceful || !rn2(10))`` draw (HOSTILES SPEND NO DRAW --
    C's `!mtmp->mpeaceful` short-circuits the `!rn2(10)`), then
    ``m_search_items``; the returned goal is the square the monster's
    move logic walks toward (C's `*ggx/*ggy` -- the found item's
    square, or the caller's goal when the search found nothing),
    `done` is C's TRUE return (the own-square hit: the caller skips
    the walk and goes straight to the pickup tail), and `appr` is C's
    out-parameter (the finish tail may REWRITE it -- a fleeing
    monster that finds loot marks appr = 1, C 1444-1449; the caller
    passes the 1859-1874 value it computed BEFORE the gate).

    The `goal` parameter is C's `*ggx/*ggy` AT THE GATE (1908): the
    caller's mux/muy init -- or the tracking wave's track-rewritten
    goal (C 1882-1890 runs BEFORE the gate and rewrites the same
    variables).  None falls back to the hero's square (the mux/muy
    stand-in).

    The combat skip LANDED (C 1894-1906): when the monster is LINED UP
    on the hero (`m_lined_up`) within throwing range, an APPROACHING
    (appr == 1) monster skips the search (C's `appr != 1 || !in_line`
    gate -- "Monsters in combat won't pick stuff up, avoiding the
    situation where you toss arrows at it and it has nothing better to
    do than pick the arrows up.").  The range term reads the HERO's
    row's throws_rocks (C's `gy.youmonst.data` quirk) and the hero's
    flat ustr (ACURRSTR / 2 + 1).

    Returns None when the gate did not pass (no search ran -- the
    caller keeps its hero walk), else `(done, goal, appr)`."""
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
    # C 1894-1906: the in_line combat skip -- a lined-up monster
    # within throwing range and an APPROACHING one do not stop to
    # loot.  C's draws short-circuit the same way (the lined_up
    # gate's clear_path spends no die; no draw is ported in the
    # boulder arms either).
    if appr == 1 and _in_line(world, mon):
        return None
    # C's *ggx/*ggy at the gate (the track-rewritten goal when one
    # exists -- the tracking wave); the hero's square is the mux/muy
    # stand-in
    gate_goal = goal if goal is not None else world.hero.pos
    done, goal, appr = m_search_items(world, rng, mon, gate_goal, appr)
    return (done, goal, appr)


def _in_line(world: World, mon: Monster) -> bool:
    """C: monmove.c 1894-1897 -- `lined_up(mtmp) && distmin(...) <=
    (throws_rocks(gy.youmonst.data) ? 20 : ACURRSTR / 2 + 1)`.  C's
    throws_rocks reads the HERO's row (youmonst, not mtmp -- a C
    quirk kept verbatim; a rock-throwing hero throws further, which
    is the arm's intent).  The hero's flat ustr stands for ACURRSTR
    (the standing no-STR18 rule, core.kick's precedent).  The
    `lined_up` half itself lives in core.mthrowu (local import: the
    mthrowu -> monmove cycle is broken at the call site)."""
    from .mthrowu import m_lined_up  # local import: mthrowu imports monmove

    if not m_lined_up(world, mon):
        return False
    hero = world.hero
    hero_row = hero.mdata
    limit = (
        20
        if hero_row is not None and throws_rocks(hero_row)
        else you(hero).ustr // 2 + 1
    )
    return distmin(mon.pos, hero.pos) <= limit


def monster_pickup_hook(world: World, mon: Monster, rng) -> Tuple[List[Event], int]:
    """C: monmove.c#postmov's pickup tail (1662-1690): the monster
    ENDED its move (MMOVE_MOVED / MMOVE_DONE) on a square with an
    object and can move -- the MEAT arms first (1666-1680: a
    metallivorous monster eats metal, a cube eats / engulfs anything,
    a corpse-eater eats a corpse), then ``mpickstuff`` (1682).

    Returns ``(events, status)`` -- `status` is C's postmov early
    return: ``MMOVE_DIED`` when a meat arm reported the monster's death
    (meatmetal's 2; the meatobj / meatcorpse ``>= 2`` arms are
    unreachable in the live subset -- no polymorph), else 0.

    The port's stand-in for C's `mcanmove` is the stuck / asleep
    stand-in (the port has no mcanmove/mfrozen pair).  The minvis /
    worm newsym tail (1685-1689) is a display no-op."""
    if is_stuck(mon) or is_asleep(mon):
        return [], 0
    if not world.items_at(mon.pos):
        return [], 0
    events: List[Event] = []
    # C 1666-1669: the rock-mole / rust-monster arm
    if mon.mdata is not None and metallivorous(mon.mdata):
        meat_events, res = meatmetal(world, mon, rng)
        events += meat_events
        if res == 2:
            return events, MMOVE_DIED  # C: postmov returns MMOVE_DIED
    # C 1672-1675: the gelatinous-cube arm
    if mon.mdata is not None and mon.mdata.pmidx == PM_GELATINOUS_CUBE:
        meat_events, res = meatobj(world, mon, rng)
        events += meat_events
        if res >= 2:
            return events, res  # C: died or forced off the level
    # C 1677-1680: the purple-worm / ghoul arm
    if mon.mdata is not None and corpse_eater(mon.mdata):
        meat_events, res = meatcorpse(world, mon, rng)
        events += meat_events
        if res >= 2:
            return events, res
    # C 1682: the pickup itself (C's boolean return only rewrites
    # mmoved to MMOVE_DONE inside postmov; the port's mpickstuff
    # returns its events, and the caller keeps its own mmoved)
    events += mpickstuff(world, mon, rng)
    return events, 0


# ------------------------------------------------------------
# the catchup machinery (the catchup wave, PLAN-CATCHUP.md)
# ------------------------------------------------------------

# C: global.h 135's LARGEST_INT -- the mon_catchup_elapsed_time
# paranoia clamp (dog.c 646-649).
LARGEST_INT = 32767


# ------------------------------------------------------------
# the tracking memory (the tracking wave, PLAN-TRACK.md)
# ------------------------------------------------------------

# C: monst.h 116's MTSZ -- the per-monster track memory depth.
MTSZ = 4


def mon_track_add(mon: Monster, pos: Pos) -> None:
    """C: mon_track_add (monmove.c 76-86) -- push the square the
    monster just left onto its memory (newest FIRST, the 4-deep shift;
    C's loop runs the whole MTSZ array -- the port's list is capped at
    MTSZ entries, the tail drops off exactly like C's slot 3).
    Writers: the two walk tails (m_move 2064, dog_move 1315) and
    (through ``rloc_to``) C's teleport move.  DRAW-FREE."""
    mon.mtrack.insert(0, pos)
    del mon.mtrack[MTSZ:]


def mon_track_clear(mon: Monster) -> None:
    """C: mon_track_clear (monmove.c 88-92) -- zero the memory.
    Writers today: the flee tail (``scrolls._monflee_untimed``) and
    ``rloc_to`` (C: teleport.c 1683); C's clone (makemon.c 896) and
    vault (vault.c 230) callers stay named skips (no clone_mon, no
    vaults).  DRAW-FREE."""
    mon.mtrack.clear()


def can_track(ptr: Optional[PerMonst]) -> bool:
    """C: can_track (mondata.c 621-628) -- can the monster track well?
    The Excalibur arm (625) is dead (no artifacts); the live test is
    the row's EYES.  A flat-stat demo monster (no row) answers True:
    C's ``haseyes`` reads a real row's flags and the demo kinds all
    carry eyes (the standing flat-stat rule -- mmove never runs on one
    anyway).  DRAW-FREE."""
    if ptr is None:
        return True
    return not bool(ptr.mflags1 & M1_NOEYES)


def set_mon_lastmove(mon: Monster, turn: int) -> None:
    """C: set_mon_lastmove (dog.c 286-290) -- ``mlstmv = svm.moves``.

    The port stamps the monster's move clock with ``world.turn``.
    C's caller is the monster move itself (every actor that moves is
    stamped); the port stamps at the step's ``_monster_turn`` call
    site (the move that follows).
    """
    mon.lastmove = turn


def update_mlstmv(world: World) -> None:
    """C: update_mlstmv (dog.c 294-298) -- stamp EVERY monster's move
    clock before the level is saved.

    C's caller is goto_level (do.c 1649, before savelev at 1657):
    "current monsters are becoming inactive".  The port's goto_level
    calls it before parking the map (the C order); the stamp is what
    lets the revisit catchup (mon_catchup_elapsed_time, called from
    the goto_level getlev half) measure the time away.
    """
    for mon in world.actors.values():
        # C's fmon is the CURRENT level's monster list: the player is
        # never on it (the standing rule) and neither is a monster of
        # another level -- those keep their own (older) clocks, which
        # is exactly what the revisit catchup measures against
        if mon.is_hero or mon.lev != world.lev:
            continue
        set_mon_lastmove(mon, world.turn)


def mon_catchup_elapsed_time(world: World, mon: Monster, nmv: int, rng) -> None:
    """C: mon_catchup_elapsed_time (dog.c 630-727) -- heal / de-stress
    a monster for the time spent on another level.

    The full arm chain, in C's order:

    - the ``LARGEST_INT`` paranoia clamp (646-649); C's DEBUG /
      impossible heads (636-645) are a named skip (no DEBUG build);
    - the blind / frozen / fleetime counters (653-670): each
      floor-clamps at 1 ("set to 1 and allow final decrement in
      movemon()").  The port reads ``blind`` / ``mfleetim`` directly;
      the frozen counter is the ``stuck`` stand-in (the standing
      rule, tame.py's precedent);
    - the temporary-trouble escapes (673-678): trapped (``stuck``
      stand-in) ``rn2(imv + 1) > 40 / 2``, confused ``> 50 / 2``,
      stunned ``> 10 / 2``;
    - the meal (681-686): ``imv > meating`` finishes the meal
      (``finish_meating``'s ``meating = 0`` half -- the mimic disguise
      reset is a named skip, no M_AP_TYPE), else the counter drops;
    - ``mspec_used`` (687-690);
    - the tameness decay (693-701): ``wilder = (imv + 75) / 150``,
      then the three-arm chain -- decay (``mtame > wilder``), untame
      (``mtame > rn2(wilder)``), hostile (the else).  The ``rn2`` die
      is DRAWN ONLY when the first arm misses: at ``wilder == 0`` C
      would call ``rn2(0)`` (the port's ``_rn2`` raises -- the
      C-faithful reading is that a die at wilder 0 is unreachable,
      and it is: ``mtame > 0 == wilder`` misses only with mtame == 0,
      and the arm is gated on ``mtame`` truthy);
    - the pet starvation pre-check (705-712): a non-minion carnivore /
      herbivore pet past ``hungrytime + 500`` at low hp or
      ``hungrytime + 750`` goes WILD instead of dying on the next
      ``dog_move`` (the port's ``isminion`` reads the row's M2_MINION,
      the dogmove._is_minion_mon precedent);
    - the leashed-monster arm (714-719) is a NAMED SKIP (no leash);
    - the heal (721-724): ``healmon(mtmp, imv, 0)`` with the
      ``imv /= 20`` for a non-regenerating row -- the port's
      ``rules.heal`` (nxtra=0) is the same cap-at-max shape, silent
      (C's healmon prints nothing);
    - ``set_mon_lastmove(mtmp)`` (726).

    Draw discipline: the ONLY die is the untame arm's ``rn2(wilder)``
    (and only for a pet whose decay misses both other arms -- a rare
    separation); every other arm is draw-free, so no pinned ``SeqRng``
    budget moves.
    """
    from .mondata import carnivorous, herbivorous, is_minion, regenerates
    from .rules import heal  # local import: rules reads no cycle here

    # C 646-649: the paranoia clamp
    if nmv >= LARGEST_INT:
        imv = LARGEST_INT - 1
    else:
        imv = nmv

    # C 653-658: the blind counter (the floor-at-1 clamp)
    if mon.blind:
        if imv >= mon.blind:
            mon.blind = 1
        else:
            mon.blind -= imv
    # C 659-664: the frozen counter -- the `stuck` stand-in
    if is_stuck(mon):
        if imv >= mon.stuck:
            mon.stuck = 1
        else:
            mon.stuck -= imv
    # C 665-670: the fleetime counter
    if mon.mfleetim:
        if imv >= mon.mfleetim:
            mon.mfleetim = 1
        else:
            mon.mfleetim -= imv

    # C 673-678: the temporary-trouble escapes
    if is_stuck(mon) and _rn2(rng, imv + 1) > 40 // 2:
        mon.stuck = 0
    if mon.confused and _rn2(rng, imv + 1) > 50 // 2:
        mon.confused = 0
    if mon.stunned and _rn2(rng, imv + 1) > 10 // 2:
        mon.stunned = 0

    # C 681-686: the meal
    if mon.meating:
        if imv > mon.meating:
            mon.meating = 0  # C: finish_meating (the mimic half skipped)
        else:
            mon.meating -= imv
    # C 687-690: the special-ability cooldown
    if imv > mon.mspec_used:
        mon.mspec_used = 0
    else:
        mon.mspec_used -= imv

    # C 693-701: the tameness decay -- one 150-move unit per
    # (imv + 75) / 150, the three-arm chain
    if mon.mtame:
        wilder = (imv + 75) // 150
        if mon.mtame > wilder:
            mon.mtame -= wilder  # less tame
        elif mon.mtame > _rn2(rng, wilder):
            mon.mtame = 0  # untame
        else:
            mon.mtame = 0
            mon.mpeaceful = False  # hostile!

    # C 705-712: the pet starvation pre-check -- a carnivore / herbivore
    # pet that WOULD have starved to death goes wild instead of dying on
    # the next dog_move()
    ptr = mon.mdata
    if (
        mon.mtame
        and (ptr is None or not is_minion(ptr))
        and ptr is not None
        and (carnivorous(ptr) or herbivorous(ptr))
    ):
        edog = mon.edog
        if edog is not None and (
            (world.turn > edog.hungrytime + 500 and mon.hp < 3)
            or world.turn > edog.hungrytime + 750
        ):
            mon.mtame = 0
            mon.mpeaceful = False

    # SKIP: dog.c 714-719 -- needs leash — the leashed-monster impossible arm

    # C 721-724: the heal -- a non-regenerating monster heals imv / 20
    heal_amt = imv
    if ptr is None or not regenerates(ptr):
        heal_amt = imv // 20
    if heal_amt > 0 and mon.hp < mon.max_hp:
        heal(world, mon.id, heal_amt, message=False)

    # C 726: stamp the clock the catchup just paid for
    set_mon_lastmove(mon, world.turn)


__all__ = [
    "ALLOW_ALL",
    "ALLOW_M",
    "ALLOW_TRAPS",
    "ALLOW_U",
    "BUSTDOOR",
    "MAGICAL_CLASSES",
    "MMOVE_DIED",
    "MMOVE_DONE",
    "MMOVE_MOVED",
    "MMOVE_NOTHING",
    "MMOVE_NOMOVES",
    "MTSZ",
    "OPENDOOR",
    "PRACTICAL_CLASSES",
    "SQSRCHRADIUS",
    "UNLOCKDOOR",
    "can_carry",
    "can_track",
    "can_touch_safely",
    "curr_mon_load",
    "max_mon_load",
    "mfndpos",
    "m_search_items",
    "mon_catchup_elapsed_time",
    "mon_track_add",
    "mon_track_clear",
    "mmove",
    "set_mon_lastmove",
    "update_mlstmv",
    "mon_allowflags",
    "mon_would_consume_item",
    "mon_would_take_item",
    "monhaskey",
    "meatcorpse",
    "meatmetal",
    "meatobj",
    "monster_pickup_hook",
    "monster_search_hook",
    "mpickstuff",
    "searches_for_item",
    "wake_nearto_core",
]
