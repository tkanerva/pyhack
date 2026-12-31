"""Detection: the search command (C: src/detect.c).

`#search` is how the hero finds the level generator's hidden work: a
**secret door** punched into a room wall (`mklev.dosdoor` writes SDOOR),
a **secret corridor** where a corridor "ends suddenly" (`dig_corridor`
leaves an SCORR behind), a trap nobody has stepped on yet, and a
monster that is hiding from plain sight (`Monster.mundetected`, written
by the `restrap` ROOM arm in core.step's monster turn).

C provenance:

  src/detect.c  dosearch()            the '#search' command ('s')
  src/detect.c  dosearch0()           the work: the 3x3 ring walk
  src/detect.c  mfind0()              the hidden-monster half (1965-2013)
  src/detect.c  findit()              the detection sweep (1791-1898):
                                      C's wand of secret door detection /
                                      `^E` / `#detect` path
  src/detect.c  findone()             findit()'s per-square callback
                                      (1639-1726)
  src/detect.c  do_clear_area()       in core.vision (the radius-8 octagon
                                      over the could-see map)
  src/detect.c  find_trap()           "You find a pit."
  src/detect.c  cvt_sdoor_to_door()   in core.mklev, next to dosdoor()
                                      (where the shop door fix-up wants it)
  src/allmain.c the autosearch hook   343-345: the Searching intrinsic
                                      runs dosearch0(1) every turn
  src/trap.c    trapname()            the trap's name (core.traps)
  src/objnam.c  an()                  "a pit" / "an arrow trap"
                                      (core.hacklib_inflection)

Included:

  - the ``fund`` bonus: a worn pair of lenses raises the roll's
    divisor (C: ``ublindf && ublindf->otyp == LENSES && !Blind`` ->
    +2, capped at 5);
  - the 3x3 ring walk, in C's draw order (x outer, y inner), skipping
    the hero's own square and the map edge;
  - SDOOR -> DOOR, 1 chance in ``7 - fund`` per square, with C's line
    "You find a hidden door.";
  - SCORR -> CORR, the same roll, with C's line "You find a hidden
    passage.";
  - the trap half: an unseen trap in the ring, 1 chance in 8, with C's
    "You find a <trap>." -- and no disarm (C's find_trap only sets
    ``tseen``).

C's ``aflag`` ("intrinsic autosearch vs explicit searching") IS a
parameter now (PLAN-KICK.md phase C, PLAN-SEARCH.md §5 items 1+3):
it gates ``mfind0()`` (the hidden-monster scan, with C's early return
when the ring walk FINDS something), the ``unmap_invisible()``
cleanup (a named skip -- no invisible map glyphs), ``feel_location``
(the D4 skip, stays) and the uswallow line.

STUBs (announced here, never silently skipped):

  - ``M_AP_TYPE`` (the mimic disguise): no mimic state in the port, so
    both ``mfind0``'s seemimic arm and ``findone``'s mimic arm read
    False (``Monster`` has no mappearance field).
  - invisible-monster glyphs (``map_invisible`` / ``unmap_invisible`` /
    ``glyph_is_invisible`` / ``See_invisible``): the port keeps no 'I'
    map memory and no invisibility state, so C's ``num_invis`` /
    ``num_kept_invis`` / ``num_cleared_invis`` counters stay 0 (the
    message ladder still carries their arms, verbatim, for the day the
    state lands).
  - ``sensemon()`` (telepathy / warning / the warn-of-mon props):
    ``mfind0``'s "You find %s." arm fires for every spotted monster.
  - ``exercise(A_WIS, TRUE)`` on every find (detect.c 2001, mfind0) --
    the CALL SITE is still unwired.  ``core.attrib.exercise`` itself
    landed in Wave 205 (so the old "no attribute-exercise system"
    reason is obsolete); do_mapping's exercise (1443) IS wired, and the
    rest of detect.c's 469 / 587 / 1940 / 2047 / 2057 / 2083 sites are
    the same unlanded batch.
  - ``nomul(0)`` -- the port has no multi-turn action counter to zero.
  - ``cmd_safety_prevention()`` in dosearch (C's ``safe_wait`` option,
    "You already found a monster." when a monster is next to you and
    you are repeating the command).  pyhack has no options, and its
    ``step()`` already refuses to act while the hero is asleep or
    fainted, which is the part of that guard that matters here.
  - ``findone``'s trapped-chest arm (``detect_obj_traps``, C 1687-1693)
    and the trapped-door arm (1678-1686): a chest / door trap has no
    ``tseen``-style memory in the port (Item has no ``tknown``), and
    nothing the generator plants is a chest trap yet; the arms are
    named here and left out.
  - ``u.uswallow`` -- nothing swallows the hero yet, so C's
    "What are you looking for?  The exit?" branch has no state to read.
  - ``Blind`` / ``visible_region_at`` -> ``feel_location``: pyhack keeps
    no separate felt-vs-seen map.  ``Tile.glyph`` is repainted from the
    terrain by the next ``display.docrt()`` (the console and the web
    port both call it once per frame), and a wall next to the hero is
    in the hero's view, so a found door shows up on the next frame
    without a feel_* half.
  - ``autosearch``'s ``svl.level.flags.noautosearch`` gate reads
    ``LevelFlags.noautosearch`` (nothing sets it True yet -- C's mklev
    zeroes it on every level too); ``warnreveal()`` (the Warning
    intrinsic's own hook, allmain.c 346) is unported.

The detection-map group (Wave 120, the gold-detection scroll's half of
C's detect.c):

  src/detect.c  check_map_spot()      261-309: an outdated object is
                                      displayed on this square
  src/detect.c  clear_stale_map()     317-331: the whole-map stale-data
                                      sweep of a detection
  src/detect.c  gold_detect()         334-475: gold on the floor or on
                                      a monster (the outgoldmap arm is
                                      C's cls/map_object map display --
                                      a named skip: the port repaints
                                      through display.docrt)
  src/detect.c  trap_detect()         1010-1088: the confused / cursed
                                      gold scroll's trap arm (the
                                      display_trap_map map half 953-990
                                      is a named skip; C's
                                      display_trap_map / map_monst /
                                      browse_map / map_redisplay /
                                      unconstrain_map / reconstrain_map /
                                      map_redisplay (detect.c 69-134 /
                                      953-990) are ALL the remembered-
                                      glyph map browsing the port has no
                                      window for -- docrt() repaints)
  src/potion.c  strange_feeling()     1461-1476: the failure line +
                                      useup of the detector
  src/display.c unmap_object()        in core.display (408-438)

STUBs of the group (named, never silently skipped):

  - C's outgoldmap / food_detect map arms (cls() + per-object
    map_object(temp, 1) + browse_map(ter_typ, ...) + map_redisplay(),
    detect.c 413-474 / 548-592): the port's map memory carries no
    detection overlay -- the next display.docrt() repaints every
    visible square from the real contents (the module's feel_location
    lesson above), so the gold / food / trap squares simply show up
    as floor items on the next frame.  The stale half (clear_stale_map
    + unmap_object) IS ported, because the next docrt() of a visible
    square would otherwise re-display the removed object.
  - trap_detect's chest / door / buried arms (detect_obj_traps,
    1032-1061 / 1062-1077): no chest / door trap memory in the port
    (the findone arms' named skip above); the floor / ceiling trap
    walk reads Trap.seen.
  - the steed arms (u.usteed), the gold golem's self-reading
    (gy.youmonst == PM_GOLD_GOLEM / findgold on the hero's pack) and
    the steedgold feeling arm: LANDED Wave 281 (gold_detect reads
    ``you(hero).usteed`` and the hero's own ``mdata.pmidx``).
  - C's gk.known / trycall sighting bookkeeping: no such global in the
    port (the scroll-discovery system's own rows carry it).

The all-class object detection (Wave 122, the magic-mapping unlock):

  src/detect.c  object_detect()      602-789: the detection core --
                                      the class-0 path, NULL-detector
                                      AND blessed-detector (Wave 125
                                      landed the do_dknown /
                                      observe_recursively observation
                                      half and the detector-gated
                                      strange_feeling line; Wave 126
                                      landed do_mapping / show_map_spot,
                                      the scroll of magic mapping's own
                                      ladder)
  src/detect.c  show_map_spot()      1371-1419: one square of the map
                                      overlay (the magic-mapping /
                                      clairvoyance / probing walk)
  src/detect.c  do_mapping()         1421-1444: the whole-map overlay
                                      walk (the scroll of magic
                                      mapping's seffect, read.c
                                      2102-2154, is its first live
                                      caller)
  src/display.c magic_map_background()  232-258: in core.display --
                                      the mapped background correction
  src/detect.c  observe_recursively() 248-258: the contents-aware
                                      observe_object walk (the
                                      do_dknown half's recursion)
  src/o_init.c  observe_object()     440-451: the dknown +
                                      encountered write of the
                                      observation half (the port's
                                      writer is rules.apply_discovery;
                                      the Hallucination guard is
                                      C's own, 447)
  src/detect.c  ALL_CLASSES          65: the clear_stale_map any-class
                                      sentinel (MAXOCLASSES + 1), read
                                      by check_map_spot's 271 arm

Its STUBs (named in the function docstring, never silently skipped):
the display half (cls / map_object / browse_map / map_redisplay --
the same named skip as the gold / food scrolls), the boulder /
def_oc_syms symbol half, the steed arm and the cursed / mimic /
findgold monster arms.

The potion of seeing (Wave 123 -- the first caller of that core):

  src/potion.c  peffect_object_detection()  954-961: the POT_OBJECT_
                                      DETECTION / SPE_DETECT_TREASURE
                                      quaff arm (peffects 1371-1375) --
                                      the port lives in core.potions'
                                      peffect_object_detection (and the
                                      reduced quaff ladder's SEEING arm),
                                      both of which call object_detect
                                      verbatim and then carry C's
                                      exercise(A_WIS, TRUE): C's
                                      return-1 "nothing detected" arm
                                      leaves before the exercise, so the
                                      exercise rides the detected arm
                                      only.

Simplifications (documented, not bugs):

  - the search keys off the terrain the level generator already wrote,
    so it works the same on all three generators; the pinned demo cave
    has no secret terrain, and searching it still finds traps (which is
    what its ten demo traps are for);
  - the luck half of C's ``rnl()`` is the port's luckless draw
    (``rng.randint(0, n - 1)`` is exactly ``rn2(n)``; the hero has no
    Luck stat yet), which also lets the demo cave -- whose rng is
    ``random.Random`` -- search at all.
"""

