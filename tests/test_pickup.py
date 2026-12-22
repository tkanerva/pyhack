"""Tests for core.pickup -- the floor-pickup subset of C's pickup path
(PLAN-ARMOR.md Phase 2).

C provenance (NetHack 5.0, local clone at ../NetHack): the pickup
machinery is src/pickup.c plus its caller in src/hack.c --

- ``dopickup()`` (hack.c 3874-3892): ``pickup_checks()`` first, then
  ``pickup(-count)``.  A pickup that *tried* to take something answers
  ``ECMD_TIME`` (one turn); a ``pickup_checks`` refusal answers
  ``ECMD_OK`` and costs no turn.
- ``pickup_checks()`` (hack.c 3787-3872): swallow / pool / lava, then
  ``!OBJ_AT``'s decor chain, then ``can_reach_floor``.
- ``pickup()`` (pickup.c 672-910): the pile is traversed from
  ``svl.level.objects[u.ux][u.uy]`` -- the chain's HEAD -- so "take one
  thing off the floor" is the topmost object (742-747).
- ``pickup_object()`` (1806-1892): ``observe_object`` unless Blind, the
  attached-chain / engulfed / artifact / corpse / scare-scroll
  refusals, ``lift_object``'s encumbrance check, ``splitobj`` for a
  count, then ``pick_obj``.
- ``pick_obj()`` (1900-1946): ``obj_extract_self`` + ``newsym``, the
  shop billing (``costly_spot`` -> ``addtobill`` -> ``addinv`` ->
  ``remote_burglary``), and the ``addinv`` itself.
- ``pickup_prinv`` / ``prinv`` (1951-1976 / invent.c 2915-2931) print
  what ended up in the pack.

The port implements ONE command: take the topmost object off the hero's
own square into the pack.  Deliberately out of the subset, so no test
here asks about them: the menu and the "several objects here." prompt,
the count prefix, ``lift_object`` / ``carry_count``'s refusals, the
pool / lava / swallow / ``can_reach_floor`` gates, the
cockatrice-corpse and artifact-touch arms, ``observe_object`` (C: a
picked-up object becomes ``dknown`` unless Blind), and ``pick_obj``'s
shop billing.

Two house conventions the assertions follow:

- ``pickup()`` is handed an empty ``SeqRng()``: C's floor pickup of an
  ordinary object on an ordinary square draws no random numbers (there
  is no artifact to touch, no corpse to check and no shop to bill).
- the port's line is ``You pick up the X.``, while C prints the
  *inventory* form -- ``prinv`` -> ``xprname`` gives ``"a - a dagger"``
  (letter + description) and appends ``" (N in total)."`` when the
  count lifted was smaller than the stack it merged into.  The tests
  pin the port's rendering; the state changes they assert are C's.
  The NAME half is C's since PLAN-INVENT.md phase C item 4: the line
  goes through ``objnam.xname``, so a real-otyp (discovered) item
  renders its C name and a hand-built (otyp 0) demo item keeps its
  stored name -- the dagger pins are unchanged because the table row
  IS "dagger" (objects.h 200-202, ``kn`` 1: the name needs no
  discovery), while an UNDISCOVERED real-otyp object would read its
  bare class word (C's dknown arm, objnam.c 580-1029).
"""

from core import PickupCommand, step
from core.events import MessageEvent
from core.mkobj import coarse_otype, weight
from core.objects import OBJECTS, ObjType
from core.pickup import (
    count_justpicked,
    find_justpicked,
    pickup,
    reset_justpicked,
)
from core.types import Item, ObjectType
from conftest import SeqRng, assert_item_locations, make_world

HERO_POS = (6, 4)


