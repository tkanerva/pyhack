"""Tests for the level-generator switch (new_world / generate_level) and
for the door commands (core.doors).

`new_world(generator=...)` is the compatibility seam the wave was landed
behind: "demo" is the pinned cave every earlier session's tests pin
(byte for byte), "mklev"/"cavern" are the ported generators.  The pinned
demo expectations live in the other test modules; here the question is
that the seam exists, that each generator produces a *playable* world,
and that a game never mixes generators.

Two halves, two kinds of ground truth.  The DEMO half is the port's own
scene: the cave, its ten traps and its floor kit are port constants
(labelled as such in test_worldgen.py), so here they are checked for
consistency, not against C.  The door half is C's: `doopen_indir()` /
`doclose()` / `obstructed()` (src/lock.c 780-923, 925-1051),
`closed_door()` / `accessible()` (src/monmove.c 2182-2196) and
`does_block()` (src/vision.c 153-202).

The generated half carries a third ground truth, settled by the
worldgen wave: a mklev level has rooms and is stocked room by room
(C: fill_ordinary_room, mklev.c 974-1170), and a cavern has NONE --
C's join_map_cleanup() throws the cavern's temporary rooms away and
wipes every roomno (mkmap.c 246-255), and the stocking of a cavern is
the special-level des.monster / des.trap machinery (PLAN-SPLEV), not
this generator's.  So the rooms / monsters / demo-kit assertions are
mklev's, the cavern's emptiness is pinned as C's truth, and the cavern
keeps every check that is C's or the port's own playability.
"""

import random

import pytest

from core import doors
from core.commands import CloseCommand, MoveCommand
from core.doors import close_door, open_door
from core.rnd import Rng
from core.step import step
from core.types import NO_ROOM, DoorMask, TerrainType, Tile, World
from core.worldgen import (
    CAVERN,
    DEMO,
    GENERATORS,
    HERO_POS,
    MKLEV,
    demo_floor_items,
    new_world,
)
from conftest import make_hero, make_map, make_world


def _rng(seed: int = 1) -> Rng:
    return Rng(b"worldgen-test:%d" % seed)


# ------------------------------------------------------------
# the switch
# ------------------------------------------------------------


def test_the_generator_names_are_the_three_known_ones():
    assert (DEMO, MKLEV, CAVERN) == GENERATORS == ("demo", "mklev", "cavern")


def test_unknown_generator_is_refused():
    with pytest.raises(ValueError):
        new_world(random.Random(1), generator="maze")


def test_a_generated_level_refuses_the_demo_rng():
    """The rng contract is refused at the seam, with a message that says
    what to pass, not as an AttributeError from inside makelevel.

    The demo cave draws through randint / choice / shuffle, which
    random.Random has; the ported generators draw through rn2 / rnd / d
    (PLAN-MKLEV.md decision 8), which it does not -- `main.py --mklev`
    used to die on `'Random' object has no attribute 'rn2'` inside
    RectManager.rnd_rect().
    """
    with pytest.raises(TypeError, match="core.rnd.Rng"):
        new_world(random.Random(42), generator=MKLEV)


def test_a_lazily_generated_level_refuses_the_demo_rng_too():
    """generate_level() is the other entrance to the generators (the
    lazy levels 2..N)."""
    from core.worldgen import generate_level

    w = new_world(_rng(2), generator=MKLEV, levels=3)
    with pytest.raises(TypeError, match="rn2"):
        generate_level(w, 2, random.Random(1))


