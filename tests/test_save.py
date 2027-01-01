"""PLAN-SAVE-RESTORE phases A, B and E: the save record, the API,
the save-safety guard and the regression suite.

The pins here are the contract of ``core/save.py``: the round trip
on a stepped world, the restored rng continuing the stream, the
version refusal, the dropped prompt callables and the
``SaveRefused`` type (phase A); the occupation refusal, pinned as
a refusal with the same save succeeding once the occupation ends,
the loud ``SaveRefused`` for other unpicklable state, and the
no-live-generator tripwire over a restored world (phase B); and
the phase E regression pins -- the same-next-events headline (both
halves ``step()`` on the same command and agree), the round trip
over the timed-intrinsic and track state, and both rng kinds
(``core.rnd.Rng`` and the demo ``random.Random``).
"""

import pickle
import random
import types

import pytest

from core.commands import MoveCommand, WaitCommand
from core.occupation import start_occupation
from core.objects import Prop
from core.props import set_timeout
from core.rnd import Rng
from core.save import SAVE_VERSION, SaveGame, SaveRefused, restore_game, save_game
from core.step import step
from core.timeout import start_timer
from core.types import (
    Dungeon,
    GetposState,
    Item,
    ObjectType,
    TimerFunc,
    TimerKind,
    you,
)
from core.vision import vision_recalc
from conftest import make_hero, make_map, make_monster, make_world


def _map_signature(m):
    """The observable content of a ``Map`` (it is not a dataclass).

    Tiles are dataclasses, so their grid compares by value; the
    sight arrays, flags and room records compare field by field
    (``Room`` is not a dataclass either).
    """
    return (
        m.tiles,
        m.viz_clear,
        m.left_ptrs,
        m.right_ptrs,
        m.vision_initialized,
        m.flags,
        [tuple(sorted(vars(room).items())) for room in m.rooms],
        [tuple(sorted(vars(room).items())) for room in m.subrooms],
        m.doors,
        m.exclusions,
        m.lregions,
        m.updest,
        m.dndest,
        m.updest_nogo,
        m.dndest_nogo,
        m.inv_pos,
    )


def _stepped_world():
    """A world with a hero, two monsters and two items, stepped three
    turns with a real ``Rng`` so the state is no longer fresh.

    The hero walks east into the goblin's square and waits; the
    goblin and orc take their monster turns, a timer is running, and
    the hero's view is recalculated -- so the round trip is pinned
    on state a pickle of a fresh ``make_world()`` would not prove.
    """
    hero = make_hero(pos=(6, 4))
    goblin = make_monster("goblin", pos=(8, 4))
    orc = make_monster("orc", pos=(9, 4))
    items = [
        Item(id="food_0", otype=ObjectType.FOOD, name="food ration", pos=(6, 5)),
        Item(
            id="sword_0",
            otype=ObjectType.WEAPON,
            name="short sword",
            pos=(7, 5),
        ),
    ]
    world = make_world(hero=hero, monsters=[goblin, orc], items=items)
    world.levels[2] = make_map()
    world.dungeons = [Dungeon(name="The Dungeons of Doom")]
    rng = Rng(b"save-phase-a")
    step(world, MoveCommand(dx=1, dy=0), rng)
    step(world, MoveCommand(dx=1, dy=0), rng)
    step(world, WaitCommand(), rng)
    start_timer(world, 10, TimerKind.GLOBAL, TimerFunc.MELT_ICE_AWAY)
    vision_recalc(world)
    return world, rng


