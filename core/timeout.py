"""Timeout queue and the supported per-turn dialogue arms (timeout.c).

Phase 0 ports the ordered queue and its bookkeeping.  Phase A1 adds the
C-named sleep and region dialogue helpers.  Phase A2a adds the spell-protection
countdown.  A2b-1 reconciled the legacy potion fields into You.prop_timers;
the generic property loop and supported expiry arms remain A2b-2.  The queue
returns ``TimerEvent``
records and draws no randomness; object callback effects remain phase C.  The
existing actor, polymorph, region and end-of-turn queue ordering is unchanged.

C arguments are pointers.  The port uses item/monster ids and ``(lev, pos)``
for level timers, preserving identity without object graphs in ``World``.

PLAN-LIGHT phase E1 lands the burning lifecycle (timeout.c 1382-1844):
``begin_burn`` / ``end_burn`` / ``cleanup_burn`` / ``burn_object`` plus
``see_lamp_flicker`` / ``lantern_message`` and the ``BURN_OBJECT``
dispatch in ``run_timers``.  The remaining object callbacks
(egg / figurine / storm) stay under the row above.

The save / restore pair (save_timers / restore_timers, timeout.c
2667-2728) closed by deletion in PLAN-SAVE-RESTORE phase D: the pickle
is the serialiser (core/save.py: SaveGame / save_game / restore_game).

SKIP: timeout.c 587-640 -- needs timers -- unported nh_timeout heads and dialogue call sites (A2b)
SKIP: timeout.c 649-651 -- needs timers -- creamed counter expiry (A2b)
SKIP: timeout.c 658-661 -- needs display -- spell-protection haze color rendering (the message text is landed)
SKIP: timeout.c 663-673 -- needs timers -- gallop/flying setup for the deferred property loop (A2b)
SKIP: timeout.c 686-946 -- needs timers -- remaining property expiry arms (A2b; stoned/polymorph/spell protection landed)
SKIP: timeout.c 950-974 -- needs sleep-duration -- fall_asleep and its C wakeup bookkeeping
SKIP: timeout.c 980-1341 -- needs timers -- the remaining object callbacks: attach_egg_hatch_timeout / kill_egg / hatch_egg / learn_egg_type / attach_fig_transform_timeout / slip_or_trip (PLAN-STATE phase C; the burning lifecycle landed in PLAN-LIGHT phase E1)
SKIP: timeout.c 1846-1892 -- needs air-levels -- do_storms lightning and thunder
"""

from __future__ import annotations

from typing import List, Optional

from .events import Event, MessageEvent, TimerEvent
from .objects import ObjType, Prop
from .types import Item, Pos, Timer, TimerFunc, TimerKind, World, you


def _kind(value) -> TimerKind:
    kind = TimerKind(value)
    if kind == TimerKind.NONE:
        raise ValueError("start_timer: TIMER_NONE is invalid")
    return kind


def _func(value) -> TimerFunc:
    return TimerFunc(value)


def _same_argument(
    timer: Timer, arg: Optional[str], pos: Optional[Pos], lev: Optional[int]
) -> bool:
    if pos is not None:
        return (
            timer.kind == TimerKind.LEVEL
            and timer.pos == pos
            and (lev is None or timer.lev == lev)
        )
    return timer.arg == arg


def _item(world: World, item_id: str) -> Item:
    try:
        return world.items[item_id]
    except KeyError as exc:
        raise ValueError(f"timer refers to unknown item {item_id}") from exc


def insert_timer(world: World, timer: Timer) -> None:
    """C: insert_timer (2466-2480): before the first equal/larger deadline."""
    index = len(world.timers)
    for i, current in enumerate(world.timers):
        if current.when >= timer.when:
            index = i
            break
    world.timers.insert(index, timer)


def remove_timer(
    world: World,
    func: TimerFunc,
    arg: Optional[str] = None,
    pos: Optional[Pos] = None,
    lev: Optional[int] = None,
) -> Optional[Timer]:
    """C: remove_timer (2482-2502), matching func and argument identity."""
    func = _func(func)
    for i, timer in enumerate(world.timers):
        if timer.func == func and _same_argument(timer, arg, pos, lev):
            return world.timers.pop(i)
    return None