def test_the_demo_entry_point_builds_and_steps_every_generator():
    """The entry point's own path: main.make_rng(generator) ->
    new_world -> a few turns of step, on the very rng the game keeps
    using.  This is the regression test for `python main.py --mklev`
    (the shell used to hand `random.Random` to every generator)."""
    from main import make_rng

    for generator in GENERATORS:
        rng = make_rng(generator)
        w = new_world(rng, generator=generator)
        assert w.generator == generator
        if generator == DEMO:
            assert w.hero.pos == HERO_POS, "the pinned cave's hero square"
            assert w.map.rooms == []
        else:
            if generator == MKLEV:
                assert w.map.rooms, "a generated level has rooms"
            else:
                # C: join_map_cleanup() throws the cavern's temporary
                # rooms away (mkmap.c 246-255); stocking a cavern is the
                # special-level des.monster / des.trap machinery
                # (PLAN-SPLEV), not this generator's.
                assert w.map.rooms == [], "a cavern has no room records"
            assert w.stairs, "a generated level has staircases"
        assert w.map.is_walkable(w.hero.pos)
        for dx, dy in _MOVES:
            if w.over:
                break
            step(w, MoveCommand(dx, dy), rng)
            assert w.map.is_walkable(w.hero.pos)


def test_demo_is_the_default_and_stays_pinned():
    """No generator argument == the demo cave, exactly as before."""
    assert new_world(random.Random(42)).generator == DEMO
    w = new_world(random.Random(42))
    assert w.hero.pos == (20, 10)
    assert len(w.traps) == 10
    assert w.map.rooms == []


@pytest.mark.parametrize("generator", [MKLEV, CAVERN])
def test_generated_world_is_playable(generator):
    """A generated level: the hero stands on walkable floor, there are
    staircases, the level knows where its rooms are, and whatever the
    room filler put on it stands on legal squares.

    The rooms assert is mklev's, and C's: its filler needs rooms.  The
    cavern's is the opposite -- C's join_map_cleanup() leaves a cavern
    with no room records at all (mkmap.c 246-255), so the cavern keeps
    the checks that are C's or the port's own playability (walkable
    hero, staircases, monsters on legal squares) and nothing else.

    C's filler gives a monster to one room in three --
    `if ((u.uhave.amulet || !rn2(3)) && somexyspace(croom, &pos))` and
    then `makemon((struct permonst *) 0, pos.x, pos.y, MM_NOGRP)`
    (fill_ordinary_room, mklev.c 974-975); the amulet makes it
    unconditional -- so a small level legitimately comes out empty.
    test_generated_worlds_hold_monsters is the population half.
    """
    w = new_world(_rng(7), generator=generator)
    assert w.generator == generator
    if generator == MKLEV:
        assert w.map.rooms, "a generated level has rooms"
    else:
        assert w.map.rooms == [], (
            "a cavern holds no room records (C: join_map_cleanup, "
            "mkmap.c 246-255)"
        )
    assert w.map.is_walkable(w.hero.pos)
    assert w.stairs, "a generated level has staircases"
    for stair in w.stairs:
        assert w.map.tile_at(stair.pos).typ == TerrainType.STAIRS
    monsters = [a for a in w.actors.values() if not a.is_hero]
    for mon in monsters:
        assert w.map.is_walkable(mon.pos)
        assert mon.pos != w.hero.pos


@pytest.mark.parametrize("generator", [MKLEV, CAVERN])
def test_generated_worlds_hold_monsters(generator):
    """The mklev levels are populated by core.makemon, not by the
    old three hand-tuned demo kinds: counted over six seeds, a generated
    level 1 holds monsters.  (One seed is not enough -- with C's
    one-room-in-three roll, mklev.c 974, an empty level is normal.)

    The cavern is the opposite, and that is C's truth, pinned: C's
    join_map() uses its rooms as temporary scaffolding and throws them
    away (mkmap.c 246-255), so nothing stocks a cavern room by room --
    C's mines filler places its monsters and traps through the
    special-level des.monster / des.trap machinery (PLAN-SPLEV), which
    pyhack does not have yet.  A bare cavern holds no monsters, and the
    zero is asserted rather than left accidental.
    """
    placed = 0
    for seed in range(1, 7):
        w = new_world(_rng(seed), generator=generator)
        placed += len([a for a in w.actors.values() if not a.is_hero])
    if generator == MKLEV:
        assert placed >= 3, "a generated level has monsters"
    else:
        assert placed == 0, (
            "a bare cavern has no monsters -- stocking is PLAN-SPLEV's "
            "des.monster / des.trap work, not the generator's"
        )


