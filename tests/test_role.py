"""Pins for core.role (the src/role.c port, Wave 208).

C ground truth: src/role.c (48 indexed functions).  This suite pins the
ported half -- the four tables (roles / races / genders / aligns), the
validators and the name parsers, the feasibility tests (ok_role /
ok_race / ok_gend / ok_align) and the pick_* choosers, the role-filter
bookkeeping, the selection-prompt text, plnamesuffix / role_init /
hero_gods, the greetings (Hello / Goodbye), character_race and the
Role_if / Race_if macros -- plus the wiring: core.worldgen's role_init
call (the demo hero's fixed Wizard selection) and core.steed's Knight
check.
"""

from __future__ import annotations

import random

from conftest import SeqRng, make_monster, make_world
from core.monst import PM_GOBLIN
from core.monst_defs import A_CHAOTIC, A_LAWFUL, A_NEUTRAL, A_NONE, PM_HUMAN
from core.role import (
    ALIGN_CHAOTIC,
    ALIGN_LAWFUL,
    ALIGN_NEUTRAL,
    ALIGNS,
    GENDERS,
    NUM_RACES,
    NUM_ROLES,
    PICK_RANDOM,
    PICK_RIGID,
    PM_KNIGHT,
    PM_MAIL_DAEMON,
    PM_SHOPKEEPER,
    PM_WIZARD,
    RACES,
    RACE_HUMAN,
    ROLE_ALIGNS,
    ROLE_ALIGNMASK,
    ROLE_FEMALE,
    ROLE_GENDERS,
    ROLE_GENDMASK,
    ROLE_MALE,
    ROLE_NONE,
    ROLE_RACEMASK,
    ROLE_RANDOM,
    ROLE_WIZARD,
    ROLES,
    RS_ALGNMNT,
    RS_GENDER,
    RS_RACE,
    RS_ROLE,
    RS_filter,
    Goodbye,
    Hello,
    build_plselection_prompt,
    character_race,
    clearrolefilter,
    gotrolefilter,
    hero_gods,
    ok_align,
    ok_gend,
    ok_race,
    ok_role,
    pick_align,
    pick_gend,
    pick_race,
    pick_role,
    plnamesuffix,
    promptsep,
    race_alignmentcount,
    race_if,
    randalign,
    randgend,
    randrace,
    randrole,
    randrole_filtered,
    rigid_role_checks,
    role_gendercount,
    role_if,
    role_init,
    rolefilterstring,
    root_plselection_prompt,
    rs_menu_arg,
    setrolefilter,
    str2align,
    str2gend,
    str2race,
    str2role,
    validalign,
    validgend,
    validrace,
    validrole,
)
from core.worldgen import new_world

# the roles[] indices (C's roles[] order, role.c 30-576)
ARCH = 0
BARB = 1
CAVE = 2
HEAL = 3
KNIGHT = 4
MONK = 5
PRIEST = 6
ROGUE = 7
RANGER = 8
SAMURAI = 9
TOURIST = 10
VALKYRIE = 11


# A selection that a fresh RoleState leaves unspecified (C: flags.init*
# default to ROLE_NONE, the "ask me later" sentinel).
UNSET = (ROLE_NONE, ROLE_NONE, ROLE_NONE, ROLE_NONE)


def _select(world, role, race, gend, align):
    """Write the four selection fields into the world's RoleState."""
    st = world.role_state
    st.initrole = role
    st.initrace = race
    st.initgend = gend
    st.initalign = align


# ------------------------------------------------------------
# The tables (role.c 30-702)
# ------------------------------------------------------------


def test_table_sizes_match_c():
    """C: roles[] / races[] carry NUM_* + 1 rows (the UNDEFINED
    terminator); the port's tuples drop the terminator.  genders[] has
    ROLE_GENDERS permitted rows plus the hallucination "group" row;
    aligns[] ROLE_ALIGNS plus the A_NONE "unaligned" row."""
    assert NUM_ROLES == 13 and len(ROLES) == 13
    assert NUM_RACES == 5 and len(RACES) == 5
    assert ROLE_GENDERS == 2 and len(GENDERS) == 4
    assert ROLE_ALIGNS == 3 and len(ALIGNS) == 4


