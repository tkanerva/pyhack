"""Keys and lockpicking (C: src/lock.c, PLAN-KICK.md phase B).

C's other way past a locked door: the skeleton key, the lock pick and
the credit card, applied through doapply() (`a`, src/apply.c 4286-4290
-- `case LOCK_PICK / CREDIT_CARD / SKELETON_KEY: pick_lock(obj, 0, 0,
NULL)`).  The shop's locked door is the motivation (every shop's door
is locked; C's shopkeeper carries a SKELETON_KEY -- makemon.c 703,
which the port's makemon already gives), and `#kick` (phase A) is the
loud way past; this is the quiet one.

C provenance:

  src/lock.c  pick_lock()      the command half (reduced, below)
  src/lock.c  picklock()       the occupation (whole, as a generator)
  src/lock.c  lock_action()    the activity string (whole)
  src/lock.c  reset_pick()     the context clear (the generator frame
                               IS the context here -- see below)
  src/apply.c doapply() 4286-4290
                               the caller: the lock-tool branch of `a`

Included (in C's order):

  - the getobj-side refusals a hero can meet: the wrong tool (C's
    `impossible()` -- the front-end ladder refuses it first with C's
    own apply.c 4209 line, "Sorry, I don't know how to use that."),
    "You can't hold <the> -- you have no hands!" (unreachable for the
    human hero, kept so a polymorphed one would answer C's line);
  - the door branch whole: the monster-in-the-doorway refusal ("I
    don't think <the> would appreciate that."), "You see no door
    there.", the NODOOR / ISOPEN / BROKEN refusals, the credit card's
    unlock-only refusal ("You can't lock a door with a credit card."),
    the ynq ("Unlock it?" / "Lock it?" -- the console asks, the
    command carries the answer as `confirm`), and the chance table
    (card 2*DEX, pick 3*DEX, key 70+DEX);
  - the container branch: the box on the hero's square (C's u_at arm,
    reached through getdir's self -- C's NHKF_GETDIR_SELF, cmd.c
    4029-4031), "There doesn't seem to be any sort of lock here.",
    the verb table (fix / lock it / unlock it / pick its lock), the
    broken-lock and credit-card refusals, and the chance table (card
    DEX, pick 4*DEX, key 75+DEX, halved for a cursed box);
  - the picklock occupation, whole: the moved-away / moved-box aborts
    (C's per-tick checks), the 50-tick give-up ("You give up your
    attempt at <action>."), the `rn2(100) >= chance` "still busy"
    draw, and the success line ("You succeed in <action>.") with the
    state change: a trapped door goes off (the doors.py b_trapped
    PORT MODEL's third caller, D_NODOOR + unblock_point), a locked
    door unlocks to D_CLOSED, an unlocked one LOCKS (D_LOCKED -- C
    locks as well as unlocks), a box toggles `olocked`;
  - `lock_action()` whole, including C's pointer-arithmetic spelling
    ("unlocking"+2 == "locking", ported as the [2:] slice).

STUBs / named skips (each with its C span; none is silent):

  - the resume branch (lock.c 380-403, `gx.xlock.usedtime &&
    picktyp == gx.xlock.picktyp`): C's lock-picking context is a
    GLOBAL (gx.xlock) that survives an interruption, so a second `a`
    on the same tool resumes it ("You resume your attempt at ...").
    The port's context is the occupation generator's frame and dies
    with the occupation (the _meal pattern), so there is nothing to
    resume -- an interrupted attempt simply ends (C's reset_pick,
    which the OccupationStopped handler IS).
    SKIP: lock.c 380-403 — needs resume-context — C's gx.xlock context survives an interruption (the marker rides the pick_lock site)
  - the magic-key arms (lock.c 101-135 and the touch_artifact gates
    516 / 629): is_magic_key() is the Master Key of Thievery /
    Orcus, and the port has no artifact system (Item.oartifact is
    accepted and always 0).
    SKIP: lock.c 101-135 — needs artifacts — picklock's magic-key trap-finding / disarm arm (the marker rides the _picklock site)
  - the autounlock machinery (the `flags.autounlock` arms at
    471-518 / 605-613, doopen's follow-up at 876-894 and
    do_loot_cont's callers, the `rx / container` parameters):
    no autounlock option exists in the port, so pick_lock is only
    ever reached the doapply way (rx == 0, container == None).
    SKIP: lock.c 421-427 — needs autounlock — the rx / container parameters and the UNTRAP / APPLY_KEY sub-arms (471-518)
    SKIP: lock.c 876-894 — needs autounlock — doopen's auto-unlock arm (autokey / the canned kick)
  - `autokey()` (lock.c 288-348): its only caller is doopen's
    autounlock arm (named above).
    SKIP: lock.c 288-348 — needs autounlock — autokey()'s pack scan (its only caller is doopen's autounlock arm)
  - doapply()'s other branches (the wand / book / coin / blindfold /
    pie / whip / grapple / container / grease / axe / tinning / leash
    / saddle / whistle arms, apply.c 4244-4309): this wave is the
    lock-tool branch; the rest of `a` lands with its own plan.
    SKIP: apply.c 4244-4309 — needs apply-branches — the rest of doapply() (lands with its own plan)
  - the dummies, the swallow refusals (u.uswallow -- nothing swallows
    the hero), the `can_reach_floor` / lava / water / up-at-the-
    ceiling arms of the container branch (the hero is never levitating
    or flying), the pit refusal of the door branch (the port's `stuck`
    counter does not record WHICH trap held him), the door-mimic arms
    (no mimics), the `feel_location` / drawbridge / blind arms, the
    touch_artifact checks (no artifacts), the `lknown` / `tknown`
    knowledge flags (the port has no box-knowledge state), the
    `chest_trap` of the box success (trap.c's box-trap machinery, the
    door's b_trapped sibling), the shop billing (add_damage /
    stolen_value -- the shop goods keep their bill, the same named
    skip as the kick wave's), the unwired `exercise()` calls (C 130 /
    133 / 224 / 238 / 248 / 917 / 1045 -- `core.attrib.exercise` landed
    in Wave 205; the pick_lock pair 94 / 157 IS wired below), and the
    newsym / recalc_block_point of the
    locked / unlocked transitions (a locked door blocks exactly as a
    closed one did -- only the trapped door's destruction changes the
    vision, and that keeps its unblock_point).

Simplifications (documented, not bugs):

  - **the rng is duck-typed** (`_rn2` draws through `randint`, exactly
    as `core.kick._rnl` does): the pinned demo cave runs on
    `random.Random`, which has no C rng family, and `a` can run on the
    demo map.  For `core.rnd.Rng` the draws ARE C's.
  - the ynq is the front-end's (the DropCommand.force precedent): the
    core exposes `apply_question()` -- C's qbuf text, or None when C
    would not ask -- and the console asks and fills `confirm`.  C's
    'n' (continue to the next box / give up) is the core's silent
    `confirm=False` no-op; the house rule spends the turn on it.
  - C walks the floor pile and asks about EACH box in turn ('n' ->
    next box); the port asks about one -- the top (the most recently
    placed, the same "top" rule `core.kick` uses) -- because a single
    `confirm` flag cannot answer a loop.  With no box under the hero
    the refusal is C's own line.
  - the per-tick "you moved" check compares the hero's position: C
    compares the door against `levl[u.ux + u.dx][u.uy + u.dy]` (the
    facing from the last move), so ANY hero move ends the attempt --
    the port reads the same answer off the position pair.
"""

