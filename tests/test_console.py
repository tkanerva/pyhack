"""Tests for the console front-end (ui/console.py render()).

The demo cave's floor items -- the six item classes the demo plays
(wands, scrolls, weapons, armours, spell books, foods) -- and the
hero's spell power (Pw) both have to show up on the rendered screen.

Since the display layer landed (core/display.py) the map half of the
screen is the hero's MEMORY of the level: a square he has never seen is
blank, a wall is only a wall once it was seen, and a monster or an item
shows only while it is in sight.  So the map assertions below ask
core.vision.can_see() which squares they may talk about.
"""

import random
from typing import List

from core import invent
from core.commands import (
    CastCommand,
    CloseCommand,
    DropCommand,
    EatCommand,
    ListCommand,
    MoveCommand,
    OfferCommand,
    PayCommand,
    PickupCommand,
    PrayCommand,
    QuaffCommand,
    QuiverCommand,
    ReadCommand,
    StairsCommand,
    SwapCommand,
    TakeOffAllCommand,
    TakeOffCommand,
    TalkCommand,
    ThrowCommand,
    TwoWeaponCommand,
    WaitCommand,
    WearCommand,
    WieldCommand,
    ZapCommand,
)
from core.objects import ObjClass, ObjType
from core.pickup import pickup
from core.rnd import Rng
from core.types import (
    DoorMask,
    Direction,
    Item,
    ObjectType,
    PotionType,
    ScrollType,
    SpellType,
    TerrainType,
    Tile,
    WandType,
    World,
)
from core.vision import can_see
from core.worldgen import MKLEV, new_world
from conftest import make_hero, make_world
from ui import inventory_lines, read_command, render
from ui.console import _inventory_line

# The floor glyphs of render(), by item class -- the defsym.h
# OBJCLASS table's characters (core.objects.DEF_OC_SYMS), pinned here
# so a wrong transcription of the table fails loudly.
GLYPHS = {
    ObjectType.SCROLL: "?",  # SCROLL_SYM
    ObjectType.WEAPON: ")",  # WEAPON_SYM
    ObjectType.ARMOR: "[",  # ARMOR_SYM
    ObjectType.BOOK: "+",  # SPBOOK_SYM
    ObjectType.WAND: "/",  # WAND_SYM
    ObjectType.FOOD: "%",  # FOOD_SYM
    ObjectType.POTION: "!",  # POTION_SYM
}


def _map_rows(out: str, height: int) -> List[str]:
    """The map rows of the rendered screen: line 0 is the title,
    lines 1-2 the legend, line 3 blank, then the map."""
    end = 4 + height
    return out.splitlines()[4:end]


def _covered(world: World, pos) -> bool:
    """A tile a floor-item glyph must yield to: the hero, a monster
    or a triggered trap share it."""
    return (
        pos == world.hero.pos
        or world.monster_at(pos) is not None
        or any(t.pos == pos and t.triggered for t in world.traps.values())
    )


def test_render_shows_every_floor_item_with_its_glyph():
    """Each floor item the hero can see wears its class glyph unless a
    hero / monster / triggered trap shares its tile; an item he cannot
    see is not drawn at all."""
    w = new_world(random.Random(42))
    rows = _map_rows(render(w, []), w.map.height)
    shown = 0
    for it in w.items.values():
        if it.pos is None or it.carrier is not None:
            continue
        x, y = it.pos
        if not can_see(w, it.pos):
            assert rows[y][x] == " ", (it.name, it.pos)
        elif not _covered(w, it.pos):
            assert rows[y][x] == GLYPHS[it.otype], (it.name, it.pos)
            shown += 1
    assert shown > 0


def test_render_shows_all_seven_floor_item_classes():
    """The demo cave carries all seven floor item classes and the
    seed-42 hero sees at least one item of each on his screen."""
    w = new_world(random.Random(42))
    shown = {
        it.otype
        for it in w.items.values()
        if it.pos is not None
        and it.carrier is None
        and can_see(w, it.pos)
        and not _covered(w, it.pos)
    }
    assert shown == set(GLYPHS)


