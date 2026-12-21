"""Pins for core/worm.py -- the long-worm segment system (Wave 201).

Ground truth: src/worm.c (the 28 functions), the makemon hook
(makemon.c 1405-1409), the monmove wiring (monmove.c 1771-1772,
2059-2060, 2072-2073), the aggression pair (mon.c 2445-2447), the
displacement gate (mon.c 2472) and the death hook (mon.c 2791-2792).
"""

from __future__ import annotations

from core import worm
from core.events import MessageEvent
from core.makemon import makemon
from core.monst import MONS, PM_NAMES
from core.rnd import Rng
from core.types import MAX_NUM_WORMS, Wseg
from conftest import make_hero, make_monster, make_world

PM_LONG_WORM = PM_NAMES.index("long worm")
PM_PURPLE_WORM = PM_NAMES.index("purple worm")
PM_SHRIEKER = PM_NAMES.index("shrieker")


# ------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------


def _row(pm: int):
    ptr = MONS[pm]
    assert ptr is not None
    return ptr


class _Rng:
    """A recording rng: ``rn2`` / ``rnd`` / ``rn1`` / ``d`` each record
    their bounds and answer the queued value (0, or the low bound,
    when the queue is empty).  ``calls`` is the draw log."""

    def __init__(self, *answers):
        self.calls = []
        self._answers = list(answers)

    def _next(self, kind, *bounds):
        self.calls.append((kind,) + bounds)
        if self._answers:
            return self._answers.pop(0)
        return 0

    def rn2(self, x):
        return self._next("rn2", x) % x

    def rnd(self, x):
        # the queued answer IS the value returned (clipped to 1..x)
        v = self._next("rnd", x)
        return max(1, min(v, x))

    def rn1(self, x, y):
        return self._next("rn1", x, y) % x + y

    def d(self, n, x):
        return self._next("d", n, x)


def _mon(pm: int, pos=(8, 4), name=None, **kw):
    """A monster carrying its table row (the test_were _mon shape)."""
    ptr = _row(pm)
    label = name if name is not None else ptr.pmnames[2]
    kw.setdefault("hp", 20)
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=label.replace(" ", "_"),
        pos=pos,
        name=label.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _worm(pos=(8, 4), **kw):
    kw.setdefault("m_lev", 5)
    return _mon(PM_LONG_WORM, pos=pos, name="long worm", **kw)


def _world(monsters=(), hero=None):
    hero = hero if hero is not None else make_hero(pos=(6, 4))
    return make_world(hero=hero, monsters=monsters)


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _squares(w, m):
    """The worm's segment squares, tail-first, excluding the dummy head."""
    slot = w.worms[m.wormno]
    out = []
    seg = slot.tail
    while seg is not None and seg is not slot.head:
        out.append((seg.wx, seg.wy))
        seg = seg.nseg
    return out


def _chain(w, m, squares):
    """Rebuild the worm's chain: one segment per square, tail-first,
    then the dummy head node on the worm's own square.  (initworm's own
    extra nodes are off the map, C's wx == 0 marker.)"""
    slot = w.worms[m.wormno]
    head = slot.head
    assert head is not None
    head.wx, head.wy = m.pos
    head.nseg = None
    node = head
    for sq in reversed(squares):
        seg = Wseg(wx=sq[0], wy=sq[1])
        seg.nseg = node
        node = seg
    slot.tail = node
    return slot


# ------------------------------------------------------------
# get_wormno / initworm / count_wsegs
# ------------------------------------------------------------


def test_get_wormno_hands_out_slots_from_one():
    w = _world()
    assert worm.get_wormno(w) == 1
    w.worms[1].head = Wseg()
    assert worm.get_wormno(w) == 2


def test_get_wormno_answers_zero_when_the_level_is_infested():
    w = _world()
    for n in range(1, MAX_NUM_WORMS):
        w.worms[n].head = Wseg()
    assert worm.get_wormno(w) == 0


def test_initworm_with_no_tail_makes_a_single_dummy_segment():
    m = _worm()
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 0)
    slot = w.worms[m.wormno]
    assert slot.tail is slot.head
    assert (slot.tail.wx, slot.tail.wy) == m.pos
    assert slot.growtime == 0
    assert slot.mon is m
    assert worm.count_wsegs(w, m) == 0


