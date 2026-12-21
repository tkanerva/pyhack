"""Keys and lockpicking (C: src/lock.c; PLAN-KICK.md phase B).

The wave's point is the locked door's QUIET way past (phase A's `#kick`
is the loud one): the skeleton key, the lock pick and the credit card,
applied through C's `a` (doapply -> pick_lock).  The suites below pin
C's arms in C's order, with the draws at C's call sites (the SeqRng
presets are the C die values, spelled out in each docstring):

  - the door branch: the monster-in-the-doorway refusal, the no-door /
    NODOOR / ISOPEN / BROKEN refusals, the credit card's unlock-only
    refusal, and the chance table at its die boundaries (key 70+DEX,
    pick 3*DEX, card 2*DEX -- the demo hero's DEX is 12);
  - the picklock occupation: the "still busy" draw, the 50-tick give-
    up, the moved-away / moved-box aborts, the doormask switch aborts
    WITH their lines, and the success state change (locked -> CLOSED,
    unlocked -> LOCKED -- C locks as well as unlocks, the trapped door
    goes off);
  - the container branch: the box under the hero's feet (C's u_at arm,
    reached through getdir's self), the no-lock-here refusal, the verb
    table's question texts, the broken / card refusals, and the cursed
    halving;
  - the choke point: step() spends the turn, the command turn starts
    the occupation and the next turn ticks it (the eat pattern);
  - the question ladder: `a` is C's getobj("use or apply", apply_ok),
    the direction follows (get_adjacent_loc -> getdir), '.' is C's
    getdir-self, and a non-lock tool is C's apply.c 4209 refusal.
"""

from conftest import (
    SeqRng,
    make_hero,
    make_map,
    make_monster,
    make_world,
)
from core.commands import ApplyCommand, WaitCommand
from core.events import MessageEvent
from core.lock import apply_question, lock_action, pick_lock
from core.occupation import run_occupation
from core.objects import ObjClass, ObjType
from core.role import PM_ROGUE, ROLES
from core.step import step
from core.types import DoorMask, Item, ObjectType, TerrainType, Tile
from ui import prompts


def _world(tiles=None, monsters=(), items=(), hero_pos=(6, 4)):
    """A 12x8 all-floor level with the hero at (6,4) and the given
    (pos -> Tile) overrides, monsters and items (a carried item's
    carrier goes through make_world, as every other suite's does)."""
    m = make_map(width=12, height=8)
    for (x, y), tile in (tiles or {}).items():
        m.tiles[y][x] = tile
    return make_world(
        map=m,
        hero=make_hero(pos=hero_pos),
        monsters=monsters,
        items=items,
    )


def _door(mask, pos=(7, 4)):
    """The (pos -> Tile) override for a door at `pos`."""
    return {pos: Tile(typ=TerrainType.DOOR, door_mask=mask)}


def _tool(id, otyp, name, invlet):
    """A carried lock tool (C: doapply's getobj answers carried only)."""
    return Item(
        id=id,
        otype=ObjectType.TOOL,
        name=name,
        otyp=otyp.value,
        oclass=ObjClass.TOOL.value,
        invlet=invlet,
        carrier="player",
    )


def _key(invlet="k"):
    return _tool("key_0", ObjType.SKELETON_KEY, "skeleton key", invlet)


def _pick(invlet="p"):
    return _tool("pick_0", ObjType.LOCK_PICK, "lock pick", invlet)


def _card(invlet="c"):
    return _tool("card_0", ObjType.CREDIT_CARD, "credit card", invlet)


def _box(
    id="chest_0",
    name="chest",
    otyp=ObjType.CHEST,
    olocked=True,
    broken=False,
    cursed=False,
    pos=(6, 4),
):
    """A floor box under the hero's feet (C: svl.level.objects at
    u.ux / u.uy)."""
    return Item(
        id=id,
        otype=ObjectType.TOOL,
        name=name,
        otyp=otyp.value,
        oclass=ObjClass.TOOL.value,
        pos=pos,
        olocked=olocked,
        broken=broken,
        cursed=cursed,
    )


