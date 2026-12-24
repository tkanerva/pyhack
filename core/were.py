"""C: src/were.c -- the were-creature system (Wave 199).

``were.c`` is the source group 6 ("Monster system") file the port did
not have: the lycanthrope machinery -- a were-creature's moon-gated
form change, the horde a were-creature summons, and the hero's own
lycanthropy.  The C file's 8 functions:

  were_change     8-45     the per-turn moon gate (m_calcdistress)
  counter_were    47-66    the human <-> beast pair (pure)
  were_beastie    69-93    "which werebeast is this critter like?" (pure)
  new_were        95-138   the actual form change
  were_summon     141-189  the horde a were-creature calls up
  you_were        191-210  the hero's lycanthropy change
  you_unwere      212-228  the hero's return to human form
  set_ulycn       231-237  lycanthropy caught or cured (u.ulycn + set_uasmon)

The state (core/types.py):

  You.ulycn           C: u.ulycn -- the hero's were-beast form index (the
                      ANIMAL form's PM index); NON_PM (-1) = not a were.
  World.night         C: night() (calendar.c 214-220), sampled once per
                      game by main.py (the World.midnight pattern).
  World.moonphase     C: flags.moonphase (0 = NEW_MOON .. 4 = FULL_MOON),
                      sampled once per game from phase_of_the_moon().
  World.were_changes  C: gw.were_changes -- the "a form changed" counter
                      (were.c 19 / 43 / 208).

The live call paths (the skeleton's "reachable" half):

- ``were_change`` runs in core.step's monster loop (C: m_calcdistress,
  mon.c 1198 -- run for EVERY monster every turn; a non-were returns
  at once, DRAW-FREE, so the pinned demo streams are untouched);
- the hero's lycanthropy lottery (C: allmain.c 328-330,
  ``ismnum(u.ulycn) && !Upolyd && !rn2(80 - 20 * night())``) runs in
  core.step's per-turn hero block and calls ``you_were``;
- ``you_unwere(FALSE)`` is the polymorph timer's were-arm (C:
  timeout.c 641-648), wired in core.polymorph.tick_polymorph.

Named divergences (the port's standing rules, not ledger rows):

- no ``svc.context.mon_moving``: ``were_change`` / ``new_were`` take a
  ``mon_moving`` flag (the step monster loop passes True; a hero-action
  caller leaves the default False) -- the C callers are m_calcdistress
  (monstering) and uhitm.c 3067 (the hero's blow);
- ``paranoid_query`` is the front-end's question: ``you_were`` /
  ``you_unwere`` take ``confirm`` (C's yes/no answer; the default True
  is C's no-prompt / "yes"), and ``you_were_question`` /
  ``you_unwere_question`` carry the text the console prints;
- ``Unaware`` (youprop.h 399: ``multi < 0 && (unconscious() ||
  is_fainted())``) is the port's ``is_asleep`` / ``is_fainted`` pair --
  the same stand-in core.step's ``was_asleep`` gate uses;
- the hero's ``u.umonnum`` is ``Monster.mnum`` (the form row's index);
- ``healmon`` is core.rules.heal (the house convention).

The ledger rows this module opens (all standing tokens):

SKIP: were.c 20 — needs deafness — the ``!Deaf`` half of the howl gate (no deaf state in the port)
SKIP: were.c 35 — needs sound — ``Soundeffect(se_canine_howl, 50)`` (no sound-effect system)
SKIP: were.c 122-124 — needs frozen — the ``mfrozen = 0`` / ``mcanmove = 1`` half of the wake (no mfrozen state)
SKIP: were.c 129 — needs mon-worn-gear — ``mon_break_armor(mon, FALSE)`` (a form change breaks the monster's armour; unported)
SKIP: were.c 130 — needs unwield-states — ``possibly_unwield(mon, FALSE)`` (a form change drops the monster's weapon; unported)
SKIP: were.c 134 — needs move-context — the ``svc.context.mon_moving`` guard (the ``mon_moving`` flag stands in)
SKIP: were.c 135 — needs elbereth — the ``onscary`` gate (core.place.onscary is a STUB answering False)
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, NamedTuple, Optional

from .events import Event, MessageEvent
from .hacklib import dist2, is_asleep, is_fainted, is_hallucinating, is_stunned
from .hacklib_inflection import an
from .mondata import is_human, is_were, set_mon_data
from .monst import MONS, PM_NAMES, monname, monsndx
from .monst_defs import FEMALE, LOW_PM, MALE, NEUTRAL, NON_PM
from .objects_defs import Prop
from .props import has_property
from .types import you

if TYPE_CHECKING:  # pragma: no cover
    from .monst_defs import PerMonst
    from .types import Monster, Pos, World

# ------------------------------------------------------------
# The PM anchors (the standing anchor recipe: resolved from PM_NAMES at
# import time -- the PM_ anchor set in monst_defs stops short of the
# were rows).  "wererat" appears twice in the table: the ANIMAL form
# first (PM_WERERAT = 91), the HUMAN form later (PM_HUMAN_WERERAT =
# 261, found by the index 200 lower bound -- the mondata.py 1827
# precedent).
# ------------------------------------------------------------

PM_WERERAT = PM_NAMES.index("wererat")
PM_WEREJACKAL = PM_NAMES.index("werejackal")
PM_WEREWOLF = PM_NAMES.index("werewolf")
PM_HUMAN_WERERAT = PM_NAMES.index("wererat", 200)
PM_HUMAN_WEREJACKAL = PM_NAMES.index("werejackal", 200)
PM_HUMAN_WEREWOLF = PM_NAMES.index("werewolf", 200)
PM_SEWER_RAT = PM_NAMES.index("sewer rat")
PM_GIANT_RAT = PM_NAMES.index("giant rat")
PM_RABID_RAT = PM_NAMES.index("rabid rat")
PM_JACKAL = PM_NAMES.index("jackal")
PM_FOX = PM_NAMES.index("fox")
PM_COYOTE = PM_NAMES.index("coyote")
PM_WOLF = PM_NAMES.index("wolf")
PM_WARG = PM_NAMES.index("warg")
PM_WINTER_WOLF = PM_NAMES.index("winter wolf")
PM_WINTER_WOLF_CUB = PM_NAMES.index("winter wolf cub")

# C: flag.h 80-81 -- the moon phases the night gate tests against
NEW_MOON = 0
FULL_MOON = 4


__all__ = [
    "NEW_MOON",
    "FULL_MOON",
    "PM_WERERAT",
    "PM_WEREJACKAL",
    "PM_WEREWOLF",
    "PM_HUMAN_WERERAT",
    "PM_HUMAN_WEREJACKAL",
    "PM_HUMAN_WEREWOLF",
    "PM_WINTER_WOLF_CUB",
    "WereSummon",
    "counter_were",
    "were_beastie",
    "were_change",
    "new_were",
    "were_summon",
    "you_were",
    "you_unwere",
    "set_ulycn",
    "you_were_question",
    "you_unwere_question",
]


# ------------------------------------------------------------
# Small helpers (the RNG adapters + the state queries)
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


def _protected(world: "World") -> bool:
    """C: Protection_from_shape_changers -- the HERO's property (the
    monsters' arms read the hero's, were.c 15 / 41 / 103 / 153)."""
    return has_property(world, world.hero, Prop.PROT_FROM_SHAPE_CHANGERS)


def _canseemon(world: "World", mon: "Monster") -> bool:
    """C: canseemon(mon) -- the hero can see the monster (core.vision's
    view of its square, the mcastu / monmove precedent)."""
    from .vision import can_see as vision_can_see

    return vision_can_see(world, mon.pos)


def _monnam(mon: "Monster") -> str:
    """C: Monnam(m) -- "the <name>" (the mhitm / mcastu precedent; the
    port has no per-monster knowledge state)."""
    if mon.is_hero:
        return "you"
    return f"the {mon.name}"


def _monnear(mon: "Monster", pos: "Pos") -> bool:
    """C: monnear (mon.c 2481-2488) -- the square is close enough to
    move or attack into: ``dist2 < 3`` (C's NODIAG grid-bug arm is
    dead -- the port has no grid bugs, the monmove rule)."""
    return dist2(mon.pos, pos) < 3


def _unaware(world: "World", mon: "Monster") -> bool:
    """C: Unaware (youprop.h 399: ``multi < 0 && (unconscious() ||
    is_fainted())``) -- the port's asleep / fainted stand-ins."""
    return is_asleep(mon) or is_fainted(mon)