@pytest.mark.parametrize("generator", [MKLEV, CAVERN])
def test_generated_world_carries_the_demo_kit(generator):
    """The demo floor kit is still laid out on the mklev level's free
    squares (the wand / scroll / potion demo needs it), and everything on
    the floor stands somewhere legal.

    Since Wave 4a/4b the room filler also places its own objects, as C's
    fill_ordinary_room does: gold (`!rn2(3)`, mklev.c 986-987), a statue
    (`!rn2(20)`, 1002-1006) and a last random-class object (`!rn2(3)`,
    repeated while `!rn2(5)`, 1158-1170, through core.mkobj) -- so the
    count is a floor now, not a pin: the kit's 22 items are all there and
    genesis may have added more.

    The cavern carries no kit, and that is C's truth too: the scatter
    needs rooms to place into, and join_map_cleanup() leaves a cavern
    with none (mkmap.c 246-255).  The cavern's stocking is PLAN-SPLEV's
    des.object work; its emptiness is pinned, not assumed.
    """
    w = new_world(_rng(7), generator=generator)
    floor_items = [
        it for it in w.items.values() if it.pos is not None and it.carrier is None
    ]
    if generator == MKLEV:
        # 6 armour + 5 scrolls + 2 weapons + 2 wands + 3 books + 4 foods
        kit = {it.id for it, _ in demo_floor_items()}
        assert kit <= {it.id for it in floor_items}
        assert len(floor_items) >= 22
    else:
        assert floor_items == [], (
            "a bare cavern carries no floor kit -- the scatter needs "
            "rooms (C: join_map_cleanup, mkmap.c 246-255); stocking a "
            "cavern is PLAN-SPLEV's des.object work"
        )
    # the legal-squares half holds for both generators
    for item in floor_items:
        assert w.map.is_walkable(item.pos)
        assert item.pos != w.hero.pos


def test_a_bare_cavern_holds_no_room_records():
    """C's truth, pinned directly: a cavern level has no rooms.

    C's join_map() flood-fills the cavern into irregular rooms only to
    dig corridors between them, then join_map_cleanup() throws them all
    away: every square's roomno goes back to NO_ROOM and the room
    records themselves are dropped (`svn.nroom = gn.nsubroom = 0`,
    mkmap.c 246-255).  Nothing stocks a cavern room by room afterwards:
    C's mines and cavern levels place their monsters and traps through
    the special-level des.monster / des.trap machinery (PLAN-SPLEV),
    which pyhack does not have yet.

    The worldgen tests that used to assert a room-stocked cavern
    predate the C-faithful join_map_cleanup and were re-grounded against
    it in the worldgen wave (their rooms / monsters / demo-kit
    assertions became mklev's -- see CHANGES.md, Wave 13).  This test is
    the pin that keeps the cavern's emptiness deliberate rather than
    accidental: both of join_map_cleanup's effects, asserted directly,
    over three seeds.
    """
    for seed in (1, 7, 11):
        w = new_world(_rng(seed), generator=CAVERN)
        assert w.map.rooms == [], f"cavern seed {seed} kept room records"
        assert all(
            tile.roomno == NO_ROOM for row in w.map.tiles for tile in row
        ), f"cavern seed {seed} kept a roomno on a tile"


@pytest.mark.parametrize("generator", [MKLEV, CAVERN])
def test_generated_world_is_deterministic(generator):
    a = new_world(_rng(11), generator=generator)
    b = new_world(_rng(11), generator=generator)
    assert [[t.typ for t in row] for row in a.map.tiles] == [
        [t.typ for t in row] for row in b.map.tiles
    ]
    assert a.hero.pos == b.hero.pos
    assert sorted(a.traps) == sorted(b.traps)
    assert sorted(a.actors) == sorted(b.actors)


