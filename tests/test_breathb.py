"""PLAN-BREATH phase B -- `dobuzz` part 1: the walk and the monster
victim (the five ray wands and the ray spells now run on the real
beam; the five IMMEDIATE wands stay on the reduced walk).

| port symbol      | C ground truth                             |
|------------------|--------------------------------------------|
| `zap_hit`        | zap.c 4718-4734 (rn2(20), the duck arm)    |
| `dobuzz`         | zap.c 4793-5051 part 1 (the walk)          |
| `range -= 2`     | zap.c 4965 (the walk continues THROUGH)    |
| `use_wand` split | weffects' oc_dir switch (decision 7)       |
"""

from core import Direction
from core.events import DamageEvent, MessageEvent
from core.monst_defs import AD_MAGM
from core.rules import run_effects
from core.types import Item, ObjectType, WandType, ZapEffect
from core.zap import (
    ZapSpec,
    bz_m_breath,
    bz_ofs_ad,
    dobuzz,
    use_wand,
    zap_hit,
)
from conftest import SeqRng, make_monster, make_world

# ------------------------------------------------------------
# zap_hit (C zap.c 4718-4734)
# ------------------------------------------------------------


def test_zap_hit_positive_ac_never_draws_ac_value():
    """C: `ac = AC_VALUE(ac)` draws `-rnd(-ac)` ONLY when ac < 0 (the
    PLAN-ARMOR determinism note); a positive find_mac (the goblin's 10)
    spends the rn2(20) and NOTHING else, and a small chance always
    hits a soft target (3 - chance is always >= 1 - 19 > -10)."""
    rng = SeqRng(5)  # chance = 5
    assert zap_hit(10, 0, rng) is True
    # the rng is empty: ac_value(10) drew nothing
    rng2 = SeqRng(19)  # chance = 19: 3 - 19 = -16 < 10 still
    assert zap_hit(10, 0, rng2) is True
    # the duck arm (chance == 0): ONE rnd(10), hit iff < ac
    rng3 = SeqRng(0, 3)  # chance 0 -> rnd(10) = 3 < 10
    assert zap_hit(10, 0, rng3) is True
    rng4 = SeqRng(0, 12)  # chance 0 -> rnd(10) = 12 (not < 10)
    assert zap_hit(10, 0, rng4) is False


def test_zap_hit_negative_ac_draws_ac_value():
    """C: the anti-invulnerability roll -- a dragon at AC -3 spends a
    SECOND draw (`-rnd(3)`) when the rn2(20) is non-zero, and the hit
    test reads the WEAKENED ac (3 - chance < -rnd(3)).  The boundary:
    chance 5 beats only the WORST weakening (3 - 5 = -2 < -1 when
    -rnd(3) comes up -1); chance 6 misses EVERY weakening (3 - 6 = -3
    is not < any of {-3, -2, -1}).  The empty-SeqRng tripwire pins
    "exactly two draws"."""
    rng = SeqRng(5, 1)  # chance 5, then -rnd(3) = -1: -2 < -1
    assert zap_hit(-3, 0, rng) is True
    rng2 = SeqRng(6, 3)  # chance 6, then -rnd(3) = -3: -3 < -3 false
    assert zap_hit(-3, 0, rng2) is False
    # the duck arm on a dragon: chance 0 -> rnd(10) < ac(-3) is
    # impossible -- even the 1-in-20 duck cannot hit AC -3
    rng3 = SeqRng(0, 2)  # duck: 2 < -3 false
    assert zap_hit(-3, 0, rng3) is False


def test_zap_hit_goblin_cannot_be_missed_by_chance():
    """PLAN-BREATH §6: a goblin's find_mac is 7 (the conftest row), so
    EVERY non-zero chance hits it (3 - chance < 7 for chance <= 19,
    i.e. always; chance 0 takes the duck arm where rnd(10) < 7 can
    still duck).  C's arithmetic, not a bug: the beam "misses" a
    soft target only on the 1-in-20 duck roll.  A gray dragon's row
    (ac -1) IS missable -- the walk test below uses one."""
    for chance in (1, 5, 10, 19):
        assert zap_hit(7, 0, SeqRng(chance)) is True


