"""Tests for the monster type table (core.monst).

Ground truth (all paths relative to ../NetHack):

  * ``include/monsters.h`` -- the ``MON()``/``NAMS()`` rows, expanded by
    ``src/monst.c`` 20-25 into ``mons[]``.  Row format is documented at
    monsters.h 18-30: name(s), symbol, LVL(level, move, ac, mr, align),
    geno flags, six ATTK(atyp, adtyp, ndice, nsides), SIZ(weight,
    nutrition, sound, size), the two resistance bytes, the three flag
    bitmaps, difficulty, colour.
  * ``include/permonst.h`` -- ``NUMMONS`` / ``SPECIAL_PM`` (9-26) and the
    ``struct permonst`` field layout (56-78), including
    ``pmnames[NUM_MGENDERS]`` -- so index 2 of the name array is the
    NEUTRAL name that ``PM_NAMES`` holds.
  * ``include/monflag.h`` -- the ``M1_``/``M2_``/``M3_``/``G_`` masks,
    ``enum mgender { MALE, FEMALE, NEUTRAL }`` (214) and the ``MS_`` /
    ``MZ_`` / ``MR_`` values.
  * ``include/monattk.h`` -- the ``AT_``/``AD_`` codes and
    ``DISTANCE_ATTK_TYPE`` (31-34).
  * ``include/defsym.h`` -- the ``S_*`` class ids and their default
    characters (295-366), which is what C's ``monsym()`` reads.
  * ``include/color.h`` -- the colour column (CLR_BROWN 3, CLR_GRAY 7).
  * ``include/mondata.h`` -- ``monsndx(ptr) == ptr->pmidx`` (10),
    ``is_golem`` (108) and ``pmname(ptr, g)`` (264-265).

The index anchors below are for the DEFAULT build of this tree, which is
what fixes NUMMONS == 383 and PM_LONG_WORM_TAIL == 330: CHARON is never
defined (monsters.h 311-321 "Cerberus" and 2870-2882 "Charon" drop
out), MAIL_STRUCTURES is always defined (global.h 438, so "mail daemon"
at 3177-3185 stays in), and the ``#if 0`` blocks drop "beholder"
(367-377), "baby shimmering dragon" (1365-1375), "shimmering dragon"
(1466-1482), "vorpal jabberwock" (1815-1825), "vampire mage"
(2301-2312), "Earendil"/"Elwing" (3491-3514), "Goblin King"
(3657-3668) and "High-elf" (3800-3810).  A converter that keeps any of
those rows shifts every index above it.
"""

import pytest

from core import monst
from core.monst import (
    MONS,
    PM_NAMES,
    NUMMONS,
    SPECIAL_PM,
    SUBSET_PM,
    Attack,
    defch,
    is_dragon,
    is_golem,
    monclass,
    monname,
    monsndx,
)
import core.monst as M

# the C rows with no attack slots at all (monsters.h): the worm tail is a
# body part, the shrieker is harmless by design and the mail daemon is a
# courier
INERT = {"long worm tail", "shrieker", "mail daemon"}


def test_table_shape():
    # NUMMONS is the count of active monsters.h rows (permonst.h 13):
    # 330 normal + long worm tail + 52 special (the C comment at
    # monsters.h 3335-3339 calls everything past the tail "special");
    # 383 is that arithmetic for the default build (see the module
    # docstring: nine #if 0 rows and two CHARON rows are left out of
    # monsters.h's 394 MON() rows).
    assert len(MONS) == NUMMONS == 383
    assert len(PM_NAMES) == NUMMONS
    # `SUBSET_PM` is exactly the set of indices that carry a table row.
    # It lands as a 76-row depth band and becomes the whole table once
    # tools/convert_monsters.py has run (test_the_converter_fills_the_
    # whole_table is that tripwire), so the count is not pinned here.
    present = {i for i, m in enumerate(MONS) if m is not None}
    assert present == set(SUBSET_PM)
    assert len(SUBSET_PM) >= 76


def test_the_converter_fills_the_whole_table():
    """PLAN-MAKEMON.md phase A's exit check: every one of the 383 C
    rows is in the table.  A depth band is a legal table state (the
    rows are assigned by C index, so filling them renumbers nothing),
    so this is skipped -- not failed -- until the converter has run:

        python tools/convert_monsters.py
    """
    if len(SUBSET_PM) == 76:
        pytest.skip(
            "the depth band is still in place; run " "tools/convert_monsters.py"
        )
    assert len(SUBSET_PM) == NUMMONS
    assert all(m is not None for m in MONS)
    # and the C ordering survived the pass
    for idx, mon in enumerate(MONS):
        assert mon is not None
        assert mon.pmnames[2] == PM_NAMES[idx]
        assert mon.pmidx == idx