def test_the_role_rows_are_c_order():
    assert [r.name.m for r in ROLES] == [
        "Archeologist",
        "Barbarian",
        "Caveman",
        "Healer",
        "Knight",
        "Monk",
        "Priest",
        "Rogue",
        "Ranger",
        "Samurai",
        "Tourist",
        "Valkyrie",
        "Wizard",
    ]
    # the filecode is the male name's first three letters (C's %.3s in
    # rolefilterstring, role.c 1327)
    for r in ROLES:
        assert r.filecode == r.name.m[:3]
    assert ROLES[ROLE_WIZARD].mnum == PM_WIZARD
    assert ROLES[ROLE_WIZARD].filecode == "Wiz"
    # the rank table has the nine experience-level titles
    assert len(ROLES[KNIGHT].rank) == 9


def test_the_race_gender_and_align_rows():
    assert [r.noun for r in RACES] == ["human", "elf", "dwarf", "gnome", "orc"]
    human = RACES[RACE_HUMAN]
    assert human.mnum == PM_HUMAN
    assert human.individual is not None
    assert (human.individual.m, human.individual.f) == ("man", "woman")
    assert [g.adj for g in GENDERS] == ["male", "female", "neuter", "group"]
    assert GENDERS[3].allow == 0
    assert [a.adj for a in ALIGNS] == ["lawful", "neutral", "chaotic", "unaligned"]
    assert [a.value for a in ALIGNS] == [A_LAWFUL, A_NEUTRAL, A_CHAOTIC, A_NONE]
    assert ALIGNS[3].allow == 0


def test_the_masks_are_disjoint():
    """C's ROLE_RACEMASK / ROLE_GENDMASK / ROLE_ALIGNMASK split the
    allow word by bit position (role.c's ROLE_RACE / ROLE_GEND /
    ROLE_ALIGN constants, you.h 183-244)."""
    assert ROLE_RACEMASK & ROLE_GENDMASK == 0
    assert ROLE_RACEMASK & ROLE_ALIGNMASK == 0
    assert ROLE_GENDMASK & ROLE_ALIGNMASK == 0
    assert ROLE_GENDMASK == 0xF000
    assert ROLE_MALE | ROLE_FEMALE == 0x3000


# ------------------------------------------------------------
# The validators (role.c 712-913)
# ------------------------------------------------------------


def test_validrole():
    assert validrole(0) and validrole(NUM_ROLES - 1)
    assert not validrole(ROLE_NONE)
    assert not validrole(ROLE_RANDOM)
    assert not validrole(NUM_ROLES)


def test_validrace():
    assert validrace(ROLE_WIZARD, RACE_HUMAN)
    # the Knight allows humans only
    assert validrace(KNIGHT, RACE_HUMAN)
    assert not validrace(KNIGHT, 1)  # elf
    assert not validrace(ROLE_WIZARD, NUM_RACES)
    assert not validrace(ROLE_WIZARD, ROLE_NONE)


def test_validgend():
    # the Knight allows both genders
    assert validgend(KNIGHT, RACE_HUMAN, 0)
    assert validgend(KNIGHT, RACE_HUMAN, 1)
    # the Valkyrie is female-only (C's ROLE_FEMALE bit)
    assert not validgend(VALKYRIE, RACE_HUMAN, 0)
    assert validgend(VALKYRIE, RACE_HUMAN, 1)
    assert not validgend(KNIGHT, RACE_HUMAN, ROLE_GENDERS)


