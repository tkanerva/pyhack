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
- the autopickup group (phase F, Wave 40): ``autopick_testobj`` (C
  929-965 -- the shop-costly gate, the ``pickup_types`` class-glyph
  match) and ``autopick`` (974-1003 -- C's select-then-take two walks
  collapsed into one pass over a snapshot); ``after_hero_move``
  (spoteffects' ``pickup(1)`` half, hack.c 3381: the gates, the walk
  and C's own ``check_here(n_picked > 0)`` tail, pickup.c 903-904),
  which is the step hook's body.
- the container group (phase C, Wave 37): ``delta_cwt`` (C 1547-1570
  -- the weight delta an object's move in / out of a container makes
  to the pack; the bag-of-holding scaling is the only arm that is not
  the object's own weight), ``container_at`` (C 2027-2042),
  ``able_to_loot`` (C 2044-2073 -- the pit / pool / lava / limb /
  free-hand refusals), ``u_handsy`` (C 2949-2960) and ``freehand``
  (engrave.c 474-478), ``stash_ok`` (C 2963-2976 -- the put-in
  selection filter, C's ``ck_bag`` test), the two movers --
  ``in_container`` (C's in_container, 2564-2719, PUT IN: the refusal
  arms, the weapon-slot unwield, the too-big-to-fit arm, freeinv then
  add_to_container) and ``out_container`` (C's out_container, 2733-
  2784, TAKE OUT: the container-aware lift, the split, the extract
  and the addinv) -- and the ``use_container`` dispatcher (C 2978-
  3233, collapsed to C's three answers per PLAN-PICKUP decision 5:
  "look" / "take" / "put", the console asks, the core selects) with
  ``look_inside`` (C's container_contents, end.c 1597-1673 -- the
  ``cknown`` writer and the "Contents of ..." listing).
- the ``look_here`` group (phase E, Wave 39): ``look_here`` (C
  invent.c 4149-4367 -- the "You see here a scroll." / "There are
  several items here." / "You feel what is here." lines, the pile-limit
  skip at C's ``flags.pile_limit``, the trap head and the engraving
  tail through ``read_engr``) with ``dolook`` (C 4370-4383, the ``:``
  command -- C's msgtype suppression is the port's per-turn render)
  and ``check_here`` (C pickup.c 429-456 -- the move hook's
  count-then-look wrapper, the ``describe_decor`` arm a named skip).
  ``simple_look`` (C 75-98) and ``n_or_more`` (458-465) are NOT here
  (both are ``query_objlist`` menu machinery -- PLAN-INVENT phase G;
  C's own callers never reach them in the port's single-square shape).
- the ``#loot`` group (phase D, Wave 38): ``doloot`` (C 2169-2178 --
  the entry, its ``loot_reset_justpicked`` wrapper a named skip: the
  pickup-adjacency reset belongs to the just-picked flag that no
  ported path sets), ``doloot_core`` (C 2181-2353 -- the check_capacity
  refusal, the nohands gate, the ``able_to_loot`` reach gate on the
  direction's square, the single-container ``do_loot_cont`` arm and
  the "You have to be at a container to loot it." / "don't find
  anything here to loot." refusals; the Confusion / ``reverse_loot``
  block, the grave arm, the cockatrice feel and the loot-mon menu are
  named skips) and ``do_loot_cont`` (C 2091-2166 -- the locked refusal
  (C's two ``lknown`` shapes), the bag-of-tricks bite (the two lines,
  the rnd(10) physical hit, the makeknown discovery), then
  ``use_container``).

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
- ``carry_count``'s ``container`` arm LANDED with phase C (Wave 37):
  the ``delta_cwt`` correction (1598-1599 / 1627 / 1651-1652), the
  "in the <box>" where-clause and the "carry" verb (1668-1674), and
  the 1616-1634 container gold loop.  ``telekinesis`` (C 1673's
  "acquire" verb) stays ``False`` in every call -- no telekinesis.
- ``in_container``'s shop billing (C 2636-2650: the ``sellobj`` /
  ``sellobj_state`` juggling on a floor container in a shop), the
  Icebox arms (2651-2664), the bag-of-holding explosion (2665-2701,
  PLAN-PICKUP §5.3's divergence) and ``fatal_corpse_mistake``
  (2619-2620 -- the prompt widget belongs to the console) are named
  skips.  ``out_container``'s shop billing (2768-2773) and
  ``pick_pick`` (2774-2775) likewise.
- ``use_container``'s menu loop (C 3081-3132: the yn_function /
  in_or_out_menu prompt ladder, the '?' help, the next-container 'n'
  arm) is collapsed per decision 5 -- the dispatcher takes the answer
  as ``action``; C's ``lknown`` write (2998-3002) has no field (no
  identification system) and the ``otrapped`` chest-trap arm (3008-
  3020) needs trap.c's chest_trap, a named skip.
