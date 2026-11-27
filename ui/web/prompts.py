"""The port's questions: C's getobj() and getdir(), asked over HTTP.

``ui/console.py`` answers C's two prompts with ``input()`` *inside*
``read_command``: ``W<letter>`` is one line of typing, and ``z<letter>``
asks a second question (the direction) before it can return a command.
A browser has no line to read -- one keystroke is one POST -- so a
command whose C form asks twice becomes two round trips: the server
answers the first key with a *question*, the page draws it as buttons,
and the next key is the answer.

This module is the question half only: which objects C's ``getobj()``
would suggest and the prompt text it prints.  The keymap half -- which
key opens which question, and what the answers turn into -- stays in
``ui/web/server.py``, next to ``read_command``, which is the same ladder
with ``input()`` in it.

The two C shapes being ported:

    getobj(word, obj_ok, flags)  "What do you want to %s? [%s or ?*]"
                                 (src/invent.c 1751-2089; the prompt is
                                 1919-1935 and the letters in the
                                 brackets are the objects whose callback
                                 answers GETOBJ_SUGGEST)
    getdir((char *) 0)           "In what direction?" (src/cmd.c 3965)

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
    ``sdir[]`` at cmd.c 3354) and the port already walks with those
    keys.  The console's compass words (``ne`` / ``sw``,
    ui/console._ask_direction) are two keystrokes and collide with the
    vi set on ``n`` / ``s``, so they are not offered; the throw's third
    axis is C's own ``<`` / ``>`` (the last two entries of ``sdir[]``,
    cmd.c 4213), the same keys as the stairs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple, Union

from core import invent
from core.commands import (
    CastCommand,
    CloseCommand,
    Command,
    DropCommand,
    EatCommand,
    QuaffCommand,
    QuiverCommand,
    ReadCommand,
    TakeOffCommand,
    ThrowCommand,
    WearCommand,
    WieldCommand,
    ZapCommand,
)
from core.objects import ObjClass
from core.spells import SPELL_ZAPS
from core.types import Direction, Item, World
from core.worn import W_ACCESSORY, W_ARMOR

# ============================================================
# The questions
# ============================================================

# what a command can be asked for: an object (getobj), a direction
# (getdir), or the direction *with its third axis* (the throw, C: u.dz)
ITEM = "item"
DIRECTION = "direction"
THROW = "throw"

# C's HANDS_SYM: the "no object" entry of getobj() (invent.c getobj's
# hands_obj), and the key the page sends for it
HANDS_SYM = "-"

# the cancel key (C: ESC, the quitchar of both prompts)
CANCEL = "Escape"


@dataclass(frozen=True)
class Choice:
    """One answer the page offers as a button: the key to send back, and
    what that key picks (C: one line of the inventory menu)."""

    key: str
    label: str


@dataclass(frozen=True)
class Question:
    """A command that is halfway through (C: the getobj() / getdir()
    prompt sitting at the bottom of the screen).

    ``key`` is the command letter that opened it, so the ladder that
    builds the command can stay in one place (ui/web/server.py) while
    the prompt itself is built here.
    """

    key: str  # the command letter that asked: "W", "z", "c", ...
    want: str  # ITEM / DIRECTION / THROW
    word: str = ""  # C's getobj word: "wear", "zap", ...
    item_id: str = ""  # the object already chosen, once there is one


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
    """A rendered question -- what ``/api/state`` hands the page."""

    kind: str  # ITEM / DIRECTION / THROW
    text: str
    choices: Tuple[Choice, ...]

    def as_json(self) -> Dict[str, object]:
        return {
            "kind": self.kind,
            "text": self.text,
            "choices": [{"key": c.key, "label": c.label} for c in self.choices],
        }


# what answering a Question produces: the next question, the command the
# answers add up to, a refusal -- or None for "never mind"
Answer = Union[Question, Command, Refusal, None]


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
    return None


def prompt_for(world: World, question: Question) -> Prompt:
    """The question as the page draws it (C: the prompt string plus the
    letters it is willing to hear)."""
    if question.want == ITEM:
        return _item_prompt(world, question)
    return _direction_prompt(question)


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
    hero = world.hero
    suggested = [item for item in hero.inventory if spec.ok(item)]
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
    if key == CANCEL:
        return None
    if question.want == ITEM:
        return _item_answer(world, question, key)
    return _direction_answer(world, question, key)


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
    spec = ITEM_COMMANDS[question.key]
    item: Optional[Item] = None
    if key == HANDS_SYM:
        if not spec.hands:
            # C: the callback rejects it, silly_thing() says why
            return Refusal(f"That is a silly thing to {question.word}.")
    else:
        item = item_by_letter(world, key)
        if item is None:
            return Refusal("You don't have that object.", again=True)
    return _after_item(question, item)


def _after_item(question: Question, item: Optional[Item]) -> Answer:
    """The object is chosen: C's command function gets on with it --
    build the command, or ask the direction first."""
    if item is None:
        # C's hands_obj (getobj's '-' entry): the two callbacks that
        # answer SUGGEST for it are wield and quiver, which is the only
        # way this port can reach the console's lone `w` / `Q`
        return WieldCommand() if question.key == "w" else QuiverCommand()
    build = SIMPLE.get(question.key)
    if build is not None:
        return build(item.id)
    if question.key == "z":
        # C: dozap -- getobj("zap", zap_ok) and then getdir (zap.c
        # 2652-2667); a wand is the only thing with a beam to aim
        if item.wand_type is None:
            return Refusal(f"That is a silly thing to {question.word}.")
        return Question(question.key, DIRECTION, question.word, item.id)
    if question.key == "Z":
        # C: docast -> getspell -> spelleffects, which asks a direction
        # only for the beam spells; the self spells (healing,
        # teleportation, cancellation) need none
        if item.spell_type is None:
            return Refusal(f"That is a silly thing to {question.word}.")
        if item.spell_type not in SPELL_ZAPS:
            return CastCommand(item.id)
        return Question(question.key, DIRECTION, question.word, item.id)
    # C: dothrow -- getobj("throw", throw_ok) then getdir, where the
    # third axis is up / down (dothrow.c 371)
    return Question(question.key, THROW, question.word, item.id)


def _direction_answer(world: World, question: Question, key: str) -> Answer:
    """C: the answer to getdir() -- a movement keystroke, plus the
    throw's ``<`` / ``>`` for the third axis."""
    if question.want == THROW:
        if key == THROW_UP:
            return ThrowCommand(question.item_id, 0, 0, UP)
        if key == THROW_DOWN:
            return ThrowCommand(question.item_id, 0, 0, DOWN)
    direction = DIRECTION_KEYS.get(key)
    if direction is None:
        # C: getdir gives up on a key it cannot use (cmd.c 4116)
        return Refusal("What a strange direction!")
    dx, dy = direction.delta
    if question.key == "c":
        return CloseCommand(dx, dy)
    if question.key == "t":
        return ThrowCommand(question.item_id, dx, dy, 0)
    if question.key == "z":
        item = world.items.get(question.item_id)
        if item is None or item.wand_type is None:
            return Refusal("That is a silly thing to zap.")
        return ZapCommand(item.wand_type, direction)
    # 'Z': a beam spell (the self spells never reach a direction prompt)
    return CastCommand(question.item_id, direction)
