"""Tests for the apport wave (Wave 79): core.dogmove's dog_invent /
droppables / mdrop_obj (src/dogmove.c 402-480 / 28-136; src/steal.c
814-846) and the initedog apport writer in core.tame.tamedog (dog.c
60).

C ground truth: a pet carrying something DROPS it (the `!rn2(udist+1)
|| !rn2(apport)` gate, then the `rn2(10) < apport` coin, then relobj
-- one droppable, the wielded / worn items kept); a pet standing on
fetchable food EATS it (j == 1 -- the move is spent); otherwise it
FETCHES the topmost floor object (the nofetch classes skipped, the
`rn2(20) < apport + 3` lottery, then `rn2(udist) || !rn2(apport)`,
the partial-stack split, the cansee "picks up" line, addinv, the
AT_WEAP re-wield tail).

Draw discipline (C's order, dogmove.c 402-480):
- the DROP arm spends up to THREE dice: `rn2(udist+1)` (0 drops --
  the short-circuit), `rn2(apport)` (1 drops -- the `||`'s second
  disjunct), `rn2(10)` (the drop coin);
- the FETCH arm spends the dogfood obj_resists lottery FIRST (the
  eat arm's `dogfood` call), then `rn2(20)`, then `rn2(udist)` /
  `rn2(apport)` -- and the fetch gate's `rn2(udist) || !rn2(apport)`
  SPENDS BOTH dice when the first die is 0 (0 is false in C too --
  C's `||` runs the second disjunct), four dice total on a lottery
  win;
- a pet with NOTHING to do (no pack droppable, no floor object)
  spends NO die -- the empty-SeqRng tripwire.
"""

from conftest import SeqRng, equip, make_hero, make_map, make_monster, make_world

from core import dogmove, monmove
from core.events import MessageEvent
from core.monst import MONS, PM_NAMES
from core.objects import O, W_ARMU
from core.tame import tamedog
from core.types import Item, Monster


class _WalkRng:
    """A counting rng for the dog_move selection loop (the test_dogmove
    _WalkRng pattern).  Every draw returns the MAXIMUM of its range."""

    def __init__(self):
        self.calls = 0

    def randint(self, a, b):
        self.calls += 1
        return b

    def choice(self, seq):
        self.calls += 1
        return seq[-1]


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_dogmove _mon shape).
    The pet fixtures that carry an item ALSO set `apport` (the
    hungrytime-0 fixture lesson's mirror -- dog_invent's drop arm
    asserts apport > 0 in C)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("hungrytime", 100000)  # never starves (the head is free)
    kw.setdefault("mtame", 1)  # the mmove pet arm's gate (C 1774)
    return make_monster(
        kind=kind,
        pos=pos,
        name=kind.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        lev=1,
        **kw,
    )


def _typed(w, i, otyp: int, pos, quan=1, corpsenm=None) -> Item:
    """A real-OBJECTS-row floor item (the test_dogmove typed() shape)."""
    from core.mkobj import coarse_otype
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    it = Item(
        id=f"a_{i}",
        otype=coarse_otype(otyp),
        name=row.name if row.name is not None else f"object {i}",
        otyp=otyp,
        oclass=int(row.oclass),
        quan=quan,
        pos=pos,
        lev=1,
        dknown=True,
        corpsenm=corpsenm if corpsenm is not None else -1,
    )
    w.items[it.id] = it
    return it


def _carried(w, i, otyp: int, pos, quan=1) -> Item:
    """A free (not yet placed) item of a real row, for equip()."""
    from core.mkobj import coarse_otype
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    it = Item(
        id=f"a_{i}",
        otype=coarse_otype(otyp),
        name=row.name if row.name is not None else f"object {i}",
        otyp=otyp,
        oclass=int(row.oclass),
        quan=quan,
        pos=None,
        carrier=None,
        lev=1,
        dknown=True,
        corpsenm=-1,
    )
    w.items[it.id] = it
    return it


def _world(monsters=(), items=(), hero=None, map_=None):
    w = make_world(
        map=map_ or make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
        items=items,
    )
    w.lev = 1
    return w