def _messages(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _mask(w, pos=(7, 4)):
    return w.map.tile_at(pos).door_mask


# ------------------------------------------------------------
# the door branch: the refusals (C: pick_lock, lock.c 428-545)
# ------------------------------------------------------------


def test_a_monster_in_the_doorway_is_refused():
    """C: `pline("I don't think %s would appreciate that.",
    mon_nam(mtmp))` -- the shopkeeper / oracle verbalize arm and the
    door-mimic arm are named skips (the module docstring)."""
    goblin = make_monster("goblin", pos=(7, 4))
    w = _world(_door(DoorMask.LOCKED), monsters=[goblin], items=[_key()])
    events = pick_lock(w, "player", "key_0", 1, 0, SeqRng())
    assert _messages(events) == ["I don't think the Goblin would appreciate that."]
    assert w.occupation is None
    assert _mask(w) == DoorMask.LOCKED


def test_a_square_without_a_door():
    """C: `!IS_DOOR(door->typ)` -> You("%s no door there.", ... "see")
    -- the feel_location / drawbridge / blind arms are named skips."""
    w = _world(items=[_key()])
    events = pick_lock(w, "player", "key_0", 1, 0, SeqRng())
    assert _messages(events) == ["You see no door there."]


def test_the_door_refusals_in_c_order():
    """C's three doormask refusals (lock.c 456-465), word for word."""
    w = _world(_door(DoorMask(0)), items=[_key()])
    assert _messages(pick_lock(w, "player", "key_0", 1, 0, SeqRng())) == [
        "This doorway has no door."
    ]
    w = _world(_door(DoorMask.ISOPEN), items=[_key()])
    assert _messages(pick_lock(w, "player", "key_0", 1, 0, SeqRng())) == [
        "You cannot lock an open door."
    ]
    w = _world(_door(DoorMask.BROKEN), items=[_key()])
    assert _messages(pick_lock(w, "player", "key_0", 1, 0, SeqRng())) == [
        "This door is broken."
    ]


def test_an_out_of_bounds_target_is_invalid_location():
    """C: get_adjacent_loc's isok failure ("Invalid location!",
    cmd.c 3952-3958)."""
    w = _world(hero_pos=(0, 4), items=[_key()])
    events = pick_lock(w, "player", "key_0", -1, 0, SeqRng())
    assert _messages(events) == ["Invalid location!"]


def test_a_credit_card_is_unlock_only():
    """C: `You_cant("lock a door with a credit card.")` (lock.c
    512-515) -- before the ynq, so no occupation starts."""
    w = _world(_door(DoorMask.CLOSED), items=[_card()])
    events = pick_lock(w, "player", "card_0", 1, 0, SeqRng())
    assert _messages(events) == ["You can't lock a door with a credit card."]
    assert w.occupation is None
    assert apply_question(w, "card_0", 1, 0) is None


def test_a_wrong_tool_is_the_core_guard():
    """C: `impossible("picking lock with object %d?")` -- a wizard-mode
    panic, not a player line; the ladder refuses the wrong tool first
    with C's apply.c 4209 line (the ladder test below), and the core's
    own guard is silent."""
    dagger = Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=ObjType.DAGGER.value,
        oclass=ObjClass.WEAPON.value,
        invlet="d",
        carrier="player",
    )
    w = _world(_door(DoorMask.LOCKED), items=[dagger])
    assert pick_lock(w, "player", "dagger_0", 1, 0, SeqRng()) == []
    assert w.occupation is None


def test_an_uncarried_tool_is_refused():
    """C: getobj only ever answers with a carried object -- a floor
    item never reaches pick_lock."""
    loose = Item(
        id="key_1",
        otype=ObjectType.TOOL,
        name="skeleton key",
        otyp=ObjType.SKELETON_KEY.value,
        oclass=ObjClass.TOOL.value,
        pos=(6, 4),
    )
    w = _world(items=[loose])
    assert pick_lock(w, "player", "key_1", 1, 0, SeqRng()) == []


def test_the_no_answer_is_c_no():
    """C's 'n' at the ynq: DID_NOTHING -- no message, no occupation
    (the house rule spends the turn on it)."""
    w = _world(_door(DoorMask.LOCKED), items=[_key()])
    events = pick_lock(w, "player", "key_0", 1, 0, SeqRng(), confirm=False)
    assert events == []
    assert w.occupation is None
    assert _mask(w) == DoorMask.LOCKED


# ------------------------------------------------------------
# the door branch: the attempt (C: picklock(), lock.c 68-160)
# ------------------------------------------------------------


