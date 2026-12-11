"""Pick up items from the floor (PLAN-PICKUP.md: the port of
src/pickup.c's ``pickup(what)`` entry, ``pickup_object``, ``pick_obj``
and -- phase B, Wave 36 -- the capacity group ``carry_count`` /
``lift_object`` / ``encumber_msg``).

C's ``pickup(what)`` (pickup.c 671-910) is a big function; this module
holds the subset phases A + B land:

- ``pickup(world, mon_id, rng, what=0)``: C's own int argument --
  ``0`` ("g", the topmost item) and ``1`` (",", everything on the
  square in ``world.items_at`` order).  C's count form (``what < 0``),
  the menu and the autopickup branch (``what > 0``) are not here yet.
- ``pick_obj`` (C 1900-1946): the shop billing (``costly_spot`` ->
  ``add_one_tobill``) then ``addinv``, whose return value is where the
  object ends up (a merge moves the stack into the carried copy).
- ``pickup_object`` (C 1806-1892): the ``observe_object`` discovery
  (as a ``DiscoveryEvent`` intent -- ``core.rules.apply_discovery``
  applies it through ``process_events`` -- which ``_pick_one`` runs
  per item BEFORE the line is built, because C's 1821-1822 order
  observes the object BEFORE ``pickup_prinv`` (1887) names it, so the
  name renders the discovered form; the mattacku/breamm precedent -- a
  producer may process its own events internally) and the handoff to
  ``pick_obj``.
- the capacity group (phase B, Wave 36): ``carry_count`` (C 1573-1705
  -- the weight projection and the four refusal / partial-stack
  message shapes), ``lift_object`` (C 1708-1799 -- the loadstone /
  boulder override, the 52-letter knapsack limit and the encumbrance
  warning), ``encumber_msg`` (C 1981-2024 -- the "movements are now
  burdened" pair against the hero's last-seen encumbrance level; C's
  ``go.oldcap`` global lives on ``World.hero_encumbrance``) and the
  two small predicates ``inv_cnt`` / ``carrying`` (PLAN-INVENT phase
  D's deferred group, pulled in by ``lift_object``'s letter tests).

Deliberately out (documented, not bugs):

- The gates C spends 120 lines on in ``pickup_checks`` (hack.c
  3787-3872: swallowed / pool / lava / levitation / pit /
  ``can_reach_floor``).  None is reachable in the port yet (no engulf,
  no swimming, no levitation), so there is nothing to gate; they land
  with the phase that introduces the state they gate.  C's swallowed-
  hero branch (pickup.c 741-747: the chain walked is the ENGULFER's
  pack) is likewise a named skip of a PLAN-MAKEMON state.
- ``pickup_object``'s refusal arms: the attached chain (``uchain`` --
  no ball), the engulfed-and-worn object (no engulf), the artifact
  touch (no artifacts), the cockatrice-corpse mistake (no corpses) and
  the scare-monster scroll special case (no scrolls on the floor --
  including C's own 1843-1851 pre-split of a partial count for that
  scroll, which dies with it; so does the 1796-1797 ``SCR_SCARE_MONSTER``
  spe-clear tail of ``lift_object``).
- ``carry_count``'s ``container`` / ``telekinesis`` parameters
  (C 1575-1577): no container exists yet (phase C) and there is no
  telekinesis, so the port answers the floor half only -- ``container``
  is ``None`` and ``telekinesis`` is ``False`` in every call.  The
  C shapes that hang off them (the "in the sack" where-clause, the
  "raise" verb, the 1616-1634 container gold loop, the ``delta_cwt``
  correction -- C 1547-1570) are the container phase's.
- The lift warning's ynq (C 1781-1790: 'q' cancel / 'n' decline / 'y'
  carry on): the port has no prompt widget inside the core, so the
  warning line is emitted and the lift always proceeds (C's 'y' arm).
  A console question would also break every pinned step test.
- ``lift_object``'s Sokoban boulder arm (1717-1721): no Sokoban.
- The encumbrance projection's ``prev_encumbr`` floor
  ``max(near_capacity(), flags.pickup_burden)`` (1761-1762):
  ``flags.pickup_burden`` is an options.c / wizard-mode knob that is
  always 0 in a normal game, so the floor is dropped.
- ``lift_object``'s knapsack suffix " (except gold)" (1753-1756): C
  peeks at the square's pile for a gold piece behind the refused item
  (``nxtobj``); the port's pile order makes that observable, but no
  generated floor holds gold beside a refusal candidate yet, so the
  suffix lands with PLAN-PICKUP phase F (autopickup), which brings the
  gold-on-the-floor pile.
- The line is "You pick up the X." -- the port's sentence shape,
  C-faithful in its NAME (PLAN-INVENT.md phase C item 4): C prints
  the inventory form (pickup_prinv -> prinv -> xprname, pickup.c
  1948-1976 / invent.c 2915-2995, "a - a dagger", with " (N in total)."
  for a partial stack), but the player-facing rule keeps the port's
  sentence and routes the name through C's own naming function at this
  site -- ``xname``.  The article stays the port's "the".  The stack
  itself is real: ``addinv`` merges a compatible item into the pack
  (PLAN-INVENT.md phase B), so a second dagger becomes ``quan == 2``
  of the one already carried while the message still names the dagger
  that was on the floor (C: the pickup line is printed on the object
  that was picked, before the prinv on the survivor's " (N in total)."
  tail -- the port's one line names the floor object; see
  test_pickup.py's header).
- "Topmost" is the item C's per-tile chain head would be: the most
  recently placed (C add_lev() inserts at the head), i.e. the last
  entry in ``world.items_at()``'s insertion order.

The hazards are PLAN-PICKUP §5's named divergences (no bags-of-holding
explosions, no quantum cat, no ice boxes, no ``#tip``, no ``loot_mon``);
they have no pickup-side code to skip yet.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import DiscoveryEvent, Event, MessageEvent
from .hacklib import is_blind
from .hacklib_inflection import makeplural
from .invent import (
    EXT_ENCUMBER,
    HVY_ENCUMBER,
    MOD_ENCUMBER,
    SLT_ENCUMBER,
    addinv,
    calc_capacity,
    gold_wt,
    invlet_basic,
    max_capacity,
    merge_choice,
    money_cnt,
    near_capacity,
)
from .mondata import throws_rocks
from .objnam import doname, xname
from .objects import FIRST_OBJECT, ObjClass, ObjType
from .rules import process_events
from .types import Item, Monster, World


def pickup(world: World, mon_id: str, rng, what: int = 0) -> List[Event]:
    """C: pickup() (src/pickup.c 671-910) -- take items off the actor's
    tile into the actor's inventory.

    ``what`` is C's own argument, kept as the int (PLAN-PICKUP §3.1):
    ``0`` (C ``pickup(0)``, 'g') takes the topmost object (C's chain
    walk stops at the first), ``1`` (',', pyhack's binding for the
    whole pile) takes everything on the square with one line per
    object (C's per-object loop, pickup.c 841-889, whose menu / class /
    count questions the port has no widget for).  The ALL loop iterates
    a SNAPSHOT and re-checks each item's ``pos`` -- ``addinv`` may
    merge one of the objects away mid-walk (PLAN-PICKUP §6's trap).
    The shop billing half (C: pick_obj -> addtobill) lives in
    ``_shop_billing``.
    """
    mon = world.actors.get(mon_id)
    if mon is None:
        return []
    pile = world.items_at(mon.pos)
    if what == 0 and not pile:
        return [MessageEvent("You see nothing here to pick up.")]
    events: List[Event] = []
    for item in (pile[-1:] if what == 0 else list(pile)):
        # the ALL walk iterates a SNAPSHOT: addinv may merge one object
        # away mid-walk (PLAN-PICKUP §6's trap)
        if item.pos != mon.pos:
            continue  # merged away mid-walk (defensive today: only
        # addinv moves items, and it moves the CURRENT one)
        events += _pick_one(world, mon, item, rng)
    return events


def _pick_one(world: World, mon: Monster, item: Item, rng) -> List[Event]:
    """One square's object: C: pickup_object (1806-1892) down to
    pick_obj (1900-1946) and addinv, with the refusal arms out (the
    module docstring).  Returns the refusal line (C's result -1), or
    the pickup line naming the floor object (C's result 1)."""
    # C 1821-1822: observe_object unless Blind -- a picked-up object
    # becomes seen (Item.dknown + the type's encountered half).  The
    # intent goes through the choke point (process_events ->
    # apply_discovery), never by assignment (PLAN-PICKUP §3.9), and is
    # applied HERE, before the line: C's order is observe (1822) ->
    # lift_object (1873) -> pick_obj (1883) -> prinv (1887), so the
    # name renders discovered.
    if not is_blind(mon) and item.otyp >= FIRST_OBJECT:
        process_events(
            world,
            [
                DiscoveryEvent(
                    otyp=item.otyp,
                    item_id=item.id,
                    mark_known=False,
                    mark_encountered=True,
                    reveal_spe=False,
                )
            ],
            rng,
        )  # apply_discovery emits no events; the call IS the mutation
    # C 1873-1875: lift_object writes the liftable COUNT through C's
    # `cnt_p` out-parameter and answers its result; the port returns
    # (count, message), count 0 = C's result -1 (refused, the message
    # already given)
    count, refusal = lift_object(world, mon, item)
    if count < 1:
        return [MessageEvent(refusal)] if refusal else []
    # C 1877-1879: disp.botl for a coin pickup -- the port's status
    # line is a per-turn render, so there is nothing to flag.
    # C 1880-1881: the split test is `obj->quan != count`, NOT
    # `count < quan`, and a LOADSTONE never splits (its override arm
    # took it whole).  The gold arm is why this matters: C's GOLD_CAPACITY
    # (1617) answers what the HEADROOM takes, which can be MORE than
    # the pile (a 50-coin pile in a 1950-unit headroom answers 1949);
    # C then splits the 50-pile to its own quan (50 != 1949) and the
    # whole pile merges into the pack.  The port's carry_count caps qq
    # at the requested count (C 1637-1638's `qq > count` arm), so a
    # split here only ever happens BELOW the pile's quan -- but the
    # `!=` shape is kept so a future count-form caller (the menu's
    # "pick N of what?") behaves like C.
    if count != item.quan and count < item.quan and item.otyp != int(ObjType.LOADSTONE):
        from .mkobj import splitobj  # local import: mkobj imports invent

        item = splitobj(world, item, count)
    survivor = pick_obj(world, mon, item)
    line = MessageEvent(f"You pick up the {xname(world, item)}.")
    events: List[Event] = [line]
    if mon.is_hero:
        events += _shop_billing(world, mon, survivor)
    return events


def pick_obj(world: World, mon: Monster, item: Item) -> Item:
    """C: pick_obj (src/pickup.c 1900-1946): move one floor object into
    the actor's pack and answer where it ended up.

    The item is already free (the floor IS its where-state, so C's
    ``obj_extract_self`` is ``addinv``'s ``pos = None``); the newsym /
    map redraw is the renderer's business.  ``addinv`` merges a
    compatible stack into the pack's copy, so the returned item may not
    be ``item`` -- C's own comment says exactly this ("This may be
    different from otmp because of merging").  The C order is
    bill-then-add (so the merger sees ``unpaid``); this port bills the
    survivor AFTER the addinv -- the bill is keyed by item id, so
    billing an object a merge has deleted would name a ghost
    (``_shop_billing``).
    """
    return addinv(world, mon.id, item)


def carry_count(
    world: World,
    mon: Monster,
    item: Item,
    count: int,
    container: Optional[Item] = None,
    telekinesis: bool = False,
) -> Tuple[int, int, int, str]:
    """C: carry_count (src/pickup.c 1573-1705) -- how many of ``item``
    the actor can carry, and the encumbrance projection around it.

    Returns ``(qq, wt_before, wt_after, msg)``: ``qq`` the liftable
    count (0 = none), ``wt_before`` C's ``iw`` (the ``max_capacity()``
    headroom before the lift) and ``wt_after`` C's ``wt``
    (``iw + owt`` -- ``lift_object`` feeds ``wt_after - wt_before`` to
    ``calc_capacity``), and ``msg`` C's refusal / partial line (""
    when the whole count lifts silently).

    The weight projection is C's, exactly:

    - the headroom is ``max_capacity()`` (C 1591) -- NEGATIVE when
      below capacity, the units past DOUBLE capacity when over it;
    - a partial count temporarily rewrites ``item.quan`` / ``owt``
      (C 1593-1596, restored at 1603-1606 / 1662-1663);
    - the gold correction (C 1601-1602): a COIN stack's weight is not
      linear in ``quan`` (``GOLD_WT`` rounds by 100), so the projection
      subtracts ``GOLD_WT(umoney) + GOLD_WT(count) - GOLD_WT(umoney +
      count)`` -- the rounding the merge will do once in the pack;
    - ``wt < 0`` early-returns the full count (1610-1611);
    - the gold arm's ``GOLD_CAPACITY`` closed form (1614-1639) answers
      the partial question without the walk;
    - a stack walks ``qq`` from 1 up, re-weighing at each ``quan``,
      until the headroom covers it (1648-1657); a lone item that does
      not fit answers 0 (1658-1661).

    Named skips: the ``container`` parameter (C 1580's ``adjust_wt``,
    the 1598-1599 / 1627 / 1651-1652 ``delta_cwt`` corrections, the
    1616-1634 container-gold loop, the "in the sack" where-clause) is
    ``None`` in every port call until the container phase, and
    ``telekinesis`` (C 1673's "acquire" verb) is ``False``.

    The four C message shapes (1680-1704), verbatim:

    - partial: "You can only lift one / some of the X lying here."
    - nothing, pack or wallet non-empty: "The X is / are lying here,
      but you cannot lift any more."
    - nothing, empty pack AND wallet: "It is / Even one X is too heavy
      for you to lift." (C's prefx1 picks "it " vs "even one " on the
      stack's own quan; C's ``There("%s %s %s, but %s%s%s%s.")`` verb
      agreement -- ``otense(obj, "are")`` -- is spelled out at the
      two sites.)
    """
    if container is not None:
        raise NotImplementedError("carry_count: the container arm is phase C")
    from .mkobj import weight  # local import: mkobj imports invent

    savequan = item.quan
    saveowt = item.owt
    umoney = money_cnt(mon)
    iw = max_capacity(mon)

    if count != savequan:
        item.quan = count
        item.owt = weight(world, item)
    is_gold = item.oclass == int(ObjClass.COIN)
    # C 1597-1602: the projection is `iw + obj->owt` (the owt the
    # count block just re-weighed) MINUS the gold correction -- the
    # correction strips the per-coin owt the pile carries back out and
    # re-adds the merged GOLD_WT rounding.  (The port's weight() gives
    # a coin stack GOLD_WT(quan) with a floor of 1, C's weight() the
    # same; the correction is what makes a 50-coin pile project as
    # 1949 coins of headroom, not 1.)
    wt = iw + item.owt
    if is_gold:
        wt -= gold_wt(umoney) + gold_wt(count) - gold_wt(umoney + count)
    if count != savequan:
        item.quan = savequan
        item.owt = saveowt
    wt_before = iw
    wt_after = wt

    if wt < 0:
        return (count, wt_before, wt_after, "")

    # see how many we can lift (C 1613-1661)
    if is_gold:
        iw -= gold_wt(umoney)
        qq = gold_capacity(iw, umoney)
        # ^ C's closed form answers how many the HEADROOM takes.  The
        # C caller passes the pile's FULL quan (pickup.c 880: `lcount =
        # obj->quan`), so the 1637-1638 `qq > count` cap is the pile's
        # own size -- a 50-coin pile in a huge headroom answers 50, and
        # the split at 1880-1881 (`obj->quan != count`) is what keeps
        # the rest on the floor.  The port's lift_object passes
        # item.quan the same way.
        if qq < 0:
            qq = 0
        elif qq > count:
            qq = count
        wt = iw + gold_wt(umoney + qq)
    elif count > 1 or count < savequan:
        # C 1648-1657: the partial walk.  C's ``--qq`` lands one below
        # the first fitting probe; when NO probe fits, C's qq has
        # already been decremented past 0 and the 1681 ``qq > 0`` test
        # sends it to the refusal -- the port answers qq = 0 directly.
        qq = 0
        for probe in range(1, count + 1):
            item.quan = probe
            ow = weight(world, item)
            if iw + ow >= 0:
                qq = probe - 1  # C 1655-1657
                break
            wt = iw + ow  # C 1655: the last failing round's wt
        item.quan = savequan
        item.owt = saveowt
    else:
        qq = 0  # there's only one, and we can't lift it (C 1659-1660)

    if qq > 0 and qq < count:
        # C 1682-1684: the partial line
        msg = (
            "You can only lift "
            + ("one" if qq == 1 else "some")
            + f" of the {doname(world, item)} lying here."
        )
        return (qq, wt_before, wt, msg)
    if qq >= count and qq > 0:
        # the whole count lifts; C prints nothing (1685-1686)
        return (qq, wt_before, wt_after, "")

    # C 1689-1704: the total refusal
    if mon.inventory or umoney:
        if item.quan == 1:
            msg = f"The {_noun(world, item)} is here, but you cannot lift any more."
        else:
            msg = (
                f"The {makeplural(_noun(world, item))} are here, "
                "but you cannot lift any more."
            )
    else:
        prefx = "It " if item.quan == 1 else "Even one "
        msg = f"{prefx}{_noun(world, item)} is too heavy for you to lift."
    return (0, wt_before, iw, msg)


def _noun(world: World, item: Item) -> str:
    """The noun C's refusal lines read through doname (C 1667 fills
    ``obj_nambuf`` with doname BEFORE the message assembly; the
    otense / There verb agreement is spelled out at the call sites).
    The item's own quan is intact here (restored at C 1662-1663), so a
    multi-stack reads its full count: "The 20 arrows are here, but you
    cannot lift any more." -- C's doname, same.  The decision-8 demo
    bargain (PLAN-INVENT.md): an otyp-0 hand-built item keeps its
    stored name."""
    if item.otyp == 0:
        if item.quan != 1:
            return f"{item.quan} {makeplural(item.name)}"
        return item.name
    return doname(world, item)


def gold_capacity(headroom: int, umoney: int) -> int:
    """C: GOLD_CAPACITY (src/pickup.c 62:
    ``(((w) * -100L) - ((n) + 50L) - 1L)``) -- how many coins the
    remaining headroom ``w`` (capacity units) can take on top of the
    ``n`` coins already carried.  The closed form of the gold arm's
    partial walk; C's own comment ("if you can figure this out, give
    yourself a hearty pat on the back...")."""
    return (headroom * -100) - (umoney + 50) - 1


def lift_object(world: World, mon: Monster, item: Item) -> Tuple[int, str]:
    """C: lift_object (src/pickup.c 1708-1799) -- may this object be
    picked up, and how many of it.

    Returns ``(count, message)``: ``count`` is C's ``cnt_p``
    out-parameter -- the liftable quantity (carry_count's ``qq``, or
    the pile's whole quan on the override arms; ``0`` when nothing can
    be lifted) -- and ``message`` C's line: "" on a plain lift, the
    refusal text when the count is 0 (carry_count's message, or the
    loadstone / knapsack refusal), or the encumbrance warning (C's
    ynq question is always answered 'y', the module docstring's named
    skip -- the warning rides a SUCCESSFUL lift, so the count stays
    positive).  C's own -1/0/1 result triple collapses into
    "count == 0 + a message" vs "count > 0"; the telekinesis 0 is a
    named skip.

    The C order, exactly:

    - the loadstone override (1725-1738): a LOADSTONE (and a boulder
      for a rock-thrower -- the Sokoban / poly forms are named skips)
      lifts REGARDLESS of weight whenever there is a free slot, the
      pack already carries one of these, or the pack's copy would
      merge; only an out-of-slots pack with a non-merging duplicate is
      refused ("You are carrying too much stuff to pick up more X.").
      The 52-letter test is C's ``inv_cnt(FALSE) < invlet_basic`` --
      the count of LETTERED items (gold never takes a letter).
    - ``carry_count`` answers the weight (1740-1741); ``count < 1`` is
      C's result -1 with carry_count's own message.
    - the knapsack limit (1744-1757): a non-coin at ``inv_cnt >=
      invlet_basic`` with nothing to merge into refuses ("Your
      knapsack cannot accommodate any more items."); the " (except
      gold)" suffix is a named skip (the module docstring).
    - the encumbrance warning (1760-1793): the projected level
      ``calc_capacity(wt_after - wt_before)`` compared against the
      CURRENT level (C's ``prev_encumbr``, with the always-0
      ``flags.pickup_burden`` floor dropped); on a crossing the
      warning line names the level's prefix (C's 66-70
      slightloadpfx..overloadpfx rows) and "lifting" (C 1777's
      ``!container`` arm -- "removing" is the container phase's).
    """
    # C 1725-1738: the loadstone / rock-thrower-boulder override
    if item.otyp == int(ObjType.LOADSTONE) or (
        item.otyp == int(ObjType.BOULDER)
        and mon.mdata is not None
        and throws_rocks(mon.mdata)
    ):
        if (
            inv_cnt(mon) < invlet_basic
            or carrying(mon, item.otyp)
            or merge_choice(mon.inventory, item) is not None
        ):
            # C 1729: `return 1` -- the caller's cnt_p keeps the
            # requested count (the whole pile for the floor caller)
            return (item.quan, "")  # lift regardless of current situation
        # C 1735-1736: out of slots and already carrying one of these
        more = "another" if item.quan == 1 else "more"
        return (
            0,
            f"You are carrying too much stuff to pick up {more} "
            f"{xname(world, item)}.",
        )

    count, wt_before, wt_after, msg = carry_count(world, mon, item, item.quan)
    if count < 1:
        # C 1742-1743: `if (*cnt_p < 1L) result = -1` -- nothing
        # lifted; carry_count's message (or "" when the gold arm's
        # GOLD_CAPACITY answered 0 without a line) rides the refusal
        return (0, msg)
    # C 1744-1757: the knapsack limit (the COIN_CLASS exception)
    if (
        item.oclass != int(ObjClass.COIN)
        and inv_cnt(mon) >= invlet_basic
        and merge_choice(mon.inventory, item) is None
    ):
        return (0, "Your knapsack cannot accommodate any more items.")
    # C 1758-1793: the encumbrance warning (rides a successful lift)
    prev_encumbr = near_capacity(mon)
    next_encumbr = calc_capacity(mon, wt_after - wt_before)
    if next_encumbr > prev_encumbr:
        if next_encumbr >= EXT_ENCUMBER:  # overloadpfx (C 66-70)
            pfx = "You have extreme difficulty"
        elif next_encumbr >= HVY_ENCUMBER:  # nearloadpfx
            pfx = "You have much trouble"
        elif next_encumbr >= MOD_ENCUMBER:  # moderateloadpfx
            pfx = "You have trouble"
        else:  # slightloadpfx
            pfx = "You have a little trouble"
        return (count, f"{pfx} lifting {doname(world, item)}.")
    return (count, "")


def inv_cnt(mon: Monster) -> int:
    """C: inv_cnt(FALSE) (src/invent.c) -- the number of LETTERED
    items in the pack (a..z A..Z; gold's '$' and the '#' overflow do
    not count).  The 52-letter limit's counter; C's ``allinv`` TRUE
    form (count everything) has no caller in the port yet."""
    return sum(1 for it in mon.inventory if _is_lettered(it.invlet))


def _is_lettered(let: str) -> bool:
    return ("a" <= let <= "z") or ("A" <= let <= "Z")


def carrying(mon: Monster, otyp: int) -> bool:
    """C: carrying (src/invent.c 1495-1504) -- does the pack already
    hold an object of this type?  C returns the chain node (a dangling
    pointer when not found); the port answers the boolean."""
    return any(it.otyp == otyp for it in mon.inventory)


def encumber_msg(world: World) -> List[Event]:
    """C: encumber_msg (src/pickup.c 1981-2024) -- the "movements are
    (now) burdened / unencumbered" pair, printed when the hero's
    encumbrance level changed since the last check.

    C compares against ``go.oldcap`` and updates it; the port keeps
    that value on ``World.hero_encumbrance`` (the one global this
    function owns).  C calls it once per hero turn (allmain.c 404,
    right after the hero's action, "so that the player gets feedback
    immediately if their own action encumbered them") -- ``core.step``
    runs it there, so the message lands on the turn the load actually
    changed.  C's other call sites (eat.c 133, do.c's drop 842 / 2453,
    the trap / priest / steal / wield paths) are redundant once the
    per-turn hook exists and are named skips.  The ``disp.botl``
    status refresh is the port's per-turn render.

    ``stagger(gy.youmonst.data, "stagger")`` (C 1996 / 2017) reads the
    hero's form; the hero is always human, so the verb is plain
    "stagger" (the polymorph arm is a named skip).
    """
    mon = world.hero
    newcap = near_capacity(mon)
    oldcap = world.hero_encumbrance
    events: List[Event] = []
    if oldcap < newcap:
        if newcap == SLT_ENCUMBER:
            events.append(
                MessageEvent("Your movements are slowed slightly because of your load.")
            )
        elif newcap == MOD_ENCUMBER:
            events.append(
                MessageEvent("You rebalance your load.  Movement is difficult.")
            )
        elif newcap == HVY_ENCUMBER:
            events.append(
                MessageEvent(
                    "You stagger under your heavy load.  Movement is very hard."
                )
            )
        else:
            verb = "can barely" if newcap == 4 else "can't even"
            events.append(MessageEvent(f"You {verb} move a handspan with this load!"))
    elif oldcap > newcap:
        if newcap == 0:
            events.append(MessageEvent("Your movements are now unencumbered."))
        elif newcap == SLT_ENCUMBER:
            events.append(
                MessageEvent("Your movements are only slowed slightly by your load.")
            )
        elif newcap == MOD_ENCUMBER:
            events.append(
                MessageEvent("You rebalance your load.  Movement is still difficult.")
            )
        elif newcap == HVY_ENCUMBER:
            events.append(
                MessageEvent(
                    "You stagger under your load.  Movement is still very hard."
                )
            )
    world.hero_encumbrance = newcap
    return events


def _shop_billing(world: World, mon, item) -> List[Event]:
    """The pickup billing hook (C: pickobj -> addtobill).  A picked-up
    item on a costly_spot that is not a coin and not no_charge goes on
    the shopkeeper's bill.

    ``item`` is the stack addinv answered (the one actually in the pack),
    not the floor object it came from: the bill is keyed by item id, so
    billing an object a merge has deleted would name a ghost.
    """
    from .shk import add_one_tobill, costly_spot, inside_shop, shop_keeper

    x, y = mon.pos
    if (
        costly_spot(world, x, y)
        and item.oclass != int(ObjClass.COIN)
        and not item.no_charge
    ):
        roomno = inside_shop(world.map, mon.pos)
        shkp = shop_keeper(world, world.lev, roomno)
        return add_one_tobill(world, shkp, item)
    return []
