"""The revival family (port of src/zap.c 611-1249): the probing
location helpers, the corpse / egg revival walk and its call sites.

C provenance (all src/zap.c unless noted):

  probe_objchain()                611-623
  probe_monster()                 625-640
  get_obj_location()              653-689
  get_mon_location()              691-709
  montraits()                     712-827
  get_container_location()        840-859
  zombie_can_dig()                862-875
  revive()                        883-1154
  revive_egg()                    1156-1166
  unturn_dead()                   1169-1236
  unturn_you()                    1238-1249

Call sites wired this wave: ``core.zap.bhitm``'s WAN_UNDEAD_TURNING /
SPE_TURN_UNDEAD arm (243-262), ``core.zap.bhito``'s arm (2346-2406)
and ``core.zap.zapyourself``'s arm (2917-2921, ``unturn_you``).
``rules.apply_unturn_dead`` rides the ``UnturnDeadEvent`` intent for
the registry producer path.

The port carries no saved-mextra state (C's omonst / omid / oname /
mgivenname / saved mtraits): the Item has no omonst field, so
``has_omonst`` / ``corpse_revive_type`` / ``montraits``' trait-restore
arms read FALSE / the corpse's own corpsenm -- the same standing
divergence ``scrolls.cant_revive``'s omonst arm records.  The ghost
recorporealization (1068-1108) is likewise a named skip (no ghost
state to draw into a body).  The egg hatch timer (revive_egg's
``attach_egg_hatch_timeout``) is a named skip -- PLAN-STATE phase
0/C's timers.  The shop-billing arm of revive (1029-1066) is a named
skip (no shop-billing machinery at the revival site; the port's
shopkeeper data exists but the revival's stolen_value / shk_your
ladder does not).

Design notes:

- The location probes answer ``(ok, x, y)`` tuples (the pyhack style:
  "no position" is not an out-parameter); the locflags carry C's
  BURIED_TOO / CONTAINED_TOO bits.  The port has no buried-object
  state (the ``zombies`` token), so the BURIED arm is written and
  reads the item's own position (the demo's floors never bury).
- ``revive`` is a LIST-RETURNING ENTRY POINT (like bhitm / bhito /
  zapyourself): it writes state (the corpse is used up, the monster
  appears) and returns ``(monster_or_None, events)``; the purity
  gate scans only PRODUCERS, so this module stays outside it.
- The corpse's location is read through the port's where-states:
  ``carrier`` set = OBJ_MINVENT, ``pos`` set = OBJ_FLOOR, a parent
  ``contents`` list holding the id = OBJ_CONTAINED, the hero's pack
  = OBJ_INVENT (C's obj->where).  C's ``corpse->ox = x`` refresh
  (944-945) has no port field (Item carries pos / carrier, not a
  cached square) -- a recorded no-op divergence.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import Event, MessageEvent
from .types import Item, Monster, Pos, TerrainType, World

# C: obj.h 75-81 -- the obj->where codes.
OBJ_FREE = 0
OBJ_FLOOR = 1
OBJ_CONTAINED = 2
OBJ_INVENT = 3
OBJ_MINVENT = 4
OBJ_BURIED = 6

# C: obj.h -- the locflags of get_obj_location.
BURIED_TOO = 1
CONTAINED_TOO = 2

# C: obj.h CORPSTAT_* -- the corpse / statue gender + statue marker.
CORPSTAT_GENDER = 0x03
CORPSTAT_MALE = 2
CORPSTAT_FEMALE = 1


def _rn2(rng, n: int) -> int:
    """C's rn2(n) for a duck-typed rng."""
    return rng.randint(0, n - 1)


def _obj_where(world: World, item: Item) -> int:
    """The port's reading of C's ``obj->where``: OBJ_INVENT when the
    carrier is the hero, OBJ_MINVENT when a monster carries it,
    OBJ_FLOOR when it has a position, OBJ_CONTAINED when a parent's
    ``contents`` holds its id, OBJ_FREE otherwise."""
    if item.carrier is not None:
        carrier = world.actors.get(item.carrier)
        if carrier is not None and carrier.is_hero:
            return OBJ_INVENT
        return OBJ_MINVENT
    if item.pos is not None:
        return OBJ_FLOOR
    if _parent_of(world, item) is not None:
        return OBJ_CONTAINED
    return OBJ_FREE


