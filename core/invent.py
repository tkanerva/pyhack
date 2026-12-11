"""Inventory: the pack and its letters (port of the inventory-side
half of src/invent.c, PLAN-INVENT.md wave 6a).

This module is the single writer of the PACK half of an item's
where-state: nothing else in the tree may set ``Item.carrier``, append
to or filter a ``Monster.inventory``, or pop a carried item out of
``World.items``.  The floor / container half lives in core.mkobj
(``place_object`` / ``add_to_container`` / ``delete_contents``) --
exactly C's split, where invent.c owns the ``gi.invent`` chain and
mkobj.c owns the level placement.  The two halves stay mutually
exclusive: an item is on the floor, carried or contained
(``Item``'s docstring), and the three states are what
``conftest.assert_item_locations`` asserts.

Included (C spans in the function docstrings; the full function map
is PLAN-INVENT.md §1):

- the location group: ``addinv`` (C addinv / addinv_core0, minus the
  merge half -- phase B), ``freeinv`` (+ the drop path's
  place_object, composed), ``useup`` / ``useupall``, ``delobj``
  (C delobj / delobj_core, the contents go with it),
  ``consume_obj_charge`` (the ``spe`` decrement),
  ``carry_obj_effects`` (the C call site; a no-op hook -- no timers);
- the letter group: ``assigninvlet`` (the a..z A..Z '$' '#'
  allocation, the C gl.lastinvnr walk on ``World.lastinvnr``),
  ``invletter_value``, ``reorder_invent``, ``obj_to_let``,
  ``let_to_name`` (the C names[] class table);
- the stacking group (phase B): ``mergable`` (the rule table),
  ``merge_choice``, ``merged`` (the one writer of ``quan`` besides
  ``mkobj.splitobj`` and ``useup``), ``stackobj`` (the floor pile a
  dropped / thrown object lands in) and ``splittable`` (may a count
  prefix split this stack); ``addinv`` merges on the way in, exactly as
  C's addinv / add_to_minv do;
- the weight / encumbrance group (phase D, Wave 26): ``weight_cap`` /
  ``inv_weight`` / ``calc_capacity`` / ``near_capacity`` /
  ``max_capacity`` (the encumbrance half of hack.c 4295-4396),
  ``ENC_STAT`` (botl.c 11-13), the ``WT_*`` / ``MAX_CARR_CAP``
  constants and the ``UNENCUMBERED``..``OVERLOADED`` levels
  (hack.h 456-464);
- the gold group (phase E, Wave 27): ``findgold`` (steal.c 44-52 --
  the GOLD_PIECE-only chain walk), ``contained_gold`` (shk.c
  3067-3083) / ``hidden_gold`` (vault.c 1260-1272 -- the container
  walks, gated on ``Item.cknown`` which has no writer yet), and the
  ``doprgold`` stashed-away tail (invent.c 4574-4579); ``mkgold``
  (mkobj.c 2016-2035) already merges into the square's pile and is
  NOT re-landed (the plan's "carried-pile merge" row was stale -- C
  merges floor-only, and a carried pile merges through ``addinv``);
- the display group (phase F): ``doname`` /
  ``worn_suffix`` / ``mshot_xname`` (the reduced objnam.c naming --
  phase C replaces the first two; ``mshot_xname`` is the volley's "the
  2nd arrow", here because there is no ``core/objnam.py`` yet),
  ``xprname``, ``display_inventory`` (the `i` list and its
  per-class subsets), ``is_inuse`` / ``display_in_use`` (the `*`
  list), ``money_cnt`` / ``currency`` / ``doprgold`` (the `$` line);
  and the MENU half (the phase-F remainder, Wave 41): ``prinv`` (the
  message form), the in-use listings ``display_wielded`` / ``display_
  armor`` / ``display_rings`` / ``display_amulet`` / ``display_tools``
  (C's doprwep / doprarm / doprring / dopramulet / doprtool +
  ``tool_being_used``), the tallies ``count_buc`` / ``tally_bucx`` /
  ``count_contents`` / ``collect_obj_classes`` and ``dotypeinv`` (the
  `I` class prompt's CORE half -- the front-end asks, the core
  validates, decision 7).  All of them are pure readings of the pack:
  a listing is a RENDER and costs no turn (C: ECMD_OK).

Callers (C: the same functions, the same order).  ``pickup`` ->
addinv (pickobj), ``worldgen._starting_kit`` -> addinv (u_init's
ini_inv), ``makemon.mongets`` / ``mkmonmoney`` -> addinv (the
monster's pocket -- a monster's pack carries no letters, so the
letter half is a no-op there), ``hunger`` / ``potions`` / ``scrolls``
/ ``spells`` / ``zap`` -> useup + consume_obj_charge,
``worn._remove_destroyed`` -> delobj.

Deliberate divergences (PLAN-INVENT.md §5): no linked list (the pack
is a list kept sorted by letter), ``invlet_constant`` is unconditional
(no #adjust / reassign / compactify -- those are the #adjust half,
phase H), the C ``how_lost`` / ``bypass`` / ``nomerge`` / glob halves
are dropped with the throwing system, and ``update_inventory`` does
not exist (the UI redraws every turn).

STUB / no-op hooks (named so the C call sites have a home):
``carry_obj_effects`` (the cursed-figurine transform timeout needs
timeout.c), the ``maybe_unpaid`` half of ``consume_obj_charge`` (the
shop, PLAN-SPECIAL-ROOMS).
"""

from __future__ import annotations

from typing import Callable, List, NamedTuple, Optional

from .hacklib import ordin
from .hacklib_inflection import makeplural
from .mondata import is_reviver
from .monst import LOW_PM, MONS, NUMMONS
from .monst_defs import M2_ROCKTHROW
from .objects import (
    DEF_OC_SYMS,
    MAXOCLASSES,
    OBJECTS,
    ObjClass,
    ObjType,
    Prop,
    W_ACCESSORY,
    W_AMUL,
    W_ARM,
    W_ARMOR,
    W_ARMC,
    W_ARMF,
    W_ARMG,
    W_ARMH,
    W_ARMS,
    W_ARMU,
    W_QUIVER,
    W_RING,
    W_RINGL,
    W_RINGR,
    W_SADDLE,
    W_SWAPWEP,
    W_TOOL,
    W_WEAPONS,
    W_WEP,
)
from .types import Item, Monster, World

# C: hack.h 1278-1281 -- the BUC listing types (the display group's
# count_buc / tally_BUCX vocabulary)
BUC_BLESSED = 0x0100
BUC_CURSED = 0x0200
BUC_UNCURSED = 0x0400
BUC_UNKNOWN = 0x0800

# The dotypeinv prompt's BUC letters (invent.c 3938-3947) -- the
# front-ends read the answer through this set (C's strchr("BUCXP", c),
# 4005; 'P' is the just-picked letter, no field in the port).
BUC_TYPES = frozenset("BUCX")

# C: invent.c 3876 -- dotypeinv's prompt.  The port has no yn_function
# menu (the console asks its own question, ui/prompts.py), but the
# prompt text is C's and belongs with the class vocabulary.
INVENT_TYPE_PROMPT = "What type of object do you want an inventory of?"

# C: include/weight.h (the carrying-capacity constants; WT_HUMAN and the
# monster body weights live in core.monst_defs -- same header)
WT_WEIGHTCAP_STRCON = 25  # (STR + CON) multiplied by this -> capacity
WT_WEIGHTCAP_SPARE = 50  # the spare the weight_cap calc adds
WT_WOUNDEDLEG_REDUCT = 100  # a wounded leg reduces capacity by this
WT_HUMAN = 1450  # the human body weight (cwt divisor of weight_cap)
MAX_CARR_CAP = 1000  # the cap ceiling, so boulders can be heavier


def gold_wt(n: int) -> int:
    """C: GOLD_WT (src/pickup.c 60: ``(((n) + 50L) / 100L)``) -- the
    capacity units a pile of ``n`` gold coins counts as.  Shared by
    ``inv_weight``'s coin arm (hack.c 4357-4358) and, when PLAN-PICKUP
    lands, ``carry_count`` / the pickup capacity checks."""
    return (n + 50) // 100


# C: include/hack.h 456-464 -- the symbolic encumbrance levels
UNENCUMBERED = 0
SLT_ENCUMBER = 1  # Burdened
MOD_ENCUMBER = 2  # Stressed
HVY_ENCUMBER = 3  # Strained
EXT_ENCUMBER = 4  # Overtaxed
OVERLOADED = 5  # Overloaded

