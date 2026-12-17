"""PLAN-PICKUP.md phase B tests: the capacity group -- carry_count's
four message shapes, lift_object's overrides and the 52-letter limit,
the partial-stack split, and encumber_msg's crossing pair.

C provenance (src/pickup.c):

- ``carry_count`` (1573-1705): the weight projection (``max_capacity``
  headroom, the temporary quan/owt rewrite, the GOLD_WT gold
  correction, the ``wt < 0`` early return), the GOLD_CAPACITY closed
  form (62) and the partial walk (1648-1657), and the four message
  shapes (1680-1704).
- ``lift_object`` (1708-1799): the loadstone / rock-thrower-boulder
  override (1725-1738), the knapsack limit (1744-1757) and the
  encumbrance warning (1758-1793, the ynq always answered 'y').
- ``encumber_msg`` (1981-2024): the "movements are (now) burdened"
  pair against ``go.oldcap`` (the port's ``World.hero_encumbrance``),
  called once per hero turn (allmain.c 404 -- ``core.step``'s hook).
- the partial split (1880-1881): ``obj->quan != count`` -> splitobj,
  the LOADSTONE exempt.

House conventions (test_pickup.py's header): the floor fixtures carry
their REAL weight (C's mksobj / mkgold always set owt -- a hand-built
otyp-0 item with owt 0 weighs nothing and the capacity check cannot
see it), and the pickup line is the port's sentence shape.
"""

from core import PickupCommand, step
from core.invent import (
    HVY_ENCUMBER,
    MAX_CARR_CAP,
    MOD_ENCUMBER,
    SLT_ENCUMBER,
    near_capacity,
    weight_cap,
)
from core.mkobj import coarse_otype, weight
from core.objects import OBJECTS, ObjType
from core.pickup import carry_count, encumber_msg, lift_object, pickup
from core.types import Item, ObjectType
from conftest import SeqRng, assert_item_locations, make_hero, make_world

from typing import (
    Optional,
)  # noqa: E402  (after the core imports, matching the suite's shape)

HERO_POS = (6, 4)


def _heavy(w, i, wt=600, name="loadstone-ish", pos=HERO_POS) -> Item:
    """A hand-built floor item carrying a REAL weight (the plan's
    "600-weight loadstone in a 650-capacity pack" fixture shape --
    the demo hero's weight_cap is 25*(12+12)+50 = 650)."""
    it = Item(
        id=f"heavy_{i}",
        otype=ObjectType.ARMOR,
        name=name,
        pos=pos,
    )
    it.owt = wt
    w.items[it.id] = it
    return it


def _typed(w, i, otyp: int, quan: int = 1, pos=HERO_POS) -> Item:
    """A real-OBJECTS-row floor item with its real weight (C's mksobj
    shape: owt = weight).  ``bknown`` is set with ``dknown``: a floor
    pile the hero is LOOKING at is seen AND BUC-known (doname's gate,
    objnam.c 1320), so the capacity line carries C's own name."""
    row = OBJECTS[otyp]
    it = Item(
        id=f"typed_{i}",
        otype=coarse_otype(otyp),
        name=row.name if row.name is not None else f"object {i}",
        otyp=otyp,
        oclass=int(row.oclass),
        dknown=True,
        bknown=True,
        quan=quan,
        pos=pos,
    )
    it.owt = weight(w, it)
    w.items[it.id] = it
    return it


def _carried(w, i, otyp: int, quan: int = 1, owt: Optional[int] = None) -> Item:
    """A carried item (the pack half of a fixture).  otyp 0 builds a
    hand-built otyp-0 item (the filler shape); ``owt`` overrides the
    computed weight for the capacity arithmetic."""
    if otyp:
        row = OBJECTS[otyp]
        it = Item(
            id=f"carried_{i}",
            otype=coarse_otype(otyp),
            name=row.name if row.name is not None else f"object {i}",
            otyp=otyp,
            oclass=int(row.oclass),
            dknown=True,
            bknown=True,
            quan=quan,
        )
    else:
        it = Item(id=f"carried_{i}", otype=ObjectType.ARMOR, name=f"filler {i}")
    it.owt = owt if owt is not None else weight(w, it)
    it.carrier = "player"
    w.items[it.id] = it
    w.hero.inventory.append(it)
    return it


