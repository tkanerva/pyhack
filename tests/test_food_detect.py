"""Tests for the scroll of food detection (core/detect.py's
food_detect and core/scrolls.py's _seffect_food_detection; C:
detect.c 478-594, read.c 2046-2053).

C ground truth, arm by arm:

* ``seffect_food_detection`` (read.c 2046-2053): ``food_detect(sobj)``
  with NO confused / cursed detour (unlike the gold scroll); ``if (...)
  *sobjp = 0`` -- on the failure arm C's ``strange_feeling`` uses the
  scroll up ITSELF, so doread's own useup is skipped (the FIRE /
  identify precedent).
* ``food_detect`` (detect.c 478-594): the stale-map sweep first
  (``clear_stale_map(oclass)`` -- here the answer feeds the message
  ladder), then the ct / ctu tally walks (floor items, then monsters'
  packs, C's ``(!ct || !ctu)`` loop exit), then the three-arm ladder:
  - nothing detected: the stale arm ("You sense a lack of food
    nearby.", 516) or the twitch arm ("Your nose twitches.", 525)
    through strange_feeling (which USES THE SCROLL UP), C's 1;
  - only under the hero (``!ct``): "You smell food nearby." (542),
    C's 0;
  - food on the level: the tingle-and-smell ladder (578-586), C's 0.
* the confused / cursed reader (484-486): the search class flips to
  POTION_CLASS and the word to "something" IN PLACE -- a cursed food
  scroll still smells food; a confused one smells potions.
* the blessed tingle state ``You.uedibility`` (518-520 / 526-537 /
  543-547 / 579-582): the first blessed reading starts the tingle,
  later ones say "continues".

Port renderings pinned here (each documented in the code):

* the sweep is DRAW-FREE (C's food_detect spends no dice), so a
  SeqRng caller sees none;
* the ct > 0 map-display arm's display half (cls / map_object /
  browse_map / map_redisplay, 550-573 / 589-591) is the named skip --
  the next docrt() repaints; the line is C's;
* C's plural body-part phrases are plain literals ("nose").
"""

from conftest import (
    SeqRng,
    make_hero,
    make_map,
    make_monster,
    make_world,
)

from core.detect import food_detect
from core.events import MessageEvent
from core.glyph import Cmap, cmap_to_glyph, objclass_to_glyph
from core.objects import ObjClass, ObjType
from core.scrolls import read_scroll
from core.types import (
    Item,
    ObjectType,
    ScrollType,
    you,
)


def make_scroll(scroll_type=ScrollType.FOOD_DETECTION, id="scr_0", **kw):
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


def food(id="food_0", pos=None, carrier=None, quan=1):
    return Item(
        id=id,
        otype=ObjectType.FOOD,
        name="food ration",
        otyp=int(ObjType.FOOD_RATION),
        oclass=int(ObjClass.FOOD),
        pos=pos,
        carrier=carrier,
        quan=quan,
    )


def potion(id="pot_0", pos=None, carrier=None):
    return Item(
        id=id,
        otype=ObjectType.POTION,
        name="potion of healing",
        otyp=int(ObjType.POT_EXTRA_HEALING),
        oclass=int(ObjClass.POTION),
        pos=pos,
        carrier=carrier,
    )


def texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _world(**kw):
    return make_world(**kw)


# ------------------------------------------------------------
# food_detect (detect.c 478-594) -- the sweep's answers
# ------------------------------------------------------------


def test_food_detect_floor_food_detected_silently():
    """C 492-498 + 548-586: a food item on the floor away from the hero
    -- C's map-display arm prints the tingle-and-smell ladder and
    returns 0 (the map overlay is the named skip; the port's line is
    C's, the docrt repaint covers the display half)."""
    w = _world()
    f = food(pos=(3, 2))
    w.items[f.id] = f
    s = make_scroll()
    add_scroll(w, s)
    events, detected = food_detect(w, w.hero, s)
    assert texts(events) == ["Your nose tingles and you smell food."]
    assert detected == 0
    # the scroll survives: doread's useup consumes it, not the effect
    assert s.carrier == "player"


def test_food_detect_monster_carried_food():
    """C 499-510: food in a monster's pack counts (ct, not under the
    hero) -- the same detected arm."""
    m = make_monster(kind="goblin", pos=(8, 4))
    w = _world(monsters=[m])
    f = food(carrier=m.id)
    w.items[f.id] = f
    m.inventory.append(f)  # make_world only packs hero-side items
    s = make_scroll()
    add_scroll(w, s)
    events, detected = food_detect(w, w.hero, s)
    assert texts(events) == ["Your nose tingles and you smell food."]
    assert detected == 0


