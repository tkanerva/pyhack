"""Tests for the shk / gd / pri special-move arm (Wave 75): the mmove
dispatch (src/monmove.c 1808-1829) + core.shk.shk_move (shk.c
4901-5015) + core.priest.pri_move / move_special (priest.c 41-139 /
176-216).

C's arm: a shopkeeper or a priest (the gd / vault-guard disjunct is
DEAD -- the port's Monster has no isgd field and there are no vaults)
runs its own move code and C's return translates: -2 -> MMOVE_DIED,
-1 -> mmoved = MMOVE_NOTHING with a BREAK (the keeper followed the
hero outside its shop -- the generic walk takes over), 0 / 1 ->
postmov with MMOVE_NOTHING / MMOVE_MOVED (C's postmov mintrap 1509
runs ONLY for the MOVED case -- the walk-onto trigger).

The shared walk (priest.c move_special) returns C's own vocabulary
(1 moved / 0 didn't / -1 let m_move do it / -2 died) and carries the
mfndpos candidate scan, the IS_ROOM / in-his-shop filter, the
confused `!rn2(++chcnt)` die, the ALLOW_M attack arm (through
m_move_aggress) and the MON_AT / u_at no-move arms.

The draw budgets pinned here:
  - pri_move spends TWO rn1(3, -1) draws per turn (the altar mill,
    priest.c 194-195, BOTH axes) BEFORE any walk draw;
  - move_special's confused arm spends `!rn2(++chcnt)` PER CANDIDATE
    (the pre-increment at draw time -- the mmove selection loop's same
    die);
  - shk_move's udist < 3 attack head spends mattacku's to-hit +
    damage dice (the shopkeeper's two AT_WEAP 4d4 slots);
  - the rest rule (4998-5001) and the -1 deferral (4969-4970) are
    DRAW-FREE; the walk that follows spends no die on the appr == 1
    (approach) path.
"""

