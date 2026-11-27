"""Detection: the search command (C: src/detect.c).

`#search` is how the hero finds the level generator's hidden work: a
**secret door** punched into a room wall (`mklev.dosdoor` writes SDOOR),
a **secret corridor** where a corridor "ends suddenly" (`dig_corridor`
leaves an SCORR behind), and a trap nobody has stepped on yet.  Without
it a generated level can be sealed -- a room whose only door came out
secret, or a corridor that stops in the rock -- which is why the mklev
generator needed this command before it was playable for more than one
level.

C provenance:

  src/detect.c  dosearch()            the '#search' command ('s')
  src/detect.c  dosearch0()           the work: the 3x3 ring walk
  src/detect.c  find_trap()           "You find a pit."
  src/detect.c  cvt_sdoor_to_door()   in core.mklev, next to dosdoor()
                                      (where the shop door fix-up wants it)
  src/detect.c  mfind0()              the hidden-monster half -- STUB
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

C's ``aflag`` ("intrinsic autosearch vs explicit searching") has no
port.  It gates exactly two branches -- ``mfind0()`` and the
``unmap_invisible()`` cleanup -- and both are STUBs here, so a
parameter that provably cannot change an answer would only lie to the
reader.  It comes back with `mfind0`, in the wave that has a hidden
monster to find (PLAN-SEARCH.md D1).

STUBs (announced here, never silently skipped):

  - ``mfind0()``, the monster half of the else branch.  pyhack has no
    ``mundetected`` (a hiding / hiding-under / eel monster), no mimic
    state (``M_AP_TYPE``) and no invisibility in
    ``core.display.mon_visible``, so there is nothing a search could
    uncover; the C call order is kept in a comment where it would go.
  - ``u.uswallow`` -- nothing swallows the hero yet, so C's
    "What are you looking for?  The exit?" branch has no state to read.
  - ``Blind`` / ``visible_region_at`` -> ``feel_location``: pyhack keeps
    no separate felt-vs-seen map.  ``Tile.glyph`` is repainted from the
    terrain by the next ``display.docrt()`` (the console and the web
    port both call it once per frame), and a wall next to the hero is
    in the hero's view, so a found door shows up on the next frame
    without a feel_* half.
  - ``exercise(A_WIS, TRUE)`` on every find -- the port has no
    attribute-exercise system (PLAN-EXPERIENCE.md).
  - ``nomul(0)`` -- the port has no multi-turn action counter to zero.
  - ``cmd_safety_prevention()`` in dosearch (C's ``safe_wait`` option,
    "You already found a monster." when a monster is next to you and
    you are repeating the command).  pyhack has no options, and its
    ``step()`` already refuses to act while the hero is asleep or
    fainted, which is the part of that guard that matters here.
  - ``autosearch`` (C: dosearch0(1), the intrinsic that searches as the
    hero walks).  See the ``aflag`` note above: the flag gates only the
    two monster branches, both STUBs, so there is nothing to switch on
    yet.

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
from .objects import ObjType, W_TOOL
from .traps import trapname
from .types import Pos, TerrainType, Trap, World
from .vision import recalc_block_point, unblock_point

__all__ = ["dosearch", "dosearch0", "find_trap"]

# C: dosearch0's ring is hard-coded as ux-1..ux+1; the radius is here
# for the record (and for the autosearch wave, if it ever widens).
SEARCH_RADIUS = 1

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


def dosearch0(world: World, rng) -> List[Event]:
    """C: detect.c#dosearch0 -- the search itself, over the 3x3 ring.

    C's ``aflag`` (autosearch vs explicit searching) is not a parameter
    here: it gates only ``mfind0()`` and ``unmap_invisible()``, and both
    are STUBs (see the module docstring).  Everything the port does --
    the SDOOR / SCORR conversions and the trap find -- is the same in
    both of C's modes.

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
                # C: `if ((mtmp = m_at(x, y)) != 0 && !aflag) mfind0(...)`
                # -- STUB, see the module docstring (no hidden monsters),
                # and with it C's `unmap_invisible()` cleanup just below.
                trap = _trap_at(world, pos)
                if trap is not None and not trap.seen and not _rnl(rng, TRAP_CHANCE):
                    # C: the STATUE_TRAP branch (activate_statue_trap)
                    # needs statue traps, which nothing generates yet.
                    events += find_trap(world, trap)
    return events


def dosearch(world: World, rng) -> List[Event]:
    """C: detect.c#dosearch -- the '#search' command, bound to 's'.

    An explicit search: ``dosearch0()``.  It costs a turn (C:
    ECMD_TIME), which is the whole risk of standing still in a corridor
    and feeling along the wall.
    """
    return dosearch0(world, rng)
