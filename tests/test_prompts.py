"""Tests for the shared questions (ui/prompts.py).

C's two prompts -- ``getobj()`` for the object and ``getdir()`` for the
direction -- are asked by *both* front-ends, so they live in one module:
``ui/console.py`` prints the prompt and reads a line, ``ui/web/server.py``
puts it in a frame and takes one key per POST.  The two suites
(tests/test_console.py, tests/test_web.py) pin what each port does with
it; this one pins the ladder they share -- ``reply`` (one key, as data),
``interview`` (the same step in a loop over a ``Host``), the empty-pack
rule, and C's own lines -- so a refusal or a retry rule cannot be changed
in one front-end and not the other.
"""

from typing import List

from conftest import equip, make_world
from core.commands import (
    QuaffCommand,
    QuiverCommand,
    WearCommand,
    WieldCommand,
    ZapCommand,
)
from core.objects import ObjClass, ObjType
from core.types import Direction, Item, ObjectType, PotionType, WandType
from ui import prompts


def _cloak(letter: str = "a") -> Item:
    return Item(
        id="cloak",
        otype=ObjectType.ARMOR,
        otyp=ObjType.LEATHER_CLOAK.value,
        name="leather cloak",
        oclass=ObjClass.ARMOR.value,
        invlet=letter,
    )


def _dagger(letter: str = "b") -> Item:
    return Item(
        id="dagger",
        otype=ObjectType.WEAPON,
        otyp=ObjType.DAGGER.value,
        name="dagger",
        oclass=ObjClass.WEAPON.value,
        invlet=letter,
    )


def _potion(letter: str = "c") -> Item:
    return Item(
        id="potion",
        otype=ObjectType.POTION,
        name="healing potion",
        oclass=ObjClass.POTION.value,
        potion_type=PotionType.HEALING,
        invlet=letter,
    )


def _wand(letter: str = "d") -> Item:
    return Item(
        id="wand",
        otype=ObjectType.WAND,
        name="wand of cold",
        oclass=ObjClass.WAND.value,
        wand_type=WandType.COLD,
        spe=3,
        invlet=letter,
    )


def _world(*items: Item):
    """A world whose hero carries `items` (``equip`` is the test-only
    writer the other suites use, so the pack's where-state stays
    consistent)."""
    world = make_world()
    for item in items:
        equip(world, world.hero, item)
    return world


class Scripted:
    """A ``prompts.Host`` that answers from a script and remembers what it
    was shown -- the console's shape, with the keyboard replaced."""

    def __init__(self, *keys: str) -> None:
        self.keys = list(keys)
        self.prompts: List[str] = []
        self.lines: List[str] = []

    def ask(self, prompt: prompts.Prompt) -> str:
        self.prompts.append(prompt.text)
        assert self.keys, f"no answer left for {prompt.text!r}"
        return self.keys.pop(0)

    def tell(self, text: str) -> None:
        self.lines.append(text)


# ============================================================
# ask(): which keys open a question
# ============================================================


def test_the_item_commands_each_ask_getobj():
    """C: the command function's first act is getobj(word, obj_ok) -- one
    question per key, and its word is the one C passes ("wear", "take
    off", "ready", ...)."""
    for key in "wWtTdqrezZQD":
        question = prompts.ask(key)
        assert question is not None, key
        assert question.want == prompts.ITEM, key
        assert not question.item_id, key
    assert prompts.ask("W").word == "wear"
    assert prompts.ask("T").word == "take off"
    assert prompts.ask("z").word == "zap"


def test_the_door_asks_getdir_alone():
    """C: doclose calls getdir with no getobj in front of it (lock.c 974).
    Every other key asks nothing -- it is a command of its own or
    unbound."""
    assert prompts.ask("c") == prompts.Question(key="c", want=prompts.DIRECTION)
    for key in ("h", "l", "g", ">", "<", "i", "p", "A", "X", "x", "Y", "#"):
        assert prompts.ask(key) is None, key


# ============================================================
# prompt_for(): the text C prints
# ============================================================


def test_the_item_prompt_is_c_getobj_line():
    """C: "What do you want to %s? [%s or ?*]" (invent.c 1919-1935), and
    the letters in the brackets are the objects whose obj_ok answers
    GETOBJ_SUGGEST -- the cloak, not the dagger, for wear."""
    world = _world(_cloak(), _dagger())
    prompt = prompts.prompt_for(world, prompts.ask("W"))
    assert prompt.text == "What do you want to wear? [a or ?*]"
    assert [choice.key for choice in prompt.choices] == ["a"]


