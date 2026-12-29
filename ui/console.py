"""Console front-end: the only I/O in the program.

render() turns World + log lines into text; read_command() turns a key
press into a Command.  Nothing in core/ imports anything from ui/ --
the dependency points one way only.

The two questions C asks before a command can run -- ``getobj()`` for
the object and ``getdir()`` for the direction -- are ``ui/prompts.py``,
the same module the web port draws its buttons from.  This file only
decides where the prompt goes (``input()``) and what a typed line means;
the console's own grammar in front of it is the ahead-typed answer
(``Wc``), the lone ``w`` / ``Q`` and the drop family's count prefix.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from core import display, drop, invent, lock, objnam
from core.commands import (
    ApplyCommand,
    CastCommand,
    Command,
    ContainerCommand,
    DropCommand,
    EngraveCommand,
    FireCommand,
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
    ThrowCommand,
    TwoWeaponCommand,
    WaitCommand,
    WieldCommand,
)
from core import botl
from core.objects import DEF_OC_SYMS, ObjClass
from core.types import (
    Item,
    Monster,
    ScrollType,
    World,
)
from core.vision import can_see
from core.worn import W_ACCESSORY, W_ARMOR

from . import prompts

# Movement is the arrow keys AND the vi keys, the same set the web
# port binds (ui/web/server.py's MOVEMENT).  The old WASD half is
# retired with PLAN-DROP decision 4: `w` is C's wield and `d` C's drop,
# and a two-key WASD is a trap -- none of the vi keys is a WASD key,
# so adding them changes no other binding.  `l` is the one to be
# careful about: it is C's doloot (use_container) in the C game, but
# the vi key set owns it in both ports here (`#loot` and the
# container's own question keep the vi `l`), so the console's bare
# `l` moves east and C's loot command rides `#loot`, exactly as the
# web port's does.  The old bug the lower-casing fixed (arrow keys
# never matched after a .lower()) is why the escape sequences are
# compared raw, as typed -- and both spellings of the four arrows are
# accepted: the upper-case CSI sequences a
# terminal in normal cursor mode sends (`\x1b[A`), and the lower-case
# ones a terminal in application cursor mode sends (`\x1b[a`, what C's
# tty layer turns on for the vi keys) -- the tests pin the lower-case
# ones, a real terminal sends the upper-case ones, and either way the
# escape sequence is compared raw, as typed.
ARROWS = {
    "\x1b[A": (0, -1),
    "\x1b[B": (0, 1),
    "\x1b[D": (-1, 0),
    "\x1b[C": (1, 0),
    "\x1b[a": (0, -1),
    "\x1b[b": (0, 1),
    "\x1b[d": (-1, 0),
    "\x1b[c": (1, 0),
}

# the vi movement set, the same one getdir() reads (prompts.
# DIRECTION_KEYS); the letters are matched before .lower(), so a
# command key that happens to be one of them keeps its case
VI_MOVEMENT = {
    "h": (-1, 0),
    "j": (0, 1),
    "k": (0, -1),
    "l": (1, 0),
    "y": (-1, -1),
    "u": (1, -1),
    "b": (-1, 1),
    "n": (1, 1),
}

# C: getdir() reads a movement keystroke -- gc.Cmd.dirchars is the vi set
# (`sdir[]` = "hykulnjb><", cmd.c 3354) -- so a direction prompt is
# answered with ui.prompts.DIRECTION_KEYS, exactly as the web port's is.
# A terminal sends the four orthogonal arrows as an escape sequence
# where a browser sends "ArrowLeft", so they are translated into the vi
# letter they mean (a diagonal has no arrow key, in C either).
ARROW_DIRECTIONS = {
    "\x1b[a": "k",  # up
    "\x1b[b": "j",  # down
    "\x1b[c": "l",  # right
    "\x1b[d": "h",  # left
}

# The inventory-listing keys (C: the general commands of src/cmd.c):
# 'i' is ddoinv, 'I' is dotypeinv (the class prompt, cmd.c 1748), the
# class glyphs are dotypeinv's class choices, '*' is doprinuse (what is
# worn / wielded) and '$' is doprgold.  None of them is a turn (C:
# ECMD_OK) -- main.py answers them and redraws.
LIST_KEYS = 'iI)["=(*$'


def _answer_key(line: str, kind: str = "") -> str:
    """One typed answer as a key the shared questions understand (C:
    the keystroke getobj / getdir would have read).

    An empty line or ESC is C's ``Never_mind`` -- the console's spelling
    of the web's Escape key -- and an arrow's escape sequence is the
    getdir movement key it stands for.  Everything else is the key the
    player typed.

    A coordinate answer (``ui.prompts.COORD``, C's getpos) keeps the
    CASE: its keys are case-sensitive (``m``/``M``, ``o``/``O`` ...)."""
    text = line.strip()
    if not text or text == "\x1b" or text.lower() in ("esc", "escape"):
        return prompts.CANCEL
    if kind == prompts.COORD:
        return ARROW_DIRECTIONS.get(text.lower(), text)
    # a getdir key is typed in either case, as every selection letter is
    # (the arrow sequences are lower case, so this does not disturb them)
    return ARROW_DIRECTIONS.get(text.lower(), text.lower())


def _say(log: Optional[List[str]], text: str) -> None:
    """C's message line: a refusal is shown at the prompt (so it is not
    lost when the question asks again) and kept in the log ``render()``
    draws under the map.  ``log`` is optional because read_command is
    also called by tests that only want the command back."""
    print(f"   {text}")
    if log is not None:
        log.append(text)


def _ask(
    world: World,
    question: prompts.Question,
    typed: str = "",
    log: Optional[List[str]] = None,
) -> Optional[Command]:
    """C's getobj() / getdir(), answered one line at a time.

    The loop, the retry rule, the refusals and the cancellation are all
    ``ui.prompts``' -- the same ``interview`` the web port's round trips
    step through, one key per POST -- so this front-end only supplies the
    two things that are a console's: where a question is printed
    (``input()``) and how a typed line becomes a key.

    ``typed`` is what the player already put on the line after the
    command key -- the console's own two-keystroke spelling (`Wc`), and
    the very same thing as C's ``W`` followed by ``c`` at the prompt --
    so a console player never has to press Enter twice for one answer.

    None means no command: C's ECMD_CANCEL, which the caller answers with
    a wait (the port has no "nothing happened" command, so a cancelled
    question costs a turn, as it always has).
    """
    return prompts.interview(world, question, _Console(typed, log))


class _Console:
    """The console's end of C's conversation (a ``ui.prompts.Host``):
    ``input()`` is the keyboard, the screen is where C's lines go, and the
    log ``render()`` draws keeps them too.

    It also owns the console's *wire format* translation, which the shared
    ladder must not know about: the terminal sends an arrow as an escape
    sequence, and a player spells ESC ``esc`` or just presses Enter.
    """

    def __init__(self, typed: str = "", log: Optional[List[str]] = None) -> None:
        self.typed = typed
        self.log = log

    def ask(self, prompt: prompts.Prompt) -> str:
        if self.typed:
            line, self.typed = self.typed, ""
        else:
            line = input(prompt.text + " ")
        return _answer_key(line, prompt.kind)

    def tell(self, text: str) -> None:
        _say(self.log, text)


def _or_wait(command: Optional[Command]) -> Command:
    """A cancelled or refused question is a wait (C: the ECMD_CANCEL of
    a getobj / getdir that returned nothing)."""
    return WaitCommand() if command is None else command


def _riding(world: World) -> bool:
    """C's Riding macro (u.usteed != NULL) -- the mounted test the
    '#kick' question needs (Wave 276)."""
    from core.types import you

    return you(world.hero).usteed is not None


def _cast_coord_command(
    world: World, cmd: CastCommand, log: Optional[List[str]] = None
) -> Optional[CastCommand]:
    """C: throwspell's getpos ask behind the skilled fireball (spell.c
    1421-1422 / 1654-1702): after getobj chose the book, the aim prompt
    (``spells.cast_coord_prompt`` -- None for every other book and for
    the unskilled arm) and the shared COORD question read the drop
    square, which rides the returned CastCommand's ``coord``.  A cast
    that asks nothing comes back unchanged."""
    from core import spells

    item = world.items.get(cmd.book_id)
    if item is None:
        return cmd
    line = spells.cast_coord_prompt(world, item)
    if line is None:
        return cmd
    _say(log, line)
    question, lines = prompts.coordinate_question(
        world, "Z", world.hero.pos[0], world.hero.pos[1], goal="the desired position"
    )
    for text in lines:
        _say(log, text)
    result = prompts.coordinate(world, question, _Console("", log))
    if result is None:
        return None
    return CastCommand(book_id=cmd.book_id, direction=cmd.direction, coord=result)


def _read_coord_command(
    world: World, cmd: ReadCommand, log: Optional[List[str]] = None
) -> Optional[ReadCommand]:
    """C: the getpos pre-ask a coordinate-prompting scroll makes after
    getobj chose it: the blessed scroll of fire's explosion centre
    (read.c 1898-1906), the stinking cloud (3087-3102) and the
    controlled teleport -- Teleport_control or a blessed scroll, not
    stunned (teleport.c 872-905).

    The prompt line is the core's pure helper (``scroll_coord_prompt``
    / ``scrolltele_prompt``: both front-ends ask the same question);
    the square is the shared COORD question (``prompts.coordinate``),
    starting on the hero's own square (C's ``cc.x = u.ux``) with C's
    goal text.  The answer rides the returned ReadCommand's ``coord``;
    a scroll that asks nothing comes back unchanged."""
    from core import scrolls, teleport

    item = world.items.get(cmd.item_id)
    if item is None:
        return cmd
    line = scrolls.scroll_coord_prompt(world, item)
    if line is None and item.scroll_type is ScrollType.TELEPORTATION:
        # C's scrolltele controlled prompt (teleport.c 872-905) is a
        # doread pre-seffects arm (read.c 365-577, the named read-arms
        # skip): it asks only for teleportation scrolls, never for a
        # blessed genocide scroll -- whose own prompt is the class
        # getlin (_read_text_command below)
        line = teleport.scrolltele_prompt(world, item)
    if line is None:
        return cmd
    _say(log, line)
    question, lines = prompts.coordinate_question(
        world, "r", world.hero.pos[0], world.hero.pos[1], goal="the desired position"
    )
    for text in lines:
        _say(log, text)
    result = prompts.coordinate(world, question, _Console("", log))
    if result is None:
        return None
    return ReadCommand(item_id=cmd.item_id, coord=result)


def _read_text_command(
    world: World, cmd: ReadCommand, log: Optional[List[str]] = None
) -> Optional[ReadCommand]:
    """C: the getlin pre-ask a genocide scroll makes after getobj
    chose it: the class prompt for a blessed read
    (``do_class_genocide``, read.c 2652) and the species prompt for a
    plain / cursed read (``do_genocide``, read.c 2855).

    The prompt line is the core's pure helper (``scrolls.genocide_prompt``:
    both front-ends ask the same question); the answer is one typed
    line.  The answer rides the returned ReadCommand's ``answer``; a
    scroll that asks nothing comes back unchanged.  An ESC / empty
    line is C's quitchar: the command is returned with ``answer``
    None, and the caller's wait spends the turn (the dowrite
    precedent)."""
    from core import scrolls

    item = world.items.get(cmd.item_id)
    if item is None:
        return cmd
    line = scrolls.genocide_prompt(world, item)
    if line is None:
        return cmd
    answer = input(line + " ")
    if not answer.strip():
        return cmd
    return ReadCommand(item_id=cmd.item_id, answer=answer)


def _apply_confirm(
    world: World, cmd: ApplyCommand, log: Optional[List[str]] = None
) -> Optional[ApplyCommand]:
    """C's ynq at pick_lock (src/lock.c 470-474 / 540-545), asked the
    way the console asks every question it owns: C's qbuf text (from
    core.lock.apply_question -- None when C would not ask, so the
    command runs as-is and the core's refusal line answers), then C's
    own three answers: 'y' confirms, 'n' is the core's silent no-op
    (C's DID_NOTHING -- the house rule spends the turn on it), and
    anything else (C's 'q', ESC) is Never mind -- a wait.

    The magic marker is the exception (PLAN-ITEMS phase G): C's doapply
    routes it to dowrite (apply.c 4362-4364), which asks its own
    getobj("write on", write_ok) and then getlin("What type of %s do you
    want to write?") -- the console asks both here and fills the
    command's ``paper_id`` / ``write_text``.  A cancelled line is C's
    getlin cancel (ECMD_TIME): the caller's wait spends the turn.
    """
    from core import write as _write
    from core.objects import ObjType

    item = world.items.get(cmd.item_id)
    if item is not None and int(item.otyp) == int(ObjType.MAGIC_MARKER):
        # C's getobj("write on", write_ok) -- the shared ITEM question
        paper_q = prompts.Question(
            key="a", want=prompts.ITEM, word="write on", item_id=cmd.item_id
        )
        paper = _ask(world, paper_q, "", log)
        if not isinstance(paper, ApplyCommand) or paper.paper_id is None:
            return None
        # C's getlin -- the shared TEXT question; an empty line / ESC is
        # C's quitchar (the caller's wait spends the turn)
        prompt = _write.write_prompt(world, paper.paper_id)
        answer = input(prompt + " ")
        if not answer.strip():
            return None
        return ApplyCommand(
            item_id=cmd.item_id, paper_id=paper.paper_id, write_text=answer
        )
    question = lock.apply_question(world, cmd.item_id, cmd.dx, cmd.dy)
    if question is None:
        return cmd
    answer = input(question + " [y/n]: ").strip().lower()
    if answer in ("y", "yes"):
        return ApplyCommand(cmd.item_id, cmd.dx, cmd.dy, True)
    if answer in ("n", "no"):
        return ApplyCommand(cmd.item_id, cmd.dx, cmd.dy, False)
    return None


def _engrave_confirm(
    world: World, cmd: EngraveCommand, log: Optional[List[str]] = None
) -> Optional[EngraveCommand]:
    """C's two follow-up questions of doengrave (src/engrave.c;
    PLAN-ITEMS phase F wave F2), asked the way the console asks every
    question it owns: C's "Do you want to add to the current engraving?"
    yn_function (1142-1148, default 'y'; the pure gate is
    ``core.engrave.engrave_add_question`` -- None when C would not ask,
    so the command runs as-is), then C's getlin "What do you want to
    %s the %s here?" (1209-1211, the pure gate is
    ``core.engrave.engrave_prompt`` -- None when C would not prompt).

    The yn's answers are C's three: 'y' (or anything else, C's
    default) appends, 'n' overwrites / wipes, and ESC / 'q' is Never
    mind -- C's ECMD_OK (no turn), so the cancelled command rides back
    with ``confirm=None`` and the step spends nothing on it (the
    '#kick' steed-query precedent).  A cancelled getlin line is C's
    getlin cancel (ECMD_TIME): the caller's wait spends the turn."""
    from core import engrave as _engrave

    question = _engrave.engrave_add_question(world, "player", cmd.stylus_id)
    confirm: Optional[bool] = True
    if question is not None:
        _say(log, question + " [y/n]: ")
        answer = input().strip().lower()
        if answer in ("n", "no"):
            confirm = False
        elif answer in ("q", "quit", ""):
            # C's 'q' / ESC: Never mind (ECMD_OK, no turn)
            return EngraveCommand(stylus_id=cmd.stylus_id, confirm=None)
    prompt = _engrave.engrave_prompt(world, "player", cmd.stylus_id)
    if prompt is not None:
        answer = input(prompt + " ")
        if not answer.strip():
            # C's getlin cancel: ECMD_TIME, no line -- the wait spends it
            return EngraveCommand(stylus_id=cmd.stylus_id, text=None, confirm=confirm)
        return EngraveCommand(stylus_id=cmd.stylus_id, text=answer, confirm=confirm)
    return EngraveCommand(stylus_id=cmd.stylus_id, confirm=confirm)


def _teleport_command(
    world: World, log: Optional[List[str]] = None
) -> Optional[TeleportCommand]:
    """C: dotele's two front questions (src/teleport.c 1033-1162;
    PLAN-ITEMS phase P), asked the way the console asks every question
    it owns.

    The level-teleporter trap's "There is a level teleporter here.
    Trigger it?" y_n (C 1046-1053 -- the console's own yn question,
    like the '#kick' steed query: 'y' triggers, 'n' falls through to
    the horizontal teleport, ESC is Never mind).  Then the
    Teleport_control getlin prompt (C 1190-1291): the pure gate is
    ``teleport.teleport_control_prompt`` and the question is the
    shared TEXT question (``prompts.text_question``), so the console
    and the web port ask the same line; the answer rides the returned
    command's ``destination``.  A plain '#teleport' (no trap, no
    intrinsic) comes back unchanged -- one keystroke, as before."""
    from core import teleport as _teleport
    from core.traps import t_at
    from core.types import TrapType

    trap = t_at(world, world.hero.pos)
    trigger: Optional[bool] = None
    if trap is not None and trap.seen and trap.trap_type is TrapType.LEVEL_TELEPORTER:
        answer = input("There is a level teleporter here. Trigger it? [y/n]: ")
        answer = answer.strip().lower()
        if answer in ("y", "yes"):
            trigger = True
        elif answer in ("n", "no"):
            trigger = False
        else:
            return None  # C's ESC: Never mind
    prompt = _teleport.teleport_control_prompt(world)
    destination: Optional[str] = None
    if prompt is not None:
        question = prompts.text_question("#teleport", prompt)
        destination = prompts.text(world, question, _Console("", log))
        if destination is None:
            return None  # C's ESC at getlin: Never mind
    return TeleportCommand(destination=destination, trigger=trigger)


def _container_command(
    world: World, rest: str, log: Optional[List[str]] = None
) -> Command:
    """The console half of C's doloot / use_container (src/pickup.c;
    PLAN-PICKUP.md phase C, decision 5): `l<letter>` resolves the
    CARRIED container and asks C's three answers; a bare `l` asks the
    direction first (C's getdir, '.' the self -- the container under
    the feet) and resolves the floor container there.

    C's yn_function ladder ("[:oibrs nq or ?]", 3081-3132) collapses
    to the three answers the core has (PLAN-PICKUP §5.1: no menu
    widget): the console asks "look / take out / put in" and carries
    the letter in the command's ``action``.  "put in" then asks which
    object to stash (C's getobj("stash", stash_ok) half, 3183-3192);
    the put-in filter is core.pickup.stash_ok.
    """
    from core import mkobj

    if rest:
        item = prompts.item_by_letter(world, rest)
        if item is None or not mkobj.is_container(item):
            _say(log, prompts.NO_SUCH_OBJECT)
            return WaitCommand()
        return _container_action(world, item.id)
    # the bare `#loot`: C's getdir, '.' the self (NHKF_GETDIR_SELF),
    # through the SHARED ladder (prompts.ask("#loot") is the same
    # question the web port's command_for_key opens -- the ladder
    # answers a movement key with a MoveCommand and the console
    # resolves the floor container at the square it names)
    loot_question = prompts.Question(key="#loot", want=prompts.DIRECTION)
    chosen = _ask(world, loot_question, "", log)
    if not isinstance(chosen, MoveCommand):
        return _or_wait(chosen)
    pos = (world.hero.pos[0] + chosen.dx, world.hero.pos[1] + chosen.dy)
    cont = _floor_container(world, pos)
    if cont is None:
        # C's doloot_core answers the empty square itself (pickup.c
        # 2339 "You have to be at a container to loot it." / 2342-2345
        # the "don't find anything" line, PLAN-PICKUP phase D) -- the
        # console no longer pre-refuses, so the core's reach gate and
        # refusals ride the command
        return ContainerCommand(dx=chosen.dx, dy=chosen.dy)
    return _container_action(world, cont.id)


def _floor_container(world: World, pos) -> Optional[Item]:
    from core import mkobj

    for item in world.items_at(pos):
        if mkobj.is_container(item):
            return item
    return None


def _container_action(world: World, item_id: str) -> Command:
    """C's use_container menu question, the console's three answers
    (PLAN-PICKUP decision 5).  "put in" asks the object to stash
    first (C's getobj("stash", stash_ok)); the answer is C's own menu
    letter, carried in the command."""
    from core.pickup import stash_ok

    answer = input("What do you want to do with it? [look/take out/put in] ")
    answer = answer.strip().lower()
    if answer in ("put", "put in", "i"):
        # C's getobj("stash", stash_ok), 3183-3192
        cont = world.items.get(item_id)
        question = prompts.Question(key="l", want=prompts.ITEM, word="stash")
        chosen = _ask(world, question, "", None)
        if not isinstance(chosen, ContainerCommand):
            return _or_wait(chosen)
        put = world.items.get(chosen.item_id) if chosen.item_id else None
        if put is None or cont is None or not stash_ok(world, cont, put):
            _say(None, "That is a silly thing to stash.")
            return WaitCommand()
        return ContainerCommand(item_id=item_id, action="i", put_id=put.id)
    if answer in ("take", "take out", "o"):
        return ContainerCommand(item_id=item_id, action="o")
    return ContainerCommand(item_id=item_id, action="l")


def _nothing_to_drop(world: World) -> str:
    """C's line for a drop answer the pack cannot honour: getobj's "Not
    carrying anything." on an empty pack, else its retry line."""
    return (
        "Not carrying anything."
        if not world.hero.inventory
        else "You don't have that object."
    )


def _drop_tokens(rest: str) -> Optional[List[Tuple[str, int]]]:
    """The `d` / `D` argument: a sequence of [count]letter tokens
    (C: the getobj count prefix, e.g. `3a`) and/or the C comma (",
    every carried item).  Returns None for anything that is not a
    well-formed argument (the caller waits, like every unbound key).
    A bare letter is count 0 (the whole stack).

    This grammar is the console's own: a prompt answer is one key, so the
    web port's drop question carries no count and no batch (C prints the
    same "[*]" there and shows the pack in a menu).
    """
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
) -> Tuple[Tuple[str, int], ...]:
    """Resolve a token list to the DropCommand's snapshot: (item id,
    count) pairs (the C comma expands to every carried item, count 0).
    An empty tuple means a token named something the pack does not
    hold."""
    items: List[Tuple[str, int]] = []
    for letter, count in tokens:
        if letter == ",":
            items.extend((it.id, 0) for it in world.hero.inventory)
            continue
        item = prompts.item_by_letter(world, letter)
        if item is None:
            return ()
        items.append((item.id, count))
    return tuple(items)


