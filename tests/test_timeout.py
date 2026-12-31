"""PLAN-STATE phase 0: the ordered timeout queue and its bookkeeping."""

from core.commands import WaitCommand
from core.events import TimerEvent
from core.invent import delobj, merged
from core.mkobj import delete_contents, splitobj
from core.objects import ObjType
from core.timeout import (
    sleep_dialogue,
    region_dialogue,
    obj_has_timer,
    obj_move_timers,
    obj_split_timers,
    obj_stop_timers,
    peek_timer,
    run_timers,
    spot_time_expires,
    spot_time_left,
    spot_stop_timers,
    start_timer,
    stop_timer,
)
from core.step import step
from core.objects import Prop
from core.types import Item, ObjectType, TimerFunc, TimerKind, you
from conftest import SeqRng, make_world
from core.props import set_timeout


def _item(id="obj", quan=3):
    return Item(id=id, otype=ObjectType.WEAPON, name="stack", quan=quan)


def _world(*items):
    world = make_world(items=items)
    return world


def test_start_stop_and_peek_use_absolute_deadlines():
    world = _world(_item())
    world.turn = 10
    item = world.items["obj"]
    assert start_timer(world, 5, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "obj")
    assert world.timer_id == 2
    assert item.timed == 1
    assert peek_timer(world, TimerFunc.ROT_CORPSE, "obj") == 15
    assert stop_timer(world, TimerFunc.ROT_CORPSE, "obj") == 5
    assert item.timed == 0
    assert stop_timer(world, TimerFunc.ROT_CORPSE, "obj") == 0
    assert peek_timer(world, TimerFunc.ROT_CORPSE, "obj") == 0


def test_duplicate_refusal_does_not_consume_a_timer_id():
    world = _world(_item())
    assert start_timer(world, 5, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "obj")
    tid = world.timer_id
    assert not start_timer(world, 7, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "obj")
    assert world.timer_id == tid
    assert world.items["obj"].timed == 1
    assert len(world.timers) == 1


def test_equal_deadlines_fire_lifo_and_object_counts_drop():
    world = _world(_item("one"), _item("two"))
    start_timer(world, 2, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "one")
    start_timer(world, 2, TimerKind.OBJECT, TimerFunc.REVIVE_MON, "two")
    assert [timer.tid for timer in world.timers] == [2, 1]
    world.turn = 2
    events = run_timers(world)
    assert [event.tid for event in events] == [2, 1]
    assert all(isinstance(event, TimerEvent) for event in events)
    assert world.items["one"].timed == 0
    assert world.items["two"].timed == 0
    assert run_timers(world) == []


def test_only_due_timers_run_and_queue_is_draw_free():
    world = _world(_item())
    start_timer(world, 2, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "obj")
    start_timer(world, 1, TimerKind.GLOBAL, TimerFunc.MELT_ICE_AWAY)

    class NoDrawRng:
        def randint(self, a, b):
            raise AssertionError("the queue drew randomness")

        def choice(self, seq):
            raise AssertionError("the queue drew randomness")

    rng = NoDrawRng()
    assert run_timers(world, rng) == []
    world.turn = 1
    events = run_timers(world, rng)
    assert [event.func for event in events] == [TimerFunc.MELT_ICE_AWAY]
    assert world.timers[0].when == 2


def test_object_move_split_and_stop_maintain_timed():
    world = _world(_item("src"), _item("dest"))
    src, dest = world.items["src"], world.items["dest"]
    start_timer(world, 4, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "src")
    start_timer(world, 6, TimerKind.OBJECT, TimerFunc.SHRINK_GLOB, "src")
    obj_move_timers(world, src, dest)
    assert src.timed == 0 and dest.timed == 2
    assert {timer.arg for timer in world.timers} == {"dest"}
    other = _item("other")
    world.items[other.id] = other
    obj_split_timers(world, dest, other)
    assert other.timed == 2
    assert len([timer for timer in world.timers if timer.arg == "other"]) == 2
    obj_stop_timers(world, dest)
    assert dest.timed == 0 and other.timed == 2
    assert all(timer.arg != "dest" for timer in world.timers)
    assert obj_has_timer(world, other, TimerFunc.ROT_CORPSE)
    obj_stop_timers(world, other)
    assert not obj_has_timer(world, other, TimerFunc.ROT_CORPSE)


def test_spot_queries_include_level_and_remaining_time():
    world = _world()
    world.turn = 8
    world.lev = 2
    assert start_timer(world, 4, TimerKind.LEVEL, TimerFunc.MELT_ICE_AWAY, pos=(3, 4))
    assert spot_time_expires(world, 3, 4, TimerFunc.MELT_ICE_AWAY) == 12
    assert spot_time_left(world, 3, 4, TimerFunc.MELT_ICE_AWAY) == 4
    assert spot_time_left(world, 3, 5, TimerFunc.MELT_ICE_AWAY) == 0
    world.lev = 1
    assert spot_time_left(world, 3, 4, TimerFunc.MELT_ICE_AWAY) == 0
    spot_stop_timers(world, 3, 4, TimerFunc.MELT_ICE_AWAY, lev=2)
    assert world.timers == []


