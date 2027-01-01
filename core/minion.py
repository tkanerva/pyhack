"""C: src/minion.c -- the minion system (Wave 200).

``minion.c`` is the source group 7 ("Special monster AI") file the port
did not have: the demons and angels a monster (or the hero's god) calls
up, the demonic blackmail, and the guardian angel.  The C file's 14
functions:

  newemin           17-26     allocate the minion extra
  free_emin         29-36     free it (and clear isminion)
  monster_census    40-53     count the monsters on the level
  msummon           57-193    a monster summons help
  summon_minion     196-255   the god's minion (pray.c's callers)
  demon_talk        261-357   demonic blackmail ("demands N gold")
  bribe             360-387   the hero's counter-offer (C's getlin)
  dprince           390-401   a random demon prince
  dlord             404-415   a random demon lord
  llord             419-425   the (lawful) archon
  lminion           428-440   a random angel
  ndemon            443-463   a random major demon (core.makemon.ndemon)
  lose_guardian_angel 467-493 conflict: the angel abandons the hero
  gain_guardian_angel 497-564 the Astral Plane's tame guardian angel

Two priest.c pieces are carried here because minion.c's callers are
their only readers in the port: ``mon_aligntyp`` (priest.c 280-289) and
``mk_roamer`` (priest.c 723-752) -- the two C functions the standing
`minions` token's ledger rows named.

The state (core/types.py):

  Emin               C: struct emin -- min_align (the minion's
                     alignment), parentmid (C's newemin owner id) and
                     renegade (hostile although same-aligned);
  Monster.emin       C: mextra->emin; allocated by makemon's MM_EMIN;
  Monster.isminion   C: mtmp->isminion.

The live call paths (the skeleton's "reachable" half):

- ``msummon`` runs from core.mhitu's summonmu (C: mhitu.c 966-971 --
  a demon's 1-in-16 chance to call for help);
- ``were_summon`` / ``new_were`` are core.were's (Wave 199);
- ``monster_census`` is read by msummon itself (C's before / after
  census);
- ``demon_talk`` has its C caller in monmove.c's dochug (802-825, the
  demonic blackmail head) -- that caller is not ported yet (a ledger
  row at the step monster turn);
- ``summon_minion``'s C callers are pray.c's (the prayer system, group
  15, is unported); ``gain_guardian_angel``'s is do.c 2059 (the Astral
  Plane entry -- the Planes are out of scope); ``lose_guardian_angel``'s
  is dogmove.c 1053 (the conflict arm).

Named divergences (the port's standing rules, not ledger rows):

- no ``set_malign`` alignment side effects beyond core.makemon's record
  (``world.hero_align`` is the only alignment state; ``u.ualign.record``
  does not exist);
- ``mtmp->cham == NON_PM`` in Athome has no port state (a monster's
  shapechanged form IS its mdata): ``Athome`` is In_hell alone;
- ``Monster.mtame`` is the port's ``mtmp->mtame``; ``Monster.sleeping``
  the C ``msleeping``;
- ``gm.multi`` / ``nomul`` are the port's asleep / fainted stand-ins
  (the same reading core.were's ``_unaware`` uses);
- C's ``getlin`` prompt of the bribe is the front end's: ``bribe`` takes
  the typed line (``answer``) and ``demon_talk`` passes it through.

The ledger rows this module opens:

SKIP: minion.c 68-72 — needs artifacts — the u_wield_art(ART_DEMONBANE) gate of msummon (no artifacts)
SKIP: minion.c 241-245 — needs deafness — the !Deaf half of summon_minion's voice line (no deaf state)
SKIP: minion.c 242 — needs role — align_gname (the role god names; no role system)
SKIP: minion.c 246 — needs setvoice — SetVoice(mon, 0, 80, 0) (no voice library)
SKIP: minion.c 265-274 — needs artifacts — the u_wield_art(ART_EXCALIBUR | ART_DEMONBANE) angry arm of demon_talk
SKIP: minion.c 298-303 — needs deafness — the !Deaf / Deaf pair of the "Good hunting" lines (the port always speaks)
SKIP: minion.c 324-326 — needs deafness — the Deaf disjunct of the mon_has_amulet demand raise
SKIP: minion.c 328-332 — needs deafness — the Deaf alternative of the "demands N gold" line (always spoken)
SKIP: minion.c 334-335 — needs deafness — the !Deaf gate around the bribe prompt (the front end always asks)
SKIP: minion.c 352-354 — needs livelog — the livelog_printf record of the bribe (no live log)
SKIP: minion.c 475-481 — needs deafness — the !Deaf / voiced rebuke pair of lose_guardian_angel (the port prints the rebuke)
SKIP: minion.c 503 — needs deafness — Hear_again() (no deaf state)
SKIP: minion.c 505-513 — needs conflict — the Conflict arm of gain_guardian_angel (no conflict state)
SKIP: minion.c 510-519 — needs setvoice — the voice_deity SetVoice of gain_guardian_angel
SKIP: minion.c 535-538 — needs pets — the u.uconduct.pets gate of the guardian angel's tameness
SKIP: minion.c 551-552 — needs mpickobj — the mpickobj "merged weapon?" panic arm
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, List, Optional, Tuple

from .events import Event, MessageEvent
from .hacklib import is_asleep, is_blind, is_fainted, sgn
from .hacklib_inflection import an
from .mondata import (
    ALL_TRAPS,
    is_demon,
    is_dlord,
    is_dprince,
    is_lord,
    is_minion,
    is_ndemon,
    mon_learns_traps,
    msummon_environ,
)
from .monst import MONS, PM_NAMES, monsndx
from .monst_defs import (
    A_CHAOTIC,
    A_LAWFUL,
    A_NEUTRAL,
    A_NONE,
    G_GONE,
    G_UNIQ,
    NON_PM,
    PM_ALIGNED_CLERIC,
    PM_HIGH_CLERIC,
    PM_SHOPKEEPER,
    PM_SKELETON,
    PM_WIZARD_OF_YENDOR,
    S_ANGEL,
    S_DEMON,
)
from .types import Emin, MM_ADJACENTOK, MM_EMIN, MM_NOMSG, you

if TYPE_CHECKING:  # pragma: no cover
    from .monst_defs import PerMonst
    from .types import Monster, Pos, World

# ------------------------------------------------------------
# The PM anchors (resolved from PM_NAMES at import time -- the PM_
# anchor set in monst_defs stops short of the demon lords)
# ------------------------------------------------------------

PM_ANGEL = PM_NAMES.index("Angel")
PM_ARCHON = PM_NAMES.index("Archon")
PM_AMOROUS_DEMON = PM_NAMES.index("amorous demon")
PM_BALROG = PM_NAMES.index("balrog")
PM_BONE_DEVIL = PM_NAMES.index("bone devil")
PM_JUIBLEX = PM_NAMES.index("Juiblex")
PM_YEENOGHU = PM_NAMES.index("Yeenoghu")
PM_ORCUS = PM_NAMES.index("Orcus")
PM_DEMOGORGON = PM_NAMES.index("Demogorgon")
PM_GUARD = PM_NAMES.index("guard")
PM_AIR_ELEMENTAL = PM_NAMES.index("air elemental")
PM_FIRE_ELEMENTAL = PM_NAMES.index("fire elemental")
PM_EARTH_ELEMENTAL = PM_NAMES.index("earth elemental")
PM_WATER_ELEMENTAL = PM_NAMES.index("water elemental")

# C: minion.c 11-14 -- the four basic elementals, in the fixed order
# the ROLL_FROM() of a neutral god's minion reads.
ELEMENTALS = (
    PM_AIR_ELEMENTAL,
    PM_FIRE_ELEMENTAL,
    PM_EARTH_ELEMENTAL,
    PM_WATER_ELEMENTAL,
)

__all__ = [
    "ELEMENTALS",
    "PM_ANGEL",
    "PM_ARCHON",
    "PM_DEMOGORGON",
    "PM_JUIBLEX",
    "PM_ORCUS",
    "PM_YEENOGHU",
    "Emin",
    "newemin",
    "free_emin",
    "monster_census",
    "msummon",
    "summon_minion",
    "demon_talk",
    "bribe",
    "dprince",
    "dlord",
    "llord",
    "lminion",
    "ndemon",
    "lose_guardian_angel",
    "gain_guardian_angel",
    "mon_aligntyp",
    "is_lminion",
    "mk_roamer",
]


# ------------------------------------------------------------
# The RNG adapters + the small queries
# ------------------------------------------------------------


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1 (the port's 0-based convention)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return _rn2(rng, n) + 1


def _rn1(rng, n: int, off: int) -> int:
    """C ``rn1(n, off)``: rn2(n) + off."""
    return _rn2(rng, n) + off


def _mons(pm: int) -> "PerMonst":
    """The mons[] row for `pm` (the standing assert: the anchors exist)."""
    ptr = MONS[pm]
    assert ptr is not None
    return ptr


def _monnam(mon: "Monster") -> str:
    """C: Monnam(m) -- "the <name>" (the mhitm / mcastu precedent; the
    port has no per-monster knowledge state)."""
    if mon.is_hero:
        return "you"
    return f"the {mon.name}"


def _amonnam(mon: "Monster") -> str:
    """C: Amonnam(m) -- "an angel" / "a demon" (the article by
    core.hacklib_inflection.an, upper-cased like C's Amonnam)."""
    return _upstart(an(mon.name))


def _upstart(s: str) -> str:
    """C: upstart() -- capitalise the first character."""
    return s[:1].upper() + s[1:]


def _canseemon(world: "World", mon: "Monster") -> bool:
    """C: canseemon(mon) -- the hero can see the monster (core.vision's
    view of its square, the mcastu / were precedent)."""
    from .vision import can_see as vision_can_see

    return vision_can_see(world, mon.pos)


def _canspotmon(world: "World", mon: "Monster") -> bool:
    """C: canspotmon(mon) -- the monster is on the current level and the
    hero can see it (the core.tame._canspotmon stand-in)."""
    return mon.lev == world.lev and _canseemon(world, mon)


def _hero_sees_invisible(world: "World") -> bool:
    """C: the hero's ``See_invisible`` -- the Prop.SEE_INVIS intrinsic
    (the mcastu HIDE-gate reading of an invisible monster)."""
    from .objects_defs import Prop
    from .props import has_property

    return has_property(world, world.hero, Prop.SEE_INVIS)


def _wield_art(world: "World", which: int) -> bool:
    """C: u_wield_art (wield.c) -- is the hero wielding artifact
    `which`?  STUB: the artifact system is unported (the standing
    `artifacts` token), so no artifact is ever wielded."""
    return False


def _unable_to_move(hero: "Monster") -> bool:
    """C: ``gm.multi < 0`` -- the hero cannot move this turn.  The
    port's stand-in is asleep / fainted (the were._unaware reading)."""
    return is_asleep(hero) or is_fainted(hero)


def _mon_has_amulet(mon: "Monster") -> bool:
    """C: mon_has_amulet (mon.c) -- the monster carries the Amulet of
    Yendor (a fake one does not count)."""
    from .objects import O

    return any(it.otyp == int(O.AMULET_OF_YENDOR) for it in mon.inventory)


def _currency(amount: int) -> str:
    """C: currency() -- the gold-piece noun (core.invent's table)."""
    from .invent import currency

    return currency(amount)


# ------------------------------------------------------------
# newemin / free_emin (minion.c 17-36) -- the minion extra
# ------------------------------------------------------------


def newemin(mon: "Monster") -> "Emin":
    """C: newemin (minion.c 17-26) -- allocate the minion extra; the C
    newmextra() half is the port's field.  Returns the extra."""
    if mon.emin is None:
        mon.emin = Emin(parentmid=mon.id)
    return mon.emin


def free_emin(mon: "Monster") -> None:
    """C: free_emin (minion.c 29-36) -- drop the minion extra and clear
    the isminion flag."""
    mon.emin = None
    mon.isminion = False


# ------------------------------------------------------------
# mon_aligntyp / is_lminion (priest.c 280-289 + monst.h 295-296)
# ------------------------------------------------------------


def mon_aligntyp(mon: "Monster") -> int:
    """C: mon_aligntyp (priest.c 280-289) -- a monster's alignment
    without the caller needing the EPRI / EMIN extras: the shrine's
    alignment for a priest, the minion's for an isminion, else the
    species'; folded to A_LAWFUL / A_NEUTRAL / A_CHAOTIC (A_NONE stays
    A_NONE -- negative, but not chaotic)."""
    if mon.ispriest and mon.epri is not None:
        algn = mon.epri.shralign
    elif mon.isminion and mon.emin is not None:
        algn = mon.emin.min_align
    elif mon.mdata is not None:
        algn = mon.mdata.maligntyp
    else:
        algn = A_NEUTRAL
    if algn == A_NONE:
        return A_NONE
    return A_LAWFUL if algn > 0 else A_CHAOTIC if algn < 0 else A_NEUTRAL


def is_lminion(mon: "Monster") -> bool:
    """C: is_lminion (monst.h 295-296) -- a lawful minion (the macro is
    over the MONSTER: is_minion(data) && mon_aligntyp(mon) == A_LAWFUL)."""
    return (
        mon.mdata is not None and is_minion(mon.mdata) and mon_aligntyp(mon) == A_LAWFUL
    )


# ------------------------------------------------------------
# monster_census (minion.c 40-53)
# ------------------------------------------------------------


def monster_census(world: "World", spotted: bool = False) -> int:
    """C: monster_census (minion.c 40-53) -- the number of monsters on
    the hero's level; `spotted` counts only the ones the hero can spot.

    C walks fmon (the current level's monster list) and skips
    DEADMONSTER / PARKEDMONSTER.  The port keeps one flat actor map, so
    the level filter is ``lev == world.lev`` (a monster on another level
    is not in C's fmon either) and PARKEDMONSTER has no port state.
    """
    count = 0
    for mon in world.actors.values():
        if mon.is_hero or not mon.alive or mon.lev != world.lev:
            continue
        if spotted and not _canspotmon(world, mon):
            continue
        count += 1
    return count


# ------------------------------------------------------------
# The picks (minion.c 390-463): dprince / dlord / llord / lminion /
# ndemon -- each answers a mons[] index, NON_PM for C's no-answer
# ------------------------------------------------------------


def dprince(world: "World", rng, atyp: int) -> int:
    """C: dprince (minion.c 390-401) -- a random demon prince; the
    20-try loop (0 in the endgame) then dlord()'s approximation."""
    from .dungeon import in_endgame

    tryct = 0 if in_endgame(world) else 20
    while tryct > 0:
        pm = _rn1(rng, PM_DEMOGORGON + 1 - PM_ORCUS, PM_ORCUS)
        if not (world.mon_state.mvitals[pm].mvflags & G_GONE) and (
            atyp == A_NONE or sgn(_mons(pm).maligntyp) == sgn(atyp)
        ):
            return pm
        tryct -= 1
    return dlord(world, rng, atyp)


def dlord(world: "World", rng, atyp: int) -> int:
    """C: dlord (minion.c 404-415) -- a random demon lord; the 20-try
    loop (0 in the endgame) then ndemon()'s approximation."""
    from .dungeon import in_endgame

    tryct = 0 if in_endgame(world) else 20
    while tryct > 0:
        pm = _rn1(rng, PM_YEENOGHU + 1 - PM_JUIBLEX, PM_JUIBLEX)
        if not (world.mon_state.mvitals[pm].mvflags & G_GONE) and (
            atyp == A_NONE or sgn(_mons(pm).maligntyp) == sgn(atyp)
        ):
            return pm
        tryct -= 1
    return ndemon(world, rng, atyp)


def llord(world: "World", rng) -> int:
    """C: llord (minion.c 419-425) -- the lawful (good) lord: the archon
    while one is left, else lminion()'s approximation."""
    if not (world.mon_state.mvitals[PM_ARCHON].mvflags & G_GONE):
        return PM_ARCHON
    return lminion(world, rng)


def lminion(world: "World", rng) -> int:
    """C: lminion (minion.c 428-440) -- a random angel (mkclass(S_ANGEL)
    20 times, rejecting the lords); NON_PM when none is available."""
    from .makemon import mkclass

    for _ in range(20):
        ptr = mkclass(world, rng, S_ANGEL, 0)
        if ptr is not None and not is_lord(ptr):
            return monsndx(ptr)
    return NON_PM


def ndemon(world: "World", rng, atyp: int) -> int:
    """C: ndemon (minion.c 443-463) -- a random major demon of alignment
    `atyp` (A_NONE = any); NON_PM when mkclass_aligned() answers none.

    The pick itself is core.makemon.ndemon (its Optional[int] answer is
    C's NON_PM).  The C comment (447-455) is kept at that site.
    """
    from .makemon import ndemon as _makemon_ndemon

    got = _makemon_ndemon(world, rng, atyp)
    return NON_PM if got is None else got


# ------------------------------------------------------------
# mk_roamer (priest.c 723-752) -- the aligned roamer
# ------------------------------------------------------------


def mk_roamer(
    world: "World",
    rng,
    ptr: "PerMonst",
    alignment: int,
    pos: "Pos",
    peaceful: bool,
) -> Optional["Monster"]:
    """C: mk_roamer (priest.c 723-752) -- an aligned roamer: an angel or
    cleric created as a minion of `alignment` at `pos` (mmflags
    ADJACENTOK | EMIN | NOMSG), its emin filled, its traps known and its
    peacefulness set."""
    from .makemon import makemon, set_malign
    from .teleport import rloc

    coaligned = world.hero_align == alignment
    other = world.monster_at(pos)
    if other is not None and not other.is_hero:
        rloc(world, other, rng, msg=False)  # C: RLOC_NOMSG insurance

    roamer = makemon(world, rng, ptr, pos, MM_ADJACENTOK | MM_EMIN | MM_NOMSG)
    if roamer is None:
        return None
    emin = roamer.emin if roamer.emin is not None else newemin(roamer)
    emin.min_align = alignment
    emin.renegade = coaligned and not peaceful
    roamer.ispriest = False
    roamer.isminion = True
    mon_learns_traps(roamer, ALL_TRAPS)
    roamer.mpeaceful = peaceful
    roamer.sleeping = 0
    set_malign(world, roamer)
    return roamer


# ------------------------------------------------------------
# msummon (minion.c 57-193) -- a monster summons help
# ------------------------------------------------------------


def msummon(world: "World", mon_id: Optional[str], rng) -> List[Event]:
    """C: msummon (minion.c 57-193) -- a monster (or None: the Wizard of
    Yendor) calls up help: the prince / lord / major-demon / minion /
    angel dispatch, then makemon(MM_EMIN | MM_NOMSG) near the hero.

    C returns the census delta (how many monsters exist now against the
    census before).  The port returns the event list; the count's only
    C reader is wizard.c's wizgenesis (unported), and
    ``monster_census`` is exported for a caller that wants it.

    Draws, in C's order: the dispatch ladder's rn2(20) / rn2(4) (or
    rn2(50) / rn2(20) for a lord, rn2(20) / rn2(6) for a major demon,
    rn2(20) / rn2(6) for a lawful minion, rn2(6) for an angel), the
    ``cnt`` lottery's rn2(4), the picks' own rolls, and the per-summon
    makemon draws.
    """
    from .makemon import makemon

    events: List[Event] = []
    if mon_id is not None:
        mon = world.actors[mon_id]
        ptr = mon.mdata
        if ptr is None:
            return events  # a flat-stat demo monster has no row to read
        # C 68-72: a demon-bane wielder puzzles the demon
        # (ledger row) minion.c 68-72 — needs artifacts — the u_wield_art(ART_DEMONBANE) gate (no artifacts)
        if _wield_art(world, 0) and is_demon(ptr):
            if _canseemon(world, mon):
                events.append(
                    MessageEvent(f"{_monnam(mon)} looks puzzled for a moment.")
                )
            return events
        if mon.ispriest and mon.epri is not None:
            atyp = mon.epri.shralign
        elif mon.isminion and mon.emin is not None:
            atyp = mon.emin.min_align
        elif ptr.maligntyp == A_NONE:
            atyp = A_NONE
        else:
            atyp = sgn(ptr.maligntyp)
    else:
        ptr = _mons(PM_WIZARD_OF_YENDOR)
        atyp = A_NONE if ptr.maligntyp == A_NONE else sgn(ptr.maligntyp)

    dtype = NON_PM
    cnt = 1
    if is_dprince(ptr) or monsndx(ptr) == PM_WIZARD_OF_YENDOR:
        if not _rn2(rng, 20):
            dtype = dprince(world, rng, atyp)
        elif not _rn2(rng, 4):
            dtype = dlord(world, rng, atyp)
        else:
            dtype = ndemon(world, rng, atyp)
        cnt = (
            2
            if (dtype != NON_PM and not _rn2(rng, 4) and is_ndemon(_mons(dtype)))
            else 1
        )
    elif is_dlord(ptr):
        if not _rn2(rng, 50):
            dtype = dprince(world, rng, atyp)
        elif not _rn2(rng, 20):
            dtype = dlord(world, rng, atyp)
        else:
            dtype = ndemon(world, rng, atyp)
        cnt = (
            2
            if (dtype != NON_PM and not _rn2(rng, 4) and is_ndemon(_mons(dtype)))
            else 1
        )
    elif monsndx(ptr) == PM_BONE_DEVIL:
        dtype = PM_SKELETON
        cnt = 1
    elif is_ndemon(ptr):
        if not _rn2(rng, 20):
            dtype = dlord(world, rng, atyp)
        elif not _rn2(rng, 6):
            dtype = ndemon(world, rng, atyp)
        else:
            dtype = monsndx(ptr)
        cnt = 1
    elif mon_id is not None and is_lminion(world.actors[mon_id]):
        if is_lord(ptr) and not _rn2(rng, 20):
            dtype = llord(world, rng)
        elif is_lord(ptr) or not _rn2(rng, 6):
            dtype = lminion(world, rng)
        else:
            dtype = monsndx(ptr)
        cnt = (
            2
            if (dtype != NON_PM and not _rn2(rng, 4) and not is_lord(_mons(dtype)))
            else 1
        )
    elif monsndx(ptr) == PM_ANGEL:
        # non-lawful angels can also summon
        if not _rn2(rng, 6):
            if atyp == A_NEUTRAL:
                dtype = ELEMENTALS[_rn2(rng, len(ELEMENTALS))]
            elif atyp in (A_CHAOTIC, A_NONE):
                dtype = ndemon(world, rng, atyp)
        else:
            dtype = PM_ANGEL
        cnt = (
            2
            if (dtype != NON_PM and not _rn2(rng, 4) and not is_lord(_mons(dtype)))
            else 1
        )

    if dtype == NON_PM:
        return events

    # sanity checks (C 128-139)
    if cnt > 1 and (_mons(dtype).geno & G_UNIQ) != 0:
        cnt = 1
    if (world.mon_state.mvitals[dtype].mvflags & G_GONE) != 0:
        dtype = ndemon(world, rng, atyp)
        if dtype == NON_PM:
            return events

    # some candidates can generate a group of monsters, so a simple
    # count of non-null makemon() results is not sufficient (C 141-143)
    xlight = False
    while cnt > 0:
        mtmp = makemon(world, rng, _mons(dtype), world.hero.pos, MM_EMIN | MM_NOMSG)
        if mtmp is not None:
            # an angel's alignment should match the summoner (C 150-158)
            if dtype == PM_ANGEL:
                mtmp.isminion = True
                emin = mtmp.emin if mtmp.emin is not None else newemin(mtmp)
                emin.min_align = atyp
                emin.renegade = (atyp != world.hero_align) != (not mtmp.mpeaceful)
            # C 160-168: the flash of light for an 'A'-class summon
            # (minion.c 164-165; the Blind gate and the fire-elemental
            # note ride the call -- the port's `Blind` is is_blind)
            if (
                mtmp.mdata is not None
                and mtmp.mdata.mlet == S_ANGEL
                and not is_blind(world.hero)
            ):
                from .light import show_transient_light

                # the camera-flash half (obj None): no place_object, so
                # no draw -- the rng rides along for the contract only
                show_transient_light(world, None, mtmp.pos[0], mtmp.pos[1], rng=rng)
                xlight = True
            if cnt == 1 and _canseemon(world, mtmp):
                mptr = mtmp.mdata if mtmp.mdata is not None else _mons(dtype)
                what, cloud = msummon_environ(mptr)
                events.append(
                    MessageEvent(f"{_amonnam(mtmp)} appears in a {cloud} of {what}!")
                )
        cnt -= 1
    if xlight:
        # C 181-186: the xlight tail -- end the flash (the transient
        # light's cleanup, light.c 329-357)
        from .light import transient_light_cleanup

        transient_light_cleanup(world)
    return events


# ------------------------------------------------------------
# summon_minion (minion.c 196-255) -- the god's minion (pray.c)
# ------------------------------------------------------------


def summon_minion(world: "World", alignment: int, talk: bool, rng) -> List[Event]:
    """C: summon_minion (minion.c 196-255) -- the god's answer to a
    prayer: a lawful minion for a lawful god, an elemental for a neutral
    one, a major demon for a chaotic / unaligned one (a lawful angel is
    the only PM_ANGEL arm: it gets its emin min_align set and is not
    created peaceful).

    ``talk`` is C's verbose arm (the altar-desecration pair in pray.c
    1681/1692): the voice, the oath and the "appears before you" line.
    """
    from .makemon import makemon
    from .makemon import STRAT_APPEARMSG

    events: List[Event] = []
    if alignment == A_LAWFUL:
        mnum = lminion(world, rng)
    elif alignment == A_NEUTRAL:
        mnum = ELEMENTALS[_rn2(rng, len(ELEMENTALS))]
    elif alignment in (A_CHAOTIC, A_NONE):
        mnum = ndemon(world, rng, alignment)
    else:
        # C: impossible("unaligned player?"); mnum = ndemon(A_NONE);
        mnum = ndemon(world, rng, A_NONE)

    mon: Optional["Monster"] = None
    if mnum == NON_PM:
        mon = None
    elif mnum == PM_ANGEL:
        mon = makemon(world, rng, _mons(mnum), world.hero.pos, MM_EMIN | MM_NOMSG)
        if mon is not None:
            mon.isminion = True
            emin = mon.emin if mon.emin is not None else newemin(mon)
            emin.min_align = alignment
            emin.renegade = False
    elif mnum not in (PM_SHOPKEEPER, PM_GUARD, PM_ALIGNED_CLERIC, PM_HIGH_CLERIC):
        mon = makemon(world, rng, _mons(mnum), world.hero.pos, MM_EMIN | MM_NOMSG)
        if mon is not None:
            mon.isminion = True
            emin = mon.emin if mon.emin is not None else newemin(mon)
            emin.min_align = alignment
            emin.renegade = False
    else:
        mon = makemon(world, rng, _mons(mnum), world.hero.pos, MM_NOMSG)

    if mon is not None:
        if talk:
            # C 241-246: the voice of the god, the oath, the appear line.
            # The god's name is the role table's (align_gname); the
            # port has no role system, so the voice line is deferred and
            # the oath is spoken (the faithful half).
            # (ledger row) minion.c 242 — needs role — align_gname (the role god names; no role system)
            # (ledger row) minion.c 241-245 — needs deafness — the !Deaf half of the voice line (no deaf state)
            # (ledger row) minion.c 246 — needs setvoice — SetVoice(mon, 0, 80, 0) (no voice library)
            events.append(MessageEvent("Thou shalt pay for thine indiscretion!"))
            if _canspotmon(world, mon):
                events.append(MessageEvent(f"{_amonnam(mon)} appears before you."))
            mon.mstrategy &= ~STRAT_APPEARMSG
        mon.mpeaceful = False
        # don't call set_malign(); player was naughty (C 253)
    return events


# ------------------------------------------------------------
# demon_talk / bribe (minion.c 261-387)
# ------------------------------------------------------------


_NUMBER_RE = re.compile(r"^[ \t]*([+-]?\d+)")


def _parse_offer(answer: str) -> int:
    """C: ``sscanf(buf, "%ld", &offer) != 1`` -- the leading integer of
    the typed line, 0 when there is none (C's ``offer = 0L``)."""
    m = _NUMBER_RE.match(answer or "")
    return int(m.group(1)) if m else 0


def _money2mon(world: "World", mon: "Monster", amount: int) -> int:
    """C: money2mon (shk.c 156-178) -- move `amount` gold from the
    hero's pack into `mon`'s.  Returns the amount paid, 0 when the hero
    has no gold or not enough (C's impossible() arms)."""
    from .invent import addinv
    from .objects import ObjClass

    hero = world.hero
    gold = None
    for it in hero.inventory:
        if it.oclass == int(ObjClass.COIN):
            gold = it
            break
    if amount <= 0 or gold is None or gold.quan < amount:
        return 0
    gold.quan -= amount
    if gold.quan <= 0:
        from .invent import delobj

        delobj(world, gold.id)
    from .mkobj import mksobj
    from .objects import ObjType

    paid = mksobj(world, None, int(ObjType.GOLD_PIECE), init=False)
    paid.quan = amount
    addinv(world, mon.id, paid)
    return amount


def bribe(world: "World", mon_id: str, answer: str) -> Tuple[int, List[Event]]:
    """C: bribe (minion.c 360-387) -- the hero's counter-offer to the
    blackmailing demon.  ``answer`` is the line the front end read at
    C's ``getlin("How much will you offer?")`` prompt.

    Returns (offer, events): the amount actually handed over (0 when
    the offer was refused / unparsable) and the "You give ..." lines.
    """
    mon = world.actors[mon_id]
    events: List[Event] = []
    offer = _parse_offer(answer)
    umoney = _money_count(world.hero)

    if offer < 0:
        events.append(
            MessageEvent(f"You try to shortchange {_monnam(mon)}, but fumble.")
        )
        return 0, events
    if offer == 0:
        events.append(MessageEvent("You refuse."))
        return 0, events
    if offer >= umoney:
        events.append(MessageEvent(f"You give {_monnam(mon)} all your gold."))
        offer = umoney
    else:
        events.append(
            MessageEvent(f"You give {_monnam(mon)} {offer} {_currency(offer)}.")
        )
    _money2mon(world, mon, offer)
    return offer, events


def _money_count(mon: "Monster") -> int:
    """C: money_cnt(gi.invent) (core.invent.money_cnt)."""
    from .invent import money_cnt

    return money_cnt(mon)


def demon_talk(
    world: "World", mon_id: str, rng, answer: str = ""
) -> Tuple[bool, List[Event]]:
    """C: demon_talk (minion.c 261-357) -- a peaceful demon blackmails
    the hero: the demand, the hero's offer (``answer``, the bribe
    prompt's typed line), and the three outcomes (paid off, scowls and
    vanishes, or gets angry).

    Returns C's int as a bool: True = the demon will not attack (it was
    paid off or left), False = it is hostile now.
    """
    from .display import newsym
    from .makemon import set_malign
    from .teleport import rloc, tele_restrict

    mon = world.actors[mon_id]
    hero = world.hero
    events: List[Event] = []

    # C 265-274: an artifact blade's wielder gets no parley
    # (ledger row) minion.c 265-274 — needs artifacts — the u_wield_art(ART_EXCALIBUR | ART_DEMONBANE) angry arm
    if _wield_art(world, 0) or _wield_art(world, 1):
        if _canspotmon(world, mon):
            events.append(MessageEvent(f"{_amonnam(mon)} looks very angry."))
        else:
            events.append(MessageEvent("You feel tension building."))
        mon.mpeaceful = False
        mon.mtame = 0
        set_malign(world, mon)
        newsym(world, mon.pos)
        return False, events

    # C 276-284: wake a fainted hero, stop an occupation, and cancel a
    # running action -- C 280-283 is `if (gm.multi > 0) { nomul(0);
    # unmul(NULL); }`, which the real World.multi (Wave 230) makes
    # live.
    if is_fainted(hero):
        you(hero).fainted = 0  # C: reset_faint()
    else:
        from .occupation import stop_occupation

        events += stop_occupation(world)
        if world.multi > 0:
            from .hack import nomul_zero, unmul

            events += nomul_zero(world)
            events += unmul(world)

    # C 287-296: a hidden demon prince shows itself (Wave 227: the
    # minvis state is live).  C's `wasunseen = !canspotmon(mtmp)` reads
    # through the port's vision model: an invisible monster is spotted
    # only with the hero's SEE_INVIS (the mcastu HIDE-gate reading).
    if mon.mdata is not None and is_dprince(mon.mdata) and mon.minvis:
        from .makemon import STRAT_APPEARMSG

        wasunseen = not (_canspotmon(world, mon) and _hero_sees_invisible(world))
        mon.minvis = mon.perminvis = 0
        if wasunseen and _canspotmon(world, mon):
            events.append(MessageEvent(f"{_amonnam(mon)} appears before you."))
            mon.mstrategy &= ~STRAT_APPEARMSG
        newsym(world, mon.pos)

    # C 297-307: a demon hero is left alone (they don't blackmail their own)
    if hero.mdata is not None and hero.mdata.mlet == S_DEMON:
        sister = "Sister" if hero.female else "Brother"
        # (ledger row) minion.c 298-303 — needs deafness — the !Deaf / Deaf pair of the "Good hunting" lines (the port always speaks)
        events.append(MessageEvent(f'{_amonnam(mon)} says, "Good hunting, {sister}."'))
        # C 304-305: the tele_restrict gate around rloc (teleport.c
        # 1949-1959; the gate's line rides the events)
        restricted, restrict_events = tele_restrict(world, mon)
        events += restrict_events
        if not restricted:
            events += rloc(world, mon, rng, msg=True)
        return True, events

    cash = _money_count(hero)
    in_hell = _in_hell(world)
    same = sgn(world.hero_align) == sgn(mon.mdata.maligntyp) if mon.mdata else False
    demand = (cash * (_rnd(rng, 80) + 20 * (1 if in_hell else 0))) // (
        100 * (1 + (1 if same else 0))
    )

    if not demand or _unable_to_move(hero):
        mon.mpeaceful = False
        set_malign(world, mon)
        return False, events

    # C 324-326: an unmeetable demand when the demon holds the Amulet
    # (or the hero is Deaf -- the port has no deaf state)
    # (ledger row) minion.c 324-326 — needs deafness — the Deaf disjunct of the mon_has_amulet demand raise
    if _mon_has_amulet(mon):
        demand = cash + _rn1(rng, 1000, 125)

    # (ledger row) minion.c 328-332 — needs deafness — the Deaf alternative of the "demands N gold" line
    events.append(
        MessageEvent(
            f"{_amonnam(mon)} demands {demand} {_currency(demand)} for safe passage."
        )
    )
    # (ledger row) minion.c 334-335 — needs deafness — the !Deaf gate around the bribe prompt (the front end always asks)
    offer, bribe_events = bribe(world, mon_id, answer)
    events += bribe_events
    if offer >= demand:
        events.append(
            MessageEvent(f"{_amonnam(mon)} vanishes, laughing about cowardly mortals.")
        )
    elif offer > 0 and _rnd(rng, 5 * _cha(world.hero)) > (demand - offer):
        events.append(
            MessageEvent(f"{_amonnam(mon)} scowls at you menacingly, then vanishes.")
        )
    else:
        events.append(MessageEvent(f"{_amonnam(mon)} gets angry..."))
        mon.mpeaceful = False
        set_malign(world, mon)
        return False, events

    # C 349-354: the chronicle line
    # (ledger row) minion.c 352-354 — needs livelog — the livelog_printf record of the bribe (no live log)
    mon.alive = False  # C: mongone(mtmp)
    return True, events