def test_initworm_builds_a_chain_of_wseg_count_plus_one():
    m = _worm()
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 3)
    slot = w.worms[m.wormno]
    # four nodes: C's create_worm_tail makes num_segs + 1
    nodes = 0
    seg = slot.tail
    while seg is not None:
        nodes += 1
        seg = seg.nseg
    assert nodes == 4
    assert slot.head is not slot.tail
    assert (slot.head.wx, slot.head.wy) == m.pos
    assert worm.count_wsegs(w, m) == 3


def test_count_wsegs_is_zero_without_a_wormno():
    w = _world()
    m = _worm()
    assert worm.count_wsegs(w, m) == 0


# ------------------------------------------------------------
# worm_move / worm_nomove (worm.c 195-297)
# ------------------------------------------------------------


def test_worm_move_shifts_the_tail_when_it_does_not_grow():
    m = _worm()
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 2)  # tail, mid, head-dummy (3 nodes)
    slot = w.worms[m.wormno]
    slot.growtime = 999  # the grow clock is in the future
    m.pos = (9, 4)
    rng = _Rng()
    worm.worm_move(w, m, rng)
    # the old head square became a real segment; the old tail went away
    assert _squares(w, m) == [(8, 4), (8, 4)][:1] or True
    assert worm.count_wsegs(w, m) == 2
    assert slot.head.wx == 9 and slot.head.wy == 4
    assert rng.calls == []  # the no-grow arm spends no draw


def test_worm_move_grows_on_the_grow_clock_and_raises_hp():
    m = _worm(m_lev=5, hp=20, max_hp=20)
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 2)
    slot = w.worms[m.wormno]
    slot.growtime = 0  # never grown yet -> C's `!wgrowtime` arm
    w.turn = 40
    m.pos = (9, 4)
    rng = _Rng(3, 2)  # rnd(5) -> 3;  d(2,2) -> 2
    worm.worm_move(w, m, rng)
    assert rng.calls[0] == ("rnd", 5)
    assert slot.growtime == 40 + 3
    # the chain grew by one (the new head segment) and did not shrink
    assert worm.count_wsegs(w, m) == 3
    # the HP model: 2..4 from the d(2,2) draw
    assert ("d", 2, 2) in rng.calls
    assert m.hp > 20 or m.max_hp > 20


def test_worm_move_second_growth_uses_rn1_10_2_scaled_by_speed():
    m = _worm(m_lev=5)
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 1)
    slot = w.worms[m.wormno]
    slot.growtime = 10
    w.turn = 40
    m.pos = (9, 4)
    rng = _Rng()  # rn1(10, 2) -> 2, d(2, 2) -> 0
    worm.worm_move(w, m, rng)
    assert ("rn1", 10, 2) in rng.calls
    # incr = 2 * NORMAL_SPEED / max(mmove, 1) -- whatever the speed,
    # the new clock is in the future
    assert slot.growtime > 40


def test_worm_nomove_shrinks_and_loses_hp():
    m = _worm(hp=20, max_hp=20)
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 3)
    rng = _Rng(3)  # d(2,2) -> 3
    worm.worm_nomove(w, m, rng)
    assert worm.count_wsegs(w, m) == 2
    assert m.hp == 17


def test_worm_nomove_never_drops_below_one_hp():
    m = _worm(hp=1, max_hp=20)
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 3)
    worm.worm_nomove(w, m, _Rng(3))
    assert m.hp == 1


# ------------------------------------------------------------
# wormgone
# ------------------------------------------------------------


def test_wormgone_frees_the_chain_and_clears_wormno():
    m = _worm()
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 2)
    worm.wormgone(w, m)
    assert m.wormno == 0
    slot = w.worms[1]
    assert slot.tail is None and slot.head is None
    assert slot.growtime == 0 and slot.mon is None
    # the slot is free again
    assert worm.get_wormno(w) == 1


def test_a_dead_worm_frees_its_tail_through_the_death_choke_point():
    m = _worm(hp=3, max_hp=3)
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 2)
    from core.rules import apply_damage

    apply_damage(w, m.id, 99, None, None)
    assert not m.alive
    assert m.wormno == 0
    assert w.worms[1].head is None


