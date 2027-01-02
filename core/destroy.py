"""Item destruction (C: src/zap.c 5626-6111 + 4611-4670 + 5666-5732,
src/trap.c 7163-7175, src/do_wear.c 3199-3256).

The pack-burn half of the breath / spell / explosion engine: a fire,
cold or lightning hit does not only damage the victim, it also chews
through the victim's inventory -- up to a damage-scaled number of
stacks, each stack losing a random third of its units, the losses
sometimes dealing collateral damage back to the carrier.  The worn
gear half (`burnarmor` / `erode_armor`) already lives in
`core.worn`; this module owns the *pack* half, the floor half
(`burn_floor_objects`) that `zap_over_floor` calls on a fire square,
and -- since Wave 224 -- the black dragon's disintegration kills
(`disintegrate_mon`, zap.c 4737-4770).

The functions, in C's call order:

- `destroyable` (zap.c 5627-5664) -- the eligibility gate: artifacts
  and the in-use lone item never burn; fire takes potions / scrolls /
  spellbooks / slime (never fire-magic rows); cold takes non-oil
  potions; lightning takes rings and wands (never shock-magic rows).
- `maybe_destroy_item` (zap.c 5812-5968) -- the per-stack guts: the
  per-type damage index and die, the per-unit `!rn2(3)` loss loop,
  the destruction line, the worn-slot clearing, `useup` / `m_useup`,
  and the hero's collateral `losehp` (or the monster's returned
  damage).
- `destroy_items` (zap.c 5979-6111) -- the reservoir-sampling walk:
  `limit = dmg_in // 5` (+1 on a remainder roll), the
  `i = (elig_stacks < limit) ? elig_stacks : rn2(elig_stacks)` pick
  that keeps the selection uniform, the levitation / water deferral
  (second pass), and the `dmg_out` sum.
- `inventory_resistance_check` (zap.c 5724-5732) + `u_adtyp_resistance_obj`
  (zap.c 5686-5718) -- the worn-resistance percentage that protects
  the hero's whole pack.
- `obj_resists` (zap.c 5490s) -- the always-immune rows plus the
  `rn2(100)` lottery.
- `ignite_items` (trap.c 7164-7175) -- the fire sibling: every
  unlit, unused ignitable item catches fire.  The port has no
  `Item.lamplit` and no ignitable rows, so this is a documented
  no-op (the call sites keep C's shape).
- `burn_floor_objects` (zap.c 4612-4670) -- the fire beam's floor
  half: scrolls / spellbooks / slime on the square lose a random
  third of their units, then `ignite_items` runs over the chain.
- `disintegrate_mon` (zap.c 4737-4770, Wave 224) -- the black
  dragon's disintegration kill: the "is disintegrated!" line, the
  pack wipe behind the `oresist_disintegration` gate (the DISINT_RES
  prop row, the `obj_resists(obj, 5, 50)` lottery, artifacts, and
  C's `mlifesaver` amulet), then `xkilled` (the hero's side) /
  `monkilled` (a monster's own blast).  C's `monkilled` /
  `xkilled` kill bookkeeping (the grave / bones / corpse sides) has
  no port consumer; the death itself rides the lethal
  `DamageEvent` (the `apply_damage` kill path), as in zhitu's DEATH
  arm.

Protocol (PLAN-ZAP-PURE): `destroy_items` and `maybe_destroy_item`
are EFFECT-YIELDING PRODUCERS -- they yield event batches and the
driver (`core.rules.run_effects`) applies each batch before the
producer resumes, so a later stack sees the applied world (C applies
every write inline too).  `destroy_items` RETURNS C's `dmg_out` (the
generator return, as `mcastu._mcast_paralyze`).  The eligibility
snapshot is captured BEFORE the first yield (a list of item ids), and
each destruction pass re-validates by id -- C's `oid` check (6099) --
because a `potionbreathe` / form change mid-walk can move items.

The naming of the destruction line (C 5917-5926) reads the item
through `invent.doname` with a `quan` override (the `xprname` count
shape): "One of ..." / "Some of ..." / "Both of ..." / "All of ..."
plus the verb.  C's `yname` / `Yname2` article handling is folded
into the port's `doname` (the documented PLAN-INVENT simplification);
the `cnt == 1 && quan == 1` case keeps the bare name ("scroll of
fire ...") exactly as C's `Yname2` does.

Adaptations (documented, not bugs; each names its owner):

- `obj->in_use` (C's "being used right now" flag) has no port field:
  the stand-in is `owornmask != 0` (a worn / wielded item is the
  only state the port can observe as "in use").  A lone wielded
  weapon is therefore never destroyed by a beam, as in C.
- The Book of the Dead glow line (5843-5850) is a named skip:
  `hcolor` has no port home yet.
- `potionbreathe` (5928-5932) is a named skip: the potion's
  were-form / poison side effects need `core/potion.py`'s
  `potionbreathe` port (the `potions` token).
- `Ring_gone` (5935) is a named skip: the ring's off-hook prop
  bookkeeping is the `prop-system` port; the worn slot still clears
  through `worn.setnotworn` (the `useup` path does it).
- `gc.current_wand` (5939-5941) has no port state: the port's
  `use_wand` reads the wand by type each time, so there is nothing
  to clear.
- The hero's collateral damage (5949-5965) rides a `DamageEvent`
  (the `rules.apply_damage` choke point, as in C's `losehp`), not
  a direct hp write; `exercise(A_STR, FALSE)` (5963) rides the
  `attrib.exercise` producer.
- The `u_carry` resistance reads use `props.has_property` (the
  hero's computed resistance); the monster side reads
  `mondata.resists_fire` / `resists_elec` (the `PerMonst.mresists`
  bit test).  C's `Resists_Elem` worn-gear / artifact arms are
  named skips in `rules.resists` already.
- The levitation / water deferral (6077-6088) IS ported: a worn
  item whose row's `oc_oprop` is `Prop.LEVITATION` / `Prop.FLYING`
  and a `POT_WATER` for a were-form hero (`you(hero).ulycn >= 0`,
  `mkobj.is_ismnum` -- the port's `ismnum` stand-in) go on the
  second pass, after the rest of the pack.
- `burn_floor_objects`'s `u_caused` shop-billing half (`useupf`'s
  `costly_spot` / `addtobill`) is a named skip (the `shop-billing`
  token): the port's `_useupf` reduces to `useup` / `delobj`.
- `disintegrate_mon`'s `mlifesaver(mon)` read (the worn amulet of
  life saving, the one pack item C preserves so it can operate) has
  no port amulet state: the stand-in is the worn AMULET slot
  occupant (any amulet; the port has no life-saving amulet row).
  The `is_quest_artifact(obj)` gate reads `Item.oartifact` (the port
  carries artifact rows with it).

C's `disintegrate_arm` (do_wear.c 3199-3256) lives in `core.worn`
(the destroy-armor scroll and the black dragon's breath both route
there); this module is the PACK side, `core.worn` the WORN side.
"""