from typing import List, Tuple

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import priest, shk
from core.events import MessageEvent
from core.monmove import (
    MMOVE_MOVED,
    MMOVE_NOTHING,
    mmove,
)
from core.monst import MONS, PM_NAMES
from core.types import Eshk, Epri, Monster, Room, RoomType, World


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_covetous _mon shape;
    the lev defaults to 1 -- monster_at filters by level)."""
    ptr = _row(kind)
    name = kw.pop("name", kind.capitalize())
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    if "max_hp" not in kw:
        kw["max_hp"] = kw["hp"]
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", f"{kind.replace(' ', '_')}_0")
    kw.setdefault("lev", 1)
    return make_monster(kind=kind, pos=pos, name=name, mdata=ptr, mnum=ptr.pmidx, **kw)


def _world(monsters: Tuple[Monster, ...] = (), hero=None) -> World:
    w = make_world(
        map=make_map(width=16, height=10),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
    )
    w.lev = 1
    for m in monsters:
        m.lev = 1  # the conftest default is 0; monster_at filters by lev
    return w


def _temple_map(w: World, p: Monster) -> None:
    """Stamp the whole map as ONE temple room so _histemple_at's room
    test passes (the bare conftest map has no rooms; C's temple is a
    real room)."""
    room = Room(lx=0, ly=0, hx=15, hy=9, rtype=RoomType.TEMPLE)
    w.map.rooms.append(room)
    rmno = w.map.room_of(room)
    for x in range(16):
        for y in range(10):
            w.map.tiles[y][x].roomno = rmno
    assert p.epri is not None
    p.epri.shroom = rmno


def _keeper(pos=(8, 4), home=None, **kw) -> Monster:
    """A shopkeeper with its Eshk: home at `home` (default its own
    square -- pass `home=` to place a DISPLACED keeper), the shop door
    one square below its home."""
    mon = _mon("shopkeeper", pos=pos, **kw)
    mon.isshk = True
    eshk = Eshk(parentmid=mon.id)
    eshk.shk = home if home is not None else pos
    eshk.shd = (eshk.shk[0], eshk.shk[1] + 1)
    eshk.shoplevel = 1
    mon.eshk = eshk
    return mon


def _priest(pos=(8, 4), shrpos=(8, 6), **kw) -> Monster:
    """A priest with its Epri: shrine at shrpos, level 1."""
    mon = _mon("aligned cleric", pos=pos, **kw)
    mon.ispriest = True
    epri = Epri()
    epri.shrpos = shrpos
    epri.shrlevel = 1
    mon.epri = epri
    return mon


def _msgs(events) -> List[str]:
    return [e.text for e in events if isinstance(e, MessageEvent)]


class _MillRng:
    """A counting rng for pri_move: rn1 answers a fixed value (the
    mill offset), rn2 answers 0, and `randint` pops from an optional
    `extra` list (the mattacku dice -- the SeqRng shape).  The calls
    are counted so an unexpected die is loud."""

    def __init__(self, mill: int = 0) -> None:
        self.mill = mill
        self.calls = 0
        self.extra: List[int] = []

    def rn1(self, x: int, y: int) -> int:
        assert x == 3 and y == -1
        self.calls += 1
        return self.mill

    def rn2(self, x: int) -> int:
        self.calls += 1
        return 0

    def randint(self, a: int, b: int) -> int:
        self.calls += 1
        return self.extra.pop(0) if self.extra else 0


# ------------------------------------------------------------
# pri_move (C: priest.c 176-216)
# ------------------------------------------------------------


def test_pri_move_defers_when_not_at_its_temple():
    """C 186-187: `!histemple_at(priest, omx, omy)` -> -1 (let m_move
    do it) -- DRAW-FREE (the mill draws come after the gate)."""
    w = _world(monsters=(_priest(pos=(8, 4)),))
    p = w.actors["aligned_cleric_0"]
    p.epri.shroom = 99  # not this map's temple room
    rng = SeqRng()
    z, events = priest.pri_move(w, p, rng)
    assert z == -1
    assert events == []
    assert p.pos == (8, 4)


def test_pri_move_mills_around_the_altar_and_walks_there():
    """C 194-195: the TWO rn1(3, -1) draws (BOTH axes -- the target may
    land off the ring); the peaceful priest walks toward the milled
    square (appr 1, avoid TRUE).  The mill (0, 0) keeps the target the
    altar itself: the priest at (8, 4) steps to (8, 5) (the first
    nearer candidate -- the scan is x outer, y inner, so (9, *) comes
    before (8, 5) but does not BEAT it: the nearer rule keeps the best
    running square)."""
    w = _world(monsters=(_priest(pos=(8, 4), shrpos=(8, 6)),))
    p = w.actors["aligned_cleric_0"]
    _temple_map(w, p)
    rng = _MillRng(0)
    z, events = priest.pri_move(w, p, rng)
    assert rng.calls == 2  # exactly the two mill draws
    assert z == 1
    assert p.pos == (8, 5)  # one square toward the altar (the best
    # nearer square of the scan; (9, 4) ties but does not beat it)
    assert events == []


def test_pri_move_hostile_near_hero_attacks_instead_of_moving():
    """C 199-203: a NON-peaceful priest with the hero adjacent attacks
    through mattacku (the producer->event pattern applied INSIDE the
    arm) and returns 0 -- it does NOT move.  The draws: the mattacku
    to-hit (rnd(20 + i) -> a hit) and the 4d10 damage (the SeqRng
    presets are returned VERBATIM per randint call -- four 8s are
    4x8 = 32 damage)."""
    hero = make_hero(pos=(8, 5), hp=30)
    w = _world(monsters=(_priest(pos=(8, 4), mpeaceful=False),), hero=hero)
    p = w.actors["aligned_cleric_0"]
    # C's order: the !histemple_at deferral (186) runs BEFORE the mill
    # draws (194) and the attack head (199) -- the priest must be at
    # its temple for the head to fire; the stamping makes it so.
    _temple_map(w, p)
    # the draws: the two mill rn1(3, -1) (0, 0), then mattacku's
    # to-hit rnd(20) -> 1 (a hit) and the AT_WEAP 4d10 -- the presets
    # are verbatim per randint call, so four 8s are 4x8 = 32 damage.
    rng = _MillRng(0)
    rng.extra = [1, 8, 8, 8, 8]
    z, events = priest.pri_move(w, p, rng)
    assert z == 0
    assert p.pos == (8, 4)  # it attacked -- it did not move
    assert hero.hp < 30  # the damage landed (process_events applied it)
    assert any("hits" in t or "misses" in t for t in _msgs(events))


def test_pri_move_hostile_near_a_displaced_hero_says_the_image_does_not_fool():
    """C 200-201: a NON-peaceful priest adjacent to a DISPLACED hero
    (core.props.hero_displaced) says "Your displaced image doesn't
    fool <mon_nam>!" BEFORE mattacku runs.  The line is a prefix of
    the attack's events; without displacement there is no such line."""
    from core.objects_defs import Prop
    from core.types import you

    hero = make_hero(pos=(8, 5), hp=30)
    w = _world(monsters=(_priest(pos=(8, 4), mpeaceful=False),), hero=hero)
    p = w.actors["aligned_cleric_0"]
    _temple_map(w, p)
    you(hero).intrinsics.add(Prop.DISPLACED)
    rng = _MillRng(0)
    rng.extra = [1, 8, 8, 8, 8]
    z, events = priest.pri_move(w, p, rng)
    assert z == 0
    assert any("Your displaced image doesn't fool" in t for t in _msgs(events))
    assert any("hits" in t or "misses" in t for t in _msgs(events))


