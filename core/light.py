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
not-found delete is a documented no-op.  The vision half landed in
phase B2: `vision_recalc()` calls `do_light_sources` and sets
IN_SIGHT only where COULD_SEE and (lit or TEMP_LIT); see the next
paragraphs.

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
`vision_recalc` now calls it (phase B2) and sets IN_SIGHT from
the lit / TEMP_LIT rule (vision.c 755-784).

**Phase C LANDED:** the object side -- `obj_move_light_source`
(light.c 705-715), `snuff_light_source` (728-759), `obj_sheds_light`
(762-767), `obj_is_burning` (770-775), `obj_split_light_source`
(778-803), `obj_merge_light_sources` (807-822),
`obj_adjust_light_radius` (825-838) and `candle_light_range`
(842-877).  The predicates read C's `ignitable` macro (obj.h 397-402)
over `Item.otyp`; `artifact_light` is the PLAN-ARTIFACTS half, so
the gold-dragon / Sunsword arms are documented stand-ins and a lit
gold-dragon-scale-mail still reports burning -- see `obj_is_burning`.
`snuff_light_source` / `obj_merge_light_sources` run C's `end_burn`
through the local `_end_burn` (timeout.c 1803-1822), which is now a
thin wrapper over `core.timeout.end_burn` (phase E1): the
timer-attached half stops the BURN_OBJECT timer and credits the
unused turns, the unattached half removes the source and clears
`lamplit`.  The `begin_burn` / `burn_object` lifecycle landed with
it.  Two call sites are wired: `mkobj.splitobj` (the `obj_sheds_light`
gate, mkobj.c 500-501) and `invent.merged` (the `lamplit`
gate, invent.c 850-852).  `obj_move_light_source` has no C caller
(it is dead in src/) and the pickup / drop paths have no safe
one to hang it on, so its only callers are the pins -- phase E
owns the burning-lifecycle wiring.  The eight phase-C rows
close: 2032 - 8 = 2024 rows, tokens remain 467.

**Phase D LANDED:** the transient light -- `show_transient_light`
(light.c 256-324), `transient_light_cleanup` (329-357),
`discard_flashes` (360-370), `find_mid` (375-395) and
`whereis_mon` (397-417), under their C names, over the
`Monster.mtemplit` flag (monst.h 169).  A camera flash is a
range-0 `LS_OBJECT` source with a null id (the phase-A rule);
the object half places the in-flight object at the passed square,
runs `vision_recalc`, and flags in-range monsters `mtemplit`
where `can_see` holds; cleanup discards the flashes and
clears the flags.  `find_mid` / `whereis_mon` take the
`FM_*` flag constants (hack.h 1309-1314) and an `Optional`
monster id for C's unsigned `m_id` -- the port's flat
`world.actors` has no migrating / mydogs chains, so those
arms read `lev != world.lev` / `mtame > 0`.  The `minion.py`
call site is wired too: `msummon` flashes an 'A'-class
summon (minion.c 160-168, the `!Blind` gate) and ends it
with `transient_light_cleanup` when `xlight` (181-186),
closing the two `lamp-state` rows there.  The phase-D rows
close: 2024 - 5 - 2 = 2017 rows, tokens remain 467.

**Phase E1 LANDED:** the burning lifecycle -- `begin_burn` /
`end_burn` / `cleanup_burn` / `burn_object` / `see_lamp_flicker` /
`lantern_message` (timeout.c 1344-1844) in `core/timeout.py`, with
the `BURN_OBJECT` dispatch in `run_timers`; `des._create_object`'s
`lit=` flag and `objnam`'s lit-wish arm call `begin_burn`, and
`_end_burn` above now delegates to `timeout.end_burn`.  The
phase-E call-site sweep (apply / scrolls / potions / mhitu /
mhitm / uhitm) is still open -- this wave lands the callbacks
themselves.