def start_timer(
    world: World,
    when: int,
    kind: TimerKind,
    func: TimerFunc,
    arg: Optional[str] = None,
    pos: Optional[Pos] = None,
    lev: Optional[int] = None,
) -> bool:
    """C: start_timer (2246-2292); ``when`` is relative to ``world.turn``.

    Returns False for C's duplicate refusal.  Invalid kinds/functions and
    missing level/entity arguments are Python errors, not silent timers.
    """
    kind = _kind(kind)
    func = _func(func)
    if kind == TimerKind.LEVEL:
        if pos is None:
            raise ValueError("a level timer needs pos")
        lev = world.lev if lev is None else lev
    elif kind in (TimerKind.OBJECT, TimerKind.MONSTER) and arg is None:
        raise ValueError("an object/monster timer needs an entity id")
    if kind == TimerKind.OBJECT:
        _item(world, arg)  # type: ignore[arg-type]
    for current in world.timers:
        if (
            current.kind == kind
            and current.func == func
            and _same_argument(current, arg, pos, lev)
        ):
            return False
    timer = Timer(
        when=world.turn + when,
        tid=world.timer_id,
        kind=kind,
        func=func,
        arg=arg,
        pos=pos,
        lev=world.lev if lev is None else lev,
    )
    world.timer_id += 1
    insert_timer(world, timer)
    if kind == TimerKind.OBJECT:
        _item(world, arg).timed += 1  # type: ignore[arg-type]
    return True


def stop_timer(
    world: World,
    func: TimerFunc,
    arg: Optional[str] = None,
    pos: Optional[Pos] = None,
    lev: Optional[int] = None,
) -> int:
    """C: stop_timer (2298-2318): remaining time, or 0 when absent."""
    timer = remove_timer(world, func, arg, pos, lev)
    if timer is None:
        return 0
    if timer.kind == TimerKind.OBJECT:
        _item(world, timer.arg).timed -= 1  # type: ignore[arg-type]
    return timer.when - world.turn


def peek_timer(
    world: World,
    func: TimerFunc,
    arg: Optional[str] = None,
    pos: Optional[Pos] = None,
    lev: Optional[int] = None,
) -> int:
    """C: peek_timer (2323-2333): absolute expiry, or 0 when absent."""
    func = _func(func)
    for timer in world.timers:
        if timer.func == func and _same_argument(timer, arg, pos, lev):
            return timer.when
    return 0


def run_timers(world: World, rng=None) -> List[Event]:
    """C: run_timers (2221-2241); draws nothing in this queue-only phase.

    ``rng`` is accepted (and unused) because C's timer callbacks do draw
    -- rot_organic's rn2, the egg / glob timers -- and nh_timeout already
    threads the turn's rng down through here.  The argument is optional
    only so the queue's own pins can call it without a stand-in."""
    events: List[Event] = []
    while world.timers and world.timers[0].when <= world.turn:
        timer = world.timers.pop(0)
        if timer.kind == TimerKind.OBJECT:
            _item(world, timer.arg).timed -= 1  # type: ignore[arg-type]
        # PLAN-LIGHT E1: the BURN_OBJECT callback (timeout.c 2221-2241
        # calls timeout_funcs[curr->func_index].f for every due timer).
        # The callback runs AFTER the timed decrement, as in C, and its
        # re-arm (begin_burn) / extinction events ride along in the
        # same return list, in dispatch order, before the TimerEvent.
        if timer.func == TimerFunc.BURN_OBJECT and timer.arg is not None:
            burn_item = world.items.get(timer.arg)
            if burn_item is not None:
                events += burn_object(world, burn_item, timer.when)
        events.append(
            TimerEvent(
                tid=timer.tid,
                when=timer.when,
                kind=timer.kind,
                func=timer.func,
                arg=timer.arg,
                pos=timer.pos,
                lev=timer.lev,
            )
        )
    return events


def obj_move_timers(world: World, src: Item, dest: Item) -> None:
    """C: obj_move_timers (2338-2353)."""
    if src is dest:
        raise ValueError("obj_move_timers: source and destination are the same")
    moving = [
        timer
        for timer in world.timers
        if timer.kind == TimerKind.OBJECT and timer.arg == src.id
    ]
    if len(moving) != src.timed:
        raise RuntimeError("obj_move_timers: object timed count mismatch")
    for timer in moving:
        timer.arg = dest.id
        dest.timed += 1
    src.timed = 0


def obj_split_timers(world: World, src: Item, dest: Item) -> None:
    """C: obj_split_timers (2358-2370), duplicating each object timer."""
    for timer in list(world.timers):
        if timer.kind == TimerKind.OBJECT and timer.arg == src.id:
            start_timer(
                world,
                timer.when - world.turn,
                TimerKind.OBJECT,
                timer.func,
                arg=dest.id,
                lev=timer.lev,
            )