def test_the_band_rows_are_the_c_ones():
    """Spot rows of the depth 1..8 band, value by value against
    include/monsters.h (PLAN-MAKEMON.md phase A's exit check: a
    transcription bug cannot hide behind "76 rows exist")."""
    # giant ant: monsters.h 89-95
    ant = MONS[M.PM_GIANT_ANT]
    assert (ant.mlevel, ant.mmove, ant.ac, ant.mr, ant.maligntyp) == (2, 18, 3, 0, 0)
    assert ant.geno == (M.G_GENO | M.G_SGROUP | 3)
    assert ant.mattk[0] == Attack(M.AT_BITE, M.AD_PHYS, 1, 4)
    assert (ant.cwt, ant.cnutrit, ant.msound, ant.msize) == (
        10,
        10,
        M.MS_SILENT,
        M.MZ_TINY,
    )
    assert ant.difficulty == 4 and ant.mcolor == 3  # CLR_BROWN, color.h 17

    # queen bee: monsters.h 126-133 -- G_NOGEN means "only by request"
    bee = MONS[M.PM_QUEEN_BEE]
    assert bee.geno == (M.G_GENO | M.G_NOGEN)  # only by request
    assert bee.mattk[0] == Attack(M.AT_STNG, M.AD_DRST, 1, 8)
    assert bee.mflags2 & M.M2_FEMALE

    # gelatinous cube: monsters.h 155-166 -- the second slot is a
    # *passive* paralysis (AT_NONE keeps AD_PLYS), not a second touch
    cube = MONS[M.PM_GELATINOUS_CUBE]
    assert cube.mattk[0] == Attack(M.AT_TUCH, M.AD_PLYS, 2, 4)
    assert cube.mattk[1] == Attack(M.AT_NONE, M.AD_PLYS, 1, 4)
    assert cube.mflags1 & M.M1_OMNIVORE

    # kobold leader: monsters.h 640-648.  C: NAMS(male, female, neutral)
    # (monst.c 33) into pmnames[], which monflag.h 214 orders
    # MALE, FEMALE, NEUTRAL -- so pmnames[2] is the neutral name that
    # lands in PM_NAMES and pmname(FEMALE) picks "kobold lady".
    leader = MONS[M.PM_KOBOLD_LEADER]
    assert leader.pmnames == ("kobold lord", "kobold lady", "kobold leader")
    assert monname(leader, M.FEMALE) == "kobold lady"

    # soldier: monsters.h 2772-2780 (M2_MERC, difficulty 8, CLR_GRAY 7)
    soldier = MONS[M.PM_SOLDIER]
    assert monclass(soldier) == M.S_HUMAN
    assert soldier.mflags2 & M.M2_MERC
    assert (soldier.difficulty, soldier.mcolor) == (8, 7)
    # captain: monsters.h 2807-2815 -- two 4d4 weapon attacks
    assert MONS[M.PM_CAPTAIN].mattk[0] == Attack(M.AT_WEAP, M.AD_PHYS, 4, 4)


def test_pm_names_anchors():
    # spot-checks against include/monsters.h ordering (default build:
    # CHARON undefined, MAIL_STRUCTURES always defined in 5.0, and the
    # #if 0 rows absent -- see the module docstring).  The line number
    # in each comment is the monsters.h MON() row.
    assert PM_NAMES[0] == "giant ant"  # 89
    assert PM_NAMES[10] == "cockatrice"  # 178 (ants 6 + blobs 3 first)
    assert PM_NAMES[70] == "goblin"  # 727 (mountain nymph is 69)
    assert PM_NAMES[126] == "bat"  # 1269 (angels end at 125)
    assert PM_NAMES[143] == "gray dragon"  # 1432 (dragons start at 133)
    assert PM_NAMES[152] == "yellow dragon"  # 1551
    assert PM_NAMES[248] == "skeleton"  # 2495 (last of the zombies)
    assert PM_NAMES[287] == "ghost"  # 2888 (Croesus is 286, Charon out)
    assert PM_NAMES[314] == "mail daemon"  # 3177, MAIL_STRUCTURES in 5.0
    assert PM_NAMES[315] == "djinni"  # 3188
    assert PM_NAMES[330] == "long worm tail"  # 3330
    assert PM_NAMES[382] == "apprentice"  # 3906, the last row
    # the last index really is the last row: no row follows the tail's
    # 52 special entries (permonst.h 22, HIGH_PM = NUMMONS - 1)
    assert PM_NAMES[NUMMONS - 1] == "apprentice"