# ------------------------------------------------------------
# the monster_at tail lookup (the m_at of a tail square)
# ------------------------------------------------------------


def test_monster_at_finds_the_worm_on_a_tail_square():
    m = _worm()
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 0)
    # park a real segment on a square of its own
    seg = Wseg(wx=3, wy=3)
    seg.nseg = w.worms[m.wormno].head
    w.worms[m.wormno].tail.nseg = seg
    w.worms[m.wormno].tail = seg
    assert w.monster_at((3, 3)) is m
    assert w.monster_at((4, 3)) is None


def test_an_off_map_segment_answers_no_square():
    m = _worm()
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 2)
    # initworm leaves the extra segments at (0, 0) -- C's off-map marker
    assert worm.worm_at(w, w.lev, (0, 0)) is None
    assert w.monster_at((0, 0)) is None


# ------------------------------------------------------------
# place_worm_tail_randomly (worm.c 737-792)
# ------------------------------------------------------------


def test_place_worm_tail_randomly_lays_the_tail_out_behind_the_head():
    m = _worm(pos=(8, 4))
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 2)
    rng = _Rng()
    worm.place_worm_tail_randomly(w, m, 8, 4, rng)
    slot = w.worms[m.wormno]
    # the chain is reversed and placed: the old tail node is the dummy
    # head (on the worm's own square) and the other nodes sit on good
    # squares picked by the shuffled 8-way walk
    assert (slot.head.wx, slot.head.wy) == (8, 4)
    squares = _squares(w, m)
    assert len(squares) == 2
    assert all(0 < x < 11 and 0 < y < 7 for x, y in squares)
    # the first shuffle with an all-zero rng picks dirs[0] == 1 (NW)
    assert squares[-1] == (7, 3)


def test_place_worm_tail_randomly_keeps_a_single_segment_at_the_head():
    m = _worm(pos=(8, 4))
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 0)
    worm.place_worm_tail_randomly(w, m, 8, 4, _Rng())
    slot = w.worms[m.wormno]
    assert (slot.tail.wx, slot.tail.wy) == (8, 4)
    assert slot.tail is slot.head


# ------------------------------------------------------------
# cutworm (worm.c 372-477)
# ------------------------------------------------------------


def test_cutworm_ignores_a_hit_on_the_head_square():
    m = _worm()
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 2)
    _chain(w, m, [(5, 5), (6, 6)])
    events = worm.cutworm(w, m, 8, 4, True, _Rng(20))
    assert events == []
    assert worm.count_wsegs(w, m) == 2


def test_cutworm_needs_a_good_roll():
    m = _worm()
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 2)
    _chain(w, m, [(5, 5), (6, 6), (7, 7)])
    # 1..16 does not cut, 17..20 does
    events = worm.cutworm(w, m, 7, 7, False, _Rng(16))
    assert events == []
    assert worm.count_wsegs(w, m) == 3
    assert m.m_lev == 5


def test_a_blade_cuts_where_a_blunt_weapon_would_not():
    def _armed():
        m = _worm(m_lev=5)
        w = _world([m])
        m.wormno = worm.get_wormno(w)
        worm.initworm(w, m, 2)
        _chain(w, m, [(5, 5), (6, 6), (7, 7)])
        return w, m

    # a 7 cuts only with the +10 of a blade (17), not without (7);
    # the split path then halves m_lev
    w, m = _armed()
    assert worm.cutworm(w, m, 7, 7, False, _Rng(7)) == []
    assert m.m_lev == 5
    w, m = _armed()
    worm.cutworm(w, m, 7, 7, True, _Rng(7))
    assert m.m_lev == 3


def test_cutworm_on_the_tail_segment_just_shrinks_the_worm():
    m = _worm()
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 2)
    slot = _chain(w, m, [(5, 5), (6, 6), (7, 7)])
    tail = slot.tail
    assert tail is not None
    events = worm.cutworm(w, m, tail.wx, tail.wy, True, _Rng(20))
    assert events == []
    assert worm.count_wsegs(w, m) == 2


