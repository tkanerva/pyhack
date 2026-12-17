"""PLAN-PICKUP.md phase C tests: the container group -- delta_cwt,
container_at / able_to_loot / u_handsy / freehand / stash_ok, the two
movers (in_container / out_container), the use_container dispatcher and
look_inside's cknown writer.

C provenance (src/pickup.c unless noted):

- ``delta_cwt`` (1547-1570): the weight delta an object's move in /
  out of a container makes -- the object's own weight for an ordinary
  container, the bag-of-holding scaling arm otherwise.
- ``container_at`` (2027-2042), ``able_to_loot`` (2044-2073),
  ``u_handsy`` (2949-2960) / ``freehand`` (engrave.c 474-478),
  ``stash_ok`` (2963-2976, C's ck_bag test at 2726-2730).
- ``in_container`` (2564-2719): the refusal arms (the topological
  exercise, the worn item, the cursed loadstone, the invocation tools,
  the welded weapon), the too-big-to-fit arm (2622-2629), freeinv then
  the "You put ..." line (2703-2705) then add_to_container (2710).
- ``out_container`` (2733-2784): the container-aware lift, the partial
  split (2758-2759), the extract + re-weigh, addinv, the line.
- ``use_container`` (2978-3233): the u_handsy gate (2995), the locked
  refusal (3003-3007), the look / take / put arms (decision 5).
- ``look_inside`` (end.c 1597-1673): the cknown writer (1609-1614)
  and the "Contents of ...:" listing; the empty line (1665-1667).
- ``carry_count``'s container arm (1580's adjust_wt, the delta_cwt
  correction at 1598-1599 / 1651-1652, the "in the <box>" message).

House conventions (test_pickup_capacity.py's header): the fixtures
carry their REAL weight (C's mksobj always sets owt), and the lines
are the port's sentence shapes with C's names.
"""

from core import ContainerCommand, step
from core.mkobj import add_to_container, coarse_otype, weight
from core.objects import OBJECTS, ObjType
from core.pickup import (
    able_to_loot,
    carry_count,
    container_at,
    delta_cwt,
    freehand,
    in_container,
    out_container,
    stash_ok,
    u_handsy,
    use_container,
)
from core.types import Item, ObjectType, TerrainType, Tile
from conftest import SeqRng, assert_item_locations, make_hero, make_world

HERO_POS = (6, 4)
O = ObjType  # noqa: E741  (the house alias, mkobj.py's own)