def test_round_trip_on_a_stepped_world():
    """Pin: a stepped world and its rng restore equal to the originals.

    The restored world must match on ``turn``, the actors, the items,
    ``levels``, ``dungeons``, ``timers``, ``obj_tables`` and
    ``vision`` (by ``==`` where the structure supports it, per-field
    otherwise), and ``save_game`` must return bytes.
    """
    world, rng = _stepped_world()
    blob = save_game(world, rng)
    assert isinstance(blob, bytes)
    restored, restored_rng = restore_game(blob)
    assert restored.turn == world.turn
    assert restored.actors == world.actors
    assert restored.items == world.items
    assert set(restored.levels) == set(world.levels)
    for lev, parked in world.levels.items():
        assert _map_signature(restored.levels[lev]) == _map_signature(parked)
    assert restored.dungeons == world.dungeons
    assert restored.timers == world.timers
    assert _map_signature(restored.map) == _map_signature(world.map)
    assert restored.obj_tables.name_known == world.obj_tables.name_known
    assert restored.obj_tables.encountered == world.obj_tables.encountered
    assert restored.obj_tables.uname == world.obj_tables.uname
    assert restored.obj_tables.names == world.obj_tables.names
    assert restored.obj_tables.disco == world.obj_tables.disco
    assert restored.obj_tables.descr == world.obj_tables.descr
    assert restored.obj_tables.color == world.obj_tables.color
    assert restored.obj_tables.material == world.obj_tables.material
    assert restored.obj_tables.prob == world.obj_tables.prob
    assert restored.obj_tables.bases == world.obj_tables.bases
    assert restored.obj_tables.discosort == world.obj_tables.discosort
    assert restored.vision == world.vision
    assert isinstance(restored_rng, Rng)


def test_restored_rng_continues_the_stream():
    """Pin: the restored rng is a real ``Rng`` and continues the stream.

    The restored rng and the original, drawn from copies of the same
    post-step state, produce identical ``rn2`` / ``rnd`` sequences --
    a load never re-seeds.
    """
    world, rng = _stepped_world()
    restored, restored_rng = restore_game(save_game(world, rng))
    assert isinstance(restored_rng, Rng)
    original_draws = [rng.rn2(1000), rng.rnd(6), rng.rn2(37)]
    restored_draws = [restored_rng.rn2(1000), restored_rng.rnd(6), restored_rng.rn2(37)]
    assert restored_draws == original_draws


def test_version_mismatch_raises():
    """Pin: a record with a wrong version is refused with ``ValueError``.

    The error message names both the blob's version and
    ``SAVE_VERSION``, and ``restore_game`` never loads a half-shaped
    record.
    """
    world, rng = _stepped_world()
    blob = pickle.dumps(SaveGame(version=SAVE_VERSION + 1, world=world, rng=rng))
    with pytest.raises(ValueError) as excinfo:
        restore_game(blob)
    assert str(SAVE_VERSION + 1) in str(excinfo.value)
    assert str(SAVE_VERSION) in str(excinfo.value)


def test_prompt_callables_are_dropped():
    """Pin: prompt-scoped callables are dropped, not relied on.

    A world whose ``getpos_state`` carries ``getvalid`` / ``hilitefunc``
    lambdas restores with a clean ``GetposState()`` (both ``None``),
    and the save did not mutate the caller's world.
    """
    world, rng = _stepped_world()

    def getvalid(x, y):
        return True

    def hilitefunc(ok):
        return None

    world.getpos_state.getvalid = getvalid
    world.getpos_state.hilitefunc = hilitefunc
    restored, _restored_rng = restore_game(save_game(world, rng))
    assert isinstance(restored.getpos_state, GetposState)
    assert restored.getpos_state.getvalid is None
    assert restored.getpos_state.hilitefunc is None
    assert world.getpos_state.getvalid is getvalid
    assert world.getpos_state.hilitefunc is hilitefunc


def test_save_refused_is_a_message_carrying_exception():
    """Pin: ``SaveRefused`` is an ``Exception`` carrying its message.

    Phase B raises it -- the occupation refusal and the loud
    refusal of other unpicklable state -- and this pin contracts
    the type and the message it carries.
    """
    exc = SaveRefused("You cannot save the game while you are eating.")
    assert isinstance(exc, Exception)
    assert str(exc) == "You cannot save the game while you are eating."


