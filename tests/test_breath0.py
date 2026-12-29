"""PLAN-BREATH phase 0 -- the substrate: the breath bookkeeping the
beam engine will stand on (no behaviour change to the demo).

| port symbol                | C ground truth                                |
|----------------------------|-----------------------------------------------|
| `Monster.mspec_used`       | monst.h 127 + monmove.c 311-312 (mon_regen)  |
| `Monster.seen_resistance`  | monst.h 126 + monst.h 96-98 (the macros)     |
| `mondata.resists_<type>`   | mondata.c 128-197 (Resists_Elem's bit test)  |
| `mondata.resists_magm`     | mondata.c 213-244 (NOT a bit test)           |
| `mondata.m_seenres` etc.   | monst.h 96-98                                |
| `mondata.monstseesu`       | mondata.c 1556-1568                          |
| `mondata.monstunseesu`     | mondata.c 1570-1582                          |
| `rules.resists` mdata arm  | Resists_Elem, monster side (decision 9)      |
| `doors.destroy_door`       | zap.c 5426-5501 (the closed-door table)      |
| `traps.t_at`               | trap.c 6505-6515                             |
| `traps.delfloortrap`       | trap.c 6671-6693                             |
| `traps.burn_web`           | zap.c 5177-5186 (the burning-web arm)        |

The interrupted-meal exit test ("You stop eating.") already exists
(`tests/test_occupation.py::test_ration_interrupted_by_nearby_monster`,
the plan's own §2.7) and is NOT re-added here.
"""

from conftest import SeqRng, make_monster, make_trap, make_world
from core import mondata
from core.commands import WaitCommand
from core.doors import destroy_door
from core.events import MessageEvent
from core.monst import MONS, PM_FIRE_ELEMENTAL, PM_GOBLIN, PM_GRAY_DRAGON
from core.rules import resists
from core.step import step
from core.traps import burn_web, delfloortrap, t_at
from core.types import DamageType, DoorMask, Tile, TerrainType, TrapType
from core.vision import vision_recalc


def texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# the resists queries (C: Resists_Elem's monster bit test)
# ------------------------------------------------------------


def test_fire_elemental_resists_fire_because_it_is_one():
    """The plan's exit test: a fire elemental (monsters.h: `MR_FIRE |
    MR_POISON | MR_STONE`) resists fire through rules.resists -- the
    REAL resistance, not the four-boolean fiction -- and the demo's
    goblin (monsters.h 731: `0, 0`) resists nothing."""
    fe = make_monster(
        "fire elemental",
        pos=(8, 4),
        hp=45,
        max_hp=45,
        ac=30,
        damage=6,
        mdata=MONS[PM_FIRE_ELEMENTAL],
    )
    assert mondata.resists_fire(fe)
    assert not mondata.resists_cold(fe)
    # the typed query agrees through the choke point
    assert resists(fe, DamageType.FIRE)
    # and the goblin resists nothing (its row's resists is 0)
    goblin = make_monster("goblin", pos=(9, 4), mdata=MONS[PM_GOBLIN])
    assert not resists(goblin, DamageType.FIRE)
    assert not resists(goblin, DamageType.COLD)
    assert not resists(goblin, DamageType.MAGIC_MISSILE)


def test_resists_magm_is_the_attack_test_not_a_bit():
    """C: resists_magm (mondata.c 213-244) is NOT an MR bit: it is
    `dmgtype(ptr, AD_MAGM) || baby gray dragon || dmgtype(ptr,
    AD_RBRE)`.  The gray dragon breathes fragments (AT_BREA, AD_MAGM)
    so it is magic-resistant with mresists == 0; a goblin is not."""
    gray_mon = make_monster(
        "gray dragon",
        pos=(9, 4),
        hp=25,
        max_hp=25,
        ac=5,
        damage=2,
        mdata=MONS[PM_GRAY_DRAGON],
    )
    assert gray_mon.mdata.mresists == 0
    assert mondata.resists_magm(gray_mon)
    goblin = make_monster("goblin", pos=(9, 4), mdata=MONS[PM_GOBLIN])
    assert not mondata.resists_magm(goblin)


# ------------------------------------------------------------
# mspec_used: the cooldown ticks for a monster that does not act
# ------------------------------------------------------------