# C: botl.c 11-13 enc_stat[] -- the status-line burden words, indexed
# by the encumbrance level (the BL_CAP slot prints it from
# SLT_ENCUMBER up; UNENCUMBERED prints nothing)
ENC_STAT = ("", "Burdened", "Stressed", "Strained", "Overtaxed", "Overloaded")

# C: hack.h -- the invlet space (the defsym.h GOLD_SYM lives in
# core.objects_defs; the rest are hack.h)
GOLD_SYM = "$"  # C: GOLD_SYM -- the one coin stack's letter
NOINVSYM = "#"  # C: NOINVSYM -- overflow, all 52 letters are in use
CONTAINED_SYM = ">"  # C: CONTAINED_SYM -- designator for inside a container
HANDS_SYM = "-"  # C: HANDS_SYM -- hands|fingers|self, per context
invlet_basic = 52  # C: invlet_basic -- a..z A..Z

# C: invent.c names[] (4841-4845) -- let_to_name's class table,
# indexed by oclass (C passes the oclass id AS the menu "letter")
_CLASS_NAMES = (
    "",  # 0: C's NULL slot
    "Illegal objects",  # 1: ILLOBJ_CLASS
    "Weapons",
    "Armor",
    "Rings",
    "Amulets",
    "Tools",
    "Comestibles",
    "Potions",
    "Scrolls",
    "Spellbooks",
    "Wands",
    "Coins",
    "Gems/Stones",
    "Boulders/Statues",
    "Iron balls",
    "Chains",
    "Venoms",
)


# ------------------------------------------------------------
# The letter group (C: the invlet allocation of src/invent.c)
# ------------------------------------------------------------


def invletter_value(letter: str) -> int:
    """C: invletter_value (src/invent.c 391-399): the sort rank of an
    inventory letter -- gold first, then a..z, A..Z, the '#' overflow
    and (C: "shouldn't happen") everything else last."""
    if "a" <= letter <= "z":
        return ord(letter) - ord("a") + 2
    if "A" <= letter <= "Z":
        return ord(letter) - ord("A") + 2 + 26
    if letter == GOLD_SYM:
        return 1
    if letter == NOINVSYM:
        return 1 + invlet_basic + 1
    return 1 + invlet_basic + 1 + 1  # C: none of the above


def _inv_rank(letter: str) -> int:
    """C: inv_rank (src/invent.c 735, `invlet ^ 040`): the
    reorder_invent key -- '#' and '$' ahead of the letters, lowercase
    before uppercase (the C code assumes ASCII; 040 is the octal case
    bit).  An empty letter (an item that never went through the
    allocator) sorts first."""
    return ord(letter) ^ 0x20 if letter else 0


def assigninvlet(world: World, mon: Monster, item: Item) -> str:
    """C: assigninvlet (src/invent.c 693-732): the letter of ``item``
    in ``mon``'s pack.

    The coin stack is always '$' (C: the COIN_CLASS early return).
    A letter the item already holds survives (C: the "keep it" branch)
    -- that is what keeps a dropped-and-re-picked-up item on its
    learned letter; a letter held by ANOTHER item is cleared first (C:
    the collision branch).  Otherwise the walk starts just after
    ``world.lastinvnr`` (C: gl.lastinvnr) in a..z A..Z order, skipping
    the '#' slot (C: the `i == invlet_basic` jump), and takes the
    first free slot; a full pack gets '#' (C: the `inuse[i] ?
    NOINVSYM` answer).  Note the C walk can spin on a full pack
    (lastinvnr at the last letter, every slot in use) -- unreachable
    there because C refuses a 53rd pickup first; this port answers
    '#' in that case instead of looping.
    """
    if item.oclass == int(ObjClass.COIN):
        item.invlet = GOLD_SYM
        return item.invlet
    inuse = [False] * invlet_basic
    for other in mon.inventory:
        if other is item:
            continue
        let = other.invlet
        if "a" <= let <= "z":
            inuse[ord(let) - ord("a")] = True
        elif "A" <= let <= "Z":
            inuse[ord(let) - ord("A") + 26] = True
        if let == item.invlet:
            item.invlet = ""
    let = item.invlet
    if "a" <= let <= "z" or "A" <= let <= "Z":
        return let
    # C: `for (i = gl.lastinvnr + 1; i != gl.lastinvnr; i++)` -- the
    # wrap-around walk over the 52 letters, '#' (slot 52) skipped
    n = invlet_basic + 1
    i = (world.lastinvnr + 1) % n
    free = -1
    steps = 0
    while steps < n:
        if i == invlet_basic:
            i = (i + 1) % n  # C: i = -1; the loop increment lands on 0
        elif not inuse[i]:
            free = i
            break
        i = (i + 1) % n
        steps += 1
    if free >= 0:
        item.invlet = chr(ord("a") + free) if free < 26 else chr(ord("A") + free - 26)
        world.lastinvnr = free
    else:
        item.invlet = NOINVSYM
    return item.invlet


def reorder_invent(mon: Monster) -> None:
    """C: reorder_invent (src/invent.c 738-767): sort the pack by
    letter (the inv_rank key: '$' / '#' first, then a..z, then A..Z).
    C's insertion sort is stable; the built-in sort is too, so a
    re-inserted item settles in the same slot it had.  Called from
    addinv (C: the invlet_constant branch)."""
    mon.inventory.sort(key=lambda it: _inv_rank(it.invlet))


def obj_to_let(item: Item) -> str:
    """C: obj_to_let (src/invent.c 2902-2909): the item's letter.  C's
    !invlet_constant branch (re-letter the whole pack with reassign())
    is the #adjust half, out of scope -- the constant-letter behaviour
    is unconditional here (PLAN-INVENT.md decision 5)."""
    return item.invlet


def let_to_name(let: int, unpaid: bool = False, showsym: bool = False) -> str:
    """C: let_to_name (src/invent.c 4852-4891): the menu heading for a
    class -- the C names[] table (the oclass id is the "letter"), the
    CONTAINED_SYM "Bagged/Boxed items" case, the "Unpaid " prefix, and
    (showsym) the class-glyph suffix with C's 8-column padding
    (7 - len spaces, then `  ('%c')`)."""
    if 1 <= let < MAXOCLASSES:
        class_name = _CLASS_NAMES[let]
    elif let == ord(CONTAINED_SYM):
        class_name = "Bagged/Boxed items"
    else:
        class_name = _CLASS_NAMES[1]
    out = ("Unpaid " if unpaid else "") + class_name
    if 1 <= let < MAXOCLASSES and showsym:
        out += " " * max(7 - len(class_name), 0) + "  ('%s')" % DEF_OC_SYMS[let].sym
    return out


# ------------------------------------------------------------
# The location group (C: the gi.invent chain operations)
# ------------------------------------------------------------


def addinv(world: World, mon_id: str, item: Item) -> Item:
    """C: addinv -> addinv_core0 (src/invent.c 1151-1155, 1055-1148):
    put ``item`` into ``mon``'s pack.

    The item must be free to go in: not carried, inside no container,
    and at most lying on the floor -- which is the C
    ``obj_extract_self(obj)`` the pickup path does before the
    ``obj->where != OBJ_FREE`` panic, spelled as "clear ``pos``" here
    because the floor half of the where-state *is* ``pos``.  A stack
    that ``mergable`` accepts is merged into the pack's copy instead of
    being inserted (C: the quiver-merge then the ``merged(&otmp, &obj)``
    walk down the chain -- there is no quiver yet, so the walk is the
    whole story).  Otherwise the letter is assigned and the pack
    re-sorted for the hero (C: gi.invent is the hero's pack; a
    monster's minvent carries no letters); ``World.items`` is the
    registry, so the item is registered here whether or not it was
    already in it.  Returns the survivor -- the item itself, or the
    stack it merged into (C: the possibly-merged ``obj``).
    """
    mon = world.actors[mon_id]
    if item.carrier is not None:
        raise ValueError(f"addinv: {item.id} is already carried " f"by {item.carrier}")
    for other in world.items.values():
        if other is not item and item.id in other.contents:
            raise ValueError(f"addinv: {item.id} is inside {other.id}")
    item.pos = None  # C: obj_extract_self(obj)
    item.carrier = mon_id
    item.lev = mon.lev
    # C: the merge walk over the chain (add_to_minv does the same for a
    # monster's pack): a compatible stack absorbs the new object
    for other in mon.inventory:
        if merged(world, other, item):
            carry_obj_effects(other)  # C: the `added:` label
            return other
    if mon.is_hero:
        assigninvlet(world, mon, item)
    mon.inventory.append(item)
    if mon.is_hero:
        reorder_invent(mon)
    world.items[item.id] = item
    carry_obj_effects(item)
    return item


