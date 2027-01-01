"""A tiled window port: an HTML5 canvas over a throwaway HTTP server.

C's window ports all split the drawing the same way: ``display.c``
decides *what* is at a square (``levl[x][y].glyph``, the hero's
memory), the port's ``print_glyph()`` stores that per cell and its
``map_update()`` draws it.  ``ui/console.py`` is pyhack's tty port --
it prints the defsym.h character a glyph stands for.  This module is
the *tiled* port: it blits a 16x16 square out of NetHack 5.0's own
tileset, exactly as ``win/X11/winmap.c`` does, and hands the frame to a
browser instead of an X server.

    GET  /              the page (index.html, which creates the canvas)
    GET  /game.js       the client: the canvas, the atlas, the keys
    GET  /style.css     the page's few rules
    GET  /nhtiles.bmp   the atlas itself (NetHack's dat/nhtiles.bmp)
    GET  /api/state     the frame, as JSON
    POST /api/command   {"key": "l"} -> step() -> the next frame
                        (at a text question -- C's getlin -- the "key"
                        IS the typed line, PLAN-ITEMS phase P)
    POST /api/save      -> {"blob": "<base64 of the save bytes>"}
                        (the browser keeps the bytes; the server
                        writes no file; a refusal is 409 {"error": ...})
    POST /api/load      {"blob": "<base64>"} -> the restored frame
                        (a bad blob is a 400 {"error": ...}, game
                        unchanged)

The whole thing is a *testing* front-end, so it is deliberately small
and single-session: one ``World``, one rng and one message log, made at
startup exactly the way ``main.py`` makes them (same generator switch,
same seed), served by one single-threaded ``http.server`` (a pure-stdlib
"small and stupid" server; there is no session state to protect because
there is nobody else).

## The atlas

``/nhtiles.bmp`` is NetHack's tile bitmap, not something pyhack ships:
``util/tile2bmp`` packs ``win/share/monsters.txt``, ``objects.txt`` and
``other.txt`` into it (16x16 tiles, 40 to the row -- ``include/
tile2x11.h``).  Build it once in the NetHack checkout:

    cd NetHack
    (cd sys/unix && sh setup.sh)   # the makefiles + include/config.h
    make nhtiles.bmp               # -> dat/nhtiles.bmp

``make nhtiles.bmp`` is the build's own rule (sys/unix/Makefile.top
205): it links ``util/tile2bmp`` against the compiled ``src/`` objects --
so the game gets built first -- and then runs it from ``dat/``, where
``tile2bmp`` finds its input at ``../win/share/*.txt`` (running it from
``util/`` is the usage error it prints).  The server looks for
``../NetHack/dat/nhtiles.bmp`` next to this checkout and takes
``--tiles PATH`` (or ``$PYHACK_TILES``) for any other location; when the
file is missing the page says so and the build commands are printed at
startup.

## What the client is told

One frame is the map as a grid of *atlas tile indices*, which is what
the tty port's grid of characters is: every square has already been
through ``core.display.docrt()`` + ``glyph_to_tile()`` here, so the
browser only has to blit (``drawImage`` is ``XCopyArea``).  Monsters
are overlaid live, like the console's 'M' -- but with their own species
tiles, the way C draws them (``mon_to_glyph``); they are never part of
the remembered glyph.  A frame also carries the *question* in flight,
if any (see below), so the page can draw it.

## The keys (C's three prompts over HTTP)

One keystroke is one POST -- a browser needs no Enter between keys,
which is why C's vi movement keys work here.  A command whose C form
asks a question cannot be one keystroke, though: ``W<letter>`` is
getobj(), ``z<letter>`` is getobj() *and* getdir(), and ``#teleport``
can be getlin() (C's text prompt, PLAN-ITEMS phase P).  So the first
key opens the question, the frame carries it, the page draws its
answers as buttons (and still takes the letter from the keyboard; a
text question draws an input field instead), and the next POST is the
answer.

``ui/prompts.py`` is the question half of that, and it is not this
package's module: it ports which objects C's callbacks would suggest and
the text C prints, and it owns the answer ladder -- ``reply`` is one
key at the open question and ``interview`` is that step in a loop, which
is what ``ui.console.read_command`` runs behind ``input()``.  So
``Game.apply`` and ``Game.reply`` are the same ladder with the round trip
in place of the loop: one key per POST, and the lines C prints go in the
frame's log instead of at the bottom of the screen.  The one-stroke
commands are still ``command_for_key``'s table: C is the same split
(cmd.c's keymap calls into invent.c's getobj / cmd.c's getdir).
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import pickle
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Type
from urllib.parse import urlparse

from core import GameOverEvent, MessageEvent, display, invent, step
from core.calendar import getnow, midnight, night, phase_of_the_moon
from core.commands import (
    ApplyCommand,
    CastCommand,
    Command,
    ContainerCommand,
    EngraveCommand,
    KickCommand,
    ListCommand,
    LookCommand,
    MoveCommand,
    OfferCommand,
    PayCommand,
    PickupCommand,
    PrayCommand,
    ReadCommand,
    SearchCommand,
    StairsCommand,
    SwapCommand,
    TakeOffAllCommand,
    TalkCommand,
    TeleportCommand,
    TwoWeaponCommand,
    WaitCommand,
)
from core import botl
from core.hunger import HU_STAT
from core.save import SaveRefused, restore_game, save_game
from core.items import wielded_of
from core.types import (
    HungerState,
    Monster,
    Pos,
    ScrollType,
    World,
    you,
)
from core.worldgen import CAVERN, DEFAULT_DEPTH, DEMO, MKLEV, new_world
from core.worn import uac

from .. import prompts
from ..console import LIST_KEYS, inventory_lines
from . import tiles

# the static files next to this module
ASSETS = Path(__file__).resolve().parent

# where NetHack's tile bitmap is if nobody says otherwise: the NetHack
# checkout the pyhack one sits next to (the tools/convert_* convention)
DEFAULT_ATLAS = ASSETS.parents[2] / "NetHack" / "dat" / "nhtiles.bmp"

# the environment override for that path
ATLAS_ENV = "PYHACK_TILES"

# the build recipe printed when there is no atlas (the module docstring
# has the long form)
ATLAS_HELP = """\
no tile atlas at {path}
build NetHack's tile bitmap once and point the server at it:

    cd NetHack
    (cd sys/unix && sh setup.sh)
    make nhtiles.bmp

