"""The magic marker's write ladder (PLAN-ITEMS phase G; core.write).

Ground truth is src/write.c: `cost` 13-57, `write_ok` 60-70,
`dowrite` 73-385, `new_book_description` 394-418.  C's `dowrite` is
the MAGIC_MARKER apply arm (apply.c 4362-4364), reached by applying a
magic marker; it asks its own getobj("write on", write_ok) and
getlin("What type of %s do you want to write?") -- the port's front-end
hands both answers down (`paper_id`, `text`).

The pins below walk C's arms in C's order.  The draw-free paths are
pinned with an empty `SeqRng` (the house tripwire: an accidental draw
trips); the draw paths preset the C die values, spelled out in each
docstring.  The luck arms (`rnl`) need the seeded `core.rnd.Rng` --
`SeqRng` has no `rnl` -- so those pins use `Rng(b"seed")` and assert
structure, not exact draws.
"""

from conftest import SeqRng, make_hero, make_world
from core.events import MessageEvent
from core.objects import OBJECTS, ObjClass, ObjType
from core.rnd import Rng
from core.types import Item, ObjectType, SpellMem, SpellType, you
from core.write import cost, dowrite, new_book_description, write_ok, write_prompt


def _world(items=(), **kw):
    return make_world(hero=make_hero(), items=list(items), **kw)


def _marker(spe=96, invlet="m"):
    """The hero's magic marker (C: doapply's pen)."""
    return Item(
        id="marker_0",
        otype=ObjectType.TOOL,
        name="magic marker",
        otyp=ObjType.MAGIC_MARKER.value,
        oclass=ObjClass.TOOL.value,
        invlet=invlet,
        carrier="player",
        spe=spe,
    )


def _paper(otyp=ObjType.SCR_BLANK_PAPER, invlet="p", dknown=True):
    """A blank paper in the hero's pack (C's getobj("write on") answer)."""
    return Item(
        id="paper_0",
        otype=ObjectType.SCROLL,
        name="blank paper",
        otyp=otyp.value,
        oclass=ObjClass.SCROLL.value,
        invlet=invlet,
        carrier="player",
        dknown=dknown,
    )