def _parent_of(world: World, item: Item) -> Optional[Item]:
    """The container whose ``contents`` holds ``item`` (C's
    obj->ocontainer), or None."""
    for parent in world.items.values():
        if item.id in parent.contents:
            return parent
    return None


# ------------------------------------------------------------
# The location probes (C: zap.c 611-875)
# ------------------------------------------------------------


def get_obj_location(
    world: World, obj: Item, locflags: int = 0
) -> Tuple[bool, int, int]:
    """C: get_obj_location (zap.c 653-689) -- the object's physical
    location.  Returns ``(ok, x, y)``: ``ok`` False leaves x = y = 0
    (C's ``*xp = *yp = 0; return FALSE``).  The port has no buried
    object state, so the OBJ_BURIED arm reads the item's own position
    (a buried item keeps its floor position in the port -- the
    ``zombies`` token)."""
    where = _obj_where(world, obj)
    if where == OBJ_INVENT:
        hero = world.hero
        return True, hero.pos[0], hero.pos[1]
    if where == OBJ_FLOOR:
        pos = obj.pos or (0, 0)
        return True, pos[0], pos[1]
    if where == OBJ_MINVENT:
        carrier = world.actors.get(obj.carrier or "")
        if carrier is not None:
            # C: !mx => migrating monster -- the port's monsters are
            # never migrating (no offmap state), so this arm is the
            # carrier's square.
            return True, carrier.pos[0], carrier.pos[1]
        return False, 0, 0
    if where == OBJ_BURIED:
        if locflags & BURIED_TOO:
            pos = obj.pos or (0, 0)
            return True, pos[0], pos[1]
        return False, 0, 0
    if where == OBJ_CONTAINED:
        if locflags & CONTAINED_TOO:
            parent = _parent_of(world, obj)
            if parent is not None:
                return get_obj_location(world, parent, locflags)
        return False, 0, 0
    return False, 0, 0


def get_mon_location(
    world: World, mon: Monster, locflags: int = 0
) -> Tuple[bool, int, int]:
    """C: get_mon_location (zap.c 691-709) -- the monster's location;
    ``locflags`` non-zero means "even if buried".  The hero and the
    hero's steed answer the hero's square; the port has no buried
    monster state (the ``zombies`` token), so the buried arm is
    vacuous."""
    hero = world.hero
    if mon is hero:
        return True, hero.pos[0], hero.pos[1]
    # C 697-702 reads the HERO's u.usteed (u.h 492), not the steed's
    # own extra: a mounted steed answers the hero's square.  The
    # bare-access rule (test_monster_shape) wants the you(...) call on
    # a LITERAL -- no alias -- so the field reads sit directly on the
    # you(hero) call.
    from .types import you

    usteed_id = you(hero).usteed
    if usteed_id is not None:
        steed = world.actors.get(usteed_id)
        if steed is mon:
            return True, hero.pos[0], hero.pos[1]
    # C's ``!mx || !my`` migrating-monster arm is vacuous (the port's
    # monsters are never migrating), so any placed position answers.
    return True, mon.pos[0], mon.pos[1]


def get_container_location(world: World, obj: Item) -> Tuple[Optional[Monster], int]:
    """C: get_container_location (zap.c 840-859) -- the OUTERMOST
    container's location: returns ``(carrier, loc)`` where ``loc`` is
    the outermost container's where-code (OBJ_INVENT / OBJ_FLOOR /
    OBJ_BURIED / OBJ_MINVENT) and ``carrier`` is the monster carrying
    it (OBJ_MINVENT) or None.  The nesting depth is C's
    ``container_nesting`` out-parameter -- ``container_nesting()``
    below."""
    while obj is not None and _obj_where(world, obj) == OBJ_CONTAINED:
        parent = _parent_of(world, obj)
        if parent is None:
            break
        obj = parent
    if obj is None:
        return None, OBJ_FREE
    loc = _obj_where(world, obj)
    if loc == OBJ_MINVENT:
        return world.actors.get(obj.carrier or ""), loc
    return None, loc


def container_nesting(world: World, obj: Item) -> int:
    """C's ``container_nesting`` out-parameter of
    get_container_location: the depth of the container nesting above
    ``obj`` (0 when ``obj`` itself is not contained)."""
    depth = 0
    cur: Optional[Item] = obj
    while cur is not None and _obj_where(world, cur) == OBJ_CONTAINED:
        depth += 1
        cur = _parent_of(world, cur)
    return depth