def test_food_detect_only_under_hero_smells_nearby():
    """C 540-547: the only food is under the hero's own square --
    "You smell food nearby." and C's 0 (the scroll stays)."""
    hero = make_hero()
    f = food(pos=hero.pos)
    w = _world(hero=hero)
    w.items[f.id] = f
    s = make_scroll()
    add_scroll(w, s)
    events, detected = food_detect(w, w.hero, s)
    assert texts(events) == ["You smell food nearby."]
    assert detected == 0
    assert s.carrier == "player"  # not used up


def test_food_detect_nothing_twitches_and_useup():
    """C 522-537: no food anywhere, no stale memory -- "Your nose
    twitches." through strange_feeling, which USES THE SCROLL UP
    (potion.c 1475); C returns 1."""
    w = _world()
    s = make_scroll()
    add_scroll(w, s)
    events, detected = food_detect(w, w.hero, s)
    assert texts(events) == ["Your nose twitches."]
    assert detected == 1
    assert s.id not in w.items
    assert s not in w.hero.inventory


def test_food_detect_confused_searches_potions():
    """C 484-486: the CONFUSED reader flips the class to POTION_CLASS
    and the word to "something" -- a food-only level answers the
    twitch line, and a potion elsewhere is smelled with the word
    "something"."""
    w = _world()
    f = food(pos=(3, 2))  # food does NOT count for the confused reader
    w.items[f.id] = f
    w.hero.confused = 5
    s = make_scroll()
    add_scroll(w, s)
    events, detected = food_detect(w, w.hero, s)
    assert texts(events) == ["Your nose twitches."]
    assert detected == 1
    assert s.id not in w.items

    # now a potion on the floor: detected, with C's "something" word
    w2 = _world()
    p = potion(pos=(3, 2))
    w2.items[p.id] = p
    w2.hero.confused = 5
    s2 = make_scroll(id="scr_1")
    add_scroll(w2, s2)
    events2, detected2 = food_detect(w2, w2.hero, s2)
    assert texts(events2) == ["Your nose tingles and you smell something."]
    assert detected2 == 0


def test_food_detect_cursed_scroll_still_searches_food():
    """C 484: a CURSED (unconfused) scroll ALSO flips to the potion
    class -- the difference from the gold scroll's trap_detect detour:
    there is no detour, the search simply aims at potions.  A food-only
    level therefore twitches."""
    w = _world()
    f = food(pos=(3, 2))
    w.items[f.id] = f
    s = make_scroll(cursed=True)
    add_scroll(w, s)
    events, detected = food_detect(w, w.hero, s)
    assert texts(events) == ["Your nose twitches."]
    assert detected == 1


def test_food_detect_stale_memory_lack_of_food():
    """C 488 + 512-521: a remembered food glyph on a food-less level is
    stale -- "You sense a lack of food nearby." (C's docrt is the named
    skip) and C's 1; a BLESSED scroll's first reading adds the tingle
    line and sets uedibility."""
    m = make_map(6, 6)
    w = _world(map=m)
    pos = (3, 2)
    tile = m.tile_at(pos)
    tile.seenv = 0xFF
    tile.glyph = cmap_to_glyph(Cmap.S_room)
    tile.glyph = objclass_to_glyph(int(ObjClass.FOOD))
    s = make_scroll(blessed=True)
    add_scroll(w, s)
    events, detected = food_detect(w, w.hero, s)
    assert texts(events) == [
        "You sense a lack of food nearby.",
        "Your nose starts to tingle.",
    ]
    assert detected == 1
    assert you(w.hero).uedibility == 1
    # the stale glyph is wiped (clear_stale_map's sweep)
    assert tile.glyph != objclass_to_glyph(int(ObjClass.FOOD))
    # the scroll survives this arm (C 512-521 prints WITHOUT
    # strange_feeling) -- doread's useup consumes it
    assert s.carrier == "player"


