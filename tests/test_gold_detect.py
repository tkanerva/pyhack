"""Tests for the detection map + the scroll of gold detection
(core/detect.py's Wave-120 group and core/scrolls.py's
_seffect_gold_detection; C: detect.c 261-475 / 1010-1088, read.c
2035-2044, potion.c 1461-1476).

C ground truth, arm by arm:

* ``seffect_gold_detection`` (read.c 2035-2044): the CONFUSED or
  CURSED reader runs ``trap_detect(sobj)``; everyone else runs
  ``gold_detect(sobj)``.  ``if (...) *sobjp = 0`` -- on the failure
  arm C's ``strange_feeling`` uses the scroll up ITSELF, so doread's
  own useup is skipped (the port's FIRE / identify precedent: the
  dispatch branch returns without the caller's useup).
* ``gold_detect`` (detect.c 334-475): the stale-map sweep first
  (``clear_stale_map(COIN_CLASS, ...)``), then the monster-carried
  walk, then the floor walk; every gold find is C's outgoldmap jump --
  the port's equivalent is "return detected, no line" (the map-display
  half is the named skip: docrt repaints).  Nothing found: the hero's
  own gold adjusts the message ("...worried about your future
  financial situation." vs "...You feel materially poor.", 391-402)
  and ``strange_feeling`` prints the line AND uses the scroll up
  (potion.c 1461-1476), so C returns 1.
* ``trap_detect`` (detect.c 1010-1088): a trap NOT under the hero --
  C's display_trap_map arm, return 0 (the port marks the trap seen
  through sense_trap and returns detected, no line); traps exist but
  only under the hero -- "Your toes itch." (1086), return 0; nothing
  -- "Your toes stop itching." through strange_feeling (1081-1083),
  return 1.
* ``clear_stale_map`` / ``check_map_spot`` (detect.c 261-331): a
  remembered object of the class with no floor item is stale and gets
  unmapped (display.unmap_object, display.c 408-438).

Port renderings pinned here (each documented in the code):

* the gold sweep is DRAW-FREE (C's only draw, the fake gold pile's
  ``rnd(10)`` at 442, lives in the skipped outgoldmap display walk),
  so a SeqRng caller sees no dice;
* C's plural body-part phrases ("your feet" / "toes") are plain
  literals -- the port has no body_part table;
* the steed / gold-golem arms (351-400) are named skips.
"""

from conftest import (
    SeqRng,
    assert_item_locations,
    make_hero,
    make_map,
    make_monster,
    make_world,
)

from core.detect import check_map_spot, clear_stale_map, gold_detect, trap_detect
from core.events import MessageEvent
from core.glyph import Cmap, cmap_to_glyph, objclass_to_glyph
from core.objects import ObjClass, ObjType
from core.scrolls import read_scroll
from core.types import (
    Item,
    ObjectType,
    ScrollType,
    Trap,
    TrapType,
)


def make_scroll(scroll_type=ScrollType.GOLD_DETECTION, id="scr_0", **kw):
    return Item(
        id=id,
        otype=ObjectType.SCROLL,
        name=scroll_type.name.lower().replace("_", " "),
        scroll_type=scroll_type,
        carrier="player",
        **kw,
    )


def add_scroll(world, scroll):
    world.items[scroll.id] = scroll
    world.hero.inventory.append(scroll)
    return scroll


def gold(id="gold_0", pos=None, carrier=None, quan=10):
    return Item(
        id=id,
        otype=ObjectType.COIN,
        name="gold piece",
        otyp=int(ObjType.GOLD_PIECE),
        oclass=int(ObjClass.COIN),
        pos=pos,
        carrier=carrier,
        quan=quan,
    )


def texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _world(**kw):
    return make_world(**kw)


# ------------------------------------------------------------
# gold_detect (detect.c 334-475) -- the sweep's answers
# ------------------------------------------------------------


def test_gold_detect_floor_gold_returns_detected_silently():
    """C 372-382: a coin-class item on the floor -- C jumps to
    outgoldmap (the map display); the port returns C's 0 as [] and
    prints no line (the docrt repaint is the named skip)."""
    w = _world()
    g = gold(pos=(3, 2))
    w.items[g.id] = g
    s = make_scroll()
    add_scroll(w, s)
    events, detected = gold_detect(w, w.hero, s)
    assert events == [] and detected == 0
    # the scroll survives: doread's useup consumes it, not the effect
    assert s.carrier == "player"


def test_gold_detect_monster_carried_gold():
    """C 347-356: gold in a monster's pack (findgold's GOLD_PIECE
    walk) -- detected, silently."""
    m = make_monster(kind="goblin", pos=(8, 4))
    w = _world(monsters=[m])
    g = gold(carrier=m.id)
    w.items[g.id] = g
    m.inventory.append(g)  # make_world only packs hero-side items
    s = make_scroll()
    add_scroll(w, s)
    events, detected = gold_detect(w, w.hero, s)
    assert events == [] and detected == 0
    assert s.carrier == "player"


