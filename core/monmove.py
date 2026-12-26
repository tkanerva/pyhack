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
                tail 1662-1690, the caller gate 1893-1906, the
                flee primitive monflee() 461-530 (the timed half,
                Wave 143's peacefuls_respond; the scroll's untimed
                call stays core.scrolls._monflee_untimed's subset)
  src/mon.c     setmangry() 4274-4327 + peacefuls_respond()
                4171-4266 (Wave 143 -- the anger bookkeeping the
                kick / throw / tame waves left as named skips;
                the function docstrings carry each arm's rows)
  src/muse.c    searches_for_item() 2705-2792
  src/trap.c    m_harmless_trap() 1106-1190 (the live subset)
  src/dogmove.c could_reach_item() 1363-1371 (ported in core.place)
  src/shk.c     costly_spot() 5371-5385 (already in core.shk)

STUBs / named skips (each with the machinery it waits for):

  SKIP: monmove.c 1385 — needs paralysis — C's ``helpless()`` (monst.h 262; the port's sleep stand-in is ``is_asleep``: no paralysis, no unconscious state)
  SKIP: mon.c 2417-2422 — needs zombies — ``mm_2way_aggression``'s zombie-maker-vs-zombie-form pair (no zombie machinery)
  - C's `helpless()` is the port's sleep stand-in (`is_asleep`): the
    port has no paralysis, and C's helpless also covers unconscious.
  - C's `mm_aggression` / `mm_2way_aggression` (mon.c 2392-2452): the
    purple-worm-vs-shrieker pair LANDED with Wave 201 (the worm
    system, core.worm), which is also the first ALLOW_TM producer;
    the zombie-maker pair is still dead (no zombie machinery), so
    `ALLOW_M` comes from that pair, the confused flag's ALLOW_ALL,
    and the pet (mtame) arm.  `m_move_aggress` / `mattackm` /
    `mdisplacem` LANDED with Wave 62
    (core.mhitm); the return-attack accumulator gate reads
    `Monster.movement`, which `refill_movement` (Wave 63, this module)
    refills once per round -- `mcalcmove` (mon.c 1126-1168) is ported
    here: the MSLOW/MFAST arms are live since Wave 227 (Monster.mspeed),
    the steed gallop arm is named-skipped.
  SKIP: monmove.c 1180-1224 — needs monster-ranged — ``m_balks_at_approaching`` as a whole (``ranged_attk_available`` is a STUB in core.mhitu; the monster-wielded-weapon arms -- launcher+ammo / polearm / autoreturn -- are unported; appr -1 / -2 never produced)
  SKIP: monmove.c 1876-1877 — needs leprechauns — the ``leppie_avoidance`` arm (no leprechauns)
  - C's `m_balks_at_approaching` (monmove.c 1180-1224) is named-skipped
    as a whole: its live half needs `ranged_attk_available` (a STUB in
    core.mhitu) and the monster-wielded-weapon arms (launcher+ammo /
    polearm / autoreturn).  appr starts at C's 1859 value and keeps it
    through the 1867-1874 arms; the -1 (keep-away) and -2 (preferred
    range) outcomes are not produced.  The leppie_avoidance arm
    (1876) is dead (no leprechauns); the can_track arm (1882-1890)
    LANDED with the tracking wave (Wave 91, PLAN-TRACK.md): the goal
    rewrite and the ``mtrack`` backtracking lottery (1961-1967) are
    live.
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
    core.teleport and the `tele_restrict` gate is live as of Wave
    212).
  - C's worm / boulder / dig / garlic / bars / region / sanctuary arms
    of the selection block (1941-1946, 1955-1967, 2041-2047) and of
    mfndpos: no boulders, no digging, no garlic, no iron
    bars, no regions.  The unicorn avoid arm reads `noteleport_level`
    (no such level) -- the NOTONL flag it sets is therefore never
    consulted (mfndpos's NOTONL gate is dead).
    Wave 201 added the worm arms: the `wormno` goto not_special head
    (1771-1772), worm_move (2059-2060), worm_nomove (2072-2073) and
    the purple-worm-vs-shrieker aggression pair with its ALLOW_TM
    gate.
  SKIP: monmove.c 1941-1946 — needs noteleport — the unicorn noteleport-level avoid arm (and the 1950-1951 NOTONL skip)
  SKIP: monmove.c 1955-1956 — needs kicked-location — ``m_avoid_kicked_loc``
  SKIP: monmove.c 1992-1993 — needs dig — ``m_digweapon_check`` (no dig weapons)
  SKIP: monmove.c 2041-2042 — needs region — ``m_in_out_region``
  SKIP: monmove.c 2044-2047 — needs boulders — the ALLOW_ROCK ``m_can_break_boulder`` arm
  SKIP: monmove.c 1624-1641 — needs ironbars — the postmov iron-bars arm (eat-through / pass-between)
  SKIP: mon.c 2099-2100 — needs boulders — the ``throws_rocks`` / ``m_can_break_boulder`` ALLOW_ROCK arm of mon_allowflags
  SKIP: mon.c 2109-2114 — needs ironbars — the ALLOW_BARS arm of mon_allowflags
  SKIP: mon.c 2119-2120 — needs sanctuary — the is_minion / is_rider ALLOW_SANCT arm of mon_allowflags
  SKIP: mon.c 2122-2123 — needs noteleport — the unicorn NOTONL arm of mon_allowflags
  SKIP: mon.c 2227-2228 — needs water — the IS_WATERWALL gate
  SKIP: mon.c 2230-2235 — needs ironbars — the IRONBARS gate of mfndpos
  SKIP: mon.c 2245-2248 — needs poison-gas — the poison-gas gate of mfndpos
  SKIP: mon.c 2250-2259 — needs grid-bugs — the diagonal gate (NODIAG / door / rogue-level / worm_cross disjuncts; the port allows every diagonal)
  SKIP: mon.c 2261-2264 — needs water — the LAVAWALL / pool / lava gates of mfndpos
  SKIP: mon.c 2325-2332 — needs sanctuary — the has_temple ALLOW_SANCT gate of mfndpos
  SKIP: mon.c 2334-2338 — needs garlic — the CLOVE_OF_GARLIC gate of mfndpos
  SKIP: mon.c 2339-2343 — needs boulders — the BOULDER gate of mfndpos
  SKIP: mon.c 2344-2348 — needs noteleport — the ``monlineu`` NOTONL gate of mfndpos
  SKIP: mon.c 2350-2352 — needs tight-squeeze — the ``bad_rock`` / ``cant_squeeze_thru`` diagonal gate
  SKIP: mon.c 2366-2367 — needs teleport-traps — the fixed-destination teleport-trap / ``hastrack`` ALLOW_TRAPS arm
  - `m_move`'s trapped-monster mintrap head (1735-1744) LANDED with
    Wave 72 (the head runs core.traps.mintrap -- the port's counter
    model replaces C's persistent mtrapped / rn2(40) escape lottery;
    the named skips are in core.traps.mintrap's docstring).  C's
    postmov mintrap (1509) stays the port's check_traps (the 30%
    stand-in).  `itsstuck` (1989) reads the port's stuck stand-in.
  - the meat system (postmov 1662-1690's meatmetal / meatobj /
    meatcorpse arms) LANDED with Wave 70 (below); what is NOT ported of
    it: `finish_meating` (its live readers are the mimic disguise and
    the dog meal -- `Monster.meating` is stock and ticked, and the
    `finish_meating` disguise reset LANDED with Wave 258), `meatbox`'s
    ICE_BOX / floor-effects
    half (the contents spill to the floor through the port's
    `flooreffects` / `place_object`; C's icebox rot is the cold-future
    wave), the `polyfood` /
    `slimer` newcham arm LANDED with Wave 137, the `mlevelgain`
    grow_up arm LANDED with Wave 145 -- the growth_tables machinery,
    the `mstoning` and
    `mhealup` arms and the weight heal ARE live), `revive_corpse` (no Rider revival),
    `mon_givit` (no gift arm), the pyrolisk-egg explode (the egg's
    corpsenm is never set to PM_PYROLISK -- typed eggs are later),
    `touch_artifact` (always True -- no artifacts; the standing skip),
    `is_mines_prize` / `is_soko_prize` (vacuous, the standing note).
  SKIP: mon.c 1378-1379 — needs cold — the ICE_BOX ``removed_from_icebox`` half of meatbox (the floor-effects half IS ported)
  SKIP: mon.c 1563-1573 — needs revival — the Rider-corpse ``revive_corpse`` arm of meatobj
  SKIP: mon.c 1683-1695 — needs revival — the Rider-corpse ``revive_corpse`` arm of meatcorpse
  SKIP: mon.c 1455-1456 — needs gift — ``mon_givit``
  SKIP: mon.c 1453-1454 — needs typed-eggs — the pyrolisk-egg explode (a generic egg's corpsenm is NON_PM)
  SKIP: mon.c 1976-1977 — needs artifacts — ``touch_artifact`` (always True; the plate also rides mon.c 1488 and 1592)
  SKIP: monmove.c 1417-1418 — needs sokoban — the ``is_mines_prize`` / ``is_soko_prize`` exclusion of m_search_items (vacuous: no mines, no sokoban)
  SKIP: mon.c 1874-1875 — needs sokoban — the ``is_mines_prize`` / ``is_soko_prize`` exclusion of mpickstuff
  SKIP: mon.c 1559-1560 — needs sokoban — the ``is_mines_prize`` / ``is_soko_prize`` exclusion of meatobj
  SKIP: monmove.c 1538-1547 — needs artifacts — the postmov MKoT disarm head (``has_magic_key``, artifact.c 2790)
  SKIP: monmove.c 1560-1562 — needs mb_trapped — the unlock arm's trapped-door explosion (no monster explosion / ``mstun`` / monster ``wake_nearto``)
  SKIP: monmove.c 1578-1580 — needs mb_trapped — the open arm's trapped-door explosion
  SKIP: monmove.c 1602-1604 — needs mb_trapped — the smash arm's trapped-door explosion
  - C's postmov MKoT disarm (1538-1547, `btrapped &&
    has_magic_key(mtmp)`) is DEAD -- no artifacts (artifact.c 2790,
    the Master Key of Thievery row).  The UNLOCK arm (1554-1575) and
    the UNLOCKDOOR half of `mon_allowflags` / `m_move`'s `can_unlock`
    (1768-1769) LANDED with Wave 77 (`monhaskey` below; the
    iswiz disjunct is dead -- no wizard-of-Yendor fixture; the
    is_rider disjunct is live for a real Rider).  The trapped-door
    sub-arms of the unlock / open / smash arms (C 1560-1562 /
    1578-1580 / 1602-1604, `mb_trapped`) are deferred: the port
    has no trapped-door monster explosion (no `Monster.mstun`, no
    monster `wake_nearto`).
  - `onscary` reads core.place.onscary, whose STUB answers False
    (no Elbereth, no scare-monster scroll on the floor).
  SKIP: monmove.c 1390-1391 — needs elbereth — the ``onscary`` gate of m_search_items (``core.place.onscary`` is a STUB answering False)
  SKIP: mon.c 2283-2286 — needs elbereth — the ``onscary`` gate of mfndpos (the same STUB)
  SKIP: muse.c 2710-2715 — needs elbereth — the floor ``onscary`` gate of searches_for_item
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
  SKIP: monmove.c 1893 — needs rogue-level — the ``!Is_rogue_level`` caller-gate test (no rogue level)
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
    leash; their markers live in core.dogmove) and `mon_arrive`'s
    migration half (no migrating monsters).
  SKIP: dog.c 418-627 — needs migration — ``mon_arrive``'s migration half (no migrating monsters; its mtrack-slot overloads are the tracking wave's own skip)
  - C's `check_gear_next_turn` tail of mpickstuff (misc_worn_check |=
    I_SPECIAL) has no port state (the monster worn-check machinery is
    unported) -- a named skip.  C's `mpickobj` is core.invent.addinv.
  SKIP: mon.c 1909 — needs mon-worn-gear — ``check_gear_next_turn`` (no ``misc_worn_check``)
  - C's `sobj_at(BOULDER, ...)` inside could_reach_item reads the real
    floor (core.place.could_reach_item), not place.py's stub.
  - `searches_for_item`'s unrepresented-type rows are dead: the port's
    WandType / PotionType / ScrollType enums lack some C members
    (WAN_CREATE_MONSTER, POT_HEALING-vs-SLEEPING_SICKNESS, ...), and an
    object of an unrepresented type cannot be on the floor, so those
    rows are vacuous rather than approximated.  The corpse arm's
    `cures_stoning` half needs the stoning machinery (named skip);
    its gloves half is live.  Wave 101's C verification also found the
    AMULET / TOOL / TIN / EGG arms unported (they ARE representable
    types):
  SKIP: muse.c 2728-2753 — needs monster-items — the unrepresented wand / potion / scroll rows (the port's enums lack those members; the rows are vacuous, never approximated)
  SKIP: muse.c 2778-2779 — needs stoning — the corpse arm's ``cures_stoning`` half (its gloves half IS live at 2776-2777)
  SKIP: muse.c 2754-2786 — needs monster-items — the AMULET / TOOL / TIN / EGG arms of searches_for_item (unported: the port's subset is the wand / potion / scroll / corpse-gloves rows only)

The C globals this port reads differently (documented divergences):

  - `mux/muy` (where the monster THINKS the hero is) IS port state now
    (Wave 233: `Monster.mux` / `Monster.muy`, written by `set_apparxy`
    -- monmove.c 2199-2268 -- at C's `m_move` call site 1763).  The
    readers follow C: m_search_items' `distmin(mux, muy) <
    SQSRCHRADIUS` radius test (1347) and trap gate's goal reset
    (1395-1397), the finish_search approach tail (1444), mfndpos's
    hero-square flag (2288), the `should_see` test (1863-1865), the
    track rewrite's gate (1882-1890), the ALLOW_U rewrite (2008-2011)
    and the `u_at` gate's refresh (2013-2014).  C's OTHER set_apparxy
    call sites (dochug 778, makemon 1394, mhitu 593, uhitm 5396,
    teleport 1702, dokick 109, dothrow 1017, mon.c 5535, dogmove 1356)
    are not wired yet -- m_move's own call is the one the m_move
    readers need.  mthrowu's `mux`/`muy` reads are the standing
    divergence (the module docstring there).
  - `Sokoban` (the boulder arm of mon_would_take_item) is constantly
    False; the huge-stack `LARGEST_INT` clamp of can_carry is
    dead (the port's quan is an int).  The `u.usteed` arm of can_carry
    (mon.c 2036-2037) is LIVE (Wave 253: a mounted steed picks up
    nothing, "to avoid shop abuse"; the can_carry docstring carries
    the arm).
  SKIP: monmove.c 1024 — needs sokoban — the ``!Sokoban`` gate of mon_would_take_item
  SKIP: mon.c 2009-2011 — needs large-stacks — the ``LARGEST_INT`` stack clamp of can_carry (the port's quan is an int)
  - `rn2` is threaded explicitly: the search takes the turn's rng as a
    parameter (C's `rn2` global is the moveloop's stream).
"""

from __future__ import annotations

from typing import Generator, List, Optional, Tuple

from . import engrave
from .events import Event, MessageEvent, MonsterStoneEvent
from .hacklib import dist2, distmin, is_asleep, is_blind, is_stuck
from .makemon import STRAT_WAITMASK  # C: makemon owns the STRAT_* bits
from .mondata import (
    acidic,
    amorphous,
    attacktype,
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
    perceives,
    resists_poison,
    resists_ston,
    slimeproof,
    humanoid,
    strongmonst,
    throws_rocks,
    touch_petrifies,
    unique_corpstat,
    vegan,
    verysmall,
)
from .monst import (
    AD_COLD,
    AD_ELEC,
    AD_FIRE,
    AT_ENGL,
    AT_GAZE,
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
from .mondata_data import (  # noqa: E402
    PM_FLESH_GOLEM,
    PM_IRON_GOLEM,
    PM_TENGU,
)
from .monst_defs import MapAppearance, NON_PM

# C: monst.h 244-250 -- the mimic-disguise light-blocker test (the
# disguise state rides the Monster, so the predicate takes the two
# fields; core.glyph owns it).
from .glyph import is_lightblocker_mappear  # noqa: E402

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
    accessible,
    is_door,
    you,
)
from .vision import (
    can_see,
    could_see,
    does_block,
    m_can_see,
    m_can_see_u,
    recalc_block_point,
    unblock_point,
)
from .worn import is_metallic, is_rustprone  # C: worn imports nothing of ours

# C: permonst.h 80 -- NORMAL_SPEED (the m_move_aggress return-attack
# accumulator's spend unit, monmove.c 2105-2117); core.monst_defs owns
# the constant (the experience.py precedent).
from .monst_defs import (
    MFAST,
    MSLOW,
    NORMAL_SPEED,
)  # noqa: E402  (import-after-use order)

# C: the PM_LIZARD corpse exemption of mpickstuff (mon.c 1883) -- the
# anchor set stops short of it, so the house idiom resolves it from the
# recorded C ordering (the PM_NAMES table).
PM_LIZARD = PM_NAMES.index("lizard")
# C: monmove.c 2227 PM_XORN (the set_apparxy gold-smelling xorn: Xorns
# can smell quantities of valuable metal like that in solid gold
# coins, treat as seen).
PM_XORN = PM_NAMES.index("xorn")
# C: monmove.c 2220 PM_DISPLACER_BEAST (the set_apparxy exception: a
# displaced hero is always located by the displacer beast itself).
PM_DISPLACER_BEAST = PM_NAMES.index("displacer beast")

# C: mon.c meatmetal's PM_RUST_MONSTER tests (1482 / 1489) and the
# mhealup macro's PM_NURSE (obj.h 326) -- the same anchor-set gap (the
# standing PM-names lesson).
PM_RUST_MONSTER = PM_NAMES.index("rust monster")

# C: mon.c 1417-1419's deadmimic corpse tests (the three mimics) -- the
# same anchor-set gap (the standing PM-names lesson).
PM_SMALL_MIMIC = PM_NAMES.index("small mimic")
PM_LARGE_MIMIC = PM_NAMES.index("large mimic")
PM_GIANT_MIMIC = PM_NAMES.index("giant mimic")
PM_NURSE = PM_NAMES.index("nurse")

# C: mon.c 2445-2447's mm_aggression pair (the purple worm eats
# shriekers) -- the same anchor recipe; the three rows are in the PM_NAMES
# table under these names.
PM_PURPLE_WORM = PM_NAMES.index("purple worm")
PM_BABY_PURPLE_WORM = PM_NAMES.index("baby purple worm")
PM_SHRIEKER = PM_NAMES.index("shrieker")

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
# dead bits -- ALLOW_BARS / ALLOW_DIG / NOGARLIC -- are not set by any
# ported arm, so they get no constant).
ALLOW_MDISP = 0x1000  # can displace a monster out of its way
ALLOW_TRAPS = 0x20000  # can enter traps
ALLOW_U = 0x40000  # can attack you
ALLOW_M = 0x80000  # can attack other monsters
ALLOW_TM = 0x100000  # can attack tame monsters (Wave 201: the
# worm's shrieker pair produces it, mfndpos gates a tame defender on it)
ALLOW_ALL = ALLOW_U | ALLOW_M | ALLOW_TM | ALLOW_TRAPS  # C: mfndpos.h 15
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
    SKIP: mon.c 1976-1977 — needs artifacts — ``touch_artifact`` (always True: no artifacts; the fourth arm is dropped)
    """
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

    The steed arm (2036-2037, Wave 253) IS live: a mounted steed never
    picks up stuff ("to avoid shop abuse") -- the port reads
    ``you(hero).usteed`` (the standing rider-state convention).
    A flat-stat monster (mdata None) reads as
    notake -- C's zeromonst carries nothing either.
    SKIP: mon.c 2009-2011 — needs large-stacks — the ``LARGEST_INT`` stack clamp (the port's quan is an int)
    """
    if mon.mdata is None:
        return 0
    if world is not None and not mon.is_hero and you(world.hero).usteed == mon.id:
        # C 2036-2037: steeds don't pick up stuff (to avoid shop abuse)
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

    The uball / uchain arms are dead (no punishment ball).
    SKIP: monmove.c 1003-1004 — needs punishment-ball — the ``uball`` / ``uchain`` arm
    SKIP: monmove.c 1024 — needs sokoban — the ``!Sokoban`` boulder gate"""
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
      half needs the stoning machinery (named skip).

    The invisibility / speed arms (C 2721-2725) are live since Wave
    227 (``Monster.minvis`` / ``invis_blkd`` / ``mspeed``): an
    invisibility source is wanted only while the monster is visible and
    has no gaze attack, a speed source until it IS fast.  The onscary
    floor gate (C 2711-2715) rides place.onscary's STUB (constantly
    False) -- dead.  Wave 101's C verification also found the AMULET /
    TOOL / TIN / EGG arms (C 2754-2786) unported (representable types,
    no subset row).
    SKIP: muse.c 2778-2779 — needs stoning — the corpse arm's ``cures_stoning`` half (the gloves half IS live at 2776-2777)
    SKIP: muse.c 2710-2715 — needs elbereth — the onscary floor gate (place.onscary's STUB)
    SKIP: muse.c 2728-2753 — needs monster-items — the unrepresented wand / potion / scroll rows (the port's enums lack those members; vacuous, never approximated)
    SKIP: muse.c 2754-2786 — needs monster-items — the AMULET / TOOL / TIN / EGG arms (unported: the port's subset is the wand / potion / scroll / corpse-gloves rows only)
    """
    if mon.mdata is None:
        return False
    ptr = mon.mdata
    otyp = item.otyp
    row = OBJECTS[otyp] if otyp else None
    if row is None:
        return False

    if is_animal(ptr) or mindless(ptr) or ptr.pmidx == PM_GHOST:
        return False

    wtname = _wand_name(item)
    ptname = _potion_name(item)
    # C 2721-2723: an invisibility source -- wanted only while the
    # monster is visible and has no gaze attack to give it away on
    if wtname == "MAKE_INVISIBLE" or ptname == "INVISIBILITY":
        return not mon.minvis and not mon.invis_blkd and not attacktype(ptr, AT_GAZE)
    # C 2724-2725: a speed source -- wanted until the monster IS fast
    if wtname == "SPEED_MONSTER" or ptname == "SPEED":
        return mon.mspeed != MFAST

    oclass = item.oclass
    if oclass == int(ObjClass.WAND):
        # C 2729's `obj->spe <= 0` is the CHARGES test; the port's
        # Item has no charges field (the wand machinery is unported),
        # so a hand-built fixture's spe 0 stays 0 and the row's
        # charged flag is the live reading.
        if item.spe <= 0 and not (row.charged and item.spe == 0):
            return False
        if wtname == "DIGGING":
            return not is_floater(ptr)
        if wtname == "POLYMORPH":
            return ptr.difficulty < 6
        if row.dir == RAY or wtname in ("STRIKING", "UNDEAD_TURNING", "TELEPORTATION"):
            return True
        return False
    if oclass == int(ObjClass.POTION):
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
    misc_worn_check); `mpickobj` is addinv.
    SKIP: mon.c 1909 — needs mon-worn-gear — ``check_gear_next_turn`` (no ``misc_worn_check``)
    SKIP: mon.c 1874-1875 — needs sokoban — the ``is_mines_prize`` / ``is_soko_prize`` exclusion (vacuous: no mines, no sokoban)
    """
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
    the turn's rng through dogfood's obj_resists lottery).
    SKIP: monmove.c 1390-1391 — needs elbereth — the ``onscary`` gate (``core.place.onscary`` is a STUB answering False)
    SKIP: monmove.c 1417-1418 — needs sokoban — the ``is_mines_prize`` / ``is_soko_prize`` exclusion (vacuous: no mines, no sokoban)
    """
    from .traps import t_at  # local import: traps imports nothing of ours

    # C's mux/muy (the monster's MEMORY of the hero -- Monster.mux /
    # Monster.muy, set_apparxy's, Wave 233) and C's *ggx/*ggy (the
    # walk goal) are SEPARATE: the tracking arm (C 1882-1890) rewrites
    # ggx BEFORE the gate, and the search reads mux/muy for the radius
    # test (1347) and the finish rewrite (1444).  The `goal` parameter
    # is the incoming ggx; hero_pos is C's mux/muy.
    hero_pos = (mon.mux, mon.muy)  # C's mux/muy (Wave 233)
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
            # C 1384-1388: don't circle an immobile / hidden / disguised
            # monster (the paralysis arm reads the sleep stand-in,
            # is_asleep; C's `mappearance && !iswiz` disguised arm reads
            # the mimic disguise -- the iswiz disjunct is dead, no
            # wizard-of-Yendor fixture)
            mtoo = world.monster_at(pos)
            if mtoo is not None and (
                is_asleep(mtoo)
                or mtoo.mundetected
                or mtoo.mappearance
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


def _mlevelgain(item: Item) -> bool:
    """C: obj.h 325's mlevelgain(obj): ofood && corpsenm == PM_WRAITH
    (a wraith corpse -- the grow_up arm's predicate, C mon.c 1422).
    The anchor resolves through PM_NAMES (the standing anchor-recipe
    lesson: the monst re-export set stops short of it)."""
    return _ofood(item) and item.corpsenm == PM_NAMES.index("wraith")


def _polyfood(item: Item) -> bool:
    """C: obj.h 321-324's polyfood(obj): ofood && corpsenm >= LOW_PM &&
    (pm_to_cham(corpsenm) != NON_PM || dmgtype(&mons[corpsenm],
    AD_POLY)) -- a corpse that CHAMs or a CHAMELEON-like corpse (the
    xorn / chameleon / gremlin / lemon / shambling-mound rows carry
    AD_POLY; the were-forms cham into their base shape).  The port has
    no `cham` field, so the C pm_to_cham half (mon.c 535-555's switch)
    is the table's AD_POLY row bit -- a documented approximation (the
    cham-only rows answer False in the port)."""
    from .mondata import dmgtype  # local import: mondata is safe
    from .monst_defs import AD_POLY, LOW_PM

    if not _ofood(item) or item.corpsenm < LOW_PM:
        return False
    row = MONS[item.corpsenm]
    return row is not None and dmgtype(row, AD_POLY)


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
    empty today, so the spill always lands.
    SKIP: mon.c 1378-1379 — needs cold — the ICE_BOX ``removed_from_icebox`` arm"""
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
                f"{surface(world, (x, y))}."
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
    ``mcureblindness``'s blind clear), the polyfood / slimer newcham
    arm (1421 / 1427-1431 -- the slimer passes ``&mons[PM_GREEN_SLIME]``
    as C's ``mntmp``, the polyfood corpse passes None -- newcham's
    random pick -- and ``vis ? NC_SHOW_MSG : NO_NC_FLAGS`` is the port's
    ``show_msg``; the arm is gated on ``can_polymorph`` per the traps.py
    §1.7 convention -- C's newcham refuses a !polyok target silently,
    so the port's gate answers the same world), and the mstoning arm
    (C 1437-1445: the poly_when_stoned head is dead -- no Stoned state
    -- so the arm reduces to ``!resists_ston`` + the "turns to stone!"
    line + ``monstone``, which KILLS via the port's forced-kill shape).

    The mlevelgain grow_up arm (C 1422 / 1432-1436) is LIVE (Wave 145,
    the growth_tables machinery): a wraith corpse grows the eater
    (``grow_up(mtmp, (struct monst *)0)``, the pet gate C 1433-1434's
    ``m_lev < data->mlevel + 15`` included; the grower's events ride
    this list -- the Wave-144 producer lesson).
    The named skips (each with its C span): the uball / uchain arms
    (1407-1411 -- no punishment ball), the pyrolisk-egg explode
    (1453-1454 -- typed eggs are later, a generic egg's corpsenm is
    NON_PM) and mon_givit (1455-1456 -- no gift arm).  The deadmimic /
    quickmimic arms (1417-1419 / 1451-1452) LANDED with Wave 258 (the
    mimic disguise).  ``touch_artifact`` never fires (no artifacts).
    SKIP: mon.c 1407-1411 — needs punishment-ball — the uball / uchain arms
    SKIP: mon.c 1453-1454 — needs typed-eggs — the pyrolisk-egg explode
    SKIP: mon.c 1455-1456 — needs gift — mon_givit"""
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
    # SKIP: mon.c 1407-1411 — needs punishment-ball — the uball / uchain arms (dead, no punishment ball)
    healup = _mhealup(item)
    grow = _mlevelgain(item)  # C 1422: the wraith-corpse grow predicate
    eyes = item.otyp == int(O.CARROT)
    mstone = _mstoning(item)
    # C 1420-1421: the slimer / polyfood predicates (the slimer is the
    # glob; polyfood is the corpse predicate -- read BEFORE delobj
    # consumes the item)
    slimer = item.otyp == int(O.GLOB_OF_GREEN_SLIME)
    poly = _polyfood(item)
    # C 1413-1419: the deadmimic predicate -- a corpse whose corpsenm
    # is one of the three mimics (read BEFORE delobj consumes the item).
    corpsenm = item.corpsenm if item.otyp == int(O.CORPSE) else NON_PM
    deadmimic = corpsenm in (PM_SMALL_MIMIC, PM_LARGE_MIMIC, PM_GIANT_MIMIC)
    delobj(world, item.id)  # C 1426: munch
    if poly or slimer:
        # C 1427-1431: the newcham arm -- the slimer passes
        # &mons[PM_GREEN_SLIME] (C's ``mntmp``); the polyfood corpse
        # passes NULL (the random-shape walk).  The vis flag is C's
        # ``vis ? NC_SHOW_MSG : NO_NC_FLAGS`` (the canseemon read C
        # hoisted at 1414).  The can_polymorph gate is the traps.py
        # §1.7 convention: C's newcham refuses a !polyok / genocided /
        # same-form target SILENTLY (the port's refusal arms are
        # silent too), so the gate answers the same world without
        # spending the pick draw on a doomed target.
        from .polymorph import can_polymorph, newcham  # local import: the poly edge

        if can_polymorph(world, mon):
            events += newcham(
                world,
                mon.id,
                rng,
                # C 1428's &mons[PM_GREEN_SLIME] (the slimer arm's
                # forced shape; the standing PM-anchor lesson: the row
                # is found through PM_NAMES, table row 208 -- no
                # exported constant).  The slimer disjunct is
                # table-dead today (the food rows carry no otyp, the
                # test_meat note), so the lookup never runs.
                MONS[PM_NAMES.index("green slime")] if slimer else None,
                show_msg=bool(can_see(world, mon.pos)),
            )
    if grow:
        # C 1432-1436: the wraith-corpse grow arm -- a pet grows only
        # below data->mlevel + 15, a non-pet always; C passes
        # (struct monst *)0 (the corpse arm of grow_up, Wave 145).
        from .makemon import grow_up  # local import: the genesis edge

        ptr = mon.mdata
        if mon.mdata is not None and (
            mon.mtame
            and mon.m_lev < (ptr.mlevel if ptr is not None else 0) + 15
            or not mon.mtame
        ):
            _grow_row, grow_events = grow_up(world, mon, None, rng)
            events += grow_events
    if mstone:
        # SKIP: mon.c 1438-1439 — needs poly — the poly_when_stoned head (the else arm is live)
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
    if ispet and deadmimic:
        # C 1451-1452: a pet that just ate a mimic corpse takes on a
        # quick disguise (dogmove.quickmimic).
        from .dogmove import quickmimic  # local import: dogmove reads no cycle

        events += quickmimic(world, mon, rng)
    return events, not mon.alive


def seemimic(world: World, mon: Monster) -> None:
    """C: mon.c#seemimic (4417-4436) -- a mimic's disguise is DISCOVERED
    (the hero saw through it): clear the disguise state, free the named
    shape and, when the disguise blocked light, unblock the square.

    C's caller checks for mimicry BEFORE calling (the comment at 4416);
    the port's callers do the same.
    """
    from .display import newsym  # local import: display reads no cycle here
    from .makemon import freemcorpsenm, has_mcorpsenm  # local import

    is_blocker_appear = is_lightblocker_mappear(mon.m_ap_type, mon.mappearance)
    if has_mcorpsenm(mon):
        freemcorpsenm(mon)
    mon.m_ap_type = int(MapAppearance.M_AP_NOTHING)
    mon.mappearance = 0
    # C 4431-4433: a discovered mimic does not block light.
    if is_blocker_appear and not does_block(world, mon.pos):
        unblock_point(world, mon.pos)
    newsym(world, mon.pos)


def meatmetal(world: World, mon: Monster, rng) -> Tuple[List[Event], int]:
    """C: mon.c#meatmetal (1468-1534) -- a metallivorous monster eats
    the topmost METAL object on its square.  Returns
    ``(events, res)`` -- C's 0 / 1 / 2 (2 = DEADMONSTER after the
    consume; the postmov caller turns that into MMOVE_DIED).

    The live subset, in C's order: the pet early return (1475-1476 --
    a pet's eating is dog.c's -- the port's ``dogmove.dog_eat``,
    Wave 82), the floor walk with the skip
    gates (1482-1486: the rust-monster is_rustprone test, the
    strangulation amulet / slow-digestion ring skips, the poisoned
    skip (1485, LIVE Wave 261), the
    metallic / !obj_resists(5, 95) / touch_artifact gate (1487 --
    touch_artifact always True), the rust-monster spit-out arm
    (1489-1507: the "eats" line, ``oerodeproof = 0``, the "spits out in
    disgust" line -- ``mstun = 1`` is a NAMED SKIP, no monster-stun
    field or reader), the eat arm (1508-1529: the cansee-gated "eats"
    line, the crunching hear line, ``meating = owt / 2 + 1``,
    ``m_consume_obj``, the DEADMONSTER -> 2 re-read, the ``rnd(25) <
    3`` rock-pile tail) and the return 1.
    SKIP: mon.c 1488 — needs artifacts — the ``touch_artifact`` gate (always True)
    SKIP: mon.c 1500 — needs mon-stun — the ``mstun = 1`` write of the spit-out arm (no monster-stun field)
    """
    from .mkobj import mksobj_at, obj_resists  # local import

    if mon.mdata is None:
        return [], 0  # C's every monster carries mons[] data
    ptr = mon.mdata
    # C 1475: a pet's eating is handled in dog.c (the port's dog_eat, Wave 82)
    if mon.mtame:
        return [], 0
    for item in list(world.items_at(mon.pos)):
        # C 1482-1486: the indigestible / choking / inappropriate skips
        # (the opoisoned disjunct is LIVE -- Wave 261)
        if (
            (ptr.pmidx == PM_RUST_MONSTER and not is_rustprone(item))
            or item.otyp
            in (
                int(O.AMULET_OF_STRANGULATION),
                int(O.RIN_SLOW_DIGESTION),
            )
            # C 1485: a poisoned item is never eaten
            or (item.opoisoned and not resists_poison(ptr))
        ):
            continue
        if not (is_metallic(item) and not obj_resists(world, item, 5, 95, rng)):
            continue  # C 1487: touch_artifact always True (no artifacts)
        if ptr.pmidx == PM_RUST_MONSTER and item.oerodeproof:
            # C 1489-1507: the spit-out arm (the mstun write is a named
            # skip -- no monster-stun field)
            # SKIP: mon.c 1500 — needs mon-stun — the ``mstun = 1`` write (no monster-stun field)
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
    short-circuit); the amulet / ring / mstoning / slime-glob /
    ``opoisoned`` (1597, LIVE Wave 261) disjuncts are live,
    ``touch_artifact`` dead), the slurp
    (``mpickobj`` -> addinv) and the ecount buffer lines (1608-1611),
    the devour arm (1616-1638: the cansee-gated "eats" line or the
    slurping hear line, ``m_consume_obj``) and the ecount tail
    (1646-1652).

    The named skips: the mines / sokoban prizes (1559 -- vacuous), the
    Rider-corpse revive arm (1563-1573 -- no revive_corpse; a Rider
    corpse is therefore SKIPPED, C's ``!revived_it`` continue), the
    YUM YUM scroll arm (1626-1628 -- no labeled-scroll discovery here)
    and the minvis newsym tail (1642-1643, display no-op).  C's
    ``ptr != original_ptr`` re-read after each devour (1636-1638) is
    the ``res == 2`` early exit (Wave 138): the port reads
    ``mon.mdata`` live at every row-read site, so a mid-loop cham
    changes nothing else; only the ``!ptr`` half (a forced-off-level
    shape) is unmodelled.
    SKIP: mon.c 1559-1560 — needs sokoban — the mines / sokoban prize exclusion (vacuous)
    SKIP: mon.c 1563-1573 — needs revival — the Rider-corpse revive arm (no revive_corpse: a Rider corpse is skipped, C's ``!revived_it`` continue)
    SKIP: mon.c 1581 — needs punishment-ball — the uball / uchain disjuncts
    SKIP: mon.c 1592 — needs artifacts — the ``touch_artifact`` disjunct of the engulf arm
    SKIP: mon.c 1626-1628 — needs scroll-discovery — the YUM YUM scroll arm
    SKIP: mon.c 1642-1643 — needs display — the minvis newsym tail"""
    from .invent import addinv  # local import
    from .mkobj import obj_resists  # local import: mkobj reads no cycle

    if mon.mdata is None:
        return [], 0
    # C 1547: a pet's eating is handled in dog.c (the port's dog_eat, Wave 82)
    if mon.mtame:
        return [], 0
    original_ptr = (
        mon.mdata
    )  # C 1549's original_ptr -- the cham re-read's anchor (1637)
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
        # SKIP: mon.c 1563-1573 — needs revival — the Rider-corpse revive arm (no revive_corpse)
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
            # eater (touch_artifact disjunct dead)
            or (
                item.otyp == int(O.GLOB_OF_GREEN_SLIME)
                and mon.mdata is not None
                and not slimeproof(mon.mdata)
            )
            # C 1597: a poisoned item is engulfed (the pure read stays
            # BEFORE the lottery -- C's `||` short-circuit holds and the
            # draw is spent ONLY on a candidate that reaches it)
            or (
                item.opoisoned
                and mon.mdata is not None
                and not resists_poison(mon.mdata)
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
                # SKIP: mon.c 1626-1628 — needs scroll-discovery — the YUM YUM scroll arm
            else:
                events.append(MessageEvent("You hear a slurping sound."))
            consume_events, _died = _m_consume_obj(world, mon, item, rng)
            events += consume_events
            # C 1636-1638: `ptr = mtmp->data; if (ptr != original_ptr)
            # return !ptr ? 2 : 1;` -- in case it polymorphed or died.
            # The port reads mon.mdata live at every row-read site (the
            # standing rule), so a mid-loop cham changes nothing else;
            # only the 2 (the !ptr forced-off-level shape) is unmodelled
            # -- named divergence, Wave 138.
            if mon.mdata is not None and mon.mdata is not original_ptr:
                return events, 2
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
    ``(events, res)`` -- C's 0 / 1 / 2 (the polymorph re-read at
    1717-1718 is the ``res == 2`` early exit, Wave 138; the ``!ptr``
    half is the unmodelled forced-off-level shape, the named
    divergence).

    The live subset: the pet early return (1669-1670), the corpse walk
    (C's ``sobj_at(CORPSE, ...)`` -- the port filters the pile), the
    vegan / flesh-petrifies skips (1679-1682), the ``quan > 1`` split
    (1697-1698: ``splitobj(otmp, 1L)`` -- the port's splitobj returns
    the single child, the parent keeps the rest), the cansee+canseemon
    line or the masticating hear line (1700-1712), ``m_consume_obj``
    (1714) and the return 1 (ONE corpse per call, C 1724).

    The named skips: the Rider-revive arm (1683-1695 -- no
    revive_corpse; a Rider corpse is SKIPPED, C's ``!revived_it``
    continue) and the minvis newsym tail (1721-1722, display no-op).
    SKIP: mon.c 1683-1695 — needs revival — the Rider-corpse revive arm (no revive_corpse)
    SKIP: mon.c 1721-1722 — needs display — the minvis newsym tail"""
    if mon.mdata is None:
        return [], 0
    # C 1669: a pet's eating is handled in dog.c (the port's dog_eat, Wave 82)
    if mon.mtame:
        return [], 0
    original_ptr = (
        mon.mdata
    )  # C 1667's original_ptr -- the cham re-read's anchor (1717)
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
        # SKIP: mon.c 1683-1695 — needs revival — the Rider-revive arm (no revive_corpse)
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
        # C 1716-1718: `ptr = mtmp->data; if (ptr != original_ptr)
        # return !ptr ? 2 : 1;` -- in case it polymorphed or died (the
        # Wave-138 reading: live mdata reads mean only the res == 2
        # early exit is answerable; the !ptr half is the named
        # divergence).
        if mon.mdata is not None and mon.mdata is not original_ptr:
            return events, 2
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

    The Conflict / ispriest / is_minion / is_human / is_undead /
    unicorn NOTONL arms are dead (no conflict, no minions in the
    subset, no unicorn level flag; the SSM / SANCT bits read
    place.onscary's STUB and the dead sanctuary gate).  The isshk
    ALLOW_SSM arm IS ported (below).
    SKIP: mon.c 2091-2092 — needs conflict — the Conflict / resist_conflict ALLOW_U arm
    SKIP: mon.c 2095-2096 — needs sanctuary — the ispriest SSM | SANCT arm
    SKIP: mon.c 2099-2100 — needs boulders — the throws_rocks / m_can_break_boulder ALLOW_ROCK arm
    SKIP: mon.c 2109-2114 — needs ironbars — the ALLOW_BARS arm
    SKIP: mon.c 2119-2120 — needs sanctuary — the is_minion / is_rider ALLOW_SANCT arm
    SKIP: mon.c 2122-2123 — needs noteleport — the unicorn NOTONL arm
    SKIP: mon.c 2124-2125 — needs elbereth — the is_human / PM_MINOTAUR ALLOW_SSM arm (the SSM bit has no reader until onscary is live)
    SKIP: mon.c 2126-2128 — needs garlic — the is_undead / is_vampshifter NOGARLIC arm
    """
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
    webmaker exemptions; the statue / magic-trap always-harmless arms
    are VACUOUS -- no such TrapType member in the port -- and the
    floor_trigger / check_in_air arm is dead, no flying monsters in
    the subset), the hero square (ALLOW_U) and the monster square
    (ALLOW_M / ALLOW_MDISP through _mm_aggression / _mm_displacement
    and the caller's flag; C's ALLOW_TM arm is dead -- no ALLOW_TM
    producer).

    The `mconf` arm (2204-2207: ALLOW_ALL, clear NOTONL) and the
    `!mcansee` SSM arm (2208-2209) are ported.  The eel / swimmer /
    lava / poison-gas / garlic / boulder / bars / sanctuary / Elbereth
    / tight-squeeze / NOTONL arms are dead (module docstring).
    SKIP: mon.c 2227-2228 — needs water — the IS_WATERWALL gate
    SKIP: mon.c 2230-2235 — needs ironbars — the IRONBARS gate
    SKIP: mon.c 2245-2248 — needs poison-gas — the poison-gas gate
    SKIP: mon.c 2250-2259 — needs grid-bugs — the diagonal gate (NODIAG / door / rogue-level / worm_cross; the port allows every diagonal)
    SKIP: mon.c 2261-2264 — needs water — the LAVAWALL / pool / lava gates
    SKIP: mon.c 2273-2286 — needs elbereth — the Displaced hero-image square redirect and the onscary gate (place.onscary's STUB answers False, so the whole dispx/dispy computation is dead)
    SKIP: mon.c 2325-2332 — needs sanctuary — the has_temple ALLOW_SANCT gate
    SKIP: mon.c 2334-2338 — needs garlic — the CLOVE_OF_GARLIC gate
    SKIP: mon.c 2339-2343 — needs boulders — the BOULDER gate
    SKIP: mon.c 2344-2348 — needs noteleport — the monlineu NOTONL gate
    SKIP: mon.c 2350-2352 — needs tight-squeeze — the bad_rock / cant_squeeze_thru diagonal gate
    SKIP: mon.c 2366-2367 — needs teleport-traps — the fixed-destination teleport-trap / hastrack ALLOW_TRAPS arm
    """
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
    hero_pos = (mon.mux, mon.muy)  # C 2288: C's mux/muy (Wave 233)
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
                    # zombie_maker pair is dead (no zombie machinery),
                    # the purple-worm-vs-shrieker pair is LIVE (Wave
                    # 201, core.worm), and the caller's own flag carries
                    # ALLOW_M for the confused ALLOW_ALL and the pet
                    # mtame arm.  C 2310-2314: a TAMED defender needs
                    # ALLOW_TM as well (C's ALLOW_ALL carries the bit,
                    # the worm pair sets it for the shrieker).
                    mmflag = flag | _mm_aggression(mon, other)
                    if mmflag & ALLOW_M:
                        if other.mtame and not (mmflag & ALLOW_TM):
                            continue
                        cinfo |= ALLOW_M
                        if other.mtame:
                            cinfo |= ALLOW_TM
                    else:
                        # C 2316: `flag &= ~ALLOW_MDISP` -- the flag
                        # never carries it (mon.c 2115-2118's #if 0),
                        # so the candidate's bit comes from
                        # mm_displacement alone
                        if _mm_displacement(world, mon, other):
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
    water arms are dead -- no pools).
    SKIP: monmove.c 2287-2290 — needs pet-trap-sense — the is_pet branch's ``trap->tseen && rn2(40)`` coin (no move counter to gate it on)
    SKIP: monmove.c 2292-2293 — needs cursed-items — the is_pet branch's ``cursed_object_at`` arm
    SKIP: monmove.c 2296-2297 — needs trap-sense — the monster branch's ``rn2(40)`` coin (the port reads mon_knows_traps alone)
    SKIP: monmove.c 2306-2311 — needs water — the ``accessible()`` / ``is_pool`` water arm (the port reads is_walkable)
    """
    from .traps import t_at  # local import: traps imports nothing of ours

    trap = t_at(world, pos)
    if trap is not None and mon_knows_traps(mon, TRAP_TTYPS[trap.trap_type]):
        return True
    if not world.map.is_walkable(pos):
        return True
    return False


def _mm_aggression(magr: Monster, mdef: Monster) -> int:
    """C: mon.c#mm_aggression (2433-2452) -- the special monster-vs-
    monster aggression pairs.

    The live row (Wave 201): the purple worm (and its baby) attacks a
    shrieker -- C's "supposedly purple worms are attracted to shrieking
    because they like to eat shriekers" -- returning ALLOW_M | ALLOW_TM
    (the ALLOW_TM half lets the pair attack a TAMED shrieker; C 2310).
    C's pet-vs-pet refusal and the mm_2way_aggression tail (the zombie
    pair and the tower-level guard) are named skips.
    SKIP: mon.c 2417-2422 — needs zombies — the zombie-maker-vs-zombie-form pair
    SKIP: mon.c 2395-2405 — needs zombies — the ``mm_2way_aggression`` tower-level guard (dead with the zombie row)
    """
    if magr.mdata is None or mdef.mdata is None:
        return 0
    if magr.mtame and mdef.mtame:
        return 0  # C 2440-2441: don't allow pets to fight each other
    if magr.mdata.pmidx in (PM_PURPLE_WORM, PM_BABY_PURPLE_WORM) and (
        mdef.mdata.pmidx == PM_SHRIEKER
    ):
        return ALLOW_M | ALLOW_TM
    return 0


def _mm_displacement(world: World, magr: Monster, mdef: Monster) -> int:
    """C: mon.c#mm_displacement (2456-2477) -- may ``magr`` shove
    ``mdef`` out of its square?  The live subset: the displacer gate
    (the attacker IS a displacer and the defender either is not or is
    weaker by level), the size gate (riders move anything; others,
    same size or smaller), the trapped-defender gate (the port's
    stuck stand-in -- C's ``mdef->mtrapped``; Wave 201's worm arm: a
    long worm with segments is not displaced, C's ``!mdef->wormno ||
    !count_wsegs(mdef)``).  C's NODIAG grid-bug arm is dead (no grid
    bugs in the port's monster tables).
    SKIP: mon.c 2469-2470 — needs grid-bugs — the NODIAG diagonal arm"""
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
    if mdef.wormno:
        from .worm import count_wsegs  # local import: worm imports monmove lazily

        if count_wsegs(world, mdef):
            return 0  # C 2472: a multi-location long worm is not displaced
    if not is_rider(pa) and pa.msize < pd.msize:
        return 0
    return ALLOW_MDISP


def _mon_harmless_trap(world: World, mon: Monster, trap) -> bool:
    """C: trap.c#m_harmless_trap (1106-1190) -- the live subset: the
    sleep / fire / anti-magic resistance arms, the web arm's
    amorphous / webmaker exemptions, the pit / trapdoor clinger
    exemption.  (The old "statue / magic-trap always-harmless arms"
    claim was STALE -- Wave 101 verified: the port's TrapType has no
    STATUE_TRAP / MAGIC_TRAP member, so those arms are vacuous.)  The
    floor_trigger / check_in_air head (1112) is dead (no flying
    monsters); the bear-trap / rust-trap arms are vacuous (no such
    TrapType member); the ROLLING_BOULDER_TRAP arm (1131-1135,
    harmless only in Sokoban) IS representable and is unported; the
    ARROW / DART / teleport traps are never harmless (C's bare
    `break`).
    SKIP: trap.c 1112-1113 — needs flying — the floor_trigger / check_in_air head (no flying monsters in the subset)
    SKIP: trap.c 1124-1128 — needs bear-traps — the BEAR_TRAP arm (no such TrapType member)
    SKIP: trap.c 1131-1135 — needs sokoban — the ROLLING_BOULDER_TRAP arm (harmless only in Sokoban; the type IS representable)
    SKIP: trap.c 1140-1143 — needs rust-traps — the RUST_TRAP arm (no such TrapType member)
    """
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


def _engulfing_u(world: World, mon: Monster) -> bool:
    """C: engulfing_u(mon) (monst.h 261: ``u.uswallow && (u.ustuck ==
    (mon))``) -- is ``mon`` the engulfer that holds the hero right now?
    Wave 253: LIVE in ``_appr_computation`` (the 1860 disjunct); the
    scrolls.py / mhitm.py twins are the same read."""
    hero = world.hero
    if not you(hero).uswallow:
        return False
    return you(hero).ustuck == mon.id


def _should_see(world: World, mon: Monster) -> bool:
    """C: monmove.c 1863-1865 -- ``should_see``: could the monster see
    the hero's REMEMBERED square?

        should_see = (couldsee(omx, omy)
                      && (levl[ggx][ggy].lit || !levl[omx][omy].lit)
                      && (dist2(omx, omy, ggx, ggy) <= 36));

    ``omx/omy`` is the MONSTER's square and ``ggx/ggy`` its memory of
    the hero (``mon.mux`` / ``mon.muy``, set_apparxy's -- Wave 233).
    C's ``couldsee`` is the HERO's COULD_SEE matrix (the player's line
    of sight, however far away the monster is) and ``lit`` is
    ``Tile.lit`` (types.py: the room generator's light, C's
    ``levl[x][y].lit``).  The three terms: the hero can see the
    monster's square at all; the remembered square is LIT or the
    monster's own square is unlit; and the memory is within 6 squares
    (36 is C's SQUARED dist2)."""
    memo = (mon.mux, mon.muy)
    if not world.map.in_bounds(memo):
        return False
    if not could_see(world, mon.pos):
        return False
    if not (world.map.tile_at(memo).lit or not world.map.tile_at(mon.pos).lit):
        return False
    return dist2(mon.pos, memo) <= 36


def can_ooze(mon: Monster) -> bool:
    """C: monmove.c#can_ooze (2357-2363) -- an amorphous monster with
    nothing bulky in its pack can squeeze under a closed door.
    SKIP: monmove.c 2320-2355 — needs monster-items — stuff_prevents_passage's carried-item table (the amorphous half is live)
    """
    mdat = mon.mdata
    if mdat is None or not amorphous(mdat):
        return False
    return True


def can_fog(mon: Monster) -> bool:
    """C: monmove.c#can_fog (2366-2373) -- a vampshifter that may become
    a fog cloud can slip under a closed door.
    SKIP: monmove.c 2369-2370 — needs poly — the is_vampshifter / fog-cloud form change (no vampshifter in the port)
    """
    return False


def _apparxy_ok(world: World, mon: Monster, pos: Pos, displ: int) -> bool:
    """C: set_apparxy's do-while condition (2254-2260), NEGATED --
    True when ``pos`` is a square the monster's memory may land on."""
    from .doors import closed_door  # local import: doors imports no cycle

    if not world.map.in_bounds(pos):
        return False
    if displ != 2 and pos == mon.pos:
        return False
    if pos != world.hero.pos and not (
        mon.mdata is not None and passes_walls(mon.mdata)
    ):
        tile = world.map.tile_at(pos)
        # C's monmove.c#accessible (2189-2196): ACCESSIBLE(SURFACE_AT)
        # AND not a closed door
        reachable = accessible(tile.typ) and not closed_door(world, pos)
        # a closed door is still a square an ooze / a fog can slip under
        if not (
            reachable or (closed_door(world, pos) and (can_ooze(mon) or can_fog(mon)))
        ):
            return False
    return could_see(world, pos)


def set_apparxy(world: World, mon: Monster, rng) -> None:
    """C: monmove.c#set_apparxy (2199-2268) -- decide where the monster
    THINKS the hero is standing (``mon.mux`` / ``mon.muy``).

    The ladder, in C's order:

    - 2213-2217: a PET knows your smell, a GRABBER still has hold of
      you, and a monster whose memory already IS your square does not
      suddenly forget -- the memory re-reads the hero and the function
      returns (no draw);
    - 2219-2220: ``notseen`` (blind, or an invisible hero the monster
      cannot perceive -- core.props.hero_invis is C's Invis) and
      ``notthere`` (C's Displaced -- core.props.hero_displaced, a
      displaced hero the monster can perceive but not locate, except
      the displacer beast itself);
    - 2222-2232: ``displ`` -- 1 when not seen (a XORN that smells the
      hero's gold is the exception: treat as seen, 0), 1 or 2 when
      displaced (2 when the remembered square can be seen), else 0 --
      and a 0 stores the hero's square and returns;
    - 2241: ``gotu`` -- the 1-in-3 (not seen) / 1-in-4 (displaced)
      chance of keeping the true square;
    - 2246-2260: otherwise a do-while that DRAWS ``rn2(2 * displ + 1)``
      twice per attempt until the candidate square is sane
      (``_apparxy_ok``; C's 200-attempt punt falls back to the hero);
    - 2266-2267: the memory is stored.
    """
    from .invent import money_cnt  # local import: invent imports no cycle
    from .props import hero_displaced, hero_invis  # local import: props imports no cycle

    hero = world.hero
    mx, my = mon.mux, mon.muy
    if (
        mon.mtame
        or (not mon.is_hero and you(hero).ustuck == mon.id)  # C 2213 (Wave 253)
        or (mx, my) == hero.pos
    ):
        # C 2213-2217: a pet knows your smell, a grabber still has hold
        # of you, and a monster whose memory already IS your square does
        # not suddenly forget
        mon.mux, mon.muy = hero.pos
        return
    mdat = mon.mdata
    # C 2219: blind, or an invisible hero this monster cannot perceive
    notseen = is_blind(mon) or (
        hero_invis(world) and not (mdat is not None and perceives(mdat))
    )
    # C 2220: a displaced hero the monster does not think it can
    # locate -- except the displacer beast, which always knows
    notthere = hero_displaced(world) and not (
        mdat is not None and mdat.pmidx == PM_DISPLACER_BEAST
    )
    if notseen:
        # C 2226-2227: a xorn smells quantities of gold -- as seen
        displ = (
            0 if (mdat is not None and mdat.pmidx == PM_XORN and money_cnt(hero)) else 1
        )
    elif notthere:
        displ = 2 if could_see(world, (mx, my)) else 1
    else:
        displ = 0
    if not displ:
        # C 2233-2237
        mon.mux, mon.muy = hero.pos
        return
    # C 2241: without this invisible (and displacement) is too powerful
    gotu = (
        (not _rn2(rng, 3)) if notseen else ((not _rn2(rng, 4)) if notthere else False)
    )
    if not gotu:
        try_cnt = 0
        while True:
            try_cnt += 1
            if try_cnt > 200:
                # C 2247-2251: punt
                mx, my = hero.pos
                break
            mx = hero.pos[0] - displ + _rn2(rng, 2 * displ + 1)
            my = hero.pos[1] - displ + _rn2(rng, 2 * displ + 1)
            if _apparxy_ok(world, mon, (mx, my), displ):
                break
    else:
        # C 2261-2264
        mx, my = hero.pos
    mon.mux, mon.muy = mx, my


def _hero_disguised(world: World) -> bool:
    """C: monmove.c 1869 -- the hero-disguise disjunct of the appr
    reset:

        is_obj_mappear(&gy.youmonst, STRANGE_OBJECT) || u.uundetected

    a hero disguised as a strange object or hiding reads as
    invisible to the approach logic (appr 0).  Draw-free."""
    from .glyph import is_obj_mappear
    from .objects_enum import ObjType
    from .types import you

    hero = world.hero
    return is_obj_mappear(
        hero.m_ap_type, hero.mappearance, int(ObjType.STRANGE_OBJECT)
    ) or you(hero).uundetected


def _hero_gold_disguised(world: World, mon: Monster) -> bool:
    """C: monmove.c 1870 -- the GOLD_PIECE disguise disjunct:

        is_obj_mappear(&gy.youmonst, GOLD_PIECE) && !likes_gold(ptr)

    a hero disguised as a gold piece loses a non-greedy monster's
    approach (appr 0); a greedy one (``M2_GREEDY``) still comes."""
    from .glyph import is_obj_mappear
    from .objects_enum import ObjType

    hero = world.hero
    return is_obj_mappear(
        hero.m_ap_type, hero.mappearance, int(ObjType.GOLD_PIECE)
    ) and not (mon.mdata is not None and likes_gold(mon.mdata))


def _appr_computation(world: World, mon: Monster, rng) -> Tuple[int, bool]:
    """C: monmove.c 1859-1874 -- the approach mode: 1 (approach),
    -1 (flee) or 0 (random / confused), and C's ``should_see`` (its
    caller's track-rewrite gate, 1882).

    - 1859: `appr = mflee ? -1 : 1` -- and C's else-block below STILL
      runs for a fleeing monster (a blind / peaceful / bat fleer is
      reset to 0).  Wave 233: the port returned -1 here and skipped
      the block;
    - 1860-1861: confused -> 0 with the WHOLE block skipped (no
      should_see, no draw, no track rewrite);
    - 1863-1865: ``should_see`` (``_should_see`` -- the mux/muy state);
    - 1867: blind -> 0;
    - 1868: `should_see && Invis && !perceives(ptr) && rn2(11)` -- the
      rn2(11) is TRUTHY in ten of eleven, so a monster that cannot
      perceive an invisible hero loses track of it (appr 0) ten times
      in eleven; the one-in-eleven roll keeps it tracking;
    - 1869-1870: the ``is_obj_mappear`` / ``u.uundetected`` disjuncts
      (the hero-disguise state, Wave 287: ``_hero_disguised`` /
      ``_hero_gold_disguised`` -- a hiding / disguised hero loses the
      approach, a gold disguise only to a non-greedy monster);
    - 1871: a peaceful non-shopkeeper -> 0;
    - 1872-1873: a stalker / bat / light DRAWS rn2(3) -- the draw
      order fact: the peaceable arm SHORT-CIRCUITS first (a peaceful
      bat spends no draw), and the stalker arm short-circuits on the
      pmidx test.

    C's 1876-1880 tail (leppie_avoidance, m_balks_at_approaching) is
    the named skip (module docstring); appr keeps its value above.
    SKIP: monmove.c 1876-1877 — needs leprechauns — the ``leppie_avoidance`` arm
    SKIP: monmove.c 1880 — needs monster-ranged — the ``m_balks_at_approaching`` call (appr -1 / -2 never produced)
    """
    from .props import hero_invis  # local import: props imports no cycle

    appr = -1 if mon.mflee else 1
    # C 1860 (Wave 253, LIVE): the confused arm OR the engulfer that
    # holds the hero right now -- an engulfer keeps its meal and does
    # not chase; the whole block below is skipped either way
    if mon.confused or _engulfing_u(world, mon):
        # C 1860-1861: appr 0 and the whole block (should_see, draws,
        # the track rewrite) is skipped
        return 0, False
    should_see = _should_see(world, mon)
    if (
        is_blind(mon)  # C 1867
        or (
            should_see
            and hero_invis(world)
            and not (mon.mdata is not None and perceives(mon.mdata))
            and _rn2(rng, 11)
        )  # C 1868: rn2(11) TRUTHY -> appr 0 (ten in eleven)
        or _hero_disguised(world)  # C 1869: is_obj_mappear(STRANGE_OBJECT) / u.uundetected
        or _hero_gold_disguised(world, mon)  # C 1870: GOLD_PIECE and !likes_gold(ptr)
        or (mon.mpeaceful and not mon.isshk)  # C 1871
        or (
            (
                (mon.mdata is not None and mon.mdata.pmidx == PM_STALKER)
                or (mon.mdata is not None and mon.mdata.mlet == S_BAT)
                or (mon.mdata is not None and mon.mdata.mlet == S_LIGHT)
            )
            and not _rn2(rng, 3)
        )  # C 1872-1873
    ):
        appr = 0
    return appr, should_see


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
    SKIP: mon.c 4391-4392 — needs frozen — the ``mfrozen`` carve-out (the port's wake clears only ``sleeping``)
    SKIP: mon.c 4393 — needs display — the ``wake_msg`` "<name> wakes up." line (the standing display skip)
    SKIP: mon.c 4395-4396 — needs strategy — the G_UNIQ meditation guard's observable half (no STRAT reader)
    SKIP: mon.c 4397 — needs move-context — the ``svc.context.mon_moving`` guard (the caller's ``petcall`` flag stands in)
    SKIP: mon.c 4407 — needs zombies — the ``disturb_buried_zombies`` tail (no buried zombies)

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
    monster-occupied target square IS a candidate when the flag set
    carries ALLOW_M (the confused ALLOW_ALL / the pet arm) -- the
    Wave-62 ``m_move_aggress`` arm below -- or ALLOW_MDISP (the
    ``mdisplacem`` arm); otherwise it is skipped (C's 1958-1960
    ALLOW_MDISP / better_with_displacing gate).

    The door arm of postmov (1519-1621) fires when the monster ENDED
    its move on a door: amorphous flows under, a closed door with
    OPENDOOR opens ("The <name> opens a door."), UNLOCKDOOR (a locking
    tool in the pack -- `monhaskey`, Wave 77) unlocks AND opens a
    locked door ("The <name> unlocks and opens a door."), and a still
    closed / locked door (the doorbuster) smashes down with the
    `rn2(2)` broken-vs-no-door draw.  C's `msg_mon_movement`
    (2055) is a named skip (the a11y.mon_movement option is off by
    default; the port has no verbosity option).
    SKIP: monmove.c 1753-1756 — needs hiding — the hider ``rn2(10)`` "do not leave hiding place" arm (no hide-under move gate)
    SKIP: monmove.c 1747-1752 — needs finish_meating — the ``meating`` head's own ``meating--`` / ``finish_meating`` (the port ticks in core.step's digest arm instead)
    SKIP: monmove.c 1794-1795 — needs worms — the ``gb.bhitpos`` / ``gn.notonhead`` writes of the covetous arm (the long-worm head case)
    SKIP: monmove.c 1831-1840 — needs mail — the MAIL_DAEMON arm (MAIL_STRUCTURES off)
    SKIP: monmove.c 1928-1930 — needs monster-items — the ``find_defensive`` / ``use_defensive`` arms (no monster use-item machinery)
    SKIP: monmove.c 1938-1940 — needs shortsighted — the ``svl.level.flags.shortsighted`` appr==0 arm
    SKIP: monmove.c 1950-1951 — needs noteleport — the ``avoid && NOTONL`` skip (with the unicorn arm)
    SKIP: monmove.c 2049 — needs gas-clouds — the ``m_postmove_effect`` call (hezrou / steam-vortex stench clouds)
    SKIP: monmove.c 2062 — needs hiding — the ``maybe_unhide_at`` call (no hide-under state)
    SKIP: monmove.c 2066-2069 — needs unicorns — the unicorn ``rloc`` fallback of the no-move branch
    SKIP: monmove.c 2055 — needs display — the ``msg_mon_movement`` call (the a11y.mon_movement option is off by default; no verbosity option)
    """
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
    # re-read (mintrap can polymorph) is a VERIFIED-NO-OP closure
    # (Wave 138): the port reads mon.mdata live at every row-read
    # site, so a mintrap cham is already answered -- there is no
    # stale-ptr state to re-read.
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
    # C 1763: where does the monster THINK the hero is standing?
    # set_apparxy writes mon.mux / mon.muy -- the memory the movement
    # arms below (should_see 1863-1865, the track gate 1882-1890, the
    # ALLOW_U rewrite 2008-2011) read.  C's comment: "Not necessary if
    # m_move() called from this file, but needed for other calls of
    # m_move()".  Wave 233.
    set_apparxy(world, mon, rng)
    hero = world.hero
    # C 1771-1772: a long worm's `goto not_special` -- it skips EVERY
    # special treatment below (the pet arm, the covetous intruder
    # head, the shk / priest move and the tengu teleport) and walks
    # the generic AI.  (Wave 201: the worm system, core.worm.)
    nospecial = bool(mon.wormno)
    # C 1774-1777: the PET special treatment (Wave 73) -- a tamed
    # monster runs dog_move (dogmove.c 979-1360) and its result goes
    # through postmov (the port's tail: the door arm + the pickup tail;
    # C's postmov mintrap 1509 IS the port's check_traps inside the
    # walk arms).  C's `after` extra-fast parameter is 0 in the port
    # (the dochug caller's shape).
    if mon.mtame and not nospecial:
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
    intruder = None if nospecial else _covetous_intruder(world, mon)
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
    if (mon.isshk or mon.ispriest) and not nospecial:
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
    # SKIP: monmove.c 1831-1840 — needs mail — the MAIL_DAEMON arm (MAIL_STRUCTURES off)
    # C 1843-1851: the tengu teleport arm (Wave 76) -- a tengu that
    # wins the `!rn2(5)` draw and is not cancelled teleports away
    # (core.teleport.rloc / mnexto, the Wave-76 machinery) and its
    # turn ends through postmov.  C's `tele_restrict` gate is LIVE as
    # of Wave 212 (core.teleport.tele_restrict reads noteleport_level):
    # the gate's line rides the events and a restricted tengu falls
    # through to the generic walk.
    # C's draw order: the `PM_TENGU` test SHORT-CIRCUITS first (a
    # non-tengu spends NO draw), then the `rn2(5)` lottery, then
    # `mcan` (a cancelled tengu spends the rn2(5) draw and keeps its
    # square -- C 1843's disjunction order).
    tengu_arm = (
        mon.mdata is not None
        and mon.mdata.pmidx == PM_TENGU
        and not nospecial
        and not _rn2(rng, 5)
        and not mon.mcan
    )
    if tengu_arm:
        from .teleport import tele_restrict  # local import: no cycle

        restricted, restrict_events = tele_restrict(world, mon)
        events += restrict_events
        tengu_arm = not restricted
    if tengu_arm:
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
    appr, should_see = _appr_computation(world, mon, rng)
    # C 1882-1890: the tracking goal rewrite -- a monster that did
    # NOT see the hero (C's `!should_see`) walks toward the hero's
    # last FOOTPRINT instead of the hero.  C's
    # arm sits BEFORE the search gate (1908) and rewrites the SAME
    # ggx/ggy the search reads, so the port threads the track goal
    # through monster_search_hook's goal parameter (C's *ggx
    # out-parameter) and the search's goal answers ride on it.  The
    # draw-free gettrack (track.c 41-58) answers None when no
    # footprint is near the monster.
    from .track import gettrack  # local import: track reads no cycle

    track_goal: Optional[Pos] = None
    if not should_see and can_track(mon.mdata):
        track_goal = gettrack(world, mon.pos[0], mon.pos[1])
    # C 1893-1910: the item search hook (the caller gate) -- the
    # peaceful side's rn2(10) draw, then m_search_items; a found item
    # becomes the walk goal, the own-square hit (done) skips the walk
    # and goes straight to the pickup tail.  C's ggx/ggy at the gate
    # are the track-rewritten goal when one exists.
    search = monster_search_hook(
        world,
        mon,
        rng,
        appr,
        track_goal if track_goal is not None else (mon.mux, mon.muy),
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
        goal = (mon.mux, mon.muy)  # C 1857-1858: the mux/muy init
    # C 1920: the candidate flag set
    flag = mon_allowflags(world, mon)
    poss, info = mfndpos(world, mon, flag)
    omx, omy = mon.pos  # C 1855-1856's omx/omy (the tracking writer 2064)
    if not poss:
        # C 1928-1932: no candidates -- the defensive-item arms are
        # dead (no monster use-item machinery); MMOVE_NOMOVES
        # SKIP: monmove.c 1928-1930 — needs monster-items — the find_defensive / use_defensive arms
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
        # SKIP: monmove.c 1941-1946 — needs noteleport — the unicorn avoid arm
        # SKIP: monmove.c 1955-1956 — needs kicked-location — the m_avoid_kicked_loc arm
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
        # C 1988's else arm: the unicorn teleport is dead; a long worm
        # that failed to move SHRINKS (C 2072-2073: worm_nomove -- the
        # tail segment is discarded and its HP drops).
        # SKIP: monmove.c 2066-2069 — needs unicorns — the unicorn rloc fallback
        if mon.wormno:
            from .worm import worm_nomove  # local import: worm imports monmove lazily

            worm_nomove(world, mon, rng)
        return MMOVE_NOTHING, []
    # C 1989: `!u_at(nix, niy) && itsstuck(mtmp)` -- MMOVE_DONE, no
    # move (the port's stuck stand-in; C's m_digweapon_check arm 1992
    # is dead: no dig weapons).  The !u_at guard reads the hero's
    # SQUARE (C's u_at, not the mux/muy memory).
    if (nix, niy) != hero.pos and is_stuck(mon):
        return MMOVE_DONE, []
    # C 2008-2011: an ALLOW_U candidate is a candidate AT the hero's
    # remembered square -- the target becomes that memory (mux/muy)
    if info[chi] & ALLOW_U:
        nix, niy = mon.mux, mon.muy  # C 2008-2011
    # C 2012-2015: the target IS the hero's square -- the memory is
    # refreshed and there is NO MOVE (MMOVE_NOTHING; the melee is the
    # step's adjacent-attack arm's business)
    if (nix, niy) == hero.pos:
        mon.mux, mon.muy = hero.pos  # C 2013-2014
        return MMOVE_NOTHING, []
    # C 2023-2025: the ALLOW_M / mux-muy attack arms -- m_move_aggress
    # (the confused-monster or displaced-image attack: the monster
    # attacks the square it THINKS the hero is on -- the mux/muy
    # memory, Wave 233).  The
    # ALLOW_M bit is set only by the confused flag's ALLOW_ALL and by
    # pets (mtame) -- the aggression pairs (zombie maker, purple worm)
    # are dead (no zombies, no worms), so in practice a confused
    # monster attacks the monster in its target square here.
    if (info[chi] & ALLOW_M) or (nix, niy) == (mon.mux, mon.muy):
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
    # SKIP: monmove.c 2041-2042 — needs region — the m_in_out_region gate
    # SKIP: monmove.c 2044-2047 — needs boulders — the ALLOW_ROCK m_can_break_boulder arm
    # SKIP: monmove.c 2055 — needs display — the msg_mon_movement call
    mon.pos = (nix, niy)
    # C 2059-2060: a long worm's tail follows its head -- the segment
    # left on the old square, the fresh dummy head on the new one, and
    # the grow/shrink + HP model of core.worm.worm_move.
    if mon.wormno:
        from .worm import worm_move  # local import: worm imports monmove lazily

        worm_move(world, mon, rng)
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
    # C 1643-1646: possibly dig -- a tunnelling monster (can_tunnel:
    # `tunnels(ptr)` and not needspick, or needspick with a dig
    # weapon) on a may_dig square runs mdig_tunnel; a death answers
    # MMOVE_DIED.  The dig-weapon half (m_digweapon_check, monmove.c
    # 1992-1993) is a named skip: no dig weapons in the port.
    from .dig import may_dig, mdig_tunnel
    from .mondata import needspick, tunnels

    ptr = mon.mdata
    if ptr is not None and tunnels(ptr) and not needspick(ptr) and may_dig(world, mon.pos):
        if mdig_tunnel(world, mon.id, rng):
            return MMOVE_DIED, events
    # C 1662-1690: the postmov pickup tail -- the meat arms first, then
    # mpickstuff; a meat arm's death reports MMOVE_DIED (C 1667-1680's
    # early returns)
    tail_events, tail_status = monster_pickup_hook(world, mon, rng)
    events += tail_events
    if tail_status:
        return MMOVE_DIED, events
    return MMOVE_MOVED, events


def mcalcmove(
    mon: Monster, rng, m_moving: bool = True, world=None
) -> int:
    """C: mcalcmove (src/mon.c 1126-1168) -- the movement points a
        monster earns for one round.

        The ``mspeed`` arms (1138-1146, Wave 227) are live: a slowed
        monster loses 1/3 of its speed below NORMAL_SPEED (``(2*m + 1)//3``
        -- C's ``+1`` keeps a speed-1 slowster walking) and 2/3 above
        (``4 + m//3``), a hasted one gains 1/3 (``(4*m + 2)//3`` -- C's
        ``+2`` keeps a speed-1 haste from being a no-op).  ``Monster.mspeed``
        is what ``core.worn.mon_adjust_speed`` writes (worn.c 487-564) and
        ``core.worn.extra_pref`` reads, so the state now changes how far a
        monster walks.  The steed gallop arm (1148-1153, Wave 281) is live
        too: when ``world`` is given and the monster is the hero's steed
        with ``You.ugallop`` turns left, ``mmove`` scales by 4/3 or 5/3
        (C's ``rn2(2) ? 4 : 5`` -- the coin drawn BEFORE the m_moving
        rounding, so a galloping steed's rounding die follows it).  C's
        ``svc.context.mv`` gate (TRUE only between a move command and the
        next command's reset) reads as TRUE at both port call sites --
        the end-of-round refill and the worm's growth check both run in
        the hero's move phase -- a documented divergence: the port's
        refill runs once per hero turn, not just after moves, so the arm
        fires on every turn while ``ugallop`` lasts.  Without a world the
        arm is a no-op (the flat-stat test callers).

        The ``m_moving`` arm (1155-1166) IS ported: the speed is randomly
        rounded to a multiple of NORMAL_SPEED (``mmove_adj = mmove % 12``;
        the remainder survives on a ``rn2(12) < mmove_adj`` draw).  A
        speed of 12+ is already a multiple of 12, so the draw is spent
        anyway (the port keeps C's unconditional draw -- the tripwire for
        the draw-order tests); a flat-stat demo monster (mdata None) has no
        table speed and earns nothing (the refill loop skips it -- C's
        every monster carries a mons[] row).

        One rng draw when ``m_moving`` and the monster has a table row
        (two when the gallop arm fires -- the coin, then the rounding).
    """
    if mon.mdata is None:
        # the flat-stat demo model: no table speed, and NO draw (C's
        # every monster carries a mons[] row, so C always draws)
        return 0
    mmove = mon.mdata.mmove
    # C 1138-1146: the mspeed adjustments, BEFORE the m_moving rounding
    if mon.mspeed == MSLOW:
        # C 1141-1144: the slow arms -- the +1 keeps a speed-1 monster moving
        mmove = (2 * mmove + 1) // 3 if mmove < NORMAL_SPEED else 4 + mmove // 3
    elif mon.mspeed == MFAST:
        # C 1146: the +2 keeps a speed-1 monster's haste from being a no-op
        mmove = (4 * mmove + 2) // 3
    if world is not None:
        # C 1148-1153: the gallop arm -- the steed, mid-gallop, on the
        # hero's move; the coin scales mmove by 4/3 or 5/3 BEFORE the
        # m_moving rounding below
        hero = world.hero
        if mon.id == you(hero).usteed and you(hero).ugallop:
            mmove = ((4 if _rn2(rng, 2) else 5) * mmove) // 3
    if m_moving:
        # C 1162-1165: the random rounding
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
        mon.movement += mcalcmove(mon, rng, True, world)  # C 235: fmon walk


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
    long-worm tail case, dead with mattackm's own skip.
    SKIP: monmove.c 1794-1795 — needs worms — the ``gb.bhitpos`` / ``gn.notonhead`` writes (the long-worm head case)
    """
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
    fires -- the same shape as C (a zeroed accumulator cannot pass).
    SKIP: monmove.c 2097-2098 — needs worms — the ``gb.bhitpos`` / ``gn.notonhead`` writes (the long-worm head case)
    SKIP: monmove.c 2111-2112 — needs worms — the return-attack ``gb.bhitpos`` / ``gn.notonhead`` writes
    """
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
    damage billing wave).
    SKIP: monmove.c 1538-1547 — needs artifacts — the MKoT disarm head (``has_magic_key``)
    SKIP: monmove.c 1560-1562 — needs mb_trapped — the unlock arm's trapped-door explosion
    SKIP: monmove.c 1578-1580 — needs mb_trapped — the open arm's trapped-door explosion
    SKIP: monmove.c 1602-1604 — needs mb_trapped — the smash arm's trapped-door explosion
    SKIP: monmove.c 1618-1620 — needs shop-billing — the shop-door ``add_damage`` repair (the shop damage billing wave)
    SKIP: monmove.c 1624-1641 — needs ironbars — the postmov iron-bars arm (eat-through / pass-between)
    """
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
    gate_goal = goal if goal is not None else (mon.mux, mon.muy)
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
    mthrowu -> monmove cycle is broken at the call site).  C's
    Upolyd-concealment die (mthrowu.c 1385, Wave 140) is NOT spent
    here: the search hook's draw-free tripwire (C's lined_up call in
    the search path spends the die too, but the hook's pins pin the
    draw-free short-circuit -- a polymorphed hero keeps the search
    skip; the no-rng reading, the always-lined-up answer)."""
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
    (meatmetal's 2; meatobj / meatcorpse can now also return 2 through
    the Wave-138 cham re-reads -- C's ``>= 2`` arms are live; the 2's
    ``!ptr`` forced-off-level half stays unmodelled).

    The port's stand-in for C's `mcanmove` is the stuck / asleep
    stand-in (the port has no mcanmove/mfrozen pair).  The minvis /
    worm newsym tail (1685-1689) is a display no-op.
    SKIP: monmove.c 1685-1689 — needs display — the minvis / worm newsym tail (a display no-op)
    """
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
    Writers today: the flee tail (``scrolls._monflee_untimed``),
    ``rloc_to`` (C: teleport.c 1683) and ``makemon.clone_mon`` (Wave
    146 closed the makemon.c 896 row -- the clone clears the copied
    memory inline, the port's ``mtrack = []``); C's vault caller stays
    a named skip (no vaults).  DRAW-FREE.
    SKIP: vault.c 230 — needs vaults — the vault-guard caller (no vaults)"""
    mon.mtrack.clear()


def can_track(ptr: Optional[PerMonst]) -> bool:
    """C: can_track (mondata.c 621-628) -- can the monster track well?
    The Excalibur arm (625) is dead (no artifacts); the live test is
    the row's EYES.  A flat-stat demo monster (no row) answers True:
    C's ``haseyes`` reads a real row's flags and the demo kinds all
    carry eyes (the standing flat-stat rule -- mmove never runs on one
    anyway).  DRAW-FREE.
    SKIP: mondata.c 625 — needs artifacts — the Excalibur ``u_wield_art(ART_EXCALIBUR)`` arm (no artifacts)
    """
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
    SKIP: dog.c 636-645 — needs debug — the DEBUG / impossible heads (no DEBUG build)
    SKIP: dogmove.c 1453-1458 — needs mimic — ``finish_meating``'s mimic disguise reset (no M_AP_TYPE)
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
            from .dogmove import finish_meating  # local import

            finish_meating(world, mon)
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


def golemeffects(world: World, mon: Monster, damtype: int, dam: int) -> List[Event]:
    """C: golemeffects (mon.c 5753-5780) -- the flesh / iron golem
    reaction to elemental damage: the flesh golem heals ``(dam + 5) / 6``
    from electricity and is slowed by fire / cold; the iron golem heals
    ``dam`` from fire and is slowed by electricity.  Any other monster
    (or damage type) is untouched.

    The slow rides ``worn.mon_adjust_speed(mon, -1)`` (C's call with the
    ``mspeed != MSLOW`` gate); the heal is ``rules.heal`` (the port's
    healmon) with C's ``healmon(...)`` truthiness -- a heal that reaches
    the world prints the "seems healthier." line when ``can_see``.
    The ``mon->mspeed != MSLOW`` guard is C's, so a slowed golem is not
    double-slowed."""
    heal_amt = 0
    slow = 0
    pd = mon.mdata
    if pd is None:
        return []
    if pd.pmidx == PM_FLESH_GOLEM:
        if damtype == AD_ELEC:
            heal_amt = (dam + 5) // 6  # C 5759
        elif damtype in (AD_FIRE, AD_COLD):
            slow = 1  # C 5760-5761
    elif pd.pmidx == PM_IRON_GOLEM:
        if damtype == AD_ELEC:
            slow = 1  # C 5763-5764
        elif damtype == AD_FIRE:
            heal_amt = dam  # C 5765-5766
    else:
        return []
    events: List[Event] = []
    if slow and mon.mspeed != MSLOW:
        from .worn import mon_adjust_speed  # local import: cycle-free at call time

        events += mon_adjust_speed(world, mon, -1)  # C 5772
    if heal_amt:
        from .rules import heal  # local import: rules reads no cycle here

        before = mon.hp
        heal(world, mon.id, heal_amt, message=False)  # C 5775: healmon(mon, heal, 0)
        if mon.hp > before and can_see(world, mon.pos):
            events.append(
                MessageEvent(f"{_monnam(mon)} seems healthier.")
            )  # C 5776-5777
    return events


def _monnam(m: Monster) -> str:
    """C: Monnam(m) -- "the <name>" for a wild monster (the port has
    no per-monster knowledge state; the mhitm / mthrowu precedent).
    setmangry is a MONSTER-side line, so no hero branch is needed here
    (C's Monnam on the hero never answers this function)."""
    return f"the {m.name}"


def setmangry(
    world: World,
    mon: Monster,
    via_attack: bool = False,
    rng=None,
    bystanders: bool = True,
) -> List[Event]:
    """C: setmangry (src/mon.c 4274-4327) -- the anger bookkeeping the
    kick / throw / tame waves left as named `needs setmangry` / `needs
    anger` skips (Wave 143).

    The live subset, in C's order:

    - the Elbereth hypocrisy head (4276-4294), via_attack only:
      ``engr_at("Elbereth")`` under the hero AND (onscary OR the
      target is peaceful) -> the "You feel like a hypocrite."
      MessageEvent, the engraving erased (C's del_engr_at).  C's
      adjalign is a NAMED SKIP (the standing alignment token -- no
      alignment system; every site records it the same way).
    - ``mstrategy &= ~STRAT_WAITMASK`` (4297) -- UNCONDITIONAL, even
      for a monster that is not peaceful (C's "Should this be in both
      places" AIS note; the bit is read by mfndpos's allowflags).
    - the peaceful flip (4298-4305): a non-peaceful target and a pet
      both return here (C's mtame early-out -- pets never lose their
      peace this way).
    - the message tail (4313-4318): humanoid / shopkeeper -> "the N
      gets angry!" when the hero can see the monster, ELSE a growl --
      the port has no sound library, so the growl arm carries the
      SAME line (the kick._verbalize / region.growl stand-in
      precedent; the row records it).

    SKIP: mon.c 4289 -- needs alignment -- the adjalign calls of the hypocrisy head and the flip (no alignment system; every anger site records the same row)
    SKIP: sounds.c 401-423 -- needs setvoice -- growl's voice line (the non-humanoid arm carries C's "gets angry!" line instead; no sound library)
    SKIP: mon.c 4321-4322 -- needs quests -- the quest-leader qst_guardians_respond arm (no quest system; the standing `quests` token -- dogmove.c 750 / dothrow.c 2160-2206)

    The tail (4325-4326): ``peacefuls_respond(mtmp)`` under C's
    ``!svc.context.mon_moving`` filter -- FALSE at every hero-action
    call site, so the walk runs here (Wave 144).  The walk's draws
    ride ``rng``; a caller with no die (``maybe_tame``) answers the
    arm FALSE -- a documented draw-order divergence, named at the
    site (the Wave-140 no-die reading).
    """
    events: List[Event] = []
    if via_attack:
        hero = world.hero  # C's u.ux / u.uy (the World.hero property)
        engr = engrave.engr_at(world.map, hero.pos[0], hero.pos[1])
        # C 4279's onscary reads mtmp->data; a flat-stat demo monster
        # has none -- C's macro would read garbage, the port answers
        # the disjunct FALSE (the `|| mon.mpeaceful` half still runs)
        if (
            engr is not None
            and engr.text == "Elbereth"
            and (
                (
                    mon.mdata is not None
                    and onscary(world, world.map, world.lev, hero.pos, mon.mdata)
                )
                or mon.mpeaceful
            )
        ):
            events.append(MessageEvent("You feel like a hypocrite."))
            # C 4289: adjalign(...) -- NAMED SKIP, needs alignment
            if not is_blind(hero):
                events.append(MessageEvent("The engraving beneath you fades."))
            engrave.del_engr_at(world.map, hero.pos[0], hero.pos[1])

    # C 4297: unconditional strategy clear (mfndpos reads STRAT_WAITMASK)
    mon.mstrategy &= ~STRAT_WAITMASK

    if not mon.mpeaceful or mon.mtame:
        return events  # C 4298-4304: only a wild peaceful monster flips
    mon.mpeaceful = False
    # C 4306-4312: the priest / adjalign arms -- NAMED SKIP, needs
    # alignment (the p_coaligned gate is the alignment record's).

    # C 4313-4318: the message tail (the growl arm carries the same
    # line -- the row above records the setvoice gap)
    if (mon.mdata is not None and humanoid(mon.mdata)) or mon.isshk:
        if can_see(world, mon.pos):
            events.append(MessageEvent(f"{_monnam(mon)} gets angry!"))
    else:
        events.append(MessageEvent(f"{_monnam(mon)} gets angry!"))

    # C 4325-4326: make the other peaceful monsters react (the
    # !svc.context.mon_moving filter is FALSE at every hero-action
    # call site; `bystanders=False` is the no-die caller's answer)
    if bystanders and rng is not None:
        events += peacefuls_respond(world, mon, rng)
    return events


def peacefuls_respond(
    world: World,
    target: Monster,
    rng=None,
) -> List[Event]:
    """C: peacefuls_respond (src/mon.c 4171-4266, static) -- how the
    OTHER peaceful monsters on the level react when one of them is
    made angry.  setmangry's 4325-4326 tail calls it (the caller
    filters C's ``!svc.context.mon_moving`` -- setmangry's own
    callers are all hero-action sites, so the filter is FALSE there
    and the call is unconditional).

    The walk (4177-4265): every living OTHER peaceful monster that
    is not mindless, is awake (C's ``msleeping`` -- the port's
    ``sleeping`` counter), and sees BOTH its own square (C's
    ``couldsee`` / ``mcansee``) and the hero (``m_can_see_u``):

    - humanoid / shopkeeper / priest bystanders (4190-4247): the
      guard arm (``is_watch`` -- no guards in the port, named row),
      else the gasp lottery ``rn2(5)`` (SPENT whenever the bystander
      is not deaf -- C draws the die before ``maybe_gasp``), and the
      flee arm ``mlevel < rn2(10)`` -> the timed flee
      ``monflee(mtmp, rn2(50) + 25, TRUE, !exclaimed)`` with the
      " and then turns to flee." tail.  The exclaim half
      (``maybe_gasp``'s "gasps" / "exclaims" lines), the shk / priest
      / quest shrug arms and the quest-guardian disjuncts are named
      skips below.
    - the same-species arm (4248-4262): a non-humanoid bystander
      whose species matches the target's (the port compares the row
      identity -- no big/little split; named row) spends ``rn2(3)``;
      on it ``rn2(4)`` (the growl arm -- the port carries NO "And
      then starts to flee." tail: the growl stand-in does not set
      ``last_msg``, so C's ``exclaimed`` reads FALSE and the tail
      would never print -- a documented draw-order divergence) and
      ``rn2(6)`` (the flee arm, ``rn2(25) + 15``).
    - the bystander flip (4241-4246): ``mpeaceful = 0``, the
      STRAT_WAITMASK clear and "the N gets angry!" when it did not
      exclaim.  C's ``adjalign(-1)`` is the standing alignment skip.

    SKIP: mon.c 4191-4194 -- needs guard -- the is_watch arrest arm (no guards in the port)
    SKIP: sounds.c 1000 -- needs setvoice -- maybe_gasp's gasp / exclaim lines (the port's bystanders draw and skip the line; the die stream stays C's)
    SKIP: mon.c 4214-4224 -- needs quests -- the shk / priest shrug arms and the quest-guardian disjuncts (no quest system; shopkeepers still flip)
    SKIP: mon.c 4248-4262 -- needs mondata-big-little -- big_little_match's big/little species split (the port compares row identity; the rn2(3) / rn2(6) draws stay C's)
    SKIP: mon.c 4243 -- needs alignment -- the bystander flip's adjalign(-1) (no alignment system)
    """
    events: List[Event] = []
    for other in world.actors.values():
        if other.is_hero or not other.alive:
            continue  # C: DEADMONSTER; the hero is not on C's fmon list
        if other is target or other.lev != world.lev:
            continue  # C 4180-4181's explicit skip + the level filter
        if (
            other.mdata is None
            or not other.mpeaceful
            or mindless(other.mdata)
            or other.sleeping > 0  # C: msleeping
            or not can_see(world, other.pos)  # C: couldsee + mcansee
            or not m_can_see_u(world, other)  # C: m_canseeu
        ):
            continue
        if rng is not None and (humanoid(other.mdata) or other.isshk):
            # C 4196: the gasp die is drawn for EVERY non-deaf
            # humanoid / shk / priest bystander (Deaf is never ported);
            # maybe_gasp's line is a named skip, the draw is not.
            _rn2(rng, 5)
            if other.mdata is not None and other.mdata.mlevel < _rn2(rng, 10):
                fleemsg = _flee_bystander(world, other, rng=rng)
                if fleemsg:
                    events.append(MessageEvent(f"{_monnam(other)} turns to flee."))
            if not other.mtame:  # C 4237-4246 (the mtame arm keeps peace)
                other.mpeaceful = False
                other.mstrategy &= ~STRAT_WAITMASK
                # C 4243: adjalign(-1) -- NAMED SKIP, needs alignment
                events.append(MessageEvent(f"{_monnam(other)} gets angry!"))
        elif (
            rng is not None
            and other.mdata is not None
            and target.mdata is not None
            and other.mdata is target.mdata
            and _rn2(rng, 3) == 0
        ):
            # C 4248-4262: the same-species arm (the row-identity
            # comparison stands in for mlet + big_little_match -- the
            # named row above)
            _rn2(rng, 4)  # C's growl arm (the setvoice row above)
            _rn2(rng, 6)
            _flee_bystander(world, other, rng=rng, big=True)
    return events


def monflee(
    mon: Monster,
    fleetime: int,
    first: bool = False,
    fleemsg: bool = False,
    world: Optional[World] = None,
    rng=None,
) -> Optional[Generator[List[Event], List[Event], None]]:
    """C: monflee (src/monmove.c 461-530) -- the flee primitive.

    The ported subset is C's fleetime-accumulation body: `!first ||
    !mflee` gates the whole arm (an ALREADY-fleeing monster keeps its
    longer timer, C 479's `fleetime += mfleetim` accumulation), `!flee
    time` zeroes mfleetim (C: "don't lose untimed scare"), the 127
    cap (C 484), mflee = 1 (C 526) and the tail's `mon_track_clear`
    (C 528-529).  The fleemsg message ladder (486-519) is NOT ported
    here -- the port's message sites print their own lines (the
    scroll's fleemsg-False call and peacefuls_respond's flee arm
    both do); C's M_AP_TYPE disguise gate of the ladder has no port
    state (the standing polymorph divergence).

    C's u.ustuck release (472-473, Wave 256) lives in ``_release_hero``
    below and runs BEFORE the flee gate (C's order).  It runs ONLY when
    ``world`` is passed (C's u.ustuck is a global; the port threads
    it); because the release yields the expel / rloc events (C's
    ``expels`` speaks inlined), the release arm RETURNS a generator --
    the caller drives it with ``yield from`` AFTER the bookkeeping ran.
    ``rng`` feeds the release's enexto walk (C's rn2 picks; a caller
    with no rng passes None and the release keeps the mnexto reduction).
    A caller without a world keeps the old bookkeeping-only behaviour
    (returns None).

    SKIP: monmove.c 521-524 -- needs gas-cloud -- monflee's Vrock gas-cloud arm (create_gas_cloud over the flee trigger; no mspec_used timer in the port)
    """
    release: Optional[Generator[List[Event], List[Event], None]] = None
    if world is not None and you(world.hero).ustuck == mon.id:
        release = _release_hero(world, mon, rng)
    if first and mon.mflee:
        if mon.mfleetim:
            total = fleetime + mon.mfleetim
            if total == 1:
                total += 1  # C 482-483: visibly stop fighting
            mon.mfleetim = min(total, 127)  # C 484
        return release
    if not fleetime:
        mon.mfleetim = 0
    else:
        mon.mfleetim = min(fleetime, 127)
    mon.mflee = 1
    mon_track_clear(mon)  # C 528-529 (same module -- the import is direct)
    return release


def _release_hero(
    world: World, mon: Monster, rng
) -> Generator[List[Event], List[Event], None]:
    """C: release_hero (src/monmove.c 360-372) -- ungrab / expel the
    held or swallowed hero.  Called from monflee's 472-473 head when
    the fleeing monster IS u.ustuck: swallowed -> ``expels`` (C's
    mhitu.c expels, the port's mhitu.expels ladder + unstuck +
    mnexto); stuck-but-not-swallowed and not ``sticks`` -> ``unstuck``
    + "You get released!" (C's You line)."""
    from .mhitu import expels
    from .mondata import sticks
    from .steed import unstuck

    hero = world.hero
    if you(hero).uswallow:
        # C 366: expels(mon, mon->data, TRUE) -- the message ladder
        # rides expels (the generator yields the lines, then the
        # mnexto batch)
        yield from expels(world, mon, rng)
    elif hero.mdata is not None and not sticks(hero.mdata):
        # C 367-369: unstuck(mon) + You("get released!")
        unstuck(world, mon)
        yield [MessageEvent("You get released!")]


def _flee_bystander(
    world: World,
    other: Monster,
    rng,
    big: bool = False,
) -> bool:
    """C 4222-4234 / 4255-4262's flee half: the timed
    ``monflee(mtmp, rn2(50) + 25, TRUE, !exclaimed)`` -- the port's
    monflee above (the fleetime accumulation, the mflee flag and the
    ``mon_track_clear`` tail), then the "turns to flee" line when
    fleemsg passed and the hero can see the monster.  Returns True
    when that line printed.

    C's own message gates (``canseemon`` + the M_AP_TYPE disguise
    check) reduce to ``can_see`` -- the port has no M_AP_TYPE
    (the polymorph wave's standing divergence).
    """
    fleetime = _rn2(rng, 50) + (15 if big else 25)  # C 4257 / 4226
    fleemsg = True  # C's !exclaimed: the port never exclaims (the gasp row)
    flees = other.mflee or other.mfleetim

    release = monflee(
        other, fleetime, first=True, fleemsg=fleemsg, world=world, rng=rng
    )
    if release is not None:
        # C's release_hero fires BEFORE the flee gate (472-473); its
        # events are the expel / released lines -- drain them here (a
        # bystander flee can only touch the hero when the hero IS
        # u.ustuck, and C's own bystander flee line still prints)
        for _ in release:
            pass
    return bool(fleemsg and not flees and can_see(world, other.pos))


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
    "golemeffects",
    "monster_pickup_hook",
    "monster_search_hook",
    "mpickstuff",
    "monflee",
    "peacefuls_respond",
    "searches_for_item",
    "setmangry",
    "wake_nearto_core",
]