def test_a_key_unlocks_a_locked_door():
    """C: the key's chance is 70 + ACURR(A_DEX) = 82 for the demo hero,
    and `rn2(100) >= chance` is the "still busy" draw -- 0 < 82, so the
    first tick succeeds: "You succeed in unlocking the door." and
    D_LOCKED -> D_CLOSED.  The command turn draws NOTHING (an empty
    SeqRng is the tripwire); the occupation text is C's lock_action()."""
    w = _world(_door(DoorMask.LOCKED), items=[_key()])
    events = pick_lock(w, "player", "key_0", 1, 0, SeqRng())
    assert events == []
    assert w.occupation is not None
    assert w.occupation.text == "unlocking the door"
    events = run_occupation(w, SeqRng(0, 0))
    assert _messages(events) == ["You succeed in unlocking the door."]
    assert _mask(w) == DoorMask.CLOSED
    assert w.occupation is None


def test_the_key_chance_boundary():
    """The die boundary of C's table: chance 82, so a roll of 81
    succeeds and 82 is still busy (any positive roll below 82 would do,
    but the boundary pins the arithmetic -- the throw wave's lesson)."""
    w = _world(_door(DoorMask.LOCKED), items=[_key()])
    pick_lock(w, "player", "key_0", 1, 0, SeqRng())
    assert run_occupation(w, SeqRng(81, 0)) != []
    assert _mask(w) == DoorMask.CLOSED
    w = _world(_door(DoorMask.LOCKED), items=[_key()])
    pick_lock(w, "player", "key_0", 1, 0, SeqRng())
    events = run_occupation(w, SeqRng(82))
    assert events == []  # still busy
    assert w.occupation is not None
    assert _mask(w) == DoorMask.LOCKED


def test_a_lock_pick_is_picking_the_lock():
    """C: lock_action() says "picking the lock" for a pick (or a card)
    on a locked door, and the pick's chance is 3*DEX = 36 -- the
    boundary pair 35 / 36."""
    w = _world(_door(DoorMask.LOCKED), items=[_pick()])
    pick_lock(w, "player", "pick_0", 1, 0, SeqRng())
    assert w.occupation.text == "picking the lock"
    events = run_occupation(w, SeqRng(35, 0))
    assert _messages(events) == ["You succeed in picking the lock."]
    assert _mask(w) == DoorMask.CLOSED
    w = _world(_door(DoorMask.LOCKED), items=[_pick()])
    pick_lock(w, "player", "pick_0", 1, 0, SeqRng())
    assert run_occupation(w, SeqRng(36)) == []  # still busy


def test_a_card_on_a_locked_door_is_picking_the_lock():
    """C: the card's door chance is 2*DEX = 24 (lock.c 521-522), and
    the action is "picking the lock" like the pick's (lock.c 58-60)."""
    w = _world(_door(DoorMask.LOCKED), items=[_card()])
    pick_lock(w, "player", "card_0", 1, 0, SeqRng())
    assert w.occupation.text == "picking the lock"
    events = run_occupation(w, SeqRng(23, 0))
    assert _messages(events) == ["You succeed in picking the lock."]
    assert _mask(w) == DoorMask.CLOSED


def test_a_rogue_gets_the_role_bonus_on_the_chance():
    """C 632-644: the Role_if(PM_ROGUE) term adds 30 to a lock pick's
    door chance (3*DEX + 30 = 66 for the demo hero's DEX 12) -- the
    boundary pair 65 / 66."""
    rogue = next(i for i, r in enumerate(ROLES) if r.mnum == PM_ROGUE)
    w = _world(_door(DoorMask.LOCKED), items=[_pick()])
    w.hero_role = rogue
    pick_lock(w, "player", "pick_0", 1, 0, SeqRng())
    events = run_occupation(w, SeqRng(65, 0))
    assert _messages(events) == ["You succeed in picking the lock."]
    assert _mask(w) == DoorMask.CLOSED
    w = _world(_door(DoorMask.LOCKED), items=[_pick()])
    w.hero_role = rogue
    pick_lock(w, "player", "pick_0", 1, 0, SeqRng())
    assert run_occupation(w, SeqRng(66)) == []  # still busy
    assert _mask(w) == DoorMask.LOCKED


def test_a_key_locks_an_unlocked_door_too():
    """C locks as well as unlocks: `else gx.xlock.door->doormask =
    D_LOCKED;` (lock.c 152-154) -- "You succeed in locking the door."
    (lock_action's actions[0]+2 trick)."""
    w = _world(_door(DoorMask.CLOSED), items=[_key()])
    pick_lock(w, "player", "key_0", 1, 0, SeqRng())
    assert w.occupation.text == "locking the door"
    events = run_occupation(w, SeqRng(0, 0))
    assert _messages(events) == ["You succeed in locking the door."]
    assert _mask(w) == DoorMask.LOCKED


