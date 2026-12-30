"""The port's questions: C's getobj(), getdir() and getlin(), for both
front-ends.

A command C cannot run from one keystroke asks a question first: the
object comes from ``getobj()`` (src/invent.c 1751-2089, "What do you
want to wear? [c d e or ?*]"), the direction from ``getdir()``
(src/cmd.c 3965, "In what direction?"), and the free text from
``getlin()`` (src/windows.c 1868-1903 -- "What type of scroll do you
want to write?", write.c 127).  Both front-ends ask *these* questions;
only the answering differs:

  - ``ui/console.py`` reads a *line* per answer (``input()`` inside
    ``read_command``): ``Wc`` is C's ``W`` and then ``c`` at the prompt,
    and a bare ``W`` asks for the letter;
  - ``ui/web/server.py`` has no line to read -- one keystroke is one
    POST -- so the question travels to the page: the frame carries its
    text and its answers as buttons, and the next POST is the answer
    (``Game.reply``).

This module is the question half only: which objects C's ``obj_ok``
callbacks would suggest, the prompt text C prints, and what an answer
turns into.  The keymap half -- which key opens which question, and
what a *bare* key means -- stays in the two front-ends, because they
differ: the console's lone ``w`` unwields and lone ``Q`` quits, its
``d<args>`` / ``D<args>`` carry C's count prefix and batch comma, and it
is one line per prompt where a browser is one key per POST.

The three C shapes being ported:

    getobj(word, obj_ok, flags)  "What do you want to %s? [%s or ?*]"
                                 (src/invent.c 1751-2089; the prompt is
                                 1919-1935 and the letters in the
                                 brackets are the objects whose callback
                                 answers GETOBJ_SUGGEST)
    getdir((char *) 0)           "In what direction?" (src/cmd.c 3965)
    getlin(query, bufp)          the free-text answer (src/windows.c
                                 1868-1903; the prompt is the caller's
                                 query line, PLAN-ITEMS phase P)

Deliberate simplifications (documented, not bugs):

  - the suggested letters *are* the choices; C also keeps a "downplayed"
    list (GETOBJ_DOWNPLAY, the ``altlets`` buffer) and a ``?`` menu.
    Answering with a carried letter that was not suggested still works
    -- getobj takes any letter and lets the callback reject it with C's
    ``silly_thing`` line (invent.c 2094) -- so no object is unreachable
    through the prompt.
  - the count prefix (``3a``) and the ``?`` / ``*`` menu keys stay the
    console's: a click has no digits in front of it.  Where C prints
    "[*]" and shows the pack in a menu (nothing suggested, invent.c
    1931-1934), the pack's letters go in the brackets instead.
  - the wield and quiver prompts offer C's HANDS_SYM entry (``-``,
    getobj's ``hands_obj``), which is where the console's lone ``w``
    (unwield) and lone ``Q`` (empty the quiver) went.
  - a direction prompt answers with a *movement* keystroke, because that
    is what C's getdir() reads (``gc.Cmd.dirchars`` is the vi set,
    ``sdir[]`` at cmd.c 3354): ``h j k l y u b n``, and the arrows (free
    in the browser; the console translates the terminal's escape
    sequences, ui.console._answer_key).  The console's old compass words
    (``ne`` / ``sw``) are gone from both ports: they collide with the vi
    set on ``n`` / ``s``.  The throw's third axis is C's own ``<`` / ``>``
    (the last two entries of ``sdir[]``, cmd.c 4213) for the same reason
    -- the console's old ``u`` / ``d`` are the vi keys for north-east and
    nothing.
  - ESC cancels (``Never_mind``, the quitchar of every prompt); an
    empty line at the console's prompt means the same thing.  At a text
    question the answer is a whole line (C's getlin), and the line is
    mungspaces'd where C's caller mungspaces it (write.c 128).

The two front-ends differ in *how* they ask, never in what they ask:
the ladder itself -- the retry loop, the refusals, "Never mind." --
is ``reply`` (one key at the open question, as data) and ``interview``
(that step in a loop, for a front-end that can block).  The console
hands ``interview`` a ``Host`` with ``input()`` behind it; the web port
calls ``reply`` once per POST and keeps the lines for the next frame.
So a new front-end -- or a new refusal -- is written once.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Protocol, Tuple, Union

from core import getpos, invent
from core.commands import (
    ApplyCommand,
    CastCommand,
    CloseCommand,
    Command,
    ContainerCommand,
    DropCommand,
    EatCommand,
    EngraveCommand,
    FireCommand,
    KickCommand,
    MoveCommand,
    QuaffCommand,
    QuiverCommand,
    ReadCommand,
    RideCommand,
    TakeOffCommand,
    TeleportCommand,
    ThrowCommand,
    WearCommand,
    WieldCommand,
    ZapCommand,
)
from core.lock import LOCK_TOOL_OTYPS
from core.objects import ObjClass, ObjType
from core.spells import SPELL_ZAPS
from core.write import write_ok
from core.types import Direction, Item, World
from core.worn import W_ACCESSORY, W_ARMOR

# ============================================================
# The questions
# ============================================================

# what a command can be asked for: an object (getobj), a direction
# (getdir), or the direction *with its third axis* (the throw, C: u.dz;
# the `f` fire prompt is the same shape -- C's dofire throws through
# the same getdir, dothrow.c 371 / the shared throwit)
ITEM = "item"
DIRECTION = "direction"
THROW = "throw"
YN = "yn"  # C's yn_function (the '#kick' steed query, Wave 276)
# the coordinate question (C: getpos) -- the third want beside the two
# C's getobj / getdir ask; the answer is a core.getpos.GetposResult
COORD = "coord"
# the text question (C: getlin, windows.c 1868-1903) -- the fourth want
# (PLAN-ITEMS phase P): the answer is the typed LINE itself, trimmed by
# mungspaces where C trims it (write.c 128); ESC is C's quitchar
TEXT = "text"

# C's HANDS_SYM: the "no object" entry of getobj() (invent.c getobj's
# hands_obj), and the key both front-ends send for it (`-` typed, or a
# click on the page's first button)
HANDS_SYM = "-"

# the cancel key (C: ESC, the quitchar of both prompts).  A browser
# sends the DOM key name, a terminal the bare byte, and an empty line
# at the console's prompt is the console's third spelling of it.
CANCEL = "Escape"
CANCEL_KEYS = frozenset({CANCEL, "\x1b"})

# C's lines for the ladder below, in one place so the two front-ends
# cannot drift apart: Never_mind (the quitchar of both prompts),
# display_pickinv's empty pack, getobj's retry loop (invent.c
# 2058-2062) and getdir's give-up line (cmd.c 4116).
NEVER_MIND = "Never mind."
NOTHING_CARRIED = "Not carrying anything."
NO_SUCH_OBJECT = "You don't have that object."
STRANGE_DIRECTION = "What a strange direction!"


def silly_thing(word: str) -> str:
    """C: invent.c 2094's silly_thing() -- what getobj prints when the
    command's obj_ok callback refuses the object it was handed."""
    return f"That is a silly thing to {word}."