def test_deeper_levels_use_the_same_generator():
    """generate_level() is the lazy path (levels 2..N); it must follow
    the World's generator, not a module default."""
    from core.worldgen import generate_level

    w = new_world(_rng(3), generator=MKLEV, levels=3)
    m = generate_level(w, 2, _rng(4))
    assert m.rooms, "a mklev level 2 must have rooms"
    for room in m.rooms:
        assert m.tile_at((room.lx, room.ly)).typ == TerrainType.ROOM

    d = new_world(random.Random(3), generator=DEMO, levels=3)
    m2 = generate_level(d, 2, random.Random(4))
    assert m2.rooms == []
    assert any(t.typ == TerrainType.ROOM for row in m2.tiles for t in row)


@pytest.mark.parametrize("generator", GENERATORS)
def test_the_default_dungeon_generates_every_level(generator):
    """The default depth (DEFAULT_DEPTH, 20) is not cosmetic: every
    level of it has to generate.  It is the regression guard for the
    depth-3 demo, which could not show the ported generators' depth
    rules at all.

    Those rules, from C: a secret door needs `depth(&u.uz) > 2`
    (maybe_sdoor, mklev.c 1796-1800); the one random special room is
    chosen by depth -- a shop only when `u_depth > 1 && u_depth <
    depth(&medusa_level) && svn.nroom >= room_threshold &&
    rn2(u_depth) < 3`, then court > 4, leprechaun hall > 5, zoo > 6,
    temple > 8, beehive > 9, morgue > 11, anthole > 12, barracks > 14,
    swamp > 15, cockatrice nest > 16 (mklev.c 1347-1378); the filler's
    trap count is `x = 8 - level_difficulty() / 6` with a floor of 2
    (981-985); and makemon's monster table reads the depth as well
    (rndmonst).  The depth itself is the port's (`world.max_lev`), not a
    C constant: 20 is simply deep enough to reach all of the above.
    """
    from core.worldgen import DEFAULT_DEPTH, generate_level

    w = new_world(_rng(9), generator=generator)
    assert w.max_lev == DEFAULT_DEPTH
    assert DEFAULT_DEPTH >= 20, "the testing dungeon is deep enough"
    for lev in range(2, DEFAULT_DEPTH + 1):
        m = generate_level(w, lev, _rng(lev))
        assert m.tiles, f"level {lev} generated"
        assert m.floor_tiles(), f"level {lev} has floor"


def test_a_mklev_game_descends_to_level_two():
    """The whole loop works: a generated level 1, a descent, and a
    generated level 2 that keeps its rooms when the hero comes back."""
    from core.commands import StairsCommand

    w = new_world(_rng(5), generator=MKLEV, levels=3)
    # find the down staircase and stand on it
    down = [s for s in w.stairs if not s.up][0]
    w.hero.pos = down.pos
    step(w, StairsCommand(up=False), _rng(6))
    assert w.lev == 2
    assert w.map.rooms, "level 2 must be a generated rooms level"
    layout = [[t.typ for t in row] for row in w.map.tiles]
    up = [s for s in w.stairs if s.up][0]
    w.hero.pos = up.pos
    step(w, StairsCommand(up=True), _rng(7))
    assert w.lev == 1
    w.hero.pos = [s for s in w.stairs if not s.up][0].pos
    step(w, StairsCommand(up=False), _rng(8))
    assert w.lev == 2
    assert [[t.typ for t in row] for row in w.map.tiles] == layout


def test_lazy_generation_does_not_touch_the_previous_level():
    """A lazily generated level is carved into its own map, not the
    parked previous one (the niche half of mklev took world.map:
    generating level 2 carved level 1's wall, and level 2 got no
    niches)."""
    from core.commands import StairsCommand

    w = new_world(_rng(5), generator=MKLEV, levels=3)
    level1 = [[t.typ for t in row] for row in w.map.tiles]
    down = [s for s in w.stairs if not s.up][0]
    w.hero.pos = down.pos
    step(w, StairsCommand(up=False), _rng(6))
    assert w.lev == 2
    up = [s for s in w.stairs if s.up][0]
    w.hero.pos = up.pos
    step(w, StairsCommand(up=True), _rng(7))
    assert w.lev == 1
    assert [[t.typ for t in row] for row in w.map.tiles] == level1