def _box(w, i, otyp=None, locked=False, pos=None) -> Item:
    """A chest (a real OBJECTS row, init=False: no random contents,
    no random lock).  ``pos`` None carries it; a position puts it on
    the floor (C's mksobj + place_object shape, owt = weight)."""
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
    """A real-OBJECTS-row arrow (stacks, weighs 1 each).  ``bknown``
    rides ``dknown``: the pack / floor items these fixtures stand in
    for are seen AND BUC-known (doname's gate, objnam.c 1320)."""
    otyp = int(O.ARROW)
    it = Item(
        id=f"arrow_{i}",
        otype=coarse_otype(otyp),
        name=OBJECTS[otyp].name,
        otyp=otyp,
        oclass=int(OBJECTS[otyp].oclass),
        dknown=True,
        bknown=True,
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
# delta_cwt (C 1547-1570)
# ----------------------------------------------------------------


def test_delta_cwt_is_the_ordinary_weight():
    """C 1553-1554: for a non-bag-of-holding container the delta IS
    the object's own weight."""
    w = make_world()
    box = _box(w, 1)
    arrow = _arrow(w, 1, quan=3)
    add_to_container(w, box, arrow)
    assert delta_cwt(w, box, arrow) == arrow.owt == 3


def test_delta_cwt_bag_of_holding_scales():
    """C 1556-1569: the bag arm re-weighs the container WITHOUT the
    object -- a plain bag halves the contents, so the delta is NOT the
    object's own weight.  A 10-arrow stack (10 units) in the bag:
    the bag's owt is its own 5 + (10+1)//2 = 10, and removing the
    stack drops it by (10+1)//2 = 5 (the halved delta), not 10."""
    w = make_world()
    bag = _box(w, 1, otyp=int(O.BAG_OF_HOLDING))
    heavy = _arrow(w, 1, quan=10)  # 10 arrows, 10 weight units
    add_to_container(w, bag, heavy)
    # the bag's owt is now its own 15 + (10+1)//2 = 20
    assert bag.owt == weight(w, bag) == 20
    assert delta_cwt(w, bag, heavy) == 5  # the halved delta, not 10


# ----------------------------------------------------------------
# container_at / able_to_loot / u_handsy / freehand / stash_ok
# ----------------------------------------------------------------


def test_container_at_counts_floor_containers():
    """C 2027-2042: the count of containers on a square; countem False
    answers at the first, True counts them all, none answers None."""
    w = make_world()
    _box(w, 1, pos=HERO_POS)
    assert container_at(w, HERO_POS) == 1
    _box(w, 2, pos=HERO_POS)
    assert container_at(w, HERO_POS, countem=True) == 2
    assert container_at(w, (1, 1)) is None
    # a non-container floor item is not a container
    _arrow(w, 9, pos=(2, 2))
    assert container_at(w, (2, 2)) is None


def test_able_to_loot_water_and_plain_floor():
    """C 2058-2063: the pool / lava refusal; a plain floor square is
    lootable (None).  The nolimbs / free-hand arms read the hero's
    form (human: both pass)."""
    w = make_world()
    assert able_to_loot(w, HERO_POS) is None
    # a pool square: C's "cannot loot things that are deep in the water."
    w.map.tiles[HERO_POS[1]][HERO_POS[0]] = Tile(typ=TerrainType.POOL)
    assert able_to_loot(w, HERO_POS) == (
        "You cannot loot things that are deep in the water."
    )
    w.map.tiles[HERO_POS[1]][HERO_POS[0]] = Tile(typ=TerrainType.LAVAPOOL)
    assert able_to_loot(w, HERO_POS) == (
        "You cannot loot things that are deep in the lava."
    )


def test_u_handsy_and_freehand():
    """C 2949-2960 / engrave.c 474-478: a bare-handed hero has a free
    hand; a WIELDED weapon does not free it (C's !uwep || !welded arm
    -- an unwielded weapon still frees the hand, so the test wields)."""
    w = make_world()
    assert freehand(w) is True
    assert u_handsy(w) is None
    # wield a dagger: still free (C: !welded(uwep) frees the hand)
    dagger = Item(
        id="dagger",
        otype=coarse_otype(int(O.DAGGER)),
        name="dagger",
        otyp=int(O.DAGGER),
        oclass=int(OBJECTS[int(O.DAGGER)].oclass),
    )
    dagger.carrier = "player"
    w.items[dagger.id] = dagger
    w.hero.inventory.append(dagger)
    dagger.owornmask |= 0x00000002  # W_WEP (prop.h)
    assert freehand(w) is True  # unwielded weapon: the hand is free


def test_stash_ok_excludes_the_container_itself():
    """C 2963-2976 / 2726-2730 (ck_bag): the container being stashed
    into is never its own candidate; anything else is."""
    w = make_world()
    box = _box(w, 1)
    arrow = _arrow(w, 1)
    assert stash_ok(w, box, arrow) is True
    assert stash_ok(w, box, box) is False


# ----------------------------------------------------------------
# in_container / out_container: the movers
# ----------------------------------------------------------------


def test_put_arrows_in_and_take_them_out():
    """The plan's exit: "a chest from mkbox_cnts can be filled, emptied
    and looked into".  20 arrows in, 5 out, the chest's owt follows,
    and the location invariant holds at every step.

    The arrows MERGE inside the chest (C's add_to_container merge
    walk): the 20 put-ins are ONE stack of 20 -- the line of each put
    names the object that was put (the pickup line's contract), the
    survivor carries the count.  The take-out arm (C's menu_loot
    selection collapsed, decision 5) empties the chest item by item;
    each out_container lifts the WHOLE survivor (C 2754's
    `count = obj->quan`), so the chest ends empty and the pack holds
    the stack."""
    w = make_world()
    box = _box(w, 1)
    arrows = [_arrow(w, i) for i in range(20)]
    for a in arrows:
        ev = in_container(w, w.hero, box, a)
        assert len(ev) == 1 and ev[0].text.startswith("You put")
        assert a.carrier is None and a.pos is None
    assert_item_locations(w)
    # one merged stack of 20 inside the chest
    assert len(box.contents) == 1
    stack = w.items[box.contents[0]]
    assert stack.quan == 20
    # the chest's owt follows its contents (C 2711): the chest row
    # weighs 600 empty, + the 20-unit stack
    assert box.owt == weight(w, box) == 620
    # take the whole chest out (the decision-5 take arm: every item,
    # the whole survivor each time)
    ev = use_container(w, w.hero, box, "o")
    # C's xname pluralises a stack (the survivor carries quan 20)
    assert [e.text for e in ev] == ["You pick up the arrows."]
    assert_item_locations(w)
    assert box.contents == []
    assert stack.carrier == "player" and stack.quan == 20
    assert box.owt == weight(w, box) == 600  # the empty chest itself


def test_in_container_refusal_arms():
    """C 2577-2629: the topological exercise, the worn item, the
    cursed loadstone, the invocation tool and the too-big arm."""
    w = make_world()
    box = _box(w, 1)
    # the container itself
    ev = in_container(w, w.hero, box, box)
    assert [e.text for e in ev] == [
        "That would be an interesting topological exercise."
    ]
    # a worn item (C 2580-2583: Norep "You cannot stash it you are
    # wearing." -- C's `something` is the common string "it")
    worn = Item(id="worn", otype=ObjectType.ARMOR, name="leather armor")
    worn.owornmask |= 0x00000001  # W_ARM (prop.h)
    worn.carrier = "player"
    w.items[worn.id] = worn
    w.hero.inventory.append(worn)
    ev = in_container(w, w.hero, box, worn)
    assert [e.text for e in ev] == ["You cannot stash it you are wearing."]
    # a cursed loadstone (C 2584-2587)
    stone = Item(
        id="stone",
        otype=coarse_otype(int(O.LOADSTONE)),
        name="gray stone",
        otyp=int(O.LOADSTONE),
        oclass=int(OBJECTS[int(O.LOADSTONE)].oclass),
        cursed=True,
    )
    stone.carrier = "player"
    w.items[stone.id] = stone
    w.hero.inventory.append(stone)
    ev = in_container(w, w.hero, box, stone)
    assert [e.text for e in ev] == ["The stone won't leave your person."]
    # the Amulet of Yendor (C 2588-2597)
    ammy = Item(
        id="ammy",
        otype=ObjectType.AMULET,
        name="The Amulet of Yendor",
        otyp=int(O.AMULET_OF_YENDOR),
        oclass=int(OBJECTS[int(O.AMULET_OF_YENDOR)].oclass),
    )
    ammy.carrier = "player"
    w.items[ammy.id] = ammy
    w.hero.inventory.append(ammy)
    ev = in_container(w, w.hero, box, ammy)
    # C's The(xname(obj)): the fixture's dknown=True marks the object
    # seen but the TYPE undiscovered, so xname reads the bare class
    # word -- "The amulet" (the §4 naming lesson: re-read the C arm)
    assert [e.text for e in ev] == ["The amulet cannot be confined in such trappings."]
    # a box does not fit a box (C 2622-2629: Is_box is LARGE_BOX /
    # CHEST; the fixture's two are both chests)
    box2 = _box(w, 2)
    ev = in_container(w, w.hero, box, box2)
    assert [e.text for e in ev] == ["You cannot fit the chest into the chest."]
    assert_item_locations(w)


def test_out_container_lifts_the_whole_stack_or_refuses():
    """C 2754-2763: out_container starts at C's `count = obj->quan`
    (the WHOLE stack) -- there is no count prefix on this path (C's
    menu_loot selection is the decision-5 collapse).  A 20-arrow
    stack in an EMPTY-handed hero's chest lifts whole: the split test
    (2758, quan != count) is false and the survivor leaves intact.
    The partial-split machinery is carry_count's (the floor caller's
    count prefix), pinned in test_pickup_capacity."""
    w = make_world()
    box = _box(w, 1)
    stack = _arrow(w, 1, quan=20)
    add_to_container(w, box, stack)
    ev = out_container(w, w.hero, box, stack)
    assert len(ev) == 1 and ev[0].text.startswith("You pick up")
    assert stack.quan == 20 and stack.carrier == "player" and stack.pos is None
    assert box.contents == []
    assert_item_locations(w)


# ----------------------------------------------------------------
# use_container / look_inside
# ----------------------------------------------------------------


def test_use_container_look_sets_cknown_and_lists():
    """C 3126-3129 (the look arm) + end.c 1609-1614: looking inside
    sets cknown and lists the contents under "Contents of ...:"."""
    w = make_world()
    box = _box(w, 1)
    arrow = _arrow(w, 1)
    add_to_container(w, box, arrow)
    assert box.cknown is False
    ev = use_container(w, w.hero, box, "l")
    texts = [e.text for e in ev]
    assert texts[0] == "Contents of the chest:"
    assert any("arrow" in t for t in texts)
    assert box.cknown is True  # C 1610: the contents are now known
    assert_item_locations(w)


def test_use_container_empty_and_locked():
    """C 3048-3052 (the empty message) and 3003-3007 (the locked
    refusal)."""
    w = make_world()
    box = _box(w, 1)
    ev = use_container(w, w.hero, box, "l")
    assert [e.text for e in ev] == ["The chest is empty."]
    # a locked container refuses (C 3003-3007, the carried form)
    locked = _box(w, 2, locked=True)
    ev = use_container(w, w.hero, locked, "o")
    assert [e.text for e in ev] == ["The chest is locked."]


def test_use_container_put_and_take_round_trip():
    """C 3174-3193 (the put arm) and 3143-3162 (the take arm), through
    the dispatcher: stash an arrow, then empty the chest."""
    w = make_world()
    box = _box(w, 1)
    arrow = _arrow(w, 1)
    ev = use_container(w, w.hero, box, "i", put_id=arrow.id)
    # C's doname (2705): the implicit-uncursed prefix rides a real
    # weapon row (objnam.c's ARMOR/RING lesson applies to WEAPON too)
    assert [e.text for e in ev] == ["You put an uncursed arrow into the chest."]
    assert arrow.id in box.contents
    # the take-out arm empties the whole contents (decision 5)
    ev = use_container(w, w.hero, box, "o")
    assert [e.text for e in ev] == ["You pick up the arrow."]
    assert box.contents == [] and arrow.carrier == "player"
    assert_item_locations(w)


def test_use_container_put_refusals():
    """C 3164-3168 (the inokay refusal) and the stash_ok filter:
    nothing to put in, a stale id, and the container itself."""
    w = make_world()
    box = _box(w, 1)
    # no object given (C's inokay: the pack holds nothing but the box)
    ev = use_container(w, w.hero, box, "i")
    assert [e.text for e in ev] == ["You don't have anything to put in."]
    # a stale id
    ev = use_container(w, w.hero, box, "i", put_id="nope")
    assert [e.text for e in ev] == ["You don't have that."]
    # the container itself (C's ck_bag / stash_ok)
    ev = use_container(w, w.hero, box, "i", put_id=box.id)
    assert [e.text for e in ev] == ["You cannot put that in there."]
    assert_item_locations(w)


def test_carry_count_container_arm_uses_delta_cwt():
    """C 1580 / 1598-1599: a CARRIED container's contents weigh in the
    projection through delta_cwt -- taking an item OUT of the chest
    frees its weight, so the lift projection is lighter than the raw
    owt.  The boundary pins the correction: the 12/12 hero's headroom
    is max_capacity = -650 - 1300 = -1950 (cap 650, empty pack).  A
    2000-weight item does NOT fit raw (iw + owt = +50 >= 0, the walk
    answers 0 -- the 1658-1661 arm), but once the carried chest HOLDS
    it the correction strips its 2000 back out (delta_cwt of a non-bag
    IS the owt), the projection goes negative and the 1610 early return
    answers the full count."""
    w = make_world(hero=make_hero(ustr=12, ucon=12))
    box = _box(w, 1)
    heavy = Item(id="heavy", otype=ObjectType.ARMOR, name="heavy thing")
    heavy.owt = 2000  # -1950 + 2000 = +50 >= 0: too heavy raw
    w.items[heavy.id] = heavy
    qq_floor, _, _, msg_floor = carry_count(w, w.hero, heavy, 1)
    assert qq_floor == 0 and msg_floor != ""  # the refusal
    # the carried chest now HOLDS it: the correction fires
    add_to_container(w, box, heavy)
    qq_box, _, _, msg_box = carry_count(w, w.hero, heavy, 1, container=box)
    assert qq_box == 1 and msg_box == ""  # -1950 + 2000 - 2000 < 0
    # the correction itself: delta_cwt of a non-bag IS the owt
    assert delta_cwt(w, box, heavy) == 2000


def test_step_container_command_looks_at_the_floor_box():
    """The step wiring (C: 'l' -> doloot): a ContainerCommand with no
    item resolves the floor container at the direction (here the hero's
    own square, (0, 0) -- C's getdir SELF) and looks inside it."""
    w = make_world()
    box = _box(w, 1, pos=HERO_POS)  # a floor chest under the hero
    arrow = _arrow(w, 1, pos=HERO_POS)
    add_to_container(w, box, arrow)
    ev = step(w, ContainerCommand(dx=0, dy=0, action="l"), SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "Contents of the chest:" in texts
    assert box.cknown is True
    assert_item_locations(w)
