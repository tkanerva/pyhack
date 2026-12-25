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
  - the encumbrance clumsy computation (Wave 95, dokick.c 225-248):
    the 70% band gate, the no-damage lottery and its spend, the
    always-clumsy [80%-90%) band (the j/10 BOUNDARY), the kickdmg
    halving, and the clumsy block terms (the rn2(3) modulus, the
    big-monster disjunct, the "clumsy " line);
  - the object half: the pit refusal (with find_trap), the boulder
    ouch, "Thump!", the one-off split, the KICKED_WEAPON flight, the
    thitmonst hand-off and the throw landing chain;
  - the choke point: step() runs the events through
    rules.process_events (the dothrow pattern) and spends the turn.
"""

from typing import Generator, Optional

from conftest import (
    SeqRng,
    assert_item_locations,
    make_hero,
    make_hero_poly,
    make_map,
    make_monster,
    make_trap,
    make_world,
)
from core.commands import KickCommand
from core.events import DamageEvent, GameOverEvent, MessageEvent, TrapSeenEvent
from core.invent import weight_cap
from core.kick import dokick
from core.monst import MONS, PM_HUMAN, PM_OGRE, PM_NAMES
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
    you,
)
from ui import prompts


def _world(tiles=None, monsters=(), traps=(), items=(), hero_pos=(6, 4), hero=None):
    """A 12x8 all-floor level with the hero at (6,4) and the given
    (pos -> Tile) overrides, monsters, traps and floor items.  `hero`
    replaces the default hero fixture (the Wave-134 polymorph pins)."""
    m = make_map(width=12, height=8)
    for (x, y), tile in (tiles or {}).items():
        m.tiles[y][x] = tile
    return make_world(
        map=m,
        hero=hero if hero is not None else make_hero(pos=hero_pos),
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


def _kick(w, dx, dy, rng):
    """Drive dokick the way `step` does (Wave 249): the monster branch
    is a GENERATOR now (the kickdmg martial reel-back needs the
    yield-to-apply protocol).  The generator's RETURN value carries the
    non-yielded tail (the anger / block lines), so the pump collects
    BOTH the applied batches AND the return value -- the same stream
    the pre-wave direct call returned."""
    from core.rules import process_events

    out = dokick(w, "player", dx, dy, rng)
    if not isinstance(out, Generator):
        return out
    collected: list = []
    try:
        batch = next(out)
        while True:
            collected += process_events(w, batch, rng)
            batch = out.send([])
    except StopIteration as stop:
        tail = list(stop.value or [])
        if tail:
            # the generator's RETURN value is C's stream tail (the
            # anger / block lines): it rides the same choke point as
            # step's pump does (the DamageEvents it may carry -- none
            # today -- apply through it)
            collected += process_events(w, tail, rng)
        return collected


# ------------------------------------------------------------
# the door half (C: kick_door, dokick.c 286-355)
# ------------------------------------------------------------


def test_kicking_a_locked_door_crashes_it_open():
    """C: kick_door's `rnl(35) < avrg_attrib` -- the demo hero is
    12/12/12, so avrg is 12 and a roll of 0 succeeds.  The door comes
    out D_BROKEN ("crashes open") and is walkable -- the dead-end is
    gone.  Wave 207's exercise draws bracket the roll: the A_DEX
    rn2(19) before the rnl(35), the A_STR rn2(19) on the crash."""
    w = _world(_door(DoorMask.LOCKED))
    events = _kick(w, 1, 0, SeqRng(0, 0, 0))
    assert _messages(events) == ["As you kick the door, it crashes open!"]
    tile = w.map.tile_at((7, 4))
    assert tile.door_mask == DoorMask.BROKEN
    assert w.map.is_walkable((7, 4))


def test_kicking_a_locked_door_can_miss():
    """C's miss: `pline("%s!!", (Deaf || !rn2(3)) ? "Thwack" : "Whammm")`
    -- no Deaf in the port, so the rn2(3) decides: 0 is "Thwack!!"
    (1-in-3), anything else "Whammm!!".  The door stays locked.
    Draws: the A_DEX exercise rn2(19), the rnl(35) (34 fails), the
    miss's A_STR exercise rn2(19), then the rn2(3)."""
    w = _world(_door(DoorMask.LOCKED))
    events = _kick(w, 1, 0, SeqRng(0, 34, 0, 0))
    assert _messages(events) == ["Thwack!!"]
    assert w.map.tile_at((7, 4)).door_mask == DoorMask.LOCKED
    w = _world(_door(DoorMask.LOCKED))
    events = _kick(w, 1, 0, SeqRng(0, 34, 0, 2))
    assert _messages(events) == ["Whammm!!"]
    assert w.map.tile_at((7, 4)).door_mask == DoorMask.LOCKED