@dataclass(frozen=True)
class Choice:
    """One answer: the key to send back, and what that key picks (C:
    one line of the inventory menu).  The page draws one button each;
    the console's prompt lists the keys."""

    key: str
    label: str


@dataclass(frozen=True)
class CoordAsk:
    """The loop-invariant arguments of a coordinate question (C:
    getpos's ``goal`` and ``force``); the cursor square itself is
    ``World.getpos_state``'s (C's ``gg.getposx`` / ``gg.getposy``)."""

    goal: str = "desired location"
    force: bool = True


@dataclass(frozen=True)
class TextAsk:
    """The loop-invariant arguments of a text question (C: getlin's
    ``query`` -- the prompt line, and the ``bufp`` it fills).

    ``prompt`` is C's query line; ``key`` is the command letter that
    asked (the Question's own field carries it too); ``default`` is C's
    preloaded answer (``*buf`` before getlin clears it on the second
    pass, teleport.c 1209) and ``trim`` is whether C's caller runs
    ``mungspaces`` on the answer (write.c 128 does; teleport.c's level
    prompt does not)."""

    prompt: str = ""
    key: str = ""
    default: str = ""
    trim: bool = True


@dataclass(frozen=True)
class Question:
    """A command that is halfway through (C: the getobj() / getdir()
    prompt sitting at the bottom of the screen).

    ``key`` is the command letter that opened it, so the ladder that
    builds the command can stay in one place (``ui/web/server.py``'s
    ``Game.apply``, ``ui/console.read_command``) while the prompt itself
    is built here.
    """

    key: str  # the command letter that asked: "W", "z", "c", ...
    want: str  # ITEM / DIRECTION / THROW / COORD / YN / TEXT
    word: str = ""  # C's getobj word: "wear", "zap", ...
    item_id: str = ""  # the object already chosen, once there is one
    coord: Optional[CoordAsk] = None  # the coordinate question's args
    text: Optional[TextAsk] = None  # the text question's args (phase P)
    # the command's own data, carried through a multi-question ladder
    # (the '#kick' steed query holds the chosen direction, Wave 276)
    payload: object = None


@dataclass(frozen=True)
class Refusal:
    """An answer the game will not take: the line to print, and whether
    the question stays open.

    Both halves are C's: getobj loops on "You don't have that object."
    (invent.c 2058-2062) while getdir returns 0 on a key it cannot use
    ("What a strange direction!", cmd.c 4116).
    """

    text: str
    again: bool = False


@dataclass(frozen=True)
class Prompt:
    """A rendered question: C's prompt text and the letters it will
    hear -- what ``/api/state`` hands the page, and what the console
    prints before ``input()``."""

    kind: str  # ITEM / DIRECTION / THROW
    text: str
    choices: Tuple[Choice, ...]

    def as_json(self) -> Dict[str, object]:
        return {
            "kind": self.kind,
            "text": self.text,
            "choices": [{"key": c.key, "label": c.label} for c in self.choices],
        }


@dataclass(frozen=True)
class StillOpen:
    """The question stays open AND this pass printed lines (the getpos
    loop's toggles: C's plines between two keystrokes)."""

    question: Question
    lines: Tuple[str, ...] = ()


# what answering a Question produces: the next question, the command the
# answers add up to, a refusal, a still-open question with lines, the
# finished coordinate, the finished text -- or None for "never mind"
Answer = Union[Question, Command, Refusal, StillOpen, getpos.GetposResult, str, None]


# ============================================================
# C's getobj() callbacks (the obj_ok functions)
# ============================================================

# C: equip_ok's is_worn test -- the armor and accessory slots
WORN = W_ARMOR | W_ACCESSORY


def _worn(item: Item) -> bool:
    """Whether the item occupies an armor / accessory slot (C: equip_ok's
    ``is_worn``, do_wear.c 3413)."""
    return bool(item.owornmask & WORN)


def wear_ok(item: Item) -> bool:
    """C: do_wear.c wear_ok -> equip_ok(obj, FALSE, FALSE): armor, rings
    and amulets, and never something already worn (the 'W' of C's W/P
    pair -- the port folds 'P' into it, core.commands.WearCommand)."""
    if _worn(item):
        return False
    return item.oclass in (ObjClass.ARMOR, ObjClass.RING, ObjClass.AMULET)


def takeoff_ok(item: Item) -> bool:
    """C: do_wear.c takeoff_ok -> equip_ok(obj, TRUE, FALSE).  C offers
    only armor here and downplays the accessories (those are the P / R
    pair); the port folds 'R' into 'T' the way it folds 'P' into 'W', so
    anything worn is a candidate."""
    return _worn(item)


def wield_ok(item: Item) -> bool:
    """C: wield.c wield_ok -- the weapon class (C's ``is_weptool`` half
    is dead here: pyhack's table has one generic TOOL row)."""
    return item.oclass == ObjClass.WEAPON


def quaff_ok(item: Item) -> bool:
    """C: potion.c drink_ok -- potions."""
    return item.oclass == ObjClass.POTION


