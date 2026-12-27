"""Tests for the spellbook STUDY half of core.scrolls (PLAN-ITEMS phase C).

C ground truth: src/spell.c's book side -- ``study_book`` (467-641, the
setup: the too-hard lottery, the crumble lottery, the confused arm),
``learn`` (355-463, the work half: the memory scan, the refresh /
new-spell arms, the makeknown discovery, the cursed tail),
``cursed_book`` (129-185, the 7-way hazard ladder), ``confused_book``
(188-207), ``deadbook`` (230-339) and ``take_gold`` (sit.c 14-33).

The MEMORY state half (SpeKnow / spell_idx / losespells / the menu
formatters) is pinned in tests/test_spells_memory.py; the cast half in
tests/test_spells.py; the read_book routing in tests/test_read_book.py.

Draw budgets (the C order, kept):

- ``study_book``'s too-hard gate draws ``rnd(20)`` for an UNCursed,
  non-Book-of-the-Dead book (a cursed book is too-hard with NO roll);
  the too-hard arm then runs ``cursed_book`` and a ``!rn2(3)`` crumble;
- ``learn`` draws the unconditional C-383 ``exercise(A_WIS, TRUE)`` on
  EVERY study, and the refresh arm adds C 412's second one;
- ``cursed_book`` draws ``rn2(lev)`` for the arm, then the arm's own
  draws (teleport rn2(11)+rn2(8), blind rn2(100), confusion rn2(7),
  poison rn2(4)+rnd(10), explosion rnd(10));
- ``deadbook``'s normal ladder draws ``rn2(3)``; its cursed arm is
  draw-heavy (makemon + mkundead), so those pins use a seeded ``Rng``
  and assert structure, not an exact event list.
"""

from core.events import MessageEvent
from core.invent import addinv
from core.objects import ObjClass, ObjType
from core.rnd import Rng
from core.scrolls import (
    cursed_book,
    deadbook,
    study_book,
    take_gold,
)
from core.types import (
    Item,
    ObjectType,
    SpellType,
    you,
)
from core.vision import vision_recalc
from conftest import SeqRng, make_monster, make_world

MM_OTYP = int(ObjType.SPE_MAGIC_MISSILE)
FOOD_OTYP = int(ObjType.SPE_FINGER_OF_DEATH)
BOD_OTYP = int(ObjType.SPE_BOOK_OF_THE_DEAD)


def _book(
    w,
    spell=SpellType.MAGIC_MISSILE,
    otyp=MM_OTYP,
    name="book of magic missile",
    blessed=False,
    cursed=False,
):
    """A real-otyp spellbook in the hero's pack (the demo kit's shape)."""
    book = Item(
        id="book_0",
        otype=ObjectType.BOOK,
        name=name,
        otyp=otyp,
        oclass=ObjClass.SPBOOK.value,
        spell_type=spell,
        blessed=blessed,
        cursed=cursed,
        spe=5,
    )
    addinv(w, "player", book)
    return book


def _bare_book(otyp=FOOD_OTYP, name="book of the dead", cursed=False, blessed=False):
    """A spellbook NOT in any pack (the cursed_book ladder's subject:
    cursed_book never uses the book up, so it needs no carrier)."""
    return Item(
        id="bare_0",
        otype=ObjectType.BOOK,
        name=name,
        otyp=otyp,
        oclass=ObjClass.SPBOOK.value,
        blessed=blessed,
        cursed=cursed,
        spe=5,
    )


# ------------------------------------------------------------
# study_book: the too-hard gate + the crumble lottery
# ------------------------------------------------------------


def test_a_cursed_book_is_too_hard_without_a_roll():
    """C 577-603: a cursed, non-Book-of-the-Dead book is always too
    hard -- NO rnd(20) roll.  The too-hard arm runs cursed_book (arm 1,
    the threatened aggravate, draw-free) and the !rn2(3) crumble
    lottery (rn2(3) -> 0 -> the book crumbles and is used up)."""
    w = make_world()
    book = _book(w, cursed=True)
    # rn2(2) -> 1 (cursed_book arm 1, aggravate, no draw); rn2(3) -> 0 (crumble)
    ev = study_book(w, w.hero, book, SeqRng(1, 0))
    assert ev == [
        MessageEvent("You feel threatened."),
        MessageEvent("The spellbook crumbles to dust!"),
    ], [str(e) for e in ev]
    # the book is used up (useup -> delobj)
    assert "book_0" not in w.items


