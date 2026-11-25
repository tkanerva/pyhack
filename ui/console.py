"""Console front-end: the only I/O in the program.

render() turns World + log lines into text; read_command() turns a key
press into a Command.  Nothing in core/ imports anything from ui/ --
the dependency points one way only.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from core import display, drop, invent
from core.commands import (
    CastCommand,
    CloseCommand,
    Command,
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
from core.hunger import HU_STAT
from core.items import wielded_of
from core.objects import DEF_OC_SYMS, ObjClass
from core.spells import SPELL_ZAPS
from core.types import Direction, HungerState, ObjectType, World
from core.vision import can_see
from core.worn import W_ACCESSORY, W_ARMOR, uac

# Movement is the arrow keys.  The old WASD half is retired with
# PLAN-DROP decision 4: `w` is C's wield and `d` C's drop, and a
# two-key WASD is a trap (the behaviour change is documented in
# main.py's help and the keymap table test in tests/test_console.py).
# The old bug the lower-casing fixed (arrow keys never matched after a
# .lower()) is why the escape sequences are compared raw, as typed.
ARROWS = {
    "\x1b[a": (0, -1),
    "\x1b[b": (0, 1),
    "\x1b[d": (-1, 0),
    "\x1b[c": (1, 0),
}

# The zap direction prompt (C: getdir for the ray wands / spells)
DIRECTIONS = {
    "n": Direction.N,
    "s": Direction.S,
    "e": Direction.E,
    "w": Direction.W,
    "ne": Direction.NE,
    "nw": Direction.NW,
    "se": Direction.SE,
    "sw": Direction.SW,
}

# The inventory-listing keys (C: the general commands of src/cmd.c):
# 'i' is ddoinv and the class glyphs are dotypeinv's class choices; '*'
# is doprinuse (what is worn / wielded) and '$' is doprgold.  None of
# them is a turn (C: ECMD_OK) -- main.py answers them and redraws.
LIST_KEYS = 'i)["=(*$'


def _ask_direction() -> Direction:
    key = input("Direction (n/s/e/w/ne/nw/se/sw): ").strip().lower()
    return DIRECTIONS.get(key, Direction.E)


# The throw direction prompt (C: getdir for 't' plus the third axis --
# u.dz < 0 up at the ceiling, u.dz > 0 down at your feet; the 8-way
# horizontal plus u / d.  > / < stay the stairs, C's own keys)
THROW_DIRECTIONS = {
    "n": (0, -1, 0),
    "s": (0, 1, 0),
    "e": (1, 0, 0),
    "w": (-1, 0, 0),
    "ne": (1, -1, 0),
    "nw": (-1, -1, 0),
    "se": (1, 1, 0),
    "sw": (-1, 1, 0),
    "u": (0, 0, -1),  # C: u.dz < 0 -- the ceiling
    "d": (0, 0, 1),  # C: u.dz > 0 -- the floor at your feet
}


def _ask_throw_direction() -> Tuple[int, int, int]:
    """The throw's direction (C: u.dx / u.dy / u.dz, PLAN-THROW.md
    §3.7): the 8-way horizontal plus `u` / `d` for the third axis.
    An empty or unknown answer defaults to east, as _ask_direction
    does."""
    key = input("Direction (n/s/e/w/ne/nw/se/sw/u/d): ").strip().lower()
    return THROW_DIRECTIONS.get(key, (1, 0, 0))


def _item_by_letter(world: World, letter: str) -> Optional[str]:
    """The inventory item of the hero carrying `letter`, or None
    (C: the obj_to_let() lookup getobj() does).

    The letter is the item's own ``Item.invlet`` -- assigned once by
    core.invent.assigninvlet and kept while the item is held (C:
    flags.invlet_constant) -- not an index into the inventory list, so
    dropping or picking up an item never re-letters anything else
    (PLAN-INVENT.md §2.2 defect 1).
    """
    for it in world.hero.inventory:
        if it.invlet == letter:
            return it.id
    return None


def _drop_tokens(rest: str) -> Optional[List[Tuple[str, int]]]:
    """The `d` / `D` argument: a sequence of [count]letter tokens
    (C: the getobj count prefix, e.g. `3a`) and/or the C comma (",
    every carried item).  Returns None for anything that is not a
    well-formed argument (the caller waits, like every unbound key).
    A bare letter is count 0 (the whole stack)."""
    tokens: List[Tuple[str, int]] = []
    i = 0
    while i < len(rest):
        if rest[i] == ",":
            tokens.append((",", 0))  # the C comma: everything carried
            i += 1
            continue
        count = 0
        while i < len(rest) and rest[i].isdigit():
            count = count * 10 + int(rest[i])
            i += 1
        if i < len(rest) and rest[i].isalpha():
            tokens.append((rest[i].lower(), count))
            i += 1
        else:
            return None
    return tokens or None


def _drop_items(
    world: World, tokens: List[Tuple[str, int]]
) -> Tuple[Tuple[Tuple[str, int], ...], bool]:
    """Resolve a token list to the DropCommand's snapshot: (item id,
    count) pairs (the C comma expands to every carried item, count 0),
    plus the corpse-paranoia answer (C: better_not_try_to_drop_that --
    the console asks the player, the core's force flag carries the
    answer; a no makes the whole command a wait)."""
    items: List[Tuple[str, int]] = []
    force = False
    for letter, count in tokens:
        if letter == ",":
            items.extend((it.id, 0) for it in world.hero.inventory)
            continue
        item_id = _item_by_letter(world, letter)
        if item_id is None:
            return (), False
        items.append((item_id, count))
    for item_id, _count in items:
        question = drop.corpse_drop_question(world, world.hero, world.items[item_id])
        if question is not None:
            answer = input(question + " [y/n]: ").strip().lower()
            if answer not in ("y", "yes"):
                return (), False
            force = True
    return tuple(items), force


def read_command(world: World, prompt: str = "Move: ") -> Optional[Command]:
    """Returns None to quit.

    The keymap is C's, case-sensitive in the first letter (PLAN-DROP.md
    decision 4 -- the old .lower() made C's w/W and d/D pairs collide):
    arrows to move (WASD is retired: `w` wields, `d` drops), `Q` quits
    (C: capital only; `Q<letter>` readies the quiver, `q<letter>`
    quaffs), `g` picks up, `w` unwields / `w<letter>` wields (C: dowield),
    `W<letter>` wears (C: 'W'), `T<letter>` takes off (C: 'T'),
    `t<letter>` throws (C: 't' -- the direction prompt takes `u` / `d`
    for up / down; a lone `t` asks which item first), `#talk` talks
    (C: dotal -- the lone `t` is C's own throw key, the #pray /
    #offer shape), `A` takes off everything (C: doddoremarm),
    `d<letter>`
    drops one (a `3d<letter>` count prefix splits the stack) and `D`
    drops several in one turn (C: doddrop; `D,` is the C comma --
    everything carried), `x` swaps the weapons (C: doswapweapon),
    `c<n/s/e/w>` closes the door one step away (C: doclose -- 'c' is C's
    own close key now that casting moved), `Z<letter>` casts a spell
    (C: '#cast'; the direction prompt only for the beam spells),
    `z<letter>` zaps a wand (+ the direction prompt), `r<letter>` reads
    a scroll, `e<letter>` eats a food, `X` toggles two-weapon combat
    (C: #twoweapon -- no extended commands in the port), `i` lists the
    inventory (+ `)` `[` `"` `=` `(` for one class, `*` for what is
    worn / wielded, `$` for the wallet -- listings, so they cost no
    turn), `>` / `<` are the stairs, `p` pays the shop bill (C: dopay),
    `#pray` / `#offer` are the shrine commands (C: do_extcmd); anything
    else is a wait.
    """
    if world.occupation is not None:
        # C: while an occupation runs the bottom line shows the
        # occupation text and key input is queued (the occupation
        # consumes the turn) -- any key is a wait
        input(f"You are {world.occupation.text}... (any key waits): ")
        return WaitCommand()
    raw = input(prompt).strip()
    if not raw:
        return WaitCommand()
    # C: 'Q' (capital) quits; lowercase 'q' is the quaff command
    if raw == "Q":
        return None
    if raw in ARROWS:
        dx, dy = ARROWS[raw]
        return MoveCommand(dx, dy)
    first = raw[0]
    rest = raw[1:]
    # the pickup command (C: 'g' -> pickobj, pickup.c)
    if not rest and first == "g":
        return PickupCommand()
    # the inventory listings (C: ddoinv / dotypeinv / doprinuse /
    # doprgold).  Capital 'I' (C: inventtype) folds onto 'i'; the class
    # glyphs are single keys of their own (case-insensitive, as every
    # selection letter is).
    if not rest and first.lower() in LIST_KEYS:
        return ListCommand(first.lower())
    # the stair commands (C: '>' -> dodown, '<' -> doup)
    if not rest and first == ">":
        return StairsCommand(up=False)
    if not rest and first == "<":
        return StairsCommand(up=True)
    # the extended commands (C: do_extcmd, src/cmd.c): the two the
    # temple answers -- core.step spends the turn and refuses (C's
    # misaligned-altar line) until src/pray.c lands
    if raw == "#pray":
        return PrayCommand()
    if raw == "#offer":
        return OfferCommand()
    if raw == "#talk":
        # C: dotal -- the talk moved here with the keymap commit of
        # PLAN-THROW.md phase B (the lone `t` is C's throw key now)
        return TalkCommand()
    # the pay command (C: 'p' -> dopay, src/shk.c): pay the bill of the
    # shop you stand in (PLAN-SPECIAL-ROOMS.md phase 4b)
    if not rest and first == "p":
        return PayCommand()
    # the throw command (C: 't' -> dothrow, PLAN-THROW.md phase B): the
    # lone `t` asks which item first (C's getobj("throw") half), then
    # the direction prompt (u / d for the third axis); a cancelled
    # prompt is a wait (C: the ECMD_CANCEL of a refused getdir / getobj)
    if not rest and first == "t":
        letter = input("What do you want to throw? (letter/q): ").strip().lower()
        if not letter or letter == "q":
            return WaitCommand()
        item_id = _item_by_letter(world, letter)
        if item_id is None:
            return WaitCommand()
        return ThrowCommand(item_id, *_ask_throw_direction())
    # the take-off-all command (C: 'A' -> doddoremarm, do_wear.c;
    # PLAN-DROP.md phase F)
    if not rest and first == "A":
        return TakeOffAllCommand()
    # the two-weapon toggle (C: '#twoweapon' -> dotwoweapon, wield.c;
    # PLAN-DROP.md phase E -- no extended commands in the port, so a
    # key: capital X, lowercase x is the swap)
    if not rest and first == "X":
        return TwoWeaponCommand()
    # the weapon-swap command (C: 'x' -> doswapweapon, wield.c;
    # PLAN-DROP.md phase D): a lone x swaps, x<direction> is unbound
    # (closing moved to c, C's own key)
    if not rest and first == "x":
        return SwapCommand()
    # the close command (C: 'c' -> doclose, lock.c): 'c' + an axis
    # letter; the other c+letter forms are unbound (casting is Z)
    if len(rest) == 1 and first == "c" and rest in "nsew":
        dx, dy = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}[rest]
        return CloseCommand(dx, dy)
    # the drop family (C: 'd' / 'D' -> dodrop / doddrop, do.c;
    # PLAN-DROP.md phases A + B): one [count]letter token for `d`, a
    # token list (or the C comma) for `D` -- one turn for the batch.
    # The corpse-paranoia prompt (drop.corpse_drop_question) is asked
    # here; the answer rides DropCommand.force.
    if first in ("d", "D") and rest:
        tokens = _drop_tokens(rest)
        if tokens is None or (first == "d" and len(tokens) > 1):
            return WaitCommand()
        items, force = _drop_items(world, tokens)
        if not items:
            return WaitCommand()
        return DropCommand(items=items, force=force)
    # the single-letter commands (C's getobj shape: command letter +
    # the item's inventory letter; a lone letter is a wait, like the
    # old demo's lone q / x)
    if len(rest) == 1 and rest.isalpha():
        letter = rest.lower()
        item_id = _item_by_letter(world, letter)
        if item_id is not None:
            if first == "w":
                # C: 'w' -> dowield (PLAN-DROP.md phase C) -- a lone w
                # (no letter) is the unwield, handled below
                return WieldCommand(item_id)
            if first == "W":
                return WearCommand(item_id)
            if first == "t":
                # C: 't' -> dothrow (PLAN-THROW.md phase B): the item
                # is selected, the direction prompt takes u / d for
                # the third axis
                return ThrowCommand(item_id, *_ask_throw_direction())
            if first == "T":
                return TakeOffCommand(item_id)
            if first == "r":
                return ReadCommand(item_id)
            if first == "z":
                item = world.items[item_id]
                if item.otype == ObjectType.WAND and item.wand_type is not None:
                    return ZapCommand(item.wand_type, _ask_direction())
                return WaitCommand()
            if first == "Z":
                # C: casting moved to capital Z (PLAN-DROP.md
                # decision 4 -- 'c' is C's close key now)
                item = world.items[item_id]
                if item.otype == ObjectType.BOOK and item.spell_type is not None:
                    direction = (
                        _ask_direction() if item.spell_type in SPELL_ZAPS else None
                    )
                    return CastCommand(item_id, direction)
                return WaitCommand()
            if first == "e":
                return EatCommand(item_id)
            if first == "q":
                item = world.items[item_id]
                if item.otype == ObjectType.POTION and item.potion_type is not None:
                    return QuaffCommand(item_id)
                return WaitCommand()
            if first == "Q":
                # C: 'Q' -> dowieldquiver -> doquiver_core (PLAN-DROP.md
                # phase D); a lone Q quits (above), Q+letter readies
                return QuiverCommand(item_id)
        return WaitCommand()
    # the lone-`w` unwield (C: dowield's hands entry; PLAN-DROP.md
    # phase C item 3)
    if not rest and first == "w":
        return WieldCommand()
    return WaitCommand()


def inventory_lines(world: World, what: str) -> List[str]:
    """The body of one listing command, drawn by the UI from the world.

    C's display functions talk to a window; here the core only formats
    (core.invent's display group) and the console decides where the
    text goes.  ``what`` is the key that asked (ui.console.LIST_KEYS):
    ``i`` the whole pack, a class glyph that class, ``*`` what is in
    use, ``$`` the wallet.
    """
    mon = world.hero
    if what == "$":
        return [invent.doprgold(mon)]
    if what == "*":
        return invent.display_in_use(mon)
    return invent.display_inventory(mon, "" if what == "i" else what)


def _inventory_line(world: World) -> str:
    """The inventory line: carried items with their own inventory
    letter (``Item.invlet``, C: obj->invlet), worn items marked *worn*
    (the AC of the worn gear is on the status line above)."""
    inv = world.hero.inventory
    if not inv:
        return "🎒 (empty)"
    parts = []
    for it in inv:
        letter = it.invlet
        if it.owornmask & (W_ARMOR | W_ACCESSORY):
            parts.append(f"[{letter}: {it.name} *worn*]")
        else:
            parts.append(f"[{letter}: {it.name}]")
    return "🎒 " + " ".join(parts)


def render(world: World, log: List[str]) -> str:
    """Draw the screen.

    The map half is C's display layer: `display.docrt()` refreshes what
    the hero remembers of the level from the current view (C: the
    window port calls docrt() before a redraw), and then every square
    is painted from `Tile.glyph` -- the *memory*.  A square the hero
    has never seen is GLYPH_UNEXPLORED and draws blank, a wall is only
    a wall once it has been seen, and a corridor stays '#' after the
    hero walked past it.  Monsters float above the map and are never
    remembered (C: display_monster), so they are overlaid live, and
    only while the hero can see them.
    """
    display.docrt(world)
    lines: List[str] = []
    lines.append(f"🗺️  Level {world.lev} of {world.max_lev}")
    # the glyphs are the defsym.h symbols themselves (core.glyph): '|'
    # and '-' are the walls, '#' a corridor, '+' a closed door ('|' and
    # '-' again for an open one), '.' a lit floor, and a blank an
    # unexplored square
    lines.append(
        "   @ = Hero (or Priest) | M = Monster | _ = Altar | ^ = Seen Trap | X = Triggered Trap | | - = Wall or open door | # = Corridor | + = Closed door | . = Lit floor | > = Stairs down | < = Stairs up | blank = Unexplored"
    )
    # the floor-glyph legend: the glyphs come from the same defsym.h
    # table the map uses (def_oc_syms, core.objects); the labels are
    # the classes the demo floor carries
    lines.append(
        "   "
        + " | ".join(
            f"{DEF_OC_SYMS[oc].sym} = {label}"
            for oc, label in (
                (ObjClass.SCROLL, "Scroll"),
                (ObjClass.WEAPON, "Weapon"),
                (ObjClass.ARMOR, "Armour"),
                (ObjClass.SPBOOK, "Spell Book"),
                (ObjClass.WAND, "Wand"),
                (ObjClass.FOOD, "Food"),
                (ObjClass.POTION, "Potion"),
            )
        )
    )
    lines.append("")

    hero_pos = world.hero.pos
    # monsters are drawn live, on top of the memory (C: see_monsters()
    # floats them above the map; they are never part of levl[].glyph).
    # the priest wears the human glyph (C: S_HUMAN is '@', defsym.h --
    # the same character as the hero; the legend says so)
    priest_pos = {
        m.pos
        for m in world.actors.values()
        if not m.is_hero and m.ispriest and display.mon_visible(world, m)
    }
    monster_pos = {
        m.pos
        for m in world.actors.values()
        if not m.is_hero and not m.ispriest and display.mon_visible(world, m)
    }
    # a trap going off is a transient effect, so it is drawn live too --
    # a *known* trap is part of the memory ('^', written by
    # display.map_trap)
    triggered = {
        t.pos for t in world.traps.values() if t.triggered and t.lev == world.lev
    }

    for y in range(world.map.height):
        row = []
        for x in range(world.map.width):
            pos = (x, y)
            if pos == hero_pos:
                row.append("@")
            elif pos in priest_pos:
                row.append("@")
            elif pos in monster_pos:
                row.append("M")
            elif pos in triggered and can_see(world, pos):
                row.append("X")
            else:
                # the hero's memory of the square: the terrain, a
                # remembered object, a known trap -- or blank when the
                # square has never been seen
                row.append(display.glyph_to_char(world.map.tile_at(pos).glyph))
        lines.append("".join(row))

    hero = world.hero
    weapon = wielded_of(world, hero.id)
    weapon_name = weapon.name if weapon is not None else "bare hands"
    # the hunger text on the bottom line (C: the hu_stat[] table of
    # eat.c, printed by botl.c when uhs != NOT_HUNGRY)
    hu = (
        " | 🍖 " + HU_STAT[int(hero.uhs)].strip()
        if hero.uhs != HungerState.NOT_HUNGRY
        else ""
    )
    # the running occupation text (C: the go.occtxt bottom line)
    occ = " | 🍽️ " + world.occupation.text if world.occupation is not None else ""
    # the effective AC is the computed core.worn.uac (base - worn gear);
    # the experience level + XP (C: the botl u.uexp / the level in the
    # hero name field -- the demo shows both, always on, like the rest of
    # the status line; PLAN-EXPERIENCE.md decision 8)
    lines.append(
        f"🩸 HP: {hero.hp}/{hero.max_hp} | ⭐ Lvl: {hero.ulevel} | 📈 XP: {hero.uexp} | ⚡ Pw: {hero.uen}/{hero.uenmax} | 🛡️ AC: {uac(world, hero)} | ⚔️ {weapon_name} | 💥 Damage Taken: {hero.max_hp - hero.hp}{hu}{occ}"
    )
    lines.append(_inventory_line(world))
    lines.append("")
    lines.append("📜 Log:")
    if log:
        for msg in log[-10:]:
            lines.append(f"   {msg}")
    else:
        lines.append("   No events yet.")
    return "\n".join(lines)
