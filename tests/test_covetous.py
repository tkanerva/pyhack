"""Tests for the covetous attack arm (Wave 74): core.monmove.mmove's
covetous special treatment (src/monmove.c 1780-1805) + its intruder
head `_covetous_intruder` (1783-1793).

C's arm: a covetous monster (M3_COVETOUS) that finds another monster ON
its remembered goal square within attacking distance (``dist2 <= 2`` --
the 5.0 fix, the old ``< 2`` disallowed the diagonal adjacency) attacks
that monster through mattackm instead of walking; the aggressor's death
reports MMOVE_DIED, otherwise mmoved = MMOVE_MOVED through postmov.
The port shape: C's ``mtmp->mgoal`` is the per-monster goal memory (the
gold a leprechaun covets -- NEVER the hero's square); the port carries
the field (`Monster.mgoal`, no writer yet) and the head reads it, the
hero's actual square standing in while it is None (the standing mux/muy
stand-in).  C's ``gb.bhitpos`` / ``gn.notonhead`` writes are dead (the
long-worm tail case).  The only covetous row the port's tables carry is
the Wizard of Yendor (monst_data.py 9427-9469, M3_COVETOUS at 9466);
the fixtures build it from its table row.

The draw budgets pinned here (mattackm's contract -- the die is spent
per slot, the passive rides a HIT at distmin <= 1):
  - the dieroll ``rnd(20 + i)`` of the slot that fires (the wizard's
    slot 0 is AT_CLAW / AD_SAMU 2d12);
  - the damage ``d(2, 12)`` of the hit;
  - the floating eye's freeze passive: ``d(3, 70)`` THEN the ``rn2(3)``
    gate (C's passivemm rolls the dice FIRST -- the port keeps C's
    order, the test_mhitm freeze-death pattern);
  - the postmov pickup tail's mpickstuff gates are draw-free on a
    non-shop square (C 1893's rn2(10) belongs to the SEARCH gate, which
    the attack arm skips); C's postmov mintrap (1509) does NOT run in
    the attack arm (the monster never MOVED -- the walk-onto trigger).
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import monmove
from core.events import MessageEvent
from core.monst import MONS, PM_NAMES
from core.types import Monster


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_monmove _mon shape;
    the id derives from the kind with spaces stripped; `name` / `hp` /
    `max_hp` / `ac` overrides ride through kw -- the vitals go through
    kw.setdefault so an explicit hp is not doubled).  The fixture's
    `lev` defaults to 1 to match the _world below (the conftest default
    is 0 and `monster_at` filters by level -- a lev-0 monster is
    INVISIBLE to every scan)."""
    ptr = _row(kind)
    name = kw.pop("name", kind.capitalize())
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    if "max_hp" not in kw:
        kw["max_hp"] = kw["hp"]
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", f"{kind.replace(' ', '_')}_0")
    kw.setdefault("lev", 1)
    return make_monster(
        kind=kind,
        pos=pos,
        name=name,
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
    )
    w.lev = 1
    return w