def test_validalign():
    assert validalign(KNIGHT, RACE_HUMAN, ALIGN_LAWFUL)
    assert not validalign(KNIGHT, RACE_HUMAN, ALIGN_NEUTRAL)
    assert not validalign(KNIGHT, RACE_HUMAN, ALIGN_CHAOTIC)
    assert validalign(ROLE_WIZARD, RACE_HUMAN, ALIGN_NEUTRAL)
    assert validalign(ROLE_WIZARD, RACE_HUMAN, ALIGN_CHAOTIC)
    assert not validalign(ROLE_WIZARD, RACE_HUMAN, ALIGN_LAWFUL)


# ------------------------------------------------------------
# The name parsers (role.c 746-967)
# ------------------------------------------------------------


def test_str2role_prefix_filecode_and_random():
    assert str2role("arch") == ARCH
    assert str2role("ARCH") == ARCH  # case-blind
    assert str2role("cavew") == CAVE  # the female name (Cavewoman)
    assert str2role("Wiz") == ROLE_WIZARD
    assert str2role("random") == ROLE_RANDOM
    assert str2role("rand") == ROLE_RANDOM
    assert str2role("*") == ROLE_RANDOM
    assert str2role("@") == ROLE_RANDOM
    assert str2role("zzz") == ROLE_NONE
    assert str2role("") == ROLE_NONE
    assert str2role("archeologists") == ROLE_NONE  # over-long: no prefix match


def test_str2race():
    assert str2race("hum") == RACE_HUMAN
    assert str2race("elf") == 1
    assert str2race("elv") == 1  # the adjective (elven)
    assert str2race("dwa") == 2
    assert str2race("gno") == 3
    assert str2race("orc") == 4
    assert str2race("random") == ROLE_RANDOM
    assert str2race("zzz") == ROLE_NONE
    assert str2race("") == ROLE_NONE


def test_str2gend():
    assert str2gend("mal") == 0
    assert str2gend("fem") == 1
    assert str2gend("random") == ROLE_RANDOM
    assert str2gend("zzz") == ROLE_NONE
    assert str2gend("") == ROLE_NONE


def test_str2align():
    assert str2align("law") == ALIGN_LAWFUL
    assert str2align("neu") == ALIGN_NEUTRAL
    assert str2align("cha") == ALIGN_CHAOTIC
    assert str2align("random") == ROLE_RANDOM
    assert str2align("zzz") == ROLE_NONE
    assert str2align("") == ROLE_NONE


# ------------------------------------------------------------
# The random choosers (role.c 718-940)
# ------------------------------------------------------------


def test_randrole():
    assert randrole(SeqRng(5)) == 5
    assert randrole(SeqRng(12)) == 12


def test_randrole_filtered_honors_the_role_filter():
    w = make_world()
    assert randrole_filtered(w, SeqRng(3)) == 3
    setrolefilter(w, "Kni")  # filter_roles[4] = True
    # the choices are the other twelve, in roles[] order: index 4 is Monk
    assert randrole_filtered(w, SeqRng(4)) == MONK


def test_randrace():
    # the Wizard allows human / elf / gnome / orc (4): C's
    # rn2(n * 100) / 100 pick divides the preset by 100
    assert randrace(ROLE_WIZARD, SeqRng(0)) == RACE_HUMAN
    assert randrace(ROLE_WIZARD, SeqRng(250)) == 3  # gnome
    assert randrace(ROLE_WIZARD, SeqRng(399)) == 4  # orc


def test_randgend():
    assert randgend(ROLE_WIZARD, RACE_HUMAN, SeqRng(0)) == 0
    assert randgend(ROLE_WIZARD, RACE_HUMAN, SeqRng(1)) == 1
    # the Valkyrie is female-only: the male row is not a candidate
    assert randgend(VALKYRIE, RACE_HUMAN, SeqRng(0)) == 1