def freeinv(world: World, mon_id: str, item: Item) -> None:
    """C: freeinv (src/invent.c 1402-1409) + the drop path's
    place_object (do.c dropx): remove ``item`` from ``mon``'s pack and
    set it on ``mon``'s square.  C's freeinv only unlinks the item
    from the gi.invent chain; the where-state here is DERIVED (pos /
    carrier / contents), so the two C steps compose into one.  The
    worn mask is not touched (C: freeinv leaves owornmask; the
    take-off path clears it), and C's freeinv_core side effects are
    the no-op subset (no amulet / luck / timer bookkeeping)."""
    mon = world.actors[mon_id]
    mon.inventory = [i for i in mon.inventory if i.id != item.id]
    item.carrier = None
    item.pos = mon.pos
    item.lev = mon.lev
    world.items[item.id] = item


def useup(world: World, mon_id: str, item: Item) -> None:
    """C: useup (src/invent.c 1320-1333): an item in the pack is going
    away after being used, one at a time.  A stack drops one and
    recomputes its weight (C: `obj->owt = weight(obj)`); a lone item
    takes the whole useupall path.  (C: "This works correctly for
    containers because they (containers) don't merge.")"""
    if item.quan > 1:
        item.quan -= 1
        from .mkobj import weight  # local import: mkobj imports worn

        item.owt = weight(world, item)
    else:
        useupall(world, mon_id, item)


def useupall(world: World, mon_id: str, item: Item) -> None:
    """C: useupall (src/invent.c 1311-1317): setnotworn + freeinv +
    obfree -- the item (and its contents) go.  pyhack's delobj carries
    the setnotworn (see its docstring), so this IS the delobj path."""
    delobj(world, item.id)


def delobj(world: World, item_id: str, force: bool = False) -> Optional[Item]:
    """C: delobj / delobj_core (src/invent.c 1429-1462): delete the
    item from WHEREVER it is -- floor, pack or container -- and take
    its contents with it (C: obfree "frees contents also", recursively
    here: a bag of holding's chest takes the chest's loot with it).

    C's obj_resists(obj, 0, 0) guard (the Amulet, the invocation
    tools, Rider corpses) is dead in the no-artifact subset; ``force``
    is accepted for the C call sites and ignored (nothing resists).
    C spreads the worn-slot clearing across useupall and the per-type
    off hooks; pyhack's delobj does it once here -- BEFORE the item
    leaves the pack, because the scan that clears the bit reads the
    carrier's inventory (C: useupall's setnotworn then freeinv order).
    A contained item leaves its parent's ``contents`` (C:
    obj_extract_self) and the parent's weight is recomputed.
    The W_WEP / W_SWAPWEP / W_QUIVER bits go with the mask (PLAN-DROP
    phase C: the old ``Monster.wielded`` field is deleted, so a
    destroyed wielded weapon empties the hands by construction).

    Returns the deleted item, or None if the id was not in the world.
    """
    item = world.items.get(item_id)
    if item is None:
        return None
    mon = world.actors.get(item.carrier) if item.carrier else None
    if mon is not None:
        if item.owornmask:
            from .worn import setnotworn  # local import: worn imports this

            setnotworn(mon, item)  # C: setnotworn before freeinv
        mon.inventory = [i for i in mon.inventory if i.id != item_id]
    else:
        for parent in world.items.values():
            if item_id in parent.contents:
                parent.contents.remove(item_id)  # C: obj_extract_self
                from .mkobj import weight  # local import: mkobj imports worn

                parent.owt = weight(world, parent)
                break
    for child_id in list(item.contents):
        delobj(world, child_id, force)
    item.contents = []
    world.items.pop(item_id, None)
    return item


def consume_obj_charge(
    world: World, mon_id: str, item: Item, maybe_unpaid: bool = False
) -> None:
    """C: consume_obj_charge (src/invent.c 1336-1346): spend one
    charge on a wand / book / tool -- the ``spe`` decrement.  The
    ``maybe_unpaid`` shop half (check_unpaid) is accepted and ignored
    (the shop is PLAN-SPECIAL-ROOMS' business, PLAN-INVENT.md
    decision 11)."""
    item.spe -= 1


def carry_obj_effects(item: Item) -> None:
    """C: carry_obj_effects (src/invent.c 1186-1196): the side effects
    of CARRYING the item -- in C, the cursed-figurine transform
    timeout.  pyhack has no timers (no timeout.c), so this is the
    named hook that does nothing; the call site stays where C calls
    it (addinv)."""


# ------------------------------------------------------------
# The stacking group (C: merge_choice / merged / mergable /
# stackobj / splittable -- src/invent.c)
# ------------------------------------------------------------
#
# A stack is one `Item` whose `quan` is the count, so "merging" is
# adding one object's `quan` to another's and deleting the loser.  The
# four functions below are the whole vocabulary:
#
#   mergable(otmp, obj)      may these two combine?  (the rule table)
#   merge_choice(list, obj)  the first stack in a list `obj` fits into
#   merged(world, otmp, obj) do it -- `obj` goes away, `otmp` survives
#   stackobj(world, item)    `item` was just placed: merge it into the
#                            floor pile it lands in
#
# `merged` and `mkobj.splitobj` (plus `useup`'s decrement) are the only
# writers of `quan` outside `mksobj_init`.


def _is_candle(item: Item) -> bool:
    """C: Is_candle (include/obj.h) -- the two candle rows (their ages
    decide whether two candles may merge)."""
    return item.otyp in (int(ObjType.TALLOW_CANDLE), int(ObjType.WAX_CANDLE))


def mergable(otmp: Item, obj: Item) -> bool:
    """Whether ``obj`` may be merged INTO ``otmp`` (C: mergable,
    src/invent.c 4429-4551).

    The rule table, in C's order: the same object twice, a different
    type, a type that never merges (``oc_merge``) and the coin
    shortcut; then BUC, the shop flags, ``spe`` (so a +1 and a +0
    dagger never stack, and a charged wand keeps its own count), a
    broken / trapped container, the food's eaten-down amount, the
    knowledge / erosion / greased state, `erosion_matters`'s
    erodeproof, a corpse's species (and a revivable corpse never
    merges at all), candle ages within the same 25-turn window, the
    artifact, and the name.

    The dropped halves are C's ``how_lost`` / ``bypass`` / globby /
    ``lamplit`` / ``orotten`` / ``bknown`` / ``rknown`` / ``omonst`` /
    ``omid`` / ``oname`` / ``omailcmd`` comparisons: pyhack has no
    thrown-from state, no globs, no burning items, no rotten food, no
    belief bookkeeping and no user-named objects (``Item.name`` is the
    *type* name and is compared instead, which is the same test for
    everything mksobj builds).  C's ``Blind || Hallucination`` guards
    around the ``bknown`` / ``rknown`` / ``known`` comparisons are the
    property system's; as in C they are only compared when unsighted,
    so the port skips them (the sighted branch).
    """
    # C: `obj == otmp || obj->otyp != otmp->otyp || nomerge ||
    # !objects[obj->otyp].oc_merge`
    if obj is otmp or obj.otyp != otmp.otyp or not OBJECTS[otmp.otyp].merge:
        return False

    # C: coins of the same kind will always merge
    if obj.oclass == int(ObjClass.COIN):
        return True

    if obj.cursed != otmp.cursed or obj.blessed != otmp.blessed:
        return False

    if (
        obj.unpaid != otmp.unpaid
        or obj.spe != otmp.spe
        or obj.no_charge != otmp.no_charge
        or obj.broken != otmp.broken
        or obj.otrapped != otmp.otrapped
    ):
        return False

    if obj.oclass == int(ObjClass.FOOD) and obj.oeaten != otmp.oeaten:
        return False

    if (
        obj.dknown != otmp.dknown
        or obj.oeroded != otmp.oeroded
        or obj.oeroded2 != otmp.oeroded2
        or obj.greased != otmp.greased
    ):
        return False

    from .worn import erosion_matters  # local import: worn imports this

    if erosion_matters(obj) and obj.oerodeproof != otmp.oerodeproof:
        return False

    if obj.otyp in (int(ObjType.CORPSE), int(ObjType.EGG), int(ObjType.TIN)):
        if obj.corpsenm != otmp.corpsenm:
            return False

    # C: revivable corpses never merge (an egg's `timed` half needs the
    # timer system, which does not exist)
    if obj.otyp == int(ObjType.CORPSE) and otmp.corpsenm >= LOW_PM:
        ptr = MONS[otmp.corpsenm] if otmp.corpsenm < NUMMONS else None
        if ptr is not None and is_reviver(ptr):
            return False

    # allow candle merging only if their ages are close (C's magic 25)
    if _is_candle(obj) and obj.age // 25 != otmp.age // 25:
        return False

    if obj.oartifact != otmp.oartifact:
        return False

    if obj.name != otmp.name:
        return False

    return True