def obj_stop_timers(world: World, obj: Item) -> None:
    """C: obj_stop_timers (2376-2398).  Cleanup callbacks remain phase C."""
    world.timers = [
        timer
        for timer in world.timers
        if not (timer.kind == TimerKind.OBJECT and timer.arg == obj.id)
    ]
    obj.timed = 0


def obj_has_timer(world: World, obj: Item, timer_type: TimerFunc) -> bool:
    """C: obj_has_timer (2403-2409)."""
    return peek_timer(world, timer_type, arg=obj.id) != 0


def spot_stop_timers(
    world: World, x: int, y: int, func: TimerFunc, lev: Optional[int] = None
) -> None:
    """C: spot_stop_timers (2415-2438), scoped to the requested level."""
    func = _func(func)
    pos = (x, y)
    lev = world.lev if lev is None else lev
    world.timers = [
        timer
        for timer in world.timers
        if not (
            timer.kind == TimerKind.LEVEL
            and timer.func == func
            and timer.pos == pos
            and timer.lev == lev
        )
    ]


def spot_time_expires(
    world: World, x: int, y: int, func: TimerFunc, lev: Optional[int] = None
) -> int:
    """C: spot_time_expires (2444-2456), scoped to the requested level."""
    lev = world.lev if lev is None else lev
    return peek_timer(world, func, pos=(x, y), lev=lev)


def spot_time_left(
    world: World, x: int, y: int, func: TimerFunc, lev: Optional[int] = None
) -> int:
    """C: spot_time_left (2458-2463), scoped to the requested level."""
    expires = spot_time_expires(world, x, y, func, lev)
    return expires - world.turn if expires > 0 else 0


def _spell_protection_timeout(world: World) -> List[Event]:
    """C: nh_timeout's u.usptime countdown (timeout.c 652-662).

    Each expiry decrements the protection layers and restores the prior
    duration.  AC is computed by ``worn.uac``, which now includes hero
    ``uspellprot`` exactly as C's find_ac does.  The color-coded rendering
    is represented by the same message text; no RNG is drawn.
    """
    hero = world.hero
    if you(hero).usptime <= 0:
        return []
    you(hero).usptime -= 1
    if you(hero).usptime > 0:
        return []
    if you(hero).uspellprot <= 0:
        return []
    you(hero).usptime = you(hero).uspmtime
    you(hero).uspellprot -= 1
    if hero.blind:
        return []
    text = (
        "The golden haze around you becomes less dense."
        if you(hero).uspellprot
        else "The golden haze around you disappears."
    )
    return [MessageEvent(text)]


def nh_timeout(world: World, rng) -> List[Event]:
    """C: the landed A2a slice of nh_timeout (timeout.c 587-948).

    The spell-protection countdown is landed; region_dialogue remains an
    independent A1 helper until the C call order is reconciled.  A2b-1 made
    You.prop_timers the single timed-intrinsic store for potion, spell and
    equipment state.  A2b-2 will wire tick_prop_timers and supported expiry
    arms here; other sources remain independent (untimed intrinsic or worn
    gear), so expiry messages must still test the complete property query.
    The actor,
    polymorph and region ticks remain at their current step sites; their order
    is a separate A2b audit.  run_timers remains last.

    ``rng`` is REQUIRED although the landed slice draws nothing (the
    countdown is pure arithmetic): C's unported heads do -- fall_asleep's
    rn1(10, 25 - 12*bcsign) (timeout.c 950-974) and the property loop's
    expiry arms -- and they land inside this function.  Threading the
    turn's rng now is what keeps ``step``'s call site stable across A2b-2
    and A2b-3."""
    events = _spell_protection_timeout(world)
    events += run_timers(world, rng)
    return events


# ============================================================
# PLAN-LIGHT phase E1: the burning lifecycle
# (timeout.c 1344-1844)
# ============================================================
#
# `begin_burn` / `end_burn` / `cleanup_burn` / `burn_object` under
# their C names, over `core.light`'s source list (light.c, phases
# A-C) and this module's own queue.  C's pline / You_see / newsym /
# update_inventory arms become MessageEvent returns where a caller
# can surface them; `burn_object` is the only one that returns
# events.  The `world` / `item` shape follows the rest of this
# module: C reads `svm.moves`, `u.ux / u.uy` and the timer queue
# from file scope, the port passes the world explicitly.


