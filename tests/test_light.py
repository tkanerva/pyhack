"""PLAN-LIGHT phases A, B, C, D and E1: the light-source list, the
TEMP_LIT sweep (core/light.py) and the burning lifecycle
(core/timeout.py: begin_burn / end_burn / cleanup_burn /
burn_object).

Pins for the five landed list functions -- new_light_source /
new_light_core (light.c 61-65 / 68-94), del_light_source /
delete_ls (98-138 / 141-165) and any_light_source (718-722) --
over World.light_sources (C's light_base, decl.h 542), and for
do_light_sources (light.c 168-250), the TEMP_LIT sweep (phase B1),
and for the IN_SIGHT switch-over (phase B2): vision_recalc now
calls do_light_sources and sets IN_SIGHT only where COULD_SEE and
(Tile.lit or TEMP_LIT), with the door / wall neighbour rule
(vision.c 755-784), and for the transient light (phase D):
show_transient_light / transient_light_cleanup / discard_flashes
(light.c 256-370), find_mid / whereis_mon (375-417) and, in
phase E1, the burning lifecycle (timeout.c 1344-1844).
The pins read C, not the plan: `type` is enum ls_sources
(vision.h 15-20), what the light is attached to, not the kind
of lamp.
"""

from __future__ import annotations

from core.light import (
    FM_EVERYWHERE,
    FM_FMON,
    FM_MIGRATE,
    FM_MYDOGS,
    FM_YOU,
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
    discard_flashes,
    do_light_sources,
    find_mid,
    show_transient_light,
    transient_light_cleanup,
    whereis_mon,
    new_light_core,
    new_light_source,
    obj_adjust_light_radius,
    obj_is_burning,
    obj_merge_light_sources,
    obj_move_light_source,
    obj_sheds_light,
    candle_light_range,
    snuff_light_source,
)
from core import display
from core.events import MessageEvent
from core.timeout import (
    begin_burn,
    burn_object,
    cleanup_burn,
    end_burn,
    peek_timer,
    run_timers,
)
from core.types import TimerFunc
from core.objects import ObjClass, ObjType, W_ARM
from core.types import DoorMask, Item, ObjectType, TerrainType, Tile, you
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


def test_door_needs_both_its_own_light_and_a_lit_neighbour_toward_the_hero():
    """Pin (B2): the door / wall neighbour rule (vision.c 755-784) is
    a NARROWING of the lit gate, not a substitute for it.  C's order:
    the square must be COULD_SEE and (lit or TEMP_LIT); only then does
    a door / secret door / wall the hero cannot see through get the
    extra neighbour test, and if that fails C goes to not_in_sight.

    A closed door at the end of a dark corridor is therefore unseen
    on three separate counts: the door itself is dark, the square
    toward the hero is dark, and the door blocks the line.  Lighting
    the door alone is still not enough -- the neighbour test is what
    keeps a lit door from showing at the end of a dark hallway."""
    open_sq = ((8, 4), (9, 4), (10, 4))
    m = make_map(
        walls=[(x, y) for x in range(12) for y in range(8) if (x, y) not in open_sq]
    )
    m.tiles[4][9] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED)
    world = make_world(map=m, hero=make_hero(pos=(10, 4)))
    _darken(world)
    vision_recalc(world)
    assert could_see(world, (9, 4))
    assert not can_see(world, (9, 4))  # the door itself is dark
    assert not could_see(world, (8, 4))  # the door blocks the line
    # the door lit on its own does not get past the neighbour test: the
    # square toward the hero (10, 4) is still dark (vision.c 771-784)
    world.map.tiles[4][9].lit = True
    vision_recalc(world)
    assert not can_see(world, (9, 4))
    # with the square toward the hero lit too, both halves hold
    world.map.tiles[4][10].lit = True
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


# ============================================================
# Phase C: the object side (light.c 705-715, 728-838, 842-877)
# ============================================================
#
# `obj_is_burning` / `obj_sheds_light` are truth tables over the
# two predicates (Item.lamplit, and ignitable / artifact_light);
# `candle_light_range` is the ladder (the 7-candle cap is a floor
# for the candelabrum, the quadratic `radius**2 <= quan` loop for
# a candle stack); the split / merge / move pins drive the real
# `mkobj.splitobj` / `invent.merged` call sites, and the snuff /
# adjust pins drive the list directly.  Fixtures build Items with
# the fine `otyp` (the coarse `otype` stays ObjectType.TOOL).


def _obj(id="lamp_0", otyp=ObjType.OIL_LAMP, pos=(6, 4), **kw):
    item = Item(id=id, otype=ObjectType.TOOL, name="tool", pos=pos, otyp=int(otyp))
    for key, value in kw.items():
        setattr(item, key, value)
    return item


def _lit(world, item, range=3, x=None, y=None):
    """Register `item` as lit, with a source at its square (the
    begin_burn half -- phase E; phase C pins the maintenance)."""
    item.lamplit = True
    world.items[item.id] = item
    new_light_source(
        world,
        x if x is not None else item.pos[0],
        y if y is not None else item.pos[1],
        range,
        LS_OBJECT,
        item.id,
    )
    return item


def test_obj_is_burning_truth_table():
    """Pin (C): obj_is_burning is lamplit AND (ignitable OR artifact_light).

    Every row is a real ignitable type (obj.h 397-402) and the
    documented artifact stand-in (gold-dragon scales, worn)."""
    rows = [
        # (otyp, lamplit, spe, owornmask, expected)
        (ObjType.OIL_LAMP, True, 0, 0, True),
        (ObjType.OIL_LAMP, False, 0, 0, False),
        (ObjType.BRASS_LANTERN, True, 0, 0, True),
        (ObjType.MAGIC_LAMP, True, 1, 0, True),  # spe > 0
        (ObjType.MAGIC_LAMP, True, 0, 0, False),  # uncharged magic lamp
        (ObjType.CANDELABRUM_OF_INVOCATION, True, 0, 0, True),
        (ObjType.TALLOW_CANDLE, True, 0, 0, True),
        (ObjType.WAX_CANDLE, True, 0, 0, True),
        (ObjType.POT_OIL, True, 0, 0, True),
        (ObjType.DAGGER, True, 0, 0, False),  # not ignitable
        (ObjType.DAGGER, False, 0, 0, False),
        # the artifact stand-in: gold-dragon scales, worn (W_ARM)
        (ObjType.GOLD_DRAGON_SCALE_MAIL, True, 0, W_ARM, True),
        (ObjType.GOLD_DRAGON_SCALE_MAIL, True, 0, 0, False),  # unworn
        (ObjType.GOLD_DRAGON_SCALES, True, 0, W_ARM, True),
    ]
    bad = []
    for otyp, lamplit, spe, mask, expected in rows:
        item = _obj(otyp=otyp, lamplit=lamplit, spe=spe, owornmask=mask)
        got = obj_is_burning(item)
        if got is not expected:
            bad.append((otyp, lamplit, spe, mask, expected, got))
    assert not bad, "obj_is_burning rows: %r" % (bad,)


def test_obj_sheds_light_truth_table():
    """Pin (C): obj_sheds_light is exactly obj_is_burning."""
    rows = [
        (ObjType.OIL_LAMP, True, True),
        (ObjType.OIL_LAMP, False, False),
        (ObjType.TALLOW_CANDLE, True, True),
        (ObjType.DAGGER, True, False),
        (ObjType.DAGGER, False, False),
    ]
    for otyp, lamplit, expected in rows:
        assert obj_sheds_light(_obj(otyp=otyp, lamplit=lamplit)) is expected
    # and the two predicates agree on the whole obj_is_burning table
    for otyp in (
        ObjType.OIL_LAMP,
        ObjType.MAGIC_LAMP,
        ObjType.TALLOW_CANDLE,
        ObjType.POT_OIL,
        ObjType.DAGGER,
    ):
        for lamplit in (True, False):
            item = _obj(otyp=otyp, lamplit=lamplit, spe=1)
            assert obj_sheds_light(item) is obj_is_burning(item)


def test_candle_light_range_candelabrum_ladder():
    """Pin (C): the candelabrum ladder, spe 1-3 -> 2, 4-6 -> 3,
    7+ -> 4: the 7-candle cap is a floor, so spe 8 and 9 also
    give 4, and spe 0 gives the minimum 2."""
    expected = {0: 2, 1: 2, 2: 2, 3: 2, 4: 3, 5: 3, 6: 3, 7: 4, 8: 4, 9: 4, 20: 4}
    bad = []
    for spe, want in expected.items():
        got = candle_light_range(_obj(otyp=ObjType.CANDELABRUM_OF_INVOCATION, spe=spe))
        if got != want:
            bad.append((spe, want, got))
    assert not bad, "candelabrum ladder: %r" % (bad,)


def test_candle_light_range_candle_quadratic_ladder():
    """Pin (C): the candle stack ladder, radius**2 <= quan:
    1-3 -> 2, 4-8 -> 3, 9-15 -> 4, 16-24 -> 5, ... capped at
    MAX_RADIUS (15)."""
    expected = {
        0: 1,
        1: 2,
        3: 2,
        4: 3,
        8: 3,
        9: 4,
        15: 4,
        16: 5,
        24: 5,
        25: 6,
        225: 15,
        1000: 15,
    }
    bad = []
    for quan, want in expected.items():
        for otyp in (ObjType.TALLOW_CANDLE, ObjType.WAX_CANDLE):
            got = candle_light_range(_obj(otyp=otyp, quan=quan))
            if got != want:
                bad.append((otyp, quan, want, got))
    assert not bad, "candle ladder: %r" % (bad,)


def test_candle_light_range_other_types_give_lamp_value():
    """Pin (C): anything that is not a candelabrum or a candle
    gives the lamp's value, 3."""
    for otyp in (
        ObjType.OIL_LAMP,
        ObjType.BRASS_LANTERN,
        ObjType.MAGIC_LAMP,
        ObjType.POT_OIL,
        ObjType.DAGGER,
    ):
        assert candle_light_range(_obj(otyp=otyp)) == 3


def test_lit_lamp_is_followed_by_its_light_source():
    """Pin (C): a lit lamp keeps one source, and obj_move_light_source
    re-points it -- plus obj_adjust_light_radius re-ranges it."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    lamp = _lit(world, _obj("lamp_0", pos=(6, 4)), range=3)
    assert len(world.light_sources) == 1
    assert world.light_sources[0].id == "lamp_0"
    assert obj_is_burning(lamp)
    # adjust the radius: first source only, no others created
    obj_adjust_light_radius(world, lamp, 5)
    assert [ls.range for ls in world.light_sources] == [5]
    # move it: the entry now points at the new item, and the
    # lamplit flag moves with it (C 713-714)
    other = _obj("lamp_1", pos=(6, 4))
    world.items["lamp_1"] = other
    obj_move_light_source(world, lamp, other)
    assert [ls.id for ls in world.light_sources] == ["lamp_1"]
    assert lamp.lamplit is False and other.lamplit is True
    # adjust with no source on the item is a documented no-op
    obj_adjust_light_radius(world, lamp, 9)
    assert world.light_sources[0].range == 5
    assert len(world.light_sources) == 1


def test_split_stack_keeps_one_source_via_splitobj():
    """Pin (C): splitobj on a lit candle stack keeps one source on
    each half, re-ranged by candle_light_range of each side."""
    from core import mkobj

    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    stack = _lit(
        world, _obj("candle_0", otyp=ObjType.TALLOW_CANDLE, quan=9, pos=(6, 4)), range=4
    )
    assert candle_light_range(stack) == 4  # 9 candles
    child = mkobj.splitobj(world, stack, 4)  # parent 5, child 4
    facts = []
    if stack.quan != 5 or child.quan != 4:
        facts.append("quans: %r / %r" % (stack.quan, child.quan))
    by_id = {ls.id: ls for ls in world.light_sources}
    if sorted(by_id) != ["candle_0", child.id]:
        facts.append("sources: %r" % (sorted(by_id),))
    # 5 candles -> range 3, 4 candles -> range 3 (both re-ranged)
    if (
        by_id.get("candle_0", LightSource(x=0, y=0, range=-1, type=LS_OBJECT)).range
        != 3
    ):
        facts.append("parent range: %r" % (by_id.get("candle_0"),))
    if by_id.get(child.id, LightSource(x=0, y=0, range=-1, type=LS_OBJECT)).range != 3:
        facts.append("child range: %r" % (by_id.get(child.id),))
    if not stack.lamplit or not child.lamplit:
        facts.append("lamplit: parent=%r child=%r" % (stack.lamplit, child.lamplit))
    assert not facts, str(facts)


def test_split_stack_non_burning_keeps_no_source():
    """Pin (C): splitobj on an unlit stack creates no source."""
    from core import mkobj

    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    stack = _obj("candle_0", otyp=ObjType.TALLOW_CANDLE, quan=6, pos=(6, 4))
    world.items["candle_0"] = stack
    child = mkobj.splitobj(world, stack, 2)
    assert world.light_sources == []
    assert not stack.lamplit and not child.lamplit


def test_split_stack_on_a_lit_lamp_keeps_one_source():
    """Pin (C): a split of a lit oil lamp (not a candle) copies the
    source without re-ranging it."""
    from core import mkobj

    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    lamp = _lit(world, _obj("lamp_0", quan=2, pos=(6, 4)), range=3)
    child = mkobj.splitobj(world, lamp, 1)
    assert len(world.light_sources) == 2
    by_id = {ls.id: ls for ls in world.light_sources}
    assert set(by_id) == {"lamp_0", child.id}
    assert by_id["lamp_0"].range == 3 and by_id[child.id].range == 3
    assert lamp.lamplit and child.lamplit


def test_merge_collapses_two_sources_via_merged():
    """Pin (C): invent.merged on two lit candle stacks leaves one
    source, on the survivor, re-ranged by candle_light_range."""
    from core import invent

    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    survivor = _lit(
        world, _obj("candle_0", otyp=ObjType.WAX_CANDLE, quan=4, pos=(6, 4)), range=3
    )
    incoming = _lit(
        world, _obj("candle_1", otyp=ObjType.WAX_CANDLE, quan=5, pos=(6, 4)), range=3
    )
    assert invent.merged(world, survivor, incoming) is True
    facts = []
    if survivor.quan != 9:
        facts.append("survivor quan: %r" % (survivor.quan,))
    if "candle_1" in world.items:
        facts.append("incoming was not deleted")
    if [ls.id for ls in world.light_sources] != ["candle_0"]:
        facts.append("sources: %r" % (world.light_sources,))
    if world.light_sources and world.light_sources[0].range != 4:
        facts.append(
            "survivor range should be candle_light_range(9) == 4: %r"
            % (world.light_sources,)
        )
    if not survivor.lamplit:
        facts.append("survivor lost lamplit")
    assert not facts, str(facts)


def test_merge_src_into_dest_via_obj_merge_light_sources():
    """Pin (C): obj_merge_light_sources(src, dest) with src is not
    dest extinguishes src and re-ranges dest; src == dest (the
    candelabrum case) only re-ranges dest."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    dest = _lit(
        world, _obj("candle_0", otyp=ObjType.TALLOW_CANDLE, quan=2, pos=(6, 4)), range=2
    )
    src = _lit(
        world, _obj("candle_1", otyp=ObjType.TALLOW_CANDLE, quan=3, pos=(6, 4)), range=2
    )
    obj_merge_light_sources(world, src, dest)
    facts = []
    if src.lamplit or src.id in [ls.id for ls in world.light_sources]:
        facts.append("src not extinguished: %r" % (world.light_sources,))
    if [ls.id for ls in world.light_sources] != ["candle_0"]:
        facts.append("sources: %r" % (world.light_sources,))
    if world.light_sources and world.light_sources[0].range != 2:
        facts.append(
            "dest range should be candle_light_range(2) == 2: %r"
            % (world.light_sources,)
        )
    assert not facts, str(facts)
    # candelabrum arm: src is dest, no extinguish, only re-range
    lab = _lit(
        world,
        _obj("lab_0", otyp=ObjType.CANDELABRUM_OF_INVOCATION, spe=5, pos=(6, 4)),
        range=2,
    )
    obj_merge_light_sources(world, lab, lab)
    assert lab.lamplit
    by_id = {ls.id: ls for ls in world.light_sources}
    assert by_id["lab_0"].range == 3  # spe 5 -> 3


