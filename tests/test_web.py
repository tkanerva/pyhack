"""Tests for the tiled window port (ui/web/).

The console suite (tests/test_console.py) pins the *character* a glyph
becomes; this one pins the *atlas index* -- the `tileidx` half of C's
`map_glyphinfo()` (ui/web/tiles.py).  The numbers are the tile art's own
(``win/share/monsters.txt``, ``objects.txt``, ``other.txt``, packed in
that order by ``util/tile2bmp``), so the assertions are checkable
against the three files without running NetHack:

    grep '^# tile 532 ' NetHack/win/share/monsters.txt    # human,male
    grep '^# tile 38 '  NetHack/win/share/other.txt       # grave

and the block sizes (789 / 483 / 243) are those files' tile counts.
The constants that can only be read off the C headers (``TILE_SIZE`` =
16 from win/share/tile.h, ``TILES_PER_ROW`` = 40 from
include/tile2x11.h) are pinned the same way.

The second half drives the server itself -- the frame JSON, the key map,
the questions (C's getobj / getdir, the shared ui/prompts.py) and one
round trip over a real socket -- because the web port is an "imperative
shell" just as the console is: the whole path worldgen -> step ->
events -> frame has to run, not only its pieces.

SCOPE: the first half is arithmetic over NetHack's own art files and
headers, so every number in it can be settled from `../NetHack`.  The
second half is the port's own shell; C's only contribution to it is
invent.c's getobj (1919-2073: the "What do you want to <verb>?"
question, its " [%s or ?*]" hint and its "[*]", "You don't have that
object.", silly_thing(), Never_mind, HANDS_SYM) and cmd.c's getdir
(3966-4118: "In what direction?"), plus the command table's keys.
Frame JSON, the HTML / JS / CSS, the atlas image and the HTTP surface
have no C counterpart and are pinned here as port behaviour, not as C.
"""

import base64
import json
import pickle
import random
import threading
from http.client import HTTPConnection
from http.server import HTTPServer
from typing import Iterator, List, Tuple

import pytest

from core import display
from core.commands import (
    KickCommand,
    ListCommand,
    MoveCommand,
    OfferCommand,
    PayCommand,
    PickupCommand,
    PrayCommand,
    RideCommand,
    SearchCommand,
    StairsCommand,
    SwapCommand,
    TakeOffAllCommand,
    TalkCommand,
    TwoWeaponCommand,
    WaitCommand,
)
from core.glyph import GLYPH_NOTHING, GLYPH_UNEXPLORED, Cmap, cmap_to_glyph
from core.monst import MONS, PM_BAT, PM_GOBLIN, PM_HUMAN
from core.objects import ObjClass, ObjType
from core.types import (
    Direction,
    Item,
    ObjectType,
    PotionType,
    ScrollType,
    SpellType,
    WandType,
)
from core.save import SAVE_VERSION, SaveGame
from core.worldgen import DEFAULT_DEPTH, DEMO, MKLEV, new_world
from core.vision import can_see
from core.worn import W_ARMOR
from conftest import equip, make_hero, make_map, make_monster, make_world
from ui import prompts
from ui.web import server, tile_data, tiles


def _demo_world():
    """The pinned demo cave (the seed every earlier wave was recorded
    on), with its lit floor and its goblins / orcs / bats."""
    return new_world(random.Random(42), generator=DEMO)


# ============================================================
# The atlas layout
# ============================================================


def test_the_atlas_is_net_hacks_tile_bitmap():
    """16x16 tiles, 40 to the row, 1515 of them: tile.h's TILE_X,
    tile2x11.h's TILES_PER_ROW, and the three art blocks' total."""
    assert tiles.TILE_SIZE == 16
    assert tiles.TILES_PER_ROW == 40
    assert tiles.TILE_COUNT == 1515
    assert tiles.TILE_COUNT == (
        tile_data.MONSTER_TILES + tile_data.OBJECT_TILES + tile_data.OTHER_TILES
    )


def test_the_blocks_are_in_tile2bmp_packing_order():
    """Monsters, then objects, then the terrain -- the order tile2bmp
    writes the atlas in, which is what makes an index arithmetic
    instead of a lookup table."""
    assert tile_data.MONSTER_TILES == 789
    assert tile_data.OBJECT_TILES == 483
    assert tile_data.OTHER_TILES == 243
    assert tiles.OBJECT_BASE == 789
    assert tiles.OTHER_BASE == 789 + 483


def test_a_tile_is_read_back_the_way_winmap_blits_it():
    """The source rectangle of a tile: src_x = (tile % TILES_PER_ROW) *
    tile_width and src_y = (tile / TILES_PER_ROW) * tile_height
    (win/X11/winmap.c 1570-1571)."""
    assert tiles.tile_rect(0) == (0, 0)
    assert tiles.tile_rect(39) == (39, 0)
    assert tiles.tile_rect(40) == (0, 1)
    assert tiles.tile_rect(1272) == (32, 31)  # the first terrain tile


def test_the_object_block_is_one_generic_tile_per_class():
    """The art's 'weapon / generic weapon' .. 'venom / generic venom'
    block, numbered by class index (objects.txt tiles 0..17) -- the
    granularity of pyhack's object glyphs."""
    assert tiles.CLASS_TILES[0] == tiles.OBJECT_BASE  # "strange object"
    assert tiles.CLASS_TILES[ObjClass.WEAPON] == tiles.OBJECT_BASE + 2
    assert tiles.CLASS_TILES[ObjClass.VENOM] == tiles.OBJECT_BASE + 17
    assert len(tiles.CLASS_TILES) == 18  # core.glyph MAXOCLASSES


def test_the_terrain_tiles_follow_the_cmap_order():
    """other.txt is one tile per defsym.h cmap symbol for 0..32, then
    the five altars, then the rest shifted by four (grave is art tile
    38, the trapped chest 77)."""
    base = tiles.OTHER_BASE
    assert tiles.CMAP_TILES[Cmap.S_stone] == base
    assert tiles.CMAP_TILES[Cmap.S_vwall] == base + 1  # 'main walls vertical'
    assert tiles.CMAP_TILES[Cmap.S_room] == base + 19  # 'floor of a room'
    assert tiles.CMAP_TILES[Cmap.S_corr] == base + 22
    assert tiles.CMAP_TILES[Cmap.S_upstair] == base + 25
    # the altar: one cmap symbol, five art tiles, and cmap_to_glyph
    # (S_altar) is the *neutral* one (display.h 625)
    assert tiles.CMAP_TILES[Cmap.S_altar] == base + 35
    assert tile_data.ALTAR_LOCAL == 35
    # everything after the altar block is shifted by the four spares
    assert tiles.CMAP_TILES[Cmap.S_grave] == base + 38
    assert tiles.CMAP_TILES[Cmap.S_pit] == base + 63
    assert tiles.CMAP_TILES[Cmap.S_trapped_chest] == base + 77
    # 74 is the port's Cmap enum, S_stone..S_trapped_chest: defsym.h's
    # cmap A (0..32) + the one altar symbol + cmap B (34..73).  C's
    # MAXPCHARS is 88 -- the four beams (74..77) and cmap C (78..87,
    # S_digbeam..S_goodpos) follow, and the port gives them no glyph.
    assert len(tiles.CMAP_TILES) == 74