from __future__ import annotations

from typing import List, Optional

from .events import Event, MessageEvent, TrapSeenEvent
from .glyph import glyph_is_cmap, glyph_is_object, glyph_to_objclass
from .hacklib import an, is_blind, is_confused, is_hallucinating
from .display import SVALL, glyph_is_trap
from .mklev import cvt_sdoor_to_door
from .mondata import PM_GOLD_GOLEM, hides_under, is_hider
from .monst import monname
from .events import DiscoveryEvent
from .objects import ObjType, W_TOOL
from .props import has_property
from .traps import trapname
from .objects_defs import ObjClass, Prop
from .types import (
    DamageType,
    Item,
    Monster,
    Pos,
    TerrainType,
    Trap,
    World,
    is_furniture,
    you,
)
from .vision import do_clear_area, recalc_block_point, unblock_point

__all__ = [
    "ALL_CLASSES",
    "autosearch",
    "clear_stale_map",
    "dosearch",
    "dosearch0",
    "find_trap",
    "findit",
    "food_detect",
    "gold_detect",
    "observe_recursively",
    "mfind0",
    "object_detect",
    "object_in_class",
    "crystal_ball_vision",
    "furniture_detect",
    "monster_detect",
    "use_crystal_ball",
    "sense_trap",
    "show_map_spot",
    "do_mapping",
    "strange_feeling",
    "trap_detect",
]

# C: dosearch0's ring is hard-coded as ux-1..ux+1; the radius is here
# for the record (and for the autosearch wave, if it ever widens).
SEARCH_RADIUS = 1

# C: hack.h 48 -- findit()'s sweep radius.  This is NOT the weapon
# BOLT_LIM (34 in the port's core.weapon; C's ranged-attack distance);
# the two constants merely share the name in C, and do_clear_area's
# own BOLT_LIM is this one (detect.c 1815).
DETECT_LIM = 8

# C: dosearch0 clamps `fund` at 5, so the best search is 1 chance in 2
# (rnl(7 - 5)); a plain hero searches at 1 in 7.
MAX_FUND = 5

# C: the trap half's roll, `!rnl(8)` -- 1 chance in 8 per square.
TRAP_CHANCE = 8


def find_trap(world: World, trap: Trap) -> List[Event]:
    """C: detect.c#find_trap -- the hero notices the trap at `trap`'s
    square.

    C marks it seen, exercises wisdom, refreshes the map and prints
    "You find %s." with ``an(trapname(ttyp))``.  The map refresh is the
    display layer's job here (the next ``docrt()`` paints a seen trap --
    ``display.map_location`` reads ``Trap.seen``), so only the state
    change and C's line come out of the core.

    Unwired (not a ledger row -- the wave that lands it opens one):
    C 1940's ``exercise(A_WIS, TRUE)``.  ``core.attrib.exercise``
    exists; this call site is in the same unlanded detect.c batch as
    469 / 587 / 2001 (the HANDOFF work order names the spans).
    """
    trap.seen = True
    return [
        TrapSeenEvent(trap.id),
        MessageEvent(f"You find {an(trapname(trap.trap_type))}."),
    ]


def _search_fund(world: World) -> int:
    """C: the ``fund`` local of dosearch0 -- how much the search roll is
    improved, capped at ``MAX_FUND``.

    C reads two sources: an artifact weapon with ``SPFX_SEARCH`` (its
    ``spe``) and a worn pair of lenses (+2, and only while not blind).
    pyhack has no artifacts (the artifact half is the 0 C gives a plain
    weapon), so the lens half is the live one.
    """
    hero = world.hero
    fund = 0
    if not is_blind(hero):
        # C: ublindf -- the one worn eyewear (W_TOOL is that slot here)
        for item in hero.inventory:
            if item.owornmask & W_TOOL and item.otyp == ObjType.LENSES.value:
                fund += 2  # C: "JDS: lenses help searching"
                break
    return min(fund, MAX_FUND)


def _rnl(rng, n: int) -> int:
    """C: rnl(n) for the port's luckless hero -- exactly ``rn2(n)``.

    Drawn through the rng's duck-typed vocabulary rather than
    ``rng.rnl`` so that the pinned demo cave (a ``random.Random``, which
    has no C rng functions) can search its own traps: the demo world is
    the one the console starts in, and a KeyError from inside a
    keypress would be a poor trade for a stat the hero does not have.
    ``Rng.randint(0, n - 1)`` is ``Rng.rn2(n)``, so a generated level
    draws exactly what C draws.
    """
    return rng.randint(0, n - 1)


def _trap_at(world: World, pos: Pos) -> Optional[Trap]:
    """C: t_at -- the trap on this level at `pos` (``display.trap_at``
    is the same query; the core keeps its own so the search does not
    reach into the display layer for level data)."""
    for trap in world.traps.values():
        if trap.pos == pos and trap.lev == world.lev:
            return trap
    return None


def dosearch0(world: World, rng, aflag: bool = False) -> List[Event]:
    """C: detect.c#dosearch0 -- the search itself, over the 3x3 ring.

    ``aflag`` is C's own argument ("intrinsic autosearch vs explicit
    searching", PLAN-SEARCH.md D1): it gates ``mfind0()`` (the
    hidden-monster scan, WITH its early return -- C's ``mfres > 0``
    STOPS the ring walk at the first monster found) and the two
    feel/unmap halves that are the module's named skips.  The SDOOR /
    SCORR conversions and the trap find run in BOTH modes (C's
    ungated arms).

    The loop order is C's -- x outer, y inner -- so a seeded search
    draws the same numbers C would.
    """
    hero = world.hero
    events: List[Event] = []
    fund = _search_fund(world)
    hx, hy = hero.pos
    for x in range(hx - SEARCH_RADIUS, hx + SEARCH_RADIUS + 1):
        for y in range(hy - SEARCH_RADIUS, hy + SEARCH_RADIUS + 1):
            pos = (x, y)
            # C: !isok(x, y) || u_at(x, y)
            if not world.map.in_bounds(pos) or pos == hero.pos:
                continue
            tile = world.map.tile_at(pos)
            if tile.typ == TerrainType.SDOOR:
                if _rnl(rng, 7 - fund):
                    continue
                cvt_sdoor_to_door(world.map, pos)
                recalc_block_point(world, pos)
                events.append(MessageEvent("You find a hidden door."))
            elif tile.typ == TerrainType.SCORR:
                if _rnl(rng, 7 - fund):
                    continue
                tile.typ = TerrainType.CORR
                unblock_point(world, pos)  # C: vision
                events.append(MessageEvent("You find a hidden passage."))
            else:
                # C: "Be careful not to find anything in an SCORR or
                # SDOOR" -- the monster half rides the else arm only.
                mtmp = world.monster_at(pos)
                if mtmp is not None and not aflag:
                    mfound, mfres = mfind0(world, mtmp)
                    events += mfound
                    # C: `if (mfres == -1) continue;` -- the invisible-
                    # marker arm, a named skip (no 'I' glyphs), so it
                    # cannot answer -1 here.
                    if mfres > 0:
                        # C: `else if (mfres > 0) return mfres;` -- the
                        # ring walk STOPS at the first monster found.
                        return events
                # C: `if (!aflag && !mtmp && !Blind) unmap_invisible(...)`
                # -- a named skip (no invisible map glyphs).
                trap = _trap_at(world, pos)
                if trap is not None and not trap.seen and not _rnl(rng, TRAP_CHANCE):
                    # C: the STATUE_TRAP branch (activate_statue_trap)
                    # needs statue traps, which nothing generates yet.
                    events += find_trap(world, trap)
    return events


def dosearch(world: World, rng) -> List[Event]:
    """C: detect.c#dosearch -- the '#search' command, bound to 's'.

    An explicit search: ``dosearch0(0)`` (PLAN-SEARCH.md D1's flag,
    landed with the monster half).  It costs a turn (C: ECMD_TIME),
    which is the whole risk of standing still in a corridor and feeling
    along the wall.
    """
    return dosearch0(world, rng, False)


def autosearch(world: World, rng) -> List[Event]:
    """C: allmain.c 343-345 -- the Searching intrinsic's per-turn hook:

        if (Searching && !svl.level.flags.noautosearch && gm.multi >= 0)
            (void) dosearch0(1);

    ``Searching`` is C's ``u.uprops[SEARCHING].intrinsic ||
    .extrinsic`` (youprop.h 175-176); the port's stand-in is
    ``props.has_property`` (it already merges the intrinsic and the
    worn-gear halves -- the ring of searching conveys it through
    OBJECTS' oprop).  The ``gm.multi >= 0`` half is the caller's: C
    skips the hook while an occupation runs / the hero is unconscious,
    and so does core.step (the hook sits behind its
    ``not was_asleep`` gate, inside the not-occupied branch).
    """
    if (
        has_property(world, world.hero, Prop.SEARCHING)
        and not world.map.flags.noautosearch
    ):
        return dosearch0(world, rng, True)
    return []