def zombie_can_dig(world: World, x: int, y: int) -> bool:
    """C: zombie_can_dig (zap.c 862-875) -- can a buried zombie dig
    the location (x, y): no trap, and ROOM / CORR / GRAVE terrain."""
    from .display import trap_at

    if not world.map.in_bounds((x, y)):
        return False
    if trap_at(world, (x, y)) is not None:
        return False
    typ = world.map.tile_at((x, y)).typ
    return typ in (TerrainType.ROOM, TerrainType.CORR, TerrainType.GRAVE)


def probe_objchain(world: World, obj: Optional[Item]) -> List[Event]:
    """C: probe_objchain (zap.c 611-623) -- treat a carried object
    chain as "seen": ``observe_object`` every link; a container /
    statue also gets ``lknown`` + ``cknown`` (unless SchroedingersBox,
    which the port has no state for -- the cknown arm always writes),
    a tin gets ``known``.  The ``mstatusline`` / ``display_minventory``
    display half is a named skip (the port's minventory display does
    not exist yet)."""
    from .o_init import observe_object
    from .objects import ObjType

    while obj is not None:
        observe_object(world.obj_tables, obj.otyp)
        if obj.otyp in (int(ObjType.LARGE_BOX), int(ObjType.CHEST)):
            obj.lknown = True
            obj.cknown = True
        elif obj.otyp == int(ObjType.STATUE):
            obj.lknown = True
            obj.cknown = True
        elif obj.otyp == int(ObjType.TIN):
            obj.known = True
        obj = _next_link(world, obj)
    return []


def probe_monster(world: World, mtmp: Monster) -> List[Event]:
    """C: probe_monster (zap.c 625-640) -- the hero's probe of a
    monster: its status line + its carried inventory (or "is not
    carrying anything").  The ``mstatusline`` / ``display_minventory``
    display half is a named skip; the empty-pack line is live."""
    events: List[Event] = []
    if mtmp.inventory:
        probe_objchain(world, mtmp.inventory[0])
        # C: display_minventory(MINV_ALL | MINV_NOLET | PICK_NONE) --
        # the named skip (no minventory display).
    else:
        events.append(MessageEvent(f"{_mon_nam(mtmp)} is not carrying anything."))
    return events


def _next_link(world: World, obj: Item) -> Optional[Item]:
    """C's ``otmp->nobj``: the next carried item of the same carrier
    (the port's pack order IS the chain)."""
    if obj.carrier is None:
        return None
    mon = world.actors.get(obj.carrier)
    if mon is None:
        return None
    for idx, item in enumerate(mon.inventory):
        if item.id == obj.id and idx + 1 < len(mon.inventory):
            return mon.inventory[idx + 1]
    return None


def _mon_nam(mon: Monster) -> str:
    """C: Monnam(m) -- "the <name>" (the zap._mon_nam shape)."""
    return f"the {mon.name}"


# ------------------------------------------------------------
# The revival family (C: zap.c 883-1249)
# ------------------------------------------------------------


def corpse_revive_type(obj: Item) -> int:
    """C: corpse_revive_type (mkobj.c 2143-2155) -- the monster type a
    corpse revives as.  The port has no omonst / saved-mtraits state
    (the standing divergence this module documents), so the
    ``has_omonst`` arm never fires and the answer is always the
    corpse's own ``corpsenm``."""
    return obj.corpsenm


def montraits(
    world: World,
    obj: Item,
    pos: Pos,
    adjacentok: bool = False,
    rng=None,
) -> Optional[Monster]:
    """C: montraits (zap.c 712-827) -- revive the monster whose traits
    are saved on the corpse.  The port carries no saved-mextra state
    (no ``omonst`` / ``get_mtraits``), so there are never saved traits
    to read and this always answers None -- the revival falls through
    to the plain makemon arm.

    SKIP: zap.c 712-827 -- needs revival-traits -- the saved-traits body (get_mtraits / the mhpmax gate / the level restore / the mextra copy / the wary_dog tail; the port has no omonst extension)
    """
    return None