from __future__ import annotations

from typing import Generator, List, Optional, Tuple

from .attrib import A_DEX, exercise
from .events import Event, MessageEvent
from .hacklib_inflection import an
from .mondata import nohands
from .monst_defs import MapAppearance
from .objects import ObjClass, ObjType
from .occupation import OccupationStopped, start_occupation
from .role import PM_ROGUE, role_if
from .types import (
    DoorMask,
    Item,
    Monster,
    Pos,
    TerrainType,
    World,
    is_door,
    is_sdoor,
    you,
)
from .vision import block_point, can_see, recalc_block_point, unblock_point

__all__ = [
    "LOCK_TOOL_OTYPS",
    "apply_question",
    "doorlock",
    "lock_action",
    "pick_lock",
]

# C: the three tools doapply() hands to pick_lock (apply.c 4286-4288)
LOCK_TOOL_OTYPS = frozenset(
    {
        ObjType.SKELETON_KEY.value,
        ObjType.LOCK_PICK.value,
        ObjType.CREDIT_CARD.value,
    }
)

# C: lock.c#lock_action()'s actions[] table.  The "+2" of C's
# pointer arithmetic ("unlocking"+2 == "locking") is the [2:] slice.
_ACTIONS = (
    "unlocking the door",  # [0]
    "unlocking the chest",  # [1]
    "unlocking the box",  # [2]
    "picking the lock",  # [3]
)


