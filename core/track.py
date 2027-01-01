"""track.py -- C's src/track.c: the HERO's footprint track (the
tracking wave, PLAN-TRACK.md).

C's `utrack[]` / `utcnt` / `utpnt` globals (track.c 9-37) become
`World.utrack` (newest LAST) + `World.utpnt` -- the World owns its
state (the architecture's rule); `initrack` (track.c 14-19) is the
World's allocation default.
The save / restore pair (save_track / rest_track, track.c 74-105)
closed by deletion in PLAN-SAVE-RESTORE phase D: the pickle is the
serialiser (core/save.py: SaveGame / save_game / restore_game).

`settrack()` (track.c 24-37) stamps the hero's square once per round
(C's caller: the moveloop's round block, allmain.c 243 -- the port's
step() runs it after the monster phase, the post-action square).  C's
ring-of-stealth gate (26-28: `uleft/uright->otyp == RIN_STEALTH`)
reads the hero's worn rings here through `which_armor` (the port's
`uleft` / `uright` idiom, hunger.py's precedent) -- the stealth ring
is unported, so the gate is stock-true today and stays live.  C's
`utpnt++` PAST UTSZ leaves one entry at index UTSZ outside the array
(never written, never read); the port caps the list at UTSZ entries
and keeps C's counter (it records that a stamp was refused past the
cap -- no reader today).

`gettrack(x, y)` (39-58): the walk from NEWEST to oldest over the
stored entries (`cnt = utcnt; for (tc = &utrack[utpnt]; cnt--;)` --
with `utpnt == 0` C reads index UTSZ, the unwritten slot; the port's
newest-first walk over the stored slice is the C-faithful reading).
The answer shape (54-55): C's `if (ndist <= 1) return (ndist ? tc :
0)` -- an ADJACENT track square (distance exactly 1, the king-move
metric: the hero is right there) is THE answer; a track square ON
(x, y) (distance 0 -- the caller's own square) answers NULL and the
walk STOPS; a FAR one keeps the walk going; no track at all answers
None.  Draw-free.

`hastrack(x, y)` (61-72): the plain membership test.  Draw-free.

The per-monster `mtrack` memory (mon_track_add / mon_track_clear,
monmove.c 76-92) lives in core.monmove (its readers are there); the
migration readers of the slots (dog.c 453-459 / 915-927) stay
unported (no migrating monsters, the catchup wave's note)."""

from __future__ import annotations

from typing import Optional

from .hacklib import distmin
from .objects_enum import O
from .types import Pos, World
from .worn import W_RINGL, W_RINGR, which_armor

# C: track.c 9's UTSZ -- the track buffer size.
UTSZ = 100


def settrack(world: World) -> None:
    """C: settrack (track.c 24-37) -- stamp the hero's square onto the
    track once per round.

    The ring-of-stealth gate (C's `uleft` / `uright` walk) reads the
    hero's worn rings through `which_armor` (the port's `uleft` /
    `uright` idiom, hunger.py's precedent).  DRAW-FREE."""
    hero = world.hero
    for slot in (W_RINGL, W_RINGR):
        ring = which_armor(world, hero, slot)
        if ring is not None and ring.otyp == int(O.RIN_STEALTH):
            # C 26-28: a stealth ring suppresses the stamp entirely
            return
    if len(world.utrack) < UTSZ:
        world.utrack.append(hero.pos)
    world.utpnt += 1
    if len(world.utrack) > UTSZ:
        del world.utrack[0]


def gettrack(world: World, x: int, y: int) -> Optional[Pos]:
    """C: gettrack (track.c 41-58) -- a hero-track coordinate next to
    (x, y), newest first; None when no such track.

    C's answer shape (54-55): `ndist <= 1` returns `ndist ? tc : 0`
    -- an ADJACENT track square (distance exactly 1, the king-move
    metric: the hero is right there) is THE answer; a track square ON
    (x, y) (distance 0 -- the caller's own square) answers None and
    the walk STOPS; a FAR one keeps the walk going.  DRAW-FREE."""
    # C's loop visits the slots (utpnt - 1 - i) mod UTSZ: the first
    # visited slot is (utpnt - 1) mod UTSZ -- the NEWEST entry both
    # before and after the buffer wraps -- so the port's newest-LAST
    # list walked in reverse is C's exact visit order (the list holds
    # exactly C's `utcnt` stored entries).
    for tc in reversed(world.utrack):
        ndist = distmin((x, y), tc)
        if ndist <= 1:
            # C 55: `return (ndist ? tc : 0)` -- adjacent is the hit,
            # on-square is the null answer
            return tc if ndist else None
        # a farther track keeps the walk going (C's loop continues)
    return None


def hastrack(world: World, x: int, y: int) -> bool:
    """C: hastrack (track.c 62-72) -- does (x, y) carry a hero track?
    C's scan runs over the FIRST `utcnt` slots (the buffer's low end);
    the port's list holds exactly the stored entries.  DRAW-FREE.

    No live C caller today (the search system's reader, unported) --
    the port lands it whole with the module, stock and pinned."""
    return (x, y) in world.utrack


__all__ = ["UTSZ", "settrack", "gettrack", "hastrack"]