def test_an_uncursed_book_rolls_the_too_hard_lottery():
    """C 598-601: an uncursed book rolls rnd(20) > read_ability.  The
    demo hero (INT 15, level 1) reads a level-2 book at 15, so a roll of
    20 is too hard: cursed_book (arm 1) + the crumble (rn2(3) -> 0)."""
    w = make_world()
    book = _book(w)
    # rnd(20) -> 20 (> 15, too hard); rn2(2) -> 1 (arm 1); rn2(3) -> 0 (crumble)
    ev = study_book(w, w.hero, book, SeqRng(20, 1, 0))
    assert ev == [
        MessageEvent("You feel threatened."),
        MessageEvent("The spellbook crumbles to dust!"),
    ], [str(e) for e in ev]
    assert "book_0" not in w.items


def test_the_too_hard_crumble_lottery_can_spare_the_book():
    """C 612-618: the too-hard arm's crumble is a !rn2(3) lottery -- a
    non-zero roll spares the book (no crumble line, no useup)."""
    w = make_world()
    book = _book(w, cursed=True)
    # rn2(2) -> 1 (arm 1); rn2(3) -> 1 (no crumble)
    ev = study_book(w, w.hero, book, SeqRng(1, 1))
    assert ev == [MessageEvent("You feel threatened.")], [str(e) for e in ev]
    assert book.carrier == "player"  # the book survives


# ------------------------------------------------------------
# study_book: the confused arm
# ------------------------------------------------------------


def test_a_confused_hero_reads_the_first_line_over_and_over():
    """C 620-628 + 188-207: a confused hero (and a blessed book skips
    the too-hard gate) runs confused_book(studying=False); a non-zero
    rn2(3) reads the "first" line over and over (the book survives)."""
    w = make_world()
    w.hero.confused = 5
    book = _book(w, blessed=True)
    # rn2(3) -> 1 (no tear): the "first line" arm
    ev = study_book(w, w.hero, book, SeqRng(1))
    assert ev == [
        MessageEvent(
            "You find yourself reading the first line over and over again."
        )
    ], [str(e) for e in ev]
    assert book.carrier == "player"


def test_a_confused_hero_can_tear_the_book_to_pieces():
    """C 193-201: the !rn2(3) tear arm -- two lines and the book is
    used up (gone = TRUE)."""
    w = make_world()
    w.hero.confused = 5
    book = _book(w, blessed=True)
    # rn2(3) -> 0: the tear
    ev = study_book(w, w.hero, book, SeqRng(0))
    assert ev == [
        MessageEvent(
            "Being confused you have difficulties in controlling your actions."
        ),
        MessageEvent("You accidentally tear the spellbook to pieces."),
    ], [str(e) for e in ev]
    assert "book_0" not in w.items


# ------------------------------------------------------------
# learn: the exercise draw budget (C 383 unconditional + C 412 refresh)
# ------------------------------------------------------------


def test_learn_a_new_spell_exercises_wisdom_once():
    """C 383: the "you're studying" exercise is UNCONDITIONAL -- a new
    spell draws it exactly once (the new-spell arm has no second one).
    rn2(19) -> 18 > ACURR(A_WIS) 12, so AEXE(WIS) ticks 0 -> 1."""
    w = make_world()
    book = _book(w)
    from core.attrib import A_WIS

    # study_book's rnd(20) -> 1 (not too hard); learn's C-383 exercise
    # rn2(19) -> 18 (> 12, AEXE +1)
    ev = study_book(w, w.hero, book, SeqRng(1, 18))
    assert MessageEvent('You learn "magic missile".') in ev, [str(e) for e in ev]
    assert you(w.hero).aexe[A_WIS] == 1  # ONE exercise draw