def revive(
    world: World,
    corpse: Item,
    by_hero: bool,
    rng=None,
) -> Tuple[Optional[Monster], List[Event]]:
    """C: revive (zap.c 883-1154) -- bring a corpse's monster back.

    A LIST-RETURNING ENTRY POINT (the bhitm / bhito shape): it writes
    state (the corpse is used up, the monster appears) and returns
    ``(monster_or_None, events)`` -- C returns the monster and
    pline()s the iridescent glow line through the global stream; the
    port keeps both in the tuple (the glow line is the caller's
    message ladder -- bhito 2371-2401, unturn_dead 1220-1226 -- so
    revive itself stays silent; the shop-billing arm that carried
    C's own glow line is a named skip).

    C's ``corpse->ox = x`` refresh (944-945) has no port field (the
    Item carries pos / carrier, not a cached square) -- a recorded
    no-op divergence.
    """
    from .hacklib_inflection import upstart
    from .invent import delobj, useup
    from .makemon import makemon
    from .mthrowu import m_useup
    from .mondata import mons
    from .monst import PM_NAMES
    from .monst_defs import S_EEL, S_ZOMBIE
    from .objects import ObjType
    from .objnam import corpse_xname
    from .place import enexto
    from .polymorph import newcham
    from .types import MmFlags
    from .vision import can_see

    events: List[Event] = []

    if corpse.otyp != int(ObjType.CORPSE):
        # C: impossible("Attempting to revive %s?", xname(corpse))
        return None, events
    montype = corpse.corpsenm
    mptr = mons(montype)
    if mptr is None:
        return None, events

    # C 905-908: is_zomb -- a buried auto-reviver (troll, Rider) is
    # treated like a zombie so it can dig itself out.  The port has no
    # buried object state (the ``zombies`` token), so the buried
    # disjunct is vacuous; the mlet arm is live.
    is_zomb = mptr.mlet == S_ZOMBIE

    # C 913: cant_finish_meal(corpse) -- named skip (no eating state).
    # SKIP: zap.c 913 -- needs eating -- the cant_finish_meal(corpse) call (no meal state)

    # C 915-945: locate the corpse.  A contained corpse reads its
    # outermost container's location; the rest read the item's own.
    x = y = 0
    container: Optional[Item] = None
    holder_depth = 0
    if _obj_where(world, corpse) == OBJ_CONTAINED:
        container = _parent_of(world, corpse)
        if container is not None:
            carrier, holder = get_container_location(world, container)
            holder_depth = container_nesting(world, corpse)
            if holder == OBJ_MINVENT and carrier is not None:
                x, y = carrier.pos
            elif holder == OBJ_INVENT:
                hero = world.hero
                x, y = hero.pos
            elif holder == OBJ_FLOOR:
                _ok, x, y = get_obj_location(world, corpse, CONTAINED_TOO)
    else:
        locflags = BURIED_TOO if is_zomb else 0
        _ok, x, y = get_obj_location(world, corpse, locflags)
    # C 944-945: ``if (x) corpse->ox = x, corpse->oy = y`` -- the port's
    # Item has no ox / oy (pos / carrier carry the location), so the
    # refresh is a recorded no-op.

    # C 947-959: the refusal gates.  The container rules: locked /
    # heavily nested (>2) / a statue / a bag of holding (rn2(40));
    # a buried zombie that cannot dig out does not revive.
    if (
        not x
        or (
            container is not None
            and (
                container.olocked
                or holder_depth > 2
                or container.otyp == int(ObjType.STATUE)
                or (container.otyp == int(ObjType.BAG_OF_HOLDING) and _rn2(rng, 40))
            )
        )
        or (is_zomb and not zombie_can_dig(world, x, y))
    ):
        return None, events

    # C 966-969: a monster already at the square bumps the revival to
    # an adjacent square (enexto).
    if world.monster_at((x, y)) is not None:
        got = enexto(world, rng, world.map, world.lev, (x, y), mptr)
        if got is not None:
            x, y = got

    from .monmove import seemimic  # local import: monmove reads no cycle
    from .monst_defs import MapAppearance
    from .mkobj import splitobj
    from .scrolls import cant_revive
    from .types import is_pool
    from .worn import mon_adjust_speed

    # C 971-977: the norevive / eel-in-water gates.  A norevive corpse
    # (the timer refusal) twitches feebly; an eel needs water.
    if corpse.norevive or (
        mptr.mlet == S_EEL and not is_pool(world.map.tile_at((x, y)).typ)
    ):
        if can_see(world, (x, y)):
            events.append(
                MessageEvent(f"{upstart(corpse_xname(corpse))} twitches feebly.")
            )
        return None, events

    # C 980-984: the corpse's gender flag (spe & CORPSTAT_GENDER).
    mmflags = MmFlags.NO_MINVENT | MmFlags.NOWAIT | MmFlags.NOMSG
    cgend = corpse.spe & CORPSTAT_GENDER
    if cgend == CORPSTAT_MALE:
        mmflags |= MmFlags.MALE
    elif cgend == CORPSTAT_FEMALE:
        mmflags |= MmFlags.FEMALE

    # C 986-1013: the creation ladder.  The port has no omonst, so the
    # saved-traits arm (1004-1009) always answers None and the plain
    # makemon arm (1012) is the live path; cant_revive's zombie /
    # doppelganger arm (986-1003) is live.  C's ``mtmp->cham ==
    # PM_DOPPELGANGER`` gate reads the port's ``new_type`` (no cham
    # field -- the standing cham-field divergence).
    new_type, changed = cant_revive(montype, True, corpse)
    mtmp: Optional[Monster] = None
    if changed:
        # make a zombie or doppelganger instead
        mtmp = makemon(world, rng, mons(new_type), (x, y), mmflags)
        if mtmp is not None:
            # C 992-995: free_omid / free_omonst -- named skips (no
            # mextra state).
            if new_type == PM_NAMES.index("doppelganger"):
                # change shape to match the corpse
                events += newcham(world, mtmp.id, rng, mntmp=mptr)
            elif mtmp.mdata is not None and mtmp.mdata.mlet == S_ZOMBIE:
                mtmp.hp = mtmp.max_hp = 100
                events += mon_adjust_speed(world, mtmp, 2)
    else:
        # C 1004-1009: the saved-traits arm -- montraits always None.
        mtmp = montraits(world, corpse, (x, y), False, rng)
        if mtmp is None:
            # C 1012: make a new monster.
            mtmp = makemon(world, rng, mptr, (x, y), mmflags | MmFlags.NOCOUNTBIRTH)
    if mtmp is None:
        return None, events

    from .display import newsym

    # C 1017-1023: hiders should not already be re-hidden; a mimic's
    # disguise is discovered.
    if mtmp.mundetected:
        mtmp.mundetected = False
        newsym(world, mtmp.pos)
    if mtmp.m_ap_type != int(MapAppearance.M_AP_NOTHING):
        seemimic(world, mtmp)

    # C 1025-1027: a stack splits off one.
    one_of = corpse.quan > 1
    if one_of:
        corpse = splitobj(world, corpse, 1)

    # C 1029-1066: the shop-billing arm -- named skip.
    # SKIP: zap.c 1029-1066 -- needs shop-billing -- the by_hero shop-charge arm (costly_spot / shk_your / stolen_value; the glow line rides the callers' message ladders)

    # C 1068-1108: the ghost recorporealization -- named skip.
    # SKIP: zap.c 1068-1108 -- needs revival-ghosts -- the has_omid ghost recorporealization arm (no omid / ghost state)

    # C 1110-1112: the ONAME christen -- named skip (no oname).
    # SKIP: zap.c 1111-1112 -- needs revival-names -- the has_oname christen_monst arm (no oname extension)
    # C 1113-1115: the oeaten wounded monster -- named skip.
    # SKIP: zap.c 1114-1115 -- needs eaten-food-tables -- the corpse->oeaten eaten_stat arm (no oeaten extension)
    # C 1117: mrevived.
    mtmp.mrevived = True

    # C 1119-1151: get rid of the corpse.
    where = _obj_where(world, corpse)
    if where == OBJ_INVENT:
        useup(world, corpse.carrier or "", corpse)
    elif where == OBJ_FLOOR:
        delobj(world, corpse.id, True)
    elif where == OBJ_MINVENT:
        m_useup(world, world.actors[corpse.carrier or ""], corpse)
    elif where == OBJ_CONTAINED:
        delobj(world, corpse.id, True)
    elif where == OBJ_BURIED and is_zomb:
        delobj(world, corpse.id, True)

    return mtmp, events


