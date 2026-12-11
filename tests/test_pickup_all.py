"""PLAN-PICKUP.md phase A tests: pickup(what), the ',' whole-pile walk,
the observe_object discovery and the ',' key binding.

C provenance: see ``tests/test_pickup.py``'s header (the pre-existing
subset's spans).  This file adds the phase-A half:

- ``pickup(what)`` (src/pickup.c 671-910): ``what == 0`` ('g') is the
  topmost-only path this file's predecessor already pinned; ``what == 1``
  is the per-object loop (841-889) with the port's snapshot walk
  (§6's merge trap).
- ``observe_object`` (1821-1822, unless Blind) -- the discovery half of
  ``pickup_object``, as a ``DiscoveryEvent`` intent through
  ``core.rules.apply_discovery`` (PLAN-PICKUP §3.9).
- the key bindings: C's own pickup key IS the comma (cmd.c 1805-1806,
  ``{',', "pickup", ...}``); pyhack keeps 'g' for the topmost and binds
  ',' to the whole pile (PLAN-PICKUP §3.1).
"""

from core import PickupCommand, step
from core.mkobj import coarse_otype, weight
from core.objects import OBJECTS, ObjType
from core.pickup import pickup
from core.types import Item, ObjectType
from conftest import SeqRng, assert_item_locations, make_hero, make_world

HERO_POS = (6, 4)


def _floor(w, i, pos=HERO_POS, name=None) -> Item:
    """An object lying on the floor at `pos` (otyp 0 -- the same
    hand-built shape as test_pickup.py's helper; inlined because no
    test module imports a sibling's private helper -- mypy maps each
    file under one module name and a cross-import collides)."""
    it = Item(
        id=f"floor_{i}",
        otype=ObjectType.ARMOR,
        name=name if name is not None else f"item {i}",
        pos=pos,
    )
    w.items[it.id] = it
    return it


def _dagger(w, i, pos=HERO_POS) -> Item:
    """A dagger -- a real OBJECTS row, so it stacks (test_pickup.py's
    helper, inlined for the same reason)."""
    otyp = int(ObjType.DAGGER)
    it = Item(
        id=f"dagger_{i}",
        otype=coarse_otype(otyp),
        name=OBJECTS[otyp].name,
        otyp=otyp,
        oclass=int(OBJECTS[otyp].oclass),
        dknown=True,
        pos=pos,
    )
    w.items[it.id] = it
    return it


def test_g_takes_only_the_topmost_two_presses():
    """'g' twice on a two-item square: the topmost first, then the next.

    C's chain walk (pickup.c 742-747) starts at the head; the port's
    ``items_at`` insertion order makes ``here[-1]`` the head.  The
    otyp-0 floor items never stack, so the second press takes the
    other one."""
    w = make_world()
    first = _floor(w, 1)
    second = _floor(w, 2)
    ev = pickup(w, "player", SeqRng())
    assert [e.text for e in ev] == ["You pick up the item 2."]
    assert second.carrier == "player" and second.pos is None
    assert first.pos is not None  # the older one is still on the floor
    ev = pickup(w, "player", SeqRng())
    assert [e.text for e in ev] == ["You pick up the item 1."]
    assert first.carrier == "player"
    assert_item_locations(w)


def test_comma_takes_the_whole_pile_in_one_turn():
    """',' (pickup(1)): every object on the square, one line each, in
    ``items_at`` order (C's per-object loop 841-889; the port's plan
    §3.1 -- the snapshot walk re-checks ``pos`` per item)."""
    w = make_world()
    first = _floor(w, 1)
    second = _floor(w, 2)
    ev = pickup(w, "player", SeqRng(), 1)
    assert [e.text for e in ev] == [
        "You pick up the item 1.",
        "You pick up the item 2.",
    ]
    assert first.carrier == "player" and second.carrier == "player"
    assert w.hero.inventory == [first, second]  # items_at order kept
    assert_item_locations(w)


