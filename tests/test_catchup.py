"""Tests for the catchup wave (PLAN-CATCHUP.md): core.monmove's
`mon_catchup_elapsed_time` (src/dog.c 630-727) + the move-clock writers
`set_mon_lastmove` / `update_mlstmv` (dog.c 286-298) and the level-
revisit hook in core.stairs' getlev half (C: restore.c 1238-1254).

C ground truth: a monster that spent turns on another level catches up
for the elapsed time when the hero revisits -- the blind / frozen /
fleetime counters floor at 1, the temporary troubles (trapped /
confused / stunned) get an escape lottery each (`rn2(imv+1)` over
20 / 25 / 5), the meal and the special cooldown drop, a PET's tameness
decays by `(imv + 75) / 150` (the three-arm chain: decay / untame /
hostile), a starving carnivore / herbivore pet goes WILD instead of
dying on the next dog_move, and the monster heals (`imv / 20` for a
non-regenerating row).  C's elapsed is `svm.moves - svo.omoves`
(restore.c 1143); the port measures it against the per-monster
`lastmove` clock.

Draw discipline: the ONLY die of the whole chain is the untame arm's
`rn2(wilder)` -- drawn only when the decay arm misses AND wilder > 0
(C's `rn2(0)` is unreachable: the arm is gated on `mtame` truthy).
Every fixture below is either draw-free or carries exactly its one
preset die.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core.monmove import (
    mon_catchup_elapsed_time,
    update_mlstmv,
)
from core.monst import MONS, PM_NAMES
from core.stairs import go_stairs, rebuild_stairs
from core.types import TerrainType, Tile
from core.types import STAIR_DOWN, STAIR_UP


class _EveryDrawRng:
    """An every-draw stand-in (the tests/test_step.py ``_LowRng`` shape).

    Since Wave 205 ``step()`` calls ``exerchk`` (C allmain.c 357), which
    draws ``rn2(19)`` on the periodic hunger / encumbrance checks: a long
    step loop is no longer a fixed-length SeqRng stream, so the stand-in
    answers the LOW end of every range (the pin's own rolls all hit)."""

    def randint(self, a, b):
        return a

    def choice(self, seq):
        return seq[0]

    def rn2(self, x):
        return 0


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _dog(pos=(8, 4), **kw) -> object:
    """A dog pet carrying its table row (the carnivore / herbivore
    gate of C 705-706 needs a real row).  mpeaceful defaults True (a
    tamed pet is peaceful in C)."""
    ptr = _row("dog")
    kw.setdefault("hp", 12)
    kw.setdefault("max_hp", 12)
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("mtame", 1)
    kw.setdefault("mpeaceful", True)
    kw.setdefault("hungrytime", 100000)  # never starves (the head is free)
    return make_monster(
        kind="dog",
        pos=pos,
        name="Dog",
        mdata=ptr,
        mnum=ptr.pmidx,
        lev=1,
        **kw,
    )


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(), hero=hero or make_hero(pos=(2, 2)), monsters=monsters
    )
    w.lev = 1
    return w


# ------------------------------------------------------------
# the arm chain (C: dog.c 630-727)
# ------------------------------------------------------------


def test_counters_floor_at_one():
    """C 653-670: each counter that the elapsed time outlasts is set
    to 1 (NOT 0 -- "allow final decrement in movemon()"); a shorter
    elapsed just subtracts.  blind / stuck / mfleetim."""
    w = _world()
    g = make_monster("goblin", pos=(8, 4), lev=1)
    g.blind, g.stuck, g.mfleetim = 3, 5, 9
    w.actors[g.id] = g
    # the stuck counter's escape lottery is one of the three dice
    mon_catchup_elapsed_time(w, g, 100, SeqRng(0))
    assert (g.blind, g.stuck, g.mfleetim) == (1, 1, 1)
    g.blind, g.stuck, g.mfleetim = 10, 10, 10
    mon_catchup_elapsed_time(w, g, 4, SeqRng(0))
    assert (g.blind, g.stuck, g.mfleetim) == (6, 6, 6)