from __future__ import annotations

from typing import Generator, List, Optional, Tuple

from . import mondata
from .attrib import A_STR, exercise, luck
from .events import DamageEvent, Event, MessageEvent
from .invent import delobj, doname, useup
from .objects import OBJECTS, ObjClass, ObjType, Prop
from .objects_defs import W_AMUL, W_ARMG, W_ARMC, W_RING
from .props import has_property
from .types import DamageType, Item, Monster, Pos, World, you

DMG_DESTROY_SCALE = 5  # C: zap.c (above destroy_items): dmg / 5 stacks
MAX_ITEMS_DESTROYED = 20  # C: zap.c: largest number of stacks per call

# C: zap.c 5670s -- the destroy_strings table (the verb / plural /
# killer-reason rows indexed by dindx).  Externally referenced from
# trap.c (the fire-trap walk uses the same rows).
DESTROY_STRINGS = (
    ("freezes and shatters", "freeze and shatter", "shattered potion"),
    ("boils and explodes", "boil and explode", "boiling potion"),
    ("ignites and explodes", "ignite and explode", "exploding potion"),
    ("catches fire and burns", "catch fire and burn", "burning scroll"),
    ("catches fire and burns", "", "burning book"),
    ("turns to dust and vanishes", "", ""),
    ("breaks apart and explodes", "", "exploding wand"),
)

# C: zap.c 5666-5683 -- adtyp_to_prop (the AD_* -> prop_types map;
# 0 = no prop).
_ADTYP_TO_PROP = {
    3: Prop.COLD_RES,  # AD_COLD
    2: Prop.FIRE_RES,  # AD_FIRE
    6: Prop.SHOCK_RES,  # AD_ELEC
    8: Prop.ACID_RES,  # AD_ACID
    5: Prop.DISINT_RES,  # AD_DISN
}


def _rn2(rng, n: int) -> int:
    """C's rn2(n) for a duck-typed rng (the §4 house rule)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C's rnd(n) = rn2(n) + 1, for a duck-typed rng."""
    return _rn2(rng, n) + 1


def _canseemon(world: World, mon: Monster) -> bool:
    """C: canseemon(mon) -- the hero can see the monster (the
    `vision.can_see` of the monster's square, the mcastu stand-in)."""
    from .vision import can_see

    return can_see(world, mon.pos)


def _row(item: Item):
    """The `OBJECTS` row of a fine-identity item, or None."""
    if item.otyp == 0:
        return None
    return OBJECTS[item.otyp]