def merge_choice(items: List[Item], obj: Item) -> Optional[Item]:
    """The first stack in ``items`` that ``obj`` would merge into, or
    None (C: merge_choice, src/invent.c 771-810).

    C uses this when all 52 inventory slots are held, to decide whether
    a pickup can still happen; ``addinv`` does the same walk inline.
    Two C branches are dropped with their systems: the shop-floor
    ``no_charge`` juggling (the ``inhishop`` half needs ``shk.c``'s
    live bill) and the ``LOST_EXPLODING`` early return.
    """
    if not items:
        return None
    if obj.otyp == int(ObjType.SCR_SCARE_MONSTER):
        return None  # C: "punt on these"
    for other in items:
        if mergable(other, obj):
            return other
    return None


def merged(world: World, otmp: Item, obj: Item) -> bool:
    """Merge ``obj`` into ``otmp`` and delete ``obj`` (C: merged,
    src/invent.c 812-948).  Returns whether anything happened.

    The survivor keeps ``otmp``'s identity (C's ``otmp`` / ``obj``
    pointer pair becomes "the caller passes the two items and reads the
    first one afterwards"), its letter and its place in the world; the
    loser goes through ``delobj`` -- which is C's ``obj_extract_self`` +
    ``obfree``, and is also what takes a container's contents with it
    (containers never merge: ``oc_merge`` is false for every one of
    them).

    The side effects C performs here and this port keeps:

    - the **approximate age** (a quantity-weighted average, so merged
      corpses keep a sensible rot age);
    - the **weight** recomputation (``owt`` is derived from ``quan``);
    - the **worn slot** preference when the two stacks are worn in
      competing slots (primary weapon beats alternate beats quiver, C's
      comment);
    - the **enchantment discovery**: when one stack's ``spe`` was known
      and the other's was not, the survivor's is now known (C's "you
      learn more about your items by comparing them").  This writes
      ``Item.known`` directly, and deliberately: the *type* was already
      known to the player (mergable requires the same ``otyp`` and
      ``spe``), so no ``obj_tables`` bookkeeping moves and this is not
      a ``DiscoveryEvent`` -- it is the per-stack flag only.
    """
    if not mergable(otmp, obj):
        return False

    total = otmp.quan + obj.quan
    if total > 0:
        otmp.age = (otmp.age * otmp.quan + obj.age * obj.quan) // total
    otmp.quan = total

    from .mkobj import weight  # local import: mkobj imports this module

    otmp.owt = weight(world, otmp)

    # C's "fixup for #adjust merging wielded darts, daggers, &c": the
    # two stacks may occupy competing weapon slots, and the survivor
    # keeps the most specific one.
    if obj.owornmask and otmp.carrier is not None:
        from .worn import setnotworn, setworn  # local import: cycle

        wmask = otmp.owornmask | obj.owornmask
        if wmask & W_WEP:
            wmask = W_WEP
        elif wmask & W_SWAPWEP:
            wmask = W_SWAPWEP
        elif wmask & W_QUIVER:
            wmask = W_QUIVER
        survivor_mon = world.actors[otmp.carrier]
        if otmp.owornmask & ~wmask:
            setnotworn(survivor_mon, otmp)
        setworn(survivor_mon, otmp, wmask)
        if obj.carrier is not None:
            setnotworn(world.actors[obj.carrier], obj)

    if obj.known != otmp.known:
        otmp.known = True

    delobj(world, obj.id)  # C: obj_extract_self(obj) + obfree(obj, otmp)
    return True


def stackobj(world: World, item: Item) -> Optional[Item]:
    """``item`` has just been placed on the floor: merge it into the
    pile already there, and answer the surviving stack (C: stackobj,
    src/invent.c 4415-4427).

    C calls this from the drop (``dropz``) and throw-landing
    (``drop_throw``) paths *after* ``place_object``; pyhack's
    ``core.mkobj.place_object`` deliberately does not merge (mkgold
    does its own), so the callers will.  Returns ``item`` itself when
    nothing was there to merge with.
    """
    if item.pos is None:
        return item
    for other in world.items_at(item.pos):
        if other is not item and merged(world, item, other):
            return item
    return item


def splittable(item: Item, mon: Optional[Monster] = None) -> bool:
    """Whether a count prefix may split this stack (C: splittable,
    src/invent.c 1662-1668): a cursed loadstone cannot be dropped in
    part, and neither can a welded wielded weapon.

    The welded half needs ``wield.welded`` (PLAN-DROP.md phase C); the
    worn-weapon test below is the stand-in: a cursed weapon the carrier
    is wielding does not split.
    """
    if item.otyp == int(ObjType.LOADSTONE) and item.cursed:
        return False
    if mon is not None and item.owornmask & W_WEP and item.cursed:
        return False
    return True


# ------------------------------------------------------------
# The weight / encumbrance group (the encumbrance half of src/hack.c
# 4295-4396 -- PLAN-INVENT.md phase D; the constants are
# include/weight.h and include/hack.h)
# ------------------------------------------------------------


def weight_cap(mon: Monster) -> int:
    """C: weight_cap() (src/hack.c 4295-4346) -- how much weight the
    actor can carry before the encumbrance levels bite.

    ``(WT_WEIGHTCAP_STRCON * (ACURRSTR + ACURR(A_CON))) +
    WT_WEIGHTCAP_SPARE``, computed on every query (PLAN-INVENT.md
    decision 6's never-cached style; the STR / CON read is
    ``rules.current_ability`` so a worn ability ring matters for free).

    Documented divergences from the C span (all named simplifications
    of unported systems -- every one only RAISES or LOWERS the cap in a
    case the demo cannot reach):

    - the ``Upolyd`` arms (the nymph / cwt / size scaling, 4313-4323):
      the port has no polymorph (the hero is always ``PM_HUMAN``), so
      the branch is skipped.
    - the ``Levitation || Is_airlevel || strong steed`` arm (4325-4327):
      the air-level and steed tests need unported systems and are
      skipped; the Levitation half IS read (``props.has_property``),
      so a levitating actor does get ``MAX_CARR_CAP``.
    - the wounded-leg reduction (4331-4336) is skipped: ``set_wounded_legs``
      is a named skip (PLAN-KICK.md), the hero never carries the state,
      so ``Flying``-gating it is moot.
    - the boots-of-levitation sequencing save/restore (4297-4306, 4339-4343)
      is skipped with the ``Boots_on`` side-effect machinery (worn.py
      STUB).
    - the cap is floored at 1 (``max(carrcap, 1)``, C's "never return 0")
      and capped at ``MAX_CARR_CAP`` like C's 4329-4330.
    """
    carrcap = (
        WT_WEIGHTCAP_STRCON
        * (_current_ability(mon, "str") + _current_ability(mon, "con"))
        + WT_WEIGHTCAP_SPARE
    )
    if not _has_levitation(mon):
        if carrcap > MAX_CARR_CAP:
            carrcap = MAX_CARR_CAP
    return max(carrcap, 1)


def inv_weight(mon: Monster) -> int:
    """C: inv_weight() (src/hack.c 4351-4365) -- how far beyond the
    normal capacity the actor is currently loaded; NEGATIVE when below
    capacity.  The pack weight with C's two specials: a coin stack
    counts ``(quan + 50) / 100`` (the gold weight), and a BOULDER weighs
    nothing for an actor that ``throws_rocks`` (a rock-thrower's
    ammunition is free, the C 4359-4360 arm).

    Divergence: the C also writes ``gw.wc = weight_cap()`` into the
    global game-state struct here and ``calc_capacity`` reads it back
    (a C global-as-cache); pyhack computes ``weight_cap`` per call
    (never cached, PLAN-INVENT.md decision 6), so there is no ``gw.wc``
    to fill.
    """
    wt = 0
    for it in mon.inventory:
        if it.oclass == int(ObjClass.COIN):
            wt += gold_wt(it.quan)
        elif it.otyp != int(ObjType.BOULDER) or not _throws_rocks(mon):
            wt += it.owt
    return wt - weight_cap(mon)


