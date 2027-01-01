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
    ApplyCommand,
    CastCommand,
    CloseCommand,
    ContainerCommand,
    DropCommand,
    EatCommand,
    FireCommand,
    KickCommand,
    ListCommand,
    MoveCommand,
    OfferCommand,
    PayCommand,
    PickupCommand,
    PrayCommand,
    QuaffCommand,
    QuiverCommand,
    ReadCommand,
    RideCommand,
    SearchCommand,
    StairsCommand,
    SwapCommand,
    TakeOffAllCommand,
    TakeOffCommand,
    TalkCommand,
    TeleportCommand,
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
    you,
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
    # The square is DARK (Tile.lit False): it is only IN_SIGHT
    # (PLAN-LIGHT phase B2) through TEMP_LIT -- a lamp lying on the
    # hero's square lights it at range 4 (the circle offset for
    # (3, 2), two rows and three columns away, is 3, not 2), and the
    # docrt() redraw that records the item runs on every render.
    # Both halves stay honest: the item shows while visible; after
    # the pickup the square is seen again (still TEMP_LIT) and
    # back_to_glyph answers the dark floor (S_stone) as blank.  (A
    # permanent Tile.lit would turn the pickup half '.' -- the
    # memory of the lit floor -- not ' '.)
    from core.light import LS_OBJECT, new_light_core

    w.items["lamp_0"] = Item(
        id="lamp_0",
        otype=ObjectType.TOOL,
        name="oil lamp",
        pos=w.hero.pos,
    )
    new_light_core(w, w.hero.pos[0], w.hero.pos[1], 4, LS_OBJECT, "lamp_0")
    w.map.tiles[2][3].lit = False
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
    """The status line is C's (botl.c do_statusline2): the Pw field
    reads ``Pw:uen(uenmax)`` -- the demo hero's 7(8) -- between the HP
    and the AC columns."""
    w = make_world(hero=make_hero(uen=7, uenmax=8))
    out = render(w, [])
    assert "Pw:7(8)" in out
    assert "HP:25(25) Pw:7(8) AC:5" in out


def test_inventory_line_uses_the_stored_letters():
    """The UI half of the letter fix (PLAN-INVENT.md §2.2 defect 1):
    the line prints each item's own ``Item.invlet``, so a pickup shows
    up on a NEW letter instead of shifting every letter after it -- the
    old `a` + index scheme.

    The NAME half is C's since PLAN-INVENT.md item 4: the line is the
    xprname listing, so a real-otyp item renders through
    ``objnam.doname`` -- the starting kit is the hero's own known gear
    (worldgen._starting_kit's C newgame state), an ARMOR / WEAPON
    piece unidentified takes C's implicit-uncursed prefix (objnam.c
    1330-1350) and the worn tail rides the name -- while a hand-built
    (otyp 0) floor item keeps its stored name."""
    w = new_world(random.Random(42))
    line = _inventory_line(w)
    assert "[a: an uncursed short sword (wielded)]" in line
    assert "[b: an uncursed chain mail (being worn) *worn*]" in line
    before = {it.id: it.invlet for it in w.hero.inventory}
    # stand the hero on a floor item and pick it up
    item = next(it for it in w.items.values() if it.pos is not None)
    w.hero.pos = item.pos
    pickup(w, "player", None)
    assert {it.id: it.invlet for it in w.hero.inventory if it.id in before} == before
    # the picked floor item is a real-otyp demo-kit piece, so the line
    # renders its C doname too (the floor kit is undiscovered: the
    # ARMOR arm of xname reads the description word -- C's armor_name
    # with !nn, objnam.c 738-743)
    from core.objnam import doname

    assert f"[{item.invlet}: {doname(w, item)}]" in _inventory_line(w)


def test_read_command_quaff_key(monkeypatch):
    """C's key pair: lowercase q<letter> quaffs a carried potion, capital
    Q quits, and a bare `q` asks which one (C's getobj) -- an empty
    answer is Never_mind.  The letter is the item's own ``Item.invlet``
    (C: obj_to_let), not its index in the pack.

    A letter of another class is not refused by the keymap: C's obj_ok
    only decides which letters getobj *suggests*, so any carried letter
    is an answer and the core refuses it ("You don't have such a
    potion.") -- the same split ui/prompts.py gives the web port.
    """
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

    def press(*keys: str):
        """Script the keyboard: `keys` are the successive input() answers
        (a bare command key asks C's question, so it takes two)."""
        script = list(keys)

        def _input(prompt: str = "") -> str:
            assert script, f"unexpected input prompt: {prompt!r}"
            return script.pop(0)

        monkeypatch.setattr("builtins.input", _input)
        return read_command(w)

    assert press("qa") == QuaffCommand("p_0")
    assert press("qb") == QuaffCommand("s_0")  # the core refuses it
    assert isinstance(press("q", ""), WaitCommand)  # ESC: Never mind
    assert press("q", "a") == QuaffCommand("p_0")  # a bare q asks first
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
    # lit door squares: IN_SIGHT (PLAN-LIGHT phase B2) needs the door
    # itself lit before newsym records it -- the neighbour rule only
    # covers doors the hero cannot see through
    w.map.tiles[3][3] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.CLOSED, lit=True)
    w.map.tiles[3][4] = Tile(
        typ=TerrainType.DOOR, door_mask=DoorMask.ISOPEN, horizontal=True, lit=True
    )
    w.map.tiles[3][5] = Tile(typ=TerrainType.DOOR, door_mask=DoorMask.ISOPEN, lit=True)
    rows = _map_rows(render(w, []), w.map.height)
    assert rows[3][3] == "+"
    assert rows[3][4] == "|"
    assert rows[3][5] == "-"