then run:  python -m ui.web --tiles NetHack/dat/nhtiles.bmp
"""

# The keys this port understands without asking anything.  C's movement
# keys are the arrows and the vi keys `hjklyubn`; ui.console binds only
# the arrows because it reads a *line* (a keystroke per Enter), which a
# browser does not have to do.
#
# The commands that need a second keystroke are not here: `W<letter>`,
# `z<letter>` and friends open C's getobj / getdir question instead
# (ui/prompts.py), so the letter is clicked or typed at a prompt
# rather than glued onto the command key.
MOVEMENT: Dict[str, Tuple[int, int]] = {
    "h": (-1, 0),
    "j": (0, 1),
    "k": (0, -1),
    "l": (1, 0),
    "y": (-1, -1),
    "u": (1, -1),
    "b": (-1, 1),
    "n": (1, 1),
    "ArrowLeft": (-1, 0),
    "ArrowRight": (1, 0),
    "ArrowUp": (0, -1),
    "ArrowDown": (0, 1),
}


# ============================================================
# A key press -> a Command
# ============================================================


def command_for_key(key: str) -> Optional[Command]:
    """The command a key press stands for on its own, or None for a key
    that is not one.

    The keys that need a second keystroke are ``prompts.ask``'s, not
    this table's: `W`, `z`, `t` and the rest open C's question, and the
    answer builds the command (see the module docstring).

    None is not a wait: the caller redraws the same frame without
    stepping, so a mistyped key costs no turn (the console's
    ``read_command`` answers unbound keys with a wait because it has
    already asked for input; a key handler does not need to).
    """
    if key in MOVEMENT:
        dx, dy = MOVEMENT[key]
        return MoveCommand(dx, dy)
    # the inventory listings (C: ddoinv / dotypeinv / doprinuse /
    # doprgold) -- a render, not a turn, as in the console
    if len(key) == 1 and key in LIST_KEYS:
        return ListCommand(key)
    # '.' is not a C binding (NetHack has no wait key; pyhack's console
    # waits on Enter) but a browser needs one: '.' and Enter wait
    if key in (".", "Enter"):
        return WaitCommand()
    if key == "g":
        return PickupCommand()
    if key == ",":
        # C's ',' is the whole-pile pickup (cmd.c 1805); PLAN-PICKUP.md
        # phase A
        return PickupCommand(all=True)
    if key == "s":
        # C: 's' -> dosearch, src/detect.c -- the 3x3 ring search
        return SearchCommand()
    if key == ":":
        # C: ':' -> dolook, src/invent.c 4370-4383 (PLAN-PICKUP.md
        # phase E) -- "look at what is here"; step answers it with the
        # lines and spends no turn (C: ECMD_OK)
        return LookCommand()
    if key == "#loot":
        # C: '#loot' -> doloot, src/pickup.c (PLAN-PICKUP.md phase C,
        # decision 5).  The browser's movement set owns `l`, so the
        # container command rides C's own extended-command spelling.
        # The command is not built here: doloot asks C's getdir first
        # (the shared ladder's question, ui/prompts.ask("#loot") --
        # '.' the self), and Game.container_command resolves the floor
        # container at the square the answer names
        return None
    if key == "#kick":
        # C: '#kick' -> dokick, src/dokick.c (PLAN-KICK.md phase A);
        # the shared ladder's DIRECTION question answers it with a
        # KickCommand (the same key the console's '#kick' opens)
        return None
    if key == "#ride":
        # C: '#ride' -> doride, src/steed.c 177-193 (Wave 202); the
        # shared ladder's DIRECTION question answers it with a
        # RideCommand (the same key the console's '#ride' opens)
        return None
    if key == "#pray":
        # C: do_extcmd -> dopray, src/pray.c (the core's do_pray
        # answers it wherever an altar is missing -- C's misaligned
        # refusal)
        return PrayCommand()
    if key == "#offer":
        # C: do_extcmd -> dosacrifice, src/pray.c
        return OfferCommand()
    if key == "#talk":
        # C: do_extcmd -> dotal, src/shk.c (the shopkeeper talk; the
        # lone `t` is C's throw key now)
        return TalkCommand()
    if key == "#teleport":
        # C: '^T' / '#teleport' -> dotele (src/teleport.c 1033-1162).
        # The command is not built here: C's dotele can ask two
        # questions first (the level-teleporter trap's "Trigger it?"
        # y_n, 1046-1053, and the Teleport_control getlin level
        # prompt, 1190-1291 -- PLAN-ITEMS phase P), so Game.apply
        # opens them and the answer builds the TeleportCommand
        return None
    if key == ">":
        return StairsCommand(up=False)
    if key == "<":
        return StairsCommand(up=True)
    # the rest of the console's one-key commands (ui/console.read_command
    # binds the same letters; the prompt-driven ones are prompts.ask's)
    if key == "p":
        # C: 'p' -> dopay, src/shk.c
        return PayCommand()
    if key == "A":
        # C: 'A' -> doddoremarm, src/do_wear.c
        return TakeOffAllCommand()
    if key == "X":
        # C: '#twoweapon' -> dotwoweapon (a key here: no extended
        # commands in the port; lowercase x is the swap)
        return TwoWeaponCommand()
    if key == "x":
        # C: 'x' -> doswapweapon, src/wield.c
        return SwapCommand()
    return None


# ============================================================
# The frame
# ============================================================


def map_tiles(world: World) -> List[List[int]]:
    """The map half of a frame: one atlas tile per square.

    The order of the passes is ``ui.console.render``'s, which is C's:
    refresh the hero's memory (``display.docrt`` -- the window port
    calls it before a redraw), then paint ``Tile.glyph``, then float the
    visible monsters above the map (they are never remembered, C:
    ``see_monsters``).  The hero is drawn last of all, since it stands
    on the square it is on.

    The tty port's 'X' for a trap that just went off has no counterpart
    here, and does not need one: the trap's own tile is in the memory
    (core.display.map_trap), which is what C draws.
    """
    display.docrt(world)
    hero = world.hero
    visible: Dict[Pos, Monster] = {}
    for mon in world.actors.values():
        if mon.is_hero or not display.mon_visible(world, mon):
            continue
        visible[mon.pos] = mon
    rows: List[List[int]] = []
    for y in range(world.map.height):
        row: List[int] = []
        for x in range(world.map.width):
            pos = (x, y)
            here = visible.get(pos)
            if pos == hero.pos:
                row.append(tiles.mon_to_tile(hero))
            elif here is not None:
                row.append(tiles.mon_to_tile(here))
            else:
                row.append(tiles.glyph_to_tile(world.map.tile_at(pos).glyph))
        rows.append(row)
    return rows


def epilogue(world: World) -> str:
    """The last line of the game (main.py's, word for word: the web page
    shows the same endings).  The victory line is reached only by the
    stairs' win -- "all monsters cleared" is no longer an ending (the
    demo ends by reaching the bottom level)."""
    if world.over and not world.hero.alive:
        return "💀 HERO DEAD — Thanks for playing the NetHack demo!"
    if world.over:
        return "🎉 You have reached the bottom of the dungeon!"
    return ""


def view(
    world: World,
    log: Sequence[str],
    listing: Sequence[str] = (),
    question: Optional[prompts.Question] = None,
) -> Dict[str, object]:
    """The frame as JSON: the tiles, the status line, the pack, the
    log and the question in flight -- everything
    ``ui.console.render`` puts on the screen (plus the prompt, which the
    console reads from the keyboard instead)."""
    hero = world.hero
    weapon = wielded_of(world, hero.id)
    return {
        "tile_size": tiles.TILE_SIZE,
        "tiles_per_row": tiles.TILES_PER_ROW,
        "width": world.map.width,
        "height": world.map.height,
        "tiles": map_tiles(world),
        # the question C's getobj / getdir is asking, as buttons; None
        # when no command is halfway through
        "prompt": (
            prompts.prompt_for(world, question).as_json()
            if question is not None
            else None
        ),
        "level": world.lev,
        "max_level": world.max_lev,
        "turn": world.turn,
        # C's two tty status lines (botl.c do_statusline1 /
        # do_statusline2 -- the same two ui/console.py paints under the
        # map): the hero's name, rank and characteristics, then the
        # level, gold, HP / Pw / AC, Xp, the move counter and the
        # status conditions
        "statusline1": botl.do_statusline1(world),
        "statusline2": botl.do_statusline2(world),
        "hero": {
            "hp": hero.hp,
            "max_hp": hero.max_hp,
            "level": you(hero).ulevel,
            "xp": you(hero).uexp,
            "pw": you(hero).uen,
            "max_pw": you(hero).uenmax,
            "ac": uac(world, hero),
            "weapon": weapon.name if weapon is not None else "bare hands",
            # the hunger text is the hu_stat[] row, blank while not
            # hungry (C: botl.c prints it only when uhs != NOT_HUNGRY)
            "hunger": (
                ""
                if you(hero).uhs == HungerState.NOT_HUNGRY
                else HU_STAT[int(you(hero).uhs)].strip()
            ),
            # the running occupation (C: the go.occtxt bottom line)
            "occupation": (
                world.occupation.text if world.occupation is not None else ""
            ),
        },
        "inventory": invent.display_inventory(hero, ""),
        "listing": list(listing),
        "messages": list(log[-10:]),
        "over": world.over,
        "epilogue": epilogue(world),
    }


# ============================================================
# The game behind the server
# ============================================================


class Game:
    """One game: the World, its rng and the message log.

    The same three things ``main.main()`` keeps, plus the two things a
    round trip needs that a console loop does not: the listing of the
    last inventory key (the console prints it and carries on; here it
    goes back in the next frame) and the question in flight (the
    console's ``input()`` prompts).
    """

    def __init__(self, generator: str = DEMO, depth: int = DEFAULT_DEPTH) -> None:
        # the rng is the generator's choice, and main.make_rng is where
        # that decision lives (the demo cave draws through random.Random,
        # a generated level through the ported C rng).  Imported here,
        # not at module scope: ui must not sit above the shell in the
        # dependency order, and this is the one call it borrows.
        from main import make_rng

        self.rng = make_rng(generator)
        self.world = new_world(
            self.rng,
            midnight=midnight(),
            generator=generator,
            levels=depth,
            night=night(),
            moonphase=phase_of_the_moon(),
        )
        self.world.birth = getnow()
        self.log: List[str] = []
        self.listing: List[str] = []
        # the command that is halfway through (C: the getobj / getdir
        # prompt on the bottom line, which read_command answers with
        # input()); None when the next key is a fresh command
        self.question: Optional[prompts.Question] = None
        # the container the '#loot' ladder resolved (C's use_container
        # half works on it: the action question's item_id and the
        # stash question's container)
        self._loot_item_id: Optional[str] = None
        # the scroll whose getpos question is open (the COORD question
        # the coordinate-prompting scrolls ask after getobj, Wave 217)
        self._read_item_id: Optional[str] = None
        # the '#teleport' ladder's state (PLAN-ITEMS phase P): the
        # level-teleporter trap's "Trigger it?" y_n answer, held while
        # the getlin level prompt is open (None when no trap asked)
        self._teleport_trigger: Optional[bool] = None
        # the magic-marker write ladder's state (PLAN-ITEMS phase G):
        # the (marker, paper) pair held while the getlin TEXT question
        # is open (None when no write is pending)
        self._write_state: Optional[Tuple[str, str]] = None
        # the engrave ladder's state (PLAN-ITEMS phase F wave F2): the
        # (stylus, confirm) pair held while C's "Do you want to add to
        # the current engraving?" yn and the "What do you want to ...
        # here?" getlin are open (None when no engrave is pending)
        self._engrave_state: Optional[Tuple[Optional[str], Optional[bool]]] = None
        # the genocide read's state (PLAN-ITEMS phase E wave E1): the
        # scroll id held while its getlin TEXT question is open (None
        # when no genocide prompt is pending).  Unlike _read_item_id
        # (the COORD question's), the text answer rides the question's
        # key ("r"), not a coordinate branch in reply().
        self._genocide_item_id: Optional[str] = None

    def state(self) -> Dict[str, object]:
        """The current frame (GET /api/state)."""
        return view(self.world, self.log, self.listing, self.question)

    def save(self) -> bytes:
        """The save bytes for the current game (POST /api/save).

        Thin over the pure ``core.save.save_game`` (PLAN-SAVE-RESTORE
        phase C): the server writes no file -- the browser keeps the
        bytes.  ``SaveRefused`` propagates, so the route answers with
        the message and no blob."""
        return save_game(self.world, self.rng)

    def load(self, blob: bytes) -> Dict[str, object]:
        """Restore a save blob into this game (POST /api/load).

        ``restore_game`` runs first, so a bad blob raises before
        anything is replaced -- the game is left unchanged.  On
        success the world and the rng are the restored pair and the
        prompt / listing / log state is reset as a fresh game's
        (``__init__``: no question, no listing, empty log), then the
        new frame is returned."""
        world, rng = restore_game(blob)
        self.world = world
        # the restored rng is a random.Random or an Rng, the same two
        # streams make_rng picks -- the inferred attribute type
        self.rng = rng  # type: ignore[assignment]
        self.log = []
        self.listing = []
        self.question = None
        self._loot_item_id = None
        self._read_item_id = None
        self._teleport_trigger = None
        self._write_state = None
        self._engrave_state = None
        self._genocide_item_id = None
        return self.state()

    def apply(self, key: str) -> Dict[str, object]:
        """Apply one key press and return the resulting frame.

        A key is one of four things: the answer to the question on
        screen, the start of one (C: a getobj / getdir prompt), a
        command of its own, or nothing at all.  A listing key is
        answered from the world and costs no turn (C: ECMD_OK), exactly
        as ``main.main()`` does it; an unbound key changes nothing, and
        neither does anything sent after the game ended (the console's
        loop stops there, and step() has no "the hero is dead" case to
        run).
        """
        if self.world.over:
            return self.state()
        if self.world.occupation is not None:
            # C: while an occupation runs the bottom line shows the
            # occupation text and key input is queued (the occupation
            # consumes the turn) -- any key is a wait, as in the console
            self.question = None
            return self.run(WaitCommand())
        if self.question is not None:
            return self.reply(key)
        self.listing = []
        # the extended commands that ask a question (C: do_extcmd):
        # '#loot' is prompts.ask's own row -- the shared doloot getdir
        # (Game.reply resolves the container when it lands)
        question = prompts.ask(key)
        if question is not None:
            return self.open_question(question)
        if key == "#teleport":
            # C: '^T' / '#teleport' -> dotele (src/teleport.c
            # 1033-1162; PLAN-ITEMS phase P).  The two questions C can
            # ask first: the level-teleporter trap's "Trigger it?" y_n
            # (1046-1053) and the Teleport_control getlin level prompt
            # (1190-1291).  The page has no yn widget of its own, so
            # the y_n is the port's own question kind (YN, the '#kick'
            # steed query's shape) and the getlin is the shared TEXT
            # question; neither applies for a plain '#teleport', which
            # runs as-is.
            return self.open_teleport_question()
        command = command_for_key(key)
        if command is None:
            return self.state()
        if isinstance(command, ListCommand):
            if command.what == "I":
                # C: inventtype's yn_function prompt (invent.c 3973-3978)
                # needs a typed answer; a one-POST frame has no prompt
                # widget (the ladder lives in ui/console.py), so the
                # browser gets C's ESC answer -- the prompt on screen,
                # nothing listed (PLAN-INVENT phase F)
                self.log.append(invent.INVENT_TYPE_PROMPT)
                return self.state()
            self.listing = inventory_lines(self.world, command.what)
            return self.state()
        return self.run(command)

    def open_question(self, question: prompts.Question) -> Dict[str, object]:
        """Put a question on screen (C: getobj / getdir printing its
        prompt and waiting for a key).

        An empty pack is answered before the question is drawn: C's ``*``
        menu has nothing to list (display_pickinv's "Not carrying
        anything."), so there is no letter to offer and no turn is spent.
        A direction question (the door) does not care what the hero
        carries.
        """
        if prompts.nothing_to_ask(self.world, question):
            self.log.append(prompts.NOTHING_CARRIED)
            return self.state()
        self.question = question
        return self.state()

    def open_teleport_question(self) -> Dict[str, object]:
        """C: dotele's front questions (src/teleport.c 1033-1162;
        PLAN-ITEMS phase P), as questions on the page.

        The level-teleporter trap's "There is a level teleporter here.
        Trigger it?" y_n (C 1046-1053) opens first when the hero stands
        on a seen one -- the page's yn widget is the '#kick' steed
        query's shape (a YN question, 'y' the default); otherwise the
        Teleport_control getlin prompt (C 1190-1291) opens as the
        shared TEXT question.  A plain '#teleport' (no trap, no
        intrinsic) runs as-is: the command is built with no answer."""
        from core import teleport as _teleport
        from core.traps import t_at
        from core.types import TrapType

        trap = t_at(self.world, self.world.hero.pos)
        if (
            trap is not None
            and trap.seen
            and trap.trap_type is TrapType.LEVEL_TELEPORTER
        ):
            self._teleport_trigger = True
            self.question = prompts.Question(key="#teleport", want=prompts.YN)
            return self.state()
        prompt = _teleport.teleport_control_prompt(self.world)
        if prompt is not None:
            self._teleport_trigger = None
            self.question = prompts.text_question("#teleport", prompt)
            return self.state()
        return self.run(TeleportCommand())

    def container_command(self, dx: int, dy: int) -> Dict[str, object]:
        """C: doloot (src/pickup.c 2169; PLAN-PICKUP.md phase C):
        the getdir answer names the square, and the floor container on
        it is the one C's use_container works on -- then the action
        question ("look / take out / put in") opens (C's yn_function
        ladder, 3081-3132, collapsed to the three answers the core
        has: PLAN-PICKUP §5.1, no menu widget; the console's
        `_container_command` carries the same three answers behind its
        `input()`).  An empty square is C's own refusal line (C 2339),
        and no turn is spent on any of it -- the command runs only
        when the action is answered.
        """
        from core import mkobj

        pos = (self.world.hero.pos[0] + dx, self.world.hero.pos[1] + dy)
        cont = None
        for item in self.world.items_at(pos):
            if mkobj.is_container(item):
                cont = item
                break
        if cont is None:
            # C's doloot_core answers the empty square itself
            # (pickup.c 2339)
            self.log.append("You have to be at a container to loot it.")
            return self.state()
        self._loot_item_id = cont.id
        # C's use_container menu question, as a question on the page
        # (the prompt module's own text: "What do you want to do with
        # it?" -- C's "What do you want to do with it? [:oibrs nq or
        # ?]", 3081-3132, without the menu letters this port has no
        # widget for)
        self.question = prompts.Question(
            key="#loot", want=prompts.ITEM, word="do with it"
        )
        return self.state()

    def reply(self, key: str) -> Dict[str, object]:
        """Answer the question on screen: the next question, the command
        the answers add up to, or C's refusal line.

        One key is one step of the ladder (``prompts.reply``) -- the very
        same step the console's ``prompts.interview`` loops over, so the
        retry rules and the refusal lines cannot drift between the two
        front-ends.  The lines C prints are this front-end's messages:
        there is no prompt line at the bottom of a page, so they go in the
        log box.
        """
        question = self.question
        assert question is not None
        if question.key == "#engrave" and question.want == prompts.YN:
            # C's "Do you want to add to the current engraving?"
            # yn_function (engrave.c 1142-1148): 'n' overwrites / wipes,
            # anything else (C's default 'y') appends, ESC / 'q' is
            # Never mind (C's ECMD_OK, no turn).  The yn is the port's
            # own question kind (the '#teleport' trigger's shape) --
            # prompts.answer's YN branch is kick / teleport-specific, so
            # the key is read here.
            stylus_id, _ = self._engrave_state or (None, None)
            if key in ("n", "N"):
                confirm: Optional[bool] = False
            elif key in ("q", "Q") or key in prompts.CANCEL_KEYS:
                confirm = None
            else:
                confirm = True
            self._engrave_state = (stylus_id, confirm)
            self.question = None
            if confirm is None:
                # C's 'q': Never mind (ECMD_OK, no turn)
                return self.state()
            return self._engrave_text_step(stylus_id, confirm)
        outcome = prompts.reply(self.world, question, key)
        self.question = outcome.question
        self.log.extend(outcome.lines)
        if question.want == prompts.COORD:
            # the coordinate question's answer (C: getpos returned): the
            # scroll that asked it builds its ReadCommand now (the
            # skilled fireball's aim builds a CastCommand with the
            # coord, the same precedent)
            item_id = self._read_item_id
            self._read_item_id = None
            if outcome.coord is None or item_id is None:
                return self.state()
            if question.key == "Z":
                return self.run(
                    CastCommand(book_id=item_id, direction=None, coord=outcome.coord)
                )
            return self.run(ReadCommand(item_id, outcome.coord))
        if question.key == "#teleport":
            # C: dotele's two front questions (src/teleport.c
            # 1033-1162; PLAN-ITEMS phase P)
            if question.want == prompts.YN:
                # the level-teleporter trap's "Trigger it?" y_n: 'y'
                # (or C's default) triggers, 'n' / ESC falls through
                # to the horizontal teleport.  The getlin prompt opens
                # next when the hero has Teleport_control.
                assert isinstance(outcome.command, TeleportCommand)
                trigger = outcome.command.trigger
                self._teleport_trigger = trigger
                from core import teleport as _teleport

                prompt = _teleport.teleport_control_prompt(self.world)
                if prompt is not None:
                    self.question = prompts.text_question("#teleport", prompt)
                    return self.state()
                return self.run(TeleportCommand(trigger=trigger))
            # the TEXT question's answer: the getlin line IS the
            # destination (C 1190-1291); ESC is Never mind
            if outcome.text is None:
                self._teleport_trigger = None
                return self.state()
            trig = self._teleport_trigger
            self._teleport_trigger = None
            return self.run(TeleportCommand(destination=outcome.text, trigger=trig))
        if self._write_state is not None and question.want == prompts.TEXT:
            # C: dowrite's getlin (write.c 125-127) -- the typed line IS
            # the answer; ESC is Never mind (C's getlin cancel, which
            # spends a turn -- the port's state() leaves it unspent, the
            # #teleport precedent)
            marker_id, paper_id = self._write_state
            self._write_state = None
            if outcome.text is None:
                return self.state()
            return self.run(
                ApplyCommand(
                    item_id=marker_id, paper_id=paper_id, write_text=outcome.text
                )
            )
        if self._engrave_state is not None and question.want == prompts.TEXT:
            # C: doengrave's getlin (engrave.c 1209-1211) -- the typed
            # line IS the answer; ESC is C's getlin cancel (ECMD_TIME,
            # no line -- the #teleport precedent)
            stylus_id, confirm = self._engrave_state
            self._engrave_state = None
            return self.run(
                EngraveCommand(stylus_id=stylus_id, text=outcome.text, confirm=confirm)
            )
        if self._genocide_item_id is not None and question.want == prompts.TEXT:
            # C: the genocide getlin (read.c 2855 / 2652) -- the typed
            # line IS the answer; ESC is C's quitchar (the #teleport
            # precedent: the command runs with no answer, the
            # decision-5 collapse answering)
            item_id = self._genocide_item_id
            self._genocide_item_id = None
            return self.run(ReadCommand(item_id, answer=outcome.text))
        if isinstance(outcome.command, EngraveCommand):
            # C: doengrave's two follow-up questions (engrave.c
            # 1142-1148 the yn, 1209-1211 the getlin) -- the yn opens
            # first when C would ask it (the pure gate), then the getlin
            # when C would prompt (the pure gate); a plain engrave
            # (no engraving underfoot, no prompt) runs as-is
            return self._engrave_yn_step(outcome.command)
        if question.key == "#kick" and question.want == prompts.DIRECTION:
            # C's dokick.c 1273-1280 (Wave 276): the MOUNTED hero's
            # kick is answered by C's "Kick your steed?" yn_function
            # -- a second question carrying the chosen direction; the
            # non-mounted kick runs as-is
            if (
                outcome.question is None
                and isinstance(outcome.command, KickCommand)
                and you(self.world.hero).usteed is not None
            ):
                self.question = prompts.steed_kick_question(
                    (outcome.command.dx, outcome.command.dy)
                )
                return self.state()
        if question.key == "#kick" and question.want == prompts.YN:
            # the yn landed: 'y' (or C's default) builds the
            # KickCommand with confirm=True; 'n' / ESC is C's ECMD_OK
            # (the direction keystroke cancelled -- no turn, no state)
            if outcome.command is None:
                return self.state()
            assert isinstance(outcome.command, KickCommand)
            return self.run(outcome.command)
        if question.key == "#loot":
            # the '#loot' ladder's two questions, told apart by their
            # word (the direction question is the one prompts.ask
            # opened; the item question is use_container's menu):
            if question.want == prompts.DIRECTION:
                # doloot's getdir landed: the square it names is the
                # one container_command resolves
                if outcome.question is None and outcome.command is not None:
                    if isinstance(outcome.command, MoveCommand):
                        return self.container_command(
                            outcome.command.dx, outcome.command.dy
                        )
                return self.state()
            if question.word == "stash":
                # C's getobj("stash", stash_ok), pickup.c 3183-3192
                from core.pickup import stash_ok

                cont = (
                    self.world.items.get(self._loot_item_id)
                    if self._loot_item_id is not None
                    else None
                )
                put = (
                    self.world.items.get(outcome.command.item_id)
                    if isinstance(outcome.command, ContainerCommand)
                    and outcome.command.item_id
                    else None
                )
                if put is None or cont is None or not stash_ok(self.world, cont, put):
                    self.log.append("That is a silly thing to stash.")
                    return self.state()
                assert self._loot_item_id is not None
                return self.run(
                    ContainerCommand(
                        item_id=self._loot_item_id, action="i", put_id=put.id
                    )
                )
            # the container's action answer (C's use_container menu,
            # 3081-3132): the command IS the answer, so it runs here --
            # except "put in", which asks the object to stash first
            if outcome.command is None:
                return self.state()
            assert isinstance(outcome.command, ContainerCommand)
            assert outcome.command.item_id is not None
            self._loot_item_id = outcome.command.item_id
            if outcome.command.action == "i":
                self.question = prompts.Question(
                    key="#loot", want=prompts.ITEM, word="stash"
                )
                return self.state()
            return self.run(outcome.command)
        if outcome.command is None:
            return self.state()
        if isinstance(outcome.command, ReadCommand):
            asked = self.open_read_coord(outcome.command)
            if asked is not None:
                return asked
            asked = self.open_read_text(outcome.command)
            if asked is not None:
                return asked
        if isinstance(outcome.command, CastCommand):
            asked = self.open_cast_coord(outcome.command)
            if asked is not None:
                return asked
        if (
            isinstance(outcome.command, ApplyCommand)
            and outcome.command.paper_id is not None
        ):
            # C: dowrite's getlin (write.c 125-127) -- the "What type
            # of %s do you want to write?" TEXT question (PLAN-ITEMS
            # phase G); the answer fills write_text and the command runs
            from core import write as _write

            self._write_state = (
                outcome.command.item_id,
                outcome.command.paper_id,
            )
            self.question = prompts.text_question(
                "a", _write.write_prompt(self.world, outcome.command.paper_id)
            )
            return self.state()
        return self.run(outcome.command)

    def _engrave_yn_step(self, cmd: EngraveCommand) -> Dict[str, object]:
        """C's "Do you want to add to the current engraving?" yn
        (engrave.c 1142-1148), as a question on the page -- the
        '#teleport' trigger's YN shape.  When C would not ask (the pure
        gate answers None), the getlin step opens directly."""
        from core import engrave as _engrave

        question = _engrave.engrave_add_question(self.world, "player", cmd.stylus_id)
        if question is None:
            return self._engrave_text_step(cmd.stylus_id, True)
        self._engrave_state = (cmd.stylus_id, None)
        self.question = prompts.Question(key="#engrave", want=prompts.YN)
        self.log.append(question)
        return self.state()

    def _engrave_text_step(
        self, stylus_id: Optional[str], confirm: Optional[bool]
    ) -> Dict[str, object]:
        """C's "What do you want to %s the %s here?" getlin
        (engrave.c 1209-1211), as the shared TEXT question.  When C
        would not prompt (the pure gate answers None), the command runs
        as-is (no text -- C's ptext-False arms)."""
        from core import engrave as _engrave

        prompt = _engrave.engrave_prompt(self.world, "player", stylus_id)
        if prompt is None:
            return self.run(
                EngraveCommand(stylus_id=stylus_id, text=None, confirm=confirm)
            )
        self._engrave_state = (stylus_id, confirm)
        self.question = prompts.text_question("#engrave", prompt)
        return self.state()

    def open_cast_coord(self, cmd: CastCommand) -> Optional[Dict[str, object]]:
        """C: throwspell's getpos ask behind the skilled fireball
        (spell.c 1421-1422 / 1654-1702), the web twin of the console's
        ``_cast_coord_command``: the core's pure helper names the aim
        line (None for every other book / the unskilled arm), and the
        COORD question's answer rides the CastCommand's ``coord``."""
        from core import spells

        item = self.world.items.get(cmd.book_id)
        if item is None:
            return None
        line = spells.cast_coord_prompt(self.world, item)
        if line is None:
            return None
        self.log.append(line)
        hero = self.world.hero
        question, lines = prompts.coordinate_question(
            self.world, "Z", hero.pos[0], hero.pos[1], goal="the desired position"
        )
        self.log.extend(lines)
        self.question = question
        self._read_item_id = cmd.book_id
        return self.state()

    def open_read_coord(self, cmd: ReadCommand) -> Optional[Dict[str, object]]:
        """C: the coordinate-prompting scrolls ask getpos after getobj
        chose the scroll (the blessed scroll of fire's explosion centre,
        read.c 1898-1906; the stinking cloud, 3087-3102; the controlled
        teleport, teleport.c 872-905).

        The prompt line is the core's pure helper (the console asks the
        same one), and the question on the page is the shared COORD
        question.  None when this scroll asks nothing -- the ReadCommand
        runs as-is (its collapse to the hero's own square)."""
        from core import scrolls, teleport

        item = self.world.items.get(cmd.item_id)
        if item is None:
            return None
        line = scrolls.scroll_coord_prompt(self.world, item)
        if line is None and item.scroll_type is ScrollType.TELEPORTATION:
            # C's scrolltele controlled prompt (teleport.c 872-905) is
            # a doread pre-seffects arm (read.c 365-577, the named
            # read-arms skip): it asks only for teleportation scrolls,
            # never for a blessed genocide scroll -- whose own prompt
            # is the class getlin (open_read_text below)
            line = teleport.scrolltele_prompt(self.world, item)
        if line is None:
            return None
        self.log.append(line)
        hero = self.world.hero
        question, lines = prompts.coordinate_question(
            self.world, "r", hero.pos[0], hero.pos[1], goal="the desired position"
        )
        self.log.extend(lines)
        self.question = question
        self._read_item_id = cmd.item_id
        return self.state()

    def open_read_text(self, cmd: ReadCommand) -> Optional[Dict[str, object]]:
        """C: the getlin pre-ask a genocide scroll makes after getobj
        chose it: the class prompt for a blessed read
        (``do_class_genocide``, read.c 2652) and the species prompt for
        a plain / cursed read (``do_genocide``, read.c 2855).

        The prompt line is the core's pure helper (the console asks the
        same one), and the question on the page is the shared TEXT
        question.  None when this scroll asks for no text answer -- the
        ReadCommand runs as-is (its decision-5 collapse)."""
        from core import scrolls

        item = self.world.items.get(cmd.item_id)
        if item is None:
            return None
        line = scrolls.genocide_prompt(self.world, item)
        if line is None:
            return None
        self.log.append(line)
        self.question = prompts.text_question("r", line)
        self._genocide_item_id = cmd.item_id
        return self.state()

    def run(self, command: Command) -> Dict[str, object]:
        """Step the world once (the console loop's body)."""
        for event in step(self.world, command, self.rng):
            if isinstance(event, MessageEvent):
                self.log.append(event.text)
            elif isinstance(event, GameOverEvent):
                self.log.append(event.reason)
        if self.world.over:
            # the console's loop ends here, so no question outlives it
            self.question = None
        return self.state()


# ============================================================
# The HTTP bits
# ============================================================

# the page's files, by URL (all of them live next to this module)
STATIC: Dict[str, str] = {
    "/": "index.html",
    "/index.html": "index.html",
    "/game.js": "game.js",
    "/style.css": "style.css",
}

MIME = {
    ".bmp": "image/bmp",
    ".css": "text/css; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
}


def make_handler(game: Game, atlas: Optional[Path]) -> Type[BaseHTTPRequestHandler]:
    """The request handler, closed over the game and the atlas path
    (one server, one game)."""

    class Handler(BaseHTTPRequestHandler):
        server_version = "pyhack"
        protocol_version = "HTTP/1.0"

        def _send(self, body: bytes, mime: str, status: int = 200) -> None:
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, payload: object, status: int = 200) -> None:
            self._send(json.dumps(payload).encode("utf-8"), "application/json", status)

        def _text(self, status: int, text: str) -> None:
            self._send(text.encode("utf-8"), "text/plain; charset=utf-8", status)

        def _file(self, path: Path) -> None:
            self._send(
                path.read_bytes(), MIME.get(path.suffix, "application/octet-stream")
            )

        def do_GET(self) -> None:  # noqa: N802 (BaseHTTPRequestHandler API)
            path = urlparse(self.path).path
            if path == "/api/state":
                self._json(game.state())
                return
            if path == "/nhtiles.bmp":
                if atlas is None or not atlas.is_file():
                    self._text(404, ATLAS_HELP.format(path=atlas or DEFAULT_ATLAS))
                    return
                self._file(atlas)
                return
            name = STATIC.get(path)
            if name is None:
                self._text(404, f"no such page: {path}\n")
                return
            self._file(ASSETS / name)

        def do_POST(self) -> None:  # noqa: N802 (BaseHTTPRequestHandler API)
            path = urlparse(self.path).path
            if path == "/api/save":
                self._handle_save()
                return
            if path == "/api/load":
                self._handle_load()
                return
            if path != "/api/command":
                self._text(404, "no such endpoint\n")
                return
            length = int(self.headers.get("Content-Length") or 0)
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
                key = payload["key"]
            except (ValueError, KeyError, TypeError):
                self._json({"error": "want a JSON body of the form {key: ...}"}, 400)
                return
            if not isinstance(key, str):
                self._json({"error": "key must be a string"}, 400)
                return
            self._json(game.apply(key))

        def _read_json_body(self) -> Optional[object]:
            """The request body parsed as JSON (None when it is not)."""
            length = int(self.headers.get("Content-Length") or 0)
            try:
                return json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                return None

        def _handle_save(self) -> None:
            # no body needed: the save is the game as it stands, and
            # the browser keeps the bytes (the server writes no file)
            try:
                blob = game.save()
            except SaveRefused as exc:
                # the message and NO blob (core/save.py's refusal)
                self._json({"error": str(exc)}, 409)
                return
            self._json({"blob": base64.b64encode(blob).decode("ascii")})

        def _handle_load(self) -> None:
            payload = self._read_json_body()
            if not isinstance(payload, dict) or not isinstance(
                payload.get("blob"), str
            ):
                self._json({"error": "want a JSON body of the form {blob: ...}"}, 400)
                return
            try:
                blob = base64.b64decode(payload["blob"], validate=True)
                frame = game.load(blob)
            except (
                binascii.Error,
                ValueError,
                pickle.UnpicklingError,
                EOFError,
                TypeError,
            ) as exc:
                # a bad blob leaves the game unchanged: Game.load
                # restores before it replaces anything
                self._json({"error": str(exc)}, 400)
                return
            self._json(frame)

    return Handler