# ----------------------------------------------------------------
# carry_count: the weight projection and the four message shapes
# ----------------------------------------------------------------


def test_carry_count_headroom_is_max_capacity():
    """C 1591: iw = max_capacity() -- the headroom past DOUBLE the
    capacity, NEGATIVE when within.  An empty 650-cap pack answers
    -650 - 1300 = -1950; a 600-weight item projects wt = -1950 + 600
    < 0, so the 1610 early return answers the FULL count."""
    w = make_world()
    it = _heavy(w, 1, wt=600)
    qq, wt_before, wt_after, msg = carry_count(w, w.hero, it, 1)
    assert qq == 1
    cap = weight_cap(w.hero)
    assert cap == 650  # 25 * (12 + 12) + 50
    assert wt_before == -1950  # max_capacity: inv_weight - 2 * wc
    assert wt_after == -1350
    assert msg == ""
    assert it.quan == 1 and it.owt == 600  # the save/restore left no trace


def test_carry_count_partial_stack_message():
    """C 1648-1657 + 1682-1684: a stack the headroom covers only
    PARTIALLY answers "You can only lift some of the N X lying here."

    The hero's max_capacity is -1950 (empty pack, cap 650); each arrow
    weighs 1 (C's arrow row wt 1 -- objects_data's _projectile).  The
    walk's break test (iw + ow >= 0) is the DOUBLE-capacity line, so
    the 2000-stack lifts 1949 and the partial line names the FULL
    stack's doname."""
    w = make_world(hero=make_hero(ustr=12, ucon=12))
    arrow_otyp = int(ObjType.ARROW)
    it = _typed(w, 1, arrow_otyp, quan=2000)
    assert it.owt == 2000  # 1 * 2000
    qq, _, _, msg = carry_count(w, w.hero, it, 2000)
    assert qq == 1949  # the last count below the double-cap line
    # C's doname carries the implicit-uncursed prefix (objnam.c 1330-1350)
    assert msg.startswith(
        "You can only lift some of the 2000 uncursed arrows lying here."
    )
    assert it.quan == 2000  # carry_count restores quan / owt (C 1662)


def test_carry_count_partial_one_uses_one():
    """C 1683-1684: qq == 1 reads "one", not "some".

    qq == 1 needs the walk to break at probe 2: iw + 1 < 0 and
    iw + 2 >= 0, i.e. iw = -1.  max_capacity = inv_weight - 2*cap, so
    inv_weight = 2*cap - 1 (the pack sits at the double-cap line --
    OVERLOADED, the C walk's own regime).  One 1-weight arrow fits,
    the second crosses (C's walk, qq = probe - 1)."""
    w = make_world(hero=make_hero(ustr=12, ucon=12))
    cap = weight_cap(w.hero)
    _carried(w, 9, 0, owt=3 * cap - 2)  # inv_weight = 2*cap - 2 -> iw = -2
    it = _typed(w, 1, int(ObjType.ARROW), quan=2)
    qq, _, _, msg = carry_count(w, w.hero, it, 2)
    assert qq == 1
    assert msg == "You can only lift one of the 2 uncursed arrows lying here."


def test_carry_count_nothing_with_an_empty_pack():
    """C 1691-1699's empty-pack arm: "It is too heavy for you to lift."
    (quan 1) / "Even one X is too heavy for you to lift." (a stack)."""
    w = make_world()
    # otyp-0 hand-built items (the demo-kit shape): C's There() line
    # carries the NAME, not the article -- "It <name> is too heavy..."
    lone = _heavy(w, 1, wt=MAX_CARR_CAP * 3, name="rock")
    qq, _, _, msg = carry_count(w, w.hero, lone, 1)
    assert qq == 0
    assert msg == "It rock is too heavy for you to lift."
    stack = _heavy(w, 2, wt=MAX_CARR_CAP, name="rock")
    stack.quan = 3
    stack.owt = 3 * MAX_CARR_CAP  # the hand-built shape: owt is the total
    qq, _, _, msg = carry_count(w, w.hero, stack, 3)
    assert qq == 0
    assert "Even one" in msg and "too heavy for you to lift" in msg


