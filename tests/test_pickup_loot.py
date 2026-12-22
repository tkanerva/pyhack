"""PLAN-PICKUP.md phase D tests: the ``#loot`` group -- doloot /
doloot_core (C pickup.c 2169-2178 / 2181-2353) and do_loot_cont
(2091-2166), plus the step rewiring (the floor direction now rides the
C walk, phase C's inline resolution replaced).

C provenance (src/pickup.c unless noted):

- ``doloot_core``: the check_capacity refusal (2198-2201, hack.c
  4399-4409), the nohands gate (2202-2205), the able_to_loot reach
  gate (2224-2225), the single-container do_loot_cont arm (2281-
  2291), the "You have to be at a container to loot it." (2339) and
  "You don't find anything here to loot." (2342-2345) refusals.
- ``do_loot_cont``: the locked refusal's two lknown shapes (2101-
  2113), the bag-of-tricks bite (2154-2164 -- the two lines, the
  rnd(10) hit, the makeknown discovery).
- The phase-3 exit: ``l`` + direction on a floor chest opens the same
  flow as ``l<letter>`` on a carried one -- the step wiring test.

House conventions (test_pickup_containers.py's header): the fixtures
carry their REAL weight; an empty-SeqRng world pins the draw-free
paths (an ordinary container looting draws NOTHING).
"""

from core import ContainerCommand, step
from core.mkobj import add_to_container, coarse_otype, weight
from core.objects import OBJECTS, ObjType
from core.pickup import do_loot_cont, doloot, doloot_core
from core.types import Item, TerrainType, Tile
from conftest import SeqRng, assert_item_locations, make_hero, make_world

HERO_POS = (6, 4)
O = ObjType  # noqa: E741  (the house alias, mkobj.py's own)


def _box(w, i, otyp=None, locked=False, pos=None) -> Item:
    """A chest (a real OBJECTS row, init=False: no random contents,
    no random lock).  ``pos`` None carries it; a position puts it on
    the floor.  The default world's ``obj_tables`` is None, so a real-
    otyp item's ``xname`` reads the BARE class word ("chest", no
    article) -- the same shape test_pickup_containers' fixtures pin;
    ``dknown=True`` is passed through for the callers that want it."""
    otyp = int(O.CHEST) if otyp is None else otyp
    row = OBJECTS[otyp]
    it = Item(
        id=f"box_{i}",
        otype=coarse_otype(otyp),
        name=row.name if row.name is not None else f"box {i}",
        otyp=otyp,
        oclass=int(row.oclass),
        dknown=True,
    )
    it.olocked = locked
    it.owt = weight(w, it)
    if pos is None:
        it.carrier = "player"
        w.hero.inventory.append(it)
    else:
        it.pos = pos
    w.items[it.id] = it
    return it


def _arrow(w, i, quan=1, pos=None) -> Item:
    """A real-OBJECTS-row arrow (stacks, weighs 1 each)."""
    otyp = int(O.ARROW)
    it = Item(
        id=f"arrow_{i}",
        otype=coarse_otype(otyp),
        name=OBJECTS[otyp].name,
        otyp=otyp,
        oclass=int(OBJECTS[otyp].oclass),
        dknown=True,
        quan=quan,
    )
    it.owt = weight(w, it)
    if pos is None:
        it.carrier = "player"
        w.hero.inventory.append(it)
    else:
        it.pos = pos
    w.items[it.id] = it
    return it


# ----------------------------------------------------------------
# doloot_core: the own-square and the direction
# ----------------------------------------------------------------


def test_loot_underfoot_opens_the_box():
    """(0, 0) is C's getdir SELF (2308-2310): the hero's own square,
    looted WITHOUT the reach gate -- an empty floor chest under the
    hero answers C's empty line (C's Ysimple_name2 form, the port's
    ``_simple_name``), draw-free (the empty-SeqRng tripwire)."""
    w = make_world()
    _box(w, 1, pos=HERO_POS)
    ev = doloot(w, 0, 0, "o", rng=SeqRng())
    assert [e.text for e in ev] == ["chest is empty."]
    assert_item_locations(w)


def test_loot_two_squares_away_is_refused():
    """The phase-3 exit, first half: a chest TWO squares away is out
    of reach -- C's doloot asks ONE direction (2305-2307) and the port
    walks the same single square, so the direction's square holds no
    container and C's 2339 refusal answers."""
    w = make_world()
    _box(w, 1, pos=(HERO_POS[0] + 2, HERO_POS[1]))
    ev = doloot(w, 1, 0, "l", rng=SeqRng())
    assert [e.text for e in ev] == ["You have to be at a container to loot it."]


