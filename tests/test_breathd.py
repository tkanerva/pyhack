"""PLAN-BREATH phase D -- `dobuzz` part 3: terrain and the bounce.

| port symbol       | C ground truth                            |
|-------------------|--------------------------------------------|
| `bounce_dir`      | zap.c 4677-4715                             |
| `make_bounce`     | zap.c 5012-5037 (the 10/20/75 chances)     |
| `zap_over_floor`  | zap.c 5154-5511 (the terrain half)         |
| `TERRAIN_ZAPS`    | zap.c 5176-5388 (the named-empty rows)     |

Geometry: the hero is at (6, 4); the walk tests fire from a MONSTER
square west of the hero eastward (the muse/breath call shape, as in
test_breathc).  The CASTER stands at (2, 4): C's walk steps from the
NEXT square (4845), so (3, 4) / (4, 4) / (5, 4) are empty and the
hero is the fourth step.  The port's loop decrements range at the TOP
(C's `while (range-- > 0)`), spends the bounce's extra --range at
make_bounce (5020), and costs a hit 2 (4965/4977).

Every SeqRng below carries a comment PER DRAW POSITION (the §6 house
rule).  `SeqRng.rn2`/`randint(a, b)` return presets VERBATIM.
"""

from core import Direction, ZapEffect
from core.events import MessageEvent
from core.monst_defs import AD_DISN
from core.rules import run_effects
from core.traps import t_at
from core.types import DoorMask, Tile, TerrainType, TrapType
from core.vision import set_tile
from core.zap import (
    ZT_FIRE,
    ZapSpec,
    bounce_dir,
    bz_m_breath,
    bz_m_wand,
    bz_ofs_ad,
    bz_u_wand,
    dobuzz,
    zap_over_floor,
)
from conftest import SeqRng, make_hero, make_monster, make_world, make_trap


def _caster(w, hp=12, pos=(2, 4)):
    g = make_monster(pos=pos, hp=hp, max_hp=hp)
    w.actors[g.id] = g
    return g


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _cast(w, caster_id, btype, nd, spec, rng, direction=Direction.E):
    """A monster beam fired FROM the monster's own square, DRIVEN with
    run_effects (PLAN-ZAP-PURE: dobuzz is an effect-yielding producer
    now; the driver applies every batch before the walk resumes)."""
    _value, ev = run_effects(
        w,
        dobuzz(
            w,
            btype,
            nd,
            w.actors[caster_id].pos,
            direction,
            spec,
            rng,
            caster_id,
        ),
        rng,
    )
    return ev


def _over_floor(w, pos, btype, rng):
    """One square's terrain pass, DRIVEN (PLAN-ZAP-PURE):
    ``zap_over_floor`` is a producer now; ``run_effects`` returns its
    StopIteration value -- C's rangemod -- with the applied events."""
    rangemod, ev = run_effects(w, zap_over_floor(w, pos, btype, rng), rng)
    return rangemod, ev


# ------------------------------------------------------------
# bounce_dir (C 4677-4715)
# ------------------------------------------------------------


def test_straight_beam_reverses_with_no_draw():
    """C 4682: `!*ddx || !*ddy || (bounceback > 0 && !rn2(bounceback))`
    SHORT-CIRCUITS -- any straight N/S/E/W bolt reverses with NO draw
    (the empty-SeqRng tripwire pins the draw count)."""
    w = make_world(hero=make_hero())
    assert bounce_dir(w, 8, 4, 1, 0, 75, SeqRng()) == (-1, 0)
    assert bounce_dir(w, 6, 1, 0, 1, 10, SeqRng()) == (0, -1)


def test_diagonal_back_roll():
    """C 4682's third arm: a DIAGONAL bolt spends ONE rn2(bounceback);
    preset 0 IS the back-roll -- both axes flip, no further draw (the
    rng is empty after)."""
    w = make_world(hero=make_hero())
    assert bounce_dir(w, 8, 4, 1, 1, 10, SeqRng(0)) == (-1, -1)


