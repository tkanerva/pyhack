"""Monster teleporting: rloc / rloc_to / mnexto (C: src/teleport.c).

Port of the monster-relocation half of C's teleport.c -- the machinery
the tengu's m_move teleport arm (monmove.c 1843-1851) waits on:

  src/teleport.c  rloc_pos_ok() 1575-1633, rloc_to_core() 1645-1768,
                  rloc_to() 1771-1774, rloc_to_flag() 1777-1783,
                  rloc() 1799-1895, tele_restrict() 1950-1959
  src/mon.c       mnexto() 3963-3991

The placement half (goodpos / enexto / enexto_core) already lives in
core.place; this module is its relocation callers.

Named skips / reductions (each with its C span, per the house rule):

  - rloc's steed head (1808-1811): no steeds (the standing note).
  - rloc's iswiz head (1813-1832) and the wizard-mode ``mon_telecontrol``
    destination chooser of rloc (1834-1842) / mnexto (3982-3987): no
    Wizard-of-Yendor stair machinery, no wizard mode.
  - rloc's 50-draw random phase (1849-1854) is PORTED (``rnd(COLNO-1)``
    x ``rn2(ROWNO)`` -> the port's ``rn2(width - 1)`` x ``rn2(height)``).
    The exhaustive ``collect_coords`` candy fallback (1856-1878) is NOT
    ported: on the port's small demo maps the 50-draw pass either finds
    a square or the level is genuinely full; the full-level case falls
    to C's ``backupcc`` shape -- the port's reduction is a deterministic
    scan of every free floor square (C shuffles its candy list, so the
    two can disagree about WHICH full-level square a monster lands on,
    never about WHETHER one is found).
  - rloc_pos_ok's shopkeeper / priest room-restriction arms
    (1620-1626): no port room state for a teleporting keeper (and the
    port's keepers never teleport -- shk_move / pri_move do not call
    rloc); the ``tele_jump_ok`` arm (1628) is dead (no iron bars).
  - rloc_to_core's worm arms (1675-1676, 1687-1688): no worms.
  - rloc_to_core's u.ustuck arms (1690-1698): the hero is never stuck
    on a monster in the port.
  - rloc_to_core's ``mon_track_clear`` / ``update_monster_region`` /
    ``maybe_unhide_at`` / ``newsym`` / ``set_apparxy`` display and
    region bookkeeping: no tracking state, no regions, no concealment.
  - rloc_to_core's resident-shk angry tail (1739-1740) and the
    shop-bill tail (1748-1759): dead with the room arms above.
  - rloc_to_core's occupation stop (1762-1763): the port's occupation
    is hero-only.
  - rloc_to_core's trapped-monster mintrap tail (1766-1767): the port's
    ``stuck`` counter is not C's ``mtrapped`` flag; a teleported
    monster keeps its counter (named divergence).
  - mnexto's steed head (3967-3972) and ``deal_with_overcrowding``
    (3975-3976 / 3994-4003): no steeds, no endgame / limbo -- mnexto
    that finds no enexto square does NOTHING (the monster keeps its
    square; C would send it into limbo).
  - tele_restrict:
    SKIP: teleport.c 1950-1959 — needs noteleport — tele_restrict (the port's tengu arm reads ``noteleport_level`` as constantly FALSE; C's only live reader is the unicorn avoid arm, dead -- no unicorn levels).
"""

from __future__ import annotations

from typing import List