def test_comma_merges_the_duplicates_mid_walk():
    """The §6 trap, live: a ',' over TWO daggers with one already
    carried takes both in one turn and both merge into the pack's
    stack -- one stack of three, not three lettered items.

    The snapshot walk must not trip over the merge: the floor daggers
    are ``delobj``'d inside ``addinv`` and the loop's
    ``item.pos != mon.pos`` re-check is what keeps the walk honest
    when an object's merge deletes one read from the pile."""
    w = make_world()
    a = _dagger(w, 1)
    pickup(w, "player", SeqRng())  # the first dagger goes in (quan 1)
    _dagger(w, 2)
    _dagger(w, 3)
    ev = pickup(w, "player", SeqRng(), 1)
    assert [e.text for e in ev] == [
        "You pick up the dagger.",
        "You pick up the dagger.",
    ]
    assert w.hero.inventory == [a]  # one stack, one letter
    assert a.quan == 3 and a.owt == weight(w, a) == 30
    assert_item_locations(w)


def test_pickup_marks_the_object_seen():
    """C: pickup_object's observe_object (1821-1822) -- a picked-up
    object becomes dknown AND the type's encountered half is set in the
    per-game object table (PLAN-PICKUP §3.9: through
    rules.apply_discovery, never by assignment)."""
    otyp = int(ObjType.SCR_TELEPORTATION)
    row = OBJECTS[otyp]
    w = make_world()
    it = _dagger(w, 1)  # reuse the fixture builder's shape, real otyp
    it.otyp = otyp
    it.oclass = int(row.oclass)
    it.name = row.name
    it.dknown = False
    assert not it.dknown and otyp not in w.obj_tables.encountered
    ev = pickup(w, "player", SeqRng())
    assert it.carrier == "player"
    assert it.dknown  # the item half of observe_object
    assert otyp in w.obj_tables.encountered  # the table half
    # C's order: observe (1822) BEFORE prinv (1887) -- the line names
    # the DISCOVERED form.  observe_object marks the type ENCOUNTERED,
    # not name-known (C: makeknown is the identification half), so the
    # rendering is the per-game LABEL of the scroll (the o_init
    # description shuffle's "HACKEM MUCHE"), not the type name -- the
    # label rides the line only because the item is now seen.
    label = w.obj_tables.descr_of(otyp)
    assert [e.text for e in ev] == [f"You pick up the scroll labeled {label}."]
    assert_item_locations(w)


def test_blind_hero_picks_up_without_seeing():
    """C's ``if (!Blind) observe_object(obj)`` (1821) -- a blind hero's
    pickup still picks up, but nothing is observed."""
    otyp = int(ObjType.SCR_TELEPORTATION)
    w = make_world(hero=make_hero(blind=5))
    it = _dagger(w, 1)
    it.otyp = otyp
    it.dknown = False  # the _dagger fixture pre-sets it; C starts blind
    pickup(w, "player", SeqRng())
    assert it.carrier == "player"  # the pickup itself is not gated
    assert not it.dknown  # but nothing is observed
    assert otyp not in w.obj_tables.encountered
    assert_item_locations(w)


def test_step_pickup_all_takes_the_pile_in_one_turn():
    """The command wiring: ``PickupCommand(all=True)`` runs the whole-
    pile walk through ``step`` (one turn, both lines)."""
    w = make_world()
    first = _floor(w, 1)
    second = _floor(w, 2)
    ev = step(w, PickupCommand(all=True), SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You pick up the item 1." in texts
    assert "You pick up the item 2." in texts
    assert first.carrier == "player" and second.carrier == "player"
    assert_item_locations(w)


def test_comma_key_maps_to_the_all_command():
    """The web port's key table: 'g' is the topmost pickup, ',' the
    whole pile (C's own binding is the comma, cmd.c 1805)."""
    from ui.web.server import command_for_key

    assert command_for_key("g") == PickupCommand()
    assert command_for_key(",") == PickupCommand(all=True)