def mfind0(
    world: World, mon: Monster, via_warning: bool = False
) -> "tuple[List[Event], int]":
    """C: detect.c#mfind0 (1965-2013) -- does this monster count as
    FOUND by a search?  Returns ``(events, mfres)``: C's result triple
    is the int (-1 the invisible-monster arm -- a named skip, the port
    keeps no 'I' map glyphs so it can never answer -1; 1 found; 0
    nothing) and the events are C's two message lines, which the C
    function prints itself (You_feel / You).

    C's ``via_warning`` half (the Warning ring's danger sense) is a
    named skip -- no warning system in the port: the ``warning_of``
    gate answers False (C would return -1) and the "second look" line
    has no caller (the port's only call site passes 0).

    The ``M_AP_TYPE`` (mimic) arm is a named skip too -- no mimic
    state.  The port has no ``sensemon`` (telepathy), so C's
    ``else if (!sensemon(mtmp))`` gate is dropped: the "You find %s."
    arm fires for every spotted, non-hidden monster.  C's
    ``mtame ? y_monnam : a_monnam``: Monster.mtame is live (Wave 68)
    but the port has no ``y_monnam`` namer, so it is always the
    ``a_monnam`` form -- the port has no article-aware monster namer,
    so the name goes through ``an(monname(...))`` (a documented
    divergence: C's ``a_monnam`` inflects on the monster's own name
    form).
    """
    # C: found_something = !canspotmon(mtmp)
    found_something: bool = not _mon_visible(world, mon)
    if mon.mundetected and _is_concealer(mon):
        # C: the via_warning "second look" line -- named skip above
        mon.mundetected = False  # C: found -- the hiding is over
        found_something = True
    # C: newsym(x, y) -- the port repaints through docrt()
    if found_something:
        # C 2001: exercise(A_WIS, TRUE) -- named skip (the CALL SITE is
        # unwired; core.attrib.exercise landed in Wave 205)
        if not _mon_visible(world, mon):
            # C: map_invisible(x, y) -- named skip (no 'I' glyphs)
            return [MessageEvent("You feel an unseen monster!")], 1
        assert mon.mdata is not None  # a spotted monster with a name
        return [MessageEvent(f"You find {an(monname(mon.mdata))}.")], 1
    return [], 0


def _mon_visible(world: World, mon: Monster) -> bool:
    """C: canspotmon -- the port's stand-in is
    ``display.mon_visible`` ("the hero can see the square"), imported
    lazily: the display layer reads the vision matrix, and detect must
    not import it at module scope (display -> vision -> ... and the
    one-way import rules)."""
    from .display import mon_visible

    return mon_visible(world, mon)


def _is_concealer(mon: Monster) -> bool:
    """C: ``is_hider(data) || hides_under(data) || data->mlet ==
    S_EEL`` -- the three kinds of monster that can be ``mundetected``.
    A flat-stat demo monster (``mdata is None``) is never a concealer."""
    if mon.mdata is None:
        return False
    from .monst_defs import S_EEL

    return is_hider(mon.mdata) or hides_under(mon.mdata) or mon.mdata.mlet == S_EEL


class _FoundThings:
    """C: struct found_things (detect.c 50-57) -- findit()'s tally.
    The three invisible-glyph counters (num_invis / num_kept_invis /
    num_cleared_invis) stay 0: no invisible-map state in the port (the
    module docstring names the skip); the ladder that reads them is
    ported verbatim anyway."""

    def __init__(self) -> None:
        self.num_sdoors = 0
        self.num_scorrs = 0
        self.num_traps = 0
        self.num_mons = 0
        self.num_invis = 0
        self.num_kept_invis = 0
        self.num_cleared_invis = 0


def findit(world: World) -> List[Event]:
    """C: detect.c#findit (1791-1898) -- the detection sweep: C's wand
    of secret door detection / `^E` / `#detect` path.  Sweeps the
    radius-``DETECT_LIM`` octagon around the hero (C's
    ``do_clear_area(u.ux, u.uy, BOLT_LIM, findone, &found)`` -- the C
    BOLT_LIM is hack.h 48's 8, NOT the weapon BOLT_LIM) and answers
    C's message ladder verbatim: the "You reveal ...!" line's
    punctuation is driven by the ``k`` count (the two-kind " and " and
    the three-kind-no-monsters ", and " special cases), then the
    unseen-monster and paranoid lines (both dormant -- no invisible
    state), then "You don't find anything.".

    C's ``u.uswallow`` guard is a named skip (nothing swallows the
    hero).  The flash-at-each-square display (``flash_glyph_at`` /
    ``FOUND_FLASH_COUNT``) has no port: the found state changes ride
    the same events and the next ``docrt()`` paints them.
    """
    found = _FoundThings()
    do_clear_area(
        world,
        world.hero.pos,
        DETECT_LIM,
        lambda x, y, _arg: _findone(world, (x, y), found),
        None,
    )
    # C: the count that controls "reveal" punctuation; 0..4
    k = (
        bool(found.num_sdoors)
        + bool(found.num_scorrs)
        + bool(found.num_traps)
        + bool(found.num_mons)
    )
    events: List[Event] = []
    num = 0
    buf = ""
    if found.num_sdoors:
        buf += (
            f"{found.num_sdoors} secret doors"
            if found.num_sdoors > 1
            else "a secret door"
        )
        num += found.num_sdoors
    # C: non-empty *buf implies at least one previous type is present
    if found.num_scorrs:
        if buf:  # "doors and corrs" or "doors, corrs ..."
            buf += " and " if k == 2 else ", "
        buf += (
            f"{found.num_scorrs} secret corridors"
            if found.num_scorrs > 1
            else "a secret corridor"
        )
        num += found.num_scorrs
    if found.num_traps:
        if buf:  # "doors, corrs, and traps" or "{doors|corrs} and traps"
            buf += (
                ", and "
                if k == 3 and not found.num_mons
                else " and " if k == 2 else ", "
            )
        buf += f"{found.num_traps} traps" if found.num_traps > 1 else "a trap"
        num += found.num_traps
    if found.num_mons:
        if buf:
            buf += ", and " if k > 2 else " and "
        buf += (
            f"{found.num_mons} hidden monsters"
            if found.num_mons > 1
            else "a hidden monster"
        )
        num += found.num_mons
    if buf:
        events.append(MessageEvent(f"You reveal {buf}!"))
    # C: the num_invis / num_kept_invis arm ("You detect N unseen
    # monsters!") -- dormant: no invisible-map state (named skip).
    if found.num_cleared_invis:
        # C: "You feel (somewhat )less paranoid." -- dormant likewise.
        if not num:
            events.append(MessageEvent("You feel less paranoid."))
        num += found.num_cleared_invis
    # C: note -- num_kept_invis is not included in the final result.
    if not num:
        events.append(MessageEvent("You don't find anything."))
    return events


def _findone(world: World, pos: Pos, found: _FoundThings) -> None:
    """C: detect.c#findone (1639-1726) -- findit()'s per-square
    callback: the secret terrain conversions, the unseen trap reveal
    and the hidden-monster tally, in C's order.

    Named skips: C's DEADMONSTER / PARKEDMONSTER filter (the port's
    ``monster_at`` only answers living monsters), the ``flash_glyph_at``
    display calls, ``magic_map_background`` / ``foundone`` (the
    remembered-map updates -- the port repaints through ``docrt()``),
    the trapped-door arm (1678-1686) and the trapped-chest arm
    (``detect_obj_traps``, 1687-1693) -- no chest / door trap memory
    in the port (the module docstring names both).
    """
    tile = world.map.tile_at(pos)
    if tile.typ == TerrainType.SDOOR:
        cvt_sdoor_to_door(world.map, pos)  # C: .typ = DOOR
        recalc_block_point(world, pos)
        found.num_sdoors += 1
    elif tile.typ == TerrainType.SCORR:
        tile.typ = TerrainType.CORR
        unblock_point(world, pos)
        found.num_scorrs += 1
    trap = _trap_at(world, pos)
    if trap is not None and not trap.seen:
        # C: the STATUE_TRAP exclusion needs statue traps (none exist)
        # and sense_trap() is map_trap + tseen -- the port's find_trap
        # is that pair plus the line, and findit prints ONE summary
        # line instead, so only the state change rides here.
        trap.seen = True
        found.num_traps += 1
    # C: the trapped-door arm (1678-1686) -- named skip above.
    # C: the trapped-chest arms (1687-1693) -- named skip above.
    mtmp = world.monster_at(pos)
    if mtmp is not None and (
        not _mon_visible(world, mtmp) or (mtmp.mundetected and _is_concealer(mtmp))
    ):
        # C: `if (mtmp && (!canspotmon || mtmp->mundetected ||
        # M_AP_TYPE(mtmp)))` -- the outer gate.  The M_AP_TYPE arm is
        # a named skip (no mimic state); this is the mundetected arm
        # (1702-1711): a hider found concealed stops hiding.
        if mtmp.mundetected and _is_concealer(mtmp):
            mtmp.mundetected = False
            found.num_mons += 1
        # C's num_invis arm (map_invisible(zx, zy)) -- a named skip
        # (no 'I' glyphs); the unseen monster simply stays unseen.
    # C: the `else if (unmap_invisible(...))` cleanup -- named skip.


# ============================================================
# The detection map (Wave 120: the gold-detection scroll's half of
# detect.c -- clear_stale_map / gold_detect / trap_detect)
# ============================================================


def object_in_class(world: World, item: Item, oclass: int) -> Optional[Item]:
    """C: o_in(otmp, oclass) (exploit.c / obj.h) -- the item itself when
    it belongs to `oclass`, else the first gold piece / coin-class
    member found inside its containers (a carried box counts even when
    its contents are unknown -- C's o_in reads the cobj chain, not the
    cknown gate).  None when nothing matches."""
    if item.oclass == int(oclass):
        return item
    for child_id in item.contents:
        child = world.items.get(child_id)
        if child is None:
            continue
        if child.oclass == int(oclass):
            return child
        nested = object_in_class(world, child, oclass)
        if nested is not None:
            return nested
    return None


def check_map_spot(world: World, pos: Pos, oclass: int) -> bool:
    """C: check_map_spot (detect.c 261-309) -- does this square show an
    OUTDATED object of `oclass`?  "Outdated" means the memory displays
    an object there that is not really on the floor (a corpse rotted,
    gold was carried away), so a detection must wipe it or the next
    docrt() re-displays it.  The material arm (C's blessed gold scroll
    matching oc_material == GOLD) is a named skip -- the port has no
    material identity on a hand-built item (Item carries no otyp for
    these); the class arm IS the scroll-of-gold-detection path.

    The port's memory glyph IS the class (core.glyph's per-class object
    block), so C's glyph_to_obj round-trip collapses to
    glyph_to_objclass.  C's monster-carried follow-up walk (the object
    shown might be in a monster's pack) stays out: the port's memory
    only ever holds FLOOR items (docrt / newsym filter carrier), so an
    object glyph on a square with no floor item is stale by
    construction."""
    tile = world.map.tile_at(pos)
    if not glyph_is_object(tile.glyph):
        return False
    # C 271: the ALL_CLASSES sentinel matches ANY object glyph (C's
    # own arm also spares a monster-carried item -- the dead m_at arms,
    # named in clear_stale_map's docstring)
    if oclass != ALL_CLASSES and glyph_to_objclass(tile.glyph) != int(oclass):
        return False
    return not world.items_at(pos)


