"""The kick command (C: src/dokick.c; PLAN-KICK.md phase A).

The wave's point is the locked door: `mklev.dosdoor` makes 1 secret
door in 5 D_LOCKED and every shop's door locked, `cvt_sdoor_to_door`
keeps the lock, and `core.doors.open_door` refuses it -- so `#kick`
is the way past.  The suites below pin C's arms in C's order, with
the draws at C's call sites (the SeqRng presets are the C die values,
spelled out in each docstring):

  - the door half: the rnl(35) < (STR+DEX+CON)/3 roll (the demo hero
    is 12/12/12, so avrg_attrib is 12), the D_BROKEN crash-open, the
    trapped door (D_NODOOR + the trap line), and the "Thwack!!" /
    "Whammm!!" miss;
  - kick_nondoor's SDOOR arm (the uncover, with C's locked / trapped
    wording) and SCORR arm -- the same roll family as the search's;
  - kick_dumb / kick_ouch, including the draw positions of the named
    skips (the wounded-legs roll is drawn even though the wound is
    not ported);
  - the monster half: "You kick the X.", the unconditional block draw
    (C's leftmost `&&` term), the block line, and kickdmg's
    rnd((STR+DEX+CON)/15) as a DamageEvent intent;
  - the object half: the pit refusal (with find_trap), the boulder
    ouch, "Thump!", the one-off split, the KICKED_WEAPON flight, the
    thitmonst hand-off and the throw landing chain;
  - the choke point: step() runs the events through
    rules.process_events (the dothrow pattern) and spends the turn.
"""

from conftest import (
    SeqRng,
    assert_item_locations,
    make_hero,
    make_map,
    make_monster,
    make_trap,
    make_world,
)
from core.commands import KickCommand
from core.events import DamageEvent, GameOverEvent, MessageEvent, TrapSeenEvent
from core.kick import dokick
from core.monst import MONS, PM_HUMAN
from core.objects import ObjClass, ObjType
from core.step import step
from core.types import (
    STAIR_DOWN,
    STAIR_UP,
    DoorMask,
    Item,
    ObjectType,
    TerrainType,
    Tile,
    TrapType,
)
from ui import prompts


def _world(tiles=None, monsters=(), traps=(), items=(), hero_pos=(6, 4)):
    """A 12x8 all-floor level with the hero at (6,4) and the given
    (pos -> Tile) overrides, monsters, traps and floor items."""
    m = make_map(width=12, height=8)
    for (x, y), tile in (tiles or {}).items():
        m.tiles[y][x] = tile
    return make_world(
        map=m,
        hero=make_hero(pos=hero_pos),
        monsters=monsters,
        traps=traps,
        items=items,
    )


def _door(mask, pos=(7, 4)):
    """The (pos -> Tile) override for a door at `pos`."""
    return {pos: Tile(typ=TerrainType.DOOR, door_mask=mask)}


def _item(
    id="dagger_0", name="dagger", otyp=ObjType.DAGGER, quan=1, owt=10, pos=(7, 4)
):
    """A hand-built floor item.  The owt is explicit: the range
    formula reads it, and a hand-built Item would otherwise carry the
    stamp-free 0 (an infinite range)."""
    return Item(
        id=id,
        otype=ObjectType.WEAPON,
        name=name,
        otyp=otyp.value,
        oclass=ObjClass.WEAPON.value,
        quan=quan,
        owt=owt,
        pos=pos,
    )