def test_snuff_light_source_extinguishes_a_burning_source_at_the_square():
    """Pin (C): snuff_light_source at a burning source's square
    removes it and clears lamplit; another square is a no-op."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    lamp = _lit(world, _obj("lamp_0", pos=(6, 4)), range=3)
    snuff_light_source(world, 7, 4)
    assert len(world.light_sources) == 1 and lamp.lamplit
    snuff_light_source(world, 6, 4)
    assert world.light_sources == [] and not lamp.lamplit


def test_snuff_light_source_leaves_an_unlit_source_alone():
    """Pin (C): a source whose item is not burning is not snuffed."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    item = _obj("lamp_0", pos=(6, 4))  # lamplit False
    world.items["lamp_0"] = item
    new_light_source(world, 6, 4, 3, LS_OBJECT, "lamp_0")
    snuff_light_source(world, 6, 4)
    assert len(world.light_sources) == 1


def test_snuff_light_source_leaves_artifact_light_alone():
    """Pin (C): a worn gold-dragon scale mail's light is not
    snuffed by snuff_light_source (the Sunsword arm)."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    mail = _lit(
        world,
        _obj(
            "mail_0", otyp=ObjType.GOLD_DRAGON_SCALE_MAIL, pos=(6, 4), owornmask=W_ARM
        ),
        range=3,
    )
    assert obj_is_burning(mail)
    snuff_light_source(world, 6, 4)
    assert len(world.light_sources) == 1 and mail.lamplit


def test_snuff_light_source_magic_lamp_takes_the_unattached_half():
    """Pin (C): snuff_light_source on a charged magic lamp removes
    the source and clears lamplit, but the BURN_OBJECT timer stays
    attached -- C's end_burn (timeout.c 1811) forces the unattached
    half for a magic lamp, so snuff never stops its timer."""
    from core.types import TimerFunc, TimerKind
    from core.timeout import obj_has_timer, start_timer

    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    lamp = _lit(
        world, _obj("mlamp_0", otyp=ObjType.MAGIC_LAMP, spe=1, pos=(6, 4)), range=3
    )
    assert start_timer(
        world, 10, TimerKind.OBJECT, TimerFunc.BURN_OBJECT, arg="mlamp_0"
    )
    assert obj_has_timer(world, lamp, TimerFunc.BURN_OBJECT)
    snuff_light_source(world, 6, 4)
    facts = []
    if world.light_sources or lamp.lamplit:
        facts.append("magic lamp not snuffed: %r" % (world.light_sources,))
    if not obj_has_timer(world, lamp, TimerFunc.BURN_OBJECT):
        facts.append(
            "magic lamp's BURN_OBJECT timer was stopped (C forces the unattached half)"
        )
    assert not facts, str(facts)


def test_merge_stops_the_losers_burn_timer():
    """Pin (C): obj_merge_light_sources(src, dest) with src is not
    dest calls end_burn(src, TRUE) -- the timer-attached half:
    src's BURN_OBJECT timer is stopped, its source removed and
    its lamplit cleared, and dest's source is re-ranged."""
    from core.types import TimerFunc, TimerKind
    from core.timeout import obj_has_timer, start_timer

    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    dest = _lit(
        world, _obj("candle_0", otyp=ObjType.TALLOW_CANDLE, quan=2, pos=(6, 4)), range=2
    )
    src = _lit(
        world, _obj("candle_1", otyp=ObjType.TALLOW_CANDLE, quan=3, pos=(6, 4)), range=2
    )
    assert start_timer(
        world, 10, TimerKind.OBJECT, TimerFunc.BURN_OBJECT, arg="candle_1"
    )
    assert obj_has_timer(world, src, TimerFunc.BURN_OBJECT)
    obj_merge_light_sources(world, src, dest)
    facts = []
    if obj_has_timer(world, src, TimerFunc.BURN_OBJECT):
        facts.append("loser's BURN_OBJECT timer still attached")
    if src.lamplit or src.id in [ls.id for ls in world.light_sources]:
        facts.append("loser not extinguished: %r" % (world.light_sources,))
    if [ls.id for ls in world.light_sources] != ["candle_0"]:
        facts.append("sources: %r" % (world.light_sources,))
    if world.light_sources and world.light_sources[0].range != 2:
        facts.append(
            "dest range should be candle_light_range(2) == 2: %r"
            % (world.light_sources,)
        )
    assert not facts, str(facts)


# ============================================================
# Phase D: the transient light (light.c 256-417)
# ============================================================
#
# show_transient_light with obj=None is a camera flash: a
# range-0 LS_OBJECT source with a null id, stamped at the
# passed square and TEMP_LIT only there.  With a lit object in
# flight (pos None, no carrier, no container -- the port's
# OBJ_FREE) the object is placed at the passed square for one
# vision_recalc and taken back off by clearing pos; monsters
# within ls.range**2 whose square can_see answers are flagged
# mtemplit.  transient_light_cleanup discards the flashes and
# clears the flags; find_mid / whereis_mon read the flat
# world.actors map by FM_* flag (lev != world.lev for
# FM_MIGRATE, mtame > 0 for FM_MYDOGS).


def _dark(world):
    for row in world.map.tiles:
        for tile in row:
            tile.lit = False


def _flash_world(monster=None):
    """A dark 13x9 world, hero at (6, 4), a goblin at (8, 4)
    unless `monster` overrides it."""
    if monster is None:
        monster = make_monster(pos=(8, 4))
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)), monsters=[monster])
    _dark(world)
    return world, monster


def test_camera_flash_lights_only_its_square_and_flags_a_seen_monster():
    """Pin (D): show_transient_light(None, 8, 4) on a dark map adds
    one range-0 LS_OBJECT / null-id flash at (8, 4); the goblin
    on that square is IN_SIGHT and flagged mtemplit."""
    world, goblin = _flash_world()
    show_transient_light(world, None, 8, 4)
    facts = []
    if len(world.light_sources) != 1:
        facts.append("expected one flash, got %r" % (world.light_sources,))
    else:
        ls = world.light_sources[0]
        if (ls.x, ls.y, ls.range, ls.type, ls.id) != (8, 4, 0, LS_OBJECT, None):
            facts.append("flash fields differ: %r" % (ls,))
        if not ls.flags & LSF_SHOW:
            facts.append("flash not shown")
    if not can_see(world, (8, 4)):
        facts.append("flash square not IN_SIGHT")
    if not goblin.mtemplit:
        facts.append("goblin on the flash square not flagged mtemplit")
    if can_see(world, (9, 4)):
        facts.append("dark square beside the flash is IN_SIGHT")
    assert not facts, str(facts)


def test_camera_flash_on_an_already_lit_square_adds_nothing():
    """Pin (D): an already-lit square returns without adding a
    flash (light.c 266-268)."""
    world, goblin = _flash_world()
    world.map.tiles[4][8].lit = True
    show_transient_light(world, None, 8, 4)
    assert world.light_sources == []
    assert not goblin.mtemplit


def test_two_camera_flashes_do_not_accumulate_into_one():
    """Pin (D): two flashes on different squares add two sources;
    a repeated flash on the same square is still a second entry
    until cleanup discards both (light.c 272 prepends)."""
    world, _goblin = _flash_world()
    show_transient_light(world, None, 8, 4)
    show_transient_light(world, None, 8, 5)
    facts = []
    if len(world.light_sources) != 2:
        facts.append("expected two flashes, got %r" % (world.light_sources,))
    if sorted((ls.x, ls.y) for ls in world.light_sources) != [(8, 4), (8, 5)]:
        facts.append("flash squares differ: %r" % (world.light_sources,))
    assert not facts, str(facts)


def test_transient_light_cleanup_removes_flashes_and_flags():
    """Pin (D): cleanup discards the flashes and unflags the
    mtemplit monsters; the dark square goes back to not-seen."""
    world, goblin = _flash_world()
    show_transient_light(world, None, 8, 4)
    assert goblin.mtemplit
    transient_light_cleanup(world)
    facts = []
    if world.light_sources:
        facts.append("flashes remain: %r" % (world.light_sources,))
    if goblin.mtemplit:
        facts.append("mtemplit still set after cleanup")
    if can_see(world, (8, 4)):
        facts.append("flash square still IN_SIGHT after cleanup")
    assert not facts, str(facts)


def test_transient_light_cleanup_keeps_real_sources_and_unflagged():
    """Pin (D): cleanup keeps a real LS_OBJECT source and leaves a
    flagged-but-dead monster's mtemplit alone (C walks fmon and
    skips DEADMONSTER)."""
    world, goblin = _flash_world()
    world.items["lamp_0"] = _lamp(pos=(6, 2))
    new_light_source(world, 6, 2, 3, LS_OBJECT, "lamp_0")
    goblin.alive = False
    goblin.mtemplit = True
    transient_light_cleanup(world)
    assert [ls.id for ls in world.light_sources] == ["lamp_0"]
    assert goblin.mtemplit is True


def test_discard_flashes_keeps_real_and_monster_sources():
    """Pin (D): discard_flashes deletes only LS_OBJECT entries
    with a null id; real LS_OBJECT and LS_MONSTER sources stay."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    new_light_core(world, 8, 4, 0, LS_OBJECT, None)
    new_light_core(world, 8, 5, 0, LS_OBJECT, None)
    new_light_source(world, 6, 2, 3, LS_OBJECT, "lamp_0")
    new_light_source(world, 7, 4, 3, LS_MONSTER, "goblin_0")
    discard_flashes(world)
    assert sorted(ls.id for ls in world.light_sources) == ["goblin_0", "lamp_0"]


def test_thrown_lit_object_flashes_at_the_passed_square_and_returns():
    """Pin (D): a lit lamp in flight (pos None) with a source is
    placed at the passed square for one recalc -- the goblin
    within range is flagged -- and taken back off (pos None)
    afterwards."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    _dark(world)
    goblin = make_monster(pos=(8, 4))
    world.actors[goblin.id] = goblin
    lamp = _obj("lamp_0", pos=None)
    lamp.lamplit = True
    world.items["lamp_0"] = lamp
    new_light_source(world, 5, 5, 3, LS_OBJECT, "lamp_0")
    show_transient_light(world, lamp, 6, 4)
    facts = []
    if lamp.pos is not None:
        facts.append("lamp left on the map: %r" % (lamp.pos,))
    if not goblin.mtemplit:
        facts.append("goblin within range 3 not flagged")
    # the flash's recalc is still on screen; a fresh
    # vision_recalc with the lamp off the map is dark
    # again (the source resolves to OBJ_FREE, unshown).
    vision_recalc(world)
    if can_see(world, (6, 4)):
        facts.append("hero square IN_SIGHT after a fresh recalc")
    assert not facts, str(facts)


def test_thrown_object_without_a_source_adds_nothing():
    """Pin (D): an in-flight object with no LS_OBJECT source
    aborts the flash (light.c 286-292) and stays in flight."""
    world, goblin = _flash_world()
    lamp = _obj("lamp_0", pos=None)
    world.items["lamp_0"] = lamp
    show_transient_light(world, lamp, 6, 4)
    assert world.light_sources == []
    assert lamp.pos is None
    assert not goblin.mtemplit


def test_thrown_object_not_in_flight_adds_nothing():
    """Pin (D): an object on the floor (pos set) or carried is
    not OBJ_FREE, so the flash aborts and adds nothing."""
    world, goblin = _flash_world()
    floor_lamp = _obj("floor_0", pos=(6, 2))
    world.items["floor_0"] = floor_lamp
    new_light_source(world, 6, 2, 3, LS_OBJECT, "floor_0")
    show_transient_light(world, floor_lamp, 6, 4)
    assert len(world.light_sources) == 1
    assert floor_lamp.pos == (6, 2)
    assert not goblin.mtemplit


def test_find_mid_truth_table():
    """Pin (D): find_mid gates by FM_* in C's order -- FM_YOU
    (hero id), FM_FMON (level-local, living), FM_MIGRATE
    (off-level), FM_MYDOGS (tame) -- and None answers None."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    local = make_monster(pos=(8, 4))
    migrated = make_monster(kind="orc", pos=(1, 1), lev=2)
    tame = make_monster(kind="bat", pos=(7, 4), mtame=1)
    dead = make_monster(kind="orc", pos=(9, 4), alive=False, id="kobold_0")
    world.actors.update(
        {
            local.id: local,
            migrated.id: migrated,
            tame.id: tame,
            dead.id: dead,
        }
    )
    facts = []
    if find_mid(world, None, FM_EVERYWHERE) is not None:
        facts.append("None did not answer None")
    if find_mid(world, "player", FM_YOU) is not world.hero:
        facts.append("FM_YOU did not answer the hero")
    if find_mid(world, "player", FM_FMON) is not None:
        facts.append("FM_FMON answered for the hero")
    if find_mid(world, local.id, FM_FMON) is not local:
        facts.append("FM_FMON did not answer the local monster")
    if find_mid(world, local.id, FM_MIGRATE) is not None:
        facts.append("FM_MIGRATE answered for a local monster")
    if find_mid(world, migrated.id, FM_MIGRATE) is not migrated:
        facts.append("FM_MIGRATE did not answer the off-level monster")
    if find_mid(world, migrated.id, FM_FMON) is not None:
        facts.append("FM_FMON answered for an off-level monster")
    if find_mid(world, tame.id, FM_MYDOGS) is not tame:
        facts.append("FM_MYDOGS did not answer the tame monster")
    if find_mid(world, local.id, FM_MYDOGS) is not None:
        facts.append("FM_MYDOGS answered for a wild monster")
    if find_mid(world, dead.id, FM_FMON) is not None:
        facts.append("FM_FMON answered for a dead monster")
    if find_mid(world, dead.id, FM_EVERYWHERE) is not None:
        facts.append("FM_EVERYWHERE answered for a dead monster")
    if find_mid(world, "nope", FM_EVERYWHERE) is not None:
        facts.append("unknown id did not answer None")
    assert not facts, str(facts)


def test_whereis_mon_truth_table():
    """Pin (D): whereis_mon returns the first FM_* flag whose
    chain holds `mon`, by identity; a value-equal twin that is
    not in world.actors answers 0."""
    world = make_world(make_map(13, 9), hero=make_hero(pos=(6, 4)))
    local = make_monster(pos=(8, 4))
    migrated = make_monster(kind="orc", pos=(1, 1), lev=2)
    tame = make_monster(kind="bat", pos=(7, 4), mtame=1)
    world.actors.update({local.id: local, migrated.id: migrated, tame.id: tame})
    facts = []
    if whereis_mon(world, world.hero, FM_YOU) != FM_YOU:
        facts.append("hero did not answer FM_YOU")
    if whereis_mon(world, world.hero, FM_FMON) != 0:
        facts.append("hero answered FM_FMON")
    if whereis_mon(world, local, FM_EVERYWHERE) != FM_FMON:
        facts.append("local did not answer FM_FMON")
    if whereis_mon(world, migrated, FM_EVERYWHERE) != FM_MIGRATE:
        facts.append("off-level did not answer FM_MIGRATE")
    if whereis_mon(world, tame, FM_EVERYWHERE) != FM_FMON:
        facts.append("tame local did not answer FM_FMON first")
    if whereis_mon(world, tame, FM_MYDOGS) != FM_MYDOGS:
        facts.append("tame did not answer FM_MYDOGS")
    if whereis_mon(world, local, FM_MIGRATE) != 0:
        facts.append("local answered FM_MIGRATE")
    twin = make_monster(pos=(8, 4))
    if whereis_mon(world, twin, FM_EVERYWHERE) != 0:
        facts.append("value-equal twin answered a chain")
    assert not facts, str(facts)


def test_flash_flags_only_can_see_monsters_within_range_squared():
    """Pin (D): the mtemplit walk is dist2 <= range**2 AND
    can_see -- a monster behind a wall, or beyond range**2,
    is not flagged by a range-3 flash."""
    m = make_map(13, 9, walls=[(7, 4)])
    world = make_world(map=m, hero=make_hero(pos=(6, 4)))
    _dark(world)
    near = make_monster(pos=(8, 4))
    far = make_monster(kind="orc", pos=(10, 4))
    world.actors.update({near.id: near, far.id: far})
    lamp = _obj("lamp_0", pos=None)
    lamp.lamplit = True
    world.items["lamp_0"] = lamp
    new_light_source(world, 5, 5, 3, LS_OBJECT, "lamp_0")
    show_transient_light(world, lamp, 6, 4)
    facts = []
    if near.mtemplit:
        facts.append("monster behind the wall was flagged")
    if far.mtemplit:
        facts.append("monster beyond range**2 was flagged")
    assert not facts, str(facts)


def test_angel_arrival_lights_its_square_then_the_light_is_gone(monkeypatch):
    """Pin (D): msummon's 'A'-class flash (minion.c 160-168, 181-186):
    a summoned angel flashes its square via show_transient_light,
    then the xlight tail runs transient_light_cleanup -- no light
    source (and no mtemplit flag) is left, and the dark square is
    not IN_SIGHT afterwards.  A blind hero flashes nothing
    (minion.c 160's !Blind gate)."""
    from core import light as _light_mod
    from core import makemon as _makemon_mod
    from core import minion
    from core.monst import MONS
    from core.monst_defs import S_ANGEL
    from conftest import SeqRng

    ptr = MONS[minion.PM_ANGEL]
    assert ptr is not None and ptr.mlet == S_ANGEL

    def fake_makemon(world, rng, ptr, pos, flags):
        summoned = make_monster(
            kind="angel", pos=pos, hp=20, max_hp=20, ac=10, mdata=ptr, mnum=ptr.pmidx
        )
        world.actors[summoned.id] = summoned
        return summoned

    monkeypatch.setattr(_makemon_mod, "makemon", fake_makemon)
    flashes = []
    real_flash = _light_mod.show_transient_light

    def spy(world, obj, x, y, rng=None):
        flashes.append((obj, x, y))
        real_flash(world, obj, x, y, rng=rng)

    monkeypatch.setattr(_light_mod, "show_transient_light", spy)

    def _summon(hero_kw):
        summoner = make_monster(
            kind="angel",
            pos=(6, 4),
            hp=20,
            max_hp=20,
            ac=10,
            mdata=ptr,
            mnum=ptr.pmidx,
            id="summoner_0",
        )
        world = make_world(hero=make_hero(pos=(6, 4), **hero_kw), monsters=[summoner])
        _dark(world)
        minion.msummon(world, "summoner_0", SeqRng(1, 1))
        return world

    # blind: the flash gate is !Blind, so no flash is attempted
    blind_world = _summon({"blind": 1})
    assert flashes == [], flashes
    assert blind_world.light_sources == []

    # sighted: one flash at the summoned angel's square, then cleanup
    flashes.clear()
    world = _summon({})
    assert flashes == [(None, 6, 4)], flashes
    assert world.light_sources == [], world.light_sources
    assert not any(mon.mtemplit for mon in world.actors.values())
    vision_recalc(world)
    assert not can_see(world, (6, 4))


# ============================================================
# Phase E1: the burning lifecycle (timeout.c 1344-1844)
# ============================================================
#
# begin_burn / end_burn / cleanup_burn / burn_object under their
# C names, in core/timeout.py.  The fuel ladder is C's: an oil
# lamp / lantern buckets at 150 / 100 / 50 / 25 and a candle /
# candelabrum at 75 / 15; a successful start_timer debits `age`
# by `turns` (the fuel remaining once the burn finishes) and a
# fresh light (already_lit False) creates the LS_OBJECT source.
# burn_object fires on the current turn at the milestone ages;
# a timer that fired while the hero was away settles in one
# step (how_long = world.turn - timeout).  Messages are
# MessageEvents in C's Yname2 / an(xname) / Shk_Your forms.


_E1 = (13, 9)


def _burn_world(hero_pos=(6, 4), blind=0, **hero_kw):
    hero_kw.setdefault("blind", blind)
    return make_world(make_map(*_E1), hero=make_hero(pos=hero_pos, **hero_kw))


def _burn_obj(id, otyp, pos, age, **kw):
    """An item, plus the world wiring a carried item needs: when
    `carrier` is named, the item is registered in that actor's
    inventory (the make_world convention), so _obj_where answers
    OBJ_INVENT / OBJ_MINVENT instead of OBJ_FLOOR."""
    return _obj(id, otyp=otyp, pos=pos, age=age, **kw)


def _carry(world, item, mon_id):
    item.carrier = mon_id
    world.actors[mon_id].inventory.append(item)
    return item


def _messages(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _begin_burn_oil_lamp_buckets_at_150_100_50_25_and_zero():
    """Pin (E1): begin_burn on an oil lamp arms the next fuel
    milestone and debits `age` by the timer length (timeout.c
    1734-1746): 200 -> 50 remaining, 151 -> 150, 150 -> 100,
    100 -> 50, 51 -> 50, 26 -> 25, 25 -> 0 (no timer), and 0
    answers before any of it."""
    facts = []
    for age, after, turns in (
        (200, 150, 50),  # next milestone down is 150: timer 50, age 150
        (151, 150, 1),
        (150, 100, 50),
        (101, 100, 1),
        (100, 50, 50),
        (51, 50, 1),
        (26, 25, 1),
        (25, 0, 25),  # below the ladder: turns = age, age debited to 0
        (10, 0, 10),
    ):
        world = _burn_world()
        lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), age)
        world.items["lamp_0"] = lamp
        begin_burn(world, lamp, False)
        if lamp.age != after:
            facts.append(f"age {age}: expected {after} remaining, got {lamp.age}")
        if not lamp.lamplit:
            facts.append(f"age {age}: lamp not lit")
        if peek_timer(world, TimerFunc.BURN_OBJECT, arg="lamp_0") != world.turn + turns:
            facts.append(f"age {age}: timer not armed for {turns} turns")
        if [ls.id for ls in world.light_sources] != ["lamp_0"]:
            facts.append(f"age {age}: no LS_OBJECT source: {world.light_sources!r}")
    world = _burn_world()
    dead = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 0)
    world.items["lamp_0"] = dead
    begin_burn(world, dead, False)
    if dead.lamplit or world.timers or world.light_sources:
        facts.append("age 0: begin_burn did not answer early")
    assert not facts, str(facts)