from .events import Event, MessageEvent
from .hacklib import is_blind
from .place import GP_CHECKSCARY, enexto, goodpos
from .types import Monster, Pos, World


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1 (the house duck-typed adapter)."""
    return rng.randint(0, n - 1)


def rloc_pos_ok(world: World, rng, mon: Monster, pos: Pos) -> bool:
    """C: teleport.c#rloc_pos_ok (1575-1633) -- may ``mon`` arrive at
    ``pos`` via teleport?  The live subset: the ``goodpos`` with
    GP_CHECKSCARY test (the onscary STUB answers False -- nothing is
    scary in the port).  The shopkeeper / priest room arms (1620-1626)
    and ``tele_jump_ok`` (1628) are dead (module docstring)."""
    return goodpos(world, rng, world.map, mon.lev, pos, mon.mdata, GP_CHECKSCARY)


def rloc_to(world: World, mon: Monster, pos: Pos, msg: bool = True) -> List[Event]:
    """C: teleport.c#rloc_to_core (1645-1768) -- move ``mon`` to
    ``pos``, with C's message shape.

    The ``RLOC_MSG`` lines: C prints "<name> vanishes!" when the hero
    spots the monster leaving but NOT its destination (1662-1667), or
    "<name> appears!" with the " next to you" / " close by" suffixes
    (1703-1726) when the hero can spot it after the move; when BOTH
    squares are seeable the combined "vanishes and reappears" line
    (1712-1719) runs instead -- the port carries the closer / farther /
    same-distance suffixes of that arm.  The ``STRAT_APPEARMSG``
    appear-on-arrival state (1654) is dead (nothing sets it).  The
    ``sensemon`` disjunct (1663) is dead (no sense-monster).  C's
    ``canspotmon`` reads the hero's vision through ``can_see`` /
    ``could_see`` (the standing model)."""
    from .vision import can_see, could_see  # local import: the vision edge

    events: List[Event] = []
    if mon.pos == pos:
        # C 1658-1659: "that was easy" -- no move, no message
        return events
    old_pos = mon.pos
    # C 1683: mon_track_clear -- a teleported monster forgets the
    # squares it recently left (the tracking wave, PLAN-TRACK.md)
    from .monmove import mon_track_clear  # local import: cycle breaker

    mon_track_clear(mon)
    name = mon.name
    vanishes = False
    if msg and can_see(world, old_pos):
        if could_see(world, pos):
            # C 1663-1664: telemsg -- the combined line at the end
            vanishes = True
        else:
            # C 1666: "<name> vanishes!" (Monnam: the port's name field
            # already carries the display name)
            events.append(MessageEvent(f"{name} vanishes!"))
    mon.pos = pos
    if msg and can_see(world, pos):
        # C 1703-1726: the appear line (the du suffixes; C's blind arm
        # reads "arrives")
        du = abs(pos[0] - world.hero.pos[0]) + abs(pos[1] - world.hero.pos[1])
        # C 1706: BOLT_LIM * BOLT_LIM -- the 8x8 vision window
        suffix = " next to you" if du <= 2 else " close by" if du <= 64 else ""
        if is_blind(world.hero):
            events.append(MessageEvent(f"{name} arrives{suffix}!"))
        else:
            events.append(MessageEvent(f"{name} appears{suffix}!"))
    elif msg and vanishes:
        # C 1712-1719: the hero saw the monster leave AND can see where
        # it went -- the combined line (the distu comparison; the port
        # reads Manhattan distance, C's distu)
        olddu = abs(old_pos[0] - world.hero.pos[0]) + abs(
            old_pos[1] - world.hero.pos[1]
        )
        du = abs(pos[0] - world.hero.pos[0]) + abs(pos[1] - world.hero.pos[1])
        if du <= 2:
            tail = " next to you"
        elif du <= 64:
            tail = " close by"
        elif du == olddu:
            tail = ""
        elif du < olddu:
            tail = " closer to you"
        else:
            tail = " farther away"
        events.append(MessageEvent(f"{name} vanishes and reappears{tail}."))
    return events


def rloc(world: World, mon: Monster, rng, msg: bool = True) -> List[Event]:
    """C: teleport.c#rloc (1799-1895) -- relocate ``mon`` to a random
    good square; the events carry C's ``rloc_to_core`` lines.

    The 50-draw random phase (1849-1854), then the full-level fallback
    (the port's deterministic scan of every free floor square -- the
    documented reduction of C's candy shuffle, module docstring).  A
    square C's rloc_pos_ok ACCEPTS may be the monster's own square
    (goodpos answers there); rloc_to's 1658 same-square test then makes
    the move a no-op -- the port keeps that shape (the phase draws and
    the move is easy).  C's FALSE return (1884-1889, the level full)
    is the empty event list -- the caller's business."""
    width = world.map.width
    height = world.map.height
    for _ in range(50):
        x = _rn2(rng, width - 1) + 1  # C: rnd(COLNO - 1) -- 1..COLNO-1
        y = _rn2(rng, height)
        cand = (x, y)
        if rloc_pos_ok(world, rng, mon, cand):
            return rloc_to(world, mon, cand, msg)
    # the full-level fallback: every free floor square (C's candy list
    # stand-in -- deterministic order, the documented reduction)
    for cand in world.map.floor_tiles():
        if cand == mon.pos:
            continue
        if rloc_pos_ok(world, rng, mon, cand):
            return rloc_to(world, mon, cand, msg)
    # C 1884-1889: no acceptable square -- FALSE, no move, no message
    return []


def mnexto(world: World, mon: Monster, rng, msg: bool = True) -> List[Event]:
    """C: mon.c#mnexto (3963-3991) -- move ``mon`` next to the hero.

    C's ``enexto`` around the hero (the port's ``enexto`` at the hero's
    square) then ``rloc_to_flag`` (the port's ``rloc_to``).  The steed
    head (3967-3972) is dead and ``deal_with_overcrowding``
    (3975-3976) reduces to doing NOTHING (no limbo -- the monster keeps
    its square, the documented reduction)."""
    hero = world.hero
    spot = enexto(world, rng, world.map, mon.lev, hero.pos, mon.mdata)
    if spot is None:
        # C: deal_with_overcrowding -- the port's named reduction
        return []
    return rloc_to(world, mon, spot, msg)


__all__ = [
    "mnexto",
    "rloc",
    "rloc_pos_ok",
    "rloc_to",
]