def read_ok(item: Item) -> bool:
    """C: read.c read_ok -- scrolls and spellbooks."""
    return item.oclass in (ObjClass.SCROLL, ObjClass.SPBOOK)


def eat_ok(item: Item) -> bool:
    """C: eat.c eat_ok -> is_edible: the food class."""
    return item.oclass == ObjClass.FOOD


def zap_ok(item: Item) -> bool:
    """C: zap.c zap_ok -- wands."""
    return item.oclass == ObjClass.WAND


def cast_ok(item: Item) -> bool:
    """C: what docast() offers is the spell menu (spell.c getspell), one
    entry per known spell; the port's spells live in the books, so the
    books are the candidates."""
    return item.oclass == ObjClass.SPBOOK


def ready_ok(item: Item) -> bool:
    """C: wield.c ready_ok -- C suggests the ammunition and downplays
    the rest; the quiver accepts more than ammo (core.wield), so the
    whole pack is offered here."""
    return True


def throw_ok(item: Item) -> bool:
    """C: dothrow.c throw_ok -- nearly everything can be thrown.  C only
    downplays the single wielded weapon and prefers the boomerang, both
    of which need the world to look at."""
    return True


def drop_ok(item: Item) -> bool:
    """C: do.c any_obj_ok -- anything carried can be dropped."""
    return True


# ============================================================
# The item commands (C: one getobj() call each)
# ============================================================

ObjOk = Callable[[Item], bool]


@dataclass(frozen=True)
class ItemCommand:
    """One ``command letter + object`` pair: the word C passes to
    getobj(), the callback that picks the suggested letters, and whether
    the hands entry is one of them."""

    word: str
    ok: ObjOk
    hands: bool = False  # C: the callback SUGGESTS HANDS_SYM ('-')


def engrave_ok(item: Item) -> bool:
    """C: engrave.c#stylus_ok -- the getobj("write with") callback for
    `E`.  C SUGGESTs the weapons / wands / gems / rings and the towel
    / magic marker, DOWNPLAYs the rest; the port's collapse (the
    write_ok / apply_ok precedent): the callback answers the SUGGEST
    set and a letter outside it is C's EXCLUDE_SELECTABLE refusal
    (``_after_item`` carries the line)."""
    from core.engrave import stylus_ok

    return stylus_ok(item) == 1


def apply_ok(item: Item) -> bool:
    """C: apply.c#apply_ok -- the getobj callback for `a`.  C suggests
    every tool, wand and spellbook (the doapply branches this port has
    not ported); the port suggests the three lock tools its `a` answers
    (PLAN-KICK.md phase B) plus the magic marker (PLAN-ITEMS phase G --
    C's doapply routes MAGIC_MARKER to dowrite, apply.c 4362-4364),
    and a letter outside them is C's EXCLUDE_SELECTABLE refusal
    ("Sorry, I don't know how to use that.", apply.c 4209-4210) --
    ``_after_item`` carries that line."""
    return item.otyp in LOCK_TOOL_OTYPS or item.otyp == int(ObjType.MAGIC_MARKER)


# The console's ``W<letter>`` family, with C's own getobj words -- so the
# prompt text is the game's.  'd' / 'D' are C's dodrop / doddrop (one
# object each there: the D batch menu and the count prefix are the
# console's), 'Q' is C's dowieldquiver (the console's lone 'Q' quit is a
# loop command a page has no use for).
ITEM_COMMANDS: Dict[str, ItemCommand] = {
    "w": ItemCommand("wield", wield_ok, hands=True),
    "W": ItemCommand("wear", wear_ok),
    "T": ItemCommand("take off", takeoff_ok),
    "q": ItemCommand("drink", quaff_ok),
    "r": ItemCommand("read", read_ok),
    "e": ItemCommand("eat", eat_ok),
    "t": ItemCommand("throw", throw_ok),
    "d": ItemCommand("drop", drop_ok),
    "D": ItemCommand("drop", drop_ok),
    "z": ItemCommand("zap", zap_ok),
    "Z": ItemCommand("cast", cast_ok),
    "Q": ItemCommand("ready", ready_ok, hands=True),
    # C: 'a' -> doapply, getobj("use or apply", apply_ok) (apply.c
    # 4227); the port's `a` answers only the lock tools (PLAN-KICK.md
    # phase B -- the other apply branches are SKIP: apply.c 4244-4309
    # in core.lock / core.priest's ledgers)
    "a": ItemCommand("use or apply", apply_ok),
    # C: 'E' -> doengrave, getobj("write with", stylus_ok)
    # (engrave.c 983; PLAN-ITEMS phase F wave F2).  The hands entry
    # ("-") is C's hands_obj -- the bare finger -- so `hands=True`.
    "E": ItemCommand("write with", engrave_ok, hands=True),
}

# the item commands that need no direction: one Command from the
# object's id (C: the rest of the command function after getobj
# returned).  The hands entry is not here: only wield and quiver accept
# it, and they are the two commands whose id is optional.
SIMPLE: Dict[str, Callable[[str], Command]] = {
    "w": WieldCommand,
    "W": WearCommand,
    "T": TakeOffCommand,
    "Q": QuiverCommand,
    "q": QuaffCommand,
    "r": ReadCommand,
    "e": EatCommand,
    "d": lambda item_id: DropCommand(items=((item_id, 0),)),
    "D": lambda item_id: DropCommand(items=((item_id, 0),)),
}


# ============================================================
# The direction prompts
# ============================================================

# C: getdir() reads a movement keystroke -- gc.Cmd.dirchars is the vi
# set (``sdir[]`` = "hykulnjb><", cmd.c 3354) -- so the port's own
# movement keys answer it, and the arrows come for free
DIRECTION_KEYS: Dict[str, Direction] = {
    "h": Direction.W,
    "j": Direction.S,
    "k": Direction.N,
    "l": Direction.E,
    "y": Direction.NW,
    "u": Direction.NE,
    "b": Direction.SW,
    "n": Direction.SE,
    "ArrowLeft": Direction.W,
    "ArrowDown": Direction.S,
    "ArrowUp": Direction.N,
    "ArrowRight": Direction.E,
}