def test_pickup_refuses_a_too_heavy_item_end_to_end():
    """The refusal through the REAL command chain (the phase F
    recovery lesson: a direct call pins the function, not the path):
    'g' on a too-heavy item prints C's refusal line, the item stays on
    the floor, and nothing is carried."""
    w = make_world()
    it = _heavy(w, 1, wt=MAX_CARR_CAP * 3, name="boulder")
    ev = pickup(w, "player", SeqRng())
    assert [e.text for e in ev] == ["It boulder is too heavy for you to lift."]
    assert it.pos == HERO_POS and it.carrier is None
    assert w.hero.inventory == []
    assert_item_locations(w)


def test_carry_count_nothing_with_a_full_pack():
    """C 1691-1694's "any more" arm: with the pack non-empty the line
    is "The X is here, but you cannot lift any more." (the verb
    agreement follows the stack's own quan -- C's otense "are")."""
    w = make_world()
    _carried(w, 1, int(ObjType.DAGGER))
    it = _heavy(w, 2, wt=MAX_CARR_CAP * 3, name="rock")
    qq, _, _, msg = carry_count(w, w.hero, it, 1)
    assert qq == 0
    assert msg == "The rock is here, but you cannot lift any more."


def test_carry_count_gold_uses_the_closed_form():
    """C 1614-1639: the gold arm never walks -- GOLD_CAPACITY (62)
    answers the headroom in coins.  An empty pack (max_capacity
    -1300) takes 1300 * 100 - 51 = 129949 coins of a 50 pile, capped
    at the pile's own quan (C 1637-1638)."""
    w = make_world()
    gold = _typed(w, 1, int(ObjType.GOLD_PIECE), quan=50)
    qq, _, wt_after, msg = carry_count(w, w.hero, gold, 50)
    assert qq == 50
    assert msg == ""
    # the early return (wt = -1950 + 1 < 0) answers the projection's
    # own wt_after: iw + GOLD_WT(50) = -1950 + 1
    assert wt_after == -1950 + 1


def test_pickup_gold_takes_the_whole_pile():
    """The end-to-end gold pickup (the shop test's shape, here with
    the plan's own fixture): a 50-coin pile in a huge headroom lands
    whole -- C's split test (1880) is `quan != count`, and the gold
    arm's count is capped at the pile, so quan == count and nothing
    splits."""
    w = make_world()
    gold = _typed(w, 1, int(ObjType.GOLD_PIECE), quan=50)
    ev = pickup(w, "player", SeqRng())
    # the port's line names the object with xname: a 50-stack is
    # plural (C's xname pluralizes on quan != 1 -- objnam.c 951-959)
    assert [e.text for e in ev] == ["You pick up the gold pieces."]
    assert gold.carrier == "player" and gold.quan == 50
    assert_item_locations(w)


# ----------------------------------------------------------------
# lift_object: the overrides and the limits
# ----------------------------------------------------------------


def test_loadstone_lifts_regardless_of_weight():
    """C 1725-1729: a LOADSTONE lifts even when it weighs more than
    the hero can carry -- the override fires on the free slot alone."""
    w = make_world(hero=make_hero(ustr=4, ucon=4))  # cap 250
    stone = _typed(w, 1, int(ObjType.LOADSTONE))  # wt 500 > 250
    assert stone.owt == 500
    count, msg = lift_object(w, w.hero, stone)
    assert count == 1 and msg == ""
    ev = pickup(w, "player", SeqRng())
    # the LOADSTONE is a gray stone in C's name table (the wishable
    # "gray stone" range, objnam.c's ROCK arm); the line is C's name
    assert [e.text for e in ev] == ["You pick up the gray stone."]
    assert stone.carrier == "player"  # carried despite the weight