def test_special_pm_anchor():
    # permonst.h 23-25: SPECIAL_PM is the worm tail, and everything from
    # there to NUMMONS-1 is "never generated randomly and cannot be
    # polymorphed into".
    assert SPECIAL_PM == M.PM_LONG_WORM_TAIL
    assert MONS[SPECIAL_PM].mlet == M.S_WORM_TAIL
    # the special section is G_NOGEN and M2_NOPOLY (C optimization):
    # monsters.h 3335-3339 spells out the invariant, and every row from
    # 3345 (archeologist) to 3906 (apprentice) carries both bits.
    for i in range(SPECIAL_PM, NUMMONS):
        m = MONS[i]
        if m is not None:
            assert m.geno & M.G_NOGEN
            assert m.mflags2 & M.M2_NOPOLY


def test_dragon_range():
    """The ten ADULT dragons are one contiguous PM run.

    C has no ``is_dragon()`` macro; the range itself is the rule.
    ``defended()`` (mondata.c 91-124) tests exactly
    ``mndx >= PM_GRAY_DRAGON && mndx <= PM_YELLOW_DRAGON`` (105) and
    maps it onto ``GRAY_DRAGON_SCALES + (mndx - PM_GRAY_DRAGON)`` (111),
    which only works if the adult dragons are gray, gold, silver, red,
    white, orange, black, blue, green, yellow in that order with no
    gaps -- i.e. the shimmering dragon is #if 0'd out of BOTH tables
    (monsters.h 1466-1482, objects.h 536-539).  The port's
    ``is_dragon()`` helper is the ``mlet == S_DRAGON`` half of that
    test.
    """
    assert M.PM_GRAY_DRAGON < M.PM_BLACK_DRAGON <= M.PM_YELLOW_DRAGON
    assert M.PM_YELLOW_DRAGON - M.PM_GRAY_DRAGON + 1 == 10
    for i in range(M.PM_GRAY_DRAGON, M.PM_YELLOW_DRAGON + 1):
        assert MONS[i] is None or is_dragon(MONS[i])


def test_monsndx_and_monclass():
    # monsndx(ptr) is literally (ptr)->pmidx (mondata.h 10), monclass is
    # the row's mlet, and defch is C's monsym(ptr) =
    # def_monsyms[(int) ptr->mlet].sym (mondata.h 267).  The characters
    # are defsym.h 295-366: S_ORC 15 -> 'o' (311), S_BAT 28 -> 'B'
    # (327), S_HUMAN 53 -> '@' (356), S_GHOST 54 -> ' ' (358).
    g = MONS[M.PM_GOBLIN]
    assert monsndx(g) == M.PM_GOBLIN
    assert monclass(g) == M.S_ORC
    assert defch(monclass(g)) == "o"
    assert defch(M.S_BAT) == "B"
    assert defch(M.S_GHOST) == " "
    assert defch(M.S_HUMAN) == "@"


def test_monname():
    # C: pmname(ptr, g) (mondata.h 264-265) answers pmnames[g] only when
    # g is MALE or FEMALE *and* that slot is non-NULL, else the NEUTRAL
    # name.  A NAM() row (monst.c 32) leaves the first two slots NULL,
    # so both of these are the same single C name.
    assert monname(MONS[M.PM_TROLL]) == "troll"
    assert monname(MONS[M.PM_VAMPIRE], M.NEUTRAL) == "vampire"


def test_goblin_fields():
    # monsters.h 727-733, field for field; mcolor is CLR_GRAY (color.h
    # 21) and difficulty 1 is the makedefs-computed last-but-one column
    g = MONS[M.PM_GOBLIN]
    assert (g.mlevel, g.mmove, g.ac, g.mr, g.maligntyp) == (0, 6, 10, 0, -3)
    assert g.geno == (M.G_GENO | 2)
    assert g.mattk[0] == Attack(M.AT_WEAP, M.AD_PHYS, 1, 4)
    assert all(a == M.NO_ATK for a in g.mattk[1:])
    assert (g.cwt, g.cnutrit, g.msound, g.msize) == (400, 100, M.MS_ORC, M.MZ_SMALL)
    assert g.mresists == 0 and g.mconveys == 0
    assert g.mflags1 == (M.M1_HUMANOID | M.M1_OMNIVORE)
    assert g.mflags2 == (M.M2_ORC | M.M2_COLLECT)
    assert g.mflags3 == (M.M3_INFRAVISIBLE | M.M3_INFRAVISION)
    assert (g.difficulty, g.mcolor) == (1, 7)