def _controllable_poly(world: "World", mon: "Monster") -> bool:
    """C: ``Polymorph_control && !(Stunned || Unaware)`` -- the hero's
    polymorph-control property (the ring) while able to answer a
    question (were.c 195 / 215)."""
    if not has_property(world, mon, Prop.POLYMORPH_CONTROL):
        return False
    return not (is_stunned(mon) or _unaware(world, mon))


def _monster_nearby(world: "World") -> bool:
    """C: monster_nearby (hack.c 4106-4125) -- an adjacent monster that
    might hit the hero.  The port's occupation._monster_nearby is the
    standing stand-in (the 8-adjacent ring)."""
    from .occupation import _monster_nearby as nearby

    return nearby(world)


def _mons(pm: int) -> "PerMonst":
    """The mons[] row for `pm` with the table-row assert (the monmove
    `_mons` precedent: the PM_ anchors always exist)."""
    ptr = MONS[pm]
    assert ptr is not None
    return ptr


def _beast_word(pm: int) -> str:
    """C: ``mons[pm].pmnames[NEUTRAL] + 4`` -- the beast's neutral name
    without the "were" prefix ("werewolf" -> "wolf")."""
    return monname(_mons(pm), NEUTRAL)[4:]


# ------------------------------------------------------------
# counter_were / were_beastie -- the two pure tables
# ------------------------------------------------------------

