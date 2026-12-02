"""Tests for the placement layer (core.place): goodpos / enexto.

C provenance: src/teleport.c.  The interesting properties are the ones
the level generator depends on: a monster never lands on a wall it
cannot walk through, on the hero, on another monster, or in water it
cannot survive -- and the "nearest legal square" search always
terminates, even on a level with no legal square at all.

The C routines behind every test below:

- ``goodpos()`` teleport.c 85-185.  The gate list, in order: isok()
  98-99 -> the hero's square 107-112 -> ``MON_AT && GP_AVOID_MONPOS``
  114-115 -> the per-monster block 117-171 (``m_at``/long worm 118-131,
  pool 134-147, eel 148-149, lava 150-162, passwall 163-164, amorphous
  165-166, scary 167-170) -> accessible() 172-176 -> boulder 177-179 ->
  exclusion zone 181-182 -> TRUE 184.
- ``enexto()`` 195-203 and ``enexto_gpflags()`` 205-214.  Both do TWO
  ``enexto_core`` passes, the first with GP_CHECKSCARY, the second
  without, joined by ``||`` (the second only runs if the first found
  nothing).
- ``enexto_core()`` 218-276.  This tree ``#define NEW_ENEXTO`` at
  teleport.c 7, so the ``collect_coords``-based version is the live one;
  the 3.6-style expanding-ring scan at 280-376 is the dead ``#else``
  branch.
- ``onscary()`` src/monmove.c 241-303, plus its two helpers
  ``closed_door()`` 2183-2187 and ``accessible()`` 2189-2196.

Port note: C's ``isok()`` (src/cmd.c 4334-4338) is ``x >= 1 && x <=
COLNO-1 && y >= 0 && y <= ROWNO-1`` -- column 0 is a reserved border in
C, while a pyhack Map is a plain grid whose generator paints its own
STONE ring, so (0, y) is an ordinary square here.  No assertion below
depends on that difference (the out-of-range probe is a negative x).
"""

import pytest

from core import place
from core.mklev import blank_map
from core.monst import (
    MONS,
    PM_BAT,
    PM_BLUE_JELLY,
    PM_FLOATING_EYE,
    PM_GIANT_SPIDER,
    PM_GOBLIN,
)
from core.rnd import Rng
from core.types import (
    NO_MM_FLAGS,
    DoorMask,
    GP_ALLOW_U,
    GP_ALLOW_XY,
    GP_AVOID_MONPOS,
    GP_CHECKSCARY,
    MM_IGNORELAVA,
    MM_IGNOREWATER,
    TerrainType,
    Tile,
)
from conftest import make_map, make_monster, make_world


def _rng(seed: int = 1) -> Rng:
    return Rng(b"place-test:%d" % seed)


def _world(width: int = 12, height: int = 8):
    """A bare all-floor level with the hero in the middle."""
    w = make_world(map=make_map(width=width, height=height))
    w.hero.pos = (6, 4)
    return w


# ------------------------------------------------------------
# goodpos
# ------------------------------------------------------------


def test_a_floor_square_is_good():
    """The plain case: an empty ROOM square is accessible(), carries no
    boulder and lies in no exclusion zone, so goodpos() runs off the end
    of its gate list and answers TRUE (teleport.c 184).

    ``mdat=None`` is C's ``mtmp == NULL`` -- the "is (x, y) good for an
    *object*?" form (teleport.c 79-80) -- so the whole ``if (mtmp)``
    block 117-171 is skipped."""
    w = _world()
    assert place.goodpos(w, _rng(), w.map, 1, (3, 3))


def test_stone_is_not_a_good_position():
    """STONE is not ``ACCESSIBLE()`` (rm.h 125: ``typ >= DOOR``), so an
    object is rejected by teleport.c 172-176.

    The exception is a wall-walker: 163-164 returns TRUE for
    ``passes_walls(mdat) && may_passwall(x, y)`` *before* the
    accessible() test, which is how an earth elemental is legitimately
    placed inside a wall.  The second probe is the isok() gate
    (98-99)."""
    w = make_world(map=make_map(walls=((3, 3),)))
    assert not place.goodpos(w, _rng(), w.map, 1, (3, 3))
    assert not place.goodpos(w, _rng(), w.map, 1, (-1, 0))