# ------------------------------------------------------------
# doors
# ------------------------------------------------------------


def _door_world(mask: DoorMask, closed_hero=(5, 5)) -> World:
    """A 10x8 cave whose (6,5) is a door in a north-south wall."""
    m = make_map(width=10, height=8)
    m.tiles[5][6] = Tile(typ=TerrainType.DOOR, door_mask=mask, horizontal=False)
    for y in range(8):
        if (6, y) != (6, 5):
            m.tiles[y][6] = Tile(typ=TerrainType.VWALL, horizontal=False)
    return make_world(map=m, hero=make_hero(pos=closed_hero))


def test_walking_into_a_closed_door_opens_it():
    """C: with autoopen on, walking into a closed door calls
    doopen_indir() (hack.c 1074-1111) and then leaves
    `svc.context.move = (ux != u.ux || uy != u.uy)` FALSE when the door
    is still closed -- opening a door is not walking into it.  The
    success roll is `rnl(20) < (ACURRSTR + ACURR(A_DEX) + ACURR(A_CON))
    / 3` (lock.c 904) and the message is pline_The("door opens.") (906).
    """
    w = _door_world(DoorMask.CLOSED)
    events = step(w, MoveCommand(1, 0), _rng())
    text = [e.text for e in events if hasattr(e, "text")]
    assert "The door opens." in text
    assert w.map.tile_at((6, 5)).door_mask == DoorMask.ISOPEN
    assert w.hero.pos == (5, 5), "opening a door is not a move"


def test_walking_into_a_locked_door_refuses():
    """A locked door is still `closed_door()` -- C's function is
    `IS_DOOR(typ) && (doormask & (D_LOCKED | D_CLOSED))` (monmove.c
    2182-2187) -- so the walk does try to open it, and doopen_indir's
    switch answers " is locked" (lock.c 869-875); nothing changes.
    """
    w = _door_world(DoorMask.LOCKED)
    events = step(w, MoveCommand(1, 0), _rng())
    text = [e.text for e in events if hasattr(e, "text")]
    assert "This door is locked." in text
    assert w.map.tile_at((6, 5)).door_mask == DoorMask.LOCKED
    assert w.hero.pos == (5, 5)


def test_an_open_door_is_walked_through():
    """D_ISOPEN is not `closed_door()`, so `accessible()`
    (monmove.c 2189-2196) lets the hero step straight in."""
    w = _door_world(DoorMask.ISOPEN)
    step(w, MoveCommand(1, 0), _rng())
    assert w.hero.pos == (6, 5)


def test_a_bare_doorway_is_walked_through():
    """D_NODOOR (doormask 0) is still a DOOR square, i.e. ACCESSIBLE
    (`(typ) >= DOOR`, rm.h 125), and the empty mask is not
    `closed_door()` -- a doorway is walkable."""
    w = _door_world(DoorMask(0))
    step(w, MoveCommand(1, 0), _rng())
    assert w.hero.pos == (6, 5)


def test_open_door_messages_cover_the_four_refusals():
    """C: doopen_indir's case list -- no door / broken / bare doorway /
    already open / locked.  lock.c 841-896: the "no door there" reply is
    851 (`Blind ? "feel" : "see"`), the switch over `doormask` is
    859-875 with mesg " is broken" / "way has no door" / " is already
    open" / " is locked" spliced into pline("This door%s.", mesg).
    """
    w = _door_world(DoorMask.BROKEN)
    assert open_door(w, (6, 5), _rng())[0].text == "This door is broken."
    w = _door_world(DoorMask(0))
    assert open_door(w, (6, 5), _rng())[0].text == "This doorway has no door."
    w = _door_world(DoorMask.ISOPEN)
    assert open_door(w, (6, 5), _rng())[0].text == "This door is already open."
    w = _door_world(DoorMask.LOCKED)
    assert open_door(w, (6, 5), _rng())[0].text == "This door is locked."
    w = _door_world(DoorMask.CLOSED)
    assert open_door(w, (1, 1), _rng())[0].text == "You see no door there."