def _messages(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _damages(events):
    return [e for e in events if isinstance(e, DamageEvent)]


# ------------------------------------------------------------
# the door half (C: kick_door, dokick.c 286-355)
# ------------------------------------------------------------


def test_kicking_a_locked_door_crashes_it_open():
    """C: kick_door's `rnl(35) < avrg_attrib` -- the demo hero is
    12/12/12, so avrg is 12 and a roll of 0 succeeds.  The door comes
    out D_BROKEN ("crashes open") and is walkable -- the dead-end is
    gone.  One draw, at C's call site."""
    w = _world(_door(DoorMask.LOCKED))
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == ["As you kick the door, it crashes open!"]
    tile = w.map.tile_at((7, 4))
    assert tile.door_mask == DoorMask.BROKEN
    assert w.map.is_walkable((7, 4))


def test_kicking_a_locked_door_can_miss():
    """C's miss: `pline("%s!!", (Deaf || !rn2(3)) ? "Thwack" : "Whammm")`
    -- no Deaf in the port, so the rn2(3) decides: 0 is "Thwack!!"
    (1-in-3), anything else "Whammm!!".  The door stays locked.
    Draws: the rnl(35) (34 fails) then the rn2(3)."""
    w = _world(_door(DoorMask.LOCKED))
    events = dokick(w, "player", 1, 0, SeqRng(34, 0))
    assert _messages(events) == ["Thwack!!"]
    assert w.map.tile_at((7, 4)).door_mask == DoorMask.LOCKED
    w = _world(_door(DoorMask.LOCKED))
    events = dokick(w, "player", 1, 0, SeqRng(34, 2))
    assert _messages(events) == ["Whammm!!"]
    assert w.map.tile_at((7, 4)).door_mask == DoorMask.LOCKED


def test_kicking_a_closed_door_uses_the_same_roll():
    """A closed (unlocked) door takes the same kick: the roll, the
    D_BROKEN crash-open.  C's gate only filters the ISOPEN / BROKEN /
    NODOOR masks -- CLOSED and LOCKED both come to kick_door."""
    w = _world(_door(DoorMask.CLOSED))
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == ["As you kick the door, it crashes open!"]
    assert w.map.tile_at((7, 4)).door_mask == DoorMask.BROKEN


def test_kicking_an_open_door_is_a_dumb_kick():
    """C: doormask == D_ISOPEN -> kick_dumb (which uses a turn).
    kick_dumb's roll: `martial() || ACURR(A_DEX) >= 16 || rn2(3)` --
    the hero's DEX is 12, so the draw decides: nonzero is "You kick at
    empty space." (2-in-3), 0 is the strained muscle."""
    w = _world(_door(DoorMask.ISOPEN))
    events = dokick(w, "player", 1, 0, SeqRng(1))
    assert _messages(events) == ["You kick at empty space."]
    w = _world(_door(DoorMask.ISOPEN))
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == ["Dumb move!  You strain a muscle."]
    # the door is untouched either way
    assert w.map.tile_at((7, 4)).door_mask == DoorMask.ISOPEN


def test_kicking_a_trapped_door_destroys_it_and_springs_it():
    """C: the trapped branch -- the verbose-gated "You kick the door."
    (the port is never quiet), D_NODOOR, then b_trapped("door", FOOT):
    the port's shorter door-trap line (the same PORT MODEL
    core.doors.open_door uses).  One draw (the rnl(35)); the STR > 18
    shatter arm is dead for the 12-STR demo hero."""
    w = _world(_door(DoorMask.CLOSED | DoorMask.TRAPPED))
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == [
        "You kick the door.",
        "A trap on the door goes off!",
    ]
    assert w.map.tile_at((7, 4)).door_mask == DoorMask(0)


# ------------------------------------------------------------
# kick_nondoor: the secret terrain (C: dokick.c 358-476)
# ------------------------------------------------------------


def test_kicking_a_locked_secret_door_uncovers_it():
    """C: the SDOOR arm, `rn2(30) < avrg_attrib`, and the wording keys
    off (doormask & (D_LOCKED | D_TRAPPED)) == D_LOCKED -- a locked
    secret door is UNCOVERED, not opened, and cvt_sdoor_to_door keeps
    the lock.  The dead-end story in one test: uncover it, then kick
    the DOOR square again to crash it open."""
    w = _world({(7, 4): Tile(typ=TerrainType.SDOOR, door_mask=DoorMask.LOCKED)})
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == ["Crash!  Your kick uncovers a secret door!"]
    tile = w.map.tile_at((7, 4))
    assert tile.typ == TerrainType.DOOR
    assert tile.door_mask == DoorMask.LOCKED  # the lock survived
    # ... and the second kick is kick_door's: it crashes open
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == ["As you kick the door, it crashes open!"]
    assert w.map.tile_at((7, 4)).door_mask == DoorMask.BROKEN


def test_kicking_an_unlocked_secret_door_kicks_it_open():
    """C: the uncovered door that is NOT locked opens: cvt adds
    D_CLOSED, the arm's `doormask != D_NODOOR && !(doormask &
    D_LOCKED)` sets D_ISOPEN, and the square is walkable."""
    w = _world({(7, 4): Tile(typ=TerrainType.SDOOR, door_mask=DoorMask.CLOSED)})
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == ["Crash!  You kick open a secret door!"]
    tile = w.map.tile_at((7, 4))
    assert tile.typ == TerrainType.DOOR
    assert tile.door_mask == DoorMask.ISOPEN
    assert w.map.is_walkable((7, 4))


def test_kicking_a_trapped_secret_door_springs_it():
    """C: TRAPPED-only is not "locked_only" (the mask test wants
    == D_LOCKED), so the line is "kick open"; then the trapped arm
    destroys the door (D_NODOOR) and springs it."""
    w = _world({(7, 4): Tile(typ=TerrainType.SDOOR, door_mask=DoorMask.TRAPPED)})
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == [
        "Crash!  You kick open a secret door!",
        "A trap on the door goes off!",
    ]
    assert w.map.tile_at((7, 4)).door_mask == DoorMask(0)


def test_kicking_a_secret_door_can_miss_into_ouch():
    """The miss is C's kick_ouch: "Ouch!  That hurts!" and
    rnd(ACURR(A_CON) > 15 ? 3 : 5) -- the hero's CON is 12, so rnd(5).
    The wounded-legs roll (named skip) is drawn FIRST, in C's
    position: the presets are [rn2(30) fail, rn2(3), rnd(5)].  The
    SDOOR stays secret."""
    w = _world({(7, 4): Tile(typ=TerrainType.SDOOR)})
    events = dokick(w, "player", 1, 0, SeqRng(29, 0, 5))
    assert _messages(events) == ["Ouch!  That hurts!"]
    damages = _damages(events)
    assert len(damages) == 1
    assert damages[0].target == "player" and damages[0].amount == 5
    assert w.map.tile_at((7, 4)).typ == TerrainType.SDOOR


def test_kicking_a_secret_passage_opens_it():
    """C: the SCORR arm, the same rn2(30) roll: "Crash!  You kick open
    a secret passage!", the square becomes CORR and is walkable."""
    w = _world({(7, 4): Tile(typ=TerrainType.SCORR)})
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == ["Crash!  You kick open a secret passage!"]
    assert w.map.tile_at((7, 4)).typ == TerrainType.CORR
    assert w.map.is_walkable((7, 4))


def test_kicking_a_wall_hurts():
    """C: the stone-wall arm is kick_ouch (the line + the rnd(5)
    self-damage as a DamageEvent intent)."""
    w = _world({(7, 4): Tile(typ=TerrainType.STONE)})
    events = dokick(w, "player", 1, 0, SeqRng(0, 3))
    assert _messages(events) == ["Ouch!  That hurts!"]
    assert _damages(events)[0].amount == 3


def test_kicking_empty_space():
    """C: the kick_dumb fallback -- no damage, two outcomes on the
    rn2(3) (DEX 12 < 16, no martial): nonzero "You kick at empty
    space.", 0 the strained muscle."""
    w = _world()
    assert _messages(dokick(w, "player", 1, 0, SeqRng(1))) == [
        "You kick at empty space."
    ]
    w = _world()
    assert _messages(dokick(w, "player", 1, 0, SeqRng(0))) == [
        "Dumb move!  You strain a muscle."
    ]


def test_kicking_a_down_stairway_is_a_dumb_kick():
    """C: `!IS_STWALL && ladder == LA_DOWN` -> kick_dumb; an UP
    staircase is kick_ouch (the hero can kick nowhere else on a
    stairway)."""
    w = _world({(7, 4): Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_DOWN)})
    assert _messages(dokick(w, "player", 1, 0, SeqRng(1))) == [
        "You kick at empty space."
    ]
    w = _world({(7, 4): Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_UP)})
    events = dokick(w, "player", 1, 0, SeqRng(0, 1))
    assert _messages(events) == ["Ouch!  That hurts!"]
    assert _damages(events)[0].amount == 1