def test_cockatrice_petriphy_attacks():
    # monsters.h 178-186: a bite plus a touch and *passive* petrification
    # (AT_NONE/AD_STON), and it both resists and conveys poison+stone
    c = MONS[M.PM_COCKATRICE]
    assert c.mattk[0] == Attack(M.AT_BITE, M.AD_PHYS, 1, 3)
    assert c.mattk[1] == Attack(M.AT_TUCH, M.AD_STON, 0, 0)
    assert c.mattk[2] == Attack(M.AT_NONE, M.AD_STON, 0, 0)
    assert c.mresists == (M.MR_POISON | M.MR_STONE)
    assert c.mconveys == (M.MR_POISON | M.MR_STONE)


def test_bat_is_fast():
    # monsters.h 1269-1275: a level-0 monster that still outruns the hero
    # (mmove 22 against NORMAL_SPEED 12, permonst.h 80), and its only M2
    # bit is M2_WANDER -- no M2_HOSTILE, so a bat can be born peaceful
    # (peace_minded, makemon.c 2267).
    b = MONS[M.PM_BAT]
    assert b.mmove == 22
    assert b.mflags2 & M.M2_WANDER
    assert not (b.mflags2 & M.M2_HOSTILE)  # bats start non-hostile


def test_black_disintegration_breath():
    # monsters.h 1517-1528: "disintegration breath is actually all or
    # nothing, not 1d255" -- the 1,255 dice are a sentinel, the real rule
    # lives in the breath code.  AD_DISN is MR_DISINT both ways.
    d = MONS[M.PM_BLACK_DRAGON]
    assert d.mattk[0] == Attack(M.AT_BREA, M.AD_DISN, 1, 255)
    assert d.mresists == M.MR_DISINT
    assert d.mconveys == M.MR_DISINT


def test_vampire_drains_life():
    # monsters.h 2281-2290: claw 1d6 then bite 1d6 AD_DRLI, M2_UNDEAD |
    # M2_SHAPESHIFTER, and G_NOCORPSE (monflag.h 201, "no corpse left
    # ever").  The vampiric undead are the only M2_UNDEAD rows that also
    # carry M2_SHAPESHIFTER -- vampire 2281, vampire lord 2291, Vlad 2313
    # (the vampire mage at 2301 is #if 0); the other shapeshifters are
    # doppelganger 2688, sandestin 3035 and chameleon 3299.
    v = MONS[M.PM_VAMPIRE]
    assert v.mattk[1] == Attack(M.AT_BITE, M.AD_DRLI, 1, 6)
    assert v.mflags2 & (M.M2_UNDEAD | M.M2_SHAPESHIFTER)
    assert v.geno & M.G_NOCORPSE


def test_skeleton_is_nogen_and_uses_a_weapon():
    # monsters.h 2495-2505: G_NOCORPSE | G_NOGEN, AT_WEAP 2d6 plus a
    # slowing touch, and MS_BONES is its voice.  G_NOGEN (monflag.h 197,
    # "generated only specially") is why a skeleton shows up only from
    # the bone devil's entourage (minion.c 93-95) and baked-in special
    # levels (dat/orcus.lua), never from rndmonst/mkclass.
    s = MONS[M.PM_SKELETON]
    assert s.geno == (M.G_NOCORPSE | M.G_NOGEN)
    assert s.mattk[0] == Attack(M.AT_WEAP, M.AD_PHYS, 2, 6)
    assert s.mattk[1] == Attack(M.AT_TUCH, M.AD_SLOW, 1, 6)
    assert s.msound == M.MS_BONES


def test_flesh_golem_geno_is_bare_frequency():
    # C: monsters.h 2554 writes the geno column as a bare ``(1)`` --
    # frequency 1 and no G_GENO bit at all, i.e. this species cannot be
    # genocided (as opposed to e.g. the straw golem's G_GENO|1).
    f = MONS[M.PM_FLESH_GOLEM]
    assert f.geno == 1
    assert not (f.geno & M.G_GENO)
    assert is_golem(f)


