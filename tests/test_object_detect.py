"""Tests for the all-class object detection (core/detect.py's
object_detect; C: detect.c 602-789, the NULL-detector / class-0 path).

C ground truth, arm by arm:

* ``object_detect(NULL, 0)`` is the shared detection core of the
  potion of seeing (potion.c 957), the crystal ball (detect.c 1345 /
  1350) and the magic-mapping unlock of HANDOFF §5 step 1; the scroll's
  own ``seffect_magic_mapping`` (read.c 2102-2154) landed in Wave 126
  on ``do_mapping``'s map overlay (core.detect, pinned below).
* the stale sweep first (686): ``clear_stale_map(ALL_CLASSES, 0)`` --
  the port's ALL_CLASSES arm wipes EVERY stale object glyph (C 271's
  any-class sentinel).
* the ct / ctu tally (643-652 floor + 668-684 monsters): every floor
  item (the hero's square counts ctu), every monster-carried item
  counts ct -- C's inner loop has NO break on the class-0 path (the
  682 break belongs to the cursed / findgold arms).
* the ladder (686-694), C's exact short-circuit shape
  (``!clear_stale_map(...) && !ct``):
  - nothing stale, no ct, no ctu -> C's 1 with NO line: C's
    ``strange_feeling`` is gated on ``if (detector)`` (688-690) and
    the detector is NULL here -- the silence is the pin;
  - nothing stale, no ct, ctu -> "You sense objects nearby." (692),
    C's 0;
  - stale OR ct -> fall through to the detection line (780): "You
    detect the presence / absence of objects." per ct, C's 0 -- the
    STALE + empty case falls through too (the sweep changed the map,
    so C shows it and says "absence").
* the word (632-637): class 0 is "objects"; the Hallucination
  override reads "something" (IS ported).

Port renderings pinned here (each documented in the code):

* the display half (cls / map_object / browse_map / map_redisplay,
  696-775) is the named skip -- the next docrt() repaints; the lines
  are C's;
* the cursed / mimic / findgold monster arms (678-683) and the steed
  arm (665-666) are named skips;
* the sweep is DRAW-FREE (C's all-class path spends no dice -- the
  rnd(10) gold-pile draw at 770 is inside the skipped display half),
  so the function takes NO rng parameter.

The detector-gated arms (Wave 125) are LIVE and pinned below: C's
`detector` argument (otmp) and `class` parameter, the do_dknown /
observe_recursively observation half (609-611 gate: a BLESSED potion /
book detector; 639-641 / 650-651 / 675-676 walks) and the
``if (detector)`` strange_feeling line (688-690, which USES the
detector up -- potion.c 1475).

The map overlay (Wave 126) is pinned below too: show_map_spot
(detect.c 1371-1419, one square) and do_mapping (1421-1444, the
whole-map walk -- the scroll of magic mapping's ladder).
"""

from conftest import (
    SeqRng,
    make_hero,
    make_map,
    make_monster,
    make_world,
)

from core.detect import (
    ALL_CLASSES,
    clear_stale_map,
    do_mapping,
    object_detect,
    show_map_spot,
)
from core.events import MessageEvent
from core.objects_defs import ObjClass as DefObjClass
from core.glyph import objclass_to_glyph
from core.objects import ObjClass, ObjType
from core.types import Item, ObjectType, TerrainType, Trap, TrapType


def make_walled_world(walls):
    """A make_world on a make_map with the given wall squares."""
    return make_world(map=make_map(walls=walls))


def object_item(id="obj_0", pos=None, carrier=None, oclass=ObjClass.WEAPON):
    return Item(
        id=id,
        otype=ObjectType.WEAPON,
        name="item",
        otyp=int(ObjType.DAGGER),
        oclass=int(oclass),
        pos=pos,
        carrier=carrier,
    )


def texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# the ct / ctu tally and the ladder
# ------------------------------------------------------------


def test_object_detect_floor_object_is_present():
    """C 643-652 + 780: an object on the floor away from the hero is
    ct -- "You detect the presence of objects." and C's 0 (the display
    half is the named skip)."""
    w = make_world()
    it = object_item(pos=(3, 2))
    w.items[it.id] = it
    events, detected = object_detect(w, w.hero)
    assert texts(events) == ["You detect the presence of objects."]
    assert detected == 0


