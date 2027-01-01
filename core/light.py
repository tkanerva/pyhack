"""Light sources: the port of src/light.c.

PLAN-LIGHT phase 0 (the ledger truth, comments only): this module is
the home for src/light.c (29 functions, 985 lines, per
nethack_index/symbols/light.json).  The symbol index entry for the
file currently points at core/vision.py with state `none` -- the
file has no home yet.  The functions themselves land in phases
A through H (see PLAN-LIGHT.md): the list (A), do_light_sources
(B1), the IN_SIGHT switch-over (B2), the object side (C), the transient
light (D), the burning lifecycle wiring (E), the artifact light
(F), the wizard / sanity half (H); the save half (G) needs no code
at all (below).  Phase 0 was a docstring only: no imports, no code.

**Phase A LANDED:** the light-source list itself --
`World.light_sources` (C's `light_base`, decl.h 542) plus
`new_light_source` / `new_light_core` (light.c 61-65 / 68-94),
`del_light_source` / `delete_ls` (98-138 / 141-165) and
`any_light_source` (718-722).  The list is prepended (C inserts at
the head of `light_base`), each entry is stamped with
`lev = world.lev` (the `Item.lev` / `Monster.lev` convention, so the
list survives a level change and back), and `type` is C's
`enum ls_sources` (`LS_NONE` / `LS_OBJECT` / `LS_MONSTER`,
vision.h 15-20) -- what the light is attached to, not the kind of
lamp (candle / lantern / magic lamp is the object's own class; the
transient flash is `LS_OBJECT` with a null id).  C's `impossible()`
arms have no port equivalent (see core/mondata.py / core/topten.py):
the illegal-range guard returns `None` and adds nothing, and a
not-found delete is a documented no-op.  The vision half is still
phase B2: `vision_recalc()` does not call `do_light_sources`
yet and still treats every `COULD_SEE` cell as lit (phase B1
landed `do_light_sources` itself -- see the next paragraph).

**Phase B1 LANDED:** `do_light_sources` (light.c 168-250) -- the
TEMP_LIT sweep over `World.light_sources` into the vision rows.
Each entry re-resolves its square (LS_OBJECT via
`core/revive.py`'s `get_obj_location`, LS_MONSTER via
`get_mon_location`; a range-0 camera flash keeps the caller-set
square), the at-hero duplicate rule drops a source whose range
does not exceed the largest already seen at the hero square, and
the marking loop walks the `circle_ptr` circle clamped to the
map's real bounds, marking `TEMP_LIT` where `COULD_SEE` already
holds at the hero square and where `clear_path` reaches
elsewhere.  One port rule, stated in the function docstring:
entries whose `lev != world.lev` are skipped, because the port's
list is flat while C's `light_base` is per-level by construction.
`vision_recalc` does not call it yet and `IN_SIGHT` is still
every `COULD_SEE` cell -- the switch-over is phase B2.

The room-lighting half is landed -- `Tile.lit` (types.py 943) and
`Tile.waslit` (types.py 962) -- and the dynamic half's list now
exists: `Item.lamplit` (types.py 1434) and `Item.timed`
(types.py 1479) are backed by `World.light_sources`, but
`do_light_sources` (phase B1) now turns the entries into
`TEMP_LIT` bits, but `vision_recalc` does not call it yet -- the
switch-over to `COULD_SEE && (lit || TEMP_LIT)` is phase B2.  The standing `light` token already carries 4
rows (apply.py x3, objnam.py x1).

The save / restore pair (save_light_sources 420-471,
restore_light_sources 478-493) gets NO SKIP row and is never
ported one by one: the pickle IS the serialiser (core/save.py:
SaveGame / save_game / restore_game, PLAN-SAVE-RESTORE landed), so
the pair closes by deletion, as the save_* / rest_* family does
everywhere.  A row's reason must be true today, and there is
nothing left for a row to wait for.

SKIP rows (span verified against nethack_index/symbols/light.json):

SKIP: light.c 256-324 — needs light — showing a transient flash (phase D)
SKIP: light.c 329-357 — needs light — transient-light cleanup (phase D)
SKIP: light.c 360-370 — needs light — discarding pending flashes (phase D)
SKIP: light.c 375-395 — needs light — finding a monster by id for transient light (phase D)
SKIP: light.c 397-417 — needs light — locating a monster for transient light (phase D)
SKIP: light.c 500-511 — needs light — light-source statistics (phase H)
SKIP: light.c 516-563 — needs light — relinking light sources after a level change (phase H; a no-op in Python)
SKIP: light.c 570-603 — needs light — the save-side light-source writer (phase H)
SKIP: light.c 605-630 — needs light — the light-source sanity check (phase H)
SKIP: light.c 633-702 — needs light — writing one light source (phase H)
SKIP: light.c 705-715 — needs light — moving a light source with its object (phase C)
SKIP: light.c 728-759 — needs light — snuffing a light source at a square (phase C)
SKIP: light.c 762-767 — needs light — the sheds-light predicate (phase C)
SKIP: light.c 770-775 — needs light — the burning predicate (phase C)
SKIP: light.c 778-803 — needs light — splitting a light source with its object (phase C)
SKIP: light.c 807-822 — needs light — merging light sources on object merge (phase C)
SKIP: light.c 825-838 — needs light — adjusting a light source's radius (phase C)
SKIP: light.c 842-877 — needs light — the candle radius ladder, 7-candle cap (phase C)
SKIP: light.c 880-911 — needs light — the artifact light radius from the artifact table (phase F; waits on PLAN-ARTIFACTS)
SKIP: light.c 915-931 — needs light — the artifact light description (phase F; waits on PLAN-ARTIFACTS)
SKIP: light.c 934-975 — needs light — the wizard light-source command (phase H)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import List, Optional

from .revive import get_mon_location, get_obj_location
from .types import World
from .vision import COULD_SEE, MAX_RADIUS, TEMP_LIT, circle_ptr, clear_path


class LsSource(IntEnum):
    """C: enum ls_sources (include/vision.h 15-20).

    What a light source is attached to -- an object or a monster --
    NOT the kind of lamp: the candle / lantern / oil lamp / magic
    lamp distinction is the object's own class, and the transient
    camera flash is LS_OBJECT with a null id.  Every
    new_light_source / del_light_source call site in NetHack/src
    uses LS_OBJECT or LS_MONSTER.
    """

    LS_NONE = 0
    LS_OBJECT = 1
    LS_MONSTER = 2


LS_NONE = LsSource.LS_NONE
LS_OBJECT = LsSource.LS_OBJECT
LS_MONSTER = LsSource.LS_MONSTER

# C: light.c 41-43 (the light_source flags bits).
LSF_SHOW = 0x1  # display the light source
LSF_NEEDS_FIXUP = 0x2  # need oid fixup
LSF_IS_PROBLEMATIC = 0x4  # impossible situation encountered


@dataclass
class LightSource:
    """C: struct light_source (include/hack.h 614-621).

    `id` is the object id (LS_OBJECT) or the monster id
    (LS_MONSTER); None for the range-0 camera flash.  `lev` is the
    port's per-level bookkeeping (the Item.lev / Monster.lev
    convention): the list itself is not swapped on a level change,
    so each entry keeps the level it was created on.
    """

    x: int
    y: int
    range: int
    type: LsSource
    id: Optional[str] = None
    flags: int = 0
    lev: int = 1


def new_light_source(
    world: World, x: int, y: int, range: int, type: LsSource, id: Optional[str]
) -> None:
    """C: new_light_source (light.c 61-65) -- the factory entry.

    A thin wrapper over new_light_core: the caller does not need to
    know anything about LightSource, and the return value is
    discarded (C's `(void) new_light_core(...)`).
    """
    new_light_core(world, x, y, range, type, id)


def new_light_core(
    world: World, x: int, y: int, range: int, type: LsSource, id: Optional[str]
) -> Optional[LightSource]:
    """C: new_light_core (light.c 68-94) -- the light-source constructor.

    The illegal-range guard is C's: a range above MAX_RADIUS (15,
    vision.h 59) or below 0 is refused, and range 0 is legal only
    for the camera flash (LS_OBJECT with a null id).  C calls
    impossible() and returns NULL there; the port has no
    impossible() (see core/mondata.py / core/topten.py), so this
    returns None and adds nothing.  On success the entry is
    prepended to world.light_sources (C: `ls->next = gl.light_base;
    gl.light_base = ls`) and stamped with lev = world.lev.
    """
    if (
        range > MAX_RADIUS
        or range < 0
        or (range == 0 and (type != LsSource.LS_OBJECT or id is not None))
    ):
        return None
    ls = LightSource(x=x, y=y, range=range, type=type, id=id, flags=0, lev=world.lev)
    world.light_sources.insert(0, ls)
    return ls


def del_light_source(world: World, type: LsSource, id: Optional[str]) -> None:
    """C: del_light_source (light.c 98-138) -- delete by type and id.

    Scans world.light_sources for the FIRST entry with matching
    type and id and deletes it (C assumes at most one light source
    is attached to an object at a time).  C's id resolution via
    the LSF_NEEDS_FIXUP fixup lookup is the level-change relink
    half (phase H); the port compares type and id directly.  A
    missing entry is C's impossible("not found") -- the port has
    no impossible(), so it is a documented no-op.
    """
    for ls in world.light_sources:
        if ls.type == type and ls.id == id:
            delete_ls(world, ls)
            return


def delete_ls(world: World, ls: LightSource) -> None:
    """C: delete_ls (light.c 141-165) -- remove one node from the list.

    Removes the entry by identity (C compares `curr == ls`).  A
    missing entry is C's impossible("delete_ls not found") -- the
    port has no impossible(), so it is a documented no-op.  C also
    sets gv.vision_full_recalc; the port has no such flag yet
    (phase B's vision switch-over owns it).
    """
    for index, entry in enumerate(world.light_sources):
        if entry is ls:
            del world.light_sources[index]
            return


def any_light_source(world: World) -> bool:
    """C: any_light_source (light.c 718-722) -- gl.light_base != 0."""
    return bool(world.light_sources)


def do_light_sources(world: World, cs_rows: List[List[int]]) -> None:
    """C: do_light_sources (light.c 168-250) -- the TEMP_LIT sweep.

    Walks world.light_sources and ORs TEMP_LIT into the vision rows
    (cs_rows: the HeroVision.could_see shape, indexed [row][col]).
    The mapping is divergence-free except for the one port rule
    below.  C takes seenV **cs_rows as its only argument and reads
    gl.light_base, u.ux / u.uy, ROWNO / COLNO and circle_ptr() /
    clear_path() from the file scope; the port passes the world and
    the rows explicitly, uses world.map.width / world.map.height
    for the map bounds (ROWNO / COLNO are off-level in C -- column
    0 is real here, so the clamp is 0, not C's 1), and reads the
    hero's square from world.hero.pos.

    Per source: clear LSF_SHOW, then re-resolve the square -- C
    "need[s] to recalculate for every vision recalc".  LS_OBJECT:
    a range-0 camera flash (LS_OBJECT with a null id) keeps the
    caller-set ls.x / ls.y, otherwise get_obj_location(world, the
    object, 0) answers (ok, x, y) and sets ls.x / ls.y; LS_MONSTER:
    get_mon_location(world, the monster, 0) likewise.  A missing
    object / monster id, or a location lookup answering not-found,
    leaves the entry unshown (C's `ls->flags |= LSF_SHOW` never
    fires; the stale ls.x / ls.y are never written).  The port
    resolves an entry's id through world.items (LS_OBJECT) /
    world.actors (LS_MONSTER) -- the id-keyed maps, as other
    modules resolve ids -- instead of C's struct obj * /
    struct monst * pointer.

    The at-hero duplicate rule (light.c 196-203): a source whose
    current square is the hero's loses LSF_SHOW when a source at
    the hero square with range >= its own has already been seen
    (at_hero_range is the largest such range so far), and a
    larger range raises at_hero_range.  The marking loop then
    walks circle_ptr(ls.range)'s per-row offsets, clamped to the
    map's bounds.  At the hero's square it marks TEMP_LIT only
    where the row already has COULD_SEE -- the vision system's
    own answer, which C trusts over clear_path() here; elsewhere
    it marks the source's own square or any square clear_path()
    reaches from it.  It writes TEMP_LIT only: no IN_SIGHT is
    set (the vision switch-over is phase B2).

    **Level filter (a port rule).**  C's light_base is per-level
    by construction (svl.level state); the port's
    World.light_sources is a flat list carrying `lev`, so entries
    whose lev != world.lev are skipped.  A lamp left lit on level
    1 would otherwise keep lighting level 2.

    The loop iterates over list(world.light_sources) -- a copy --
    so nothing the loop does can trip over a mutation of the
    list.  circle_ptr() only accepts 1..MAX_RADIUS, so the range-0
    camera flash is given the single offset 0 directly -- which
    is what C's circle_ptr(0) yields (CIRCLE_DATA[0] == 0): its
    marking loop then visits exactly the flash's own square and
    marks it through the same two arms.
    """
    at_hero_range = 0
    hx, hy = world.hero.pos
    m = world.map
    for ls in list(world.light_sources):
        # Level filter (see the docstring): C's light_base is
        # per-level; the port's flat list needs the check.
        if ls.lev != world.lev:
            continue
        ls.flags &= ~LSF_SHOW
        if ls.type == LsSource.LS_OBJECT:
            if ls.range == 0:
                # Camera flash; the caller has set ls.x / ls.y.
                ls.flags |= LSF_SHOW
            elif ls.id is not None:
                obj = world.items.get(ls.id)
                if obj is not None:
                    ok, x, y = get_obj_location(world, obj, 0)
                    if ok:
                        ls.x, ls.y = x, y
                        ls.flags |= LSF_SHOW
        elif ls.type == LsSource.LS_MONSTER:
            if ls.id is not None:
                mon = world.actors.get(ls.id)
                if mon is not None:
                    ok, x, y = get_mon_location(world, mon, 0)
                    if ok:
                        ls.x, ls.y = x, y
                        ls.flags |= LSF_SHOW
        # Minor optimization: don't bother with duplicate light
        # sources at hero (light.c 196-203).
        if (ls.x, ls.y) == (hx, hy):
            if at_hero_range >= ls.range:
                ls.flags &= ~LSF_SHOW
            else:
                at_hero_range = ls.range
        if not ls.flags & LSF_SHOW:
            continue
        # circle_ptr only accepts 1..MAX_RADIUS; C's circle_ptr(0)
        # yields the single offset 0 (CIRCLE_DATA[0]), so a range-0
        # flash visits exactly its own square.
        limits = (0,) if ls.range == 0 else circle_ptr(ls.range)
        max_y = min(ls.y + ls.range, m.height - 1)
        for y in range(max(0, ls.y - ls.range), max_y + 1):
            row = cs_rows[y]
            offset = limits[abs(y - ls.y)]
            min_x = max(0, ls.x - offset)
            max_x = min(ls.x + offset, m.width - 1)
            if (ls.x, ls.y) == (hx, hy):
                # At the hero: use the COULD_SEE bits already
                # calculated by the vision system.
                for x in range(min_x, max_x + 1):
                    if row[x] & COULD_SEE:
                        row[x] |= TEMP_LIT
            else:
                for x in range(min_x, max_x + 1):
                    if (ls.x == x and ls.y == y) or clear_path(
                        world, (ls.x, ls.y), (x, y)
                    ):
                        row[x] |= TEMP_LIT