def test_knapsack_limit_refuses_the_53rd_item():
    """C 1744-1757: at inv_cnt >= 52 with nothing to merge into, a
    non-coin refuses with the knapsack line (gold is exempt -- the
    COIN_CLASS test)."""
    w = make_world()
    # 52 lettered items in the pack (hand-built otyp-0 fillers with
    # DISTINCT names, so mergable refuses on the name test)
    for i in range(52):
        it = Item(
            id=f"filler_{i}",
            otype=ObjectType.ARMOR,
            name=f"filler {i}",
            quan=1,
            invlet=chr(ord("a") + i) if i < 26 else chr(ord("A") + i - 26),
        )
        it.carrier = "player"
        w.items[it.id] = it
        w.hero.inventory.append(it)
    assert len(w.hero.inventory) == 52
    it = _heavy(w, 99, wt=1, name="one too many")
    count, msg = lift_object(w, w.hero, it)
    assert count == 0
    assert msg == "Your knapsack cannot accommodate any more items."
    # the refusal costs nothing: the item stays on the floor
    ev = pickup(w, "player", SeqRng())
    assert [e.text for e in ev] == ["Your knapsack cannot accommodate any more items."]
    assert it.pos == HERO_POS and it.carrier is None


def test_knapsack_limit_merges_past_the_limit():
    """C 1748's merge_choice escape: a 53rd item that MERGES into a
    carried stack is not refused (the stack shares one letter)."""
    w = make_world()
    dagger_otyp = int(ObjType.DAGGER)
    for i in range(52):
        if i == 0:
            _carried(w, i, dagger_otyp, quan=1)  # the merge target
        else:
            it = Item(id=f"filler_{i}", otype=ObjectType.ARMOR, name=f"filler {i}")
            it.carrier = "player"
            w.items[it.id] = it
            w.hero.inventory.append(it)
    more = _typed(w, 99, dagger_otyp, quan=1)
    count, msg = lift_object(w, w.hero, more)
    assert count == 1 and msg == ""
    pickup(w, "player", SeqRng())
    carried = [it for it in w.hero.inventory if it.otyp == dagger_otyp]
    assert len(carried) == 1 and carried[0].quan == 2
    assert_item_locations(w)


def test_partial_pickup_splits_the_stack():
    """C 1880-1881: a partial lift splits -- the floor keeps quan -
    count and the pack takes exactly count (the plan's exit: "pickup
    can fail, partially and wholly")."""
    w = make_world(hero=make_hero(ustr=12, ucon=12))
    it = _typed(w, 1, int(ObjType.ARROW), quan=2000)
    ev = pickup(w, "player", SeqRng())
    assert len(ev) == 1
    assert ev[0].text.startswith("You pick up the")
    packed = [x for x in w.hero.inventory if x.otyp == int(ObjType.ARROW)]
    assert len(packed) == 1
    lifted = packed[0].quan
    assert lifted == 1949  # the carry_count walk's answer (above)
    assert it.quan == 2000 - lifted  # the floor half kept its letter
    assert_item_locations(w)


def test_loadstone_never_splits():
    """C 1880's LOADSTONE exemption: an override lift takes the whole
    stack even when the count form would have split it -- the port's
    floor caller passes quan, so quan == count and the test pins the
    arm directly: a 2-stack lifts as ONE."""
    w = make_world(hero=make_hero(ustr=4, ucon=4))
    stone = _typed(w, 1, int(ObjType.LOADSTONE), quan=2)
    count, msg = lift_object(w, w.hero, stone)
    assert count == 2 and msg == ""
    pickup(w, "player", SeqRng())
    assert stone.carrier == "player" and stone.quan == 2
    assert w.hero.inventory == [stone]
    assert_item_locations(w)


# ----------------------------------------------------------------
# encumber_msg: the crossing pair
# ----------------------------------------------------------------