def revive_egg(world: World, obj: Item) -> None:
    """C: revive_egg (zap.c 1156-1166) -- an egg whose species is not
    extinct gets a hatch timer.  The port has no timers (PLAN-STATE
    phase 0/C), so the hatch timer is a named skip and this reads only
    the otyp / corpsenm gates.

    SKIP: zap.c 1164-1165 -- needs timers -- the attach_egg_hatch_timeout call (the egg hatch timer; no timeout.c)
    """
    from .monst_defs import NON_PM
    from .objects import ObjType
    from .transforms import _dead_species

    if obj.otyp != int(ObjType.EGG):
        return
    if obj.corpsenm != NON_PM and not _dead_species(world, obj.corpsenm):
        # C: attach_egg_hatch_timeout(obj, 0L) -- the timers token.
        pass


def unturn_dead(
    world: World,
    mon: Monster,
    you: bool = False,
    by_hero: bool = True,
    rng=None,
) -> List[Event]:
    """C: unturn_dead (zap.c 1169-1236) -- revive every corpse and egg
    carried by ``mon``.  Returns the revival lines (C pline()s them
    through the global stream; the port returns them).

    ``you`` selects the hero's pack (C's ``is_u``); ``by_hero`` is C's
    ``!svc.context.mon_moving`` (the shop-charge gate of revive).  The
    ``youseeit`` / owner-name / shk_your naming is reduced: the port
    has no shop-owner naming at the revival site, so the owner prefix
    is empty and the corpse name is the plain ``corpse_xname``.
    """
    from .hacklib_inflection import an
    from .minion import _amonnam
    from .mondata import nonliving
    from .objects import ObjType
    from .objnam import corpse_xname
    from .pickup import encumber_msg
    from .vision import can_see

    events: List[Event] = []
    youseeit = you or can_see(world, mon.pos)
    pack = list(mon.inventory)
    res = 0
    for otmp in pack:
        if otmp.otyp == int(ObjType.EGG):
            revive_egg(world, otmp)
        if otmp.otyp != int(ObjType.CORPSE):
            continue
        corpsenm = otmp.corpsenm
        # norevive applies to the revive timer, not to an explicit
        # unturn_dead() -- save, clear, restore on failure (C 1202-
        # 1204, 1229).
        save_norevive = otmp.norevive
        otmp.norevive = False
        # C 1189-1198: the corpse name is saved BEFORE the object is
        # liable to go away (revive uses it up); the youseeit copy is
        # taken here, not after the revival.
        saved_corpsname = corpse_xname(otmp) if youseeit else ""
        mtmp2, _rev_events = revive(world, otmp, by_hero, rng)
        if mtmp2 is not None:
            res += 1
            # might get revived as a zombie rather than the corpse's
            # monster (C 1209: mtmp2->data != &mons[corpsenm]).
            different_type = mtmp2.mdata is None or mtmp2.mdata.pmidx != corpsenm
            if youseeit:
                verb = (
                    "reanimates"
                    if (mtmp2.mdata is not None and nonliving(mtmp2.mdata))
                    else "comes alive"
                )
                suffix = f" as {an(mtmp2.name)}" if different_type else ""
                events.append(
                    MessageEvent(f"{saved_corpsname} suddenly {verb}{suffix}!")
                )
            elif can_see(world, mtmp2.pos):
                events.append(MessageEvent(f"{_amonnam(mtmp2)} suddenly appears!"))
        else:
            otmp.norevive = save_norevive
    if you and res:
        events += encumber_msg(world)
    return events


