"""Tests for the tracking wave (PLAN-TRACK.md): core.track's hero
footprint track (src/track.c 14-72 -- settrack / gettrack / hastrack),
the per-monster `mtrack` memory (monmove.c 76-92 -- mon_track_add /
mon_track_clear / can_track) and C's readers: the m_move goal rewrite
(monmove.c 1882-1890) + backtracking lottery (1961-1967), the dog_goal
gettrack head (dogmove.c 613-643) + the pet backtracking lottery
(1248-1254), the monflee tail clear (monmove.c 528-529), the rloc_to
clear (teleport.c 1683) and the step's settrack writer (allmain.c
243).

C ground truth: the hero's track is a 100-deep ring the moveloop's
settrack() stamps once per round (gated on no ring of stealth);
gettrack(x, y) walks it NEWEST-first and C's answer is
`ndist <= 1 ? (ndist ? tc : 0) : continue` -- an ADJACENT track
square (distance exactly 1, the king-move metric: the hero is right
there) is THE answer; a track square ON (x, y) (distance 0 -- the
caller's own square) answers NULL and the walk STOPS; a FAR one
keeps the walk going.  A monster that did not see the hero walks
toward the hero's last footprint, and both walks skip a square the
monster just left with C's own lottery.

Draw discipline: every writer and every track query is draw-free; the
two lotteries spend their die ONLY on a remembered square, and every
fixture below either carries no memory (no die) or its exact preset.
The walk fixtures carry an ANCIENT whistletime (the test_petmemory
C-quirk lesson) so a dog walk spends its wander dice."""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import dogmove, monmove
from core.monmove import (
    MTSZ,
    can_track,
    mmove,
    mon_track_add,
    mon_track_clear,
)
from core.commands import MoveCommand, WaitCommand
from core.monst import MONS, PM_NAMES
from core.objects import O
from core.step import step
from core.track import UTSZ, gettrack, hastrack, settrack
from core.types import Item, Monster, ObjectType, ScrollType


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _eyeless():
    """A row with M1_NOEYES set (the flag the can_track test reads)."""
    from dataclasses import replace

    from core.monst_defs import M1_NOEYES

    ptr = _row("goblin")
    return replace(ptr, mflags1=ptr.mflags1 | M1_NOEYES)


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_petmemory _mon
    shape; the dog default is the ANCIENT whistletime -- a walk fixture
    that must spend the wander dice)."""
    ptr = _row(kind)
    name = kw.pop("name", kind.capitalize())
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", f"{kind.replace(' ', '_')}_0")
    kw.setdefault("lev", 1)
    if kind == "dog":
        kw.setdefault("hungrytime", 100000)  # never starves
        kw.setdefault("whistletime", -100000)  # ANCIENT -- whappr FALSE
    return make_monster(kind=kind, pos=pos, name=name, mdata=ptr, mnum=ptr.pmidx, **kw)


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(width=16), hero=hero or make_hero(pos=(2, 2)), monsters=monsters
    )
    w.lev = 1
    return w


def _fill_sight(w) -> None:
    """The all-floor fixture's sight (the test_petmemory pattern): the
    dog_goal follow arm's in_masters_sight read and the dog_move walk
    both read the hero's vision array."""
    from core.vision import vision_recalc

    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]


class _FirstRng:
    """The test_petmemory _WalkRng shape: every die answers its
    range's MAXIMUM (the wander arms never fire) except the FIRST,
    which carries the fixture's preset -- the backtracking die's
    MISS / HIT control."""

    def __init__(self, first):
        self.first = first
        self.calls = 0

    def randint(self, a, b):
        self.calls += 1
        if self.calls == 1:
            return self.first
        return b

    def choice(self, seq):
        self.calls += 1
        return seq[-1]


# ------------------------------------------------------------
# the hero's track (C: track.c)
# ------------------------------------------------------------