The room-lighting half is landed -- `Tile.lit` (types.py 943) and
`Tile.waslit` (types.py 962) -- and the dynamic half's list now
exists: `Item.lamplit` (types.py 1434) and `Item.timed`
(types.py 1479) are backed by `World.light_sources`;
`do_light_sources` (phase B1) turns the entries into `TEMP_LIT`
bits, and `vision_recalc` calls it and sets IN_SIGHT from
`COULD_SEE && (lit || TEMP_LIT)` (phase B2).  The standing `light`
token already carries 4 rows (apply.py x3, objnam.py x1).

The save / restore pair (save_light_sources 420-471,
restore_light_sources 478-493) gets NO SKIP row and is never
ported one by one: the pickle IS the serialiser (core/save.py:
SaveGame / save_game / restore_game, PLAN-SAVE-RESTORE landed), so
the pair closes by deletion, as the save_* / rest_* family does
everywhere.  A row's reason must be true today, and there is
nothing left for a row to wait for.

SKIP rows (span verified against nethack_index/symbols/light.json):

SKIP: light.c 500-511 — needs light — light-source statistics (phase H)
SKIP: light.c 516-563 — needs light — relinking light sources after a level change (phase H; a no-op in Python)
SKIP: light.c 570-603 — needs light — the save-side light-source writer (phase H)
SKIP: light.c 605-630 — needs light — the light-source sanity check (phase H)
SKIP: light.c 633-702 — needs light — writing one light source (phase H)
SKIP: light.c 880-911 — needs light — the artifact light radius from the artifact table (phase F; waits on PLAN-ARTIFACTS)
SKIP: light.c 915-931 — needs light — the artifact light description (phase F; waits on PLAN-ARTIFACTS)
SKIP: light.c 934-975 — needs light — the wizard light-source command (phase H)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import List, Optional

from .objects import ObjType, W_ARM
from .revive import get_mon_location, get_obj_location
from .types import Item, Monster, World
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

# C: hack.h 1309-1314 -- the find_mid() / whereis_mon() flags.
FM_FMON = 0x01  # search the fmon chain
FM_MIGRATE = 0x02  # search the migrating monster chain
FM_MYDOGS = 0x04  # search gm.mydogs
FM_YOU = 0x08  # check for gy.youmonst
FM_EVERYWHERE = FM_YOU | FM_FMON | FM_MIGRATE | FM_MYDOGS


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
    sets gv.vision_full_recalc; the port has no such flag at all (the
    next vision_recalc re-reads the list), and
    `transient_light_cleanup` emulates C's gate by asking
    `discard_flashes` whether there was a flash to remove.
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
    set here (the switch-over is `vision_recalc`'s own loop, phase
    B2).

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


# ============================================================
# Phase C: the object side (light.c 705-877)
# ============================================================
#
# These take the World first and the items explicitly: C reads
# gl.light_base, the item's lamplit / otyp / spe / quan / owornmask
# and (for end_burn) the timer queue from file scope.  The
# `vision_full_recalc` writes in C are no-ops here -- there is no
# flag to set; the next vision_recalc re-reads the list.


def is_candle(item: Item) -> bool:
    """C: Is_candle (include/obj.h 382-383) -- the two candle rows."""
    return item.otyp in (int(ObjType.TALLOW_CANDLE), int(ObjType.WAX_CANDLE))


def ignitable(item: Item) -> bool:
    """C: ignitable (include/obj.h 397-402) -- the macro's rows.

    The magic lamp needs a charge (spe > 0); the brass lantern,
    oil lamp, candelabrum, both candles and the potion of oil
    always count.
    """
    return item.otyp in (
        int(ObjType.BRASS_LANTERN),
        int(ObjType.OIL_LAMP),
        int(ObjType.CANDELABRUM_OF_INVOCATION),
        int(ObjType.TALLOW_CANDLE),
        int(ObjType.WAX_CANDLE),
        int(ObjType.POT_OIL),
    ) or (item.otyp == int(ObjType.MAGIC_LAMP) and item.spe > 0)