def test_begin_burn_oil_lamp_buckets_at_150_100_50_25_and_zero():
    _begin_burn_oil_lamp_buckets_at_150_100_50_25_and_zero()


def _begin_burn_candle_buckets_and_radius():
    """Pin (E1): a candle buckets at 75 / 15 and lights at
    candle_light_range (timeout.c 1750-1760); a candelabrum
    with 8 candles lights at radius 4."""
    facts = []
    for age, after, turns in (
        (100, 75, 25),  # next milestone down is 75: timer 25, age 75
        (76, 75, 1),
        (75, 15, 60),
        (16, 15, 1),
        (15, 0, 15),  # below the ladder: turns = age, age debited to 0
        (10, 0, 10),
        (1, 0, 1),
    ):
        world = _burn_world()
        candle = _burn_obj("candle_0", ObjType.TALLOW_CANDLE, (6, 4), age)
        world.items["candle_0"] = candle
        begin_burn(world, candle, False)
        if candle.age != after:
            facts.append(
                f"candle age {age}: expected {after} remaining, got {candle.age}"
            )
        if (
            peek_timer(world, TimerFunc.BURN_OBJECT, arg="candle_0")
            != world.turn + turns
        ):
            facts.append(f"candle age {age}: timer not armed for {turns} turns")
    world = _burn_world()
    wax = _burn_obj("wax_0", ObjType.WAX_CANDLE, (6, 4), 30, quan=4)
    world.items["wax_0"] = wax
    begin_burn(world, wax, False)
    if [ls.range for ls in world.light_sources] != [3]:
        facts.append(f"4 wax candles: expected radius 3, got {world.light_sources!r}")
    world = _burn_world()
    menorah = _burn_obj(
        "menorah_0", ObjType.CANDELABRUM_OF_INVOCATION, (6, 4), 30, spe=8
    )
    world.items["menorah_0"] = menorah
    begin_burn(world, menorah, False)
    if [ls.range for ls in world.light_sources] != [4]:
        facts.append(
            f"8-candle candelabrum: expected radius 4, got {world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_begin_burn_candle_buckets_and_radius():
    _begin_burn_candle_buckets_and_radius()


def _begin_burn_potion_oil_diluted_and_radius_1():
    """Pin (E1): a potion of oil burns `age` (diluted: 3/4
    rounded up, timeout.c 1727-1732) at radius 1."""
    facts = []
    for age, diluted, turns in ((10, False, 10), (10, True, 8), (9, True, 7)):
        world = _burn_world()
        pot = _burn_obj("pot_0", ObjType.POT_OIL, (6, 4), age, odiluted=diluted)
        world.items["pot_0"] = pot
        begin_burn(world, pot, False)
        if pot.age != age - turns:
            facts.append(
                f"age {age} diluted={diluted}: expected {age - turns} remaining, got {pot.age}"
            )
        if [ls.range for ls in world.light_sources] != [1]:
            facts.append(
                f"age {age} diluted={diluted}: expected radius 1, got {world.light_sources!r}"
            )
    assert not facts, str(facts)


def test_begin_burn_potion_oil_diluted_and_radius_1():
    _begin_burn_potion_oil_diluted_and_radius_1()


def _begin_burn_magic_lamp_has_no_timer():
    """Pin (E1): a magic lamp stays lit with no timer and no
    age debit (timeout.c 1722-1725)."""
    world = _burn_world()
    lamp = _burn_obj("mlamp_0", ObjType.MAGIC_LAMP, (6, 4), 5)
    world.items["mlamp_0"] = lamp
    begin_burn(world, lamp, False)
    facts = []
    if not lamp.lamplit:
        facts.append("magic lamp not lit")
    if lamp.age != 5:
        facts.append(f"magic lamp age debited: {lamp.age}")
    if world.timers:
        facts.append(f"magic lamp got a timer: {world.timers!r}")
    if [ls.id for ls in world.light_sources] != ["mlamp_0"]:
        facts.append(f"magic lamp got no source: {world.light_sources!r}")
    assert not facts, str(facts)


def test_begin_burn_magic_lamp_has_no_timer():
    _begin_burn_magic_lamp_has_no_timer()


def _begin_burn_duplicate_timer_clears_lamplit():
    """Pin (E1): a second begin_burn while the timer runs fails
    start_timer and clears lamplit (timeout.c 1775-1783)."""
    world = _burn_world()
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 200)
    world.items["lamp_0"] = lamp
    begin_burn(world, lamp, False)
    assert lamp.lamplit and lamp.age == 150
    begin_burn(world, lamp, False)
    assert not lamp.lamplit, "duplicate start_timer should clear lamplit"
    assert len(world.timers) == 1, "only the first timer survives"


def test_begin_burn_duplicate_timer_clears_lamplit():
    _begin_burn_duplicate_timer_clears_lamplit()


def _begin_burn_already_lit_creates_no_source():
    """Pin (E1): already_lit=True re-arms the timer without a
    second light source (timeout.c 1789-1796)."""
    world = _burn_world()
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 200)
    world.items["lamp_0"] = lamp
    begin_burn(world, lamp, False)  # age 200 -> 150, timer due in 50
    # already_lit=True re-arms the timer without a second source
    # (timeout.c 1789-1796).  Stop the first timer first -- the
    # duplicate guard rejects a second start_timer while the old
    # one is still queued.
    from core.timeout import stop_timer

    stop_timer(world, TimerFunc.BURN_OBJECT, arg="lamp_0")
    begin_burn(world, lamp, True)  # age 150 -> 100, timer due in 50
    facts = []
    if len(world.light_sources) != 1:
        facts.append(f"already_lit added a source: {world.light_sources!r}")
    if lamp.age != 100:
        facts.append(f"expected re-arm to age 100, got {lamp.age}")
    if peek_timer(world, TimerFunc.BURN_OBJECT, arg="lamp_0") != world.turn + 50:
        facts.append("already_lit timer not armed for 50 turns")
    if not lamp.lamplit:
        facts.append("already_lit re-arm did not light the lamp")
    assert not facts, str(facts)


def test_begin_burn_already_lit_creates_no_source():
    _begin_burn_already_lit_creates_no_source()


def _end_burn_timer_attached_credits_unused_turns():
    """Pin (E1): end_burn with a timer attached stops it and
    credits the unused turns back into `age` (cleanup_burn,
    timeout.c 1827-1844), then removes the source."""
    world = _burn_world()
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 200)
    world.items["lamp_0"] = lamp
    begin_burn(world, lamp, False)  # age 200 -> 50, timer due in 150
    world.turn += 30
    end_burn(world, lamp, True)
    facts = []
    if lamp.age != 50 + 120:
        facts.append(
            f"expected 170 age after crediting 120 unused turns, got {lamp.age}"
        )
    if lamp.lamplit or world.timers or world.light_sources:
        facts.append(
            f"end_burn left state: lamplit={lamp.lamplit} timers={world.timers!r} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_end_burn_timer_attached_credits_unused_turns():
    _end_burn_timer_attached_credits_unused_turns()


def _end_burn_unattached_and_not_lit_noops():
    """Pin (E1): end_burn without a timer removes only the
    source and clears lamplit; a not-lit item answers
    nothing (timeout.c 1806-1808)."""
    world = _burn_world()
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 200)
    _lit(world, lamp, range=3)
    end_burn(world, lamp, False)
    facts = []
    if lamp.lamplit or world.light_sources:
        facts.append(
            f"unattached end_burn left state: lamplit={lamp.lamplit} sources={world.light_sources!r}"
        )
    if lamp.age != 200:
        facts.append(f"unattached end_burn touched age: {lamp.age}")
    end_burn(world, lamp, True)
    if lamp.lamplit or world.light_sources or lamp.age != 200:
        facts.append("end_burn on a not-lit item was not a no-op")
    assert not facts, str(facts)


def test_end_burn_unattached_and_not_lit_noops():
    _end_burn_unattached_and_not_lit_noops()


def _end_burn_magic_lamp_forces_unattached():
    """Pin (E1): end_burn on a magic lamp takes the unattached
    half even when called with timer_attached=True
    (timeout.c 1811-1812)."""
    world = _burn_world()
    lamp = _burn_obj("mlamp_0", ObjType.MAGIC_LAMP, (6, 4), 5)
    _lit(world, lamp, range=3)
    end_burn(world, lamp, True)
    assert not lamp.lamplit and not world.light_sources


def test_end_burn_magic_lamp_forces_unattached():
    _end_burn_magic_lamp_forces_unattached()


def _cleanup_burn_credits_expire_minus_now():
    """Pin (E1): cleanup_burn removes the source, credits
    expire_time - world.turn back into `age` and clears
    lamplit (timeout.c 1827-1844)."""
    world = _burn_world()
    world.turn = 10
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 50)
    _lit(world, lamp, range=3)
    cleanup_burn(world, lamp, expire_time=70)
    facts = []
    if lamp.age != 110:
        facts.append(f"expected 110 after crediting 60 unused turns, got {lamp.age}")
    if lamp.lamplit or world.light_sources:
        facts.append(
            f"cleanup_burn left state: lamplit={lamp.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_cleanup_burn_credits_expire_minus_now():
    _cleanup_burn_credits_expire_minus_now()


def _burn_object_lamp_milestones_rearm():
    """Pin (E1): a lit oil lamp at 150 / 100 / 50 flickers and
    re-arms to the next milestone; 25 warns "about to go out";
    a default age falls through to begin_burn (timeout.c
    1474-1544)."""
    facts = []
    for age, message in (
        # carried: C's Yname2 (objnam.c 2407) -- "Your oil lamp ..."
        (150, "Your oil lamp flickers."),
        (100, "Your oil lamp flickers."),
        (50, "Your oil lamp flickers considerably."),
        (25, "Your oil lamp seems about to go out."),
    ):
        world = _burn_world()
        lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), age, name="oil lamp")
        _carry(world, lamp, "player")
        _lit(world, lamp, range=3)
        vision_recalc(world)
        events = burn_object(world, lamp, world.turn)
        if _messages(events) != [message]:
            facts.append(f"age {age}: expected {message!r}, got {_messages(events)!r}")
        if lamp.age != age - (age - {150: 100, 100: 50, 50: 25, 25: 0}[age]):
            facts.append(f"age {age}: expected re-arm debit, got age {lamp.age}")
        if peek_timer(world, TimerFunc.BURN_OBJECT, arg="lamp_0") != world.turn + (
            age - {150: 100, 100: 50, 50: 25, 25: 0}[age]
        ):
            facts.append(f"age {age}: timer not re-armed to the next milestone")
    world = _burn_world()
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 80, name="oil lamp")
    _carry(world, lamp, "player")
    _lit(world, lamp, range=3)
    vision_recalc(world)
    events = burn_object(world, lamp, world.turn)
    if _messages(events) != []:
        facts.append(f"default age 80 should stay silent, got {_messages(events)!r}")
    if lamp.age != 50:
        facts.append(f"default age 80: expected re-arm to 50, got {lamp.age}")
    assert not facts, str(facts)


def test_burn_object_lamp_milestones_rearm():
    _burn_object_lamp_milestones_rearm()


def _burn_object_lamp_run_out_ends_burn():
    """Pin (E1): a lamp at 0 says it went out and end_burns
    without re-arming (timeout.c 1507-1530)."""
    world = _burn_world()
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 0, name="oil lamp")
    _carry(world, lamp, "player")
    _lit(world, lamp, range=3)
    vision_recalc(world)
    events = burn_object(world, lamp, world.turn)
    facts = []
    # C 1519: pline("%s has gone out.", Yname2(obj))
    if _messages(events) != ["Your oil lamp has gone out."]:
        facts.append(f"unexpected messages: {_messages(events)!r}")
    if lamp.lamplit or world.light_sources or world.timers:
        facts.append(
            f"run-out left state: lamplit={lamp.lamplit} sources={world.light_sources!r} timers={world.timers!r}"
        )
    assert not facts, str(facts)