# C: detect.c 65 -- `#define ALL_CLASSES (MAXOCLASSES + 1)`: the
# clear_stale_map argument that means "every object class" (C 686:
# `!class ? ALL_CLASSES : class` for object_detect's all-class read).
# The value is C's (19, NOT a class index): check_map_spot reads it as
# the any-class sentinel (C 271).
ALL_CLASSES = 19


def clear_stale_map(world: World, oclass: int = ALL_CLASSES) -> bool:
    """C: clear_stale_map (detect.c 317-331) -- the whole-map sweep
    before a detection: remove every stale display of `oclass` objects
    so it cannot reappear once the detection completes.  TRUE when a
    change was made.  C's walk is x 1..COLNO-1 / y 0..ROWNO-1;
    (0, y) is the port's left wall column, which never holds an object
    glyph, so the port walks the whole grid (same result).

    ``ALL_CLASSES`` (the default, C 686's object_detect read) keeps
    C's stale-by-construction rule of check_map_spot's docstring
    (the port's memory only ever holds FLOOR items, so an object glyph
    on a square with no floor item is stale).  The named skip: C's
    m_at monster-carrying arms (272-273 / 297-302) also spare a
    displayed class member a monster is CARRYING -- no monster in the
    port ever carries a floor-displayed item, so the arms are dead
    here (recorded, not lost)."""
    from .display import unmap_object

    change_made = False
    m = world.map
    for y in range(m.height):
        for x in range(m.width):
            pos = (x, y)
            if check_map_spot(world, pos, oclass):
                unmap_object(world, pos)
                change_made = True
    return change_made


def _floor_items(world: World) -> List[Item]:
    """C: the fobj chain -- every item lying on the floor of this level
    (C's fobj includes buried objects through buriedobjlist; the port
    has no buried-object state -- the named skip above)."""
    return [
        it
        for it in world.items.values()
        if it.pos is not None and it.carrier is None and it.lev == world.lev
    ]


def _live_monsters(world: World) -> List[Monster]:
    """C: the fmon walk minus DEADMONSTER / PARKEDMONSTER -- every
    living, acting monster of this level (the port's flat actor list
    filters alive + lev, as world.monster_at does)."""
    return [
        m
        for m in world.actors.values()
        if m.alive and m.lev == world.lev and not m.is_hero
    ]


def _monster_carries(world: World, mon: Monster, oclass: int) -> bool:
    """C's per-monster inner walk: does anything in this monster's pack
    belong to `oclass` (a container counts through o_in's chain)?"""
    return any(object_in_class(world, it, oclass) is not None for it in mon.inventory)


def map_engraving(world: World, pos: Pos) -> None:
    """C: map_engraving (display.c) -- the engraving becomes the
    memory.  The port's engraving memory IS the Tile (core.types'
    Engraving), so the glyph the engraving draws is the square's own
    background (the engraving's text glyph is a window-port
    rendering).  show_map_spot's engraving arm is the only live caller
    (the scroll of magic mapping's cnf-False path)."""
    from .display import map_background

    map_background(world, pos)


def show_map_spot(world: World, pos: Pos, rng, cnf: bool = False) -> None:
    """C: show_map_spot (detect.c 1371-1419) -- used by magic mapping,
    clairvoyance and the wand of probing: one square of the map
    overlay.  ``cnf`` is C's ``Confusion`` parameter -- a confused
    reader's map is scrambled (C 1379: ``if (cnf && rn2(7)) return;``,
    1 in 7 squares skipped) and the engraving / room-discovery halves
    stay dark (1408 / 1417).  The draw happens BEFORE the gate, as in
    C, so a confused map still spends exactly one die per square.

    The memory half (C 1383-1414): ``seenv = SVALL`` (every square
    becomes fully seen -- that is what makes a mapped wall draw as a
    wall and not as stone); a secret corridor becomes a real one (and
    stops blocking sight, 1386-1389); the REAL background is forced
    (core.display.magic_map_background), then, when the square is not
    furniture: a SEEN trap there draws (the port's memory only ever
    holds seen traps -- C's ``t->tseen`` read is the same field),
    else an engraving (cnf-False only), else the square's previous
    object / trap glyph is kept (1410-1414).

    Named skips: C 1417-1418's room_discovered (the #overview room
    memory -- the port has no mapseen record); C's hero_memory switch
    (the port's memory is always on -- the display module's STUB).
    C's show_glyph / flush_screen / browse_map overlay has no port
    window: the renderer reads the memory."""
    if cnf and _rnl(rng, 7) != 0:
        return
    tile = world.map.tile_at(pos)
    # C 1383: the whole square becomes seen (a mapped wall is a wall)
    tile.seenv = SVALL
    # C 1386-1389: secret corridors are found (secret doors are not --
    # that is the search's work, dosearch0's SDOOR arm)
    if tile.typ == TerrainType.SCORR:
        tile.typ = TerrainType.CORR
        unblock_point(world, pos)
    # C 1398: the square's memory glyph before the mapping (the
    # object / trap re-display arm reads it)
    oldglyph = tile.glyph
    # C 1400-1404: the real background becomes the memory (the port's
    # memory is always on -- hero_memory collapses to the C branch)
    from .display import magic_map_background

    magic_map_background(world, pos)
    if not is_furniture(tile.typ):
        trap = _trap_at(world, pos)
        if trap is not None and trap.seen:
            # C 1406-1407: a known trap draws over the background
            from .display import map_trap

            map_trap(world, pos, trap)
        elif tile.engr is not None and not cnf:
            # C 1408-1409: the engraving (the confused reader sees none)
            map_engraving(world, pos)
        elif glyph_is_trap(oldglyph) or glyph_is_object(oldglyph):
            # C 1410-1414: keep the square's previous object / trap glyph
            tile.glyph = oldglyph


def do_mapping(world: World, rng, cnf: bool = False) -> List[Event]:
    """C: do_mapping (detect.c 1421-1444) -- the map overlay: every
    square of the level goes through show_map_spot (C's double loop,
    x 1..COLNO-1 outer / y 0..ROWNO-1 inner -- (0, y) is the port's
    left wall column, which never holds a glyph, so the port walks the
    whole grid, same result as clear_stale_map), with C's ``Confusion``
    parameter (the cursed scroll of magic mapping passes it, read.c
    2144-2146).

    C's display tail -- unconstrain_map / browse_map / map_redisplay /
    reconstrain_map (1427-1442) -- is the named skip: the port has no
    underwater / buried / swallowed hero state and no map window (the
    renderer reads the memory; the display module's docstring).  C
    1443's exercise(A_WIS, TRUE) is LIVE: it is the last statement of
    the function, after the display tail."""
    m = world.map
    for y in range(m.height):
        for x in range(1, m.width):
            show_map_spot(world, (x, y), rng, cnf)
    # C 1443: exercise(A_WIS, TRUE) -- the mapping's attribute exercise
    # (C's display tail above it is the named skip; the exercise is
    # after it, so it runs either way).
    from .attrib import A_WIS, exercise

    return exercise(world, A_WIS, True, rng)


def strange_feeling(
    world: World, mon: Monster, detector: Item, text: str
) -> List[Event]:
    """C: strange_feeling (src/potion.c 1461-1476) -- the failure half
    of a detection: the feeling line, then the detector is used up.
    C's ``flags.beginner`` arm (the "have a strange feeling" generic
    line) is a named skip -- the port has no beginner option; C's
    ``trycall`` (the identified-detector's name call) has no port
    state (the scroll-discovery system's rows).  The scroll of gold
    detection's caller reads the return to decide who uses the scroll
    up: this function USES THE DETECTOR up here (C's useup(obj)), and
    the caller's *sobjp = 0 (read.c 2043) is the port's caller skipping
    its own useup -- the FIRE / identify precedent."""
    events: List[Event] = [MessageEvent(text)]
    if detector is not None:
        from .invent import useup

        useup(world, mon.id, detector)
    return events


def sense_trap(world: World, trap: Trap, cursed_src: bool) -> None:
    """C: sense_trap (detect.c) -- a trapped floor square becomes known
    to the hero's memory: mark the trap seen and record its glyph.  C's
    ``t = mk_trapped_trap(ttmp)`` twin-trap creation (a cursed source
    turns a trap into its trapped-twin) is a named skip -- no twin-trap
    state in the port (Trap has no ttyp twin; the cursed_src parameter
    stays for C's shape and the display arm reads it the same).
    Readers: trap_detect's display arm and the cursed gold scroll."""
    trap.seen = True
    from .display import map_trap

    map_trap(world, trap.pos, trap)


def trap_detect(world: World, mon: Monster, sobj: Item) -> "tuple[List[Event], int]":
    """C: trap_detect (detect.c 1010-1088) -- the confused / cursed gold
    scroll's arm: does the hero sense a trap?  Returns C's answer
    pair (events, C's int): detected (0) -- the scroll stays; the
    failure's events + 1 (nothing detected: strange_feeling's line,
    the scroll used up).

    C's chest / buried / door arms (detect_obj_traps, 1032-1061 and
    1062-1077) are named skips -- no chest / door trap memory (the
    findone arms above).  The floor / ceiling walk reads
    world.traps (Trap.seen is the tseen state)."""
    hero = world.hero
    found = False
    for trap in world.traps.values():
        if trap.lev != world.lev or trap.disarmed or trap.triggered:
            continue
        if trap.pos != hero.pos:
            # C: display_trap_map(cursed_src); return 0 -- the map half
            # is the named skip above (docrt repaints; sense_trap keeps
            # the trap seen for the memory)
            sense_trap(world, trap, sobj.cursed)
            return [], 0
        found = True
    # C's chest / door arms -- named skips above.
    if not found:
        # C: "Your toes stop itching." -- the port's plain plural (the
        # hero has one pair of toes, the an() rule aside)
        return strange_feeling(world, mon, sobj, "Your toes stop itching."), 1
    # C: "Your toes itch." (traps exist, but only under you)
    return [MessageEvent("Your toes itch.")], 0