# the buttons of a direction prompt in compass order: the vi key, the
# direction it means, and an arrow (no arrow *key* exists for a
# diagonal, so the vi letter is what a button sends)
COMPASS: Tuple[Tuple[str, str, str], ...] = (
    ("y", "nw", "↖"),
    ("k", "n", "↑"),
    ("u", "ne", "↗"),
    ("h", "w", "←"),
    ("l", "e", "→"),
    ("b", "sw", "↙"),
    ("j", "s", "↓"),
    ("n", "se", "↘"),
)

# a door is closed along an axis (C: doclose reads the four orthogonal
# steps; the console spells the same four as c<n/s/e/w>)
CLOSE_BUTTONS: Tuple[Tuple[str, str, str], ...] = tuple(
    row for row in COMPASS if row[1] in ("n", "s", "e", "w")
)

# the throw's third axis: C's getdir reads '<' / '>' as up / down
# (the last two entries of ``sdir[]``, cmd.c 4213), the same two keys as
# the stairs
THROW_UP = "<"
THROW_DOWN = ">"
UP = -1  # C: u.dz < 0, "up at the ceiling"
DOWN = 1  # C: u.dz > 0, "down at your feet"


# ============================================================
# Asking
# ============================================================


def ask(key: str) -> Optional[Question]:
    """The question a command letter opens, or None for a key that asks
    nothing (C: whether the command function starts with a getobj /
    getdir call at all).

    Pure -- the world is not read -- so the port's keymap table can be
    checked on its own, the way the console's is.
    """
    spec = ITEM_COMMANDS.get(key)
    if spec is not None:
        return Question(key=key, want=ITEM, word=spec.word)
    if key == "c":
        # C: doclose -> getdir (lock.c 974), with no getobj in front
        return Question(key=key, want=DIRECTION)
    if key == "#loot":
        # C: '#loot' -> doloot -> use_container (src/pickup.c 2169;
        # PLAN-PICKUP.md phase C, decision 5) -- the direction first
        # (getdir, '.' the self -- the container under the feet); the
        # front-end resolves the floor container at that square (the
        # console's _container_command) or asks the container's action
        # question (the web port's container_action).  C's `l` belongs
        # to the vi movement set in both ports, so the command rides
        # C's own extended-command spelling.
        return Question(key=key, want=DIRECTION)
    if key == "#kick":
        # C: '#kick' -> dokick (src/dokick.c; PLAN-KICK.md phase A):
        # the direction question, answered with a KickCommand (the
        # console builds the same Question itself -- ask() owns the
        # one-letter keys and this row keeps the two front-ends on the
        # same spelling)
        return Question(key=key, want=DIRECTION)
    if key == "#ride":
        # C: '#ride' -> doride (src/steed.c 177-193; Wave 202): C asks
        # getdir (the monster one step away; the dismount half ignores
        # the answer), answered with a RideCommand.  The port's two
        # front-ends reach it through this shared row (the '#kick'
        # spelling)
        return Question(key=key, want=DIRECTION)
    if key == "f":
        # C: dofire (dothrow.c 468-586) -- NO getobj (it fires the
        # quiver, refilled by autoquiver), but the throw's own getdir
        # (the direction half, with the third axis: the port's `f`
        # asks it here because the console's bare-`f` spelling does not
        # go through the ladder -- see ui/console.read_command -- and
        # the web port's frame asks through this question).  THROW is
        # the same want the `t` prompt answers, and `_direction_answer`
        # builds a FireCommand for it (PLAN-THROW.md phase D).
        return Question(key=key, want=THROW)
    return None


def prompt_for(world: World, question: Question) -> Prompt:
    """The question as a front-end draws it (C: the prompt string plus
    the letters it is willing to hear)."""
    if question.want == ITEM:
        if question.key == "#loot":
            return _loot_action_prompt(question, world)
        return _item_prompt(world, question)
    if question.want == COORD:
        return _coord_prompt(world, question)
    if question.want == YN:
        return _steed_kick_prompt(question, world)
    if question.want == TEXT:
        return _text_prompt(question)
    return _direction_prompt(question)


def _text_prompt(question: Question) -> Prompt:
    """C: getlin's prompt line (windows.c 1869: the query is printed
    and the answer is read on the line below it).  A text question has
    no letter buttons -- the answer is a whole line -- so the only
    choice is C's quitchar: the cancel button the page draws for every
    question anyway.  The Prompt's ``text`` is C's query itself; the
    ``default`` rides in the question's own TextAsk (the console's
    typed-ahead answer, the web page's input field)."""
    ask = question.text if question.text is not None else TextAsk()
    return Prompt(TEXT, ask.prompt, ())


def _coord_prompt(world: World, question: Question) -> Prompt:
    """C: getpos's "Move cursor to %s:" prompt (getpos.c 861) with the
    cursor square -- the port has no map cursor, so the square rides in
    the text -- and the movement keys plus the four pick keys as
    buttons."""
    state = world.getpos_state
    goal = question.coord.goal if question.coord is not None else ""
    choices: List[Choice] = [
        Choice(key, f"{arrow} {name} ({key})") for key, name, arrow in COMPASS
    ]
    for key in getpos.PICK_KEYS:
        choices.append(Choice(key, f"{key} pick here"))
    text = f"Move cursor to {goal}: ({state.getposx},{state.getposy})"
    return Prompt(COORD, text, tuple(choices))


def _item_prompt(world: World, question: Question) -> Prompt:
    """C: getobj's "What do you want to %s? [%s or ?*]" (invent.c
    1919-1935).  The brackets hold the letters whose callback answers
    SUGGEST, and they are the buttons here.

    When nothing is suggested C prints "[*]" and its ``*`` menu lists
    the whole pack (1931-1934); the port has no menu, so the pack's own
    letters go in the brackets instead -- the same choice, one keystroke
    fewer, and the question is never a dead end.
    """
    spec = ITEM_COMMANDS[question.key]
    ok = write_ok if question.word == "write on" else spec.ok
    hero = world.hero
    suggested = [item for item in hero.inventory if ok(item)]
    items = suggested or list(hero.inventory)
    choices: List[Choice] = []
    if spec.hands:
        # C: the HANDS_SYM entry, shown first, as getobj builds buf
        choices.append(Choice(HANDS_SYM, f"{HANDS_SYM} - (bare hands)"))
    choices.extend(
        Choice(item.invlet, invent.xprname(hero, item, item.invlet)) for item in items
    )
    letters = " ".join(choice.key for choice in choices)
    text = (
        f"What do you want to {question.word}? [{letters} or ?*]"
        if letters
        else f"What do you want to {question.word}? [*]"
    )
    return Prompt(ITEM, text, tuple(choices))


