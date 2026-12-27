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
  - level_tele's controlled-destination TEXT prompt (1190-1291) is
    PORTED (PLAN-ITEMS phase P): ``teleport_control_prompt`` is the
    pure gate, the front-end asks the getlin question
    (``ui.prompts.text_question``) and the answer rides
    ``TeleportCommand.destination`` down; the wizard menu, the "*" /
    "Oops..." answers, the "Go to Nowhere" suicide arm and the retry
    loop's second-pass suffix are named skips at the site.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import Event, MessageEvent
from .hack import nomul_zero
from .hacklib import distmin, is_blind, is_confused, is_hallucinating, is_stunned
from .events import TrapDestroyedEvent
from .place import GP_ALLOW_U, GP_CHECKSCARY, enexto, goodpos
from .types import DLevel, Monster, Pos, TerrainType, TrapType, World, you


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1 (the house duck-typed adapter)."""
    return rng.randint(0, n - 1)


def _atoi(text: str) -> int:
    """C: atoi -- the leading integer of the getlin answer, 0 when
    there is none (C's atoi stops at the first non-digit; a leading
    '-' is kept, teleport.c 1249's digit(buf[1]) test)."""
    text = text.strip()
    if not text:
        return 0
    sign = 1
    if text[0] in "+-":
        sign = -1 if text[0] == "-" else 1
        text = text[1:]
    digits = ""
    for ch in text:
        if ch.isdigit():
            digits += ch
        else:
            break
    return sign * int(digits) if digits else 0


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


# ============================================================
# The hero teleport half (Wave 204)
# ============================================================

# C: hack.h 1222-1226 -- collect_coords' cc_flags.
CC_INCL_CENTER = 0x01
CC_UNSHUFFLED = 0x02
CC_RING_PAIRS = 0x04
CC_SKIP_MONS = 0x08
CC_SKIP_INACCS = 0x10

# C: hack.h 1441-1443 -- teleds' teleds_flags.
TELEDS_NO_FLAGS = 0
TELEDS_ALLOW_DRAG = 1
TELEDS_TELEPORT = 2


def _has_prop(world: World, mon: Monster, name: str) -> bool:
    """C: hasprop(prop) -- the property query of core.props, by name."""
    from .objects import Prop
    from .props import has_property

    return has_property(world, mon, getattr(Prop, name))


def teleport_control_prompt(world: World) -> Optional[str]:
    """C: teleport.c#level_tele (1190) -- the Teleport_control gate of
    the controlled level-teleport prompt, or None when the hero cannot
    choose the destination.

    C's gate: ``(Teleport_control && !Stunned) || wizard`` -- the port
    has no wizard mode, so the arm is the intrinsic half.  A PURE
    helper the front-ends call before asking the TEXT question (the
    ``scrolltele_prompt`` precedent), so both ask the same line; the
    getlin answer rides ``TeleportCommand.destination`` down to
    level_tele.  C's prompt line is teleport.c 1194's qbuf."""
    hero = world.hero
    if not (_has_prop(world, hero, "TELEPORT_CONTROL") and not is_stunned(hero)):
        return None
    return "To what level do you want to teleport?"


def lev_by_name(world: World, name: str) -> int:
    """C: dungeon.c#lev_by_name (2108-2181) -- the level a typed name
    names, as an absolute depth, or 0 for "no such level".

    The ported subset: the special-level name match (find_level's
    proto walk, 2145) and the branch-name match (find_branch's walk,
    2158-2160, through the port's branch records).  The mapseen
    annotations (2121-2123), the "the X level" / "gehennom" / "delphi"
    rewrites (2126-2141) and the VISITED gate (2147-2152) are named
    skips -- the port has no mapseen, no level names beyond the proto,
    and no forgotten-level state.

    SKIP: dungeon.c 2121-2123 -- needs mapseen -- lev_by_name's custom level annotations (find_mapseen_by_str)
    SKIP: dungeon.c 2126-2141 -- needs levname -- lev_by_name's "the X level" / gehennom / delphi name rewrites
    SKIP: dungeon.c 2147-2152 -- needs visited-levels -- lev_by_name's VISITED gate (svl.level_info flags)
    SKIP: dungeon.c 2162-2176 -- needs branch-visited -- lev_by_name's branch-name arm's VISITED gate
    """
    from .dungeon import find_level

    # the special-level name (C's find_level(nam), 2145): the proto walk
    tl = find_level(world, name.lower())
    if tl is not None:
        return _depth(world, DLevel(dnum=tl.dnum, dlevel=tl.dlevel))
    # the branch name (C's find_branch, 2158-2160): the port's branch
    # records carry the name; the "X to Y" suffix arm (2159-2160) is
    # the same walk on the tail
    for br in world.branches:
        if name.lower() == br.name.lower():
            # C's find_branch(nam) + lev_by_name's dlev: the branch's
            # OWN level (the end2 side -- what "Gnomish Mines" means to
            # the player), not the parent's end1
            return _depth(world, DLevel(dnum=br.dnum2, dlevel=br.dlevel2))
        if " to " in name.lower():
            head, _, tail = name.lower().partition(" to ")
            if head == br.name.lower() and tail == br.chainlevel.lower():
                return _depth(world, DLevel(dnum=br.dnum2, dlevel=br.dlevel2))
    return 0


def get_level(world: World, levnum: int) -> DLevel:
    """C: dungeon.c#get_level (1812-1856) -- the (dnum, dlevel) pair an
    absolute depth names.

    The ported subset: the same-dungeon case (the depth is within the
    current dungeon's range) and the beyond-the-bottom clamp (C 1823-
    1825).  The branch-up trace (C 1828-1841: walk the parents until
    the depth is inside one) is a named skip -- the port's demo world
    has one dungeon and the branch chain is phase 8's; a depth above
    the current dungeon's bottom clamps to its last level, as C's
    ``levnum > ... num_dunlevs - 1`` arm does.

    SKIP: dungeon.c 1828-1841 -- needs branch-walk -- get_level's parent-dungeon trace (the branch-up walk to a dungeon that contains the depth)
    """
    dnum = world.uz.dnum
    if levnum <= 0:
        # C 1820-1822: can only happen in the endgame; the port keeps
        # the hero's own dlevel (the named-skip arm)
        return DLevel(dnum=dnum, dlevel=world.uz.dlevel)
    if world.dungeons and 0 <= dnum < len(world.dungeons):
        dgn = world.dungeons[dnum]
        bottom = dgn.depth_start + dgn.num_dunlevs - 1
        if levnum > bottom:
            # C 1823-1825: beyond the end of the dungeon, jump to the
            # last level
            return DLevel(dnum=dnum, dlevel=dgn.num_dunlevs)
        if levnum < dgn.depth_start:
            # C 1828-1841: the parent trace is a named skip; the depth
            # is below this dungeon, so it stays in it (C would walk up)
            return DLevel(dnum=dnum, dlevel=1)
        return DLevel(dnum=dnum, dlevel=levnum - dgn.depth_start + 1)
    # the demo world: no topology rows, dnum 0 IS the main dungeon
    return DLevel(dnum=dnum, dlevel=levnum)


def _mon_at(world: World, pos: Pos) -> Optional[Monster]:
    """C: m_at -- the monster on ``pos`` (C's monster list never holds
    the hero; the port's monster_at_lev scans world.actors, so the
    hero answer is filtered out)."""
    mon = world.monster_at_lev(world.lev, pos)
    if mon is not None and mon.is_hero:
        return None
    return mon


def _in_endgame(world: World) -> bool:
    """C: In_endgame -- the Elemental Planes (core.dungeon)."""
    from .dungeon import in_endgame

    return in_endgame(world)


def _in_sokoban(world: World) -> bool:
    """C: In_sokoban -- SofSokoban's dungeon (core.dungeon)."""
    from .dungeon import in_sokoban

    return in_sokoban(world)


def noteleport_level(world: World, mon: Monster) -> bool:
    """C: teleport.c#noteleport_level (30-47) -- is teleporting
    prevented on this level for ``mon``?

    The live subset: the level's noteleport flag, which a covetous
    monster bypasses (C's is_covetous).  The demon-court blockade
    (C's m_blocks_teleporting fmon walk) and the wand-of-stasis field
    are named skips.

    SKIP: teleport.c 33-35 -- needs noteleport -- noteleport_level's demon-court blockade (the m_blocks_teleporting fmon walk)
    SKIP: teleport.c 43-44 -- needs noteleport -- noteleport_level's wand-of-stasis field (svl.level.flags.stasis_until)
    """
    from .mondata import is_covetous

    if world.map.flags.noteleport and not (
        mon.mdata is not None and is_covetous(mon.mdata)
    ):
        return True
    return False


def tele_restrict(world: World, mon: Monster) -> Tuple[bool, List[Event]]:
    """C: teleport.c#tele_restrict (1949-1959) -- the noteleport gate
    with its "A mysterious force prevents %s from teleporting!" line.

    Returns (restricted, events) -- C's boolean plus the line."""
    from .vision import can_see

    if noteleport_level(world, mon):
        events: List[Event] = []
        if can_see(world, mon.pos):
            events.append(
                MessageEvent(
                    f"A mysterious force prevents {mon.name} from teleporting!"
                )
            )
        return True, events
    return False, []


def tele_jump_ok(world: World, x1: int, y1: int, x2: int, y2: int) -> bool:
    """C: teleport.c#tele_jump_ok (386-417) -- the teleport-region
    restriction boxes.

    A levregion's delarea is the area teleporting may not cross: from
    inside the box to outside, or outside to inside, is refused.  The
    boxes are C's svd.dndest / svu.updest nlx..nhy pairs (the port's
    Map.dndest_nogo / updest_nogo); a 0 first coordinate is C's "no
    box" (nlx == 0)."""
    m = world.map
    if not (1 <= x2 < m.width and 0 <= y2 < m.height):
        return False
    for nogo in (m.dndest_nogo, m.updest_nogo):
        if nogo[0] > 0:
            inside1 = nogo[0] <= x1 <= nogo[2] and nogo[1] <= y1 <= nogo[3]
            inside2 = nogo[0] <= x2 <= nogo[2] and nogo[1] <= y2 <= nogo[3]
            if inside1 != inside2:
                return False
    return True


def teleok(world: World, rng, x: int, y: int, trapok: bool) -> bool:
    """C: teleport.c#teleok (420-445) -- may the hero teleport to
    (x, y)?

    The trap gate (a vibrating square is not a real trap; a pit or a
    hole is allowed while levitating or flying), then goodpos for the
    hero: C passes &gy.youmonst, which may stay on its own square
    (GP_ALLOW_U) and refuses one holding a monster (C's m_at test).
    Then tele_jump_ok; C's in_out_region gate is a named skip.

    SKIP: teleport.c 442-443 -- needs region -- teleok's in_out_region gate
    """
    from . import traps as _traps

    hero = world.hero
    if not trapok:
        trap = _traps.t_at(world, (x, y))
        if trap is None:
            trapok = True
        elif trap.trap_type is TrapType.VIBRATING_SQUARE:
            trapok = True
        elif trap.trap_type in (
            TrapType.PIT,
            TrapType.SPIKED_PIT,
            TrapType.HOLE,
            TrapType.TRAPDOOR,
        ) and (
            _has_prop(world, hero, "LEVITATION") or _has_prop(world, hero, "FLYING")
        ):
            trapok = True
        if not trapok:
            return False
    if not goodpos(world, rng, world.map, hero.lev, (x, y), hero.mdata, GP_ALLOW_U):
        return False
    if _mon_at(world, (x, y)) is not None:
        return False
    if not tele_jump_ok(world, hero.pos[0], hero.pos[1], x, y):
        return False
    return True


def collect_coords(
    world: World,
    rng,
    cx: int,
    cy: int,
    maxradius: int,
    cc_flags: int,
    filt=None,
) -> List[Pos]:
    """C: teleport.c#collect_coords (578-713) -- collect coordinates in
    expanding rings around (cx, cy).

    The flags: CC_INCL_CENTER starts at ring 0; CC_UNSHUFFLED keeps the
    collection order; CC_RING_PAIRS shuffles odd/even ring pairs
    together; CC_SKIP_MONS rejects a square with a monster (C's m_at);
    CC_SKIP_INACCS rejects !ZAP_POS (a wall or rock).

    The shuffle is C's loop: while n > 1, k = rn2(n), swap entry 0
    with entry k (when k is non-zero) and move the front pointer on."""
    m = world.map
    include_cxcy = (cc_flags & CC_INCL_CENTER) != 0
    scramble = (cc_flags & CC_UNSHUFFLED) == 0
    ring_pairs = scramble and (cc_flags & CC_RING_PAIRS) != 0
    skip_mons = (cc_flags & CC_SKIP_MONS) != 0
    skip_inaccessible = (cc_flags & CC_SKIP_INACCS) != 0
    rowrange = (m.height - 1 - cy) if cy < m.height // 2 else cy
    colrange = (m.width - 1 - cx) if cx < m.width // 2 else cx
    k = max(rowrange, colrange)
    maxradius = k if not maxradius else min(maxradius, k)
    out: List[Pos] = []
    n = 0
    for radius in range(0 if include_cxcy else 1, maxradius + 1):
        if not ring_pairs:
            newpass = passend = True
        else:
            # 0 (if include_cxcy) and maxradius override odd/even
            newpass = (radius % 2) != 0 or radius == 0
            passend = (radius % 2) == 0 or radius == maxradius
        if newpass:
            n = 0
        lox, hix = cx - radius, cx + radius
        loy, hiy = cy - radius, cy + radius
        for y in range(max(loy, 0), hiy + 1):
            if y > m.height - 1:
                break
            for x in range(max(lox, 1), hix + 1):
                if x > m.width - 1:
                    break
                if x != lox and x != hix and y != loy and y != hiy:
                    continue  # not any edge of the ring
                if skip_mons and _mon_at(world, (x, y)) is not None:
                    continue
                # C: ZAP_POS(typ) -- typ >= POOL
                if skip_inaccessible and not (
                    m.tile_at((x, y)).typ >= TerrainType.POOL
                ):
                    continue
                if filt is not None and not filt(x, y):
                    continue
                out.append((x, y))
                n += 1
        if scramble and passend:
            pos = len(out) - n
            width = n
            while width > 1:
                kk = _rn2(rng, width)
                if kk:
                    out[pos], out[pos + kk] = out[pos + kk], out[pos]
                pos += 1
                width -= 1
    return out


def safe_teleds(
    world: World, rng, teleds_flags: int = TELEDS_NO_FLAGS
) -> Tuple[bool, List[Event]]:
    """C: teleport.c#safe_teleds (716-770) -- teleport the hero to a
    safe spot.

    40 random tries (rnd(COLNO-1) x rn2(ROWNO) accepted by teleok),
    then the shuffled ring list from collect_coords (CC_RING_PAIRS |
    CC_SKIP_MONS, CC_SKIP_INACCS unless Passes_walls).  The first trap
    square teleok(., TRUE) accepts is remembered as a last resort.

    Returns (ok, events): C's boolean plus the teleds event list."""
    hero = world.hero
    width = world.map.width
    height = world.map.height
    for _ in range(40):
        nux = _rn2(rng, width - 1) + 1  # C: rnd(COLNO - 1)
        nuy = _rn2(rng, height)  # C: rn2(ROWNO)
        if teleok(world, rng, nux, nuy, False):
            return True, teleds(world, rng, nux, nuy, teleds_flags)
    cc_flags = CC_RING_PAIRS | CC_SKIP_MONS
    if not _has_prop(world, hero, "PASSES_WALLS"):
        cc_flags |= CC_SKIP_INACCS
    candy = collect_coords(world, rng, hero.pos[0], hero.pos[1], 0, cc_flags, None)
    from . import traps as _traps

    backupspot: Optional[Pos] = None
    for nux, nuy in candy:
        if teleok(world, rng, nux, nuy, False):
            return True, teleds(world, rng, nux, nuy, teleds_flags)
        if backupspot is None and _traps.t_at(world, (nux, nuy)) is not None:
            if teleok(world, rng, nux, nuy, True):
                backupspot = (nux, nuy)
    if backupspot is not None:
        return True, teleds(world, rng, backupspot[0], backupspot[1], teleds_flags)
    return False, []


def _ball_active(world: World) -> bool:
    """C: ``Punished && uball->where != OBJ_FREE`` -- the ball is on
    the map or in the pack, not off it (unplacebc's OBJ_FREE state is
    the port's "nowhere": no pos and no carrier)."""
    from . import ball as _ball

    if not _ball.punished(world):
        return False
    ball = _ball.current_ball(world)
    return ball is not None and (ball.pos is not None or ball.carrier is not None)


def teleds(
    world: World, rng, nux: int, nuy: int, teleds_flags: int = TELEDS_NO_FLAGS
) -> List[Event]:
    """C: teleport.c#teleds (447-573) -- move the hero to (nux, nuy).

    The direct-mutator shape (like core.stairs.goto_level): the move
    happens here, the returned list holds the messages.

    Live: the ball & chain (C's allow_drag / ball_still_in_range gates,
    drag_ball + move_bc, the unplacebc / placebc pair), the stuck reset
    (C's reset_utrap), the swallowed-hero release (C 488-504: the
    was_swallowed capture before set_ustuck(None), the Punished ball
    re-activation and the C 505-509 placebc tail), the steed following
    (u_on_newpos), the "You materialize in ... location!" line, the
    vision recalc and the spoteffects pickup tail (core.pickup.after_hero_move).

    Named skips: the buried ball (u.utraptype), the mimic hideunder,
    fill_pit, update_player_regions, switch_terrain, nomul(0), the vault
    guard, spoteffects' dotrap / room-entry halves and
    invocation_message.
    """
    from . import ball as _ball
    from .invent import SLT_ENCUMBER, near_capacity

    hero = world.hero
    events: List[Event] = []
    allow_drag = (teleds_flags & TELEDS_ALLOW_DRAG) != 0
    is_teleport = (teleds_flags & TELEDS_TELEPORT) != 0
    oldpos = hero.pos

    # SKIP: teleport.c 456-459 -- needs utrap-type -- teleds' buried-ball unearthed (u.utraptype == TT_BURIEDBALL -> buried_ball_to_punishment)
    ball_active = _ball_active(world)
    if (
        not ball_active
        or near_capacity(hero) > SLT_ENCUMBER
        or distmin(oldpos, (nux, nuy)) > 1
    ):
        allow_drag = False

    ball_still_in_range = False
    if ball_active:
        ball = _ball.current_ball(world)
        if not _ball._carried(hero, ball) and distmin((nux, nuy), _ball._xy(ball)) <= 2:
            ball_still_in_range = True  # don't have to move the ball
        elif not allow_drag:
            _ball.unplacebc(world)  # have to move the ball

    hero.stuck = 0  # C 487: reset_utrap(FALSE)

    from .steed import set_ustuck

    # C 488-489: was_swallowed = u.uswallow; set_ustuck(0) -- the release
    # clears u.ustuck_mid / u.uswallow / u.uswldtim (mon.c 3436-3441)
    was_swallowed = you(hero).uswallow
    set_ustuck(world, None)
    # SKIP: teleport.c 493-496 -- needs hiding -- teleds' mimic hideunder / the m_ap_type reset

    # C 498-504: the swallowed arm -- a Punished hero swallowed while
    # carrying the ball re-activates the chain (the pair rides the
    # 527-528 placebc tail below; C's docrt() is a display no-op)
    if was_swallowed and _ball.punished(world):
        # ball&chain are off map while swallowed: C 500-501
        ball_active = True  # to put chain and non-carried ball on map
        ball_still_in_range = allow_drag = False  # (redundant)

    if ball_active and (ball_still_in_range or allow_drag):
        drag_events, drag = _ball.drag_ball(world, nux, nuy, rng, allow_drag)
        events += drag_events
        if drag.keep_going:
            _ball.move_bc(world, 0, drag.control, drag.ball, drag.chain)
        else:
            # C 513-520: the drag failed -- the pair comes off the map
            ball_active = _ball_active(world)
            if ball_active:
                _ball.unplacebc(world)

    # C 525: u_on_newpos(nux, nuy) -- the hero and the steed
    hero.pos = (nux, nuy)
    from .steed import current_steed

    steed = current_steed(world)
    if steed is not None:
        steed.pos = (nux, nuy)
    # SKIP: teleport.c 526 -- needs boulders -- teleds' fill_pit(u.ux0, u.uy0) (a boulder settling into the pit)
    if ball_active:
        chain = _ball.current_chain(world)
        if chain is not None and chain.pos is None:
            _ball.placebc(world)  # C 527-528
    # SKIP: teleport.c 529 -- needs region -- teleds' update_player_regions
    from .vision import vision_recalc

    vision_recalc(world)
    # C 539: nomul(0) -- the teleport cancels the hero's multi-turn
    # action (core.hack.nomul_zero)
    events += nomul_zero(world)
    if is_teleport:
        where = "the same" if (nux, nuy) == oldpos else "a different"
        events.append(MessageEvent(f"You materialize in {where} location!"))
    # SKIP: teleport.c 551-552 -- needs hero-terrain -- teleds' switch_terrain on a terrain type change
    # SKIP: teleport.c 557-566 -- needs vaults -- teleds' vault_guard / uleftvault alarm
    from .pickup import after_hero_move  # local import: cycle

    events += after_hero_move(world, rng)
    # SKIP: teleport.c 568 -- needs spot-effects -- teleds' spoteffects dotrap / room-entry halves (the pickup half rides)
    return events


def teleport_pet(world: World, mtmp: Monster, force_it: bool) -> bool:
    """C: teleport.c#teleport_pet (785-810) -- may the pet come along?

    Live: a steed never teleports with the hero.  The leash half
    (C's mleashed / get_mleash / the cursed-leash refusal / m_unleash)
    is a named skip -- the port's monsters carry no mleashed state.

    SKIP: teleport.c 793-808 -- needs leash -- teleport_pet's leashed-pet arm (mleashed / get_mleash / m_unleash)
    """
    from .steed import current_steed

    if mtmp is current_steed(world):
        return False
    return True


def tele_to_rnd_pet(world: World, rng) -> List[Event]:
    """C: teleport.c#tele_to_rnd_pet (813-838) -- teleport the hero
    next to a random pet."""
    hero = world.hero
    if noteleport_level(world, hero):
        return []
    pet: Optional[Monster] = None
    cnt = 0
    for m in world.actors.values():
        if m.is_hero or not m.alive or not m.mtame:
            continue
        cnt += 1
        if not _rn2(rng, cnt):
            pet = m
    if pet is not None and not (distmin(hero.pos, pet.pos) <= 1):
        tx = pet.pos[0] + _rn2(rng, 3) - 1
        ty = pet.pos[1] + _rn2(rng, 3) - 1
        if (
            1 <= tx < world.map.width
            and 0 <= ty < world.map.height
            and teleok(world, rng, tx, ty, False)
        ):
            return teleds(world, rng, tx, ty, TELEDS_TELEPORT)
    return []


def tele(world: World, rng) -> List[Event]:
    """C: teleport.c#tele (841-845) -- teleport the hero by some method
    other than the scroll (scrolltele(NULL))."""
    return scrolltele(world, rng, None)


def _uhave_amulet(world: World) -> bool:
    """C: u.uhave.amulet -- the Amulet of Yendor does not exist in the
    port (the endgame is out of scope); the standing False answer."""
    return False


def _on_w_tower_level(world: World) -> bool:
    """C: On_W_tower_level -- the Wizard's tower levels (core.dungeon)."""
    from .dungeon import on_w_tower_level

    return on_w_tower_level(world)


def scrolltele_prompt(world: World, scroll=None) -> Optional[str]:
    """C: scrolltele's controlled-teleport prompt line (teleport.c
    879-882), or None when this teleport is not controllable.

    C's gate (872): Teleport_control or a blessed scroll, and the hero
    not stunned.  The line names the steed when the hero is riding
    (C's ``whobuf``: "you" / "you and the <steed>").  A PURE helper
    the front-ends call before asking the COORD question, so both ask
    the same line (the ``lock.apply_question`` precedent); the
    ``GetposResult`` answer rides ``ReadCommand.coord`` to scrolltele.

    C's ``unconscious()`` guard (874-875) is unported -- the port has
    no unconscious state -- and the wizard override is out of scope.
    """
    hero = world.hero
    controlled = _has_prop(world, hero, "TELEPORT_CONTROL") or (
        scroll is not None and scroll.blessed
    )
    if not (controlled and not is_stunned(hero)):
        return None
    who = "you"
    from .steed import current_steed

    steed = current_steed(world)
    if steed is not None:
        who = f"you and the {steed.name}"
    return f"Where do {who} want to be teleported?"


def scrolltele(world: World, rng, scroll=None, coord=None) -> List[Event]:
    """C: teleport.c#scrolltele (848-915) -- the hero's teleport,
    usually via the scroll of teleportation.

    Live: the noteleport refusal, the Amulet / Wizard's-tower
    disorientation lottery (rn2(3)), the unblinding (make_blinded(0)),
    the controlled teleport (Teleport_control or a blessed scroll, not
    stunned -- the front-end asked through ``scrolltele_prompt`` and
    hands the answer in as ``coord``: an aborted prompt returns
    without teleporting, a teleok square is teleds'd, anything else
    says "Sorry..." and falls to the random teleport; ``coord`` None
    keeps the decision-5 collapse to the random teleport), and the
    random teleport through safe_teleds(TELEDS_TELEPORT).

    Named skips: the learnscroll disclosure, the wizard-mode override
    and C's travelcc pre-suggested cursor square (887-891).

    SKIP: teleport.c 856-858 -- needs scroll-discovery -- scrolltele's learnscroll(scroll) disclosure (both arms)
    """
    hero = world.hero
    if noteleport_level(world, hero):
        return [MessageEvent("A mysterious force prevents you from teleporting!")]
    # C 862-863: a blind hero is unblinded (make_blinded(0L, FALSE))
    if is_blind(hero):
        hero.blind = 0
    if (_uhave_amulet(world) or _on_w_tower_level(world)) and not _rn2(rng, 3):
        return [MessageEvent("You feel disoriented for a moment.")]
    events: List[Event] = []
    # C 872-905: the controlled teleport -- the COORD answer the
    # front-end asked (scrolltele_prompt; coord None keeps the
    # collapse to the random teleport below)
    if coord is not None and scrolltele_prompt(world, scroll) is not None:
        if coord.result < 0:
            # C 892-893: an aborted getpos aborts the teleport
            return events
        if teleok(world, rng, coord.x, coord.y, False):
            # C 896-901: teleok -- teleds(cc.x, cc.y, TELEDS_TELEPORT)
            return teleds(world, rng, coord.x, coord.y, TELEDS_TELEPORT)
        # C 903: the square teleok refused
        events.append(MessageEvent("Sorry..."))
    _ok, tel_events = safe_teleds(world, rng, TELEDS_TELEPORT)
    return events + tel_events


def tele_trap(world: World, trap, rng) -> List[Event]:
    """C: teleport.c#tele_trap (1491-1535) -- the hero steps onto a
    teleportation trap.

    Live: the In_endgame / Antimagic / noteleport refusal (the "a
    wrenching sensation" line), then the random hero teleport (tele()).

    Named skips: the recurse guard (C's static in_tele_trap -- the
    port's teleds does not re-enter check_traps), the once-only vault
    teleport (trap->once / vault_tele) and the fixed destination
    (trap->teledest -- the port's Trap carries no such field).

    SKIP: teleport.c 1494-1501 -- needs teleport-traps -- tele_trap's in_tele_trap recursion guard (the port's teleds does not re-enter check_traps)
    SKIP: teleport.c 1508-1511 -- needs vaults -- tele_trap's once-only vault teleport (trap->once + vault_tele)
    SKIP: teleport.c 1512-1515 -- needs teleport-traps -- tele_trap's fixed teledest arm (the m_at / enexto / rloc_to dance)
    """
    hero = world.hero
    events: List[Event] = []
    if (
        _in_endgame(world)
        or _has_prop(world, hero, "ANTIMAGIC")
        or noteleport_level(world, hero)
    ):
        # SKIP: teleport.c 1504 -- needs display -- tele_trap's shieldeff(u.ux, u.uy) glyph
        events.append(MessageEvent("You feel a wrenching sensation."))
        return events
    events += tele(world, rng)
    return events


def level_tele_trap(world: World, trap, rng) -> List[Event]:
    """C: teleport.c#level_tele_trap (1537-1571) -- the hero steps onto
    a level teleport trap.

    The port has no trflags (C's intentional VIASITTING / FORCETRAP
    arms are the sitting / forced-trap halves: named skips), so the
    verb is C's walking one ("You step onto a level teleport trap!").
    Then the Antimagic / In_endgame refusal, the trap's destruction,
    level_tele() and the confusion tail.

    SKIP: teleport.c 1543-1547 -- needs trap-type -- level_tele_trap's trflags verb arms (VIASITTING / FORCETRAP -> "trigger")
    """
    hero = world.hero
    events: List[Event] = [MessageEvent("You step onto a level teleport trap!")]
    if _in_endgame(world):
        events.append(MessageEvent("You feel a wrenching sensation."))
        return events
    events.append(TrapDestroyedEvent(trap.id))
    events += level_tele(world, rng)
    if is_hallucinating(hero) or _has_prop(world, hero, "TELEPORT_CONTROL"):
        what = "oriented" if is_hallucinating(hero) else "centered"
        events.append(MessageEvent(f"You briefly feel {what}."))
    else:
        prefix = "even more " if is_confused(hero) else ""
        events.append(MessageEvent(f"You feel {prefix}disoriented."))
    if not _has_prop(world, hero, "TELEPORT_CONTROL"):
        # C: make_confused((HConfusion & TIMEOUT) + 3L, FALSE)
        from .rules import apply_confusion

        events += apply_confusion(world, hero.id, hero.confused + 3)
    return events


def domagicportal(world: World, trap, rng) -> List[Event]:
    """C: teleport.c#domagicportal (1443-1489) -- the hero steps on a
    magic portal.

    Live: the "You activated a magic portal!" line, the 3-turn stun
    and the level change to the trap's dst (core.stairs.goto_level --
    the schedule_goto half is synchronous here, the port's shape).

    SKIP: teleport.c 1469-1472 -- needs sanctum-endgame -- domagicportal's In_endgame amulet check (no amulet; the planes are out of scope)
    """
    from . import stairs
    from .rules import apply_stun

    hero = world.hero
    events: List[Event] = [MessageEvent("You activated a magic portal!")]
    if trap.dst is None:
        return events
    events.append(
        MessageEvent(
            "You feel dizzier." if hero.stunned else "You feel slightly dizzy."
        )
    )
    events += apply_stun(world, hero.id, hero.stunned + 3)
    events += stairs.goto_level(world, trap.dst, False, rng)
    return events


def mtele_trap(world: World, mtmp: Monster, trap, in_sight: bool, rng) -> List[Event]:
    """C: teleport.c#mtele_trap (1962-2002) -- a monster steps onto a
    teleportation trap.

    Live: the noteleport gate, teleport_pet, the random rloc (C's
    RLOC_NONE -- no message) and the in_sight lines.

    SKIP: teleport.c 1979-1980 -- needs vaults -- mtele_trap's once-only vault teleport (mvault_tele)
    SKIP: teleport.c 1981-1990 -- needs teleport-traps -- mtele_trap's fixed teledest arm (trap->teledest)
    """
    from .vision import can_see

    events: List[Event] = []
    if noteleport_level(world, mtmp):
        return events
    if teleport_pet(world, mtmp, False):
        monname = mtmp.name
        events += rloc(world, mtmp, rng, msg=False)
        if in_sight:
            if can_see(world, mtmp.pos):
                events.append(MessageEvent(f"{monname} seems disoriented."))
            else:
                events.append(MessageEvent(f"{monname} suddenly disappears!"))
    return events


def _depth(world: World, lev: DLevel) -> int:
    """C: depth(&lev) (dungeon.c 1441-1445) -- the topology answer, or
    the plain dlevel when the world carries no topology (the demo
    world: dnum 0 IS the main dungeon)."""
    if world.dungeons and 0 <= lev.dnum < len(world.dungeons):
        return world.dungeons[lev.dnum].depth_start + lev.dlevel - 1
    return lev.dlevel


def _dunlevs(world: World, lev: DLevel) -> int:
    """C: dunlevs_in_dungeon -- the topology's num_dunlevs (the demo
    world answers its max_lev)."""
    if world.dungeons and 0 <= lev.dnum < len(world.dungeons):
        return world.dungeons[lev.dnum].num_dunlevs
    return world.max_lev


def _is_botlevel(world: World, lev: DLevel) -> bool:
    """C: Is_botlevel (dungeon.c 1654-1657)."""
    if world.dungeons and 0 <= lev.dnum < len(world.dungeons):
        return lev.dlevel == world.dungeons[lev.dnum].num_dunlevs
    return lev.dlevel >= world.max_lev


def _rnd(rng, n: int) -> int:
    """C rnd(n): 1..n (the house duck-typed adapter)."""
    return _rn2(rng, n) + 1


def _single_level_branch(world: World) -> bool:
    """C: single_level_branch (dungeon.c 1978-1985) = Is_knox.  The
    port has no Knox branch (a named skip in core.dungeon), so the
    answer is False."""
    return False


def random_teleport_level(world: World, rng) -> int:
    """C: teleport.c#random_teleport_level (2190-2258) -- an absolute
    depth for an involuntary level teleport.

    The rn2(5) early-out returns the current depth; then the range is
    the current dungeon's depths.

    SKIP: teleport.c 2218-2227 -- needs quests -- random_teleport_level's In_quest range arm (qlocate_level / dunlev_reached)
    SKIP: teleport.c 2233-2234 -- needs sanctum-endgame -- random_teleport_level's Inhell uninvoked Sanctum clamp (u.uevent.invoked)
    """
    cur_depth = _depth(world, world.uz)
    if not _rn2(rng, 5) or _single_level_branch(world) or _in_endgame(world):
        return cur_depth
    min_depth = 1
    depth_start = (
        world.dungeons[world.uz.dnum].depth_start
        if world.dungeons and 0 <= world.uz.dnum < len(world.dungeons)
        else 0
    )
    max_depth = _dunlevs(world, world.uz) + (depth_start - 1)
    # C: rn2(cur_depth + 3 - min_depth) + min_depth, then skip cur_depth
    nlev = _rn2(rng, cur_depth + 3 - min_depth) + min_depth
    if nlev >= cur_depth:
        nlev += 1
    if nlev > max_depth:
        nlev = max_depth
        if _is_botlevel(world, world.uz):
            nlev -= _rnd(rng, 3)
    if nlev < min_depth:
        nlev = min_depth
        if nlev == cur_depth:
            nlev += _rnd(rng, 3)
            if nlev > max_depth:
                nlev = max_depth
    return nlev


def level_tele(world: World, rng, destination: Optional[str] = None) -> List[Event]:
    """C: teleport.c#level_tele (1164-1441) -- teleport the hero to
    another level.

    The subset: the amulet / endgame / Sokoban disorientation gate, the
    controlled destination (the Teleport_control TEXT prompt --
    ``destination`` is C's getlin answer, the front-end asked through
    ``teleport_control_prompt``; None keeps the random arm), the random
    destination (random_teleport_level), the "shudder for a moment"
    arm, the depth -> d_level translation (get_level) and the level
    change (core.stairs.goto_level at_stairs=False).

    The controlled arm's named skips: the wizard menu (C 1216-1246,
    print_dungeon), the "*" random-destination answer (C 1204-1205),
    the confused "Oops..." lottery (C 1206-1207 -- rnl(5), no port
    luck), the "Go to Nowhere" suicide arm (C 1253-1269), the Knox
    stay-put arm (C 1273-1276 -- the port has no Knox), the In_quest
    depth shift (C 1289-1291) and the retry loop's second-pass prompt
    suffix (C 1201-1205 -- the port asks once).

    Named skips: the heaven arms (newlev < 0), the invocation / quest /
    medusa / endgame destination fixups, next_to_u and the buried-ball
    tail.
    """
    from . import stairs

    if _uhave_amulet(world) or _in_endgame(world) or _in_sokoban(world):
        return [MessageEvent("You feel very disoriented for a moment.")]
    # C 1190-1291: the controlled destination -- the front-end asked
    # the TEXT question (teleport_control_prompt) and hands the getlin
    # answer in as `destination`.  C's own loop reads the line, matches
    # it (lev_by_name, then atoi) and re-asks on a miss; the port asks
    # once and falls to the random arm on a miss (the retry loop's
    # second-pass suffix and the "*" / "Oops..." answers are named
    # skips above).
    if destination is not None:
        newlev = lev_by_name(world, destination)
        if newlev == 0:
            newlev = _atoi(destination)
        if newlev != 0:
            # C 1417: get_level(&newlevel, newlev) -- the depth -> pair
            target = get_level(world, newlev)
            # SKIP: teleport.c 1301-1302 -- needs utrap-type -- level_tele's buried-ball unearthed
            # SKIP: teleport.c 1304-1307 -- needs leash -- level_tele's next_to_u gate
            # SKIP: teleport.c 1325-1361 -- needs lifesaving -- level_tele's heaven arms (newlev < 0: the death / escape_by_flying ladder)
            # SKIP: teleport.c 1388-1424 -- needs quests -- level_tele's destination fixups (medusa find_hell / quest clamp / invocation clamp)
            return stairs.goto_level(world, target, False, rng)
    newlev = random_teleport_level(world, rng)
    if newlev == _depth(world, world.uz):
        return [MessageEvent("You shudder for a moment.")]
    # SKIP: teleport.c 1301-1302 -- needs utrap-type -- level_tele's buried-ball unearthed
    # SKIP: teleport.c 1304-1307 -- needs leash -- level_tele's next_to_u gate
    # SKIP: teleport.c 1308-1319 -- needs sanctum-endgame -- level_tele's In_endgame destination arm
    # SKIP: teleport.c 1325-1361 -- needs lifesaving -- level_tele's heaven arms (newlev < 0: the death / escape_by_flying ladder)
    # SKIP: teleport.c 1388-1424 -- needs quests -- level_tele's destination fixups (medusa find_hell / quest clamp / invocation clamp / get_level)
    target = get_level(world, newlev)
    return stairs.goto_level(world, target, False, rng)


def dotele(
    world: World,
    rng,
    break_the_rules: bool = False,
    destination: Optional[str] = None,
    trigger: Optional[bool] = None,
) -> List[Event]:
    """C: teleport.c#dotele (1033-1162) -- the #teleport command.

    The live subset: the Trap under the hero (C's t_at / tseen gate:
    the teleport trap's "You jump onto the teleportation trap." line
    and the level teleporter's "Trigger it?" y_n -- ``trigger`` is C's
    answer, the front-end asked it; None keeps the fall-through to the
    horizontal teleport), the Teleportation intrinsic gate (C's "You
    are not able to teleport at will."), the hunger / strength /
    energy refusals, the energy cost, then the controlled level
    teleport (``destination`` is C's getlin answer, the front-end asked
    through ``teleport_control_prompt``; None keeps the horizontal
    teleport) and the morehungry(100) tail.

    Named skips: the spell arm (C's castit / spelleffects(
    SPE_TELEPORT_AWAY)), the vault teleport's once-only line (C
    1056-1063 -- the port's Trap carries no ``once`` field) and the
    trap's fixed destination (no port state), and check_capacity.

    SKIP: teleport.c 1076-1142 -- needs spells -- dotele's teleport-away spell arm (castit -> spelleffects(SPE_TELEPORT_AWAY))
    SKIP: teleport.c 1056-1063 -- needs vault-teleport -- dotele's "This is a vault teleport, usable once only." prompt arm
    """
    from . import traps as _traps
    from .hunger import morehungry
    from .rules import current_ability

    hero = world.hero
    events: List[Event] = []
    trap = _traps.t_at(world, hero.pos)
    if trap is not None and not trap.seen:
        trap = None
    if trap is not None:
        if trap.trap_type is TrapType.LEVEL_TELEPORTER:
            # C 1046-1053: the "There is a level teleporter here.
            # Trigger it?" y_n -- the front-end asked it (``trigger``);
            # 'y' runs level_tele_trap (FORCETRAP), anything else
            # falls through to the normal horizontal teleport
            if trigger:
                # C 1048: level_tele_trap(trap, FORCETRAP) -- the trap
                # is destroyed inside it (the TrapDestroyedEvent), and
                # the FORCETRAP "trigger" verb arm is the named skip
                # above (the port keeps the walking verb)
                events += level_tele_trap(world, trap, rng)
                return events
            trap = None
        elif trap.trap_type is TrapType.TELEPORTATION:
            events.append(MessageEvent("You jump onto the teleportation trap."))
        else:
            trap = None
    if trap is None and not break_the_rules:
        if not _has_prop(world, hero, "TELEPORT"):
            # C 1074-1087: the Teleportation intrinsic gate
            return [MessageEvent("You are not able to teleport at will.")]
        # C 1098-1121: the energy / hunger / strength gates
        energy = 5 * 10  # C: 5 * spellev(SPE_TELEPORT_AWAY)
        if you(hero).uhunger <= 10:
            events.append(MessageEvent("You are too weak from hunger to teleport."))
            return events
        if current_ability(hero, "str") < 4:
            events.append(MessageEvent("You lack the strength to teleport."))
            return events
        if energy > you(hero).uen:
            events.append(MessageEvent("You lack the energy to teleport."))
            return events
        you(hero).uen -= energy  # C 1140
    if destination is not None and teleport_control_prompt(world) is not None:
        # C 1190-1291 via level_tele: the controlled level teleport
        events += level_tele(world, rng, destination)
        if trap is None:
            events += morehungry(world, hero.id, 100, rng)
        return events
    events += tele(world, rng)
    if trap is None:
        events += morehungry(world, hero.id, 100, rng)
    return events


def u_teleport_mon(
    world: World, mtmp: Monster, give_feedback: bool, rng
) -> Tuple[bool, List[Event]]:
    """C: teleport.c#u_teleport_mon (2261-2292) -- the hero teleports a
    monster (a wand of teleportation, the spell of teleport away).

    Live: the priest-in-temple refusal, the engulfing_u arm (Wave 254:
    the engulfer holding the hero is itself teleported away -- C 2278:
    "You are no longer inside the <name>!" then unstuck(mtmp), then
    rloc; C's m_into_limbo fallback is the port's standing no-limbo
    reduction -- the monster keeps its square), the control-teleport /
    rider arm (rn2(13) then enexto next to the hero), else rloc.
    Returns (ok, events) -- C's boolean plus the messages.

    SKIP: teleport.c 2269-2273 -- needs noteleport -- u_teleport_mon's stasis field gate (svl.level.flags.stasis_until)
    """
    from .mondata import M1_TPORT_CNTRL, is_rider

    events: List[Event] = []
    if mtmp.ispriest:
        room = world.map.room_at(mtmp.pos)
        if room is not None and room.rtype.name == "TEMPLE":
            if give_feedback:
                events.append(MessageEvent(f"{mtmp.name} resists your magic!"))
            return False, events
    # C 2278-2283: the engulfer holding the hero right now (Wave 254)
    from .monmove import _engulfing_u  # local import: cycle breaker

    if _engulfing_u(world, mtmp) and noteleport_level(world, mtmp):
        # C's mon_nam(): "the <name>" for a monster (steed._mon_nam)
        from .steed import _mon_nam  # local import: no cycle

        if give_feedback:
            events.append(MessageEvent(f"You are no longer inside {_mon_nam(mtmp)}!"))
        from .steed import unstuck  # local import: no cycle

        unstuck(world, mtmp)  # C's draw-free tail (rng=None keeps the
        # re-hold cooldown die unspent -- the hero's expulsion)
        events += rloc(world, mtmp, rng, msg=True)
        # C 2282-2283: if (!rloc(...)) m_into_limbo -- the port has no
        # limbo (the standing no-limbo reduction): a failed rloc leaves
        # the engulfer on its square
        return True, events
    ctrl = mtmp.mdata is not None and (
        is_rider(mtmp.mdata) or bool(mtmp.mdata.mflags1 & M1_TPORT_CNTRL)
    )
    if ctrl and _rn2(rng, 13):
        cc = enexto(world, rng, world.map, mtmp.lev, world.hero.pos, mtmp.mdata)
        if cc is not None:
            events += rloc_to(world, mtmp, cc, msg=True)
            return True, events
    before = mtmp.pos
    events += rloc(world, mtmp, rng, msg=True)
    if mtmp.pos == before:
        # C's rloc FALSE (the level is full): no square was found
        return False, events
    return True, events


__all__ = [
    "CC_INCL_CENTER",
    "get_level",
    "lev_by_name",
    "teleport_control_prompt",
    "CC_RING_PAIRS",
    "CC_SKIP_INACCS",
    "CC_SKIP_MONS",
    "CC_UNSHUFFLED",
    "TELEDS_ALLOW_DRAG",
    "TELEDS_NO_FLAGS",
    "TELEDS_TELEPORT",
    "collect_coords",
    "domagicportal",
    "dotele",
    "level_tele",
    "level_tele_trap",
    "mnexto",
    "mtele_trap",
    "noteleport_level",
    "random_teleport_level",
    "rloc",
    "rloc_pos_ok",
    "rloc_to",
    "safe_teleds",
    "scrolltele",
    "tele",
    "tele_jump_ok",
    "tele_restrict",
    "tele_to_rnd_pet",
    "tele_trap",
    "teleds",
    "teleok",
    "teleport_pet",
    "u_teleport_mon",
]