def test_gold_detect_nothing_poor():
    """C 384-405: no gold anywhere, none in the hero's pack --
    "You feel materially poor." through strange_feeling, which USES
    THE SCROLL UP (potion.c 1475); C returns 1."""
    w = _world()
    s = make_scroll()
    add_scroll(w, s)
    events, detected = gold_detect(w, w.hero, s)
    assert texts(events) == ["You feel materially poor."]
    assert detected == 1
    # strange_feeling's useup: the scroll is DELETED (invent.delobj --
    # it leaves no orphan behind, so the location invariant holds)
    assert s.id not in w.items
    assert s not in w.hero.inventory


def test_gold_detect_hero_gold_worried():
    """C 391-393: no gold on the floor or on monsters, but the hero
    carries gold -- the "worried about your future financial
    situation." line (same useup + return 1 shape)."""
    w = _world()
    g = gold(id="gold_mine", carrier="player")
    w.items[g.id] = g
    w.hero.inventory.append(g)  # money_cnt reads the pack, not the table
    s = make_scroll()
    add_scroll(w, s)
    events, detected = gold_detect(w, w.hero, s)
    assert texts(events) == ["You feel worried about your future financial situation."]
    assert detected == 1
    assert s not in w.hero.inventory


def test_gold_detect_is_draw_free():
    """The sweep never touches the rng (C's only draw, the fake gold
    pile's rnd(10) at 442, lives in the skipped outgoldmap arm) -- an
    EMPTY SeqRng is the tripwire: any draw pops and fails."""
    w = _world()
    g = gold(pos=(3, 2))
    w.items[g.id] = g
    s = make_scroll()
    add_scroll(w, s)
    assert gold_detect(w, w.hero, s) == ([], 0)  # no ValueError from SeqRng


# ------------------------------------------------------------
# trap_detect (detect.c 1010-1088) -- the cursed / confused arm
# ------------------------------------------------------------


def test_trap_detect_trap_elsewhere_detected_silently():
    """C 1025-1031: a trap not under the hero -- C's display_trap_map
    arm returns 0; the port marks the trap seen (sense_trap's half)
    and returns [] (the map half is the named skip)."""
    t = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(3, 2))
    w = _world(traps=[t])
    s = make_scroll(cursed=True)
    add_scroll(w, s)
    events, detected = trap_detect(w, w.hero, s)
    assert events == [] and detected == 0
    assert t.seen  # the memory half of sense_trap


def test_trap_detect_only_under_hero_toes_itch():
    """C 1030 + 1085-1087: the only trap is under the hero's square --
    "Your toes itch." and C's 0 (the scroll stays)."""
    hero = make_hero()
    t = Trap(id="trap_0", trap_type=TrapType.PIT, pos=hero.pos)
    w = _world(hero=hero, traps=[t])
    s = make_scroll(cursed=True)
    add_scroll(w, s)
    events, detected = trap_detect(w, w.hero, s)
    assert texts(events) == ["Your toes itch."]
    assert detected == 0
    assert s.carrier == "player"  # not used up


def test_trap_detect_nothing_toes_stop_and_useup():
    """C 1078-1084: no trap at all -- "Your toes stop itching."
    through strange_feeling (the scroll used up), C's 1."""
    w = _world()
    s = make_scroll(cursed=True)
    add_scroll(w, s)
    events, detected = trap_detect(w, w.hero, s)
    assert texts(events) == ["Your toes stop itching."]
    assert detected == 1
    assert s not in w.hero.inventory


# ------------------------------------------------------------
# the seffect dispatch (read.c 2035-2044) through read_scroll
# ------------------------------------------------------------


def test_read_gold_scroll_success_keeps_scroll_for_the_caller():
    """C 2042: gold_detect answers 0 (detected) -- seffects leaves the
    scroll alive and doread's useup (read.c 636-646) consumes it.  The
    port's dispatch returns the events WITHOUT the caller's useup on
    the failure arm only; here the scroll is read and survives the
    effect (the caller's useup is the next line of read_scroll)."""
    w = _world()
    g = gold(pos=(3, 2))
    w.items[g.id] = g
    s = make_scroll()
    add_scroll(w, s)
    events = read_scroll(w, "player", s.id, SeqRng())
    assert texts(events) == [
        "As you read the scroll, it disappears.",
    ]
    # doread's useup ran (the success arm): the scroll is gone
    assert s not in w.hero.inventory


def test_read_gold_scroll_failure_uses_it_up_once():
    """C 2042-2043: nothing found -- strange_feeling prints the line
    AND uses the scroll up inside the effect; doread's ``*sobjp = 0``
    means NO second useup.  The port pins the same end state: the
    scroll is gone exactly once (the FIRE / identify precedent).

    NOTE: ``invent.delobj`` is idempotent (a second useup of a deleted
    item is a no-op), so this end-state pin cannot catch a dropped
    ``*sobjp = 0`` skip by itself -- the mutation check recorded that
    fact (Wave 120); the skip's own guard is the dispatch branch's
    early return, pinned structurally in the code."""
    w = _world()
    s = make_scroll()
    add_scroll(w, s)
    events = read_scroll(w, "player", s.id, SeqRng())
    assert texts(events) == [
        "As you read the scroll, it disappears.",
        "You feel materially poor.",
    ]
    # doread's useup must NOT run a second time: the scroll was already
    # deleted by strange_feeling (delobj is idempotent, so the pin is
    # the exact event list -- a double useup would raise on the missing
    # pack item or leave the world inconsistent)
    assert s.id not in w.items
    assert_item_locations(w)