def test_learn_a_refresh_exercises_wisdom_twice():
    """C 383 + C 412: the refresh arm draws the unconditional exercise
    AND the "extra study" one -- TWO exercise draws (AEXE 0 -> 2)."""
    w = make_world()
    book = _book(w)
    from core.attrib import A_WIS

    # first read: learn the spell (rnd(20) -> 1, C-383 exercise rn2(19) -> 0)
    study_book(w, w.hero, book, SeqRng(1, 0))
    assert you(w.hero).aexe[A_WIS] == 0
    # second read: the refresh -- rnd(20) -> 1, C-383 rn2(19) -> 18 (+1),
    # C-412 rn2(19) -> 18 (+1)
    ev = study_book(w, w.hero, book, SeqRng(1, 18, 18))
    assert MessageEvent('Your knowledge of "magic missile" is keener.') in ev, [
        str(e) for e in ev
    ]
    assert you(w.hero).aexe[A_WIS] == 2  # TWO exercise draws


# ------------------------------------------------------------
# cursed_book: the 7-way hazard ladder (a lev-7 book, not in a pack)
# ------------------------------------------------------------


def test_cursed_book_arm0_the_wrenching_teleport():
    """C 137-140: arm 0 -- the wrenching sensation + the random hero
    teleport.  On the all-ROOM map the first safe_teleds try (rn2(11)
    -> x=1, rn2(8) -> y=0) is accepted: "a different location!"."""
    w = make_world()
    book = _bare_book()
    # rn2(7) -> 0 (arm 0); rn2(11) -> 0 (x=1); rn2(8) -> 0 (y=0)
    ev, destroyed = cursed_book(w, book, SeqRng(0, 0, 0))
    assert not destroyed
    # the teleport rides teleds: the nomul(0) wake StatusEvent sits between
    # the two lines (the "wake" intent is draw-free)
    assert ev[0] == MessageEvent("You feel a wrenching sensation.")
    assert any(
        getattr(e, "effect", None) == "wake" for e in ev
    ), [str(e) for e in ev]
    assert ev[-1] == MessageEvent("You materialize in a different location!")
    assert w.hero.pos == (1, 0)


def test_cursed_book_arm1_the_threatened_aggravate():
    """C 141-144: arm 1 -- the threatened aggravate (draw-free with no
    monsters on the level)."""
    w = make_world()
    book = _bare_book()
    ev, destroyed = cursed_book(w, book, SeqRng(1))
    assert not destroyed
    assert ev == [MessageEvent("You feel threatened.")], [str(e) for e in ev]


def test_cursed_book_arm2_the_blinding_darkness():
    """C 145-147: arm 2 -- make_blinded(BlindedTimeout + rn1(100, 250),
    TRUE).  rn2(100) -> 50 gives a 300-turn blindness and the
    losing-sight line."""
    w = make_world()
    book = _bare_book()
    # rn2(7) -> 2 (arm 2); rn2(100) -> 50 (250 + 50 = 300)
    ev, destroyed = cursed_book(w, book, SeqRng(2, 50))
    assert not destroyed
    assert w.hero.blind == 300
    assert MessageEvent("A cloud of darkness falls upon you.") in ev, [
        str(e) for e in ev
    ]


def test_cursed_book_arm3_take_gold_with_no_gold():
    """C 148-150: arm 3 -- take_gold; no gold in the pack -> "You feel a
    strange sensation."."""
    w = make_world()
    book = _bare_book()
    ev, destroyed = cursed_book(w, book, SeqRng(3))
    assert not destroyed
    assert ev == [MessageEvent("You feel a strange sensation.")], [
        str(e) for e in ev
    ]


def test_cursed_book_arm4_the_comprehension_confusion():
    """C 151-154: arm 4 -- the comprehension-failure confusion.  The
    talk guard is FALSE, so only the pline + the StatusEvent ride (no
    "you feel less confused" line)."""
    w = make_world()
    book = _bare_book()
    # rn2(7) -> 4 (arm 4); rn2(7) -> 0 (16 + 0 = 16 turns)
    ev, destroyed = cursed_book(w, book, SeqRng(4, 0))
    assert not destroyed
    assert w.hero.confused == 16
    assert ev[0] == MessageEvent("These runes were just too much to comprehend.")
    assert any(
        getattr(e, "effect", None) == "confusion" for e in ev
    ), [str(e) for e in ev]