def _is_in_use(item: Item) -> bool:
    """C: `obj->in_use` (the "being used right now" flag).  The port
    has no such field; the stand-in is the worn mask -- a worn /
    wielded item is the only observable in-use state."""
    return item.owornmask != 0


# ------------------------------------------------------------
# obj_resists (C: zap.c 5490s)
# ------------------------------------------------------------


def obj_resists(world: World, item: Item, ochance: int, achance: int, rng) -> bool:
    """C: obj_resists (zap.c) -- the always-immune rows (Amulet of
    Yendor, Book of the Dead, Candelabrum of Invocation, Bell of
    Opening, Rider corpse) plus the `rn2(100) < (oartifact ? achance :
    ochance)` lottery.  The port has no artifacts (`oartifact` is
    always 0) and no Rider corpses, so the lottery always reads
    `ochance`; the four special rows stay literal."""
    if item.otyp in (
        int(ObjType.AMULET_OF_YENDOR),
        int(ObjType.SPE_BOOK_OF_THE_DEAD),
        int(ObjType.CANDELABRUM_OF_INVOCATION),
        int(ObjType.BELL_OF_OPENING),
    ):
        return True
    return _rn2(rng, 100) < ochance


# ------------------------------------------------------------
# inventory_resistance_check (C: zap.c 5666-5732)
# ------------------------------------------------------------


def u_adtyp_resistance_obj(world: World, adtyp: int) -> int:
    """C: u_adtyp_resistance_obj (zap.c 5686-5718) -- the percentage
    protection an equipped item gives the hero's pack: 99 for a
    worn / wielded / artifact source of the mapped resistance, 90 for
    a worn dwarvish cloak against FIRE / COLD, else 0.  The port's
    `has_property` is the computed extrinsic read (C's
    `u.uprops[prop].extrinsic & (W_ARMOR | W_ACCESSORY | W_WEP |
    W_ART)`)."""
    prop = _ADTYP_TO_PROP.get(adtyp)
    if prop is None:
        return 0
    if has_property(world, world.hero, prop):
        return 99
    if adtyp in (2, 3):  # AD_FIRE / AD_COLD
        from .worn import which_armor

        cloak = which_armor(world, world.hero, W_ARMC)
        if cloak is not None and cloak.otyp == int(ObjType.DWARVISH_CLOAK):
            return 90
    return 0


def inventory_resistance_check(world: World, adtyp: int, rng) -> bool:
    """C: inventory_resistance_check (zap.c 5724-5732) -- the
    `rn2(100) < prob` roll, spent ONLY when `prob` is non-zero."""
    prob = u_adtyp_resistance_obj(world, adtyp)
    if not prob:
        return False
    return _rn2(rng, 100) < prob


# ------------------------------------------------------------
# destroyable (C: zap.c 5627-5664)
# ------------------------------------------------------------


def destroyable(item: Item, adtyp: int) -> bool:
    """C: destroyable (zap.c 5627-5664) -- the eligibility gate.
    Pure: no draws, no world reads.  `in_use` is the worn-mask
    stand-in (module docstring)."""
    if item.oartifact:
        return False  # don't destroy artifacts
    if _is_in_use(item) and item.quan == 1:
        return False  # not available for destroying
    if adtyp == 2:  # AD_FIRE
        # fire-magic items are immune
        if item.otyp in (int(ObjType.SCR_FIRE), int(ObjType.SPE_FIREBALL)):
            return False
        if (
            item.otyp == int(ObjType.GLOB_OF_GREEN_SLIME)
            or item.oclass == int(ObjClass.POTION)
            or item.oclass == int(ObjClass.SCROLL)
            or item.oclass == int(ObjClass.SPBOOK)
        ):
            return True
    elif adtyp == 3:  # AD_COLD
        # non-water potions don't freeze and shatter (oil is water-like
        # in C's table -- POT_OIL is the exception)
        if item.oclass == int(ObjClass.POTION) and item.otyp != int(ObjType.POT_OIL):
            return True
    elif adtyp == 6:  # AD_ELEC
        if item.oclass not in (int(ObjClass.RING), int(ObjClass.WAND)):
            return False
        # electric-magic items are immune
        if item.otyp not in (
            int(ObjType.RIN_SHOCK_RESISTANCE),
            int(ObjType.WAN_LIGHTNING),
        ):
            return True
    return False


# ------------------------------------------------------------
# maybe_destroy_item (C: zap.c 5812-5968)
# ------------------------------------------------------------