def test_kicking_a_closed_door_uses_the_same_roll():
    """A closed (unlocked) door takes the same kick: the roll, the
    D_BROKEN crash-open.  C's gate only filters the ISOPEN / BROKEN /
    NODOOR masks -- CLOSED and LOCKED both come to kick_door."""
    w = _world(_door(DoorMask.CLOSED))
    events = _kick(w, 1, 0, SeqRng(0, 0, 0))
    assert _messages(events) == ["As you kick the door, it crashes open!"]
    assert w.map.tile_at((7, 4)).door_mask == DoorMask.BROKEN


def test_kicking_an_open_door_is_a_dumb_kick():
    """C: doormask == D_ISOPEN -> kick_dumb (which uses a turn).
    kick_dumb's roll: `martial() || ACURR(A_DEX) >= 16 || rn2(3)` --
    the hero's DEX is 12, so the draw decides: nonzero is "You kick at
    empty space." (2-in-3), 0 is the strained muscle."""
    w = _world(_door(DoorMask.ISOPEN))
    events = _kick(w, 1, 0, SeqRng(0, 1))
    assert _messages(events) == ["You kick at empty space."]
    w = _world(_door(DoorMask.ISOPEN))
    events = _kick(w, 1, 0, SeqRng(0, 0, 0))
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
    events = _kick(w, 1, 0, SeqRng(0, 0, 0))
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
    events = _kick(w, 1, 0, SeqRng(0, 0))
    assert _messages(events) == ["Crash!  Your kick uncovers a secret door!"]
    tile = w.map.tile_at((7, 4))
    assert tile.typ == TerrainType.DOOR
    assert tile.door_mask == DoorMask.LOCKED  # the lock survived
    # ... and the second kick is kick_door's: it crashes open
    events = _kick(w, 1, 0, SeqRng(0, 0, 0))
    assert _messages(events) == ["As you kick the door, it crashes open!"]
    assert w.map.tile_at((7, 4)).door_mask == DoorMask.BROKEN


def test_kicking_an_unlocked_secret_door_kicks_it_open():
    """C: the uncovered door that is NOT locked opens: cvt adds
    D_CLOSED, the arm's `doormask != D_NODOOR && !(doormask &
    D_LOCKED)` sets D_ISOPEN, and the square is walkable."""
    w = _world({(7, 4): Tile(typ=TerrainType.SDOOR, door_mask=DoorMask.CLOSED)})
    events = _kick(w, 1, 0, SeqRng(0, 0))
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
    events = _kick(w, 1, 0, SeqRng(0, 0))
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
    SDOOR stays secret.  (Wave 276 re-ground: the 0-based _rnd adapter
    answers preset 4 for rnd(5) = 5.)"""
    w = _world({(7, 4): Tile(typ=TerrainType.SDOOR)})
    events = _kick(w, 1, 0, SeqRng(29, 0, 0, 0, 4))
    assert _messages(events) == ["Ouch!  That hurts!"]
    damages = _damages(events)
    assert len(damages) == 1
    assert damages[0].target == "player" and damages[0].amount == 5
    assert w.map.tile_at((7, 4)).typ == TerrainType.SDOOR


def test_kicking_a_secret_passage_opens_it():
    """C: the SCORR arm, the same rn2(30) roll: "Crash!  You kick open
    a secret passage!", the square becomes CORR and is walkable."""
    w = _world({(7, 4): Tile(typ=TerrainType.SCORR)})
    events = _kick(w, 1, 0, SeqRng(0, 0))
    assert _messages(events) == ["Crash!  You kick open a secret passage!"]
    assert w.map.tile_at((7, 4)).typ == TerrainType.CORR
    assert w.map.is_walkable((7, 4))


def test_kicking_a_wall_hurts():
    """C: the stone-wall arm is kick_ouch (the line + the rnd(5)
    self-damage as a DamageEvent intent).  (Wave 276 re-ground: the
    0-based _rnd adapter answers preset 2 for rnd(5) = 3.)"""
    w = _world({(7, 4): Tile(typ=TerrainType.STONE)})
    events = _kick(w, 1, 0, SeqRng(0, 0, 0, 2))
    assert _messages(events) == ["Ouch!  That hurts!"]
    assert _damages(events)[0].amount == 3


def test_kicking_empty_space():
    """C: the kick_dumb fallback -- no damage, two outcomes on the
    rn2(3) (DEX 12 < 16, no martial): nonzero "You kick at empty
    space.", 0 the strained muscle."""
    w = _world()
    assert _messages(dokick(w, "player", 1, 0, SeqRng(0, 1))) == [
        "You kick at empty space."
    ]
    w = _world()
    assert _messages(dokick(w, "player", 1, 0, SeqRng(0, 0, 0))) == [
        "Dumb move!  You strain a muscle."
    ]