def test_diagonal_reflects_off_an_open_room_square():
    """C 4691-4713: on the non-back-roll the perpendicular squares are
    probed.  (sx, lsy) = (8, 5) is ROOM (the default map) -> bounce 1;
    then (lsx, sy) = (7, 4) is ALSO ROOM, so the 4700 tie-break
    `!bounce || rn2(2)` runs: preset 0 -> `!rn2(2)` is true -> bounce 2
    wins -> the X axis reflects: (-1, 1).  Draws: the rn2(10) (9 = no
    back-roll), then the rn2(2) (0)."""
    w = make_world(hero=make_hero())
    assert bounce_dir(w, 8, 4, 1, 1, 10, SeqRng(9, 0)) == (-1, 1)


def test_diagonal_only_the_x_square_open():
    """C 4696-4701: when ONLY the x-axis square is open the tie-break
    is NOT spent (`!bounce` is true at 4700) and bounce 2 reflects the
    x axis -- no second draw (the tripwire).

    C's probes, spelled out for (sx, sy) = (8, 4), (dx, dy) = (1, 1):
    the y-probe square is (sx, lsy) = (8, 3) and the x-probe square is
    (lsx, sy) = (7, 4).  Stoning (8, 3) kills the y-probe; (7, 4) is
    ROOM, so bounce 2 wins with `!bounce` true -- NO rn2(2) draw."""
    w = make_world(hero=make_hero())
    set_tile(w, (8, 3), Tile(typ=TerrainType.STONE))  # (sx, lsy) closed
    # (7, 4) is ROOM (the default map) -> bounce 2, NO tie-break draw
    assert bounce_dir(w, 8, 4, 1, 1, 10, SeqRng(9)) == (-1, 1)


# ------------------------------------------------------------
# zap_over_floor (C 5154-5511)
# ------------------------------------------------------------


def test_fire_burns_a_web():
    """C 5177-5186: a ZT_FIRE beam over a WEB trap -- "A web bursts
    into flames!" and the trap is removed (delfloortrap).  rangemod 0
    (a web does not stop a beam).  A web does not draw."""
    web = make_trap(TrapType.WEB, pos=(4, 4))
    w = make_world(hero=make_hero(), traps=[web])
    rangemod, ev = _over_floor(w, (4, 4), bz_m_wand(ZT_FIRE), SeqRng())
    assert rangemod == 0
    assert any("bursts into flames" in t for t in _texts(ev))
    assert t_at(w, (4, 4)) is None


def test_secret_door_is_revealed_and_then_destroyed_by_the_breath():
    """C 5412-5423: an SDOOR square becomes a REAL closed door (the
    verb ladder reads "The blast" for a monster breath), and the door
    block below then stops the beam (rangemod -1000) -- C's comment at
    5415-5416 says exactly this.  A disintegration breath DESTROYS the
    freshly-revealed door (C 5442-5449: the breath arm fires)."""
    w = make_world(hero=make_hero())
    set_tile(w, (4, 4), Tile(typ=TerrainType.SDOOR))
    rangemod, ev = _over_floor(w, (4, 4), bz_m_breath(bz_ofs_ad(AD_DISN)), SeqRng())
    texts = _texts(ev)
    assert any("reveals a secret door" in t for t in texts)
    assert any("disintegrates" in t for t in texts)
    tile = w.map.tile_at((4, 4))
    assert tile.typ == TerrainType.DOOR
    assert tile.door_mask == DoorMask(0)  # D_NODOOR: destroyed
    assert rangemod == -1000


def test_death_ray_door_absorbs_but_the_breath_destroys():
    """C 5442-5449: the ZT_DEATH door arm fires ONLY for the breath
    (`abs(type) != ZT_BREATH(ZT_DEATH)` -> def_case -> "The door
    absorbs the blast!").  Two beams, one door each; both stop
    (rangemod -1000)."""
    from core.zap import ZT_DEATH

    w = make_world(hero=make_hero())
    set_tile(w, (4, 4), Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED))
    rangemod, ev = _over_floor(w, (4, 4), bz_u_wand(ZT_DEATH), SeqRng())
    assert rangemod == -1000
    assert any("absorbs" in t for t in _texts(ev))
    assert w.map.tile_at((4, 4)).door_mask == DoorMask.CLOSED  # intact
    # the BREATH arm on a second door
    set_tile(w, (6, 4), Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED))
    rangemod2, ev2 = _over_floor(w, (6, 4), bz_m_breath(bz_ofs_ad(AD_DISN)), SeqRng())
    assert rangemod2 == -1000
    assert any("disintegrates" in t for t in _texts(ev2))
    assert w.map.tile_at((6, 4)).door_mask == DoorMask(0)