def test_randalign():
    # the Wizard allows neutral / chaotic
    assert randalign(ROLE_WIZARD, RACE_HUMAN, SeqRng(0)) == ALIGN_NEUTRAL
    assert randalign(ROLE_WIZARD, RACE_HUMAN, SeqRng(1)) == ALIGN_CHAOTIC
    # the Knight is lawful-only
    assert randalign(KNIGHT, RACE_HUMAN, SeqRng(0)) == ALIGN_LAWFUL


# ------------------------------------------------------------
# The feasibility tests and the pickers (role.c 970-1232)
# ------------------------------------------------------------


def test_ok_role():
    w = make_world()
    assert ok_role(w, KNIGHT, RACE_HUMAN, 0, ALIGN_LAWFUL)
    assert not ok_role(w, KNIGHT, 1, 0, ALIGN_LAWFUL)  # no elven knight
    assert not ok_role(w, KNIGHT, RACE_HUMAN, 0, ALIGN_CHAOTIC)
    # an invalid rolenum is C's "random" arm: TRUE when ANY role fits
    assert ok_role(w, ROLE_NONE, 1, 0, ALIGN_LAWFUL)  # the Priest
    # a filtered role is never a candidate
    setrolefilter(w, "Pri")
    assert not ok_role(w, PRIEST, RACE_HUMAN, 0, ALIGN_LAWFUL)
    assert not ok_role(w, ROLE_NONE, 1, 0, ALIGN_LAWFUL)


def test_ok_race():
    w = make_world()
    assert ok_race(w, ROLE_WIZARD, RACE_HUMAN, 0, ALIGN_NEUTRAL)
    assert not ok_race(w, KNIGHT, 1, 0, ALIGN_LAWFUL)
    # an out-of-range racenum is the "any race" arm
    assert ok_race(w, KNIGHT, ROLE_RANDOM, 0, ALIGN_LAWFUL)
    # the race filter reads the race's selfmask
    setrolefilter(w, "human")
    assert not ok_race(w, ROLE_WIZARD, RACE_HUMAN, 0, ALIGN_NEUTRAL)
    assert w.role_state.filter_mask & RACES[RACE_HUMAN].selfmask


def test_ok_gend():
    w = make_world()
    assert ok_gend(w, KNIGHT, RACE_HUMAN, 0)
    assert not ok_gend(w, VALKYRIE, RACE_HUMAN, 0)
    assert ok_gend(w, VALKYRIE, RACE_HUMAN, 1)
    setrolefilter(w, "male")
    assert not ok_gend(w, KNIGHT, RACE_HUMAN, 0)


def test_ok_align():
    w = make_world()
    assert ok_align(w, KNIGHT, RACE_HUMAN, ALIGN_LAWFUL)
    assert not ok_align(w, KNIGHT, RACE_HUMAN, ALIGN_CHAOTIC)
    assert ok_align(w, ROLE_WIZARD, RACE_HUMAN, ALIGN_CHAOTIC)
    setrolefilter(w, "chaotic")
    assert not ok_align(w, ROLE_WIZARD, RACE_HUMAN, ALIGN_CHAOTIC)


def test_pick_role_rigid_answers_only_a_single_role():
    w = make_world()
    # dwarf + female + lawful fits the Archeologist, the Caveman and the
    # Valkyrie; filtering the first two leaves the Valkyrie alone
    st = w.role_state
    st.filter_roles[ARCH] = True
    st.filter_roles[CAVE] = True
    assert pick_role(w, 2, 1, ALIGN_LAWFUL, PICK_RIGID, SeqRng(0)) == VALKYRIE
    # unfiltered, the same constraints leave three candidates: ambiguous
    w2 = make_world()
    assert pick_role(w2, 2, 1, ALIGN_LAWFUL, PICK_RIGID, SeqRng()) == ROLE_NONE
    # ... PICK_RANDOM draws from the three (roles[] order: 0, 2, 11)
    assert pick_role(w2, 2, 1, ALIGN_LAWFUL, PICK_RANDOM, SeqRng(2)) == VALKYRIE