def test_kicking_an_altar_keeps_the_line_and_the_one_in_three():
    """C: the altar arm -- "You kick the altar." then the 1-in-3
    kick_ouch (altar_wrath is a named skip: the prayer system is not
    ported).  Presets: [rn2(3)] for the no-ouch case, [rn2(3)=0,
    rn2(3), rnd(5)] for the ouch."""
    w = _world({(7, 4): Tile(typ=TerrainType.ALTAR)})
    assert _messages(dokick(w, "player", 1, 0, SeqRng(1))) == ["You kick the altar."]
    w = _world({(7, 4): Tile(typ=TerrainType.ALTAR)})
    events = dokick(w, "player", 1, 0, SeqRng(0, 0, 3))
    assert _messages(events) == [
        "You kick the altar.",
        "Ouch!  That hurts!",
    ]
    assert _damages(events)[0].amount == 3


def test_the_splash_arms_draw_nothing():
    """C: the water / lava splash (the `^ !!u.uinwater` xor reduces
    to the plain test -- the hero is never in water).  A line and no
    draws: an empty SeqRng is the tripwire."""
    w = _world({(7, 4): Tile(typ=TerrainType.WATER)})
    assert _messages(dokick(w, "player", 1, 0, SeqRng())) == [
        "You splash some water around."
    ]
    w = _world({(7, 4): Tile(typ=TerrainType.LAVAWALL)})
    assert _messages(dokick(w, "player", 1, 0, SeqRng())) == [
        "You splash some lava around."
    ]