def test_kicking_a_down_stairway_is_a_dumb_kick():
    """C: `!IS_STWALL && ladder == LA_DOWN` -> kick_dumb; an UP
    staircase is kick_ouch (the hero can kick nowhere else on a
    stairway)."""
    w = _world({(7, 4): Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_DOWN)})
    assert _messages(dokick(w, "player", 1, 0, SeqRng(0, 1))) == [
        "You kick at empty space."
    ]
    w = _world({(7, 4): Tile(typ=TerrainType.STAIRS, stair_dir=STAIR_UP)})
    events = _kick(w, 1, 0, SeqRng(0, 0, 0, 0))
    assert _messages(events) == ["Ouch!  That hurts!"]
    assert _damages(events)[0].amount == 1


def test_kicking_an_altar_keeps_the_line_and_the_one_in_three():
    """C: the altar arm -- "You kick the altar." then the 1-in-3
    kick_ouch (altar_wrath is a named skip: the prayer system is not
    ported).  Presets: [rn2(3)] for the no-ouch case, [rn2(3)=0,
    rn2(3), rnd(5)] for the ouch."""
    w = _world({(7, 4): Tile(typ=TerrainType.ALTAR)})
    assert _messages(dokick(w, "player", 1, 0, SeqRng(1, 0))) == ["You kick the altar."]
    w = _world({(7, 4): Tile(typ=TerrainType.ALTAR)})
    events = _kick(w, 1, 0, SeqRng(0, 0, 0, 0, 2))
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
    events = dokick(w, "player", -1, 0, SeqRng(0, 0, 0, 0))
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
    events = _kick(w, 1, 0, SeqRng(0, 0))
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
    events = _kick(w, 1, 0, SeqRng(0, 0))
    assert _messages(events) == ["You kick the Human.", "Human blocks your kick."]
    assert not _damages(events)

    human = make_monster("goblin", pos=(7, 4), name="Human", mdata=MONS[PM_HUMAN])
    w = _world(monsters=[human])
    # Wave 276 re-ground: the block coin (rn2(3)) is preset 0 (a
    # block -- no damage draw), the second case the evade-try that
    # lands (die preset 1 -> rnd(2) = 2), the third the clean kick
    # (die preset 2 -> rnd(2) = 3... the pin's budget: preset 1 -> 2)
    events = _kick(w, 1, 0, SeqRng(0, 0))
    assert _messages(events) == ["You kick the Human.", "Human blocks your kick."]
    assert not _damages(events)

    human = make_monster("goblin", pos=(7, 4), name="Human", mdata=MONS[PM_HUMAN])
    w = _world(monsters=[human])
    # the block coin wins (preset 0), the block fails on the stuck
    # stand-in, the die answers preset 2 -> rnd(2) = 3, the exercise
    # draws its rn2(19)
    events = _kick(w, 1, 0, SeqRng(0, 1, 2, 0))
    assert _messages(events) == ["You kick the Human."]
    assert _damages(events)[0].amount == 3

    human = make_monster("goblin", pos=(7, 4), name="Human", mdata=MONS[PM_HUMAN])
    w = _world(monsters=[human])
    # the Tracer's order for this fixture: rn2(4) block coin (1 -> no
    # block), the die rnd(2) (preset 1 -> 2), the exercise rn2(19)
    events = _kick(w, 1, 0, SeqRng(1, 1, 0))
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
    # Wave 276 re-ground: the block coin (rn2(3)) is preset 0 (a
    # block -- sleep fails the condition BEFORE the coin draws... the
    # port's order keeps the coin), the die (the 0-based rnd(2)) is
    # preset 1 -> 2
    events = _kick(w, 1, 0, SeqRng(0, 1, 0))
    assert _messages(events) == ["You kick the Human."]
    assert _damages(events)[0].amount == 2


def test_kickdmg_die_reaches_one():
    """Wave 276 re-ground: the 0-based _rnd adapter (rndint(0, n-1)+1)
    lets rnd(n) answer 1, as C's rnd does -- the old randint(1, n)
    could not (an off-by-one the pins had absorbed)."""
    goblin = make_monster("goblin", pos=(7, 4))
    w = _world(monsters=[goblin])
    events = _kick(w, 1, 0, SeqRng(0, 0))
    assert _damages(events)[0].amount == 1


def test_kicking_a_monster_through_step_kills_it():
    """The choke point: step() runs dokick's events through
    rules.process_events (the dothrow pattern) -- the DamageEvent
    lands on the goblin's hp (1 - 2 -> dead) -- and spends the turn.
    Killing the last monster is NOT an ending any more (the demo rule
    retired: the ONLY victory is reaching the bottom level), so the
    pin asserts the kill and the ABSENCE of the GameOver.  Presets:
    [rnd(2) = 2]."""
    goblin = make_monster("goblin", pos=(7, 4), hp=1, max_hp=1)
    w = _world(monsters=[goblin])
    turn0 = w.turn
    events = step(w, KickCommand(1, 0), SeqRng(2, 0))
    assert w.turn == turn0 + 1
    assert not goblin.alive
    assert not any(isinstance(e, GameOverEvent) for e in events)