def test_mspec_used_counts_down_for_a_monster_that_does_not_act():
    """C: mon_regen decrements mspec_used once per turn for EVERY
    monster on the level (monmove.c 311-312, via mcalcdistress) -- a
    sleeping monster's cooldown still runs down (PLAN-BREATH.md
    decision 12).  A sleeping goblin three turns old with mspec_used
    5 must reach 2 after three waits."""
    mon = make_monster("goblin", pos=(9, 4), sleeping=10)
    mon.mspec_used = 5
    w = make_world(monsters=(mon,))
    # the sleeping monster never acts; the empty SeqRng is the tripwire
    # for EVERYTHING except the end-of-turn movement ration (Wave 63,
    # allmain.c 235 -- C refills even a sleeping monster): the goblin
    # row's speed 6 rounds on one rn2(12) draw per turn
    for _ in range(3):
        step(w, WaitCommand(), SeqRng(0))
    assert mon.mspec_used == 2


def test_mspec_used_stops_at_zero():
    """C's `if (mon->mspec_used) mon->mspec_used--;` never goes
    negative."""
    mon = make_monster("goblin", pos=(9, 4), sleeping=10)
    mon.mspec_used = 1
    w = make_world(monsters=(mon,))
    # the trailing 0s: the end-of-turn movement ration (Wave 63)
    step(w, WaitCommand(), SeqRng(0))
    step(w, WaitCommand(), SeqRng(0))
    assert mon.mspec_used == 0


# ------------------------------------------------------------
# the seen-resistance writers
# ------------------------------------------------------------


def test_monstseesu_marks_seeing_monsters_and_unseesu_clears_them():
    """C: monstseesu (mondata.c 1556-1568) -- every live, non-hero
    monster that can see the hero learns the mask; monstunseesu (the
    mirror) forgets it.  C's u.uswallow early-out is a named skip (no
    swallowing in the port)."""
    mon = make_monster("goblin", pos=(8, 4), sleeping=10)
    w = make_world(monsters=(mon,))
    vision_recalc(w)  # the could-see matrix m_can_see_u reads
    mondata.monstseesu(w, mondata.M_SEEN_FIRE)
    assert mondata.m_seenres(mon, mondata.M_SEEN_FIRE)
    assert not mondata.m_seenres(mon, mondata.M_SEEN_COLD)
    mondata.monstunseesu(w, mondata.M_SEEN_FIRE)
    assert not mondata.m_seenres(mon, mondata.M_SEEN_FIRE)
    # M_SEEN_NOTHING is C's early-out: nothing is written, nothing
    # crashes, and a pre-set mask survives untouched
    mondata.monstseesu(w, mondata.M_SEEN_NOTHING)
    assert not mondata.m_seenres(mon, mondata.M_SEEN_FIRE)


# ------------------------------------------------------------
# the door / trap mutators the terrain wave needs
# ------------------------------------------------------------


def _door_world(mask=DoorMask.CLOSED, pos=(6, 4)):
    w = make_world()
    w.map.tiles[pos[1]][pos[0]] = Tile(typ=TerrainType.DOOR, door_mask=mask)
    return w, pos


def test_destroy_door_table_and_absorb():
    """C: zap.c 5426-5501 -- fire / cold / disintegration-breath take
    the door to D_NODOOR, lightning to D_BROKEN, everything else the
    door "absorbs the blast" and keeps standing."""
    w, pos = _door_world()
    ev = destroy_door(w, pos, DamageType.FIRE)
    assert texts(ev) == ["The door is consumed in flames!"]
    assert w.map.tile_at(pos).door_mask == DoorMask(0)

    w, pos = _door_world()
    assert texts(destroy_door(w, pos, DamageType.LIGHTNING)) == ["The door splinters!"]
    assert w.map.tile_at(pos).door_mask & DoorMask.BROKEN

    w, pos = _door_world()
    assert texts(destroy_door(w, pos, DamageType.MELEE)) == [
        "The door absorbs the blast!"
    ]
    assert w.map.tile_at(pos).door_mask & DoorMask.CLOSED  # survives


def test_burn_web_removes_the_trap():
    """C: zap.c 5177-5186 -- a web caught by fire bursts into flames
    and delfloortrap takes it away (trap.c 6671-6693)."""
    trap = make_trap(TrapType.WEB, pos=(6, 4))
    w = make_world(traps=(trap,))
    assert t_at(w, (6, 4)) is trap
    assert texts(burn_web(w, (6, 4))) == ["A web bursts into flames!"]
    assert t_at(w, (6, 4)) is None
    # a non-web is left alone
    trap2 = make_trap(TrapType.PIT, pos=(7, 4), id="trap_1")
    w2 = make_world(traps=(trap2,))
    assert texts(burn_web(w2, (7, 4))) == []
    assert t_at(w2, (7, 4)) is trap2
    assert delfloortrap(w2, None) is False