def _rn2(rng, n: int) -> int:
    """C: rn2(n) -- the duck-typed draw of `core.kick._rnl` (the demo
    cave's rng has no C family; ``Rng.randint(0, n - 1)`` IS ``rn2(n)``)."""
    return rng.randint(0, n - 1)


def lock_action(
    locked: Optional[bool], box: Optional[Item], picktyp: Optional[int]
) -> str:
    """C: lock.c#lock_action() -- the activity string, in C's order:
    an unlocked door / box is being LOCKED now (the actions[0/1/2]
    "+2"), a pick or a card is always "picking the lock", and a key
    unlocks (or locks) the door / box by name.  ``locked`` is the
    door's D_LOCKED test (None: no door in context); ``box`` is the
    container (None: no box in context)."""
    # C: if (gx.xlock.door && !(gx.xlock.door->doormask & D_LOCKED))
    if locked is not None and not locked:
        return _ACTIONS[0][2:]  # "locking the door"
    if box is not None and not box.olocked:
        base = _ACTIONS[1] if box.otyp == ObjType.CHEST.value else _ACTIONS[2]
        return base[2:]  # "locking the chest" / "locking the box"
    # C: else if (gx.xlock.picktyp == LOCK_PICK) / CREDIT_CARD
    if picktyp in (ObjType.LOCK_PICK.value, ObjType.CREDIT_CARD.value):
        return _ACTIONS[3]
    if locked is not None:
        return _ACTIONS[0]  # "unlocking the door"
    if box is not None:
        return _ACTIONS[1] if box.otyp == ObjType.CHEST.value else _ACTIONS[2]
    return _ACTIONS[3]


def _top_box(world: World, pos: Pos) -> Optional[Item]:
    """C: the Is_box() scan of ``svl.level.objects[x][y]`` -- C walks
    the chain head-first (the most recent first), and the port's pile
    is the dict's insertion order, so the top is the LAST box placed
    (the same "top" rule `core.kick._floor_item_at` uses).

    C: obj.h 338 -- ``Is_box(o)`` is LARGE_BOX or CHEST (the ICE_BOX
    and the bags are NOT lockable boxes in 5.0)."""
    box: Optional[Item] = None
    for item in world.items_at(pos):
        if item.otyp in (ObjType.LARGE_BOX.value, ObjType.CHEST.value):
            box = item
    return box


def _door_chance(world: World, hero: Monster, picktyp: int) -> int:
    """C: pick_lock's door table (lock.c 632-644): card 2*DEX + 20*rogue,
    pick 3*DEX + 30*rogue, key 70+DEX (the Role_if(PM_ROGUE) term is
    the +20 / +30 -- C 634 / 637)."""
    rogue = role_if(world, PM_ROGUE)
    if picktyp == ObjType.CREDIT_CARD.value:
        return 2 * you(hero).udex + 20 * rogue
    if picktyp == ObjType.LOCK_PICK.value:
        return 3 * you(hero).udex + 30 * rogue
    return 70 + you(hero).udex


def _box_chance(world: World, hero: Monster, picktyp: int) -> int:
    """C: pick_lock's container table (lock.c 520-532): card DEX +
    20*rogue, pick 4*DEX + 25*rogue, key 75+DEX.  The cursed halving
    (``otmp->cursed``) is applied by the caller, as in C."""
    rogue = role_if(world, PM_ROGUE)
    if picktyp == ObjType.CREDIT_CARD.value:
        return you(hero).udex + 20 * rogue
    if picktyp == ObjType.LOCK_PICK.value:
        return 4 * you(hero).udex + 25 * rogue
    return 75 + you(hero).udex


