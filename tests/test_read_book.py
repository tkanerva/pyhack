"""Tests for the spellbook half of doread (core.scrolls.read_book).

C ground truth: ``doread`` (read.c 330-648) hands EVERY SPBOOK_CLASS
object to ``study_book`` (609-611) BEFORE seffects / useup, so reading
a spellbook never consumes it and never runs a scroll effect.
``study_book`` (spell.c 467-641) sets up the study and ``learn()``
(355-463) does the work:

* the too-hard lottery (582-601): an uncursed book rolls
  ``rnd(20) > read_ability`` (read_ability = ACURR(A_INT) + 4 +
  u.ulevel/2 - 2*oc_level); the demo hero (INT 15, level 1) reads 15 /
  11 / 17 for a level 2 / 4 / 1 book, so the empty-SeqRng tripwire of
  the old draw-free path is GONE -- every study feeds a roll;
* the spell-memory scan (393-395): the first slot whose ``sp_otyp`` is
  the book's otyp, else the first free slot;
* a NEW spell (425-436): ``svs.spl_book[i]`` is filled at KEEN + 1
  (C's incrnknow(i, 1)) and the hero is told -- ``You("learn %s.")``
  with no letter for the FIRST spell (430-431), ``You("add %s to your
  repertoire, as '%c'.")`` for every later slot (434-435);
* a book whose spell is ALREADY memorised (399-413): the refresh arm
  -- ``Your("knowledge of %s is %s.", splname, spellknow(i) ? "keener"
  : "restored")`` + incrnknow(i, 1) (the know-state is now live,
  SpellMem.known);
* ``makeknown((int) booktype)`` (438-448) -- the book's type name is
  discovered by the read itself.

The port collapses C's multi-turn ``nomul`` occupation, the dull-book
sleep arm and the novel's tribute arm to one turn (documented in
read_book's docstring).  The study now DRAWS: the too-hard ``rnd(20)``
and learn()'s ``exercise(A_WIS, TRUE)`` -- the C-383 one is
UNCONDITIONAL (every study draws one), and the refresh arm adds C 412's
second one (so a refresh study draws exercise twice, a new spell once)
-- so every pin below feeds the rolls (the "not too hard" arm needs a
roll at or below the book's read_ability).
"""

from core import ReadCommand, step
from core.events import MessageEvent
from core.invent import addinv, type_name_known
from core.objects import ObjClass, ObjType
from core.scrolls import read_book, read_scroll
from core.spells import KEEN, known_spells
from core.types import (
    Item,
    ObjectType,
    ScrollType,
    SpellType,
    World,
    you,
)
from conftest import SeqRng, make_monster, make_world


def _book(
    w: World, spell, otyp=ObjType.SPE_MAGIC_MISSILE.value, name="book of magic missile"
):
    """A real-otyp spellbook in the hero's pack (the demo kit's shape).
    addinv assigns the inventory letter (the getobj answer the prompt
    pin reads)."""
    book = Item(
        id="book_0",
        otype=ObjectType.BOOK,
        name=name,
        otyp=otyp,
        oclass=ObjClass.SPBOOK.value,
        spell_type=spell,
        spe=5,
    )
    addinv(w, "player", book)
    return book


def test_read_book_adds_the_spell_to_the_memory():
    """C 425-436: a new spell joins the repertoire, the FIRST slot
    (C's `!i` arm, 430-431) carries no letter.  The study draws the
    too-hard ``rnd(20)`` (a level-2 book's read_ability is 15, so a
    roll of 1 is "not too hard") and learn()'s ``exercise(A_WIS,
    TRUE)`` (one rn2(19))."""
    w = make_world()
    book = _book(w, SpellType.MAGIC_MISSILE)
    ev = read_book(w, "player", book.id, SeqRng(1, 0))
    assert ev == [
        MessageEvent("You begin to memorize the runes."),
        MessageEvent('You learn "magic missile".'),
    ], [str(e) for e in ev]
    mem = you(w.hero).spells
    assert mem[0] is not None and mem[0].sp_id is SpellType.MAGIC_MISSILE
    assert mem[0].sp_lev == 2  # the magic missile row's level (SPELL row)
    assert mem[0].known == KEEN + 1  # C: incrnknow(i, 1)
    assert known_spells(w) == [SpellType.MAGIC_MISSILE]
    # C: the book is NEVER used up (doread returns through study_book,
    # 609-611 -- before the useup at 636-646)
    assert w.items["book_0"] is book and book.carrier == "player"
    assert book.spe == 5