- The lift warning's ynq (C 1781-1790: 'q' cancel / 'n' decline / 'y'
  carry on): the port has no prompt widget inside the core, so the
  warning line is emitted and the lift always proceeds (C's 'y' arm).
  A console question would also break every pinned step test.
- ``lift_object``'s Sokoban boulder arm (1717-1721): no Sokoban.
- The encumbrance projection's ``prev_encumbr`` floor
  ``max(near_capacity(), flags.pickup_burden)`` (1761-1762):
  ``flags.pickup_burden`` is an options.c / wizard-mode knob that is
  always 0 in a normal game, so the floor is dropped.
- ``lift_object``'s knapsack suffix " (except gold)" (1753-1756):
  landed with phase F (Wave 40) -- ``nxtobj`` over the square's pile
  for a gold piece behind the refused item.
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

``look_here``'s named skips (phase E): the engulfer's-stomach arm
(invent.c 4169-4208 -- no swallow), the visible-region half of the trap
head (4210-4225's gas clouds -- the port has no regions; the TRAP half
IS ported), ``check_for_puzzling_nonmerge`` (4228 -- no puzzles), the
``dfeature`` terrain line (4229 + 4268-4287 -- ``describe_decor``'s
half is the plan's item-3 subset: the function exists and answers
None for the terrain the demo generates), the ice / altar-blind feel
arms (4236-4247 -- no ice), the ``can_reach_floor`` "But you can't
reach it!" tail (4261-4265 -- no swallowed / stuck state), the
doname_with_price shop suffix (4330 / 4358 -- the shop's ``bknown``;
the port's ``doname``), the cockatrice-corpse feels (4313-4324 /
4348-4363 -- no corpses) and the ``iflags.last_msg`` PLNMSG_ONE_ITEM_HERE
bookkeeping (4331 -- no repeated-suppression system).

The hazards are PLAN-PICKUP §5's named divergences (no bags-of-holding
explosions, no quantum cat, no ice boxes, no ``#tip``, no ``loot_mon``);
they have no pickup-side code to skip yet.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .engrave import E_BURN, E_DUST, E_ENGRAVE, E_ENGR_BLOOD, E_HEADSTONE, E_MARK
from .events import DiscoveryEvent, Event, MessageEvent
from .hacklib import is_blind
from .hacklib_inflection import an, makeplural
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
from . import wield as _wield
from . import weapon as _weapon
from .mondata import bigmonst, nolimbs, nohands, throws_rocks
from .objnam import The, doname, the, xname
from .objects import (
    FIRST_OBJECT,
    W_ACCESSORY,
    W_ARMS,
    W_ARMOR,
    W_QUIVER,
    W_SWAPWEP,
    W_WEP,
    ObjClass,
    ObjType,
    class_glyph,
)
from .rules import apply_damage, process_events
from .traps import t_at, trapname
from .types import (
    DamageType,
    Item,
    Monster,
    Pos,
    TerrainType,
    World,
    is_lava,
    is_pool,
)
from .worn import which_armor


def reset_justpicked(mon: Monster) -> None:
    """C: reset_justpicked (src/pickup.c 614-632): clear the just-picked
    flag on every object of the pack (C walks the ``olist`` chain; the
    port walks ``mon.inventory``).  Called right before a pickup starts
    (pickup.c 781 / 814 / 883), at the new-game reset (allmain.c 70) and
    through addinv's loot-reset flag (invent.c 1077-1080)."""
    for it in mon.inventory:
        it.pickup_prev = False


def count_justpicked(mon: Monster) -> int:
    """C: count_justpicked (src/pickup.c 634-645): how many items of the
    pack still carry the just-picked flag (the 'P' menu filter's count,
    query_category pickup.c 1287-1289)."""
    return sum(1 for it in mon.inventory if it.pickup_prev)


def find_justpicked(mon: Monster) -> Optional[Item]:
    """C: find_justpicked (src/pickup.c 647-657): the first just-picked
    object of the pack, or None (C's NULL) -- the one-item case's
    ``doname(find_justpicked(olist))`` (pickup.c 1441-1443)."""
    for it in mon.inventory:
        if it.pickup_prev:
            return it
    return None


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
    # C pickup.c 781 / 814 / 883: clear the pack's previous just-picked
    # flags right before the pickup (the new pickups set their own in
    # addinv, invent.c 1142)
    reset_justpicked(mon)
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

    The ``container`` parameter (C's own name; the bag the item comes
    out of) landed with phase C: ``adjust_wt`` is C's 1580 test (the
    correction only applies when the container is CARRIED -- a floor
    container's contents weigh nothing in the pack projection), and
    the correction rides 1598-1599 / 1627 / 1651-1652 through
    ``delta_cwt``.  ``telekinesis`` (C 1673's "acquire" verb) stays
    ``False`` in every call -- no telekinesis.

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
    from .mkobj import weight  # local import: mkobj imports invent

    # C 1580: adjust_wt -- the delta_cwt correction only applies when
    # the container is CARRIED (C's `carried(container)`)" a floor
    # container's contents are not part of the pack's projection
    adjust_wt = container is not None and container.carrier is not None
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
    if adjust_wt and container is not None:
        wt -= delta_cwt(world, container, item)  # C 1598-1599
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
        if not adjust_wt:
            qq = gold_capacity(iw, umoney)
            # ^ C's closed form answers how many the HEADROOM takes.
            # The C caller passes the pile's FULL quan (pickup.c 880:
            # `lcount = obj->quan`), so the 1637-1638 `qq > count` cap
            # is the pile's own size -- a 50-coin pile in a huge
            # headroom answers 50, and the split at 1880-1881
            # (`obj->quan != count`) is what keeps the rest on the
            # floor.  The port's lift_object passes item.quan the same
            # way.
        else:
            # C 1619-1634: the container-gold loop -- the 100-coin
            # steps with the delta_cwt correction per probe
            oow = 0
            qq = 50 - (umoney % 100) - 1
            if qq < 0:
                qq += 100
            while qq <= count:
                item.quan = qq
                item.owt = gold_wt(qq)
                ow = gold_wt(umoney + qq)
                ow -= delta_cwt(world, container, item)  # type: ignore[arg-type]
                if iw + ow >= 0:
                    break
                oow = ow
                qq += 100
            iw -= oow
            qq -= 100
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
            item.owt = weight(world, item)  # C 1650: the rewrite
            # delta_cwt reads obj->owt, so it must see the probe
            # weight (C's own order: weigh, THEN correct)
            ow = item.owt
            if adjust_wt and container is not None:
                ow -= delta_cwt(world, container, item)  # C 1651-1652
            if iw + ow >= 0:
                qq = probe - 1  # C 1655-1657
                break
            wt = iw + ow  # C 1655: the last failing round's wt
        item.quan = savequan
        item.owt = saveowt
    else:
        qq = 0  # there's only one, and we can't lift it (C 1659-1660)

    if qq > 0 and qq < count:
        # C 1665-1684: the partial line, with C's verb / where pair
        # (1668-1674): a container answers "carry ... in the <box>"
        if container is not None:
            where = f"in the {the(xname(world, container))}"
            verb = "carry"
        else:
            where = "lying here"
            verb = "lift"
        msg = (
            f"You can only {verb} "
            + ("one" if qq == 1 else "some")
            + f" of the {doname(world, item)} {where}."
        )
        return (qq, wt_before, wt, msg)
    if qq >= count and qq > 0:
        # the whole count lifts; C prints nothing (1685-1686)
        return (qq, wt_before, wt_after, "")

    # C 1689-1704: the total refusal.  C's where is "in the <box>"
    # with the "carry" verb for a container, "here" otherwise (1689-
    # 1690's shorter form); the port's floor lines keep their shape
    # ("here, but you cannot lift any more") because the floor is the
    # only caller today's tests pin.
    if container is not None:
        where = f"in the {the(xname(world, container))}"
        verb = "carry"
    else:
        where = "here"
        verb = "lift"
    if mon.inventory or umoney:
        if item.quan == 1:
            msg = (
                f"The {_noun(world, item)} is {where}, but you cannot {verb} any more."
            )
        else:
            msg = (
                f"The {makeplural(_noun(world, item))} are {where}, "
                f"but you cannot {verb} any more."
            )
    else:
        prefx = "It " if item.quan == 1 else "Even one "
        msg = f"{prefx}{_noun(world, item)} is too heavy for you to {verb}."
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


def lift_object(
    world: World,
    mon: Monster,
    item: Item,
    container: Optional[Item] = None,
    count: Optional[int] = None,
) -> Tuple[int, str]:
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

    # C 1740: the caller's cnt_p start value (the floor caller's is
    # the pile's quan; out_container passes C's `count = obj->quan`)
    requested = item.quan if count is None else count
    cnt, wt_before, wt_after, msg = carry_count(
        world, mon, item, requested, container=container
    )
    if cnt < 1:
        # C 1742-1743: `if (*cnt_p < 1L) result = -1` -- nothing
        # lifted; carry_count's message (or "" when the gold arm's
        # GOLD_CAPACITY answered 0 without a line) rides the refusal
        return (0, msg)
    count = cnt
    # C 1744-1757: the knapsack limit (the COIN_CLASS exception)
    if (
        item.oclass != int(ObjClass.COIN)
        and inv_cnt(mon) >= invlet_basic
        and merge_choice(mon.inventory, item) is None
    ):
        # C 1753-1756: " (except gold)" when a gold piece lies on the
        # square behind the refused item (C's nxtobj(obj, GOLD_PIECE,
        # obj->where == OBJ_FLOOR)) -- landed with phase F (Wave 40)
        suffix = ""
        if _nxt_gold_on_floor(world, item):
            suffix = " (except gold)"
        return (0, f"Your knapsack cannot accommodate any more items{suffix}.")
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


def _nxt_gold_on_floor(world: World, item: Item) -> bool:
    """C's ``nxtobj(obj, GOLD_PIECE, obj->where == OBJ_FLOOR)`` at
    lift_object's 1755: is there a gold piece lying on the same square
    as the refused item?  C walks the square's nexthere chain from the
    refused object (invent.c 1477-1491); the port's ``items_at`` order
    is the same chain, so the walk is the pile minus the refused item
    -- a gold piece anywhere on the square answers C's TRUE."""
    if item.pos is None:
        return False  # C's by_nobj FALSE arm: a container's contents
    return any(
        it is not item and it.oclass == int(ObjClass.COIN)
        for it in world.items_at(item.pos)
    )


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


# ============================================================
# The container group (phase C, Wave 37; C: src/pickup.c)
# ============================================================


def delta_cwt(world: World, container: Item, item: Item) -> int:
    """C: delta_cwt (src/pickup.c 1547-1570) -- the weight delta an
    object's move in or out of ``container`` makes to the pack.

    For an ordinary container the answer is the object's own weight.
    The bag-of-holding arm (the only one) temporarily removes the
    object and re-weighs the container -- the bag's BUC scaling
    (cursed doubles, blessed quarters, else halves, core.mkobj.
    weight) means the delta is NOT the object's own weight.  The C
    walks the obj chain to unlink the object; the port's containment
    is a list of ids, so the temporary removal is a pop / append --
    same computation, no graph."""
    from .mkobj import weight  # local import: mkobj imports invent

    if container.otyp != int(ObjType.BAG_OF_HOLDING):
        return item.owt
    owt = container.owt
    container.contents.remove(item.id)  # C: *prev = obj->nobj
    nwt = weight(world, container)
    container.contents.append(item.id)  # C: *prev = obj
    return owt - nwt


def container_at(world: World, pos: Pos, countem: bool = False) -> Optional[int]:
    """C: container_at (src/pickup.c 2027-2042) -- how many containers
    lie on a square (``countem`` False stops at the first).

    C returns the COUNT either way and its callers test it for truth;
    the port answers ``None`` for "none" and the count otherwise (the
    first container when ``countem`` is False), so a caller can act on
    the answer without a second scan.  ``pos`` is the square; phase D's
    ``doloot`` reads the hero's square and the eight neighbours through
    it (decision 6)."""
    containers = [
        it
        for it in world.items_at(pos)
        if it.otyp >= int(ObjType.LARGE_BOX) and it.otyp <= int(ObjType.BAG_OF_TRICKS)
    ]
    if not containers:
        return None
    return len(containers) if countem else 1


def able_to_loot(world: World, pos: Pos, looting: bool = True) -> Optional[str]:
    """C: able_to_loot (src/pickup.c 2044-2073) -- can the hero reach
    a square's contents to loot (or tip) them?  Returns the refusal
    line, or None when the square may be looted.

    The C arms, in order: the can_reach_floor gate (the swallowed /
    stuck / levitating / steed / Flying arms of engrave.c 188-215 --
    none reachable in the port, the named skip below), the pool / lava
    arm (verbatim; C's `looting || !Underwater` reduces to the looting
    half -- no underwater state), the nolimbs arm, and the free-hand
    arm (looting only).  The ``rider_cant_reach`` / steed-skill half
    is a named skip (no steed).  C's `t_at(x, y)` pit test reads the
    TRAP at the square; the port's trap table is keyed the same way
    (traps.t_at).

    The can_reach_floor named skip: no swallowed / stuck / levitation /
    steed state exists, and Flying is a per-actor flag the hero never
    carries, so the floor is always reachable -- the gate is C's
    TRUE for every state the port can represent.
    """
    # C 2052: can_reach_floor -- always TRUE here (named skip above)
    # C 2058-2063: the pool / lava arm
    if not world.map.in_bounds(pos):
        return None
    tile = world.map.tile_at(pos)
    if is_lava(tile.typ):
        liquid = "lava"
    elif is_pool(tile.typ):
        liquid = "water"
    else:
        liquid = None
    if liquid is not None:
        return f"You cannot loot things that are deep in the {liquid}."
    # C 2064-2066: the nolimbs arm
    mdata = world.hero.mdata
    if mdata is not None and nolimbs(mdata):
        return "Without limbs, you cannot loot anything."
    # C 2067-2070: the free-hand arm (looting only)
    if looting and not freehand(world):
        return "Without a free hand, you cannot loot anything."
    return None


def freehand(world: World) -> bool:
    """C: freehand (src/engrave.c 474-478) -- does the hero have a free
    hand?  C's test is ``!uwep || !welded(uwep) || (!bimanual(uwep) &&
    (!uarms || !uarms->cursed))``: an unwielded hand, an unwielded
    weapon, or a one-handed weapon with no cursed shield.  The port
    reads the same three through the slot scan (wield.welded,
    weapon.bimanual, worn.which_armor); C's `body_part(HAND)` is
    "hand" for the human hero."""
    hero = world.hero
    wep = which_armor(None, hero, W_WEP)
    if wep is None:
        return True
    if not _wield.welded(world, hero, wep):
        return True
    if _weapon.bimanual(wep):
        return False
    shield = which_armor(None, hero, W_ARMS)
    return shield is None or not shield.cursed


def u_handsy(world: World) -> Optional[str]:
    """C: u_handsy (src/pickup.c 2949-2960) -- the use_container gate:
    does the hero have a free hand to work a container with?  Returns
    the refusal line, or None.  C's nohands test reads the hero's form
    (always human here -- the polymorph arm is a named skip); the
    freehand half is engrave.c 474-478."""
    mdata = world.hero.mdata
    if mdata is not None and nohands(mdata):
        return "You have no hands!"
    if not freehand(world):
        return "You have no free hand."
    return None


def stash_ok(world: World, container: Item, item: Item) -> bool:
    """C: stash_ok (src/pickup.c 2963-2976) -- the put-in selection
    filter: may this object go into the container?  C's only test is
    ``ck_bag`` (pickup.c 2726-2730: a container other than the one
    being stashed into) -- C's GETOBJ_SUGGEST / EXCLUDE answers become
    the boolean the console's selection ladder reads.  C's "Possible
    extension" comment (downplay things too big to fit) is exactly
    in_container's too-big arm, which answers the refusal at put-in
    time instead."""
    return item is not container and item.id not in container.contents


def doloot(
    world: World,
    dx: int,
    dy: int,
    action: str,
    put_id: Optional[str] = None,
    rng=None,
) -> List[Event]:
    """C: doloot (src/pickup.c 2169-2178) -- the ``#loot`` entry, as a
    one-command port: the direction arrives with the command (C's
    getdir inside doloot_core, 2305-2307) and the action letter with
    it too (decision 5's console question), so C's two prompts are the
    front-ends' and this is C's own walk.

    C's ``gl.loot_reset_justpicked`` wrapper (2174 / 2176) is live as
    ``World.loot_reset_justpicked``: doloot arms it around the core and
    addinv consumes it (invent.c 1077-1080), so the first item added
    during the loot clears the pack's old just-picked flags.  Everything
    else is ``doloot_core`` (below); the multi-container menu
    (2241-2279) collapses per decision 5 -- the direction's square is
    looted with ONE ``do_loot_cont`` call, C's single-container arm
    (2281-2291).
    """
    world.loot_reset_justpicked = True
    events = doloot_core(world, dx, dy, action, put_id, rng)
    world.loot_reset_justpicked = False
    return events


def doloot_core(
    world: World,
    dx: int,
    dy: int,
    action: str,
    put_id: Optional[str] = None,
    rng=None,
) -> List[Event]:
    """C: doloot_core (src/pickup.c 2181-2353) -- loot a container on
    the floor, in a direction (pyhack's decision-6 shape: ``(dx, dy)``
    is the direction prompt's answer, (0, 0) is C's getdir SELF --
    the hero's own square, looted WITHOUT the reach gate).

    The C arms, in order:

    - ``check_capacity((char *) 0)`` (2198-2201, hack.c 4399-4409):
      "You can't do that while carrying so much stuff." (C's
      ``You_cant`` prefix) at EXT_ENCUMBER or over.  C's ``Confusion``
      block (2206-2213 -- ``rn2(6)`` + ``reverse_loot``, then ``rn2(2)``
      and "Being confused, you find nothing to loot.") is a named
      skip: no confusion state exists, and ``reverse_loot`` (2356-2435)
      is the confused-hero minigame it would need.
    - ``nohands(gy.youmonst.data)`` (2202-2205): "You have no hands!"
      (NOT ``body_part(HAND)`` -- C's own comment; the human hero
      always passes).
    - the hero's own square first (C's ``cc`` starts at ``u.ux/u.uy``,
      2214 / 2220-2221): the ``able_to_loot`` gate (2224-2225) then
      every container on the square through ``do_loot_cont``.
    - ``mon_beside`` + the direction prompt (2303-2351): the direction
      arrives with the command, so the square is ``(ux+dx, uy+dy)``;
      ``(0, 0)`` (C's getdir SELF) is the underfoot re-look (2308-
      2310) and skips the gate.  A non-self square runs the same
      ``able_to_loot`` reach gate (C's 2224, reached through the
      underfoot re-look); the "You have to be at a container to loot
      it." refusal (2339) and the "don't find anything there to loot." /
      "...here to loot." lines (2342-2345, the "t" / "else" ladders
      spelled out) close the arms.

    The named skips: the ``menu_requested`` / ``lootmon`` menu half
    (2217-2218 / 2302-2321 -- ``loot_mon`` needs a monster's pack,
    §5.4), the ``IS_GRAVE`` arm (2295-2297 -- grave digging is
    PLAN-MAKEMON's), the blind cockatrice-corpse feel (2227-2239 --
    no corpses), the multi-container menu (2241-2279) and the
    Confusion arms (2206-2213).  C's ``c`` / ``timepassed``
    bookkeeping collapses: the port answers ONE square per command.
    """
    # C 2198-2201: check_capacity((char *) 0) -- the You_cant form
    # (hack.c 4399-4409: near_capacity() >= EXT_ENCUMBER)
    if near_capacity(world.hero) >= EXT_ENCUMBER:
        return [MessageEvent("You can't do that while carrying so much stuff.")]
    # C 2202-2205: nohands(gy.youmonst.data) -- NOT body_part(HAND)
    refusal = u_handsy(world)
    if refusal is not None:
        return [MessageEvent(refusal)]
    hero = world.hero
    hx, hy = hero.pos
    pos = (hx + dx, hy + dy)
    # C 2224-2225: the reach gate -- C reaches it on the hero's own
    # square through the underfoot re-look (2308-2310: getdir SELF
    # jumps straight back to lootcont); (0, 0) skips it, every other
    # square runs it
    if (dx, dy) != (0, 0):
        reach = able_to_loot(world, pos)
        if reach is not None:
            return [MessageEvent(reach)]
    num_conts = container_at(world, pos, countem=True)  # C 2221
    if num_conts is not None and num_conts > 0:
        boxes = _floor_containers(world, pos)
        # C 2281-2291's single-container arm, run once for the square's
        # first container (the menu multi arm, 2241-2279, is the
        # decision-5 collapse)
        return do_loot_cont(world, boxes[0], 1, 1, action, put_id, rng)
    # C 2333-2345: the refusals.  The monster-in-the-way arm
    # (2334-2337) is a named skip (loot_mon, §5.4); the "t" of C's
    # 2344 ladder is the non-underfoot answer's "there"
    if (dx, dy) != (0, 0):
        return [MessageEvent("You have to be at a container to loot it.")]
    return [MessageEvent("You don't find anything here to loot.")]


def do_loot_cont(
    world: World,
    container: Item,
    cindex: int,
    ccount: int,
    action: str = "l",
    put_id: Optional[str] = None,
    rng=None,
) -> List[Event]:
    """C: do_loot_cont (src/pickup.c 2091-2166) -- one floor
    container's loot: the gates, then ``use_container``.

    ``cindex`` / ``ccount`` are C's menu positions; the port keeps
    them for C's own ``cindex < ccount`` truth (C's
    ``more_containers`` argument to use_container, which the port's
    collapsed menu does not read -- decision 5).  ``rng`` feeds the
    bag-of-tricks bite's rnd(10) only -- an ordinary container
    looting is draw-free.

    The arms, in C's order: the ``lknown`` ladder (2101-2113 -- a
    KNOWN box is "The chest is locked." -- C's ``Tobjnam(obj, \"are\")``
    renders "The chest is locked." through its plural verb -- and an
    unknown one "Hmmm, it turns out to be locked."; C's ``lknown``
    write (2114) has no ported field (no identification system), so
    the two shapes are pinned through ``cknown``, the container's own
    knowledge flag -- the look-inside writer -- and the
    ``flags.autounlock`` arm (2116-2149) is a named skip: no
    autounlock option), the ``lknown`` write for the unlocked path
    (2152, likewise) and the BAG_OF_TRICKS bite (2154-2164): the two
    lines verbatim, the ``rnd(10)`` physical hit (C's
    ``Maybe_Half_Phys`` half is a life-tube / poly arm with no
    ported form) as ``apply_damage``'s message=False form (the bite
    line is emitted verbatim, the mutation goes through the choke
    point) plus the ``makeknown(BAG_OF_TRICKS)`` discovery (the
    DiscoveryEvent choke point); C's ``ga.abort_looting`` (2162)
    collapses -- the port loots ONE container per command.  Then
    ``use_container`` (2165).
    """
    if container.olocked:
        # C 2110-2113: the lknown ladder, read through cknown (the
        # port's container-knowledge flag, the look_inside writer)
        if container.cknown:
            # C's Tobjnam(obj, "are"): the verb agrees with the
            # xname's plurality, the article is The()'s
            return [MessageEvent(f"{The(xname(world, container))} is locked.")]
        return [
            MessageEvent(
                f"Hmmm, {the(xname(world, container))} turns out to be locked."
            )
        ]
    if container.otyp == int(ObjType.BAG_OF_TRICKS):
        # C 2157-2163: the bite (the rnd(10) die is spent at C's site)
        if rng is None:
            raise TypeError("the bag-of-tricks bite needs an rng (C's rnd(10))")
        return _bag_of_tricks_bite(world, container, rng)
    return use_container(world, world.hero, container, action, put_id)


def _bag_of_tricks_bite(world: World, container: Item, rng) -> List[Event]:
    """C 2157-2163: the bag-of-tricks bite -- the two lines verbatim,
    the rnd(10) physical hit (the apply_damage message=False form; C's
    Maybe_Half_Phys / KILLED_BY_AN arms are the life-tube's), and the
    makeknown(BAG_OF_TRICKS) discovery through the choke point."""
    # C's rnd(10) is the FULL physical damage: losehp subtracts no AC
    # (C 2160; Maybe_Half_Phys is the life-tube / poly arm).  The port
    # passes it to apply_damage verbatim.
    damage = int(rng.randint(1, 10))
    events: List[Event] = [
        MessageEvent(f"You carefully open {the(xname(world, container))}..."),
        MessageEvent("It develops a huge set of teeth and bites you!"),
    ]
    events += apply_damage(
        world,
        world.hero.id,
        damage,
        DamageType.MELEE,
        "carnivorous bag",
        message=False,
    )
    process_events(
        world,
        [DiscoveryEvent(otyp=int(ObjType.BAG_OF_TRICKS), mark_known=True)],
        rng,
    )
    return events


def _floor_containers(world: World, pos: Pos) -> List[Item]:
    """The containers lying on ``pos`` (C's ``Is_container`` chain
    walk, 2253-2261 / 2281-2291).  ``container_at`` answers C's
    ``num_conts`` COUNT; the caller needs the items themselves."""
    from .mkobj import is_container  # local import: mkobj imports invent

    return [it for it in world.items_at(pos) if is_container(it)]


def in_container(
    world: World, mon: Monster, container: Item, item: Item
) -> List[Event]:
    """C: in_container (src/pickup.c 2564-2719) -- PUT one object into
    a container.  Returns C's result as events: the refusal line (C's
    0 / -1) or the "You put the X into the Y." line (C's 1).

    The refusal arms, in C's order: the ball / chain (no chain --
    named skip), the container itself ("an interesting topological
    exercise"), the worn armor / accessory, the cursed loadstone (C's
    set_bknown has no belief system; the line stays), the four
    never-confined invocation tools (the Amulet of Yendor, the
    Candelabrum, the Bell, the Book of the Dead), the leashed pet (no
    leash -- named skip), the wielded weapon (the welded refusal via
    wield.weldmsg; an unwielded one is setuwep(None) first), the
    wielded alternate / quivered weapon (both unwielded).  The
    fatal_corpse_mistake prompt (2619) and the shop / Icebox /
    bag-of-holding arms (2633-2701) are the module docstring's named
    skips.

    The too-big arm (2622-2629): boxes, boulders and big statues do
    not fit any container (C's Is_box / BOULDER / bigmonst-statue
    tests).  Then freeinv (the pack half -- C's obj_extract_self is
    the where-state the port derives), the "You put ..." line (C
    2703-2705, BEFORE the insert), add_to_container (the container
    half, whose merge absorbs a compatible stack), and the container's
    owt is re-stamped (C 2711; add_to_container already does it, the
    line stays for C's order).  C's bot() (2717) is the port's
    per-turn render."""
    if item is container:
        return [MessageEvent("That would be an interesting topological exercise.")]
    if item.owornmask & (W_ARMOR | W_ACCESSORY):
        # C 2580-2583: Norep("You cannot %s %s you are wearing.",
        # something) -- `something` is c_common_strings' "it"
        return [MessageEvent("You cannot stash it you are wearing.")]
    if item.otyp == int(ObjType.LOADSTONE) and item.cursed:
        # C 2584-2587: pline_The("stone%s won't leave your person.",
        # plur(obj->quan))
        stones = "stones" if item.quan != 1 else "stone"
        return [MessageEvent(f"The {stones} won't leave your person.")]
    if item.otyp in (
        int(ObjType.AMULET_OF_YENDOR),
        int(ObjType.CANDELABRUM_OF_INVOCATION),
        int(ObjType.BELL_OF_OPENING),
        int(ObjType.SPE_BOOK_OF_THE_DEAD),
    ):
        return [
            MessageEvent(
                f"{The(xname(world, item))} cannot be confined in such trappings."
            )
        ]
    # C 2601-2617: the wielded-weapon arms
    wep = which_armor(None, mon, W_WEP)
    if item is wep:
        if _wield.welded(world, mon, item):
            return _wield.weldmsg(world, mon, item)
        _wield.setuwep(world, mon, None)
    elif item.owornmask & W_SWAPWEP:
        _wield.setuswapwep(world, mon, None)
    elif item.owornmask & W_QUIVER:
        _wield.setuqwep(world, mon, None)
    # C 2622-2629: the too-big-to-fit arm
    if _is_too_big_to_fit(world, item):
        return [
            MessageEvent(
                f"You cannot fit {the(xname(world, item))} into "
                f"{the(xname(world, container))}."
            )
        ]
    # C 2631: freeinv (the pack half) -- the item is out of the pack
    # and not yet anywhere (C: obj_extract_self); add_to_container is
    # the container half (C 2710).  C's snuff_lit / shop / Icebox /
    # bag-explosion arms (2633-2701) are the named skips.
    _free_from_pack(world, mon, item)
    # C 2703-2705: the line, BEFORE the insert -- and C's doname reads
    # the object's OWN quan (C 2710's add_to_container may merge the
    # object into a stack already in the container, and the line names
    # what was put in, not the survivor: the pickup line's contract).
    line = MessageEvent(
        f"You put {doname(world, item)} into {the(xname(world, container))}."
    )
    from .mkobj import add_to_container  # local import: cycle

    add_to_container(world, container, item)  # C 2710-2711 (the owt
    # re-stamp is inside add_to_container, as in C's weight call)
    return [line]


def out_container(
    world: World, mon: Monster, container: Item, item: Item
) -> List[Event]:
    """C: out_container (src/pickup.c 2733-2784) -- TAKE one object out
    of a container into the pack.  Returns C's result as events: the
    refusal line (C's 0 / -1) or the "You pick up the X." line (C's 1,
    via pickup_prinv's "removing" verb -- the port's sentence shape).

    The C order: the gold re-weigh (2744-2746), the artifact touch (no
    artifacts -- named skip), fatal_corpse_mistake (named skip), the
    container-aware ``lift_object`` (2754-2756 -- carry_count's
    delta_cwt correction, the "in the <box>" messages; C's
    `count = obj->quan` start, so a whole stack lifts or the lift
    answers how much fits), the partial split (2758-2759, LOADSTONE
    exempt), obj_extract_self + the container re-weigh (2761-2763),
    the shop billing + pick_pick (named skips), addinv (2777) and the
    pickup line (2778).  C's bot() for gold (2780-2782) is the port's
    per-turn render."""
    from .mkobj import splitobj, weight  # local import: mkobj imports invent

    is_gold = item.oclass == int(ObjClass.COIN)
    if is_gold:
        item.owt = weight(world, item)  # C 2744-2746
    # C 2754: `count = obj->quan`, then the lift writes the liftable
    # count through C's cnt_p out-parameter (the port's tuple)
    count = item.quan
    lifted, msg = lift_object(world, mon, item, container=container, count=count)
    if lifted < 1:
        return [MessageEvent(msg)] if msg else []
    count = lifted
    # C 2758-2759: the partial split (LOADSTONE exempt)
    if item.quan != count and item.otyp != int(ObjType.LOADSTONE):
        item = splitobj(world, item, count)
    # C 2761-2763: obj_extract_self + the container re-weigh.  The
    # port's extraction is "leave the parent's contents" (the
    # where-state is derived); addinv below re-asserts the pack half.
    if item.id in container.contents:
        container.contents.remove(item.id)
    container.owt = weight(world, container)
    # C 2777: addinv (the pack half; the merge absorbs a stack)
    survivor = addinv(world, mon.id, item)
    # C 2778: pickup_prinv(otmp, count, "removing") -- the port's
    # sentence shape names the survivor (the pickup line's contract)
    line = MessageEvent(f"You pick up the {xname(world, survivor)}.")
    return [line]


def _is_too_big_to_fit(world: World, item: Item) -> bool:
    """C: in_container's too-big arm (2622-2629) -- boxes, boulders and
    big statues fit no container.  C's Is_box is LARGE_BOX / CHEST;
    the big-statue test reads the corpsenm's size (bigmonst)."""
    from .mkobj import is_container  # local import: cycle

    if is_container(item) or item.otyp == int(ObjType.BOULDER):
        return True
    if item.otyp == int(ObjType.STATUE):
        from .monst import MONS
        from .monst_defs import LOW_PM, NUMMONS

        cm = item.corpsenm
        if LOW_PM <= cm < NUMMONS:
            ptr = MONS[cm]
            return ptr is not None and bigmonst(ptr)
    return False


def _free_from_pack(world: World, mon: Monster, item: Item) -> None:
    """The pack half of in_container's freeinv (C 2631): unlink the
    item from the carrier's pack WITHOUT placing it anywhere (C's
    obj_extract_self; the port's freeinv composes the unlink with the
    drop's place_object, so the extract is the unlink alone).  The
    item is free the moment this returns -- add_to_container is the
    container half (C's order)."""
    mon.inventory = [i for i in mon.inventory if i.id != item.id]
    item.carrier = None
    item.pos = None
    world.items[item.id] = item


def look_inside(world: World, container: Item, identified: bool = False) -> List[str]:
    """C: container_contents (src/end.c 1597-1673) -- the look-inside
    listing, and the ``cknown`` writer (C 1609-1614: looking at the
    contents makes them known).  Returns the lines: the "Contents of
    the <box>:" heading and one ``doname`` line per item.

    The identified half's discover_object / bknown / rknown writes
    (1643-1649) are C's; the port's ``identified`` marks each child
    seen (the dknown / known half -- the type-table bookkeeping is the
    DiscoveryEvent choke point's, and a look-inside is not a discovery).
    C's sortloot order (1636-1641) and the Schroedinger's-cat arm
    (1628 / 1654-1656) are not ported (the §5.3 divergence: no quantum
    cat); the port lists the contents in insertion order -- the same
    set.  An empty container answers C's "<box> is empty." (1665-
    1667) WITHOUT setting cknown (C's reportempty path never reaches
    the 1610 write -- an empty box taught nothing).
    """
    lines: List[str] = []
    if not container.contents:
        lines.append(f"{The(_simple_name(container))} is empty.")
        return lines
    if not container.cknown:
        container.cknown = True  # C 1610: we're looking at the contents
    lines.append(f"Contents of {the(xname(world, container))}:")
    for child_id in container.contents:
        child = world.items.get(child_id)
        if child is None:
            continue
        if identified:
            child.dknown = True  # C 1645 (observe_object unnecessary)
            child.known = True  # C 1646 (the bknown / rknown half)
        lines.append(f"  {doname(world, child)}")
    return lines


def _demo_world() -> World:
    """A throwaway World for the name-only ``xname`` read of
    ``_simple_name`` (the otyp-0 path never reaches it; a real-otyp
    item's xname reads the object tables, not the world's map)."""
    from .types import Map, Tile, TerrainType

    return World(map=Map([[Tile(typ=TerrainType.ROOM)]]))


def _simple_name(item: Item) -> str:
    """The shortest description of an object (C's simpleonames /
    Ysimple_name2): the stored name for a hand-built item, the table
    name otherwise.  C's thesimpleoname reads this through the(xname)
    for the empty-container line."""
    return item.name if item.otyp == 0 else xname(_demo_world(), item)


def use_container(
    world: World,
    mon: Monster,
    container: Item,
    action: str,
    put_id: Optional[str] = None,
) -> List[Event]:
    """C: use_container (src/pickup.c 2978-3233) -- the container
    dispatcher, collapsed to C's three answers (PLAN-PICKUP decision 5:
    the console asks take-out / put-in / look, the core selects).

    ``action`` is C's menu letter: ``"o"`` (take out, C's menu_loot
    FALSE arm), ``"i"`` (put in, C's menu_loot TRUE arm) or ``"l"``
    (look inside, C's container_contents call, 3126-3129).  C's
    do-both / reversed / stash-one / next-container / quit arms (the
    menu's 'b' / 'r' / 's' / 'n' / 'q') have no widget here and are
    the decision-5 divergence; the console composes them as separate
    commands.

    The C order: the u_handsy gate (2995-2996), the locked refusal
    (3003-3007 -- C's "must put it down to unlock" needs the held /
    floor distinction; the port's container is carried, so the line
    is the carried form), the otrapped chest-trap arm (named skip, no
    chest_trap), then the action.  The "take out" arm empties the
    container's contents into the pack one item at a time (C's
    menu_loot's query_objlist selection, here the whole contents --
    the console's per-item selection is the decision-5 collapse);
    "put in" stashes ``item_id`` (C's getobj answer) through
    in_container; "look" lists through look_inside.  C's used /
    cknown bookkeeping (3145-3224) rides the arms."""
    # C 2995-2996: the u_handsy gate
    refusal = u_handsy(world)
    if refusal is not None:
        return [MessageEvent(refusal)]
    # C 3003-3007: the locked refusal (the carried form)
    if container.olocked:
        return [MessageEvent(f"The {container.name} is locked.")]
    # C 3022: gc.current_container = obj (the port's `container`
    # parameter IS C's current_container -- no global needed)

    if action == "l":
        # C 3126-3129: look inside (sets cknown through look_inside)
        return [MessageEvent(line) for line in look_inside(world, container)]
    if action == "i":
        # C 3174-3193: put in -- the getobj answer (put_id) stashed
        # through in_container.  C's inokay test (3045-3046: the pack
        # has anything other than the container itself) is the
        # console's "don't have anything to put in" answer.
        if put_id is None:
            return [MessageEvent("You don't have anything to put in.")]
        item = world.items.get(put_id)
        if item is None or item.carrier != mon.id:
            return [MessageEvent("You don't have that.")]
        if not stash_ok(world, container, item):
            return [MessageEvent("You cannot put that in there.")]
        return in_container(world, mon, container, item)
    if action == "o":
        # C 3143-3162: take out.  C's outokay test (3048: Has_contents)
        # is the empty-container message; the port takes the WHOLE
        # contents (the decision-5 collapse of menu_loot's selection).
        if not container.contents:
            return [MessageEvent(f"{_simple_name(container)} is empty.")]
        events: List[Event] = []
        # a SNAPSHOT: out_container's addinv may merge / move items
        for child_id in list(container.contents):
            child = world.items.get(child_id)
            if child is None or child.id not in container.contents:
                continue  # merged away mid-walk (defensive)
            events += out_container(world, mon, container, child)
        return events
    return []


# ============================================================
# The look_here group (phase E, Wave 39; C: src/invent.c + src/pickup.c)
# ============================================================

# C: flags.pile_limit (the default 5 -- "if there are many objects
# (pile_limit or more), don't show them unless obj_cnt is 0"; a value
# of 0 means "never skip").  The port keeps C's default as a module
# constant (the option system is options.c's, unported -- an options
# wave would move it to a World / flags field); PLAN-PICKUP phase E's
# `:` command answers the whole pile regardless (C's dolook passes
# obj_cnt 0, which suppresses the skip at C's own 4168 test).
PILE_LIMIT = 5


def look_here(world: World, obj_cnt: int = 0, picked_some: bool = False) -> List[Event]:
    """C: look_here (src/invent.c 4149-4367) -- the "what is here?"
    report: "You see here a scroll of teleportation.", "There are
    several items here.", the blind "You try to feel what is lying
    here on the floor." / "You feel what is here." shapes.

    ``obj_cnt`` is C's own argument (>0 means the autopickup walk is in
    progress; ``dolook`` and ``check_here`` pass the pile's count).
    The port's arms, in C's order:

    - the engulfer's-stomach arm (4169-4208) is a named skip (no
      swallow); C's ``u.uswallow`` is False for every state the port
      can represent.
    - the pile-limit skip (4166-4168): ``pile_limit > 0 && obj_cnt >=
      pile_limit`` collapses the listing to C's count line (4300-4312:
      "There is another / an object here.", "There are two / a few /
      several / many objects here.").  C's cockatrice-corpse tail of
      that arm (4313-4324) is a named skip (no corpses).
    - the trap head (4217-4225): an UNSEEN trap on the square is named
      ("There is a trap door here."); C's gas-region half (4210-4216)
      is a named skip (no regions).
    - the blind feel line (4233-4260's plain arm): the port has no
      air / water levels and no can_reach_floor state, so C's drift /
      "beneath you" arms are named skips and the feel line is always
      the "lying here on the <surface>" one.
    - the no-object tail (4289-4297): the engraving is read and, unless
      blind or the dfeature already spoke, "You see no objects here."
      (the dfeature arm is the phase E item-3 subset -- None for the
      demo's terrain, so C's ``!dfeature`` always holds).
    - the single object (4325-4333): "You see here <doname>." --
      C's ``doname_with_price``; the shop price suffix is a named skip
      (no bknown), so the port's ``doname`` IS the name.
    - the multi-object listing (4334-4364): C's NHW_MENU becomes the
      port's per-line events -- the heading "Things that are here:"
      (C's "Other things" only with ``picked_some``; "you feel" only
      blind) and one ``doname`` line per item.

    ``describe_decor``'s dfeature line (4229 + 4268-4287) and the
    ``iflags.prev_decor`` bookkeeping are the module docstring's named
    skips; ``check_here`` below carries the plan's item-3 subset.
    """
    hero = world.hero
    blind = is_blind(hero)
    verb = "feel" if blind else "see"
    pile = world.items_at(hero.pos)
    # C 4166-4168: the pile-limit skip, verbatim (`pile_limit > 0 &&
    # obj_cnt >= pile_limit`).  C's dolook passes obj_cnt 0, which no
    # positive pile_limit reaches, so the explicit look lists the whole
    # pile -- C's own "including all objects" comment.
    skip_objects = PILE_LIMIT > 0 and obj_cnt >= PILE_LIMIT
    events: List[Event] = []
    # C 4217-4225: the trap head -- an unseen trap underfoot is named
    # (the region half is a named skip, no gas clouds)
    trap = t_at(world, hero.pos)
    if not skip_objects and trap is not None and not trap.seen:
        events.append(MessageEvent(f"There is {an(trapname(trap.trap_type))} here."))
    if blind:
        # C 4250-4256's plain arm: the surface the hero feels along.
        # C's altar (4236-4238) / ice (4239-4247) arms and the drift /
        # "beneath you" halves are named skips (no ice, no air / water
        # levels, the altar dfeature never fires)
        from .throw import surface  # local import: throw is the surface's owner

        events.append(
            MessageEvent(
                f"You try to feel what is lying here on the {surface(world.map.tile_at(hero.pos).typ)}."
            )
        )
    if (
        not pile
        or is_lava(world.map.tile_at(hero.pos).typ)
        or (is_pool(world.map.tile_at(hero.pos).typ))  # C 4289-4290: no Underwater
    ):
        # C 4291-4296: the no-object tail, in C's order -- the engraving
        # read FIRST (4293), the "no objects" line after it (4294-4295).
        # C's gate is `!skip_objects && (Blind || !dfeature)`; the
        # dfeature line is a named skip (always None), so `!dfeature`
        # always holds and the gate reduces to `!skip_objects`
        events += read_engr(world, hero.pos)
        if not skip_objects:
            events.append(MessageEvent(f"You {verb} no objects here."))
        return events
    # we know there is something here (C 4298)
    if skip_objects:
        # C 4300-4312: the count line (the corpse tail is a named skip)
        if obj_cnt == 1 and pile[0].quan == 1:
            events.append(
                MessageEvent(
                    "There is " + ("another" if picked_some else "an") + " object here."
                )
            )
        else:
            # C 4306-4312: the word ladder and the " more" suffix
            word = (
                "two"
                if obj_cnt == 2
                else "a few" if obj_cnt < 5 else "several" if obj_cnt < 10 else "many"
            )
            events.append(
                MessageEvent(
                    f"There are {word}{'' if not picked_some else ' more'} "
                    "objects here."
                )
            )
        events += read_engr(world, hero.pos)
        return events
    if len(pile) == 1:
        # C 4325-4333: the single object.  C prints doname_with_price;
        # the port's doname IS the name (the shop suffix is a skip)
        events += read_engr(world, hero.pos)
        events.append(MessageEvent(f"You {verb} here {doname(world, pile[0])}."))
        return events
    # C 4334-4364: the listing -- C's NHW_MENU becomes the port's
    # lines.  C's arm reads the engraving AFTER the menu (4364, past
    # the display_nhwindow at 4360), so the engraving lines trail the
    # listing here too
    heading = "Other things" if picked_some else "Things"
    events.append(
        MessageEvent(f"{heading} that {'you feel' if blind else 'are'} here:")
    )
    for item in pile:
        events.append(MessageEvent(doname(world, item)))
    events += read_engr(world, hero.pos)
    return events


def read_engr(world: World, pos: Pos) -> List[Event]:
    """C: read_engr_at (src/engrave.c 319-406) -- the engraving under
    the hero's feet, read aloud.  Returns C's lines (the sensing line
    plus the "You read the words: \"...\"." tail) or nothing.

    The port's minimal engraving model (one text copy, no wear, no
    eread flag -- core.engrave's docstring) means C's remembered /
    pristine bookkeeping (399-401) and the punctuation-skip test
    (389-396) have no state to read; the port always appends the
    period (C's elen < 2 arm, the common case for the demo's signs).
    C's ``nomul(0)`` run-stop (402-403) is the port's per-turn render.
    """
    tile = world.map.tile_at(pos)
    engr = tile.engr
    if engr is None or not engr.text:
        return []
    blind = is_blind(world.hero)
    surface_name = (
        "ice" if tile.typ == TerrainType.ICE else "dust"
    )  # C 334's is_ice arm (no ice: dust)
    events: List[Event] = []
    if engr.type == E_DUST:
        if not blind:
            events.append(
                MessageEvent(f"Something is written here in the {surface_name}.")
            )
    elif engr.type in (E_ENGRAVE, E_HEADSTONE):
        # C 337-342: the can_reach_floor guard is C's TRUE here (no
        # swallowed / stuck state), so a blind hero still senses it
        events.append(
            MessageEvent(
                f"Something is engraved here on the " f"{_surface_of(world, pos)}."
            )
        )
    elif engr.type == E_BURN:
        events.append(
            MessageEvent(
                f"Some text has been {'melted' if tile.typ == TerrainType.ICE else 'burned'} "
                f"into the {_surface_of(world, pos)} here."
            )
        )
    elif engr.type == E_MARK:
        if not blind:
            events.append(
                MessageEvent(
                    f"There's some graffiti on the {_surface_of(world, pos)} here."
                )
            )
    elif engr.type == E_ENGR_BLOOD:
        if not blind:
            events.append(MessageEvent("You see a message scrawled in blood here."))
    else:
        # C's impossible() arm (367-369): the port has no engraving
        # types beyond E_HEADSTONE
        events.append(MessageEvent("Something is written here in a very strange way."))
    if events:
        # C 397: the words themselves (C's endpunct rule reduces to
        # the period -- the minimal model keeps no pristine copy)
        events.append(
            MessageEvent(
                f"You {'feel the words' if blind else 'read'}: \"{engr.text}\"."
            )
        )
    return events


def _surface_of(world: World, pos: Pos) -> str:
    """C's ``surface(x, y)`` (engrave.c 322's eloc), through the port's
    throw.surface (the C surface() port, dungeon.c 1760-1799)."""
    from .throw import surface  # local import: throw is the surface's owner

    return surface(world.map.tile_at(pos).typ)


def dolook(world: World) -> List[Event]:
    """C: dolook (src/invent.c 4370-4383) -- the ``:`` command: look at
    what is here, INCLUDING all objects (C's obj_cnt 0 suppresses the
    pile-limit skip at look_here's own 4168 test -- C's comment: "an
    explicit look ... including all objects").  C's msgtype suppression
    around the call (4378 / 4381) is the port's per-turn render."""
    return look_here(world, 0)


# ============================================================
# The autopickup group (phase F, Wave 40; C: src/pickup.c)
# ============================================================


def autopick_testobj(world: World, item: Item, calc_costly: bool = False) -> bool:
    """C: autopick_testobj (src/pickup.c 929-965) -- does this object
    match ``flags.pickup_types``?

    The arms that survive the port, in C's order:

    - the shop-costly gate (936-940): an unpaid item on a costly_spot
      that is not ``no_charge`` is never auto-picked.  C caches the
      costly_spot answer in a ``static boolean costly``, computed once
      per autopickup through the ``calc_costly`` parameter; the port
      keeps the parameter and the caller's once-per-walk discipline
      (``autopick`` passes it TRUE for the first item only).
    - the ``pickup_thrown`` / ``pickup_stolen`` / ``nopick_dropped`` /
      ``LOST_EXPLODING`` arms (942-950): every object the port creates
      is LOST_NONE (no thrown / stolen / dropped / exploding history
      exists yet -- a named skip until the drop / theft waves), so the
      arms never fire and are dropped.
    - the ``pickup_types`` match (953): ``!*otypes ||
      strchr(otypes, def_oc_syms[oclass].sym)`` -- the class glyph in
      the string (``"$"`` gold, ``"$?!"`` gold + potions + scrolls,
      the empty string "all"), through objects.class_glyph.
    - ``check_autopickup_exceptions`` (955-961): the ``.nethackrc``
      AUTOPICKUP_EXCEPTION list is options.c's (unported, §5.5) --
      a named skip; nothing matches, so ``pickit`` stands.
    """
    # C 933-940: the costly_spot gate (C's static cache is the caller's
    # calc_costly discipline -- the answer is the square's, and every
    # object of the walk lies on the same square)
    costly = False
    if calc_costly and item.pos is not None:
        from .shk import costly_spot  # local import: cycle (shk -> pickup)

        x, y = item.pos
        costly = costly_spot(world, x, y)
    if costly and not item.no_charge:
        return False
    # C 953: the pickup_types match (empty string = all types)
    otypes = world.pickup_types
    if not otypes:
        return True
    return class_glyph(item.oclass) in otypes


def autopick(world: World, pile: List[Item]) -> List[Item]:
    """C: autopick (src/pickup.c 974-1003) -- the eligible subset of a
    square's pile, in C's own shape.

    C walks the chain TWICE: once to count the eligible objects
    (``check_costly`` TRUE on the first -- the costly_spot answer is
    computed once per autopickup), once to collect them into the menu
    list.  The port collapses the two walks into one pass over a
    SNAPSHOT (the §6 discipline -- the caller's take loop moves items;
    this function only reads), keeping C's once-per-walk ``costly``
    computation (the parameter rides the first item only).

    The returned items are C's ``menu_item`` list (C's ``pi[n].count``
    is ``curr->quan``, 1000 -- the port's take loop passes the pile's
    own quan through ``_pick_one``, the same shape).
    """
    selected: List[Item] = []
    first = True
    for item in list(pile):  # the snapshot (§6)
        if item.pos is None:
            continue  # merged away mid-walk (defensive)
        if autopick_testobj(world, item, calc_costly=first):
            selected.append(item)
        first = False  # C 995: only need to check once per autopickup
    return selected


def after_hero_move(world: World, rng) -> List[Event]:
    """C: spoteffects' after-a-move pickup half -- ``pickup(1)``
    (hack.c 3381), the body of step's move hook, plus C's own
    ``check_here(n_picked > 0)`` tail (pickup.c 903-904).

    The C order, exactly:

    - the gates (695-703): the autopickup-with-nothing-here arm
      (``nopick || !OBJ_AT || (is_pool && !Underwater) || is_lava``)
      reads the engraving and returns 0 -- C's return SKIPS the
      903-904 tail, so the engraving IS the look and ``check_here``
      does not ride on top of it.  C's ``svc.context.nopick`` has no
      ported form (no nopick-move state) and its
      ``is_pool && !Underwater`` reduces to the plain pool test (no
      underwater state).
    - the disabled gate (724-731): ``autopickup && !flags.pickup``
      (the port's ``World.autopickup``) runs ``check_here(FALSE)`` and
      returns -- the disabled hero still gets the look; the
      unconscious / multi / notake / can_reach_floor / levinv gates are
      named skips (no states).
    - the take loop (819-830): each eligible object through
      ``pickup_object`` (the port's ``_pick_one``, C's
      ``count = curr->quan``), C breaking the loop on a refusal
      (``res < 0``).
    - the tail (903-904): ``check_here(n_picked > 0)`` -- C's
      ``picked_some`` flag switches look_here's "an" / "another" and
      the " more" suffix when something was taken.
    """
    hero = world.hero
    pos = hero.pos
    tile = world.map.tile_at(pos)
    if not world.items_at(pos) or is_pool(tile.typ) or is_lava(tile.typ):
        # C 697-703: nothing to pick, or the square is a pool / lava --
        # the engraving is the whole answer (C's early return skips the
        # check_here tail)
        return read_engr(world, pos)
    if not world.autopickup:
        # C 724-731: flags.pickup off -- the look still happens, the
        # grab does not
        return check_here(world)
    selected = autopick(world, world.items_at(pos))
    events: List[Event] = []
    n_picked = 0
    for item in selected:
        if item.pos is None:
            continue  # merged away mid-walk (defensive)
        events += _pick_one(world, hero, item, rng)
        if item.pos is not None:
            # C 824-826: pickup_object answered < 0 (a refusal -- the
            # port's _pick_one leaves the item on the floor and returns
            # its refusal line) -- C breaks the loop
            break
        n_picked += 1
    # C 903-904: the autopickup tail -- the look of what is left
    events += check_here(world, n_picked > 0)
    return events


def check_here(world: World, picked_some: bool = False) -> List[Event]:
    """C: check_here (src/pickup.c 429-456) -- the after-a-move hook:
    count the objects here and look, or read the engraving on an empty
    square.

    C's arms: the ``describe_decor()`` head (436-439) is the plan's
    item-3 subset -- ``describe_decor`` below answers None for the
    terrain the demo generates, so the arm is a no-op until the terrain
    waves give it something to say; the count loop (441-445) is
    ``world.items_at`` minus the uchain (no chain -- named skip); the
    ``svc.context.run`` nomul (449-450) and the ``flush_screen``
    (451) are the port's per-turn render; and the empty-square tail
    (454) is ``read_engr``.  C's two call sites are pickup.c 727 (the
    notake gate) and 904 (the autopickup tail, ``picked_some`` =
    something was taken); the port's move hook (step._do_move,
    PLAN-PICKUP decision 8) is the third -- C reaches the same square
    through spoteffects -> pickup(1) -> check_here (hack.c 3381 +
    pickup.c 903-904), and with flags.pickup_types defaulting to gold
    the port's autopickup (phase F) will land on the same hook.
    """
    if describe_decor(world) is not None:
        # C 437-438: the decor spoke; the dfeature line is skipped
        # (the port's look_here has no dfeature arm yet -- named skip)
        pass
    pile = world.items_at(world.hero.pos)
    if pile:
        return look_here(world, len(pile))
    return read_engr(world, world.hero.pos)


def describe_decor(world: World) -> Optional[str]:
    """C: describe_decor (src/pickup.c 352-426) -- the terrain line of
    a square, PLAN-PICKUP phase E item 3's SUBSET: the function exists
    and answers ``None`` for every terrain the port generates today
    (ROOM / CORR and the rest are not furniture the demo places), so
    ``check_here``'s head is a no-op until the terrain waves (the
    fountain / sink / altar / grave / throne tiles of PLAN-MKOBJ phase
    G / PLAN-SPECIAL-ROOMS) give it something to say.

    C's arms that would fire here are all named skips of states the
    port does not have: the HFumbling deferral (360-374), the
    ``prev_decor`` same-terrain test (392), the door / water specials
    (379-386), the ice arms (397 / 407) and the ``back_on_ground``
    tail (411-418).  The ``flags.mention_decor`` option (C's own gate)
    has no ported form -- the option system is options.c's, unported.
    """
    return None