def test_render_shows_a_secret_door_as_a_wall():
    """An undiscovered secret door is part of the wall: it wears the
    wall symbol of its orientation (C: wall_angle's SDOOR case).

    lit=True: the secret door stands in the wall ring of a lit room,
    which C lights (mklev.c 249-254), so it is IN_SIGHT and newsym
    records it (PLAN-LIGHT phase B2)."""
    w = make_world()
    w.map.tiles[3][3] = Tile(typ=TerrainType.SDOOR, door_mask=DoorMask.LOCKED, lit=True)
    w.map.tiles[3][4] = Tile(
        typ=TerrainType.SDOOR, door_mask=DoorMask.LOCKED, horizontal=True, lit=True
    )
    rows = _map_rows(render(w, []), w.map.height)
    assert rows[3][3] == "|"
    assert rows[3][4] == "-"


def test_render_shows_corridors_as_hash_and_lit_floor_as_dot():
    """C's map glyphs: a seen corridor is '#', a lit room floor is '.',
    an unlit one stays blank (PLAN-LIGHT phase B2: an unlit square is
    not IN_SIGHT, so newsym never records it)."""
    w = make_world()
    # lit corridor: IN_SIGHT (PLAN-LIGHT phase B2) needs the square lit
    # before newsym records it, and waslit then remembers it as lit.
    # (4, 4) is cleared explicitly: the default map is lit, so the
    # "unlit floor" half needs darkness on purpose.
    w.map.tiles[3][3] = Tile(typ=TerrainType.CORR, lit=True)
    w.map.tiles[3][4] = Tile(typ=TerrainType.ROOM, lit=True)
    w.map.tiles[4][4].lit = False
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
    # The hero is in a dark corridor on this seed (mklev lights rooms,
    # not corridors), so a dark CORR is not IN_SIGHT (PLAN-LIGHT phase
    # B2).  Stand the hero on a lit room square and recalc so the
    # corridor beside it IS in sight: the '#' assertions keep their
    # force, they just need a lit viewpoint.
    from core.vision import could_see, vision_recalc

    lit_rooms = [
        (x, y)
        for y in range(w.map.height)
        for x in range(w.map.width)
        if w.map.tiles[y][x].typ == TerrainType.ROOM and w.map.tiles[y][x].lit
    ]
    assert lit_rooms, "the mklev level has no lit room square"
    w.hero.pos = lit_rooms[0]
    vision_recalc(w)
    # Give the corridors in the hero's line of sight the light: a CORR
    # is not lit by mklev, so IN_SIGHT (PLAN-LIGHT phase B2) would
    # keep it blank; lighting just the could_see corridors makes the
    # '#' assertions test the glyph, not the darkness.
    for y in range(w.map.height):
        for x in range(w.map.width):
            if w.map.tiles[y][x].typ == TerrainType.CORR and could_see(w, (x, y)):
                w.map.tiles[y][x].lit = True
    vision_recalc(w)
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
    # C's capital 'I' (inventtype, cmd.c 1748) keeps its case (PLAN-
    # INVENT phase F): inventory_lines asks dotypeinv's class question
    # for it instead of listing the whole pack
    assert press("I") == ListCommand("I")


def test_inventory_lines_maps_each_key_to_the_formatter():
    """The UI half: LIST_KEYS -> core.invent's display group.  The
    console only decides which formatter answers, the core makes the
    text (the core has no window)."""
    w = new_world(random.Random(42))
    assert inventory_lines(w, "i") == invent.display_inventory(w.hero)
    assert inventory_lines(w, "[") == invent.display_inventory(w.hero, "[")
    assert inventory_lines(w, "*") == invent.display_in_use(w.hero)
    assert inventory_lines(w, "$") == [invent.doprgold(w.hero)]