def furniture_detect(world: World, rng) -> "tuple[List[Event], int]":
    """C: furniture_detect (detect.c 1090-1134) -- the crystal ball's
    furniture arm ('_' and friends): sweep every square, count the
    furniture and the squares the mapping REVEALED (the memory glyph
    differed from the real background), and answer the ladder: nothing
    of interest / the map already shows everything.  Returns C's int --
    ALWAYS 0 (C returns 0 on every path, 1133), so a furniture sweep
    never triggers the ball's nervous tail.

    The walk is C's double loop (y outer 0..ROWNO-1, x inner
    1..COLNO-1 -- the port walks the whole grid, (0, y) is the left
    wall column and never holds a glyph; the do_mapping precedent).
    A furniture square counts and its real background becomes the
    memory (magic_map_background); a square whose MEMORY glyph is
    furniture (a statue / throne / altar -- the port's memory IS the
    Tile, so the is_cmap_furniture hop collapses to the glyph-class
    test) counts too, with C's seemimic / map_invisible half a named
    skip (no mimic disguise, no invisible-glyph memory).  The
    revealed counter reads the memory glyph before vs. after the
    background paint, exactly as C reads glyph_at twice.

    C's display tail -- the unconstrain_map head (1097), the
    display_nhwindow / browse_map / map_redisplay pair (1125-1132) --
    is the named skip: the port's renderer reads the memory and the
    next docrt() repaints (the detect.c 69-134 map-display row)."""
    from .display import magic_map_background

    m = world.map
    found = 0
    revealed = 0
    for y in range(m.height):
        for x in range(1, m.width):
            pos: Pos = (x, y)
            tile = m.tile_at(pos)
            oldglyph = tile.glyph
            # C 1101-1102: glyph_at / glyph_to_cmap -- the port's
            # memory glyph IS the cmap symbol, so the hop collapses
            # to the cmap-range test (glyph_is_cmap)
            if is_furniture(tile.typ) or glyph_is_cmap(oldglyph):
                # C 1103-1113: a real furniture square, or a square
                # whose MEMORY holds a furniture glyph (a statue /
                # throne / altar memory).  C's seemimic arm (the
                # M_AP_FURNITURE disguise) and its map_invisible arm
                # (the unseen-monster glyph) are the named skips
                # above; C 1105 / 1112 paint the real background
                # either way (magic_map_background)
                found += 1
                magic_map_background(world, pos)
            if tile.glyph != oldglyph:
                revealed += 1
    # SKIP: detect.c 1097 — needs map-display — furniture_detect's unconstrain_map head (the port has no underwater / buried hero state)
    if not found:
        # C 1119: There("seems to be nothing of interest on this level.")
        return [MessageEvent("There seems to be nothing of interest on this level.")], 0
    if not revealed:
        # C 1123: Your("map already shows all relevant locations.")
        return [MessageEvent("Your map already shows all relevant locations.")], 0
    # C 1125-1132: the display_nhwindow / browse_map / map_redisplay
    # tail -- the named skip above (the renderer reads the memory).
    return [], 0


def monster_detect(
    world: World, mon: Monster, detector: Optional[Item] = None
) -> "tuple[List[Event], int]":
    """C: monster_detect (detect.c 797-862) -- the crystal ball's
    monster arm: is there ANY live monster on the level?  Returns C's
    answer pair: the failure events + 1 (nothing was detected; with a
    detector, C's ``strange_feeling`` line -- the port's detector is
    the ball itself), or the presence events + 0.

    C's presence ladder is the port's, line for line: the
    "You sense the presence of monsters." line, then the cursed
    detector's wake tail (C 836-840: every helpless monster's
    msleeping / mfrozen / mcanmove reset + "Monsters sense the
    presence of you." -- the port's sleeping counter IS C's
    msleeping/mfrozen pair).  C's cursed WAKE gate (helpless()) stays
    the module's standing named skip -- the port's helplessness is
    not modelled, so the wake arm cannot fire (a cursed ball wakes
    nothing).  The display half (cls / unconstrain_map / the
    map_monst walk / display_self / browse_map / map_redisplay,
    826-827 + 834 + 842-859) is the named skip: the port repaints
    through display.docrt (the detect.c 69-134 map-display row)."""
    # C 809-814: is there at least one live (not dead / parked)
    # monster?  the port's flat actor list is the answer (alive + lev;
    # C's DEADMONSTER / PARKEDMONSTER -- the port's `alive` field is
    # C's dead test; a hand-built fixture with hp=0 must set alive=
    # False, the same shape as world.monster_at's own filter)
    mcnt = (
        1
        if any(
            m.alive and m.lev == world.lev and not m.is_hero
            for m in world.actors.values()
        )
        else 0
    )
    if not mcnt:
        if detector is not None:
            # C 817-821: strange_feeling with the ball as the detector
            # (the port's detector IS the ball: useup on the failure
            # path, potion.c 1461-1476)
            return (
                strange_feeling(
                    world,
                    mon,
                    detector,
                    (
                        "You get the heebie jeebies."
                        if is_hallucinating(mon)
                        else "You feel threatened."
                    ),
                ),
                1,
            )
        return [], 1
    # SKIP: detect.c 836-840 — needs helpless — the cursed-detector wake arm (helpless() is not modelled; a cursed ball wakes nothing)
    events: List[Event] = []
    # C 842-843: display_self (the hero's own square on the map) --
    # the named skip (no detection overlay); C's swallowed gate rides
    # with it (nothing swallows the hero).
    events.append(MessageEvent("You sense the presence of monsters."))
    # C 845-846: the woken line -- unreachable while the wake arm
    # (836-840) stays skipped (woken stays False)
    return events, 0


# C: detect.c 1195-1203 -- the crystalballlevels[] table of use_crystal
# _ball's random arm.  The port keeps the words; the LEVELS are the
# named skip below (no oracle / medusa / castle / wizard tower level
# exists yet, so level_distance() has nothing to read).
LEVEL_DETECTS = (
    "Delphi",
    "Medusa's lair",
    "a castle",
    "the Wizard of Yendor's tower",
)


# C: decl.c 96 -- the keys that answer the crystal ball's "What do you
# look for?" prompt with a cancel.
QUITCHARS = " \r\n\033"

# C: def_monsyms[S_GHOST].sym (the port's core.monst_defs.DEFCHARS) --
# the one quitchar the prompt accepts: a space is the GHOST class.
S_GHOST_SYM = " "