def test_nothing_suggested_falls_back_to_the_whole_pack():
    """C prints "[*]" and shows the pack in a menu when nothing is
    suggested (1931-1934); with no menu here the pack's own letters go in
    the brackets, so the question is never a dead end."""
    world = _world(_dagger())
    prompt = prompts.prompt_for(world, prompts.ask("W"))
    assert prompt.text == "What do you want to wear? [b or ?*]"
    assert [choice.key for choice in prompt.choices] == ["b"]


def test_the_hands_entry_comes_first_for_wield_and_quiver():
    """C: getobj's HANDS_SYM (``-``, the hands_obj entry) is suggested by
    wield_ok and ready_ok only -- it is how either front-end unwields or
    empties the quiver -- and it is never offered by a command that needs
    a real object."""
    world = _world(_cloak(), _dagger())
    wield = prompts.prompt_for(world, prompts.ask("w"))
    assert wield.choices[0] == prompts.Choice(prompts.HANDS_SYM, "- - (bare hands)")
    assert "[- b or ?*]" in wield.text
    quiver = prompts.prompt_for(world, prompts.ask("Q"))
    assert quiver.choices[0].key == prompts.HANDS_SYM
    wear = prompts.prompt_for(world, prompts.ask("W"))
    assert prompts.HANDS_SYM not in [choice.key for choice in wear.choices]


def test_a_direction_prompt_is_the_vi_set_in_compass_order():
    """C: getdir reads a movement keystroke (gc.Cmd.dirchars, the vi set,
    sdir[] at cmd.c 3354) -- so the answer is h j k l y u b n, offered in
    compass order, and the throw adds C's ``<`` / ``>`` for u.dz (the last
    two entries of sdir[])."""
    world = _world()
    zap = prompts.Question("z", prompts.DIRECTION, "zap", item_id="wand")
    prompt = prompts.prompt_for(world, zap)
    assert [choice.key for choice in prompt.choices] == [
        "y",  # nw
        "k",  # n
        "u",  # ne
        "h",  # w
        "l",  # e
        "b",  # sw
        "j",  # s
        "n",  # se
    ]
    assert prompt.text == "In what direction? [y k u h l b j n]"
    throw = prompts.prompt_for(
        world, prompts.Question("t", prompts.THROW, "throw", "d")
    )
    assert [choice.key for choice in throw.choices][-2:] == ["<", ">"]
    assert throw.text == "In what direction? [y k u h l b j n, < up, > down]"


def test_a_door_prompt_offers_the_four_orthogonal_steps():
    """C: doclose reads the four non-diagonal steps -- a door is closed
    along an axis."""
    prompt = prompts.prompt_for(_world(), prompts.ask("c"))
    assert [choice.key for choice in prompt.choices] == ["k", "h", "l", "j"]


# ============================================================
# reply(): one key at an open question, as data
# ============================================================


def test_reply_builds_the_command():
    """The simple shape: one object, one command, nothing to say."""
    world = _world(_cloak())
    outcome = prompts.reply(world, prompts.ask("W"), "a")
    assert outcome == prompts.Reply(command=WearCommand("cloak"))
    assert outcome.lines == ()


def test_reply_keeps_the_question_open_on_a_letter_the_pack_lacks():
    """C: getobj loops on "You don't have that object." (invent.c
    2058-2062) -- the same question comes back, and no command."""
    question = prompts.ask("W")
    world = _world(_cloak())
    outcome = prompts.reply(world, question, "z")
    assert outcome.question == question
    assert outcome.command is None
    assert outcome.lines == (prompts.NO_SUCH_OBJECT,)


def test_reply_ends_the_question_on_a_refusal_that_does_not_ask_again():
    """C: getdir gives up on a key that is not a direction (cmd.c 4116),
    and a callback's silly_thing line ends the question too -- only
    getobj's retry line asks again."""
    world = _world(_dagger())
    strange = prompts.reply(world, prompts.Question("c", prompts.DIRECTION), "e")
    assert strange == prompts.Reply(lines=(prompts.STRANGE_DIRECTION,))
    silly = prompts.reply(world, prompts.ask("z"), "b")  # a dagger, not a wand
    assert silly == prompts.Reply(lines=(prompts.silly_thing("zap"),))


def test_reply_hands_back_the_second_question():
    """C: dozap is getobj then getdir -- the object answer produces the
    next question, not a command."""
    world = _world(_wand())
    outcome = prompts.reply(world, prompts.ask("z"), "d")
    assert outcome.question == prompts.Question(
        "z", prompts.DIRECTION, "zap", item_id="wand"
    )
    assert outcome.command is None