def test_pick_race():
    w = make_world()
    # the Archeologist allows human / dwarf / gnome
    assert pick_race(w, ARCH, ROLE_NONE, ROLE_NONE, PICK_RANDOM, SeqRng(1)) == 2
    assert pick_race(w, ARCH, ROLE_NONE, ROLE_NONE, PICK_RIGID, SeqRng()) == ROLE_NONE
    # the Knight allows humans only: rigid answers the human
    assert (
        pick_race(w, KNIGHT, ROLE_NONE, ROLE_NONE, PICK_RIGID, SeqRng(0)) == RACE_HUMAN
    )


def test_pick_gend():
    w = make_world()
    # both genders allowed -> ambiguous -> ROLE_NONE under PICK_RIGID
    assert (
        pick_gend(w, KNIGHT, RACE_HUMAN, ROLE_NONE, PICK_RIGID, SeqRng()) == ROLE_NONE
    )
    # the Valkyrie allows only the female
    assert pick_gend(w, VALKYRIE, RACE_HUMAN, ROLE_NONE, PICK_RIGID, SeqRng(0)) == 1


def test_pick_align():
    w = make_world()
    assert (
        pick_align(w, KNIGHT, RACE_HUMAN, ROLE_NONE, PICK_RIGID, SeqRng(0))
        == ALIGN_LAWFUL
    )
    # the Wizard allows neutral and chaotic -> ambiguous
    assert (
        pick_align(w, ROLE_WIZARD, RACE_HUMAN, ROLE_NONE, PICK_RIGID, SeqRng())
        == ROLE_NONE
    )


# ------------------------------------------------------------
# rigid_role_checks and the filter bookkeeping (role.c 1234-1396)
# ------------------------------------------------------------


def test_rigid_role_checks_leaves_a_complete_selection_alone():
    w = make_world()
    _select(w, KNIGHT, RACE_HUMAN, 0, ALIGN_LAWFUL)
    rigid_role_checks(w, SeqRng())  # no draws: nothing is random or unset
    st = w.role_state
    assert (st.initrole, st.initrace, st.initgend, st.initalign) == (
        KNIGHT,
        RACE_HUMAN,
        0,
        ALIGN_LAWFUL,
    )


def test_rigid_role_checks_narrows_the_random_choice():
    w = make_world()
    st = w.role_state
    st.filter_roles[ARCH] = True
    st.filter_roles[CAVE] = True
    # dwarf + female + lawful with the first two roles filtered leaves
    # the Valkyrie alone: the random role pick is unambiguous (one draw)
    _select(w, ROLE_RANDOM, 2, 1, ALIGN_LAWFUL)
    rigid_role_checks(w, SeqRng(0))
    assert st.initrole == VALKYRIE


def test_rigid_role_checks_leaves_an_ambiguous_facet_unset():
    w = make_world()
    _select(w, ROLE_RANDOM, ROLE_NONE, ROLE_NONE, ROLE_NONE)
    rigid_role_checks(w, SeqRng(0))  # one draw: the unconstrained role pick
    st = w.role_state
    assert st.initrole == ARCH
    assert st.initrace == ROLE_NONE  # three races fit the Archeologist
    assert st.initalign == ROLE_NONE
    assert st.initgend == ROLE_NONE


def test_role_filter_bookkeeping():
    w = make_world()
    assert not gotrolefilter(w)
    assert setrolefilter(w, "Bar")
    assert gotrolefilter(w)
    assert w.role_state.filter_roles[BARB] is True
    assert rolefilterstring(w, RS_ROLE) == "!Bar"
    assert rolefilterstring(w, RS_RACE) == ""
    assert setrolefilter(w, "human")
    assert rolefilterstring(w, RS_RACE) == "!human"
    assert setrolefilter(w, "female")
    assert rolefilterstring(w, RS_GENDER) == "!female"
    assert setrolefilter(w, "chaotic")
    assert rolefilterstring(w, RS_ALGNMNT) == "!chaotic"
    assert not setrolefilter(w, "zzz")
    assert rolefilterstring(w, 99) == "?"
    clearrolefilter(w, RS_ROLE)
    assert w.role_state.filter_roles[BARB] is False
    assert w.role_state.filter_mask  # the mask aspects survive RS_ROLE
    clearrolefilter(w, RS_filter)
    assert w.role_state.filter_mask == 0
    assert not gotrolefilter(w)


