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

The save / restore pair (save_timers / restore_timers, timeout.c
2667-2728) closed by deletion in PLAN-SAVE-RESTORE phase D: the pickle
is the serialiser (core/save.py: SaveGame / save_game / restore_game).

SKIP: timeout.c 587-640 -- needs timers -- unported nh_timeout heads and dialogue call sites (A2b)
SKIP: timeout.c 649-651 -- needs timers -- creamed counter expiry (A2b)
SKIP: timeout.c 658-661 -- needs display -- spell-protection haze color rendering (the message text is landed)
SKIP: timeout.c 663-673 -- needs timers -- gallop/flying setup for the deferred property loop (A2b)
SKIP: timeout.c 686-946 -- needs timers -- remaining property expiry arms (A2b; stoned/polymorph/spell protection landed)
SKIP: timeout.c 950-974 -- needs sleep-duration -- fall_asleep and its C wakeup bookkeeping
SKIP: timeout.c 980-1892 -- needs timers -- object timer callbacks (phase C)
SKIP: timeout.c 1846-1892 -- needs air-levels -- do_storms lightning and thunder
"""

from __future__ import annotations

from typing import List, Optional

from .events import Event, MessageEvent, TimerEvent
from .objects import Prop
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