def maybe_destroy_item(
    world: World, carrier: Monster, item: Item, dmgtyp: int, rng
) -> Generator[List[Event], List[Event], int]:
    """C: maybe_destroy_item (zap.c 5812-5968) -- the per-stack guts.
    An EFFECT-YIELDING PRODUCER returning C's `dmg` (the generator
    return).  Draws in C's order: the per-type die first (cold
    `rnd(4)`, fire potion `rnd(6)`, wand `rnd(10)`), then the
    per-unit `!rn2(3)` loss loop, then the `useup` / `m_useup`
    writes (through the choke points, no draws), then the hero's
    collateral damage.

    SKIP: zap.c 5843-5850 — needs display — the Book of the Dead glow line (the ``hcolor`` half; the skip itself is live)

    SKIP: zap.c 5934-5938 — needs prop-system — ``Ring_gone``'s prop bookkeeping (the worn slot still clears through ``useup``'s ``delobj``)
    """
    u_carry = carrier.is_hero
    vis = not u_carry and _canseemon(world, carrier)
    xresist = 0
    skip = 0
    chargeit = False
    quan = 0
    dmg = 0
    dindx = 0

    # external worn item protects inventory?
    if u_carry and inventory_resistance_check(world, dmgtyp, rng):
        return 0

    if dmgtyp == 3:  # AD_COLD
        quan = item.quan
        dindx = 0
        dmg = _rnd(rng, 4)
    elif dmgtyp == 2:  # AD_FIRE
        xresist = (
            1
            if (
                item.oclass != int(ObjClass.POTION)
                and item.otyp != int(ObjType.GLOB_OF_GREEN_SLIME)
                and (
                    has_property(world, carrier, Prop.FIRE_RES)
                    if u_carry
                    else (carrier.mdata is not None and mondata.resists_fire(carrier))
                )
            )
            else 0
        )
        if item.otyp == int(ObjType.SPE_BOOK_OF_THE_DEAD):
            skip = 1
            # SKIP: zap.c 5843-5850 — needs display — the Book of the Dead glow line (hcolor)
            return 0
        quan = item.quan
        if item.oclass == int(ObjClass.POTION):
            dindx = 1 if item.otyp != int(ObjType.POT_OIL) else 2
            dmg = _rnd(rng, 6)
        elif item.oclass == int(ObjClass.SCROLL):
            dindx = 3
            dmg = 1
        elif item.oclass == int(ObjClass.SPBOOK):
            dindx = 4
            dmg = 1
        elif item.oclass == int(ObjClass.FOOD):
            # only GLOB_OF_GREEN_SLIME (the eligibility gate)
            dindx = 1  # boil and explode
            dmg = (item.owt + 19) // 20
    elif dmgtyp == 6:  # AD_ELEC
        xresist = (
            1
            if (
                item.oclass != int(ObjClass.RING)
                and (
                    has_property(world, carrier, Prop.SHOCK_RES)
                    if u_carry
                    else (carrier.mdata is not None and mondata.resists_elec(carrier))
                )
            )
            else 0
        )
        quan = item.quan
        if item.oclass == int(ObjClass.RING):
            row = _row(item)
            if (
                (item.owornmask & W_RING)
                and u_carry
                and _ring_guard(world, carrier, item)
            ) or item.otyp == int(ObjType.RIN_SHOCK_RESISTANCE):
                skip += 1
            elif row is not None and row.charged and _rn2(rng, 3):
                chargeit = True
            else:
                dindx = 5
                dmg = 0
        elif item.oclass == int(ObjClass.WAND):
            dindx = 6
            dmg = _rnd(rng, 10)
    else:
        return 0  # C: skip = 1 + impossible(); the caller never passes it

    if chargeit:
        # FIXME in C: recharge only handles items in the hero's inventory
        if u_carry:
            from .scrolls import recharge

            yield recharge(world, carrier, item, 0, rng)
    elif not skip:
        osym = item.oclass
        if _is_in_use(item):
            quan -= 1  # one will be used up elsewhere
        cnt = 0
        for _ in range(quan):
            if not _rn2(rng, 3):
                cnt += 1
        if not cnt:
            return 0
        if u_carry or vis:
            if cnt == 1:
                mult = "" if quan == 1 else "One of "
            elif cnt < quan:
                mult = "Some of "
            elif quan == 2:
                mult = "Both of "
            else:
                mult = "All of "
            verb = DESTROY_STRINGS[dindx][1 if cnt > 1 else 0]
            # C: Yname2 for the 1-of-1 case (bare name), yname otherwise
            # (the count is the destroyed count, the port's doname shape)
            name = doname(carrier, item, quan=cnt if cnt != 1 or quan != 1 else 0)
            yield [MessageEvent(f"{mult}{name} {verb}!")]
        if u_carry:
            # C 5928-5932: the hero breathes a destroyed potion's vapours
            # (dmgtyp != AD_COLD, not breathless or has eyes)
            if (
                item.oclass == int(ObjClass.POTION)
                and dmgtyp != 3  # AD_COLD
                and carrier.mdata is not None
                and (
                    not mondata.breathless(carrier.mdata)
                    or mondata.haseyes(carrier.mdata)
                )
            ):
                from .potions import potionbreathe
                from .rules import run_effects

                _value, applied = run_effects(
                    world, potionbreathe(world, item, rng), rng
                )
                yield applied
            if item.owornmask:
                # Ring_gone / setnotworn: useup's delobj clears the
                # worn slot through setnotworn (the Ring_gone prop
                # bookkeeping stays a named skip)
                pass
        for _ in range(cnt):
            if u_carry:
                useup(world, carrier.id, item)
            else:
                from .mthrowu import m_useup

                m_useup(world, carrier, item)
            # useup / m_useup can delete the item mid-loop (quan hit 0);
            # C's loop re-reads obj->quan the same way (the stack is
            # gone, the remaining iterations are no-ops in practice
            # because cnt <= quan at loop start)
            if item.id not in world.items:
                break
        if dmg:
            if not u_carry:
                return 0 if xresist else dmg
            if xresist:
                yield [MessageEvent("You aren't hurt!")]
            else:
                how = DESTROY_STRINGS[dindx][2]
                one = cnt == 1
                if dmgtyp == 2 and osym == int(ObjClass.FOOD):
                    how = "exploding glob of slime"
                yield [
                    DamageEvent(
                        target=carrier.id,
                        amount=dmg,
                        damage_type=_damage_type(dmgtyp),
                        source=how if one else _plural(how),
                    )
                ]
                yield exercise(world, A_STR, False, rng)
    return dmg