def test_opening_a_trapped_door_destroys_it():
    """C: on the success branch a trapped door blows up --
    `if (door->doormask & D_TRAPPED) { b_trapped("door", FINGER);
    door->doormask = D_NODOOR; ... }` (lock.c 907-911, plus
    `add_damage` in a shop).  b_trapped (trap.c 6695-6710) prints
    "KABOOM!!  The door was booby-trapped!", does
    `rnd(5 + (lvl < 5 ? lvl : 2 + lvl / 2))` damage, wakes the
    neighbours and stuns the hero.  The port stands in
    with the shorter second line and no damage (PORT MODEL); the state
    is the state C leaves either way: D_NODOOR, i.e. DoorMask(0).
    """
    w = _door_world(DoorMask.CLOSED | DoorMask.TRAPPED)
    events = open_door(w, (6, 5), _rng())
    assert [e.text for e in events] == [
        "The door opens.",
        "A trap on the door goes off!",
    ]
    assert w.map.tile_at((6, 5)).door_mask == DoorMask(0)


def test_door_strength_roll_can_fail():
    """C: `rnl(20) < (ACURRSTR + ACURR(A_DEX) + ACURR(A_CON)) / 3`
    (lock.c 904); the losing branch exercises A_STR and prints
    pline_The("door resists!") (916-919), and either branch returns
    ECMD_TIME (922) -- a resisting door still costs the turn.  (The demo
    hero is a flat 12/12/12, so the threshold is 12 and a roll of 19
    always fails.)
    """

    class Weak:
        def rnl(self, x, luck=0):
            return 19

    w = _door_world(DoorMask.CLOSED)
    assert open_door(w, (6, 5), Weak())[0].text == "The door resists!"
    assert w.map.tile_at((6, 5)).door_mask == DoorMask.CLOSED


def test_closing_an_open_door():
    """C: doclose() rolls a *different* die from the open --
    `rn2(25) < (ACURRSTR + ACURR(A_DEX) + ACURR(A_CON)) / 3` -- and on
    success prints pline_The("door closes.") and sets D_CLOSED
    (lock.c 1033-1043)."""
    w = _door_world(DoorMask.ISOPEN)
    events = close_door(w, (6, 5), _rng())
    assert [e.text for e in events] == ["The door closes."]
    assert w.map.tile_at((6, 5)).door_mask == DoorMask.CLOSED


def test_close_refuses_for_the_c_reasons():
    """doclose()'s checks in C's order (lock.c 1020-1031): D_NODOOR ->
    "This doorway has no door.", then obstructed(), then D_BROKEN, then
    `D_CLOSED | D_LOCKED` -> "This door is already closed." -- a locked
    door counts as closed here even though the open command says
    otherwise.
    """
    w = _door_world(DoorMask.CLOSED)
    assert close_door(w, (6, 5), _rng())[0].text == "This door is already closed."
    w = _door_world(DoorMask.LOCKED)
    assert close_door(w, (6, 5), _rng())[0].text == "This door is already closed."
    w = _door_world(DoorMask.BROKEN)
    assert close_door(w, (6, 5), _rng())[0].text == "This door is broken."
    w = _door_world(DoorMask(0))
    assert close_door(w, (6, 5), _rng())[0].text == "This doorway has no door."


def test_a_monster_in_the_doorway_blocks_closing():
    """obstructed() (lock.c 925-953) is answered before the broken /
    already-closed replies, and its line is `pline("%s blocks the
    way!", Some_Monnam(mtmp))`.  C would say "The goblin blocks the
    way!" (Some_Monnam is x_monnam with ARTICLE_THE, capitalised,
    do_name.c 1073-1080 / 1109-1116); the demo monster is literally
    named "Goblin", so the port renders that name instead -- PORT
    MODEL for the name, C for the refusal.
    """
    w = _door_world(DoorMask.ISOPEN)
    from conftest import make_monster

    mon = make_monster("goblin", pos=(6, 5))
    w.actors[mon.id] = mon
    assert close_door(w, (6, 5), _rng())[0].text == "Goblin blocks the way!"