def test_the_hero_square_is_not_good_unless_allowed():
    """teleport.c 107-112: ``if (!allow_u) { if (u_at(x, y) && mtmp !=
    &gy.youmonst && ...) return FALSE; }``.

    C also exempts a monster being put back where it already is (the
    swallowed ``u.ustuck`` and the ridden ``u.usteed`` cases); pyhack has
    neither mechanic, so the hero's square plus GP_ALLOW_U is the whole
    rule here."""
    w = _world()
    assert not place.goodpos(w, _rng(), w.map, 1, w.hero.pos)
    assert place.goodpos(w, _rng(), w.map, 1, w.hero.pos, None, GP_ALLOW_U)


def test_an_occupied_square_is_not_good():
    """teleport.c 114-115: ``if (MON_AT(x, y) && avoid_monpos) return
    FALSE;`` -- the occupancy test is gated on the GP_AVOID_MONPOS bit
    (makemon() always sets it; a caller relocating an object does not).

    With ``mtmp == NULL`` and the bit off the square stays good, which is
    how an object comes to share a monster's square."""
    w = _world()
    mon = make_monster("goblin", pos=(3, 3))
    w.actors[mon.id] = mon
    assert not place.goodpos(w, _rng(), w.map, 1, (3, 3), None, GP_AVOID_MONPOS)
    # without the flag the square is "good" -- C only checks it when the
    # caller asks (an object may share a monster's square)
    assert place.goodpos(w, _rng(), w.map, 1, (3, 3))


def test_a_monster_on_another_level_does_not_block():
    """``MON_AT(x, y)`` is ``m_at()`` over the CURRENT level's fmon chain
    (teleport.c 114), so a monster parked on another level cannot reject
    the square -- C keeps one monster list per level.  pyhack holds one
    flat actor table and hands the level in explicitly
    (``World.monster_at_lev``), so the test pins that filter: a goblin
    standing on (3, 3) of level 2 must not block level 1."""
    w = _world()
    mon = make_monster("goblin", pos=(3, 3), lev=2)
    w.actors[mon.id] = mon
    assert place.goodpos(w, _rng(), w.map, 1, (3, 3), None, GP_AVOID_MONPOS)


def test_water_refuses_a_land_monster():
    """teleport.c 134-147: for a non-hero monster on a pool square
    goodpos() *returns* ``is_swimmer(mdat) || (!Is_waterlevel && ... &&
    m_in_air(mtmp))``, where ``m_in_air()`` (src/mon.c 2135-2141) is
    flyer || floater || (clinger under a ceiling) -- so a monster on a
    pool square never falls through to the accessible() test below.

    A goblin is neither a swimmer (M1_SWIM, mondata.h 25) nor in the air;
    a bat is M1_FLY (monsters.h 1274)."""
    w = _world()
    w.map.tiles[3][3] = Tile(typ=TerrainType.POOL)
    goblin = MONS[PM_GOBLIN]
    assert not place.goodpos(w, _rng(), w.map, 1, (3, 3), goblin)
    # a swimmer may, and so may a flyer / floater
    assert place.goodpos(w, _rng(), w.map, 1, (3, 3), MONS[PM_BAT])


def test_water_is_ignorable():
    """teleport.c 172-176: ``if (!accessible(x, y))`` returns FALSE
    unless ``(is_pool(x, y) && ignorewater)`` -- so MM_IGNOREWATER makes
    a pool square good even for a land monster (and the earlier pool
    branch 134-147 was skipped because it also tests !ignorewater)."""
    w = _world()
    w.map.tiles[3][3] = Tile(typ=TerrainType.POOL)
    assert place.goodpos(w, _rng(), w.map, 1, (3, 3), MONS[PM_GOBLIN], MM_IGNOREWATER)