def doorlock(world: World, otmp: Item, pos: Pos) -> Tuple[bool, List[Event]]:
    """C: doorlock (src/lock.c 1103-1273) -- the door / secret door was
    hit with a wand or spell effect; True when something happened.

    C's caller is bhit's ZAPPED_WAND door arm (zap.c 4070-4089: the
    WAN_OPENING / WAN_LOCKING / WAN_STRIKING / SPE_KNOCK /
    SPE_WIZARD_LOCK / SPE_FORCE_BOLT rows).  A LIST-RETURNING ENTRY
    POINT (the state writes are C's own -- doorlock WRITES the doormask
    inline, exactly like doors.open_door / doors.destroy_door); it is
    not a beam producer, so the purity gate does not scan it.

    Included (in C's order):

    - the SDOOR head (1113-1132): the opening / striking family turns
      a secret door into a real one ("A door appears in the wall!"),
      the locking family refuses;
    - the LOCKING / WIZARD_LOCK arm (1134-1192): the obstructed /
      trapped-doorway guards, the doormask message switch, the
      block_point + D_LOCKED write;
    - the OPENING / KNOCK arm (1193-1200): the locked door unlocks;
    - the STRIKING / FORCE_BOLT arm (1201-1253): the trapped sub-arm
      (the door blows away, loudness 40) and the D_BROKEN smash
      (loudness 20), both with the wake_nearto tail (1260-1265;
      distance SQUARED -- C passes raw loudness into wake_nearto's
      dist2 compare, the port's standing convention).

    Named skips (each with its C span; none is silent):

    - the rogue-level arm (1137-1159): no rogue level exists;
    - the mb_trapped call of the trapped sub-arm (1216): the port has
      no monster door-trap explosion (the standing mb_trapped token);
    - the shop damage tail (1263-1264): no shop billing;
    - the picking_at / stop_occupation + reset_pick tail (1267-1271):
      the occupation-interrupt token.

    The Deaf gates of the loud arms (1224 / 1242: the "You hear ..."
    fallbacks) stay unported -- the port has no Deaf state (the
    deafness token); the "KABOOM!!" / "crashes open" see lines ride
    when the hero can see the square.

    DRAW-FREE."""
    events: List[Event] = []
    tile = world.map.tile_at(pos)
    if is_sdoor(tile.typ):
        # C 1113-1132: the SDOOR head.
        otyp = otmp.otyp
        if otyp in (
            ObjType.WAN_OPENING.value,
            ObjType.SPE_KNOCK.value,
            ObjType.WAN_STRIKING.value,
            ObjType.SPE_FORCE_BOLT.value,
        ):
            tile.typ = TerrainType.DOOR
            tile.door_mask = DoorMask.CLOSED | (tile.door_mask & DoorMask.TRAPPED)
            from .display import newsym  # local import: display reads no cycle

            newsym(world, pos)
            if can_see(world, pos):
                events.append(MessageEvent("A door appears in the wall!"))
            if otyp in (ObjType.WAN_OPENING.value, ObjType.SPE_KNOCK.value):
                return True, events
            # striking: continue door handling below
        else:
            # C 1127-1131: WAN_LOCKING / SPE_WIZARD_LOCK / default.
            return False, events
    # C 1134-1257: the otyp switch.
    res = True
    loudness = 0
    msg: Optional[str] = None
    dustcloud = "A cloud of dust"
    quickly_dissipates = "quickly dissipates"
    mysterywand = otmp.oclass == ObjClass.WAND and not otmp.dknown
    otyp = otmp.otyp
    if otyp in (ObjType.WAN_LOCKING.value, ObjType.SPE_WIZARD_LOCK.value):
        # SKIP: lock.c 1137-1159 -- needs rogue-level -- the Is_rogue_level arm (the doorway-hiding substitute; no rogue level)
        if _obstructed(world, pos, mysterywand):
            return False, events
        # C 1162-1169: no doors over traps (the pits & trap doors).
        from .display import trap_at  # local import: display reads no cycle

        if trap_at(world, pos) is not None:
            events.append(
                MessageEvent(
                    f"{dustcloud} springs up in the doorway, but "
                    f"{quickly_dissipates}."
                )
            )
            return False, events
        mask = tile.door_mask & ~DoorMask.TRAPPED
        if mask == DoorMask.CLOSED:
            msg = "The door locks!"
        elif mask == DoorMask.ISOPEN:
            msg = "The door swings shut, and locks!"
        elif mask == DoorMask.BROKEN:
            msg = "The broken door reassembles and locks!"
        elif not mask:
            msg = "A cloud of dust springs up and assembles itself " "into a door!"
        else:
            res = False
        block_point(world, pos)
        tile.door_mask = DoorMask.LOCKED | (tile.door_mask & DoorMask.TRAPPED)
        from .display import newsym  # local import: display reads no cycle

        newsym(world, pos)
    elif otyp in (ObjType.WAN_OPENING.value, ObjType.SPE_KNOCK.value):
        # C 1193-1200.
        if tile.door_mask & DoorMask.LOCKED:
            msg = "The door unlocks!"
            tile.door_mask = DoorMask.CLOSED | (tile.door_mask & DoorMask.TRAPPED)
        else:
            res = False
    elif otyp in (ObjType.WAN_STRIKING.value, ObjType.SPE_FORCE_BOLT.value):
        # C 1201-1253.
        if tile.door_mask & (DoorMask.LOCKED | DoorMask.CLOSED):
            if tile.door_mask & DoorMask.TRAPPED:
                # C 1207-1233: the trapped sub-arm -- the door blows
                # away, loudness 40.
                mtmp = world.monster_at(pos)
                tile.door_mask = DoorMask(0)  # D_NODOOR
                unblock_point(world, pos)
                from .display import newsym  # local import: display reads no cycle

                newsym(world, pos)
                # SKIP: lock.c 1216 -- needs mb_trapped -- the mb_trapped(mtmp, sawit || seeit) call (the monster door-trap explosion)
                if mtmp is None:
                    loudness = 40
            else:
                # C 1234-1250: the D_BROKEN smash, loudness 20.
                tile.door_mask = DoorMask.BROKEN
                recalc_block_point(world, pos)
                loudness = 20
        else:
            res = False
    # C 1258-1265: the tail.
    if msg and can_see(world, pos):
        events.append(MessageEvent(msg))
    if loudness > 0:
        # door was destroyed: the wake_nearto tail (C passes the raw
        # loudness into dist2's compare -- SQUARED, the port's
        # standing convention).
        # SKIP: lock.c 1263-1264 -- needs shop-billing -- the add_damage(SHOP_DOOR_COST) shop-room arm
        from .monmove import wake_nearto_core  # local import: monmove reads no cycle

        wake_nearto_core(world, pos, loudness)
    # SKIP: lock.c 1267-1271 -- needs occupation-interrupt -- the picking_at(x, y) stop_occupation / reset_pick arm (the hero's lock-picking interrupted by an unseen monster zap)
    return res, events