def _is_candle(item: Item) -> bool:
    """C: Is_candle (include/obj.h 382-383) -- the two candle rows."""
    return item.otyp in (int(ObjType.TALLOW_CANDLE), int(ObjType.WAX_CANDLE))


def _carried_by_hero(world: World, item: Item) -> bool:
    """C: carried(obj) (obj.h 77: ``obj->where == OBJ_INVENT``)."""
    return item.carrier is not None and item.carrier == world.hero.id


def _where_name(world: World, item: Item) -> str:
    """C: the OBJ_INVENT / OBJ_MINVENT / OBJ_FLOOR arms of the
    flicker / lantern messages, as the port's where-states read."""
    from .revive import _obj_where, OBJ_FLOOR, OBJ_INVENT, OBJ_MINVENT

    where = _obj_where(world, item)
    if where == OBJ_INVENT:
        return "invent"
    if where == OBJ_MINVENT:
        return "minvent"
    if where == OBJ_FLOOR:
        return "floor"
    return "other"


def _an_name(item: Item) -> str:
    """C: an(xname(obj)) -- the indefinite-article form of the fine
    type's name (e.g. "an oil lamp", "a wax candle").  The port's
    fixtures carry the plain name on ``item.name`` (e.g. "oil lamp").
    """
    name = item.name or "object"
    return f"an {name}" if name[0] in "aeiouAEIOU" else f"a {name}"


def _owner_name(world: World, item: Item) -> str:
    """C: Shk_Your(whose) -- the possessive prefix for a carried
    light: "Your " for the hero's pack (OBJ_INVENT), "Fred's " /
    "The goblin's " for a monster's (OBJ_MINVENT).  The port's
    fixtures have no named monsters, so the monster arm reads
    "The <name>'s "; a missing carrier falls back to the hero.
    """
    if item.carrier is None:
        return ""
    carrier = world.actors.get(item.carrier)
    if carrier is not None and carrier.is_hero:
        return "Your "
    if carrier is not None:
        return f"The {carrier.name}'s "
    return "Your " if _carried_by_hero(world, item) else ""


def _yname2(world: World, item: Item) -> str:
    """C: Yname2 (objnam.c 2407-2413) -- the capitalized
    ``shk_your(obj) + xname(obj)``: "Your oil lamp" in the hero's pack,
    "The goblin's oil lamp" in a monster's.  Built from `_owner_name`
    plus the item's plain name, the module's stand-in for xname (see
    `_an_name`).  Only the carried arms of the burn messages use it;
    the floor arms use `You_see` with `_an_name`."""
    return _owner_name(world, item) + (item.name or "object")


def _candle_lead(menorah: bool, many: bool) -> str:
    """C's lead word for the floor candle messages (timeout.c 1561-1562
    and 1579-1580): a candelabrum's possessive, "some " for a stack, or
    the plain article."""
    if menorah:
        return "a candelabrum's "
    return "some " if many else "a "


def _plural_name(item: Item) -> str:
    """C: xname(obj) for a stack -- the plural of the item's name
    (makeplural, objnam.c).  The module's stand-in for xname, as in
    `_an_name`."""
    from .hacklib_inflection import makeplural

    return makeplural(item.name or "object")


def see_lamp_flicker(world: World, item: Item, tailer: str) -> List[Event]:
    """C: see_lamp_flicker (timeout.c 1344-1356) -- the lamp
    flicker line, by where-state.  `tailer` is C's " considerably"
    or "".  Carried (invent / minvent) and the floor arm are the two
    arms C's switch has: the carried arm reads C's Yname2
    ("Your oil lamp flickers."), the floor arm `an(xname(obj))` with
    the bare "flicker" verb ("You see an oil lamp flicker.").  Free (a
    migrating / contained lamp) answers no line, as C's switch has no
    default arm."""
    where = _where_name(world, item)
    if where in ("invent", "minvent"):
        return [MessageEvent(f"{_yname2(world, item)} flickers{tailer}.")]
    if where == "floor":
        return [MessageEvent(f"You see {_an_name(item)} flicker{tailer}.")]
    return []


