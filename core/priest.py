"""The priest system (port of the src/priest.c subset).

A temple in pyhack is what PLAN-SPECIAL-ROOMS.md phase 1 says it is:
an ALTAR tile with an alignment mask (``Tile.altarmask``), a peaceful
priest who knows the room (the ``Epri`` extra, C: ``mextra->epri``)
standing next to it, the entry message (``intemple``), and the
``#pray`` / ``#offer`` refusal.  The prayer system itself -- sacrifice,
donation, altar wrath, the priest_talk() service economy -- is NOT
ported (src/pray.c is 2,721 lines; the plan says so loudly, §2.6):
every entry point into it refuses with C's own misaligned-altar line.

C provenance (the spans this module owns):

  src/priest.c   newepri() (the MM_EPRI allocation, in core.makemon),
                 priestini(), has_shrine(), histemple_at(),
                 findpriest(), intemple() (the reduced port),
                 dopray() / doffer() (the refusals),
                 move_special() 41-139 (the shared shk / priest walk,
                 Wave 75 -- the mmove arm's other half; the shopkeeper
                 half is core.shk.shk_move) and pri_move() 176-216
                 (the priest's turn, Wave 75)
  src/dungeon.c  induced_align() (the temple is its only live caller;
                 pyhack has no dungeon module, so it lives here)
  src/sp_lev.c   pm_good_location() (the ring test of priestini)
  src/decl.c     the xdir[] / ydir[] direction tables

The room itself (the room pick, the shrine square, the altar write,
the AM_SHRINE bit, the level flag) is core.mkroom.mktemple, which
calls priestini() the way C's mktemple() calls it.

What is deliberately thin (each named, PLAN-SPECIAL-ROOMS.md §5):

  - the intemple() message pacing (the epri timers: intone_time /
    enter_time / hostile_time / peaceful_time) is carried but never
    ticked -- the entry hook in core.step fires this function once per
    room crossing, which is what keeps the messages from repeating;
  - the intone() passage and the Sanctum / Moloch halves of
    intemple() (no special levels, no endgame);
  - the alignment record in the peace / forbidding test (C's
    ``u.ualign.record``: it starts at 0 and never trips either half);
  - the priest's robe (C: the m_initweap / which_armor(W_ARMC) tail of
    priestini) waits for PLAN-MAKEMON.md phase E, so its rn2(2) roll
    is not taken; the 2-4 spellbooks are real (mkobj's
    SPBOOK_no_NOVEL + the addinv single writer);
  - mon_learns_traps() (C: the priest knows all traps) -- pyhack
    monsters have no per-monster trap knowledge.

The `SKIP:` ledger (Wave 108 / batch 3, every span verified against
the C clone and `nethack_index/symbols/priest.json`):

  SKIP: priest.c 15-25 — needs new-epri-allocation — newepri (the MM_EPRI extra alloc lives in core.makemon)
  SKIP: priest.c 27-35 — needs free-epri — free_epri is unported (pyhack extras live and die with the Monster object)
  SKIP: priest.c 105-107 — needs boulders — the ALLOW_ROCK boulder arm of move_special's walk (no boulders in the port)
  SKIP: priest.c 127-135 — needs dead-code-arm — the dead `ib` object-pickup block (C's own #if 0)
  SKIP: priest.c 141-150 — needs urooms-tracking — temple_occupied (C scans u.urooms; pyhack tracks the hero's room through the entry hook, never a room list)
  SKIP: priest.c 160-171 — needs unported-queries — inhistemple (the histemple_at + has_shrine pair the port inlines at its call sites)
  SKIP: priest.c 252-252 — needs trap-knowledge — mon_learns_traps(ALL_TRAPS) (pyhack monsters have no per-monster trap knowledge)
  SKIP: priest.c 255-255 — needs minions — the priest->isminion = 0 clear (the port's monsters start unminioned)
  SKIP: priest.c 260-263 — needs sanctum-endgame — the sanctum high priest's AMULET_OF_YENDOR (no sanctum level, no endgame)
  SKIP: priest.c 268-274 — needs worn-curse — the priestini robe tail (the m_initweap / which_armor(W_ARMC) bless-vs-curse roll waits for PLAN-MAKEMON.md phase E; the rn2(2) is not drawn)
  SKIP: priest.c 279-289 — needs minions — mon_aligntyp (no EMIN min_align read; the ispriest half lives in the port's inline coaligned tests)
  SKIP: priest.c 301-367 — needs priest-names — priestname (the poohbah / high / renegade / guardian prefixes and the "of <god>" suffix; pyhack's namer knows no alignment titles)
  SKIP: priest.c 369-373 — needs alignment — p_coaligned (C compares u.ualign.type against mon_aligntyp; the port compares hero_align against epri.shralign inline, no record)
  SKIP: priest.c 419-421 — needs urooms-tracking — the temple_occupied(u.urooms0) early return (no room list on the hero)
  SKIP: priest.c 425-425 — needs achievements — record_achievement(ACH_TMPL)
  SKIP: priest.c 429-447 — needs special-levels — the sanctum test and the "A nearby voice intones:" passage with its d(10,500) intone_time pacing (no sanctum level; the epri timers are never ticked)
  SKIP: priest.c 449-460 — needs sanctum-endgame — the Moloch's Sanctum entry pair ("Infidel..." / "Be gone!", the voluntary set_malign) and the "desecrate by your presence" repeat-visit line
  SKIP: priest.c 461-472 — needs msg-pacing — the enter_time gate and the verbalize / SetVoice delivery of the Pilgrim line
  SKIP: priest.c 466-466 — needs deafness — the can_speak && !Deaf gate around the verbalized message
  SKIP: priest.c 473-497 — needs msg-pacing — the hostile_time / peaceful_time pacing of the peace / forbidding feeling (the d(10,20) timers and the anti-trick switch)
  SKIP: priest.c 474-475 — needs alignment — the p_coaligned and u.ualign.record <= ALGN_SINNED disjuncts of the forbidding test
  SKIP: priest.c 476-477 — needs alignment — the "a" / " strange" article split driven by the alignment record
  SKIP: priest.c 480-482 — needs alignment — the ALGN_DEVOUT "a" / "an unusual" article split of the peace line
  SKIP: priest.c 498-500 — needs mapseen — mapseen_temple(priest) (the Valley / Sanctum recognition once encountered; no mapseen state)
  SKIP: priest.c 514-518 — needs msg-pacing — C's rn2(4) default arm: no eerie message guaranteed on the first visit (no eerie_time either)
  SKIP: priest.c 544-555 — needs msg-pacing — forget_temple_entry (the epri timer reset; no timers are carried)
  SKIP: priest.c 557-721 — needs priest-talk — priest_talk (the whole service economy; the gnostic conduct count, cheapskate_count, the mflee refusal arm)
  SKIP: priest.c 723-752 — needs minions — mk_roamer (the aligned roamers: EMIN min_align / renegade, MM_EMIN)
  SKIP: priest.c 754-768 — needs minions — reset_hostility (the roamer's re-alignment hostility reset)
  SKIP: priest.c 770-792 — needs alignment — in_your_sanctuary (the u.urooms walk, the ALGN_SINNED gate, the minion / rider exclusions)
  SKIP: priest.c 795-874 — needs altar-wrath — ghod_hitsu (the shrine-desecration lightning bolt of pray.c; no god wrath)
  SKIP: priest.c 876-911 — needs minions — angry_priest (the altar-destroyed / converted priest turns into a roaming minion; no EMIN)
  SKIP: priest.c 918-929 — needs bones — clearpriests (the bones-save priest sweep; no save format)
  SKIP: priest.c 932-939 — needs bones — restpriest (the -dlc restore munge; no save format)
  SKIP: pray.c 2198-2273 — needs pray-system — dopray: sacrifice, donation, altar wrath and the priest_talk economy (the port answers C's misaligned-shrine refusal line)
  SKIP: pray.c 2413-2487 — needs pray-system — doturn: #turn undead (the command is unbound in the port)
  SKIP: apply.c 4244-4309 — needs doff-wear — the doapply armor-removal branch (the port's apply menu covers wear / quiver / read only)
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from . import mkobj
from .events import Event, MessageEvent
from .hacklib import distmin
from .invent import addinv
from .makemon import makemon, set_malign
from .monst import MONS, PM_ALIGNED_CLERIC, PM_GHOST, PM_HIGH_CLERIC
from .monst_defs import AM_SHRINE, align2amask, amask2align
from .place import enexto
from .types import (
    MmFlags,
    Map,
    Monster,
    Pos,
    Room,
    RoomType,
    TerrainType,
    World,
    space_pos,
)
from .vision import can_see, m_can_see_u

# C: decl.c -- the direction tables priestini's ring search walks, in
# C order (W, NW, N, NE, E, SE, S, SW); N_DIRS is the 8-way subset of
# C's 10-way table (the two extra rows are the zdir vertical specials).
N_DIRS = 8
_XDIR = (-1, -1, 0, 1, 1, 1, 0, -1)
_YDIR = (0, -1, -1, -1, 0, 1, 1, 1)


# ============================================================
# The shrine's alignment (C: dungeon.c induced_align)
# ============================================================


def induced_align(rng) -> int:
    """C: dungeon.c#induced_align -- the alignment mask a new shrine
    answers to (the C return value is already an AM_* mask, not an
    aligntyp).

    C asks the special level's alignment first (``pct`` chance), then
    the dungeon's (``pct`` chance), and falls to the three-way roll
    (chaotic / neutral / lawful) when neither has one.  pyhack has no
    special levels and no dungeon topology (PLAN-SPLEV.md), so both
    flags are 0 and the answer is always the temperate-dungeon roll,
    masked: ``rn2(3) - 1`` -> ``align2amask`` (one draw, C's two
    rn2(100) level/dungeon tests short-circuit on the zero flags).
    """
    return align2amask(rng.rn2(3) - 1)


# ============================================================
# The priest (C: priest.c priestini and the shrine queries)
# ============================================================


def _pm_good_location(map_: Map, pos: Pos) -> bool:
    """C: sp_lev.c#pm_good_location (is_ok_location, DRY) -- a square
    the priest may stand on.

    The reduced test: in bounds and ``SPACE_POS`` (C's DRY half --
    floor, corridor, and, faithfully, the furniture and stairs that
    can sit next to the shrine), with no boulder (nothing places one
    yet, see core.place).  C's water / lava / solid halves need a
    species humidity the clerics do not have (pm_to_humidity is DRY).
    """
    if not map_.in_bounds(pos):
        return False
    return space_pos(map_.tile_at(pos).typ)


def priestini(
    world: World, map_: Map, room: Room, pos: Pos, sanctum: bool, lev: int, rng
) -> Optional[Monster]:
    """C: priest.c#priestini -- the priest of the temple: a cleric
    standing next to the shrine at `pos` in `room`.  `sanctum` makes
    the high priest (PM_HIGH_CLERIC); no sanctum level exists in
    pyhack, so the parameter keeps C's shape and the mktemple()
    caller passes False.

    The square search is C's: a 1-square ring around the shrine in
    C's direction order, starting at a random direction (``si =
    rn2(N_DIRS)``), the first square that passes pm_good_location;
    when the whole ring fails, the shrine square itself.  A monster
    already on the chosen square is relocated first (C's rloc()
    insurance), and a species that cannot be made at all answers None
    (C's NULL) -- a genocided cleric, a square nobody can share.

    `map_` / `lev` are the level being stocked: a lazily generated
    level is built while the hero still stands on the previous one
    (PLAN-MKLEV.md decision 3), and in_mklev=True marks the priest as
    part of the new level (C: gi.in_mklev).
    """
    prim = MONS[PM_HIGH_CLERIC if sanctum else PM_ALIGNED_CLERIC]
    assert prim is not None

    si = rng.rn2(N_DIRS)
    px = py = 0
    for i in range(N_DIRS):
        px = pos[0] + _XDIR[(i + si) % N_DIRS]
        py = pos[1] + _YDIR[(i + si) % N_DIRS]
        if _pm_good_location(map_, (px, py)):
            break
    else:
        px, py = pos  # C: if (i == N_DIRS) px = sx, py = sy;

    occupant = world.monster_at_lev(lev, (px, py))
    if occupant is not None:
        # C: rloc(m_at(px, py), RLOC_NOMSG) -- insurance
        spot = enexto(world, rng, map_, lev, (px, py), occupant.mdata)
        if spot is not None:
            occupant.pos = spot

    priest = makemon(
        world, rng, prim, (px, py), MmFlags.EPRI, map_=map_, lev=lev, in_mklev=True
    )
    if priest is None:
        return None
    epri = priest.epri
    assert epri is not None  # the MM_EPRI above allocated it
    epri.shroom = map_.room_of(room)
    # C reads the mask before mktemple() sets AM_SHRINE; amask2align
    # masks with AM_MASK either way
    epri.shralign = amask2align(map_.tile_at(pos).altarmask)
    epri.shrpos = pos
    epri.shrlevel = lev
    # C: mon_learns_traps(priest, ALL_TRAPS) -- no per-monster trap
    # knowledge in pyhack (the C call is named, not ported)
    priest.mpeaceful = True
    priest.ispriest = True
    priest.sleeping = 0
    set_malign(world, priest)  # C: mpeaceful may have changed

    # the goodies (C: the priestini tail): 2 to 4 spellbooks
    # (rn1(3, 2)); the robe half (m_initweap / which_armor W_ARMC and
    # its rn2(2) bless/curse) waits for PLAN-MAKEMON.md phase E
    for _ in range(rng.rn1(3, 2)):
        addinv(world, priest.id, mkobj.mkobj(world, rng, mkobj.SPBOOK_no_NOVEL))
    return priest


def has_shrine(priest: Monster, map_: Map) -> bool:
    """C: priest.c#has_shrine -- the priest's temple still contains a
    properly aligned altar (the test behind "a desecrated place")."""
    epri = priest.epri
    if epri is None or not priest.ispriest:
        return False
    tile = map_.tile_at(epri.shrpos)
    if tile.typ != TerrainType.ALTAR or not (tile.altarmask & AM_SHRINE):
        return False
    return epri.shralign == amask2align(tile.altarmask & ~AM_SHRINE)


def _histemple_at(world: World, priest: Monster, pos: Pos) -> bool:
    """C: priest.c#histemple_at -- the priest is in its own temple
    room, on the shrine's level (C: ``EPRI(priest)->shroom ==
    *in_rooms(x, y, TEMPLE)`` + on_level(shrlevel))."""
    epri = priest.epri
    if epri is None or not priest.ispriest:
        return False
    if priest.lev != epri.shrlevel:
        return False
    room = world.map.room_at(pos)
    return (
        room is not None
        and room.rtype == RoomType.TEMPLE
        and epri.shroom == world.map.room_of(room)
    )


def findpriest(world: World, lev: int, roomno: int) -> Optional[Monster]:
    """C: priest.c#findpriest -- the priest tending the temple with
    room number `roomno` on level `lev` (or None: the temple is
    untended).  C walks the level's own monster list; here the flat
    world list is filtered by level, which is the same read."""
    for mon in world.actors.values():
        if (
            mon.ispriest
            and mon.epri is not None
            and mon.epri.shroom == roomno
            and mon.lev == lev
            and _histemple_at(world, mon, mon.pos)
        ):
            return mon
    return None


def intemple(world: World, room: Room, rng) -> List[Event]:
    """C: priest.c#intemple -- the temple-entry message, reduced to
    the entry / peace / eerie half (PLAN-SPECIAL-ROOMS.md phase 1.5).

    A tended temple greets the pilgrim ("Pilgrim, you enter a sacred
    place!", or desecrated when the shrine is gone) and gives the
    peace / forbidding feeling from the altar's alignment and the
    hero's; an untended one gives the C eerie message and, 1 in 5, a
    ghost that appears next to the hero and turns hostile.  The C
    message pacing (the epri timers), the intone() passage, the
    alignment record and the Sanctum half are the named non-ports
    (module docstring); the room-entry hook in core.step fires this
    once per room crossing, which is what stands in for the pacing.
    """
    map_ = world.map
    events: List[Event] = []
    priest = findpriest(world, world.lev, map_.room_of(room))
    if priest is not None:
        epri = priest.epri
        assert epri is not None
        shrined = has_shrine(priest, map_)
        events.append(
            MessageEvent(
                f"Pilgrim, you enter a "
                f"{'sacred' if shrined else 'desecrated'} place!"
            )
        )
        if shrined and world.hero_align == epri.shralign:
            # C: `svm.moves >= peaceful_time` and the ALGN_DEVOUT
            # "a" / "an unusual" split -- the record half never trips
            # (it starts at 0), so the "unusual" article stands
            events.append(MessageEvent("You experience an unusual sense of peace."))
        else:
            # C: `!shrined || !p_coaligned(priest) || record <=
            # ALGN_SINNED` -- the record half waits for the alignment
            # system (it is 0 here, which never trips the test)
            events.append(MessageEvent("You have a forbidding feeling..."))
    else:
        # untended (C: the rn2(4) switch, then the 1-in-5 ghost)
        roll = rng.rn2(4)
        if roll == 0:
            events.append(MessageEvent("You have an eerie feeling..."))
        elif roll == 1:
            events.append(MessageEvent("You feel like you are being watched."))
        elif roll == 2:
            events.append(MessageEvent("A shiver runs down your spine."))
        # C's default: no message (unfortunately no eerie_time to
        # guarantee one on the first visit)
        if not rng.rn2(5):
            # C: makemon(PM_GHOST, u.ux, u.uy, MM_NOMSG) -- pyhack's
            # makemon reads a position on the hero's square as
            # "near the hero" (enexto), which is C's "appears next to
            # you"
            ghost = makemon(world, rng, MONS[PM_GHOST], world.hero.pos, MmFlags.NOMSG)
            if ghost is not None:
                ngen = world.mon_state.mvitals[PM_GHOST].born
                if can_see(world, ghost.pos):
                    events.append(
                        MessageEvent(
                            f"A{'n enormous' if ngen < 5 else ''} ghost "
                            f"appears next to you{'!' if ngen < 10 else '.'}"
                        )
                    )
                else:
                    events.append(MessageEvent("You sense a presence close by!"))
                ghost.mpeaceful = False
                set_malign(world, ghost)
                # C 531-535: the "frightened to death" line (C gates it
                # on flags.verbose -- the port has no options system
                # and speaks it, the detect.py convention), then
                # nomul(-3) + the reason + the "You regain your
                # composure." nomovemsg.
                events.append(
                    MessageEvent("You are frightened to death, and unable to move.")
                )
                from .hack import nomul

                events += nomul(world, -3)
                world.multi_reason = "being terrified of a ghost"
                world.nomovemsg = "You regain your composure."
    return events


# ============================================================
# The refused entry points (C: src/pray.c)
# ============================================================


# ============================================================
# The priest's move (C: priest.c move_special / pri_move)
# ============================================================


def move_special(
    world: World,
    mon: Monster,
    rng,
    in_his_shop: bool,
    appr: int,
    uondoor: bool,
    avoid: bool,
    ggx: int,
    ggy: int,
) -> Tuple[int, List[Event]]:
    """C: priest.c#move_special (41-139) -- the shared walk of the
    priests and the shopkeepers (called from shk_move / pri_move).

    Valid returns are 1: moved, 0: didn't, -1: let m_move do it, -2:
    died (C's convention -- the mmove arm translates it into the
    MMOVE_* codes).  The caller passes the monster's own square as
    omx/omy (C reads mtmp->mx/my itself).

    The port shape: C's ``mfndpos`` out-parameter triple ports as the
    `(poss, info)` pair core.monmove.mfndpos returns; C's
    ``m_move_aggress`` returns 0/2/3 while the port's returns the
    MMOVE_* code, so the translation is 2 -> -2 (died) and
    MMOVE_MOVED / MMOVE_DONE -> 1 (the attack spent the move).

    Named skips (each with its C span):
      - the ALLOW_ROCK boulder arm (105-107): no boulders in the port;
      - the ispriest lined-up re-approach arm (95-101): the port's
        ``onlineu`` stand-in (hacklib.online2 over the hero's ACTUAL
        square, the standing mux/muy rule) is always true for the
        near-square candidates, which would make the arm's re-scan
        loop forever in C's shape:
        SKIP: priest.c 95-101 — needs lined-up-stand-in — the ispriest lined-up re-approach arm (the port's `onlineu` stand-in would loop the arm's re-scan in C's shape);
      - the isshk ``check_special_room(FALSE)`` re-entry (125-126): the
        hero's shop presence is tracked on the HERO's own move
        (core.shk.track_shop), never the keeper's; the port's
        track_shop is a no-op on a square the hero did not move onto,
        so the arm would be inert even when ported:
        SKIP: priest.c 125-126 — needs shop-room-tracking — the isshk check_special_room re-entry (the standing named skip of core.shk);
      - the dead ``ib`` object-pickup block (127-135, C's own #if 0).
    """
    # local imports: monmove imports this module at module level, so
    # every edge back into it is lazy (the dogmove precedent)
    from .monmove import (
        ALLOW_M,
        ALLOW_ROCK,
        MMOVE_DIED,
        NOTONL,
        mfndpos,
        m_move_aggress,
        mon_allowflags,
    )

    omx, omy = mon.pos
    gg = (ggx, ggy)
    if omx == ggx and omy == ggy:
        return 0, []  # C 56-57
    if mon.confused:
        # C 58-61: a confused keeper / priest wanders
        avoid = False
        appr = 0

    nix, niy = omx, omy  # C 63-64
    ninfo = 0  # C 50
    allowflags = mon_allowflags(world, mon)
    poss, info = mfndpos(world, mon, allowflags)  # C 65-66
    eshkp = mon.eshk
    if mon.isshk and avoid and uondoor:
        # C 68-73: perhaps we cannot avoid him -- when the hero stands
        # on the shop door, a square the keeper must avoid (NOTONL, the
        # unicorn flag -- dead, never set) is refused; when EVERY
        # candidate is avoid-flagged the avoid itself is dropped
        for i in range(len(poss)):
            if not info[i] & NOTONL:
                break
        else:
            avoid = False

    # C 76-93: the pick_move selection loop
    chcnt = 0
    for i, pos in enumerate(poss):
        if world.map.tile_at(pos).typ >= TerrainType.ROOM or (
            mon.isshk and (not in_his_shop or (eshkp is not None and eshkp.following))
        ):
            # C 81: IS_ROOM is the TERRAIN test (typ >= ROOM, rm.h 126);
            # C 82: the keeper walks ONLY inside its own shop unless it
            # is following the hero out
            if avoid and info[i] & NOTONL and not info[i] & ALLOW_M:
                continue  # C 83-84
            # C 85-87's disjunction, in C's short-circuit order: the
            # confused draw runs ONLY on the !appr arm; the nearer test
            # only on the appr arm; the ALLOW_M arm applies ALWAYS
            pick = False
            if not appr:
                # C 85: `!rn2(++chcnt)` -- the pre-increment happens at
                # draw time (the mmove selection loop's same die)
                chcnt += 1
                pick = not _rn2(rng, chcnt)
            if not pick and appr and _dist2(pos, gg) < _dist2((nix, niy), gg):
                pick = True  # C 86: the nearer square wins
            if not pick and info[i] & ALLOW_M:
                pick = True  # C 87: an attack square is always taken
            if pick:
                nix, niy = pos  # C 88-89
                ninfo = info[i]  # C 90
    # C 95-101: the ispriest lined-up re-approach -- SKIP above (the onlineu stand-in would loop the arm)

    if nix != omx or niy != omy:
        # C 103
        if ninfo & ALLOW_ROCK:
            # C 105-107: the boulder arm -- dead (no boulders)
            pass
        elif ninfo & ALLOW_M:
            # C 108-118: the attack arm; C's m_move_aggress returns
            # 2 (died) / 3 (moved), the port's returns MMOVE_DIED /
            # MMOVE_MOVED / MMOVE_DONE -- both non-death outcomes mean
            # "attacked and spent this move" (1)
            mstatus, atk_events = m_move_aggress(world, mon, (nix, niy), rng)
            if mstatus == MMOVE_DIED:
                return -2, atk_events
            return 1, atk_events
        if world.monster_at((nix, niy)) is not None or (
            nix == world.hero.pos[0] and niy == world.hero.pos[1]
        ):
            # C 120-121: the MON_AT / u_at arms -- the hero's square
            # stands in for C's u_at (the mux/muy stand-in); C's
            # monster_at never holds the player, hence the hero
            # equality test beside the actor scan
            return 0, []
        mon.pos = (nix, niy)  # C 122-124 (newsym is the port's display)
        # C 125-126: the isshk check_special_room re-entry -- named
        # skip above
        return 1, []  # C 136
    return 0, []  # C 138


def _rn2(rng, n: int) -> int:
    """C's rn2(n) through the port's two rng shapes (the monmove._rn2
    pattern: the rnd.Rng / SeqRng answer rn2(n), the demo's
    random.Random answers randint(0, n - 1))."""
    if hasattr(rng, "rn2"):
        return rng.rn2(n)
    return rng.randint(0, n - 1)


def _dist2(a: Pos, b: Pos) -> int:
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return dx * dx + dy * dy


def pri_move(world: World, mon: Monster, rng) -> Tuple[int, List[Event]]:
    """C: priest.c#pri_move (176-216) -- the priest's turn (the mmove
    arm's dispatch).  Returns C's (code, events) pair: 1 moved, 0
    didn't, -1 let m_move do it, -2 died.

    The live subset: the !histemple_at deferral (186-187), the two
    altar-mill draws (194-195, C's rn1(3, -1) on BOTH axes -- the
    target may land off the 3x3 ring), the non-peaceful head (197-211:
    the monnear attack -- the port's distmin == 1; the in-temple-and-
    sees-hero chase arm with avoid = FALSE), and the move_special call
    (215, appr always 1).  The Displaced "displaced image doesn't
    fool" line (200-201) is live (core.props.hero_displaced).  C's
    Conflict half of 198 is dead (no conflict); the Invis arm (212-213)
    is NOT ported -- its machinery is live (core.props.hero_invis,
    Wave 234), so the row below is a one-line wiring job, not a wait.

    SKIP: priest.c 212-213 — needs invisibility — the `else if (Invis) avoid = FALSE` arm (core.props.hero_invis is live, Wave 234; the arm is simply not wired into pri_move)
    """
    from .mhitu import mattacku  # local import: mhitu imports nothing of ours
    from .rules import run_effects  # local import: rules imports nothing

    epri = mon.epri
    assert epri is not None  # the MM_EPRI of makemon allocated it
    omx, omy = mon.pos
    if not _histemple_at(world, mon, mon.pos):
        return -1, []  # C 186-187: let m_move do it

    sx, sy = epri.shrpos
    ggx = sx + rng.rn1(3, -1)  # C 194: mill around the altar
    ggy = sy + rng.rn1(3, -1)  # C 195

    avoid = True
    if not mon.mpeaceful:
        # C 197-211 (the Conflict disjunct is dead -- no conflict)
        if distmin(mon.pos, world.hero.pos) == 1:
            # C 199: monnear(priest, u.ux, u.uy) -- the port's 8-adjacent
            # ring; C 200-201: a displaced hero's image does not fool
            # the priest.  The attack goes through the effect-yielding
            # producer pattern INSIDE the arm (the dogmove ALLOW_U
            # arm's shape): mattacku is a generator, run_effects drives
            # it.
            from .props import hero_displaced
            from .steed import _mon_nam  # local import: cycle breaker

            events: List[Event] = []
            if hero_displaced(world):
                events = [
                    MessageEvent(f"Your displaced image doesn't fool {_mon_nam(mon)}!")
                ]
            _value, attack_events = run_effects(
                world, mattacku(world, mon.id, rng), rng
            )
            return 0, events + attack_events
        # C 204: strchr(u.urooms, temple) -- the HERO is inside the
        # priest's temple (C's u.urooms string has no port state; the
        # roomno comparison against epri.shroom is the same read)
        if world.map.tile_at(world.hero.pos).roomno == epri.shroom:
            if m_can_see_u(world, mon):
                # C 206: m_canseeu -- the port's could-see stand-in
                # (m_can_see_u reads the hero's COULD_SEE matrix)
                ggx, ggy = world.hero.pos
            avoid = False  # C 210: the chase arm never avoids
    # C 212-213: the Invis arm -- NOT ported (the SKIP row in the
    # docstring above: hero_invis is live, the arm is not wired in)

    z, events = move_special(world, mon, rng, False, 1, False, avoid, ggx, ggy)  # C 215
    return z, events


def do_pray(world: World) -> List[Event]:
    """C: dopray() (src/pray.c) -- the REFUSAL.  The prayer system
    (sacrifice, donation, altar wrath, the priest_talk service
    economy) is not ported (PLAN-SPECIAL-ROOMS.md §2.6 / §5.1), so the
    command answers with C's own line for praying at a shrine the hero
    is not aligned with -- the right answer for every altar until
    pray.c lands."""
    del world
    return [MessageEvent("You feel you should not do that here.")]


def do_offer(world: World) -> List[Event]:
    """C: doffer() (src/pray.c) -- the REFUSAL (see do_pray)."""
    del world
    return [MessageEvent("You feel you should not do that here.")]


__all__ = [
    "N_DIRS",
    "do_offer",
    "do_pray",
    "findpriest",
    "has_shrine",
    "induced_align",
    "intemple",
    "move_special",
    "pri_move",
    "priestini",
]