def test_render_floor_glyph_follows_pickup():
    """An item on the floor wears its class glyph; picked up (position
    cleared, a carrier set) it vanishes from the floor."""
    w = make_world()
    it = Item(
        id="s_0",
        otype=ObjectType.SCROLL,
        name="blank paper",
        oclass=ObjClass.SCROLL.value,
        pos=(3, 2),
    )
    w.items[it.id] = it
    assert _map_rows(render(w, []), w.map.height)[2][3] == "?"
    it.pos = None
    it.carrier = "player"
    w.hero.inventory.append(it)
    assert _map_rows(render(w, []), w.map.height)[2][3] == " "


def test_render_status_line_shows_power_points():
    """The status line carries the hero's spell power, Pw uen/uenmax."""
    w = make_world(hero=make_hero(uen=7, uenmax=8))
    assert "⚡ Pw: 7/8" in render(w, [])


def test_inventory_line_uses_the_stored_letters():
    """The UI half of the letter fix (PLAN-INVENT.md §2.2 defect 1):
    the line prints each item's own ``Item.invlet``, so a pickup shows
    up on a NEW letter instead of shifting every letter after it -- the
    old `a` + index scheme."""
    w = new_world(random.Random(42))
    line = _inventory_line(w)
    assert "[a: short sword]" in line
    assert "[b: chain mail *worn*]" in line
    before = {it.id: it.invlet for it in w.hero.inventory}
    # stand the hero on a floor item and pick it up
    item = next(it for it in w.items.values() if it.pos is not None)
    w.hero.pos = item.pos
    pickup(w, "player", None)
    assert {it.id: it.invlet for it in w.hero.inventory if it.id in before} == before
    assert f"[{item.invlet}: {item.name}]" in _inventory_line(w)


def test_read_command_quaff_key(monkeypatch):
    """C's key pair: lowercase q<letter> quaffs a carried potion,
    capital Q quits, a lone q (like a lone z/c) is a wait, and
    q<letter> on a non-potion is a wait.  The letter is the item's own
    ``Item.invlet`` (C: obj_to_let), not its index in the pack."""
    w = make_world()
    pot = Item(
        id="p_0",
        otype=ObjectType.POTION,
        name="healing potion",
        oclass=ObjClass.POTION.value,
        potion_type=PotionType.HEALING,
        invlet="a",
        carrier="player",
    )
    w.items[pot.id] = pot
    w.hero.inventory.append(pot)
    scroll = Item(
        id="s_0",
        otype=ObjectType.SCROLL,
        name="blank paper",
        oclass=ObjClass.SCROLL.value,
        invlet="b",
        carrier="player",
    )
    w.items[scroll.id] = scroll
    w.hero.inventory.append(scroll)

    def press(key: str):
        monkeypatch.setattr("builtins.input", lambda prompt: key)
        return read_command(w)

    assert press("qa") == QuaffCommand("p_0")
    assert isinstance(press("qb"), WaitCommand)  # a scroll is no potion
    assert isinstance(press("q"), WaitCommand)  # lone q: a wait
    assert press("Q") is None  # capital Q quits


def test_render_draws_nothing_where_the_hero_has_not_looked():
    """The bug this layer fixes: an unexplored square is blank.  The old
    renderer drew `Tile.typ` for the whole level, and its wall test
    included stone, so every unseen rock square came out as '#' --
    indistinguishable from a corridor the hero had actually seen."""
    w = new_world(random.Random(42))
    rows = _map_rows(render(w, []), w.map.height)
    unseen = [
        rows[y][x]
        for y in range(w.map.height)
        for x in range(w.map.width)
        if not can_see(w, (x, y))
    ]
    assert unseen, "the seed-42 hero does not see the whole level"
    assert set(unseen) == {" "}