def test_kicking_off_the_map_hurts():
    """C: `if (!isok(x, y)) { gm.maploc = &gn.nowhere; kick_ouch; }`
    -- the hero at the west edge kicks the void and hurts his foot."""
    w = _world(hero_pos=(0, 4))
    events = dokick(w, "player", -1, 0, SeqRng(0, 1))
    assert _messages(events) == ["Ouch!  That hurts!"]
    assert _damages(events)[0].amount == 1


# ------------------------------------------------------------
# the monster half (C: kick_monster / kickdmg, dokick.c 119-283)
# ------------------------------------------------------------


def test_kicking_a_flat_monster_has_no_block_draw():
    """A flat-stat demo monster (mdata None) has no PerMonst row for
    C's block condition to read, so the check does not run (named
    skip) -- and with it the rn2(4) draw.  The only draw is kickdmg's
    rnd((STR+DEX+CON)/15) = rnd(2)."""
    goblin = make_monster("goblin", pos=(7, 4))
    w = _world(monsters=[goblin])
    events = dokick(w, "player", 1, 0, SeqRng(1))
    assert _messages(events) == ["You kick the Goblin."]
    damages = _damages(events)
    assert len(damages) == 1
    assert damages[0].target == goblin.id and damages[0].amount == 1


def test_a_wide_monster_blocks_the_kick():
    """C's block check over a PerMonst row that meets every term (the
    human: mmove 12, eyes, no thick skin, not big).  The rn2(4) is
    C's leftmost `&&` term -- drawn unconditionally at that position.
    Presets: [0, 0] blocks (no damage draw -- the spent SeqRng is the
    tripwire); [0, 1, 1] is C's evade-try, which the port resolves as
    the no-free-square case (the kick lands, rnd(2) = 1); [1, 2] never
    reaches the rn2(3) (rnd(2) = 2)."""
    human = make_monster("goblin", pos=(7, 4), name="Human", mdata=MONS[PM_HUMAN])
    w = _world(monsters=[human])
    events = dokick(w, "player", 1, 0, SeqRng(0, 0))
    assert _messages(events) == ["You kick the Human.", "Human blocks your kick."]
    assert not _damages(events)

    human = make_monster("goblin", pos=(7, 4), name="Human", mdata=MONS[PM_HUMAN])
    w = _world(monsters=[human])
    events = dokick(w, "player", 1, 0, SeqRng(0, 1, 1))
    assert _messages(events) == ["You kick the Human."]
    assert _damages(events)[0].amount == 1

    human = make_monster("goblin", pos=(7, 4), name="Human", mdata=MONS[PM_HUMAN])
    w = _world(monsters=[human])
    events = dokick(w, "player", 1, 0, SeqRng(1, 2))
    assert _messages(events) == ["You kick the Human."]
    assert _damages(events)[0].amount == 2