def test_reply_cancels_on_esc():
    """C: ESC is the quitchar of both prompts -- Never_mind, no command,
    no question left open (getdir returns 0)."""
    world = _world(_cloak())
    cancel = prompts.reply(world, prompts.ask("W"), prompts.CANCEL)
    assert cancel == prompts.Reply(lines=(prompts.NEVER_MIND,))
    # the terminal's own byte spells the same thing
    byte = prompts.reply(world, prompts.ask("W"), "\x1b")
    assert byte.lines == (prompts.NEVER_MIND,)


def test_reply_reads_the_direction_keys():
    """The direction answer is getdir's: a movement key of the vi set, and
    ``<`` / ``>`` for the throw's third axis."""
    world = _world(_wand(), _dagger())
    zap = prompts.Question("z", prompts.DIRECTION, "zap", item_id="wand")
    assert prompts.reply(world, zap, "l").command == ZapCommand(
        WandType.COLD, Direction.E
    )
    throw = prompts.Question("t", prompts.THROW, "throw", item_id="dagger")
    assert prompts.reply(world, throw, ">").command is not None


# ============================================================
# interview(): the loop the console runs
# ============================================================


def test_interview_asks_until_a_command_falls_out():
    """The loop both of C's prompts run: getobj's retry, then the answer,
    with every line C prints handed to the host."""
    world = _world(_cloak(), _dagger())
    host = Scripted("z", "a")  # a letter the pack lacks, then the cloak
    assert prompts.interview(world, prompts.ask("W"), host) == WearCommand("cloak")
    assert host.lines == [prompts.NO_SUCH_OBJECT]
    assert host.prompts == ["What do you want to wear? [a or ?*]"] * 2


def test_interview_walks_the_two_question_chain():
    """C: dozap asks the object and then the direction -- two questions,
    one command, and the direction prompt is the second one printed."""
    world = _world(_wand())
    host = Scripted("d", "l")
    assert prompts.interview(world, prompts.ask("z"), host) == ZapCommand(
        WandType.COLD, Direction.E
    )
    assert host.prompts == [
        "What do you want to zap? [d or ?*]",
        "In what direction? [y k u h l b j n]",
    ]


def test_interview_returns_none_on_esc_and_on_a_giving_up_question():
    """None is C's ECMD_CANCEL: "Never mind." at the prompt, or a question
    that gave up -- either way the front-end has no command to run."""
    world = _world(_cloak())
    cancel = Scripted(prompts.CANCEL)
    assert prompts.interview(world, prompts.ask("W"), cancel) is None
    assert cancel.lines == [prompts.NEVER_MIND]
    wand_world = _world(_wand())
    strange = Scripted("d", "e")  # east is not a getdir key
    assert prompts.interview(wand_world, prompts.ask("z"), strange) is None
    assert strange.lines == [prompts.STRANGE_DIRECTION]


def test_interview_answers_the_hands_entry():
    """getobj's ``-`` is suggested by wield and quiver, and answering it
    gives the command with no object at all (the unwield)."""
    assert (
        prompts.interview(_world(), prompts.ask("Q"), Scripted("-")) == QuiverCommand()
    )
    world = _world(_dagger())
    assert prompts.interview(world, prompts.ask("w"), Scripted("-")) == WieldCommand()


# ============================================================
# nothing_to_ask(): C's empty pack
# ============================================================


def test_an_item_question_over_an_empty_pack_is_not_asked():
    """C: getobj's ``*`` menu has nothing to list, so display_pickinv's
    "Not carrying anything." is the whole answer.  A direction question
    (the door) is asked whatever the hero carries."""
    empty = _world()
    assert prompts.nothing_to_ask(empty, prompts.ask("W"))
    assert prompts.nothing_to_ask(empty, prompts.ask("d"))
    assert not prompts.nothing_to_ask(empty, prompts.ask("c"))
    assert not prompts.nothing_to_ask(_world(_cloak()), prompts.ask("W"))


def test_each_command_suggests_only_its_own_class():
    """The obj_ok callbacks are per command (C: wear_ok, wield_ok,
    read_ok, ...), so the same pack offers different letters -- which is
    why the prompt, not the keymap, decides what is reachable."""
    world = _world(_potion(), _cloak())
    drink = [c.key for c in prompts.prompt_for(world, prompts.ask("q")).choices]
    wear = [c.key for c in prompts.prompt_for(world, prompts.ask("W")).choices]
    assert drink == ["c"]
    assert wear == ["a"]
    # and a suggested letter is only a suggestion: any carried letter is
    # an answer, and the core has the last word (QuaffCommand("cloak"))
    assert prompts.reply(world, prompts.ask("q"), "a").command == QuaffCommand("cloak")