def _obstructed(world: World, pos: Pos, quietly: bool) -> bool:
    """C: obstructed (src/lock.c 926-953) -- a monster (other than a
    furniture mimic) or an object standing in the doorway.

    The C "tail" / "blocks the way!" message arms are display-gated
    (Some_Monnam + canspotmon); the port's quiet reading is the state
    answer only -- the same shape doors._monster_at gives."""
    mtmp = world.monster_at(pos)
    if mtmp is not None and mtmp.m_ap_type != MapAppearance.M_AP_FURNITURE:
        return True
    return bool(world.items_at(pos))


def _picklock(
    world: World,
    hero_id: str,
    action: str,
    chance: int,
    door_pos: Optional[Pos],
    box_id: Optional[str],
    hero_pos: Pos,
) -> Generator[List[Event], None, List[Event]]:
    """C: lock.c#picklock() -- the occupation, as a generator (the
    _meal pattern): one round per send, the task state (the door or
    the box, the chance, the action, the usedtime) in this frame --
    C's gx.xlock struct.

    The per-tick checks are C's: the hero moved (the door is no
    longer ahead) or the box moved, the doormask switch (NODOOR /
    ISOPEN / BROKEN abort WITH their lines), the 50-tick give-up, and
    the ``rn2(100) >= chance`` "still busy" draw.  The success line
    and the state change follow C's order; the magic-key disarm arm
    is the module docstring's `SKIP: lock.c 101-135` marker (no
    artifacts)."""
    usedtime = 0
    ev: List[Event] = []
    try:
        while True:
            rng = yield ev  # sent: this round's rng; yielded: events
            ev = []
            hero = world.actors[hero_id]
            if door_pos is not None:
                # C: gx.xlock.door != &levl[u.ux + u.dx][u.uy + u.dy]
                # -- the hero moved, so the door is not ahead anymore
                if hero.pos != hero_pos:
                    return ev  # C: usedtime = 0, silently
                tile = world.map.tile_at(door_pos)
                mask = tile.door_mask
                if mask == DoorMask(0):
                    ev.append(MessageEvent("This doorway has no door."))
                    return ev
                if mask == DoorMask.ISOPEN:
                    ev.append(MessageEvent("You cannot lock an open door."))
                    return ev
                if mask == DoorMask.BROKEN:
                    ev.append(MessageEvent("This door is broken."))
                    return ev
            else:
                box = world.items.get(box_id or "")
                # C: box->where != OBJ_FLOOR || ox != u.ux || oy != u.uy
                if box is None or box.carrier is not None or box.pos != hero.pos:
                    return ev  # C: you or it moved, silently
            # C: if (gx.xlock.usedtime++ >= 50 || nohands(...))
            mdata = hero.mdata
            if usedtime >= 50 or (mdata is not None and nohands(mdata)):
                ev.append(MessageEvent(f"You give up your attempt at {action}."))
                ev.extend(exercise(world, A_DEX, True, rng))  # C: 94
                return ev
            usedtime += 1
            if _rn2(rng, 100) >= chance:
                continue  # C: return 1 -- still busy
            # SKIP: lock.c 101-135 — needs artifacts — the magic-key trap-finding / disarm arm (is_magic_key is always false)
            ev.append(MessageEvent(f"You succeed in {action}."))
            if door_pos is not None:
                tile = world.map.tile_at(door_pos)
                mask = tile.door_mask
                if mask & DoorMask.TRAPPED:
                    # C: b_trapped("door", FINGER) -- the port's door
                    # -trap line (doors.open_door / dokick's caller)
                    ev.append(MessageEvent("A trap on the door goes off!"))
                    tile.door_mask = DoorMask(0)  # D_NODOOR: sprung
                    unblock_point(world, door_pos)
                    # SKIP: lock.c 144-145 — needs shop-billing — C's add_damage(SHOP_DOOR_COST) in a shop room
                elif mask & DoorMask.LOCKED:
                    tile.door_mask = DoorMask.CLOSED  # unlocked
                else:
                    tile.door_mask = DoorMask.LOCKED  # C: locks too!
            else:
                box = world.items.get(box_id or "")
                if box is not None:
                    box.olocked = not box.olocked
                    # SKIP: lock.c 153 — needs box-knowledge — C's lknown = 1 write (no box-knowledge state)
                    # SKIP: lock.c 154-155 — needs chest-trap — C's chest_trap(box, FINGER, FALSE) if otrapped (the door's b_trapped sibling; trap.c's box-trap machinery)
            ev.extend(exercise(world, A_DEX, True, rng))  # C: 157
            return ev  # C: usedtime = 0; return 0 -- the attempt ends
    except OccupationStopped:
        # C: reset_pick() -- the context (this frame) is cleared; the
        # framework appends the "You stop <action>." line
        return []