def test_lightning_splinters_the_door():
    """C 5450-5454: lightning -> D_BROKEN, "The door splinters!"."""
    from core.zap import ZT_LIGHTNING

    w = make_world(hero=make_hero())
    set_tile(w, (4, 4), Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED))
    rangemod, ev = _over_floor(w, (4, 4), bz_u_wand(ZT_LIGHTNING), SeqRng())
    assert rangemod == -1000
    assert any("splinters" in t for t in _texts(ev))
    assert w.map.tile_at((4, 4)).door_mask == DoorMask.BROKEN


# ------------------------------------------------------------
# the walk: the bounce (C 5012-5037)
# ------------------------------------------------------------


def test_bolt_fired_at_a_wall_bounces_back_and_hits_the_caster():
    """The phase-D exit test (the plan's §4 phase-D item 3, first
    bullet): a beam fired at a STONE square REVERSES (a straight bolt,
    no draw -- 4682) and flies back at the CASTER; the walk continues
    through the hit (range -= 2, 4965).  The caster is the monster at
    (2, 4); the wall is at (5, 4); the hero at (6, 4) is never
    re-stepped on the way out (the walk starts at (3, 4) eastward and
    the reversed walk ends AT the caster).

    Draws: range 6 -- (3,4) [6->5], (4,4) [5->4], (5,4) the stone
    [4->3, bounce: --range -> 2, reverse, no draw], (4,4) [2->1],
    (3,4) [1->0], (2,4) the caster [-1 -> the while test fails... no:
    the decrement happens at the TOP, so stepping (2,4) costs the
    iteration that had range 1: (2,4) is stepped, chance 1 (hit),
    six d6 of 2 = 12, then the Wave-223 fire tail: burnarmor's
    ``rn2(5)`` preset 1 (torso tier, TRUE on the gearless caster)
    and the two ``!rn2(3)`` gates preset 1 each.  range -= 2 -> -1,
    loop exits.
    The "bounces!" line is gated on cansee(lsx, lsy) (5020) -- the
    bare test world has no vision matrix, so the line is suppressed
    (the --range is still spent)."""
    w = make_world(hero=make_hero())
    g = _caster(w, hp=20)
    set_tile(w, (5, 4), Tile(typ=TerrainType.STONE))
    spec = ZapSpec(effect=ZapEffect.FIRE, power=6)
    _cast(w, g.id, bz_m_wand(ZT_FIRE), 6, spec, SeqRng(6, 1, 2, 2, 2, 2, 2, 2, 1, 1, 1))
    assert w.actors[g.id].hp == 8  # 20 - 12: the bolt came home


def test_closed_door_stops_the_beam_and_fire_destroys_it():
    """C 5426-5501 via the walk: a closed door stops the beam
    (rangemod -1000 -- the §6 trap: dropping it would let the bolt
    through) and a fire beam consumes it ("The door is consumed in
    flames!").  The door at (4, 4) is BEFORE the hero (6, 4), so the
    hero is never reached.

    Draws: range 4 -- (3,4) [4->3], (4,4) the door [3->2, terrain:
    rangemod -1000 -> -998, the loop exits].  NO zap_hit draws (the
    door block runs BEFORE any victim check, and the walk is done)."""
    w = make_world(hero=make_hero())
    g = _caster(w)
    set_tile(w, (4, 4), Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED))
    spec = ZapSpec(effect=ZapEffect.FIRE, power=6)
    ev = _cast(w, g.id, bz_m_wand(ZT_FIRE), 6, spec, SeqRng(4))
    texts = _texts(ev)
    assert any("consumed in flames" in t for t in texts)
    assert w.map.tile_at((4, 4)).door_mask == DoorMask(0)
    assert w.hero.hp == 25  # the door stopped it


