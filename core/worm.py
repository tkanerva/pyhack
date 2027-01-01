"""C: src/worm.c -- the long-worm segment system (Wave 201).

``worm.c`` is the last source-group-6 file the port did not have: the
long worm.  A long worm is ONE ``Monster`` whose TAIL is a chain of
small ``Wseg`` nodes (core.types) that occupy squares of their own --
C parks the worm's own ``struct monst`` pointer on every tail square of
``level.monsters[][]``, which is why ``m_at()`` on a tail finds the
worm.  The port's monsters are ``World.actors`` entries with a single
``pos``, so the chain IS the occupancy record and
``World.monster_at_lev`` asks ``worm_at`` (below) before answering
"no monster here".  That is the one behavioural addition the port
needed to make C's worm visible to the rest of the game.

The C file's functions (spans from ``nethack_index/symbols/worm.json``):

  get_wormno            95-106     a free wormno slot (0 = none free)
  initworm             119-137     the grow clock + the dummy head seg
  toss_wsegs           145-167     free a segment chain (display update)
  shrink_worm          174-186     drop the tail segment
  worm_move            195-278     the move: grow or shrink + the HP model
  worm_nomove          287-297     a worm that did not move shrinks
  wormgone             307-332     free the chain and clear wormno
  wormhitu             343-362     the tail segments' attacks on the hero
  cutworm              372-477     cut a worm in half
  see_wsegs            486-495     refresh the segments (newsym each)
  detect_wsegs         502-519     show the segments (detection glyphs)
  save_worm            527-568     (persistence -- named skip)
  rest_worm            576-603     (persistence -- named skip)
  place_wsegs          614-635     put a worm's segments on the map
  sanity_check_worm    638-678     (the impossible() checks -- named skip)
  wormno_sanity_check  681-703     (the impossible() checks -- named skip)
  remove_worm          713-726     take the segments off the map
  place_worm_tail_randomly 737-792 lay the tail out behind the head
  random_dir           802-822     C's own ``#if 0`` -- dead, not ported
  size_wseg            826-830     the #stats size figure
  count_wsegs          835-846     the segment count (chain length - 1)
  create_worm_tail     851-875     a chain of num_segs + 1 nodes
  worm_known           882-893     is any segment in view?
  worm_cross           897-942     does a diagonal step pass between two
                                   consecutive segments?
  wseg_at              945-965     the segment's index number
  flip_worm_segs_vertical 967-976  the level-flip transform
  flip_worm_segs_horizontal 978-987 the level-flip transform
  redraw_worm          989-998     newsym every segment

Also ported here: ``rnd_nextto_goodpos`` (trap.c 4950-4975), the
"pick a random good square next to (x, y)" helper that
place_worm_tail_randomly walks the tail with.

The state (core/types.py):

  Wseg                       C: struct wseg (worm.c 12-15) -- one segment:
                             ``wx`` / ``wy`` its square (0 = off the map,
                             C's own sentinel) and ``nseg`` the next one.
                             The LAST node is C's dummy "head" segment,
                             co-located with the worm and not displayed.
  WormTail                   C: worm.c 77-79's wheads[] / wtails[] /
                             wgrowtime[] triple, one per wormno
                             (1 <= wnum < MAX_NUM_WORMS = 32).
  World.worms                the registry: 32 WormTail slots, index 0
                             unused, as in C.
  Monster.wormno             C: mtmp->wormno (monst.h 168), a 5-bit
                             bitfield -- the slot index; 0 = no tail.

The live call paths (the skeleton's "reachable" half):

- ``core.makemon.makemon``'s PM_LONG_WORM arm (C: makemon.c 1405-1409):
  ``get_wormno`` -> ``initworm(worm, allowtail ? rn2(5) : 0)`` ->
  ``place_worm_tail_randomly`` when the worm has segments;
- ``core.monmove.mmove``: the ``wormno`` goto not_special head
  (monmove.c 1771-1772 -- a long worm skips the pet / covetous /
  shk-priest-tengu special treatments and walks the generic AI),
  ``worm_move`` after the move (2059-2060) and ``worm_nomove`` when
  the worm did not move (2072-2073);
- ``core.monmove._mm_aggression`` / ``_mm_displacement``: the
  purple-worm-vs-shrieker pair (mon.c 2445-2447) and the
  "do not displace a worm's tail" gate (mon.c 2472);
- ``core.step._monster_turn``: ``wormhitu`` -- the tail segments' own
  attacks after the head's (C: monmove.c 974-977);
- ``core.rules``'s monster-death choke point and
  ``core.makemon.unmakemon``: ``wormgone`` (C: mon.c 2791-2792,
  m_detach).

Named divergences (the port's standing rules, not ledger rows):

- ``place_worm_seg`` (rm.h 520-533) writes the worm into
  ``level.monsters[x][y]``; the port has no monster grid, so the
  chain's own (wx, wy) IS the record and ``worm_at`` is the ``m_at``
  of a tail square;
- ``remove_monster`` / ``place_monster`` on a tail square are therefore
  no-ops (the chain edit is the change);
- ``impossible()`` does not exist in the port: C's sanity reports
  become the comment at the site;
- ``newsym`` on a segment square is core.display's (the display no-op
  for a tail is the standing display divergence -- the port's
  renderers walk the monster list, and a tail square holds no actor);
- ``svc.context.mon_moving`` is the ``mon_moving`` parameter (the
  core.were precedent): ``cutworm`` takes it, defaulting to False (the
  hero's own blow);
- ``svm.moves`` is ``world.turn``.

The save / restore pair (save_worm / rest_worm, worm.c 527-568)
closed by deletion in PLAN-SAVE-RESTORE phase D: the pickle is the
serialiser (core/save.py: SaveGame / save_game / restore_game).

The ledger rows this module opens (all standing tokens):

SKIP: worm.c 502-519 — needs map-display — detect_wsegs: the detection glyph (what_mon / detected_monnum_to_glyph / show_glyph have no port home)
SKIP: worm.c 638-678 — needs wizard-debug — sanity_check_worm's impossible() reports (the port has no impossible log)
SKIP: worm.c 681-703 — needs wizard-debug — wormno_sanity_check's impossible() reports
SKIP: worm.c 330-331 — needs poly — the MCORPSENM reset of the polymorph-zap worm (no mcorpsenm field)
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Generator, List, Optional

from .display import newsym
from .events import Event, MessageEvent
from .hacklib import dist2, distmin
from .hacklib_inflection import s_suffix
from .monst_defs import NORMAL_SPEED
from .types import MAX_NUM_WORMS, Wseg
from .vision import can_see

if TYPE_CHECKING:  # pragma: no cover
    from .types import Monster, Pos, World

MHPMAX = 500  # C: global.h 424 -- the monster hit-point ceiling

# C: sizeof(struct wseg) on an LP64 build -- one pointer (8) plus the two
# int16 coordxy (global.h 71) and their padding.  Only size_wseg() (the
# #stats figure) reads it.
_WSEG_SIZE = 16

# C: decl.c's direction tables, in C order (W, NW, N, NE, E, SE, S, SW).
# N_DIRS is the 8-way subset of C's 10-way table (the two extra rows are
# the zdir vertical specials).  core.priest keeps its own copy.
N_DIRS = 8
_XDIR = (-1, -1, 0, 1, 1, 1, 0, -1)
_YDIR = (0, -1, -1, -1, 0, 1, 1, 1)


# ============================================================
# Small helpers (the port's shape; no C counterpart)
# ============================================================


def _monnam(mon: "Monster") -> str:
    """C: Monnam(m) -- "the <name>" (the were / minion / mcastu
    precedent; the port has no per-monster knowledge state)."""
    if mon.is_hero:
        return "you"
    return f"the {mon.name}"


def _canspotmon(world: "World", mon: "Monster") -> bool:
    """C: canspotmon(mon) -- the monster is on the current level and the
    hero can see it (the core.minion._canspotmon stand-in)."""
    return mon.lev == world.lev and can_see(world, mon.pos)


def worm_at(world: "World", lev: int, pos: "Pos") -> Optional["Monster"]:
    """C: ``m_at(x, y)`` on a long worm's TAIL square.

    C's ``place_worm_seg`` writes the worm's ``struct monst`` into
    ``level.monsters[x][y]`` for every tail segment, so ``m_at`` finds
    the worm there (rm.h 520-533).  The port has no monster grid: the
    chain is the record, and this walks the worm slots (at most 31)
    looking for a segment standing on ``pos``.  ``World.monster_at_lev``
    is the one caller -- it tries the actors first and falls through to
    here, which is why a tail square answers with the worm and a free
    square still answers None.

    The dummy HEAD segment (co-located with the worm itself) is skipped:
    the worm's own square is already an actor position, and C's
    ``level.monsters[worm->mx][worm->my]`` holds the worm for that
    reason rather than for the segment.
    """
    for wnum in range(1, MAX_NUM_WORMS):
        slot = world.worms[wnum]
        mon = slot.mon
        if slot.head is None or mon is None or not mon.alive or mon.lev != lev:
            continue
        seg = slot.tail
        while seg is not None and seg is not slot.head:
            # curr->wx is C's own on-the-map test (0 = off the map)
            if seg.wx and (seg.wx, seg.wy) == pos:
                return mon
            seg = seg.nseg
    return None


# ============================================================
# get_wormno / initworm / create_worm_tail
# ============================================================


def get_wormno(world: "World") -> int:
    """C: get_wormno (worm.c 95-106) -- an unused worm tail slot, or 0.

    A 0 answer still means the monster is a long worm; it just can
    never grow a tail (C's own comment, worm.c 85-93).  Slot 0 is
    never handed out (C's own note: the [0] positions are unused).
    """
    for new_wormno in range(1, MAX_NUM_WORMS):
        if world.worms[new_wormno].head is None:
            return new_wormno
    return 0  # level infested with worms


def _create_worm_tail(num_segs: int) -> Optional[Wseg]:
    """C: create_worm_tail (worm.c 851-875) -- a chain of
    ``num_segs + 1`` segments (C's "will create a worm tail chain of
    (num_segs + 1)"), every one off the map (wx == wy == 0), or None
    for C's NULL return (``num_segs == 0``).
    """
    if not num_segs:
        return None
    new_tail = Wseg()
    curr = new_tail
    i = 0
    while i < num_segs:
        curr.nseg = Wseg()
        curr = curr.nseg
        i += 1
    return new_tail


def initworm(world: "World", worm: "Monster", wseg_count: int) -> None:
    """C: initworm (worm.c 119-137).

    The caller sets ``worm.wormno = get_wormno()`` first (C's own
    comment); this fills the slot: the grow clock starts at 0, the
    chain is ``wseg_count`` segments long, and the dummy head segment
    is parked on the worm's own square.
    """
    slot = world.worms[worm.wormno]
    new_tail = _create_worm_tail(wseg_count)
    if new_tail is not None:
        slot.tail = new_tail
        seg = new_tail
        while seg.nseg is not None:
            seg = seg.nseg
        slot.head = seg
    else:
        seg = Wseg()
        slot.tail = seg
        slot.head = seg
    seg.wx, seg.wy = worm.pos
    slot.growtime = 0
    slot.mon = worm


# ============================================================
# toss_wsegs / shrink_worm
# ============================================================


def toss_wsegs(world: "World", curr: Optional[Wseg], display_update: bool) -> None:
    """C: toss_wsegs (worm.c 145-167) -- get rid of the segments on and
    following ``curr``.  C's ``remove_monster(curr->wx, curr->wy)`` is
    the port's no-op (the chain is the occupancy record); the
    ``display_update`` ``newsym`` is core.display's.
    """
    while curr is not None:
        nxtseg = curr.nseg
        if curr.wx:
            if display_update:
                newsym(world, (curr.wx, curr.wy))
        curr = nxtseg


def _shrink_worm(world: "World", wnum: int) -> None:
    """C: shrink_worm (worm.c 174-186) -- remove the tail segment of
    worm slot ``wnum`` (the START of the chain)."""
    slot = world.worms[wnum]
    if slot.tail is slot.head:
        return  # no tail
    seg = slot.tail
    assert seg is not None
    slot.tail = seg.nseg
    seg.nseg = None
    toss_wsegs(world, seg, True)


# ============================================================
# worm_move / worm_nomove / wormgone
# ============================================================


def worm_move(world: "World", worm: "Monster", rng) -> None:
    """C: worm_move (worm.c 195-278) -- a moving long worm.

    A segment is dropped on the square the head just left, a fresh
    dummy head segment takes the new square, and then either the worm
    GROWS (the grow clock has come due: C's segment-count HP model,
    ``whplimit``) or it merely SHIFTS (the tail segment is dropped).
    The caller checks ``worm.wormno`` first (C's own comment).
    """
    wnum = worm.wormno
    slot = world.worms[wnum]
    seg = slot.head
    assert seg is not None
    # C: place_worm_seg(worm, seg->wx, seg->wy) -- the port's occupancy
    # is the chain itself; the segment is already recorded there.
    newsym(world, (seg.wx, seg.wy))  # display the new segment

    # C 208-216: the new dummy head segment, at the END of the chain.
    new_seg = Wseg(worm.pos[0], worm.pos[1])
    seg.nseg = new_seg
    slot.head = new_seg

    if slot.growtime <= world.turn:  # C: svm.moves
        wsegs = count_wsegs(world, worm)
        # C 218-238: first set up for the next time to grow.
        if not slot.growtime:
            # a new worm: usually grow a tail segment on its next turn
            slot.growtime = world.turn + rng.rnd(5)
        else:
            from .monmove import mcalcmove  # local import: no cycle

            mmove = mcalcmove(worm, rng, False, world)
            incr = rng.rn1(10, 2)  # 2..12
            incr = (incr * NORMAL_SPEED) // max(mmove, 1)
            slot.growtime = world.turn + incr

        # C 240-270: the HP model.  wsegs includes the hidden segment
        # co-located with the head (C's own note).
        whplimit = 4 if not worm.m_lev else 8 * worm.m_lev
        if wsegs > 33:
            whplimit += 2 * (wsegs - 33)
            wsegs = 33
        if wsegs > 22:
            whplimit += 4 * (wsegs - 22)
            wsegs = 22
        if wsegs > 11:
            whplimit += 6 * (wsegs - 11)
            wsegs = 11
        whplimit += 8 * wsegs
        if whplimit > MHPMAX:
            whplimit = MHPMAX

        prev_mhp = worm.hp
        worm.hp += rng.d(2, 2)  # 2..4, average 3
        whpcap = max(whplimit, worm.max_hp)
        if worm.hp < whpcap:
            # can't exceed the segment-derived limit unless a level
            # increase after peak tail growth already did so; when that
            # isn't the case, if segment growth exceeds the current max
            # HP then increase it
            if worm.hp > whplimit:
                worm.hp = max(prev_mhp, whplimit)
            if worm.hp > worm.max_hp:
                worm.max_hp = worm.hp
        else:
            if worm.hp > worm.max_hp:
                worm.hp = worm.max_hp
    else:
        # The worm doesn't grow, so the last segment goes away (done
        # after inserting the segment at the head, so the worm is only
        # changing location).
        _shrink_worm(world, wnum)


def worm_nomove(world: "World", worm: "Monster", rng) -> None:
    """C: worm_nomove (worm.c 287-297) -- a worm that failed to move
    shrinks: the tail segment is dropped and, while its HP is above
    the segment count, it loses 2..4 hit points (mhpmax unchanged!)."""
    _shrink_worm(world, worm.wormno)
    if worm.hp > count_wsegs(world, worm):
        worm.hp -= rng.d(2, 2)
        if worm.hp < 1:
            worm.hp = 1


def wormgone(world: "World", worm: "Monster") -> None:
    """C: wormgone (worm.c 307-332) -- kill a worm tail: free the chain
    (which also takes the head off C's monster grid), clear the slot
    and clear ``wormno`` (the monster is still a long worm, it just
    does not grow or shrink any more)."""
    wnum = worm.wormno
    # C: `if (!wnum) impossible("wormgone: wormno is 0")` -- the port
    # has no impossible log; the run continues to completion as in C.
    worm.wormno = 0
    slot = world.worms[wnum]
    toss_wsegs(world, slot.tail, True)
    slot.head = None
    slot.tail = None
    slot.growtime = 0
    slot.mon = None
    # C 330-331: the polymorph-proof MCORPSENM reset -- the port has no
    # mcorpsenm field (see the module's ledger rows).


# ============================================================
# wormhitu
# ============================================================


def wormhitu(
    world: "World", worm: "Monster", rng
) -> Generator[List[Event], List[Event], int]:
    """C: wormhitu (worm.c 343-362) -- the head has already had its
    chance to attack, so the dummy head segment (which shares its
    square) is skipped; every other segment within ``distu < 3`` (the
    hero's 8-neighbourhood) gets an attack of its own: ``mattacku``
    on the worm again.

    A GENERATOR in the port (the mhitm generator protocol): yields the
    mattacku batches through ``yield from`` and RETURNS 1 if the worm
    died (C's "your passive ability killed the worm") or 0.

    Note C's own comment at 349-356: this does not fix the head being
    out of range of the hero -- mattacku's own range gate still reads
    the HEAD's square.
    """
    from .mhitu import mattacku  # local import: mhitu imports nothing cyclic

    slot = world.worms[worm.wormno]
    hero = world.hero
    seg = slot.tail
    while seg is not None and seg is not slot.head:
        if dist2((seg.wx, seg.wy), hero.pos) < 3:  # C: distu(...) < 3
            yield from mattacku(world, worm.id, rng)
            if not worm.alive:
                return 1  # your passive ability killed the worm
        seg = seg.nseg
    return 0


# ============================================================
# cutworm
# ============================================================


def cutworm(
    world: "World",
    worm: "Monster",
    x: int,
    y: int,
    cuttier: bool,
    rng,
    mon_moving: bool = False,
) -> List[Event]:
    """C: cutworm (worm.c 372-477) -- a hit on a worm's tail segment at
    (x, y) may cut the worm in half.

    ``cuttier`` is C's own parameter ("hit is by wielded blade or axe
    or by thrown axe"): it adds 10 to the 1..20 cut roll, so a blade
    cuts on 7..20 where a blunt weapon needs 17..20.  Returns the
    messages C prints with pline (the caller appends them).

    The split: the OLD worm keeps the chain from the segment after the
    hit; the NEW worm starts at the hit segment (which becomes its
    dummy head) and keeps the old tail.  A worm below level 3 never
    splits (C 427: ``m_lev >= 3 && !rn2(3)``), and a failed clone
    (extinct species, or the hit dropped it to 1 HP -- clone_mon's own
    gate) leaves the "sometimes the tail end dies" arm.
    """
    from .makemon import clone_mon  # local import: makemon imports this module

    events: List[Event] = []
    wnum = worm.wormno
    if not wnum:
        return events  # bullet-proofing
    if (x, y) == worm.pos:
        return events  # hit on head

    # cutting goes best with a cuttier weapon
    cut_chance = rng.rnd(20)  # normally 1-16 does not cut, 17-20 does
    if cuttier:
        cut_chance += 10  # with a blade 1-6 does not cut, 7-20 does
    if cut_chance < 17:
        return events  # not good enough

    slot = world.worms[wnum]
    # Find the segment that was attacked.
    curr = slot.tail
    while curr is not None and (curr.wx != x or curr.wy != y):
        curr = curr.nseg
        if curr is None:
            return events  # C: impossible("cutworm: no segment at ...")
    assert curr is not None

    # If this is the tail segment, then the worm just loses it.
    if curr is slot.tail:
        _shrink_worm(world, wnum)
        return events

    # Split the worm: the tail for the new worm is the old worm's tail;
    # the tail for the old worm is the segment that follows "curr", and
    # "curr" becomes the dummy segment under the new head.
    new_tail = slot.tail
    slot.tail = curr.nseg
    curr.nseg = None

    new_worm: Optional[Monster] = None
    new_wnum = get_wormno(world) if (worm.m_lev >= 3 and not rng.rn2(3)) else 0
    if new_wnum:
        # C: remove_monster(x, y) -- clone_mon puts the new head here.
        # The port's chain edit above has already taken the old worm
        # off (x, y), so clone_mon's own MON_AT gate sees a free square.
        new_worm = clone_mon(world, worm, rng, (x, y))

    # Sometimes the tail end dies.
    if new_worm is None:
        # C: place_worm_seg(worm, x, y) -- the chain is the record.
        if mon_moving:
            if _canspotmon(world, worm):
                events.append(
                    MessageEvent(
                        f"Part of {s_suffix(_monnam(worm))} tail has been cut off."
                    )
                )
        else:
            events.append(
                MessageEvent(f"You cut part of the tail off of {_monnam(worm)}.")
            )
        toss_wsegs(world, new_tail, True)
        if worm.hp > 1:
            worm.hp //= 2
        return events

    new_worm.wormno = new_wnum  # affix the new worm number
    # C 452: new_worm->mcloned = 0 -- the port has no mcloned field (the
    # experience.py decay that reads it is unported too).

    # Devalue the monster level of both halves (C: m_lev >= 3 here).
    worm.m_lev = max(worm.m_lev - 2, 3)
    new_worm.m_lev = worm.m_lev

    # C 459-464: the lower-level mhp, <N>d8 for long worms.  newmonhp()
    # can't be used here because it would reset m_lev.  The NEW worm's
    # die is spent first (C's own order).
    new_worm.max_hp = new_worm.hp = rng.d(new_worm.m_lev, 8)
    worm.max_hp = rng.d(worm.m_lev, 8)
    if worm.max_hp < worm.hp:
        worm.hp = worm.max_hp

    new_slot = world.worms[new_wnum]
    new_slot.tail = new_tail  # we've got all the info right now
    new_slot.head = curr  # so we can do this faster than
    new_slot.growtime = 0  # trying to call initworm()
    new_slot.mon = new_worm

    # Place the new monster at all the segment locations.
    place_wsegs(world, new_worm, worm)

    if mon_moving:
        events.append(MessageEvent(f"{_monnam(worm).capitalize()} is cut in half."))
    else:
        events.append(MessageEvent(f"You cut {_monnam(worm)} in half."))
    return events


# ============================================================
# see_wsegs / detect_wsegs
# ============================================================


def see_wsegs(world: "World", worm: "Monster") -> None:
    """C: see_wsegs (worm.c 486-495) -- refresh all the segments of the
    given worm (newsym each; the head dummy is not displayed)."""
    slot = world.worms[worm.wormno]
    curr = slot.tail
    while curr is not None and curr is not slot.head:
        newsym(world, (curr.wx, curr.wy))
        curr = curr.nseg


def detect_wsegs(world: "World", worm: "Monster", use_detection_glyph: bool) -> None:
    """C: detect_wsegs (worm.c 502-519) -- show every segment of the
    worm for a detection map.

    STUB: C's glyph selection (``what_mon(PM_LONG_WORM_TAIL)`` and the
    detected / pet / monnum glyph builders, then ``show_glyph``) has no
    home in the port's display model -- see the module's ledger row.
    """
    del world, worm, use_detection_glyph  # the ledger row names the gap


# ============================================================
# place_wsegs / remove_worm / place_worm_tail_randomly
# ============================================================


def place_wsegs(
    world: "World", worm: "Monster", oldworm: Optional["Monster"] = None
) -> None:
    """C: place_wsegs (worm.c 614-635) -- put a worm's segments on the
    map (C: the ``level.monsters[][]`` writes plus the impossible()
    checks against another monster standing there).

    In the port the chain itself is the occupancy record, so the whole
    walk is the port's no-op except the tail-end bookkeeping C does at
    the end: the dummy head segment is re-parked on the worm's square.
    """
    del oldworm  # C's old-worm cleanup is the chain's own business here
    slot = world.worms[worm.wormno]
    curr = slot.tail
    while curr is not None and curr is not slot.head:
        curr = curr.nseg
    if curr is not None:
        curr.wx, curr.wy = worm.pos


def remove_worm(world: "World", worm: "Monster") -> None:
    """C: remove_worm (worm.c 713-726) -- take the segments off the map
    (the segment's square is zeroed so a later toss_wsegs skips it)."""
    slot = world.worms[worm.wormno]
    curr = slot.tail
    while curr is not None:
        if curr.wx:
            newsym(world, (curr.wx, curr.wy))
            curr.wx = 0
        curr = curr.nseg


def _rnd_nextto_goodpos(
    world: "World", rng, mon: "Monster", x: int, y: int
) -> Optional["Pos"]:
    """C: rnd_nextto_goodpos (trap.c 4950-4975) -- pick a random
    goodpos() next to (x, y) for monster ``mon``.  The 8 directions are
    shuffled with C's own ``rn2(i)`` Fisher-Yates and walked in that
    order; the first good square wins (None when there is none).

    C's ``is_u`` arm (crawl_destination, the hero's own case) is not
    ported: the only caller is place_worm_tail_randomly's worm.
    """
    from .place import goodpos  # local import: place imports this module's peer

    dirs = list(range(N_DIRS))
    for i in range(N_DIRS, 0, -1):
        j = rng.rn2(i)
        dirs[j], dirs[i - 1] = dirs[i - 1], dirs[j]
    for k in dirs:
        nx = x + _XDIR[k]
        ny = y + _YDIR[k]
        if goodpos(world, rng, world.map, mon.lev, (nx, ny), mon.mdata, 0):
            return (nx, ny)
    return None


def place_worm_tail_randomly(
    world: "World", worm: "Monster", x: int, y: int, rng
) -> None:
    """C: place_worm_tail_randomly (worm.c 737-792) -- place a worm tail
    somewhere on the level behind the head.  The walk essentially
    reverses the order of the wsegs from head to tail while placing
    them (C's own comment); the tail is truncated when no square is
    left for the rest of it.
    """
    slot = world.worms[worm.wormno]
    wnum = worm.wormno
    curr = slot.tail
    ox, oy = x, y

    if wnum and (slot.tail is None or slot.head is None):
        return  # C: impossible("wormno is set without a tail!")

    if slot.tail is slot.head:
        # single segment, co-located with the worm; C's impossible()
        # check for a stray square is the port's silent re-park.
        if curr is not None:
            curr.wx, curr.wy = worm.pos
        return

    assert slot.head is not None and curr is not None
    # remove the head segment from the map in case we end up calling
    # toss_wsegs(); if it doesn't get tossed, it becomes the final tail
    # segment and gets new coordinates
    slot.head.wx = 0
    slot.head.wy = 0

    new_tail = curr
    slot.head = curr
    curr = curr.nseg
    new_tail.nseg = None
    new_tail.wx = x
    new_tail.wy = y

    while curr is not None:
        got = _rnd_nextto_goodpos(world, rng, worm, ox, oy)
        if got is not None:
            nx, ny = got
            curr.wx = ox = nx
            curr.wy = oy = ny
            slot.tail = curr
            curr = curr.nseg
            slot.tail.nseg = new_tail
            new_tail = slot.tail
            newsym(world, (nx, ny))
        else:
            # Oops.  Truncate because there is no place for the rest.
            toss_wsegs(world, curr, False)
            curr = None


# ============================================================
# size_wseg / count_wsegs
# ============================================================


def size_wseg(world: "World", worm: "Monster") -> int:
    """C: size_wseg (worm.c 826-830) -- the memory figure ``#stats``
    prints: the segment count times C's ``sizeof(struct wseg)``."""
    return count_wsegs(world, worm) * _WSEG_SIZE


def count_wsegs(world: "World", mtmp: "Monster") -> int:
    """C: count_wsegs (worm.c 835-846) -- the number of segments that a
    worm has.  C starts from ``wtails[wnum]->nseg``, so the count is
    the chain's length MINUS the tail node (the tail's own node is the
    list head, and create_worm_tail makes wseg_count + 1 of them, so
    the pair is consistent)."""
    i = 0
    if mtmp.wormno:
        slot = world.worms[mtmp.wormno]
        curr = slot.tail.nseg if slot.tail is not None else None
        while curr is not None:
            i += 1
            curr = curr.nseg
    return i


# ============================================================
# worm_known / worm_cross / wseg_at
# ============================================================


def worm_known(world: "World", worm: "Monster") -> bool:
    """C: worm_known (worm.c 882-893) -- is any segment of this worm in
    viewing range?  (C's caller must check invisibility and telepathy,
    which should only show the head anyway.)"""
    curr = world.worms[worm.wormno].tail
    while curr is not None:
        if can_see(world, (curr.wx, curr.wy)):
            return True
        curr = curr.nseg
    return False


def worm_cross(world: "World", x1: int, y1: int, x2: int, y2: int) -> bool:
    """C: worm_cross (worm.c 897-942) -- would moving from (x1, y1) to
    (x2, y2) involve passing between two consecutive segments of the
    same worm?

    Only a diagonal step can: the two squares it clips are (x1, y2)
    and (x2, y1), and they only lie on a worm if the SAME monster
    stands on both -- then the two are consecutive iff the chain links
    them (C's comment at 933-934).
    """
    if distmin((x1, y1), (x2, y2)) != 1:
        return False  # C: impossible("worm_cross checking for non-adjacent ...")
    if x1 == x2 or y1 == y2:
        return False
    worm = world.monster_at((x1, y2))
    if worm is None or world.monster_at((x2, y1)) is not worm:
        return False
    curr = world.worms[worm.wormno].tail
    while curr is not None:
        wnxt = curr.nseg
        if wnxt is None:
            return False  # no next segment; can't continue
        if curr.wx == x1 and curr.wy == y2:
            return bool(wnxt.wx == x2 and wnxt.wy == y1)
        if curr.wx == x2 and curr.wy == y1:
            return bool(wnxt.wx == x1 and wnxt.wy == y2)
        curr = wnxt
    return False  # C: "should never reach here..."


def wseg_at(world: "World", worm: Optional["Monster"], x: int, y: int) -> int:
    """C: wseg_at (worm.c 945-965) -- the index number of the worm's
    segment standing on (x, y) (0 when the worm is not what is there,
    or has no segment there)."""
    res = 0
    if worm is not None and worm.wormno and world.monster_at((x, y)) is worm:
        i = 0
        curr = world.worms[worm.wormno].tail
        while curr is not None:
            if curr.wx == x and curr.wy == y:
                break
            i += 1
            curr = curr.nseg
        n = i
        while curr is not None:
            n += 1
            curr = curr.nseg
        res = n - i
    return res


# ============================================================
# The level-flip transforms and redraw_worm
# ============================================================


def flip_worm_segs_vertical(
    world: "World", worm: "Monster", miny: int, maxy: int
) -> None:
    """C: flip_worm_segs_vertical (worm.c 967-976) -- the level flip's
    y mirror for a worm's segments."""
    curr = world.worms[worm.wormno].tail
    while curr is not None:
        curr.wy = maxy - curr.wy + miny
        curr = curr.nseg


def flip_worm_segs_horizontal(
    world: "World", worm: "Monster", minx: int, maxx: int
) -> None:
    """C: flip_worm_segs_horizontal (worm.c 978-987) -- the level
    flip's x mirror for a worm's segments."""
    curr = world.worms[worm.wormno].tail
    while curr is not None:
        curr.wx = maxx - curr.wx + minx
        curr = curr.nseg


def redraw_worm(world: "World", worm: "Monster") -> None:
    """C: redraw_worm (worm.c 989-998) -- newsym every segment."""
    curr = world.worms[worm.wormno].tail
    while curr is not None:
        newsym(world, (curr.wx, curr.wy))
        curr = curr.nseg


# ============================================================
# The deferred halves (each has a ledger row in the module docstring)
# ============================================================


def sanity_check_worm(world: "World", worm: "Monster") -> None:
    """C: sanity_check_worm (worm.c 638-678) -- the debug sanity check
    (called from mon_sanity_check, mon.c 3750).

    STUB: every arm reports through ``impossible()``, which the port
    does not have; see the module's ledger row.
    """
    del world, worm


def wormno_sanity_check(world: "World") -> None:
    """C: wormno_sanity_check (worm.c 681-703) -- the debug sanity check
    over every wormno slot.

    STUB: every arm reports through ``impossible()``; see the module's
    ledger row.
    """
    del world


__all__ = [
    "MHPMAX",
    "N_DIRS",
    "count_wsegs",
    "cutworm",
    "detect_wsegs",
    "flip_worm_segs_horizontal",
    "flip_worm_segs_vertical",
    "get_wormno",
    "initworm",
    "place_worm_tail_randomly",
    "place_wsegs",
    "redraw_worm",
    "remove_worm",
    "sanity_check_worm",
    "see_wsegs",
    "size_wseg",
    "toss_wsegs",
    "worm_at",
    "worm_cross",
    "worm_known",
    "worm_move",
    "worm_nomove",
    "wormgone",
    "wormhitu",
    "wormno_sanity_check",
    "wseg_at",
]