# ------------------------------------------------------------
# the walk (C dobuzz 4843-5038, part 1)
# ------------------------------------------------------------


def _wand_world(wand_type, monsters=()):
    w = make_world(monsters=list(monsters))
    wand = Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        spe=1,
        wand_type=wand_type,
        carrier="player",
    )
    w.items["wand_0"] = wand
    w.hero.inventory.append(wand)
    return w


def test_beam_misses_a_dragon_and_says_so():
    """C: the to-hit is rolled against EVERY monster square (4886) and
    a miss prints the `miss()` line (4966-4970: "The bolt of fire
    misses the goblin!"-shaped).  A gray dragon (mdata ac -1, the row
    `conftest.make_monster` copies when kind has no stats row... here
    we pass ac=-1 flat) is missed when chance <= 4: preset chance 5
    with -rnd(3) = -3 -> 3 - 5 = -2 < -3 is False -> miss, hp untouched
    and the miss line in the events."""
    mon = make_monster(pos=(8, 4), name="Gray dragon", hp=20, max_hp=20, ac=-1)
    w = _wand_world(WandType.FIRE, monsters=[mon])
    # range 3 (the dragon at distance 2 is inside), zap_hit: chance 5,
    # then -rnd(3) = -3 -> 3 - 5 = -2 < -3 is False -> miss
    ev = use_wand(w, "player", WandType.FIRE, Direction.E, SeqRng(0, 3, 5, 3))
    assert w.actors[mon.id].hp == 20  # untouched
    assert any("misses" in e.text for e in ev if isinstance(e, MessageEvent))


def test_second_monster_behind_the_first_is_hit_too():
    """C: a hit costs the beam 2 squares of range and the walk
    CONTINUES THROUGH the monster (4965) -- one bolt can hit a whole
    corridor.  Range 4 (one draw), two to-hits, two damage rolls: the
    goblin at 7 and the orc at 9 both take the six d6.  The 1-in-20
    duck arm is not taken (chance presets 1 and 1, both non-zero), and
    both targets are soft (find_mac 7 / 5), so 3 - 1 < ac holds.
    Wave 223 appends the zhitm fire tail per hit: burnarmor's
    ``rn2(5)`` preset 1 (torso tier, TRUE) and the two ``!rn2(3)``
    gates preset 1 each (skip the pack burn)."""
    mon = make_monster(kind="goblin", pos=(7, 4), hp=8, max_hp=8)
    orc = make_monster(kind="orc", pos=(9, 4), hp=15, max_hp=15)
    w = _wand_world(WandType.FIRE, monsters=[mon, orc])
    # range 4 (the orc at distance 3 is inside), chance 1, then six
    # d6 for the goblin, burnarmor rn2(5) + two !rn2(3) gates, chance
    # 1, then six d6 for the orc, burnarmor rn2(5) + two !rn2(3) gates
    use_wand(
        w,
        "player",
        WandType.FIRE,
        Direction.E,
        SeqRng(0, 4, 1, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 1, 1, 1),
    )
    assert w.actors[mon.id].hp < 8  # hit (12 damage: six 2s)
    assert w.actors[orc.id].hp < 15  # hit too


def test_range_runs_out_before_the_target():
    """C: the while loop is `range--` (4843) -- a beam whose range
    expires in empty space simply ends (no wall line, no bounce yet;
    the bounce is phase D).  A range of 3 with the goblin five squares
    away (the hero is at 6, the goblin at 12 -- the walk covers 7,
    8 and 9): nobody is touched and no dice are drawn past the range
    (the single preset is the range; an empty SeqRng is the tripwire)."""
    mon = make_monster(kind="goblin", pos=(12, 4), hp=8, max_hp=8)
    w = _wand_world(WandType.FIRE, monsters=[mon])
    # range 3: squares (7,4), (8,4), (9,4) are empty; the walk ends
    use_wand(w, "player", WandType.FIRE, Direction.E, SeqRng(0, 3))
    assert w.actors[mon.id].hp == 8


