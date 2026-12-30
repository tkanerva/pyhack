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

Two things there are *port* decisions rather than C ones and are marked
as such where they are pinned: the port has no GETOBJ_* classification
(the GETOBJ_SUGGEST / DOWNPLAY / EXCLUDE / EXCLUDE_INACCESS / PROMPT
flags of invent.c 1832-1915) and no per-command empty-pack line, so a
question with nothing suggested lists the whole pack instead of
refusing, and an ITEM question over an empty pack is never asked.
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
from core import getpos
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
    """C: each of these commands asks its one object question with
    getobj(word, obj_ok), so the answer is a single key.  The call
    sites: w/wield (wield.c 378, "wield"), W/wear (do_wear.c 2448,
    "wear"), t/throw (dothrow.c 371, "throw"), T/take off
    (do_wear.c 1850, "take off"), d/drop (do.c 35, "drop"), q/quaff
    (potion.c 571, "drink" -- not "quaff"), r/read (read.c 359,
    "read"), e/eat (eat.c 3717, "eat"), z/zap (zap.c 2652, "zap"),
    Q/quiver (wield.c 537, "ready", or "fire" from #fire).  Each
    command may do its own pre-checks first (dozap's nohands /
    check_capacity, doquiver_core's empty-pack refusal), but the object
    choice itself is always this one question.

    Two capitals that look like the same kind of command are not: Z is
    #cast, which picks a *spell* out of the spell list
    (spell.c 820-829 -> getspell), and D is #droptype, which walks the
    pack in the ggetobj/askchain menu (do.c 936).  Neither calls getobj,
    so neither belongs in this loop."""
    for key in "wWtTdqrezQ":
        question = prompts.ask(key)
        assert question is not None, key
        assert question.want == prompts.ITEM, key
        assert not question.item_id, key
    assert prompts.ask("W").word == "wear"
    assert prompts.ask("T").word == "take off"
    assert prompts.ask("z").word == "zap"


def test_the_door_asks_getdir_alone():
    """C: doclose calls getdir with no getobj in front of it (lock.c 974),
    so `c` is the direction question alone.  Every other key here asks
    neither question: h/l are movement, >/< are the stairs, i is the
    inventory, p is #pay, A is #takeoffall and X is #twoweapon, g is the
    #rush prefix, x is #swap and Y is bound to nothing.  `#` does prompt
    -- but for the *name* of an extended command (doextcmd), which is
    neither getobj nor getdir, so this ladder answers None for it."""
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
    """A *port* fallback, not a C one.  C never reaches the prompt here:
    with nothing suggested, no downplayed letter, no hands entry and no
    GETOBJ_PROMPT, getobj gives up at invent.c 1912-1914 with
    You("don't have anything %sto %s.", ...) = "You don't have anything
    to wear." (a lone dagger is GETOBJ_EXCLUDE for wear_ok, do_wear.c
    3417-3424, and '-' is EXCLUDE too).  C's bracket forms are
    " [%s or ?*]" for suggested letters and bare " [*]" when the prompt
    is still reached with an empty letter list (1931-1934).  The port has
    no such early refusal: it lists the pack's own letters instead, so the
    question is never a dead end.  That rendering is port-wide (see
    tests/test_web.py:480 and test_console.py:727-733, where the same
    fallback carries the whole pack for a naked `z`)."""
    world = _world(_dagger())
    prompt = prompts.prompt_for(world, prompts.ask("W"))
    assert prompt.text == "What do you want to wear? [b or ?*]"
    assert [choice.key for choice in prompt.choices] == ["b"]