# ============================================================
# The entry point
# ============================================================


def parse_args(argv: Sequence[str]) -> Tuple[str, int, Optional[Path], int]:
    """(generator, port, atlas, depth) from the command line.

    The generator flags are main.py's (``--mklev`` / ``--cavern``, the
    default the pinned demo cave); ``--port N`` picks the port,
    ``--tiles PATH`` the atlas and ``--depth N`` the dungeon depth
    (main.depth_arg parses that one, so the two front-ends agree).
    """
    from main import depth_arg

    generator = MKLEV if "--mklev" in argv else (CAVERN if "--cavern" in argv else DEMO)
    depth = depth_arg(argv)
    port = 8000
    if "--port" in argv:
        position = list(argv).index("--port")
        try:
            port = int(argv[position + 1])
        except (IndexError, ValueError):
            raise SystemExit("--port wants a number")
    tiles_path: Optional[Path] = None
    if "--tiles" in argv:
        position = list(argv).index("--tiles")
        try:
            tiles_path = Path(argv[position + 1])
        except IndexError:
            raise SystemExit("--tiles wants a path")
    elif os.environ.get(ATLAS_ENV):
        tiles_path = Path(os.environ[ATLAS_ENV])
    else:
        tiles_path = DEFAULT_ATLAS
    return generator, port, tiles_path, depth