def apply_question(world: World, item_id: str, dx: int, dy: int) -> Optional[str]:
    """C's ynq before the attempt (lock.c 470-474 / 540-545), as the
    console asks it (the DropCommand.force precedent): C's qbuf text,
    or None when C would not ask (the core's refusal lines answer
    instead -- no door, a monster in the doorway, the no-lock-here
    refusal, the credit card's unlock-only refusal)."""
    item = world.items.get(item_id)
    if item is None or item.otyp not in LOCK_TOOL_OTYPS:
        return None
    hero = world.hero
    picktyp = item.otyp
    if dx == 0 and dy == 0:
        # C: the container branch's safe_qbuf ("There is <box> here;
        # <verb> <it|its lock>?")
        box = _top_box(world, hero.pos)
        if box is None:
            return None
        if box.broken:
            verb, it = "fix", False
        elif not box.olocked:
            verb, it = "lock", True
        elif picktyp != ObjType.LOCK_PICK.value:
            verb, it = "unlock", True
        else:
            verb, it = "pick", False
        return f"There is {an(box.name)} here; {verb} {'it' if it else 'its lock'}?"
    pos: Pos = (hero.pos[0] + dx, hero.pos[1] + dy)
    if not world.map.in_bounds(pos):
        return None
    tile = world.map.tile_at(pos)
    if not is_door(tile.typ):
        return None
    if world.monster_at(pos) is not None:
        return None
    mask = tile.door_mask
    if mask == DoorMask(0) or mask == DoorMask.ISOPEN or mask == DoorMask.BROKEN:
        return None
    locked = bool(mask & DoorMask.LOCKED)
    if picktyp == ObjType.CREDIT_CARD.value and not locked:
        return None
    # C: Sprintf(qbuf, "%s it%s%s?", (locked) ? "Unlock" : "Lock", ...)
    return "Unlock it?" if locked else "Lock it?"