def test_pri_move_hostile_in_temple_chases_the_hero():
    """C 204-210: a hostile priest whose HERO is inside the priest's
    temple (C's strchr(u.urooms, temple)) chases it with avoid = FALSE
    -- the target becomes the hero's square.  The hero stands ON the
    mill target's row: the priest walks toward it but the u_at arm
    (C 120-121) refuses the final move onto the hero's square, so the
    turn ends 0 -- pinned through the hero-adjacent walk instead: the
    priest at (8, 4), the hero at (10, 4) (2 squares away, in the
    temple): the priest steps to (9, 4) (nearer, not the hero's own
    square)."""
    hero = make_hero(pos=(10, 4))
    w = _world(
        monsters=(_priest(pos=(8, 4), shrpos=(8, 6), mpeaceful=False),),
        hero=hero,
    )
    p = w.actors["aligned_cleric_0"]
    _temple_map(w, p)  # the hero's square carries the temple roomno
    # (the C 204 read: strchr(u.urooms, temple))
    rng = _MillRng(0)
    z, events = priest.pri_move(w, p, rng)
    assert rng.calls == 2
    # the mill (0, 0) targets the altar (8, 6); the chase arm REWRITES
    # it to the hero's square (10, 4) -- the priest steps toward it
    assert z == 1
    assert p.pos == (9, 4) or p.pos == (8, 5)  # a nearer square
    assert p.pos != (8, 4)


# ------------------------------------------------------------
# move_special (C: priest.c 41-139)
# ------------------------------------------------------------


def test_move_special_no_move_when_target_is_its_own_square():
    """C 56-57: `omx == ggx && omy == ggy` -> 0, DRAW-FREE."""
    w = _world(monsters=(_priest(pos=(8, 4)),))
    p = w.actors["aligned_cleric_0"]
    z, events = priest.move_special(w, p, SeqRng(), False, 1, False, True, 8, 4)
    assert z == 0
    assert events == []


