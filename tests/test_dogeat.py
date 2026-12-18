"""Tests for the dog_eat wave (Wave 82): core.dogmove's dog_eat (src/
dogmove.c 216-347) -- the FULL pet-eat function that replaces the
Wave-78 `_m_consume_pet_food` stand-in -- plus the `Edog.dropdist` /
`Edog.droptime` drop memory (dogmove.c 425-426's writer, 320-321's
reader) and the initedog seeds (dog.c 57-59).  (The edog fields live
in `Monster.edog` since PLAN-MONSTER-SPLIT.md Phase 1.)

C ground truth: a pet that eats moves its hunger clock forward, clears
the confusion, repays the starvation debt, halves a flee timer, grows
its tameness below 20, eats ONE unit of a food stack, prints the
cansee-gated "eats" line (the tunnels "digs in" variant), SPITS a
rustproof item out (the item SURVIVES -- the consume is in C's ELSE)
and raises its fetch skill on a hero-dropped dogfood (the invlet
reward arm, `apport += 200 / (dropdist + moves - droptime)` with the
`<= 0 -> 1` clamp).

Draw discipline (C's order): dog_eat itself draws NOTHING between
230-313; the ONLY die is the reward arm's `dogfood` lottery (C 317 --
the `obj_resists(0, 95)` die, SPENT UNCONDITIONALLY before the
invlet test).  A preset of 99 does NOT resist (99 < 0 is false), so
the food arms run.  The eat path through `dog_invent` spends TWO dice
(the eat arm's own gate, C 437, + the reward arm); through
`dog_move`'s walk-onto tail THREE (the goal scan / candidate scan +
the eat arm's gate + the reward arm).
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import dogmove, monmove
from core.events import MessageEvent
from core.monst import MONS, PM_NAMES
from core.objects import O
from core.types import Item, Monster, TerrainType, Tile


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_dogmove _mon shape).
    The pet fixtures that carry an item ALSO set `apport` (the
    hungrytime-0 fixture lesson's mirror)."""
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


def _pet_resisting_poison(kind: str, **kw) -> Monster:
    """A pet whose ROW carries MR_POISON (the dataclasses.replace shape
    -- the row is frozen; mnum / mdata must be set TOGETHER, the
    test_polymorph module-docstring rule).  The polyfood corpse pins
    need it: the genetic engineer row carries M1_POIS too (C 1087's
    own row), so C 1073-1074's `poisonous && !resists_poison` POISON
    arm fires FIRST unless the eater resists."""
    import dataclasses

    from core.monst_defs import MR_POISON

    ptr = dataclasses.replace(_row(kind), mresists=_row(kind).mresists | MR_POISON)
    mon = _mon(kind, **kw)
    mon.mnum = ptr.pmidx
    mon.mdata = ptr
    return mon