def _floor(w, i, pos=HERO_POS, name=None) -> Item:
    """An object lying on the floor at `pos`, hand-built over NO table
    row: ``otyp`` stays 0, which is C's ``STRANGE_OBJECT`` (objects.h
    78-80) -- and that row's ``mrg`` bit is 0 (``BITS(1, 0, ...)``, the
    second argument is ``mrg``), so two of these never stack
    (``mergable`` refuses on ``!objects[obj->otyp].oc_merge``).  The
    coarse ``otype`` tag is the port's class label; nothing on the
    pickup path reads it."""
    it = Item(
        id=f"floor_{i}",
        otype=ObjectType.ARMOR,
        name=name if name is not None else f"item {i}",
        pos=pos,
    )
    w.items[it.id] = it
    return it


def _dagger(w, i, pos=HERO_POS) -> Item:
    """A dagger -- a real OBJECTS row, so it stacks (the otyp-0 items
    `_floor` builds never do).  C: ``WEAPON("dagger", NoDes, 1, 1, 0,
    30, 10, ...)`` (objects.h 200-202), i.e. ``kn`` 1, ``mrg`` 1 ("blades;
    all stack", 199) and 10 weight units, so two daggers are one stack of
    two."""
    otyp = int(ObjType.DAGGER)
    it = Item(
        id=f"dagger_{i}",
        otype=coarse_otype(otyp),
        name=OBJECTS[otyp].name,
        otyp=otyp,
        oclass=int(OBJECTS[otyp].oclass),
        dknown=True,  # seen up close (C: observe_object); the phase C
        # routing (PLAN-INVENT.md item 4) renders the real name only
        # for a discovered object -- the dagger's row is kn 1 anyway,
        # but the pin should not lean on that
        pos=pos,
    )
    w.items[it.id] = it
    return it


def test_pickup_takes_topmost_item():
    """Only the HEAD of the pile moves.

    C's ``place_object()`` pushes a non-boulder onto the top of
    ``svl.level.objects[x][y]`` (mkobj.c 2360-2364) and ``pickup()``
    walks that chain from its head (pickup.c 742-747), so the most
    recently placed object is the one a "take one thing" command takes;
    the older one stays on the floor.  (The one exception is a boulder:
    a non-boulder lands *under* the run of boulders, mkobj.c 2351-2359,
    so what fills the floor is what is on top.  Neither item here is
    one.)
    """
    w = make_world()
    first = _floor(w, 1)
    second = _floor(w, 2)
    ev = pickup(w, "player", SeqRng())
    # the most recently placed object is C's chain head
    assert second.pos is None and second.carrier == "player"
    assert second in w.hero.inventory
    assert first.pos == HERO_POS  # the other one is still on the floor
    assert [e.text for e in ev] == ["You pick up the item 2."]
    assert_item_locations(w)


def test_pickup_empty_tile():
    """``!OBJ_AT(u.ux, u.uy)`` (rm.h 500) sends C's ``pickup_checks()``
    into its decor chain, whose final ``else`` is
    ``There("is nothing here to pick up.")`` (hack.c 3845) -- and it
    returns 0, i.e. ``dopickup`` answers ECMD_OK, so the refusal costs
    no turn.  Every other arm of that chain belongs to a piece of
    furniture (throne 3830, sink 3832, grave 3834, fountain 3836, open
    door 3838, altar 3840, stairs 3842); an all-ROOM map can only reach
    the plain line, which is what this world is.  (The port words that
    line its own way -- see the module docstring; the rule this test
    pins is *which* arm of the chain fires, i.e. the plain floor one.)
    """
    w = make_world()
    ev = pickup(w, "player", SeqRng())
    assert [e.text for e in ev] == ["You see nothing here to pick up."]


def test_pickup_ignores_items_on_other_tiles():
    """The pile is per square: ``OBJ_AT`` and the chain ``pickup()``
    walks are both ``svl.level.objects[u.ux][u.uy]``, so an object one
    step away is not on the hero's chain at all -- the empty-tile line
    fires and the other square keeps its item."""
    w = make_world()
    far = _floor(w, 1, pos=(8, 4))
    ev = pickup(w, "player", SeqRng())
    assert [e.text for e in ev] == ["You see nothing here to pick up."]
    assert far.pos == (8, 4) and far.carrier is None