def _steed_kick_prompt(question: Question, world: World) -> Prompt:
    """C's yn_function prompts with C's own answers -- 'y' the default
    (ynchars, C's yn_function), 'n' the cancel (C's ECMD_OK: the
    direction keystroke is thrown away, no turn).  Anything else is
    C's default: yes (Wave 276).

    Two questions ride this shape: the mounted hero's "Kick your
    steed?" (dokick.c 1274) and the level teleporter's "There is a
    level teleporter here. Trigger it?" (teleport.c 1047, PLAN-ITEMS
    phase P)."""
    if question.key == "#teleport":
        return Prompt(
            YN,
            "There is a level teleporter here. Trigger it? [y/n]:",
            (Choice("y", "yes (default)"), Choice("n", "no")),
        )
    return Prompt(
        YN,
        "Kick your steed? [y/n]:",
        (Choice("y", "yes (default)"), Choice("n", "no")),
    )


def steed_kick_question(direction: Tuple[int, int]) -> Question:
    """The '#kick' ladder's second question (Wave 276): the mounted
    hero's "Kick your steed?" -- ``direction`` is the DIRECTION answer
    the command carries until the yn lands (a non-mounted hero never
    opens it; the console asks its own one-line question)."""
    return Question(key="#kick", want=YN, payload=direction)


def _loot_action_prompt(question: Question, world: World) -> Prompt:
    """C's use_container menu question (src/pickup.c 3081-3132: "What
    do you want to do with it? [:oibrs nq or ?]"), collapsed to the
    three answers the core has (PLAN-PICKUP decision 5: no menu
    widget) -- C's own menu letters ``l`` / ``o`` / ``i``.  The stash
    question ("put in"'s getobj half, 3183-3192) is the plain pack
    prompt instead: the letters are the carried objects' own."""
    if question.word == "stash":
        # C's getobj("stash", stash_ok) answer: the pack's own letters
        # (the same shape _item_prompt builds; the stash_ok refusal is
        # the caller's, C 3190-3192's silly_thing)
        items = list(world.hero.inventory)
        choices: List[Choice] = [
            Choice(item.invlet, invent.xprname(world.hero, item, item.invlet))
            for item in items
        ]
        letters = " ".join(item.invlet for item in items)
        text = (
            f"What do you want to {question.word}? [{letters} or ?*]"
            if letters
            else f"What do you want to {question.word}? [*]"
        )
        return Prompt(ITEM, text, tuple(choices))
    buttons = (
        Choice("l", "l look inside"),
        Choice("o", "o take out"),
        Choice("i", "i put in"),
    )
    text = "What do you want to do with it? [l o i]"
    return Prompt(ITEM, text, buttons)


def _direction_prompt(question: Question) -> Prompt:
    """C: getdir's "In what direction?" (cmd.c 3996).

    The buttons are the vi movement keys in compass order, each labelled
    with the direction it means; the throw adds C's ``<`` / ``>`` for the
    third axis, and a door offers the four that are not diagonal.
    """
    buttons = CLOSE_BUTTONS if question.key == "c" else COMPASS
    choices: List[Choice] = [
        Choice(key, f"{arrow} {name} ({key})") for key, name, arrow in buttons
    ]
    keys = " ".join(choice.key for choice in choices)
    if question.want == THROW:
        choices.append(Choice(THROW_UP, f"{THROW_UP} up"))
        choices.append(Choice(THROW_DOWN, f"{THROW_DOWN} down"))
        text = f"In what direction? [{keys}, {THROW_UP} up, {THROW_DOWN} down]"
    elif question.key in ("a", "l", "#loot"):
        # C's getdir has a SELF answer (NHKF_GETDIR_SELF, cmd.c
        # 4029-4031 -- u.dx = u.dy = 0), and it is how pick_lock's
        # container branch is reached (the box under the hero's feet);
        # C's key for it is '.', kept here -- and doloot asks the same
        # way (the container under the feet)
        choices.append(Choice(".", ". here"))
        text = f"In what direction? [{keys}, . here]"
    else:
        text = f"In what direction? [{keys}]"
    return Prompt(question.want, text, tuple(choices))


# ============================================================
# Answering
# ============================================================


def answer(world: World, question: Question, key: str) -> Answer:
    """One key at an open question: the next question, the finished
    command, a refusal -- or None for "never mind" (C: ESC at either
    prompt prints Never_mind and cancels)."""
    if question.want == COORD:
        # C's getpos reads ESC itself (it aborts with result -1, leaving
        # cc at (-10,-10)) -- the cancel check below is getobj / getdir's
        return _coord_answer(world, question, key)
    if question.want == YN:
        # C's yn_function (dokick.c 1274): ESC is the default 'y', not
        # a cancel -- C's ynchars carry no ESC, so every answer except
        # 'n' is yes; the direction rides in the question's payload
        if question.key == "#teleport":
            # C 1046-1053: the level teleporter's "Trigger it?" --
            # 'y' (or C's default) triggers, 'n' falls through to the
            # horizontal teleport (PLAN-ITEMS phase P)
            if key in ("n", "N"):
                return TeleportCommand(trigger=False)
            return TeleportCommand(trigger=True)
        direction = question.payload
        if not isinstance(direction, tuple):
            direction = (0, 0)
        if key in ("n", "N"):
            return None
        return KickCommand(direction[0], direction[1], True)
    if key in CANCEL_KEYS:
        return None
    if question.want == TEXT:
        # C: getlin's answer is the whole line; ESC is the quitchar
        # (handled above -- "Never mind.")
        return _text_answer(question, key)
    if question.want == ITEM:
        return _item_answer(world, question, key)
    return _direction_answer(world, question, key)