def test_beam_over_a_web_removes_it():
    """The walk's per-square terrain call: a fire beam crossing a web
    square burns it ("A web bursts into flames!") and keeps walking
    (a web is not a stop).  The hero is east and sees the miss.

    Draws: range 4 -- (3,4) [4->3], (4,4) the web [3->2, terrain],
    (5,4) [2->1], (6,4) the hero [1->0: chance 0 (the duck arm),
    rnd(10) 8 (8 < 5 false -> miss)]."""
    web = make_trap(TrapType.WEB, pos=(4, 4))
    w = make_world(hero=make_hero(), traps=[web])
    g = _caster(w)
    spec = ZapSpec(effect=ZapEffect.FIRE, power=6)
    ev = _cast(w, g.id, bz_m_wand(ZT_FIRE), 6, spec, SeqRng(4, 0, 8))
    assert t_at(w, (4, 4)) is None
    texts = _texts(ev)
    assert any("bursts into flames" in t for t in texts)
    assert any("whizzes by you" in t for t in texts)


def test_range_spent_at_the_wall_still_pays_the_bounce():
    """C 5020's --range happens EVEN when the bounce line is
    suppressed (range > 0 fails): the walk simply ends.  The goblin
    east of the wall is NEVER reached and nothing further draws (the
    empty-SeqRng tripwire).  Range 4 -- (3,4) [4->3], (4,4) [3->2],
    (5,4) the stone [2->1, bounce: --range -> 0], the reversed walk
    has 0 -> exits."""
    g = make_monster(pos=(10, 4), hp=8, max_hp=8)
    w = make_world(hero=make_hero(), monsters=[g])
    set_tile(w, (8, 4), Tile(typ=TerrainType.STONE))
    spec = ZapSpec(effect=ZapEffect.FIRE, power=6)
    # Draws: range 5 -- (7,4) [5->4], (8,4) the stone [4->3, bounce:
    # --range -> 2, straight reversal: no draw], (7,4) [2->1],
    # (6,4) the hero [1->0: chance 0 (duck), rnd(10) 8 (miss)] -- the
    # reversed beam comes home at the CASTER, exactly C's shape.
    _cast(w, "player", bz_m_wand(ZT_FIRE), 6, spec, SeqRng(5, 0, 8))
    assert w.actors[g.id].hp == 8  # behind the wall, untouched
    assert w.hero.hp == 25  # the reversed beam MISSED (the preset)


def test_mines_wall_diagonal_bolt():
    """C 5017-5019: bchance is 20 for a mines wall -- and a DIAGONAL
    bolt actually spends the back-roll (a straight bolt short-circuits
    before any draw).  The flag is `world.map.flags.in_mines` (the new
    LevelFlags field).  Preset 19 of rn2(20) is NOT the back-roll ->
    both perpendicular probes are STONE (walled) -> bounce 0 -> full
    reversal; the reversed diagonal then hits the caster (decision 13:
    the beam can hit its own breather).

    Geometry: the caster at (2, 2), the wall STONE at (5, 5), the
    diagonal SE from (2, 2) (Direction.SE is (1, 1)).  Draws: range 7
    -- (3,3) [7->6], (4,4) [6->5], (5,5) the stone [5->4, bounce:
    rn2(20) 19 (no back-roll, probes fail -> reverse both axes),
    --range -> 3], (4,4) [3->2], (3,3) [2->1], (2,2) the caster
    [1->0: chance 1 (hit), six d6 of 2 = 12, range -= 2 -> -1]; the
    reversed-then-re-hit walk ends at range -1.  The IndexError
    tripwire pins the EXACT budget (16 draws: the range, the rn2(20),
    the chance, the six dice)."""
    w = make_world(hero=make_hero())
    g = _caster(w, hp=20, pos=(2, 2))
    w.map.flags.in_mines = True
    set_tile(w, (5, 5), Tile(typ=TerrainType.STONE))
    # wall the two PROBE squares too, so both probes fail (the default
    # map is all-ROOM and the probes would otherwise succeed):
    # (sx, lsy) = (5, 4) and (lsx, sy) = (4, 5)
    set_tile(w, (5, 4), Tile(typ=TerrainType.STONE))
    set_tile(w, (4, 5), Tile(typ=TerrainType.STONE))
    spec = ZapSpec(effect=ZapEffect.FIRE, power=6)
    ev = _cast(
        w,
        g.id,
        bz_m_wand(ZT_FIRE),
        6,
        spec,
        SeqRng(7, 19, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2),
        direction=Direction.SE,  # 16 draws, pinned by the tripwire
    )
    assert w.actors[g.id].hp == 8  # 20 - 12: hit by its own bolt
    # the "bounces!" line needs cansee(lsx, lsy) -- suppressed here
    assert not any("bounces!" in t for t in _texts(ev))