def test_splitobj_duplicates_object_timers():
    world = _world(_item())
    parent = world.items["obj"]
    start_timer(world, 5, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "obj")
    child = splitobj(world, parent, 1)
    assert parent.timed == 1 and child.timed == 1
    assert {timer.arg for timer in world.timers} == {"obj", child.id}
    assert {timer.when for timer in world.timers} == {5}


def test_step_runs_due_queue_once_at_the_turn_boundary():
    world = _world(_item())
    start_timer(world, 1, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "obj")
    events = step(world, WaitCommand(), SeqRng())
    assert world.turn == 1
    assert [event.func for event in events if isinstance(event, TimerEvent)] == [
        TimerFunc.ROT_CORPSE
    ]
    assert world.items["obj"].timed == 0
    assert world.timers == []


def test_splitobj_clears_lamplit_and_merged_stops_incoming_timers():
    world = _world(_item("parent"), _item("incoming"))
    parent = world.items["parent"]
    incoming = world.items["incoming"]
    parent.otyp = incoming.otyp = int(ObjType.DAGGER)
    parent.lamplit = True
    incoming.lamplit = False
    start_timer(world, 5, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "incoming")
    child = splitobj(world, parent, 1)
    assert child.lamplit is False
    assert parent.lamplit is True
    parent.lamplit = False  # C mergable refuses lit stacks
    assert merged(world, parent, incoming)
    assert incoming.timed == 0
    assert all(timer.arg != "incoming" for timer in world.timers)
    assert parent.timed == 0


def test_delobj_stops_attached_timers_before_deleting_the_item():
    world = _world(_item())
    item = world.items["obj"]
    start_timer(world, 5, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "obj")
    assert delobj(world, "obj") is item
    assert item.timed == 0
    assert world.timers == []
    assert "obj" not in world.items


def test_delete_contents_stops_child_timers():
    world = _world(_item("box"), _item("child"))
    box = world.items["box"]
    child = world.items["child"]
    box.contents = [child.id]
    start_timer(world, 5, TimerKind.OBJECT, TimerFunc.ROT_CORPSE, "child")
    delete_contents(world, box)
    assert child.timed == 0
    assert world.timers == []
    assert "child" not in world.items
    assert box.contents == []


def test_spell_protection_timeout_restores_duration_and_drops_layers():
    from core.timeout import nh_timeout

    world = _world()
    hero = world.hero
    you(hero).usptime = 1
    you(hero).uspellprot = 1
    you(hero).uspmtime = 2
    events = nh_timeout(world, SeqRng())
    assert you(hero).usptime == 2
    assert you(hero).uspellprot == 0
    assert [event.text for event in events if hasattr(event, "text")] == [
        "The golden haze around you disappears."
    ]
    assert nh_timeout(world, SeqRng()) == []
    assert you(hero).usptime == 1


def test_step_runs_spell_protection_at_the_existing_turn_boundary():
    from core.timeout import nh_timeout

    world = _world()
    hero = world.hero
    you(hero).usptime = 1
    you(hero).uspellprot = 1
    you(hero).uspmtime = 2
    events = step(world, WaitCommand(), SeqRng())
    assert world.turn == 1
    assert you(hero).usptime == 2
    assert you(hero).uspellprot == 0
    assert any(
        getattr(event, "text", "") == "The golden haze around you disappears."
        for event in events
    )
    assert nh_timeout(world, SeqRng()) == []
    assert you(hero).usptime == 1


def test_sleep_dialogue_only_yawns_at_four_turns():
    world = _world()
    set_timeout(world, world.hero, Prop.SLEEPY, 4)
    events = sleep_dialogue(world)
    assert [event.text for event in events] == ["You yawn."]
    set_timeout(world, world.hero, Prop.SLEEPY, 3)
    assert sleep_dialogue(world) == []


def test_region_dialogue_uses_c_index_and_ignores_timed_breathing():
    from core.region import GasCloud, region_danger

    world = _world()
    cloud = GasCloud(squares=frozenset({world.hero.pos}), damage=5, ttl=2)
    world.regions.append(cloud)
    assert region_danger(world)
    set_timeout(world, world.hero, Prop.MAGICAL_BREATHING, 3)
    assert not region_danger(world)
    assert region_danger(world, ignore_breathing_timeout=True)
    events = region_dialogue(world)
    assert [event.text for event in events] == ["The air here seems foul."]
    set_timeout(world, world.hero, Prop.MAGICAL_BREATHING, 2)
    assert region_dialogue(world) == []
    set_timeout(world, world.hero, Prop.MAGICAL_BREATHING, 5)
    assert [event.text for event in region_dialogue(world)] == [
        "You seem to have some trouble breathing."
    ]


def test_nh_timeout_requires_the_turns_rng():
    """nh_timeout takes the turn's rng even though the landed A2a slice
    draws nothing: C's unported heads do (fall_asleep's rn1, the property
    expiry arms) and they land inside this function, so the step call
    site must not move when they do."""
    import pytest
    from core.timeout import nh_timeout

    world = _world()
    with pytest.raises(TypeError):
        nh_timeout(world)
    assert nh_timeout(world, SeqRng()) == []