def _plural(word: str) -> str:
    """C: makeplural (objnam.c) -- the killer-reason plural."""
    from .hacklib_inflection import makeplural

    return makeplural(word)


def _damage_type(adtyp: int) -> DamageType:
    """The DamageType for a destroy_items collateral hit."""
    return {
        3: DamageType.COLD,
        2: DamageType.FIRE,
        6: DamageType.LIGHTNING,
    }[adtyp]


def _ring_guard(world: World, carrier: Monster, item: Item) -> bool:
    """C 5878-5879: a worn ring is protected when the hero wears a
    non-metallic glove (`uarmg` and `!is_metallic(uarmg)`).  The
    port's `which_armor` scan answers `uarmg` (W_ARMG)."""
    from .worn import is_metallic, which_armor

    gloves = which_armor(world, carrier, W_ARMG)
    return gloves is not None and not is_metallic(gloves)


# ------------------------------------------------------------
# destroy_items (C: zap.c 5979-6111)
# ------------------------------------------------------------


def destroy_items(
    world: World, carrier: Monster, dmgtyp: int, dmg_in: int, rng
) -> Generator[List[Event], List[Event], int]:
    """C: destroy_items (zap.c 5979-6111) -- the reservoir-sampling
    walk over `carrier`'s pack.  Returns C's `dmg_out` (the sum of
    the per-stack collateral damage).  The eligibility snapshot is
    taken before the first yield; each pass re-validates by id.

    The `limit` early-return (6020-6022) is the only draw-free path:
    `dmg_in < 5` with a failed remainder roll returns 0 without
    touching the pack.  The reservoir pick (6059) is C's exact
    `i = (elig_stacks < limit) ? elig_stacks : rn2(elig_stacks)`,
    spent once per eligible stack (after the first `limit`).
    """
    limit = dmg_in // DMG_DESTROY_SCALE
    if dmg_in % DMG_DESTROY_SCALE > _rn2(rng, DMG_DESTROY_SCALE):
        limit += 1
    if limit > MAX_ITEMS_DESTROYED:
        limit = MAX_ITEMS_DESTROYED
    if limit < 1:
        return 0

    # The bypass walk, as a snapshot of (id, quan) pairs in pack order.
    # C's bypass bit marks processed stacks; the port's snapshot plus
    # the id re-validation (6099) is the same guard.
    picks: List[Tuple[int, str, bool]] = []  # (slot, item_id, deferred)
    elig_stacks = 0
    for item in list(carrier.inventory):
        if not destroyable(item, dmgtyp):
            continue
        i = elig_stacks if elig_stacks < limit else _rn2(rng, elig_stacks)
        elig_stacks += 1
        if i < 0 or i >= limit:
            continue
        picks.append((i, item.id, _is_deferred(world, carrier, item)))
    if elig_stacks > limit:
        elig_stacks = limit
    # C walks slots 0..elig_stacks-1, deferral pass first, then the
    # deferred pass; a slot overwritten by a later pick is the later
    # item (the reservoir's last write wins, as in C).
    by_slot: dict[int, Tuple[str, bool]] = {}
    for slot, item_id, deferred in picks:
        by_slot[slot] = (item_id, deferred)
    dmg_out = 0
    for defer in (0, 1):
        for slot in range(elig_stacks):
            entry = by_slot.get(slot)
            if entry is None:
                continue
            item_id, deferred = entry
            if deferred != (defer == 1):
                continue
            target: Optional[Item] = world.items.get(item_id)
            if target is None or target.carrier != carrier.id:
                continue  # C 6099: the oid / chain re-validation
            dmg_out += yield from maybe_destroy_item(
                world, carrier, target, dmgtyp, rng
            )
    return dmg_out