def test_the_nothing_markers_are_the_last_terrain_tiles():
    """C fills a fresh screen with GLYPH_UNEXPLORED and GLYPH_NOTHING
    (map_all_unexplored, win/X11/winmap.c 1172-1205), which are
    other.txt's own 'unexplored' (197) and 'nothing' (198) tiles."""
    assert tiles.UNEXPLORED_TILE == tiles.OTHER_BASE + 197
    assert tiles.NOTHING_TILE == tiles.OTHER_BASE + 198
    assert tiles.glyph_to_tile(GLYPH_UNEXPLORED) == tiles.UNEXPLORED_TILE
    assert tiles.glyph_to_tile(GLYPH_NOTHING) == tiles.NOTHING_TILE


def test_a_monster_pair_follows_its_mons_row():
    """Two art tiles per mons[] row, shifted by the pairs the art kept
    for monsters this build does not compile in: Cerberus
    (include/monsters.h 311-321, inside `#ifdef CHARON`, and CHARON is
    defined nowhere in the tree) after the hell hound, the beholder
    (monsters.h 367-377, inside `#if 0 /* not yet implemented */`) after
    the shocking sphere.  A spare pair pushes every later row two tiles
    along.  The values are the art's own indices."""
    assert tiles.monster_tiles(PM_GOBLIN) == (144, 145)  # 'goblin,male'
    assert tiles.monster_tiles(PM_BAT) == (256, 257)  # 'bat,male'
    assert tiles.monster_tiles(PM_HUMAN) == (532, 533)  # 'human,male'
    # a row that owns a spare pair: its own pair comes first, then the
    # spare one, so the next row starts two tiles later
    assert tiles.monster_tiles(26) == (52, 53)  # the hell hound
    assert tiles.monster_tiles(27) == (56, 57)  # past its 'Cerberus' pair
    # PORT MODEL: an index that is not a row has no art.  C is never
    # asked -- glyph_to_mon() answers the NUMMONS fencepost row
    # (display.h 775-793); the port keeps the block's last tile instead.
    assert tiles.monster_tiles(-1)[0] == tile_data.INVISIBLE_TILE
    assert tiles.monster_tiles(tile_data.NUMMONS)[0] == tile_data.INVISIBLE_TILE


def test_the_invisible_tile_closes_the_monster_block():
    """The art spends one last single tile on PM_INVISIBLE (tile 788,
    'invisible monster, nogender' -- the last entry of monsters.txt), so
    the block is the rows' pairs plus the spare pairs plus that one."""
    assert tile_data.INVISIBLE_TILE == tile_data.MONSTER_TILES - 1
    assert tile_data.INVISIBLE_TILE == (
        2 * tile_data.NUMMONS + 2 * len(tile_data.MON_EXTRA_PAIRS)
    )
    # the art's own count: 789 tiles = 394 pairs + the one nogender
    # tile, so 394 - 383 rows leaves exactly 11 spare pairs
    assert len(tile_data.MON_EXTRA_PAIRS) == 11


def test_a_monster_draws_its_species_tile():
    """C: mon_to_glyph() reads the row from monsndx(mtmp->data) and the
    entry from mtmp->female."""
    world = _demo_world()
    assert tiles.mon_to_tile(world.hero) == 532  # PM_HUMAN, male
    goblins = [m for m in world.actors.values() if m.name == "Goblin"]
    assert goblins, "the demo cave carries goblins"
    assert tiles.mon_to_tile(goblins[0]) == 144
    goblins[0].female = True
    assert tiles.mon_to_tile(goblins[0]) == 145


def test_a_flat_stat_monster_falls_back_to_the_invisible_tile():
    """PORT MODEL: a monster with no PerMonst row has no art to draw.
    C has no such state to draw -- mon_to_glyph() needs mon->data
    (display.h 554-556) and glyph_to_mon() answers the NUMMONS
    fencepost row (display.h 775-793), which owns no art either."""
    mon = make_monster("goblin")
    mon.mdata = None
    assert tiles.mon_to_tile(mon) == tile_data.INVISIBLE_TILE


def test_an_object_draws_its_class_tile():
    """PORT MODEL: one glyph -- and one tile -- per object class, which
    is as far as the port's glyph space goes.  C goes further:
    obj_to_glyph() (display.h 963-968) gives each otyp its own art tile,
    with statue / corpse / generic-class special cases, and the class's
    generic tile (objects.txt 0..17) is what obj_is_generic() falls back
    to."""
    scroll = Item(id="s", otype=None, name="scroll", oclass=ObjClass.SCROLL)
    assert tiles.obj_to_tile(scroll) == tiles.OBJECT_BASE + ObjClass.SCROLL
    # a hand-built item with no class draws the "strange object" tile,
    # as the class-0 glyph does
    strange = Item(id="s", otype=None, name="?", oclass=0)
    assert tiles.obj_to_tile(strange) == tiles.OBJECT_BASE


def test_a_remembered_square_becomes_its_terrain_tile():
    """The memory is what is drawn (core/display.py): a lit floor the
    hero has seen is the room tile, a square he has never seen is the
    unexplored tile."""
    world = _demo_world()
    display.docrt(world)
    seen = [
        (x, y)
        for y in range(world.map.height)
        for x in range(world.map.width)
        if world.map.tile_at((x, y)).glyph == cmap_to_glyph(Cmap.S_room)
    ]
    assert seen, "the demo cave's floor is lit and in sight"
    assert tiles.glyph_to_tile(world.map.tile_at(seen[0]).glyph) == (
        tiles.CMAP_TILES[Cmap.S_room]
    )
    # the unexplored half: a square the vision layer says the hero has
    # never looked at (the demo cave's far rock -- a border square can
    # be in sight, so the test asks rather than assumes)
    unseen = [
        (x, y)
        for y in range(world.map.height)
        for x in range(world.map.width)
        if not can_see(world, (x, y))
    ]
    assert unseen, "the seed-42 hero does not see the whole level"
    assert tiles.glyph_to_tile(world.map.tile_at(unseen[0]).glyph) == (
        tiles.UNEXPLORED_TILE
    )