def test_render_shows_open_and_closed_doors():
    """C's door glyphs (defsym.h): '+' for a closed door, and for an
    open one '|' in a horizontal (east-west) wall and '-' in a vertical
    one -- the leaf stands across the wall.  (The old renderer used
    "'" for an open door, which no defsym.h symbol has.)"""
    w = make_world()
    w.map.tiles[3][3] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED)
    w.map.tiles[3][4] = Tile(
        typ=TerrainType.DOOR, door_mask=DoorMask.ISOPEN, horizontal=True
    )
    w.map.tiles[3][5] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.ISOPEN)
    rows = _map_rows(render(w, []), w.map.height)
    assert rows[3][3] == "+"
    assert rows[3][4] == "|"
    assert rows[3][5] == "-"


def test_render_shows_a_secret_door_as_a_wall():
    """An undiscovered secret door is part of the wall: it wears the
    wall symbol of its orientation (C: wall_angle's SDOOR case)."""
    w = make_world()
    w.map.tiles[3][3] = Tile(typ=TerrainType.SDOOR, door_mask=DoorMask.LOCKED)
    w.map.tiles[3][4] = Tile(
        typ=TerrainType.SDOOR, door_mask=DoorMask.LOCKED, horizontal=True
    )
    rows = _map_rows(render(w, []), w.map.height)
    assert rows[3][3] == "|"
    assert rows[3][4] == "-"


def test_render_shows_corridors_as_hash_and_lit_floor_as_dot():
    """C's map glyphs: a seen corridor is '#', a lit room floor is '.',
    an unlit one stays blank (no light sources yet -- see
    core.display's STUB)."""
    w = make_world()
    w.map.tiles[3][3] = Tile(typ=TerrainType.CORR)
    w.map.tiles[3][4] = Tile(typ=TerrainType.ROOM, lit=True)
    rows = _map_rows(render(w, []), w.map.height)
    assert rows[3][3] == "#"
    assert rows[3][4] == "."
    assert rows[4][4] == " "  # unlit floor


def test_render_a_generated_level_is_all_glyphs():
    """A mklev level renders its defsym.h glyphs: the lit room floor
    around the hero is '.', a seen wall is '|' or '-', a seen corridor
    is '#' -- and every square the hero cannot see is blank (the
    regression test for the unexplored-rock bug)."""
    w = new_world(Rng(b"console:mklev"), generator=MKLEV)
    rows = _map_rows(render(w, []), w.map.height)
    text = "".join(rows)
    assert "." in text and ("|" in text or "-" in text)
    assert len(rows) == w.map.height
    unseen = [
        rows[y][x]
        for y in range(w.map.height)
        for x in range(w.map.width)
        if not can_see(w, (x, y))
    ]
    assert unseen and set(unseen) == {" "}


def test_a_hash_on_the_screen_is_always_a_seen_corridor():
    """The other half of the regression test: '#' is the corridor glyph,
    so a '#' on the screen must be a corridor tile the hero has actually
    looked at -- never bare stone (the old renderer's `typ == CORR or
    is_wall(pos)` test painted every square of rock as '#')."""
    w = new_world(Rng(b"console:mklev"), generator=MKLEV)
    rows = _map_rows(render(w, []), w.map.height)
    hashes = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if rows[y][x] == "#"
    ]
    assert hashes, "the hero starts next to a corridor on this seed"
    for pos in hashes:
        assert w.map.tile_at(pos).typ == TerrainType.CORR, pos
        assert can_see(w, pos), pos


def test_read_command_inventory_listing_keys(monkeypatch):
    """C's display commands are keys of their own: `i` (ddoinv), the
    class glyphs of dotypeinv, `*` (doprinuse) and `$` (doprgold).  A
    ListCommand carries the key that asked, so the UI can answer it from
    the world (there is no turn and no step())."""
    w = make_world()

    def press(key: str):
        monkeypatch.setattr("builtins.input", lambda prompt: key)
        return read_command(w)

    for key in ("i", ")", "[", '"', "=", "(", "*", "$"):
        assert press(key) == ListCommand(key)
    # C's capital 'I' (inventtype) folds onto the same listing
    assert press("I") == ListCommand("i")