def _occupation_gen():
    """A live occupation generator, primed like a command turn would.

    One ``rng = yield`` round, returning completion events; the live
    frame is exactly what a pickle cannot carry.
    """

    def _rounds():
        yield []
        return []

    gen = _rounds()
    next(gen)
    return gen


def _find_generators(root, seen=None):
    """The paths in the object graph rooted at ``root`` holding a
    live generator, or ``[]`` if there is none.

    Recursive, with a ``seen`` id-set so shared and cyclic state is
    visited once; modules, types and callables are skipped (their
    ``__dict__`` is not state the save owns).  Paths are kept short
    and facts collected, so a failure reports names, not reprs.
    """
    if seen is None:
        seen = set()
    if id(root) in seen:
        return []
    seen.add(id(root))
    if isinstance(root, types.GeneratorType):
        return ["<generator>"]
    if isinstance(root, types.ModuleType) or isinstance(root, type):
        return []
    if callable(root):
        return []
    found = []
    if isinstance(root, dict):
        for key, value in root.items():
            for hit in _find_generators(value, seen):
                found.append(f"{key}.{hit}")
    elif isinstance(root, (list, tuple, set, frozenset)):
        for index, value in enumerate(root):
            for hit in _find_generators(value, seen):
                found.append(f"[{index}].{hit}")
    elif hasattr(root, "__dict__"):
        for name, value in vars(root).items():
            for hit in _find_generators(value, seen):
                found.append(f"{name}.{hit}")
    return found


def test_save_refuses_while_an_occupation_is_running():
    """Pin: a mid-occupation save refuses, naming the task.

    A real live-generator occupation (``start_occupation``, as the
    eating system installs it) makes ``save_game`` raise
    ``SaveRefused`` with the exact message, producing no blob and
    leaving the world -- occupation included -- untouched.
    """
    world, rng = _stepped_world()
    start_occupation(world, _occupation_gen(), "eating the food ration")
    assert world.occupation is not None
    before = world.occupation
    with pytest.raises(SaveRefused) as excinfo:
        save_game(world, rng)
    assert str(excinfo.value) == (
        "You cannot save the game while you are eating the food ration."
    )
    assert world.occupation is before
    assert world.occupation.text == "eating the food ration"


def test_save_succeeds_once_the_occupation_ends():
    """Pin: the same save succeeds once the occupation has ended.

    Clearing ``world.occupation`` (as ``run_occupation`` /
    ``stop_occupation`` do on completion / interruption) restores the
    plain round trip -- the refusal is about the live generator, not
    about the world that ran the task.
    """
    world, rng = _stepped_world()
    start_occupation(world, _occupation_gen(), "eating the food ration")
    world.occupation = None
    blob = save_game(world, rng)
    assert isinstance(blob, bytes)
    restored, restored_rng = restore_game(blob)
    assert restored.turn == world.turn
    assert restored.actors == world.actors
    assert restored.occupation is None
    assert isinstance(restored_rng, Rng)


def test_unpicklable_state_is_a_save_refused_not_a_traceback():
    """Pin: other unpicklable state is a loud ``SaveRefused``.

    A live generator parked on the world as ``extras`` (no occupation
    running) must not let the plain ``TypeError`` escape: the message
    starts with ``"cannot save:"`` and names the offending field and
    its type, and the world is left unmutated.
    """
    world, rng = _stepped_world()
    assert world.occupation is None
    world.extras = (i for i in range(3))
    with pytest.raises(SaveRefused) as excinfo:
        save_game(world, rng)
    message = str(excinfo.value)
    assert message.startswith("cannot save:")
    assert "extras" in message
    assert "generator" in message
    assert isinstance(world.extras, types.GeneratorType)


