"""PLAN-LIGHT phases A and B1: the light-source list and the TEMP_LIT
sweep (core/light.py).

Pins for the five landed list functions -- new_light_source /
new_light_core (light.c 61-65 / 68-94), del_light_source /
delete_ls (98-138 / 141-165) and any_light_source (718-722) --
over World.light_sources (C's light_base, decl.h 542), and for
do_light_sources (light.c 168-250), the TEMP_LIT sweep (phase B1),
and for the IN_SIGHT switch-over (phase B2): vision_recalc now
calls do_light_sources and sets IN_SIGHT only where COULD_SEE and
(Tile.lit or TEMP_LIT), with the door / wall neighbour rule
(vision.c 755-784).  The pins read C, not the plan: `type` is
enum ls_sources (vision.h 15-20), what the light is attached to,
not the kind of lamp.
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
    do_light_sources,
    new_light_core,
    new_light_source,
)
from core import display
from core.types import DoorMask, Item, ObjectType, TerrainType, Tile
from core.vision import (
    COULD_SEE,
    IN_SIGHT,
    TEMP_LIT,
    MAX_RADIUS,
    can_see,
    could_see,
    view_from,
    vision_recalc,
)
from conftest import make_hero, make_map, make_monster, make_world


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


# ============================================================
# Phase B1: do_light_sources (light.c 168-250)
# ============================================================
#
# cs_rows fixtures come from the real vision engine: view_from()
# fills COULD_SEE exactly as vision_recalc does, so the at-hero
# arm tests C's "use the COULD_SEE bits already calculated" rather
# than a hand-drawn row.


def _lamp(id="lamp_0", pos=(6, 4)):
    return Item(id=id, otype=ObjectType.TOOL, name="oil lamp", pos=pos)


def _rows(world):
    return view_from(world, world.hero.pos).could_see


def test_source_at_hero_marks_temp_lit_inside_the_circle_only():
    """Pin: a source at the hero's square marks TEMP_LIT where COULD_SEE
    holds, out to range and not range+1 on an open map."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    world.items["lamp_0"] = _lamp(pos=(6, 4))
    new_light_source(world, 6, 4, 3, LS_OBJECT, "lamp_0")
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if not rows[4][6] & TEMP_LIT:
        facts.append("hero square not TEMP_LIT: %r" % (rows[4][6],))
    if not rows[4][9] & TEMP_LIT:
        facts.append("square at range 3 not TEMP_LIT: %r" % (rows[4][9],))
    if rows[4][10] & TEMP_LIT:
        facts.append("square at range+1 unexpectedly TEMP_LIT")
    if not rows[1][6] & TEMP_LIT:
        facts.append("square 3 up not TEMP_LIT: %r" % (rows[1][6],))
    if rows[0][6] & TEMP_LIT:
        facts.append("square 4 up unexpectedly TEMP_LIT")
    assert not facts, str(facts)


def test_source_at_hero_marks_only_where_could_see():
    """Pin: at the hero, TEMP_LIT follows COULD_SEE, not clear_path --
    a wall square the vision system does not mark stays unlit."""
    # A wall row between the hero and a square at distance 2: view_from
    # marks the wall but not the square behind it (COULD_SEE is false).
    world = make_world(make_map(13, 9, walls=[(6, 6)]), hero=make_hero(pos=(6, 4)))
    world.items["lamp_0"] = _lamp(pos=(6, 4))
    new_light_source(world, 6, 4, 3, LS_OBJECT, "lamp_0")
    rows = _rows(world)
    facts = []
    if rows[8][6] & COULD_SEE:
        facts.append("fixture broken: (6, 8) should not be COULD_SEE")
    do_light_sources(world, rows)
    if rows[8][6] & TEMP_LIT:
        facts.append("(6, 8) marked TEMP_LIT without COULD_SEE")
    if not rows[6][6] & TEMP_LIT:
        facts.append("wall (6, 6) not TEMP_LIT despite COULD_SEE")
    assert not facts, str(facts)


def test_source_away_from_hero_lights_only_where_clear_path_reaches():
    """Pin: an off-hero source marks TEMP_LIT through clear_path; a
    wall between the lamp and a square leaves that square unlit."""
    world = make_world(make_map(13, 9, walls=[(6, 6)]), hero=make_hero(pos=(6, 2)))
    world.items["lamp_0"] = _lamp(pos=(6, 4))
    new_light_source(world, 6, 4, 3, LS_OBJECT, "lamp_0")
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if not rows[4][6] & TEMP_LIT:
        facts.append("lamp square itself not TEMP_LIT")
    if not rows[4][9] & TEMP_LIT:
        facts.append("clear square at range not TEMP_LIT: %r" % (rows[4][9],))
    if not rows[6][6] & TEMP_LIT:
        facts.append("wall square adjacent to lamp not TEMP_LIT")
    if rows[8][6] & TEMP_LIT:
        facts.append("square behind the wall (6, 6) unexpectedly TEMP_LIT")
    if rows[4][10] & TEMP_LIT:
        facts.append("square at range+1 unexpectedly TEMP_LIT")
    assert not facts, str(facts)


