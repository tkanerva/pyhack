"""PLAN-LIGHT phase A: the light-source list (core/light.py).

Pins for the five landed functions -- new_light_source /
new_light_core (light.c 61-65 / 68-94), del_light_source /
delete_ls (98-138 / 141-165) and any_light_source (718-722) --
over World.light_sources (C's light_base, decl.h 542).  The pins
read C, not the plan: `type` is enum ls_sources (vision.h 15-20),
what the light is attached to, not the kind of lamp.
"""

from __future__ import annotations

from core.light import (
    LSF_IS_PROBLEMATIC,
    LSF_NEEDS_FIXUP,
    LSF_SHOW,
    LS_MONSTER,
    LS_NONE,
    LS_OBJECT,
    LightSource,
    LsSource,
    any_light_source,
    del_light_source,
    delete_ls,
    new_light_core,
    new_light_source,
)
from core.vision import MAX_RADIUS
from conftest import make_world


def _add(world, x=5, y=4, range=5, type=LS_OBJECT, id="lamp_0"):
    return new_light_core(world, x, y, range, type, id)


def test_any_light_source_false_on_a_fresh_world():
    """Pin: a fresh world has no light sources, so any_light_source is false."""
    world = make_world()
    assert world.light_sources == []
    assert any_light_source(world) is False


def test_add_then_any_light_source_true():
    """Pin: adding a source makes any_light_source true and records its fields."""
    world = make_world()
    new_light_source(world, 5, 4, 5, LS_OBJECT, "lamp_0")
    facts = []
    if len(world.light_sources) != 1:
        facts.append("expected one light source, got %r" % (world.light_sources,))
    if any_light_source(world) is not True:
        facts.append("any_light_source should be true after an add")
    ls = world.light_sources[0]
    if (ls.x, ls.y, ls.range, ls.type, ls.id) != (5, 4, 5, LS_OBJECT, "lamp_0"):
        facts.append("stored fields differ: %r" % (ls,))
    if ls.flags != 0 or ls.lev != world.lev:
        facts.append("flags / lev defaults differ: %r" % (ls,))
    assert not facts, str(facts)


def test_new_light_core_returns_the_entry_on_success():
    """Pin: new_light_core returns the LightSource it prepended on success."""
    world = make_world()
    ls = _add(world)
    assert isinstance(ls, LightSource)
    assert world.light_sources[0] is ls


def test_del_light_source_removes_by_type_and_id_object():
    """Pin: del_light_source removes the LS_OBJECT entry with the matching id."""
    world = make_world()
    _add(world, id="lamp_0")
    _add(world, id="candle_0")
    del_light_source(world, LS_OBJECT, "lamp_0")
    facts = []
    if len(world.light_sources) != 1:
        facts.append("expected one source left, got %r" % (world.light_sources,))
    if world.light_sources[0].id != "candle_0":
        facts.append("the wrong entry was deleted: %r" % (world.light_sources,))
    if not any_light_source(world):
        facts.append("any_light_source should stay true")
    assert not facts, str(facts)


def test_del_light_source_removes_by_type_and_id_monster():
    """Pin: del_light_source removes an LS_MONSTER entry by monster id."""
    world = make_world()
    _add(world, type=LS_MONSTER, id="angel_0")
    _add(world, id="lamp_0")
    del_light_source(world, LS_MONSTER, "angel_0")
    assert [ls.id for ls in world.light_sources] == ["lamp_0"]
    del_light_source(world, LS_MONSTER, "lamp_0")
    assert len(world.light_sources) == 1
    assert any_light_source(world)


def test_del_light_source_matches_type_as_well_as_id():
    """Pin: an id alone does not delete; the type must match too."""
    world = make_world()
    _add(world, type=LS_MONSTER, id="same_0")
    del_light_source(world, LS_OBJECT, "same_0")
    assert len(world.light_sources) == 1


def test_del_light_source_missing_is_a_noop():
    """Pin: deleting a source that is not present leaves the list untouched."""
    world = make_world()
    _add(world)
    del_light_source(world, LS_OBJECT, "nope")
    del_light_source(world, LS_NONE, None)
    assert len(world.light_sources) == 1


def test_new_sources_are_prepended():
    """Pin: new_light_core inserts at the head, like C's light_base push."""
    world = make_world()
    _add(world, id="first")
    _add(world, id="second")
    _add(world, id="third")
    assert [ls.id for ls in world.light_sources] == ["third", "second", "first"]


def test_delete_ls_removes_only_the_first_matching_entry():
    """Pin: del_light_source deletes one entry per call, the head-most first."""
    world = make_world()
    _add(world, id="dup")
    _add(world, id="dup")
    assert len(world.light_sources) == 2
    del_light_source(world, LS_OBJECT, "dup")
    assert [ls.id for ls in world.light_sources] == ["dup"]
    del_light_source(world, LS_OBJECT, "dup")
    assert world.light_sources == []
    assert any_light_source(world) is False