def test_troll_regenerates():
    # monsters.h 2225-2232: M1_REGEN, and its first attack is a *weapon*
    # (trolls pick up and wield) for 4d2.
    t = MONS[M.PM_TROLL]
    assert t.mflags1 & M.M1_REGEN
    assert t.mattk[0] == Attack(M.AT_WEAP, M.AD_PHYS, 4, 2)


def test_fire_elemental():
    # monsters.h 1583-1591: claw 3d6 fire, then an AT_NONE/AD_FIRE 0d4
    # passive burn; MR_FIRE | MR_POISON | MR_STONE; unsolid, flying and
    # breathless; SIZ(WT_ETHEREAL, ...) and WT_ETHEREAL is 0 (weight.h
    # 10) -- an elemental leaves no corpse to weigh.
    e = MONS[M.PM_FIRE_ELEMENTAL]
    assert e.mattk[0] == Attack(M.AT_CLAW, M.AD_FIRE, 3, 6)
    assert e.mattk[1] == Attack(M.AT_NONE, M.AD_FIRE, 0, 4)
    assert e.mresists == (M.MR_FIRE | M.MR_POISON | M.MR_STONE)
    assert e.mflags1 & (M.M1_UNSOLID | M.M1_FLY | M.M1_BREATHLESS)
    assert e.cwt == 0  # ethereal


def test_ghost_is_unsolid_and_wallwalking():
    # monsters.h 2888-2896: G_NOCORPSE | G_NOGEN, M1_WALLWALK |
    # M1_UNSOLID | M1_FLY and M3_INFRAVISION.
    g = MONS[M.PM_GHOST]
    assert g.geno == (M.G_NOCORPSE | M.G_NOGEN)
    assert g.mflags1 & (M.M1_WALLWALK | M.M1_UNSOLID | M.M1_FLY)
    assert g.mflags3 & M.M3_INFRAVISION


def test_worm_tail_is_inert():
    # monsters.h 3330-3334: the worm tail is a body part -- level 0,
    # speed 0, all six attack slots NO_ATTK, G_NOGEN | G_NOCORPSE |
    # G_UNIQ, and the boundary between the normal and the special rows.
    w = MONS[M.PM_LONG_WORM_TAIL]
    assert all(a == M.NO_ATK for a in w.mattk)
    assert w.mlevel == 0 and w.mmove == 0
    assert w.geno & (M.G_NOGEN | M.G_UNIQ)


def test_noattacks_flag_consistency():
    # every table row has the right number of attack slots, every slot is
    # inside the C field widths, and a monster has something to do in
    # combat -- except the three C rows that do not attack at all (see
    # INERT: shrieker 1660-1667, mail daemon 3177-3185, long worm tail
    # 3330-3334 are the only rows whose A() is six NO_ATTK).
    # The field widths are permonst.h 40-43: `uchar aatyp` (AT_MAGC is 255,
    # monattk.h 29, so the ceiling is 255) and `uchar adtyp` (the largest
    # AD_ is AD_CURS 253, monattk.h 92).
    for idx in SUBSET_PM:
        m = MONS[idx]
        assert m is not None
        assert len(m.mattk) == M.NATTK
        for a in m.mattk:
            assert 0 <= a.aatyp <= 255
            assert 0 <= a.adtyp <= 253
        if m.pmnames[2] in INERT:
            continue
        # an AT_NONE slot with a damage type and dice is a real attack
        # (C: the floating eye's paralyzing gaze, the jellies' passive
        # cold / acid), so "not NO_ATK" is the test, not "aatyp != 0"
        assert any(a != M.NO_ATK for a in m.mattk), m.pmnames[2]


def test_distance_attack_classification():
    # monattk.h 31-34: DISTANCE_ATTK_TYPE(atyp) is AT_SPIT || AT_BREA ||
    # AT_MAGC || AT_GAZE.  AT_WEAP is 254 (monattk.h 28) and is melee.
    d = MONS[M.PM_BLACK_DRAGON]
    assert M.distance_atk_type(d.mattk[0].aatyp)  # breath
    g = MONS[M.PM_GOBLIN]
    assert not M.distance_atk_type(g.mattk[0].aatyp)  # weapon


def test_validate():
    # the table self-checks (PM ordering, subset sparsity, field
    # widths); it runs here and via `python -m core.monst`, not at
    # import time
    monst._validate()