def _messages(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _known(w, *otyps):
    """Pre-discover the target types so the knowledge gate (write.c
    313) passes without a luck draw -- the draw-free pins' setup.
    SCR_BLANK_PAPER is always pre-discovered too, so C's makeknown
    (write.c 123, discover_object's credit_hero exercise at o_init.c
    480-483) never draws in these pins."""
    w.obj_tables.name_known.add(ObjType.SCR_BLANK_PAPER.value)
    for otyp in otyps:
        w.obj_tables.name_known.add(otyp)


# ------------------------------------------------------------
# the cost table (C: cost, write.c 13-57)
# ------------------------------------------------------------


def test_the_cost_table():
    """C's price ladder, row for row: SPBOOK -> 10 * oc_level; the
    SCR_* ladder; BLANK_PAPER / default -> 1000."""
    assert cost(ObjType.SCR_MAIL.value) == 2
    assert cost(ObjType.SCR_LIGHT.value) == 8
    assert cost(ObjType.SCR_GOLD_DETECTION.value) == 8
    assert cost(ObjType.SCR_FOOD_DETECTION.value) == 8
    assert cost(ObjType.SCR_MAGIC_MAPPING.value) == 8
    assert cost(ObjType.SCR_AMNESIA.value) == 8
    assert cost(ObjType.SCR_FIRE.value) == 8
    assert cost(ObjType.SCR_EARTH.value) == 8
    assert cost(ObjType.SCR_DESTROY_ARMOR.value) == 10
    assert cost(ObjType.SCR_CREATE_MONSTER.value) == 10
    assert cost(ObjType.SCR_PUNISHMENT.value) == 10
    assert cost(ObjType.SCR_CONFUSE_MONSTER.value) == 12
    assert cost(ObjType.SCR_IDENTIFY.value) == 14
    assert cost(ObjType.SCR_ENCHANT_ARMOR.value) == 16
    assert cost(ObjType.SCR_REMOVE_CURSE.value) == 16
    assert cost(ObjType.SCR_ENCHANT_WEAPON.value) == 16
    assert cost(ObjType.SCR_CHARGING.value) == 16
    assert cost(ObjType.SCR_SCARE_MONSTER.value) == 20
    assert cost(ObjType.SCR_STINKING_CLOUD.value) == 20
    assert cost(ObjType.SCR_TAMING.value) == 20
    assert cost(ObjType.SCR_TELEPORTATION.value) == 20
    assert cost(ObjType.SCR_GENOCIDE.value) == 30
    # the spellbooks: 10 * oc_level (the SPELL() macro's level slot)
    assert cost(ObjType.SPE_MAGIC_MISSILE.value) == 20  # level 2
    assert cost(ObjType.SPE_FIREBALL.value) == 40  # level 4
    assert cost(ObjType.SPE_FINGER_OF_DEATH.value) == 70  # level 7
    # BLANK_PAPER and the default: C's impossible() + 1000
    assert cost(ObjType.SCR_BLANK_PAPER.value) == 1000
    # SPE_BLANK_PAPER is SPBOOK_CLASS with oc_level 0 -> C's SPBOOK arm returns 0
    assert cost(ObjType.SPE_BLANK_PAPER.value) == 0


def test_write_ok_suggests_only_the_blank_papers():
    """C: write_ok (write.c 60-70) -- the SUGGEST set is the two blank
    papers; the class gate rides the front-end."""
    assert write_ok(_paper(ObjType.SCR_BLANK_PAPER))
    assert write_ok(_paper(ObjType.SPE_BLANK_PAPER))
    assert not write_ok(_paper(ObjType.SCR_FIRE))


def test_new_book_description_prefixes_the_compositions():
    """C: new_book_description (write.c 394-418) -- parchment / vellum
    / cloth take "into ", the cover descriptions do not."""
    assert new_book_description(ObjType.SPE_DIG.value) == "into parchment"
    assert new_book_description(ObjType.SPE_MAGIC_MISSILE.value) == "into vellum"
    assert new_book_description(ObjType.SPE_LIGHT.value) == "into cloth"
    assert new_book_description(ObjType.SPE_FIREBALL.value) == "ragged"
    assert new_book_description(ObjType.SPE_SLEEP.value) == "mottled"


def test_write_prompt_uses_c_typeword():
    """C: write.c 103-105 + 126 -- the novel says "book", a spellbook
    "spellbook", anything else "scroll"."""
    w = _world()
    assert write_prompt(w, None) == "What type of scroll do you want to write?"
    scroll = _paper(ObjType.SCR_BLANK_PAPER)
    w.items[scroll.id] = scroll
    assert write_prompt(w, scroll.id) == "What type of scroll do you want to write?"
    book = _paper(ObjType.SPE_BLANK_PAPER)
    book.oclass = ObjClass.SPBOOK.value
    w.items[book.id] = book
    assert write_prompt(w, book.id) == "What type of spellbook do you want to write?"
    novel = _paper(ObjType.SPE_NOVEL)
    novel.oclass = ObjClass.SPBOOK.value
    w.items[novel.id] = novel
    assert write_prompt(w, novel.id) == "What type of book do you want to write?"


# ------------------------------------------------------------
# the gates (C: dowrite 87-123)
# ------------------------------------------------------------


def test_the_nohands_refusal():
    """C 87-89: You("need hands to be able to write!") -- ECMD_OK, no
    turn.  A blue jelly has no hands (C: M1_NOHANDS)."""
    from core.monst import MONS
    from core.monst_defs import PM_BLUE_JELLY

    w = _world(items=[_marker()])
    w.hero.mdata = MONS[PM_BLUE_JELLY]
    events, spent = dowrite(w, "player", "marker_0", None, None, SeqRng())
    assert _messages(events) == ["You need hands to be able to write!"]
    assert spent is False


def test_the_glib_arm_drops_the_marker():
    """C 90-95: the Glib arm -- "The magic marker slips from your
    fingers." + dropx, ECMD_TIME."""
    w = _world(items=[_marker()])
    w.hero.glib = 5
    events, spent = dowrite(w, "player", "marker_0", None, None, SeqRng())
    assert _messages(events) == ["The magic marker slips from your fingers."]
    assert spent is True
    # the marker left the pack
    assert w.items["marker_0"].carrier != "player"


def test_the_blind_undknown_refusal():
    """C 106-109: a blind hero with an unidentified paper -- "You don't
    know whether that scroll is blank or not." -- ECMD_OK."""
    w = _world(items=[_marker(), _paper(dknown=False)])
    w.hero.blind = 5
    events, spent = dowrite(w, "player", "marker_0", "paper_0", "fire", SeqRng())
    assert _messages(events) == ["You don't know whether that scroll is blank or not."]
    assert spent is False


def test_the_blind_spbook_refusal():
    """C 110-115: a blind hero with a (known) spellbook -- "Your magic
    marker can't create braille text." -- ECMD_OK."""
    w = _world(items=[_marker(), _paper(ObjType.SPE_BLANK_PAPER)])
    w.items["paper_0"].oclass = ObjClass.SPBOOK.value
    w.hero.blind = 5
    events, spent = dowrite(w, "player", "marker_0", "paper_0", "fire", SeqRng())
    assert _messages(events) == ["Your magic marker can't create braille text."]
    assert spent is False


def test_a_non_blank_paper_is_refused():
    """C 118-122: "That scroll is not blank!" + exercise(A_WIS, FALSE)
    -- ECMD_TIME.  The abuse draws one rn2(2)."""
    w = _world(items=[_marker(), _paper(ObjType.SCR_FIRE)])
    events, spent = dowrite(w, "player", "marker_0", "paper_0", "fire", SeqRng(0))
    assert _messages(events) == ["That scroll is not blank!"]
    assert spent is True


def test_the_blank_paper_target_is_obscene():
    """C 211-214: writing "blank paper" onto a blank paper -- "You
    can't write that!" + "It's obscene!" -- ECMD_TIME.  Draw-free: the
    target is pre-discovered so the knowledge gate never draws."""
    w = _world(items=[_marker(), _paper()])
    _known(w, ObjType.SCR_BLANK_PAPER.value)
    events, spent = dowrite(w, "player", "marker_0", "paper_0", "blank paper", SeqRng())
    assert _messages(events) == ["You can't write that!", "It's obscene!"]
    assert spent is True


def test_no_match_is_refused():
    """C 207-208: "There is no such scroll!" -- ECMD_TIME.  Draw-free:
    the match loops draw nothing when no name matches (SCR_BLANK_PAPER
    is pre-discovered so the makeknown exercise never draws)."""
    w = _world(items=[_marker(), _paper()])
    _known(w)
    events, spent = dowrite(w, "player", "marker_0", "paper_0", "xyzzy", SeqRng())
    assert _messages(events) == ["There is no such scroll!"]
    assert spent is True


# ------------------------------------------------------------
# the success path and the marker burn (C: dowrite 249-384)
# ------------------------------------------------------------


def test_writing_a_known_scroll_succeeds():
    """C 249-384: the success tail -- the paper is used up, the new
    scroll joins the pack.  The target is pre-discovered so the
    knowledge gate (313) passes without a luck draw; the exercise draw
    (267) is the one rn2(19)."""
    w = _world(items=[_marker(), _paper()])
    _known(w, ObjType.SCR_FIRE.value)
    events, spent = dowrite(
        w, "player", "marker_0", "paper_0", "scroll of fire", SeqRng(0, 0)
    )
    assert spent is True
    # the paper is gone (useup -> delobj), the new scroll is in the pack
    assert "paper_0" not in w.items
    new = [
        it
        for it in w.hero.inventory
        if it.otyp == ObjType.SCR_FIRE.value and it.id != "paper_0"
    ]
    assert len(new) == 1
    # the marker paid: spe dropped by the actualcost (rn1(4, 4) in
    # [4, 7]; the SeqRng(0) preset makes it 4)
    assert w.items["marker_0"].spe == 96 - 4


def test_the_literate_conduct_logs_an_typeword():
    """C 244-247: the FIRST literate write logs
    "became literate by writing %s" with an(typeword) -- "a scroll"
    for the scroll novel-word, not the bare "scroll".  (The conduct
    counter itself increments on every literate write; this pin is
    the FIRST-write line.)"""
    w = _world(items=[_marker(), _paper()])
    _known(w, ObjType.SCR_FIRE.value)
    assert not you(w.hero).uconduct.literate
    dowrite(w, "player", "marker_0", "paper_0", "scroll of fire", SeqRng(0, 0))
    assert w.conduct_log == ["became literate by writing a scroll"]


def test_the_dry_marker_gate():
    """C 256-261: spe < basecost / 2 -- "Your marker is too dry to
    write that!" -- ECMD_TIME.  SCR_FIRE costs 8, so spe < 4 refuses."""
    w = _world(items=[_marker(spe=3), _paper()])
    _known(w, ObjType.SCR_FIRE.value)
    events, spent = dowrite(
        w, "player", "marker_0", "paper_0", "scroll of fire", SeqRng()
    )
    assert _messages(events) == ["Your marker is too dry to write that!"]
    assert spent is True
    # the paper survives (the write never started)
    assert w.items["paper_0"].carrier == "player"


def test_the_marker_dries_out():
    """C 269-282: spe < actualcost -- "Your marker dries out!" + the
    scroll disappears (a scroll paper is used up; a spellbook is left
    unfinished).  The exercise draw (267) is one rn2(19); the
    actualcost draw (265) is rn1(4, 4)."""
    w = _world(items=[_marker(spe=4), _paper()])
    _known(w, ObjType.SCR_FIRE.value)
    # draw order (C 265 then 267): actualcost = rn1(4, 4) =
    # randint(0, 3) + 4, preset 3 -> 7 > spe 4; then the exercise draw
    events, spent = dowrite(
        w, "player", "marker_0", "paper_0", "scroll of fire", SeqRng(3, 0)
    )
    assert _messages(events) == [
        "Your marker dries out!",
        "The scroll is now useless and disappears!",
    ]
    assert spent is True
    assert w.items["marker_0"].spe == 0
    assert "paper_0" not in w.items


def test_the_book_of_the_dead_is_refused():
    """C 234-236: "No mere dungeon adventurer could write that." --
    ECMD_TIME.  Draw-free.  The match range is the PAPER's class, so
    the Book of the Dead is only reachable from a blank SPELLBOOK."""
    w = _world(items=[_marker(), _paper(ObjType.SPE_BLANK_PAPER)])
    w.items["paper_0"].oclass = ObjClass.SPBOOK.value
    _known(w, ObjType.SPE_BOOK_OF_THE_DEAD.value)
    events, spent = dowrite(
        w, "player", "marker_0", "paper_0", "Book of the Dead", SeqRng()
    )
    assert _messages(events) == ["No mere dungeon adventurer could write that."]
    assert spent is True


def test_an_unknown_spellbook_by_description_is_refused():
    """C 237-242: by_descr + SPBOOK + !name_known -- "Unfortunately you
    don't have enough information to go on." -- ECMD_TIME.  Draw-free:
    the by-descr match found the book, and the refusal is before the
    cost gate.  The paper is a blank SPELLBOOK (the match range is the
    paper's class)."""
    w = _world(items=[_marker(), _paper(ObjType.SPE_BLANK_PAPER)])
    w.items["paper_0"].oclass = ObjClass.SPBOOK.value
    _known(w)
    # the light spellbook's description is "cloth"; not name_known
    events, spent = dowrite(w, "player", "marker_0", "paper_0", "cloth", SeqRng())
    assert _messages(events) == [
        "Unfortunately you don't have enough information to go on."
    ]
    assert spent is True


def test_the_novel_fanfic_lottery():
    """C 215-233: the novel's two rn2(3) draws (fanfic, tearup).  The
    paper is a BLANK paper (C's 118 blank check rejects a novel paper);
    typing "novel" makes the match find SPE_NOVEL.  SeqRng(1, 1) ->
    both draws non-zero -> fanfic=False, tearup=False -> "prepare ...
    lack inspiration" + "give up on the idea."."""
    w = _world(items=[_marker(), _paper(ObjType.SPE_BLANK_PAPER)])
    w.items["paper_0"].oclass = ObjClass.SPBOOK.value
    _known(w, ObjType.SPE_NOVEL.value)
    events, spent = dowrite(w, "player", "marker_0", "paper_0", "novel", SeqRng(1, 1))
    assert _messages(events) == [
        "You prepare to write the Great Yendorian Novel, but lack inspiration.",
        "You give up on the idea.",
    ]
    assert spent is True
    # the paper survives (tearup=0)
    assert w.items["paper_0"].carrier == "player"


def _novel_draws(fanfic: int, tearup: int):
    """One novel-lottery pin: the two rn2(3) draw presets for the
    given (fanfic, tearup) BOOLS -- the port maps fanfic = !rn2(3)
    (C 216), so the preset is the raw die: 0 for a True flag, nonzero
    for False.  Returns the messages + whether the paper survived (a
    useup'd paper leaves world.items AND the pack)."""
    w = _world(items=[_marker(), _paper(ObjType.SPE_BLANK_PAPER)])
    w.items["paper_0"].oclass = ObjClass.SPBOOK.value
    _known(w, ObjType.SPE_NOVEL.value)
    events, spent = dowrite(
        w, "player", "marker_0", "paper_0", "novel", SeqRng(fanfic, tearup)
    )
    survived = "paper_0" in w.items and any(
        it.id == "paper_0" for it in w.hero.inventory
    )
    return _messages(events), spent, survived


def test_the_novel_fanfic_lottery_the_other_three_combinations():
    """C 216-232: the other three (fanfic, tearup) combinations --
    the review's "pin the other three novel-lottery combinations"
    nit.  fanfic=1 -> "start to produce really lame fan-fiction."
    (tearup=0: give up) / "You tear it up." (tearup=1: the paper is
    used up); fanfic=0 + tearup=1 -> "try ... lack inspiration." +
    tear it up."""
    # (fanfic=1, tearup=0): fanfic, give up -- presets (0, nonzero)
    msgs, spent, paper = _novel_draws(0, 1)
    assert msgs == [
        "You start to produce really lame fan-fiction.",
        "You give up on the idea.",
    ]
    assert paper
    # (fanfic=1, tearup=1): fanfic, tear up -- presets (0, 0)
    msgs, spent, paper = _novel_draws(0, 0)
    assert msgs == [
        "You produce really lame fan-fiction.",
        "You tear it up.",
    ]
    assert not paper
    # (fanfic=0, tearup=1): no fanfic, tear up -- presets (nonzero, 0)
    msgs, spent, paper = _novel_draws(1, 0)
    assert msgs == [
        "You try to write the Great Yendorian Novel, but lack inspiration.",
        "You tear it up.",
    ]
    assert not paper


# ------------------------------------------------------------
# the knowledge gate's luck override and the Blind gate
# (C: dowrite 307-352) -- the rnl arms need core.rnd.Rng (SeqRng has
# no rnl), so these pins assert structure, not exact draws.
# ------------------------------------------------------------


def test_the_unknown_scroll_by_name_is_refused():
    """C 313-338: an un-discovered scroll written BY NAME -- the gate
    chain's last disjunct is `&& rnl(15)`, so the refusal fires when
    rnl is TRUTHY (C 318-321: "Luck might override" -- good luck
    biases rnl toward 0 and DEFEATS the refusal; bad luck toward 14
    makes it pass).  uluck = +10 -> adjustment +3 (rnd.c 130-138's
    table: the 8..10 band) pushes rnl(15) toward 0; this seed's
    rnl(15) still lands truthy (the refusal arm), so the pin asserts
    structure, not the exact die -- "You don't know how to write
    that." + "You write \"Hero was here!\" and the scroll
    disappears." (the by-name tail uses svp.plname's stand-in, the
    hero name) -- ECMD_TIME, the paper is used up."""
    w = _world(items=[_marker(), _paper()])
    # good luck (uluck = +10 -> rnl(15) adjustment +3) biases the
    # override draw toward PASSING (toward 0); this seed still lands
    # a truthy rnl(15) (the refusal) -- seeds g0..g23 were swept
    # through dowrite (g2 / g6 / g7 / g18 / g22 refuse; the rest
    # pass); the pin asserts structure, not the exact die
    you(w.hero).uluck = 10
    events, spent = dowrite(
        w, "player", "marker_0", "paper_0", "scroll of fire", Rng(b"g2")
    )
    msgs = _messages(events)
    assert msgs[0] == "You don't know how to write that."
    assert msgs[1].startswith('You write "Hero was here!"')
    assert spent is True
    assert "paper_0" not in w.items
    # the marker still paid (the burn is before the knowledge gate):
    # actualcost = rn1(4, 4) in [4, 7]
    assert 89 <= w.items["marker_0"].spe <= 92


def test_an_encountered_scroll_by_description_passes():
    """C 315: by_descr + oc_encountered passes the knowledge gate --
    "You fail to write that." is the OTHER arm; here the scroll is
    written by its label (the live tables.descr entry), so the match
    loop sets by_descr and the encountered set lets it through.  The success tail's observe_object re-marks the type;
    draw-free because the gate passes without a luck draw."""
    w = _world(items=[_marker(), _paper()])
    _known(w, ObjType.SCR_BLANK_PAPER.value)
    # the paper's own discovery (C 117) only marks the PAPER type; the
    # target's oc_encountered is set explicitly (a previous read /
    # identify would have done it in-game).  The label is read from the
    # LIVE table -- the description shuffle moved SCR_FIRE's from its
    # static "ANDOVA BEGARIN" to "ZLORFIK" in this world
    w.obj_tables.encountered.add(ObjType.SCR_FIRE.value)
    descr = w.obj_tables.descr[ObjType.SCR_FIRE.value]
    events, spent = dowrite(w, "player", "marker_0", "paper_0", descr, SeqRng(0, 0))
    assert spent is True
    assert "paper_0" not in w.items
    new = [
        it
        for it in w.hero.inventory
        if it.otyp == ObjType.SCR_FIRE.value and it.id != "paper_0"
    ]
    assert len(new) == 1


def test_the_luck_override_lets_an_unknown_scroll_through():
    """C 313-321: the knowledge gate's luck override -- the chain
    refuses on a TRUTHY rnl(15), so the override PASSES when rnl is
    FALSY.  Good luck (uluck = +10 -> adjustment +3, rnd.c's 8..10
    band) biases rnl toward 0, i.e. toward the override passing; this
    seed lands rnl(15) = 0 (the pass arm).  The pin asserts structure
    -- the paper is used up, a fire scroll joins the pack -- AND that
    the marker paid the actualcost band (C 265: rn1(4, 4) in [4, 7],
    so spe 96 -> [89, 92])."""
    w = _world(items=[_marker(), _paper()])
    _known(w, ObjType.SCR_BLANK_PAPER.value)
    you(w.hero).uluck = 10
    events, spent = dowrite(
        w, "player", "marker_0", "paper_0", "scroll of fire", Rng(b"luck0")
    )
    assert spent is True
    assert "paper_0" not in w.items
    new = [
        it
        for it in w.hero.inventory
        if it.otyp == ObjType.SCR_FIRE.value and it.id != "paper_0"
    ]
    assert len(new) == 1
    # the marker paid: the same rn1 band the success pin pins exactly
    assert 89 <= w.items["marker_0"].spe <= 92


def test_the_good_luck_override_passes_the_knowledge_gate():
    """C 313-321 (the gate's DIRECTION pin -- the review's Recipe 1,
    step 3): the chain refuses on a TRUTHY rnl(15), so GOOD luck
    (uluck = +10 -> adjustment +3, which biases rnl toward 0) is what
    lets an un-discovered scroll through by name.  This seed lands
    rnl(15) = 0 (the pass arm).  The mutation tripwire: the OLD
    inverted gate (`and not rng.rnl(...)`) makes this seed's falsy
    rnl refuse -- the pin dies on the pre-fix code by construction."""
    w = _world(items=[_marker(), _paper()])
    _known(w, ObjType.SCR_BLANK_PAPER.value)
    you(w.hero).uluck = 10
    events, spent = dowrite(
        w, "player", "marker_0", "paper_0", "scroll of fire", Rng(b"luck0")
    )
    assert _messages(events) == []
    assert spent is True
    assert "paper_0" not in w.items
    new = [
        it
        for it in w.hero.inventory
        if it.otyp == ObjType.SCR_FIRE.value and it.id != "paper_0"
    ]
    assert len(new) == 1


def test_a_fresh_spell_book_can_be_written_unknown():
    """C 316-317: fresh knowledge of the spell passes the gate even
    though the book is un-discovered (the SPE_SLEEP row's known_spell
    is Fresh while its retention is above KEEN / 10)."""
    w = _world(items=[_marker(), _paper(ObjType.SPE_BLANK_PAPER)])
    w.items["paper_0"].oclass = ObjClass.SPBOOK.value
    _known(w, ObjType.SPE_BLANK_PAPER.value)
    you(w.hero).spells = [
        SpellMem(
            sp_id=SpellType.SLEEP,
            sp_lev=3,
            sp_otyp=ObjType.SPE_SLEEP.value,
            known=20000,
        )
    ]
    events, spent = dowrite(w, "player", "marker_0", "paper_0", "sleep", SeqRng(0, 0))
    assert spent is True
    assert "paper_0" not in w.items
    new = [
        it
        for it in w.hero.inventory
        if it.otyp == ObjType.SPE_SLEEP.value and it.id != "paper_0"
    ]
    assert len(new) == 1


def test_a_user_assigned_name_writes_by_the_deferral_lottery():
    """C 175-205: the second match loop's oc_uname ladder -- each
    match increments deferralchance and !rn2(++chance) picks the
    winner (first match always, then 1/2, 1/3, ... replacements).  The
    scripted stand-in (conftest.SeqRng, the variadic house rng: it
    pops the presets verbatim and has no rnl method on purpose)
    answers randint(a, b) verbatim, so the draw script reads: match 1
    (SCR_FIRE) rn2(1) = 0 (take it), match 2 (SCR_EARTH) rn2(2) = 1
    (KEEP match 1 -- the ladder's point), actualcost rn1(4, 4) -- the
    preset IS the rn2(4) value, so 0 -> cost 4, exercise rn2(19) = 18
    (> ACURR(A_WIS) 12, AEXE ticks).  A by-uname write is by_descr
    (C 195-198), so the knowledge gate passes via by_descr +
    oc_encountered (C 315) -- both candidates are
    discovered-encountered, so whichever the ladder picks passes the
    gate's SECOND disjunct and the chain short-circuits before the
    `&& rnl(15)` (no luck draw)."""
    w = _world(items=[_marker(), _paper()])
    # both uname holders are discovered-ENCOUNTERED (not known)
    _known(w, ObjType.SCR_BLANK_PAPER.value)
    fire = ObjType.SCR_FIRE.value
    earth = ObjType.SCR_EARTH.value
    from core.o_init import discover_object

    discover_object(w.obj_tables, fire, False, True)
    discover_object(w.obj_tables, earth, False, True)
    w.obj_tables.uname[fire] = "pyhack special"
    w.obj_tables.uname[earth] = "pyhack special"
    events, spent = dowrite(
        w,
        "player",
        "marker_0",
        "paper_0",
        "pyhack special",
        SeqRng(0, 1, 0, 18),
    )
    assert spent is True
    assert _messages(events) == []  # no refusal line: the match passed
    assert "paper_0" not in w.items
    new = [it for it in w.hero.inventory if it.otyp == fire and it.id != "paper_0"]
    assert len(new) == 1, "the first uname match must survive rn2(2) = 1"
    # the marker paid the actualcost (rn1(4, 4), rn2(4) = 0 -> 4);
    # the exercise draw (rn2(19) = 18 > 12) ticks AEXE, not spe
    assert w.items["marker_0"].spe == 96 - 4


def test_a_known_typename_clobbers_an_encountered_uname():
    """C 131-137 + 154-165 + 175-205: the first loop's save arm
    (C 161-163) fires on a by-NAME match on an un-identified real
    scroll: SCR_FIRE is discovered but NOT known, so the loop saves
    real = deferred = SCR_FIRE and breaks -- `real` alone does NOT
    goto found (C 202 checks `deferred`, which the save set TOGETHER
    with `real`).  The honest route is the REAL name (the old
    doubled-prefix "scrollscroll of fire" never stripped -- [7:] gives
    "croll of fire" -- so it only ever ran the no-match arm): "scroll
    fire" strips its "scroll " prefix (C 132-133) to "fire", SCR_FIRE's
    name.  The second loop's only other candidate is SCR_EARTH's uname
    on the same text -- but SCR_EARTH is name-KNOWN, so `!(real &&
    oc_name_known)` (C 182) SKIPS it: the clobbered uname draws NO
    deferral draw.  deferred = SCR_FIRE (an UNKNOWN scroll), so C 202
    PROCEEDS to found: the by-name write hits the knowledge gate,
    whose `&& rnl(15)` draws -- good luck (uluck = +10 -> adjustment
    +3, biases rnl toward 0) passes it; this seed lands falsy.  The
    write completes: the paper is used up and a fire scroll joins the
    pack.  The marker paid actualcost rn1(4, 4) -> spe in [89, 92]
    (C 265).  The clobber guard's tripwire is the draw SCRIPT, not an
    empty rng: the ladder would draw rn2(1) for earth's match if the
    guard failed to skip it -- the seeded Rng's draw order here is
    actualcost(4, 4) -> rnl(15) -> exercise(19) -> AEXE, and the
    pin's assertions (the fire scroll written, the spe band) all
    break if an extra deferral draw shifts the stream."""
    w = _world(items=[_marker(), _paper()])
    assert not OBJECTS[ObjType.SCR_FIRE.value].name_known
    assert not OBJECTS[ObjType.SCR_FIRE.value].uses_known
    from core.o_init import discover_object

    fire = ObjType.SCR_FIRE.value
    discover_object(w.obj_tables, fire, False, True)  # encountered, unknown
    _known(w, ObjType.SCR_BLANK_PAPER.value)
    earth = ObjType.SCR_EARTH.value
    discover_object(w.obj_tables, earth, True, True)  # KNOWN + encountered
    # both unames answer to SCR_FIRE's (post-strip) name
    w.obj_tables.uname[fire] = "fire"
    w.obj_tables.uname[earth] = "fire"
    you(w.hero).uluck = 10
    events, spent = dowrite(
        w,
        "player",
        "marker_0",
        "paper_0",
        "scroll fire",
        Rng(b"clob0"),
    )
    assert spent is True
    # no refusal line: the clobber guard skipped SCR_EARTH, the save
    # arm's deferred = SCR_FIRE carried the write through found
    assert _messages(events) == []
    assert "paper_0" not in w.items
    new = [it for it in w.hero.inventory if it.otyp == fire and it.id != "paper_0"]
    assert len(new) == 1, "the saved SCR_FIRE must be what gets written"
    # the marker paid: actualcost rn1(4, 4) in [4, 7] -> spe 96 -> [89, 92]
    assert 89 <= w.items["marker_0"].spe <= 92


def test_the_blind_scroll_gate_can_fail():
    """C 340-352: a blind hero writing a KNOWN scroll still rolls
    rnl(3) -- C refuses INSIDE `if (Blind && rnl(3))`, so the failure
    arm fires when rnl is TRUTHY.  uluck = -5 biases rnl(3) toward 2;
    this seed's rnl(3) lands 2 (the fail arm) -- "You fail to write
    the scroll correctly and it disappears." + useup(paper) --
    ECMD_TIME."""
    w = _world(items=[_marker(), _paper()])
    _known(w, ObjType.SCR_BLANK_PAPER.value, ObjType.SCR_FIRE.value)
    w.hero.blind = 5
    # bad luck (uluck = -5 -> adjustment -2) biases rnl(3) toward 2;
    # this seed's rnl(3) lands 2 (the fail arm)
    events, spent = dowrite(
        w, "player", "marker_0", "paper_0", "scroll of fire", Rng(b"blind3_0")
    )
    assert spent is True
    msgs = _messages(events)
    assert "You fail to write the scroll correctly and it disappears." in msgs
    assert "paper_0" not in w.items