_COUNTER_WERE = {
    PM_WEREWOLF: PM_HUMAN_WEREWOLF,
    PM_HUMAN_WEREWOLF: PM_WEREWOLF,
    PM_WEREJACKAL: PM_HUMAN_WEREJACKAL,
    PM_HUMAN_WEREJACKAL: PM_WEREJACKAL,
    PM_WERERAT: PM_HUMAN_WERERAT,
    PM_HUMAN_WERERAT: PM_WERERAT,
}

_BEASTIE = {}
for _pm in (PM_WERERAT, PM_SEWER_RAT, PM_GIANT_RAT, PM_RABID_RAT):
    _BEASTIE[_pm] = PM_WERERAT
for _pm in (PM_WEREJACKAL, PM_JACKAL, PM_FOX, PM_COYOTE):
    _BEASTIE[_pm] = PM_WEREJACKAL
for _pm in (PM_WEREWOLF, PM_WOLF, PM_WARG, PM_WINTER_WOLF, PM_WINTER_WOLF_CUB):
    _BEASTIE[_pm] = PM_WEREWOLF
del _pm  # the table-build loop's binder (the standing hygiene rule)


def counter_were(pm: int) -> int:
    """C: counter_were (were.c 47-66) -- the other half of a werebeast
    pair: the beast's human form, the human were's beast form; NON_PM
    for anything else.  DRAW-FREE."""
    return _COUNTER_WERE.get(pm, NON_PM)


def were_beastie(pm: int) -> int:
    """C: were_beastie (were.c 69-93) -- map a critter similar to a
    werebeast onto the werebeast it could be (the rat family -> the
    wererat, the jackal family -> the werejackal, the wolf family ->
    the werewolf, the winter wolf cub included); NON_PM for anything
    else.  DRAW-FREE."""
    return _BEASTIE.get(pm, NON_PM)


# ------------------------------------------------------------
# were_change -- the per-turn moon gate (were.c 8-45)
# ------------------------------------------------------------