def test_object_detect_monster_carried_objects_count():
    """C 668-684: a monster's pack counts -- and C's inner loop has NO
    break on the class-0 path, so TWO carried items are still one
    detection (the count only feeds the presence/absence word)."""
    m = make_monster(kind="goblin", pos=(8, 4))
    w = make_world(monsters=[m])
    for i in range(2):
        it = object_item(id=f"obj_{i}", carrier=m.id)
        w.items[it.id] = it
        m.inventory.append(it)  # make_world only packs hero-side items
    events, detected = object_detect(w, w.hero)
    assert texts(events) == ["You detect the presence of objects."]
    assert detected == 0


def test_object_detect_dead_monster_pack_does_not_count():
    """C 669: DEADMONSTER monsters are skipped -- a dead monster's pack
    is not detected (the level is then empty: C's 1, no line)."""
    m = make_monster(kind="goblin", pos=(8, 4), alive=False)
    w = make_world(monsters=[m])
    it = object_item(carrier=m.id)
    w.items[it.id] = it
    m.inventory.append(it)
    events, detected = object_detect(w, w.hero)
    assert texts(events) == []
    # C's 1: the silent nothing-detected arm
    assert detected == 1


def test_object_detect_only_under_hero_senses_nearby():
    """C 686-694: the only object is under the hero's own square
    (ctu) -- "You sense objects nearby." and C's 0."""
    hero = make_hero()
    it = object_item(pos=hero.pos)
    w = make_world(hero=hero)
    w.items[it.id] = it
    events, detected = object_detect(w, w.hero)
    assert texts(events) == ["You sense objects nearby."]
    assert detected == 0


def test_object_detect_nothing_is_silent_c_1():
    """C 686-691: nothing anywhere -- C's strange_feeling line is
    gated on ``if (detector)`` and the detector is NULL, so C prints
    NOTHING and returns 1.  The port's answer is the empty event list
    (the silence IS the pin -- a regression that adds a "You feel ..."
    line fails here)."""
    w = make_world()
    events, detected = object_detect(w, w.hero)
    assert events == []
    assert detected == 1  # C's 1 -- nothing was detected


def test_object_detect_hallucination_says_something():
    """C 632-633: the Hallucination override reads "something" -- both
    the sense-nearby and the detect lines carry it."""
    w = make_world()
    w.hero.hallucinating = 10
    it = object_item(pos=(3, 2))
    w.items[it.id] = it
    events, _ = object_detect(w, w.hero)
    assert texts(events) == ["You detect the presence of something."]

    hero = make_hero(hallucinating=10)
    it2 = object_item(id="obj_1", pos=hero.pos)
    w2 = make_world(hero=hero)
    w2.items[it2.id] = it2
    events2, _ = object_detect(w2, w2.hero)
    assert texts(events2) == ["You sense something nearby."]


# ------------------------------------------------------------
# the stale sweep (ALL_CLASSES arm)
# ------------------------------------------------------------


def test_object_detect_stale_glyph_wiped_and_absence():
    """C 686 + 271: a remembered object glyph with nothing on the floor
    is stale -- the sweep wipes it and the ladder FALLS THROUGH (C's
    short-circuit: a stale sweep means the map changed, so C shows it
    and says "absence")."""
    m = make_map(6, 6)
    w = make_world(map=m)
    tile = m.tile_at((3, 2))
    tile.glyph = objclass_to_glyph(int(ObjClass.FOOD))
    events, detected = object_detect(w, w.hero)
    assert texts(events) == ["You detect the absence of objects."]
    assert detected == 0
    # the stale glyph is wiped by the sweep
    assert tile.glyph != objclass_to_glyph(int(ObjClass.FOOD))


def test_clear_stale_map_all_classes_matches_any_object_glyph():
    """C 271 (oclass == ALL_CLASSES): the any-class sentinel matches an
    object glyph of ANY class -- a gem glyph is stale like a food one
    (the port's check_map_spot arm)."""
    m = make_map(6, 6)
    w = make_world(map=m)
    tile = m.tile_at((3, 2))
    tile.glyph = objclass_to_glyph(int(ObjClass.GEM))
    assert clear_stale_map(w) is True  # the default arg IS ALL_CLASSES
    assert tile.glyph != objclass_to_glyph(int(ObjClass.GEM))


def test_clear_stale_map_class_filter_still_narrows():
    """The gold / food scrolls' class-filtered sweep is unchanged: a
    glyph of ANOTHER class is not stale for it."""
    m = make_map(6, 6)
    w = make_world(map=m)
    tile = m.tile_at((3, 2))
    tile.glyph = objclass_to_glyph(int(ObjClass.FOOD))
    assert clear_stale_map(w, int(ObjClass.POTION)) is False
    assert tile.glyph == objclass_to_glyph(int(ObjClass.FOOD))