def lantern_message(world: World, item: Item) -> List[Event]:
    """C: lantern_message (timeout.c 1359-1376) -- the brass
    lantern dimming line, by where-state.  The invent arm adds
    the Hallucination second line (timeout.c 1366-1367) when
    the hero hallucinates; the minvent arm names the carrier
    (C's Monnam of ocarry, the port's "The <name>'s")."""
    where = _where_name(world, item)
    if where == "invent":
        from .hacklib import is_hallucinating

        events: List[Event] = [MessageEvent("Your lantern is getting dim.")]
        if is_hallucinating(world.hero):
            events.append(MessageEvent("Batteries have not been invented yet."))
        return events
    if where == "floor":
        return [MessageEvent("You see a lantern getting dim.")]
    if where == "minvent":
        carrier = world.actors.get(item.carrier or "")
        if carrier is not None:
            return [MessageEvent(f"The {carrier.name}'s lantern is getting dim.")]
        return []
    return []


def begin_burn(world: World, item: Item, already_lit: bool) -> None:
    """C: begin_burn (timeout.c 1711-1797) -- start a burn.

    The fuel ladder is C's: an oil lamp / lantern with `age` above
    150 / 100 / 50 / 25 times the timer to the next bucket down
    (below the ladder, `age` itself); a candle / candelabrum above
    75 / 15 likewise; a potion of oil burns `age` (diluted: 3/4,
    rounded up); a magic lamp / artifact-light item gets no timer
    and stays lit.  On a successful timer start, `lamplit` is set
    and `age` is debited by `turns` (the fuel remaining *once the
    burn finishes*); a duplicate timer start clears `lamplit`
    (C's start_timer failure arm).  Only a fresh light
    (`already_lit` False) creates a light source, at the object's
    location (`get_obj_location` with CONTAINED_TOO | BURIED_TOO);
    a candle / candelabrum's radius is `candle_light_range`, a
    potion of oil's is 1, everything else 3.  An unlit `age == 0`
    non-magic-lamp returns before any of it (C 1718)."""
    from .light import artifact_light, candle_light_range, new_light_source, LsSource
    from .revive import BURIED_TOO, CONTAINED_TOO, get_obj_location

    if (
        item.age == 0
        and item.otyp != int(ObjType.MAGIC_LAMP)
        and not artifact_light(item)
    ):
        return

    radius = 3
    turns = 0
    do_timer = True

    if item.otyp == int(ObjType.MAGIC_LAMP):
        item.lamplit = True
        do_timer = False
    elif item.otyp == int(ObjType.POT_OIL):
        turns = item.age
        if item.odiluted:
            turns = (3 * turns + 2) // 4
        radius = 1
    elif item.otyp in (int(ObjType.BRASS_LANTERN), int(ObjType.OIL_LAMP)):
        if item.age > 150:
            turns = item.age - 150
        elif item.age > 100:
            turns = item.age - 100
        elif item.age > 50:
            turns = item.age - 50
        elif item.age > 25:
            turns = item.age - 25
        else:
            turns = item.age
    elif item.otyp in (
        int(ObjType.CANDELABRUM_OF_INVOCATION),
        int(ObjType.TALLOW_CANDLE),
        int(ObjType.WAX_CANDLE),
    ):
        if item.age > 75:
            turns = item.age - 75
        elif item.age > 15:
            turns = item.age - 15
        else:
            turns = item.age
        radius = candle_light_range(item)
    elif artifact_light(item):
        item.lamplit = True
        do_timer = False
        radius = 3  # arti_light_radius -- PLAN-ARTIFACTS (phase F stand-in)
    else:
        # C's impossible("begin burn: unexpected ..."): no port
        # equivalent; `turns = obj->age` and fall through.
        turns = item.age

    if do_timer:
        if start_timer(
            world, turns, TimerKind.OBJECT, TimerFunc.BURN_OBJECT, arg=item.id
        ):
            item.lamplit = True
            item.age -= turns
        else:
            item.lamplit = False
    # The do_timer=False arm's update_inventory half is a UI redraw.

    if item.lamplit and not already_lit:
        ok, x, y = get_obj_location(world, item, CONTAINED_TOO | BURIED_TOO)
        if ok:
            new_light_source(world, x, y, radius, LsSource.LS_OBJECT, item.id)
        # else: C's impossible("can't get obj position") -- no-op here.