def _is_deferred(world: World, carrier: Monster, item: Item) -> bool:
    """C 6077-6088: a worn levitation / flying item, or a POT_WATER
    for a were-form hero (`ismnum(u.ulycn) && (Upolyd ? blessed :
    cursed)`), is deferred to the second pass -- losing it can dump
    the hero onto a trap and recurse.  The port reads the row's
    `oc_oprop` for the levitation / flying half and `you(hero).ulycn`
    plus `mkobj.is_ismnum` for the water half."""
    if not carrier.is_hero:
        return False
    row = _row(item)
    if (
        item.owornmask
        and row is not None
        and row.oprop
        in (
            int(Prop.LEVITATION),
            int(Prop.FLYING),
        )
    ):
        return True
    if item.otyp == int(ObjType.POT_WATER):
        from .mkobj import is_ismnum
        from .rules import is_polymorphed

        ulycn = you(carrier).ulycn
        if ulycn >= 0 and is_ismnum(ulycn):
            return item.blessed if is_polymorphed(carrier) else item.cursed
    return False


# ------------------------------------------------------------
# ignite_items (C: trap.c 7164-7175)
# ------------------------------------------------------------


def ignite_items(world: World, carrier: Monster, rng) -> List[Event]:
    """C: ignite_items (trap.c 7164-7175) -- every unlit, unused
    ignitable item catches fire (`catch_lit`, apply.c 1579-1627).
    The port has no `Item.lamplit` and no ignitable rows
    (`ignitable` needs the oil-lamp / lantern state), so the walk
    finds nothing to light: a documented no-op.  The signature
    keeps C's shape so the call sites stay literal."""
    return []


# ------------------------------------------------------------
# burn_floor_objects (C: zap.c 4612-4670)
# ------------------------------------------------------------


def burn_floor_objects(
    world: World, pos: Pos, give_feedback: bool, u_caused: bool, rng
) -> Generator[List[Event], List[Event], int]:
    """C: burn_floor_objects (zap.c 4612-4670) -- the fire beam's
    floor half: scrolls / spellbooks / slime on the square lose a
    random third of their units, then `ignite_items` runs over the
    chain.  Returns C's `cnt` (the total units destroyed).  The
    snapshot is taken before the first yield; each stack is
    re-validated by id (the `useupf` splitobj comment: a stack
    pointer survives a partial useup).

    SKIP: zap.c 4648-4650 — needs shop-billing — ``useupf``'s ``costly_spot`` / ``addtobill`` half (the port's ``_useupf`` reduces to ``useup`` / ``delobj``)
    """
    cnt = 0
    for item in list(world.items_at(pos)):
        if not (
            item.oclass == int(ObjClass.SCROLL)
            or item.oclass == int(ObjClass.SPBOOK)
            or (
                item.oclass == int(ObjClass.FOOD)
                and item.otyp == int(ObjType.GLOB_OF_GREEN_SLIME)
            )
        ):
            continue
        if item.otyp in (int(ObjType.SCR_FIRE), int(ObjType.SPE_FIREBALL)):
            continue
        if obj_resists(world, item, 2, 100, rng):
            continue
        scrquan = item.quan
        delquan = 0
        for _ in range(scrquan):
            if not _rn2(rng, 3):
                delquan += 1
        if not delquan:
            continue
        if give_feedback:
            # C 4637-4646: save the singular / plural names before the
            # destruction (the quan 1 / 2 trick), then restore.
            saved_quan = item.quan
            item.quan = 1
            buf1 = doname(world.hero, item)
            item.quan = 2
            buf2 = doname(world.hero, item)
            item.quan = saved_quan
        _useupf(world, item, delquan)
        cnt += delquan
        if give_feedback:
            if delquan > 1:
                yield [MessageEvent(f"{delquan} {buf2} burn.")]
            else:
                yield [MessageEvent(f"{buf1} burns.")]
    # This also ignites floor items, but does not change cnt.
    ignite_items(world, world.hero, rng)
    return cnt


def _useupf(world: World, item: Item, numused: int) -> None:
    """C: useupf (invent.c 4814-4835) -- use up `numused` units of a
    floor stack: split when plural, else delete whole.  The port's
    reduction: `numused < quan` decrements `quan` and recomputes the
    weight (the `useup` shape); `numused >= quan` deletes the stack
    (`delobj`).  The shop-billing half is a named skip."""
    if numused >= item.quan:
        delobj(world, item.id)
    else:
        from .mkobj import weight

        item.quan -= numused
        item.owt = weight(world, item)


# ------------------------------------------------------------
# fire_damage (C: trap.c 4456-4545)
# ------------------------------------------------------------