def age_is_relative(item: Item) -> bool:
    """C: age_is_relative (include/obj.h 388-392) -- the six rows whose
    ``age`` is relative fuel remaining rather than an absolute clock:
    brass lantern / oil lamp / candelabrum / both candles / potion of
    oil.  The magic lamp is deliberately excluded (obj.h: "does not
    include magic lamp") -- its ``spe`` carries the djinni instead."""
    return item.otyp in (
        int(ObjType.BRASS_LANTERN),
        int(ObjType.OIL_LAMP),
        int(ObjType.CANDELABRUM_OF_INVOCATION),
        int(ObjType.TALLOW_CANDLE),
        int(ObjType.WAX_CANDLE),
        int(ObjType.POT_OIL),
    )


def artifact_light(item: Item) -> bool:
    """C: artifact_light (artifact.c 2263-2275) -- the light half only.

    Ported here as a stand-in, because the artifact table itself
    is PLAN-ARTIFACTS: C's Sunsword arm (get_artifact + is_art)
    has no table to consult, so only the two non-artifact rows
    that need no table survive -- a worn gold-dragon scale mail
    or gold-dragon scales.  The Sunsword / artifact-light rows
    come back with the artifact table (phase F / PLAN-ARTIFACTS).
    """
    return (
        item.otyp
        in (
            int(ObjType.GOLD_DRAGON_SCALE_MAIL),
            int(ObjType.GOLD_DRAGON_SCALES),
        )
        and (item.owornmask & W_ARM) != 0
    )


def _end_burn(world: World, item: Item, timer_attached: bool) -> None:
    """C: end_burn (timeout.c 1803-1822) -- the two halves light.c
    calls through snuff_light_source / obj_merge_light_sources.

    Delegates to `core.timeout.end_burn` (PLAN-LIGHT phase E1),
    which owns the timer half (stop_timer + cleanup_burn folded
    in); this wrapper only preserves the phase-C call shape.  A
    not-lit item is a no-op there, like the other not-found
    guards in this module.
    """
    from .timeout import end_burn

    end_burn(world, item, timer_attached)


def obj_move_light_source(world: World, src: Item, dest: Item) -> None:
    """C: obj_move_light_source (light.c 705-715) -- re-point the
    source(s) on `src` at `dest` and move the `lamplit` flag.

    No C caller exists in src/ (the function is declared in
    extern.h and defined here only), so this is the dead-code
    half of phase C: ported whole, wired nowhere, and only the
    pins exercise it.  The port compares ids, not pointers: the
    entry's `id` becomes dest.id, as C's `id.a_obj = dest` does.
    """
    for ls in world.light_sources:
        if ls.type == LsSource.LS_OBJECT and ls.id == src.id:
            ls.id = dest.id
    src.lamplit = False
    dest.lamplit = True


def snuff_light_source(world: World, x: int, y: int) -> None:
    """C: snuff_light_source (light.c 728-759) -- extinguish the
    burning light source whose stored square is (x, y).

    C matches on the stored ls->x / ls->y (it relies on the
    last vision recalc having refreshed them) and returns after
    the first burning match -- at most one source per object.
    Artifact-light items are never snuffed here (C's Sunsword
    arm: only unwielding does it), so the scan continues past
    them.  The end_burn call passes `timer_attached = otyp !=
    MAGIC_LAMP`: a magic lamp takes the UNATTACHED half (it never
    has a BURN_OBJECT timer) and everything else the timer-attached
    one -- and `timeout.end_burn` forces the unattached half for a
    magic lamp / artifact light again anyway (timeout.c 1811-1812).
    """
    for ls in world.light_sources:
        if ls.type == LsSource.LS_OBJECT and ls.x == x and ls.y == y:
            if ls.id is None:
                continue
            obj = world.items.get(ls.id)
            if obj is not None and obj_is_burning(obj):
                if artifact_light(obj):
                    continue
                _end_burn(world, obj, obj.otyp != int(ObjType.MAGIC_LAMP))
                return


def obj_sheds_light(item: Item) -> bool:
    """C: obj_sheds_light (light.c 762-767) -- only burning
    objects shed light."""
    return obj_is_burning(item)


def obj_is_burning(item: Item) -> bool:
    """C: obj_is_burning (light.c 770-775) -- lamplit and (ignitable
    or artifact_light).

    The artifact_light half is the stand-in above (gold-dragon
    scales, worn), so a lit gold-dragon scale mail reports
    burning even though C's artifact_light only checks it when
    worn -- the same owornmask test, so the two agree here.
    """
    return item.lamplit and (ignitable(item) or artifact_light(item))