def _text_answer(question: Question, key: str) -> Answer:
    """C: getlin's answer half -- the typed line IS the answer (no
    letter lookup, no retry loop; the caller validates it and re-asks
    with its own prompt, C's teleport.c 1204-1250 loop).  ``key`` is
    the whole line the front-end read; C's caller mungspaces it where
    C does (write.c 128), so the trim is the question's own."""
    ask = question.text if question.text is not None else TextAsk()
    from core.hacklib import mungspaces

    return mungspaces(key) if ask.trim else key


def _coord_answer(world: World, question: Question, key: str) -> Answer:
    """One key at the coordinate prompt: C's getpos loop pass
    (core.getpos.getpos_key).  A finished loop answers its
    GetposResult; otherwise the question stays open and the pass's
    lines (a toggle's confirmation, the unknown-direction line) ride a
    StillOpen."""
    ask = question.coord if question.coord is not None else CoordAsk()
    step = getpos.getpos_key(world, key, force=ask.force)
    if step.result is not None:
        return step.result
    if step.lines:
        return StillOpen(question, step.lines)
    return question


def coordinate_question(
    world: World,
    key: str,
    x: int,
    y: int,
    goal: str = "desired location",
    force: bool = True,
) -> Tuple[Question, Tuple[str, ...]]:
    """Open a coordinate question: the Question a front-end asks and the
    lines C prints at getpos's entry (``getpos_begin``: the cursor square
    and the "(For instructions ...)" line)."""
    lines = tuple(getpos.getpos_begin(world, x, y))
    question = Question(key=key, want=COORD, coord=CoordAsk(goal=goal, force=force))
    return question, lines


def text_question(
    key: str,
    prompt: str,
    default: str = "",
    trim: bool = True,
) -> Question:
    """Open a text question (C: getlin, windows.c 1868-1903): the
    Question a front-end asks and the answer is the typed LINE.

    ``prompt`` is C's ``query`` (the line printed above the answer);
    ``default`` is C's preloaded ``bufp`` (the console's typed-ahead
    answer, ``#teleport3``'s "3"); ``trim`` is whether C's caller runs
    ``mungspaces`` on the answer (write.c 128 does; teleport.c's level
    prompt does not -- C 1209-1211 clears the buffer on the second pass
    instead).  No lines are printed at entry (getlin prints nothing),
    so -- unlike ``coordinate_question`` -- there is no second return
    value."""
    return Question(
        key=key,
        want=TEXT,
        text=TextAsk(prompt=prompt, key=key, default=default, trim=trim),
    )


def item_by_letter(world: World, letter: str) -> Optional[Item]:
    """The carried object with that inventory letter (C: the scan at
    invent.c 2003-2005, over ``Item.invlet`` -- the letter core.invent
    assigns once, not the position in the pack)."""
    for item in world.hero.inventory:
        if item.invlet == letter:
            return item
    # C compares the letter exactly; the folded comparison keeps a
    # shifted keystroke working (the console lowercases every selection
    # letter too)
    for item in world.hero.inventory:
        if item.invlet.lower() == letter.lower():
            return item
    return None


def _item_answer(world: World, question: Question, key: str) -> Answer:
    """C: the half of getobj() that turns the typed letter into an
    object -- the hands entry, the inventory scan, and the "You don't
    have that object." loop that asks again."""
    spec = ITEM_COMMANDS.get(question.key)
    if spec is None:
        # the port's own item questions (the '#loot' ladder's action
        # and stash questions) have no getobj callback of their own:
        # C's use_container menu / stash getobj are answered by the
        # command the front-end builds (the web port's Game.reply).
        # The menu's answers (l / o / i) are C's own menu letters, not
        # inventory letters, so they pass through here and the caller
        # validates them; a stash answer IS an inventory letter and
        # keeps getobj's "You don't have that object." loop
        if question.word == "stash":
            chosen: Optional[Item] = (
                item_by_letter(world, key) if key != HANDS_SYM else None
            )
            if key != HANDS_SYM and chosen is None:
                return Refusal(NO_SUCH_OBJECT, again=True)
        else:
            chosen = None
        return _after_item(question, chosen, key)
    item: Optional[Item] = None
    if key == HANDS_SYM:
        if not spec.hands:
            # C: the callback rejects it, silly_thing() says why
            return Refusal(silly_thing(question.word))
    else:
        item = item_by_letter(world, key)
        if item is None:
            return Refusal(NO_SUCH_OBJECT, again=True)
    return _after_item(question, item)