def _cha(mon: "Monster") -> int:
    """C: ACURR(A_CHA) -- the hero's charisma (core.rules.current_ability)."""
    from .rules import current_ability

    return current_ability(mon, "cha")


def _in_hell(world: "World") -> bool:
    """C: Inhell -- is the hero in Gehennom (core.dungeon.in_hell)."""
    from .dungeon import in_hell

    return in_hell(world)


# ------------------------------------------------------------
# The guardian angel pair (minion.c 466-564)
# ------------------------------------------------------------


def lose_guardian_angel(world: "World", mon_id: Optional[str], rng) -> List[Event]:
    """C: lose_guardian_angel (minion.c 466-493) -- conflict: the
    guardian angel abandons the hero (C's NULL means it was not created
    yet) and 2..4 hostile angels are summoned to replace it."""
    from .place import enexto

    events: List[Event] = []
    if mon_id is not None:
        mon = world.actors[mon_id]
        if _canspotmon(world, mon):
            # (ledger row) minion.c 475-481 — needs deafness — the !Deaf / voiced rebuke pair (the port prints the rebuke)
            events.append(MessageEvent(f"{_monnam(mon)} rebukes you, saying:"))
            events.append(MessageEvent("Since you desire conflict, have some more!"))
        mon.alive = False  # C: mongone(mon)

    # create 2 to 4 hostile angels to replace the lost guardian
    for _ in range(_rn1(rng, 3, 2)):
        spot = enexto(world, rng, world.map, world.lev, world.hero.pos, _mons(PM_ANGEL))
        if spot is not None:
            mk_roamer(world, rng, _mons(PM_ANGEL), world.hero_align, spot, False)
    return events