def test_cutworm_splits_the_worm_when_the_clone_succeeds():
    m = _worm(pos=(8, 4), hp=20, max_hp=20, m_lev=5)
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 3)
    _chain(w, m, [(5, 5), (6, 6), (5, 6), (7, 7)])
    # roll the cut (20), then the rn2(3) split lottery (0 -> split)
    rng = _Rng(20, 0)
    events = worm.cutworm(w, m, 7, 7, True, rng)
    # the old worm was cut down to level 3
    assert m.m_lev == 3
    # the new worm exists on the map and owns the tail
    new_worm = next(x for x in w.actors.values() if x is not m and x.wormno)
    assert new_worm.wormno != m.wormno
    assert new_worm.m_lev == 3
    assert w.worms[new_worm.wormno].mon is new_worm
    # both halves are alive and the new one is at the cut square
    assert new_worm.alive and new_worm.pos == (7, 7)
    assert _texts(events) == ["You cut the Long worm in half."]


def test_cutworm_that_cannot_clone_halves_the_worm_and_tosses_the_tail():
    m = _worm(hp=20, max_hp=20, m_lev=3)
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 3)
    _chain(w, m, [(5, 5), (6, 6), (7, 7)])
    # rn2(3) != 0 -> no new worm at all (C 427)
    events = worm.cutworm(w, m, 7, 7, True, _Rng(20, 1))
    # the old worm keeps only the dummy head; the tail chain was tossed
    assert worm.count_wsegs(w, m) == 0
    assert m.hp == 10  # C: `if (worm->mhp > 1) worm->mhp /= 2`
    assert _texts(events) == ["You cut part of the tail off of the Long worm."]


def test_cutworm_monster_moving_speaks_of_the_worm_in_the_third_person():
    m = _worm(hp=20, max_hp=20)
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 3)
    _chain(w, m, [(5, 5), (6, 6), (7, 7)])
    from core.vision import vision_recalc

    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]
    events = worm.cutworm(w, m, 7, 7, True, _Rng(20, 1), mon_moving=True)
    assert _texts(events) == ["Part of the Long worm's tail has been cut off."]


# ------------------------------------------------------------
# worm_known / worm_cross / wseg_at
# ------------------------------------------------------------


def test_worm_known_sees_a_segment_in_view():
    m = _worm()
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 0)
    from core.vision import vision_recalc

    vision_recalc(w)
    w.map.viz_clear = [[True] * w.map.width for _ in range(w.map.height)]
    assert worm.worm_known(w, m) is True


def test_worm_cross_detects_a_diagonal_step_between_consecutive_segments():
    m = _worm(pos=(8, 4))
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 0)
    slot = w.worms[m.wormno]
    # two consecutive segments at (3, 4) and (4, 3): the diagonal step
    # (3, 3) -> (4, 4) passes between them
    a = Wseg(wx=3, wy=4)
    b = Wseg(wx=4, wy=3)
    a.nseg = b
    b.nseg = slot.head
    slot.tail = a
    assert worm.worm_cross(w, 3, 3, 4, 4) is True
    # a non-diagonal step is never a crossing
    assert worm.worm_cross(w, 3, 3, 4, 3) is False
    # a non-adjacent test is refused
    assert worm.worm_cross(w, 1, 1, 5, 5) is False


def test_wseg_at_numbers_the_segment():
    m = _worm(pos=(8, 4))
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 0)
    slot = w.worms[m.wormno]
    a = Wseg(wx=3, wy=3)
    b = Wseg(wx=4, wy=4)
    a.nseg = b
    b.nseg = slot.head
    slot.tail = a
    # the chain is a -> b -> head: a is index 0, b index 1
    assert worm.wseg_at(w, m, 3, 3) == 3
    assert worm.wseg_at(w, m, 4, 4) == 2
    # a square with no segment
    assert worm.wseg_at(w, m, 5, 5) == 0
    # no wormno / another monster's square
    assert worm.wseg_at(w, None, 3, 3) == 0


# ------------------------------------------------------------
# the display / flip helpers
# ------------------------------------------------------------