def _after_item(question: Question, item: Optional[Item], key: str = "") -> Answer:
    """The object is chosen: C's command function gets on with it --
    build the command, or ask the direction first.  ``key`` is the
    answer letter at the open question (the port's own questions --
    the '#loot' menu -- answer with a letter of their own, not an
    inventory letter)."""
    if question.key == "#loot":
        # C's use_container (src/pickup.c 3081-3132 / 3183-3192): the
        # web port's action question is asked under the word "do with
        # it" and its answers ARE the ContainerCommands -- "look"
        # ('l') and "take out" ('o') carry the container's id, "put in"
        # ('i') carries it with no put_id (the Game asks the stash
        # object next, under the word "stash").  The console asks the
        # same three answers behind its own input()
        # (_container_action) and never routes through here.
        if question.word == "stash":
            # C's getobj("stash", stash_ok) answer: the object to put
            # in; the caller (Game.reply) validates it with stash_ok
            if item is None:
                return Refusal(silly_thing(question.word))
            return ContainerCommand(item_id=question.item_id, put_id=item.id)
        # C's use_container menu (3081-3132), collapsed: the typed
        # letter IS the action ("l" look inside / "o" take out /
        # "i" put in); anything else is C's silly_thing refusal
        action = {"l": "l", "o": "o", "i": "i"}.get(key)
        if action is None:
            return Refusal(silly_thing(question.word))
        return ContainerCommand(item_id=question.item_id, action=action)
    if item is None:
        # C's hands_obj (getobj's '-' entry): the callbacks that answer
        # SUGGEST for it are wield, quiver and engrave ("write with" --
        # C's hands_obj is the bare finger, engrave.c 989), which is
        # the only way this port can reach the console's lone `w` / `Q`
        # / the `E` finger spelling
        if question.key == "w":
            return WieldCommand()
        if question.key == "E":
            from core.invent import HANDS_SYM

            return EngraveCommand(stylus_id=HANDS_SYM)
        return QuiverCommand()
    build = SIMPLE.get(question.key)
    if build is not None:
        return build(item.id)
    if question.key == "z":
        # C: dozap -- getobj("zap", zap_ok) and then getdir (zap.c
        # 2652-2667); a wand is the only thing with a beam to aim.
        # The port asks the THROW want so the < / > vertical keys are
        # offered (C's plain getdir binds only the 8 movement keys and
        # never sets u.dz -- the recorded reachability divergence in
        # core.zap.zap_updown); the vertical answer rides ZapCommand.dz.
        if item.wand_type is None:
            return Refusal(silly_thing(question.word))
        return Question(question.key, THROW, question.word, item.id)
    if question.key == "Z":
        # C: docast -> getspell -> spelleffects, which asks a direction
        # only for the beam spells; the self spells (healing,
        # teleportation, cancellation) need none
        if item.spell_type is None:
            return Refusal(silly_thing(question.word))
        if item.spell_type not in SPELL_ZAPS:
            return CastCommand(item.id)
        return Question(question.key, DIRECTION, question.word, item.id)
    if question.key == "E":
        # C: doengrave's getobj("write with", stylus_ok) answer
        # (engrave.c 983-987).  The command carries the stylus; the
        # "Do you want to add to the current engraving?" yn and the
        # "What do you want to ... here?" getlin are the NEXT questions
        # (the front-end asks them -- the write-ladder precedent).
        return EngraveCommand(stylus_id=item.id)
    if question.word == "write on":
        # C: dowrite's getobj("write on", write_ok) answer (write.c
        # 97-100).  The class gate is C's write_ok EXCLUDE: a non-
        # scroll / non-spellbook is the silly_thing refusal; the blank
        # papers and the rest of the class are all writable (the
        # blank check rides the core).  The command carries the marker
        # (question.item_id) and the paper; the typed line is the next
        # question (the front-end asks it).
        if int(item.oclass) not in (int(ObjClass.SCROLL), int(ObjClass.SPBOOK)):
            return Refusal(silly_thing(question.word))
        return ApplyCommand(item_id=question.item_id, paper_id=item.id)
    if question.key == "a":
        # C: doapply -> pick_lock, which asks get_adjacent_loc ->
        # getdir (lock.c 431-434); the port's `a` answers only the
        # lock tools, and C's apply_ok excludes the rest with its own
        # line (apply.c 4209-4210, the EXCLUDE_SELECTABLE answer)
        if item.otyp == int(ObjType.MAGIC_MARKER):
            # C: doapply routes MAGIC_MARKER to dowrite (apply.c
            # 4362-4364), which asks its own getobj("write on",
            # write_ok) -- the port's second question (PLAN-ITEMS
            # phase G)
            return Question(question.key, ITEM, "write on", item.id)
        if item.otyp not in LOCK_TOOL_OTYPS:
            return Refusal("Sorry, I don't know how to use that.")
        return Question(question.key, DIRECTION, question.word, item.id)
    # C: dothrow -- getobj("throw", throw_ok) then getdir, where the
    # third axis is up / down (dothrow.c 371)
    return Question(question.key, THROW, question.word, item.id)


def _direction_answer(world: World, question: Question, key: str) -> Answer:
    """C: the answer to getdir() -- a movement keystroke, plus the
    throw's ``<`` / ``>`` for the third axis."""
    if question.want == THROW:
        if question.key == "f":
            # C: dofire -- the same getdir / getdir_up_down the throw
            # answers; the command is a FireCommand (no item: the
            # quiver IS the item, dothrow.c 501)
            if key == THROW_UP:
                return FireCommand(None, 0, 0, UP)
            if key == THROW_DOWN:
                return FireCommand(None, 0, 0, DOWN)
        elif question.key == "z":
            # C: dozap -- the < / > vertical keys ride ZapCommand.dz
            # (the reachability divergence in core.zap.zap_updown; C's
            # plain getdir never sets u.dz, so the vertical answer is
            # the port's own reach).
            item = world.items.get(question.item_id)
            if item is None or item.wand_type is None:
                return Refusal(silly_thing(question.word))
            if key == THROW_UP:
                return ZapCommand(item.wand_type, Direction.E, UP)
            if key == THROW_DOWN:
                return ZapCommand(item.wand_type, Direction.E, DOWN)
        elif key == THROW_UP:
            return ThrowCommand(question.item_id, 0, 0, UP)
        elif key == THROW_DOWN:
            return ThrowCommand(question.item_id, 0, 0, DOWN)
    if question.key in ("a", "l", "#loot") and key == ".":
        # C: getdir's SELF answer (NHKF_GETDIR_SELF, cmd.c 4029-4031 --
        # u.dx = u.dy = 0), checked BEFORE the movement keys: '.' is no
        # direction, and it is how pick_lock's container branch is
        # reached (the box under the hero's feet; PLAN-KICK.md phase B)
        # -- and doloot's too (the container under the feet, the old
        # console `l`'s self answer)
        if question.key == "a":
            return ApplyCommand(question.item_id, 0, 0)
        # doloot ('#loot'): MoveCommand(0, 0) is C's self answer, and
        # the front-end resolves the container at the square the
        # command names
        return MoveCommand(0, 0)
    direction = DIRECTION_KEYS.get(key)
    if direction is None:
        # C: getdir gives up on a key it cannot use (cmd.c 4116)
        return Refusal(STRANGE_DIRECTION)
    dx, dy = direction.delta
    if question.key == "c":
        return CloseCommand(dx, dy)
    if question.key == "#kick":
        # C: dokick -- getdir and then the kick at that square
        # (src/dokick.c; PLAN-KICK.md phase A)
        return KickCommand(dx, dy)
    if question.key == "#ride":
        # C: doride -- getdir and then mount_steed at that square (or
        # dismount_steed when already riding; steed.c 177-193)
        return RideCommand(dx, dy)
    if question.key == "t":
        return ThrowCommand(question.item_id, dx, dy, 0)
    if question.key == "f":
        # C: dofire's getdir -- a FireCommand, the quiver as the item
        return FireCommand(None, dx, dy, 0)
    if question.key == "a":
        # C: doapply -> pick_lock (src/lock.c; PLAN-KICK.md phase B)
        # -- get_adjacent_loc answered getdir, so the command carries
        # the direction's delta ('.' never reaches here: it returned
        # above as the self)
        return ApplyCommand(question.item_id, dx, dy)
    if question.key == "z":
        item = world.items.get(question.item_id)
        if item is None or item.wand_type is None:
            return Refusal(silly_thing(question.word))
        return ZapCommand(item.wand_type, direction)
    if question.key in ("l", "#loot"):
        # C: doloot -> use_container -- the console's container
        # question (ui/console._container_command) asks the direction
        # under C's own key, and the square it names is the one the
        # core's ContainerCommand carries (the console resolves the
        # floor container there).  '#loot' is the shared-ladder
        # spelling of the same question (PLAN-PICKUP.md phase C):
        # the web port resolves the floor container at the square the
        # MoveCommand names
        return MoveCommand(dx, dy)
    # 'Z': a beam spell (the self spells never reach a direction prompt)
    return CastCommand(question.item_id, direction)