def test_cursed_book_arm5_the_contact_poison_ungloved():
    """C 155-168: arm 5, bare-handed -- the contact poison's strength
    loss (rn1(4, 3)) + poison damage (rnd(10)); the book's in_use flip
    is a named skip (no Item.in_use field)."""
    w = make_world()
    book = _bare_book()
    # rn2(7) -> 5 (arm 5); rn2(4) -> 0 (strloss 3); randint(1,10) -> 5 (dmg 5)
    ev, destroyed = cursed_book(w, book, SeqRng(5, 0, 5))
    assert not destroyed
    assert ev[0] == MessageEvent("The book was coated with contact poison!")
    assert w.hero.hp == 20  # 25 - 5
    assert you(w.hero).ustr == 9  # 12 - 3


def test_cursed_book_arm5_the_contact_poison_gloved():
    """C 157-159: arm 5, gloved -- the poison corrodes the gloves.
    Leather gloves are not corrodeable, so erode_obj answers "not
    affected by corrosion" (draw-free)."""
    from core.objects import ObjType as OT

    w = make_world()
    gloves = Item(
        id="gloves_0",
        otype=ObjectType.ARMOR,
        name="leather gloves",
        otyp=OT.LEATHER_GLOVES.value,
        oclass=ObjClass.ARMOR.value,
    )
    addinv(w, "player", gloves)
    from core.objects_defs import W_ARMG

    gloves.owornmask |= W_ARMG
    book = _bare_book()
    # rn2(7) -> 5 (arm 5); erode_obj is draw-free for non-corrodeable gear
    ev, destroyed = cursed_book(w, book, SeqRng(5))
    assert not destroyed
    assert ev == [
        MessageEvent("The book was coated with contact poison!"),
        MessageEvent("Your gloves is not affected by corrosion."),
    ], [str(e) for e in ev]
    assert w.hero.hp == 25  # no damage through the gloves


def test_cursed_book_arm6_the_exploding_rune():
    """C 169-179: arm 6 -- the exploding rune.  2 * rnd(10) + 5 magic
    damage; rnd(10) -> 1 gives 7.  The ONLY destroying arm."""
    from core.types import DamageType

    w = make_world()
    book = _bare_book()
    # rn2(7) -> 6 (arm 6); randint(1,10) -> 1 (dmg = 2*1 + 5 = 7)
    ev, destroyed = cursed_book(w, book, SeqRng(6, 1))
    assert destroyed  # C returns TRUE -- the caller useups the book
    assert ev[0] == MessageEvent("As you read the book, it explodes in your face!")
    assert w.hero.hp == 18  # 25 - 7
    dmg_events = [e for e in ev if getattr(e, "damage_type", None) == DamageType.MAGIC_MISSILE]
    assert len(dmg_events) == 1 and dmg_events[0].amount == 7


def test_cursed_book_arm6_antimagic_shields_the_explosion():
    """C 170-173: the Antimagic gate -- an antimagic hero is unharmed
    (the shieldeff flash is a named skip), and the book STILL explodes
    (destroyed = TRUE)."""
    from core.objects_defs import Prop

    w = make_world()
    you(w.hero).intrinsics.add(Prop.ANTIMAGIC)
    book = _bare_book()
    # rn2(7) -> 6 (arm 6); the Antimagic gate needs no damage roll
    ev, destroyed = cursed_book(w, book, SeqRng(6))
    assert destroyed
    assert ev == [MessageEvent("The book explodes, but you are unharmed!")], [
        str(e) for e in ev
    ]
    assert w.hero.hp == 25  # unharmed


# ------------------------------------------------------------
# deadbook: the normal ladder, the blessed pacify, the cursed raise-dead
# ------------------------------------------------------------


def _bod_book(blessed=False, cursed=False):
    return Item(
        id="bod_0",
        otype=ObjectType.BOOK,
        name="Book of the Dead",
        otyp=BOD_OTYP,
        oclass=ObjClass.SPBOOK.value,
        blessed=blessed,
        cursed=cursed,
        spe=5,
    )