def test_temporary_trouble_escapes():
    """C 673-678: trapped / confused / stunned each get ONE
    `rn2(imv + 1)` die, clearing above 40/2, 50/2, 10/2.  With the
    presets below (all rolls 0 -- below every threshold) NOTHING
    clears; with big rolls the trouble clears."""
    w = _world()
    g = make_monster("goblin", pos=(8, 4), lev=1)
    g.stuck, g.confused, g.stunned = 3, 3, 3
    w.actors[g.id] = g
    # rolls 0, 0, 0: 0 > 20 / 0 > 25 / 0 > 5 are all false -- stays
    mon_catchup_elapsed_time(w, g, 10, SeqRng(0, 0, 0))
    assert (g.stuck, g.confused, g.stunned) == (1, 3, 3)  # stuck floored at 1
    # rolls 41, 46, 47 over rn2(11): 41%11=8 -- not > 20.  Use a big
    # imv so the modulus keeps the roll: rn2(101), rolls 41/46/47
    g.stuck, g.confused, g.stunned = 3, 3, 3
    mon_catchup_elapsed_time(w, g, 100, SeqRng(41, 46, 47))
    assert (g.stuck, g.confused, g.stunned) == (0, 0, 0)


def test_meal_and_cooldown_drop():
    """C 681-690: `imv > meating` finishes the meal (the port's
    `meating = 0`), else the counter drops; `mspec_used` clamps at 0
    or drops."""
    w = _world()
    g = make_monster("goblin", pos=(8, 4), lev=1)
    g.meating, g.mspec_used = 3, 10
    w.actors[g.id] = g
    mon_catchup_elapsed_time(w, g, 5, SeqRng())
    assert g.meating == 0  # 5 > 3: the meal is finished
    assert g.mspec_used == 5  # 10 - 5
    g.meating, g.mspec_used = 20, 3
    mon_catchup_elapsed_time(w, g, 5, SeqRng())
    assert g.meating == 15  # the counter drops
    assert g.mspec_used == 0  # 5 > 3: clamped


def test_heal_is_imv_over_20_for_a_plain_row():
    """C 721-724: a non-regenerating monster heals `imv / 20` (a
    regenerating row heals all of `imv` -- the goblin does not)."""
    w = _world()
    g = make_monster("goblin", pos=(8, 4), lev=1, hp=1, max_hp=50)
    w.actors[g.id] = g
    mon_catchup_elapsed_time(w, g, 100, SeqRng())  # no stuck: draw-free
    assert g.hp == 6  # 1 + 100 // 20
    assert g.lastmove == w.turn  # C 726: set_mon_lastmove


# ------------------------------------------------------------
# the tameness decay (C 693-701)
# ------------------------------------------------------------


def test_pet_tameness_decays_by_150_move_units():
    """C 694-696: `wilder = (imv + 75) / 150`; a pet above it just
    DROPS by wilder (the decay arm -- no die).  300 moves -> wilder 2:
    tame 10 -> 8."""
    w = _world()
    dog = _dog()
    dog.mtame = 10
    w.actors[dog.id] = dog
    mon_catchup_elapsed_time(w, dog, 300, SeqRng())  # the decay arm: no die
    assert dog.mtame == 8
    assert dog.mpeaceful is True  # untouched


def test_pet_untame_arm_draws_one_die():
    """C 697-698: when the decay arm misses (tame <= wilder) the
    untame arm draws `rn2(wilder)`: tame 1 over a long separation
    (wilder 3) with the die below -> UNTAME (mtame = 0, and C's
    untame arm does NOT clear mpeaceful -- only the hostile arm of
    699-700 does).  ONE die, the chain's only lottery.  C's test is
    `mtame > rn2(wilder)`: with tame 1 and wilder 3 the die must
    answer 0 (0 % 3) for the untame arm; the hostile test below
    carries a die that does not."""
    w = _world()
    dog = _dog(hungrytime=10**9)
    dog.mtame = 1
    w.actors[dog.id] = dog
    mon_catchup_elapsed_time(w, dog, 400, SeqRng(0))  # wilder 3, 0 % 3 = 0
    assert dog.mtame == 0
    # C 697-698's untame arm leaves mpeaceful ALONE -- the hostile
    # arm of 699-700 is the only clearer
    assert dog.mpeaceful is True