# ============================================================
# The frame
# ============================================================


def test_the_frame_is_the_maps_size_and_a_tile_per_square():
    frame = server.view(_demo_world(), [])
    assert (frame["width"], frame["height"]) == (40, 20)
    assert len(frame["tiles"]) == 20
    assert all(len(row) == 40 for row in frame["tiles"])
    assert frame["tile_size"] == 16
    assert frame["tiles_per_row"] == 40
    flat = [tile for row in frame["tiles"] for tile in row]
    assert all(0 <= tile < tile_data.TILE_COUNT for tile in flat)


def test_the_hero_is_drawn_on_its_own_square():
    world = _demo_world()
    frame = server.view(world, [])
    x, y = world.hero.pos
    assert frame["tiles"][y][x] == tiles.mon_to_tile(world.hero)


def test_a_visible_monster_floats_above_the_memory():
    """A monster is never part of Tile.glyph (it is overlaid live), but
    its species tile is what the square shows while it is in sight --
    and only then."""
    goblin = make_monster("goblin", pos=(3, 2), mdata=MONS[PM_GOBLIN])
    world = make_world(map=make_map(), hero=make_hero(pos=(2, 2)), monsters=(goblin,))
    assert server.view(world, [])["tiles"][2][3] == 144  # goblin, male
    world.hero.blind = 99
    assert server.view(world, [])["tiles"][2][3] != 144


def test_the_status_and_the_pack_come_from_the_core():
    world = _demo_world()
    frame = server.view(world, ["You feel fine."])
    hero = frame["hero"]
    assert (hero["hp"], hero["max_hp"]) == (world.hero.hp, world.hero.max_hp)
    assert hero["ac"] == 5  # the chain mail, core.worn.uac
    assert hero["weapon"] == "short sword"
    assert frame["messages"] == ["You feel fine."]
    assert any("short sword" in line for line in frame["inventory"])


def test_the_log_keeps_the_last_ten_lines():
    frame = server.view(_demo_world(), [f"line {i}" for i in range(25)])
    assert frame["messages"] == [f"line {i}" for i in range(15, 25)]


def test_the_two_status_lines_come_from_botl():
    """C's two tty status lines (botl.c do_statusline1 / do_statusline2
    -- the same two ui/console.py paints under the map) ride in the
    frame, so the page can show what the console shows."""
    from core import botl

    world = _demo_world()
    frame = server.view(world, [])
    assert frame["statusline1"] == botl.do_statusline1(world)
    assert frame["statusline2"] == botl.do_statusline2(world)
    # the first line is the hero's name and rank, the second the level
    # and the hitpoints (botl.c 47-250)
    assert " the " in frame["statusline1"]
    assert "St:" in frame["statusline1"]
    assert "HP:" in frame["statusline2"]


def test_the_client_types_the_extended_commands_one_key_at_a_time():
    """The browser reads one keystroke per keydown, so the '#kick' token
    command_for_key looks for never arrives from the keyboard: game.js
    accumulates the '#' sequence client-side (EXTCMD / extcmdKey) and
    POSTs the completed name.  Pinned here because the server side of
    the token cannot be exercised from the keyboard at all."""
    script = (server.ASSETS / "game.js").read_text(encoding="utf-8")
    assert "#kick" in script  # the EXTCMD table knows the names
    assert "extcmdBuffer" in script  # the sequence being typed
    assert "extcmdKey" in script  # the accumulator the keydown calls
    # and the page carries the status lines the frame now sends
    page = (server.ASSETS / "index.html").read_text(encoding="utf-8")
    assert 'id="statuslines"' in page


# ============================================================
# Keys -> commands
# ============================================================


@pytest.mark.parametrize(
    "key, expected",
    [
        ("h", MoveCommand(-1, 0)),
        ("j", MoveCommand(0, 1)),
        ("k", MoveCommand(0, -1)),
        ("l", MoveCommand(1, 0)),
        ("y", MoveCommand(-1, -1)),
        ("u", MoveCommand(1, -1)),
        ("b", MoveCommand(-1, 1)),
        ("n", MoveCommand(1, 1)),
        ("ArrowLeft", MoveCommand(-1, 0)),
        ("ArrowDown", MoveCommand(0, 1)),
        ("g", PickupCommand()),
        ("s", SearchCommand()),
        (">", StairsCommand(up=False)),
        ("<", StairsCommand(up=True)),
        (".", WaitCommand()),
        ("Enter", WaitCommand()),
        ("i", ListCommand("i")),
        (")", ListCommand(")")),
        ("*", ListCommand("*")),
        ("$", ListCommand("$")),
        # the console's one-key commands (C: dopay, doddoremarm,
        # #twoweapon, doswapweapon)
        ("p", PayCommand()),
        ("A", TakeOffAllCommand()),
        ("X", TwoWeaponCommand()),
        ("x", SwapCommand()),
    ],
)
def test_the_key_map(key, expected):
    """The port's key map.  Only the letters C itself binds are C's: 'p'
    pay (cmd.c 1801), 'i' inventory (1746), 's' search (1852), '>' / '<'
    down / up stairs (1709 / 1923), '.' wait (1936), 'A' takeoffall
    (1894), 'X' twoweapon (1919), 'x' swap (1890).  'g' is not pickup in
    C -- ',' is (1805), 'g' is the "rush" prefix (1845) -- and the arrow
    keys are the front-end's; those rows are the port's own choice, and a
    player who rebinds C's keys moves all of them anyway."""
    assert server.command_for_key(key) == expected


def test_an_unbound_key_is_not_a_turn():
    """None, not a wait: a mistyped key redraws the same frame.  The
    '#' extended commands (C: doextcmd(), cmd.c 455/1675) ARE wired up
    now: '#pray' / '#offer' / '#talk' are one-stroke commands, and
    '#kick' / '#loot' return None here because their question is the
    shared ladder's (prompts.ask -- the direction question opens,
    Game.reply answers it)."""
    for key in ("Y", "zz", "", "F5", "Escape", "#kick", "#loot"):
        assert server.command_for_key(key) is None