def test_promptsep_builds_the_conjunction():
    w = make_world()
    st = w.role_state
    st.role_post_attribs = 3
    buf = "x"
    buf = promptsep(w, buf, 3) + "one"
    buf = promptsep(w, buf, 3) + "two"
    buf = promptsep(w, buf, 3) + "three"
    assert buf == "x one, two and three"
    assert st.role_post_attribs == 0


def test_role_gendercount():
    assert role_gendercount(KNIGHT) == 2  # male and female
    assert role_gendercount(VALKYRIE) == 1  # female only
    assert role_gendercount(ROLE_NONE) == 0


def test_race_alignmentcount():
    assert race_alignmentcount(RACE_HUMAN) == 3  # all three alignments
    assert race_alignmentcount(1) == 1  # elf: chaotic
    assert race_alignmentcount(2) == 1  # dwarf: lawful
    assert race_alignmentcount(3) == 1  # gnome: neutral
    assert race_alignmentcount(4) == 1  # orc: chaotic
    assert race_alignmentcount(ROLE_NONE) == 0
    assert race_alignmentcount(ROLE_RANDOM) == 0


def test_rs_menu_arg():
    # C: winprocs.h 320 -- RS_menu_arg(x): 0..5 -> -3..-8
    assert [rs_menu_arg(x) for x in range(6)] == [-3, -4, -5, -6, -7, -8]


# ------------------------------------------------------------
# The selection prompt text (role.c 1430-1656)
# ------------------------------------------------------------


def test_root_plselection_prompt_unconstrained():
    """ "character" plus four post-attribute slots (role.c 1430-1580)."""
    w = make_world()
    assert root_plselection_prompt(w, *UNSET) == "character"
    st = w.role_state
    assert st.role_post_attribs == 4
    assert st.role_pa == [1, 1, 1, 1]


def test_root_plselection_prompt_reads_the_selection():
    w = make_world()
    assert root_plselection_prompt(w, ROLE_NONE, RACE_HUMAN, 0, ALIGN_LAWFUL) == (
        "lawful male human"
    )
    st = w.role_state
    assert st.role_post_attribs == 1  # the role is the only missing facet
    assert st.role_pa == [0, 0, 0, 1]


def test_root_plselection_prompt_splits_the_two_gendered_role_names():
    w = make_world()
    # gendnum unset -> the "Priest/Priestess" form
    assert (
        root_plselection_prompt(w, PRIEST, RACE_HUMAN, ROLE_NONE, ALIGN_LAWFUL)
        == "lawful human Priest/Priestess"
    )
    # gendnum = 1 -> the female name, with NO gender adjective: the
    # role's own name already says it (C: ``!roles[rolenum].name.f``)
    w2 = make_world()
    assert (
        root_plselection_prompt(w2, PRIEST, RACE_HUMAN, 1, ALIGN_LAWFUL)
        == "lawful human Priestess"
    )


def test_build_plselection_prompt_canonical_texts():
    """C's two canonical prompts (role.c 1615-1652's comment): the
    unconstrained "a character's race, role, gender and alignment" and
    the fully-specified possessive form."""
    w = make_world()
    assert build_plselection_prompt(w, *UNSET) == (
        "Shall I pick character's race, role, gender and alignment for you? [ynaq] "
    )
    w2 = make_world()
    assert build_plselection_prompt(w2, ROLE_NONE, RACE_HUMAN, 0, ALIGN_LAWFUL) == (
        "Shall I pick your lawful male human's role for you? [ynaq] "
    )
    w3 = make_world()
    _select(w3, KNIGHT, RACE_HUMAN, 0, ALIGN_LAWFUL)
    assert build_plselection_prompt(w3, KNIGHT, RACE_HUMAN, 0, ALIGN_LAWFUL) == (
        "Shall I pick your lawful male human Knight's for you? [ynaq] "
    )