def pick_lock(
    world: World,
    hero_id: str,
    item_id: str,
    dx: int,
    dy: int,
    rng,
    confirm: bool = True,
) -> List[Event]:
    """C: lock.c#pick_lock -- the command half, in C's order (the
    doapply way: rx == 0, container == None; the autounlock callers
    are named skips in the module docstring).

    A producer like `core.kick.dokick` but without the damage: the
    state changes (the door mask, the box's olocked) are applied
    here, as `core.doors` does, and the multi-round attempt is the
    occupation (start_occupation / run_occupation, the eat pattern) --
    the command turn starts it, the next turns tick it.  ``confirm``
    is C's ynq answer (the console asks; False is C's 'n' -- the
    silent no-op, the house rule spends the turn)."""
    hero = world.actors[hero_id]
    item = world.items.get(item_id)
    if item is None or item.carrier != hero_id:
        # C: getobj only ever answers with a carried object
        return []
    picktyp = item.otyp
    if picktyp not in LOCK_TOOL_OTYPS:
        # C: impossible("picking lock with object %d?") -- a wizard-
        # mode panic, not a player line; the ladder refuses the wrong
        # tool first with C's own apply.c 4209 line
        return []
    # SKIP: lock.c 380-403 — needs resume-context — C's gx.xlock context survives an interruption; the port's is the occupation frame and dies with it
    mdata = hero.mdata
    if mdata is not None and nohands(mdata):
        # C: You_cant("hold %s -- you have no hands!", doname(pick))
        return [MessageEvent(f"You can't hold the {item.name} -- you have no hands!")]
    elif you(hero).uswallow:
        # C 408-412: You_cant("%sunlock %s.", card ? "" : "lock or ",
        # mon_nam(u.ustuck)) -- Wave 251: LIVE (the swallow state)
        stuck_id = you(hero).ustuck
        stuck = world.actors.get(stuck_id or "") if stuck_id is not None else None
        victim = stuck.name if stuck is not None else "the monster"
        word = "unlock" if picktyp == ObjType.CREDIT_CARD.value else "lock or unlock"
        return [MessageEvent(f"You can't {word} the {victim}.")]
    if not confirm:
        # C: the 'n' at the ynq -- DID_NOTHING, no message, no turn
        # (the house rule spends the turn on it)
        return []
    if dx == 0 and dy == 0:
        return _pick_box(world, hero, item)
    # the rng flows through the occupation's send(), not this turn
    return _pick_door(world, hero, item, dx, dy)