def test_food_detect_blessed_tingle_ladder():
    """C 517-520: the second blessed reading of a stale level does NOT
    repeat the tingle line (uedibility is already set)."""
    m = make_map(6, 6)
    w = _world(map=m)
    tile = m.tile_at((3, 2))
    tile.seenv = 0xFF
    tile.glyph = objclass_to_glyph(int(ObjClass.FOOD))
    you(w.hero).uedibility = 1
    s = make_scroll(blessed=True)
    add_scroll(w, s)
    events, detected = food_detect(w, w.hero, s)
    assert texts(events) == ["You sense a lack of food nearby."]
    assert detected == 1


def test_food_detect_blessed_detect_sense_continues():
    """C 578-582: the blessed detected arm -- "starts" the first time,
    "continues" once uedibility is set (and uedibility stays 1)."""
    w = _world()
    f = food(pos=(3, 2))
    w.items[f.id] = f
    s = make_scroll(blessed=True)
    add_scroll(w, s)
    events, detected = food_detect(w, w.hero, s)
    assert texts(events) == ["Your nose starts to tingle and you smell food."]
    assert detected == 0
    assert you(w.hero).uedibility == 1
    # second reading: "continues"
    events2, _ = food_detect(w, w.hero, s)
    assert texts(events2) == ["Your nose continues to tingle and you smell food."]


def test_food_detect_is_draw_free():
    """The sweep never touches the rng (C's food_detect spends no
    dice) -- an EMPTY SeqRng is the tripwire: any draw pops and fails."""
    w = _world()
    f = food(pos=(3, 2))
    w.items[f.id] = f
    s = make_scroll()
    add_scroll(w, s)
    assert food_detect(w, w.hero, s)[1] == 0  # no ValueError from SeqRng


# ------------------------------------------------------------
# the seffect dispatch (read.c 2046-2053) through read_scroll
# ------------------------------------------------------------


def test_read_food_scroll_success_keeps_scroll_for_the_caller():
    """C 2051: food_detect answers 0 (detected) -- seffects leaves the
    scroll alive and doread's useup consumes it."""
    w = _world()
    f = food(pos=(3, 2))
    w.items[f.id] = f
    s = make_scroll()
    add_scroll(w, s)
    events = read_scroll(w, "player", s.id, SeqRng())
    assert texts(events) == [
        "As you read the scroll, it disappears.",
        "Your nose tingles and you smell food.",
    ]
    assert s not in w.hero.inventory  # doread's useup ran


def test_read_food_scroll_failure_uses_it_up_once():
    """C 2051-2052: nothing found -- strange_feeling prints the line
    AND uses the scroll up inside the effect; C's ``*sobjp = 0`` means
    NO second useup (the FIRE / identify precedent).  NOTE:
    ``invent.delobj`` is idempotent, so the end-state pin cannot catch
    a dropped skip by itself (the Wave-120 gold precedent); the exact
    event list is the pin."""
    w = _world()
    s = make_scroll()
    add_scroll(w, s)
    events = read_scroll(w, "player", s.id, SeqRng())
    assert texts(events) == [
        "As you read the scroll, it disappears.",
        "Your nose twitches.",
    ]
    assert s.id not in w.items
    assert s not in w.hero.inventory


def test_read_food_scroll_cursed_reader_is_not_a_detour():
    """C 2051: the cursed food scroll runs food_detect itself (NOT a
    trap_detect detour like the gold scroll) -- on a food-less level
    the class is POTION_CLASS, the line is the twitch, and the scroll
    is used up by strange_feeling."""
    w = _world()
    f = food(pos=(3, 2))  # food does not count for the cursed reader
    w.items[f.id] = f
    s = make_scroll(cursed=True)
    add_scroll(w, s)
    events = read_scroll(w, "player", s.id, SeqRng())
    assert texts(events) == [
        "As you read the scroll, it disappears.",
        "Your nose twitches.",
    ]
    assert s.id not in w.items


def test_read_food_scroll_confused_reader_searches_potions():
    """C 2046-2053 + 484-486: the confused reader also stays in
    food_detect, searching the POTION class -- a potion elsewhere on
    the level is detected ("smell something"), the scroll survives the
    effect for doread's useup."""
    w = _world()
    p = potion(pos=(3, 2))
    w.items[p.id] = p
    w.hero.confused = 5
    s = make_scroll()
    add_scroll(w, s)
    events = read_scroll(w, "player", s.id, SeqRng())
    assert texts(events) == [
        "As you read the scroll, it disappears.",
        "Your nose tingles and you smell something.",
    ]
    assert s not in w.hero.inventory  # doread's useup