def test_settrack_stamps_the_hero_square():
    """C 24-37: one stamp per round, the hero's POST-action square;
    the list grows to UTSZ and stays capped (C's utpnt keeps counting
    past the cap -- the port's counter records it)."""
    w = _world()
    settrack(w)
    assert w.utrack == [(2, 2)]
    w.hero.pos = (3, 2)
    settrack(w)
    assert w.utrack == [(2, 2), (3, 2)]
    assert w.utpnt == 2
    # the cap: UTSZ stamps fill the list, no more append
    for i in range(UTSZ + 5):
        w.hero.pos = (i % 10, i // 10)
        settrack(w)
    assert len(w.utrack) == UTSZ
    assert w.utpnt == 2 + UTSZ + 5


def test_gettrack_answer_shape():
    """C 41-58: the walk is NEWEST-first; C's answer is
    `ndist <= 1 ? (ndist ? tc : 0) : continue` -- an ADJACENT track
    square (distance exactly 1, the king-move metric: the hero is
    right there) is THE answer; a track square ON (x, y) (distance 0
    -- the caller's own square) answers NULL and the walk STOPS; a
    FAR one keeps the walk going."""
    w = _world()
    # an empty track answers None
    assert gettrack(w, 5, 5) is None
    # far squares keep the walk going (no answer)
    w.utrack = [(9, 9), (8, 8)]
    assert gettrack(w, 5, 5) is None
    # an ADJACENT track square (distance 1 -- the hero is there) is
    # the answer, and the walk STOPS there
    w.utrack = [(9, 9), (6, 5)]
    assert gettrack(w, 5, 5) == (6, 5)
    # a DIAGONAL-adjacent square is also distance 1 (the king-move
    # metric) -- the answer
    w.utrack = [(6, 6)]
    assert gettrack(w, 5, 5) == (6, 6)
    # the track square ON the caller's square answers NULL and the
    # walk STOPS: the older far square is NOT reached
    w.utrack = [(9, 9), (5, 5)]
    assert gettrack(w, 5, 5) is None


def test_gettrack_walks_newest_first():
    """C 47-51: the visit order is (utpnt - 1) mod UTSZ downward --
    the NEWEST entry first; the port's newest-LAST list reversed is
    C's exact order (the first near entry in that order wins -- a
    NULL answer stops the walk, so a newer NULL hides an older hit)."""
    w = _world()
    # the NEWER square is ON (5, 5) (a NULL answer, the walk STOPS);
    # the older ADJACENT square is never reached
    w.utrack = [(6, 5), (5, 5)]
    assert gettrack(w, 5, 5) is None
    # the NEWER square is ADJACENT (the answer); the older ON-square
    # is never reached
    w.utrack = [(5, 5), (6, 5)]
    assert gettrack(w, 5, 5) == (6, 5)


def test_hastrack_membership():
    """C 62-72: the plain membership test over the stored entries."""
    w = _world()
    w.utrack = [(3, 3), (4, 4)]
    assert hastrack(w, 3, 3)
    assert hastrack(w, 4, 4)
    assert not hastrack(w, 5, 5)


# ------------------------------------------------------------
# the monster memory (C: monmove.c 76-92)
# ------------------------------------------------------------


def test_mon_track_add_shifts_and_caps():
    """C 76-86: newest FIRST, the 4-deep shift; the tail drops off at
    MTSZ exactly like C's slot 3."""
    g = _mon("goblin")
    mon_track_add(g, (8, 4))
    mon_track_add(g, (9, 4))
    mon_track_add(g, (10, 4))
    assert g.mtrack == [(10, 4), (9, 4), (8, 4)]
    mon_track_add(g, (11, 4))
    assert g.mtrack == [(11, 4), (10, 4), (9, 4), (8, 4)]
    mon_track_add(g, (12, 4))
    assert len(g.mtrack) == MTSZ
    assert g.mtrack == [(12, 4), (11, 4), (10, 4), (9, 4)]


def test_mon_track_clear():
    """C 88-92: the memory zeroes."""
    g = _mon("goblin")
    mon_track_add(g, (8, 4))
    mon_track_add(g, (9, 4))
    mon_track_clear(g)
    assert g.mtrack == []


def test_can_track_reads_the_eyes():
    """C: can_track (mondata.c 621-628) -- the Excalibur arm dead (no
    artifacts), the live test is the row's eyes; a flat-stat demo
    monster (no row) answers True (the standing flat-stat rule)."""
    assert can_track(_row("goblin"))
    assert can_track(_row("floating eye"))  # eyecount 1, haseyes TRUE
    assert not can_track(_eyeless())  # M1_NOEYES
    assert can_track(None)


# ------------------------------------------------------------
# the m_move readers (C: monmove.c 1882-1890 / 1961-1967)
# ------------------------------------------------------------


def test_mmove_goal_rewrite_toward_the_track():
    """C 1882-1890: a tracker that did not see the hero (the port's
    should_see is dead -- the arm is always live) walks toward the
    hero's last FOOTPRINT, not the hero.  The goblin at (10, 4): the
    hero is at (2, 10) (DOWN-LEFT), a footprint at (11, 4) (RIGHT of
    the goblin -- adjacent, the answer).  Without the rewrite the
    goblin walks toward the hero (left / down); with it the footprint
    pulls RIGHT -- the two goals disagree, so the walk's direction
    pins the rewrite.  DRAW-FREE on the walk (no memory, no search)."""
    hero = make_hero(pos=(2, 10))
    w = _world(monsters=(_mon("goblin", pos=(10, 4)),), hero=hero)
    w.utrack = [(11, 4)]  # adjacent to (10, 4) -- the answer
    status, events = mmove(w, w.actors["goblin_0"], SeqRng())
    assert status == monmove.MMOVE_MOVED, events
    goblin = w.actors["goblin_0"]
    # the footprint at (11, 4) is the goal: the walk stepped RIGHT
    # (toward the track), NOT toward the hero at (2, 10) (left)
    assert goblin.pos == (11, 4)


def test_mmove_goal_rewrite_is_gated_on_should_see():
    """C 1882: the track rewrite runs ONLY when the monster did NOT
    see the hero (`!should_see` -- the monmove.c 1863-1865 test that
    reads the mux/muy memory, Wave 233).  The goblin at (10, 4) with
    the hero at (6, 4): within the 6-square radius, the level dark (the
    lit term passes), the hero has a line of sight to the goblin --
    should_see is TRUE, so the footprint at (11, 4) is IGNORED and the
    goblin walks toward the HERO (left) instead of the track (right).
    DRAW-FREE: set_apparxy reads the hero (the goblin sees him), the
    search gate short-circuits (hostile) and the walk spends nothing."""
    hero = make_hero(pos=(6, 4))
    w = _world(monsters=(_mon("goblin", pos=(10, 4)),), hero=hero)
    _fill_sight(w)
    w.utrack = [(11, 4)]  # adjacent -- the answer when the rewrite fires
    status, events = mmove(w, w.actors["goblin_0"], SeqRng())
    assert status == monmove.MMOVE_MOVED, events
    goblin = w.actors["goblin_0"]
    assert goblin.pos == (9, 4)  # toward the hero, not the footprint
    assert (goblin.mux, goblin.muy) == (6, 4)  # the memory is the hero


def test_mmove_goal_rewrite_skips_when_hero_is_on_a_footprint():
    """C 1882-1890 + track.c 54-55: the hero standing ON a recent
    footprint answers gettrack NULL (adjacent == the hero is there),
    so the goal stays the hero -- the walk ends on the hero's square
    (the u_at arm, C 2012-2015).  DRAW-FREE."""
    hero = make_hero(pos=(8, 5))
    w = _world(monsters=(_mon("goblin", pos=(8, 4)),), hero=hero)
    w.utrack = [(8, 5)]
    status, events = mmove(w, w.actors["goblin_0"], SeqRng())
    assert status == monmove.MMOVE_NOTHING, events
    assert w.actors["goblin_0"].pos == (8, 4)


def test_mmove_backtracking_lottery_skips_the_remembered_square():
    """C 1961-1967: a candidate the monster just left is skipped with
    `rn2(4 * (cnt - j))` -- the die is spent ONLY on the remembered
    square.  The goblin at (10, 4) chasing the hero at (2, 2) with NO
    footprint near (no goal rewrite); the memory holds (10, 5) (a
    side square).  The walk's first candidate is (9, 4) (the nearest
    to the hero); (10, 5) is a later candidate that the MISS die
    (0) keeps and the HIT die (1) skips -- the pin is the walk's end
    square differing between the two dice ONLY when the remembered
    square is the one selected.  The fixture below makes (10, 5) the
    SELECTED square: the hero at (10, 8) (straight DOWN), the memory
    at (10, 5) (the nearest candidate): MISS -> the goblin stays at
    (10, 5); HIT -> it steps elsewhere (the first candidate, (9, 4)
    or (11, 4) or (10, 4) itself... the unconditional first-selection
    picks the first candidate in mfndpos order)."""
    hero = make_hero(pos=(10, 8))
    # MISS: the remembered square is the selected one -- kept
    w = _world(monsters=(_mon("goblin", pos=(10, 4)),), hero=hero)
    g = w.actors["goblin_0"]
    g.mtrack = [(10, 5)]
    status, events = mmove(w, g, SeqRng(0))
    assert status == monmove.MMOVE_MOVED, events
    assert g.pos == (10, 5)
    # HIT: the remembered square is skipped -- the walk takes the
    # first candidate instead (a different square)
    w2 = _world(monsters=(_mon("goblin", pos=(10, 4)),), hero=hero)
    g2 = w2.actors["goblin_0"]
    g2.mtrack = [(10, 5)]
    status2, events2 = mmove(w2, g2, SeqRng(1))
    assert status2 == monmove.MMOVE_MOVED, events2
    assert g2.pos != (10, 5)


def test_mmove_move_tail_stamps_the_memory():
    """C 2064: the square the monster just left goes onto its memory
    (newest FIRST).  DRAW-FREE on the stamp."""
    hero = make_hero(pos=(2, 2))
    w = _world(monsters=(_mon("goblin", pos=(10, 4)),), hero=hero)
    g = w.actors["goblin_0"]
    status, events = mmove(w, g, SeqRng())
    assert status == monmove.MMOVE_MOVED, events
    assert g.mtrack == [(10, 4)]


# ------------------------------------------------------------
# the dog readers (C: dogmove.c 613-643 / 1248-1254 / 1315)
# ------------------------------------------------------------


def test_dog_goal_gettrack_head():
    """C 613-621: the follow arm with the goal on the hero's square
    and the dog OUT of the hero's sight: a hero track near the dog's
    OWN square (a footprint the hero left passing by) replaces the
    goal and clears the remembered square.  DRAW-FREE."""
    hero = make_hero(pos=(2, 2))
    dog = _mon("dog", pos=(8, 4), mtame=1, mpeaceful=True)
    dog.edog.ogoal = (7, 7)
    w = _world(monsters=(dog,), hero=hero)
    w.utrack = [(8, 3)]  # a footprint diagonal-adjacent to the dog
    appr, goal = dogmove.dog_goal(w, dog, 0, 6, False, SeqRng())
    assert goal == (8, 3)
    assert dog.edog.ogoal is None


def test_dog_goal_gettrack_miss_falls_through_to_ogoal():
    """C 622-628: no track near the dog -> the Wave-80 reuse arm runs
    (the remembered square, then cleared).  DRAW-FREE."""
    hero = make_hero(pos=(2, 2))
    dog = _mon("dog", pos=(8, 4), mtame=1, mpeaceful=True)
    dog.edog.ogoal = (7, 7)
    w = _world(monsters=(dog,), hero=hero)
    w.utrack = [(14, 7)]  # far from the dog's square
    appr, goal = dogmove.dog_goal(w, dog, 0, 6, False, SeqRng())
    assert goal == (7, 7)
    assert dog.edog.ogoal is None


def test_dog_move_backtracking_lottery():
    """C 1248-1254: >5 tiles from the hero, a candidate the pet just
    left is skipped with `rn2(MTSZ * (k - j))` -- the die is spent
    ONLY on the remembered square.  The pet at (10, 2), the hero at
    (2, 2) (distmin 8 > 5, straight LEFT -- the goal), the memory
    holds (9, 2) (the nearest candidate, straight toward the hero).
    The rng answers NONZERO (its range's maximum) for every die
    EXCEPT the first: the wander arms (j > 0 / j == 0) never fire and
    only the j < 0 picks run, so the walk is deterministic.  The
    FIRST die is the backtracking die at (9, 2) (the dog has no
    items, the hunger head is free and the IS_ROOM arm
    short-circuits): 0 (a MISS) keeps the square -> the dog steps to
    (9, 2); nonzero (a HIT) skips it -> the dog steps to the next
    j < 0 candidate, (9, 1).  The walk fixtures carry the ANCIENT
    whistletime (the module docstring's C-quirk lesson)."""
    hero = make_hero(pos=(2, 2))
    dog = _mon("dog", pos=(10, 2), mtame=1, mpeaceful=True)
    w = _world(monsters=(dog,), hero=hero)
    _fill_sight(w)
    dog.mtrack = [(9, 2)]
    status, events = dogmove.dog_move(w, dog, _FirstRng(0))
    assert status == monmove.MMOVE_MOVED, events
    assert dog.pos == (9, 2)
    dog2 = _mon("dog", pos=(10, 2), mtame=1, mpeaceful=True)
    w2 = _world(monsters=(dog2,), hero=hero)
    _fill_sight(w2)
    dog2.mtrack = [(9, 2)]
    status2, events2 = dogmove.dog_move(w2, dog2, _FirstRng(1))
    assert status2 == monmove.MMOVE_MOVED, events2
    # the HIT: (9, 2) is skipped -- the walk takes the next j < 0
    # candidate in mfndpos order ((9, 3) on this map: the column-first
    # scan visits (9, 1) / (9, 3) after (9, 2))
    assert dog2.pos == (9, 3)


def test_dog_move_tail_stamps_the_memory():
    """C 1315: the square the pet just left goes onto its memory."""
    hero = make_hero(pos=(2, 2))
    dog = _mon("dog", pos=(10, 4), mtame=1, mpeaceful=True)
    w = _world(monsters=(dog,), hero=hero)
    status, events = dogmove.dog_move(w, dog, SeqRng(0, 0, 0, 0, 0, 0, 0, 0))
    assert status == monmove.MMOVE_MOVED, events
    assert dog.mtrack == [(10, 4)]


# ------------------------------------------------------------
# the writers (C: monmove.c 528-529, teleport.c 1683, allmain.c 243)
# ------------------------------------------------------------


def _scare_scroll(id="scr_0") -> Item:
    return Item(
        id=id,
        otype=ObjectType.SCROLL,
        name="scare monster",
        scroll_type=ScrollType.SCARE_MONSTER,
        otyp=int(O.SCR_SCARE_MONSTER),
        carrier="player",
    )


def test_scared_monster_forgets_its_memory():
    """C: monflee's tail clear (monmove.c 528-529) -- the scroll of
    scare monster's flee drops the backtracking memory."""
    from core.scrolls import _seffect_scare_monster

    hero = make_hero(pos=(2, 2))
    g = _mon("goblin", pos=(8, 4))
    g.mtrack = [(8, 4), (9, 4)]
    w = _world(monsters=(g,), hero=hero)
    # the hero must SEE the monster (the walk's cansee gate); the
    # all-floor fixture's sight is filled by the caller in C, here the
    # direct call reads can_see -- fill it the test_tame pattern
    from core.vision import vision_recalc

    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]
    _seffect_scare_monster(w, w.hero, _scare_scroll())
    assert g.mflee == 1
    assert g.mtrack == []


def test_rloc_to_clears_the_memory():
    """C: teleport.c 1683 -- a teleported monster forgets the squares
    it recently left."""
    from core.teleport import rloc_to

    hero = make_hero(pos=(2, 2))
    g = _mon("goblin", pos=(8, 4))
    g.mtrack = [(8, 4)]
    w = _world(monsters=(g,), hero=hero)
    rloc_to(w, g, (10, 6), msg=False)
    assert g.mtrack == []


def test_step_stamps_the_hero_track():
    """C: allmain.c 243 -- the moveloop's round block stamps the
    hero's POST-action square once per turn (after the hero's action
    and the monster phase).  A waiting hero's footprint accumulates;
    a MOVING hero's is stamped where it ENDED UP."""
    hero = make_hero(pos=(5, 4))
    w = _world(hero=hero)
    step(w, WaitCommand(), SeqRng())
    assert w.utrack == [(5, 4)]
    step(w, MoveCommand(1, 0), SeqRng())
    # the hero moved to (6, 4): the stamp is the POST-action square
    assert w.utrack == [(5, 4), (6, 4)]