def test_burn_object_lamp_run_out_ends_burn():
    _burn_object_lamp_run_out_ends_burn()


def _burn_object_floor_lamp_lines_use_an_xname():
    """Pin (E1): floor lamps read `an(xname(obj))` -- "You see
    an oil lamp flicker considerably." at 50 and "You see an
    oil lamp go out." at 0 (timeout.c 1353, 1525)."""
    facts = []
    for age, message in (
        (50, "You see an oil lamp flicker considerably."),
        (0, "You see an oil lamp go out."),
    ):
        world = _burn_world()
        lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (8, 4), age, name="oil lamp")
        _lit(world, lamp, range=3)
        vision_recalc(world)
        events = burn_object(world, lamp, world.turn)
        if _messages(events) != [message]:
            facts.append(
                f"floor age {age}: expected {message!r}, got {_messages(events)!r}"
            )
    assert not facts, str(facts)


def test_burn_object_floor_lamp_lines_use_an_xname():
    _burn_object_floor_lamp_lines_use_an_xname()


def _burn_object_lantern_dimming_and_hallucination():
    """Pin (E1): a brass lantern at 150 / 100 / 50 / 25 says
    "Your lantern is getting dim."; a hallucinating hero gets
    the second line, "Batteries have not been invented yet."
    (timeout.c 1359-1376)."""
    facts = []
    for age in (150, 100, 50, 25):
        world = _burn_world()
        lantern = _burn_obj(
            "lantern_0", ObjType.BRASS_LANTERN, (6, 4), age, name="brass lantern"
        )
        _carry(world, lantern, "player")
        _lit(world, lantern, range=3)
        vision_recalc(world)
        events = burn_object(world, lantern, world.turn)
        if _messages(events) != ["Your lantern is getting dim."]:
            facts.append(f"lantern age {age}: got {_messages(events)!r}")
    world = _burn_world(hallucinating=1)
    lantern = _burn_obj(
        "lantern_0", ObjType.BRASS_LANTERN, (6, 4), 150, name="brass lantern"
    )
    _carry(world, lantern, "player")
    _lit(world, lantern, range=3)
    vision_recalc(world)
    events = burn_object(world, lantern, world.turn)
    if _messages(events) != [
        "Your lantern is getting dim.",
        "Batteries have not been invented yet.",
    ]:
        facts.append(f"hallucinating lantern: got {_messages(events)!r}")
    assert not facts, str(facts)


def test_burn_object_lantern_dimming_and_hallucination():
    _burn_object_lantern_dimming_and_hallucination()


def _burn_object_candle_milestones_and_consumed():
    """Pin (E1): a carried wax candle at 75 / 15 flickers and
    re-arms; at 0 it is consumed (useupall) and its light
    source goes (timeout.c 1546-1657)."""
    facts = []
    for age, message in (
        (75, "Your candle is getting short."),
        (15, "Your candle's flame flickers low!"),  # C 1573: the 's is on the candle
    ):
        world = _burn_world()
        candle = _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (6, 4), age, name="wax candle", quan=1
        )
        _carry(world, candle, "player")
        _lit(world, candle, range=2)
        vision_recalc(world)
        events = burn_object(world, candle, world.turn)
        if _messages(events) != [message]:
            facts.append(
                f"candle age {age}: expected {message!r}, got {_messages(events)!r}"
            )
        if not world.timers:
            facts.append(f"candle age {age}: milestone did not re-arm")
    world = _burn_world()
    candle = _burn_obj(
        "candle_0", ObjType.WAX_CANDLE, (6, 4), 0, name="wax candle", quan=1
    )
    _carry(world, candle, "player")
    _lit(world, candle, range=2)
    vision_recalc(world)
    events = burn_object(world, candle, world.turn)
    # C 1612-1613 + 1626-1630: Yname2 + the post message ("Its flame dies.")
    if _messages(events) != ["Your wax candle is consumed!", "Its flame dies."]:
        facts.append(f"candle run-out: got {_messages(events)!r}")
    if candle.lamplit or world.light_sources:
        facts.append(
            f"candle run-out left state: lamplit={candle.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_burn_object_candle_milestones_and_consumed():
    _burn_object_candle_milestones_and_consumed()


def _burn_object_floor_candle_lines():
    """Pin (E1): a floor wax candle reads "You see a candle getting
    short." / "You see a candle's flame flicker low!" / "You see a wax
    candle consumed!" + "Its flame dies."  C hard-codes the word
    "candle" at 75 / 15 (timeout.c 1559-1564, 1577-1583) and uses
    `an(xname(obj))` only for the consumed line (1620-1621)."""
    facts = []
    for age, messages in (
        (75, ["You see a candle getting short."]),  # C 1560: "a " + "candle"
        (15, ["You see a candle's flame flicker low!"]),  # C 1578
        (0, ["You see a wax candle consumed!", "Its flame dies."]),  # C 1620, 1630
    ):
        world = _burn_world()
        candle = _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (8, 4), age, name="wax candle", quan=1
        )
        _lit(world, candle, range=2)
        vision_recalc(world)
        events = burn_object(world, candle, world.turn)
        if _messages(events) != messages:
            facts.append(
                f"floor candle age {age}: expected {messages!r}, "
                f"got {_messages(events)!r}"
            )
    assert not facts, str(facts)


def test_burn_object_floor_candle_lines():
    _burn_object_floor_candle_lines()


def test_burn_object_floor_candelabrum_lines():
    """Pin (E1): a FLOOR candelabrum keeps C's lead word -- "a
    candelabrum's candle getting short." / "a candelabrum's candle's
    flame flicker low!" / "a candelabrum's flame die."
    (timeout.c 1559-1564, 1577-1583, 1599-1601).

    This is the arm the phase-E1 draft got wrong: it built the floor
    line from `an(xname(obj))`, which named the object instead of the
    candle, and the age-15 lead then doubled the possessive
    ("a candelabrum's's flame")."""
    facts = []
    for age, messages in (
        (75, ["You see a candelabrum's candle getting short."]),
        (15, ["You see a candelabrum's candle's flame flicker low!"]),
        (0, ["You see a candelabrum's flame die."]),
    ):
        world = _burn_world()
        menorah = _burn_obj(
            "menorah_0",
            ObjType.CANDELABRUM_OF_INVOCATION,
            (8, 4),
            age,
            name="candelabrum of invocation",
            spe=1,
        )
        _lit(world, menorah, range=3)
        vision_recalc(world)
        events = burn_object(world, menorah, world.turn)
        if _messages(events) != messages:
            facts.append(
                f"floor menorah age {age}: expected {messages!r}, "
                f"got {_messages(events)!r}"
            )
    assert not facts, str(facts)


def test_burn_object_floor_candelabrum_many_candles_are_plural():
    """Pin (E1): a candelabrum with more than one candle takes C's
    `many` arm -- "candles getting short." / "candles' flames flicker
    low!" / "flames die." (timeout.c 1561-1563, 1579-1581, 1600-1601,
    where `many = menorah ? obj->spe > 1 : obj->quan > 1`)."""
    facts = []
    for age, messages in (
        (75, ["You see a candelabrum's candles getting short."]),
        (15, ["You see a candelabrum's candles' flames flicker low!"]),
        (0, ["You see a candelabrum's flames die."]),
    ):
        world = _burn_world()
        menorah = _burn_obj(
            "menorah_0",
            ObjType.CANDELABRUM_OF_INVOCATION,
            (8, 4),
            age,
            name="candelabrum of invocation",
            spe=3,
        )
        _lit(world, menorah, range=3)
        vision_recalc(world)
        events = burn_object(world, menorah, world.turn)
        if _messages(events) != messages:
            facts.append(
                f"floor menorah (spe 3) age {age}: expected {messages!r}, "
                f"got {_messages(events)!r}"
            )
    assert not facts, str(facts)


def test_burn_object_floor_candle_stack_lines_are_plural():
    """Pin (E1): a floor STACK of candles takes `many` through the
    literal "candle" wording -- "some candles getting short." / "some
    candles' flames flicker low!" -- and the consumed line uses the
    plural xname: "You see some wax candles consumed!" plus the plural
    post message "Their flames die." (timeout.c 1561-1563, 1579-1581,
    1620-1630)."""
    facts = []
    for age, messages in (
        (75, ["You see some candles getting short."]),
        (15, ["You see some candles' flames flicker low!"]),
        (0, ["You see some wax candles consumed!", "Their flames die."]),
    ):
        world = _burn_world()
        candle = _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (8, 4), age, name="wax candle", quan=2
        )
        _lit(world, candle, range=2)
        vision_recalc(world)
        events = burn_object(world, candle, world.turn)
        if _messages(events) != messages:
            facts.append(
                f"floor candle stack age {age}: expected {messages!r}, "
                f"got {_messages(events)!r}"
            )
    assert not facts, str(facts)


def test_burn_object_candle_post_message_hallucination_and_blind():
    """Pin (E1): C's post-consumption line (timeout.c 1626-1630):
    a hallucinating hero hears "It shrieks!" / "They shriek!", a blind
    one gets nothing, and everyone else gets "Its flame dies." /
    "Their flames die."."""
    facts = []
    for hero_kw, many, expected in (
        ({"hallucinating": 1}, False, "It shrieks!"),
        ({"hallucinating": 1}, True, "They shriek!"),
        ({"blind": 1}, False, None),  # C's Blind arm prints nothing
        ({}, False, "Its flame dies."),
        ({}, True, "Their flames die."),
    ):
        world = _burn_world(**hero_kw)
        candle = _burn_obj(
            "candle_0",
            ObjType.WAX_CANDLE,
            (6, 4),
            0,
            name="wax candle",
            quan=2 if many else 1,
        )
        _carry(world, candle, "player")
        _lit(world, candle, range=2)
        vision_recalc(world)
        events = burn_object(world, candle, world.turn)
        got = _messages(events)
        head = f"hero {hero_kw or 'sighted'} many={many}"
        if expected is None:
            if len(got) != 1:
                facts.append(f"{head}: expected only the consumed line, got {got!r}")
        elif expected not in got:
            facts.append(f"{head}: expected {expected!r} in {got!r}")
    assert not facts, str(facts)


def _burn_object_menorah_exhaustion_keeps_the_item():
    """Pin (E1): a candelabrum at 0 keeps the item with spe 0
    (no candles left) and ends the burn (timeout.c 1586-1639)."""
    world = _burn_world()
    menorah = _burn_obj(
        "menorah_0",
        ObjType.CANDELABRUM_OF_INVOCATION,
        (6, 4),
        0,
        name="candelabrum of invocation",
        spe=1,
    )
    _carry(world, menorah, "player")
    _lit(world, menorah, range=3)
    vision_recalc(world)
    events = burn_object(world, menorah, world.turn)
    facts = []
    if _messages(events) != ["Your candelabrum's flame dies."]:
        facts.append(f"menorah run-out: got {_messages(events)!r}")
    if menorah.spe != 0:
        facts.append(f"menorah spe not zeroed: {menorah.spe}")
    if menorah.lamplit or world.light_sources:
        facts.append(
            f"menorah run-out left state: lamplit={menorah.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_burn_object_menorah_exhaustion_keeps_the_item():
    _burn_object_menorah_exhaustion_keeps_the_item()


def _burn_object_potion_oil_runs_out_and_is_removed():
    """Pin (E1): a potion of oil's only call is run-out: it
    says it burnt away, end_burns and is taken out of the
    world (timeout.c 1443-1472)."""
    world = _burn_world()
    pot = _burn_obj("pot_0", ObjType.POT_OIL, None, 0, name="potion of oil")
    _carry(world, pot, "player")
    _lit(world, pot, range=1, x=6, y=4)
    vision_recalc(world)
    events = burn_object(world, pot, world.turn)
    facts = []
    if _messages(events) != ["Your potion of oil has burnt away."]:
        facts.append(f"pot run-out: got {_messages(events)!r}")
    if "pot_0" in world.items:
        facts.append("potion of oil was not removed from the world")
    if pot in world.hero.inventory:
        facts.append("potion of oil left in the hero's inventory")
    if world.light_sources:
        facts.append(f"pot run-out left sources: {world.light_sources!r}")
    assert not facts, str(facts)


def test_burn_object_potion_oil_runs_out_and_is_removed():
    _burn_object_potion_oil_runs_out_and_is_removed()


def _burn_object_while_away_exhausts():
    """Pin (E1): a timer that fired while the hero was away
    (timeout != world.turn) settles in one step: how_long >=
    age exhausts -- a candle is removed, a lamp ends the
    burn (timeout.c 1393-1417)."""
    facts = []
    world = _burn_world()
    world.turn = 100
    candle = _burn_obj(
        "candle_0", ObjType.TALLOW_CANDLE, (8, 4), 10, name="tallow candle", quan=1
    )
    _lit(world, candle, range=2)
    events = burn_object(world, candle, timeout=90)  # how_long 10 >= age 10
    if events:
        facts.append(f"away candle should be silent, got {events!r}")
    if "candle_0" in world.items:
        facts.append("away candle was not removed")
    if world.light_sources:
        facts.append(f"away candle left sources: {world.light_sources!r}")
    world = _burn_world()
    world.turn = 100
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 10, name="oil lamp")
    _carry(world, lamp, "player")
    _lit(world, lamp, range=3)
    burn_object(world, lamp, timeout=90)  # how_long 10 >= age 10
    if lamp.age != 0 or lamp.lamplit or world.light_sources:
        facts.append(
            f"away lamp left state: age={lamp.age} lamplit={lamp.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_burn_object_while_away_exhausts():
    _burn_object_while_away_exhausts()


def _burn_object_while_away_relights_with_remainder():
    """Pin (E1): while away, how_long < age leaves the
    remainder and re-lights with begin_burn(obj, TRUE)
    (timeout.c 1419-1422)."""
    world = _burn_world()
    world.turn = 100
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 60, name="oil lamp")
    _carry(world, lamp, "player")
    _lit(world, lamp, range=3)
    burn_object(world, lamp, timeout=95)
    facts = []
    if lamp.age != 50:
        facts.append(f"expected re-lit remainder 50, got {lamp.age}")
    if not lamp.lamplit:
        facts.append("away lamp not re-lit")
    if len(world.light_sources) != 1:
        facts.append(f"away lamp lost its source: {world.light_sources!r}")
    if peek_timer(world, TimerFunc.BURN_OBJECT, arg="lamp_0") != 105:
        facts.append("away lamp's timer not re-armed for 5 turns")
    assert not facts, str(facts)


def test_burn_object_while_away_relights_with_remainder():
    _burn_object_while_away_relights_with_remainder()


def _run_timers_dispatches_burn_object_and_reports():
    """Pin (E1): run_timers pops the BURN_OBJECT timer, runs
    burn_object (timeout.c 2231-2237), and the milestone's
    re-arm rides in the same return list before the
    TimerEvent."""
    world = _burn_world()
    world.turn = 10
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 200, name="oil lamp")
    _carry(world, lamp, "player")
    world.items["lamp_0"] = lamp
    begin_burn(world, lamp, False)  # due at turn 60, age 150
    assert peek_timer(world, TimerFunc.BURN_OBJECT, arg="lamp_0") == 60
    vision_recalc(world)
    world.turn = 60
    events = run_timers(world)
    facts = []
    if _messages(events) != ["Your oil lamp flickers."]:
        facts.append(f"expected the 150-age flicker, got {_messages(events)!r}")
    if peek_timer(world, TimerFunc.BURN_OBJECT, arg="lamp_0") != 110:
        facts.append(
            f"timer not re-armed to 110, got {peek_timer(world, TimerFunc.BURN_OBJECT, arg='lamp_0')}"
        )
    if lamp.age != 100:
        facts.append(f"expected age 100 after the re-arm, got {lamp.age}")
    assert not facts, str(facts)


def test_run_timers_dispatches_burn_object_and_reports():
    _run_timers_dispatches_burn_object_and_reports()


def _des_lit_object_calls_begin_burn():
    """Pin (E1): a special-level object with lit=True is
    begun through begin_burn at the _create_object floor
    path (sp_lev.c 2426-2427)."""
    from core.des import Des, ObjectSpec, _create_object
    from core.rnd import Rng

    facts = []
    world = _burn_world()
    des = Des(world, make_map(*_E1), Rng(b"light-e1-des"))
    des.container_stack = []
    des.invent_carrying_monster = None
    spec = ObjectSpec()
    spec.id = int(ObjType.OIL_LAMP)
    spec.coord = 4 * _E1[0] + 8  # C's `coord`: a linear index (y * width + x)
    spec.lit = True
    try:
        otmp = _create_object(des, spec)
    except Exception as exc:  # noqa: BLE001 -- the pin names the failure
        facts.append(f"_create_object raised {exc!r}")
        otmp = None
    if otmp is None:
        if not facts:
            facts.append("no object created")
    elif not otmp.lamplit:
        facts.append("lit= object was not begun")
    if otmp is not None and not any(ls.id == otmp.id for ls in world.light_sources):
        facts.append(f"lit= object got no source: {world.light_sources!r}")
    assert not facts, str(facts)