def test_no_live_generator_anywhere_in_a_restored_world():
    """Pin: a restored world carries no live generator anywhere.

    The tripwire over the whole restored object graph (recursive,
    cycle-safe, modules / types / callables skipped): a future system
    parking a generator on the world must surface here, not as a
    silently under-saved game.
    """
    world, rng = _stepped_world()
    restored, _restored_rng = restore_game(save_game(world, rng))
    facts = _find_generators(restored)
    assert not facts, str(facts)


def test_same_next_events_after_restore():
    """Pin: a restored world and rng produce the same next events.

    The headline phase E pin: save a stepped world, restore it,
    then step both halves with the same command (a WaitCommand)
    and the event lists must be equal, the two worlds must agree
    afterwards (turn, hero position, actors) and the two rngs
    must still agree on a following draw -- proof the rng rode
    along and a load never re-seeds.
    """
    world, rng = _stepped_world()
    restored, restored_rng = restore_game(save_game(world, rng))
    original_events = step(world, WaitCommand(), rng)
    restored_events = step(restored, WaitCommand(), restored_rng)
    facts = []
    if original_events != restored_events:
        facts.append("events differ")
    if restored.turn != world.turn:
        facts.append("turn differs")
    if restored.hero.pos != world.hero.pos:
        facts.append("hero position differs")
    if restored.actors != world.actors:
        facts.append("actors differ")
    if restored_rng.rn2(1000) != rng.rn2(1000):
        facts.append("rng draw differs")
    assert not facts, str(facts)


def test_round_trip_covers_prop_timers_and_track():
    """Pin: the round trip covers timed intrinsics and track state.

    The stepped world is given property timers through
    core.props.set_timeout and track state (world.utrack / utpnt
    and Monster.mtrack) before the save, so the equality checks
    are non-vacuous -- an empty dict or list would compare equal
    trivially.  The plan phase E text named ultrack, which does
    not exist in this tree: the hero track is World.utrack (with
    World.utpnt) and the per-monster track is Monster.mtrack.
    """
    world, rng = _stepped_world()
    set_timeout(world, world.hero, Prop.INVIS, 17)
    set_timeout(world, world.hero, Prop.FAST, 42)
    set_timeout(world, world.hero, Prop.SEE_INVIS, 9)
    assert you(world.hero).prop_timers == {
        Prop.INVIS: 17,
        Prop.FAST: 42,
        Prop.SEE_INVIS: 9,
    }
    goblin = world.actors["goblin_0"]
    goblin.mtrack = [(8, 4), (7, 4)]
    assert goblin.mtrack
    assert world.utrack
    restored, _restored_rng = restore_game(save_game(world, rng))
    assert you(restored.hero).prop_timers == you(world.hero).prop_timers
    assert restored.utrack == world.utrack
    assert restored.utpnt == world.utpnt
    for actor_id, actor in world.actors.items():
        assert restored.actors[actor_id].mtrack == actor.mtrack


def test_both_rng_kinds_round_trip():
    """Pin: both rng kinds round trip and continue their streams.

    The game stream (core.rnd.Rng) and the demo stream
    (random.Random(42)) both ride the save record.  The demo rng
    is advanced before the save, so the restored stream must
    continue from the post-save position, not restart at 42.
    """
    world, _rng = _stepped_world()
    demo = random.Random(42)
    demo.random()
    demo.randint(1, 100)
    restored, restored_demo = restore_game(save_game(world, demo))
    assert isinstance(restored_demo, random.Random)
    assert restored.turn == world.turn
    original_draws = [demo.random() for _ in range(3)]
    restored_draws = [restored_demo.random() for _ in range(3)]
    game_world, game_rng = _stepped_world()
    _restored_game, restored_rng = restore_game(save_game(game_world, game_rng))
    assert isinstance(restored_rng, Rng)
    facts = []
    if restored_draws != original_draws:
        facts.append("demo stream diverges")
    if restored_rng.rn2(1000) != game_rng.rn2(1000):
        facts.append("game stream diverges")
    assert not facts, str(facts)
