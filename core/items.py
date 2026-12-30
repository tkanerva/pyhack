"""Item helpers: the carried-item queries the systems share.

The item LOCATION writers (where an item is: floor / pack / container /
gone) live in core.invent (the pack half) and core.mkobj (the
place_object / add_to_container half) -- the PLAN-INVENT.md
"single writer" rule.  This module is query-only.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import DamageEvent, Event, MessageEvent
from .objects import W_WEP
from .types import DamageType, Item, Monster, World


def cancel_items(world: World, monster: Monster) -> List[Event]:
    """Cancel all charged items in a monster's inventory (cancellation
    zap / anti-magic trap / potion of cancellation).

    C: cancel_items (src/zap.c) -- the charged half zeroes `spe` (the
    wand / book / tool charge field), not a separate counter.
    """
    changed = False
    for item in monster.inventory:
        if item.spe > 0:
            item.spe = 0
            changed = True
    if changed:
        text = (
            "Your magical items are cancelled!"
            if monster.is_hero
            else f"{monster.name}'s magical items are cancelled!"
        )
        return [MessageEvent(text)]
    text = (
        "Nothing happens." if monster.is_hero else f"Nothing happens to {monster.name}."
    )
    return [MessageEvent(text)]


def cancel_item(world: World, item: Item) -> None:
    """C: cancel_item (src/zap.c 1252-1376) -- cancel one object,
    possibly carried by you or a monster.

    C's worn-gear arms (the ability rings' ``ABON(A_x) -= spe``, the
    gauntlets' DEX, the brilliance helm's INT/WIS, the ``disp.botl``
    redraws) need NO port write: the port's ABON is COMPUTED
    (core.attrib.abon reads the worn piece's ``spe`` on every query),
    so the ``spe`` cancellation below IS the effect -- the computed
    bonus follows it, and ``disp.botl`` is a window-port redraw (a
    named divergence).

    The cancelled item keeps its slot but loses its charge: a wand or
    the crystal ball lands on ``spe = -1`` (C 1319-1320), everything
    else on ``spe = 0``; the wand of cancellation / magic lamp /
    candelabrum are exempt (C 1322-1325).  The class arms (1329-1358):
    a scroll becomes blank paper, a spellbook a blank paper book (the
    novel half through ``blank_novel``), a potion water (sickness /
    see-invisible become fruit juice).  ``costly_alteration`` (the
    shop billing) is a named skip -- no shop-billing machinery.

    The corpse revive-timer arm (1362-1371: a cancelled troll corpse's
    REVIVE_MON timer becomes ROT_CORPSE) is a named skip -- the port
    has no timer machinery (the `melt-ice` / revival tokens).

    DRAW-FREE (C's body draws nothing).
    """
    from .mkobj import unbless, uncurse
    from .objects import OBJECTS, ObjClass, ObjType
    from .weapon import is_weptool

    otyp = item.otyp
    row = OBJECTS[otyp]
    oclass = int(row.oclass)
    # C 1257-1308: the carried-item worn arms -- the port's ABON is
    # computed from the worn spe (the docstring note), so the spe write
    # below is the whole effect.
    # C 1311-1359: the cancellation itself.
    cancelled_spe = (
        -1 if (oclass == int(ObjClass.WAND) or otyp == int(ObjType.CRYSTAL_BALL)) else 0
    )
    if (
        row.magic
        or (
            item.spe
            and (
                oclass == int(ObjClass.ARMOR)
                or oclass == int(ObjClass.WEAPON)
                or is_weptool(item)
            )
        )
        or otyp == int(ObjType.POT_ACID)
        or otyp == int(ObjType.POT_SICKNESS)
        or (otyp == int(ObjType.POT_WATER) and (item.blessed or item.cursed))
        or otyp == int(ObjType.SPE_NOVEL)
    ):
        if (
            item.spe != cancelled_spe
            and otyp != int(ObjType.WAN_CANCELLATION)
            and otyp != int(ObjType.MAGIC_LAMP)
            and otyp != int(ObjType.CANDELABRUM_OF_INVOCATION)
        ):
            # C 1326: costly_alteration(obj, COST_CANCEL) -- named skip.
            item.spe = cancelled_spe
        if oclass == int(ObjClass.SCROLL):
            # C 1330-1334: a scroll becomes blank paper.
            item.otyp = int(ObjType.SCR_BLANK_PAPER)
            item.spe = 0
            item.name = OBJECTS[item.otyp].name or item.name
        elif oclass == int(ObjClass.SPBOOK):
            # C 1335-1343: a spellbook becomes a blank paper book (the
            # cancellation / Book of the Dead are exempt); the novel
            # half goes through blank_novel.
            if otyp != int(ObjType.SPE_CANCELLATION) and otyp != int(
                ObjType.SPE_BOOK_OF_THE_DEAD
            ):
                item.otyp = int(ObjType.SPE_BLANK_PAPER)
                item.name = OBJECTS[item.otyp].name or item.name
                if otyp == int(ObjType.SPE_NOVEL):
                    blank_novel(world, item)
        elif oclass == int(ObjClass.POTION):
            # C 1344-1357: sickness / see-invisible are "biologically
            # contaminated" / "enchanted" fruit juice; everything else
            # becomes water (odiluted cleared).
            if otyp == int(ObjType.POT_SICKNESS) or otyp == int(
                ObjType.POT_SEE_INVISIBLE
            ):
                item.otyp = int(ObjType.POT_FRUIT_JUICE)
            else:
                item.otyp = int(ObjType.POT_WATER)
                item.odiluted = False
            item.name = OBJECTS[item.otyp].name or item.name
    # C 1362-1371: the corpse revive-timer arm -- named skip (no timers).
    # C 1373-1374: unbless / uncurse.
    unbless(item)
    uncurse(item)


def blank_novel(world: World, item: Item) -> None:
    """C: blank_novel (src/zap.c 1380-1390) -- the novel half of
    ``cancel_item``'s book arm (the caller has already swapped the otyp
    to SPE_BLANK_PAPER).

    The port carries no ``novelidx`` and no per-item ``oname``: the
    otyp swap IS the blanking (C's ``obj->novelidx = 0`` +
    ``free_oname``).  What remains is C's weight update -- a blank
    spellbook weighs more than a novel, so ``owt`` is recomputed and,
    recursively, the weight of any container holding it (C's
    ``container_weight``).

    DRAW-FREE.
    """
    from .mkobj import weight

    item.owt = weight(world, item)
    for parent in world.items.values():
        if item.id in parent.contents:
            parent.owt = weight(world, parent)
            break


def drain_item(world: World, item: Item, by_you: bool, rng) -> bool:
    """C: drain_item (src/zap.c 1395-1469) -- remove a positive
    enchantment / charge from ``item``.  Returns C's boolean (False =
    nothing drained).

    The gate (1401-1405): a charged object, or a weapon / armour /
    weptool, with ``spe > 0``.  C's ``defends(AD_DRLI)`` /
    ``defends_when_carried`` gates (1406) are artifact / dragon-scale
    arms -- dead in the no-artifact subset (recorded).  ``costly_
    alteration(obj, COST_DRAIN)`` (1411-1412) is a named skip (no
    shop-billing).

    The worn-gear arms (1417-1463: the rings' ``ABON--``, the helm /
    gauntlets) need NO port write -- the port's ABON is computed from
    the worn ``spe`` (the ``cancel_item`` note), so the ``spe--`` below
    is the whole effect.  The ``obj_resists(obj, 10, 90)`` lottery
    (1407) draws one ``rn2(100)`` (mkobj.obj_resists).

    One draw when the gates pass (the obj_resists lottery).
    """
    from .mkobj import obj_resists
    from .objects import OBJECTS, ObjClass
    from .weapon import is_weptool

    row = OBJECTS[item.otyp]
    oclass = int(row.oclass)
    if not (
        row.charged
        or oclass == int(ObjClass.WEAPON)
        or oclass == int(ObjClass.ARMOR)
        or is_weptool(item)
    ):
        return False
    if item.spe <= 0:
        return False
    # C 1406: defends / defends_when_carried -- artifact arms, dead in
    # the no-artifact subset (recorded).
    if obj_resists(world, item, 10, 90, rng):
        return False
    # C 1411-1412: costly_alteration(obj, COST_DRAIN) -- named skip.
    item.spe -= 1
    # C 1417-1463: the worn-gear arms -- the port's ABON is computed
    # from the worn spe, so the spe-- above is the whole effect.
    return True


def cancel_monst(
    world: World,
    mon: Monster,
    oclass: int,
    youattack: bool,
    allow_cancel_kill: bool,
    self_cancel: bool,
    rng,
) -> Tuple[bool, List[Event]]:
    """C: cancel_monst (src/zap.c 3163-3229) -- cancel a monster
    (possibly the hero).  Returns ``(C's boolean, events)``: False when
    the cancellation is resisted, True otherwise.

    The resist gate (3172-3174): the hero resists only on
    ``!youattack && Antimagic``; a monster rolls C's ``resist()``
    lottery (``oclass`` is the SOURCE class -- the wand's).  The
    ``self_cancel`` head (3176-3188) cancels every item in the pack
    through ``cancel_item`` (the hero's ``disp.botl`` / ``find_ac()``
    are a computed AC + a window redraw -- nothing to write).

    The hero's Upolyd arms (3191-3209): a clay golem form speaks the
    writing-vanishes line and sets ``u.mh = 0`` (fatal; the port's
    form-death rides PLAN-POLYMORPH decision 6 -- rehumanize at 1 hp,
    recorded); ``Unchanging`` with hp left speaks the amulet line;
    otherwise ``rehumanize()``.  C's ``normal_shape(mdef)`` (3213) is a
    named skip -- the port carries no per-monster ``cham`` field (the
    row's shapeshifter flag carries it, the ``pm_to_cham_gate``
    precedent).  The clay golem kill (3215-3226) rides a lethal
    ``DamageEvent`` (the ``apply_damage`` death path; ``youattack``
    sources the hero so the kill-XP hook fires).
    """
    from .hacklib import is_blind
    from .objects import ObjClass
    from .props import has_property
    from .objects_defs import Prop
    from .rules import is_polymorphed

    youdefend = mon.is_hero
    if youdefend:
        if (not youattack) and has_property(world, mon, Prop.ANTIMAGIC):
            return False, []
    else:
        from .zap import resist  # local import: zap reads no items cycle

        _resisted, _rev = resist(world, mon, ObjClass(oclass), 0, False, rng)
        if _resisted:
            return False, []

    events: List[Event] = []
    if self_cancel:
        for otmp in list(mon.inventory):
            cancel_item(world, otmp)
        # C 3183-3187: the hero's disp.botl + find_ac() -- the port's
        # AC is computed (worn.uac), nothing to write.

    if youdefend:
        # C 3191-3209: the Upolyd arms.
        from .polymorph import rehumanize

        if is_polymorphed(mon):
            pd = mon.mdata
            if pd is not None and pd.pmidx == _clay_golem_index():
                # C 3198-3204: the clay golem form -- the writing
                # vanishes (the blind feel instead), then u.mh = 0.
                if not is_blind(mon):
                    events.append(MessageEvent("Some writing vanishes from your head!"))
                else:
                    events.append(MessageEvent("You feel light headed."))
                # C 3203: u.mh = 0 -- fatal; the port's form-death rides
                # decision 6 (the rehumanize below), recorded.
            if has_property(world, mon, Prop.UNCHANGING) and mon.hp > 0:
                # C 3205-3206.
                events.append(
                    MessageEvent("Your amulet grows hot for a moment, then cools.")
                )
            else:
                events += rehumanize(world, mon.id, rng)
    else:
        # C 3210-3227: the monster arms.
        mon.mcan = True
        # C 3213: normal_shape(mdef) -- named skip (no cham field; the
        # row's shapeshifter flag carries it).
        pd = mon.mdata
        if pd is not None and pd.pmidx == _clay_golem_index():
            from .vision import can_see

            if can_see(world, mon.pos):
                nm = f"the {mon.name}"
                poss = nm + "'" if nm.endswith("s") else nm + "'s"
                events.append(MessageEvent(f"Some writing vanishes from {poss} head!"))
            # C 3220-3225: the clay golem kill.
            if allow_cancel_kill:
                source = world.hero.id if youattack else "cancellation"
                events.append(
                    DamageEvent(
                        target=mon.id,
                        amount=mon.hp,
                        damage_type=DamageType.MELEE,
                        source=source,
                    )
                )
    return True, events


def _clay_golem_index() -> int:
    """PM_CLAY_GOLEM (monst_defs) -- the clay golem form the hero /
    monster cancel arms key off."""
    from .monst_defs import PM_CLAY_GOLEM

    return PM_CLAY_GOLEM


def wielded_of(world: World, monster_id: str) -> Optional[Item]:
    """The item a monster is wielding (C: uwep for the hero), or None.

    PLAN-DROP.md phase C: the wielded state IS the item's ``W_WEP`` bit,
    found by the inventory scan (core.worn.which_armor) -- the old
    ``Monster.wielded`` id field is deleted, so a dangling id (the item
    consumed / dropped / merged away) is unrepresentable: the slot is
    empty when the scan finds nothing.  core.wield.setuwep is the only
    writer of the bit.
    """
    from .worn import which_armor  # local import: worn imports this module

    mon = world.actors.get(monster_id)
    if mon is None:
        return None
    return which_armor(world, mon, W_WEP)