def obj_split_light_source(world: World, src: Item, dest: Item) -> None:
    """C: obj_split_light_source (light.c 778-803) -- copy each
    source on `src` to `dest`, re-ranging split candles.

    The copy is inserted at the head (C pushes onto light_base;
    the walk has already passed the insertion point, so the
    copy is not revisited).  Both entries copy `flags` and `lev`
    from the original, as C's `*new_ls = *ls` does.  Split
    candles take `candle_light_range` of each side's own stack
    (the parent keeps the rest, the child takes `num`).
    """
    for ls in list(world.light_sources):
        if ls.type == LsSource.LS_OBJECT and ls.id == src.id:
            new_ls = LightSource(
                x=ls.x,
                y=ls.y,
                range=ls.range,
                type=ls.type,
                id=dest.id,
                flags=ls.flags,
                lev=ls.lev,
            )
            if is_candle(src):
                ls.range = candle_light_range(src)
                new_ls.range = candle_light_range(dest)
            world.light_sources.insert(0, new_ls)
            dest.lamplit = True


def obj_merge_light_sources(world: World, src: Item, dest: Item) -> None:
    """C: obj_merge_light_sources (light.c 807-822) -- fold `src`
    into `dest` and re-range `dest`'s source.

    `src is dest` is the candelabrum case: adding candles to a
    lit candelabrum, where C skips the end_burn (there is no
    separate source to extinguish) and just re-ranges the
    survivor.  Otherwise `src` is extinguished first (C:
    end_burn(src, TRUE)) -- which removes src's own source and
    clears its lamplit -- and then the first LS_OBJECT source
    on `dest` takes `candle_light_range(dest)`.  No source on
    `dest` is a silent no-op (C breaks only on a match).
    """
    if src is not dest:
        _end_burn(world, src, True)
    for ls in world.light_sources:
        if ls.type == LsSource.LS_OBJECT and ls.id == dest.id:
            ls.range = candle_light_range(dest)
            break


def obj_adjust_light_radius(world: World, item: Item, new_radius: int) -> None:
    """C: obj_adjust_light_radius (light.c 825-838) -- set the
    radius of the first source on `item`, and stop there.

    C's not-found arm is impossible(); the port has no
    impossible(), so a missing source is a documented no-op
    (the del_light_source precedent).  The vision_full_recalc
    write is a no-op here (see the section head).
    """
    for ls in world.light_sources:
        if ls.type == LsSource.LS_OBJECT and ls.id == item.id:
            ls.range = new_radius
            return


def candle_light_range(item: Item) -> int:
    """C: candle_light_range (light.c 842-877) -- the ladder.

    The candelabrum reads `spe` (candles carried): 1-3 -> 2,
    4-6 -> 3, 7+ -> 4 -- the 7-candle cap is a floor, not a
    ceiling: spe 8, 9, ... also give 4.  A candle stack reads
    `quan`: radius 1, incremented while radius**2 <= n and
    radius < MAX_RADIUS, so 1-3 -> 2, 4-8 -> 3, 9-15 -> 4,
    16-24 -> 5, and so on, capped at MAX_RADIUS (15: a stack
    of 225 or more).  Anything else is lamp's value, 3 (C's
    "only called for lit candelabrum or candles" arm).
    """
    if item.otyp == int(ObjType.CANDELABRUM_OF_INVOCATION):
        if item.spe < 4:
            return 2
        if item.spe < 7:
            return 3
        return 4
    if is_candle(item):
        radius = 1  # always incremented at least once
        while radius * radius <= item.quan and radius < MAX_RADIUS:
            radius += 1
        return radius
    return 3  # lamp's value


# ============================================================
# Phase D: the transient light (light.c 256-417)
# ============================================================
#
# The one-turn TEMP_LIT: a camera flash (obj is None) is a
# range-0 LS_OBJECT source with a null id, and a thrown /
# kicked lit object is placed at the passed square for
# one vision_recalc.  The port's Monster.mtemplit (monst.h 169)
# carries C's flash-seen flag; find_mid / whereis_mon read
# the flat world.actors map by FM_* flag (see their docstrings
# for the two chains the port does not keep).