def end_burn(world: World, item: Item, timer_attached: bool) -> None:
    """C: end_burn (timeout.c 1803-1822) -- stop a burn.

    A magic lamp or an artifact-light item never has a timer
    attached, so C forces the unattached half.  Unattached: the
    source is removed and `lamplit` cleared.  Timer-attached: the
    BURN_OBJECT timer is stopped -- which runs `cleanup_burn`
    (1827-1844) in C, crediting the unused time back into `age`
    and removing the source.  The port's `stop_timer` does not
    run cleanup callbacks, so the cleanup is folded in here
    (the phase-C `_end_burn` precedent, now the real function):
    the timer is stopped first, then the unused turns are
    credited, then the source goes and `lamplit` clears.  A
    not-lit item is C's impossible(): a no-op here."""
    from .light import artifact_light, del_light_source, LsSource

    if not item.lamplit:
        return
    if item.otyp == int(ObjType.MAGIC_LAMP) or artifact_light(item):
        timer_attached = False
    if not timer_attached:
        del_light_source(world, LsSource.LS_OBJECT, item.id)
        item.lamplit = False
        return
    remaining = stop_timer(world, TimerFunc.BURN_OBJECT, arg=item.id)
    if remaining:
        item.age += remaining
    del_light_source(world, LsSource.LS_OBJECT, item.id)
    item.lamplit = False


def burn_away_slime(world: World, actor_id: str) -> List[Event]:
    """C: burn_away_slime (timeout.c 447-453): a burning flame burns
    the slime off the hero.  ``make_slimed(0L, ...)`` prints the line
    only on the nonzero -> 0 flip, C's own gate (the call below adds
    the ``if (Slimed)`` check, so an unslimed actor gets neither a
    state change nor a line)."""
    from .rules import make_slimed

    if world.actors[actor_id].slimed:
        return make_slimed(
            world, actor_id, 0, "The slime that covers you is burned away!"
        )
    return []


def cleanup_burn(world: World, item: Item, expire_time: int) -> None:
    """C: cleanup_burn (timeout.c 1827-1844) -- the stop_timer
    cleanup for a BURN_OBJECT timer: remove the source, credit
    the unused time (`expire_time - world.turn`) back into `age`
    and clear `lamplit`.  `end_burn`'s timer-attached half folds
    this in directly (the port's `stop_timer` runs no cleanup
    callback); this name exists for the pins and for a future
    stop_timer cleanup hook, and is a no-op on a not-lit item
    (C's impossible() arm)."""
    from .light import del_light_source, LsSource

    if not item.lamplit:
        return
    del_light_source(world, LsSource.LS_OBJECT, item.id)
    item.age += expire_time - world.turn
    item.lamplit = False


def _extract_item(world: World, item: Item) -> None:
    """C: obj_extract_self + obfree -- take `item` out of the
    world.  The port's `invent.delobj` does both (its docstring:
    the contained / floor / pack removal plus the timer stop),
    which is exactly the `burn_object` exhaustion arm.  Kept
    as a thin local so the call sites read as C's."""
    from .invent import delobj

    delobj(world, item.id)


def _is_carried(world: World, item: Item) -> bool:
    """C: carried(obj) (obj.h 77: where == OBJ_INVENT)."""
    return _carried_by_hero(world, item)