def unturn_you(world: World, rng=None) -> List[Event]:
    """C: unturn_you (zap.c 1238-1249) -- the hero zaps undead turning
    at himself: revive the carried corpses / eggs, then the
    undead-feel / stun arm or "You shudder in dread."

    C 1244-1245: ``You_feel("frightened and %sstunned.", Stunned ?
    "even more " : "")`` then ``make_stunned((HStun & TIMEOUT) +
    rnd(30), FALSE)`` -- the stun duration ADDS the hero's remaining
    stun turns (the port's ``hero.stunned + roll(rng, 30)``), and
    ``talk`` is FALSE (apply_stun's own stagger line is suppressed).
    """
    from .hacklib import is_stunned
    from .mondata import is_undead
    from .rules import apply_stun, roll

    events: List[Event] = unturn_dead(
        world, world.hero, you=True, by_hero=True, rng=rng
    )
    hero = world.hero
    if hero.mdata is not None and is_undead(hero.mdata):
        events.append(
            MessageEvent(
                "You feel frightened and "
                + ("even more " if is_stunned(hero) else "")
                + "stunned."
            )
        )
        events += apply_stun(world, hero.id, hero.stunned + roll(rng, 30), talk=False)
    else:
        events.append(MessageEvent("You shudder in dread."))
    return events