def test_loot_adjacent_square_loots_the_box():
    """The exit's positive half: the chest one step away is reachable
    -- the direction's square resolves through do_loot_cont, and the
    look action lists the contents (the same flow ``l<letter>`` on a
    carried chest opens, phase C's round trip)."""
    w = make_world()
    box = _box(w, 1, pos=(HERO_POS[0] + 1, HERO_POS[1]))
    arrow = _arrow(w, 1, pos=HERO_POS)
    add_to_container(w, box, arrow)
    ev = doloot(w, 1, 0, "l", rng=SeqRng())
    texts = [e.text for e in ev]
    assert texts[0] == "Contents of the chest:"
    assert any("arrow" in t for t in texts)
    assert box.cknown is True
    assert_item_locations(w)


def test_loot_empty_direction_square_says_so():
    """C 2339: a direction square holds no container -- "You have to be
    at a container to loot it." (pre-3.3.1 containers cannot be looted
    from one square away; the monster-in-the-way arm before it is a
    named skip, §5.4).  C's "don't find anything there" arm (2342-45)
    only answers after a successful loot_mon, which the port does not
    have."""
    w = make_world()
    ev = doloot(w, 1, 0, "l", rng=SeqRng())
    assert [e.text for e in ev] == ["You have to be at a container to loot it."]


def test_loot_underfoot_empty_square_says_here():
    """C 2348-2351: the SELF answer on a square with no container --
    the "here" shape (C's ``underfoot`` ladder)."""
    w = make_world()
    ev = doloot(w, 0, 0, "l", rng=SeqRng())
    assert [e.text for e in ev] == ["You don't find anything here to loot."]


def test_loot_pool_square_is_refused():
    """C 2224-2225: the able_to_loot reach gate -- the direction's
    square holds a chest but the square itself is a pool, so C's gate
    refuses before the box is ever looked at ("deep in the water")."""
    w = make_world()
    pos = (HERO_POS[0] + 1, HERO_POS[1])
    w.map.tiles[pos[1]][pos[0]] = Tile(typ=TerrainType.POOL)
    _box(w, 1, pos=pos)
    ev = doloot(w, 1, 0, "l", rng=SeqRng())
    assert [e.text for e in ev] == [
        "You cannot loot things that are deep in the water."
    ]


def test_loot_overloaded_refuses():
    """C 2198-2201: check_capacity((char *) 0) -- an EXT_ENCUMBER hero
    cannot loot at all ("You can't do that while carrying so much
    stuff.", C's You_cant form).  The 12/12 hero's cap is 650; a
    2600-weight stone is way past double (max_capacity > 0, level 4)."""
    from core.invent import max_capacity, weight_cap

    w = make_world(hero=make_hero(ustr=12, ucon=12))
    cap = weight_cap(w.hero)
    stone = Item(id="heavy", otype=0, name="granite slab")
    stone.owt = 4 * cap  # >= EXT_ENCUMBER (calc_capacity(4*cap))
    stone.carrier = "player"
    w.items[stone.id] = stone
    w.hero.inventory.append(stone)
    assert max_capacity(w.hero) >= 0  # the level-4 floor, C's 4390-4396
    _box(w, 1, pos=HERO_POS)
    ev = doloot(w, 0, 0, "l", rng=SeqRng())
    assert [e.text for e in ev] == ["You can't do that while carrying so much stuff."]


# ----------------------------------------------------------------
# do_loot_cont: the locked ladder and the bag of tricks
# ----------------------------------------------------------------


def test_loot_locked_box_unknown_shape():
    """C 2110-2113: a locked box the hero does not KNOW is locked reads
    "Hmmm, it turns out to be locked." (C's ``the(xname)`` article; the
    default world's obj_tables is None keeps xname at the bare class
    word)."""
    w = make_world()
    _box(w, 1, locked=True, pos=HERO_POS)
    ev = doloot(w, 0, 0, "l", rng=SeqRng())
    assert [e.text for e in ev] == ["Hmmm, the chest turns out to be locked."]


def test_loot_locked_box_known_shape():
    """C 2110-2111: the same box once its lock is known reads "The
    chest is locked." (C's ``Tobjnam(obj, "are")`` -- the known arm's
    The() article)."""
    w = make_world()
    box = _box(w, 1, locked=True, pos=HERO_POS)
    box.cknown = True  # C's lknown stand-in (no identification system)
    ev = doloot(w, 0, 0, "l", rng=SeqRng())
    assert [e.text for e in ev] == ["The chest is locked."]