def _pick_door(
    world: World, hero: Monster, item: Item, dx: int, dy: int
) -> List[Event]:
    """C: pick_lock's door branch (lock.c 428-545), in C's order: the
    monster in the doorway, the no-door / NODOOR / ISOPEN / BROKEN
    refusals, the credit card's unlock-only refusal, the ynq (the
    caller's `confirm`), the chance table, and the occupation."""
    pos: Pos = (hero.pos[0] + dx, hero.pos[1] + dy)
    if not world.map.in_bounds(pos):
        # C: get_adjacent_loc's isok failure
        return [MessageEvent("Invalid location!")]
    target = world.monster_at(pos)
    if target is not None and not target.is_hero:
        # SKIP: lock.c 562-576 — needs mimic — the shk/oracle SetVoice verbalize arm and the door-mimic arm (no mimics, no SetVoice)
        return [MessageEvent(f"I don't think the {target.name} would appreciate that.")]
    tile = world.map.tile_at(pos)
    if not is_door(tile.typ):
        # SKIP: lock.c 578-592 — needs vision — the feel_location / drawbridge / blind arms of the not-a-door case
        return [MessageEvent("You see no door there.")]
    mask = tile.door_mask
    if mask == DoorMask(0):
        return [MessageEvent("This doorway has no door.")]
    if mask == DoorMask.ISOPEN:
        return [MessageEvent("You cannot lock an open door.")]
    if mask == DoorMask.BROKEN:
        return [MessageEvent("This door is broken.")]
    # SKIP: lock.c 605-613 — needs autounlock — C's UNTRAP trap-check arm of the door branch (no autounlock option)
    locked = bool(mask & DoorMask.LOCKED)
    picktyp = item.otyp
    # C: credit cards are only good for unlocking
    if picktyp == ObjType.CREDIT_CARD.value and not locked:
        return [MessageEvent("You can't lock a door with a credit card.")]
    # C: ynq("Unlock it?" / "Lock it?") -- the console asked; False
    # never reaches here (pick_lock returned above)
    chance = _door_chance(world, hero, picktyp)
    action = lock_action(locked, None, picktyp)
    start_occupation(
        world,
        _picklock(
            world,
            hero.id,
            action,
            chance,
            door_pos=pos,
            box_id=None,
            hero_pos=hero.pos,
        ),
        action,
    )
    return []


def _pick_box(world: World, hero: Monster, item: Item) -> List[Event]:
    """C: pick_lock's container branch (lock.c 428-478), reduced as
    the module docstring says (one box -- the top; the per-box loop
    and the autounlock arms are named)."""
    # SKIP: lock.c 435-460 — needs hero-terrain — the u.dz up-at-the-ceiling / lava / pool / can_reach_floor arms (the hero is never levitating, flying, in lava or in water)
    box = _top_box(world, hero.pos)
    if box is None:
        # C: There("doesn't seem to be any sort of lock here.")
        return [MessageEvent("There doesn't seem to be any sort of lock here.")]
    picktyp = item.otyp
    # C: the broken / card refusals come AFTER the ynq ('y'); the
    # console asked (confirm), and pick_lock already returned on 'n'
    if box.broken:
        # C: You_cant("fix its broken lock with %s.", ansimpleoname(pick))
        # (ansimpleoname = "the" for uniques, an() otherwise; a lock tool
        # is never unique, so the port's an() is the faithful equivalent)
        return [MessageEvent(f"You can't fix its broken lock with {an(item.name)}.")]
    if picktyp == ObjType.CREDIT_CARD.value and not box.olocked:
        # C: You_cant("do that with %s.", an(simple_typename(picktyp)))
        return [MessageEvent("You can't do that with a credit card.")]
    chance = _box_chance(world, hero, picktyp)
    if box.cursed:
        chance //= 2  # C: if (otmp->cursed) ch /= 2
    action = lock_action(None, box, picktyp)
    start_occupation(
        world,
        _picklock(
            world,
            hero.id,
            action,
            chance,
            door_pos=None,
            box_id=box.id,
            hero_pos=hero.pos,
        ),
        action,
    )
    return []