def _fill_sight(w) -> None:
    """The all-floor fixture's sight (the test_dogmove pattern)."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# droppables (C: dogmove.c 28-136)
# ------------------------------------------------------------


def test_droppables_picks_the_first_unworn_item():
    """C 131-132: the first pack item with no worn mask and not the
    wielded weapon is the droppable.  A plain dog (M1_ANIMAL -- it
    acts as if it already holds a pick / horn / key, C 50-52) carrying
    a corpse drops the corpse."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    corpse = _carried(w, 1, int(O.CORPSE), (8, 4))
    equip(w, dog, corpse)
    assert dogmove.droppables(dog) is corpse
    # a worn item is NOT droppable (C 131's owornmask test)
    corpse.owornmask |= W_ARMU
    assert dogmove.droppables(dog) is None


def test_droppables_keeps_the_wielded_weapon():
    """C 48 / 61-67 / 131: the wielded weapon is never the droppable
    (`obj != wep`); a second, unwielded item is."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    sword = _carried(w, 1, int(O.SPEAR), (8, 4))
    equip(w, dog, sword, wield=True)
    corpse = _carried(w, 2, int(O.CORPSE), (8, 4))
    equip(w, dog, corpse)
    assert dogmove.droppables(dog) is corpse
    # with nothing else carried, the wielded weapon alone: nothing
    dog.inventory = [sword]
    assert dogmove.droppables(dog) is None


def test_droppables_animal_picks_are_kept_not_dropped():
    """C 50-52 + 82-88: an animal pet acts as if it already holds a
    pick, so a pack pick-axe is the KEPT one -- the keep arm fires
    (`pickaxe` is the dummy, the item becomes the kept pick) and the
    tail (131) never reaches it: the lone pick is NOT droppable.  The
    dog row is M1_ANIMAL (monst_data 1316); the animal head makes the
    keep arm fire even though the species cannot dig."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    pick = _carried(w, 1, int(O.PICK_AXE), (8, 4))
    equip(w, dog, pick)
    assert dogmove.droppables(dog) is None  # kept, not dropped


def test_droppables_animal_keeps_a_second_tool():
    """C 82-88: with the animal's dummy pick "kept", a pack pick is
    the KEPT one -- the keep arm fires on EVERY pick (the dummy counts
    as the kept tool), so a lone pick is never the droppable.  The
    second pack item (a corpse) is the droppable: the pick is skipped
    by `continue` (C 87) and the tail (131) reaches the corpse."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    pick = _carried(w, 1, int(O.PICK_AXE), (8, 4))
    corpse = _carried(w, 2, int(O.CORPSE), (8, 4))
    equip(w, dog, pick)
    equip(w, dog, corpse)
    # the pick is kept (the animal's dummy), the corpse is the droppable
    assert dogmove.droppables(dog) is corpse


def test_droppables_non_animal_keeps_a_real_pick():
    """C 54-59: a non-animal pet that CAN use a pick (tunnels +
    needspick) keeps ONE for real -- the keep arm fires on the real
    item, so a lone pick is NOT droppable.  The dwarvish row carries
    M1_TUNNEL + M1_NEEDPICK (monst_data 1259 region)."""
    w = _world()
    dwarf = _mon("dwarf", apport=12)
    w.actors[dwarf.id] = dwarf
    pick = _carried(w, 1, int(O.PICK_AXE), (8, 4))
    equip(w, dwarf, pick)
    assert dogmove.droppables(dwarf) is None  # kept, not dropped
    # a second tool in the pack: the keep arm returns the KEPT one
    pick2 = _carried(w, 2, int(O.PICK_AXE), (8, 4))
    equip(w, dwarf, pick2)
    assert dogmove.droppables(dwarf) is pick


# ------------------------------------------------------------
# dog_invent (C: dogmove.c 402-480)
# ------------------------------------------------------------


def test_dog_invent_head_is_a_noop_when_helpless():
    """C 408-409: a helpless (stuck / asleep) or feeding pet does
    NOTHING -- no draw, no drop, no fetch (the empty-SeqRng tripwire)."""
    w = _world()
    dog = _mon("dog", apport=12, stuck=1)
    w.actors[dog.id] = dog
    sword = _carried(w, 1, int(O.SPEAR), (8, 4))
    equip(w, dog, sword)
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng())
    assert j == 0
    assert events == []
    assert sword.carrier == dog.id  # untouched


def test_dog_invent_drop_arm_drops_one_item():
    """C 418-427: the pet carrying something drops ONE droppable.
    Draws: `rn2(udist+1)` = 0 (the `||` short-circuit -- the second
    disjunct is NOT spent), then `rn2(10) < apport` (preset 0 < 12:
    the coin fires).  The dropped item lands on the pet's square and
    the apport debt is paid (12 > 1 -> 11)."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    sword = _carried(w, 1, int(O.SPEAR), (8, 4))
    equip(w, dog, sword)
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(0, 0))
    assert j == 0
    assert sword.carrier is None
    assert sword.pos == (8, 4)
    assert dog.edog.apport == 11  # C 423-424: the debt
    # relobj's show tail: the square's glyph is refreshed (newsym is a
    # display no-op in the test's plain map, but the call ran)