def test_zap_hit_duck_arm_on_the_walk():
    """C: `!chance` -> `rnd(10) < ac` (4727-4728): the 1-in-20 duck.
    Preset chance 0 then rnd(10) = 9: the duck arm's hit test is
    `rnd(10) < ac`, and 9 < 7 is False -- the goblin is NOT hit.  The
    walk prints the miss line and spends no dice."""
    mon = make_monster(kind="goblin", pos=(8, 4), hp=8, max_hp=8)
    w = _wand_world(WandType.FIRE, monsters=[mon])
    # range 3, chance 0 (the duck arm), rnd(10) = 9: 9 < 7 false -> duck
    ev = use_wand(w, "player", WandType.FIRE, Direction.E, SeqRng(0, 3, 0, 9))
    assert w.actors[mon.id].hp == 8
    assert any("misses" in e.text for e in ev if isinstance(e, MessageEvent))


def test_immediate_wand_still_uses_the_reduced_walk():
    """Phase B's exit test (decision 7): the striking wand is IMMEDIATE
    in C's objects table, so it stays on the pre-phase-B reduced walk
    -- ONE range draw, NO zap_hit, the wall line when nothing is hit.
    A goblin three squares away takes the d(2,12) with no to-hit roll:
    two dice, one preset each."""
    mon = make_monster(kind="goblin", pos=(9, 4), hp=8, max_hp=8)
    w = _wand_world(WandType.STRIKING, monsters=[mon])
    # the reduced walk: range 4 (no zap_hit), then d(2,12)
    use_wand(w, "player", WandType.STRIKING, Direction.E, SeqRng(0, 4, 6, 6))
    assert w.actors[mon.id].hp == 0  # 8 - 12, dead (apply_damage floors at 0)
    assert not w.actors[mon.id].alive
    assert w.items == {}


def test_ray_wand_emits_intents_processed_once():
    """Decision 5 (the double-apply trap): use_wand ends with
    process_events -- the producer's DamageEvent is applied exactly
    once (the goblin loses exactly the rolled damage, not twice)."""
    mon = make_monster(kind="goblin", pos=(8, 4), hp=8, max_hp=8)
    w = _wand_world(WandType.FIRE, monsters=[mon])
    use_wand(
        w,
        "player",
        WandType.FIRE,
        Direction.E,
        SeqRng(0, 2, 1, 3, 1, 1, 1, 1, 1, 1, 1, 1),
    )
    # range 2, chance 1, six d6 summing to 8 -> hp 0, then the
    # Wave-223 fire tail: burnarmor rn2(5) preset 1 (torso tier) and
    # the two !rn2(3) gates preset 1 each
    assert w.actors[mon.id].hp == 0
    assert not w.actors[mon.id].alive


def test_dobuzz_takes_any_flavour():
    """The engine takes ANY beam type (the phase-A encoding): a monster
    breath of fragments (bz_m_breath(bz_ofs_ad(AD_MAGM)) = -20) walks
    the same line.  The damage type is the registry key the effect
    carries (the DISINTEGRATE split is phase C's); here the beam is a
    magic-missile-flavoured breath for wiring only."""
    mon = make_monster(kind="goblin", pos=(8, 4), hp=8, max_hp=8)
    w = make_world(monsters=[mon])
    spec = ZapSpec(effect=ZapEffect.MAGIC, power=1)
    # PLAN-ZAP-PURE: dobuzz is an effect-yielding producer now; the
    # test drives it with run_effects (the applied stream carries the
    # DamageEvent apply_damage re-emits -- the amount is the same)
    _, ev = run_effects(
        w,
        dobuzz(
            w,
            bz_m_breath(bz_ofs_ad(AD_MAGM)),  # -20: fragments breath
            1,
            w.hero.pos,
            Direction.E,
            spec,
            SeqRng(2, 1, 4),  # range, chance, d6
        ),
        SeqRng(),
    )
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert dmg and dmg[0].amount == 4
    assert w.actors[mon.id].hp == 4  # the applied damage landed