def test_a_closed_door_blocks_a_land_monster():
    """C: ``accessible()`` (src/monmove.c 2189-2196) is ``ACCESSIBLE(typ)
    && !closed_door(x, y)``, and ``closed_door()`` (2183-2187) is
    ``IS_DOOR(typ) && (doormask & (D_LOCKED | D_CLOSED))``.

    So a closed or locked door fails goodpos() at teleport.c 172-176 for
    anything that cannot pass it, while an open door (D_ISOPEN) and a
    doorless doorway (D_NODOOR, doormask 0) are ordinary accessible
    squares."""
    w = _world()
    for shut in (DoorMask.CLOSED, DoorMask.LOCKED):
        w.map.tiles[3][3] = Tile(typ=TerrainType.DOOR, door_mask=shut)
        assert not place.goodpos(w, _rng(), w.map, 1, (3, 3), MONS[PM_GOBLIN])
    for open_ in (DoorMask.ISOPEN, DoorMask(0)):
        w.map.tiles[3][3] = Tile(typ=TerrainType.DOOR, door_mask=open_)
        assert place.goodpos(w, _rng(), w.map, 1, (3, 3), MONS[PM_GOBLIN])


def test_an_amorphous_monster_squeezes_under_a_closed_door():
    """teleport.c 165-166: ``if (amorphous(mdat) && closed_door(x, y))
    return TRUE;`` -- it sits *before* the checkscary (167-170) and
    accessible (172-176) tests, so a jelly may be placed in a closed
    doorway.  ``amorphous()`` is M1_AMORPHOUS (mondata.h 30); the blue
    jelly carries that flag (monsters.h 597)."""
    w = _world()
    w.map.tiles[3][3] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED)
    assert place.goodpos(w, _rng(), w.map, 1, (3, 3), MONS[PM_BLUE_JELLY])


def test_enexto_finds_an_adjacent_square():
    """The live NEW_ENEXTO ``enexto_core`` (teleport.c 218-276) collects
    every square within 3 steps of <xx,yy> (245-246) and takes the first
    goodpos() of that list.  ``collect_coords()`` (578-713) emits
    expanding rings, each ring shuffled (697-709), and puts <cx,cy>
    itself in the list only under CC_INCL_CENTER (597) -- enexto_core
    never asks -- so the origin is not a candidate.

    On a level where every square is floor the first candidate is
    therefore in ring 1: distmin (``max(|dx|, |dy|)``) == 1, never the
    origin.  (C's ``if (!mdat) mdat = &mons[u.umonster]`` at 234-238
    means the NULL type passed here is placed with the HERO's species
    rules, not an object's.)"""
    w = _world()
    got = place.enexto(w, _rng(2), w.map, 1, (6, 6))
    assert got is not None
    dx, dy = got[0] - 6, got[1] - 6
    assert max(abs(dx), abs(dy)) == 1


def test_enexto_never_answers_the_occupied_origin_square():
    """``enexto_gpflags`` (teleport.c 205-214) is ``enexto_core(
    GP_CHECKSCARY | entflags) || enexto_core(entflags)`` -- two passes,
    the scary-checking one first.  A goblin's own square is refused in
    both by GP_AVOID_MONPOS (teleport.c 114-115), and the origin is out
    of the candidate list anyway (collect_coords never includes it), so
    the answer is a free neighbour at distmin 1."""
    w = _world()
    mon = make_monster("goblin", pos=(6, 6))
    w.actors[mon.id] = mon
    got = place.enexto_gpflags(
        w, _rng(3), w.map, 1, (6, 6), MONS[PM_GOBLIN], GP_AVOID_MONPOS
    )
    assert got is not None and got != (6, 6)
    dx, dy = got[0] - 6, got[1] - 6
    assert max(abs(dx), abs(dy)) == 1