def fire_damage(
    world: World, item: Item, force: bool, x: int, y: int, rng=None
) -> Tuple[List[Event], bool]:
    """C: trap.c 4456-4545 -- ``fire_damage(obj, force, x, y)``.

    Returns ``(events, destroyed)``: ``destroyed`` is C's return
    value -- TRUE when the item was destroyed (``delobj`` / the
    ``erode_obj`` destruction half).  C's arms, in order:

    1. ``catch_lit`` (apply.c 1577-1627) first -- a lit item merely
       lights (``begin_burn``) and the call answers ``False``.
    2. The container / statue arm -- the port has ``Item.contents``
       but no burning-container walk (contents spilling, flooreffects,
       the chance ladder), so it is a ledger row; C returns FALSE for
       STATUE / ICE_BOX, so with no containers the arm is unreachable
       in practice.
    3. ``!force && (Luck + 5) > rn2(20)`` -- the luck lottery: one
       ``rn2(20)`` draw, spent only when ``force`` is False (the
       potions.py call site passes TRUE).
    4. Scrolls / spellbooks -- SCR_FIRE / SPE_FIREBALL immune,
       SPE_BOOK_OF_THE_DEAD smokes (``"Smoke rises from the ..."``);
       otherwise ``dindx`` 3 (scroll) / 4 (spellbook) and the whole
       stack burns (``DESTROY_STRINGS[dindx][quan > 1]``).
    5. Potions -- ``dindx`` 1 (non-oil) / 2 (oil), the same destroy
       line, the whole stack.
    6. Else ``erode_obj(obj, NULL, ERODE_BURN, EF_DESTROY) ==
       ER_DESTROYED`` decides.

    The sight gate is C's ``in_sight = !Blind && couldsee(x, y)``
    (``Blind`` from the hero's blind counter, ``couldsee`` the
    vision COULD_SEE query -- see ``vision_recalc``'s blind half).

    The destruction line names the item through the
    ``_snuff_owner_prefix``-style ownership prefix plus the bare
    name (the PLAN-INVENT simplification folded into ``doname``),
    exactly as ``catch_lit`` renders ``Yname2``; ``setnotworn``
    clears the worn bits before ``delobj`` (C's order).

    PLAN-LIGHT phase E4b: this function lands the last ``burning``
    ledger row (potions.py's burning-oil dip arm) -- the first
    caller of ``catch_lit`` and the trap.c 4456-4545 half.
    """
    from .apply import catch_lit
    from .hacklib import is_blind
    from .invent import delobj
    from .mkobj import is_container
    from .vision import could_see
    from .worn import EF_DESTROY, ER_DESTROYED, ERODE_BURN, erode_obj, setnotworn

    events: List[Event] = []
    lit_events, lit = catch_lit(world, item, rng)
    events += lit_events
    if lit:
        return events, False

    if is_container(item) or item.otyp == int(ObjType.STATUE):
        # SKIP: trap.c 4472-4509 — needs containers — the Is_container / STATUE burning arm (the chance ladder and contents spill; STATUE / ICE_BOX are immune in C)
        return events, False

    in_sight = not is_blind(world.hero) and could_see(world, (x, y))
    if not force and (luck(world.hero) + 5) > _rn2(rng, 20):
        return events, False

    def _burn_line(dindx: int) -> None:
        if in_sight:
            verb = DESTROY_STRINGS[dindx][1 if item.quan > 1 else 0]
            events.append(MessageEvent(f"{_fire_name(world, item)} {verb}."))

    def _destroy() -> bool:
        carrier = world.actors.get(item.carrier or "")
        if carrier is not None:
            setnotworn(carrier, item)
        delobj(world, item.id)
        return True

    if item.oclass in (int(ObjClass.SCROLL), int(ObjClass.SPBOOK)):
        if item.otyp in (int(ObjType.SCR_FIRE), int(ObjType.SPE_FIREBALL)):
            return events, False
        if item.otyp == int(ObjType.SPE_BOOK_OF_THE_DEAD):
            if in_sight:
                from .objnam import xname

                # the table row's stored name ("Book of the Dead")
                # reads the class-qualified name only when the row
                # is discovered (xname's dknown gate); the C line
                # names the book itself, so prefer the stored name.
                bare = item.name
                if not bare or bare.startswith("item "):
                    bare = xname(world, item)
                events.append(MessageEvent(f"Smoke rises from the {bare}."))
            return events, False
        _burn_line(3 if item.oclass == int(ObjClass.SCROLL) else 4)
        return events, _destroy()
    if item.oclass == int(ObjClass.POTION):
        _burn_line(2 if item.otyp == int(ObjType.POT_OIL) else 1)
        return events, _destroy()
    ev, code = erode_obj(world, item, None, ERODE_BURN, EF_DESTROY, rng)
    events += ev
    return events, code == ER_DESTROYED