def test_the_second_spell_names_its_letter():
    """C 434-435: every slot after the first says "add ... as 'b'."
    (the first spell is always 'a', so no letter is mentioned).  The
    cone-of-cold book (level 4) reads read_ability 11, so the roll of
    1 is "not too hard"."""
    w = make_world()
    b1 = _book(w, SpellType.MAGIC_MISSILE)
    read_book(w, "player", b1.id, SeqRng(1, 0))
    b2 = Item(
        id="book_1",
        otype=ObjectType.BOOK,
        name="book of cone of cold",
        otyp=ObjType.SPE_CONE_OF_COLD.value,
        oclass=ObjClass.SPBOOK.value,
        spell_type=SpellType.CONE_OF_COLD,
        spe=5,
    )
    addinv(w, "player", b2)
    ev = read_book(w, "player", b2.id, SeqRng(1, 0))
    assert ev == [
        MessageEvent("You begin to memorize the runes."),
        MessageEvent('You add "cone of cold" to your repertoire, as \'b\'.'),
    ], [str(e) for e in ev]
    assert known_spells(w) == [SpellType.MAGIC_MISSILE, SpellType.CONE_OF_COLD]


def test_rereading_a_known_book_is_the_refresh_arm():
    """C 399-413: the spell is already in memory -- the refresh arm.
    The know-state is now live: a positive ``spellknow`` answers
    "keener" (C's truthiness), and incrnknow(i, 1) refreshes it.  The
    memory does NOT grow a second slot."""
    w = make_world()
    book = _book(
        w,
        SpellType.HEALING,
        otyp=ObjType.SPE_HEALING.value,
        name="book of healing",
    )
    read_book(w, "player", book.id, SeqRng(1, 0))
    # the refresh study draws THREE rolls: the too-hard rnd(20) (1 <= 15,
    # not too hard), learn()'s unconditional C-383 exercise (rn2(19) ->
    # 0) and the refresh arm's C-412 second exercise (rn2(19) -> 0).
    ev = read_book(w, "player", book.id, SeqRng(1, 0, 0))
    assert ev == [
        MessageEvent("You begin to memorize the runes."),
        MessageEvent('Your knowledge of "healing" is keener.'),
    ], [str(e) for e in ev]
    assert known_spells(w) == [SpellType.HEALING]
    # and still no useup (C: doread never consumes a book)
    assert book.carrier == "player"


def test_the_read_discovers_the_book_type():
    """C 438-448: makeknown((int) booktype) -- the read itself marks
    the book's type name known (the discovery choke point's book)."""
    w = make_world()
    book = _book(w, SpellType.MAGIC_MISSILE)
    assert not type_name_known(w, book.otyp)
    read_book(w, "player", book.id, SeqRng(1, 0))
    assert type_name_known(w, book.otyp)


def test_a_book_without_a_spell_is_blank():
    """C 506-510: "This spellbook is all blank." -- the port's
    SpellType carries no blank-paper member, so an untagged book is
    the blank one; the memory stays empty.  Draw-free (the blank arm
    returns before the study)."""
    w = make_world()
    book = _book(w, None, name="blank book")
    ev = read_book(w, "player", book.id, SeqRng())
    assert ev == [MessageEvent("This spellbook is all blank.")], [str(e) for e in ev]
    assert known_spells(w) == []