def were_change(
    world: "World", mon_id: str, rng, mon_moving: bool = False
) -> List[Event]:
    """C: were_change (were.c 8-45) -- the lycanthrope's moon gate.

    C runs this for EVERY monster once a turn (m_calcdistress, mon.c
    1198) and for a werecreature the hero just struck (uhitm.c 3067).
    A human-form werecreature turns into its beast form unless the
    hero wears protection from shape changers; a beast turns back on
    ``!rn2(30)`` (or at once under that protection).

    Draws, in C's order: the human arm's
    ``rn2(night ? (full_moon ? 3 : 30) : (full_moon ? 10 : 50))`` --
    SHORT-CIRCUITED by Protection_from_shape_changers (C's ``&&``);
    the beast arm's ``rn2(30)`` -- ALWAYS drawn (C's ``||`` evaluates
    its left operand first).  A non-were draws nothing.

    ``mon_moving`` is the port's stand-in for C's
    ``svc.context.mon_moving`` (new_were's flee arm reads it); the
    step monster loop passes True.
    """
    mon = world.actors[mon_id]
    ptr = mon.mdata
    if ptr is None or not is_were(ptr):
        return []
    if is_human(ptr):
        if _protected(world):
            return []
        if world.night:
            gate = 3 if world.moonphase == FULL_MOON else 30
        else:
            gate = 10 if world.moonphase == FULL_MOON else 50
        if _rn2(rng, gate):
            return []
        events = new_were(world, mon_id, rng, mon_moving=mon_moving)
        world.were_changes += 1
        # C 20-39: a hound howls when its change goes unseen -- the
        # !Deaf half and the se_canine_howl Soundeffect are ledger rows
        if not _canseemon(world, mon):
            howler: Optional[str] = None
            if mon.mnum == PM_WEREWOLF:
                howler = "wolf"
            elif mon.mnum == PM_WEREJACKAL:
                howler = "jackal"
            if howler is not None:
                events.append(MessageEvent(f"You hear a {howler} howling at the moon."))
                events += _wake_nearto(world, mon.pos, 4 * 4)
        return events
    # C 41: the beast -> human arm; rn2(30) is drawn even when shielded
    if not _rn2(rng, 30) or _protected(world):
        new_were(world, mon_id, rng, mon_moving=mon_moving)
        world.were_changes += 1
    return []


def _wake_nearto(world: "World", pos: "Pos", distance: int) -> List[Event]:
    """C: wake_nearto(x, y, d) (mon.c 4411-4414) -- wake_nearto_core
    with petcall FALSE; ``distance`` is squared (C's own 4 * 4)."""
    from .monmove import wake_nearto_core

    return wake_nearto_core(world, pos, distance)


# ------------------------------------------------------------
# new_were -- the actual form change (were.c 95-138)
# ------------------------------------------------------------