def _msgs(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _covetous(pos=(8, 4), **kw) -> Monster:
    """The Wizard of Yendor row -- the port's only M3_COVETOUS row
    (monst_data.py 9427-9469); the fixture passes its own vitals (the
    row's cwt would make the _mon default hp 4).  The kind string is
    the row's own display name (the PM_NAMES entry carries the
    capitals).  The vitals ride kw so an explicit hp / max_hp override
    is not doubled (the _mon helper's setdefault contract)."""
    kw.setdefault("hp", 34)
    kw.setdefault("max_hp", 34)
    return _mon("Wizard of Yendor", pos=pos, **kw)


def _sight(w) -> None:
    """The all-floor fixture's sight: vision_recalc then every square
    marked clear (the test_monmove _fill_sight pattern).  WITHOUT it the
    port's can_see reads all-False: no hit line (the "hits" pin), no
    "picks up" line (the pickup pin) and the freeze passive's message
    arm stays silent."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


# ------------------------------------------------------------
# _covetous_intruder (C: monmove.c 1783-1793)
# ------------------------------------------------------------


def test_covetous_intruder_needs_the_covetous_flag():
    """C 1780: the arm's gate is is_covetous (M3_COVETOUS) -- the
    non-covetous orc beside a monster on the goal square is NOT an
    intruder (the head returns None, the walk follows)."""
    w = _world(monsters=[_mon("orc", pos=(2, 4))], hero=make_hero(pos=(2, 2)))
    orc = w.actors["orc_0"]
    assert monmove._covetous_intruder(w, orc) is None


def test_covetous_intruder_needs_an_intruder_on_the_goal():
    """C 1785: `m_at(tx, ty)` -- an empty goal square has NO intruder.
    The port's monster_at scans the actor map INCLUDING the hero, so
    the is_hero filter keeps the arm dormant when the goal square holds
    only the hero (C's m_at never holds the player; C's mgoal is the
    gold's square, never the hero's -- the hero-on-goal fixture is the
    port's own shape).  A monster ON the goal square IS the intruder."""
    w = _world(monsters=[], hero=make_hero(pos=(2, 2)))
    wiz = _covetous(pos=(3, 3))
    wiz.mgoal = (2, 2)  # the goal square holds ONLY the hero
    w.actors[wiz.id] = wiz
    assert monmove._covetous_intruder(w, wiz) is None
    # the goblin takes the goal square (the hero MOVES away -- the
    # port's monster_at scans the actor map INCLUDING the hero and
    # returns the FIRST match, so a hero sharing the square would SHADOW
    # the goblin; C's m_at never holds the player, so the fixture moves
    # the hero out the way C's gold square never overlaps him)
    hero = w.hero
    hero.pos = (9, 9)
    gob = _mon("goblin", pos=(2, 2))
    w.actors[gob.id] = gob
    assert monmove._covetous_intruder(w, wiz) is gob


def test_covetous_intruder_respects_the_dist2_two_gate():
    """C 1793's `dist2 <= 2` (the 5.0 fix, 1791-1792's comment -- the
    old `< 2` disallowed the diagonal adjacency): the covetous monster
    at (3, 3) is dist2 2 from its goal (2, 4) -- the intruder on the
    goal square fires; four squares out (dist2 5) it does not."""
    w = _world(monsters=[_mon("goblin", pos=(2, 4))], hero=make_hero(pos=(2, 2)))
    wiz = _covetous(pos=(3, 3))  # dist2((3,3),(2,4)) = 1 + 1 = 2 <= 2
    wiz.mgoal = (2, 4)
    w.actors[wiz.id] = wiz
    intruder = monmove._covetous_intruder(w, wiz)
    assert intruder is not None
    assert intruder is w.actors["goblin_0"]
    # the gate: (4, 4) is dist2 5 from the goal -- no intruder
    wiz.pos = (4, 4)
    assert monmove._covetous_intruder(w, wiz) is None


# ------------------------------------------------------------
# the mmove arm (C: monmove.c 1780-1805)
# ------------------------------------------------------------


def test_mmove_covetous_attacks_the_intruder_instead_of_walking():
    """C 1790-1802: the covetous monster at (3, 3) sees the goblin on
    its goal square (2, 4) within dist2 2 -- it attacks through
    mattackm and does NOT walk.  The differential is
    find_mac(goblin) + m_lev = -8 + 34 = 26; the dieroll rnd(20) -> 1
    lands the hit, the d(2, 12) dice are rolled but the ported AD_SAMU
    arm (uhitm.c 4585-4587) ZEROES the damage -- the Wizard of Yendor
    strikes without harm (the gold-steal machinery itself stays a named
    skip).  The postmov tail spends NO draw (no trap, no door, no item
    on the square)."""
    w = _world(monsters=[_mon("goblin", pos=(2, 4), hp=40, max_hp=40)])
    wiz = _covetous(pos=(3, 3))
    wiz.mgoal = (2, 4)  # C's mgoal: the goblin's square IS the goal
    w.actors[wiz.id] = wiz
    _sight(w)
    mmoved, events = monmove.mmove(w, wiz, SeqRng(1, 12, 12))
    assert mmoved == monmove.MMOVE_MOVED
    assert wiz.pos == (3, 3)  # it attacked -- it did not move
    assert w.actors["goblin_0"].hp == 40  # AD_SAMU zeroed the damage
    assert any("hits" in t for t in _msgs(events))


def test_mmove_covetous_aggressor_death_is_mmove_died():
    """C 1798-1799: the covetous attack arm's death exit -- the
    aggressor dies mid-attack (the floating eye's freeze passive:
    d(3, 70) three times = 210 vs the wizard's 8 hp; the test_mhitm
    freeze-death pattern) and MMOVE_DIED is reported.  The draws: the
    wizard's dieroll rnd(20) -> 20 (a HIT -- the differential is the
    eye row's ac -8 + 34 = 26 > 20), its damage d(2, 12) -> 24 (the
    400 hp eye survives), then the eye's passivemm: the dice FIRST
    (C 1327's order) -- d(3, 70) -> 70 each -- and the rn2(3) gate ->
    1 (nonzero: the freeze arm runs; the port's plain-damage
    stand-in)."""
    w = _world(monsters=[_mon("floating eye", pos=(2, 4), hp=400, max_hp=400)])
    wiz = _covetous(pos=(3, 3), hp=8, max_hp=8)
    wiz.mgoal = (2, 4)
    w.actors[wiz.id] = wiz
    _sight(w)
    mmoved, _events = monmove.mmove(w, wiz, SeqRng(20, 12, 12, 70, 70, 70, 1))
    assert mmoved == monmove.MMOVE_DIED
    assert not wiz.alive
    assert w.actors["floating_eye_0"].alive


def test_mmove_covetous_arm_leaves_a_non_covetous_monster_walking():
    """C 1804-1805: the non-covetous orc beside the goal square walks
    its normal walk (the arm falls through -- the gate is
    load-bearing).  The orc at (8, 4) walks toward the hero at (2, 2);
    the search gate's peaceful draw is NOT spent (hostile) and the
    empty SeqRng is the tripwire for the draw-free path."""
    w = _world(monsters=[_mon("orc", pos=(8, 4))], hero=make_hero(pos=(2, 2)))
    orc = w.actors["orc_0"]
    mmoved, _events = monmove.mmove(w, orc, SeqRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert orc.pos != (8, 4)


def test_mmove_covetous_arm_runs_the_postmov_tail():
    """C 1800-1802's postmov shape: the covetous attack goes through
    postmov like every walk arm -- and postmov's FIRST live arm is the
    DOOR arm (C 1519-1621): the wizard's own square (3, 3) carries a
    CLOSED door tile and the tail opens it (the wizard is humanoid --
    not nohands / verysmall -- so mon_allowflags gives OPENDOOR and the
    C 1576-1592 open arm runs; C 1598's rn2(2) is LOCKED-ONLY, so a
    plain CLOSED door is DRAW-FREE).  The fixture re-grounds the pickup
    tail with the door: the first draft planted a dagger, but the
    Wizard of Yendor row carries M3_COVETOUS and NO M2_GREEDY
    (monst_data.py 9458-9466) -- likes_gold / likes_objs are false, so
    searches_for_item wants NOTHING on the floor and the pickup tail
    correctly refuses the dagger (the interest gate is load-bearing).
    The draws: the dieroll rnd(20) -> 20 (a hit, differential 26), the
    damage d(2, 12) -> zeroed by the AD_SAMU arm (the goblin survives
    at 40) -- and NOTHING else (the door arm's open is draw-free; the
    postmov pickup tail is
    draw-free on a non-shop square with no item; the SeqRng is the
    tripwire)."""
    from core.types import DoorMask, TerrainType, Tile

    m = make_map()
    # lit=True: the door is the ring of a lit room (C: mklev.c 249-254
    # lights the room's bounding box grown by one), so it is IN_SIGHT
    # and the cansee-gated "opens a door" line prints (PLAN-LIGHT B2).
    m.tiles[3][3] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED, lit=True)
    w = _world(monsters=[_mon("goblin", pos=(2, 4), hp=40, max_hp=40)])
    w.map = m
    wiz = _covetous(pos=(3, 3))
    wiz.mgoal = (2, 4)
    w.actors[wiz.id] = wiz
    _sight(w)
    mmoved, events = monmove.mmove(w, wiz, SeqRng(20, 12, 12))
    assert mmoved == monmove.MMOVE_MOVED
    assert wiz.pos == (3, 3)  # it attacked -- it did not move
    assert m.tiles[3][3].door_mask & DoorMask.ISOPEN  # the postmov tail
    assert any("opens a door" in t or "door open" in t for t in _msgs(events))