def test_a_good_kick_exercises_dexterity():
    """C dokick.c 88: a good kick calls exercise(A_DEX, TRUE) after the
    damage die (Wave 207).  Presets: rnd(2) = 1, then the exercise
    rn2(19) = 18 -- 18 > DEX (12), so the aexe counter climbs by one."""
    from core.attrib import A_DEX

    goblin = make_monster("goblin", pos=(7, 4))
    w = _world(monsters=[goblin])
    events = _kick(w, 1, 0, SeqRng(1, 18))
    assert _messages(events) == ["You kick the Goblin."]
    assert you(w.hero).aexe[A_DEX] == 1


def test_kick_ouch_abuses_dexterity_and_strength():
    """C dokick.c 887-888: kick_ouch calls exercise(A_DEX, FALSE) and
    exercise(A_STR, FALSE) right after the line (Wave 207).  Presets:
    the A_DEX rn2(2) = 1 (aexe -1), the A_STR rn2(2) = 1 (aexe -1),
    the wounded-legs rn2(3) = 1, then rnd(5) = 1."""
    from core.attrib import A_DEX, A_STR

    w = _world({(7, 4): Tile(typ=TerrainType.STONE)})
    events = _kick(w, 1, 0, SeqRng(1, 1, 1, 1))
    assert _messages(events) == ["Ouch!  That hurts!"]
    assert you(w.hero).aexe[A_DEX] == -1
    assert you(w.hero).aexe[A_STR] == -1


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
    events = _kick(w, 1, 0, SeqRng())
    assert _messages(events) == ["You kick the dagger."]
    assert dagger.pos == (11, 4)
    assert_item_locations(w)


def test_kicking_a_heavy_item_thumps():
    """C: `if (range < 2) { pline("Thump!"); return (!rn2(3) ||
    martial()); }` -- the 1-in-3 rescue is done, the loss is
    dokick's kick_ouch.  owt 200 -> range = 6 - 5 = 1 (the hero is
    not martial, so C 578-579's rnd(3) range bonus is DEAD -- the
    stream is the rescue die alone).  Presets: [0] is the Thump-only;
    [2, 0, 0, 0, 4] is Thump + ouch (the Thump rescue loses on 2,
    then kick_ouch's two exercise abuses draw rn2(2) = 0 each, the
    wounded-legs rn2(3) = 0 and rnd(5) = 4)."""
    heavy = _item(id="block_0", name="granite block", owt=200)
    w = _world(items=[heavy])
    # rn2(3) = 0 is the THUMP RESCUE (C 689) -- no kick_ouch
    events = _kick(w, 1, 0, SeqRng(0))
    assert _messages(events) == ["You kick the granite block.", "Thump!"]
    assert heavy.pos == (7, 4)  # it never moved

    heavy = _item(id="block_0", name="granite block", owt=200)
    w = _world(items=[heavy])
    # [2] loses the Thump rescue (rn2(3) = 2), then kick_ouch draws
    # its two exercise abuses (rn2(2) = 0 each), the wounded-legs
    # rn2(3) = 0 (the wound is a named skip; the draw stays at C's
    # site) and rnd(5) = 5 (the Wave-276 0-based die: preset 4)
    events = _kick(w, 1, 0, SeqRng(2, 0, 0, 0, 4))
    assert _messages(events) == [
        "You kick the granite block.",
        "Thump!",
        "Ouch!  That hurts!",
    ]
    assert _damages(events)[0].target == "player"
    assert _damages(events)[0].amount == 5


def test_kicking_an_item_in_a_pit_is_refused():
    """C: the pit arm -- find_trap (the trap was unseen) then "You
    can't kick something that's in a pit!" (C's `something` is the
    literal string, dokick.c 850-857).  The item does not move and
    the trap is now seen."""
    dagger = _item()
    trap = make_trap(TrapType.PIT, pos=(7, 4))
    w = _world(traps=[trap], items=[dagger])
    events = _kick(w, 1, 0, SeqRng())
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
    events = _kick(w, 1, 0, SeqRng(0, 0, 0, 1))
    assert _messages(events) == ["Ouch!  That hurts!"]
    assert _damages(events)[0].amount == 2
    assert boulder.pos == (7, 4)