def test_the_extended_commands_reach_the_web_port():
    """The C extended commands (do_extcmd) work in the browser too:
    #pray / #offer / #talk are one-stroke commands, and #kick opens the
    shared DIRECTION question (its answer is a KickCommand -- the same
    ladder the console's '#kick' runs)."""
    assert server.command_for_key("#pray") == PrayCommand()
    assert server.command_for_key("#offer") == OfferCommand()
    assert server.command_for_key("#talk") == TalkCommand()
    # '#kick' is prompts.ask's row (like '#loot'): the DIRECTION
    # question the shared ladder answers with a KickCommand
    q = prompts.ask("#kick")
    assert q is not None and q.want == prompts.DIRECTION
    outcome = prompts.reply(make_world(), q, "l")
    assert outcome.command == KickCommand(1, 0)
    # and through a real Game: one POST opens the question, the next
    # kicks (the turn is spent)
    game = server.Game(DEMO)
    turn = game.world.turn
    frame = game.apply("#kick")
    assert game.world.turn == turn
    assert frame["prompt"]["kind"] == prompts.DIRECTION
    frame = game.apply("l")
    assert game.world.turn == turn + 1
    assert frame["prompt"] is None


def test_the_ride_command_reaches_the_web_port():
    """C: '#ride' -> doride (src/steed.c 177-193; the Wave 212 binding):
    the shared DIRECTION question answers with a RideCommand, and the
    server's key table leaves it to prompts.ask (the '#kick' spelling)."""
    assert server.command_for_key("#ride") is None
    q = prompts.ask("#ride")
    assert q is not None and q.want == prompts.DIRECTION
    assert prompts.reply(make_world(), q, "l").command == RideCommand(1, 0)
    game = server.Game(DEMO)
    frame = game.apply("#ride")
    assert frame["prompt"]["kind"] == prompts.DIRECTION


# ============================================================
# The questions (C: getobj / getdir, ui/prompts.py)
# ============================================================


def _kit_items() -> List[Item]:
    """One item per class, letters a..g -- the console keymap's kit
    (tests/test_console.py) rebuilt for the round trips: a wearable, a
    wand, a potion, a scroll, a weapon, a food and a book of healing
    (a self spell, so casting it needs no direction).  Every piece is
    marked SEEN up close (Item.dknown, C: observe_object): the phase C
    message routing (PLAN-INVENT.md item 4) renders real-otyp items
    through objnam, and an undiscovered object is its bare class word
    or description -- the prompt labels and the wear line below quote
    C's names."""
    return [
        Item(
            id="cloak",
            otype=ObjectType.ARMOR,
            otyp=ObjType.LEATHER_CLOAK.value,
            name="leather cloak",
            oclass=ObjClass.ARMOR.value,
            invlet="a",
            dknown=True,
        ),
        Item(
            id="wand",
            otype=ObjectType.WAND,
            name="wand of cold",
            oclass=ObjClass.WAND.value,
            wand_type=WandType.COLD,
            spe=3,
            invlet="b",
        ),
        Item(
            id="potion",
            otype=ObjectType.POTION,
            name="healing potion",
            oclass=ObjClass.POTION.value,
            potion_type=PotionType.HEALING,
            invlet="c",
        ),
        Item(
            id="scroll",
            otype=ObjectType.SCROLL,
            name="blank paper",
            oclass=ObjClass.SCROLL.value,
            scroll_type=ScrollType.BLANK_PAPER,
            invlet="d",
        ),
        Item(
            id="dagger",
            otype=ObjectType.WEAPON,
            otyp=ObjType.DAGGER.value,
            name="dagger",
            oclass=ObjClass.WEAPON.value,
            invlet="e",
            dknown=True,
        ),
        Item(
            id="apple",
            otype=ObjectType.FOOD,
            otyp=ObjType.APPLE.value,
            name="apple",
            oclass=ObjClass.FOOD.value,
            invlet="f",
            dknown=True,
        ),
        Item(
            id="book",
            otype=ObjectType.BOOK,
            name="book of healing",
            oclass=ObjClass.SPBOOK.value,
            spell_type=SpellType.HEALING,
            invlet="g",
        ),
    ]


def _game_with(items: List[Item]) -> server.Game:
    """A game whose hero carries exactly `items`.

    The ``Game`` owns the three things a round trip needs (the rng, the
    log, the question); the world is the test's, so the pack is known
    letter by letter.
    """
    game = server.Game(DEMO)
    world = make_world()
    for item in items:
        equip(world, world.hero, item)
    game.world = world
    return game


def _kit_game() -> server.Game:
    """The game with the whole kit in the pack."""
    return _game_with(_kit_items())


def test_the_question_keys_are_the_console_s_item_commands():
    """Every `command letter + item` of the console's command ladder
    opens C's getobj question here, and 'c' (C's close, cmd.c 1701) opens
    getdir with no getobj in front of it -- lock.c 974.  C's cast key is
    'Z' (cmd.c 1695), not 'c'."""
    # 'a' joined the ladder with PLAN-KICK.md phase B (C's apply,
    # doapply -> pick_lock, src/lock.c -- the lock tools only)
    for key in "wWtTdqrezZQa":
        assert prompts.ask(key) is not None, key
    assert prompts.ask("c") == prompts.Question(key="c", want=prompts.DIRECTION)
    # the keys that are commands of their own ask nothing
    for key in ("h", "g", ">", ".", "i", "p", "A", "X", "x", "Y"):
        assert prompts.ask(key) is None, key


def test_the_wear_key_asks_which_item():
    """C: 'W' -> dowear -> getobj("wear", wear_ok): the question is
    built as "What do you want to wear?" (invent.c 1919) plus
    " [%s or ?*]" over the letters the filter allows (1931-1934), so it
    lists the wearable objects only (the cloak -- equip_ok excludes the
    other classes), and asking it costs no turn."""
    game = _kit_game()
    frame = game.apply("W")
    prompt = frame["prompt"]
    assert prompt is not None
    assert prompt["kind"] == prompts.ITEM
    assert prompt["text"] == "What do you want to wear? [a or ?*]"
    assert prompt["choices"] == [{"key": "a", "label": "a - leather cloak"}]
    assert game.world.turn == 0
    # and the question is still open: the next key is its answer
    assert game.state()["prompt"] == prompt