def burn_object(world: World, item: Item, timeout: int) -> List[Event]:
    """C: burn_object (timeout.c 1382-1680) -- the BURN_OBJECT
    callback: the fuel milestones.

    `timeout` is the timer's deadline (C's `curr->timeout`); when
    it is not the current turn the hero was away and the burn
    is settled in one step: `how_long = world.turn - timeout`
    turns elapsed since the timer fired, so a fuel of `age`
    left burns `how_long` and either exhausts (age 0, end_burn
    unattached, the candle / oil / menorah destruction arms) or
    re-lights with the remainder (`begin_burn(obj, TRUE)`).  On
    the current turn the milestone arms fire in C's order: an
    oil lamp / lantern at 150 / 100 / 50 (flicker), 25 (about
    to go out) and 0 (run out); a candle / candelabrum at 75
    (getting short), 15 (flicker low) and 0 (consumed); a
    potion of oil always runs out (its only call).  Each
    non-zero arm falls through to `begin_burn(obj, TRUE)`.

    Exhaustion of a candle / candelabrum / oil potion removes
    the item (C's obj_extract_self + obfree, the port's
    `invent.delobj`); a candelabrum survives with `spe = 0`
    (no candles left, `owt` recomputed -- C's `weight()`).
    Messages are MessageEvents (C's pline / You_see arms); the
    `canseeit` gate reads `!Blind` + `vision.can_see` (the hero
    being able to see the square), and `bytouch` (carried, not
    a lantern) notifies a blind hero.  The message names read
    C's `Yname2` / `an(xname)` / `Shk_Your` forms: a carried
    lamp is "Your oil lamp" (`_yname2`), a monster's is "The
    goblin's oil lamp", a floor lamp "an oil lamp" (`_an_name`);
    the candle / candelabrum arms keep C's literal word "candle" at
    ages 75 and 15 and add the post-consumption line (1626-1630);
    the Hallucination second line rides `lantern_message`'s invent
    arm.  The newsym / update_inventory tails are UI redraws,
    no-ops here.
    """
    from .hacklib import is_hallucinating
    from .invent import useupall
    from .vision import can_see
    from .revive import _obj_where, OBJ_FLOOR, OBJ_INVENT, OBJ_MINVENT

    menorah = item.otyp == int(ObjType.CANDELABRUM_OF_INVOCATION)
    many = item.spe > 1 if menorah else item.quan > 1

    # --- timeout while away (timeout.c 1393-1424) ---
    if timeout != world.turn:
        how_long = world.turn - timeout
        if how_long >= item.age:
            item.age = 0
            end_burn(world, item, False)
            if menorah:
                item.spe = 0
                from .mkobj import weight

                item.owt = weight(world, item)
            elif _is_candle(item) or item.otyp == int(ObjType.POT_OIL):
                _extract_item(world, item)
        else:
            item.age -= how_long
            begin_burn(world, item, True)
        return []

    # --- the current turn ---
    from .revive import get_obj_location

    where = _obj_where(world, item)
    canseeit = False
    ok, x, y = get_obj_location(world, item, 0)
    if ok:
        canseeit = not world.hero.blind and can_see(world, (x, y))
    bytouch = where == OBJ_INVENT and item.otyp != int(ObjType.BRASS_LANTERN)
    events: List[Event] = []

    if item.otyp == int(ObjType.POT_OIL):
        # This should only be called when we run out.
        if canseeit:
            if where in (OBJ_INVENT, OBJ_MINVENT):
                events.append(
                    MessageEvent(
                        f"{_owner_name(world, item)}potion of oil has burnt away."
                    )
                )
            elif where == OBJ_FLOOR:
                events.append(MessageEvent("You see a burning potion of oil go out."))
        end_burn(world, item, False)
        if _is_carried(world, item):
            useupall(world, world.hero.id, item)
        else:
            _extract_item(world, item)
        return events

    if item.otyp in (int(ObjType.BRASS_LANTERN), int(ObjType.OIL_LAMP)):
        if item.age in (150, 100, 50):
            if canseeit:
                if item.otyp == int(ObjType.BRASS_LANTERN):
                    events += lantern_message(world, item)
                else:
                    events += see_lamp_flicker(
                        world, item, " considerably" if item.age == 50 else ""
                    )
        elif item.age == 25:
            if canseeit:
                if item.otyp == int(ObjType.BRASS_LANTERN):
                    events += lantern_message(world, item)
                elif where in (OBJ_INVENT, OBJ_MINVENT):
                    # C 1497: pline("%s seems about to go out.", Yname2(obj))
                    events.append(
                        MessageEvent(f"{_yname2(world, item)} seems about to go out.")
                    )
                elif where == OBJ_FLOOR:
                    events.append(
                        MessageEvent(f"You see {_an_name(item)} about to go out.")
                    )
        elif item.age == 0:
            if canseeit or bytouch:
                if where in (OBJ_INVENT, OBJ_MINVENT):
                    # C 1516-1519: the lantern arm uses `whose` (Shk_Your),
                    # the oil lamp arm Yname2(obj) -- "Your oil lamp has
                    # gone out."
                    events.append(
                        MessageEvent(
                            f"{_owner_name(world, item)}lantern has run out of power."
                            if item.otyp == int(ObjType.BRASS_LANTERN)
                            else f"{_yname2(world, item)} has gone out."
                        )
                    )
                elif where == OBJ_FLOOR:
                    events.append(
                        MessageEvent(
                            "You see a lantern run out of power."
                            if item.otyp == int(ObjType.BRASS_LANTERN)
                            else f"You see {_an_name(item)} go out."
                        )
                    )
            end_burn(world, item, False)
        if item.age:
            begin_burn(world, item, True)
        return events

    if item.otyp in (
        int(ObjType.CANDELABRUM_OF_INVOCATION),
        int(ObjType.TALLOW_CANDLE),
        int(ObjType.WAX_CANDLE),
    ):
        if item.age == 75:
            if canseeit:
                if where == OBJ_FLOOR:
                    # C 1559-1564: `You_see("%scandle%s getting short.",
                    # menorah ? "a candelabrum's " : many ? "some " : "a ",
                    # many ? "s" : "")` -- the literal word "candle", with
                    # the menorah's possessive as the lead.
                    lead = _candle_lead(menorah, many)
                    events.append(
                        MessageEvent(
                            f"You see {lead}candle{'s' if many else ''} getting short."
                        )
                    )
                else:
                    subject = "candelabrum's " if menorah else ""
                    events.append(
                        MessageEvent(
                            f"{_owner_name(world, item)}{subject}candle"
                            f"{'s are' if many else ' is'} getting short."
                        )
                    )
        elif item.age == 15:
            if canseeit:
                if where == OBJ_FLOOR:
                    # C 1577-1583: `You_see("%scandle%s flame%s flicker
                    # low!", lead, many ? "s'" : "'s", many ? "s" : "")`
                    # -- "a candelabrum's candle's flame flicker low!" /
                    # "some candles' flames flicker low!".
                    lead = _candle_lead(menorah, many)
                    poss = "s'" if many else "'s"
                    events.append(
                        MessageEvent(
                            f"You see {lead}candle{poss} flame"
                            f"{'s' if many else ''} flicker low!"
                        )
                    )
                else:
                    subject = "candelabrum's " if menorah else ""
                    poss = "s'" if many else "'s"
                    verb = "flicker" if many else "flickers"
                    events.append(
                        MessageEvent(
                            f"{_owner_name(world, item)}{subject}candle{poss} "
                            f"flame{'s' if many else ''} {verb} low!"
                        )
                    )
        elif item.age == 0:
            if canseeit or bytouch:
                if menorah:
                    if where == OBJ_FLOOR:
                        events.append(
                            MessageEvent(
                                f"You see a candelabrum's flame{'s' if many else ''} die."
                            )
                        )
                    else:
                        events.append(
                            MessageEvent(
                                f"{_owner_name(world, item)}candelabrum's flame"
                                f"{'s die' if many else ' dies'}."
                            )
                        )
                else:
                    # C 1605-1624: the carried arm is
                    # `pline("%s %s consumed!", Yname2(obj), many ? "are"
                    # : "is")`, the floor arm
                    # `You_see("%s%s consumed!", many ? "some " : "",
                    # many ? xname(obj) : an(xname(obj)))`.
                    if where == OBJ_FLOOR:
                        subject = (
                            f"some {_plural_name(item)}" if many else _an_name(item)
                        )
                        events.append(MessageEvent(f"You see {subject} consumed!"))
                    else:
                        events.append(
                            MessageEvent(
                                f"{_yname2(world, item)} "
                                f"{'are' if many else 'is'} consumed!"
                            )
                        )
                    # C 1626-1630: the post message -- hallucination
                    # first, then a blind hero gets nothing, else the
                    # flames dying.
                    if is_hallucinating(world.hero):
                        events.append(
                            MessageEvent("They shriek!" if many else "It shrieks!")
                        )
                    elif not world.hero.blind:
                        events.append(
                            MessageEvent(
                                "Their flames die." if many else "Its flame dies."
                            )
                        )
            end_burn(world, item, False)
            if menorah:
                item.spe = 0
                from .mkobj import weight

                item.owt = weight(world, item)
            else:
                if _is_carried(world, item):
                    useupall(world, world.hero.id, item)
                else:
                    _extract_item(world, item)
                return events
        if item.age:
            begin_burn(world, item, True)
        return events

    # C's impossible("burn_object: unexpected obj ...") -- no-op here.
    return events


def sleep_dialogue(world: World) -> List[Event]:
    """C: sleep_dialogue (timeout.c 267-274): a restful-sleep yawn at four."""
    from .props import timeout_left

    remaining = timeout_left(world, world.hero, Prop.SLEEPY)
    return [MessageEvent("You yawn.")] if remaining == 4 else []


def region_dialogue(world: World) -> List[Event]:
    """C: region_dialogue (timeout.c 548-569), over the gas-cloud subset.

    C temporarily clears the timed HMagical_breathing bit while asking
    region_danger(), so an intrinsic or worn source of Breathless still
    protects the hero.  The dialogue is drawn from the timeout value before
    the generic property countdown runs.
    """
    from .props import timeout_left
    from .region import region_danger

    remaining = timeout_left(world, world.hero, Prop.MAGICAL_BREATHING)
    if remaining == 0:
        return []
    if not region_danger(world, ignore_breathing_timeout=True):
        return []
    if remaining % 2 == 1 and 0 < remaining // 2 <= 2:
        texts = (
            "You seem to have some trouble breathing.",
            "The air here seems foul.",
        )
        return [MessageEvent(texts[2 - remaining // 2])]
    return []