def test_missing_object_id_is_not_shown():
    """Pin: an LS_OBJECT source whose id is not in world.items lights
    nothing and keeps LSF_SHOW clear."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    ls = new_light_core(world, 6, 4, 3, LS_OBJECT, "ghost_0")
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if ls.flags & LSF_SHOW:
        facts.append("missing-id source is shown: %r" % (ls,))
    if any(rows[y][x] & TEMP_LIT for y in range(9) for x in range(13)):
        facts.append("missing-id source marked TEMP_LIT somewhere")
    assert not facts, str(facts)


def test_carried_lamp_lights_hero_square_via_get_obj_location():
    """Pin: a lamp carried by the hero resolves to the hero square and
    marks TEMP_LIT there (get_obj_location's OBJ_INVENT arm)."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    lamp = Item(id="lamp_0", otype=ObjectType.TOOL, name="oil lamp", carrier="player")
    world.items["lamp_0"] = lamp
    world.actors["player"].inventory.append(lamp)
    ls = new_light_core(world, 0, 0, 2, LS_OBJECT, "lamp_0")
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if ls is None or (ls.x, ls.y) != (6, 4):
        facts.append("carried lamp did not resolve to the hero: %r" % (ls,))
    if not rows[4][6] & TEMP_LIT:
        facts.append("hero square not TEMP_LIT for a carried lamp")
    assert not facts, str(facts)


def test_monster_source_lights_at_the_monsters_square():
    """Pin: an LS_MONSTER source resolves through get_mon_location and
    marks TEMP_LIT at the monster's square."""
    world = make_world(
        make_map(13, 9),
        hero=make_hero(pos=(6, 4)),
        monsters=[make_monster("goblin", pos=(9, 4))],
    )
    ls = new_light_core(world, 0, 0, 2, LS_MONSTER, "goblin_0")
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if ls is None or (ls.x, ls.y) != (9, 4):
        facts.append("monster source did not resolve: %r" % (ls,))
    if not rows[4][9] & TEMP_LIT:
        facts.append("monster square not TEMP_LIT")
    if not rows[4][11] & TEMP_LIT:
        facts.append("square at range from monster not TEMP_LIT")
    if rows[4][12] & TEMP_LIT:
        facts.append("square at range+1 from monster unexpectedly TEMP_LIT")
    assert not facts, str(facts)


def test_missing_monster_id_is_not_shown():
    """Pin: an LS_MONSTER source whose id is not in world.actors lights
    nothing."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    ls = new_light_core(world, 9, 4, 2, LS_MONSTER, "ghost_0")
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if ls.flags & LSF_SHOW:
        facts.append("missing-id monster source is shown")
    if any(rows[y][x] & TEMP_LIT for y in range(9) for x in range(13)):
        facts.append("missing-id monster source marked TEMP_LIT somewhere")
    assert not facts, str(facts)


def test_camera_flash_range_zero_is_shown_at_the_caller_square():
    """Pin: a range-0 LS_OBJECT source (the camera flash) keeps its
    caller-set square and marks exactly that square TEMP_LIT."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    ls = new_light_core(world, 8, 5, 0, LS_OBJECT, None)
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if ls is None or (ls.x, ls.y) != (8, 5):
        facts.append("flash square was rewritten: %r" % (ls,))
    if not ls.flags & LSF_SHOW:
        facts.append("flash not shown")
    if not rows[5][8] & TEMP_LIT:
        facts.append("flash square not TEMP_LIT")
    if sum(1 for row in rows for cell in row if cell & TEMP_LIT) != 1:
        facts.append("flash marked more than its own square")
    assert not facts, str(facts)


def test_at_hero_duplicate_smaller_range_is_dropped_larger_kept():
    """Pin: at the hero, a smaller-range source added after a larger
    one loses LSF_SHOW (at_hero_range), and the larger one still lights
    out to its own range."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    world.items["lamp_0"] = _lamp(pos=(6, 4))
    world.items["candle_0"] = _lamp(id="candle_0", pos=(6, 4))
    big = new_light_core(world, 6, 4, 4, LS_OBJECT, "lamp_0")
    small = new_light_core(world, 6, 4, 2, LS_OBJECT, "candle_0")
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    # the list is prepended, so small is visited first and sets
    # at_hero_range = 2, then big raises it to 4 -- both stay shown
    if big is None or not big.flags & LSF_SHOW:
        facts.append("large-range source dropped: %r" % (big,))
    if small is None or not small.flags & LSF_SHOW:
        facts.append("small-range source dropped (first visited)")
    if not rows[4][10] & TEMP_LIT:
        facts.append("square at the large range not TEMP_LIT")
    assert not facts, str(facts)


def test_at_hero_duplicate_smaller_range_after_larger_is_dropped():
    """Pin: at the hero, when a larger-range source is visited first, a
    later smaller-range source loses LSF_SHOW (the at_hero_range rule
    bites)."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    world.items["lamp_0"] = _lamp(pos=(6, 4))
    world.items["candle_0"] = _lamp(id="candle_0", pos=(6, 4))
    small = new_light_core(world, 6, 4, 2, LS_OBJECT, "candle_0")
    big = new_light_core(world, 6, 4, 4, LS_OBJECT, "lamp_0")
    # big was prepended, so big is visited first; small must drop.
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if big is None or not big.flags & LSF_SHOW:
        facts.append("large-range source dropped: %r" % (big,))
    if small is None or small.flags & LSF_SHOW:
        facts.append("small-range source kept after the large one")
    if not rows[4][10] & TEMP_LIT:
        facts.append("square at the large range not TEMP_LIT")
    assert not facts, str(facts)


def test_at_hero_duplicate_equal_range_is_dropped():
    """Pin: at the hero, a source with range equal to at_hero_range is
    dropped (C's `>=` comparison)."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    world.items["lamp_0"] = _lamp(pos=(6, 4))
    world.items["candle_0"] = _lamp(id="candle_0", pos=(6, 4))
    first = new_light_core(world, 6, 4, 3, LS_OBJECT, "lamp_0")
    second = new_light_core(world, 6, 4, 3, LS_OBJECT, "candle_0")
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if first is None or first.flags & LSF_SHOW:
        facts.append("second visited equal-range source kept")
    if second is None or not second.flags & LSF_SHOW:
        facts.append("first visited equal-range source dropped")
    assert not facts, str(facts)


def test_source_on_another_lev_lights_nothing():
    """Pin: a source whose lev != world.lev is skipped entirely."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    world.items["lamp_0"] = _lamp(pos=(6, 4))
    world.lev = 2
    ls = new_light_core(world, 6, 4, 3, LS_OBJECT, "lamp_0")
    world.lev = 1
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if ls is None or ls.lev != 2:
        facts.append("fixture broken: source lev %r" % (ls,))
    if any(rows[y][x] & TEMP_LIT for y in range(9) for x in range(13)):
        facts.append("a level-2 source lit level 1")
    assert not facts, str(facts)


def test_do_light_sources_never_sets_in_sight():
    """Pin: phase B1 does not switch the vision over -- a TEMP_LIT
    square that is not COULD_SEE / IN_SIGHT stays exactly that."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    world.items["lamp_0"] = _lamp(pos=(9, 4))
    new_light_source(world, 9, 4, 3, LS_OBJECT, "lamp_0")
    rows = _rows(world)
    before = [row[:] for row in rows]
    do_light_sources(world, rows)
    facts = []
    if any(cell & IN_SIGHT for row in rows for cell in row):
        facts.append("do_light_sources set IN_SIGHT somewhere")
    if not rows[4][9] & TEMP_LIT:
        facts.append("lamp square not TEMP_LIT")
    changed = []
    for y in range(9):
        for x in range(13):
            if rows[y][x] != before[y][x] and rows[y][x] & ~before[y][x] & ~TEMP_LIT:
                changed.append((x, y, before[y][x], rows[y][x]))
    if changed:
        facts.append("bits other than TEMP_LIT changed: %r" % (changed,))
    assert not facts, str(facts)


def test_do_light_sources_clamps_to_the_map_bounds():
    """Pin: a source at the map corner lights the clamped circle and
    nothing out of bounds."""
    world = make_world(make_map(6, 5), hero=make_hero(pos=(5, 4)))
    world.items["lamp_0"] = _lamp(pos=(0, 0))
    new_light_source(world, 0, 0, 2, LS_OBJECT, "lamp_0")
    rows = _rows(world)
    do_light_sources(world, rows)
    facts = []
    if not rows[0][0] & TEMP_LIT:
        facts.append("corner source not TEMP_LIT")
    if not rows[0][2] & TEMP_LIT:
        facts.append("square at range along the top edge not TEMP_LIT")
    if not rows[2][0] & TEMP_LIT:
        facts.append("square at range along the left edge not TEMP_LIT")
    if rows[0][3] & TEMP_LIT:
        facts.append("square at range+1 unexpectedly TEMP_LIT")
    assert not facts, str(facts)


# ============================================================
# Phase B2: the IN_SIGHT switch-over (vision.c 755-784)
# ============================================================
#
# vision_recalc now calls do_light_sources and sets IN_SIGHT only
# where COULD_SEE and (Tile.lit or TEMP_LIT); a door / secret door /
# wall the hero cannot see through (viz_clear False) is seen only
# when the adjacent square toward the hero is lit or TEMP_LIT.


def _darken(world):
    """Clear `lit` on every tile: the dark-map fixture.  conftest's
    make_map lights ROOM tiles, so a dark map is made by clearing."""
    for row in world.map.tiles:
        for tile in row:
            tile.lit = False


def test_dark_corridor_is_not_can_see():
    """Pin (B2): a dark CORR square the hero could see is not IN_SIGHT
    -- COULD_SEE without lit / TEMP_LIT gives no can_see."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    world.map.tiles[4][8] = Tile(typ=TerrainType.CORR, lit=False)
    vision_recalc(world)
    assert could_see(world, (8, 4))
    assert not can_see(world, (8, 4))
    assert world.map.tile_at((8, 4)).waslit is False


def test_lit_room_is_can_see_and_dark_room_is_not():
    """Pin (B2): a lit ROOM square is IN_SIGHT; the same square with
    `lit` cleared is not -- Tile.lit is the room-lighting half."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    vision_recalc(world)
    assert can_see(world, (8, 4))
    world.map.tiles[4][8].lit = False
    vision_recalc(world)
    assert could_see(world, (8, 4))
    assert not can_see(world, (8, 4))


def test_floor_lamp_lights_its_radius_at_range_not_range_plus_one():
    """Pin (B2): a lamp lying on the floor lights its radius through
    TEMP_LIT -- squares at `range` are IN_SIGHT, squares at
    `range + 1` are not, on a dark map with no lit tiles at all."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    _darken(world)
    world.items["lamp_0"] = _lamp(pos=(6, 2))
    new_light_source(world, 6, 2, 3, LS_OBJECT, "lamp_0")
    vision_recalc(world)
    assert can_see(world, (6, 2))  # the lamp square itself
    assert can_see(world, (9, 2))  # range, east
    assert can_see(world, (6, 5))  # range, south (circle offset 0)
    assert can_see(world, (3, 2))  # range, west
    assert not can_see(world, (10, 2))  # range + 1, east
    assert not can_see(world, (6, 6))  # range + 1, south
    assert not can_see(world, (2, 2))  # range + 1, west
    assert could_see(world, (10, 2))  # the light, not the line of sight


def test_closed_door_at_dark_corridor_end_unseen_beside_lit_square_seen():
    """Pin (B2): the door / wall neighbour rule (vision.c 760-784).
    A closed door at the end of a dark corridor is not IN_SIGHT even
    though the hero could see it; the same door, with the square
    toward the hero lit, is seen."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    m.tiles[4][9] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED)
    world = make_world(map=m, hero=make_hero(pos=(10, 4)))
    _darken(world)
    vision_recalc(world)
    assert could_see(world, (9, 4))
    assert not can_see(world, (9, 4))  # dark neighbour toward the hero
    assert not could_see(world, (8, 4))  # the door blocks the line
    world.map.tiles[4][10].lit = True  # the square beside the door
    vision_recalc(world)
    assert can_see(world, (9, 4))


def test_waslit_memory_renders_as_remembered_in_a_dark_corridor():
    """Pin (B2): waslit memory (newsym sets it from `lit` when the
    square is seen) survives the light going out -- a corridor seen
    lit keeps its '#' memory when the hero can no longer see it."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    world.map.tiles[4][7] = Tile(typ=TerrainType.CORR, lit=True)
    display.docrt(world)
    tile = world.map.tile_at((7, 4))
    assert tile.waslit is True
    assert display.glyph_to_char(tile.glyph) == "#"
    tile.lit = False
    display.docrt(world)
    assert not can_see(world, (7, 4))
    assert tile.waslit is True  # the memory is not rewritten in the dark
    assert display.glyph_to_char(tile.glyph) == "#"