def test_a_sleeping_monster_cannot_block_but_the_draw_happens():
    """C's condition reads msleeping -- but the rn2(4) is the
    leftmost `&&` term and happens regardless.  Presets: [0, 1] --
    the rn2(4) is 0, the condition fails on sleep (no rn2(3)), and
    kickdmg's rnd(2) = 1."""
    human = make_monster(
        "goblin", pos=(7, 4), name="Human", mdata=MONS[PM_HUMAN], sleeping=2
    )
    w = _world(monsters=[human])
    events = dokick(w, "player", 1, 0, SeqRng(0, 1))
    assert _messages(events) == ["You kick the Human."]
    assert _damages(events)[0].amount == 1


def test_kicking_a_monster_through_step_kills_it():
    """The choke point: step() runs dokick's events through
    rules.process_events (the dothrow pattern) -- the DamageEvent
    lands on the goblin's hp (1 - 2 -> dead, and the level clears) --
    and spends the turn.  Presets: [rnd(2) = 2]."""
    goblin = make_monster("goblin", pos=(7, 4), hp=1, max_hp=1)
    w = _world(monsters=[goblin])
    turn0 = w.turn
    events = step(w, KickCommand(1, 0), SeqRng(2))
    assert w.turn == turn0 + 1
    assert not goblin.alive
    assert any(isinstance(e, GameOverEvent) for e in events)


# ------------------------------------------------------------
# the object half (C: really_kick_object, dokick.c 750-1194)
# ------------------------------------------------------------


def test_kicking_an_item_kicks_it_across_the_floor():
    """C: "You kick the dagger." and the object flies `STR/2 -
    owt/40` squares (the hand-built dagger's owt is 10 -> range 6).
    The walker starts at the hero and steps over the object's own
    square; with the map edge at x=11 the flight backs up to (11,4).
    No draws (a dagger is not a crysknife)."""
    dagger = _item()
    w = _world(items=[dagger])
    events = dokick(w, "player", 1, 0, SeqRng())
    assert _messages(events) == ["You kick the dagger."]
    assert dagger.pos == (11, 4)
    assert_item_locations(w)


def test_kicking_a_heavy_item_thumps():
    """C: `if (range < 2) { pline("Thump!"); return (!rn2(3) ||
    martial()); }` -- res 1 (1-in-3) is done, res 0 (2-in-3) is
    dokick's kick_ouch.  owt 200 -> range = 6 - 5 = 1.  Presets:
    [0] is the Thump-only; [2, 0, 4] is Thump + ouch (the wounded-
    legs rn2(3) is 0, rnd(5) = 4)."""
    heavy = _item(id="block_0", name="granite block", owt=200)
    w = _world(items=[heavy])
    events = dokick(w, "player", 1, 0, SeqRng(0))
    assert _messages(events) == ["You kick the granite block.", "Thump!"]
    assert heavy.pos == (7, 4)  # it never moved

    heavy = _item(id="block_0", name="granite block", owt=200)
    w = _world(items=[heavy])
    events = dokick(w, "player", 1, 0, SeqRng(2, 0, 4))
    assert _messages(events) == [
        "You kick the granite block.",
        "Thump!",
        "Ouch!  That hurts!",
    ]
    assert _damages(events)[0].target == "player"
    assert _damages(events)[0].amount == 4


def test_kicking_an_item_in_a_pit_is_refused():
    """C: the pit arm -- find_trap (the trap was unseen) then "You
    can't kick something that's in a pit!" (C's `something` is the
    literal string, dokick.c 850-857).  The item does not move and
    the trap is now seen."""
    dagger = _item()
    trap = make_trap(TrapType.PIT, pos=(7, 4))
    w = _world(traps=[trap], items=[dagger])
    events = dokick(w, "player", 1, 0, SeqRng())
    assert _messages(events) == [
        "You find a pit.",
        "You can't kick something that's in a pit!",
    ]
    assert any(isinstance(e, TrapSeenEvent) for e in events)
    assert trap.seen
    assert dagger.pos == (7, 4)