def test_des_lit_object_calls_begin_burn():
    _des_lit_object_calls_begin_burn()


def test_objnam_lit_wish_calls_begin_burn():
    """Pin (E1): a lit wish (objnam.c 5120-5126) places the item,
    begins the burn and releases it for the caller -- `pos` None, lit,
    the LS_OBJECT source on the list.

    Driven through the public `readobjnam` (the "lit " adjective is
    objnam.c 5057-5059's `d.islit`), so the fixture builds the
    `ReadObjNameData` the way C does: the phase-E1 draft called
    `_create_wished_object` with a hand-built `ReadObjNameData()`
    whose required `original` field was never set, and never ran
    (no `test_` wrapper) -- both faults are why this pin exists."""
    from core.objnam import readobjnam
    from core.rnd import Rng

    world = _burn_world()
    world.wizard = True
    item = readobjnam("lit oil lamp", world, Rng(b"light-e1-wish"))
    facts = []
    if item is None:
        facts.append("the lit wish created no item")
    else:
        if item.otyp != int(ObjType.OIL_LAMP):
            facts.append(f"wished {item.otyp!r}, expected an oil lamp")
        if item.pos is not None:
            facts.append(f"wished item left on the map: {item.pos}")
        if not item.lamplit:
            facts.append("lit wish was not begun")
        if not any(ls.id == item.id for ls in world.light_sources):
            facts.append(f"lit wish got no source: {world.light_sources!r}")
        if not any(t.func == TimerFunc.BURN_OBJECT for t in world.timers):
            facts.append(f"lit wish got no BURN_OBJECT timer: {world.timers!r}")
    assert not facts, str(facts)


# ============================================================
# Phase E2: the snuff (apply.c 1474-1517)
# ============================================================
#
# snuff_candle / snuff_lit under their C names, in core/apply.py,
# over timeout.end_burn(TRUE).  The messages are C's: Shk_Your +
# "candle" / "candelabrum's candle" with many read off quan > 1
# (candles) or spe > 1 (candelabrum), and Yname2 + otense("go")
# for the lamps.  The visibility gate is apply.py's _snuff_visible
# (OBJ_MINVENT ? cansee : !Blind).  The call sites (kick / throw /
# mthrowu / mhitm / uhitm / mhitu / scrolls) each get a pin that
# the branch now runs.
# ============================================================


def _snuff_setup(world, item, mon_id=None):
    """Register `item` as lit in `world`, carrying it in `mon_id`'s
    pack when given (the _carry half); otherwise leave it on the
    floor at its pos.  Returns the item."""
    if mon_id is not None:
        carrier = world.actors[mon_id]
        item.pos = None
        _carry(world, item, mon_id)
        _lit(world, item, range=3, x=carrier.pos[0], y=carrier.pos[1])
    else:
        item.carrier = None
        _lit(world, item, range=3)
    return item


def _snuff_candle_carried_singular():
    """Pin (E2): a lit wax candle in the hero's pack snuffs with C's
    exact singular line, end_burns (lamplit clear, source gone) and
    returns True (apply.c 1487-1491)."""
    from core.apply import snuff_candle

    world = _burn_world()
    candle = _snuff_setup(
        world,
        _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle"),
        "player",
    )
    events, snuffed = snuff_candle(world, candle)
    facts = []
    if snuffed is not True:
        facts.append(f"snuff_candle returned {snuffed!r}")
    if _messages(events) != ["Your candle's flame is extinguished."]:
        facts.append(f"messages: {_messages(events)!r}")
    if candle.lamplit or world.light_sources:
        facts.append(
            f"end_burn left state: lamplit={candle.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_snuff_candle_carried_singular():
    _snuff_candle_carried_singular()


def _snuff_candle_stack_plural():
    """Pin (E2): a lit candle STACK (quan > 1) takes C's plural
    "candles' flames are extinguished." (apply.c 1483, 1488-1489)."""
    from core.apply import snuff_candle

    world = _burn_world()
    candle = _snuff_setup(
        world,
        _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (6, 4), 30, quan=3, name="wax candle"
        ),
        "player",
    )
    events, snuffed = snuff_candle(world, candle)
    assert snuffed is True
    assert _messages(events) == ["Your candles' flames are extinguished."], _messages(
        events
    )
    assert not candle.lamplit and not world.light_sources


def test_snuff_candle_stack_plural():
    _snuff_candle_stack_plural()


def _snuff_candelabrum_plural_and_singular():
    """Pin (E2): a lit candelabrum reads ``many`` off ``spe > 1``
    (apply.c 1483), not ``quan``: spe 2 gives "candelabrum's
    candles' flames are extinguished.", spe 1 the singular
    "candelabrum's candle's flame is extinguished."."""
    from core.apply import snuff_candle

    world = _burn_world()
    many = _snuff_setup(
        world,
        _burn_obj(
            "menorah_0",
            ObjType.CANDELABRUM_OF_INVOCATION,
            (6, 4),
            30,
            spe=2,
            name="candelabrum of invocation",
        ),
        "player",
    )
    events, snuffed = snuff_candle(world, many)
    assert snuffed is True
    assert _messages(events) == [
        "Your candelabrum's candles' flames are extinguished."
    ], _messages(events)
    assert not many.lamplit and not world.light_sources
    world = _burn_world()
    one = _snuff_setup(
        world,
        _burn_obj(
            "menorah_0",
            ObjType.CANDELABRUM_OF_INVOCATION,
            (6, 4),
            30,
            spe=1,
            name="candelabrum of invocation",
        ),
        "player",
    )
    events, snuffed = snuff_candle(world, one)
    assert snuffed is True
    assert _messages(events) == [
        "Your candelabrum's candle's flame is extinguished."
    ], _messages(events)
    assert not one.lamplit and not world.light_sources


def test_snuff_candelabrum_plural_and_singular():
    _snuff_candelabrum_plural_and_singular()


def _snuff_candle_unlit_and_non_candle():
    """Pin (E2): an unlit candle answers False with no message and
    no state change; a lit non-candle non-candelabrum (an oil lamp)
    is not snuff_candle's business -- False, still lit, source
    intact (apply.c 1479-1492)."""
    from core.apply import snuff_candle

    world = _burn_world()
    candle = _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle")
    _carry(world, candle, "player")
    events, snuffed = snuff_candle(world, candle)
    assert snuffed is False and events == []
    lamp = _snuff_setup(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, name="oil lamp"),
        "player",
    )
    events, snuffed = snuff_candle(world, lamp)
    assert snuffed is False and events == []
    assert lamp.lamplit and [ls.id for ls in world.light_sources] == ["lamp_0"]


def test_snuff_candle_unlit_and_non_candle():
    _snuff_candle_unlit_and_non_candle()


def _snuff_lit_lamps():
    """Pin (E2): a lit oil lamp / magic lamp / brass lantern / potion
    of oil snuffs with C's "Your X goes out!" (apply.c 1509),
    end_burns and returns True."""
    from core.apply import snuff_lit

    for otyp, name in (
        (ObjType.OIL_LAMP, "oil lamp"),
        (ObjType.MAGIC_LAMP, "magic lamp"),
        (ObjType.BRASS_LANTERN, "brass lantern"),
        (ObjType.POT_OIL, "potion of oil"),
    ):
        world = _burn_world()
        item = _snuff_setup(
            world, _burn_obj("lamp_0", otyp, (6, 4), 30, name=name), "player"
        )
        events, snuffed = snuff_lit(world, item)
        facts = []
        if snuffed is not True:
            facts.append(f"{name}: snuff_lit returned {snuffed!r}")
        if _messages(events) != [f"Your {name} goes out!"]:
            facts.append(f"{name}: messages {_messages(events)!r}")
        if item.lamplit or world.light_sources:
            facts.append(
                f"{name}: end_burn left state lamplit={item.lamplit} sources={world.light_sources!r}"
            )
        assert not facts, str(facts)


def test_snuff_lit_lamps():
    _snuff_lit_lamps()


def _snuff_lit_delegates_and_refuses():
    """Pin (E2): snuff_lit delegates a lit candle to snuff_candle
    (apply.c 1513-1514) and returns True; an unlit object and a lit
    non-lamp non-candle (a dagger) answer False untouched."""
    from core.apply import snuff_lit

    world = _burn_world()
    candle = _snuff_setup(
        world,
        _burn_obj("candle_0", ObjType.TALLOW_CANDLE, (6, 4), 30, name="tallow candle"),
        "player",
    )
    events, snuffed = snuff_lit(world, candle)
    assert snuffed is True
    assert _messages(events) == ["Your candle's flame is extinguished."], _messages(
        events
    )
    assert not candle.lamplit and not world.light_sources
    world = _burn_world()
    lamp = _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, name="oil lamp")
    _carry(world, lamp, "player")
    events, snuffed = snuff_lit(world, lamp)
    assert snuffed is False and events == []
    assert lamp.lamplit is False
    world = _burn_world()
    dagger = _snuff_setup(
        world,
        _burn_obj("dagger_0", ObjType.DAGGER, (6, 4), 30, name="dagger"),
        "player",
    )
    events, snuffed = snuff_lit(world, dagger)
    assert snuffed is False and events == []
    assert dagger.lamplit and len(world.light_sources) == 1


def test_snuff_lit_delegates_and_refuses():
    _snuff_lit_delegates_and_refuses()


def _snuff_monster_pack_message():
    """Pin (E2): a lit candle in a monster's pack snuffs with the
    monster's ownership prefix ("The Goblin's ...") when the hero
    can see the monster's square (apply.c 1486's cansee arm)."""
    from core.apply import snuff_candle
    from core.vision import vision_recalc

    world = _burn_world()
    from conftest import make_monster

    goblin = make_monster("goblin", pos=(6, 4), hp=8, max_hp=8, ac=7, damage=2)
    world.actors[goblin.id] = goblin
    vision_recalc(world)
    candle = _snuff_setup(
        world,
        _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle"),
        goblin.id,
    )
    events, snuffed = snuff_candle(world, candle)
    assert snuffed is True
    assert _messages(events) == [
        "The Goblin's candle's flame is extinguished."
    ], _messages(events)
    assert not candle.lamplit and not world.light_sources


def test_snuff_monster_pack_message():
    _snuff_monster_pack_message()


def _snuff_blind_hero_no_message():
    """Pin (E2): the ``!Blind`` gate (apply.c 1486) -- a blind hero
    snuffs a carried candle silently: the burn still ends, but no
    line is spoken."""
    from core.apply import snuff_candle

    world = _burn_world(blind=5)
    candle = _snuff_setup(
        world,
        _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle"),
        "player",
    )
    events, snuffed = snuff_candle(world, candle)
    assert snuffed is True
    assert events == [], _messages(events)
    assert not candle.lamplit and not world.light_sources


def test_snuff_blind_hero_no_message():
    _snuff_blind_hero_no_message()


def _snuff_floor_the_prefix():
    """Pin (E2): a lit candle on the floor snuffs with C's generic
    "the" prefix (shk_your's the_your[0]) when the hero is sighted
    (apply.c 1486's !Blind arm)."""
    from core.apply import snuff_candle

    world = _burn_world()
    candle = _snuff_setup(
        world, _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle")
    )
    events, snuffed = snuff_candle(world, candle)
    assert snuffed is True
    assert _messages(events) == ["The candle's flame is extinguished."], _messages(
        events
    )
    assert not candle.lamplit and not world.light_sources


def test_snuff_floor_the_prefix():
    _snuff_floor_the_prefix()


def _snuff_lit_monster_pack_message():
    """Pin (E2): a lit oil lamp in a monster's pack snuffs with
    "The Goblin's oil lamp goes out!" (Yname2, apply.c 1509) when
    the square is visible."""
    from core.apply import snuff_lit
    from core.vision import vision_recalc
    from conftest import make_monster

    world = _burn_world()
    goblin = make_monster("goblin", pos=(6, 4), hp=8, max_hp=8, ac=7, damage=2)
    world.actors[goblin.id] = goblin
    vision_recalc(world)
    lamp = _snuff_setup(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, name="oil lamp"),
        goblin.id,
    )
    events, snuffed = snuff_lit(world, lamp)
    assert snuffed is True
    assert _messages(events) == ["The Goblin's oil lamp goes out!"], _messages(events)
    assert not lamp.lamplit and not world.light_sources


def test_snuff_lit_monster_pack_message():
    _snuff_lit_monster_pack_message()


def _throw_lit_candle_at_monster_snuffs():
    """Pin (E2): dothrow.c 1491 -- a lit candle thrown at a monster
    is snuffed BEFORE the hit (the throwit_mon_hit hand-off), its
    line leading the hit stream and the candle ending unlit, on the
    floor, source-free."""
    from conftest import SeqRng, make_monster
    from core.throw import throwit_mon_hit

    world = _burn_world()
    hero = world.hero
    from core.monst import MONS, PM_NAMES

    goblin = make_monster("goblin", pos=(8, 4), hp=30, max_hp=30, ac=7, damage=2)
    goblin.mdata = MONS[PM_NAMES.index("goblin")]
    world.actors[goblin.id] = goblin
    candle = _snuff_setup(
        world,
        _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle"),
        "player",
    )
    events, _gone = throwit_mon_hit(world, hero, candle, goblin, SeqRng(1, 2))
    msgs = _messages(events)
    facts = []
    if "Your candle's flame is extinguished." not in msgs:
        facts.append(f"snuff line missing: {msgs!r}")
    if candle.lamplit or world.light_sources:
        facts.append(
            f"end_burn left state: lamplit={candle.lamplit} sources={world.light_sources!r}"
        )
    if not any("hits" in m or "misses" in m for m in msgs):
        facts.append(f"no hit line after the snuff: {msgs!r}")
    assert not facts, str(facts)


def test_throw_lit_candle_at_monster_snuffs():
    _throw_lit_candle_at_monster_snuffs()