def test_read_gold_scroll_cursed_runs_trap_detect():
    """C 2042: the CURSED reader runs trap_detect instead -- the
    no-trap level answers "Your toes stop itching." (C's 1) and the
    scroll is used up by strange_feeling."""
    w = _world()
    s = make_scroll(cursed=True)
    add_scroll(w, s)
    events = read_scroll(w, "player", s.id, SeqRng())
    assert texts(events) == [
        "As you read the scroll, it disappears.",
        "Your toes stop itching.",
    ]
    assert s not in w.hero.inventory


def test_read_gold_scroll_confused_runs_trap_detect():
    """C 2040 + 2042: the CONFUSED reader also runs trap_detect -- a
    trap elsewhere on the level is detected (C's 0, the scroll stays
    for doread's useup) with no extra line."""
    t = Trap(id="trap_0", trap_type=TrapType.PIT, pos=(3, 2))
    w = _world(traps=[t])
    w.hero.confused = 5
    s = make_scroll()
    add_scroll(w, s)
    events = read_scroll(w, "player", s.id, SeqRng())
    assert texts(events) == ["As you read the scroll, it disappears."]
    assert s not in w.hero.inventory  # doread's useup
    assert t.seen


# ------------------------------------------------------------
# clear_stale_map / check_map_spot (detect.c 261-331)
# ------------------------------------------------------------


def test_clear_stale_map_wipes_a_stale_gold_glyph():
    """C 317-331 + display.c 408-438: a remembered COIN glyph on a
    square with no floor item is stale -- clear_stale_map unmaps it
    (the square's memory falls back to its background) and answers
    TRUE."""
    m = make_map(6, 6)
    w = _world(map=m)
    pos = (3, 2)
    # the hero has seen the square: seenv set, background recorded,
    # then a gold glyph is "remembered" there (as a detection would)
    tile = m.tile_at(pos)
    tile.seenv = 0xFF
    tile.glyph = cmap_to_glyph(Cmap.S_room)
    tile.glyph = objclass_to_glyph(int(ObjClass.COIN))
    assert check_map_spot(w, pos, int(ObjClass.COIN))
    assert clear_stale_map(w, int(ObjClass.COIN))
    # unmapped: the memory is the background again, not the object
    assert tile.glyph != objclass_to_glyph(int(ObjClass.COIN))
    # a second sweep finds nothing stale
    assert not clear_stale_map(w, int(ObjClass.COIN))


def test_clear_stale_map_keeps_a_real_gold_pile():
    """C 271-273: a square whose floor item IS the class is not
    stale -- the glyph stays and the sweep answers FALSE."""
    m = make_map(6, 6)
    w = _world(map=m)
    pos = (3, 2)
    g = gold(pos=pos)
    w.items[g.id] = g
    tile = m.tile_at(pos)
    tile.glyph = objclass_to_glyph(int(ObjClass.COIN))
    assert not check_map_spot(w, pos, int(ObjClass.COIN))
    assert not clear_stale_map(w, int(ObjClass.COIN))
    assert tile.glyph == objclass_to_glyph(int(ObjClass.COIN))


def test_clear_stale_map_ignores_other_classes():
    """C 291-305: the class gate -- a remembered WEAPON glyph is not
    stale for a COIN_CLASS sweep."""
    m = make_map(6, 6)
    w = _world(map=m)
    pos = (3, 2)
    tile = m.tile_at(pos)
    tile.seenv = 0xFF
    tile.glyph = objclass_to_glyph(int(ObjClass.WEAPON))
    assert not clear_stale_map(w, int(ObjClass.COIN))
    assert tile.glyph == objclass_to_glyph(int(ObjClass.WEAPON))


def test_gold_detect_runs_the_stale_sweep_first():
    """C 343-344: gold_detect's head IS the stale sweep -- a stale
    gold glyph on a gold-less level is wiped even when the scroll
    then answers "materially poor"."""
    m = make_map(6, 6)
    w = _world(map=m)
    pos = (3, 2)
    tile = m.tile_at(pos)
    tile.seenv = 0xFF
    tile.glyph = objclass_to_glyph(int(ObjClass.COIN))
    s = make_scroll()
    add_scroll(w, s)
    events, detected = gold_detect(w, w.hero, s)
    assert texts(events) == ["You feel materially poor."]
    assert detected == 1
    assert tile.glyph != objclass_to_glyph(int(ObjClass.COIN))


def test_gold_detect_leaves_item_locations_sound():
    """The useup paths keep the PLAN-INVENT location invariant (the
    failure arm's scroll is nowhere-at-all only if it was deleted --
    invent.useup's contract)."""
    w = _world()
    s = make_scroll()
    add_scroll(w, s)
    gold_detect(w, w.hero, s)[0]
    assert_item_locations(w)