def test_the_hands_entry_comes_first_for_wield_and_quiver():
    """C: getobj's HANDS_SYM (``-``, hack.h 577, returned as &hands_obj) is
    what the callbacks answer for a NULL object: wield_ok gives
    GETOBJ_SUGGEST (wield.c 338-339), ready_ok GETOBJ_SUGGEST only when
    something is already readied and GETOBJ_DOWNPLAY when nothing is
    (wield.c 301-302), and every other callback answers GETOBJ_EXCLUDE
    (wear_ok via equip_ok, do_wear.c 3409-3410; throw_ok, dothrow.c
    319-320; zap_ok; drink_ok), which makes '-' a "mime" no-op rather
    than an answer (invent.c 1955-1958).  Because getobj puts a SUGGEST
    hands entry at the head of the letter buffer (1832-1837), it is the
    first thing in the brackets.  C's label for it is getobj_hands_txt
    (1719-1736): "your bare hands (wielded)" for wield ("gloved" with
    gloves), "empty quiver" / "empty quiver (nothing readied)" for
    ready, and "your hands" elsewhere; "- - (bare hands)" is the port's
    wording."""
    world = _world(_cloak(), _dagger())
    wield = prompts.prompt_for(world, prompts.ask("w"))
    assert wield.choices[0] == prompts.Choice(prompts.HANDS_SYM, "- - (bare hands)")
    assert "[- b or ?*]" in wield.text
    quiver = prompts.prompt_for(world, prompts.ask("Q"))
    # C hides it from the brackets while nothing is readied (DOWNPLAY puts
    # it in altlets, 1885-1892) but still accepts it, because DOWNPLAY also
    # sets allownone; the port's choice list keeps it visible either way.
    assert quiver.choices[0].key == prompts.HANDS_SYM
    wear = prompts.prompt_for(world, prompts.ask("W"))
    assert prompts.HANDS_SYM not in [choice.key for choice in wear.choices]


def test_a_direction_prompt_is_the_vi_set_in_compass_order():
    """C: getdir reads a movement keystroke from gc.Cmd.dirchars, which
    reset_commands() fills from `sdir[] = "hykulnjb><"` (cmd.c 3354,
    bound at 3471-3478), so the eight horizontal answers are h j k l y u
    b n and the vertical pair are sdir's last two letters: '>' is
    DIR_DOWN and '<' is DIR_UP (3977-3978, `cmdq->dirz > 0 ? DIR_DOWN :
    DIR_UP`).  C's prompt itself carries no letter list -- it is
    yn_function("In what direction?", NULL, ...) (3996-3997), and
    '?'/cmdassist draws the compass grid instead (help_dir) -- and the
    vertical keys are not a throw speciality: any caller of getdir can
    answer '>' / '<' ('.' and 's' mean "here", '_' is the fake mouse).
    The port inlines the keys in *screen* order (nw n ne, w e, sw s se)
    rather than sdir's declaration order, and lists the two vertical keys
    "< up", "> down" -- up first, the reverse of sdir."""
    world = _world()
    # H1b-2c-iv: the `z` ladder question carries the THROW want so the
    # < / > vertical keys are offered (C's plain getdir never sets u.dz
    # -- the reachability divergence in core.zap.zap_updown).
    zap = prompts.Question("z", prompts.THROW, "zap", item_id="wand")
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
        "<",  # up
        ">",  # down
    ]
    assert prompt.text == "In what direction? [y k u h l b j n, < up, > down]"
    throw = prompts.prompt_for(
        world, prompts.Question("t", prompts.THROW, "throw", "d")
    )
    assert [choice.key for choice in throw.choices][-2:] == ["<", ">"]
    assert throw.text == "In what direction? [y k u h l b j n, < up, > down]"


def test_a_door_prompt_offers_the_four_orthogonal_steps():
    """A port narrowing, not a C rule.  doclose calls plain
    getdir((char *) 0) (lock.c 974), so C accepts any direction key; it
    then looks at the single square u.ux + u.dx, u.uy + u.dy for a door
    (977-985), so a diagonal simply finds nothing there.  The port offers
    only the four axis steps (N W E S -- test_console.py:744 pins the
    same four) since a door is closed along an axis."""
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
    """C: getdir gives up on a key that is no direction -- it prints
    "What a strange direction!" and returns 0 (cmd.c 4103-4119; only a
    *quit* key, `quitchars[] = " \\r\\n\\033"` (decl.c 96), is silent) --
    and a callback's silly_thing line ends the question too: getobj checks
    the chosen object *once*, after its retry loop, and
    `if (obj_ok(otmp) == GETOBJ_EXCLUDE) { silly_thing(word, otmp);
    return NULL; }` (invent.c 2071-2074).  Only getobj's two retry lines
    ("You don't have that object." 2058-2062, "You don't have that
    many!" 2063-2068) come back with the same question."""
    world = _world(_dagger())
    strange = prompts.reply(world, prompts.Question("c", prompts.DIRECTION), "e")
    assert strange == prompts.Reply(lines=(prompts.STRANGE_DIRECTION,))
    silly = prompts.reply(world, prompts.ask("z"), "b")  # a dagger, not a wand
    assert silly == prompts.Reply(lines=(prompts.silly_thing("zap"),))