def _kick_lit_candle_snuffs():
    """Pin (E2): dokick.c 734 -- kicking a lit floor candle snuffs
    it before the bhit walk (the _kick_object hand-off), its line
    leading the stream and the candle ending unlit, source-free."""
    from conftest import SeqRng
    from core.kick import _kick_object

    world = _burn_world()
    hero = world.hero
    candle = _snuff_setup(
        world, _burn_obj("candle_0", ObjType.WAX_CANDLE, (7, 4), 30, name="wax candle")
    )
    candle.owt = 10
    events = _kick_object(world, hero, (7, 4), 1, 0, SeqRng(1))
    facts = []
    if "The candle's flame is extinguished." not in _messages(events):
        facts.append(f"snuff line missing: {_messages(events)!r}")
    if candle.lamplit or world.light_sources:
        facts.append(
            f"end_burn left state: lamplit={candle.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_kick_lit_candle_snuffs():
    _kick_lit_candle_snuffs()


def _notcaught_landing_snuffs():
    """Pin (E2): mthrowu.c 942 -- a lit candle on the notcaught
    landing (the _land_returned chain) snuffs before place_object,
    its line riding the returned batch."""
    from conftest import SeqRng, make_monster
    from core.mthrowu import _land_returned

    world = _burn_world()
    goblin = make_monster("goblin", pos=(8, 4), hp=8, max_hp=8, ac=7, damage=2)
    world.actors[goblin.id] = goblin
    candle = _snuff_setup(
        world, _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle")
    )
    events = _land_returned(world, goblin, candle, (8, 4), SeqRng())
    facts = []
    if "The candle's flame is extinguished." not in _messages(events):
        facts.append(f"snuff line missing: {_messages(events)!r}")
    if candle.lamplit or world.light_sources:
        facts.append(
            f"end_burn left state: lamplit={candle.lamplit} sources={world.light_sources!r}"
        )
    if candle.pos != (8, 4) or candle.carrier is not None:
        facts.append(
            f"landing did not place the candle: pos={candle.pos} carrier={candle.carrier}"
        )
    assert not facts, str(facts)


def test_notcaught_landing_snuffs():
    _notcaught_landing_snuffs()


def _notcaught_landing_snuff_precedes_the_splash():
    """Pin (E2): mthrowu.c 941-961's order -- the 942 snuff_candle
    runs BEFORE the floor chain (flooreffects -> place_object ->
    stackobj) and the splash lines (952-958), so on a pool landing
    the snuff line leads the "Splash!" line in _land_returned's
    returned batch.  A pool landing is the discriminating arm:
    flooreffects is a no-op there (the registry is empty), so the
    landing survives to the splash."""
    from conftest import SeqRng, make_monster

    from core.mthrowu import _land_returned

    world = _burn_world()
    goblin = make_monster("goblin", pos=(8, 4), hp=8, max_hp=8, ac=7, damage=2)
    world.actors[goblin.id] = goblin
    candle = _snuff_setup(
        world,
        _burn_obj(
            "candle_0",
            ObjType.WAX_CANDLE,
            (6, 4),
            30,
            name="wax candle",
            owt=20,
        ),
    )
    world.map.tiles[4][8] = Tile(typ=TerrainType.POOL, lit=True)
    events = _land_returned(world, goblin, candle, (8, 4), SeqRng())
    facts = []
    if _messages(events) != [
        "The candle's flame is extinguished.",
        "Splash!",
    ]:
        facts.append(f"order: {_messages(events)!r}")
    if candle.lamplit or world.light_sources:
        facts.append(
            f"end_burn left state: lamplit={candle.lamplit} sources={world.light_sources!r}"
        )
    if candle.pos != (8, 4) or candle.carrier is not None:
        facts.append(
            f"landing did not place the candle: pos={candle.pos} carrier={candle.carrier}"
        )
    assert not facts, str(facts)


def test_notcaught_landing_snuff_precedes_the_splash():
    _notcaught_landing_snuff_precedes_the_splash()


def _engulf_arm_snuffs_defender_pack():
    """Pin (E2): mhitm.c 868-871 -- a non-flaming swallower's engulf
    snuffs a lit lamp in the swallowed monster's pack (the gulpmm
    arm), its line leading the stream."""
    from conftest import SeqRng, make_monster
    from core import mhitm, rules

    world = _burn_world()
    trapper = make_monster("trapper", pos=(8, 4), hp=30, max_hp=30, ac=10, damage=2)
    from core.monst import MONS, PM_NAMES

    trapper.mdata = MONS[PM_NAMES.index("trapper")]
    goblin = make_monster("goblin", pos=(7, 4), hp=20, max_hp=20, ac=10, damage=2)
    goblin.mdata = MONS[PM_NAMES.index("goblin")]
    world.actors[trapper.id] = trapper
    world.actors[goblin.id] = goblin
    lamp = _snuff_setup(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (7, 4), 30, name="oil lamp"),
        goblin.id,
    )
    from core.vision import vision_recalc

    vision_recalc(world)
    from core.monst import Attack, AT_ENGL, AD_WRAP
    from core.monst import NATTK

    slots = [Attack(AT_ENGL, AD_WRAP, 1, 6)] + [Attack(0, 0, 0, 0)] * (NATTK - 1)
    from dataclasses import replace

    trapper.mdata = replace(trapper.mdata, mattk=tuple(slots))
    result, events = rules.run_effects(
        world, mhitm.mattackm(world, trapper, goblin, SeqRng(1, 4)), SeqRng(1, 4)
    )
    msgs = _messages(events)
    facts = []
    if "The Goblin's oil lamp goes out!" not in msgs:
        facts.append(f"snuff line missing: {msgs!r}")
    if lamp.lamplit or world.light_sources:
        facts.append(
            f"end_burn left state: lamplit={lamp.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_engulf_arm_snuffs_defender_pack():
    _engulf_arm_snuffs_defender_pack()


def _engulf_arm_flaming_swallower_does_not_snuff():
    """Pin (E2): mhitm.c 868's flaming gate -- a FLAMING swallower
    (the fire vortex) does NOT snuff the swallowed monster's pack,
    so the lamp stays lit with its source intact."""
    from conftest import SeqRng, make_monster
    from core import mhitm, rules
    from core.monst import MONS, PM_NAMES, Attack, AT_ENGL, AD_PHYS, NATTK
    from dataclasses import replace

    world = _burn_world()
    vortex = make_monster("fire vortex", pos=(8, 4), hp=30, max_hp=30, ac=10, damage=2)
    vortex.mdata = MONS[PM_NAMES.index("fire vortex")]
    goblin = make_monster("goblin", pos=(7, 4), hp=20, max_hp=20, ac=10, damage=2)
    goblin.mdata = MONS[PM_NAMES.index("goblin")]
    world.actors[vortex.id] = vortex
    world.actors[goblin.id] = goblin
    lamp = _snuff_setup(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (7, 4), 30, name="oil lamp"),
        goblin.id,
    )
    slots = [Attack(AT_ENGL, AD_PHYS, 1, 6)] + [Attack(0, 0, 0, 0)] * (NATTK - 1)
    vortex.mdata = replace(vortex.mdata, mattk=tuple(slots))
    from core.vision import vision_recalc

    vision_recalc(world)
    result, events = rules.run_effects(
        world, mhitm.mattackm(world, vortex, goblin, SeqRng(1, 4, 0)), SeqRng(1, 4, 0)
    )
    msgs = _messages(events)
    facts = []
    if any("goes out" in m for m in msgs):
        facts.append(f"flaming swallower snuffed: {msgs!r}")
    if not lamp.lamplit or not world.light_sources:
        facts.append(
            f"flaming swallower snuffed the lamp: lamplit={lamp.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_engulf_arm_flaming_swallower_does_not_snuff():
    _engulf_arm_flaming_swallower_does_not_snuff()


def _hero_pack_snuffed_when_swallowed():
    """Pin (E2): mhitu.c 1397-1402 -- a non-flaming swallower snuffs
    the hero's pack when it swallows the hero (the gulpmu arm); the
    hero's lit oil lamp goes out."""
    from conftest import SeqRng, make_monster
    from core import rules
    from core.mhitu import gulpmu
    from core.monst import MONS, PM_NAMES, Attack, AT_ENGL, AD_DGST, NATTK
    from dataclasses import replace

    world = _burn_world()
    hero = world.hero
    worm = make_monster("purple worm", pos=(2, 2), hp=30, max_hp=30, ac=10, damage=2)
    worm.mdata = MONS[PM_NAMES.index("purple worm")]
    world.actors[worm.id] = worm
    lamp = _snuff_setup(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, name="oil lamp"),
        "player",
    )
    atk = Attack(AT_ENGL, AD_DGST, 1, 10)
    slots = [atk] + [Attack(0, 0, 0, 0)] * (NATTK - 1)
    worm.mdata = replace(worm.mdata, mattk=tuple(slots))
    result, events = rules.run_effects(
        world, gulpmu(world, worm, hero, atk, SeqRng(5, 1, 4)), SeqRng(5, 1, 4)
    )
    msgs = _messages(events)
    facts = []
    if "Your oil lamp goes out!" not in msgs:
        facts.append(f"snuff line missing: {msgs!r}")
    if lamp.lamplit or world.light_sources:
        facts.append(
            f"end_burn left state: lamplit={lamp.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_hero_pack_snuffed_when_swallowed():
    _hero_pack_snuffed_when_swallowed()


def _hero_pack_not_snuffed_by_flaming_swallower():
    """Pin (E2): mhitu.c 1397's flaming gate -- a FLAMING swallower
    (the fire vortex) leaves the hero's pack lit."""
    from conftest import SeqRng, make_monster
    from core import rules
    from core.mhitu import gulpmu
    from core.monst import MONS, PM_NAMES, Attack, AT_ENGL, AD_FIRE, NATTK
    from dataclasses import replace

    world = _burn_world()
    hero = world.hero
    vortex = make_monster("fire vortex", pos=(2, 2), hp=30, max_hp=30, ac=10, damage=2)
    vortex.mdata = MONS[PM_NAMES.index("fire vortex")]
    world.actors[vortex.id] = vortex
    lamp = _snuff_setup(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, name="oil lamp"),
        "player",
    )
    atk = Attack(AT_ENGL, AD_FIRE, 1, 10)
    slots = [atk] + [Attack(0, 0, 0, 0)] * (NATTK - 1)
    vortex.mdata = replace(vortex.mdata, mattk=tuple(slots))
    from core.vision import vision_recalc

    vision_recalc(world)
    result, events = rules.run_effects(
        world, gulpmu(world, vortex, hero, atk, SeqRng(5, 1, 4)), SeqRng(5, 1, 4)
    )
    msgs = _messages(events)
    facts = []
    if any("goes out" in m for m in msgs):
        facts.append(f"flaming swallower snuffed: {msgs!r}")
    if not lamp.lamplit or not world.light_sources:
        facts.append(
            f"flaming swallower snuffed the lamp: lamplit={lamp.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_hero_pack_not_snuffed_by_flaming_swallower():
    _hero_pack_not_snuffed_by_flaming_swallower()


def _gulpum_snuffs_swallowed_pack():
    """Pin (E2): uhitm.c 4984-4987 -- a non-flaming hero snuffs the
    swallowed monster's pack (the gulpum arm); the goblin's lit oil
    lamp goes out."""
    from conftest import SeqRng, make_hero_poly, make_monster
    from core import rules
    from core.uhitm import gulpum
    from core.monst import MONS, PM_NAMES, Attack, AT_ENGL, AD_PHYS
    from core.types import you
    from dataclasses import replace

    world = _burn_world()
    hero = make_hero_poly(
        hp=25, mnum=MONS[PM_NAMES.index("purple worm")].pmidx, stuck=0
    )
    hero.mdata = MONS[PM_NAMES.index("purple worm")]
    you(hero).uhunger = 0
    world.actors["player"] = hero
    orc = make_monster("orc", pos=(3, 2), hp=30, max_hp=30, ac=10, damage=2)
    orc.mdata = MONS[PM_NAMES.index("orc")]
    world.actors[orc.id] = orc
    lamp = _snuff_setup(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, name="oil lamp"),
        orc.id,
    )
    atk = Attack(AT_ENGL, AD_PHYS, 1, 10)
    hero.mdata = replace(hero.mdata, mattk=(atk,), msize=orc.mdata.msize)
    from core.vision import vision_recalc

    vision_recalc(world)
    _scratch: list = []
    result, applied = rules.run_effects(
        world, gulpum(world, hero, orc, atk, SeqRng(5), _scratch), SeqRng(5)
    )
    events = applied
    msgs = _messages(events)
    facts = []
    if "The Orc's oil lamp goes out!" not in msgs:
        facts.append(f"snuff line missing: {msgs!r}")
    if lamp.lamplit or world.light_sources:
        facts.append(
            f"end_burn left state: lamplit={lamp.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_gulpum_snuffs_swallowed_pack():
    _gulpum_snuffs_swallowed_pack()


def _gulpum_flaming_hero_does_not_snuff():
    """Pin (E2): uhitm.c 4984's flaming gate -- a FLAMING hero
    (the fire vortex form) does NOT snuff the swallowed monster's
    pack, so the orc's lit oil lamp stays lit with its source
    intact.  The hero keeps the purple worm's engulf attack shape:
    only the form row's ``pmidx`` changes, to the fire vortex's,
    which is exactly what ``flaming(gy.youmonst.data)`` reads."""
    from conftest import SeqRng, make_hero_poly, make_monster
    from core import rules
    from core.monst import MONS, PM_NAMES, Attack, AT_ENGL, AD_PHYS
    from core.types import you
    from core.uhitm import gulpum
    from dataclasses import replace

    world = _burn_world()
    hero = make_hero_poly(
        hp=25, mnum=MONS[PM_NAMES.index("purple worm")].pmidx, stuck=0
    )
    hero.mdata = replace(hero.mdata, pmidx=MONS[PM_NAMES.index("fire vortex")].pmidx)
    you(hero).uhunger = 0
    world.actors["player"] = hero
    orc = make_monster("orc", pos=(3, 2), hp=30, max_hp=30, ac=10, damage=2)
    orc.mdata = MONS[PM_NAMES.index("orc")]
    world.actors[orc.id] = orc
    lamp = _snuff_setup(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, name="oil lamp"),
        orc.id,
    )
    atk = Attack(AT_ENGL, AD_PHYS, 1, 10)
    hero.mdata = replace(hero.mdata, mattk=(atk,), msize=orc.mdata.msize)
    from core.vision import vision_recalc

    vision_recalc(world)
    _scratch: list = []
    result, applied = rules.run_effects(
        world, gulpum(world, hero, orc, atk, SeqRng(5), _scratch), SeqRng(5)
    )
    events = applied
    msgs = _messages(events)
    facts = []
    if any("goes out" in m for m in msgs):
        facts.append(f"flaming hero snuffed: {msgs!r}")
    if not lamp.lamplit or not world.light_sources:
        facts.append(
            f"flaming hero snuffed the lamp: lamplit={lamp.lamplit} sources={world.light_sources!r}"
        )
    assert not facts, str(facts)


def test_gulpum_flaming_hero_does_not_snuff():
    _gulpum_flaming_hero_does_not_snuff()


def _stripspe_age_zero_tail():
    """Pin (E2): read.c 662-663 -- _stripspe on a lit oil lamp / brass
    lantern resets age to 0 (and spe); another type's age is alone."""
    from core.scrolls import _stripspe

    world = _burn_world()
    hero = world.hero
    for otyp, name, expect_age in (
        (ObjType.OIL_LAMP, "oil lamp", 0),
        (ObjType.BRASS_LANTERN, "brass lantern", 0),
        (ObjType.WAX_CANDLE, "wax candle", 42),
    ):
        item = _burn_obj("item_0", otyp, (6, 4), 42, spe=2, name=name)
        item.carrier = "player"
        world.items["item_0"] = item
        events = _stripspe(world, hero, item)
        facts = []
        if item.spe != 0:
            facts.append(f"{name}: spe not stripped: {item.spe}")
        if item.age != expect_age:
            facts.append(f"{name}: age {item.age}, expected {expect_age}")
        if not _messages(events):
            facts.append(f"{name}: no vibration line")
        assert not facts, str(facts)


def test_stripspe_age_zero_tail():
    _stripspe_age_zero_tail()


def _throwit_landing_snuffs():
    """Pin (E2): dothrow.c 1874 -- the landing snuff.  A lit wax
    candle thrown east from the hero's pack flies to the range
    square (the demo hero's ustr 12 -> range 6) and the landing
    snuffs it before place_object: the snuff line rides the
    returned stream, the candle ends unlit, source-free, on the
    floor.  C's order is splash (1850-1859) BEFORE the snuff
    (1874); on ROOM terrain there is no splash line, so this
    pin only asserts the snuff + the landing state.  The flight
    ends at (12, 4) -- six steps east, the last square of
    the 13-wide _E1 map -- and no SeqRng draw is spent:
    the candle is neither cursed nor greased, and the plain
    landing draws nothing."""
    from conftest import SeqRng

    from core.throw import throwit

    world = _burn_world()
    hero = world.hero
    candle = _snuff_setup(
        world,
        _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle"),
        "player",
    )
    candle.owt = 10
    candle.pos = None
    candle.carrier = None
    events = throwit(world, hero, candle, 1, 0, 0, SeqRng())
    facts = []
    if "The candle's flame is extinguished." not in _messages(events):
        facts.append(f"snuff line missing: {_messages(events)!r}")
    if candle.lamplit or world.light_sources:
        facts.append(
            f"end_burn left state: lamplit={candle.lamplit} sources={world.light_sources!r}"
        )
    if candle.pos != (12, 4) or candle.carrier is not None:
        facts.append(
            f"landing did not place the candle: pos={candle.pos} carrier={candle.carrier}"
        )
    assert not facts, str(facts)


def test_throwit_landing_snuffs():
    _throwit_landing_snuffs()


# ============================================================
# Phase E3: the three `light` rows in core/apply.py
# ============================================================
#
# use_candle's candelabrum attach arm (apply.c 1389-1471), use_lamp's
# cursed-flicker / oil-spill arms (1630-1703) and light_cocktail's
# split1off / unpaid arms (1705-1768), over the landed
# timeout.begin_burn / end_burn and invent.splitobj / useupall /
# freeinv / addinv.  The fixtures use `_burn_world` / `_burn_obj`
# (carried items go through `_carry`, so begin_burn resolves the
# hero's square) and `SeqRng` for the cursed lotteries: rn2(2)
# first (0 = the cursed arm), then rn2(3) for oil / magic lamps
# (0 = the spill), then d(2, 10) as two randint(1, 10) draws.


def _e3_carry(world, item, mon_id="player"):
    item.pos = None
    _carry(world, item, mon_id)
    world.items[item.id] = item
    return item