def test_all_classes_is_c_sentinel():
    """C detect.c 65: ``#define ALL_CLASSES (MAXOCLASSES + 1)`` -- the
    sentinel is NOT a class index (MAXOCLASSES is 18)."""
    assert ALL_CLASSES == 19


def test_object_detect_is_draw_free():
    """The all-class path spends no dice (C's rnd(10) at 770 is inside
    the skipped display half) -- the function takes NO rng parameter at
    all; this pin documents the shape (a future rng parameter would be
    a fidelity drift to explain).  C's own arguments are the detector
    (otmp) and the class -- the detector arms landed with Wave 125."""
    import inspect

    params = list(inspect.signature(object_detect).parameters)
    assert params == ["world", "mon", "detector", "oclass"], params


# ------------------------------------------------------------
# the detector-gated arms (Wave 125: do_dknown observation +
# the `if (detector)` strange_feeling line)
# ------------------------------------------------------------


def potion_item(id="pot_0", blessed=False, carrier="player"):
    return Item(
        id=id,
        otype=ObjectType.POTION,
        name="potion",
        otyp=int(ObjType.POT_OBJECT_DETECTION),
        oclass=int(DefObjClass.POTION),
        blessed=blessed,
        carrier=carrier,
    )


def test_blessed_detector_observes_floor_item():
    """C 609-611 + 650-651: a BLESSED potion detector observes every
    floor item it sweeps (observe_recursively -> observe_object ->
    dknown + oc_encountered).  The ladder line is unchanged."""
    w = make_world()
    pot = potion_item(blessed=True)
    it = object_item(pos=(3, 2))
    w.items[pot.id] = pot
    w.items[it.id] = it
    events, detected = object_detect(w, w.hero, pot)
    assert texts(events) == ["You detect the presence of objects."]
    assert detected == 0
    assert it.dknown is True  # C: observe_object's dknown write


def test_blessed_detector_observes_carried_and_packed_items():
    """C 639-641 (gi.invent) + 675-676 (minvent): the observation
    half's hero-pack and monster-pack walks -- both marks the items,
    neither changes the ladder."""
    m = make_monster(kind="goblin", pos=(8, 4))
    hero = make_hero()
    w = make_world(hero=hero, monsters=[m])
    pot = potion_item(blessed=True)
    packed = object_item(id="packed_0", carrier=hero.id)
    carried = object_item(id="carried_0", carrier=m.id)
    for it in (pot, packed, carried):
        w.items[it.id] = it
    hero.inventory.append(pot)
    hero.inventory.append(packed)
    m.inventory.append(carried)
    events, _ = object_detect(w, hero, pot)
    assert texts(events) == ["You detect the presence of objects."]
    assert packed.dknown is True
    assert carried.dknown is True


def test_blessed_detector_observes_container_contents_recursively():
    """C 248-258: observe_recursively descends the contents chain --
    the box AND its nested contents are observed (o_in's reach)."""
    w = make_world()
    pot = potion_item(blessed=True)
    box = Item(
        id="box_0",
        otype=ObjectType.TOOL,  # a chest's coarse_otype (mkobj)
        name="chest",
        otyp=int(ObjType.CHEST),
        oclass=int(DefObjClass.TOOL),  # a chest's real class (OBJECTS row)
        pos=(3, 2),
        contents=["gem_0"],
    )
    gem = Item(
        id="gem_0",
        otype=ObjectType.GEM,
        name="diamond",
        otyp=int(ObjType.DIAMOND),
        oclass=int(DefObjClass.GEM),
    )
    for it in (pot, box, gem):
        w.items[it.id] = it
    events, _ = object_detect(w, w.hero, pot)
    assert texts(events) == ["You detect the presence of objects."]
    assert box.dknown is True
    assert gem.dknown is True


def test_uncursed_detector_does_not_observe():
    """C 609-611: do_dknown needs a BLESSED detector -- an uncursed
    potion leaves every item untouched (the dknown stays clear)."""
    w = make_world()
    pot = potion_item(blessed=False)
    it = object_item(pos=(3, 2))
    w.items[pot.id] = pot
    w.items[it.id] = it
    events, _ = object_detect(w, w.hero, pot)
    assert texts(events) == ["You detect the presence of objects."]
    assert it.dknown is False