def test_move_special_confused_wanders_with_the_per_candidate_die():
    """C 58-61 + 85: a confused priest wanders (appr -> 0) and the
    selection spends `!rn2(++chcnt)` PER CANDIDATE -- the first
    candidate's die is rn2(1) == 0, so the FIRST candidate is always
    selected.  The 8 candidates scan x outer / y inner (the mfndpos
    order): the first is (7, 3)."""
    w = _world(monsters=(_priest(pos=(8, 4)),))
    p = w.actors["aligned_cleric_0"]
    p.confused = 3
    # one die per candidate; all zero -> the first candidate (7, 3)
    # wins (every later draw also selects, but the nearer rule does not
    # run on the appr == 0 path -- the LAST all-zero candidate would;
    # presets: 8 candidates, all 0 -> the last one (9, 5) is checked
    # below against the actual scan end)
    # 8 candidates -> 8 draws; all zero: EVERY candidate selects, the
    # LAST one wins -- the scan's x outer / y inner order ends at
    # (9, 5) (the mmove loop's pinned shape; the scan runs (7,3)
    # (7,4) (7,5) (8,3) (8,5) (9,3) (9,4) (9,5))
    z, events = priest.move_special(
        w, p, SeqRng(0, 0, 0, 0, 0, 0, 0, 0), False, 1, False, True, 2, 2
    )
    assert z == 1
    assert p.pos == (9, 5)
    assert events == []


def test_move_special_refuses_to_move_onto_the_hero():
    """C 120-121: the MON_AT / u_at arms -- the selected square holds
    the hero (the port's hero-square stand-in), so the priest does NOT
    move (0).  The priest at (8, 4), the hero at (7, 4): the first
    candidate IS the hero's square; the nearer rule (appr 1) keeps it
    selected (dist2 1 < the own square's 0 init? -- no: the own square
    starts at dist2 to the goal).  The goal (7, 4) IS the hero's
    square, so the first candidate is the nearest and the u_at arm
    refuses it."""
    hero = make_hero(pos=(7, 4))
    w = _world(monsters=(_priest(pos=(8, 4)),), hero=hero)
    p = w.actors["aligned_cleric_0"]
    z, events = priest.move_special(w, p, SeqRng(), False, 1, False, True, 7, 4)
    # the scan: the own square (8, 4) starts at dist2 1 to the goal
    # (7, 4); (7, 3) TIES at 1 (not nearer -- the own square stands);
    # (7, 4) wins at 0 -> the u_at arm refuses -> 0, no move.
    assert z == 0
    assert p.pos == (8, 4)


# ------------------------------------------------------------
# shk_move (C: shk.c 4901-5015)
# ------------------------------------------------------------


def test_shk_move_angry_keeper_near_the_hero_attacks():
    """C 4917-4924: an ANGRY keeper with the hero within 2 squares
    attacks through mattacku and returns 0 (it does not move).  The
    hero is ADJACENT (range2 false) so the shopkeeper's two AT_WEAP
    4d4 slots take the melee hit test: the to-hit rnd(20) -> 1 (a hit)
    per slot, the damage 4d4 -> four verbatim draws per slot."""
    hero = make_hero(pos=(8, 5), hp=30)  # adjacent to the keeper
    w = _world(monsters=(_keeper(pos=(8, 4), mpeaceful=False),), hero=hero)
    k = w.actors["shopkeeper_0"]
    # mattacku: slot 0 -- to-hit rnd(20) -> 1 (a hit), d(4,4) -> 2,2,2,2
    # = 8; slot 1 -- to-hit rnd(21) -> 1 (a hit), d(4,4) -> 2,2,2,2 = 8:
    # 16 damage total, the hero survives at 14.
    rng = _MillRng(0)
    rng.extra = [1, 2, 2, 2, 2, 1, 2, 2, 2, 2]
    z, events = shk.shk_move(w, k, rng)
    assert z == 0
    assert k.pos == (8, 4)  # it attacked -- it did not move
    assert hero.hp == 14
    assert any("hits" in t or "misses" in t for t in _msgs(events))