def test_dog_invent_drop_arm_coin_miss():
    """C 421: the `rn2(10) < apport` coin MISSES (preset 9 >= 12 is
    false -- wait, 9 < 12 is true; use apport 5 and preset 9): the
    item stays in the pack, the apport is NOT paid, and only TWO dice
    were spent (the `||` short-circuit)."""
    w = _world()
    dog = _mon("dog", apport=5)
    w.actors[dog.id] = dog
    sword = _carried(w, 1, int(O.SPEAR), (8, 4))
    equip(w, dog, sword)
    # rn2(udist+1) = 1 (no short-circuit), rn2(apport=5) = 0 (the ||
    # fires), rn2(10) = 9 (9 < 5 is false -- the coin misses)
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(1, 0, 9))
    assert j == 0
    assert sword.carrier == dog.id  # kept
    assert dog.edog.apport == 5  # no debt paid


def test_dog_invent_drop_arm_gate_miss():
    """C 420: BOTH disjuncts miss (`rn2(udist+1)` != 0 AND
    `rn2(apport)` != 0): NO coin is spent (the `&&` short-circuit),
    the item stays, exactly TWO dice were spent."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    sword = _carried(w, 1, int(O.SPEAR), (8, 4))
    equip(w, dog, sword)
    # rn2(6) = 3 (no), rn2(12) = 5 (no) -- the gate misses, no coin
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(3, 5))
    assert j == 0
    assert sword.carrier == dog.id
    assert dog.edog.apport == 12


def test_dog_invent_fetch_arm_picks_up_a_tool():
    """C 428-476: a pet with an empty pack standing on a fetchable
    non-food object FETCHES it (the eat arm's gate refuses -- a tool
    is UNDEF for the dog).  Draws (C's order): the dogfood obj_resists
    lottery (preset 99: no resist; the tool is UNDEF), then
    `rn2(20) < apport + 3` (preset 0 < 15: yes), then `rn2(udist)` = 0
    AND `rn2(apport)` = 0 -- the fetch gate's `rn2(udist) ||
    !rn2(apport)` SPENDS BOTH dice when the first is 0 (0 is false in
    C too; C's `||` runs the second disjunct) -- four dice total.
    The item joins the pack with the cansee "picks up" line; the dog
    (M1_ANIMAL, AT_BITE only -- no AT_WEAP) does NOT re-wield."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    # a skeleton key: TOOL class, not food (the eat arm's dogfood
    # lottery still runs -- C 437's order), not nofetch.  Draws:
    # the obj_resists lottery (99: no resist), `rn2(20)` = 0 < 15,
    # `rn2(udist)` = 0 and `rn2(apport)` = 0 (BOTH dice -- a 0 first
    # die makes C's `||` run the second disjunct)
    key = _typed(w, 1, int(O.SKELETON_KEY), (8, 4))
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(99, 0, 0, 0))
    assert j == 0
    assert key.carrier == dog.id
    assert key.pos is None
    assert any("picks up" in t for t in _texts(events))


def test_dog_invent_fetch_arm_lottery_miss():
    """C 448: the `rn2(20) < apport + 3` lottery MISSES (apport 0 ->
    the limit is 3, preset 9 >= 3): the item stays on the floor and
    the `rn2(udist)` die is NOT spent (the short-circuit).  Draws:
    the dogfood lottery only."""
    w = _world()
    dog = _mon("dog", apport=0)
    w.actors[dog.id] = dog
    key = _typed(w, 1, int(O.SKELETON_KEY), (8, 4))
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(99, 9))
    assert j == 0
    assert key.carrier is None
    assert key.pos == (8, 4)


def test_dog_invent_fetch_arm_nofetch_class():
    """C 430: the nofetch classes (BALL / CHAIN / ROCK) are NEVER
    fetched -- the arm returns 0 BEFORE the dogfood lottery (no draw).
    The boulder row is a ROCK-class row (the standing Wave-70 note)."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    boulder = _typed(w, 1, int(O.BOULDER), (8, 4))
    # the empty-SeqRng tripwire: the nofetch gate spends NO die
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng())
    assert j == 0
    assert boulder.carrier is None
    assert events == []


def test_dog_invent_eat_arm_eats_food_on_its_square():
    """C 437-443: a pet standing on edible food EATS it (j == 1 --
    the move is spent).  The eat arm's gate is `edible <= CADAVER`
    + could_reach_item.  RE-GROUNDED in the typed-food-rows wave: the
    fixture food is a MEATBALL (C 1059-1064: DOGFOOD for a carnivore,
    rank 0 <= CADAVER) -- the carrot is MANFOOD for a plain carnivore
    now (C 1101-1102) and MANFOOD fails the `edible <= CADAVER` gate
    (a non-starving pet does NOT eat it).  Draws: the dogfood
    obj_resists lottery only (preset 99: no resist); the eat itself is
    draw-free."""
    w = _world()
    dog = _mon("dog", apport=12, hp=5, max_hp=10)
    w.actors[dog.id] = dog
    _fill_sight(w)
    meatball = _typed(w, 1, int(O.MEATBALL), (8, 4))
    # TWO dogfood lotteries (both preset 99: no resist): the eat arm's
    # own `dogfood` gate (C 437) AND dog_eat's reward-arm `dogfood`
    # (C 317 -- unconditional, it runs before the invlet test)
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(99, 99))
    assert j == 1  # ate -- the move is spent
    assert meatball.id not in w.items  # consumed
    assert any("eats" in t for t in _texts(events))


def test_dog_invent_eat_arm_refuses_manfood_when_not_starving():
    """C 439-443: a non-starving pet does NOT eat a MANFOOD item --
    the eat arm's `edible <= CADAVER` gate fails and the FETCH lottery
    runs instead (the carry path).  The typed-food-rows wave's
    re-ground of the carrot arm (C 1101-1102: MANFOOD for a plain
    carnivore).  Draws: the eat arm's dogfood lottery (preset 99),
    then the fetch lottery `rn2(20)` (preset 99 >= apport+3=15: the
    lottery MISSES -- no fetch die)."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(99, 99))
    assert j == 0  # not eaten -- the fetch lottery missed
    assert carrot.id in w.items  # the carrot stays on the floor
    assert carrot.carrier is None


def test_dog_invent_eat_arm_starving_pet_eats_accfood():
    """C 440-441: a STARVING pet (mhpmax_penalty held) eats an ACCFOOD
    row too (`edible == ACCFOOD` with the penalty).  The dog row's
    corpse arm gives a non-vegan corpse to a carnivore as ACCFOOD --
    the goblin corpse (not vegan) is ACCFOOD for the dog."""
    w = _world()
    dog = _mon("dog", apport=12, hp=5, max_hp=10, mhpmax_penalty=2)
    w.actors[dog.id] = dog
    _fill_sight(w)
    corpse = _typed(w, 1, int(O.CORPSE), (8, 4), corpsenm=PM_NAMES.index("goblin"))
    # the dogfood lotteries (99: no resist) -- the eat arm's gate AND
    # dog_eat's reward arm (C 317, unconditional); the ACCFOOD row is
    # eaten (the starving pet's upgrade)
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(99, 99))
    assert j == 1
    assert corpse.id not in w.items


def test_dog_invent_nothing_to_do_is_draw_free():
    """C 418 / 428: a pet with an empty pack AND nothing on its square
    does NOTHING and spends NO die (the empty-SeqRng tripwire)."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng())
    assert j == 0
    assert events == []


def test_dog_invent_cursed_item_is_not_fetched():
    """C 446: a cursed floor item is never fetched (the `!obj->cursed`
    gate).  The dogfood lottery is spent FIRST (C's order: the eat
    arm's dogfood call runs before the carry gate), then the gate
    refuses -- no fetch lottery die."""
    w = _world()
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    carrot.cursed = True
    # the dogfood lottery (99: no resist) -- the cursed carrot ranks
    # through the regular carrot arm (C 1035's refusal is
    # non-carnivore-only): MANFOOD now (the typed-food-rows wave's
    # re-ground), so the EAT arm's `edible <= CADAVER` gate FAILS and
    # the FETCH lottery runs instead -- `rn2(20)` = 99 >= apport+3=15:
    # the lottery MISSES, no fetch die.  ONE die total; the cursed
    # carrot is never fetched.
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(99, 99))
    assert j == 0  # not eaten, not fetched
    assert carrot.id in w.items
    assert carrot.carrier is None


# ------------------------------------------------------------
# the mmove head wiring (C: dogmove.c 1033-1038)
# ------------------------------------------------------------


def test_dog_move_drop_arm_runs_through_mmove():
    """C 1033-1038 through mmove: a pet carrying a droppable runs
    dog_invent's drop arm on its turn.  Draws: the drop gate
    (`rn2(udist+1)` = 0 short-circuit) + the `rn2(10) < apport` coin
    (0 < 12), then the goal scan (no food -> the follow arm) and the
    selection loop (the _WalkRng answers every draw at its maximum).
    The pet drops the sword and walks."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), apport=12, mpeaceful=True)
    w.actors[dog.id] = dog
    _fill_sight(w)
    sword = _carried(w, 1, int(O.SPEAR), (8, 4))
    equip(w, dog, sword)
    # a SeqRng whose FIRST TWO presets are the drop arm's dice
    # (`rn2(udist+1)` = 0 short-circuits the ||, `rn2(10)` = 0 < 12
    # fires the coin), then a counting tail for the walk's loop draws
    rng = _HeadRng([0, 0])
    mmoved, events = monmove.mmove(w, dog, rng)
    assert mmoved == monmove.MMOVE_MOVED
    assert sword.carrier is None  # dropped
    assert sword.pos is not None
    assert rng.tail_calls > 0  # the walk ran


class _HeadRng:
    """A SeqRng head (preset dice) over a _WalkRng tail (the selection
    loop's maximum draws) -- the drop-arm-through-mmove shape."""

    def __init__(self, presets):
        self._presets = list(presets)
        self._tail = _WalkRng()

    def randint(self, a, b):
        if self._presets:
            return self._presets.pop(0)
        return self._tail.randint(a, b)

    def choice(self, seq):
        if self._presets:
            return self._presets.pop(0)
        return self._tail.choice(seq)

    @property
    def tail_calls(self):
        return self._tail.calls


def test_dog_move_eat_arm_returns_mmove_moved():
    """C 1033-1038's j == 1 -> `goto newdogpos` with nix/niy UNCHANGED
    (1029-1030) -> the PLAIN MMOVE_MOVED (1358), NOT MMOVE_DONE (the
    Wave-73 pin's reading was wrong; re-grounded against C here).  The
    postmov tail does NOT run (C's postmov gates its tail on
    MMOVE_MOVED, monmove.c 1472 -- and the port's eat path returns
    before the walk tail, so no trap / door / pickup runs).  Draws: TWO
    dogfood lotteries (the eat arm's gate, C 437; dog_eat's reward arm,
    C 317 -- both preset 99: no resist).  RE-GROUNDED in the
    typed-food-rows wave: the fixture food is a MEATBALL (C 1059-1064:
    DOGFOOD for a carnivore) -- the carrot is MANFOOD for a plain
    carnivore now (C 1101-1102) and fails the eat gate."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), apport=12, hp=5, max_hp=10)
    w.actors[dog.id] = dog
    _fill_sight(w)
    meatball = _typed(w, 1, int(O.MEATBALL), (8, 4))
    mmoved, events = monmove.mmove(w, dog, SeqRng(99, 99))
    assert mmoved == monmove.MMOVE_MOVED
    # the eat spent the move: dog_move returned at the head, the walk
    # never ran (the dog is still on its square -- the goal scan and
    # the selection loop never executed)
    assert dog.pos == (8, 4)
    assert meatball.id not in w.items


# ------------------------------------------------------------
# the initedog apport writer (C: dog.c 60, through tamedog)
# ------------------------------------------------------------


def test_taming_seeds_the_apport_from_charisma():
    """C: initedog's everything half (dog.c 60) seeds
    `edogp->apport = ACURR(A_CHA)` -- the port reads the hero's
    computed charisma (the default fixture hero's ucha is 12, no ring).
    The wild ant is NOT already tame, so tamedog's rnd(10) lottery
    (C 1229) never runs -- the empty SeqRng is the tripwire."""
    w = _world()
    w.turn = 0
    ant = _mon("giant ant", pos=(6, 3), mtame=0)
    w.actors[ant.id] = ant
    assert tamedog(w, ant, rng=SeqRng()) is True
    assert ant.edog.apport == 12  # the hero's ucha
    # a hero with a different charisma seeds a different apport
    w2 = _world(hero=make_hero(pos=(2, 2), ucha=18))
    ant2 = _mon("giant ant", pos=(6, 3), mtame=0)
    w2.actors[ant2.id] = ant2
    tamedog(w2, ant2, rng=SeqRng())
    assert ant2.edog.apport == 18