def serve(
    generator: str = DEMO,
    port: int = 8000,
    atlas: Optional[Path] = None,
    depth: int = DEFAULT_DEPTH,
) -> None:
    """Run the server until interrupted."""
    game = Game(generator, depth)
    if atlas is None or not atlas.is_file():
        sys.stderr.write(ATLAS_HELP.format(path=atlas or DEFAULT_ATLAS))
    else:
        print(f"   tiles: {atlas}")
    handler = make_handler(game, atlas)
    httpd = HTTPServer(("127.0.0.1", port), handler)
    print(f"🎮 PyHack web UI on http://127.0.0.1:{port}/ (generator: {generator})")
    print(f"   {depth} levels, --depth N for another dungeon; Ctrl-C stops")
    print("   arrows / hjklyubn to move, g pick up, s search the ring,")
    print("   > < the stairs, . or Enter waits, i lists the pack")
    print("   W wear, T take off, w wield, q quaff, r read, e eat, z zap,")
    print("   Z cast, Q ready, t throw, d drop, c close -- each asks which")
    print("   item (and z / Z / t / c the direction) with clickable buttons;")
    print("   the extended commands work here too: #kick, #loot, #talk,")
    print("   #pray, #offer, #teleport, #ride -- type '#', then the name,")
    print("   one key per POST; #kick, #ride and #loot then ask the direction")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n   bye")
    finally:
        httpd.server_close()


def main(argv: Optional[Sequence[str]] = None) -> None:
    """``python -m ui.web`` -- the entry point."""
    serve(*parse_args(sys.argv[1:] if argv is None else argv))


if __name__ == "__main__":
    main()