def new_were(world: "World", mon_id: str, rng, mon_moving: bool = False) -> List[Event]:
    """C: new_were (were.c 95-138) -- flip a were-creature to the other
    half of its pair (counter_were).

    The gates in C's order: protection from shape changers blocks only
    the human -> beast direction (103-104); an unknown lycanthrope is
    C's impossible() (107-111); the "changes into a <beast>" line
    (113-117) prints when the hero sees the monster and is not
    hallucinating; the form swap through mondata.set_mon_data; the
    wake; the quarter-heal; the map refresh; then the scared-flee arm.

    Returns the events (the message and the heal / wake StatusEvents).
    DRAW-FREE until the (dead) onscary flee arm's rn1(9, 2).
    """
    from .display import newsym
    from .monmove import monflee
    from .place import onscary
    from .rules import heal

    mon = world.actors[mon_id]
    events: List[Event] = []
    if mon.mdata is None:
        return events
    if _protected(world) and is_human(mon.mdata):
        return events  # C 103-104

    pm = counter_were(monsndx(mon.mdata))
    if pm < LOW_PM:
        # C 107-111: impossible("unknown lycanthrope %s.", ...) -- the
        # port's silent return (nothing to print in the event stream)
        return events

    new_form = _mons(pm)
    if _canseemon(world, mon) and not is_hallucinating(world.hero):
        # C 113-117: "The werewolf changes into a wolf."
        if is_human(new_form):
            what = "human"
        else:
            what = monname(new_form, FEMALE if mon.female else MALE)[4:]
        events.append(MessageEvent(f"{_monnam(mon)} changes into a {what}."))

    set_mon_data(mon, new_form, 0)  # C 119
    if is_asleep(mon):  # C 120: the transformation wakens it
        mon.sleeping = 0
    # C 122-124: mfrozen = 0 / mcanmove = 1 -- the ledger row above
    # C 127: regenerate a quarter of the lost hit points
    events += heal(world, mon.id, (mon.max_hp - mon.hp) // 4, message=False)
    newsym(world, mon.pos)  # C 128
    # C 129: mon_break_armor(mon, FALSE) -- the ledger row above
    # C 130: possibly_unwield(mon, FALSE) -- the ledger row above

    # C 134-137: a scared, hostile were-creature flees (2..10 turns).
    # The port's onscary is a STUB answering False (the elbereth row),
    # so the arm is unreachable today -- the code keeps C's shape.
    target = mon.mgoal if mon.mgoal is not None else world.hero.pos
    if (
        mon_moving
        and not mon.mpeaceful
        and onscary(world, world.map, world.lev, target, mon.mdata)
        and _monnear(mon, target)
    ):
        release = monflee(mon, _rn1(rng, 9, 2), first=True, fleemsg=True, world=world)
        if release is not None:
            # C's release_hero events (the Wave-256 ustuck head) -- a
            # were-forming monster is never u.ustuck in practice, but
            # the arm keeps C's shape
            events.extend(e for batch in release for e in batch)
    return events


# ------------------------------------------------------------
# were_summon -- the horde (were.c 141-189)
# ------------------------------------------------------------


class WereSummon(NamedTuple):
    """C's were_summon out-params: the return value (``total``), the
    ``*visible`` count and the ``genbuf`` family word."""

    total: int
    visible: int
    generic: str


def were_summon(world: "World", ptr: "PerMonst", yours: bool, rng) -> WereSummon:
    """C: were_summon (were.c 141-189) -- a were-creature (or the hero
    in beast form) calls up a horde: ``rnd(5)`` tries, each a family
    critter placed at the hero's square (makemon -- byyou moves it to
    an adjacent one), counted when it is created and again when seen.

    The family rolls (C 156-175), with the short-circuits intact:
    rats ``rn2(3) ? sewer rat : rn2(3) ? giant rat : rabid rat``;
    jackals ``rn2(7) ? jackal : rn2(3) ? coyote : fox``;
    wolves ``rn2(5) ? wolf : rn2(2) ? warg : winter wolf``.

    ``yours`` (the hero's own summon, polyself.c 1636) tames each
    summon through tamedog (C's NULL object, givemsg FALSE).

    The ``genbuf`` out-param is the NamedTuple's ``generic``: C's
    caller seeds "creature" (mhitu.c 993) and the loop overwrites it
    with the family word ("rat" / "jackal" / "wolf") per iteration.
    """
    pm = monsndx(ptr)
    total = 0
    visible = 0
    generic = "creature"  # C's caller seed (mhitu.c 993)
    if _protected(world) and not yours:
        return WereSummon(0, 0, generic)

    from .makemon import makemon
    from .tame import tamedog
    from .types import NO_MM_FLAGS

    for _ in range(_rnd(rng, 5)):
        if pm in (PM_WERERAT, PM_HUMAN_WERERAT):
            if _rn2(rng, 3):
                typ = PM_SEWER_RAT
            elif _rn2(rng, 3):
                typ = PM_GIANT_RAT
            else:
                typ = PM_RABID_RAT
            generic = "rat"
        elif pm in (PM_WEREJACKAL, PM_HUMAN_WEREJACKAL):
            if _rn2(rng, 7):
                typ = PM_JACKAL
            elif _rn2(rng, 3):
                typ = PM_COYOTE
            else:
                typ = PM_FOX
            generic = "jackal"
        elif pm in (PM_WEREWOLF, PM_HUMAN_WEREWOLF):
            if _rn2(rng, 5):
                typ = PM_WOLF
            elif _rn2(rng, 2):
                typ = PM_WARG
            else:
                typ = PM_WINTER_WOLF
            generic = "wolf"
        else:
            continue  # C 176-177: an unknown type spends the iteration
        mtmp = makemon(world, rng, _mons(typ), world.hero.pos, NO_MM_FLAGS)
        if mtmp is not None:
            total += 1
            if _canseemon(world, mtmp):
                visible += 1
        if yours and mtmp is not None:
            tamedog(world, mtmp, givemsg=False, rng=rng)
    return WereSummon(total, visible, generic)


# ------------------------------------------------------------
# you_were / you_unwere / set_ulycn (were.c 191-237)
# ------------------------------------------------------------


def you_were(world: "World", mon_id: str, rng, confirm: bool = True) -> List[Event]:
    """C: you_were (were.c 191-210) -- the hero's lycanthropy change.

    ``confirm`` is C's ``paranoid_query(ParanoidWerechange, "Do you
    want to change into ...?")`` answer (the console asks; the text is
    ``you_were_question``).  C asks only when
    ``Polymorph_control && !(Stunned || Unaware)``; otherwise a
    monster next to the hero blocks the change (``monster_nearby``).

    The transformation itself is core.polymorph.polymon (C's polymon
    takes the form's PerMonst row).
    """
    mon = world.actors[mon_id]
    ulycn = you(mon).ulycn
    if ulycn < LOW_PM:
        # C never reaches you_were with NON_PM (its callers check
        # ismnum(u.ulycn)); the guard is the port's.
        return []
    if has_property(world, mon, Prop.UNCHANGING) or mon.mnum == ulycn:
        return []  # C 197-198
    if _controllable_poly(world, mon):
        if not confirm:
            return []  # C 199-204: the prompt's "no"
    elif _monster_nearby(world):
        return []  # C 205-207
    world.were_changes += 1  # C 208
    from .polymorph import polymon

    return polymon(world, mon_id, _mons(ulycn), rng)  # C 209


def you_unwere(
    world: "World", mon_id: str, purify: bool, rng, confirm: bool = True
) -> List[Event]:
    """C: you_unwere (were.c 212-228) -- the hero's return to human form.

    ``purify`` (the prayer / potion cure) first "You feel purified."
    and cures the lycanthropy (set_ulycn(NON_PM)).  The rehumanize
    then needs: not Unchanging, in a were form, no monster next to the
    hero, and either no polymorph control or C's "Remain in beast
    form?" answered no (``confirm`` is that answer -- True = remain).

    When the rehumanize cannot run but the hero IS a were-beast with no
    timer running (C 226-227), the timer is set to rn1(200, 200) --
    "40% of initial were change".
    """
    mon = world.actors[mon_id]
    events: List[Event] = []
    controllable_poly = _controllable_poly(world, mon)

    if purify:
        events.append(MessageEvent("You feel purified."))  # C 218
        set_ulycn(world, mon_id, NON_PM)  # C 219: cure lycanthropy

    iswere = mon.mdata is not None and is_were(mon.mdata)
    if (
        not has_property(world, mon, Prop.UNCHANGING)
        and iswere
        and not _monster_nearby(world)
        and (not controllable_poly or not confirm)
    ):
        from .polymorph import rehumanize

        events += rehumanize(world, mon_id, rng)  # C 225
    elif iswere and not you(mon).polymorph_timer:
        # C 226-227: the 40%-of-initial-change timer
        you(mon).polymorph_timer = _rn1(rng, 200, 200)
    return events


def set_ulycn(world: "World", mon_id: str, which: int) -> None:
    """C: set_ulycn (were.c 231-237) -- lycanthropy is caught or cured
    (no shape change involved): store the beast index and re-read the
    form's innate intrinsics (C's set_uasmon -- Drain_resistance is the
    one the comment names)."""
    mon = world.actors[mon_id]
    you(mon).ulycn = which
    from .polymorph import set_uasmon

    set_uasmon(world, mon)


# ------------------------------------------------------------
# The prompt texts (C's paranoid_query strings; the console asks)
# ------------------------------------------------------------


def you_were_question(world: "World", mon_id: str) -> Optional[str]:
    """C: you_were's question (were.c 201-202) -- "Do you want to
    change into <an> <beast>?".  None when C would not ask (no
    polymorph control, or stunned / unaware)."""
    mon = world.actors[mon_id]
    if not _controllable_poly(world, mon):
        return None
    return f"Do you want to change into {an(_beast_word(you(mon).ulycn))}?"


def you_unwere_question() -> str:
    """C: you_unwere's question (were.c 224) -- the paranoid_query
    text.  ``confirm`` is its answer (True = remain in beast form)."""
    return "Remain in beast form?"