def test_the_wear_answer_wears_the_item():
    """The answer completes the command: one turn, the slot set, and
    C's on_msg line in the log."""
    game = _kit_game()
    game.apply("W")
    frame = game.apply("a")
    assert frame["prompt"] is None
    assert game.world.turn == 1
    assert game.world.items["cloak"].owornmask & W_ARMOR
    assert "You are now wearing the leather cloak." in game.log


def test_a_prompt_with_nothing_suggested_lists_the_whole_pack():
    """C: getobj prints "[*]" when no object is suggested and its `*`
    menu lists the pack (invent.c 1931-1934); with no menu here, the
    pack's letters go in the brackets -- so the question is never a dead
    end, even when every answer will be refused."""
    dagger = Item(
        id="dagger",
        otype=ObjectType.WEAPON,
        otyp=ObjType.DAGGER.value,
        name="dagger",
        oclass=ObjClass.WEAPON.value,
        invlet="e",
    )
    game = _game_with([dagger])
    frame = game.apply("W")
    assert frame["prompt"]["text"] == "What do you want to wear? [e or ?*]"
    assert frame["prompt"]["choices"] == [{"key": "e", "label": "e - dagger"}]
    # and the answer is C's refusal, not a crash -- and C's wear
    # refusal is ECMD_OK: no turn is spent (do_wear.c 2225-2226)
    frame = game.apply("e")
    assert frame["prompt"] is None
    assert game.world.turn == 0
    assert "You cannot wear that!" in game.log


def test_the_blessed_fire_scroll_asks_the_coordinate_on_the_page():
    """C: the blessed scroll of fire asks getpos for the explosion
    centre after getobj chose the scroll (read.c 1898-1906) -- the web
    port asks the same COORD question the console asks
    (ui.prompts.coordinate_question) and runs the ReadCommand with the
    answer (the prompt line is core.scrolls.scroll_coord_prompt's)."""
    scr = Item(
        id="fire",
        otype=ObjectType.SCROLL,
        name="scroll of fire",
        oclass=ObjClass.SCROLL.value,
        scroll_type=ScrollType.FIRE,
        blessed=True,
        invlet="a",
    )
    game = _game_with([scr])
    frame = game.apply("r")
    assert frame["prompt"]["kind"] == prompts.ITEM
    frame = game.apply("a")
    assert frame["prompt"]["kind"] == prompts.COORD
    assert "Where do you want to center the explosion?" in game.log
    assert "(For instructions type a '?')" in game.log
    # "." picks the cursor square -- the hero's own
    frame = game.apply(".")
    assert frame["prompt"] is None
    assert game.world.turn == 1


def test_the_genocide_scroll_asks_the_species_prompt_on_the_page():
    """C: do_genocide's getlin (read.c 2855) -- after getobj chose the
    scroll, the web port asks the shared TEXT question (the prompt line
    is core.scrolls.genocide_prompt's) and runs the ReadCommand with
    the typed line as its ``answer``."""
    scr = Item(
        id="geno",
        otype=ObjectType.SCROLL,
        name="scroll of genocide",
        oclass=ObjClass.SCROLL.value,
        scroll_type=ScrollType.GENOCIDE,
        invlet="a",
    )
    game = _game_with([scr])
    frame = game.apply("r")
    assert frame["prompt"]["kind"] == prompts.ITEM
    frame = game.apply("a")
    assert frame["prompt"]["kind"] == prompts.TEXT
    assert frame["prompt"]["text"] == "What type of monster do you want to genocide?"
    assert game.world.turn == 0
    frame = game.apply("giant ant")
    assert frame["prompt"] is None
    assert game.world.turn == 1
    assert "Wiped out all giant ants." in game.log


def test_the_blessed_genocide_scroll_asks_the_class_prompt_on_the_page():
    """C: do_class_genocide's getlin (read.c 2652) -- the blessed
    scroll asks the class prompt, not the species prompt."""
    scr = Item(
        id="geno",
        otype=ObjectType.SCROLL,
        name="scroll of genocide",
        oclass=ObjClass.SCROLL.value,
        scroll_type=ScrollType.GENOCIDE,
        blessed=True,
        invlet="a",
    )
    game = _game_with([scr])
    frame = game.apply("r")
    frame = game.apply("a")
    assert frame["prompt"]["kind"] == prompts.TEXT
    assert frame["prompt"]["text"] == "What class of monsters do you want to genocide?"
    frame = game.apply("k")
    assert frame["prompt"] is None
    assert "Wiped out all kobolds." in game.log


def test_zap_asks_the_item_and_then_the_direction():
    """C: dozap -> getobj("zap", zap_ok) -> getdir (zap.c 2652-2667).
    Two questions, two round trips, and only then a turn: the wand's
    charge is spent and the beam is fired."""
    game = _kit_game()
    frame = game.apply("z")
    assert frame["prompt"]["kind"] == prompts.ITEM
    assert [c["key"] for c in frame["prompt"]["choices"]] == ["b"]
    frame = game.apply("b")
    # H1b-2c-iv: the `z` ladder question carries the THROW want so the
    # < / > vertical keys are offered (C's plain getdir never sets u.dz
    # -- the reachability divergence in core.zap.zap_updown).
    assert frame["prompt"]["kind"] == prompts.THROW
    assert (
        frame["prompt"]["text"] == "In what direction? [y k u h l b j n, < up, > down]"
    )
    assert game.world.turn == 0
    frame = game.apply("l")  # the vi key for east (C: gc.Cmd.dirchars)
    assert frame["prompt"] is None
    assert game.world.turn == 1
    assert game.world.items["wand"].spe == 2  # one charge spent


def test_a_direction_answers_with_a_movement_key():
    """C: getdir asks for a movement keystroke; the arrows work too, and
    a diagonal has no arrow key (the port's buttons send the vi letter)."""
    assert prompts.DIRECTION_KEYS["l"] == Direction.E
    assert prompts.DIRECTION_KEYS["y"] == Direction.NW
    assert prompts.DIRECTION_KEYS["ArrowUp"] == Direction.N
    game = _kit_game()
    game.apply("z")
    game.apply("b")
    game.apply("ArrowRight")
    assert game.world.turn == 1


def test_zapping_something_that_is_not_a_wand_is_c_house_refusal():
    """A carried letter that was not suggested is still an answer (C:
    getobj takes any letter); obj_ok() then refuses it -- silly_thing()
    (invent.c 2071-2073) prints "That is a silly thing to %s."
    (decl.c 43) -- and nothing is spent."""
    game = _kit_game()
    game.apply("z")
    frame = game.apply("e")  # the dagger
    assert frame["prompt"] is None
    assert game.world.turn == 0
    assert "That is a silly thing to zap." in game.log