def test_a_trapped_door_goes_off():
    """C: the success on a D_TRAPPED door is `b_trapped("door",
    FINGER)` + D_NODOOR + unblock_point (lock.c 148-153) -- the
    doors.py PORT MODEL's third caller, the port's shorter trap line."""
    w = _world(_door(DoorMask.LOCKED | DoorMask.TRAPPED), items=[_key()])
    pick_lock(w, "player", "key_0", 1, 0, SeqRng())
    events = run_occupation(w, SeqRng(0, 0))
    assert _messages(events) == [
        "You succeed in unlocking the door.",
        "A trap on the door goes off!",
    ]
    assert _mask(w) == DoorMask(0)  # D_NODOOR: sprung


def test_the_attempt_gives_up_after_fifty_ticks():
    """C: `if (gx.xlock.usedtime++ >= 50 || nohands(...))` -- the
    give-up on the 51st tick, "You give up your attempt at <action>."
    (lock.c 104-108).  The pick's chance is 36, so 50 draws of 99 keep
    it busy and tick 51 gives up WITHOUT drawing (the draw is past the
    give-up)."""
    w = _world(_door(DoorMask.LOCKED), items=[_pick()])
    pick_lock(w, "player", "pick_0", 1, 0, SeqRng())
    rng = SeqRng(*([99] * 50))
    for _ in range(50):
        assert run_occupation(w, rng) == []  # still busy
    events = run_occupation(w, SeqRng(0))
    assert _messages(events) == ["You give up your attempt at picking the lock."]
    assert w.occupation is None
    assert _mask(w) == DoorMask.LOCKED


def test_moving_away_ends_the_attempt_silently():
    """C: `gx.xlock.door != &levl[u.ux + u.dx][u.uy + u.dy]` -- the
    hero moved, the door is not ahead anymore, and C returns with
    usedtime = 0 and NO message (lock.c 84-87)."""
    w = _world(_door(DoorMask.LOCKED), items=[_key()])
    pick_lock(w, "player", "key_0", 1, 0, SeqRng())
    w.hero.pos = (6, 5)
    events = run_occupation(w, SeqRng())
    assert events == []
    assert w.occupation is None
    assert _mask(w) == DoorMask.LOCKED


def test_the_doormask_switch_runs_every_tick():
    """C's per-tick doormask switch (lock.c 88-99): the door changed
    under the attempt, so the refusal lines fire AGAIN from inside the
    occupation and it ends."""
    w = _world(_door(DoorMask.LOCKED), items=[_key()])
    pick_lock(w, "player", "key_0", 1, 0, SeqRng())
    w.map.tiles[4][7].door_mask = DoorMask.BROKEN
    events = run_occupation(w, SeqRng())
    assert _messages(events) == ["This door is broken."]
    assert w.occupation is None


# ------------------------------------------------------------
# the container branch (C: pick_lock's u_at arm, lock.c 428-478)
# ------------------------------------------------------------


def test_a_key_unlocks_a_locked_chest():
    """C: the box's chance is 75 + DEX = 87, the action is "unlocking
    the chest" (lock_action's actions[1]), and the success toggles
    `olocked` (lock.c 156-161).  (0, 0) is C's u_at -- getdir's self."""
    w = _world(items=[_key(), _box()])
    events = pick_lock(w, "player", "key_0", 0, 0, SeqRng())
    assert events == []
    assert w.occupation.text == "unlocking the chest"
    events = run_occupation(w, SeqRng(0, 0))
    assert _messages(events) == ["You succeed in unlocking the chest."]
    assert w.items["chest_0"].olocked is False


def test_a_key_locks_an_unlocked_chest():
    """C: `!olocked` -> lock_action's actions[1]+2, "locking the
    chest", and the toggle locks it."""
    w = _world(items=[_key(), _box(olocked=False)])
    pick_lock(w, "player", "key_0", 0, 0, SeqRng())
    assert w.occupation.text == "locking the chest"
    events = run_occupation(w, SeqRng(0, 0))
    assert _messages(events) == ["You succeed in locking the chest."]
    assert w.items["chest_0"].olocked is True


