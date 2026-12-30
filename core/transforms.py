"""The object transform family (C: src/zap.c 1489-2126) -- the
PLAN-ITEMS phase H wave H2b port.

C ground truth (re-read against the clone this wave):

  obj_shudders        1489-1511 -- the wand / BUC / quantity odds of a
                                  zap actually altering the object.
  polyuse             1518-1553 -- use up at least minwt of the pile
                                  whose material is mat.
  create_polymon      1559-1647 -- some of the pile melds into a golem
                                  of the material kind.
  do_osshock          1650-1688 -- zap one floor stack: stamp the
                                  material into go.poly_zapped, split
                                  off a zapped portion and delete it.
  obj_unpolyable      1691-1697 -- the polymorph refusal set.
  poly_obj            1715-2003 -- replace an object with another type,
                                  preserving quantity / charges / BUC /
                                  erosion / worn slot; STRANGE_OBJECT is
                                  the random "polymorph" case.
  stone_to_flesh_obj  2006-2126 -- the SPE_STONE_TO_FLESH object arm.

The consumers wired with it (core/zap.py): bhito's WAN_POLYMORPH /
SPE_POLYMORPH arm (2205-2235) and SPE_STONE_TO_FLESH arm (2426-2428),
and bhitpile's go.poly_zapped head / tail (2479, 2498-2499).

Divergences (recorded, not papered over):

- the pile walk order: C walks objects[] head -> tail (the most
  recently placed first); the port walks World.items insertion order
  (oldest first), so polyuse consumes in the reverse order and
  create_polymon's "top of pile" (C's ``svl.level.objects[tx][ty]``)
  is the LAST element of items_at.
- C's LARGEST_INT overflow guards (do_osshock 1672-1673, polyuse
  1546-1549) are dead: the port quan is a plain int that never
  approaches it.
- svc.context.bypasses / obj->bypass (1494, 1525, 1567-1574, 2147):
  the port has no bypass bit; the guards are dead here (the poly-drop
  / revival-corpse / statue-contents callers are named skips).
- uball / uchain / uskin (1527, 1695): no punishment ball, no skin.
- SCR_MAIL (1531-1534, 1655-1658, 1760-1768): no mail.
- the costly_spot / addtobill / stolen_value / shopkeeper-anger tails
  (1538-1545, 1678-1684, 1979-2000, 2049-2054): shop-billing named
  skip.
- sokoban_guilt (1724-1725, 5569-5570): no sokoban.
- kill_egg / the hatch timer (1776): the port has no timeout.c; the
  egg arm writes spe / corpsenm and the timer stop is a no-op.
- set_corpsenm's hatch timer (1789): the port writes the field only
  (mkobj.set_corpsenm's standing STUB).
- the LEASH leashmon arm (1830-1839): Item has no leashmon field (the
  corpsenm overload reads NON_PM, so C's test is dead here too).
- Item.spestudied (1885-1894): the port has no spellbook study counter;
  the SPBOOK degrade block is a named skip (the polymorph re-roll loop
  above it is live).
- animate_statue (2041-2043): the STATUE arm of stone_to_flesh_obj is
  a named skip (no montraits / revival state); the figurine arm is
  live.
- obj_stop_timers (2055-2056): timers named skip.
- newsym (2124, 2234): the display redraw is the standing no-op.
- C's a_monnam (1645) reduces to an(mon.name) (the standing
  kick.py / detect.py reduction).
- C's Norep lines (2062-2063, 2120-2122): stone_to_flesh_obj returns
  C's int res; the port returns (res, messages) because the int cannot
  carry them (the recorded shape divergence).
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import Event, MessageEvent
from .objects import (
    BASES,
    OBJECTS,
    W_AMUL,
    W_ART,
    W_ARTI,
    W_ARMS,
    W_QUIVER,
    W_RINGL,
    W_RINGR,
    W_SWAPWEP,
    W_WEP,
    W_WEAPONS,
    Material,
    ObjClass,
    ObjType,
)
from .types import MM_NOMSG, Item, Monster, Pos, World, you

O = ObjType  # noqa: E741 -- the house alias for the object table

# C: charged_objs[] (zap.c 1701-1702) -- the classes whose spe carries
# across a polymorph (the wands / weapons / armour).
_CHARGED_OCLASSES = (int(ObjClass.WAND), int(ObjClass.WEAPON), int(ObjClass.ARMOR))


# ------------------------------------------------------------
# obj_shudders (C: zap.c 1489-1511)
# ------------------------------------------------------------


def obj_shudders(item: Item, rng) -> bool:
    """C: obj_shudders (zap.c 1489-1511) -- does a zap actually alter
    this object?  The odds: a wand or a cursed item 3 (half-life = 2
    zaps), a blessed item 12 (half-life = 8), everything else 8
    (half-life = 6); a quantity over 4 halves them ("large quantities
    of identical things").

    C's ``svc.context.bypasses && obj->bypass`` head is dead (the port
    has no bypass bit).  ONE draw: ``!rn2(zap_odds)``.
    """
    if int(item.oclass) == int(ObjClass.WAND):
        zap_odds = 3  # C 1497-1498: half-life = 2 zaps
    elif item.cursed:
        zap_odds = 3
    elif item.blessed:
        zap_odds = 12
    else:
        zap_odds = 8
    # C 1506-1508: adjust for large quantities of identical things.
    if item.quan > 4:
        zap_odds //= 2
    return rng.randint(0, zap_odds - 1) == 0


# ------------------------------------------------------------
# obj_unpolyable (C: zap.c 1691-1697; the unpolyable macro obj.h 429)
# ------------------------------------------------------------


def obj_unpolyable(world: World, item: Item, rng) -> bool:
    """C: obj_unpolyable (zap.c 1691-1697) -- the polymorph refusal:
    the four unpolyable otyps (the polymorph wand / spell / potion and
    the amulet of unchanging -- obj.h 429-432), the uball / uskin
    (dead here), or ``obj_resists(obj, 5, 95)`` (ONE rn2(100) draw;
    0..4 resists)."""
    otyp = int(item.otyp)
    if otyp in (
        int(O.WAN_POLYMORPH),
        int(O.SPE_POLYMORPH),
        int(O.POT_POLYMORPH),
        int(O.AMULET_OF_UNCHANGING),
    ):
        return True
    from .mkobj import obj_resists

    return obj_resists(world, item, 5, 95, rng)


# ------------------------------------------------------------
# The helpers poly_obj / stone_to_flesh_obj need
# ------------------------------------------------------------


def _dead_species(world: World, mndx: int) -> bool:
    """C: dead_species (mon.c 5660-5678) -- is the species (or its
    little form, the egg test) genocided?  The port reads
    ``World.mon_state.mvitals`` directly (the makemon G_GENOD shape)."""
    from .mondata import big_to_little
    from .monst_defs import G_GENOD, LOW_PM

    if mndx < LOW_PM:
        return True
    alt = big_to_little(mndx)
    return bool(
        (world.mon_state.mvitals[mndx].mvflags & G_GENOD)
        or (world.mon_state.mvitals[alt].mvflags & G_GENOD)
    )


def _fixup_oil(world: World, potion: Item, source: Optional[Item]) -> None:
    """C: fixup_oil (mkobj.c 2040-2063) -- the age / odiluted
    bookkeeping when an item turns into or out of a potion of oil.
    DRAW-FREE.  C's ``svm.moves`` (2058) is the turn counter -- the
    port reads ``world.turn``."""
    from .mkobj import MAX_OIL_IN_FLASK

    if int(potion.otyp) == int(O.POT_OIL):
        if source is not None and int(source.otyp) == int(O.POT_OIL):
            potion.age = source.age
        else:
            potion.age = MAX_OIL_IN_FLASK
    elif source is not None and int(source.otyp) == int(O.POT_OIL):
        if potion.age == source.age:
            potion.age = world.turn  # C: svm.moves
        if source.age < MAX_OIL_IN_FLASK:
            potion.odiluted = True


def _wearslot_bits(item: Item) -> int:
    """C: wearslot (worn.c) -- the slot bit(s) an item CAN occupy (the
    armor branch from the oc_armcat, BOTH ring bits, the amulet bit).
    The poly_obj worn-swap narrows it against the old mask (C
    1942-1943); the port's core.worn._wear_mask picks the left ring
    FIRST, which would lose a W_RINGR slot, so this reads C's wearslot
    shape instead."""
    from .worn import armor_slot

    mask = armor_slot(item)
    if mask:
        return mask
    otyp = int(item.otyp)
    if int(O.RIN_ADORNMENT) <= otyp <= int(O.RIN_PROTECTION_FROM_SHAPE_CHAN):
        return W_RINGL | W_RINGR
    if int(O.AMULET_OF_ESP) <= otyp <= int(O.AMULET_OF_YENDOR):
        return W_AMUL
    return 0


def _obj_pos(world: World, item: Item) -> Optional[Pos]:
    """The C ``get_obj_location(obj, &ox, &oy, 0)`` read (1914, 2023):
    the floor position, else the carrier's position (C's carried object
    has no ox/oy of its own; the port derives it)."""
    if item.pos is not None:
        return item.pos
    if item.carrier is not None:
        mon = world.actors.get(item.carrier)
        if mon is not None:
            return mon.pos
    return None


def _wielded(mon: Monster) -> Optional[Item]:
    """The item currently in the W_WEP slot (the C ``uwep`` read of the
    re-wear block, 1949 / 1954)."""
    from .worn import which_armor

    return which_armor(None, mon, W_WEP)


# ------------------------------------------------------------
# polyuse (C: zap.c 1518-1553)
# ------------------------------------------------------------


def polyuse(world: World, pile: List[Item], mat: int, minwt: int, rng) -> None:
    """C: polyuse (zap.c 1518-1553) -- use up at least ``minwt`` of the
    pile whose material is ``mat`` ("there's also a chance that other
    stuff will be used up.  Finally, there's a random factor here to
    keep from always using the stuff at the top of the pile").

    C walks the pile head -> tail; the port walks ``pile`` in
    ``World.items`` insertion order (the recorded divergence).  Per
    eligible item ONE draw: ``rn2(minwt + 1) != 0`` picks whether the
    material-match decides (C 1536-1537: ``(material == mat) ==
    (rn2(minwt + 1) != 0)`` uses the item up).  The bypass / uball /
    uchain / SCR_MAIL skips and the costly_spot billing are named
    skips; ``obj_resists(otmp, 0, 0)`` keeps C's draw shape (the
    lottery runs; the answer is FALSE in the no-artifact subset)."""
    from .invent import delobj
    from .mkobj import obj_resists

    for item in list(pile):
        if minwt <= 0:
            break
        if world.items.get(item.id) is not item:
            continue  # already gone (C 2493's where guard, in-walk)
        if obj_resists(world, item, 0, 0, rng):
            continue  # C 1529-1530: preserve unique objects
        row = OBJECTS[int(item.otyp)]
        if (int(row.material) == mat) == (rng.randint(0, minwt) != 0):
            # C 1538-1545: costly_spot billing -- named skip.
            minwt -= item.quan  # C 1546-1549: the LARGEST_INT arm dead
            delobj(world, item.id)


# ------------------------------------------------------------
# create_polymon (C: zap.c 1559-1647)
# ------------------------------------------------------------


def _golem_kind(okind: int, rng) -> Tuple[int, str]:
    """C: create_polymon's switch (1581-1635) -- the (pm_index,
    material word) pair for the stamped material ``okind``."""
    from .monst import PM_NAMES

    def pm(name: str) -> int:
        return PM_NAMES.index(name)

    if okind in (
        int(Material.IRON),
        int(Material.METAL),
        int(Material.MITHRIL),
    ):
        return pm("iron golem"), "metal "
    if okind in (
        int(Material.COPPER),
        int(Material.SILVER),
        int(Material.PLATINUM),
        int(Material.GEMSTONE),
        int(Material.MINERAL),
    ):
        # C 1593: rn2(2) ? PM_STONE_GOLEM : PM_CLAY_GOLEM
        stone = rng.randint(0, 1) == 1
        return (pm("stone golem") if stone else pm("clay golem")), "lithic "
    if okind in (0, int(Material.FLESH)):
        # C 1596-1601: there is no flesh type, but all food is type 0.
        return pm("flesh golem"), "organic "
    if okind == int(Material.WOOD):
        return pm("wood golem"), "wood "
    if okind == int(Material.LEATHER):
        return pm("leather golem"), "leather "
    if okind == int(Material.CLOTH):
        return pm("rope golem"), "cloth "
    if okind == int(Material.BONE):
        return pm("skeleton"), "bony "
    if okind == int(Material.GOLD):
        return pm("gold golem"), "gold "
    if okind == int(Material.GLASS):
        return pm("glass golem"), "glassy "
    if okind == int(Material.PAPER):
        return pm("paper golem"), "paper "
    # C 1630-1634: if all else fails...
    return pm("straw golem"), ""


def create_polymon(world: World, pile: List[Item], okind: int, rng) -> List[Event]:
    """C: create_polymon (zap.c 1559-1647) -- some of the pile melds
    into a monster, preferably a golem of the material kind ``okind``
    (the material do_osshock stamped into ``World.poly_zapped``).

    ``pile`` is the square's floor pile (``World.items_at`` order);
    C's head (``svl.level.objects[tx][ty]``) is the LAST element --
    the recorded divergence.  C's bypass skip at 1567-1574 is dead
    (no bypass bit).  Returns the message event(s)."""
    from .hacklib_inflection import an
    from .makemon import makemon
    from .monst import MONS
    from .monst_defs import G_GENOD
    from .vision import can_see

    head = pile[-1] if pile else None
    # C 1576-1578: no golems if you zap only one object -- not enough
    # stuff.
    if head is None or (len(pile) == 1 and head.quan == 1):
        return []

    pm_index, material = _golem_kind(okind, rng)
    row = MONS[pm_index]
    assert row is not None
    # C 1637-1638: a genocided species creates nothing (mdat stays NULL
    # -> makemon's random pick); the port passes None through.
    mdat = row if not (world.mon_state.mvitals[pm_index].mvflags & G_GENOD) else None
    mtmp = makemon(world, rng, mdat, head.pos or (0, 0), MM_NOMSG)
    # C 1641: polyuse(obj, okind, mons[pm_index].cwt).
    polyuse(world, pile, okind, row.cwt, rng)

    events: List[Event] = []
    if mtmp is not None and can_see(world, mtmp.pos):
        # C 1643-1646: a_monnam reduces to an(mon.name).
        events.append(
            MessageEvent(
                f"Some {material}objects meld, and {an(mtmp.name)} "
                "arises from the pile!"
            )
        )
    return events


# ------------------------------------------------------------
# do_osshock (C: zap.c 1650-1688)
# ------------------------------------------------------------


def do_osshock(world: World, item: Item, rng) -> None:
    """C: do_osshock (zap.c 1650-1688) -- zap one floor stack: stamp
    the material into ``World.poly_zapped`` (bhitpile's create_polymon
    tail reads it), then split off a zapped portion and delete it --
    "if quan > 1 then some will survive intact" (C 1670-1676: C
    reassigns obj to the split result -- the child -- and delobj's THAT;
    the parent keeps quan - rnd(quan - 1) and survives).

    Draws: while ``poly_zapped < 0``, up to ``quan`` rolls of
    ``rn2(Luck + 45)`` (C 1663-1667; C's rn2 of a bound <= 1 answers
    0, so a Luck of -44 or lower stamps immediately); then, for
    quan > 1, ``rnd(quan - 1)`` = 1..quan-1.

    The SCR_MAIL head, the LARGEST_INT arm (1672-1673) and the
    costly_spot billing (1678-1684) are named skips."""
    from .attrib import luck
    from .invent import delobj
    from .mkobj import splitobj

    world.obj_zapped = True  # C 1659: go.obj_zapped = TRUE
    hero = world.hero
    row = OBJECTS[int(item.otyp)]
    if world.poly_zapped < 0:
        # C 1661-1668: some may metamorphose.
        bound = luck(hero) + 45
        for _ in range(item.quan):
            if bound <= 1:
                # C's rn2(x <= 1) answers 0 -- !rn2 is TRUE.
                world.poly_zapped = int(row.material)
                break
            if rng.randint(0, bound - 1) == 0:
                world.poly_zapped = int(row.material)
                break
    # C 1670-1676: if quan > 1 then some will survive intact.
    if item.quan > 1:
        child = splitobj(world, item, rng.randint(1, item.quan - 1))
        # C: delobj(obj) below deletes the CHILD (the split-off zapped
        # portion); the parent keeps its position and the survivor.
        delobj(world, child.id)
    # C 1678-1684: costly_spot billing -- named skip.


# ------------------------------------------------------------
# poly_obj (C: zap.c 1715-2003)
# ------------------------------------------------------------


def poly_obj(world: World, obj: Item, otyp_id: int, rng) -> Optional[Item]:
    """C: poly_obj (zap.c 1715-2003) -- polymorph the object to type
    ``otyp_id`` (``STRANGE_OBJECT`` = the random polymorph case, which
    may fuse n merged objects into 1).  The new object replaces ``obj``
    in its link chain (the port: the inventory list position / the
    container's contents slot / the floor position) and keeps C's
    preserved fields: quantity, no_charge, invlet, the charged-class
    ``spe``, ``recharged``, BUC, the erosion counters behind
    ``erosion_matters``, the box trap / poison state, the crocodile
    corpse -> boots special, the merge rule, and the per-class tails
    (the lamp / marker tool arms, the wand / potion / book re-roll
    loops, the gem transmutation backfire).

    Returns the new object (C's return; the port never answers None --
    C's ``wearmask_to_obj`` Null was the amulet-of-change destruction,
    which the port does not have).

    Named skips inside: sokoban_guilt (1724), SCR_MAIL (1760-1768),
    the egg's kill_egg timer (1776), Item.spestudied (1885-1894), the
    LEASH arm (1830-1839), the shopkeeper-anger tail (1979-2000),
    fracture_rock on the boulder-into-liquid arm (1972-1973)."""
    from .invent import _is_box, delobj
    from .mkobj import (
        delete_contents,
        mkobj,
        mksobj,
        rnd_class,
        set_corpsenm,
        weight,
    )
    from .worn import (
        erosion_matters,
        is_corrodeable,
        is_crackable,
        is_damageable,
        is_flammable,
        is_rottable,
        is_rustprone,
    )

    can_merge = otyp_id == int(O.STRANGE_OBJECT)
    in_inventory = obj.carrier is not None
    # C 1724-1725: sokoban_guilt -- named skip (no sokoban).

    # --- make the new object (C 1726-1751) ---
    if can_merge:
        # C 1726-1740: preserve symbol -- up to 3 tries to keep the
        # magic-or-not status of the new item the same as the old.
        # (The UNICORN_HORN degraded_horn arm is dead: no such field.)
        magic_obj = bool(OBJECTS[int(obj.otyp)].magic)
        try_limit = 3
        otmp: Optional[Item] = None
        while True:
            if otmp is not None:
                delobj(world, otmp.id)
            # C 1738: mkobj(obj->oclass, FALSE) -- the init flag is
            # FALSE (the object is not initialised; C's mksobj runs
            # its !init tail only).
            otmp = mkobj(world, rng, int(obj.oclass), False, False)
            try_limit -= 1
            if try_limit <= 0 or bool(OBJECTS[int(otmp.otyp)].magic) == magic_obj:
                break
    else:
        # C 1741-1751: literally replace obj with this new thing.
        otmp = mksobj(world, rng, otyp_id, False, False)
        # C's USES_CORPSENM pair (CORPSE / STATUE / FIGURINE): the
        # corpsenm carries over.
        if int(obj.otyp) in (
            int(O.CORPSE),
            int(O.STATUE),
            int(O.FIGURINE),
        ) and int(
            otyp_id
        ) in (int(O.CORPSE), int(O.STATUE), int(O.FIGURINE)):
            set_corpsenm(world, otmp, obj.corpsenm)

    assert otmp is not None
    # --- preserve quantity / no_charge / invlet (C 1753-1759) ---
    otmp.quan = obj.quan
    otmp.no_charge = obj.no_charge
    if in_inventory:
        otmp.invlet = obj.invlet
    # C 1760-1768: SCR_MAIL -- named skip (no mail).

    # --- avoid abusing eggs laid by you (C 1770-1793) ---
    if int(obj.otyp) == int(O.EGG) and obj.spe:
        from .mondata import can_be_hatched
        from .monst_defs import NON_PM, NUMMONS

        # first, turn into a generic egg (C 1774-1782).  C's kill_egg
        # stops the hatch timer -- the port has no timer, no-op.
        if int(otmp.otyp) != int(O.EGG):
            otmp.otyp = int(O.EGG)
            otmp.oclass = int(ObjClass.FOOD)
            otmp.name = OBJECTS[int(O.EGG)].name or otmp.name
            otmp.owt = weight(world, otmp)
        otmp.corpsenm = NON_PM
        otmp.spe = 0
        # now change it into something laid by the hero (C 1784-1792).
        # C's random_monster(rn2) is rn2(NUMMONS) (display.h 186).
        tryct = 100
        while tryct > 0:
            tryct -= 1
            mnum = can_be_hatched(rng.randint(0, NUMMONS - 1), rng)
            if mnum != NON_PM and not _dead_species(world, mnum):
                otmp.spe = 1  # laid by hero
                set_corpsenm(world, otmp, mnum)  # hatch timer: no-op
                break

    # --- keep special fields (C 1795-1810) ---
    if int(otmp.oclass) in _CHARGED_OCLASSES:
        otmp.spe = obj.spe  # C 1796-1797: the charged_objs classes
    otmp.recharged = obj.recharged
    otmp.cursed = obj.cursed
    otmp.blessed = obj.blessed
    if erosion_matters(otmp):
        if is_flammable(otmp) or is_rustprone(otmp) or is_crackable(otmp):
            otmp.oeroded = obj.oeroded
        if is_corrodeable(otmp) or is_rottable(otmp):
            otmp.oeroded2 = obj.oeroded2
        if is_damageable(otmp):
            otmp.oerodeproof = obj.oerodeproof

    # --- keep chest/box traps and poisoned ammo if we may (C 1812-1816) ---
    from .weapon import is_poisonable

    if obj.otrapped and _is_box(otmp):
        otmp.otrapped = True
    if obj.opoisoned and is_poisonable(otmp):
        otmp.opoisoned = True

    # --- crocodile corpse -> low boots (C 1818-1829) ---
    if can_merge and int(obj.otyp) == int(O.CORPSE):
        from .monst import PM_NAMES

        if obj.corpsenm == PM_NAMES.index("crocodile"):
            otmp.otyp = int(O.LOW_BOOTS)
            otmp.oclass = int(ObjClass.ARMOR)
            otmp.name = OBJECTS[int(O.LOW_BOOTS)].name or otmp.name
            otmp.spe = 0
            otmp.oeroded = 0
            otmp.oerodeproof = True
            otmp.quan = 1
            otmp.cursed = False

    # C 1830-1839: the LEASH leashmon arm -- named skip (no field;
    # C's test reads NON_PM here too).
    # --- no box contents (C 1841-1843) ---
    if otmp.contents:
        delete_contents(world, otmp)

    # --- 'n' merged objects may be fused into 1 (C 1845-1848) ---
    newrow = OBJECTS[int(otmp.otyp)]
    if otmp.quan > 1 and (
        not newrow.merge or (can_merge and otmp.quan > rng.randint(0, 999))
    ):
        otmp.quan = 1

    # --- the per-class tails (C 1850-1905) ---
    oclass = int(otmp.oclass)
    if oclass == int(ObjClass.TOOL):
        if int(otmp.otyp) == int(O.MAGIC_LAMP):
            otmp.otyp = int(O.OIL_LAMP)
            otmp.name = OBJECTS[int(O.OIL_LAMP)].name or otmp.name
            otmp.age = 1500  # C 1854: "best" oil lamp possible
        elif int(otmp.otyp) == int(O.MAGIC_MARKER):
            otmp.recharged = 1  # C 1856: degraded quality
    elif oclass == int(ObjClass.WAND):
        while int(otmp.otyp) in (int(O.WAN_WISHING), int(O.WAN_POLYMORPH)):
            otmp.otyp = rnd_class(world, rng, int(O.WAN_LIGHT), int(O.WAN_LIGHTNING))
        # C 1864-1867: altering degrades the quality (recharge_limit).
        if otmp.recharged < rng.randint(0, 6):
            otmp.recharged += 1
    elif oclass == int(ObjClass.POTION):
        while int(otmp.otyp) == int(O.POT_POLYMORPH):
            otmp.otyp = rnd_class(world, rng, int(O.POT_GAIN_ABILITY), int(O.POT_WATER))
        # C 1873-1875: potions of oil use age differently.
        if int(otmp.otyp) == int(O.POT_OIL) or int(obj.otyp) == int(O.POT_OIL):
            _fixup_oil(world, otmp, obj)
    elif oclass == int(ObjClass.SPBOOK):
        while int(otmp.otyp) == int(O.SPE_POLYMORPH):
            otmp.otyp = rnd_class(
                world, rng, BASES[int(ObjClass.SPBOOK)], int(O.SPE_BLANK_PAPER)
            )
        # C 1881-1894: the spbestudied degrade block -- named skip (no
        # Item.spestudied; the scrolls.py standing note).
    elif oclass == int(ObjClass.GEM):
        # C 1897-1904: transmutation backfire -- a mineral stack
        # polymorphed into a non-mineral gem keeps some material lost.
        if (
            otmp.quan > rng.randint(1, 4)
            and int(OBJECTS[int(obj.otyp)].material) == int(Material.MINERAL)
            and int(newrow.material) != int(Material.MINERAL)
        ):
            otmp.otyp = int(O.ROCK)
            otmp.name = OBJECTS[int(O.ROCK)].name or otmp.name
            otmp.quan //= 2
    # refresh the weight for the final otyp.
    otmp.owt = weight(world, otmp)

    # --- the swap (C 1910-1977) ---
    ox, oy = _obj_pos(world, obj) or (0, 0)
    # C 1915: old_wornmask excludes the artifact bits.
    old_wornmask = obj.owornmask & ~(int(W_ART) | int(W_ARTI))
    mon: Optional[Monster] = (
        world.actors.get(obj.carrier) if obj.carrier is not None else None
    )
    if in_inventory and mon is not None:
        # C 1918-1965: the inventory swap -- freeinv_core / addinv are
        # in-place here (the list position carries the chain slot).
        idx = mon.inventory.index(obj)
        # C 1942-1943: the new worn mask -- weapons keep it, everything
        # else narrows wearslot(otmp) against the old bits.
        if old_wornmask & W_WEAPONS:
            new_wornmask = old_wornmask
        else:
            new_wornmask = _wearslot_bits(otmp) & old_wornmask
        # C 1944: remove_worn_item(obj, TRUE) -- the port clears the
        # slot bits first (setworn's displacement scan), then drops
        # the old mask so delobj's setnotworn is a no-op.
        if old_wornmask:
            from .worn import setworn

            setworn(mon, None, old_wornmask)
            obj.owornmask = 0
        mon.inventory[idx] = otmp
        otmp.carrier = mon.id
        otmp.lev = mon.lev
        # C 1946-1964: re-wear the new form in the same slot.
        if new_wornmask:
            from .wield import set_twoweap, setuqwep, setuswapwep, setuwep
            from .weapon import bimanual

            was_twohanded = bimanual(obj)
            was_twoweap = you(mon).twoweap
            if new_wornmask & W_WEP:
                from .worn import which_armor

                no_shield = which_armor(world, mon, W_ARMS) is None
                if was_twohanded or not bimanual(otmp) or no_shield:
                    setuwep(world, mon, otmp)
                wielded = _wielded(mon)
                if was_twoweap and wielded is not None and not bimanual(wielded):
                    set_twoweap(world, mon, True)
            elif new_wornmask & W_SWAPWEP:
                if was_twohanded or not bimanual(otmp):
                    setuswapwep(world, mon, otmp)
                if was_twoweap:
                    set_twoweap(world, mon, True)
            elif new_wornmask & W_QUIVER:
                setuqwep(world, mon, otmp)
            elif new_wornmask:
                # C 1958-1963: setworn + set_wear(otmp) -- the port's
                # setworn + the <Type>_on hooks through process_events.
                from .rules import process_events
                from .worn import _type_on, setworn

                setworn(mon, otmp, new_wornmask)
                process_events(
                    world, _type_on(world, mon, otmp, new_wornmask, rng), rng
                )
                # C: otmp = wearmask_to_obj(new_wornmask) -- never Null
                # here (no amulet-of-change destruction).
    elif obj.pos is not None:
        # C 1966-1977: the floor swap -- the boulder block-point arms.
        # fracture_rock on the boulder-into-liquid arm is a named skip.
        old_boulder = int(obj.otyp) == int(O.BOULDER)
        new_boulder = int(otmp.otyp) == int(O.BOULDER)
        if old_boulder and not new_boulder:
            from .vision import does_block, unblock_point

            if not does_block(world, (ox, oy)):
                unblock_point(world, (ox, oy))
        elif not old_boulder and new_boulder:
            from .vision import block_point, does_block

            if does_block(world, (ox, oy)):
                block_point(world, (ox, oy))
        otmp.pos = obj.pos
        otmp.lev = obj.lev
    else:
        # contained (C's OBJ_CONTAINED replace_object): the parent's
        # contents slot carries the new id.
        for parent in world.items.values():
            if obj.id in parent.contents:
                idx = parent.contents.index(obj.id)
                parent.contents[idx] = otmp.id
                break
    # C 1979-2000: the shopkeeper-anger tail -- named skip.
    delobj(world, obj.id)
    return otmp


# ------------------------------------------------------------
# stone_to_flesh_obj (C: zap.c 2006-2126)
# ------------------------------------------------------------


def stone_to_flesh_obj(world: World, obj: Item, rng) -> Tuple[int, List[str]]:
    """C: stone_to_flesh_obj (zap.c 2006-2126) -- the
    SPE_STONE_TO_FLESH object arm: "stone-to-flesh spell hits and
    maybe transforms or animates obj".  Returns ``(res, messages)``:
    C's ``res`` (1 = the object was affected) and C's Norep lines
    (the "figurine animates" / the smell lines -- C's int return
    cannot carry them; the port's shape divergence).

    The gates: the material must be MINERAL or GEMSTONE (2016-2018),
    then ``obj_resists(obj, 2, 98)`` (2020-2021 -- ONE rn2(100) draw;
    0..1 resists).  The class arms: ROCK / TOOL (the boulder ->
    ENORMOUS_MEATBALL, the figurine -> the monster, the statue ->
    ``animate_statue`` NAMED SKIP), RING -> MEAT_RING, WAND ->
    MEAT_STICK, GEM -> MEATBALL, WEAPON / default -> res = 0.  The
    smell tail (2111-2123): the monk / vegetarian-conduct /
    carnivorous-form ladder."""
    from .mkobj import obj_resists
    from .mondata import PM_NAMES, carnivorous, is_golem, vegetarian
    from .monst import MONS
    from .role import role_if

    row = OBJECTS[int(obj.otyp)]
    if int(row.material) not in (int(Material.MINERAL), int(Material.GEMSTONE)):
        return 0, []
    # Heart of Ahriman usually resists; ordinary items rarely do.
    if obj_resists(world, obj, 2, 98, rng):
        return 0, []

    oox, ooy = _obj_pos(world, obj) or (0, 0)
    res = 1  # C 2014: affected object by default
    smell = False
    messages: List[str] = []
    oclass = int(row.oclass)
    if oclass in (int(ObjClass.ROCK), int(ObjClass.TOOL)):
        otyp = int(obj.otyp)
        if otyp == int(O.BOULDER):
            poly_obj(world, obj, int(O.ENORMOUS_MEATBALL), rng)
            smell = True
        elif otyp == int(O.STATUE):
            # C 2041-2043: animate_statue -- named skip (no montraits /
            # revival state); the statue stays stone.
            res = 1
        elif otyp == int(O.FIGURINE):
            ptr = MONS[obj.corpsenm] if 0 <= obj.corpsenm < len(MONS) else None
            if ptr is None:
                res = 0
            elif is_golem(ptr):
                # C 2033-2034 + 2044-2064: the figurine golem arm --
                # a golem statue transforms into a flesh golem.
                golem_xform = obj.corpsenm != PM_NAMES.index("flesh golem")
                mon = _animate_figurine(world, obj, ptr, (oox, ooy), rng, golem_xform)
                if mon is None:
                    res = _corpse_tail(world, obj, ptr, (oox, ooy), rng)
                else:
                    messages += _drain_messages()
            else:
                if vegetarian(ptr):
                    # C 2035-2040: don't animate monsters that aren't
                    # flesh -- a meatball instead.
                    poly_obj(world, obj, int(O.MEATBALL), rng)
                    smell = True
                else:
                    mon = _animate_figurine(world, obj, ptr, (oox, ooy), rng, False)
                    if mon is None:
                        res = _corpse_tail(world, obj, ptr, (oox, ooy), rng)
                    else:
                        messages += _drain_messages()
        else:
            # C 2085-2087: miscellaneous tool or unexpected rock.
            res = 0
    elif oclass == int(ObjClass.RING):
        poly_obj(world, obj, int(O.MEAT_RING), rng)
        smell = True
    elif oclass == int(ObjClass.WAND):
        poly_obj(world, obj, int(O.MEAT_STICK), rng)
        smell = True
    elif oclass == int(ObjClass.GEM):
        poly_obj(world, obj, int(O.MEATBALL), rng)
        smell = True
    else:
        # C 2102-2107: WEAPON_CLASS (crysknife) and everything else.
        res = 0

    if smell:
        # C 2111-2123: non-meat eaters smell meat, meat eaters smell
        # its flavor; monks are non-meat eaters regardless.
        hero = world.hero
        meat_eater = hero.mdata is not None and carnivorous(hero.mdata)
        if (
            role_if(world, PM_NAMES.index("monk"))
            or not you(hero).uconduct.unvegetarian
            or not meat_eater
        ):
            messages.append("You smell the odor of meat.")
        else:
            messages.append("You smell a delicious smell.")
    messages += _drain_messages()
    # C 2124: newsym(oox, ooy) -- the display redraw no-op.
    return res, messages


def _animate_figurine(
    world: World,
    obj: Item,
    ptr,
    pos: Pos,
    rng,
    golem_xform: bool,
) -> Optional[Monster]:
    """C: the FIGURINE arm of stone_to_flesh_obj (2044-2064) --
    ``makemon(ptr, oox, ooy, NO_MINVENT|MM_NOMSG)`` with the golem
    transform to a flesh golem, then the object's useup / delobj and
    the "figurine animates" line (the shop billing + the timer stop
    are named skips).  Returns the monster or None."""
    from .invent import delobj, useup
    from .makemon import makemon
    from .monst import MONS
    from .types import MmFlags
    from .vision import can_see

    if golem_xform and ptr is not None:
        from .monst import PM_NAMES

        if ptr.pmidx != PM_NAMES.index("flesh golem"):
            ptr = MONS[PM_NAMES.index("flesh golem")]
    mmflags = MmFlags(int(MmFlags.NO_MINVENT) | int(MM_NOMSG))
    mon = makemon(world, rng, ptr, pos, mmflags)
    if mon is not None:
        # C 2049-2054: the shop billing -- named skip.
        if obj.carrier is not None:
            useup(world, obj.carrier, obj)  # C 2057-2058: carried -> useup
        else:
            delobj(world, obj.id)
        if can_see(world, mon.pos):
            # C 2061-2063: pline_The("figurine %sanimates!", ...)
            prefix = "turns to flesh and " if golem_xform else ""
            _PENDING_MESSAGES.append(f"The figurine {prefix}animates!")
    return mon


def _corpse_tail(world: World, obj: Item, ptr, pos: Pos, rng) -> int:
    """C: the no-monster tail of the figurine arm (2066-2084) -- a
    genocided / unique species leaves res = 0 (no corpse either);
    otherwise the statue's contents drop (the bypass marking is a
    named skip) and the object becomes a CORPSE."""
    from .monst_defs import G_NOCORPSE, G_UNIQ

    if ptr is not None and (ptr.geno & (int(G_NOCORPSE) | int(G_UNIQ))) != 0:
        return 0
    # C 2076-2082: drop the contents (bypass_obj is a named skip).
    if obj.contents:
        for child_id in list(obj.contents):
            child = world.items.get(child_id)
            if child is not None:
                child.pos = pos
                child.carrier = None
                obj.contents.remove(child_id)
    poly_obj(world, obj, int(O.CORPSE), rng)
    return 1


# The figurine-arm messages of the current stone_to_flesh_obj call
# (C's Norep lines; the int return cannot carry them).  Drained by
# stone_to_flesh_obj after each arm; NOT a re-entrant channel -- the
# transform family is single-threaded per call.
_PENDING_MESSAGES: List[str] = []


def _drain_messages() -> List[str]:
    out = list(_PENDING_MESSAGES)
    _PENDING_MESSAGES.clear()
    return out