def test_an_unknown_letter_asks_again():
    """C: getobj's "You don't have that object." loop (invent.c
    2058-2062) -- the question stays open and no turn is spent."""
    game = _kit_game()
    first = game.apply("W")["prompt"]
    frame = game.apply("z")  # a letter nothing in the pack holds
    assert frame["prompt"] == first
    assert "You don't have that object." in game.log
    assert game.world.turn == 0


def test_escape_cancels_the_question():
    """C: ESC is a quitchar of both prompts -- Never_mind, no turn, and
    the map goes back to taking commands."""
    game = _kit_game()
    game.apply("W")
    frame = game.apply("Escape")
    assert frame["prompt"] is None
    assert game.world.turn == 0
    assert "Never mind." in game.log
    assert game.apply("l")["turn"] == 1  # a fresh command works again


def test_a_strange_direction_is_c_refusal():
    """C: getdir gives up on a key that is not a direction -- "What a
    strange direction!" and return 0 (cmd.c 4116-4119) -- which is also
    what keeps the command keys from leaking into a question ('Q' here
    is the quiver key, not a direction)."""
    game = _kit_game()
    game.apply("z")
    game.apply("b")
    frame = game.apply("Q")
    assert frame["prompt"] is None
    assert game.world.turn == 0
    assert "What a strange direction!" in game.log


def test_the_hands_entry_is_how_the_lone_w_unwields():
    """The console's lone `w` (unwield) and lone `Q` (empty the quiver)
    are C's HANDS_SYM entry of getobj, which the question offers first:
    HANDS_SYM is '-' (hack.h 577), and dowield / ready_weapon pass
    GETOBJ_PROMPT | GETOBJ_ALLOWCNT (wield.c 378, 537) exactly so that
    '-' comes back as &hands_obj (invent.c 1955-1958) -- wielding nothing
    and emptying the quiver are positive acts in C, not mimes."""
    game = _kit_game()
    frame = game.apply("w")
    assert frame["prompt"]["choices"][0] == {
        "key": prompts.HANDS_SYM,
        "label": "- - (bare hands)",
    }
    assert [c["key"] for c in frame["prompt"]["choices"]] == ["-", "e"]
    frame = game.apply(prompts.HANDS_SYM)
    assert frame["prompt"] is None
    assert game.world.turn == 1


def test_a_self_spell_asks_no_direction():
    """C: docast -> spelleffects asks a direction only for the beam
    spells; healing is cast at yourself, so one question is enough."""
    game = _kit_game()
    frame = game.apply("Z")
    assert [c["key"] for c in frame["prompt"]["choices"]] == ["g"]
    frame = game.apply("g")
    assert frame["prompt"] is None
    assert game.world.turn == 1


def test_a_throw_asks_the_third_axis():
    """C: dothrow's getdir also has up and down -- '<' / '>' here, C's
    own two keys (the pair getdir's prefix handling catches at cmd.c
    4213-4217: "You can't throw upward."), not the console's u / d
    (which are the vi keys for north-east and ... nothing)."""
    game = _kit_game()
    game.apply("t")
    frame = game.apply("e")  # the dagger
    keys = [c["key"] for c in frame["prompt"]["choices"]]
    assert frame["prompt"]["kind"] == prompts.THROW
    assert keys[:-2] == [row[0] for row in prompts.COMPASS]
    assert keys[-2:] == [prompts.THROW_UP, prompts.THROW_DOWN]
    frame = game.apply(prompts.THROW_DOWN)
    assert frame["prompt"] is None
    assert game.world.turn == 1


def test_a_question_over_a_closed_door_is_four_ways():
    """PORT MODEL of C's door step: doclose asks getdir (lock.c 974), and
    getdir takes all eight directions (plus up and down); a square with
    no door then answers "You see no door there." (lock.c 1014-1015).
    Narrowing the question to the four orthogonal keys is the port's, so
    a diagonal is never even offered.  The question is asked with an
    empty pack too -- in C as here, a direction needs no inventory."""
    game = _game_with([])
    frame = game.apply("c")
    assert frame["prompt"]["kind"] == prompts.DIRECTION
    assert [c["key"] for c in frame["prompt"]["choices"]] == ["k", "h", "l", "j"]


# ============================================================
# The game behind the server
# ============================================================


def test_a_move_steps_the_world_and_returns_a_new_frame():
    game = server.Game(DEMO)
    before = game.state()
    after = game.apply("l")
    assert after["turn"] == before["turn"] + 1


def test_an_unbound_key_costs_no_turn():
    game = server.Game(DEMO)
    turn = game.world.turn
    game.apply("Y")
    assert game.world.turn == turn
    assert game.state()["turn"] == turn


def _chest(game: server.Game, pos) -> Item:
    """A floor chest at ``pos`` (a real OBJECTS row, built like the
    test_pickup_loot fixtures) -- the ``#loot`` ladder's target.  The
    fixture's REAL weight is stamped on it (the house rule: an
    ordinary chest's loot is draw-free, but the capacity check reads
    owt)."""
    from core.objects import OBJECTS, ObjType
    from core.mkobj import coarse_otype, weight

    otyp = int(ObjType.CHEST)
    row = OBJECTS[otyp]
    it = Item(
        id="chest_0",
        otype=coarse_otype(otyp),
        name=row.name,
        otyp=otyp,
        oclass=int(row.oclass),
        dknown=True,
        pos=pos,
    )
    it.owt = weight(game.world, it)
    game.world.items[it.id] = it
    return it


def test_loot_opens_the_direction_then_the_action_question():
    """C: '#loot' -> doloot (src/pickup.c 2169; PLAN-PICKUP.md phase
    C): one POST opens C's getdir (the shared ladder's question), the
    next names the square, and the floor container there opens C's
    use_container menu -- "look / take out / put in", C's own menu
    letters.  No turn is spent until the action is answered."""
    game = server.Game(DEMO)
    turn = game.world.turn
    x, y = game.world.hero.pos
    _chest(game, (x + 1, y))
    frame = game.apply("#loot")
    assert game.world.turn == turn
    assert frame["prompt"]["kind"] == prompts.DIRECTION
    frame = game.apply("l")
    assert game.world.turn == turn
    assert frame["prompt"]["kind"] == prompts.ITEM
    assert frame["prompt"]["text"].startswith("What do you want to do with it?")
    assert [c["key"] for c in frame["prompt"]["choices"]] == ["l", "o", "i"]
    game.apply("l")
    # the look-inside arm spent the turn (the ECMD_TIME of
    # use_container) and the question is over
    assert game.state()["turn"] == turn + 1
    assert game.state()["prompt"] is None