def _use_candle_no_candelabrum_routes_to_use_lamp():
    """Pin (E3): use_candle with no candelabrum carried routes to
    use_lamp (apply.c 1404-1407): the candle lights through
    begin_burn, with the flame line, and draws nothing (uncursed)."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    candle = _e3_carry(
        world, _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle")
    )
    events, spent = apply.use_candle(world, "player", "candle_0", rng=SeqRng())
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if _messages(events) != ["Your wax candle's flame burns brightly!"]:
        facts.append(f"messages {_messages(events)!r}")
    if not candle.lamplit:
        facts.append("candle not lit")
    if [ls.id for ls in world.light_sources] != ["candle_0"]:
        facts.append(f"sources {world.light_sources!r}")
    assert not facts, str(facts)


def test_use_candle_no_candelabrum_routes_to_use_lamp():
    _use_candle_no_candelabrum_routes_to_use_lamp()


def _use_candle_confirm_no_routes_to_use_lamp():
    """Pin (E3): a `'n'` answer to the attach prompt routes to
    use_lamp (apply.c 1418-1421): the candelabrum keeps its spe
    and the candle lights on its own."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    lab = _e3_carry(
        world,
        _burn_obj(
            "lab_0",
            ObjType.CANDELABRUM_OF_INVOCATION,
            (6, 4),
            30,
            spe=2,
            name="candelabrum of invocation",
        ),
    )
    _e3_carry(
        world, _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle")
    )
    events, spent = apply.use_candle(
        world, "player", "candle_0", rng=SeqRng(), confirm=False
    )
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if _messages(events) != ["Your wax candle's flame burns brightly!"]:
        facts.append(f"messages {_messages(events)!r}")
    if lab.spe != 2 or "candle_0" not in world.items:
        facts.append(
            f"candelabrum spe {lab.spe} / candle present: {'candle_0' in world.items}"
        )
    assert not facts, str(facts)


def test_use_candle_confirm_no_routes_to_use_lamp():
    _use_candle_confirm_no_routes_to_use_lamp()


def _use_candle_attach_basic():
    """Pin (E3): the attach arm (apply.c 1422-1470): the candle is
    consumed, spe increments, the age merges toward the younger
    candle, and the attach line carries the plural / "more" shape."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    lab = _e3_carry(
        world,
        _burn_obj(
            "lab_0",
            ObjType.CANDELABRUM_OF_INVOCATION,
            (6, 4),
            40,
            spe=2,
            name="candelabrum of invocation",
        ),
    )
    _e3_carry(
        world,
        _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (6, 4), 30, quan=3, name="wax candle"
        ),
    )
    events, spent = apply.use_candle(world, "player", "candle_0", rng=SeqRng())
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if _messages(events) != [
        "You attach 3 more candles to the candelabrum of invocation."
    ]:
        facts.append(f"messages {_messages(events)!r}")
    if lab.spe != 5:
        facts.append(f"candelabrum spe {lab.spe}, expected 5")
    if lab.age != 30:
        facts.append(f"candelabrum age {lab.age}, expected 30 (younger candle wins)")
    if "candle_0" in world.items:
        facts.append("attached candle was not consumed (useupall)")
    if lab.owt <= 0:
        facts.append(f"candelabrum owt not refreshed: {lab.owt}")
    assert not facts, str(facts)


def test_use_candle_attach_basic():
    _use_candle_attach_basic()


def _use_candle_attach_cap_at_seven_splits():
    """Pin (E3): the cap (apply.c 1423-1427): spe 5 + quan 4 > 7
    splits only 2 candles off; the parent keeps 2, the candelabrum
    reaches 7 and the "now has seven candles" line fires."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    lab = _e3_carry(
        world,
        _burn_obj(
            "lab_0",
            ObjType.CANDELABRUM_OF_INVOCATION,
            (6, 4),
            40,
            spe=5,
            name="candelabrum of invocation",
        ),
    )
    candle = _e3_carry(
        world,
        _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (6, 4), 30, quan=4, name="wax candle"
        ),
    )
    events, spent = apply.use_candle(world, "player", "candle_0", rng=SeqRng())
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if _messages(events) != [
        "You attach 2 more candles to the candelabrum of invocation.",
        "The candelabrum of invocation now has seven candles attached.",
    ]:
        facts.append(f"messages {_messages(events)!r}")
    if lab.spe != 7:
        facts.append(f"candelabrum spe {lab.spe}, expected 7")
    if candle.quan != 2 or candle.id not in world.items:
        facts.append(
            f"parent stack: quan {candle.quan} present {candle.id in world.items}"
        )
    # boundary: spe 6 + quan 2 = 8 > 7 splits exactly one (7 - 6);
    # a cap of 8 would attach both and reach spe 8.
    world = _burn_world()
    lab = _e3_carry(
        world,
        _burn_obj(
            "lab_0",
            ObjType.CANDELABRUM_OF_INVOCATION,
            (6, 4),
            40,
            spe=6,
            name="candelabrum of invocation",
        ),
    )
    candle = _e3_carry(
        world,
        _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (6, 4), 30, quan=2, name="wax candle"
        ),
    )
    events, spent = apply.use_candle(world, "player", "candle_0", rng=SeqRng())
    if spent is not True or _messages(events) != [
        "You attach 1 more candle to the candelabrum of invocation.",
        "The candelabrum of invocation now has seven candles attached.",
    ]:
        facts.append(f"boundary: spent {spent!r} {_messages(events)!r}")
    if lab.spe != 7:
        facts.append(f"boundary: candelabrum spe {lab.spe}, expected 7")
    if candle.quan != 1:
        facts.append(f"boundary: parent quan {candle.quan}, expected 1")
    assert not facts, str(facts)


def test_use_candle_attach_cap_at_seven_splits():
    _use_candle_attach_cap_at_seven_splits()


def _use_candle_attach_lit_candelabrum_ignites_and_reranges():
    """Pin (E3): attaching an unlit candle to a lit candelabrum
    (apply.c 1444-1445, 1462-1463): the "magically ignite" line
    and obj_merge_light_sources re-ranges the candelabrum's
    source to candle_light_range(spe)."""
    from conftest import SeqRng
    from core import apply
    from core.timeout import begin_burn

    world = _burn_world()
    lab = _e3_carry(
        world,
        _burn_obj(
            "lab_0",
            ObjType.CANDELABRUM_OF_INVOCATION,
            (6, 4),
            30,
            spe=2,
            name="candelabrum of invocation",
        ),
    )
    begin_burn(world, lab, False)  # spe 2 -> radius 2
    _e3_carry(
        world,
        _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (6, 4), 30, quan=1, name="wax candle"
        ),
    )
    events, spent = apply.use_candle(world, "player", "candle_0", rng=SeqRng())
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if _messages(events) != [
        "You attach 1 more candle to the candelabrum of invocation.",
        "The new candle magically ignites!",
    ]:
        facts.append(f"messages {_messages(events)!r}")
    if lab.spe != 3 or not lab.lamplit:
        facts.append(f"candelabrum spe {lab.spe} lamplit {lab.lamplit}")
    if [ls.range for ls in world.light_sources] != [2]:
        facts.append(f"source range {[ls.range for ls in world.light_sources]!r}")
    assert not facts, str(facts)


def test_use_candle_attach_lit_candelabrum_ignites_and_reranges():
    _use_candle_attach_lit_candelabrum_ignites_and_reranges()


def _use_candle_attach_lit_candle_to_unlit_candelabrum_goes_out():
    """Pin (E3): attaching a lit candle to an unlit candelabrum
    (apply.c 1435-1437, 1446-1447): end_burn snuffs the candle
    (source gone, lamplit clear) before the attach, and the
    "It goes out." line follows the attach line."""
    from conftest import SeqRng
    from core import apply
    from core.timeout import begin_burn

    world = _burn_world()
    lab = _e3_carry(
        world,
        _burn_obj(
            "lab_0",
            ObjType.CANDELABRUM_OF_INVOCATION,
            (6, 4),
            30,
            spe=1,
            name="candelabrum of invocation",
        ),
    )
    candle = _e3_carry(
        world, _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle")
    )
    begin_burn(world, candle, False)
    if not candle.lamplit:
        raise AssertionError("fixture: candle not lit")
    events, spent = apply.use_candle(world, "player", "candle_0", rng=SeqRng())
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if _messages(events) != [
        "You attach 1 more candle to the candelabrum of invocation.",
        "It goes out.",
    ]:
        facts.append(f"messages {_messages(events)!r}")
    if lab.spe != 2 or lab.lamplit:
        facts.append(f"candelabrum spe {lab.spe} lamplit {lab.lamplit}")
    if world.light_sources:
        facts.append(f"light sources survived the end_burn: {world.light_sources!r}")
    assert not facts, str(facts)


def test_use_candle_attach_lit_candle_to_unlit_candelabrum_goes_out():
    _use_candle_attach_lit_candle_to_unlit_candelabrum_goes_out()


def _use_lamp_cursed_spill_glib():
    """Pin (E3): the cursed oil-lamp spill (apply.c 1672-1676):
    rn2(2) == 0 and rn2(3) == 0, the spill line and
    make_glib(hero.glib + d(2, 10)) -- SeqRng(0, 0, 4, 5) draws
    rn2(2)=0, rn2(3)=0, then two randint(1, 10) dice = 9."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    hero = world.hero
    hero.glib = 3
    lamp = _e3_carry(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, cursed=True, name="oil lamp"),
    )
    events, spent = apply.use_lamp(world, "player", "lamp_0", rng=SeqRng(0, 0, 4, 5))
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if _messages(events) != ["The lamp spills and covers your fingers with oil."]:
        facts.append(f"messages {_messages(events)!r}")
    if hero.glib != 3 + 9:
        facts.append(f"glib {hero.glib}, expected 12")
    if lamp.lamplit:
        facts.append("spill left the lamp lit")
    assert not facts, str(facts)


def test_use_lamp_cursed_spill_glib():
    _use_lamp_cursed_spill_glib()


def _use_lamp_cursed_flicker_and_blind():
    """Pin (E3): the cursed flicker (apply.c 1677-1681): rn2(2)
    == 0 and rn2(3) != 0 -- the die line when sighted, the
    "Nothing seems to happen." line when blind.  A cursed
    brass lantern takes the flicker arm too (no rn2(3) draw)."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    lamp = _e3_carry(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, cursed=True, name="oil lamp"),
    )
    events, spent = apply.use_lamp(world, "player", "lamp_0", rng=SeqRng(0, 2))
    facts = []
    if spent is not True or _messages(events) != [
        "The oil lamp flickers for a moment, then dies."
    ]:
        facts.append(f"sighted flicker: spent {spent!r} {_messages(events)!r}")
    if lamp.lamplit:
        facts.append("flicker left the lamp lit")
    world = _burn_world(blind=5)
    lamp = _e3_carry(
        world,
        _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, cursed=True, name="oil lamp"),
    )
    events, spent = apply.use_lamp(world, "player", "lamp_0", rng=SeqRng(0, 2))
    if spent is not True or _messages(events) != ["Nothing seems to happen."]:
        facts.append(f"blind flicker: spent {spent!r} {_messages(events)!r}")
    world = _burn_world()
    _e3_carry(
        world,
        _burn_obj(
            "lantern_0",
            ObjType.BRASS_LANTERN,
            (6, 4),
            30,
            cursed=True,
            name="brass lantern",
        ),
    )
    events, spent = apply.use_lamp(world, "player", "lantern_0", rng=SeqRng(0))
    if spent is not True or _messages(events) != [
        "The brass lantern flickers for a moment, then dies."
    ]:
        facts.append(f"lantern flicker: spent {spent!r} {_messages(events)!r}")
    assert not facts, str(facts)


def test_use_lamp_cursed_flicker_and_blind():
    _use_lamp_cursed_flicker_and_blind()


def _use_lamp_uncursed_lights_and_snuffs_via_burn():
    """Pin (E3): the uncursed light (apply.c 1684-1686, 1701)
    lights through begin_burn (timer + source, age debited) and
    the off half end_burns it (source gone, timer stopped)."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    lamp = _e3_carry(
        world, _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, name="oil lamp")
    )
    events, spent = apply.use_lamp(world, "player", "lamp_0", rng=SeqRng())
    facts = []
    if spent is not True or _messages(events) != ["Your lamp is now on."]:
        facts.append(f"on: spent {spent!r} {_messages(events)!r}")
    if not lamp.lamplit or lamp.age != 25:
        facts.append(f"begin_burn state: lamplit {lamp.lamplit} age {lamp.age}")
    if [ls.id for ls in world.light_sources] != ["lamp_0"]:
        facts.append(f"sources {world.light_sources!r}")
    events, spent = apply.use_lamp(world, "player", "lamp_0", rng=SeqRng())
    if spent is not True or _messages(events) != ["Your lamp is now off."]:
        facts.append(f"off: spent {spent!r} {_messages(events)!r}")
    if lamp.lamplit or world.light_sources:
        facts.append(f"end_burn left: lamplit {lamp.lamplit} {world.light_sources!r}")
    assert not facts, str(facts)


def test_use_lamp_uncursed_lights_and_snuffs_via_burn():
    _use_lamp_uncursed_lights_and_snuffs_via_burn()


def _use_lamp_candle_flame_wording_and_blind():
    """Pin (E3): the candle flame line (apply.c 1688-1689):
    "Your wax candle's flame burns brightly!" sighted,
    "Your wax candle's flame burns." blind, and a stack's
    plural possessive with no `s` on flame."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    candle = _e3_carry(
        world,
        _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (6, 4), 30, quan=1, name="wax candle"
        ),
    )
    events, spent = apply.use_lamp(world, "player", "candle_0", rng=SeqRng())
    facts = []
    if spent is not True or _messages(events) != [
        "Your wax candle's flame burns brightly!"
    ]:
        facts.append(f"sighted: spent {spent!r} {_messages(events)!r}")
    if not candle.lamplit:
        facts.append("candle not lit")
    world = _burn_world(blind=5)
    _e3_carry(
        world,
        _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (6, 4), 30, quan=1, name="wax candle"
        ),
    )
    events, spent = apply.use_lamp(world, "player", "candle_0", rng=SeqRng())
    if spent is not True or _messages(events) != ["Your wax candle's flame burns."]:
        facts.append(f"blind: spent {spent!r} {_messages(events)!r}")
    world = _burn_world()
    _e3_carry(
        world,
        _burn_obj(
            "candle_0", ObjType.WAX_CANDLE, (6, 4), 30, quan=3, name="wax candle"
        ),
    )
    events, spent = apply.use_lamp(world, "player", "candle_0", rng=SeqRng())
    if spent is not True or _messages(events) != [
        "Your wax candles' flames burn brightly!"
    ]:
        facts.append(f"stack: spent {spent!r} {_messages(events)!r}")
    assert not facts, str(facts)


def test_use_lamp_candle_flame_wording_and_blind():
    _use_lamp_candle_flame_wording_and_blind()


def _use_lamp_cursed_flicker_plural_candle_stack():
    """Pin (review fix on E3): the cursed flicker over a plural
    stack (apply.c 1677-1679): Tobjnam(obj, "flicker") + otense(obj,
    "die") agree on the plurality -- "The wax candles flicker for a
    moment, then die.", not "flickers".  A cursed candle takes only
    the rn2(2) draw (no rn2(3) -- candles are neither OIL_LAMP nor
    MAGIC_LAMP), so SeqRng(0) suffices."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    candle = _e3_carry(
        world,
        _burn_obj(
            "candle_0",
            ObjType.WAX_CANDLE,
            (6, 4),
            30,
            quan=3,
            cursed=True,
            name="wax candle",
        ),
    )
    events, spent = apply.use_lamp(world, "player", "candle_0", rng=SeqRng(0))
    facts = []
    if spent is not True or _messages(events) != [
        "The wax candles flicker for a moment, then die."
    ]:
        facts.append(f"spent {spent!r} {_messages(events)!r}")
    if candle.lamplit:
        facts.append("flicker left the candle lit")
    assert not facts, str(facts)


def test_use_lamp_cursed_flicker_plural_candle_stack():
    _use_lamp_cursed_flicker_plural_candle_stack()


def _use_lamp_candle_snuff_line():
    """Pin (fidelity pass on E3): the candle snuff line (apply.c
    1648-1649) is You("snuff out %s.", yname(obj)) -- "your wax
    candle", not the bare name -- and end_burn snuffs it."""
    from conftest import SeqRng
    from core import apply
    from core.timeout import begin_burn

    world = _burn_world()
    candle = _e3_carry(
        world, _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle")
    )
    begin_burn(world, candle, False)
    if not candle.lamplit:
        raise AssertionError("fixture: candle not lit")
    events, spent = apply.use_lamp(world, "player", "candle_0", rng=SeqRng())
    facts = []
    if spent is not True or _messages(events) != ["You snuff out your wax candle."]:
        facts.append(f"spent {spent!r} {_messages(events)!r}")
    if candle.lamplit or world.light_sources:
        facts.append(f"end_burn left: lamplit {candle.lamplit} {world.light_sources!r}")
    assert not facts, str(facts)