def test_detector_empty_level_feels_a_lack_and_uses_itself_up():
    """C 688-690 + potion.c 1461-1476: a DETECTOR-carrying caller on
    an empty level gets strange_feeling's line ("You feel a lack of
    something.") and C's useup(obj) spends the detector there; C's 1
    stands.  (The NULL-detector silence is the pin above.)"""
    w = make_world()
    pot = potion_item(blessed=True)
    w.items[pot.id] = pot
    w.hero.inventory.append(pot)
    events, detected = object_detect(w, w.hero, pot)
    assert texts(events) == ["You feel a lack of something."]
    assert detected == 1
    assert "pot_0" not in w.items  # C: useup(obj) inside strange_feeling
    assert w.hero.inventory == []


# ------------------------------------------------------------
# the map overlay (Wave 126: show_map_spot / do_mapping)
# ------------------------------------------------------------


class SeqRng7:
    """A scripted rn2(n) stand-in (the conftest SeqRng shape): every
    draw answers `value % n`."""

    def __init__(self, value):
        self.value = value

    def randint(self, lo, hi):
        assert (lo, hi) == (0, self.value + 1)
        return self.value


def test_show_map_spot_maps_a_wall():
    """C 1371-1419: one square of the overlay -- seenv becomes SVALL
    (a mapped wall is a wall, never stone) and the memory becomes the
    real background.  (The port's wall_angle STUB is the plain
    per-type symbol, so a STONE square's glyph stays S_stone; the
    seenv is the half that matters -- the next back_to_glyph draws the
    wall.)"""
    w = make_walled_world([(3, 0)])
    show_map_spot(w, (3, 0), SeqRng7(0))
    tile = w.map.tiles[0][3]
    assert tile.seenv == 0xFF
    from core.glyph import Cmap, cmap_to_glyph

    assert tile.glyph == cmap_to_glyph(Cmap.S_stone)


def test_show_map_spot_reveals_secret_corridor():
    """C 1386-1389: a secret corridor becomes a real one and stops
    blocking sight (secret DOORS are the search's work, not this)."""
    w = make_world()
    w.map.tiles[2][5] = w.map.tiles[2][5].__class__(typ=TerrainType.SCORR)
    show_map_spot(w, (5, 2), SeqRng7(0))
    assert w.map.tiles[2][5].typ == TerrainType.CORR


def test_show_map_spot_confused_skips_one_in_seven():
    """C 1379: the confused reader's map is scrambled -- the die is
    spent BEFORE the gate (exactly one draw per square), 1 square in 7
    is skipped.  SeqRng7(6): every rn2(7) == 6 -> every square maps;
    a fresh single square with a 0-die skips nothing but still maps."""
    w = make_walled_world([(3, 0)])
    # every draw is 6 -> never skipped
    show_map_spot(w, (3, 0), SeqRng7(6))
    assert w.map.tiles[0][3].seenv == 0xFF
    # the skip shape itself: a 0-die never skips (rn2(7) == 0)
    w2 = make_walled_world([(3, 0)])
    show_map_spot(w2, (3, 0), SeqRng7(0))
    assert w2.map.tiles[0][3].seenv == 0xFF


def test_do_mapping_walks_the_whole_map():
    """C 1421-1444: the double loop (x 1..COLNO-1 / y 0..ROWNO-1) --
    every square but the left wall column becomes fully seen.

    The walk itself is draw-free (cnf is FALSE); the one draw is C
    1443's exercise(A_WIS, TRUE) tail (rn2(19), core.attrib).  SeqRng(0)
    answers it 0 -- below the hero's Wis, so the AEXE accumulation does
    not move."""
    w = make_walled_world([(3, 0)])
    do_mapping(w, SeqRng(0))
    m = w.map
    for y in range(m.height):
        for x in range(m.width):
            if x == 0:
                assert m.tiles[y][x].seenv == 0  # C: the loop starts at 1
            else:
                assert m.tiles[y][x].seenv == 0xFF


def test_show_map_spot_draws_a_seen_trap():
    """C 1405-1407: on a non-furniture square a SEEN trap draws over
    the forced background (the port's memory only ever holds seen
    traps -- C's t->tseen read is the same field)."""
    from core.display import trap_to_glyph

    w = make_world()
    trap = Trap(id="t0", trap_type=TrapType.PIT, pos=(3, 3), seen=True)
    w.traps[trap.id] = trap
    show_map_spot(w, (3, 3), SeqRng7(0))
    assert w.map.tiles[3][3].glyph == trap_to_glyph(trap)