def test_closed_door_blocks_sight_and_walkability():
    """A closed door is opaque and impassable until it is opened -- that
    is what makes a door worth having.

    C: `does_block()` blocks a DOOR while
    `doormask & (D_CLOSED | D_LOCKED | D_TRAPPED)` (vision.c 165-169;
    D_ISOPEN matches none of them, so an opened door is see-through) and
    `accessible()` is `ACCESSIBLE(typ) && !closed_door(x, y)`
    (monmove.c 2189-2196, closed_door 2182-2187).  The full mask table
    is pinned in test_vision.py; here it is the one state this file's
    own fixture uses.
    """
    from core.vision import does_block

    w = _door_world(DoorMask.CLOSED)
    assert does_block(w, (6, 5)) != 0
    assert not w.map.is_walkable((6, 5))
    open_door(w, (6, 5), _rng())
    assert does_block(w, (6, 5)) == 0
    assert w.map.is_walkable((6, 5))


def test_close_command_goes_through_step():
    w = _door_world(DoorMask.ISOPEN)
    events = step(w, CloseCommand(1, 0), _rng())
    assert [e.text for e in events if hasattr(e, "text")] == ["The door closes."]
    assert w.map.tile_at((6, 5)).door_mask == DoorMask.CLOSED


def test_port_closed_door_answers_d_closed_only():
    """PORT MODEL -- this is *not* C's `closed_door()`.

    C's is `IS_DOOR(typ) && (doormask & (D_LOCKED | D_CLOSED))`
    (monmove.c 2182-2187), so in C a locked door IS closed; that is the
    test the movement code opens a door with (hack.c 1075).  The port's
    doors.closed_door answers the narrower question doopen_indir asks
    first, `if (!(door->doormask & D_CLOSED))` (lock.c 855) -- which is
    exactly what makes a locked door come out as "This door is locked."
    instead of being opened.  Nothing outside the open command may read
    it as C's function: `Map.is_walkable` uses `Tile.is_door_open()`
    (types.py), which does include D_LOCKED.
    """
    w = _door_world(DoorMask.CLOSED)
    assert doors.closed_door(w, (6, 5)) is True
    w = _door_world(DoorMask.LOCKED)
    assert doors.closed_door(w, (6, 5)) is False
    w = _door_world(DoorMask.ISOPEN)
    assert doors.closed_door(w, (6, 5)) is False


# ------------------------------------------------------------
# a whole game on a generated level
# ------------------------------------------------------------

_MOVES = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]


@pytest.mark.parametrize("generator", [MKLEV, CAVERN])
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_random_walk_never_breaks_the_world(generator, seed):
    """The smoke test for everything this wave wired together: a few
    hundred random commands (walking, opening doors, falling into traps,
    being hit, taking stairs) on a generated level -- the hero always
    stands somewhere legal and nothing raises."""
    from core.commands import StairsCommand

    rng = Rng(b"walk:%s:%d" % (generator.encode(), seed))
    w = new_world(rng, generator=generator, levels=2)
    for _ in range(400):
        if w.over:
            break
        if not rng.rn2(12):
            cmd: object = StairsCommand(up=bool(rng.rn2(2)))
        else:
            dx, dy = _MOVES[rng.rn2(len(_MOVES))]
            cmd = MoveCommand(dx, dy)
        step(w, cmd, rng)  # type: ignore[arg-type]
        assert w.map.in_bounds(w.hero.pos)
        assert w.map.is_walkable(w.hero.pos)
        assert 1 <= w.lev <= w.max_lev
        for mon in w.actors.values():
            if mon.is_hero or not mon.alive:
                continue
            assert w.map.in_bounds(mon.pos)