def test_shk_move_angry_keeper_near_a_displaced_hero_says_the_image_does_not_fool():
    """C 4919-4920: an ANGRY keeper within udist < 3 of a DISPLACED
    hero (core.props.hero_displaced) says "Your displaced image
    doesn't fool <shkname>!" BEFORE mattacku runs.  C names the keeper
    with ``shkname(shkp)`` -- the honorific, as every other keeper
    line in core.shk does -- not the bare ``mon_nam``."""
    from core.objects_defs import Prop
    from core.types import you

    hero = make_hero(pos=(8, 5), hp=30)
    w = _world(monsters=(_keeper(pos=(8, 4), mpeaceful=False),), hero=hero)
    k = w.actors["shopkeeper_0"]
    k.eshk.shknam = "Izchak"  # so the honorific has a name to carry
    you(hero).intrinsics.add(Prop.DISPLACED)
    rng = _MillRng(0)
    rng.extra = [1, 2, 2, 2, 2, 1, 2, 2, 2, 2]
    z, events = shk.shk_move(w, k, rng)
    assert z == 0
    assert "Your displaced image doesn't fool Mr. Izchak!" in _msgs(events)
    assert any("hits" in t or "misses" in t for t in _msgs(events))


def test_shk_move_peaceful_keeper_at_rest_stands_still():
    """C 4998-5001: a settled keeper (nothing owed) within GDIST < 3 of
    its own square, with the hero NOT lined up on it, stands still
    (return 0) -- DRAW-FREE (the rest rule runs before the walk)."""
    w = _world(monsters=(_keeper(pos=(8, 4)),), hero=make_hero(pos=(2, 2)))
    k = w.actors["shopkeeper_0"]
    # the keeper is ON its own square (dist2 0 < 3), nothing owed; the
    # hero (2, 2) is not in line with (8, 4)
    z, events = shk.shk_move(w, k, SeqRng())
    assert z == 0
    assert k.pos == (8, 4)
    assert events == []


def test_shk_move_settled_keeper_lined_up_with_the_hero_stands_to_walk():
    """C 5000-5001: the rest rule's `!onlineu(omx, omy)` -- when the
    hero IS in line with the keeper on its own square, the keeper does
    NOT stand (it falls through to move_special, which finds no nearer
    square to its own goal and returns 0 -- the walk is the no-op).
    The hero (8, 2) is in line (same column) with the keeper (8, 4)."""
    w = _world(monsters=(_keeper(pos=(8, 4)),), hero=make_hero(pos=(8, 2)))
    k = w.actors["shopkeeper_0"]
    z, events = shk.shk_move(w, k, SeqRng())
    # the goal is the keeper's own square -> move_special's C 56-57
    # head returns 0 (the goal-already-here gate)
    assert z == 0
    assert k.pos == (8, 4)


def test_shk_move_following_keeper_far_from_the_hero_defers():
    """C 4969-4970: a FOLLOWING, UNPAID (billct == 0) keeper more than
    4 squares from the hero returns -1 (leave it to m_move) --
    DRAW-FREE."""
    w = _world(monsters=(_keeper(pos=(2, 2)),), hero=make_hero(pos=(14, 8)))
    k = w.actors["shopkeeper_0"]
    k.eshk.following = True
    k.mpeaceful = False
    # distmin (2,2)-(14,8) = 12 > 4, nothing billed -> the deferral
    z, events = shk.shk_move(w, k, SeqRng())
    assert z == -1
    assert events == []
    assert k.pos == (2, 2)


def test_shk_move_displaced_settled_keeper_walks_home():
    """C 4980-5009: a keeper off its own square (dist2 >= 3) walks home
    through move_special (the way home; appr 1, no draw on the approach
    path).  The keeper at (12, 4), home (8, 4), the hero far away."""
    # the keeper is DISPLACED: its home (eshk.shk) is (8, 4), it stands
    # at (12, 4); the hero is far away
    w = _world(
        monsters=(_keeper(pos=(12, 4), home=(8, 4)),),
        hero=make_hero(pos=(2, 2)),
    )
    k = w.actors["shopkeeper_0"]
    z, events = shk.shk_move(w, k, SeqRng())
    assert z == 1
    assert k.pos == (11, 4)  # one square toward home
    assert events == []