def test_a_monster_reader_gets_the_silly_thing():
    """C's read_ok getobj callback is the hero's own (read.c
    315-325); a monster never studies -- a direct call gets the
    silly_thing line (558-561) and the memory is untouched."""
    w = make_world(monsters=[make_monster("goblin")])
    goblin = w.actors["goblin_0"]
    book = Item(
        id="book_g",
        otype=ObjectType.BOOK,
        name="book of magic missile",
        otyp=ObjType.SPE_MAGIC_MISSILE.value,
        oclass=ObjClass.SPBOOK.value,
        spell_type=SpellType.MAGIC_MISSILE,
        carrier=goblin.id,
    )
    w.items[book.id] = book
    w.actors[goblin.id].inventory.append(book)
    ev = read_book(w, goblin.id, book.id, SeqRng())
    assert ev == [MessageEvent("That is a silly thing to read.")], [str(e) for e in ev]
    assert known_spells(w) == []


def test_the_step_read_command_routes_a_book():
    """The demo's read dispatch: ReadCommand over a CARRIED book goes
    through read_book (the step's ReadCommand arm -> read_scroll ->
    the SPBOOK_CLASS route, read.c 609-611) -- the spell lands and no
    scroll message is printed."""
    w = make_world()
    book = _book(w, SpellType.MAGIC_MISSILE)
    ev = step(w, ReadCommand(book.id), SeqRng(1, 0))
    assert MessageEvent("You begin to memorize the runes.") in ev, [str(e) for e in ev]
    assert MessageEvent('You learn "magic missile".') in ev, [str(e) for e in ev]
    assert not any(
        "scroll" in str(e).lower() for e in ev if isinstance(e, MessageEvent)
    ), [str(e) for e in ev]
    assert known_spells(w) == [SpellType.MAGIC_MISSILE]
    assert book.carrier == "player" and book.spe == 5


def test_the_step_read_command_keeps_the_scroll_route():
    """The control: the same ReadCommand over a carried scroll still
    reads the scroll (the route above is book-only)."""
    w = make_world()
    scroll = Item(
        id="scr_0",
        otype=ObjectType.SCROLL,
        name="blank paper",
        otyp=ObjType.SCR_BLANK_PAPER.value,
        oclass=ObjClass.SCROLL.value,
        # the port's read dispatch reads ScrollType (C: the otyp switch);
        # a hand-built item without the tag answers "nothing to read"
        scroll_type=ScrollType.BLANK_PAPER,
    )
    addinv(w, "player", scroll)
    ev = step(w, ReadCommand(scroll.id), SeqRng())
    assert MessageEvent("This scroll seems to be blank.") in ev, [str(e) for e in ev]
    assert known_spells(w) == []


def test_the_prompt_letter_routes_a_book_to_read():
    """The shared getobj ladder (ui.prompts): the 'r' read prompt
    accepts the spellbook (read_ok offers SCROLL_CLASS + SPBOOK_CLASS,
    read.c 315-325) and its answer IS the ReadCommand -- the front-end
    needs no change for the book route to reach the core."""
    from ui import prompts

    w = make_world()
    book = _book(w, SpellType.MAGIC_MISSILE)
    question = prompts.ask("r")
    assert question is not None
    outcome = prompts.reply(w, question, book.invlet)
    assert outcome.command == ReadCommand(book.id), outcome
    # the cast prompt's callback still offers the same book (the 'Z'
    # menu wave reads the memorised list, not the pack)
    assert prompts.cast_ok(book)


def test_the_read_clears_the_just_picked_flag_through_doread():
    """C read.c 363: ``scroll->pickup_prev = 0`` sits right after getobj
    and BEFORE the SPBOOK_CLASS arm (609-611), so a book read through
    doread (the port's read_scroll) is cleared exactly like a scroll --
    reading it is no longer "just picked up"."""
    w = make_world()
    book = _book(w, SpellType.MAGIC_MISSILE)
    assert book.pickup_prev is True  # addinv marks it (invent.c 1142)
    read_scroll(w, "player", book.id, SeqRng(1, 0))
    assert book.pickup_prev is False