def test_loot_on_an_empty_square_is_refused_and_costs_no_turn():
    """C: doloot_core answers the empty square itself (pickup.c 2339,
    "You have to be at a container to loot it.")."""
    game = server.Game(DEMO)
    turn = game.world.turn
    game.apply("#loot")
    frame = game.apply("h")  # west: no chest there
    assert game.world.turn == turn
    assert game.state()["prompt"] is None
    assert "You have to be at a container to loot it." in frame["messages"]


def test_nothing_is_applied_after_the_game_ended():
    """The console's loop stops at game over; step() has no case for a
    finished world, so the port refuses instead of stepping it."""
    game = server.Game(DEMO)
    game.world.over = True
    turn = game.world.turn
    game.apply("l")
    assert game.world.turn == turn


def test_a_listing_is_a_render_not_a_turn():
    """C: ddoinv and friends return ECMD_OK, so the pack is listed and
    the clock does not advance -- main.py's rule, kept here."""
    game = server.Game(DEMO)
    turn = game.world.turn
    frame = game.apply("i")
    assert game.world.turn == turn
    assert frame["listing"], "the listing came back in the frame"
    assert any("short sword" in line for line in frame["listing"])
    # a real command clears it again
    game.apply(".")
    assert game.state()["listing"] == []


def test_the_flags_pick_the_generator_and_the_port():
    generator, port, atlas, depth = server.parse_args(["--mklev", "--port", "1234"])
    assert generator == MKLEV
    assert port == 1234
    assert atlas is not None
    assert depth == DEFAULT_DEPTH
    assert server.parse_args([])[0] == DEMO


def test_the_depth_flag_picks_the_dungeon_depth():
    """--depth N is the same flag main.py takes (main.depth_arg), so the
    two front-ends cannot disagree about how deep the dungeon is."""
    assert server.parse_args(["--depth", "7"])[3] == 7
    assert server.parse_args([])[3] == DEFAULT_DEPTH


# ============================================================
# Over a real socket
# ============================================================


@pytest.fixture()
def web() -> Iterator[Tuple[str, int]]:
    """The server itself on an ephemeral port, without an atlas (the
    tiles are NetHack's build's, not the test suite's business)."""
    game = server.Game(DEMO)
    httpd = HTTPServer(("127.0.0.1", 0), server.make_handler(game, None))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield ("127.0.0.1", httpd.server_address[1])
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


@pytest.fixture()
def web_game() -> Iterator[Tuple[Tuple[str, int], server.Game]]:
    """The server plus its ``Game`` -- like ``web``, but the game is
    exposed so a pin can install state (e.g. a live occupation) the
    wire cannot reach."""
    game = server.Game(DEMO)
    httpd = HTTPServer(("127.0.0.1", 0), server.make_handler(game, None))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield (("127.0.0.1", httpd.server_address[1]), game)
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def _occupation_gen():
    """A live occupation generator, primed like a command turn would
    (the tests/test_save.py shape: one ``rng = yield`` round)."""

    def _rounds():
        yield []
        return []

    gen = _rounds()
    next(gen)
    return gen


def get(where: Tuple[str, int], path: str) -> Tuple[int, bytes]:
    connection = HTTPConnection(where[0], where[1], timeout=5)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def post(where: Tuple[str, int], path: str, body: bytes) -> Tuple[int, bytes]:
    connection = HTTPConnection(where[0], where[1], timeout=5)
    try:
        connection.request("POST", path, body, {"Content-Type": "application/json"})
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def test_get_state_serves_a_frame(web):
    status, body = get(web, "/api/state")
    assert status == 200
    frame = json.loads(body)
    assert (frame["width"], frame["height"]) == (40, 20)
    assert len(frame["tiles"]) == 20


def test_a_command_over_the_wire_advances_the_game(web):
    before = json.loads(get(web, "/api/state")[1])
    status, body = post(web, "/api/command", json.dumps({"key": "."}).encode())
    assert status == 200
    assert json.loads(body)["turn"] == before["turn"] + 1


def test_a_question_goes_over_the_wire(web):
    """One POST per keystroke: the first opens C's question (and costs
    no turn), the second answers it (and does)."""
    before = json.loads(get(web, "/api/state")[1])
    status, body = post(web, "/api/command", json.dumps({"key": "W"}).encode())
    frame = json.loads(body)
    assert status == 200
    assert frame["prompt"]["kind"] == prompts.ITEM
    assert frame["prompt"]["text"].startswith("What do you want to wear?")
    assert frame["turn"] == before["turn"]
    letter = frame["prompt"]["choices"][0]["key"]
    status, body = post(web, "/api/command", json.dumps({"key": letter}).encode())
    frame = json.loads(body)
    assert frame["prompt"] is None
    assert frame["turn"] == before["turn"] + 1
    assert any("You are now wearing" in line for line in frame["messages"])


def test_a_bad_command_body_is_a_400(web):
    status, body = post(web, "/api/command", b"not json at all")
    assert status == 400
    assert "error" in json.loads(body)


def test_the_page_and_its_assets_are_served(web):
    """The page is the canvas *host*: game.js creates the canvas."""
    status, page = get(web, "/")
    assert status == 200
    assert b"game.js" in page
    assert b'id="screen"' in page
    assert b'id="prompt"' in page  # where the question is drawn
    status, script = get(web, "/game.js")
    assert status == 200 and b"drawImage" in script
    assert b"renderPrompt" in script
    assert b"extcmdKey" in script  # the '#' sequence accumulator
    assert b"statusline1" in script  # the two botl.c status lines
    status, css = get(web, "/style.css")
    assert status == 200 and b"canvas" in css
    assert b"#prompt button" in css


def test_without_an_atlas_the_bitmap_endpoint_explains_itself(web):
    status, body = get(web, "/nhtiles.bmp")
    assert status == 404
    assert b"nhtiles.bmp" in body


def test_an_unknown_path_is_a_404(web):
    assert get(web, "/nope")[0] == 404
    assert post(web, "/nope", b"{}")[0] == 404


# ============================================================
# '#teleport' over the page (C: dotele, src/teleport.c 1033-1162;
# PLAN-ITEMS phase P)
# ============================================================