def _typed(w, i, otyp: int, pos, quan=1, corpsenm=None) -> Item:
    """A real-OBJECTS-row floor item (the test_dogmove typed() shape)."""
    from core.mkobj import coarse_otype
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    it = Item(
        id=f"e_{i}",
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


def _world(monsters=(), items=(), traps=(), hero=None, map_=None):
    w = make_world(
        map=map_ or make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
        traps=traps,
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
# the bookkeeping half (C: dogmove.c 230-250)
# ------------------------------------------------------------


def test_eat_halves_the_flee_timer():
    """C 247-248: `if (mtmp->mflee && mtmp->mfleetim > 1)
    mtmp->mfleetim /= 2;` -- a fleeing pet that eats runs for HALF as
    long.  mfleetim 10 -> 5.  DRAW-FREE apart from the reward-arm
    lottery (preset 99)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", mflee=1, mfleetim=10)
    w.actors[dog.id] = dog
    _fill_sight(w)
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    dogmove.dog_eat(w, dog, carrot, 8, 4, SeqRng(99))
    assert dog.mfleetim == 5


def test_eat_leaves_a_fleetim_of_one_alone():
    """C 248's `> 1` gate: a fleetime of 1 is NOT halved (C's integer
    division would floor it to 0 -- an untimed flee stays untimed)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", mflee=1, mfleetim=1)
    w.actors[dog.id] = dog
    _fill_sight(w)
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    dogmove.dog_eat(w, dog, carrot, 8, 4, SeqRng(99))
    assert dog.mfleetim == 1


def test_eat_tameness_guard_keeps_an_untamed_monster_at_zero():
    """The port's Wave-78 truthy guard: `if (mon.mtame and mon.mtame <
    20)` -- an UNTAMED monster (mtame 0) never grows.  C's bare
    `if (mtmp->mtame < 20) mtmp->mtame++;` WOULD write 1 (C's eat
    sites are pet-only, so the divergence is unobservable in C)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", mtame=0)
    w.actors[dog.id] = dog
    _fill_sight(w)
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    dogmove.dog_eat(w, dog, carrot, 8, 4, SeqRng(99))
    assert dog.mtame == 0


# ------------------------------------------------------------
# the stack split (C: dogmove.c 262-263)
# ------------------------------------------------------------


def test_eat_eats_one_of_a_food_stack():
    """C 262-263: `if (obj->quan > 1 && obj->oclass == FOOD_CLASS)
    obj = splitobj(obj, 1L);` -- a food stack is eaten ONE at a time:
    the pet eats 1, the parent keeps quan-1.  Two carrots -> the eaten
    unit is gone, the stack drops to 1."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    stack = _typed(w, 1, int(O.CARROT), (8, 4), quan=2)
    # TWO reward-arm lotteries?  NO: the eat arm's gate is NOT here
    # (a direct dog_eat call) -- the split keeps the parent, the child
    # (quan 1) is the eaten one; the reward arm runs on the CHILD (one
    # lottery, preset 99).
    events, died = dogmove.dog_eat(w, dog, stack, 8, 4, SeqRng(99))
    assert not died
    assert stack.quan == 1  # the parent lost the eaten unit
    # the child (the eaten unit) is gone (the consume deleted it)
    assert w.split_child is not None and w.split_child not in w.items


# ------------------------------------------------------------
# the message ladder (C: dogmove.c 266-297)
# ------------------------------------------------------------


def test_eat_line_is_the_c_shape():
    """C 289-292: pline_mon(mtmp, "%s eats %s.", noit_Monnam(mtmp),
    obj_name) -- the port's shape is "The <name> eats <item>." (the
    standing noit / item-name divergences)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    events, died = dogmove.dog_eat(w, dog, carrot, 8, 4, SeqRng(99))
    assert not died
    assert "The Dog eats carrot." in _texts(events)


def test_eat_is_silent_out_of_sight():
    """C 274-297: the whole ladder is cansee-gated -- a pet eating in
    an UNSEEN square prints NOTHING (the old stand-in's `wasseen or
    can_see` head printed on the caller's pre-read; C reads the sight
    itself).  No vision at all: no line."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    # NO _fill_sight: the hero sees nothing
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    events, died = dogmove.dog_eat(w, dog, carrot, 8, 4, SeqRng(99))
    assert not died
    assert [t for t in _texts(events) if "eats" in t] == []
    assert carrot.id not in w.items  # eaten anyway


def test_eat_on_a_pool_square_prints_nothing():
    """C 266-268: `if (is_pool(mtmp->mx, mtmp->my) && !Underwater) {
    /* Don't print obj */ }` -- a pet eating in water prints NO eat
    line (C's own TODO: the sea monster reveal stays)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    # the dog's square becomes water
    w.map.tiles[4][8] = Tile(typ=TerrainType.POOL)
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    events, died = dogmove.dog_eat(w, dog, carrot, 8, 4, SeqRng(99))
    assert not died
    assert [t for t in _texts(events) if "eats" in t] == []
    assert carrot.id not in w.items  # eaten anyway


def test_eat_a_tunneling_pet_digs_in():
    """C 286-287: `if (tunnels(mtmp->data)) pline_mon(mtmp, "%s digs
    in.", noit_Monnam(mtmp));` -- a tunneler's eat line is "digs in"
    (the rock mole row carries M1_TUNNEL)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    mole = _mon("rock mole", apport=12)
    w.actors[mole.id] = mole
    _fill_sight(w)
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    events, died = dogmove.dog_eat(w, mole, carrot, 8, 4, SeqRng(99))
    assert not died
    assert "The Rock mole digs in." in _texts(events)


# ------------------------------------------------------------
# the rust-monster spit-out arm (C: dogmove.c 302-313)
# ------------------------------------------------------------


def test_eat_rust_monster_spits_oerodeproof_and_survives_it():
    """C 302-313: a rust monster that eats a rustproof (oerodeproof)
    item SPITS it out -- the item SURVIVES (C's consume is in the
    ELSE), the rustproofing is GONE (`oerodeproof = 0`), the "spits
    ... out in disgust!" line is spoken.  The `mstun = 1` write is a
    named skip (no monster-stun field).  Draws: NO reward-arm lottery
    (the spit-out arm's ELSE never runs -- C 315's arm is inside the
    ELSE)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    rust = _mon("rust monster", apport=12)
    w.actors[rust.id] = rust
    _fill_sight(w)
    # a rustproof food item: the carrot row is not rustprone, but the
    # arm reads Item.oerodeproof directly (C 302's test)
    sword = _typed(w, 1, int(O.CARROT), (8, 4))
    sword.oerodeproof = True
    # EMPTY SeqRng: the spit-out arm spends NO die (the reward arm is
    # in the ELSE)
    events, died = dogmove.dog_eat(w, rust, sword, 8, 4, SeqRng())
    assert not died
    assert sword.id in w.items  # the item SURVIVES
    assert sword.oerodeproof is False  # the rustproofing is gone
    assert "The Rust monster spits carrot out in disgust!" in _texts(events)


def test_eat_rust_monster_eats_a_non_oerodeproof_item():
    """C 302's `oerodeproof` gate: a NON-rustproof item takes the ELSE
    -- the reward-arm lottery runs (the empty-SeqRng tripwire would
    fire) and the consume deletes the item."""
    w = _world(hero=make_hero(pos=(2, 2)))
    rust = _mon("rust monster", apport=12)
    w.actors[rust.id] = rust
    _fill_sight(w)
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    events, died = dogmove.dog_eat(w, rust, carrot, 8, 4, SeqRng(99))
    assert not died
    assert carrot.id not in w.items  # consumed


# ------------------------------------------------------------
# the DOGFOOD reward arm (C: dogmove.c 315-333)
# ------------------------------------------------------------


def test_eat_hero_dropped_dogfood_raises_apport():
    """C 317-321: `if (dogfood(mtmp, obj) == DOGFOOD && obj->invlet)
    edog->apport += 200 / (dropdist + moves - droptime);` -- a
    dogfood-ranked item WITH an invlet (the hero dropped / threw it)
    raises the pet's fetch skill.  The fixture: dropdist 5, droptime
    100, turn 100 -> 200 // (5 + 100 - 100) = 40; apport 12 -> 52.
    Draws: the reward arm's dogfood lottery (preset 99: no resist).
    RE-GROUNDED in the typed-food-rows wave: the fixture food is a
    MEATBALL (C 1059-1064: DOGFOOD for a carnivore) -- the carrot is
    MANFOOD for a plain carnivore now (C 1101-1102) and would NOT
    rank DOGFOOD."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", apport=12, dropdist=5, droptime=100)
    w.actors[dog.id] = dog
    _fill_sight(w)
    w.turn = 100
    meatball = _typed(w, 1, int(O.MEATBALL), (8, 4))
    meatball.invlet = "a"  # the hero-dropped / thrown marker (C 317)
    events, died = dogmove.dog_eat(w, dog, meatball, 8, 4, SeqRng(99))
    assert not died
    assert dog.edog.apport == 52  # 12 + 200 // 5


def test_eat_hero_dropped_food_without_invlet_is_no_reward():
    """C 317's `obj->invlet` gate: a floor item WITHOUT an invlet (the
    hero never carried it -- C's "we know the player had it if invlet
    is set" comment) is NOT a reward: no apport growth.  The lottery
    is still SPENT (C's short-circuit order: dogfood runs FIRST)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", apport=12, dropdist=5, droptime=100)
    w.actors[dog.id] = dog
    _fill_sight(w)
    w.turn = 100
    carrot = _typed(w, 1, int(O.CARROT), (8, 4))
    # invlet stays "" (the default)
    events, died = dogmove.dog_eat(w, dog, carrot, 8, 4, SeqRng(99))
    assert not died
    assert dog.edog.apport == 12  # no reward


def test_eat_reward_apport_clamps_at_one():
    """C 322-332: `if (edog->apport <= 0) { impossible(...);
    edog->apport = 1; }` -- the port's clamp: a negative reward (an
    oversized divisor term) cannot drive the skill to 0 or below."""
    w = _world(hero=make_hero(pos=(2, 2)))
    # dropdist 0 + turn 0 - droptime 0 -> 200 // 0 would raise; the
    # clamp arm is unreachable with a POSITIVE bonus, so the fixture
    # drives the divisor NEGATIVE: dropdist 0, droptime 1000, turn 0
    # -> 200 // (0 + 0 - 1000) = 200 // -1000 = 0 in C (truncation
    # toward zero) -- apport stays, no growth.  The clamp fires only
    # when the bonus is NEGATIVE, which C's table cannot produce;
    # the port's clamp is pinned through the direct field instead.
    dog = _mon("dog", apport=1, dropdist=0, droptime=1000)
    w.actors[dog.id] = dog
    _fill_sight(w)
    w.turn = 0
    # RE-GROUNDED in the typed-food-rows wave: a MEATBALL (DOGFOOD for
    # a carnivore, C 1059-1064) so the reward arm actually runs -- the
    # carrot is MANFOOD now (C 1101-1102) and would skip it
    meatball = _typed(w, 1, int(O.MEATBALL), (8, 4))
    meatball.invlet = "a"
    events, died = dogmove.dog_eat(w, dog, meatball, 8, 4, SeqRng(99))
    assert not died
    # 200 // -1000 truncates toward zero in Python too (-1 // ... no:
    # 200 // -1000 == -1 in Python -- FLOOR division).  C truncates:
    # the port's `//` is C's `(int)(200L / ...)` only for the positive
    # side.  The C-faithful reading: the bonus is 0 (C) / -1 (port);
    # either way apport stays <= 1 and the clamp keeps it at 1.
    assert dog.edog.apport == 1


# ------------------------------------------------------------
# the drop memory writers (C: dogmove.c 425-426, dog.c 57-59)
# ------------------------------------------------------------


def test_drop_arm_records_the_drop_memory():
    """C 425-426: `edog->dropdist = udist; edog->droptime =
    svm.moves;` -- the drop arm records the drop (the reward arm's
    divisor memory).  The dog_invent drop arm runs on a carrying pet:
    presets [0, 0] (the drop gate's `!rn2(udist+1)` short-circuits,
    the `rn2(10) < apport` coin fires)."""
    from conftest import equip

    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    sword = _typed(w, 1, int(O.DAGGER), (8, 4))
    equip(w, dog, sword)
    w.turn = 42
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(0, 0))
    assert j == 0  # dropped, not eaten / fetched
    assert dog.edog.dropdist == 5  # the udist the drop arm saw
    assert dog.edog.droptime == 42  # the turn of the drop


def test_taming_seeds_the_drop_memory():
    """C 57-59 (initedog's everything half): `meating = 0`,
    `droptime = 0`, `dropdist = 10000` -- a freshly tamed pet's drop
    memory is reset (a re-tamed pet's stale memory does not survive).
    The port's dataclass defaults ARE these seeds; tamedog writes them
    anyway."""
    from core.tame import tamedog

    w = _world()
    w.turn = 50
    # a FRESH (untamed) pet: the 1257-1263 extension arm runs
    # (initedog's everything half); an already-tame-below-10 fixture
    # would take C 1228-1237's FALSE arm instead
    dog = _mon("dog", pos=(6, 3), mtame=0, dropdist=3, droptime=99, meating=4)
    w.actors[dog.id] = dog
    tamedog(w, dog, rng=SeqRng())
    assert dog.edog.dropdist == 10000
    assert dog.edog.droptime == 0
    assert dog.meating == 0


# ------------------------------------------------------------
# the eat path through dog_invent / dog_move (the draw streams)
# ------------------------------------------------------------


def test_dog_invent_eat_arm_spends_two_lotteries():
    """C 437 + 317: the eat arm's `dogfood` gate AND dog_eat's
    reward-arm `dogfood` -- TWO obj_resists dice on the eat path
    (the empty-SeqRng tripwire would fire on the second).  RE-GROUNDED
    in the typed-food-rows wave: the fixture food is a MEATBALL (C
    1059-1064: DOGFOOD for a carnivore) -- the carrot is MANFOOD for a
    plain carnivore now (C 1101-1102) and fails the eat gate."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", apport=12)
    w.actors[dog.id] = dog
    _fill_sight(w)
    meatball = _typed(w, 1, int(O.MEATBALL), (8, 4))
    j, events = dogmove.dog_invent(w, dog, 5, SeqRng(99, 99))
    assert j == 1
    assert meatball.id not in w.items


def test_dog_move_walk_onto_tail_spends_three_lotteries():
    """C 1216-1236's eat-and-move arm through the FULL path: the goal
    scan's lottery + the eat arm's candidate lottery + dog_eat's
    reward-arm lottery -- THREE dice, and the eat line is C's shape.
    The _WalkRng's maximum draws make the selection deterministic (the
    food square is the nearest toward the hero's side).  RE-GROUNDED in
    the typed-food-rows wave: the fixture food is a MEATBALL (C
    1059-1064: DOGFOOD for a carnivore) -- the carrot is MANFOOD for a
    plain carnivore now (C 1101-1102) and fails BOTH the goal rank
    (C 545's `otyp < MANFOOD`) and the eat-and-move arm's `otyp <
    MANFOOD` gate (C 1223)."""
    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _mon("dog", pos=(8, 4), mtame=1)
    w.actors[dog.id] = dog
    _fill_sight(w)
    meatball = _typed(w, 1, int(O.MEATBALL), (9, 4))
    mmoved, events = monmove.mmove(w, dog, _WalkRng())
    assert mmoved == monmove.MMOVE_MOVED
    assert dog.pos == (9, 4)  # the food square
    assert "The Dog eats meatball." in _texts(events)
    assert meatball.id not in w.items


# ------------------------------------------------------------
# the dogfood polyfood MANFOOD arm (C: dog.c 1076-1079; the
# polymorph wave's phase-E per-module arm, Wave 139)
# ------------------------------------------------------------


def test_polyfood_corpse_is_manfood_for_a_non_starving_pet():
    """C 1076-1079: `else if (polyfood(obj) && mon->mtame > 1 &&
    !starving) return MANFOOD;` -- a pet that has eaten at least twice
    (mtame > 1, C's "abused" half) CONSIDERS a polyfood corpse even
    though it is neither vegan nor its own race (the genetic-engineer
    corpse is M1_HUMANOID -- the generic CADAVER arm would answer
    otherwise for a carnivore).  The fixture is the SAME corpse row
    the Wave-137/138 m_consume_obj cham pins use (the port's table
    carries exactly ONE AD_POLY row -- the genetic engineer, row 211;
    `_polyfood`'s AD_POLY-row approximation, mon.c 1421's predicate).
    The starving disjunct: a starved pet (mhpmax_penalty > 0) skips
    the arm and falls to the generic CADAVER (C 1088-1089) -- C's own
    comment says a starving pet "will consider it for a chance to
    become more powerful" through the OTHER arms.  Draws: ONE
    obj_resists die each (the lottery; 99: no resist)."""
    w = _world()
    # the eater RESISTS poison (the row's MR_POISON): C 1073-1074's
    # `poisonous(fptr) && !resists_poison(mon)` POISON arm must stay
    # quiet -- the genetic engineer row carries M1_POIS too (the same
    # row's AD_POLY attack is what polyfood reads)
    dog = _pet_resisting_poison("dog", mtame=2)
    corpse = _typed(
        w, 1, int(O.CORPSE), (8, 5), corpsenm=PM_NAMES.index("genetic engineer")
    )
    assert dogmove.dogfood(w, dog, corpse, SeqRng(99)) == dogmove.MANFOOD
    # a fresh pet (mtame == 1, C's gate is STRICTLY greater) falls
    # through to the generic corpse arm
    fresh = _pet_resisting_poison("dog", mtame=1)
    assert dogmove.dogfood(w, fresh, corpse, SeqRng(99)) == dogmove.CADAVER
    # a starving pet skips the arm too (the generic arm: CADAVER)
    starving = _pet_resisting_poison("dog", mtame=2, mhpmax_penalty=2)
    assert dogmove.dogfood(w, starving, corpse, SeqRng(99)) == dogmove.CADAVER


def test_eat_polyfood_corpse_chams_the_pet():
    """The end-to-end Wave-139 shape: a dog (mtame 2) eats a polyfood
    corpse through `dog_eat` -- the reward-arm lottery ranks it
    MANFOOD (dog.c 1078), the DOGFOOD reward arm stays quiet (the
    invlet gate), and the consume's `_m_consume_obj` delegate (C 343 --
    the Wave-137 GATED-DELEGATE arm) CHAMs the pet into the flat
    band's first pick (the giant ant, preset 0 -- the same fixture
    fact as test_meat's cham pins).  The hero SEES the pet (the
    _fill_sight + IN_SIGHT recipe), so C's `vis ? NC_SHOW_MSG :
    NO_NC_FLAGS` (mon.c 1414 / 1430) carries the "turns into a
    giant ant!" line.  Draws: the reward lottery (99), the pick (0),
    the ant's HP recompute (m_lev 0 -> the d(4,8) floor roll: 1, then
    the all-ones boost -> 2; the fraction cap keeps the pet alive --
    the extra presets are the newmonhp die's shape)."""
    from core.monst_defs import PM_GIANT_ANT
    from core.vision import IN_SIGHT

    w = _world(hero=make_hero(pos=(8, 2), hp=25))
    _fill_sight(w)
    # the hero's IN_SIGHT view at the pet's square: the cham's
    # canseemon read (mon.c 1414) sees the pet
    w.vision.could_see[w.hero.pos[1]][w.hero.pos[0]] |= IN_SIGHT
    dog = _pet_resisting_poison("dog", mtame=2)
    w.actors[dog.id] = dog
    corpse = _typed(
        w, 1, int(O.CORPSE), (8, 4), corpsenm=PM_NAMES.index("genetic engineer")
    )
    events, died = dogmove.dog_eat(w, dog, corpse, 8, 4, SeqRng(99, 0, 1, 0, 1, 0, 1))
    # the cham lands: newcham's HP recompute rolls the ant's d(m_lev, 8)
    # (the m_lev-0 boost makes max_hp 2) and the fraction cap (the
    # pet's full 8 over its old full 8) scales it to 2 -- the pet
    # SURVIVES (the test_meat cham pin's shape).  The death-break is
    # the same C 346 re-read the Wave-137/138 meatobj pins read through
    # `res` (the port's dog_eat returns it as `died`); the cham is the
    # ONLY observable that survives the arm-neuter mutation (a
    # neutered pet never cham's -- the mnum assert is the tripwire)
    assert not died
    assert corpse.id not in w.items  # consumed
    assert dog.mnum == PM_GIANT_ANT  # the cham landed
    assert dog.name == "giant ant"  # newcham's rename
    # the in-sight cham carries C's NC_SHOW_MSG line (the Wave-137/138
    # in-sight shape -- the NO_NC_FLAGS refusal twin below is the
    # out-of-sight fixture)
    assert any("turns into a giant ant" in t for t in _texts(events))


def test_eat_polyfood_corpse_genocided_pick_refuses_silently():
    """The refusal twin (the Wave-137 DRAW-FREE-stream shape -- the
    leftover-preset form SURVIVED that wave's neuter): the WHOLE band
    is genocided, so the consume's `can_polymorph` gate refuses BEFORE
    the pick draw -- the ONE-preset stream (the reward lottery only)
    is the tripwire: a cham would spend the pick + HP draws and
    IndexError.  The port's pick walk reads polyok only (NOT the
    G_GENOD flag -- the Wave-137 lesson), so the genocide must cover
    the whole band (range(0, 331))."""
    from core.monst_defs import G_GENOD

    w = _world(hero=make_hero(pos=(2, 2)))
    dog = _pet_resisting_poison("dog", mtame=2)
    w.actors[dog.id] = dog
    for mndx in range(0, 331):
        w.mon_state.mvitals[mndx].mvflags |= int(G_GENOD)
    corpse = _typed(
        w, 1, int(O.CORPSE), (8, 4), corpsenm=PM_NAMES.index("genetic engineer")
    )
    events, died = dogmove.dog_eat(w, dog, corpse, 8, 4, SeqRng(99))
    assert not died
    assert dog.mnum == dog.mdata.pmidx  # the refusal: the form stands
    assert not any("turns into" in t for t in _texts(events))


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