def _fire_name(world: World, item: Item) -> str:
    """C: ``Yname2(obj)`` for the fire_damage destroy line -- the
    ownership prefix (``_snuff_owner_prefix``) plus the bare name,
    pluralized with ``makeplural`` when ``quan != 1`` (the PLAN-INVENT
    simplification folded into ``doname``; the fixture stored name
    wins over ``objnam.xname``, as in ``_catch_lit_name``)."""
    from .apply import _snuff_owner_prefix
    from .hacklib_inflection import makeplural

    bare = item.name
    if not bare or bare.startswith("item "):
        from .objnam import xname

        bare = xname(world, item)
    if item.quan != 1:
        bare = makeplural(bare)
    return f"{_snuff_owner_prefix(world, item)}{bare}"


# ------------------------------------------------------------
# disintegrate_mon (C: zap.c 4737-4770)
# ------------------------------------------------------------


def _oresist_disintegration(world: World, item: Item, amulet, rng) -> bool:
    """C: the `oresist_disintegration` macro (zap.c 4752-4754), in
    C's SHORT-CIRCUIT order so the draws stay in C's order:

        objects[obj->otyp].oc_oprop == DISINT_RES
            || obj_resists(obj, 5, 50)
            || is_quest_artifact(obj)
            || obj == m_amulet

    Only `obj_resists` draws (`rn2(100)`): the DISINT_RES row answers
    BEFORE it (no draw at all), while the artifact / amulet gates sit
    AFTER it (so their roll is already spent).
    """
    row = _row(item)
    if row is not None and row.oprop == int(Prop.DISINT_RES):
        return True
    if obj_resists(world, item, 5, 50, rng):
        return True
    if item.oartifact:
        return True  # is_quest_artifact (the port's artifact stand-in)
    return item is amulet  # C: obj == m_amulet (the mlifesaver stand-in)


def disintegrate_mon(
    world: World, mon: Monster, rng
) -> Generator[List[Event], List[Event], None]:
    """C: disintegrate_mon (zap.c 4737-4770) -- the black dragon's
    disintegration kill.  An EFFECT-YIELDING PRODUCER: the kill line
    and the pack-wipe batch leave as intents and the driver applies
    them before the generator resumes, exactly as C completes the
    `obfree` chain inline before `xkilled` / `monkilled` runs.

    C's shape: `canseemon` gates the "%s is disintegrated!" line --
    UNLESS the victim wears a life-saving amulet (C's
    `mlifesaver(mon)`), in which case the caller's `hit(fltxt, mon,
    "!")` says only "hits" (the port folds both into the one line;
    the `cansee` gate itself follows the module's always-speak
    divergence); then every pack item fails the
    `oresist_disintegration` gate (the DISINT_RES prop row, the
    `obj_resists(obj, 5, 50)` lottery, a quest artifact, or C's
    `m_amulet`) or is extracted and freed (`extract_from_minvent` +
    `obfree` -- the port's `invent.delobj`); finally
    `type < 0` (a monster's own blast) calls `monkilled(mon, 0,
    -AD_RBRE)`, else `xkilled(mon, XKILL_NOMSG | XKILL_NOCORPSE)`.
    Both kill bookkeeping sides (the grave / bones / corpse markers)
    have no port consumer; the death itself rides the caller's lethal
    `DamageEvent` (the `apply_damage` kill path), as in zhitu's DEATH
    arm -- this producer only speaks the line and wipes the pack.

    Draw order: the gate is the macro `_oresist_disintegration` in C's
    short-circuit order, so ONLY the items that reach the `obj_resists`
    disjunct spend the `rn2(100)` (a DISINT_RES row item, the artifact
    and the worn amulet are all decided around it in C's order).

    SKIP: zap.c 4766-4769 — needs kill-bookkeeping — the ``monkilled`` / ``xkilled`` tail (the grave / bones / no-corpse markers; the death rides the caller's DamageEvent)
    """
    from .worn import which_armor

    events: List[Event] = []
    # C: canseemon gates the line; mlifesaver swaps it for the
    # caller's bare hit line.  The port's lines are always spoken
    # (the module divergence) and both shapes read the same way, so
    # the line stays unconditional.
    events.append(MessageEvent(f"{mon.name} is disintegrated!"))
    # C's `m_amulet = mlifesaver(mon)` -- the worn life-saving amulet,
    # preserved so that it can operate (the port's stand-in is the worn
    # AMULET slot occupant; the module adaptations list).
    amulet = which_armor(world, mon, W_AMUL)
    # snapshot the pack ids first (the walk deletes as it goes)
    pack = [item for item in list(mon.inventory)]
    for item in pack:
        if not _oresist_disintegration(world, item, amulet, rng):
            delobj(world, item.id)
    yield events