def _trap_on(game: server.Game) -> None:
    """A seen level-teleporter trap under the hero (the demo's square)
    -- C 1046-1053's "Trigger it?" y_n only opens on a trap the hero
    has already seen (dotele's tseen gate)."""
    from core.types import TrapType
    from conftest import make_trap

    trap = make_trap(TrapType.LEVEL_TELEPORTER, pos=game.world.hero.pos)
    trap.seen = True
    game.world.traps["trap_0"] = trap


def test_the_plain_teleport_over_the_page_runs_as_is():
    """No trap, no intrinsic: C's dotele plain path (1033-1162) is one
    keystroke -- the command runs with no answer, no question."""
    game = server.Game(DEMO)
    frame = game.apply("#teleport")
    assert game.state()["prompt"] is None
    assert frame["prompt"] is None


def test_the_level_teleporter_trap_asks_trigger_it_then_destroys_it():
    """C 1046-1053: the seen level teleporter's "There is a level
    teleporter here. Trigger it?" y_n opens first; 'y' runs
    level_tele_trap (C 1537-1571: the step-on line, the trap gone) and
    'n' falls through to the horizontal teleport -- C's own answer.
    The two arms are told apart by the TRAP: 'n' leaves it on the floor
    (the fall-through is the plain teleport), 'y' destroys it inside
    level_tele_trap -- so the test pins the trigger DIRECTION, not just
    that a command ran."""
    game = server.Game(DEMO)
    _trap_on(game)
    frame = game.apply("#teleport")
    assert frame["prompt"]["kind"] == prompts.YN
    assert "level teleporter" in frame["prompt"]["text"]
    # the 'n' arm: trigger=False falls through to tele(); the trap
    # SURVIVES (C's fall-through does not touch it)
    turn = game.world.turn
    game.reply("n")
    assert game.state()["prompt"] is None
    assert game.world.turn == turn + 1
    assert "trap_0" in game.world.traps
    assert "You step onto a level teleport trap!" not in game.log
    # the 'y' arm on the same trap: the step-on line, the trap destroyed
    # inside level_tele_trap
    game.apply("#teleport")
    game.reply("y")
    assert game.state()["prompt"] is None
    assert "You step onto a level teleport trap!" in game.log
    assert "trap_0" not in game.world.traps


def test_the_teleport_control_hero_gets_the_getlin_line():
    """C 1190-1291: a Teleport_control hero's '#teleport' opens the
    shared TEXT question with C's getlin prompt; the typed line rides
    the command's destination."""
    from core.objects import Prop
    from core.types import you

    game = server.Game(DEMO)
    you(game.world.hero).intrinsics.add(Prop.TELEPORT_CONTROL)
    frame = game.apply("#teleport")
    assert frame["prompt"]["kind"] == prompts.TEXT
    assert frame["prompt"]["text"] == "To what level do you want to teleport?"
    game.reply("3")
    assert game.state()["prompt"] is None


def test_the_teleport_getlin_esc_is_never_mind():
    """C 1211: ESC at the getlin prompt is C's quitchar -- "Never
    mind.", no command, no turn."""
    from core.objects import Prop
    from core.types import you

    game = server.Game(DEMO)
    you(game.world.hero).intrinsics.add(Prop.TELEPORT_CONTROL)
    game.apply("#teleport")
    turn = game.world.turn
    # C's quitchar (CANCEL), the key game.js sends on ESC
    game.reply(prompts.CANCEL)
    assert game.state()["prompt"] is None
    assert game.world.turn == turn


# ============================================================
# The save / load routes (PLAN-SAVE-RESTORE phase C)
# ============================================================


def test_save_then_load_restores_the_saved_turn_over_the_wire(web):
    """Pin: POST /api/save returns a base64 blob; POST /api/load
    restores the saved turn (the browser keeps the bytes)."""
    post(web, "/api/command", json.dumps({"key": "."}).encode())
    post(web, "/api/command", json.dumps({"key": "."}).encode())
    saved = json.loads(get(web, "/api/state")[1])
    status, body = post(web, "/api/save", b"")
    assert status == 200
    payload = json.loads(body)
    assert "error" not in payload
    assert isinstance(payload["blob"], str)
    # advance further, then load the saved blob back
    post(web, "/api/command", json.dumps({"key": "."}).encode())
    post(web, "/api/command", json.dumps({"key": "."}).encode())
    status, body = post(
        web, "/api/load", json.dumps({"blob": payload["blob"]}).encode()
    )
    assert status == 200
    assert json.loads(body)["turn"] == saved["turn"]


def test_save_while_an_occupation_is_live_is_a_409_without_blob(web_game):
    """Pin: a refused save answers 409 with the message and NO blob."""
    from core.occupation import start_occupation

    where, game = web_game
    start_occupation(game.world, _occupation_gen(), "eating the food ration")
    status, body = post(where, "/api/save", b"")
    assert status == 409
    payload = json.loads(body)
    assert payload == {
        "error": "You cannot save the game while you are eating the food ration."
    }
    assert "blob" not in payload


def test_a_bad_load_leaves_the_game_alone(web):
    """Pin: a garbage blob is a 400 with an error and the turn is
    unchanged."""
    before = json.loads(get(web, "/api/state")[1])
    status, body = post(web, "/api/load", json.dumps({"blob": "aGVsbG8="}).encode())
    assert status == 400
    assert "error" in json.loads(body)
    assert "blob" not in json.loads(body)
    assert json.loads(get(web, "/api/state")[1])["turn"] == before["turn"]


def test_a_malformed_load_body_is_a_400(web):
    """Pin: a load body that is not a {blob: ...} JSON object is a 400."""
    status, body = post(web, "/api/load", b"not json at all")
    assert status == 400
    assert "error" in json.loads(body)


def test_a_version_mismatched_load_leaves_the_game_alone(web):
    """Pin: a blob whose SaveGame.version was bumped is a 400 and the
    turn is unchanged (restore_game refuses it before replacing)."""
    game = server.Game(DEMO)
    blob = pickle.dumps(
        SaveGame(version=SAVE_VERSION + 1, world=game.world, rng=game.rng)
    )
    before = json.loads(get(web, "/api/state")[1])
    status, body = post(
        web,
        "/api/load",
        json.dumps({"blob": base64.b64encode(blob).decode("ascii")}).encode(),
    )
    assert status == 400
    assert "error" in json.loads(body)
    assert json.loads(get(web, "/api/state")[1])["turn"] == before["turn"]