def test_deadbook_normal_ladder_the_ancestors():
    """C 327-336: the normal 3-way message ladder; rn2(3) -> 0 -> "Your
    ancestors are annoyed with you!" (plus the opening line)."""
    w = make_world()
    book = _bod_book()
    ev = deadbook(w, book, SeqRng(0))
    assert ev == [
        MessageEvent("You turn the pages of the Book of the Dead..."),
        MessageEvent("Your ancestors are annoyed with you!"),
    ], [str(e) for e in ev]


def test_deadbook_normal_ladder_the_headstones():
    """rn2(3) -> 1 -> the headstones line."""
    w = make_world()
    book = _bod_book()
    ev = deadbook(w, book, SeqRng(1))
    assert ev[1] == MessageEvent("The headstones in the cemetery begin to move!")


def test_deadbook_normal_ladder_your_name():
    """rn2(3) -> 2 -> the "Oh my!  Your name appears in the book!" line."""
    w = make_world()
    book = _bod_book()
    ev = deadbook(w, book, SeqRng(2))
    assert ev[1] == MessageEvent("Oh my!  Your name appears in the book!")


def test_deadbook_blessed_pacifies_a_visible_ghost():
    """C 324-325 + 210-226: the blessed pacify walk.  A ghost (undead,
    maligntyp -5 -- NOT co-aligned with the neutral hero) is pacified
    and made to flee (monflee(mon, 0, FALSE, TRUE): mflee 1, mfleetim 0,
    draw-free)."""
    from core.monst import MONS, PM_GHOST

    w = make_world(
        monsters=[
            make_monster(
                "ghost", pos=(8, 4), hp=10, max_hp=10, ac=10, mdata=MONS[PM_GHOST]
            )
        ]
    )
    vision_recalc(w)
    book = _bod_book(blessed=True)
    ev = deadbook(w, book, SeqRng())
    assert ev == [MessageEvent("You turn the pages of the Book of the Dead...")], [
        str(e) for e in ev
    ]
    ghost = w.actors["ghost_0"]
    assert ghost.mpeaceful is True
    assert ghost.mflee == 1
    assert ghost.mfleetim == 0


def test_deadbook_cursed_raises_the_dead():
    """C 306-323: the cursed raise-dead arm -- "You raised the dead!" +
    mkundead (a swarm of morgue undead + the level's graveyard flag).
    The arm is draw-heavy (makemon + mkundead), so this pin uses a
    seeded Rng and asserts structure, not an exact event list."""
    from core.mondata import is_undead

    w = make_world()
    book = _bod_book(cursed=True)
    ev = deadbook(w, book, Rng(b"deadbook-cursed"))
    assert ev[0] == MessageEvent("You turn the pages of the Book of the Dead...")
    assert MessageEvent("You raised the dead!") in ev, [str(e) for e in ev]
    assert w.map.flags.graveyard is True
    undead = [
        a
        for a in w.actors.values()
        if not a.is_hero and a.mdata is not None and is_undead(a.mdata)
    ]
    assert len(undead) >= 1


# ------------------------------------------------------------
# take_gold (sit.c 14-33)
# ------------------------------------------------------------


def test_take_gold_with_no_gold():
    """C: no gold in the pack -> "You feel a strange sensation."."""
    w = make_world()
    ev = take_gold(w)
    assert ev == [MessageEvent("You feel a strange sensation.")], [str(e) for e in ev]


def test_take_gold_takes_the_heros_money():
    """C: gold in the pack -> "You notice you have no gold!" and every
    COIN_CLASS item leaves the pack."""
    from core.objects import ObjType as OT

    w = make_world()
    gold = Item(
        id="gold_0",
        otype=ObjectType.COIN,
        name="gold piece",
        otyp=OT.GOLD_PIECE.value,
        oclass=ObjClass.COIN.value,
        quan=100,
    )
    addinv(w, "player", gold)
    ev = take_gold(w)
    assert ev == [MessageEvent("You notice you have no gold!")], [str(e) for e in ev]
    # delobj takes the coin out of the pack and the registry (the carrier
    # field is left as C's obfree does -- the item is simply gone)
    assert "gold_0" not in w.items
    assert gold not in w.hero.inventory