# ============================================================
# The ladder both front-ends run
# ============================================================


@dataclass(frozen=True)
class Reply:
    """What one key at an open question did (C: one pass of the getobj /
    getdir loop), as data: either the question is still open, or a
    command came out, or the question gave up -- plus the lines C prints
    on the way (a refusal, or "Never mind."), and for a coordinate or
    text question its finished answer."""

    question: Optional[Question] = None
    command: Optional[Command] = None
    lines: Tuple[str, ...] = ()
    coord: Optional[getpos.GetposResult] = None
    text: Optional[str] = None


def reply(world: World, question: Question, key: str) -> Reply:
    """One key at an open question, as data.

    This is the half the two front-ends share: the web port calls it once
    per POST and puts ``lines`` in its message log, the console loops on
    it through ``interview``.  C splits the same way -- the want-an-object
    / want-a-direction loop belongs to the command function, the
    keystroke to the window port.
    """
    outcome = answer(world, question, key)
    if outcome is None:
        return Reply(lines=(NEVER_MIND,))
    if isinstance(outcome, Refusal):
        return Reply(
            question=question if outcome.again else None, lines=(outcome.text,)
        )
    if isinstance(outcome, StillOpen):
        return Reply(question=outcome.question, lines=outcome.lines)
    if isinstance(outcome, getpos.GetposResult):
        return Reply(coord=outcome)
    if isinstance(outcome, str):
        return Reply(text=outcome)
    if isinstance(outcome, Question):
        return Reply(question=outcome)
    return Reply(command=outcome)


class Host(Protocol):
    """A front-end that can hold the whole conversation in one call.

    ``ui/console.py`` is one: ``input()`` is the keyboard and the screen
    is where C's lines go.  A round-trip front-end cannot be -- one
    keystroke is one request -- so ``ui/web/server.py`` calls ``reply``
    itself and keeps the lines for the next frame.

    The key it returns is a key of *C's* vocabulary (a getdir movement
    keystroke, an inventory letter, ESC): translating the front-end's own
    wire format into that is the host's job (the terminal's arrow-key
    escape sequences, the browser's DOM key names).
    """

    def ask(self, prompt: Prompt) -> str:
        """Show a question and return the one key that answers it."""

    def tell(self, text: str) -> None:
        """Show one of C's lines (a refusal, or "Never mind.")."""


def interview(world: World, question: Question, host: Host) -> Optional[Command]:
    """Ask `question` out and return the command the answers add up to.

    None is C's ECMD_CANCEL: "Never mind." at either prompt, or a
    question that gave up (getdir's "What a strange direction!").
    """
    while True:
        outcome = reply(world, question, host.ask(prompt_for(world, question)))
        for line in outcome.lines:
            host.tell(line)
        if outcome.command is not None:
            return outcome.command
        if outcome.question is None:
            return None
        question = outcome.question


def text(world: World, question: Question, host: Host) -> Optional[str]:
    """Ask a text question out on a host that can hold the whole
    conversation in one call (the ``interview`` of C's getlin loop).

    The answer is the finished line (already mungspaces'd where C
    does); None is C's quitchar -- "Never mind." at the prompt."""
    while True:
        outcome = reply(world, question, host.ask(prompt_for(world, question)))
        for line in outcome.lines:
            host.tell(line)
        if outcome.text is not None:
            return outcome.text
        if outcome.question is None:
            return None
        question = outcome.question


def coordinate(
    world: World, question: Question, host: Host
) -> Optional[getpos.GetposResult]:
    """Ask a coordinate question out on a host that can hold the whole
    conversation in one call (the ``interview`` of C's getpos loop).

    The answer is the finished ``GetposResult`` -- its ``result`` is
    C's int (the ``LOOK_*`` mode of the pick key, or -1 for an aborted
    prompt) and x / y the square.  None only if the loop gave up
    without one (it cannot: C's loop always ends on a result)."""
    while True:
        outcome = reply(world, question, host.ask(prompt_for(world, question)))
        for line in outcome.lines:
            host.tell(line)
        if outcome.coord is not None:
            return outcome.coord
        if outcome.question is None:
            return None
        question = outcome.question


def nothing_to_ask(world: World, question: Question) -> bool:
    """C: an item question over an empty pack is not asked at all --
    getobj's ``*`` menu has nothing to list, and display_pickinv says
    ``Not carrying anything.`` instead.  A direction question (the door)
    does not care what the hero carries."""
    return question.want == ITEM and not world.hero.inventory