def _burdened_hero(w, level: int) -> None:
    """Pack the hero to encumbrance ``level`` through carried weight
    (the capacity is computed, never cached -- PLAN-INVENT D).

    inv_weight = wt - cap; calc_capacity: inv_weight <= 0 -> 0, else
    min((inv_weight * 2 // cap) + 1, 5).  Level n (1..4) needs
    inv_weight in [(n-1) * cap//2 + 1, n * cap//2]; the target below
    sits at the bottom of each band.  Idempotent: a second call
    RE-WEIGHS the existing burden item instead of stacking a second."""
    cap = weight_cap(w.hero)
    target = cap + (level - 1) * (cap // 2) + 1
    filler = w.items.get("burden")
    if filler is None:
        filler = Item(id="burden", otype=ObjectType.ARMOR, name="burden")
        filler.carrier = "player"
        w.items[filler.id] = filler
        w.hero.inventory.append(filler)
    filler.owt = target
    assert near_capacity(w.hero) == level


def test_encumber_msg_crossing_up_and_down():
    """C 1986-2023: the level-up line fires on the crossing turn
    (SLT_ENCUMBER's "movements are slowed slightly"), the level-down
    line on the way back ("now unencumbered"), and go.oldcap tracks
    the new level every call."""
    w = make_world()
    assert world_level(w) == 0
    # crossing up: burden the hero, then the per-turn hook
    _burdened_hero(w, SLT_ENCUMBER)
    ev = encumber_msg(w)
    assert [e.text for e in ev] == [
        "Your movements are slowed slightly because of your load."
    ]
    assert world_level(w) == SLT_ENCUMBER
    # a second call at the same level prints NOTHING (oldcap == newcap)
    assert encumber_msg(w) == []
    # crossing down: drop the burden
    w.hero.inventory.clear()
    del w.items["burden"]
    ev = encumber_msg(w)
    assert [e.text for e in ev] == ["Your movements are now unencumbered."]
    assert world_level(w) == 0


def world_level(w) -> int:
    return w.hero_encumbrance


def test_encumber_msg_runs_on_the_turn_of_the_pickup():
    """The step hook (C allmain.c 404): the crossing line rides the
    SAME turn's events as the pickup that caused it -- the plan's exit
    "the status line's burden changes at the right moment"."""
    w = make_world(hero=make_hero(ustr=12, ucon=12))
    cap = weight_cap(w.hero)
    # pack to inv_weight = 0 (level 0), then a floor item that pushes
    # inv_weight into level 1's band [(1, cap//2]]
    filler = Item(id="filler", otype=ObjectType.ARMOR, name="filler")
    filler.owt = cap  # inv_weight = 0 -> level 0
    filler.carrier = "player"
    w.items[filler.id] = filler
    w.hero.inventory.append(filler)
    _heavy(w, 1, wt=cap // 2 - 1, name="heavy thing")
    assert near_capacity(w.hero) == 0
    ev = step(w, PickupCommand(), SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You pick up the heavy thing." in texts
    assert "Your movements are slowed slightly because of your load." in texts
    assert w.hero_encumbrance == SLT_ENCUMBER


def test_encumber_msg_heavy_and_extreme_arms():
    """C 1994-2001: the HVY / EXT / OVERLOADED crossings read the
    stagger / "can barely" / "can't even" lines."""
    w = make_world()
    _burdened_hero(w, HVY_ENCUMBER)
    ev = encumber_msg(w)
    assert [e.text for e in ev] == [
        "You stagger under your heavy load.  Movement is very hard."
    ]
    w.hero_encumbrance = 0
    _burdened_hero(w, 4)  # EXT_ENCUMBER
    ev = encumber_msg(w)
    assert [e.text for e in ev] == ["You can barely move a handspan with this load!"]
    w.hero_encumbrance = 0
    # OVERLOADED (5): "can't even"
    filler = w.items["burden"]
    filler.owt = weight_cap(w.hero) * 20
    assert near_capacity(w.hero) == 5
    ev = encumber_msg(w)
    assert [e.text for e in ev] == ["You can't even move a handspan with this load!"]


def test_encumber_msg_mod_arm():
    """C 1992: MOD_ENCUMBER's "rebalance your load" line."""
    w = make_world()
    _burdened_hero(w, MOD_ENCUMBER)
    ev = encumber_msg(w)
    assert [e.text for e in ev] == ["You rebalance your load.  Movement is difficult."]