def _is_free(world: World, obj: Item) -> bool:
    """The port's reading of C's ``obj->where == OBJ_FREE`` (obj.h 75):
    not on the floor (``pos``), not carried (``carrier``) and not
    inside a container's ``contents``."""
    return (
        obj.pos is None
        and obj.carrier is None
        and not any(obj.id in parent.contents for parent in world.items.values())
    )


def show_transient_light(
    world: World, obj: Optional[Item], x: int, y: int, rng=None
) -> None:
    """C: show_transient_light (light.c 256-324) -- light one square,
    briefly.

    Null obj is a camera flash: an already-lit square returns
    without adding anything (C 266-268), and a range-0
    LS_OBJECT source with a null id is prepended and stamped
    at (x, y).  Otherwise the first LS_OBJECT source on obj
    is re-resolved: a missing source, or an object not in
    flight (C 286-292: ``obj->where != OBJ_FREE`` -- the port's
    `_is_free`), aborts the flash and adds nothing; the hit
    position is the passed (x, y) (the port has no
    gb.bhitpos).  The object half then puts obj on the map at
    (x, y) through mkobj.place_object -- the port's single
    floor writer; its `lev` argument is world.lev
    (place_object's floor state) -- and takes it back off the
    map by clearing obj.pos (remove_object's floor half: the
    object stays in world.items with pos=None, the in-flight
    where-state the guard above reads; a carried source would
    keep the carrier, as get_obj_location's OBJ_INVENT /
    OBJ_MINVENT arms read it).  `rng` is place_object's own
    (for its obj_no_longer_held roll, mkobj 2345): every
    shipping caller passes its own, and the camera-flash half
    never reaches it.

    After the full recalc, every living, level-local monster
    whose squared distance from (x, y) is within ls.range**2
    and whose square can_see answers is flagged mtemplit (C
    304-317, with PARKEDMONSTER having no port state and
    canseemon read as can_see).  flush_screen / nh_delay_output
    have no port equivalent (the display re-renders every
    turn); vision_full_recalc is a no-op here, as in phases
    A-C -- the next vision_recalc re-reads the list.
    """
    ls: Optional[LightSource] = None
    if obj is None:
        # Null object indicates camera flash.
        if world.map.tile_at((x, y)).lit:
            return
        ls = new_light_core(world, x, y, 0, LsSource.LS_OBJECT, None)
        if ls is None:
            return
        ls.x, ls.y = x, y
    else:
        for candidate in world.light_sources:
            if candidate.type == LsSource.LS_OBJECT and candidate.id == obj.id:
                ls = candidate
                break
        if ls is None or not _is_free(world, obj):
            # C: impossible("transient light ... not %s?") + return.
            return
        from .mkobj import place_object

        place_object(world, obj, (x, y), world.lev, rng=rng)
    from .vision import vision_recalc as _vision_recalc

    _vision_recalc(world)
    radius_squared = ls.range * ls.range
    for mon in world.actors.values():
        if mon.is_hero or not mon.alive or mon.lev != world.lev:
            continue
        dx = mon.pos[0] - x
        dy = mon.pos[1] - y
        if dx * dx + dy * dy <= radius_squared:
            from .vision import can_see as _can_see

            if _can_see(world, mon.pos):
                mon.mtemplit = True
    if obj is not None:
        obj.pos = None