def test_pet_goes_hostile_when_the_die_is_high():
    """C 699-700: the else arm -- the die is NOT below the tame, so
    the pet goes WILD AND HOSTILE (mtame = 0, mpeaceful = 0)."""
    w = _world()
    dog = _dog()
    dog.mtame = 1
    dog.mpeaceful = True
    w.actors[dog.id] = dog
    mon_catchup_elapsed_time(w, dog, 400, SeqRng(5))  # wilder 3, 5 % 3 = 2
    assert dog.mtame == 0
    assert dog.mpeaceful is False


def test_no_die_at_zero_wilder():
    """C 695-696's guard: a short separation (wilder 0) with tame 1
    takes the DECAY arm (`1 > 0`), so NO die is drawn -- the
    `rn2(0)` arm is unreachable (the empty SeqRng would raise)."""
    w = _world()
    dog = _dog()
    dog.mtame = 1
    w.actors[dog.id] = dog
    mon_catchup_elapsed_time(w, dog, 10, SeqRng())
    assert dog.mtame == 1  # 1 - 0


# ------------------------------------------------------------
# the pet starvation pre-check (C 705-712)
# ------------------------------------------------------------


def test_starving_pet_goes_wild_instead_of_dying():
    """C 709-711: a carnivore pet past `hungrytime + 750` (or
    `+ 500` at hp < 3) goes WILD (mtame = 0, mpeaceful = 0) instead
    of starving on the next dog_move.  The clock is `world.turn`."""
    w = _world()
    dog = _dog(hungrytime=0)
    w.turn = 800  # past hungrytime + 750
    w.actors[dog.id] = dog
    mon_catchup_elapsed_time(w, dog, 1, SeqRng())
    assert dog.mtame == 0
    assert dog.mpeaceful is False


def test_low_hp_pet_goes_wild_at_500():
    """C 709: the low-hp arm -- past `hungrytime + 500` at hp < 3 the
    pet goes wild even before the +750 clock."""
    w = _world()
    dog = _dog(hungrytime=0, hp=2)
    w.turn = 600
    w.actors[dog.id] = dog
    mon_catchup_elapsed_time(w, dog, 1, SeqRng())
    assert dog.mtame == 0


def test_healthy_pet_under_the_clocks_is_untouched():
    """The gate holds: a fed, healthy pet inside both clocks stays
    tame (the draw-free path)."""
    w = _world()
    dog = _dog(hungrytime=100000)
    w.actors[dog.id] = dog
    mon_catchup_elapsed_time(w, dog, 1, SeqRng())
    assert dog.mtame == 1


# ------------------------------------------------------------
# the clock writers (C: dog.c 286-298) and the revisit hook
# ------------------------------------------------------------


def test_update_mlstmv_stamps_the_current_level_only():
    """C's fmon is the CURRENT level's list: the leave stamps every
    monster of THIS level (the player never), and a monster already
    parked on another level keeps its older clock -- the revisit
    catchup measures against it."""
    w = _world()
    here = make_monster("goblin", pos=(8, 4), lev=1)
    parked = make_monster("orc", pos=(3, 3), lev=2)
    w.turn = 500
    w.actors[here.id] = here
    w.actors[parked.id] = parked
    update_mlstmv(w)
    assert here.lastmove == 500
    assert parked.lastmove == 0  # untouched: another level's monster
    assert w.hero.lastmove == 0  # the hero is not on fmon


