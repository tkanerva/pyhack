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
  - ``exercise(A_WIS, TRUE)`` on every find -- the port has no
    attribute-exercise system (PLAN-EXPERIENCE.md).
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
from .hacklib import an, is_blind
from .mklev import cvt_sdoor_to_door
from .mondata import hides_under, is_hider
from .monst import monname
from .objects import ObjType, W_TOOL
from .props import has_property
from .traps import trapname
from .objects_defs import Prop
from .types import Monster, Pos, TerrainType, Trap, World
from .vision import do_clear_area, recalc_block_point, unblock_point

__all__ = [
    "autosearch",
    "dosearch",
    "dosearch0",
    "find_trap",
    "findit",
    "mfind0",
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
        # C: exercise(A_WIS, TRUE) -- named skip (no attribute exercise)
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