def _drop_command(
    world: World, items: Tuple[Tuple[str, int], ...], log: Optional[List[str]] = None
) -> Optional[DropCommand]:
    """The DropCommand for a resolved item list, with C's corpse
    paranoia asked first (C: better_not_try_to_drop_that, core's
    ``corpse_drop_question`` -- the console asks the player, the
    command's ``force`` flag carries the answer, and a no makes the
    whole command a wait).

    Both ways of choosing the object end here: the ahead-typed
    ``d<args>`` and C's own drop question.
    """
    force = False
    for item_id, _count in items:
        question = drop.corpse_drop_question(world, world.hero, world.items[item_id])
        if question is not None:
            answer = input(question + " [y/n]: ").strip().lower()
            if answer not in ("y", "yes"):
                return None
            force = True
    return DropCommand(items=items, force=force)


def read_command(
    world: World, prompt: str = "Move: ", log: Optional[List[str]] = None
) -> Optional[Command]:
    """Returns None to quit.

    The keymap is C's, case-sensitive in the first letter (PLAN-DROP.md
    decision 4 -- the old .lower() made C's w/W and d/D pairs collide):
    arrows and the vi keys `h j k l y u b n` to move (the same set the
    web port binds; WASD is retired: `w` wields, `d` drops, and C's
    loot command `l` rides `#loot`), `Q` quits
    (C: capital only; `Q<letter>` readies the quiver, `q<letter>`
    quaffs), `g` picks up, `w<letter>` wields / a lone `w` unwields (C:
    dowield; the question offers getobj's `-` too), `W<letter>` wears
    (C: 'W'), `T<letter>` takes off (C: 'T'), `t<letter>` throws (C: 't'
    -- a lone `t` asks which item first; a `3t<letter>` count prefix is
    C's gc.command_count, the volley limit, PLAN-THROW.md phase C),
    `f` fires the quiver (C: 'f' -> dofire, src/dothrow.c -- an empty
    quiver is refilled by C's own autoquiver; `f<letter>` is C's
    doquiver_core fallback, and a `3f` count prefix is the volley
    limit like `3t`), `#talk` talks (C: dotal),
    `A` takes off everything (C: doddoremarm), `d<letter>` drops one (a
    `3d<letter>` count prefix splits the stack) and `D` drops several in
    one turn (C: doddrop; `D,` is the C comma -- everything carried),
    `x` swaps the weapons (C: doswapweapon), `c` closes the door one step
    away along a direction (C: doclose), `Z<letter>` casts a spell (C:
    '#cast'), `z<letter>` zaps a wand, `r<letter>` reads a scroll,
    `e<letter>` eats a food, `X` toggles two-weapon combat (C:
    #twoweapon -- no extended commands in the port), `i` lists the
    inventory (+ `)` `[` `"` `=` `(` for one class, `*` for what is worn
    / wielded, `$` for the wallet -- listings, so they cost no turn),
    `>` / `<` are the stairs, `#loot` is C's doloot (use_container --
    the console asks take-out / put-in / look), `p` pays the shop bill
    (C: dopay),
    `s` searches the eight squares around the hero (C: 's' -> dosearch,
    detect.c: a secret door, a secret corridor, an unseen trap),
    `#pray` / `#offer` are the shrine commands (C: do_extcmd),
    `#kick` is C's kick (dokick, src/dokick.c -- the direction is a
    getdir answer, typed ahead or asked), `#ride` is C's ride (doride,
    src/steed.c 177-193 -- the same getdir spelling; when already riding
    the answer is ignored and the hero dismounts), `a<letter>` applies a tool
    (C: 'a' -> doapply -> pick_lock, src/lock.c -- the skeleton key,
    the lock pick and the credit card; the direction is a getdir
    answer, '.' the self -- the box under the feet -- and C's "Unlock
    it?" ynq is asked here); anything else is a wait.

    Every command that needs a second keystroke asks C's question
    instead of gluing the keys together (``ui/prompts.py``: the same
    ``getobj()`` / ``getdir()`` the web port draws as clickable
    buttons).  What is left on the line after the command key is the
    first answer -- ``Wc`` is C's ``W`` and then ``c`` at the prompt --
    and a bare command key asks for one.  A direction answers with a
    movement key, the vi set ``h j k l y u b n`` (or an arrow), because
    that is what getdir() reads, and a throw's third axis is C's own
    ``<`` / ``>``.  ESC (or an empty answer) is "Never mind.", a letter
    the pack does not hold asks again, a non-wand is "That is a silly
    thing to zap.", and a key that is not a direction is "What a strange
    direction!" -- all of them C's own lines, kept in ``log``.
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
    # C: 'Q' (capital) quits; lowercase 'q' is the quaff command (and
    # `Q<letter>` is the quiver, below)
    if raw == "Q":
        return None
    first = raw[0]
    rest = raw[1:]
    # the movement keys, first of all: an arrow (compared raw, as
    # typed) or the vi set `h j k l y u b n`, the same one the web
    # port binds (ui/web/server.py's MOVEMENT).  A bare vi key moves;
    # a vi key followed by a letter is not a move -- it is C's command
    # of that name (`kh` is C's find -- cmd.c 1722) or an unbound
    # binding, and both end as waits at the bottom of this function.
    # (`#loot` starts with '#', so the set cannot claim it; the
    # container handler below reads it -- C's loot command lives on
    # `l`, which the vi set owns)
    if raw in ARROWS:
        dx, dy = ARROWS[raw]
        return MoveCommand(dx, dy)
    if not rest and first in VI_MOVEMENT:
        dx, dy = VI_MOVEMENT[first]
        return MoveCommand(dx, dy)
    # the throw's count prefix (C: gc.command_count -- `3te` is C's
    # `3t` and then 'e' at the getobj prompt, dothrow.c 351-376;
    # PLAN-THROW.md phase C): C reads the count out of the COMMAND
    # KEYSTROKE (getobj's GETOBJ_ALLOWCNT), and the port's spelling of
    # that keystroke is the digit BEFORE the key -- `3te`, exactly the
    # drop family's `3d<letter>` shape.  A bare `t` carries none.
    shotlimit = 0
    if first.isdigit():
        digits = 0
        while digits < len(raw) and raw[digits].isdigit():
            digits += 1
        if digits < len(raw) and raw[digits] in ("t", "f"):
            if digits + 1 >= len(raw) or raw[digits + 1].isalpha():
                # noqa: E203 -- C's slice.  The bare `3t` / `3f`
                # (no letter after the key) is a prefix with no
                # object: `t` still asks (its getobj prompt), `f`
                # carries none (C's dofire has no getobj)
                shotlimit = int(raw[:digits])
                first = raw[digits]
                rest = raw[digits + 1 :]  # noqa: E203 -- C's slice
    # ...or the digits typed AHEAD of the command key's answer, the
    # `3t<letter>` / `3f` spelling (`3te`: C's `3t` and then 'e' at
    # the getobj prompt) -- the same grammar as the drop family's
    # `3d<letter>` above.  `f` carries the prefix too (C's dofire
    # reads gc.command_count in its ok_to_throw, 498, exactly like
    # dothrow; PLAN-THROW.md phase D)
    if first in ("t", "f") and rest:
        digits = 0
        while digits < len(rest) and rest[digits].isdigit():
            digits += 1
        if 0 < digits < len(rest) and rest[digits].isalpha():
            shotlimit = int(rest[:digits])
            rest = rest[digits:]  # noqa: E203 -- C's slice
    # the pickup command (C: 'g' -> pickobj, pickup.c; C's ',' is the
    # whole-pile pickup -- cmd.c 1805 -- which the port binds to ','
    # here; PLAN-PICKUP.md phase A)
    if not rest and first == "g":
        return PickupCommand()
    if not rest and first == ",":
        return PickupCommand(all=True)
    # the search command (C: 's' -> dosearch, detect.c; core.detect):
    # the 3x3 ring -- secret doors, secret corridors, unseen traps
    if not rest and first == "s":
        return SearchCommand()
    # the look command (C: ':' -> dolook, src/invent.c 4370-4383;
    # PLAN-PICKUP.md phase E): C's own key, "look at what is here" --
    # no prompt, no second keystroke.  step answers it with the lines
    # and spends no turn (C: ECMD_OK)
    if not rest and first == ":":
        return LookCommand()
    # the container command (C: 'l' -> doloot -> use_container, src/
    # pickup.c; PLAN-PICKUP.md phase C, decision 5 -- the console asks
    # take-out / put-in / look, the core selects).  C's `l` belongs to
    # the vi movement set in both ports, so the command rides C's own
    # extended-command spelling `#loot`, exactly as the web port's
    # does: `#loot<letter>` works a CARRIED container; a bare `#loot`
    # asks the direction (C's getdir, '.' the self -- the container
    # under the feet)
    if raw[:5] == "#loot":
        return _or_wait(_container_command(world, raw[5:], log))
    # (the shared ladder owns the question: prompts.ask("#loot") is
    # C's doloot getdir -- the console's grammar above and the web
    # port's command_for_key both open it through prompts.ask)
    # the inventory listings (C: ddoinv / dotypeinv / doprinuse /
    # doprgold).  Capital 'I' (C: inventtype, cmd.c 1748) keeps its case
    # -- inventory_lines asks the class question for it; the other keys
    # fold to lower case, as every selection letter is.
    if not rest and first in LIST_KEYS:
        return ListCommand(first)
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
    if raw == "#teleport":
        # C: '^T' / '#teleport' -> dotele (src/teleport.c 1033-1162).
        # Two questions can sit in front of it (PLAN-ITEMS phase P):
        # the level-teleporter trap's "Trigger it?" y_n (C 1046-1053,
        # the console's own yn question like the '#kick' steed query)
        # and the Teleport_control getlin level prompt (C 1190-1291,
        # the shared TEXT question -- teleport_control_prompt is the
        # pure gate).  Neither is asked when it does not apply, so a
        # plain '#teleport' is still one keystroke.
        return _or_wait(_teleport_command(world, log))
    # the kick (C: '#kick' -> dokick, src/dokick.c; PLAN-KICK.md phase
    # A): C's own extended-command spelling, and the direction is typed
    # ahead of the prompt exactly like every other two-keystroke
    # command (`#kickl` is C's '#kick' and then 'l' at getdir).  A
    # MOUNTED hero gets C's "Kick your steed?" yn_function (dokick.c
    # 1273-1280, default 'y') AFTER the direction (Wave 276): 'y' (or
    # anything else, C's default) kicks the steed, 'n' cancels the
    # keystroke -- C's ECMD_OK, so the step spends no turn.
    if raw[:5] == "#kick":
        kick_question = prompts.Question(key="#kick", want=prompts.DIRECTION)
        chosen = _ask(world, kick_question, raw[5:], log)
        if isinstance(chosen, KickCommand) and _riding(world):
            answer = input("Kick your steed? [y/n]: ").strip().lower()
            if answer in ("n", "no"):
                return WaitCommand()
            return KickCommand(chosen.dx, chosen.dy, True)
        return _or_wait(chosen)
    # the ride (C: '#ride' -> doride, src/steed.c 177-193; Wave 202):
    # C's own extended-command spelling, the direction typed ahead of
    # the prompt exactly like '#kick' (the dismount half ignores it)
    if raw[:5] == "#ride":
        ride_question = prompts.Question(key="#ride", want=prompts.DIRECTION)
        chosen = _ask(world, ride_question, raw[5:], log)
        return _or_wait(chosen)
    # the pay command (C: 'p' -> dopay, src/shk.c): pay the bill of the
    # shop you stand in (PLAN-SPECIAL-ROOMS.md phase 4b)
    if not rest and first == "p":
        return PayCommand()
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
    # the drop family (C: 'd' / 'D' -> dodrop / doddrop, do.c;
    # PLAN-DROP.md phases A + B): the console's own argument grammar --
    # one [count]letter token for `d`, a token list (or the C comma) for
    # `D`, one turn for the batch -- typed ahead of the answer, so it is
    # read before C's question (a bare `d` / `D` opens it)
    if first in ("d", "D") and rest:
        tokens = _drop_tokens(rest)
        if tokens is None or (first == "d" and len(tokens) > 1):
            return WaitCommand()
        items = _drop_items(world, tokens)
        if not items:
            _say(log, _nothing_to_drop(world))
            return WaitCommand()
        return _or_wait(_drop_command(world, items, log))
    # the lone-`w` unwield (C: dowield's hands entry, which the question
    # offers as getobj's `-`; PLAN-DROP.md phase C item 3)
    if not rest and first == "w":
        return WieldCommand()
    # the fire command (C: 'f' -> dofire, src/dothrow.c 468-586;
    # PLAN-THROW.md phase D): C's dofire does NOT ask for an object --
    # it fires the quiver (refilled by autoquiver when empty), and
    # asks only the direction.  The port's spelling keeps C's own
    # fallbacks: a bare `f` asks the direction (the `f` question below
    # -- the shared ladder builds the FireCommand); `f<letter>` answers
    # dofire's doquiver_core prompt (543-555) -- the console carries
    # the letter through the command's item field, and C's own
    # direction getdir still follows; a bare `f` whose autoquiver
    # finds nothing is the core's refusal line (538), no prompt.  The
    # `3f` count prefix rides in like `3t` (the grammar above).
    if first == "f":
        item_id: Optional[str] = None
        if rest:
            item = prompts.item_by_letter(world, rest)
            if item is None:
                _say(log, prompts.NO_SUCH_OBJECT)
                return WaitCommand()
            item_id = item.id
        # C: dofire's getdir -- the shared `f` question (the THROW
        # want, no getobj), typed ahead or asked
        fire_question = prompts.Question(key="f", want=prompts.THROW)
        chosen = _ask(world, fire_question, "", log)
        if not isinstance(chosen, FireCommand):
            return _or_wait(chosen)
        return FireCommand(item_id, chosen.dx, chosen.dy, chosen.dz, shotlimit)
    # everything else that needs an object or a direction is C's two
    # prompts (ui/prompts.py): the letter typed after the command key is
    # the first answer, and an empty answer is C's ESC
    question = prompts.ask(first)
    if question is None:
        return WaitCommand()
    # C: getobj on an empty pack says so and the command is over
    if prompts.nothing_to_ask(world, question):
        _say(log, prompts.NOTHING_CARRIED)
        return WaitCommand()
    chosen = _ask(world, question, rest, log)
    if shotlimit and isinstance(chosen, ThrowCommand):
        return ThrowCommand(chosen.item_id, chosen.dx, chosen.dy, chosen.dz, shotlimit)
    if isinstance(chosen, DropCommand):
        # C's corpse paranoia belongs to the drop, whichever way the
        # object was chosen
        return _or_wait(_drop_command(world, chosen.items, log))
    if isinstance(chosen, ApplyCommand):
        # C's ynq before pick_lock ("Unlock it?" / "Lock it?" / "There
        # is a chest here; unlock its lock?" -- C's qbuf, lock.c
        # 470-474 / 540-545), whichever way the tool was chosen
        return _or_wait(_apply_confirm(world, chosen, log))
    if isinstance(chosen, EngraveCommand):
        # C's two follow-up questions (engrave.c 1142-1148 the yn,
        # 1209-1211 the getlin), asked the way the console asks every
        # question it owns -- the _apply_confirm magic-marker precedent
        return _or_wait(_engrave_confirm(world, chosen, log))
    if isinstance(chosen, ReadCommand):
        # C: the coordinate-prompting scrolls ask getpos after getobj
        # read the letter (read.c 1898-1906 / 3087-3102, teleport.c
        # 872-905) -- the core's pure helpers name the line, the
        # shared COORD question reads the square; a genocide scroll
        # then asks its getlin (read.c 2652 / 2855)
        coord_cmd = _read_coord_command(world, chosen, log)
        if coord_cmd is None:
            return _or_wait(None)
        return _or_wait(_read_text_command(world, coord_cmd, log))
    if isinstance(chosen, CastCommand):
        # C: the skilled fireball asks throwspell's getpos after
        # getobj chose the book (spell.c 1421-1422 / 1654-1702) --
        # the core's pure helper names the line, the shared COORD
        # question reads the drop square
        return _or_wait(_cast_coord_command(world, chosen, log))
    return _or_wait(chosen)


def inventory_lines(world: World, what: str) -> List[str]:
    """The body of one listing command, drawn by the UI from the world.

    C's display functions talk to a window; here the core only formats
    (core.invent's display group) and the console decides where the
    text goes.  ``what`` is the key that asked (ui.console.LIST_KEYS):
    ``i`` the whole pack, a class glyph that class, ``*`` what is in
    use, ``$`` the wallet and ``I`` C's dotypeinv -- the class prompt
    (C: yn_function, invent.c 3973-3987), asked here and validated by
    the core (PLAN-INVENT.md decision 7's split).
    """
    mon = world.hero
    if what == "$":
        # C's doprgold reads hidden_gold(FALSE) itself (invent.c 4563)
        return [invent.doprgold(mon, invent.hidden_gold(world, mon))]
    if what == "*":
        return invent.display_in_use(mon)
    if what == "I":
        return _invent_type_lines(world, mon)
    if what in invent.BUC_TYPES:
        return _buc_type_lines(mon, what)
    return invent.display_inventory(mon, "" if what == "i" else what)


def _buc_type_lines(mon: Monster, buc: str) -> List[str]:
    """The listing a BUC letter resolves to (C 4053-4072: the letters
    ride query_objlist's menu, which the port has no widget for -- the
    prinv lines ARE the listing, the message form of the `i` list).
    The answer goes through invent.dotypeinv (the core validates, the
    refusal line is C's "You have no ... objects.", 4046-4050)."""
    pick = invent.dotypeinv(mon, buc)
    assert pick is not None
    if pick.text:
        return [pick.text]
    by_letter = {it.invlet: it for it in mon.inventory}
    return [
        invent.prinv(mon, by_letter[letter])
        for letter in pick.letters
        if letter in by_letter
    ]


def _invent_type_lines(world: World, mon: Monster) -> List[str]:
    """The console half of C's dotypeinv (src/invent.c 3872-4078):
    C's traditional prompt is yn_function over the collected class
    glyphs plus the BUC letters (3926-3988); the port asks C's own
    question and the CORE resolves the answer (invent.dotypeinv --
    the decision-7 split: the front-end asks, the core validates).
    A single class in the pack is not asked (C 3979-3987: "only one
    thing to itemize") -- it lists straight away.  ESC is C's '\0'
    answer (3975-3978: clear the message window, list nothing).

    C's FULL / PARTIAL menustyle branch (3901-3925) and the unpaid /
    billx letters ('u' / 'x', 3989-4003) are deferred as verified
    SKIP rows in invent.dotypeinv's ledger (the query_objlist
    multi-pick 4064-4072 rides the menu row).  The prompt's
    vocabulary is C's: the class glyphs of the carried classes
    (collect_obj_classes, 3929) plus the BUC letters whose state the
    pack actually holds (3932-3947).  C counts the BUC letters INTO
    class_count (3932-3947 append before the 3973 test), so a non-
    empty pack ALWAYS prompts -- every item lands in some BUC bucket
    (with no identification system, 'X' rides; coins read uncursed,
    so 'U' can too) -- and the "only one thing to itemize" arm
    (3979-3987) is C's effectively-dead single-answer case; the port
    keeps it for the shape.  C's space separator (3933) is
    display-only and is not offered as an answer here."""
    if not mon.inventory:
        # C 3890-3893: the empty pack answers before the prompt
        return ["You aren't carrying anything."]
    choices = _type_choices(world, mon)
    if len(choices) > 1:
        # C 3973-3978: yn_function over the vocabulary; an answer
        # outside it re-asks (C's yn_function loop), ESC lists nothing.
        # The loop guard is an explicit empty answer -- `"" in choices`
        # would be True (the empty string is a substring of everything)
        # and the prompt would never be asked
        answer = None
        while answer is None or answer not in choices:
            answer = input(f"{invent.INVENT_TYPE_PROMPT} [{choices}] ").strip()
            if not answer or answer == "\x1b":
                return []
            answer = answer[0]
    else:
        # only one thing to itemize (C 3979-3987): types[0], no ask
        answer = choices[0]
    pick = invent.dotypeinv(mon, answer)
    assert pick is not None
    if pick.text:
        return [pick.text]
    if answer in invent.BUC_TYPES:
        return _buc_type_lines(mon, answer)
    return invent.display_inventory(mon, answer)


def _type_choices(world: World, mon: Monster) -> str:
    """The prompt's answer vocabulary (C 3926-3948): the carried
    classes' glyphs, then the BUC letters whose count is non-zero, then
    'P' when the pack holds a just-picked item (C 3946-3947's `if
    (jcnt)` arm -- the tally is C's tally_BUCX, 3899; 'u' / 'x' stay
    out: no unpaid items, no bill)."""
    tally = invent.tally_bucx(world, mon)
    choices = invent.collect_obj_classes(mon.inventory)
    if tally.blessed:
        choices += "B"
    if tally.uncursed:
        choices += "U"
    if tally.cursed:
        choices += "C"
    if tally.unknown:
        choices += "X"
    if tally.justpicked:
        choices += "P"
    return choices


def _inventory_line(world: World) -> str:
    """The inventory line: carried items with their own inventory
    letter (``Item.invlet``, C: obj->invlet), worn items marked *worn*
    (the AC of the worn gear is on the status line above).  The name
    half is C's at this site (PLAN-INVENT.md phase C item 4): this is
    the xprname listing (invent.c 2935-2995), whose text is C's
    ``doname`` -- the full C name (count, article, BUC prefix), so a
    real-otyp item renders through ``objnam.doname`` and the demo /
    hand-built (otyp == 0) items keep their stored name through
    doname's decision-8 fallback."""
    inv = world.hero.inventory
    if not inv:
        return "🎒 (empty)"
    parts = []
    for it in inv:
        letter = it.invlet
        name = objnam.doname(world, it)
        if it.owornmask & (W_ARMOR | W_ACCESSORY):
            parts.append(f"[{letter}: {name} *worn*]")
        else:
            parts.append(f"[{letter}: {name}]")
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

    # C's two tty status lines (botl.c do_statusline1 / do_statusline2):
    # the hero's name, rank and characteristics, then the level, gold,
    # HP / Pw / AC, Xp, the move counter and the status conditions.
    # These replaced the demo's emoji line (the weapon's name is on the
    # inventory line below, as C's is).
    lines.append(botl.do_statusline1(world))
    lines.append(botl.do_statusline2(world))
    # the running occupation text (C: the go.occtxt bottom line)
    if world.occupation is not None:
        lines.append(world.occupation.text)
    lines.append(_inventory_line(world))
    lines.append("")
    lines.append("📜 Log:")
    if log:
        for msg in log[-10:]:
            lines.append(f"   {msg}")
    else:
        lines.append("   No events yet.")
    return "\n".join(lines)