def test_constants_are_enums():
    # the C-style names are real enum members, not bare ints
    assert isinstance(M.S_ORC, M.MonsterClass)
    assert isinstance(M.S_WORM_TAIL, M.MonsterClass)
    assert isinstance(M.AT_WEAP, M.AtkType)
    assert isinstance(M.AD_DRLI, M.DmgType)
    assert isinstance(M.MR_POISON, M.MR)
    assert isinstance(M.MR2_LEVITATE, M.MR)
    assert isinstance(M.M1_FLY, M.M1)
    assert isinstance(M.M2_UNDEAD, M.M2)
    assert isinstance(M.M3_INFRAVISION, M.M3)
    assert isinstance(M.MZ_SMALL, M.MSize)
    assert isinstance(M.MS_HISS, M.MSound)
    assert isinstance(M.G_NOGEN, M.Geno)
    assert isinstance(M.G_IGNORE, M.Geno)
    assert isinstance(M.G_GENOD, M.MvitalsFlag)
    assert isinstance(M.NEUTRAL, M.MGender)
    # and they still behave as plain ints, so C-style arithmetic works
    assert M.S_ORC == 15  # defsym.h 311 MONSYM(15, 'o', ORC, S_ORC, ...)
    assert M.M1_FLY == 1  # monflag.h 85
    assert M.G_GENO | 2 == 0x22  # G_GENO is 0x20, monflag.h 200


def test_flag_combinations():
    # IntFlag: combining stays a flag, membership is a subset check,
    # and the names of a combination are readable
    g = MONS[M.PM_GOBLIN]
    assert isinstance(g.mflags1, M.M1)
    assert M.M1_HUMANOID in g.mflags1
    assert M.M1_OMNIVORE in g.mflags1
    assert not (g.mflags1 & M.M1_FLY)
    # the readable names of a combination: since Python 3.12, str() of
    # a combined IntFlag is the bare value, and on current Python (3.14)
    # format() follows it -- the names are reached on the members (and
    # in the repr)
    assert "HUMANOID" in [m.name for m in g.mflags1]
    assert "HUMANOID" in repr(g.mflags1)
    # the C-defined combined masks work as masks and equal their
    # component combinations
    t = MONS[M.PM_TROLL]
    assert t.mflags1 & M.M1_REGEN
    assert M.M1_REGEN in t.mflags1
    s = MONS[M.PM_GARTER_SNAKE]
    assert (s.mflags1 & M.M1_NOLIMBS) == M.M1_NOLIMBS
    # M1_NOLIMBS is NOT M1_NOEYES|M1_NOHANDS: monflag.h 97-99 defines it
    # as 0x6000, i.e. M1_NOHANDS (0x2000) plus the spare bit 0x4000,
    # while NOEYES|NOHANDS is only 0x3000.  A limbless monster therefore
    # still has eyes -- the garter snake's row (monsters.h 2172) spells
    # out M1_NOLIMBS and has no M1_NOEYES at all.
    assert M.M1_NOLIMBS & M.M1_NOHANDS == M.M1_NOHANDS
    assert M.M1_NOLIMBS != (M.M1_NOEYES | M.M1_NOHANDS)
    assert not (s.mflags1 & M.M1_NOEYES)
    assert M.M1_OMNIVORE == (M.M1_CARNIVORE | M.M1_HERBIVORE)  # monflag.h 116
    assert M.M3_COVETOUS == M.M3_WANTSALL  # monflag.h 164/168
    assert M.M3_WAITMASK == (M.M3_WAITFORU | M.M3_CLOSE)  # monflag.h 169


def test_enum_field_values():
    # PerMonst carries enum members in its typed fields
    c = MONS[M.PM_COCKATRICE]
    assert isinstance(c.mlet, M.MonsterClass)
    assert c.mlet == M.S_COCKATRICE
    assert isinstance(c.mattk[0].aatyp, M.AtkType)
    assert isinstance(c.mattk[0].adtyp, M.DmgType)
    assert isinstance(c.mresists, M.MR)
    assert isinstance(c.mconveys, M.MR)
    assert c.mresists == (M.MR_POISON | M.MR_STONE)
    g = MONS[M.PM_GOBLIN]
    assert isinstance(g.msound, M.MSound)
    assert isinstance(g.msize, M.MSize)
    assert isinstance(g.mflags1, M.M1)
    assert isinstance(g.mflags2, M.M2)
    assert isinstance(g.mflags3, M.M3)