def use_crystal_ball(
    world: World,
    hero: Monster,
    item: Item,
    ch: str = "",
    rng=None,
    charged: Optional[bool] = None,
    question: Optional[str] = None,
) -> List[Event]:
    """C: use_crystal_ball (detect.c 1205-1368) -- the crystal ball,
    both balls: the uncharged Magic 8-Ball's psychedelic ladder and
    the charged ball's gazing.  ``ch`` is the character the front-end
    asked for (C's yn_function; "" is C's answer with no input -- the
    random-arm path); ``question`` is C's yn_function prompt text --
    None when C would not ask (C's flags.verbose gate, 1298-1300),
    the lock.py apply_question precedent.

    C's order, line for line:

    - 1213-1216 the blind refusal ("Too bad you can't see <the>.");
    - 1217-1255 the impairment ladder: a CHARGED ball whose owner is
      cursed or which fails C's ``rnd(oops) > ACURR(A_INT)`` roll
      (oops 16 blessed / 20 plain) attacks the seer -- the
      rnd(100 - 3*INT) impair roll and the five-armed switch: too much
      to comprehend / confused / blinded (C's resists_blnd is the
      port's Prop.BLINDED) / hallucinated / explodes (useup + the
      rnd(30) shard damage); the non-explode arms spend one charge;
    - 1259-1295 the Hallucination arm: ``nomul(-rnd(charged ? 4 : 2))``
      with multi_reason "gazing into a Magic 8-Ball (tm)" and the
      SILENT nomovemsg (""), then a !charged ball answers the funky
      haze line (C's hcolor colour word dropped -- the port's rule)
      and the cancelled ball (spe < 0) implodes, a charged one the
      rnd(6) psychedelic ladder and one charge spent;
    - 1298-1306 the flags.verbose line and the "What do you look for?"
      prompt (the front-end asks: ``question``); a quitchar other than
      the GHOST glyph (a space) answers "Never mind." and returns;
    - 1312-1315 "You peer into <the>..." then
      ``nomul(-rnd(charged ? 10 : 2))``, multi_reason "gazing into a
      crystal ball", the silent nomovemsg;
    - 1317-1326 the uncharged arm: "The vision is unclear." and, for a
      cancelled ball (spe < 0), the implode + useup;
    - 1327-1365 the charged arm: one charge spent (C's makeknown is a
      named skip), the look-for ladder, the nervous tail.

    The charged arm's class ladder: C's def_char_is_furniture /
    def_char_to_objclass / def_char_to_monclass tables (interface.h's
    defchars) are UNPORTED -- the front-end answers the character, so
    the port's caller passes the resolved detector: ``charged`` None
    resolves C's ``obj->spe > 0``; a non-None ``charged`` with the
    default ``ch`` runs C's random level_detects arm.  A caller that
    wants a class arm calls furniture_detect /
    object_detect / monster_detect / trap_detect itself (the ladder
    above is theirs to build).

    Named skips: C's flags.verbose prompt wording (the question
    parameter answers it), is_quest_artifact (no artifacts), C's
    level_detects level pointers (no Delphi / medusa / castle / wizard-
    tower level exists yet -- the words stay, level_distance is the
    named skip), makeknown's discovery bookkeeping (no trycall state),
    the exercise tail, the poly_gender() word of the psychedelic
    ladder's second case, and C's Tobjnam renderings (the port's
    capitalised literals on the impairment lines and the capitalised
    doname on the implode line).
    SKIP: detect.c 1354-1357 — needs level-detects — the level_distance() halves of the level_detects table (no special level exists yet)
    SKIP: detect.c 1274-1275 — needs hero-gender — the poly_gender() "babe" / "dude" word of the psychedelic ladder's second case
    """
    events: List[Event] = []
    from .invent import consume_obj_charge, useup
    from .objnam import the, xname

    # C 1213-1216: the blind refusal
    if is_blind(hero):
        events.append(MessageEvent(f"Too bad you can't see {the(xname(world, item))}."))
        return events
    # SKIP: detect.c 1217 — needs artifacts — the is_quest_artifact oops bonus (no artifact system; oartifact is always 0)
    if charged is None:
        charged = item.spe > 0  # C 1211
    # C 1217-1255: the impairment ladder -- the cursed ball (or the
    # unlucky INT roll) attacks the seer.  C's gate is rnd(oops) >
    # ACURR(A_INT); the port's _rnl is rn2, so rn2(oops) >= INT is the
    # same die (rnd(oops) == rn2(oops) + 1).
    oops = 16 if item.blessed else 20
    if charged and (item.cursed or _rnl(rng, oops) >= _int_of(hero)):
        impair = _rnl(rng, 100 - 3 * _int_of(hero)) + 1  # C: rnd(100 - 3*ACURR(A_INT))
        arm = _rnl(rng, 4 if (item.oartifact or item.blessed) else 5) + 1
        if arm == 1:
            # C 1223: "%s too much to comprehend!" (Tobjnam "are")
            events.append(MessageEvent("The crystal ball is too much to comprehend!"))
        elif arm == 2:
            # C 1226-1228: "%s you!" (Tobjnam "confuse") + make_confused
            events.append(MessageEvent("The crystal ball confuses you!"))
            events += _apply_confusion(world, hero, hero.confused + impair)
        elif arm == 3:
            # C 1229-1238: "%s your vision!" (Tobjnam "damage") +
            # make_blinded (C's resists_blnd gate: the port's
            # Prop.BLINDED property -- the blindfold / towel carry it)
            if has_property(world, hero, Prop.BLINDED):
                events.append(MessageEvent("The crystal ball assaults your vision."))
                events.append(MessageEvent("You are unaffected!"))
            else:
                events.append(MessageEvent("The crystal ball damages your vision!"))
                events += _apply_blind(world, hero, hero.blind + impair)
                # C 1233-1234: Your1(vision_clears) when the hero was
                # NOT already blind -- the port's apply_blind's own
                # line answers it
        elif arm == 4:
            # C 1240-1244: "%s your mind!" (Tobjnam "zap") +
            # make_hallucinated
            events.append(MessageEvent("The crystal ball zaps your mind!"))
            events += _apply_hallucination(world, hero, hero.hallucinating + impair)
        else:
            # C 1245-1252: "%s!" (Tobjnam "explode") + useup + the
            # shard damage (Maybe_Half_Phys / KILLED_BY_AN are the
            # standing skips -- the port rides apply_damage's death path)
            events.append(MessageEvent("The crystal ball explodes!"))
            useup(world, hero.id, item)
            events += _apply_damage(
                world, hero.id, _rnl(rng, 30) + 1, "exploding crystal ball"
            )
            return events
        # C 1254-1255: consume_obj_charge(obj, TRUE) -- the ball
        # survives the zap, one charge poorer
        consume_obj_charge(world, hero.id, item)
        return events

    # C 1259-1295: the Hallucination arm -- the gadget's funky visions
    from .hack import nomul

    if is_hallucinating(hero):
        events += nomul(world, -(_rnl(rng, 4 if charged else 2) + 1))
        world.multi_reason = "gazing into a Magic 8-Ball (tm)"  # C 1261
        world.nomovemsg = ""  # C 1262: the silent setting
        if not charged:
            # C 1265: "All you see is funky %s haze." (hcolor's colour
            # word dropped -- the port's rule)
            events.append(MessageEvent("All you see is funky haze."))
            if item.spe < 0:
                events += _crystal_ball_implode(world, hero, item)
            return events
        # C 1269-1291: the rnd(6) psychedelic ladder
        arm = _rnl(rng, 6) + 1
        if arm == 1:
            events.append(
                MessageEvent("You grok some groovy globs of incandescent lava.")
            )
        elif arm == 2:
            # C 1274-1275: "Whoa!  Psychedelic colors, %s!" -- the
            # poly_gender() word is the named skip (the port's hero is
            # male: "dude")
            events.append(MessageEvent("Whoa!  Psychedelic colors, dude!"))
        elif arm == 3:
            # C 1278-1279: pline_The("crystal pulses with sinister %s
            # light!", hcolor(0)) -- the colour word dropped
            events.append(MessageEvent("The crystal pulses with sinister light!"))
        elif arm == 4:
            events.append(
                MessageEvent("You see goldfish swimming above fluorescent rocks.")
            )
        elif arm == 5:
            events.append(
                MessageEvent(
                    "You see tiny snowflakes spinning around a miniature farmhouse."
                )
            )
        else:
            events.append(MessageEvent("Oh wow... like a kaleidoscope!"))
        consume_obj_charge(world, hero.id, item)  # C 1292
        return events

    # C 1298-1300: the flags.verbose line + the "What do you look for?"
    # prompt.  The front-end owns C's yn_function: `question` is its
    # prompt text (None = C's flags.verbose gate said not to ask) and
    # `ch` is the answer ("" = C's no-input random-arm path).
    if question is not None:
        events.append(
            MessageEvent("You may look for an object, monster, or special map symbol.")
        )
    # C 1302-1306: a quitchar other than the GHOST glyph (a space) is a
    # cancel -- "Never mind." when C's flags.verbose asked.
    if ch and ch != S_GHOST_SYM and ch in QUITCHARS:
        if question is not None:
            events.append(MessageEvent("Never mind."))
        return events

    # C 1312: You("peer into %s...", the(xname(obj)))
    events.append(MessageEvent(f"You peer into {the(xname(world, item))}..."))
    # C 1313-1315: the gazing delay -- the silent nomovemsg ("" is C's
    # silent setting: the default "You can move again." is suppressed),
    # and the rnd(charged ? 10 : 2) draw.
    events += nomul(world, -(_rnl(rng, 10 if charged else 2) + 1))
    world.multi_reason = "gazing into a crystal ball"
    world.nomovemsg = ""

    if not charged:
        # C 1317-1326: the Magic 8-Ball arm -- the unclear vision; a
        # cancelled ball (spe < 0) implodes when used
        events.append(MessageEvent("The vision is unclear."))
        if item.spe < 0:
            events += _crystal_ball_implode(world, hero, item)
        return events

    # C 1331-1332: makeknown(CRYSTAL_BALL) (the named skip) + one
    # charge spent
    consume_obj_charge(world, hero.id, item)
    # C 1334-1358: the look-for ladder.  C's def_char tables
    # (def_char_is_furniture / def_char_to_objclass /
    # def_char_to_monclass) are the front-end's (interface.h's
    # defchars): the port's caller resolves the character, so the
    # ladder's random arm is the default path and a class arm is the
    # caller's own detect call.  C 1348-1350's boulder / def_oc_syms
    # arm is the module's standing named skip (no user glyphs).
    # SKIP: detect.c 1342-1352 — needs defchars — the def_char look-up tables (interface.h's defchars; the port's front-end answers the character, the caller resolves it)
    i = _rnl(rng, len(LEVEL_DETECTS))
    # C 1354-1356: You_see("%s, %s.", what, level_distance(where)) --
    # the level_distance half is the named skip (no special level
    # exists yet); the port keeps C's word with a placeholder distance
    events.append(
        MessageEvent(f"You see {LEVEL_DETECTS[i]}, somewhere on the dungeon."),
    )
    # C 1357: ret = 0 -- the random arm never "detects", so C's
    # nervous tail (1360-1365: the 1-in-100 Wizard of Yendor sighting,
    # else "The vision is unclear.") never fires on THIS path.  It
    # fires when a detect class arm returns non-zero (nothing was
    # detected): the caller builds that arm from the detect functions
    # above and calls crystal_ball_vision with its ret.
    return events


def _crystal_ball_implode(world: World, hero: Monster, item: Item) -> List[Event]:
    """C: detect.c 1320-1326 (the ``implode:`` label) -- a cancelled
    ball (spe < 0) used anyway implodes and is gone (useup).  The goto
    from the Hallucination arm (1267) and the uncharged arm (1320)
    share it.  The port's rendering of C's
    ``pline("%s!", Tobjnam(obj, "implode"))`` is the capitalised
    doname (C's Tobjnam has no port counterpart -- the documented
    divergence)."""
    from .invent import useup
    from .objnam import doname

    name = doname(world, item)
    events: List[Event] = [MessageEvent(f"{name.capitalize()} implodes!")]
    useup(world, hero.id, item)
    return events


def _int_of(mon: Monster) -> int:
    """C: ACURR(A_INT) -- the hero's current intelligence (the
    core.rules.current_ability ring bonus included; the import is
    local -- rules imports nothing from detect, and a top-level cycle
    guard stays cheap)."""
    from .rules import current_ability

    return current_ability(mon, "int")


def _apply_confusion(world: World, hero: Monster, duration: int) -> List[Event]:
    from .rules import apply_confusion

    return apply_confusion(world, hero.id, duration)


def _apply_blind(world: World, hero: Monster, duration: int) -> List[Event]:
    from .rules import apply_blind

    return apply_blind(world, hero.id, duration)


def _apply_hallucination(world: World, hero: Monster, duration: int) -> List[Event]:
    from .rules import apply_hallucination

    return apply_hallucination(world, hero.id, duration)


def _apply_damage(
    world: World, target_id: str, amount: int, source: str
) -> List[Event]:
    """C's losehp(dam, source, KILLED_BY_AN): the port rides
    apply_damage (the PHYS damage type, the explosion precedent).
    Maybe_Half_Phys is the standing named skip (no life-tube halving)."""
    from .rules import apply_damage

    return apply_damage(world, target_id, amount, DamageType.MELEE, source)