def transient_light_cleanup(world: World) -> None:
    """C: transient_light_cleanup (light.c 329-357) -- end the flash.

    Discards the camera flashes (discard_flashes), then runs a
    vision recalc if one is owed -- C reads
    gv.vision_full_recalc, set by del_light_source; the port has
    no such flag (see delete_ls), so the recalc is unconditional
    on the flash half: discard_flashes only removes a source
    when a flash exists, and when it does the vision must be
    recomputed without it, exactly C's gate.  Then every
    living, level-local monster flagged mtemplit is unflagged
    (C 344-353); the canspotmon / map_invisible half is
    display bookkeeping the port has no per-square invisibility
    map for (the `hidden-monster` rows' named divergence), so
    it is a no-op here -- the flash's visibility ends with the
    flags and the list, which is what the pins observe.
    """
    had_flash = any(
        entry.type == LsSource.LS_OBJECT and entry.id is None
        for entry in world.light_sources
    )
    discard_flashes(world)
    if had_flash:
        from .vision import vision_recalc as _vision_recalc

        _vision_recalc(world)
    for mon in world.actors.values():
        if mon.is_hero or not mon.alive or mon.lev != world.lev or not mon.mtemplit:
            continue
        mon.mtemplit = False


def discard_flashes(world: World) -> None:
    """C: discard_flashes (light.c 360-370) -- delete every camera
    flash: an LS_OBJECT entry with a null id.

    Iterates over a copy of the list, as C saves nxt_ls before
    deleting; LS_MONSTER and real LS_OBJECT sources are kept.
    """
    for entry in list(world.light_sources):
        if entry.type == LsSource.LS_OBJECT and entry.id is None:
            delete_ls(world, entry)


def find_mid(world: World, nid: Optional[str], fmflags: int) -> Optional[Monster]:
    """C: find_mid (light.c 375-395) -- the monster by m_id, gated
    by the fmflags.

    The port has no unsigned m_id: the id IS the actor key
    (world.actors), so `nid` is the Monster.id (None answers
    None, as C's 0 does).  FM_YOU checks the hero first and
    answers for `nid == world.hero.id` (C's `nid == 1` -- the hero's
    m_id is 1 by convention, light.c's own note at 16-17; the port's
    hero id is 'player').  The remaining chains read the
    flat actor map, in C's order:
    FM_FMON is every actor except the hero, on the hero's level
    (fmon is the current level's chain); FM_MIGRATE is the
    actors off the hero's level (a migrating monster is offmap,
    C's `mx == 0`, and the port's only off-level state is
    lev != world.lev -- revive.get_mon_location makes the same
    reduction); FM_MYDOGS is the tame actors (the port's
    mydogs chain, mtame > 0).  C skips DEADMONSTER in the FM_FMON
    arm but not the others; the port follows C's wording.
    """
    if nid is None:
        return None
    if (fmflags & FM_YOU) and nid == world.hero.id:
        return world.hero
    if fmflags & FM_FMON:
        mon = world.actors.get(nid)
        if mon is not None and not mon.is_hero and mon.alive and mon.lev == world.lev:
            return mon
    if fmflags & FM_MIGRATE:
        mon = world.actors.get(nid)
        if mon is not None and not mon.is_hero and mon.lev != world.lev:
            return mon
    if fmflags & FM_MYDOGS:
        mon = world.actors.get(nid)
        if mon is not None and not mon.is_hero and mon.mtame > 0:
            return mon
    return None


def whereis_mon(world: World, mon: Monster, fmflags: int) -> int:
    """C: whereis_mon (light.c 397-417) -- which chain `mon` is on.

    Returns the FM_* flag (0 when no gated chain holds it) for
    the first chain that matches, in C's order: FM_YOU for the
    hero, FM_FMON for a level-local actor, FM_MIGRATE for an
    off-level actor, FM_MYDOGS for a tame actor.  C compares
    pointers; the port compares identity (entry is mon), so a
    value-equal twin answers 0 -- the delete_ls precedent.
    """
    if (fmflags & FM_YOU) and mon is world.hero:
        return FM_YOU
    if fmflags & FM_FMON:
        if any(
            entry is mon and not entry.is_hero and entry.lev == world.lev
            for entry in world.actors.values()
        ):
            return FM_FMON
    if fmflags & FM_MIGRATE:
        if any(
            entry is mon and not entry.is_hero and entry.lev != world.lev
            for entry in world.actors.values()
        ):
            return FM_MIGRATE
    if fmflags & FM_MYDOGS:
        if any(
            entry is mon and not entry.is_hero and entry.mtame > 0
            for entry in world.actors.values()
        ):
            return FM_MYDOGS
    return 0