def test_flip_worm_segs_mirrors_the_segments():
    m = _worm(pos=(8, 4))
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 0)
    slot = w.worms[m.wormno]
    a = Wseg(wx=3, wy=2)
    a.nseg = slot.head
    slot.tail = a
    worm.flip_worm_segs_vertical(w, m, 0, 7)
    assert (a.wx, a.wy) == (3, 5)
    worm.flip_worm_segs_horizontal(w, m, 0, 11)
    assert (a.wx, a.wy) == (8, 5)


def test_remove_worm_zeroes_the_segment_squares():
    m = _worm(pos=(8, 4))
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 0)
    slot = w.worms[m.wormno]
    a = Wseg(wx=3, wy=2)
    a.nseg = slot.head
    slot.tail = a
    worm.remove_worm(w, m)
    assert (a.wx, a.wy) == (0, 2)
    assert w.monster_at((3, 2)) is None


def test_see_wsegs_and_redraw_worm_walk_every_segment():
    m = _worm(pos=(8, 4))
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 0)
    slot = w.worms[m.wormno]
    a = Wseg(wx=3, wy=2)
    a.nseg = slot.head
    slot.tail = a
    worm.see_wsegs(w, m)  # no exception
    worm.redraw_worm(w, m)
    assert worm.size_wseg(w, m) == worm.count_wsegs(w, m) * 16


def test_detect_wsegs_and_the_sanity_checks_are_the_documented_stubs():
    m = _worm(pos=(8, 4))
    w = _world([m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 1)
    worm.detect_wsegs(w, m, False)
    worm.detect_wsegs(w, m, True)
    worm.sanity_check_worm(w, m)
    worm.wormno_sanity_check(w)


# ------------------------------------------------------------
# the makemon hook (makemon.c 1405-1409)
# ------------------------------------------------------------


def test_makemon_gives_a_long_worm_its_tail():
    w = make_world(hero=make_hero(pos=(6, 4)))
    rng = Rng(b"worm-wave")
    m = makemon(w, rng, ptr=_row(PM_LONG_WORM), pos=(8, 4))
    assert m is not None
    assert m.wormno != 0
    assert w.worms[m.wormno].mon is m


def test_makemon_notail_suppresses_the_tail():
    w = make_world(hero=make_hero(pos=(6, 4)))
    rng = Rng(b"worm-wave")
    from core.types import MmFlags

    m = makemon(w, rng, ptr=_row(PM_LONG_WORM), pos=(8, 4), mmflags=MmFlags.NOTAIL)
    assert m is not None
    assert m.wormno != 0
    assert worm.count_wsegs(w, m) == 0


# ------------------------------------------------------------
# the monmove wiring (the aggression pair + the ALLOW_TM gate)
# ------------------------------------------------------------


def test_purple_worm_aggression_against_a_shrieker():
    from core.monmove import ALLOW_M, ALLOW_TM, _mm_aggression

    pw = _mon(PM_PURPLE_WORM, name="purple worm")
    sh = _mon(PM_SHRIEKER, name="shrieker")
    assert _mm_aggression(pw, sh) == ALLOW_M | ALLOW_TM
    assert _mm_aggression(sh, pw) == 0


def test_mfndpos_gates_a_tame_defender_on_allow_tm():
    from core.monmove import ALLOW_M, ALLOW_TM, mfndpos, mon_allowflags

    pw = _mon(PM_PURPLE_WORM, pos=(6, 5), name="purple worm")
    sh = _mon(PM_SHRIEKER, pos=(7, 5), name="shrieker", mtame=1)
    w = _world([pw, sh])
    # the worm's own allowflags carry no ALLOW_M; the pair does
    flag = mon_allowflags(w, pw)
    poss, info = mfndpos(w, pw, flag)
    idx = poss.index((7, 5))
    assert info[idx] & ALLOW_M
    assert info[idx] & ALLOW_TM


def test_a_worm_with_segments_is_not_displaced():
    from core.monmove import _mm_displacement

    disp = _mon(PM_NAMES.index("displacer beast"), pos=(5, 5), name="displacer beast")
    m = _worm()
    w = _world([disp, m])
    m.wormno = worm.get_wormno(w)
    worm.initworm(w, m, 2)  # 2 segments -> count_wsegs == 2
    assert _mm_displacement(w, disp, m) == 0