def test_reply_hands_back_the_second_question():
    """C: dozap is getobj("zap", zap_ok, GETOBJ_NOFLAGS) (zap.c 2652) and
    then, for a wand whose oc_dir is not NODIR, getdir (2667) -- the
    object answer produces the next question, not a command.  Note the
    gate: a wand of light or of nothing (NODIR) never asks a direction at
    all, and a cancelled direction is not a cancel for dozap -- it prints
    "%s glows and fades." and still spends the turn (2667-2669, 2696)."""
    world = _world(_wand())
    outcome = prompts.reply(world, prompts.ask("z"), "d")
    # H1b-2c-iv: the `z` ladder question carries the THROW want so the
    # < / > vertical keys are offered (C's plain getdir never sets u.dz
    # -- the reachability divergence in core.zap.zap_updown).
    assert outcome.question == prompts.Question(
        "z", prompts.THROW, "zap", item_id="wand"
    )
    assert outcome.command is None


def test_reply_cancels_on_esc():
    """C: ESC is one of the quit keys of both prompts -- `quitchars[]` is
    " \\r\\n\\033" (decl.c 96), so space and a bare return quit too.  At
    getobj that prints Never_mind and returns NULL (invent.c 1950-1953);
    getdir returns 0 *silently* (cmd.c 4103-4119) and the caller decides
    what to say (dozap's "glows and fades", get_adjacent_loc's
    pline1(Never_mind), lock.c's plain ECMD_CANCEL).  The port answers
    Never_mind at both questions and leaves nothing open."""
    world = _world(_cloak())
    cancel = prompts.reply(world, prompts.ask("W"), prompts.CANCEL)
    assert cancel == prompts.Reply(lines=(prompts.NEVER_MIND,))
    # the terminal's own byte spells the same thing
    byte = prompts.reply(world, prompts.ask("W"), "\x1b")
    assert byte.lines == (prompts.NEVER_MIND,)


def test_reply_reads_the_direction_keys():
    """The direction answer is getdir's: a movement key of the vi set, and
    ``<`` / ``>`` for the vertical pair (sdir's last two entries, where
    '>' is DIR_DOWN).  A throw can go down: throw_obj rejects only the
    "here" answer (`.`, u.dx == u.dy == u.dz == 0 -> "You cannot throw an
    object at yourself.", dothrow.c 133-137)."""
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
        "In what direction? [y k u h l b j n, < up, > down]",
    ]


def test_interview_returns_none_on_esc_and_on_a_giving_up_question():
    """None is the front-end's "there is no command to run", which is
    C's ECMD_CANCEL only sometimes.  At the object question a quit key
    gives it (invent.c 1950-1953, and dozap returns ECMD_CANCEL for a
    NULL object, zap.c 2653-2654).  At a *direction* question C's answer
    belongs to the caller: doclose and throw_obj cancel (lock.c 975,
    dothrow.c 98-102), but dozap's `need_dir && !getdir()` arm prints
    "%s glows and fades." and falls through to `return ECMD_TIME`
    (zap.c 2667-2669, 2696) -- the turn *is* spent.  The ladder has no
    command either way, so it answers None and the port loses that
    distinction."""
    world = _world(_cloak())
    cancel = Scripted(prompts.CANCEL)
    assert prompts.interview(world, prompts.ask("W"), cancel) is None
    assert cancel.lines == [prompts.NEVER_MIND]
    wand_world = _world(_wand())
    strange = Scripted("d", "e")  # east is not a getdir key
    assert prompts.interview(wand_world, prompts.ask("z"), strange) is None
    assert strange.lines == [prompts.STRANGE_DIRECTION]


def test_interview_answers_the_hands_entry():
    """getobj's ``-`` is the hands_obj answer of wield and quiver, and
    answering it gives the command with no object at all (the unwield).
    The quiver question needs a non-empty pack: doquiver_core refuses
    before getobj when there is nothing to ready
    ("You have nothing to ready for firing.", wield.c 527-532), and the
    hands answer itself is "You now have no ammunition readied." -- or
    "You already have no ammunition readied!" when the quiver was
    already empty -- for ECMD_OK, i.e. no turn (542-551); only ``w``'s
    hands answer is the bare unwield (dowield -> setuwep(NULL))."""
    assert (
        prompts.interview(_world(_dagger()), prompts.ask("Q"), Scripted("-"))
        == QuiverCommand()
    )
    world = _world(_dagger())
    assert prompts.interview(world, prompts.ask("w"), Scripted("-")) == WieldCommand()