def test_the_I_key_asks_the_class_question(monkeypatch):
    """C: 'I' -> dotypeinv (cmd.c 1748, invent.c 3872-4078): the console
    asks C's prompt over the collected class glyphs (collect_obj_classes,
    3929) and the CORE resolves the answer (the decision-7 split).  A
    single answer in the vocabulary lists straight away (C's "only one
    thing to itemize", 3979-3987 -- with no identification every item
    reads BUC-unknown, so 'X' rides and the vocabulary is never one
    glyph alone); ESC lists nothing (C's '\0' answer, 3975-3978)."""
    w = make_world()
    # the empty pack answers before the prompt (C 3890-3893)
    assert inventory_lines(w, "I") == ["You aren't carrying anything."]

    from core.invent import addinv

    addinv(
        w,
        "player",
        Item(
            id="sword_0",
            otype=ObjectType.WEAPON,
            name="elven sword",
            oclass=ObjClass.WEAPON.value,
        ),
    )
    addinv(
        w,
        "player",
        Item(
            id="mail_0",
            otype=ObjectType.ARMOR,
            name="plate mail",
            oclass=ObjClass.ARMOR.value,
        ),
    )
    # the vocabulary is the two class glyphs plus 'X' (the hand-built
    # items are BUC-unknown; no coins, so no 'U') -> the prompt asks.
    # C's yn_function reads the TYPED letter, case-sensitive (4005's
    # strchr("BUCXP", c))
    answers = iter(["X", "\x1b"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    assert inventory_lines(w, "I") == [
        "a - elven sword.",
        "b - plate mail.",
    ]
    # ESC lists nothing (C's clear-message-window arm)
    assert inventory_lines(w, "I") == []
    # a lowercase 'x' is NOT the BUC letter -- it re-asks (C's
    # yn_function loop) and ESC ends it
    answers = iter(["x", "\x1b"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    assert inventory_lines(w, "I") == []
    # a class glyph answers with the class listing (the i-list shape)
    answers = iter([")", "\x1b"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    assert inventory_lines(w, "I") == ["Weapons", "a - elven sword"]


def test_the_buc_letters_list_through_prinv():
    """The BUC letters ('BUCX') are dotypeinv's non-class answers
    (invent.c 3938-3947 / 4005-4006): the console lists them through
    the core's filter and the prinv message form (C's query_objlist
    menu has no port widget -- the prinv lines ARE the listing).  With
    no identification system every item reads BUC-unknown, so 'X' finds
    the whole pack and 'U' only the coins."""
    from core.invent import addinv, count_buc, tally_bucx

    w = make_world()
    addinv(
        w,
        "player",
        Item(
            id="gold_0",
            otype=ObjectType.COIN,
            name="gold piece",
            quan=5,
            oclass=ObjClass.COIN.value,
        ),
    )
    addinv(
        w,
        "player",
        Item(
            id="sword_0",
            otype=ObjectType.WEAPON,
            name="elven sword",
            oclass=ObjClass.WEAPON.value,
        ),
    )
    assert tally_bucx(w, w.hero).unknown == 1  # the sword only (gold is U)
    assert count_buc(w, w.hero, invent.BUC_UNCURSED) == 1
    # the core resolves; the console's listing is the prinv form
    assert inventory_lines(w, "X") == ["a - elven sword."]
    assert inventory_lines(w, "U") == ["$ - 5 gold pieces."]
    # a letter the pack holds nothing of answers C's refusal line --
    # the switch's before phrase (4020-4021, the "known to be blessed"
    # arm; C's line is C's own grammar)
    assert inventory_lines(w, "B") == ["You have no known to be blessed objects."]


def test_type_choices_offers_P_for_a_just_picked_item():
    """C 3946-3947: the traditional dotypeinv vocabulary adds 'P' only
    when tally_BUCX's jcnt is non-zero (a just-picked item in the pack,
    invent.c 3642-3643) -- the same filter dotypeinv's 'P' arm then
    reads back through this_type_only (3843-3844)."""
    from core.invent import addinv
    from ui.console import _type_choices

    w = make_world()
    addinv(
        w,
        "player",
        Item(
            id="sword_0",
            otype=ObjectType.WEAPON,
            name="elven sword",
            oclass=ObjClass.WEAPON.value,
        ),
    )
    assert "P" in _type_choices(w, w.hero)
    w.hero.inventory[0].pickup_prev = False
    assert "P" not in _type_choices(w, w.hero)


def test_read_command_keymap_table(monkeypatch):
    """PLAN-DROP.md decision 4: the keymap is C's, CASE-SENSITIVE in
    the first letter, and this table pins every binding in one place
    (the trap of §6: the x / c / Z reassignment moves in one commit,
    so a regression in any one of them fails here).  The PLAN-THROW.md
    phase B commit moved `t` to C's own throw key and talk to
    `#talk` (the §3.8 keymap commit) -- both bindings are pinned here,
    so the collision cannot come back.

    Movement is the arrows AND the vi keys -- WASD is retired (`w`
    wields, `d` drops, and a two-key WASD is a trap), and the vi set
    `h j k l y u b n` is the same one the web port binds.  The second
    letter (the
    item's inventory letter) stays case-insensitive, like every
    selection letter.

    Every two-keystroke command is C's question (``ui/prompts.py``, the
    module the web port draws its buttons from): what is typed on the
    line after the command key is the first answer, and a bare command
    key asks for one -- so the assertions below script *that* second
    key, and a script that runs out means "the question was never
    asked".  A direction answers with C's getdir keys (the vi set, so
    ``n`` is south-east) and a throw's third axis is ``<`` / ``>``.
    """
    w = make_world()
    hero = w.hero
    # one item per class, letters a..g (the letter lookup is
    # prompts.item_by_letter, C: obj_to_let)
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
        Item(
            id="key_0",
            otype=ObjectType.TOOL,
            name="skeleton key",
            otyp=ObjType.SKELETON_KEY.value,
            oclass=ObjClass.TOOL.value,
            invlet="h",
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

    # movement: the arrow keys AND the vi keys (WASD is retired)
    assert press("\x1b[a") == MoveCommand(0, -1)
    assert press("\x1b[b") == MoveCommand(0, 1)
    assert press("\x1b[c") == MoveCommand(1, 0)
    assert press("\x1b[d") == MoveCommand(-1, 0)
    # the vi movement set, the same one the web port binds
    # (ui/web/server.py's MOVEMENT)
    assert press("h") == MoveCommand(-1, 0)
    assert press("j") == MoveCommand(0, 1)
    assert press("k") == MoveCommand(0, -1)
    assert press("l") == MoveCommand(1, 0)
    assert press("y") == MoveCommand(-1, -1)
    assert press("u") == MoveCommand(1, -1)
    assert press("b") == MoveCommand(-1, 1)
    assert press("n") == MoveCommand(1, 1)
    # a vi key followed by a letter is not a move: C's command of that
    # name (`kh` is C's find, cmd.c 1722) or an unbound binding, and
    # both end as waits
    assert isinstance(press("kh"), WaitCommand)
    assert isinstance(press("lu"), WaitCommand)
    # C's loot command rides `#loot`, exactly as the web port's does
    # (the vi `l` is the move): a bare `#loot` asks the direction (the
    # console's own getdir, as the old `l` did), and the square it
    # names carries no container, so the core's floor-container
    # command comes out
    assert press("#loot", "l") == ContainerCommand(dx=1, dy=0)
    # the retired WASD letters are their C commands (or waits), not moves
    assert press("w") == WieldCommand(None)  # lone w: the unwield
    assert press("d", "") == WaitCommand()  # bare d asks; ESC cancels
    assert press("d", "e") == DropCommand(items=(("weapon_0", 0),))
    # (the lone `a` is C's apply now, PLAN-KICK.md phase B -- its rows
    # are with the other question commands below)
    # the search command (C: 's' -> dosearch, detect.c)
    assert press("s") == SearchCommand()
    # quit / quaff / quiver (C: capital Q quits, Q+letter readies)
    assert press("Q") is None
    assert press("qa") == QuaffCommand("potion_0")
    assert press("Qa") == QuiverCommand("potion_0")
    # wield / wear / take off (C: w / W / T -- the lowercase t alias
    # is C's own throw key now, PLAN-THROW.md phase B)
    assert press("we") == WieldCommand("weapon_0")
    assert press("Wf") == WearCommand("cloak_0")
    assert press("Tf") == TakeOffCommand("cloak_0")
    # throw (C: 't' -> dothrow): the item letter, then getdir -- the
    # vi keys, plus '<' / '>' for the third axis (> / < stay the stairs
    # outside a prompt)
    assert press("te", "l") == ThrowCommand("weapon_0", 1, 0, 0)
    assert press("te", "h") == ThrowCommand("weapon_0", -1, 0, 0)
    assert press("te", "n") == ThrowCommand("weapon_0", 1, 1, 0)  # vi n = SE
    assert press("te", "<") == ThrowCommand("weapon_0", 0, 0, -1)
    assert press("te", ">") == ThrowCommand("weapon_0", 0, 0, 1)
    # an arrow is the getdir key it means, and a key that is not a
    # direction is C's refusal (the old console's east default is gone)
    assert press("te", "\x1b[c") == ThrowCommand("weapon_0", 1, 0, 0)
    assert isinstance(press("te", "x"), WaitCommand)  # "What a strange..."
    # the bare t asks which item first (C's getobj half), then the
    # direction; ESC at either prompt is Never_mind, a wait
    assert press("t", "e", "l") == ThrowCommand("weapon_0", 1, 0, 0)
    assert isinstance(press("t", ""), WaitCommand)
    # the count prefix (C: 't' with gc.command_count -- `3te` is C's
    # `3t` and then 'e' at the getobj prompt, dothrow.c 351-376;
    # PLAN-THROW.md phase C): C reads the count out of the COMMAND
    # KEYSTROKE, so the digits ride in front of the line exactly like
    # the drop family's `3d`, and the answer that follows is the item
    # letter as usual; the direction answer after it is unchanged
    assert press("3te", "l") == ThrowCommand("weapon_0", 1, 0, 0, 3)
    assert press("3te", ">") == ThrowCommand("weapon_0", 0, 0, 1, 3)
    # ESC at the direction prompt is Never_mind, a wait; the prefix
    # over a letter the pack does not hold is the ladder's own
    # "You don't have that object." retry (pinned by test_prompts.py)
    assert isinstance(press("3te", ""), WaitCommand)
    # fire (C: 'f' -> dofire, src/dothrow.c; PLAN-THROW.md phase D):
    # NO getobj (the quiver IS the item), only the throw's getdir --
    # the same '<' / '>' third axis, and the `3f` count prefix rides
    # in like `3t`
    assert press("f", "l") == FireCommand(None, 1, 0, 0)
    assert press("f", "h") == FireCommand(None, -1, 0, 0)
    assert press("f", "<") == FireCommand(None, 0, 0, -1)
    assert press("f", ">") == FireCommand(None, 0, 0, 1)
    assert isinstance(press("f", ""), WaitCommand)  # ESC cancels
    assert press("3f", "l") == FireCommand(None, 1, 0, 0, 3)
    # `f<letter>` is C's doquiver_core fallback (543-555): the letter
    # is the console's answer (no prompt for it), the direction still
    # follows; a letter the pack does not hold is the console's own
    # refusal line and a wait
    assert press("fa", "l") == FireCommand("potion_0", 1, 0, 0)
    assert isinstance(press("fz", "l"), WaitCommand)
    # talk moved to C's own extended command (the #pray / #offer shape)
    assert press("#talk") == TalkCommand()
    # the kick (C: '#kick' -> dokick, src/dokick.c; PLAN-KICK.md phase
    # A): C's extended-command spelling, then getdir -- typed ahead or
    # asked, like every other two-keystroke command
    assert press("#kickl") == KickCommand(1, 0)
    assert press("#kick", "j") == KickCommand(0, 1)
    assert isinstance(press("#kick", ""), WaitCommand)  # ESC cancels
    # the ride (C: '#ride' -> doride, src/steed.c 177-193; Wave 212):
    # the same extended-command spelling and getdir as the kick
    assert press("#ridel") == RideCommand(1, 0)
    assert press("#ride", "j") == RideCommand(0, 1)
    assert isinstance(press("#ride", ""), WaitCommand)  # ESC cancels
    # take off everything / two-weapon / swap (C: A / #twoweapon / x)
    assert press("A") == TakeOffAllCommand()
    assert press("X") == TwoWeaponCommand()
    assert press("x") == SwapCommand()
    # drop (C: d / D): one token, a count prefix, a batch, the comma
    assert press("de") == DropCommand(items=(("weapon_0", 0),))
    # apply (C: 'a' -> doapply -> pick_lock, src/lock.c; PLAN-KICK.md
    # phase B): the tool letter, then getdir -- '.' is C's getdir-self
    # (NHKF_GETDIR_SELF, cmd.c 4029-4031), the box under the feet;
    # the keymap world's target squares hold no door or box, so C's
    # ynq is never asked (core.lock.apply_question answers None) and
    # the command comes straight out
    assert press("ah", "l") == ApplyCommand("key_0", 1, 0)
    assert press("ah", ".") == ApplyCommand("key_0", 0, 0)
    assert isinstance(press("a", ""), WaitCommand)  # ESC cancels getobj
    # a non-lock tool is C's apply.c 4209 refusal, and the question
    # closes (the wait, not a retry)
    assert isinstance(press("ae"), WaitCommand)
    # the count prefix is C's getobj shape on the SELECTION (after the
    # command letter): d3e drops 3 of the stack e
    assert press("d3e") == DropCommand(items=(("weapon_0", 3),))
    assert press("De") == DropCommand(items=(("weapon_0", 0),))
    assert press("D3eg") == DropCommand(items=(("weapon_0", 3), ("food_0", 0)))
    assert press("D,") == DropCommand(
        items=tuple((it.id, 0) for it in kit)
    )  # the C comma
    assert press("D", "") == WaitCommand()  # bare D asks; ESC cancels
    # close moved to C's own key; cast moved to Z; z still zaps.  'c'
    # opens C's getdir (no getobj in front of it, lock.c 974), so the
    # direction is a getdir key: k north, j south, l east, h west
    assert press("ck") == CloseCommand(0, -1)
    assert press("cj") == CloseCommand(0, 1)
    assert press("cl") == CloseCommand(1, 0)
    assert press("ch") == CloseCommand(-1, 0)
    assert press("c", "k") == CloseCommand(0, -1)  # bare c asks, then answers
    assert press("Zb") == CastCommand("book_0", None)  # self spell: no prompt
    assert press("zc", "l") == ZapCommand(WandType.COLD, Direction.E)
    # the rest of the letter commands
    assert press("g") == PickupCommand()
    assert press("rd") == ReadCommand("scroll_0")
    assert press("eg") == EatCommand("food_0")
    # listings / stairs / pay / the shrine commands
    assert press("i") == ListCommand("i")
    assert press("I") == ListCommand("I")  # C's inventtype keeps its case
    assert press(">") == StairsCommand(up=False)
    assert press("<") == StairsCommand(up=True)
    # C's loot (doloot / use_container): `#loot`, the web port's
    # spelling, since the vi `l` is the east move now -- a bare
    # `#loot` asks the direction, and the hero's own square carries no
    # container, so the core's floor-container command comes out
    assert press("#loot", ".") == ContainerCommand(dx=0, dy=0)
    assert press("p") == PayCommand()
    assert press("#pray") == PrayCommand()
    assert press("#offer") == OfferCommand()
    # everything else is a wait (empty input included; `k` moved -- it
    # is C's find in the C game, and a move in neither port)
    assert press("") == WaitCommand()
    assert press("xe") == WaitCommand()  # x+letter is unbound (x swaps)
    assert press("c", "") == WaitCommand()  # c needs a direction
    assert press("W", "") == WaitCommand()  # W needs a letter
    # a letter the hero does not carry is a wait (and C's line) --
    # 'z', because 'h' is the skeleton key now (PLAN-KICK.md phase B)
    assert press("dz") == WaitCommand()


# ============================================================
# The questions (C: getobj / getdir, ui/prompts.py)
# ============================================================
#
# The console is the second front-end on ui/prompts.py -- the module the
# web port draws its buttons from -- so a two-keystroke command is C's
# question here too: the console prints getobj's / getdir's prompt text
# and reads a line per answer.  The cases below pin the text, the retry
# loop, the cancellation and the refusal lines *through read_command*,
# so a prompt that stops being C's fails here.


def _carried(item_id: str, letter: str, name: str, otype, oclass, **extra) -> Item:
    """A carried item with its own inventory letter (the letter is
    ``Item.invlet``, C: flags.invlet_constant -- never the position in
    the pack)."""
    return Item(
        id=item_id,
        otype=otype,
        name=name,
        oclass=oclass,
        invlet=letter,
        carrier="player",
        **extra,
    )


def _wear_kit() -> List[Item]:
    """A cloak (a) and a dagger (b): one thing C's wear_ok suggests and
    one it does not."""
    return [
        _carried(
            "cloak_0",
            "a",
            "leather cloak",
            ObjectType.ARMOR,
            ObjClass.ARMOR.value,
            otyp=ObjType.LEATHER_CLOAK.value,
        ),
        _carried(
            "weapon_0",
            "b",
            "dagger",
            ObjectType.WEAPON,
            ObjClass.WEAPON.value,
            otyp=ObjType.DAGGER.value,
        ),
    ]


def _zap_kit() -> List[Item]:
    """The wear kit plus a wand of cold (c), so a zap can reach getdir."""
    return _wear_kit() + [
        _carried(
            "wand_0",
            "c",
            "wand of cold",
            ObjectType.WAND,
            ObjClass.WAND.value,
            wand_type=WandType.COLD,
            spe=3,
        )
    ]


def _ready(monkeypatch, items):
    """A world carrying `items` and a press() that scripts the keyboard,
    records every prompt the console printed and collects the log."""
    w = make_world()
    for item in items:
        w.items[item.id] = item
        w.hero.inventory.append(item)
    seen: List[str] = []
    log: List[str] = []

    def press(*keys: str):
        script = list(keys)
        opening = True

        def _input(prompt: str = "") -> str:
            nonlocal opening
            assert script, f"unexpected input prompt: {prompt!r}"
            if opening:
                # the command prompt ("Move: ") is not a question
                opening = False
            else:
                seen.append(prompt)
            return script.pop(0)

        monkeypatch.setattr("builtins.input", _input)
        return read_command(w, log=log)

    return press, seen, log


def test_the_console_prints_c_getobj_prompt(monkeypatch):
    """C: what do you want to wear? [%s or ?*] (invent.c 1919-1935) --
    the very string the web port's frame carries -- with the letters
    wear_ok suggests: the cloak, not the dagger."""
    press, seen, _log = _ready(monkeypatch, _wear_kit())
    assert press("W", "a") == WearCommand("cloak_0")
    assert seen == ["What do you want to wear? [a or ?*] "]


def test_a_letter_the_pack_does_not_hold_asks_again(monkeypatch):
    """C: getobj's "You don't have that object." loop (invent.c
    2058-2062) -- the question is printed again, and the answer that
    works still makes the command.  The line is kept in the log, which
    render() draws under the map."""
    press, seen, log = _ready(monkeypatch, _wear_kit())
    assert press("W", "z", "a") == WearCommand("cloak_0")
    assert log == ["You don't have that object."]
    assert len(seen) == 2, "getobj asked again"


def test_nothing_carried_is_c_line(monkeypatch):
    """C: getobj on an empty pack says "Not carrying anything." and the
    command is over -- no question to answer."""
    press, seen, log = _ready(monkeypatch, [])
    assert isinstance(press("W"), WaitCommand)
    assert seen == []
    assert log == ["Not carrying anything."]


def test_escape_is_never_mind(monkeypatch):
    """C: ESC is the quitchar of both prompts (Never_mind).  The console
    spells it with an empty line or the ESC byte, and either way the
    command is a wait -- at getobj and at the getdir behind it."""
    press, _seen, log = _ready(monkeypatch, _zap_kit())
    assert isinstance(press("W", ""), WaitCommand)
    assert isinstance(press("W", "\x1b"), WaitCommand)
    assert isinstance(press("zc", "esc"), WaitCommand)
    assert log == ["Never mind."] * 3


def test_the_hands_entry_is_getobj_s_dash(monkeypatch):
    """getobj's HANDS_SYM ('-') is what the wield / quiver questions
    offer first, and answering it is the console's lone `w` (unwield) /
    `Q` (empty the quiver)."""
    press, seen, _log = _ready(monkeypatch, _wear_kit())
    assert press("w-") == WieldCommand(None)
    assert press("Q-") == QuiverCommand(None)
    # the brackets list the hands entry before the weapons
    assert press("wz", "-") == WieldCommand(None)
    assert seen[-1] == "What do you want to wield? [- b or ?*] "


def test_the_blessed_fire_scroll_asks_for_the_explosion_centre(monkeypatch):
    """C: the blessed scroll of fire asks getpos for the explosion
    centre after getobj chose the scroll (read.c 1898-1906) -- the
    console asks the shared COORD question (ui.prompts.coordinate) and
    hands the answer down as ReadCommand.coord; the prompt line is
    C's (core.scrolls.scroll_coord_prompt)."""
    scr = _carried(
        "fire_0",
        "a",
        "scroll of fire",
        ObjectType.SCROLL,
        ObjClass.SCROLL.value,
        scroll_type=ScrollType.FIRE,
        blessed=True,
    )
    press, seen, log = _ready(monkeypatch, [scr])
    cmd = press("ra", "l", ".")
    assert isinstance(cmd, ReadCommand)
    assert cmd.coord is not None and cmd.coord.ok
    assert (cmd.coord.x, cmd.coord.y) == (7, 4)
    assert seen[0] == "Move cursor to the desired position: (6,4) "
    assert seen[1] == "Move cursor to the desired position: (7,4) "
    assert log == [
        "Where do you want to center the explosion?",
        "(For instructions type a '?')",
    ]


def test_the_genocide_scroll_asks_the_species_prompt(monkeypatch):
    """C: do_genocide's getlin (read.c 2855) -- the console asks the
    typed line after getobj chose the scroll and hands it down as
    ReadCommand.answer (the core's scrolls.genocide_prompt line)."""
    scr = _carried(
        "geno_0",
        "a",
        "scroll of genocide",
        ObjectType.SCROLL,
        ObjClass.SCROLL.value,
        scroll_type=ScrollType.GENOCIDE,
    )
    press, seen, _log = _ready(monkeypatch, [scr])
    cmd = press("ra", "giant ant")
    assert isinstance(cmd, ReadCommand)
    assert cmd.answer == "giant ant"
    assert cmd.coord is None
    assert seen == ["What type of monster do you want to genocide? "]


def test_the_blessed_genocide_scroll_asks_the_class_prompt(monkeypatch):
    """C: do_class_genocide's getlin (read.c 2652) -- the blessed
    scroll asks the class prompt."""
    scr = _carried(
        "geno_0",
        "a",
        "scroll of genocide",
        ObjectType.SCROLL,
        ObjClass.SCROLL.value,
        scroll_type=ScrollType.GENOCIDE,
        blessed=True,
    )
    press, _seen, _log = _ready(monkeypatch, [scr])
    cmd = press("ra", "k")
    assert isinstance(cmd, ReadCommand)
    assert cmd.answer == "k"


def test_a_plain_fire_scroll_asks_no_coordinate(monkeypatch):
    """C 1894: only the blessed scroll asks getpos -- a plain one
    explodes on the hero's own square (the coord stays None)."""
    scr = _carried(
        "fire_0",
        "a",
        "scroll of fire",
        ObjectType.SCROLL,
        ObjClass.SCROLL.value,
        scroll_type=ScrollType.FIRE,
    )
    press, seen, _log = _ready(monkeypatch, [scr])
    cmd = press("ra")
    assert isinstance(cmd, ReadCommand)
    assert cmd.coord is None
    assert seen == []


def test_the_direction_prompt_is_the_vi_set(monkeypatch):
    """C: getdir reads a movement keystroke (gc.Cmd.dirchars, sdir[] at
    cmd.c 3354), so a direction is h j k l y u b n -- not the old
    console's compass words, where `e` was east and `u` was up (to
    getdir `u` is north-east and `e` is nothing at all).  An arrow
    arrives as the escape sequence a terminal sends and is translated to
    the key it means; a throw's third axis is C's `>` / `<`."""
    press, seen, _log = _ready(monkeypatch, _zap_kit())
    assert press("zc", "l") == ZapCommand(WandType.COLD, Direction.E)
    assert press("zc", "h") == ZapCommand(WandType.COLD, Direction.W)
    assert press("zc", "y") == ZapCommand(WandType.COLD, Direction.NW)
    assert press("zc", "\x1b[a") == ZapCommand(WandType.COLD, Direction.N)
    # a typed answer is case-insensitive, like every selection letter
    assert press("zc", "L") == ZapCommand(WandType.COLD, Direction.E)
    assert press("tb", "u") == ThrowCommand("weapon_0", 1, -1, 0)
    assert press("tb", ">") == ThrowCommand("weapon_0", 0, 0, 1)
    assert press("tb", "<") == ThrowCommand("weapon_0", 0, 0, -1)
    assert seen[0] == "In what direction? [y k u h l b j n, < up, > down] "


def test_a_strange_direction_is_c_refusal(monkeypatch):
    """C: getdir gives up on a key it cannot use (cmd.c 4116) -- `e`
    (east to the old console) is no direction at all -- and the command
    does not run."""
    press, _seen, log = _ready(monkeypatch, _wear_kit())
    assert isinstance(press("tb", "e"), WaitCommand)
    assert isinstance(press("tb", "Q"), WaitCommand)  # a command key, not a way
    assert log == ["What a strange direction!"] * 2


def test_zapping_something_that_is_not_a_wand(monkeypatch):
    """C: dozap's getobj takes any carried letter, and the callback's
    refusal is the silly_thing line -- no direction question, no
    command.  With no wand to suggest the brackets carry the whole pack
    (C prints "[*]" and shows a menu; the port lists the letters)."""
    press, seen, log = _ready(monkeypatch, _wear_kit())
    assert isinstance(press("zb"), WaitCommand)  # the letter typed ahead
    assert isinstance(press("z", "b"), WaitCommand)  # or asked for
    assert seen == ["What do you want to zap? [a b or ?*] "]
    assert log == ["That is a silly thing to zap."] * 2


def test_a_close_question_is_getdir_alone(monkeypatch):
    """C: doclose calls getdir with no getobj in front of it (lock.c
    974), so `c` asks and offers the four orthogonal steps only -- and
    it asks on an empty pack, since a direction needs no inventory."""
    press, seen, _log = _ready(monkeypatch, [])
    assert press("c", "k") == CloseCommand(0, -1)
    assert press("c", "j") == CloseCommand(0, 1)
    assert seen == ["In what direction? [k h l j] "] * 2


def test_the_drop_question_and_the_count_prefix(monkeypatch):
    """`d` bare is C's getobj("drop"), and the console's own grammar --
    the [count]letter token of `d3b`, the comma of `D,` -- is still typed
    ahead of the answer (a count cannot be clicked, so the web port does
    not have it)."""
    press, seen, log = _ready(monkeypatch, _wear_kit())
    assert press("d", "b") == DropCommand(items=(("weapon_0", 0),))
    assert seen == ["What do you want to drop? [a b or ?*] "]
    assert press("d3b") == DropCommand(items=(("weapon_0", 3),))
    assert press("D,") == DropCommand(items=(("cloak_0", 0), ("weapon_0", 0)))
    # a letter the pack does not hold: C's line, and no command
    assert isinstance(press("dh"), WaitCommand)
    assert log == ["You don't have that object."]


# ============================================================
# '#teleport' (C: dotele, src/teleport.c 1033-1162; PLAN-ITEMS phase P)
# ============================================================


def test_the_plain_teleport_is_one_keystroke(monkeypatch):
    """A hero with no level-teleporter trap and no Teleport_control
    runs '#teleport' as-is: one keystroke, the command with no
    answer (C 1033-1162's plain path)."""
    press, _seen, _log = _ready(monkeypatch, [])
    cmd = press("#teleport")
    assert isinstance(cmd, TeleportCommand)
    assert cmd.destination is None and cmd.trigger is None


def test_the_teleport_asks_the_getlin_level_prompt(monkeypatch):
    """C 1190-1291: a Teleport_control hero's '#teleport' asks C's
    "To what level do you want to teleport?" getlin (the shared TEXT
    question); the typed line rides the command's destination."""
    from core.objects import Prop

    w = make_world()
    you(w.hero).intrinsics.add(Prop.TELEPORT_CONTROL)
    press, seen, _log = _ready_on(w, monkeypatch, [])
    cmd = press("#teleport", "3")
    assert isinstance(cmd, TeleportCommand)
    assert cmd.destination == "3"
    assert seen == ["To what level do you want to teleport? "]


def test_the_teleport_getlin_esc_is_never_mind(monkeypatch):
    """C 1211: ESC at the getlin prompt is C's quitchar -- "Never
    mind.", no command."""
    from core.objects import Prop

    w = make_world()
    you(w.hero).intrinsics.add(Prop.TELEPORT_CONTROL)
    press, _seen, log = _ready_on(w, monkeypatch, [])
    assert isinstance(press("#teleport", ""), WaitCommand)
    assert log == ["Never mind."]


def _ready_on(world, monkeypatch, items):
    """_ready's shape on a world the test built itself (the teleport
    tests need a hero with an intrinsic, not the demo kit)."""
    seen: List[str] = []
    log: List[str] = []

    def press(*keys: str):
        script = list(keys)
        opening = True

        def _input(prompt: str = "") -> str:
            nonlocal opening
            assert script, f"unexpected input prompt: {prompt!r}"
            if opening:
                opening = False
            else:
                seen.append(prompt)
            return script.pop(0)

        monkeypatch.setattr("builtins.input", _input)
        return read_command(world, log=log)

    return press, seen, log