def calc_capacity(mon: Monster, xtra_wt: int = 0) -> int:
    """C: calc_capacity(xtra_wt) (src/hack.c 4372-4382) -- 0 when below
    capacity, else the number of "capacity units" over it the actor is
    loaded (``UNENCUMBERED``..``OVERLOADED``, hack.h 456-464).  Max 5.

    ``xtra_wt`` is C's projection: the weight that WOULD be added (the
    pickup / throw capacity checks call ``calc_capacity(otmp->owt)`` to
    see where a new object lands).  The C reads ``gw.wc`` (the global
    ``weight_cap`` cache ``inv_weight`` just filled); pyhack recomputes
    ``weight_cap`` here -- same number, no global (the never-cached
    style).
    """
    wt = inv_weight(mon) + xtra_wt
    if wt <= 0:
        return UNENCUMBERED
    wc = weight_cap(mon)
    if wc <= 1:
        return OVERLOADED
    cap = (wt * 2 // wc) + 1
    return min(cap, OVERLOADED)


def near_capacity(mon: Monster) -> int:
    """C: near_capacity() (src/hack.c 4384-4388) -- ``calc_capacity(0)``,
    the actor's current encumbrance level, 0 (unencumbered) .. 5
    (overloaded).  The status line prints ``ENC_STAT[near_capacity]``;
    the movement / climb / kick refusals read it against the
    ``SLT_ENCUMBER``..``EXT_ENCUMBER`` thresholds.
    """
    return calc_capacity(mon)


def max_capacity(mon: Monster) -> int:
    """C: max_capacity() (src/hack.c 4390-4396) -- how far past DOUBLE
    the normal capacity the actor is (``inv_weight() - 2 * weight_cap``);
    negative when well within.  The iron-ball / boulder drag tests read
    it; nothing in the port does yet (no iron ball), so it lands here as
    the C's tail of the encumbrance group.
    """
    wt = inv_weight(mon)
    return wt - (2 * weight_cap(mon))


# -- the two helpers the encumbrance group reads that would otherwise
# form an import cycle: rules (for current_ability) and props (for
# has_property) both sit above invent in the layering, so the reads are
# inlined here against the same tables they use.  rules.current_ability
# is the base ability + the worn ability-ring spe; props.has_property is
# the intrinsic set + the worn-gear oprop.  Both are pure.
def _current_ability(mon: Monster, which: str) -> int:
    """rules.current_ability, inlined (the import-cycle guard): the base
    ability plus the ``spe`` of every worn ability ring of this kind."""
    base = {"str": mon.ustr, "con": mon.ucon}[which]
    ring = {
        "str": int(ObjType.RIN_GAIN_STRENGTH),
        "con": int(ObjType.RIN_GAIN_CONSTITUTION),
    }
    value = base
    for it in mon.inventory:
        # rules.current_ability's scan: a WORN ability ring (the W_RING
        # slot bits) of this kind adds its spe
        if it.owornmask & W_RING and it.otyp == ring[which]:
            value += it.spe
    return value


def _has_levitation(mon: Monster) -> bool:
    """props.has_property(Prop.LEVITATION), inlined (the import-cycle
    guard): the actor is levitating if the LEVITATION property is in the
    intrinsic set or conveyed by worn gear.  Only the weight_cap cap arm
    reads it; the full property machinery stays in core.props."""
    if Prop.LEVITATION in mon.intrinsics:
        return True
    for it in mon.inventory:
        if it.owornmask and int(OBJECTS[it.otyp].oprop) == int(Prop.LEVITATION):
            return True
    return False


def _throws_rocks(mon: Monster) -> bool:
    """mondata.throws_rocks (M2_ROCKTHROW): does this actor's form throw
    rocks?  The inv_weight boulder exemption (C 4359) reads it; the demo
    hero is human (never a rock-thrower), so this is the free-boulder arm
    for a polymorphed / monster pack."""
    mdata = mon.mdata
    return mdata is not None and bool(int(mdata.mflags2) & M2_ROCKTHROW)


# ------------------------------------------------------------
# The display group (C: the non-menu half of src/invent.c's display
# functions -- PLAN-INVENT.md phase F)
# ------------------------------------------------------------
#
# A listing is a RENDER.  Every function below reads the pack and
# returns text; none touches the world, so the console can answer the
# `i` family of commands and the turn is not spent (C: ddoinv & co.
# return ECMD_OK, and core.step has a matching early return).  The menu
# half of C's display_pickinv (selecting an entry to act on it, the
# persistent-inventory window) is not here: the console has no window
# and there is nothing to select yet (phases F/G).
#
# `doname` is the reduced objnam.c slice.  The naming module proper
# (phase C) brings the article ("a sword" / "an apple"), the BUC
# prefix, the +N and the erosion words; until it lands, `Item.name` is
# the whole noun phrase (the hand-written demo kit) and every line
# below reads it.  `doname` is the one function phase C replaces.

# C: options.c def_inv_order -- flags.inv_order, the class order the
# sortpack display groups by (coins, then the pack's likely contents).
# options.c is unported, so the default (sortpack On, include/optlist.h)
# is fixed here.
INV_ORDER = (
    int(ObjClass.COIN),
    int(ObjClass.AMULET),
    int(ObjClass.WEAPON),
    int(ObjClass.ARMOR),
    int(ObjClass.FOOD),
    int(ObjClass.SCROLL),
    int(ObjClass.SPBOOK),
    int(ObjClass.POTION),
    int(ObjClass.RING),
    int(ObjClass.WAND),
    int(ObjClass.TOOL),
    int(ObjClass.GEM),
    int(ObjClass.ROCK),
    int(ObjClass.BALL),
    int(ObjClass.CHAIN),
)


def currency(amount: int) -> str:
    """C: currency (src/invent.c 1545-1554): the money noun.  The C
    name lives in the objnam slice (PLAN-INVENT phase C owns it);
    ``core.objnam.currency`` is the port, re-exported here so the
    ``doprgold`` / shop call sites keep their import."""
    from .objnam import currency as _currency  # local: phase C owner

    return _currency(amount)


def worn_suffix(mon: Monster, item: Item) -> str:
    """The tail C's xname appends to an item that is in use: the
    ``(being worn)`` / ``(on left hand)`` / ``(wielded)`` wording of
    src/objnam.c (the reduced slice; phase C owns the full set).

    PLAN-DROP.md phase C: the wielded state is read from the ``W_*``
    bits alone (``W_WEAPONS`` covers W_WEP / W_SWAPWEP / W_QUIVER --
    the old ``Monster.wielded`` id is gone).  C's per-slot wording
    ("(weapon in right hand)" / "(alternate weapon; not wielded)" /
    "(at the ready)") collapses to the handedness-free "(wielded)" --
    the plan's simplification (there is no left/right hand in the
    subset).
    """
    mask = item.owornmask
    if mask & W_ARMOR:
        return " (being worn)"
    if mask & W_AMUL:
        return " (around neck)"
    if mask & W_RINGL:
        return " (on left hand)"
    if mask & W_RINGR:
        return " (on right hand)"
    if mask & W_WEAPONS:
        return " (wielded)"
    return ""


def mshot_xname(item: Item, shot: int = 0, shots: int = 0) -> str:
    """C: mshot_xname (src/objnam.c 1088-1102) -- ``xname`` augmented for
    the multishot feedback: "the 2nd arrow".

    C reads its own volley state (``gm.m_shot.i`` / ``.n`` / ``.o``: which
    shot of how many, and of which otyp) out of a global; pyhack has no
    globals, so the caller passes the two numbers in -- PLAN-THROW.md
    decision 12's ``Volley`` value, reduced to the pair the name needs
    (``shot`` 0 / ``shots`` <= 1 means "no volley": the plain name).

    The result is the bare name fragment C's callers wrap with an() /
    The() (mthrowu.c 806/813, dothrow.c's tmiss): the adjective and the
    article are the caller's, the ordinal prefix is this function's.
    The missile in flight is one object (the split child has
    ``quan == 1``), so the count in the name is never its ``quan`` --
    a stack's own count is ``doname``'s job (mthrowu.c 91 picks between
    the two exactly that way).
    """
    if shots > 1 and shot > 0:
        return f"the {shot}{ordin(shot)} {item.name}"
    return item.name


def doname(mon: Monster, item: Item, quan: int = 0) -> str:
    """C: doname (src/objnam.c) -- the item's name as one line shows
    it: the stack count when there is one (C: "3 arrows"), then the
    worn / wielded suffix.

    ``quan`` overrides the item's own count for a partial stack, the
    way C's ``prinv`` hands a count to ``xprname`` (which temporarily
    writes ``obj->quan``); 0 means "use ``Item.quan``".

    The rest of C's doname -- the article, the BUC prefix ("a cursed"),
    the enchantment ("+1"), the erosion words -- is PLAN-INVENT.md
    phase C's ``core/objnam.py``.  Nothing here draws from the rng or
    writes to the item: ``xname`` must stay a pure function of the
    item plus the object tables (PLAN-INVENT.md §6).
    """
    count = quan if quan else item.quan
    name = item.name
    if count > 1:
        name = f"{count} {makeplural(name)}"
    return name + worn_suffix(mon, item)


def xprname(
    mon: Monster,
    item: Item,
    let: str,
    txt: Optional[str] = None,
    dot: bool = False,
    quan: int = 0,
) -> str:
    """C: xprname (src/invent.c 2936-2995) -- the ``<let> - <text>.``
    line every inventory listing (and every "you pick up" message) is
    built from.  ``txt`` replaces the item's own name; ``dot`` appends
    C's period.

    C's ``cost`` branch (the unpaid-item column of the Iu/Ix listings)
    needs the shop; it is dropped with PLAN-SPECIAL-ROOMS, and the
    ``CONTAINED_SYM`` / ``HANDS_SYM`` pseudo-letters come with the
    container and wield work.
    """
    text = doname(mon, item, quan) if txt is None else txt
    return let + " - " + text + ("." if dot else "")


def is_inuse(mon: Monster, item: Item) -> bool:
    """C: is_inuse (src/invent.c 2166-2170): a carried item the hero
    is wearing or wielding (PLAN-DROP phase C: the worn mask alone --
    W_WEAPONS covers the three weapon slots).  C also counts an active
    lamp / leash (``tool_being_used``), which needs the tool port."""
    return bool(item.owornmask & (W_ARMOR | W_ACCESSORY | W_WEAPONS))


def _class_rank(oclass: int) -> int:
    """The sortpack sort key of a class (C: sortloot's ``orderclass``,
    the position in ``flags.inv_order``); a class outside the order
    sorts after the listed ones, in class-number order (C's
    ``k = 1 + strlen(classorder)`` fallback)."""
    if oclass in INV_ORDER:
        return INV_ORDER.index(oclass)
    return len(INV_ORDER) + oclass


def _class_sym(item: Item) -> str:
    """C: def_oc_syms[(int) otmp->oclass].sym -- the class glyph the
    `lets` filter is written in."""
    if 0 <= item.oclass < len(DEF_OC_SYMS):
        return DEF_OC_SYMS[item.oclass].sym
    return ""


def _display_lines(mon: Monster, items: List[Item]) -> List[str]:
    """The body of the display: group the items by class in the
    sortpack order, print C's ``let_to_name`` heading for each class,
    then one ``xprname`` line per item, letters ascending.

    A copy is sorted, never ``Monster.inventory`` itself: the pack is
    kept in invlet order by ``addinv`` and the display must not
    re-order it (C: sortloot returns a loot array, and unsortloot puts
    the chain back).
    """
    out: List[str] = []
    for oclass in sorted({it.oclass for it in items}, key=_class_rank):
        out.append(let_to_name(oclass))
        group = [it for it in items if it.oclass == oclass]
        for it in sorted(group, key=lambda i: invletter_value(i.invlet)):
            out.append(xprname(mon, it, obj_to_let(it)))
    return out


def display_inventory(mon: Monster, lets: str = "") -> List[str]:
    """C: display_inventory (src/invent.c 3473-3499) through the
    non-menu path of ``display_pickinv`` (3098-3464): the `i` list.

    ``lets`` is a string of CLASS GLYPHS -- C's "list all objects with
    object classes that match the order in lets" (the ``)` `[` `"` `=`
    `(` refresh commands): "" (or None in C) lists the whole pack.

    The two empty answers are C's own: ``Not carrying anything.`` from
    ``display_pickinv`` and ``You have no such objects.`` from
    ``dotypeinv``.
    """
    items = [it for it in mon.inventory if not lets or _class_sym(it) in lets]
    if not items:
        return ["You have no such objects." if lets else "Not carrying anything."]
    return _display_lines(mon, items)


def display_in_use(mon: Monster) -> List[str]:
    """C: doprinuse (src/invent.c 4789-4809) -- the `*` command: the
    items the hero is wearing or wielding, in the same listing shape.
    """
    items = [it for it in mon.inventory if is_inuse(mon, it)]
    if not items:
        return ["You are not wearing or wielding anything."]
    return _display_lines(mon, items)


# ---- the phase-F menu half: prinv, the in-use listings, the tallies --


def prinv(
    mon: Monster,
    item: Item,
    prefix: str = "",
    quan: int = 0,
    verbose: bool = True,
) -> str:
    """C: prinv (src/invent.c 2915-2931) -- the message form of the
    listing line: ``<prefix> <let> - <name>.`` plus C's " (N in total)."
    tail when a PARTIAL stack is named (``quan`` non-0 and smaller than
    the item's own ``quan``; the tail is C's flags.verbose branch --
    the option defaults on, as in doprgold).

    C prints (pline); the port returns the line.  C's xprname call here
    passes ``dot = !total_of`` (2929): a partial stack loses the period
    (the total tail takes its place), a whole one keeps it.
    """
    total_of = quan != 0 and quan < item.quan
    line = xprname(mon, item, obj_to_let(item), dot=not total_of, quan=quan)
    total = f" ({item.quan} in total)." if total_of and verbose else ""
    return f"{prefix}{' ' if prefix else ''}{line}{total}"


def _slot(mon: Monster, mask: int) -> Optional[Item]:
    """The item ``mon`` wears in slot ``mask`` (C: the uwep / uarm /
    uleft ... globals; the port reads the W_* bits through the worn
    scan -- PLAN-DROP phase C's one mechanism).  Local import: core.worn
    imports this module at module level."""
    from .worn import which_armor  # local import: worn imports invent

    return which_armor(None, mon, mask)


def tool_being_used(mon: Monster, item: Item) -> bool:
    """C: tool_being_used (src/invent.c 4749-4763): is this a tool that
    is IN USE -- worn (W_TOOL, the saddle) or a wielded / lit / attached
    one.  C's ``obj == uwep`` read is the W_WEP bit here; the lamplit /
    LEASH arms are named skips (no lamp or leash machinery).  "Can't
    simply check obj->owornmask" -- C's note -- because a plain tool in
    the pack is NOT in use."""
    if item.owornmask & (W_TOOL | W_SADDLE):
        return True
    if item.oclass != int(ObjClass.TOOL):
        return False
    return bool(item.owornmask & W_WEP)


def display_wielded(world: World, mon: Monster) -> List[str]:
    """C: doprwep (src/invent.c 4601-4626) -- the wielded weapon(s).
    C's ``prinv(NULL, uwep, 0L)`` (and the alternate weapon under
    two-weapon combat) becomes the prinv lines; the empty-hand line is
    C's ``You("are %s.", empty_handed())`` (wield.c 157-166).

    C's menu_requested branch (the lets[] + dispinv_with_action menu)
    is the menu machinery, not here -- the port always takes the
    prinv half.
    """
    from . import wield  # local import: wield imports invent

    uwep = _slot(mon, W_WEP)
    if uwep is None:
        return [f"You are {wield.empty_handed(world, mon)}."]
    lines = [prinv(mon, uwep)]
    if mon.twoweap:
        swap = _slot(mon, W_SWAPWEP)
        if swap is not None:
            lines.append(prinv(mon, swap))
    return lines


def display_armor(mon: Monster) -> List[str]:
    """C: doprarm (src/invent.c 4652-4690) -- the worn armor.  C's
    noarmor(TRUE) empty line (4633) is the port's answer (the uskin
    "embedded in your skin" tail is a named skip -- no uskin);
    C's seven-slot lets[] order (uarm, uarmc, uarms, uarmh, uarmg,
    uarmf, uarmu, 4671-4684) is the port's slot order.  The
    dispinv_with_action menu collapses to the same listing shape as
    the rest of the display group (the Divergences note: the port's
    class headings, C's inuse_headers)."""
    pieces: List[Item] = []
    for mask in (W_ARM, W_ARMC, W_ARMS, W_ARMH, W_ARMG, W_ARMF, W_ARMU):
        it = _slot(mon, mask)
        if it is not None:
            pieces.append(it)
    if not pieces:
        return ["You are not wearing any armor."]
    return _display_lines(mon, pieces)


def display_rings(mon: Monster) -> List[str]:
    """C: doprring (src/invent.c 4693-4727) -- the worn rings, C's
    slot order (right, then left).  The meat-ring use_inuse_mode
    switch and the "Ring" / "Rings" alternate menu label (4703-4724)
    are menu-mode details, named skips -- the port's heading comes
    from the class table either way."""
    rings: List[Item] = []
    for mask in (W_RINGR, W_RINGL):
        it = _slot(mon, mask)
        if it is not None:
            rings.append(it)
    if not rings:
        return ["You are not wearing any rings."]
    return _display_lines(mon, rings)


def display_amulet(mon: Monster) -> List[str]:
    """C: dopramulet (src/invent.c 4730-4746) -- the worn amulet.
    C routes through dispinv_with_action (so 'm "' can reach it); the
    port lists it the same way as the rest of the group."""
    amul = _slot(mon, W_AMUL)
    if amul is None:
        return ["You are not wearing an amulet."]
    return _display_lines(mon, [amul])


def display_tools(mon: Monster) -> List[str]:
    """C: doprtool (src/invent.c 4766-4787) -- the tools in use
    (tool_being_used).  C's 52-letter lets[] overflow break (4775-4778)
    has no home in a Python list (named skip)."""
    tools = [it for it in mon.inventory if tool_being_used(mon, it)]
    if not tools:
        return ["You are not using any tools."]
    return _display_lines(mon, tools)


class BucTally(NamedTuple):
    """C: tally_BUCX's six out-parameters (invent.c 3625-3662).  C's
    ``ocp`` is dropped: its own comment (3631-3636) says it was a
    skipped-gold counter that is "not skipped anymore" -- C always
    returns 0 for it.  ``justpicked`` reads C's ``pickup_prev``, which
    the port's Item does not carry (no just-picked bookkeeping), so it
    is always 0 -- the C field's default state."""

    blessed: int
    uncursed: int
    cursed: int
    unknown: int
    justpicked: int


def count_buc(
    mon: Monster,
    buc_type: int,
    filter_func: Optional[Callable[[Item], bool]] = None,
    goldx: bool = False,
) -> int:
    """C: count_buc (src/invent.c 3593-3621): how many of the pack are
    in one BUC state.  ``goldx`` is C's flags.goldX (coins count as
    UNKNOWN when set, UNCURRED otherwise -- options.c's default is off,
    so the parameter defaults to C's default).  C's Cleric arm (3600-
    3601, the per-item bknown write) is a named skip: no roles, and the
    write belongs to the identification system (PLAN-INVENT §7).
    """
    count = 0
    for it in mon.inventory:
        if filter_func is not None and not filter_func(it):
            continue
        # coins are either uncursed or unknown based upon the option
        if it.oclass == int(ObjClass.COIN):
            if buc_type == (BUC_UNKNOWN if goldx else BUC_UNCURSED):
                count += 1
            continue
        if not it.bknown:
            if buc_type == BUC_UNKNOWN:
                count += 1
        elif it.blessed:
            if buc_type == BUC_BLESSED:
                count += 1
        elif it.cursed:
            if buc_type == BUC_CURSED:
                count += 1
        else:  # neither blessed nor cursed => uncursed
            if buc_type == BUC_UNCURSED:
                count += 1
    return count


def tally_bucx(mon: Monster, goldx: bool = False) -> BucTally:
    """C: tally_BUCX (src/invent.c 3625-3662): all the BUC states at
    once -- C's six out-parameters become the BucTally (``ocp`` dropped,
    always 0 in C; ``justpicked`` reads C's pickup_prev, no field).
    C's ``by_nexthere`` arm walks a floor pile's chain; the port's
    display group is pack-only (a floor tally would take the items_at
    list -- no caller yet)."""
    blessed = uncursed = cursed = unknown = 0
    for it in mon.inventory:
        if it.oclass == int(ObjClass.COIN):
            if goldx:
                unknown += 1
            else:
                uncursed += 1
            continue
        if not it.bknown:
            unknown += 1
        elif it.blessed:
            blessed += 1
        elif it.cursed:
            cursed += 1
        else:
            uncursed += 1
    return BucTally(blessed, uncursed, cursed, unknown, 0)


def count_contents(
    world: World,
    container: Item,
    nested: bool = True,
    quantity: bool = True,
) -> int:
    """C: count_contents (src/invent.c 3665-3697): how much is inside a
    container -- ``nested`` walks the nested containers (C's
    Has_contents is ``cobj != NULL``, the port's non-empty
    ``contents``), ``quantity`` counts every piece vs one per stack.

    C's ``everything`` / ``newdrop`` arms (the unpaid / shop filter,
    3680-3693) need ``Item.unpaid`` -- PLAN-SPECIAL-ROOMS -- so the
    port counts EVERYTHING (C's everything=TRUE arm) and the shoppy
    costly_spot walk is a named skip.
    """
    count = 0
    for oid in container.contents:
        otmp = world.items.get(oid)
        if otmp is None:
            continue
        if nested and otmp.contents:
            count += count_contents(world, otmp, nested, quantity)
        count += otmp.quan if quantity else 1
    return count


def collect_obj_classes(items: List[Item]) -> str:
    """C: collect_obj_classes (src/pickup.c 101-118): the DISTINCT class
    glyphs of a list, in walk order (C fills the caller's buffer and
    returns the count; the port returns the glyph string -- the count
    is ``len()``).  dotypeinv's prompt vocabulary (3929).  C's
    ``filter`` parameter has no ported caller and is not taken.
    """
    glyphs = ""
    for it in items:
        g = _class_sym(it)
        if g and g not in glyphs:
            glyphs += g
    return glyphs


class TypePick(NamedTuple):
    """What dotypeinv resolved: ``letters`` the inventory letters to
    list (C's query_objlist answer, 4064-4072 -- the port has no menu,
    so the listing IS the answer) and ``text`` C's "You have no %s
    objects%s." line for a class the hero carries nothing of (4046-
    4050; empty when the class has items)."""

    letters: List[str]
    text: str


def dotypeinv(
    mon: Monster,
    choice: Optional[str] = None,
    goldx: bool = False,
) -> Optional[TypePick]:
    """C: dotypeinv (src/invent.c 3872-4078) -- the `I` command's class
    prompt, the CORE half (decision 7's split: the front-end asks, the
    core validates).  ``choice`` is C's ``c``: a class glyph, or one of
    the BUC letters 'B' 'U' 'C' 'X' (3938-3947, the prompt vocabulary
    ``collect_obj_classes`` builds); None asks for it (the caller
    reads ``invent_type_prompt`` and the choices).  The empty-pack
    answer (3890-3893, C's "You aren't carrying anything." -- the
    prompt's own you-contraction) is C's own.

    The menu arms (the FULL / PARTIAL menustyle branch, 3901-3925,
    and the query_objlist multi-pick) are the menu machinery, not
    here.  C's unpaid / billx arms ('u' / 'x', 3989-4003) are
    PLAN-SPECIAL-ROOMS.  C's COIN_CLASS -> doprgold branch is inside
    `#if 0` (4009-4016) and stays dead: gold lists through its own
    class glyph like any other class.
    """
    if not mon.inventory:
        return TypePick([], "You aren't carrying anything.")
    if choice is None:
        return None  # the caller must ask (the prompt's vocabulary)
    if choice in ("B", "U", "C", "X"):
        # C 4005-4006: the BUC letters are not classes but are
        # understood by this_type_only (3839-3869) -- the same filter
        # _buc_letters walks, coin arm included (3845-3849)
        buc = {"B": BUC_BLESSED, "U": BUC_UNCURSED, "C": BUC_CURSED, "X": BUC_UNKNOWN}[
            choice
        ]
        letters = _buc_letters(mon, buc, goldx)
        if not letters:
            # C 4046-4050: the line rides the switch's before / after
            # phrases (4019-4031) -- "You have no known to be blessed
            # objects." and friends
            before, after = _BUC_PHRASES[choice]
            return TypePick([], _no_such(before, after))
        return TypePick(letters, "")
    # a class glyph (C's def_char_to_objclass, 4008)
    oclass = _char_to_class(choice)
    if oclass is None:
        return TypePick([], _no_such(""))
    letters = [it.invlet for it in mon.inventory if it.oclass == oclass]
    if not letters:
        return TypePick([], _no_such("such "))
    return TypePick(letters, "")


def _buc_letters(mon: Monster, buc: int, goldx: bool) -> List[str]:
    """The pack's letters in one BUC state -- C's this_type_only filter
    (3839-3869) as a predicate: the coin arm (3845-3849, gold is
    UNKNOWN or UNCURRED by the option), then the bknown arms (3851-
    3866)."""
    letters: List[str] = []
    for it in mon.inventory:
        if it.oclass == int(ObjClass.COIN):
            want = BUC_UNKNOWN if goldx else BUC_UNCURSED
            if buc == want:
                letters.append(it.invlet)
        elif not it.bknown:
            if buc == BUC_UNKNOWN:
                letters.append(it.invlet)
        elif it.blessed:
            if buc == BUC_BLESSED:
                letters.append(it.invlet)
        elif it.cursed:
            if buc == BUC_CURSED:
                letters.append(it.invlet)
        else:
            if buc == BUC_UNCURSED:
                letters.append(it.invlet)
    return letters


def _char_to_class(c: str) -> Optional[int]:
    """C: def_char_to_objclass -- the prompt glyph back to its class
    (the reverse of DEF_OC_SYMS' sym; C reads the defsym table itself)."""
    for i in range(MAXOCLASSES):
        if DEF_OC_SYMS[i].sym == c:
            return i
    return None


# C: invent.c 4019-4031 -- the dotypeinv switch's before / after
# phrases (the "You have no %sobjects%s." line, 4048, and the menu
# title, 4053-4062)
_BUC_PHRASES = {
    "B": ("known to be blessed ", ""),
    "U": ("known to be uncursed ", ""),
    "C": ("known to be cursed ", ""),
    "X": ("", " whose blessed/uncursed/cursed status is unknown"),
}


def _no_such(before: str, after: str = "") -> str:
    """C 4048: ``You("have no %sobjects%s.", before, after)`` -- the
    class arm's "such " (4042) and the BUC arms' before/after phrases
    (4019-4044: "known to be blessed " ...).  C's mungspaces title
    assembly (4053-4062) is the menu title, not here."""
    return f"You have no {before}objects{after}."


def money_cnt(mon: Monster) -> int:
    """C: money_cnt (src/invent.c 1545-1554): the gold in the pack.
    A gold pile is ONE item whose ``quan`` is the amount, so this is a
    sum over the coin stacks (C reads the first COIN_CLASS stack only --
    an equivalent reading here because a coin stack always merges through
    ``addinv``; carried containers are ``hidden_gold``'s and are NOT
    counted here -- C's money_cnt does count containers, but the
    ``doprgold`` line adds them separately and nothing else reads the
    count yet)."""
    return sum(it.quan for it in mon.inventory if it.oclass == int(ObjClass.COIN))


def findgold(chain: List[Item]) -> Optional[Item]:
    """C: findgold (src/steal.c 44-52): the first GOLD_PIECE in a chain,
    else None.  "Deals in gold only, as leprechauns don't care for lesser
    coins" -- the walk tests ``otyp``, NOT the COIN class, so a stack of
    silver pieces does not count.  The C chain (``gi.invent`` or a
    monster's ``minvent``) is a pack list here; C returns a dangling
    pointer for "not found", the port returns None."""
    for it in chain:
        if it.otyp == int(ObjType.GOLD_PIECE):
            return it
    return None


def contained_gold(world: World, obj: Item, even_if_unknown: bool = False) -> int:
    """C: contained_gold (src/shk.c 3067-3083): the gold inside container
    ``obj`` and any nested containers.  Coins count by CLASS (C's
    ``otmp->oclass == COIN_CLASS`` -- lesser coins included here, unlike
    ``findgold``); a nested container only counts when its contents are
    KNOWN (``cknown``) or the caller asked for ALL gold
    (``even_if_unknown``)."""
    from .mkobj import is_container  # local import: mkobj imports invent

    value = 0
    for child_id in obj.contents:
        child = world.items.get(child_id)
        if child is None:
            continue
        if child.oclass == int(ObjClass.COIN):
            value += child.quan
        elif (
            is_container(child) and child.contents and (child.cknown or even_if_unknown)
        ):
            value += contained_gold(world, child, even_if_unknown)
    return value


def hidden_gold(world: World, mon: Monster, even_if_unknown: bool = False) -> int:
    """C: hidden_gold (src/vault.c 1260-1272): the gold carried inside
    containers.  ``even_if_unknown``: True = all gold, False = limit to
    known contents (``cknown``).  No writer of ``cknown`` exists yet, so
    the False arm reads 0 until the container phases land -- C's own
    default state before anything is ever looked into."""
    from .mkobj import is_container  # local import: mkobj imports invent

    value = 0
    for it in mon.inventory:
        if is_container(it) and it.contents and (it.cknown or even_if_unknown):
            value += contained_gold(world, it, even_if_unknown)
    return value


def doprgold(mon: Monster, hmoney: int = 0) -> str:
    """C: doprgold (src/invent.c 4553-4598), the verbose branch: the
    `$` command's wallet line.  ``hmoney`` is C's ``hidden_gold(FALSE)``
    (gold stashed in a carried container -- vault.c 1260-1272), a
    parameter because the C reads a global the pack walk fills; callers
    pass ``hidden_gold(world, mon)``.  The shop report
    (shopper_financial_report) stays PLAN-SPECIAL-ROOMS."""
    money = money_cnt(mon)
    if not money:
        buf = "Your wallet is empty"
    else:
        buf = f"Your wallet contains {money} {currency(money)}"
    if hmoney:
        # C 4574-4579: "and"/"more" when the wallet has money, "but"/
        # the currency noun when it does not
        conj = "and" if money else "but"
        noun = "more" if money else currency(hmoney)
        buf += f", {conj} you have {hmoney} {noun} stashed away in your pack"
    return buf + "."


__all__ = [
    "BUC_BLESSED",
    "BUC_CURSED",
    "BUC_UNCURSED",
    "BUC_UNKNOWN",
    "CONTAINED_SYM",
    "ENC_STAT",
    "EXT_ENCUMBER",
    "GOLD_SYM",
    "INVENT_TYPE_PROMPT",
    "BucTally",
    "TypePick",
    "collect_obj_classes",
    "count_buc",
    "count_contents",
    "display_amulet",
    "display_armor",
    "display_rings",
    "display_tools",
    "display_wielded",
    "dotypeinv",
    "gold_wt",
    "HANDS_SYM",
    "HVY_ENCUMBER",
    "INV_ORDER",
    "MAX_CARR_CAP",
    "MOD_ENCUMBER",
    "NOINVSYM",
    "OVERLOADED",
    "SLT_ENCUMBER",
    "UNENCUMBERED",
    "WT_HUMAN",
    "WT_WEIGHTCAP_SPARE",
    "WT_WEIGHTCAP_STRCON",
    "WT_WOUNDEDLEG_REDUCT",
    "addinv",
    "assigninvlet",
    "calc_capacity",
    "inv_weight",
    "max_capacity",
    "near_capacity",
    "weight_cap",
    "carry_obj_effects",
    "consume_obj_charge",
    "contained_gold",
    "currency",
    "delobj",
    "prinv",
    "tally_bucx",
    "tool_being_used",
    "findgold",
    "display_in_use",
    "display_inventory",
    "doname",
    "doprgold",
    "freeinv",
    "hidden_gold",
    "invlet_basic",
    "invletter_value",
    "is_inuse",
    "let_to_name",
    "merge_choice",
    "mergable",
    "merged",
    "money_cnt",
    "mshot_xname",
    "obj_to_let",
    "reorder_invent",
    "splittable",
    "stackobj",
    "useup",
    "useupall",
    "worn_suffix",
    "xprname",
]