# ============================================================
# nothing_to_ask(): the port's empty-pack rule (C's varies)
# ============================================================


def test_an_item_question_over_an_empty_pack_is_not_asked():
    """C's answer to an empty pack depends on the command, and the port
    folds the two into one.  For a callback that excludes the hands entry
    there is no suggestion, so getobj refuses *before* prompting with
    You("don't have anything %sto %s.", ...) -- "You don't have anything
    to wear." (invent.c 1912-1914); "Not carrying anything." is
    display_pickinv's line for the ``?``/``*`` menu answer
    (test_invent.py:750), not this one.  A command that passes
    GETOBJ_PROMPT ("drop", "throw", "read": do.c 35, dothrow.c 371,
    read.c 359) or whose callback offers the hands entry ("wield", and
    "quiver" once something is readied) still asks, with the bare
    " [*]" bracket at 1931-1932.  The port has a single empty-pack
    answer for the whole ladder -- not asked, the line being
    "Not carrying anything." (pinned for the console in
    test_console.py:663-669) -- so this pins that convention rather than
    `d`'s C prompt.  A direction question (the door) needs no inventory
    and is asked whatever the hero carries."""
    empty = _world()
    assert prompts.nothing_to_ask(empty, prompts.ask("W"))
    assert prompts.nothing_to_ask(empty, prompts.ask("d"))
    assert not prompts.nothing_to_ask(empty, prompts.ask("c"))
    assert not prompts.nothing_to_ask(_world(_cloak()), prompts.ask("W"))


def test_each_command_suggests_only_its_own_class():
    """The obj_ok callbacks are per command (C: wear_ok, wield_ok,
    read_ok, ...) and only their GETOBJ_SUGGEST rows go into the brackets,
    so the same pack offers different letters -- which is why the prompt,
    not the keymap, decides what is reachable.  drink_ok (potion.c
    517-520) allows POTION_CLASS alone, wear_ok excludes every class but
    armor/ring/amulet (do_wear.c 3417-3424).

    The last line is a port convention on top of that: in C any carried
    letter *is* an answer, but the callback still has the last word inside
    getobj -- `if (obj_ok(otmp) == GETOBJ_EXCLUDE) { silly_thing(word,
    otmp); return NULL; }` (invent.c 2071-2074) -- so quaffing a cloak
    never yields an object at all, only "That is a silly thing to drink."
    The port hands the command to the core, which owns that refusal."""
    world = _world(_potion(), _cloak())
    drink = [c.key for c in prompts.prompt_for(world, prompts.ask("q")).choices]
    wear = [c.key for c in prompts.prompt_for(world, prompts.ask("W")).choices]
    assert drink == ["c"]
    assert wear == ["a"]
    # and a suggested letter is only a suggestion: any carried letter is
    # an answer, and the core has the last word (QuaffCommand("cloak"))
    assert prompts.reply(world, prompts.ask("q"), "a").command == QuaffCommand("cloak")


# ============================================================
# The coordinate question (C: getpos, core.getpos.getpos_key)
# ============================================================


def test_the_coordinate_question_puts_the_cursor_square_in_the_prompt():
    """C: getpos's "Move cursor to %s:" text (getpos.c 861) with the
    port's cursor square; the buttons are the movement keys and the
    four pick keys."""
    world = _world()
    question, lines = prompts.coordinate_question(
        world, "r", 6, 4, goal="the desired position"
    )
    assert lines == ("(For instructions type a '?')",)
    assert question.want == prompts.COORD
    prompt = prompts.prompt_for(world, question)
    assert prompt.kind == prompts.COORD
    assert prompt.text == "Move cursor to the desired position: (6,4)"
    keys = [c.key for c in prompt.choices]
    for key in ("h", "j", "k", "l", ".", ",", ";", ":"):
        assert key in keys


def test_the_coordinate_ladder_walks_then_answers_the_pick():
    """One key per pass through the shared ladder: two steps east then
    `.` -- the answer is the LOOK_TRADITIONAL GetposResult the pick
    square names."""
    world = _world()
    question, _lines = prompts.coordinate_question(
        world, "r", 6, 4, goal="the desired position"
    )
    host = Scripted("l", "l", ".")
    result = prompts.coordinate(world, question, host)
    assert result is not None and result.ok
    assert (result.x, result.y) == (8, 4)
    assert result.result == getpos.LOOK_TRADITIONAL
    assert host.prompts[0] == "Move cursor to the desired position: (6,4)"
    assert host.prompts[1] == "Move cursor to the desired position: (7,4)"
    assert host.prompts[2] == "Move cursor to the desired position: (8,4)"