def test_build_plselection_prompt_asks_for_every_unset_facet():
    """C's mutual-exclusion fallback (role.c 1623-1635): with a full
    argument tuple but an all-ROLE_NONE selection state, the four
    post-attribute slots are re-added after the prompt."""
    w = make_world()
    assert build_plselection_prompt(w, KNIGHT, RACE_HUMAN, 0, ALIGN_LAWFUL) == (
        "Shall I pick your lawful male human Knight's "
        "race, role, gender and alignment for you? [ynaq] "
    )


def test_build_plselection_prompt_priest_priestess_possessive():
    """C's strstri is case-BLIND (hacklib.c 740): the capitalised
    "Priest/Priestess'" still gains the extra s."""
    w = make_world()
    assert build_plselection_prompt(w, PRIEST, RACE_HUMAN, ROLE_NONE, ALIGN_LAWFUL) == (
        "Shall I pick your lawful human Priest/Priestess's gender for you? [ynaq] "
    )


# ------------------------------------------------------------
# plnamesuffix / role_init / the gods / the greetings
# ------------------------------------------------------------


def test_plnamesuffix_parses_the_dash_fields():
    w = make_world()
    assert plnamesuffix(w, "Fred-Wiz-hum-mal-neu") == "Fred"
    st = w.role_state
    assert (st.initrole, st.initrace, st.initgend, st.initalign) == (
        ROLE_WIZARD,
        RACE_HUMAN,
        0,
        ALIGN_NEUTRAL,
    )


def test_plnamesuffix_ignores_unknown_fields_and_replaces_commas():
    w = make_world()
    assert plnamesuffix(w, "Fred,The-Bogus-hum") == "Fred The"
    assert w.role_state.initrace == RACE_HUMAN
    assert w.role_state.initrole == ROLE_NONE  # "Bogus" named no role
    # a name with no dash at all is returned unchanged
    w2 = make_world()
    assert plnamesuffix(w2, "Fred") == "Fred"


def test_role_init_accepts_a_valid_selection_without_drawing():
    w = make_world()
    _select(w, KNIGHT, RACE_HUMAN, 0, ALIGN_LAWFUL)
    role_init(w, SeqRng())  # no draws: every facet is already valid
    st = w.role_state
    assert (w.hero_role, w.hero_race, w.hero_align) == (KNIGHT, RACE_HUMAN, A_LAWFUL)
    assert st.pl_character == "Knight"
    assert st.pantheon == KNIGHT
    assert w.hero.female is False


def test_role_init_flips_a_hero_whose_role_forbids_their_gender():
    """C: role.c 2009-2015 -- flags.female is corrected, then the
    (unset) initgend takes it."""
    w = make_world()
    _select(w, VALKYRIE, RACE_HUMAN, 0, ALIGN_LAWFUL)
    assert w.hero.female is False
    role_init(w, SeqRng())
    assert w.hero.female is True
    assert w.role_state.initgend == 1
    assert w.hero_role == VALKYRIE


def test_role_init_resolves_a_random_selection():
    """C: role.c 1991-2020 -- the random role, race and alignment each
    take one draw (randrole_filtered, randrace, randalign); the gender
    is the hero's own (flags.female)."""
    w = make_world()
    _select(w, ROLE_RANDOM, ROLE_RANDOM, ROLE_RANDOM, ROLE_RANDOM)
    role_init(w, SeqRng(0, 0, 0))
    st = w.role_state
    assert w.hero_role == ARCH
    assert st.pl_character == "Archeologist"
    assert w.hero_race == RACE_HUMAN
    assert st.initgend == 0
    assert w.hero_align == A_LAWFUL
    assert st.pantheon == ARCH