def gain_guardian_angel(
    world: "World", rng, fervent: Optional[bool] = None
) -> List[Event]:
    """C: gain_guardian_angel (minion.c 497-564) -- the Astral Plane's
    reward: a tame guardian angel for a worthy hero.

    ``fervent`` is C's ``u.ualign.record > 8`` read: the port has no
    alignment record (``world.hero_align`` is the only alignment
    state), so the caller passes the answer; None reads the port's
    stand-in (False).

    The Conflict arm's alternative (C 505-513) needs a conflict state
    that does not exist -- see the ledger rows.
    """
    from .display import newsym
    from .invent import addinv
    from .makemon import STRAT_APPEARMSG, mongets, set_malign
    from .mkobj import bless
    from .objects import ObjType, W_ARMS, O
    from .place import enexto
    from .worn import m_dowear, which_armor

    events: List[Event] = []

    # C 503: Hear_again()
    # (ledger row) minion.c 503 — needs deafness — Hear_again() (no deaf state)
    # C 505-513: the Conflict arm
    # (ledger row) minion.c 505-513 — needs conflict — the Conflict arm (no conflict state)
    # C 514: the fervent gate
    if not fervent:
        return events

    # C 515-520: the voice
    events.append(MessageEvent("A voice whispers:"))
    # (ledger row) minion.c 510-519 — needs setvoice — the voice_deity SetVoice
    events.append(MessageEvent("Thou hast been worthy of me!"))

    hero = world.hero
    spot = enexto(world, rng, world.map, world.lev, hero.pos, _mons(PM_ANGEL))
    if spot is None:
        return events
    mtmp = mk_roamer(world, rng, _mons(PM_ANGEL), world.hero_align, spot, True)
    if mtmp is None:
        return events
    mtmp.mstrategy &= ~STRAT_APPEARMSG
    # C 535-538: the conduct gate (the angel is tame unless the hero is
    # petless-conduct)
    # (ledger row) minion.c 535-538 — needs pets — the u.uconduct.pets gate of the guardian angel's tameness
    mtmp.mtame = 10
    newsym(world, mtmp.pos)
    if not is_blind(hero):
        events.append(MessageEvent("An angel appears near you."))
    else:
        events.append(
            MessageEvent("You feel the presence of a friendly angel near you.")
        )
    # C 545-548: make him strong enough vs. endgame foes
    mtmp.m_lev = _rn1(rng, 8, 15)
    mtmp.max_hp = sum(_rnd(rng, 10) for _ in range(mtmp.m_lev)) + 30 + _rnd(rng, 30)
    mtmp.hp = mtmp.max_hp
    # C 549-556: the silver saber
    from .mthrowu import select_hwep

    otmp = select_hwep(world, mtmp)
    if otmp is None:
        from .mkobj import mksobj

        otmp = mksobj(world, rng, int(ObjType.SILVER_SABER), init=False)
        addinv(world, mtmp.id, otmp)
        # (ledger row) minion.c 551-552 — needs mpickobj — the mpickobj "merged weapon?" panic arm
    bless(otmp)
    if otmp.spe < 4:
        otmp.spe += _rnd(rng, 4)
    # C 557-561: a shield of reflection's replacement: the amulet
    shield = which_armor(world, mtmp, W_ARMS)
    if shield is None or shield.otyp != int(O.SHIELD_OF_REFLECTION):
        mongets(world, rng, mtmp, int(O.AMULET_OF_REFLECTION))
        m_dowear(world, mtmp, True)
    set_malign(world, mtmp)
    return events