def test_revisit_catches_up_the_parked_monsters():
    """The hook (C: restore.c 1238-1254 through goto_level's getlev
    half): the hero descends (the level-1 monsters are stamped and
    parked), waits some turns on level 2, comes back -- the level-1
    monsters catch up for the elapsed time (the goblin healed).  The
    wait turns carry a per-turn movement-refill die (the typed goblin
    is the only monster on level 2; C: allmain.c 235)."""
    m1 = make_map()
    # level 1: the DOWN stair at (6, 3) -- the hero stands ON it
    m1.tiles[3][6] = Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_DOWN)
    w = make_world(map=m1, hero=make_hero(pos=(6, 3)))
    # depth 3: the demo's bottom-level win stand-in (goto_level) would
    # end the game on the first descent (C has no such rule)
    w.max_lev = 3
    rebuild_stairs(w)
    goblin = make_monster("goblin", pos=(8, 4), lev=1, hp=1, max_hp=50)
    w.actors[goblin.id] = goblin
    # level 2 is parked by hand (the revisit case: getlev, no
    # generation); its UP stair -- the way back -- at (6, 3)
    m2 = make_map()
    m2.tiles[3][6] = Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_UP)
    w.levels[2] = m2
    # descend: update_mlstmv stamps the goblin at turn 0, the hero
    # lands on level 2's matching (up) staircase
    go_stairs(w, up=False, rng=SeqRng())
    assert w.lev == 2
    assert goblin.lastmove == 0
    # some turns on level 2 (the wait commands tick the clock; the
    # level-2 monster loop is empty -- the goblin is parked)
    from core import WaitCommand, step

    for _ in range(100):
        step(w, WaitCommand(), _EveryDrawRng())
    assert w.turn == 100
    # come back UP: the goblin (stamped at 0 on the way out) catches
    # up for the elapsed time -> heals 5
    go_stairs(w, up=True, rng=SeqRng())
    assert w.lev == 1
    # the catchup ran for `turn - 1 - lastmove` = 99 moves (the port's
    # elapsed is C's `svm.moves - svo.omoves` minus C's own `moves - 1`
    # gate, dog.c 494 / restore.c 1143): 1 + 99 // 20 = 5
    assert goblin.hp == 5  # C: imv / 20
    assert goblin.lastmove == 100  # stamped with the turn the hero left 2


def test_revisit_shifts_the_pet_hunger_clock_first():
    """C: restore.c 1252-1253 -- the pet's `hungrytime -= elapsed`
    rides BEFORE the catchup (C's own order): the clock the catchup's
    starvation pre-check reads is the shifted one."""
    m1 = make_map()
    m1.tiles[3][6] = Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_DOWN)
    w = make_world(map=m1, hero=make_hero(pos=(6, 3)))
    # depth 3: the demo's bottom-level win stand-in would end the game
    # on the first descent (C has no such rule)
    w.max_lev = 3
    rebuild_stairs(w)
    dog = _dog(hungrytime=1000)
    dog.mdata = None  # the flat-stat demo monster: the per-turn
    # movement refill skips it draw-free (the standing flat-stat rule)
    w.actors[dog.id] = dog
    m2 = make_map()
    m2.tiles[3][6] = Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_UP)
    w.levels[2] = m2
    go_stairs(w, up=False, rng=SeqRng())
    from core import WaitCommand, step

    # the dog is PARKED on level 1 (it does not follow the hero down
    # -- no leash in the port); a level-2 watcher (asleep, flat-stat)
    # keeps the demo's win stand-in from ending the game without
    # spending a single die (C has no such rule)
    watcher = make_monster(
        "orc", id="orc_w", pos=(2, 2), lev=2, mdata=None, sleeping=10**6
    )
    w.actors[watcher.id] = watcher
    for _ in range(600):
        step(w, WaitCommand(), _EveryDrawRng())
    # the clock shifts down by the elapsed (~600): 1000 -> ~400.  The
    # pin: the clock MOVED (C 1252-1253) and the pet is still tame
    # (the shifted clock is still ahead of world.turn for the +500 /
    # +750 arms -- a healthy pet inside both clocks is untouched).
    # the return trip runs the dog's OWN catchup (~601 moves ->
    # wilder 4, tame 1): the untame arm's die (0 % 4 = 0 < 1 ->
    # untame, peaceful stays -- C 697-698)
    go_stairs(w, up=True, rng=SeqRng(0))
    assert dog.edog.hungrytime < 1000
    assert dog.mtame == 0  # the untame arm of the return catchup
    assert dog.mpeaceful is True