def test_kicking_a_boulder_hurts_the_foot():
    """C: `otyp == BOULDER` returns 0 BEFORE any message (the Norep
    comes later in C too), so dokick's kick_ouch is the whole answer
    -- and the boulder stays put."""
    boulder = _item(id="boulder_0", name="big stone block", otyp=ObjType.BOULDER)
    w = _world(items=[boulder])
    events = dokick(w, "player", 1, 0, SeqRng(0, 2))
    assert _messages(events) == ["Ouch!  That hurts!"]
    assert _damages(events)[0].amount == 2
    assert boulder.pos == (7, 4)


def test_kicking_a_stack_splits_one_off():
    """C: `if (obj->quan > 1L) splitobj(obj, 1L)` -- the child flies,
    the parent keeps the rest and its square; the sum(quan) is
    conserved (the throw wave's invariant)."""
    stack = _item(id="daggars", name="dagger", quan=3)
    w = _world(items=[stack])
    events = dokick(w, "player", 1, 0, SeqRng())
    assert _messages(events) == ["You kick the dagger."]
    assert stack.quan == 2
    assert stack.pos == (7, 4)
    children = [
        it for it in w.items.values() if it.id != stack.id and it.pos is not None
    ]
    assert len(children) == 1
    assert children[0].quan == 1
    assert children[0].pos == (11, 4)
    assert_item_locations(w)


def test_a_kicked_item_can_hit_a_monster():
    """C: the flight's monster hand-off -- `thitmonst(mon,
    gk.kickedobj)`, the same function the throw uses (the to-hit
    arithmetic is the throw wave's; here only the wiring is pinned).
    Presets: [rnd(20) = 1] hits whatever the to-hit reads, then
    dmgval's rnd(4) = 3; the item lands ON the monster's square (C's
    bhitpos)."""
    goblin = make_monster("goblin", pos=(9, 4), mdata=MONS[PM_HUMAN])
    dagger = _item()
    w = _world(monsters=[goblin], items=[dagger])
    events = dokick(w, "player", 1, 0, SeqRng(1, 3))
    assert _messages(events) == [
        "You kick the dagger.",
        "The dagger hits the Goblin for 3 damage.",
    ]
    assert _damages(events)[0].target == goblin.id
    assert dagger.pos == (9, 4)  # C: the landing is the bhitpos


# ------------------------------------------------------------
# the choke point (step) and the question ladder
# ------------------------------------------------------------


def test_kick_costs_a_turn_and_the_damage_lands():
    """step() spends the turn (C's ECMD_TIME) and applies kick_ouch's
    DamageEvent through rules.process_events -- the hero's hp drops by
    the preset 2.  Presets: [rn2(3) = 0, rnd(5) = 2]."""
    w = _world({(7, 4): Tile(typ=TerrainType.STONE)})
    turn0 = w.turn
    events = step(w, KickCommand(1, 0), SeqRng(0, 2))
    assert w.turn == turn0 + 1
    assert w.hero.hp == 25 - 2
    assert any(isinstance(e, MessageEvent) for e in events)


def test_the_kick_question_is_a_direction():
    """ui.prompts: '#kick' is C's getdir -- the vi keys answer, a
    non-direction is C's refusal, ESC is Never_mind."""
    w = _world()
    q = prompts.Question(key="#kick", want=prompts.DIRECTION)
    assert prompts.answer(w, q, "l") == KickCommand(1, 0)
    assert prompts.answer(w, q, "n") == KickCommand(1, 1)  # vi n = SE
    refusal = prompts.answer(w, q, "x")
    assert isinstance(refusal, prompts.Refusal)
    assert refusal.text == prompts.STRANGE_DIRECTION
    assert prompts.answer(w, q, "Escape") is None
    reply = prompts.reply(w, q, "h")
    assert reply.command == KickCommand(-1, 0)