def test_delete_ls_removes_by_identity_not_by_fields():
    """Pin: delete_ls removes the given node, leaving an equal-valued twin."""
    world = make_world()
    first = _add(world, id="twin")
    second = _add(world, id="twin")
    assert first is not second and first == second
    delete_ls(world, first)
    assert world.light_sources == [second]


def test_delete_ls_unknown_is_a_noop():
    """Pin: delete_ls on a node not in the list changes nothing."""
    world = make_world()
    _add(world, id="kept")
    delete_ls(world, LightSource(x=1, y=2, range=3, type=LS_OBJECT, id="absent"))
    assert [ls.id for ls in world.light_sources] == ["kept"]


def test_range_guard_truth_table():
    """Pin: the new_light_core range guard: 0 only for LS_OBJECT with a null id."""
    world = make_world()
    # the legal corners: the camera flash (range 0, LS_OBJECT, null id)
    # and MAX_RADIUS itself
    flash = new_light_core(world, 3, 3, 0, LS_OBJECT, None)
    assert isinstance(flash, LightSource) and flash.range == 0
    top = new_light_core(world, 3, 3, MAX_RADIUS, LS_OBJECT, "lamp_0")
    assert isinstance(top, LightSource) and top.range == MAX_RADIUS
    # every illegal corner refuses, returning None and adding nothing
    refused = []
    for args in [
        (16, LS_OBJECT, "lamp_0"),  # above MAX_RADIUS
        (100, LS_OBJECT, "lamp_0"),  # far above MAX_RADIUS
        (-1, LS_OBJECT, "lamp_0"),  # negative
        (-5, LS_MONSTER, "angel_0"),  # negative monster source
        (0, LS_OBJECT, "lamp_0"),  # range 0 with an object id
        (0, LS_MONSTER, "angel_0"),  # range 0 for a monster
        (0, LS_MONSTER, None),  # range 0 for a monster, null id
        (0, LS_NONE, None),  # range 0 for LS_NONE
        (16, LS_MONSTER, "angel_0"),  # above MAX_RADIUS, monster
    ]:
        if new_light_core(world, 3, 3, *args) is not None:
            refused.append(args)
    assert not refused, "refused ranges were accepted: %r" % (refused,)
    assert len(world.light_sources) == 2


def test_range_guard_adds_nothing_on_refusal():
    """Pin: a refused add leaves any_light_source false on a fresh world."""
    world = make_world()
    assert new_light_core(world, 1, 1, -1, LS_OBJECT, "lamp_0") is None
    assert world.light_sources == []
    assert any_light_source(world) is False


def test_new_light_source_discards_the_guard():
    """Pin: new_light_source is a thin wrapper; an illegal range adds nothing."""
    world = make_world()
    new_light_source(world, 1, 1, MAX_RADIUS + 1, LS_OBJECT, "lamp_0")
    assert world.light_sources == []


def test_sources_stamp_world_lev():
    """Pin: each source carries lev == world.lev at the time it was added."""
    world = make_world()
    world.lev = 2
    first = _add(world, id="lev2")
    world.lev = 3
    second = _add(world, id="lev3")
    assert first is not None and first.lev == 2
    assert second is not None and second.lev == 3


def test_sources_survive_a_level_change_and_back():
    """Pin: the list is not swapped on a level change; each entry keeps its lev."""
    world = make_world()
    world.lev = 1
    first = _add(world, id="downstairs")
    world.lev = 2
    second = _add(world, id="upstairs")
    world.lev = 1
    facts = []
    if first is None or first.lev != 1:
        facts.append("first source lost its lev: %r" % (first,))
    if second is None or second.lev != 2:
        facts.append("second source lost its lev: %r" % (second,))
    if [ls.id for ls in world.light_sources] != ["upstairs", "downstairs"]:
        facts.append(
            "the list did not survive the level change: %r" % (world.light_sources,)
        )
    assert not facts, str(facts)


def test_ls_source_is_c_enum_ls_sources():
    """Pin: LsSource carries C's enum ls_sources values (vision.h 15-20)."""
    assert (int(LS_NONE), int(LS_OBJECT), int(LS_MONSTER)) == (0, 1, 2)
    assert LS_OBJECT is LsSource.LS_OBJECT
    assert LS_MONSTER is LsSource.LS_MONSTER
    assert LsSource(1) is LS_OBJECT


def test_flags_default_zero_and_constants_match_c():
    """Pin: new entries start with flags 0; the LSF_* bits match light.c 41-43."""
    world = make_world()
    ls = _add(world)
    assert ls is not None and ls.flags == 0
    assert (LSF_SHOW, LSF_NEEDS_FIXUP, LSF_IS_PROBLEMATIC) == (0x1, 0x2, 0x4)