# ------------------------------------------------------------
# the mmove arm (C: monmove.c 1808-1829)
# ------------------------------------------------------------


def test_mmove_shk_arm_translates_the_deferral_to_the_generic_walk():
    """C 1816-1818: the -1 return sets mmoved = MMOVE_NOTHING and
    BREAKS -- the generic walk takes over.  A following keeper far
    from the hero (the -1 shape) ends up walking the generic AI toward
    the hero instead of standing."""
    w = _world(
        monsters=(_keeper(pos=(8, 4), mpeaceful=False),),
        hero=make_hero(pos=(2, 2)),
    )
    k = w.actors["shopkeeper_0"]
    k.eshk.following = True
    # distmin (8,4)-(2,2) = 6 > 4, billct 0 -> the -1 deferral -> the
    # generic walk (the mmove tail) moves it toward the hero.  The
    # tail's draws: the peaceful search gate's rn2(10), then the
    # per-candidate dies (all zero: every candidate selects, the last
    # one wins -- the mmove loop's pinned shape)
    mmoved, events = mmove(w, k, SeqRng(0, 0, 0, 0, 0, 0, 0, 0, 0))
    assert mmoved == MMOVE_MOVED
    assert k.pos != (8, 4)


def test_mmove_priest_arm_returns_mmove_moved():
    """C 1825-1827: the 1 return goes through postmov with
    MMOVE_MOVED -- the priest walks toward its milled altar square and
    the arm reports the move (the port's postmov tail: no trap, no
    door, no pickup on a bare square -- draw-free there)."""
    w = _world(
        monsters=(_priest(pos=(8, 4), shrpos=(8, 6)),),
        hero=make_hero(pos=(2, 2)),
    )
    p = w.actors["aligned_cleric_0"]
    _temple_map(w, p)
    # the two mill draws (0, 0 -> the altar itself), then the walk
    # (SeqRng has no rn1 -- the _MillRng carries it; the postmov tail
    # is draw-free on a bare square)
    mmoved, events = mmove(w, p, _MillRng(0))
    assert mmoved == MMOVE_MOVED
    assert p.pos == (8, 5)
    assert events == []


def test_mmove_the_gd_disjunct_is_dead():
    """The C arm's gd (vault guard) disjunct has NO port state: the
    Monster carries no isgd field and there are no vaults -- a plain
    monster is not dispatched to any special move (the arm gate is
    isshk / ispriest only)."""
    assert not hasattr(
        Monster(id="x", name="x", pos=(0, 0), hp=1, max_hp=1, ac=10), "isgd"
    )
    orc = _mon("orc", pos=(8, 4))
    w = _world(monsters=(orc,))
    mmoved, _events = mmove(w, orc, SeqRng(0, 0, 0, 0, 0, 0, 0, 0))
    assert mmoved == MMOVE_MOVED  # the generic walk ran
    assert not orc.isshk and not orc.ispriest


def test_mmove_arm_gate_mutation_shape():
    """The arm gate is `mon.isshk or mon.ispriest` -- a peaceful
    keeper at rest returns MMOVE_NOTHING through the arm (C 1823-1827:
    postmov with MMOVE_NOTHING runs NOTHING), while a plain monster
    walks.  The pin: the keeper's turn is draw-free (the rest rule),
    the orc's is not."""
    w = _world(
        monsters=(_keeper(pos=(8, 4)),),
        hero=make_hero(pos=(2, 2)),
    )
    k = w.actors["shopkeeper_0"]
    mmoved, events = mmove(w, k, SeqRng())  # empty: any draw would raise
    assert mmoved == MMOVE_NOTHING
    assert k.pos == (8, 4)
    assert events == []