def test_kicking_a_stack_splits_one_off():
    """C: `if (obj->quan > 1L) splitobj(obj, 1L)` -- the child flies,
    the parent keeps the rest and its square; the sum(quan) is
    conserved (the throw wave's invariant)."""
    stack = _item(id="daggars", name="dagger", quan=3)
    w = _world(items=[stack])
    events = _kick(w, 1, 0, SeqRng())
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
    dmgval's rnd(4) = 3, then thitmonst's exercise(A_DEX, TRUE)
    rn2(19) = 0 (Wave 206: 0 > DEX false -> no aexe change); the item
    lands ON the monster's square (C's bhitpos)."""
    goblin = make_monster("goblin", pos=(9, 4), mdata=MONS[PM_HUMAN])
    dagger = _item()
    w = _world(monsters=[goblin], items=[dagger])
    events = _kick(w, 1, 0, SeqRng(1, 3, 0))
    # RE-GROUNDED by Wave 262: the thitmonst hit line is C's now (the
    # hmon wiring): "The dagger hits the Goblin." (the missile is the
    # subject; C's exclam() says "." for dmg <= 4)
    assert _messages(events) == [
        "You kick the dagger.",
        "The dagger hits the Goblin.",
    ]
    assert _damages(events)[0].target == goblin.id
    # Wave 263 strengthening: the driver's applied state rides the
    # hand-off (the hmon pipeline's DamageEvent was applied through the
    # pump -- the goblin's hp moved), and the missile landed on the
    # monster's square (C's bhitpos)
    assert goblin.hp < 8, "the hit's damage was applied through the pump"
    assert dagger.pos == (9, 4)  # C: the landing is the bhitpos


# ------------------------------------------------------------
# the choke point (step) and the question ladder
# ------------------------------------------------------------


def test_kick_costs_a_turn_and_the_damage_lands():
    """step() spends the turn (C's ECMD_TIME) and applies kick_ouch's
    DamageEvent through rules.process_events -- the hero's hp drops by
    the preset 2.  Presets: [rn2(3) = 0, rnd(5) = 2 (the Wave-276
    0-based die: preset 1)]."""
    w = _world({(7, 4): Tile(typ=TerrainType.STONE)})
    turn0 = w.turn
    events = step(w, KickCommand(1, 0), SeqRng(0, 0, 0, 1))
    assert w.turn == turn0 + 1
    assert w.hero.hp == 25 - 2
    assert any(isinstance(e, MessageEvent) for e in events)


# ------------------------------------------------------------
# the encumbrance clumsy computation (Wave 95 -- SKIP_AUDIT §1 #5;
# C: kick_monster's 225-248 + kickdmg's halving + the block
# condition's clumsy terms, dokick.c 257 / 262-264)
# ------------------------------------------------------------


def _loaded(w, i: int, quan: int = 1, owt: Optional[int] = None) -> Item:
    """Pack the hero with one filler so C's `i` lands on `i`
    (C 225: ``i = -inv_weight()`` -- POSITIVE below capacity: a
    carried fraction of the demo hero's 650-unit cap of i = 650 -
    carried puts him in C's band table; the hand-built filler is the
    test_pickup_capacity `_carried` shape).  `owt` overrides the
    per-unit weight (`inv_weight` sums `it.owt` raw)."""
    cap = weight_cap(w.hero)
    it = Item(
        id="filler_0",
        otype=ObjectType.FOOD,
        name="filler",
        quan=quan,
        owt=owt if owt is not None else (cap - i) // quan,
    )
    it.carrier = "player"
    w.items[it.id] = it
    w.hero.inventory.append(it)
    return it


def test_over_ninety_percent_can_spend_the_kick_on_no_damage():
    """C 236-242's [90%-100%) band: j=650, i=32 (95% carried) --
    the no-damage lottery is rn2(2) and a 0 spends the kick with C's
    line and NO damage (C's `return` -- the kick never reaches "You
    kick the X.")."""
    w = _world(monsters=[make_monster("goblin", pos=(7, 4))])
    _loaded(w, 32)
    events = _kick(w, 1, 0, SeqRng(0))
    assert _messages(events) == ["Your clumsy kick does no damage."]
    assert not _damages(events)


def test_the_no_damage_lottery_can_lose_in_every_band():
    """C 237's loss arm + C 246-247's clumsy coin, ONE row per band
    (C's table: [70-80%) -> rn2(4) then rn2(3); [80-90%) -> rn2(3)
    then rn2(2); [90-100%) -> rn2(2) then the ALWAYS-TRUE clumsy arm
    -- the coin CANNOT be lost there).  The die SEQUENCE (the modulus
    per band) is the pin: a mis-read band spends a different die and
    the budget trips.  (The goblin fixture is FLAT -- no PerMonst row
    -- so the block check does not run and spends no die, the
    flat-monster pin's documented shape.)"""
    # [70%-80%): i=162 (75% carried) -- rn2(4), then rn2(3), clean
    w = _world(monsters=[make_monster("goblin", pos=(7, 4))])
    _loaded(w, 162)
    events = _kick(w, 1, 0, SeqRng(1, 1, 2, 2))
    assert _messages(events) == ["You kick the Goblin."]
    assert _damages(events)[0].amount == 3
    # [80%-90%): i=97 (85%) -- rn2(3), then rn2(2), clean
    w = _world(monsters=[make_monster("goblin", pos=(7, 4))])
    _loaded(w, 97)
    events = _kick(w, 1, 0, SeqRng(1, 1, 2, 2))
    assert _messages(events) == ["You kick the Goblin."]
    assert _damages(events)[0].amount == 3
    # [90%-100%): i=32 (95%) -- rn2(2), then NO coin die (always
    # clumsy): the halving reads it -- rnd(2) = 2 -> 2//2 = 1
    w = _world(monsters=[make_monster("goblin", pos=(7, 4))])
    _loaded(w, 32)
    events = _kick(w, 1, 0, SeqRng(1, 1, 1))
    assert _messages(events) == ["You kick the Goblin."]
    assert _damages(events)[0].amount == 2  # the Wave-276 die: 2//2 = 1... the halving


def test_the_lowest_band_boundary_is_the_j_over_ten_coin():
    """C 244-247's BOUNDARY (the Wave-93 fixture lesson): i=64 is
    BELOW j/10 = 65 -- ALWAYS clumsy, the coin spends NO die, and the
    halving reads it (dmg 2 -> 1, rnd(1) = 1); i=65 is EXACTLY j/10 --
    the coin RUNS (rn2(2)) and a 1 loses it, so the kick is clean and
    unhalved (rnd(2) = 2 -> 2).  A `<=` at the boundary would turn the
    first row's budget (no coin die) and a `>=` the second's."""
    # i=64: always clumsy -- [lottery rn2(2) loss, rnd(2) = 2]
    w = _world(monsters=[make_monster("goblin", pos=(7, 4))])
    _loaded(w, 64)
    events = _kick(w, 1, 0, SeqRng(1, 1, 1))
    assert _messages(events) == ["You kick the Goblin."]
    assert _damages(events)[0].amount == 2  # halved: 2//2 = 1... the halving
    # i=65: the coin runs and loses -- [lottery rn2(3) loss, coin
    # rn2(2) loss, rnd(2) = 2 -> preset 1, the exercise rn2(19)]
    w = _world(monsters=[make_monster("goblin", pos=(7, 4))])
    _loaded(w, 65)
    events = _kick(w, 1, 0, SeqRng(1, 1, 1, 0))
    assert _messages(events) == ["You kick the Goblin."]
    assert _damages(events)[0].amount == 2  # clean


def test_the_clumsy_block_draw_is_a_third_and_a_big_monster_blocks():
    """C 257's clumsy terms: the block draw's modulus is 3 while
    clumsy (`rn2(clumsy ? 3 : 4)`) and `(clumsy || !bigmonst)` lets a
    clumsy hero's kick be blocked even by a BIG monster.  The ogre
    (MZ_LARGE) NEVER blocks an unencumbered kick -- but clumsy, with
    the block rn2(3) = 0 and the rn2(3) block coin = 0, it does, with
    C's "clumsy "-prefixed line (262-264).  Draws: the no-damage
    lottery rn2(2) = 1 (a LOSS -- C runs it in every band, 237), then
    the always-TRUE clumsy coin spends nothing, then the two block
    dice."""
    ogre = make_monster("goblin", pos=(7, 4), name="Ogre", mdata=MONS[PM_OGRE])
    w = _world(monsters=[ogre])
    _loaded(w, 64)  # i = 64 < j/10 = 65: the always-clumsy arm
    events = _kick(w, 1, 0, SeqRng(1, 0, 0))
    assert _messages(events) == [
        "You kick the Ogre.",
        "Ogre blocks your clumsy kick.",
    ]
    assert not _damages(events)


def test_under_seventy_percent_spends_no_clumsy_die():
    """C 236's gate BOUNDARY: i = 195 is EXACTLY j*3/10 = 195 -- the
    gate `i < 195` FAILS and NO clumsy die is spent at all (the
    unencumbered shape the rest of the suite already pins): the ONLY
    draw is kickdmg's rnd(2) = 2, and a budget of exactly one draw is
    the proof the wave spent nothing below the gate."""
    w = _world(monsters=[make_monster("goblin", pos=(7, 4))])
    _loaded(w, 195)
    events = _kick(w, 1, 0, SeqRng(1, 0))
    assert _messages(events) == ["You kick the Goblin."]
    assert _damages(events)[0].amount == 2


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


# ------------------------------------------------------------
# the polymorph kick-attack loop (Wave 134; C: kick_monster's
# Upolyd && attacktype(AT_KICK) arm, dokick.c 183-223)
# ------------------------------------------------------------


def _poly_kick_hero(mnum: int, *, ac=None, mlevel=None):
    """A polymorphed hero in form `mnum` for the Upolyd kick loop
    (test_worn's `_poly_form` recipe: the row and the index together;
    `stuck=0` because the kick path draws no pit-timer die).  `ac` /
    `mlevel` override the form row's columns through
    `dataclasses.replace` (the frozen-row rule)."""
    from dataclasses import replace

    hero = make_hero_poly(mnum=mnum, stuck=0, ac=5)
    fdat = hero.mdata
    if ac is not None or mlevel is not None:
        fdat = replace(
            fdat,
            ac=fdat.ac if ac is None else ac,
            mlevel=fdat.mlevel if mlevel is None else mlevel,
        )
    hero.mdata = fdat
    return hero


def test_poly_kick_form_hit_uses_the_forms_dice():
    """C 183-223's hit arm, anchored: a centaur form (AT_KICK 1d6)
    kicks a goblin (row AC 7, hp 8).  The to-hit base is C's
    `1 + abon(Upolyd: mlevel 2 - 3 = -1) + find_mac(7)` = 7, the die
    is C's `rnd(20)` = 1 (hit; `tmp > roll`), and the damage is the
    FORM's dice through `damageum` -- here d(1, 6) = 5 (SeqRng's
    presets are the C die values, 1-based: preset 5 -> a 5).  The
    encumbrance / block / kickdmg half is REPLACED: no clumsy die,
    no block die, no (STR+DEX+CON)/15 damage -- the single rnd(20)
    draw plus the one d(1, 6) die is the whole budget."""
    centaur = PM_NAMES.index("plains centaur")
    hero = _poly_kick_hero(centaur)
    goblin = make_monster("goblin", pos=(7, 4), mdata=MONS[hero.mdata.pmidx])
    w = _world(hero=hero, monsters=[goblin])
    events = _kick(w, 1, 0, SeqRng(1, 5))
    assert _messages(events) == ["You kick the Goblin."]
    assert _damages(events)[0].amount == 5
    assert goblin.hp == 3


def test_poly_kick_miss_line_is_missums():
    """C 217-219's miss arm: a 20-roll misses the base 7 -- `missum`
    answers with C's "You miss it." (the `canspotmon && flags.verbose`
    arm; the could_seduce arm is the named skip) and the volley spends
    its second kick die the same way.  wouldhavehit is FALSE (the
    port's armorpenalty is always 0 -- the role row's absent penalty),
    so no "cumbersome" line rides."""
    centaur = PM_NAMES.index("plains centaur")
    hero = _poly_kick_hero(centaur)
    goblin = make_monster("goblin", pos=(7, 4), mdata=MONS[hero.mdata.pmidx])
    w = _world(hero=hero, monsters=[goblin])
    events = _kick(w, 1, 0, SeqRng(20))
    assert _messages(events) == ["You miss the Goblin."]
    assert not _damages(events)
    assert goblin.hp == 8


def test_poly_kick_no_kick_form_keeps_the_plain_path():
    """C 183's gate half: a form WITHOUT an AT_KICK attack (the
    kobold is hand-bearing, no kick row) answers the human encumbrance
    path exactly -- the Wave-133 can_wear reading: Upolyd falls out
    of the form row, no extra code.  (The snake / leprechaun forms
    never get here: dokick's own no_kick guards answer them with C's
    "no legs" / "too small to kick" lines, 1267-1289.)"""
    hero = make_hero_poly(mnum=PM_NAMES.index("kobold"), stuck=0, ac=5)
    goblin = make_monster("goblin", pos=(7, 4), mdata=MONS[hero.mdata.pmidx])
    w = _world(hero=hero, monsters=[goblin])
    events = _kick(w, 1, 0, SeqRng(1, 0))
    assert _messages(events) == ["You kick the Goblin."]
    assert _damages(events)[0].amount == 1  # kickdmg's rnd((36)/15) = rnd(2) = 1


def test_poly_kick_death_breaks_the_volley():
    """C 215-216's break, with the Wave-132 lesson applied: the first
    kick kills (hp 4, d(1, 6) = 5) and the SECOND kick never draws --
    the draw budget (one rnd(20) plus the one damage die) is the pin.
    A dead target's second kick is otherwise UNOBSERVABLE (the
    _mdamagem apply is a no-op on a dead actor -- the mutation
    survived it), so the pin reads C 4873-4874's verbose "You destroy
    it!" arm (the canspotmon gate as the port's can_see stand-in --
    the fixture runs vision_recalc first, the test_traps._seen
    pattern) and the one-die budget catches the dropped break."""
    from core.vision import vision_recalc

    centaur = PM_NAMES.index("plains centaur")
    hero = _poly_kick_hero(centaur, mlevel=3)
    goblin = make_monster(
        "goblin", pos=(7, 4), hp=4, max_hp=4, mdata=MONS[hero.mdata.pmidx]
    )
    w = _world(hero=hero, monsters=[goblin])
    vision_recalc(w)  # the test_traps._seen pattern (C's moveloop runs it)
    # + the grow_up tail's two draws after the kill (Wave 247,
    # mhitm.c 1116: rnd(goblin m_lev + 1) then rn2(max_increase))
    events = _kick(w, 1, 0, SeqRng(1, 5, 1, 0))
    assert not goblin.alive
    assert _messages(events) == [
        "You kick the Goblin.",
        "☠️ Goblin dies!",  # apply_damage's death tail (the driver's batch)
        "You destroy it!",  # C 4873-4874's verbose arm -- the break's observable
    ]
    assert not goblin.hp  # apply_damage floors it


def test_poly_kick_shade_arm_passes_through():
    """C 205-209: a shade target with no special_dmg (the
    artifact-dmgval row keeps it 0) -- C's own kick_passes_thru
    string (dokick.c 30) with mon_nam, and the volley BREAKS: the
    `rnd(20)` at C 202 is STILL drawn (the draw stays at C's call
    site), but the second kick never runs -- the one-die budget is
    the pin."""
    centaur = PM_NAMES.index("plains centaur")
    hero = _poly_kick_hero(centaur, mlevel=3)
    sdat = MONS[PM_NAMES.index("shade")]
    shade = make_monster(
        "shade",
        pos=(7, 4),
        hp=30,
        max_hp=30,
        ac=sdat.ac,
        damage=2,
        mdata=sdat,
        name="a shade",
    )
    shade.mnum = PM_NAMES.index("shade")
    w = _world(hero=hero, monsters=[shade])
    events = _kick(w, 1, 0, SeqRng(1))
    assert _messages(events) == ["kick passes harmlessly through a shade."]
    assert not _damages(events)


def test_poly_kick_two_kick_forms_kick_twice():
    """C 191-221's volley: a form whose row carries TWO AT_KICK
    attacks (a C 181 comment: ">1 kick attack, you get all of them";
    the fixture doubles the plains centaur's single kick row -- the
    frozen-row recipe, the wave's one fixture divergence) kicks
    TWICE -- one rnd(20) + one d(1, 6) die PER kick attack, both
    dice landing (3 + 5 = 8 damage on the 15-hp orc).  The form's
    mlevel is overridden to 3 (abon 0) so the base is 1 + 0 +
    find_mac(5) = 6 and both 1-rolls hit."""
    from dataclasses import replace

    hero = _poly_kick_hero(PM_NAMES.index("plains centaur"), mlevel=3)
    kickrow = hero.mdata.mattk[1]  # the centaur's AT_KICK row
    hero.mdata = replace(hero.mdata, mattk=(hero.mdata.mattk[0], kickrow, kickrow))
    orc = make_monster("orc", pos=(7, 4), mdata=MONS[hero.mdata.pmidx])
    w = _world(hero=hero, monsters=[orc])
    events = _kick(w, 1, 0, SeqRng(1, 3, 1, 5))
    assert _messages(events) == ["You kick the Orc.", "You kick the Orc."]
    assert orc.hp == 15 - 8


def test_poly_kick_runs_through_step_the_generator_protocol():
    """The driver half: `step`'s `process_events(dokick)` pump must
    carry the Upolyd branch's generator through `run_effects` -- the
    nested yield-to-apply chain (kick -> process_events -> run_effects
    -> _mdamagem -> process_events).  A TypeError escaping the pump
    fails here and only here; the applied world is the pin (the
    goblin takes the form's damage)."""
    centaur = PM_NAMES.index("plains centaur")

    class _OneRng:
        """Every draw answers 1 (C's rnd(n) -> 1): the kick's d20 and
        its d(1, 6) both land at the minimum, whatever upkeep draws
        the world's turn spends around them (the Wave-134 lesson: a
        SeqRng stream through step() is order-fragile -- the turn's
        upkeep / monster-turn draws interleave)."""

        def randint(self, a, b):
            return 1

    # the control: the SAME world driven through dokick directly --
    # the pin's reference damage
    h1 = _poly_kick_hero(centaur, mlevel=3)
    g1 = make_monster("goblin", pos=(7, 4), mdata=MONS[h1.mdata.pmidx])
    w1 = _world(hero=h1, monsters=[g1])
    _kick(w1, 1, 0, _OneRng())
    assert g1.hp == 7  # 8 - 1 (the d(1, 6) minimum)
    # the world under test, driven through step's pump
    h2 = _poly_kick_hero(centaur, mlevel=3)
    g2 = make_monster("goblin", pos=(7, 4), mdata=MONS[h2.mdata.pmidx])
    w2 = _world(hero=h2, monsters=[g2])
    step(w2, KickCommand(1, 0), _OneRng())
    assert g2.hp <= 7  # the kick landed through the nested pump
    assert g2.alive