def test_the_chest_chance_boundary_and_the_cursed_halving():
    """C's box table: key 75+DEX = 87 (boundary 86 / 87), and
    `if (otmp->cursed) ch /= 2` (lock.c 308-309) -- 43, boundary
    42 / 43."""
    w = _world(items=[_key(), _box()])
    pick_lock(w, "player", "key_0", 0, 0, SeqRng())
    assert run_occupation(w, SeqRng(86, 0)) != []
    w = _world(items=[_key(), _box()])
    pick_lock(w, "player", "key_0", 0, 0, SeqRng())
    assert run_occupation(w, SeqRng(87)) == []  # still busy
    w = _world(items=[_key(), _box(cursed=True)])
    pick_lock(w, "player", "key_0", 0, 0, SeqRng())
    assert run_occupation(w, SeqRng(42, 0)) != []
    w = _world(items=[_key(), _box(cursed=True)])
    pick_lock(w, "player", "key_0", 0, 0, SeqRng())
    assert run_occupation(w, SeqRng(43)) == []  # still busy


def test_a_pick_picks_a_chest_lock():
    """C: the pick's box chance is 4*DEX = 48 and the action is
    "picking the lock" (lock.c 55-57 / 298-300)."""
    w = _world(items=[_pick(), _box()])
    pick_lock(w, "player", "pick_0", 0, 0, SeqRng())
    assert w.occupation.text == "picking the lock"
    events = run_occupation(w, SeqRng(47, 0))
    assert _messages(events) == ["You succeed in picking the lock."]
    assert w.items["chest_0"].olocked is False


def test_a_moved_box_ends_the_attempt_silently():
    """C: `box->where != OBJ_FLOOR || ox != u.ux || oy != u.uy` (lock.c
    76-80) -- the box moved, the attempt ends with no message."""
    box = _box()
    w = _world(items=[_key(), box])
    pick_lock(w, "player", "key_0", 0, 0, SeqRng())
    box.pos = (8, 4)
    events = run_occupation(w, SeqRng())
    assert events == []
    assert w.occupation is None
    assert box.olocked is True


def test_there_is_no_lock_here():
    """C: `There("doesn't seem to be any sort of lock here.")` (lock.c
    444-446) -- no box under the hero's feet."""
    w = _world(items=[_key()])
    events = pick_lock(w, "player", "key_0", 0, 0, SeqRng())
    assert _messages(events) == ["There doesn't seem to be any sort of lock here."]
    assert w.occupation is None


def test_a_broken_chest_cannot_be_fixed():
    """C: `You_cant("fix its broken lock with %s.", ansimpleoname(pick))`
    (lock.c 466-469) -- after the ynq's 'y', so the console asks and
    the core refuses."""
    w = _world(items=[_key(), _box(broken=True)])
    assert apply_question(w, "key_0", 0, 0) == "There is a chest here; fix its lock?"
    events = pick_lock(w, "player", "key_0", 0, 0, SeqRng())
    assert _messages(events) == ["You can't fix its broken lock with a skeleton key."]
    assert w.occupation is None


def test_a_credit_card_is_unlock_only_on_boxes_too():
    """C: `You_cant("do that with %s.", an(simple_typename(picktyp)))`
    (lock.c 470-473) -- the card on an unlocked box."""
    w = _world(items=[_card(), _box(olocked=False)])
    assert apply_question(w, "card_0", 0, 0) == "There is a chest here; lock it?"
    events = pick_lock(w, "player", "card_0", 0, 0, SeqRng())
    assert _messages(events) == ["You can't do that with a credit card."]
    assert w.occupation is None


# ------------------------------------------------------------
# the question texts (C's qbuf, lock.c 466-474 / 540-545)
# ------------------------------------------------------------


def test_apply_question_texts():
    """apply_question IS C's qbuf: the door's "Unlock it?" / "Lock
    it?", the box's "There is <an> here; <verb> <it|its lock>?" with
    C's verb table (fix / lock it / unlock it / pick its lock), and
    None where C would not ask (the core's refusal lines answer)."""
    w = _world(_door(DoorMask.LOCKED), items=[_key()])
    assert apply_question(w, "key_0", 1, 0) == "Unlock it?"
    w = _world(_door(DoorMask.CLOSED), items=[_key()])
    assert apply_question(w, "key_0", 1, 0) == "Lock it?"
    w = _world(items=[_key(), _box(olocked=False)])
    assert apply_question(w, "key_0", 0, 0) == "There is a chest here; lock it?"
    w = _world(items=[_pick(), _box()])
    assert apply_question(w, "pick_0", 0, 0) == "There is a chest here; pick its lock?"
    w = _world(
        items=[
            _key(),
            _box(otyp=ObjType.LARGE_BOX, name="large box", olocked=False),
        ]
    )
    assert apply_question(w, "key_0", 0, 0) == "There is a large box here; lock it?"
    # None: no door, a monster in the doorway, the card's unlock-only
    goblin = make_monster("goblin", pos=(7, 4))
    w = _world(_door(DoorMask.LOCKED), monsters=[goblin], items=[_key()])
    assert apply_question(w, "key_0", 1, 0) is None
    w = _world(items=[_key()])
    assert apply_question(w, "key_0", 1, 0) is None