def test_loot_bag_of_tricks_bites():
    """C 2154-2164: opening a bag of tricks bites -- the two lines
    (C's the(xname): the default world's obj_tables is None, so the
    name reads the bare class word "bag"), the rnd(10) physical hit
    (the SeqRng preset IS the damage) and the makeknown discovery."""
    w = make_world()
    _box(w, 1, otyp=int(O.BAG_OF_TRICKS), pos=HERO_POS)
    # SeqRng(9): the bite's randint(1, 10) returns the preset VERBATIM
    # (9, not 10) -- the house rule: presets are returned as-is, so pin
    # the value the code actually reads
    ev = doloot(w, 0, 0, "l", rng=SeqRng(9))
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert texts[0] == "You carefully open the bag..."
    assert texts[1] == "It develops a huge set of teeth and bites you!"
    # C's losehp subtracts no AC (C 2160), and neither does apply_damage
    assert w.hero.hp == 25 - 9
    assert_item_locations(w)


def test_do_loot_cont_draw_free_for_ordinary_boxes():
    """The tripwire: an ordinary container's looting spends NO die --
    the empty-SeqRng world would raise on any draw (C's rnd(10) is
    the bag-of-tricks arm's alone)."""
    w = make_world()
    box = _box(w, 1, pos=HERO_POS)
    arrow = _arrow(w, 1)
    add_to_container(w, box, arrow)
    ev = do_loot_cont(w, box, 1, 1, "o", rng=SeqRng())
    assert [e.text for e in ev] == ["You pick up the arrow."]
    assert box.contents == [] and arrow.carrier == "player"
    assert_item_locations(w)


# ----------------------------------------------------------------
# the step wiring (C: 'l' -> doloot)
# ----------------------------------------------------------------


def test_step_floor_direction_rides_doloot():
    """The phase-C step arm now routes the FLOOR direction through
    doloot_core (phase D): an empty direction square answers C's
    "You don't find anything here to loot." -- the port's phase-C line
    ("You see no container here.") is gone, C's line wins (the
    fidelity rule)."""
    w = make_world()
    ev = step(w, ContainerCommand(dx=0, dy=0, action="l"), SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You don't find anything here to loot." in texts


def test_step_carried_letter_still_direct():
    """The carried ``l<letter>`` spelling stays the use_container
    direct (no direction walk): the carried chest under no square is
    still looted, and the round trip is phase C's."""
    w = make_world()
    box = _box(w, 1)  # carried
    arrow = _arrow(w, 1)
    add_to_container(w, box, arrow)
    ev = step(w, ContainerCommand(item_id=box.id, action="l"), SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "Contents of the chest:" in texts
    assert_item_locations(w)


def test_doloot_core_is_doloot():
    """The entry wrapper: doloot arms World.loot_reset_justpicked around
    doloot_core (C pickup.c 2174 / 2176) and the core itself is the
    same walk, draw-free."""
    w = make_world()
    _box(w, 1, pos=HERO_POS)
    a = doloot(w, 0, 0, "o", rng=SeqRng())
    _box(w, 2, pos=HERO_POS)
    b = doloot_core(w, 0, 0, "o", rng=SeqRng())
    assert [e.text for e in a] == [e.text for e in b] == ["chest is empty."]


def test_doloot_arms_the_loot_reset_flag():
    """C pickup.c 2174 / 2176 -- doloot sets gl.loot_reset_justpicked
    around its core, and addinv consumes it (invent.c 1077-1080): the
    first item added during the loot clears the pack's OLD just-picked
    flags before marking its own item (1142)."""
    w = make_world()
    prior = _box(w, 0)  # carried; an earlier pickup left it flagged
    prior.pickup_prev = True
    chest = _box(w, 1, pos=HERO_POS)
    arrow = _arrow(w, 2, pos=HERO_POS)
    add_to_container(w, chest, arrow)
    doloot(w, 0, 0, "o", rng=SeqRng())
    assert arrow.carrier == "player"
    assert prior.pickup_prev is False  # the loot reset cleared the pack
    assert arrow.pickup_prev is True  # then addinv marked the looted item
    assert w.loot_reset_justpicked is False  # the wrapper cleared it back
    assert_item_locations(w)