def test_pickup_merges_a_duplicate_into_the_pack():
    """The merge half of addinv, reached through the floor.

    C's ``addinv_core0`` walks the pack with ``merged(&otmp, &obj)``
    where ``otmp`` is the CARRIED stack and ``obj`` the newcomer
    (invent.c 1101-1114): the newcomer's quantity is summed into the
    carried stack, the carried stack is re-weighed (``otmp->owt =
    weight(otmp)``, 842) and the newcomer is ``obfree()``d (944).  So
    the *carried* dagger is the survivor -- one stack, one letter.  A
    merge jumps to ``added:`` and never calls ``assigninvlet``, so the
    letter and ``gl.lastinvnr`` (731) are untouched.

    The line names that survivor, not the object that lay on the floor:
    ``pick_obj()`` returns ``addinv()``'s answer and
    ``pickup_prinv(obj, count, "lifting")`` prints *that* (pickup.c
    1883-1887), with C appending " (N in total)." when the count lifted
    is smaller than the stack it merged into (invent.c 2918-2927).
    """
    w = make_world()
    first = _dagger(w, 1)
    pickup(w, "player", SeqRng())
    assert first.carrier == "player" and first.invlet == "a"
    letter, lastinvnr = first.invlet, w.lastinvnr
    second = _dagger(w, 2)
    ev = pickup(w, "player", SeqRng())
    assert [e.text for e in ev] == ["You pick up the dagger."]
    assert w.hero.inventory == [first]
    assert first.quan == 2
    assert first.owt == weight(w, first) == 20  # merged() re-weighs
    assert second.id not in w.items  # obfree'd, exactly like C
    assert first.invlet == letter and w.lastinvnr == lastinvnr
    assert_item_locations(w)


def test_pickup_through_step():
    """The command wiring: C's ``dopickup`` (hack.c 3874-3892) ->
    ``pickup_checks`` -> ``pickup(-count)``, and ``ECMD_TIME`` for a
    pickup that took something.  The pack is empty, so ``assigninvlet``
    (invent.c 693-732) hands out the first slot, 'a' -- C reaches the
    same letter from ``gl.lastinvnr == 51`` (u_init.c 1375) by wrapping
    past ``invlet_basic`` (52) to -1 and then to 0 (721-731), which is
    why the port's ``lastinvnr = -1`` start lands in the same slot."""
    w = make_world()
    it = _floor(w, 1, name="elven leather helm")
    ev = step(w, PickupCommand(), SeqRng())
    assert it.pos is None and it.carrier == "player"
    assert it in w.hero.inventory
    assert it.invlet == "a"  # addinv letters the hero's pack
    assert_item_locations(w)
    assert any(
        isinstance(e, MessageEvent) and e.text == "You pick up the elven leather helm."
        for e in ev
    )


def test_pickup_sets_pickup_prev_and_clears_the_previous_pickup():
    """C pickup.c 781 / 814 / 883: ``reset_justpicked(gi.invent)`` just
    before the pickup -- the pack's OLD 'P' marks go away -- and addinv
    marks the newly picked item (invent.c 1142)."""
    w = make_world()
    first = _floor(w, 1)
    pickup(w, "player", SeqRng())
    assert first.pickup_prev is True
    second = _floor(w, 2)
    pickup(w, "player", SeqRng())
    assert first.pickup_prev is False  # the second pickup reset the pack
    assert second.pickup_prev is True
    assert count_justpicked(w.hero) == 1
    assert find_justpicked(w.hero) is second
    assert_item_locations(w)


def test_reset_justpicked_clears_the_whole_pack():
    """C: reset_justpicked / count_justpicked / find_justpicked
    (pickup.c 614-657) -- the pack trio the 'P' menu filter rides."""
    w = make_world()
    first = _floor(w, 1)
    pickup(w, "player", SeqRng())
    assert count_justpicked(w.hero) == 1
    assert find_justpicked(w.hero) is first
    reset_justpicked(w.hero)
    assert first.pickup_prev is False
    assert count_justpicked(w.hero) == 0
    assert find_justpicked(w.hero) is None