def test_lock_action_is_c_table():
    """lock_action() is C's actions[] with the "+2" trick: "unlocking"
    + 2 == "locking"."""
    key = ObjType.SKELETON_KEY.value
    pick = ObjType.LOCK_PICK.value
    chest = _box(olocked=True)
    open_chest = _box(olocked=False)
    assert lock_action(True, None, key) == "unlocking the door"
    assert lock_action(False, None, key) == "locking the door"
    assert lock_action(True, None, pick) == "picking the lock"
    assert lock_action(None, chest, key) == "unlocking the chest"
    assert lock_action(None, open_chest, key) == "locking the chest"
    assert lock_action(None, chest, pick) == "picking the lock"


# ------------------------------------------------------------
# the choke point (step) and the question ladder
# ------------------------------------------------------------


def test_apply_starts_the_occupation_and_the_next_turn_unlocks():
    """step() spends the turn (C's ECMD_TIME of doapply); the command
    turn starts the occupation (the eat pattern) and the NEXT turn
    ticks it -- the door unlocks on the tick, not the command."""
    w = _world(_door(DoorMask.LOCKED), items=[_key()])
    turn0 = w.turn
    step(w, ApplyCommand("key_0", 1, 0), SeqRng())
    assert w.turn == turn0 + 1
    assert w.occupation is not None
    # the command turn itself says nothing (C: set_occupation is quiet);
    # the success line belongs to the tick
    events = step(w, WaitCommand(), SeqRng(0, 0))
    assert any(
        isinstance(e, MessageEvent) and e.text == "You succeed in unlocking the door."
        for e in events
    )
    assert _mask(w) == DoorMask.CLOSED


def test_the_apply_question_ladder():
    """ui.prompts: `a` is C's getobj("use or apply", apply_ok); the
    tool answer opens the direction (get_adjacent_loc -> getdir), '.'
    is C's getdir-self (the container branch), a non-lock tool is C's
    apply.c 4209 refusal, ESC is Never_mind."""
    w = _world(items=[_key()])
    q = prompts.ask("a")
    assert q is not None
    assert q.want == prompts.ITEM
    assert q.word == "use or apply"
    out = prompts.answer(w, q, "k")
    assert isinstance(out, prompts.Question)
    assert out.want == prompts.DIRECTION
    assert prompts.answer(w, out, "l") == ApplyCommand("key_0", 1, 0)
    assert prompts.answer(w, out, "n") == ApplyCommand("key_0", 1, 1)  # vi n = SE
    assert prompts.answer(w, out, ".") == ApplyCommand("key_0", 0, 0)
    refusal = prompts.answer(w, out, "x")
    assert isinstance(refusal, prompts.Refusal)
    assert refusal.text == prompts.STRANGE_DIRECTION
    assert prompts.answer(w, q, "Escape") is None
    # the prompt text is C's, and the direction prompt offers '.'
    text = prompts.prompt_for(w, q).text
    assert text == "What do you want to use or apply? [k or ?*]"
    dir_text = prompts.prompt_for(w, out).text
    assert ". here" in dir_text


def test_a_non_lock_tool_is_c_apply_refusal():
    """C's apply_ok EXCLUDE_SELECTABLE answer (apply.c 4209-4210):
    "Sorry, I don't know how to use that." -- the question closes (no
    retry), exactly like C's getobj."""
    dagger = Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=ObjType.DAGGER.value,
        oclass=ObjClass.WEAPON.value,
        invlet="d",
        carrier="player",
    )
    w = _world(items=[dagger])
    q = prompts.ask("a")
    refusal = prompts.answer(w, q, "d")
    assert isinstance(refusal, prompts.Refusal)
    assert refusal.text == "Sorry, I don't know how to use that."
    assert refusal.again is False
    # and the prompt suggests only the lock tools: with a dagger in the
    # pack and a key carried, the key is the suggestion
    w2 = _world(items=[dagger, _key()])
    text = prompts.prompt_for(w2, prompts.ask("a")).text
    assert text == "What do you want to use or apply? [k or ?*]"