def gold_detect(world: World, mon: Monster, sobj: Item) -> "tuple[List[Event], int]":
    """C: gold_detect (detect.c 334-475) -- the scroll of gold detection
    / the gold-detection spell's sweep: gold on the floor or carried by
    a monster (or inside a carried container -- o_in's chain), or in
    the hero's own pack.  Returns C's answer pair (events, C's int):
    detected (0) -- the scroll stays; the failure's events + 1
    (nothing detected: the "You feel materially poor." line through
    strange_feeling, the scroll used up there).

    C's outgoldmap arm (413-474: cls() + unconstrain_map + the
    per-object map_object(temp, 1) gold-location walk + browse_map +
    map_redisplay) is the named skip above -- the next display.docrt()
    paints the gold squares from the real floor items.  The steed /
    gold-golem arms (351-352, 361-362, 389-390, 394-400) landed in
    Wave 281: a steed-carried find sets ``steedgold`` and the sweep
    continues (a non-steed carrier still stops it), and the feeling
    ladder reads the hero's own gold-golem form (``mdata.pmidx``),
    then the pack, then the steed's financial situation.

    The rng is deliberately NOT drawn today -- but C's ``gold_detect``
    has TWO draws the port is missing, not one: the fake gold pile's
    ``rnd(10)`` (442) inside the skipped outgoldmap walk AND
    ``exercise(A_WIS, TRUE)`` at 469 (which rn2(19)s).  The 469 call
    site is unwired (see the module STUB list); until it lands, a
    SeqRng caller of this sweep sees no dice where C would see one."""
    coin = int(ObjClass.COIN)
    hero = world.hero
    # C: gk.known = stale = clear_stale_map(COIN_CLASS, blessed ? GOLD
    # : 0) -- the material half is a named skip (check_map_spot's
    # docstring); the stale sweep IS ported, because the next docrt() of
    # a visible square would otherwise re-display the removed gold.
    # C's `stale` only feeds the skipped outgoldmap / docrt arms, so
    # the sweep's answer is deliberately dropped here.
    clear_stale_map(world, coin)

    # C 347-369: gold carried by monsters (findgold on the pack, or a
    # container holding coin-class gold through o_in) -- a steed find
    # sets steedgold and the sweep CONTINUES (351-352, 361-362); a
    # non-steed find sets gk.known and jumps to outgoldmap (the port's
    # no-display equivalent: return 0 at once)
    from .types import you

    steed_id = you(hero).usteed
    steedgold = False
    for m in _live_monsters(world):
        if _monster_carries(world, m, coin) or (
            m.mdata is not None and m.mdata.pmidx == PM_GOLD_GOLEM
        ):
            if m.id == steed_id:
                steedgold = True
            else:
                return [], 0

    # C 372-382: gold objects on the floor (the hero's own square does
    # NOT stop the sweep -- C only jumps to outgoldmap, the port's
    # no-display equivalent: keep scanning)
    for it in _floor_items(world):
        if object_in_class(world, it, coin) is not None:
            return [], 0

    # C 384-406: nothing found on the floor or on a monster -- the
    # feeling ladder: the hero's own gold-golem form (389-390), the
    # hero's pack (391), the steed's financial situation (394-400),
    # else materially poor
    from .invent import hidden_gold, money_cnt

    if hero.mdata is not None and hero.mdata.pmidx == PM_GOLD_GOLEM:
        from .objnam import currency as _currency

        return (
            strange_feeling(
                world, mon, sobj, f"You feel like a million {_currency(2)}!"
            ),
            1,
        )
    if money_cnt(hero) or hidden_gold(world, hero, True):
        # C: "You feel worried about your future financial situation."
        return (
            strange_feeling(
                world,
                mon,
                sobj,
                "You feel worried about your future financial situation.",
            ),
            1,
        )
    if steedgold and steed_id is not None:
        # C 394-400: the steed's financial situation -- the article is
        # YOUR for a tame steed, THE otherwise; the port has no
        # given-name / Hallucination state, so x_monnam's article
        # stands and SUPPRESS_SADDLE is a display no-op
        from .hacklib_inflection import s_suffix

        steed = world.actors[steed_id]
        article = "your" if steed.mtame else "the"
        return (
            strange_feeling(
                world,
                mon,
                sobj,
                f"You feel interested in {s_suffix(f'{article} {steed.name}')} financial situation.",
            ),
            1,
        )
    # C: "You feel materially poor." (402) -- C returns 1 either way;
    # strange_feeling used the scroll up (the caller skips its useup)
    #
    # C 407-411 (the "only under me" arm) and 413-474 (outgoldmap) are
    # unreachable here: both arms need a gold find, and every gold find
    # returned [] above.  C's "You notice some gold between your feet."
    # line (410) belongs to the display half that lands with the
    # map-object overlay wave.
    return strange_feeling(world, mon, sobj, "You feel materially poor."), 1


def food_detect(world: World, mon: Monster, sobj: Item) -> "tuple[List[Event], int]":
    """C: food_detect (detect.c 478-594) -- the scroll of food detection's
    sweep: food on the floor or carried by a monster (or inside a carried
    container -- o_in's chain), or under the hero's own square.
    Returns C's answer pair (events, C's int): detected (0) -- the
    scroll stays; the failure's events + 1 (nothing detected: the line
    through strange_feeling where C prints one, the scroll used up
    there).

    C's confused / cursed reader does NOT detour here (unlike the gold
    scroll's trap_detect arm): C flips the search class to POTION_CLASS
    and the word to "something" in place (484-486).

    Named skips (the module docstring names the group):

    - the ct > 0 map-display arm's display half (550-554: cls() +
      unconstrain_map + the per-object map_object(temp, 1) location
      walk + browse_map + map_redisplay, 555-573 and 589-591) -- the
      next display.docrt() paints the food squares from the real floor
      items; the newsym(u.ux, u.uy) / TER_MON autodescribe tail
      (574-577) rides with it;
    - the steed arm (489-490: the stale steed coordinates); C's
      PARKEDMONSTER filter is the port's flat actor list's answer;
    - C's gk.known sighting bookkeeping (the scroll-discovery rows);
    - C's flags.beginner save/restore around the blessed twitch arm
      (530-534) -- pyhack has no beginner option (the
      beginner-option token's potion.c row carries the same skip).

    C's plural body-part phrases ("nose" / "nostrils" -- 519, 525) are
    plain literals; the port has no body_part table.

    The rng is deliberately NOT drawn: C's food_detect spends no dice,
    so a SeqRng caller sees none."""
    hero = world.hero
    confused = is_confused(mon) or (sobj is not None and sobj.cursed)
    oclass = int(ObjClass.POTION) if confused else int(ObjClass.FOOD)
    what = "something" if confused else "food"

    # C 488: stale = clear_stale_map(oclass, 0) -- the same sweep the
    # gold scroll runs; here `stale` feeds the message ladder, so the
    # answer is live (the map-overlay half of the docrt repaint is the
    # named skip).
    stale = clear_stale_map(world, oclass)
    # C 489-490: the steed's stale coordinates -- named skip (no steed)

    # C 492-498: the floor walk (C's fobj; the port's floor items)
    ct = 0
    ctu = 0
    for it in _floor_items(world):
        if object_in_class(world, it, oclass) is not None:
            if it.pos == hero.pos:
                ctu += 1
            else:
                ct += 1
    # C 499-510: the monster walk -- C's `(!ct || !ctu)` loop exit
    # stops as soon as one side has a hit; the port's `and` gate is the
    # same condition (the break after a monster's first match is C's
    # one-glyph-per-monster rule, kept)
    for m in _live_monsters(world):
        if ct and ctu:
            break
        for it in m.inventory:
            if object_in_class(world, it, oclass) is not None:
                if m.pos == hero.pos:
                    ctu += 1  # C: steed or an engulfer with inventory
                else:
                    ct += 1
                break

    if not ct and not ctu:
        # C 512-539: nothing detected
        if stale:
            # C: docrt() -- the next display.docrt() repaints (named
            # skip); C's "sense a lack of %s nearby." is the live line
            events: List[Event] = [MessageEvent(f"You sense a lack of {what} nearby.")]
            if sobj is not None and sobj.blessed:
                # C 518-520: the first blessed reading tingles the nose
                if not you(mon).uedibility:
                    events.append(MessageEvent("Your nose starts to tingle."))
                you(mon).uedibility = 1
            return events, 1  # C: return !stale
        if sobj is not None:
            # C 522-537: the twitch ladder; the blessed + not-yet-tingled
            # arm's flags.beginner save/restore is the named skip above
            tingle = sobj.blessed and not you(mon).uedibility
            buf = (
                "Your nose twitches then starts to tingle."
                if tingle
                else "Your nose twitches."
            )
            events = strange_feeling(world, mon, sobj, buf)
            if tingle:
                you(mon).uedibility = 1
            return events, 1
        return [], 1  # C: return !stale -- the spell caller (no sobj) reads C's 1

    if not ct:
        # C 540-547: everything is under the hero's own square
        events = [
            MessageEvent(
                f"You {'smell' if sobj is not None else 'sense'} {what} nearby."
            )
        ]
        if sobj is not None and sobj.blessed:
            if not you(mon).uedibility:
                events.append(MessageEvent("Your nose starts to tingle."))
            you(mon).uedibility = 1
        return events, 0

    # C 548-592: food somewhere on the level -- C's outgoldmap-shaped
    # display arm; the port's equivalent is the line + C's 0 (the map
    # overlay is the named skip: docrt repaints)
    events = []
    if sobj is not None:
        # (the `detector`-NULL spell caller's "You sense %s." arm has
        # no scroll caller yet -- C's crystal ball / spell paths)
        if sobj.blessed:
            events.append(
                MessageEvent(
                    f"Your nose {'continues' if you(mon).uedibility else 'starts'} "
                    f"to tingle and you smell {what}."
                )
            )
            you(mon).uedibility = 1
        else:
            events.append(MessageEvent(f"Your nose tingles and you smell {what}."))
    else:
        events.append(MessageEvent(f"You sense {what}."))
    # C 587: exercise(A_WIS, TRUE) -- named skip (the CALL SITE is
    # unwired; core.attrib.exercise landed in Wave 205)
    return events, 0