def test_role_init_lotteries_the_pantheon_for_the_godless_priest():
    """C: role.c 2064-2078 -- the Priest has no gods of its own, so the
    pantheon is a random role that has some."""
    w = make_world()
    _select(w, PRIEST, RACE_HUMAN, 0, ALIGN_LAWFUL)
    role_init(w, SeqRng(0))  # the pantheon draw -> the Archeologist
    assert w.role_state.pantheon == ARCH
    assert hero_gods(w) == ("Quetzalcoatl", "Camaxtli", "Huhetotl")


def test_hero_gods_reads_the_role_or_its_pantheon():
    w = make_world()
    w.hero_role = ROLE_WIZARD
    assert hero_gods(w) == ("Ptah", "Thoth", "Anhur")
    w.hero_role = KNIGHT
    assert hero_gods(w) == ("Lugh", "_Brigit", "Manannan Mac Lir")


def test_hello_and_goodbye_are_role_dependent():
    w = make_world()
    w.hero_role = ROLE_WIZARD
    assert (Hello(w), Goodbye(w)) == ("Hello", "Goodbye")
    w.hero_role = KNIGHT
    assert (Hello(w), Goodbye(w)) == ("Salutations", "Fare thee well")
    w.hero_role = TOURIST
    assert (Hello(w), Goodbye(w)) == ("Aloha", "Aloha")
    w.hero_role = SAMURAI
    assert (Hello(w), Goodbye(w)) == ("Konnichi wa", "Sayonara")
    w.hero_role = VALKYRIE
    assert (Hello(w), Goodbye(w)) == ("Velkommen", "Farvel")


def test_hello_greets_the_shopkeeper_and_the_mail_daemon():
    w = make_world()
    w.hero_role = SAMURAI
    keeper = make_monster("shopkeeper", mnum=PM_SHOPKEEPER, hp=10, max_hp=10, ac=0)
    assert Hello(w, keeper) == "Irasshaimase"
    w.hero_role = VALKYRIE
    daemon = make_monster("mail daemon", mnum=PM_MAIL_DAEMON, hp=10, max_hp=10, ac=0)
    assert Hello(w, daemon) == "Hallo"


def test_character_race():
    assert character_race(RACES[RACE_HUMAN].mnum) is RACES[RACE_HUMAN]
    assert character_race(PM_GOBLIN) is None


def test_role_if_and_race_if():
    w = make_world()
    assert w.hero_role == ROLE_WIZARD  # the World default
    assert role_if(w, PM_WIZARD)
    assert not role_if(w, PM_KNIGHT)
    assert race_if(w, PM_HUMAN)
    assert not race_if(w, PM_GOBLIN)


# ------------------------------------------------------------
# The wiring
# ------------------------------------------------------------


def test_the_demo_hero_is_a_neutral_human_wizard():
    """core.worldgen's _role_init_demo runs role_init with the fixed
    Wizard / human / male / neutral selection (draw-free)."""
    w = new_world(random.Random(42))
    assert w.hero_role == ROLE_WIZARD
    assert w.hero_race == RACE_HUMAN
    assert w.hero_align == A_NEUTRAL
    assert w.role_state.pl_character == "Wizard"
    assert w.role_state.pantheon == ROLE_WIZARD
    assert w.hero.female is False


def test_the_steed_knight_exemption_reads_the_role():
    """core.steed's _role_if_knight is C's Role_if(PM_KNIGHT)
    (steed.c 308-316): live now that the role table exists."""
    from core.steed import _role_if_knight

    w = make_world()
    assert _role_if_knight(w) is False
    w.hero_role = KNIGHT
    assert _role_if_knight(w) is True
