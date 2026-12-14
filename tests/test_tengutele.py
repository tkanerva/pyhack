"""Tests for the tengu teleport arm (Wave 76): the mmove arm
(src/monmove.c 1843-1851) + core.teleport (rloc / rloc_to /
rloc_pos_ok, teleport.c 1575-1895; mnexto, mon.c 3963-3991).

C's arm: `ptr == &mons[PM_TENGU] && !rn2(5) && !mtmp->mcan &&
!tele_restrict(mtmp)` -- the SPECIES test short-circuits first (a
non-tengu spends NO draw), then the 1-in-5 lottery, then `mcan`;
`tele_restrict` is DEAD (no noteleport level).  On the win a weak /
peaceful / half-the-time tengu runs `rloc` and a strong angry one
runs `mnexto` (next to the hero); the turn ends through postmov with
MMOVE_MOVED (the port shape: check_traps, the door arm, the pickup
tail).

The draw budgets pinned here:
  - the gate die is `rn2(5)`, spent by a tengu ONLY (a goblin's walk
    spends none at this site);
  - the rloc phase spends `rn2(width - 1)` + `rn2(height)` PER random
    attempt until rloc_pos_ok accepts (the tengu is a flyer over
    nothing but an ordinary floor walker -- every floor square of the
    bare test map is good);
  - the rn2(2) destination die is spent ONLY when the tengu is strong
    (hp >= 7) AND hostile (the C 1845 short-circuit order);
  - the postmov tail is draw-free on a bare map (no trap, no door,
    nothing to pick up).
"""

from typing import List, Tuple

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core.events import MessageEvent
from core.monmove import MMOVE_MOVED, mmove
from core.monst import MONS
from core.mondata_data import PM_TENGU
from core.teleport import mnexto, rloc, rloc_pos_ok, rloc_to
from core.types import Monster, World


def _tengu(pos=(8, 4), **kw) -> Monster:
    """A tengu carrying its table row (the test_shkpri _mon shape;
    lev defaults to 1 -- monster_at filters by level)."""
    ptr = MONS[PM_TENGU]
    assert ptr is not None
    kw.setdefault("hp", 13)
    kw.setdefault("max_hp", 13)
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", "tengu_0")
    kw.setdefault("lev", 1)
    return make_monster(
        kind="tengu", pos=pos, name="Tengu", mdata=ptr, mnum=PM_TENGU, **kw
    )


def _goblin(pos=(8, 4), **kw) -> Monster:
    """A goblin with its table row (the non-tengu short-circuit pin)."""
    from core.monst import PM_NAMES

    ptr = MONS[PM_NAMES.index("goblin")]
    assert ptr is not None
    kw.setdefault("hp", 8)
    kw.setdefault("max_hp", 8)
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", "goblin_0")
    kw.setdefault("lev", 1)
    return make_monster(kind="goblin", pos=pos, name="Goblin", mdata=ptr, **kw)


def _world(monsters: Tuple[Monster, ...] = (), hero=None) -> World:
    w = make_world(
        map=make_map(width=12, height=8),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
    )
    w.lev = 1
    for m in monsters:
        m.lev = 1  # the conftest default is 0; monster_at filters by lev
    return w