def test_use_lamp_candle_snuff_line():
    _use_lamp_candle_snuff_line()


def _use_lamp_underwater_refusals():
    """Pin (E3): the Underwater refusals (apply.c 1653-1658) read
    `uinwater`: a candle answers the fire-and-water line, a lamp
    the diving-lamp line, and neither lights."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    you(world.hero).uinwater = True
    candle = _e3_carry(
        world, _burn_obj("candle_0", ObjType.WAX_CANDLE, (6, 4), 30, name="wax candle")
    )
    events, spent = apply.use_lamp(world, "player", "candle_0", rng=SeqRng())
    facts = []
    if spent is not True or _messages(events) != ["Sorry, fire and water don't mix."]:
        facts.append(f"candle: spent {spent!r} {_messages(events)!r}")
    world = _burn_world()
    you(world.hero).uinwater = True
    lamp = _e3_carry(
        world, _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 30, name="oil lamp")
    )
    events, spent = apply.use_lamp(world, "player", "lamp_0", rng=SeqRng())
    if spent is not True or _messages(events) != ["This is not a diving lamp."]:
        facts.append(f"lamp: spent {spent!r} {_messages(events)!r}")
    if candle.lamplit or lamp.lamplit or world.light_sources:
        facts.append("underwater arm lit something")
    assert not facts, str(facts)


def test_use_lamp_underwater_refusals():
    _use_lamp_underwater_refusals()


def _light_cocktail_splits_one_off_and_lights():
    """Pin (E3): the split1off head (apply.c 1737-1742): a stack
    of 3 splits one potion off (the parent keeps 2), the light
    line carries the shk_your prefix, and begin_burn lights the
    split potion at radius 1."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    oil = _e3_carry(
        world,
        _burn_obj("oil_0", ObjType.POT_OIL, (6, 4), 10, quan=3, name="potion of oil"),
    )
    events, spent = apply.light_cocktail(world, "player", "oil_0", rng=SeqRng())
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if _messages(events) != ["You light your potion.  It gives off a dim light."]:
        facts.append(f"messages {_messages(events)!r}")
    if oil.quan != 2:
        facts.append(f"parent quan {oil.quan}, expected 2")
    lit = [
        it
        for it in world.items.values()
        if it.otyp == int(ObjType.POT_OIL) and it.lamplit
    ]
    if len(lit) != 1 or lit[0].quan != 1:
        facts.append(f"lit potions: {[(it.id, it.quan) for it in lit]!r}")
    # C 1762 drops the split potion; the port keeps it lit in the
    # pack (the hold-another-object ledger row), so no source is
    # created: begin_burn's free-item guard is C's impossible() arm.
    assert not facts, str(facts)


def test_light_cocktail_splits_one_off_and_lights():
    _light_cocktail_splits_one_off_and_lights()


def _light_cocktail_snuff_remerges():
    """Pin (E3): the snuff re-merge (apply.c 1717-1731): a lit
    potion snuffs through end_burn and, unworn, goes through
    freeinv / addinv -- back in the hero's pack, unlit."""
    from conftest import SeqRng
    from core import apply
    from core.timeout import begin_burn

    world = _burn_world()
    oil = _e3_carry(
        world, _burn_obj("oil_0", ObjType.POT_OIL, (6, 4), 10, name="potion of oil")
    )
    begin_burn(world, oil, False)
    if not oil.lamplit:
        raise AssertionError("fixture: oil not lit")
    events, spent = apply.light_cocktail(world, "player", "oil_0", rng=SeqRng())
    facts = []
    if spent is not True or _messages(events) != ["You snuff the lit potion."]:
        facts.append(f"snuff: spent {spent!r} {_messages(events)!r}")
    if oil.lamplit or world.light_sources:
        facts.append(f"end_burn left: lamplit {oil.lamplit} {world.light_sources!r}")
    if oil.carrier != "player" or oil not in world.hero.inventory:
        facts.append(f"re-merge lost the potion: carrier {oil.carrier!r}")
    assert not facts, str(facts)


def test_light_cocktail_snuff_remerges():
    _light_cocktail_snuff_remerges()


def _light_cocktail_refusals():
    """Pin (E3): the refusals (apply.c 1712-1715, 1732-1735):
    uswallow answers "You have no elbow room." and Underwater
    the oxygen line, both without a turn and without lighting."""
    from conftest import SeqRng
    from core import apply

    world = _burn_world()
    you(world.hero).uswallow = True
    oil = _e3_carry(
        world, _burn_obj("oil_0", ObjType.POT_OIL, (6, 4), 10, name="potion of oil")
    )
    events, spent = apply.light_cocktail(world, "player", "oil_0", rng=SeqRng())
    facts = []
    if spent is not False or _messages(events) != ["You have no elbow room."]:
        facts.append(f"uswallow: spent {spent!r} {_messages(events)!r}")
    world = _burn_world()
    you(world.hero).uinwater = True
    oil = _e3_carry(
        world, _burn_obj("oil_0", ObjType.POT_OIL, (6, 4), 10, name="potion of oil")
    )
    events, spent = apply.light_cocktail(world, "player", "oil_0", rng=SeqRng())
    if spent is not True or _messages(events) != [
        "There is not enough oxygen to sustain a fire."
    ]:
        facts.append(f"underwater: spent {spent!r} {_messages(events)!r}")
    if oil.lamplit or world.light_sources:
        facts.append("refusal lit the potion")
    assert not facts, str(facts)


def test_light_cocktail_refusals():
    _light_cocktail_refusals()


# ============================================================
# Phase E4b: catch_lit / fire_damage (apply.c 1577-1627, trap.c
# 4456-4545) + the burning-oil dip call site (potion.c 2648-2649)
# ============================================================
#
# The fixtures reuse `_burn_world` / `_burn_obj` / `_carry` (carried
# items resolve to the hero's square) and `SeqRng`: catch_lit spends
# at most one rn2(2) (the cursed oil / magic lamp lottery, 1595-1599);
# fire_damage spends at most one rn2(20) (the luck lottery, 4510) and
# only when force is False.  `make_world` has no vision state, so
# could_see / can_see read the see-nothing view -- the sight pins
# build an all-ROOM map and run `vision_recalc` first (the C
# equivalent: the hero's square is COULD_SEE when the view is up).
# The dip pins drive `potion_dip` end-to-end: the burning-oil arm
# calls fire_damage(..., True, ux, uy) and the tail runs
# exercise(A_WIS, FALSE) (one rn2(2) draw) then useup(potion).


def _e4b_carry(world, item, mon_id="player"):
    item.pos = None
    _carry(world, item, mon_id)
    world.items[item.id] = item
    return item


def _catch_lit_carried_oil_lamp():
    """Pin (E4b): a carried unlit oil lamp catches light through
    fire_damage's catch_lit head -- C's message, lamplit set, and a
    light source at the hero's square (apply.c 1601-1624)."""
    from conftest import SeqRng
    from core.apply import catch_lit

    world = _burn_world()
    lamp = _e4b_carry(
        world, _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 100, name="oil lamp")
    )
    events, lit = catch_lit(world, lamp, rng=SeqRng())
    facts = []
    if lit is not True:
        facts.append(f"lit {lit!r}")
    if _messages(events) != ["Your oil lamp catches light!"]:
        facts.append(f"messages {_messages(events)!r}")
    if not lamp.lamplit:
        facts.append("lamplit not set")
    if [ls.id for ls in world.light_sources] != ["lamp_0"]:
        facts.append(f"sources {world.light_sources!r}")
    assert not facts, str(facts)


def test_catch_lit_carried_oil_lamp():
    _catch_lit_carried_oil_lamp()


def _catch_lit_blind_hero_feels_warm():
    """Pin (E4b): blind, the catch_lit line is C's 'feels warm.'
    (apply.c 1604-1607) -- the verb and the tail both follow Blind."""
    from conftest import SeqRng
    from core.apply import catch_lit

    world = _burn_world(blind=5)
    lamp = _e4b_carry(
        world, _burn_obj("lamp_0", ObjType.OIL_LAMP, (6, 4), 100, name="oil lamp")
    )
    events, lit = catch_lit(world, lamp, rng=SeqRng())
    facts = []
    if lit is not True:
        facts.append(f"lit {lit!r}")
    if _messages(events) != ["Your oil lamp feels warm."]:
        facts.append(f"messages {_messages(events)!r}")
    if not lamp.lamplit:
        facts.append("lamplit not set")
    assert not facts, str(facts)


def test_catch_lit_blind_hero_feels_warm():
    _catch_lit_blind_hero_feels_warm()


def _catch_lit_refusals():
    """Pin (E4b): the refusal ladder (apply.c 1585-1599): a brass
    lantern never lights by fire, a magic lamp with spe == 0 refuses,
    an oil lamp with age == 0 is out of fuel, a cursed candelabrum
    refuses -- all draw-free."""
    from conftest import SeqRng
    from core.apply import catch_lit

    rows = [
        ("brass lantern", ObjType.BRASS_LANTERN, 100, 1, False),
        ("magic lamp", ObjType.MAGIC_LAMP, 100, 0, False),
        ("oil lamp", ObjType.OIL_LAMP, 0, 1, False),
        ("candelabrum", ObjType.CANDELABRUM_OF_INVOCATION, 100, 2, True),
    ]
    facts = []
    for name, otyp, age, spe, cursed in rows:
        world = _burn_world()
        item = _e4b_carry(
            world,
            _burn_obj("x_0", otyp, (6, 4), age, spe=spe, cursed=cursed, name=name),
        )
        events, lit = catch_lit(world, item, rng=SeqRng())
        if lit is not False or events != [] or item.lamplit or world.light_sources:
            facts.append(
                f"{name}: lit={lit!r} events={events!r} lamplit={item.lamplit}"
            )
    assert not facts, str(facts)


def test_catch_lit_refusals():
    _catch_lit_refusals()


def _catch_lit_cursed_oil_lamp_lottery():
    """Pin (E4b): a cursed oil lamp draws ONE rn2(2) (apply.c
    1595-1599): preset 0 refuses (``!rn2(2)`` is true), preset 1
    lights.  The cursed candelabrum above draws nothing -- this pin
    pins the draw count of the cursed-lamp gate."""
    from conftest import SeqRng
    from core.apply import catch_lit

    facts = []
    world = _burn_world()
    lamp = _e4b_carry(
        world,
        _burn_obj(
            "lamp_0", ObjType.OIL_LAMP, (6, 4), 100, cursed=True, name="oil lamp"
        ),
    )
    events, lit = catch_lit(world, lamp, rng=SeqRng(0))
    if lit is not False or events != [] or lamp.lamplit:
        facts.append(f"preset 0: lit={lit!r} events={events!r} lamplit={lamp.lamplit}")
    world = _burn_world()
    lamp = _e4b_carry(
        world,
        _burn_obj(
            "lamp_0", ObjType.OIL_LAMP, (6, 4), 100, cursed=True, name="oil lamp"
        ),
    )
    events, lit = catch_lit(world, lamp, rng=SeqRng(1))
    if lit is not True or not lamp.lamplit:
        facts.append(f"preset 1: lit={lit!r} lamplit={lamp.lamplit}")
    if _messages(events) != ["Your oil lamp catches light!"]:
        facts.append(f"preset 1 messages {_messages(events)!r}")
    assert not facts, str(facts)


def test_catch_lit_cursed_oil_lamp_lottery():
    _catch_lit_cursed_oil_lamp_lottery()


def _e4b_dip_setup(world, obj, potion):
    """Both dippees are carried; the potion_dip arm reads ``obj``
    (the dippee) and ``potion`` (the burning dipper)."""
    _e4b_carry(world, obj)
    _e4b_carry(world, potion)
    return obj, potion


def _dip_burning_oil_into_scroll():
    """Pin (E4b): dipping a burning potion of oil into a scroll
    destroys the scroll (fire_damage, trap.c 4517-4531) and uses up
    the potion (potion.c 2681-2684: exercise(A_WIS, FALSE) then
    useup).  The potion is lamplit; its begin_burn timer is a
    fixture-side state, not part of the assertion."""
    from conftest import SeqRng
    from core.potions import potion_dip
    from core.vision import vision_recalc

    world = _burn_world()
    vision_recalc(world)  # the hero's square is COULD_SEE (lit ROOM)
    scroll = _burn_obj(
        "scroll_0",
        ObjType.SCR_IDENTIFY,
        (6, 4),
        0,
        name="scroll of identify",
        oclass=int(ObjClass.SCROLL),
    )
    oil = _burn_obj(
        "oil_0", ObjType.POT_OIL, (6, 4), 10, name="potion of oil", lamplit=True
    )
    _e4b_dip_setup(world, scroll, oil)
    # force=True draws nothing in fire_damage; exercise(A_WIS, FALSE)
    # draws one rn2(2) (attrib.exercise's loss half).
    events, spent = potion_dip(world, world.hero, scroll, oil, SeqRng(1))
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if "scroll_0" in world.items:
        facts.append("scroll not destroyed")
    if "oil_0" in world.items:
        facts.append("potion not used up")
    if _messages(events) != ["Your scroll of identify catches fire and burns."]:
        facts.append(f"messages {_messages(events)!r}")
    assert not facts, str(facts)


def test_dip_burning_oil_into_scroll():
    _dip_burning_oil_into_scroll()


def _dip_burning_oil_into_lit_oil_potion():
    """Pin (E4b): a burning potion of oil dipped into an ALREADY-lit
    potion of oil destroys the dippee (fire_damage's potion arm,
    trap.c 4532-4539, row 2: ``dindx = (otyp != POT_OIL) ? 1 : 2``) --
    catch_lit refuses the already-lit dippee, so the potion arm runs.
    An unlit oil dippee takes the catch_lit-first path instead (the
    next pin); a potion of a different type never reaches the oil
    arm at all -- _dip_mix (potion.c 2503) precedes it."""
    from conftest import SeqRng
    from core.potions import potion_dip
    from core.vision import vision_recalc

    world = _burn_world()
    vision_recalc(world)
    dippee = _burn_obj(
        "dippee_0",
        ObjType.POT_OIL,
        (6, 4),
        10,
        name="potion of oil",
        oclass=int(ObjClass.POTION),
        lamplit=True,
    )
    oil = _burn_obj(
        "oil_0", ObjType.POT_OIL, (6, 4), 10, name="potion of oil", lamplit=True
    )
    _e4b_dip_setup(world, dippee, oil)
    events, spent = potion_dip(world, world.hero, dippee, oil, SeqRng(1))
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if "dippee_0" in world.items:
        facts.append("dippee not destroyed")
    if "oil_0" in world.items:
        facts.append("potion not used up")
    if _messages(events) != ["Your potion of oil ignites and explodes."]:
        facts.append(f"messages {_messages(events)!r}")
    assert not facts, str(facts)


def test_dip_burning_oil_into_lit_oil_potion():
    _dip_burning_oil_into_lit_oil_potion()


def _dip_burning_oil_into_unlit_oil_potion():
    """Pin (E4b): dipping a burning potion of oil into an UNLIT
    potion of oil does not destroy it -- fire_damage runs catch_lit
    first (trap.c 4469), the unlit dippee catches light (apply.c
    1584-1624) and fire_damage answers False; the burning dipper is
    then used up by the potion.c 2681-2684 tail.  The dippee's
    begin_burn leaves it lamplit with a BURN_OBJECT timer (age 10
    burns for 10 turns, so it stays lit with age 0)."""
    from conftest import SeqRng
    from core.potions import potion_dip

    world = _burn_world()
    dippee = _burn_obj(
        "dippee_0",
        ObjType.POT_OIL,
        (6, 4),
        10,
        name="potion of oil",
        oclass=int(ObjClass.POTION),
    )
    oil = _burn_obj(
        "oil_0", ObjType.POT_OIL, (6, 4), 10, name="potion of oil", lamplit=True
    )
    _e4b_dip_setup(world, dippee, oil)
    events, spent = potion_dip(world, world.hero, dippee, oil, SeqRng(1))
    facts = []
    if spent is not True:
        facts.append(f"spent {spent!r}")
    if "dippee_0" not in world.items:
        facts.append("dippee was destroyed")
    if "oil_0" in world.items:
        facts.append("potion not used up")
    if _messages(events) != ["Your potion of oil catches light!"]:
        facts.append(f"messages {_messages(events)!r}")
    if "dippee_0" in world.items and not world.items["dippee_0"].lamplit:
        facts.append("dippee did not catch light")
    assert not facts, str(facts)


def test_dip_burning_oil_into_unlit_oil_potion():
    _dip_burning_oil_into_unlit_oil_potion()