def test_a_coordinate_toggle_rides_the_reply_lines():
    """The loop's toggles print C's line and keep the SAME question
    open -- the Reply carries both the question and the line."""
    world = _world()
    question, _lines = prompts.coordinate_question(world, "r", 6, 4)
    rep = prompts.reply(world, question, "#")
    assert rep.question is question
    assert rep.coord is None
    assert rep.lines == ("Automatic description of features under cursor is on.",)


def test_escape_at_the_coordinate_question_aborts_without_never_mind():
    """C's getpos reads ESC itself: it answers result -1 with cc at
    (-10, -10) -- it is NOT getobj / getdir's "Never mind." cancel."""
    world = _world()
    question, _lines = prompts.coordinate_question(world, "r", 6, 4)
    host = Scripted("Escape")
    result = prompts.coordinate(world, question, host)
    assert result is not None and not result.ok
    assert (result.x, result.y) == (-10, -10)
    assert host.lines == []


def test_the_console_keeps_the_case_of_a_coordinate_answer():
    """The getpos keys are case-sensitive (m/M, o/O ...); the console
    lowercases an ordinary selection letter but not a coordinate one."""
    from ui import console as console_ui

    assert console_ui._answer_key("M") == "m"
    assert console_ui._answer_key("M", prompts.COORD) == "M"


# ============================================================
# The text question (C: getlin, windows.c 1868-1903; PLAN-ITEMS phase P)
# ============================================================


def test_the_text_question_carries_c_query_line():
    """C: getlin prints the caller's query and reads the answer on the
    line below it (windows.c 1869).  The question's Prompt text IS
    that query; the answer is the whole line, not a letter."""
    world = _world()
    question = prompts.text_question(
        "#teleport", "To what level do you want to teleport?"
    )
    assert question.want == prompts.TEXT
    prompt = prompts.prompt_for(world, question)
    assert prompt.kind == prompts.TEXT
    assert prompt.text == "To what level do you want to teleport?"
    assert prompt.choices == ()


def test_the_text_answer_is_the_line_mungspaced_where_c_does():
    """C: write.c 128 runs mungspaces on the getlin answer (collapse
    runs, drop the leading / trailing space); teleport.c's level
    prompt does NOT (its caller atoi's the line).  The trim is the
    question's own TextAsk.trim."""
    world = _world()
    trimmed = prompts.text_question("w", "What type of scroll?")
    rep = prompts.reply(world, trimmed, "  scroll  of  fire  ")
    assert rep.text == "scroll of fire"
    raw = prompts.text_question("#teleport", "To what level?", trim=False)
    rep = prompts.reply(world, raw, "  3  ")
    assert rep.text == "  3  "


def test_the_text_question_cancels_on_esc():
    """C: ESC is the quitchar of getlin too -- "Never mind." (the same
    cancel as getobj / getdir; the ladder's CANCEL_KEYS check runs
    before the TEXT branch)."""
    world = _world()
    question = prompts.text_question("#teleport", "To what level?")
    rep = prompts.reply(world, question, prompts.CANCEL)
    assert rep.text is None
    assert rep.lines == (prompts.NEVER_MIND,)


def test_the_text_ladder_answers_on_a_host():
    """The console's shape: prompts.text loops reply over a Host and
    hands back the finished line."""
    world = _world()
    question = prompts.text_question("#teleport", "To what level?")
    host = Scripted("3")
    assert prompts.text(world, question, host) == "3"
    assert host.prompts == ["To what level?"]


def test_the_teleport_yn_question_is_c_line():
    """C 1047: the level teleporter's "There is a level teleporter
    here. Trigger it?" -- the same yn shape as the '#kick' steed
    query (PLAN-ITEMS phase P): 'y' the default, 'n' the fall-through."""
    world = _world()
    question = prompts.Question(key="#teleport", want=prompts.YN)
    prompt = prompts.prompt_for(world, question)
    assert prompt.text == "There is a level teleporter here. Trigger it? [y/n]:"
    yes = prompts.reply(world, question, "y")
    assert yes.command is not None and yes.command.trigger is True
    no = prompts.reply(world, question, "n")
    assert no.command is not None and no.command.trigger is False