def test_inventory_lines_maps_each_key_to_the_formatter():
    """The UI half: LIST_KEYS -> core.invent's display group.  The
    console only decides which formatter answers, the core makes the
    text (the core has no window)."""
    w = new_world(random.Random(42))
    assert inventory_lines(w, "i") == invent.display_inventory(w.hero)
    assert inventory_lines(w, "[") == invent.display_inventory(w.hero, "[")
    assert inventory_lines(w, "*") == invent.display_in_use(w.hero)
    assert inventory_lines(w, "$") == [invent.doprgold(w.hero)]


def test_read_command_keymap_table(monkeypatch):
    """PLAN-DROP.md decision 4: the keymap is C's, CASE-SENSITIVE in
    the first letter, and this table pins every binding in one place
    (the trap of §6: the x / c / Z reassignment moves in one commit,
    so a regression in any one of them fails here).  The PLAN-THROW.md
    phase B commit moved `t` to C's own throw key and talk to
    `#talk` (the §3.8 keymap commit) -- both bindings are pinned here,
    so the collision cannot come back.

    Movement is the arrow keys -- WASD is retired (`w` wields, `d`
    drops, and a two-key WASD is a trap).  The second letter (the
    item's inventory letter) stays case-insensitive, like every
    selection letter.
    """
    w = make_world()
    hero = w.hero
    # one item per class, letters a..g (the console's _item_by_letter
    # lookup reads Item.invlet)
    kit = [
        Item(
            id="potion_0",
            otype=ObjectType.POTION,
            name="healing potion",
            oclass=ObjClass.POTION.value,
            potion_type=PotionType.HEALING,
            invlet="a",
            carrier="player",
        ),
        Item(
            id="book_0",
            otype=ObjectType.BOOK,
            name="book of healing",
            oclass=ObjClass.SPBOOK.value,
            spell_type=SpellType.HEALING,
            invlet="b",
            carrier="player",
        ),
        Item(
            id="wand_0",
            otype=ObjectType.WAND,
            name="wand of cold",
            oclass=ObjClass.WAND.value,
            wand_type=WandType.COLD,
            spe=3,
            invlet="c",
            carrier="player",
        ),
        Item(
            id="scroll_0",
            otype=ObjectType.SCROLL,
            name="blank paper",
            oclass=ObjClass.SCROLL.value,
            scroll_type=ScrollType.BLANK_PAPER,
            invlet="d",
            carrier="player",
        ),
        Item(
            id="weapon_0",
            otype=ObjectType.WEAPON,
            name="dagger",
            otyp=ObjType.DAGGER.value,
            oclass=ObjClass.WEAPON.value,
            invlet="e",
            carrier="player",
        ),
        Item(
            id="cloak_0",
            otype=ObjectType.ARMOR,
            name="leather cloak",
            otyp=ObjType.LEATHER_CLOAK.value,
            oclass=ObjClass.ARMOR.value,
            invlet="f",
            carrier="player",
        ),
        Item(
            id="food_0",
            otype=ObjectType.FOOD,
            name="apple",
            otyp=ObjType.APPLE.value,
            oclass=ObjClass.FOOD.value,
            invlet="g",
            carrier="player",
        ),
    ]
    for it in kit:
        w.items[it.id] = it
        hero.inventory.append(it)

    def press(*keys):
        """Script the keyboard: `keys` are the successive input() answers
        (a command with a direction prompt needs two)."""
        script = list(keys)

        def _input(prompt: str = "") -> str:
            assert script, f"unexpected input prompt: {prompt!r}"
            return script.pop(0)

        monkeypatch.setattr("builtins.input", _input)
        return read_command(w)

    # movement: the arrow keys only (WASD is retired)
    assert press("\x1b[a") == MoveCommand(0, -1)
    assert press("\x1b[b") == MoveCommand(0, 1)
    assert press("\x1b[c") == MoveCommand(1, 0)
    assert press("\x1b[d") == MoveCommand(-1, 0)
    # the retired WASD letters are their C commands (or waits), not moves
    assert press("w") == WieldCommand(None)  # lone w: the unwield
    assert press("d") == WaitCommand()  # d needs a letter
    assert press("a") == WaitCommand()
    assert press("s") == WaitCommand()
    # quit / quaff / quiver (C: capital Q quits, Q+letter readies)
    assert press("Q") is None
    assert press("qa") == QuaffCommand("potion_0")
    assert press("Qa") == QuiverCommand("potion_0")
    # wield / wear / take off (C: w / W / T -- the lowercase t alias
    # is C's own throw key now, PLAN-THROW.md phase B)
    assert press("we") == WieldCommand("weapon_0")
    assert press("Wf") == WearCommand("cloak_0")
    assert press("Tf") == TakeOffCommand("cloak_0")
    # throw (C: 't' -> dothrow): the item letter, then the direction
    # prompt (u / d for the third axis, > / < stay the stairs)
    assert press("te", "e") == ThrowCommand("weapon_0", 1, 0, 0)
    assert press("te", "u") == ThrowCommand("weapon_0", 0, 0, -1)
    assert press("te", "d") == ThrowCommand("weapon_0", 0, 0, 1)
    assert press("te", "x") == ThrowCommand("weapon_0", 1, 0, 0)  # east default
    # the bare t asks which item first, then the direction
    assert press("t", "e", "e") == ThrowCommand("weapon_0", 1, 0, 0)
    assert isinstance(press("t", "q"), WaitCommand)  # q cancels: a wait
    # talk moved to C's own extended command (the #pray / #offer shape)
    assert press("#talk") == TalkCommand()
    # take off everything / two-weapon / swap (C: A / #twoweapon / x)
    assert press("A") == TakeOffAllCommand()
    assert press("X") == TwoWeaponCommand()
    assert press("x") == SwapCommand()
    # drop (C: d / D): one token, a count prefix, a batch, the comma
    assert press("de") == DropCommand(items=(("weapon_0", 0),))
    # the count prefix is C's getobj shape on the SELECTION (after the
    # command letter): d3e drops 3 of the stack e
    assert press("d3e") == DropCommand(items=(("weapon_0", 3),))
    assert press("De") == DropCommand(items=(("weapon_0", 0),))
    assert press("D3eg") == DropCommand(items=(("weapon_0", 3), ("food_0", 0)))
    assert press("D,") == DropCommand(
        items=tuple((it.id, 0) for it in kit)
    )  # the C comma
    assert press("D") == WaitCommand()  # D needs an argument
    # close moved to C's own key; cast moved to Z; z still zaps
    assert press("cn") == CloseCommand(0, -1)
    assert press("cs") == CloseCommand(0, 1)
    assert press("ce") == CloseCommand(1, 0)
    assert press("cw") == CloseCommand(-1, 0)
    assert press("Zb") == CastCommand("book_0", None)  # self spell: no prompt
    assert press("zc", "e") == ZapCommand(WandType.COLD, Direction.E)
    # the rest of the letter commands
    assert press("g") == PickupCommand()
    assert press("rd") == ReadCommand("scroll_0")
    assert press("eg") == EatCommand("food_0")
    # listings / stairs / pay / the shrine commands
    assert press("i") == ListCommand("i")
    assert press("I") == ListCommand("i")
    assert press(">") == StairsCommand(up=False)
    assert press("<") == StairsCommand(up=True)
    assert press("p") == PayCommand()
    assert press("#pray") == PrayCommand()
    assert press("#offer") == OfferCommand()
    # everything else is a wait (empty input included)
    assert press("") == WaitCommand()
    assert press("k") == WaitCommand()
    assert press("xe") == WaitCommand()  # x+letter is unbound (x swaps)
    assert press("c") == WaitCommand()  # c needs a direction
    assert press("W") == WaitCommand()  # W needs a letter
    # a letter the hero does not carry is a wait
    assert press("dh") == WaitCommand()