def _msgs(events) -> List[str]:
    return [e.text for e in events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# the arm's gate (C 1843's disjunction order)
# ------------------------------------------------------------


def test_tengu_wins_lottery_teleports():
    """rn2(5) == 0 (the win); the strong tengu's rn2(2) = 0 -> rloc
    (C 1845: the die is spent and a ZERO roll takes the rloc arm);
    the turn ends MMOVE_MOVED through the postmov shape."""
    t = _tengu()
    w = _world((t,))
    # gate 0 (win), rn2(2) = 0 (-> rloc), rloc phase: x = 0+1 = 1,
    # y = 0 -> (1, 0) good
    rng = SeqRng(0, 0, 0, 0)
    mmoved, events = mmove(w, t, rng)
    assert mmoved == MMOVE_MOVED
    assert t.pos == (1, 0)
    assert rng._values == []  # every draw spent, none over


def test_tengu_loses_lottery_walks():
    """rn2(5) != 0 -> the arm falls through to the generic walk (the
    lost lottery spent its die and nothing else)."""
    t = _tengu()
    w = _world((t,))
    # gate 1 (lose), then the walk's appr computation + search gate
    # (hostile: no rn2(10) draw) + the selection loop (draw-free at
    # appr == 1) + the postmov tail (draw-free on a bare map)
    rng = SeqRng(1)
    mmoved, events = mmove(w, t, rng)
    assert mmoved == MMOVE_MOVED
    assert t.pos != (8, 4)  # the walk moved it toward the hero
    assert rng._values == []


def test_tengu_cancelled_keeps_square():
    """mcan: the rn2(5) draw is STILL spent (C 1843's order) and the
    arm falls through to the walk."""
    t = _tengu(mcan=True)
    w = _world((t,))
    rng = SeqRng(0)  # the win die; the walk that follows is draw-free
    mmoved, events = mmove(w, t, rng)
    assert mmoved == MMOVE_MOVED
    assert rng._values == []  # exactly ONE die: the gate lottery


def test_non_tengu_spends_no_draw_at_the_arm():
    """C's PM_TENGU test short-circuits: a goblin's mmove never draws
    at the arm (the empty-rng tripwire: an empty SeqRng would raise on
    any pop -- the goblin walks with NO draw at appr == 1)."""
    g = _goblin()
    w = _world((g,))
    rng = SeqRng()  # the empty-rng tripwire: NO die at the arm
    mmoved, events = mmove(w, g, rng)
    assert mmoved == MMOVE_MOVED
    assert g.pos != (8, 4)


# ------------------------------------------------------------
# the destination die (C 1845's short-circuit order)
# ------------------------------------------------------------


def test_strong_angry_tengu_rolls_rn2_then_mnexto():
    """hp >= 7 + hostile: the rn2(2) die IS spent; 0 -> mnexto (next
    to the hero, adjacent)."""
    t = _tengu(pos=(8, 4), hp=13)
    w = _world((t,))
    # gate 0 (win), rn2(2) = 1 -> mnexto; enexto around (2, 2):
    # ring 1's candidates (the tengu's own square (8,4) is far outside
    # ring 1), rn2(len) = 0 picks the FIRST (the scan order: (1,1))
    rng = SeqRng(0, 1, 0)
    mmoved, events = mmove(w, t, rng)
    assert mmoved == MMOVE_MOVED
    # mnexto landed adjacent to the hero
    hx, hy = w.hero.pos
    assert max(abs(t.pos[0] - hx), abs(t.pos[1] - hy)) == 1
    assert rng._values == []


def test_weak_tengu_spends_no_rn2_die():
    """hp < 7 short-circuits C 1845: the rn2(2) die is NOT spent (the
    rloc phase's draw count pins it -- three draws, not four)."""
    t = _tengu(hp=5)
    w = _world((t,))
    rng = SeqRng(0, 0, 0)  # gate + rloc x/y -- NO rn2(2) die
    mmoved, events = mmove(w, t, rng)
    assert mmoved == MMOVE_MOVED
    assert t.pos == (1, 0)
    assert rng._values == []


def test_peaceful_tengu_spends_no_rn2_die():
    """mpeaceful short-circuits too (hp stays 13, but the die is
    unspent)."""
    t = _tengu(mpeaceful=True)
    w = _world((t,))
    rng = SeqRng(0, 0, 0)  # gate + rloc x/y -- NO rn2(2) die
    mmoved, events = mmove(w, t, rng)
    assert mmoved == MMOVE_MOVED
    assert t.pos == (1, 0)
    assert rng._values == []


# ------------------------------------------------------------
# core.teleport.rloc (teleport.c 1799-1895)
# ------------------------------------------------------------


def test_rloc_moves_to_first_good_square():
    t = _tengu()
    w = _world((t,))
    # x = rn2(11)+1 = 0+1, y = rn2(8) = 0 -> (1, 0)
    rng = SeqRng(0, 0)
    events = rloc(w, t, rng)
    assert t.pos == (1, 0)
    assert rng._values == []
    # no message: the bare world's vision is unrecalculated (can_see
    # False on every square) -- C's canspotmon gate
    assert _msgs(events) == []


def test_rloc_skips_bad_squares():
    """A wall square fails rloc_pos_ok (goodpos) and the phase draws
    again; the second attempt lands."""
    t = _tengu()
    w = _world((t,), hero=make_hero(pos=(6, 4)))
    # map with a wall at (1, 0) and (2, 1)
    w.map = make_map(width=12, height=8, walls=[(1, 0), (2, 1)])
    # attempt 1: x = 0+1 = 1, y = 0 -> (1, 0) wall, refused;
    # attempt 2: x = 1+1 = 2, y = 0 -> (2, 0) floor, good.
    rng = SeqRng(0, 0, 1, 0)
    rloc(w, t, rng)
    assert t.pos == (2, 0)
    assert rng._values == []


def test_rloc_never_lands_on_the_hero():
    """goodpos refuses the hero's square (no GP_ALLOW_U)."""
    t = _tengu()
    w = _world((t,), hero=make_hero(pos=(3, 2)))
    # attempt 1: x = 2+1 = 3, y = 2 -> the hero's square, refused;
    # attempt 2: x = 0+1 = 1, y = 0 -> (1, 0) good
    rng = SeqRng(2, 2, 0, 0)
    rloc(w, t, rng)
    assert t.pos == (1, 0)
    assert rng._values == []


def test_rloc_own_square_is_the_easy_noop():
    """C's shape kept: rloc_pos_ok ACCEPTS the monster's own square
    (goodpos answers there) and rloc_to's 1658 same-square test makes
    the move a silent no-op -- the port draws and stays."""
    t = _tengu(pos=(1, 0))
    w = _world((t,), hero=make_hero(pos=(0, 0)))
    w.map = make_map(width=2, height=2)
    t.lev = 1
    # width 2 -> rnd(COLNO-1) is rn2(1) = 0 always -> x = 1; y = 0
    events = rloc(w, t, SeqRng(0, 0))
    assert t.pos == (1, 0)
    assert events == []


def test_rloc_to_same_square_is_silent():
    """C 1658-1659: "that was easy" -- no move, no message."""
    t = _tengu()
    w = _world((t,))
    events = rloc_to(w, t, t.pos)
    assert events == []
    assert t.pos == (8, 4)


# ------------------------------------------------------------
# core.teleport.rloc_pos_ok (teleport.c 1575-1633)
# ------------------------------------------------------------


def test_rloc_pos_ok_rejects_wall_and_hero():
    t = _tengu()
    w = _world((t,), hero=make_hero(pos=(3, 2)))
    w.map = make_map(width=12, height=8, walls=[(5, 5)])
    rng = SeqRng()
    assert rloc_pos_ok(w, rng, t, (5, 5)) is False  # wall
    assert rloc_pos_ok(w, rng, t, (3, 2)) is False  # the hero
    assert rloc_pos_ok(w, rng, t, (4, 3)) is True  # plain floor


# ------------------------------------------------------------
# core.teleport.mnexto (mon.c 3963-3991)
# ------------------------------------------------------------


def test_mnexto_lands_adjacent_to_hero():
    t = _tengu()
    w = _world((t,))
    # enexto ring 1 around (2, 2): 8 candidates, rn2(8) = 0 picks the
    # first (the scan order: x outer / y inner -- (1, 1))
    rng = SeqRng(0)
    mnexto(w, t, rng)
    assert max(abs(t.pos[0] - 2), abs(t.pos[1] - 2)) == 1
    assert rng._values == []


def test_mnexto_message_appears_when_seen():
    """The appear line fires when the hero can see the destination
    (C's canspotmon).  A vision-less world answers can_see False --
    the port model (the standing vision lesson)."""
    from core.vision import vision_recalc

    t = _tengu(pos=(8, 4))
    w = _world((t,), hero=make_hero(pos=(6, 4)))
    vision_recalc(w)
    rng = SeqRng(0)
    events = mnexto(w, t, rng)
    msgs = _msgs(events)
    assert msgs and "appears" in msgs[0]