def observe_recursively(world: World, item: Item) -> List[DiscoveryEvent]:
    """C: observe_recursively (detect.c 248-258) -- observe_object on
    `item` AND on everything inside its containers, recursively (the
    do_dknown observation half's walk: C's Has_contents / cobj chain
    is the port's Item.contents id chain, the same reach o_in reads).

    The observation itself is the DiscoveryEvent intent (mark_encountered
    ONLY -- C's observe_object does NOT makeknown the type, o_init.c
    449: discover_object(oindx, FALSE, TRUE, FALSE)), applied through
    rules.apply_discovery -- the house choke point for every identity
    write, called directly here (the flush is DRAW-FREE and returns no
    events, so the sweep's draw-free shape stays intact; no rng
    parameter is needed).

    NAMED SKIP: C's Hallucination guard (o_init.c 447: observe_object
    skips the write while the reader hallucinates) -- apply_discovery
    takes no actor, and the guard's observable (the dknown write
    itself) is the port's identity bookkeeping, not a pline; the wave
    that threads a reader's hallucination state through discoveries
    picks it up.

    The caller (object_detect) applies the intents BEFORE its ladder
    lines, so no DiscoveryEvent ever escapes unapplied."""
    from .rules import apply_discovery

    events = [DiscoveryEvent(otyp=item.otyp, item_id=item.id, mark_encountered=True)]
    for child_id in item.contents:
        child = world.items.get(child_id)
        if child is not None:
            events += observe_recursively(world, child)
    for e in events:
        apply_discovery(world, e)
    return []


def _do_dknown(detector: Item, oclass: int) -> bool:
    """C: do_dknown (detect.c 609-611) -- a BLESSED potion or spell
    book detector observes everything it sweeps.  The port's live
    detector is the potion of seeing (the crystal ball is not a
    carried item); C's SPBOOK_CLASS detector is a named skip -- the
    port has no spellbooks.  The class check is C's o_in shape, but
    only the potion / book rows can ever match the port's two
    detector shapes (the class-0 potion read matches any class)."""
    return (
        detector.blessed
        and detector.oclass in (int(ObjClass.POTION), int(ObjClass.SPBOOK))
        # C's class-0 read matches every class (o_in's shape)
        and (oclass == 0 or detector.oclass == oclass)
    )


def object_detect(
    world: World,
    mon: Monster,
    detector: Optional[Item] = None,
    oclass: int = 0,
) -> "tuple[List[Event], int]":
    """C: object_detect (detect.c 602-789) -- the class-0 detection
    core of the potion of seeing (potion.c 957), the crystal ball
    (detect.c 1345 / 1350) and the magic-mapping unlock of HANDOFF §5
    step 1; Wave 125 gave it C's two detector arguments (`detector`,
    C's otmp, and `class`), so the do_dknown / observe_recursively
    observation half (639-641 / 650-651 / 661-662 / 675-676) and the
    detector-gated ``strange_feeling`` line (688-690) are LIVE.  The
    scroll's own seffect (read.c 2102-2154) landed in Wave 126 -- its
    ladder is C's do_mapping (core.detect, below), NOT this function;
    object_detect's OWN display half (696-775) stays the named skip
    below.  Returns C's answer pair (events, C's int): detected (0) /
    nothing detected (1).

    C's ladder, arm by arm:

    - the stale sweep (686): ``clear_stale_map(ALL_CLASSES, 0)`` --
      the port's ALL_CLASSES arm wipes every stale object glyph;
    - the ct / ctu tally (643-652 floor + 654-663 buriedobjlist +
      668-684 monsters): every floor item (the hero's square counts
      ctu), every monster-carried item (ct); the cursed / mimic /
      gold-carrier monster arms (678-683) are named skips (no mimic
      state; the findgold arm needs the display half to mean anything
      and the display walk's gold pile is skipped there too);
    - the ladder (686-694), C's exact shape -- the sweep runs INSIDE
      the gate (`!clear_stale_map(...) && !ct` short-circuits), so:
      no stale and no ct and no ctu -> C's 1 with NO line (C calls
      ``strange_feeling`` ONLY ``if (detector)``, 688-690, and the
      detector is NULL here -- a test pins the silence); no stale,
      no ct, ctu -> "You sense objects nearby." (692), C's 0;
      stale OR ct -> fall through to the detection line (780):
      "You detect the presence / absence of objects." per ct, C's 0
      -- note the STALE + empty case falls through too (the sweep
      changed the map, so C shows it and says "absence" -- the port
      keeps that);
    - the display half (cls / unconstrain_map / the buried + floor +
      monster map_object walks 696-775 / browse_map / map_redisplay)
      is the named skip -- the port has no detection overlay; the
      next display.docrt() paints the real floor contents, and the
      stale sweep above already wiped the memory of what is gone.

    Named skips (the module docstring names the group): the boulder /
    def_oc_syms symbol half (622-637: no user-defined glyphs, so the
    "and/or large stones" suffix never fires -- and with it C's class
    parameter has no live non-zero caller), the steed arm (665-666),
    the cursed mimic / findgold monster arms (678-683) and the whole
    display half (696-775, 776-779: the newsym / TER_MON tail rides
    with it).  The observation half's buriedobjlist walk (661-662)
    rides with the port's no-buried-object skip.  C's strange_feeling
    ``trycall`` / flags.beginner arms stay the module's standing
    named skips (the detector's dknown / trycall bookkeeping has no
    port state -- the detector arms are dormant for every caller that
    passes one, the potion of seeing).

    C's illegal-class `impossible()` guard (617-620) has no port
    counterpart -- the callers pass a class constant.

    `stuff` (632-637) is "objects" on this path (class 0); C's
    Hallucination override ("something") IS ported.  There is NO rng
    parameter: C's all-class object_detect spends no dice on this
    path (the `rnd(10)` gold-pile draw at 770 is inside the skipped
    display half), so an empty SeqRng caller is the tripwire and the
    confused / cursed scroll's confusion dice land in core.scrolls."""
    hero = world.hero
    # C 632-637: the word -- class 0 is "objects"; the Hallucination
    # override reads "something".  (The boulder suffix, 636-637, is
    # the named skip: boulder stays 0 with no user glyphs -- and with
    # it every live caller's class is 0, so def_oc_syms[class].name
    # has no live row either.)
    stuff = "something" if is_hallucinating(mon) else "objects"
    # C 609-611: the observation half's gate -- a blessed potion /
    # book detector observes everything the sweeps touch (Wave 125).
    do_dknown = detector is not None and _do_dknown(detector, oclass)
    # C 639-641: the hero's own pack -- observed BEFORE the ladder
    # lines (C's pline calls sit after the sweeps).  The intents are
    # FLUSHED here, before the first MessageEvent (the house
    # generator discipline: an unapplied DiscoveryEvent is a bug).
    events: List[Event] = []
    if do_dknown:
        for it in hero.inventory:
            events += observe_recursively(world, it)
    # (the stale sweep's answer stays LIVE -- C's own gate reads it)
    # C 686: the all-class stale sweep -- the answer is LIVE (C's own
    # gate reads it); C 643-652: the floor walk (the port has no
    # buried-object state -- the 654-663 buriedobjlist walk, including
    # its do_dknown observation at 661-662, is part of that named skip)
    stale = clear_stale_map(world)
    ct = 0
    ctu = 0
    for it in _floor_items(world):
        # C 644: the class filter -- live callers all pass class 0
        # (the boulder half is the named skip, so no class narrows here
        # yet); C 650-651: observe every swept item, matching class or not
        if oclass == 0 or it.oclass == oclass or object_in_class(world, it, oclass):
            if it.pos == hero.pos:
                ctu += 1
            else:
                ct += 1
        if do_dknown:
            events += observe_recursively(world, it)
    # C 668-684: the monster walk -- C's inner loop counts EVERY
    # carried item (class 0 matches all, no break; the 682 break is
    # the cursed / findgold arms' own exit).  C's DEADMONSTER /
    # PARKEDMONSTER filter is the port's flat actor list's answer;
    # the cursed M_AP_OBJECT / findgold arms are the named skips.
    for m in _live_monsters(world):
        for it in m.inventory:
            # C 672-674: the class arm -- `(!class && !boulder) ||
            # o_in(obj, class)`; with class 0 (every live caller) this
            # counts EVERY carried item, the old len() tally verbatim
            if oclass == 0 or object_in_class(world, it, oclass) is not None:
                ct += 1
            # C 675-676: observe every carried item, matching class or
            # not (observe_recursively descends the contents chain)
            if do_dknown:
                events += observe_recursively(world, it)

    if not stale and not ct:
        # C 686-694: nothing on the map changed and nothing is out
        # there
        if not ctu:
            # C 687-691: nothing detected.  C's strange_feeling line is
            # gated on `if (detector)` (688-690) -- the NULL-detector
            # path prints NOTHING (the silence is the pin), and a
            # detector-carrying caller gets "You feel a lack of
            # something." THROUGH strange_feeling (which USES the
            # detector up there, potion.c 1461-1476).
            if detector is not None:
                events += strange_feeling(
                    world, mon, detector, "You feel a lack of something."
                )
            return events, 1
        # C 692-693: everything is under the hero's own square
        events.append(MessageEvent(f"You sense {stuff} nearby."))
        return events, 0
    # C 696-775: the display half -- the named skip (docrt repaints).
    # C 776-779: the newsym(u.ux, u.uy) / TER_MON tail -- rides with it.
    # C 780-783: the detection line (the stale-but-empty case falls
    # through here too -- C shows the swept map and says "absence")
    events.append(
        MessageEvent(f"You detect the {'presence' if ct else 'absence'} of {stuff}.")
    )
    return events, 0


def crystal_ball_vision(events: List[Event], ret: int, rng) -> List[Event]:
    """C: detect.c 1360-1365 -- use_crystal_ball's nervous tail, its
    own helper (the port splits use_crystal_ball's ladder from the
    tail because the class arms are the CALLER's -- the defchars
    ladder is interface.h's; see use_crystal_ball's docstring).

    ``ret`` is the detect call's answer, C's own convention: NON-ZERO
    means the detector found nothing (monster_detect's ``return 1``
    at 821, object_detect's at 690, trap_detect's at 1083); zero means
    something was detected.  C's tail therefore fires on the
    NON-ZERO answer: the 1-in-100 Wizard of Yendor sighting roll
    (C's ``!rn2(100)``), else "The vision is unclear.".  A detected
    vision (ret == 0) prints nothing (and spends no draw)."""
    if ret:
        if _rnl(rng, 100) == 0:
            events.append(
                MessageEvent("You see the Wizard of Yendor gazing out at you.")
            )
        else:
            events.append(MessageEvent("The vision is unclear."))
    return events