def test_enexto_gives_up_on_a_level_with_no_good_square():
    """A level of solid stone: the near ring, the whole-map sweep and
    (without GP_ALLOW_XY) the <xx,yy> fallback (teleport.c 245-269) all
    answer FALSE.  C then sets ``*cc`` back to <xx,yy> (266-268) and
    returns FALSE (271-275); the port's answer is None, which the callers
    turn into "no monster" rather than an exception."""
    m = blank_map(10, 6)
    w = make_world(map=m)
    assert place.enexto(w, _rng(4), m, 1, (5, 3), MONS[PM_GOBLIN]) is None


# ------------------------------------------------------------
# the GP_ flags are C's hack.h bit space
# ------------------------------------------------------------


def test_the_flag_values_are_the_c_ones():
    """GP_* and MM_* are ONE 25-bit space in C (hack.h 1162-1192): the
    GP_ bits (0x200000..0x1000000) sit directly above MM_MINVIS
    (0x100000), because makemon() passes its own bits straight through to
    goodpos().  The comment "if more MM_ flag masks are added, skip or
    renumber the GP_ one(s)" (hack.h 1185) is why these values must never
    be renumbered."""
    assert GP_ALLOW_XY == 0x00200000
    assert GP_ALLOW_U == 0x00400000
    assert GP_CHECKSCARY == 0x00800000
    assert GP_AVOID_MONPOS == 0x01000000
    assert MM_IGNOREWATER == 0x00000008
    assert MM_IGNORELAVA == 0x00080000
    assert NO_MM_FLAGS == 0


def test_onscary_is_false_on_an_ordinary_floor_square():
    """``onscary()`` (src/monmove.c 241-303) is a chain of early-outs
    ending in a ``sengr_at("Elbereth", ...)`` query.  A goblin on a plain
    floor square trips none of them: it is not the Wizard, a lawful
    minion, an Angel or a Rider (251-253), not human and not a unique
    (259-261), not a shopkeeper in his shop nor a priest in his temple
    (266-268); the square is no altar (274-276), no scroll of scare
    monster lies on it (280-281), and no Elbereth is engraved there
    (295-302).  So FALSE is the C answer for this square as well as the
    port's.

    (C reads the *monster* -- ``mtmp->iswiz``, ``mtmp->mcansee``,
    ``mtmp->mpeaceful`` -- the port passes the PerMonst row, which is
    all the earlier gates need.)"""
    w = _world()
    assert place.onscary(w, w.map, 1, (3, 3), MONS[PM_GOBLIN]) is False


@pytest.mark.parametrize("pos", [(1, 1), (6, 4), (10, 6)])
def test_enexto_is_deterministic_for_a_seed(pos):
    """The ring shuffle of collect_coords (teleport.c 697-709) draws from
    the caller's rng, so the same seed must give the same answer twice --
    this is what makes a generated level reproducible."""
    w = _world()
    a = place.enexto(w, _rng(9), w.map, 1, pos, MONS[PM_GIANT_SPIDER])
    b = place.enexto(w, _rng(9), w.map, 1, pos, MONS[PM_GIANT_SPIDER])
    assert a == b


def test_floating_eye_avoids_lava():
    """teleport.c 150-154, with C's own comment: "3.6.3: floating eye can
    levitate over lava but it avoids that due the effect of the heat
    causing it to dry out".

    It is a special case *before* the general ``m_in_air(mtmp) ||
    likes_lava(mdat)`` answer (161), so the eye -- M1_FLY|M1_AMPHIBIOUS
    (monsters.h 338) and an S_EYE floater besides (mondata.h 20) -- is
    still refused.  LAVAPOOL is IS_LAVA but not IS_POOL (rm.h 129-130),
    which is why this is a separate branch from the water test."""
    w = _world()
    w.map.tiles[3][3] = Tile(typ=TerrainType.LAVAPOOL)
    assert not place.goodpos(w, _rng(), w.map, 1, (3, 3), MONS[PM_FLOATING_EYE])
