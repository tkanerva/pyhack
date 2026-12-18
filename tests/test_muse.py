"""The monsters' random item pickers (Wave 148): core.muse.

Ground truth (verified against the clone, src/muse.c):

  - rnd_defensive_item 1222-1270 (the shared gate, the difficulty-scaled
    rn2 width, the teleport / creation / healing rows, the Pestilence
    twist 1257, the digging refusal 1264-1266);
  - rnd_offensive_item 2035-2081 (the gate, the rn2(35) death-wand
    lottery 2043-2044, the scroll-of-earth arm 2046-2052 with its
    FALLTHROUGH, the 12-row table 2055-2077);
  - rnd_misc_item 2654-2686 (the gate, the weak-monster polymorph
    lottery 2666-2667, the life-saving amulet 2669-2670, the rn2(3)
    switch 2672-2683);
  - the two callers: makemon.c 570-571 (the m_initweap tail) and
    826-829 (the m_initinv tail).

The pickers answer an ``ObjType`` int (0 = "nothing"), which the caller
hands to ``mongets``.  The named skips at the code sites: noteleport_level
(1235-1236), Sokoban (1261-1262) and the two mtmp->isgd terms
(1264-1265 / 2674-2675); the is_vampshifter disjunct (2669) is a NAMED
DIVERGENCE (no cham field -- the Wave-142 rule).

conftest's SeqRng answers ``rn2(x)`` as ``preset % x`` (the standing
lesson), so every preset here is C-shaped where it matters; a preset
equal to the width is therefore a WIDTH tripwire (it wraps to 0).
"""

from __future__ import annotations

import dataclasses
import itertools

from conftest import SeqRng, make_hero, make_monster, make_world

from core import makemon, muse
from core.monst import MONS, PM_NAMES
from core.monst_defs import (
    M1_AMORPHOUS,
    M1_MINDLESS,
    M1_UNSOLID,
    M1_WALLWALK,
    S_EYE,
)
from core.objects import OBJECTS, ObjType, Prop, W_ARMH
from core.types import Item, ObjectType

_ids = itertools.count()

_PICKERS = (muse.rnd_offensive_item, muse.rnd_defensive_item, muse.rnd_misc_item)


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, **kw):
    """A monster carrying its table row; `difficulty` overrides the row's
    (the dataclasses.replace recipe -- the mnum / mdata pair together)."""
    ptr = _row(kind)
    if "difficulty" in kw:
        ptr = dataclasses.replace(ptr, difficulty=kw.pop("difficulty"))
    kw.setdefault("hp", 30)
    kw.setdefault("max_hp", 30)
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=kind,
        pos=(8, 4),
        name=kind.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _item(otyp: ObjType, owornmask: int = 0) -> Item:
    row = OBJECTS[otyp.value]
    return Item(
        id=f"it_{next(_ids)}",
        otype=ObjectType.TOOL,
        name=row.name,
        otyp=otyp.value,
        oclass=int(row.oclass),
        owornmask=owornmask,
    )


def _wear(w, mon, item) -> Item:
    item.carrier = mon.id
    mon.inventory.append(item)
    w.items[item.id] = item
    return item


# ------------------------------------------------------------
# the shared gate (all three pickers)
# ------------------------------------------------------------


def test_the_shared_gate_refuses_animals_mindless_ghosts_and_kops():
    """C 1228-1230 / 2040-2042 / 2659-2661: the three pickers share one
    head -- an animal, an exploding monster, a mindless one, a ghost and
    a kop answer 0 before any die is spent (the empty SeqRng is the
    tripwire).  The freezing sphere is BOTH AT_EXPL and mindless, so its
    pin clears M1_MINDLESS first (the masked-term recipe)."""
    w = make_world()
    sphere = _mon("freezing sphere")
    assert sphere.mdata is not None and sphere.mdata.mflags1 & M1_MINDLESS
    sphere.mdata = dataclasses.replace(
        sphere.mdata, mflags1=sphere.mdata.mflags1 & ~M1_MINDLESS
    )
    for mon in (
        _mon("giant ant"),  # M1_ANIMAL
        _mon("human zombie"),  # M1_MINDLESS
        sphere,  # AT_EXPL (the other terms cleared)
        _mon("ghost"),  # S_GHOST
        _mon("Keystone Kop"),  # S_KOP
    ):
        for picker in _PICKERS:
            assert picker(w, SeqRng(), mon) == 0, (picker.__name__, mon.name)


# ------------------------------------------------------------
# rnd_offensive_item (muse.c 2035-2081)
# ------------------------------------------------------------


def test_rnd_offensive_item_rows():
    """C 2045-2077: the switch rows.  An orc's difficulty is 3, so the
    width is ``9 - (difficulty < 4) = 8`` (rn2(8)); the preset 8 is the
    WIDTH tripwire (8 % 8 == 0 -> the roll-0 row; at a width of 9 the
    same preset would be the WAN_MAGIC_MISSILE row).  Roll 0 has no
    helmet on the fixture, so the SCR_EARTH body is false and C's
    FALLTHROUGH answers the wand of striking."""
    w = make_world()
    mon = _mon("orc")
    assert mon.mdata is not None and mon.mdata.difficulty == 3
    want = {
        0: ObjType.WAN_STRIKING,
        1: ObjType.WAN_STRIKING,
        2: ObjType.POT_ACID,
        3: ObjType.POT_CONFUSION,
        4: ObjType.POT_BLINDNESS,
        5: ObjType.POT_SLEEPING,
        6: ObjType.POT_PARALYSIS,
        7: ObjType.WAN_MAGIC_MISSILE,
        8: ObjType.WAN_STRIKING,  # 8 % 8 -- the width tripwire
    }
    for roll, otyp in want.items():
        assert muse.rnd_offensive_item(w, SeqRng(roll), mon) == int(otyp)


def test_rnd_offensive_item_earth_scroll_arm():
    """C 2046-2052: roll 0 is the scroll of earth -- a HARD helmet or a
    form that does not stand on the ground answers SCR_EARTH, everything
    else falls through to the wand of striking.  The form terms are
    pinnable through dataclasses.replace; C's noncorporeal term is
    MASKED here (the port's noncorporeal is `mlet == S_GHOST`, and a
    ghost never passes the shared gate)."""
    w = make_world()
    mon = _mon("orc")
    helmet = _wear(w, mon, _item(ObjType.HELMET, owornmask=W_ARMH))
    assert muse.rnd_offensive_item(w, SeqRng(0), mon) == int(ObjType.SCR_EARTH)
    # a soft (leather) helm is not a HARD helmet: the fallthrough
    mon.inventory.remove(helmet)
    del w.items[helmet.id]
    soft = _wear(w, mon, _item(ObjType.ELVEN_LEATHER_HELM, owornmask=W_ARMH))
    assert muse.rnd_offensive_item(w, SeqRng(0), mon) == int(ObjType.WAN_STRIKING)
    assert soft.owornmask == W_ARMH
    # the form terms
    for bit in (M1_AMORPHOUS, M1_WALLWALK, M1_UNSOLID):
        bare = _mon("orc")
        assert bare.mdata is not None
        bare.mdata = dataclasses.replace(bare.mdata, mflags1=bare.mdata.mflags1 | bit)
        assert muse.rnd_offensive_item(w, SeqRng(0), bare) == int(ObjType.SCR_EARTH)


def test_rnd_offensive_item_high_difficulty_death_wand():
    """C 2043-2045: difficulty > 7 rolls the rn2(35) death-wand lottery
    BEFORE the switch, and the switch width becomes 9 + 4 = 13.  A
    soldier's difficulty is 8: one preset answers the lottery, so
    SeqRng(0) alone is the draw-order tripwire (a switch roll after the
    hit would raise), and the 12 preset is the top row."""
    w = make_world()
    mon = _mon("soldier")
    assert mon.mdata is not None and mon.mdata.difficulty == 8
    assert muse.rnd_offensive_item(w, SeqRng(0), mon) == int(ObjType.WAN_DEATH)
    assert muse.rnd_offensive_item(w, SeqRng(1, 12), mon) == int(ObjType.WAN_LIGHTNING)
    assert muse.rnd_offensive_item(w, SeqRng(1, 0), mon) == int(ObjType.WAN_STRIKING)


# ------------------------------------------------------------
# rnd_defensive_item (muse.c 1222-1270)
# ------------------------------------------------------------


def test_rnd_defensive_item_rows():
    """C 1232-1267: the switch rows at the difficulty-5 width
    ``8 + (d>3) = 9`` (rn2(9)).  The preset 9 is the WIDTH tripwire
    (9 % 9 == 0); the 6 and 8 arms each spend their own rn2(3)."""
    w = make_world()
    mon = _mon("orc", difficulty=5)
    assert muse.rnd_defensive_item(w, SeqRng(0), mon) == int(ObjType.SCR_TELEPORTATION)
    assert muse.rnd_defensive_item(w, SeqRng(1), mon) == int(ObjType.SCR_TELEPORTATION)
    assert muse.rnd_defensive_item(w, SeqRng(2), mon) == int(ObjType.SCR_CREATE_MONSTER)
    assert muse.rnd_defensive_item(w, SeqRng(3), mon) == int(ObjType.POT_HEALING)
    assert muse.rnd_defensive_item(w, SeqRng(4), mon) == int(ObjType.POT_EXTRA_HEALING)
    assert muse.rnd_defensive_item(w, SeqRng(5), mon) == int(ObjType.POT_FULL_HEALING)
    assert muse.rnd_defensive_item(w, SeqRng(6, 0), mon) == int(
        ObjType.WAN_TELEPORTATION
    )
    assert muse.rnd_defensive_item(w, SeqRng(6, 1), mon) == int(
        ObjType.SCR_TELEPORTATION
    )
    assert muse.rnd_defensive_item(w, SeqRng(7), mon) == int(ObjType.WAN_DIGGING)
    assert muse.rnd_defensive_item(w, SeqRng(8, 0), mon) == int(
        ObjType.WAN_CREATE_MONSTER
    )
    assert muse.rnd_defensive_item(w, SeqRng(8, 1), mon) == int(
        ObjType.SCR_CREATE_MONSTER
    )
    assert muse.rnd_defensive_item(w, SeqRng(9), mon) == int(
        ObjType.SCR_TELEPORTATION
    )  # 9 % 9 -- the width tripwire
    # difficulty 9: the width is 8 + 1 + 1 + 1 = 11, so roll 10 is the
    # case-8/10 arm's row (at a width of 10 the preset 10 % 10 == 0
    # would answer SCR_TELEPORTATION instead)
    big = _mon("orc", difficulty=9)
    assert muse.rnd_defensive_item(w, SeqRng(10, 0), big) == int(
        ObjType.WAN_CREATE_MONSTER
    )


def test_rnd_defensive_item_pestilence_and_the_digging_refusals():
    """C 1257: the healing row answers POT_SICKNESS for Pestilence
    itself (the Rider must not heal).  C 1264-1266: the digging row is
    refused for a floater (S_EYE / S_LIGHT), a shopkeeper and a priest
    (the isgd term is the `guard` skip); everything else digs."""
    w = make_world()
    pest = _mon("Pestilence")
    assert muse.rnd_defensive_item(w, SeqRng(5), pest) == int(ObjType.POT_SICKNESS)
    mon = _mon("orc", difficulty=5)
    assert muse.rnd_defensive_item(w, SeqRng(7), mon) == int(ObjType.WAN_DIGGING)
    mon.isshk = True
    assert muse.rnd_defensive_item(w, SeqRng(7), mon) == 0
    mon.isshk = False
    mon.ispriest = True
    assert muse.rnd_defensive_item(w, SeqRng(7), mon) == 0
    mon.ispriest = False
    assert mon.mdata is not None
    mon.mdata = dataclasses.replace(mon.mdata, mlet=S_EYE)
    assert muse.rnd_defensive_item(w, SeqRng(7), mon) == 0


# ------------------------------------------------------------
# rnd_misc_item (muse.c 2654-2686)
# ------------------------------------------------------------


def test_rnd_misc_item_polymorph_lottery():
    """C 2662-2667: only a monster with difficulty < 6 runs the rn2(30)
    lottery, and the rn2(6) then picks the potion (non-zero) or the
    wand (zero).  The rn2(30) is the FIRST draw of those monsters."""
    w = make_world()
    mon = _mon("orc")  # difficulty 3
    assert mon.mdata is not None and mon.mdata.difficulty < 6
    assert muse.rnd_misc_item(w, SeqRng(0, 1), mon) == int(ObjType.POT_POLYMORPH)
    assert muse.rnd_misc_item(w, SeqRng(0, 0), mon) == int(ObjType.WAN_POLYMORPH)


def test_rnd_misc_item_life_saving_amulet():
    """C 2669-2670: ``!rn2(40) && !nonliving(pm)`` answers the amulet of
    life saving.  At difficulty 6 the polymorph lottery is skipped, so
    the rn2(40) is the first draw; a nonliving monster (the vampire is
    undead) still SPENDS that draw and falls into the rn2(3) switch."""
    w = make_world()
    mon = _mon("orc", difficulty=6)
    assert muse.rnd_misc_item(w, SeqRng(0), mon) == int(ObjType.AMULET_OF_LIFE_SAVING)
    vamp = _mon("vampire", difficulty=6)
    assert muse.rnd_misc_item(w, SeqRng(0, 2), vamp) == int(ObjType.POT_GAIN_LEVEL)


def test_rnd_misc_item_switch_rows():
    """C 2672-2683: the rn2(3) switch -- 0 speed (POT_SPEED unless the
    rn2(6) is 0 -> WAN_SPEED_MONSTER), 1 invisibility (POT_INVISIBILITY
    unless the rn2(6) is 0 -> WAN_MAKE_INVISIBLE), 2 POT_GAIN_LEVEL.
    The rn2(40) 1 preset is the amulet gate's miss."""
    w = make_world()
    mon = _mon("orc", difficulty=6)
    assert muse.rnd_misc_item(w, SeqRng(1, 0, 1), mon) == int(ObjType.POT_SPEED)
    assert muse.rnd_misc_item(w, SeqRng(1, 0, 0), mon) == int(ObjType.WAN_SPEED_MONSTER)
    assert muse.rnd_misc_item(w, SeqRng(1, 1, 1), mon) == int(ObjType.POT_INVISIBILITY)
    assert muse.rnd_misc_item(w, SeqRng(1, 1, 0), mon) == int(
        ObjType.WAN_MAKE_INVISIBLE
    )
    assert muse.rnd_misc_item(w, SeqRng(1, 2), mon) == int(ObjType.POT_GAIN_LEVEL)


def test_rnd_misc_item_peaceful_monster_refuses_invisibility():
    """C 2678-2679: a PEACEFUL monster answers 0 for the invisibility
    row while the hero cannot see the invisible (the hero's SEE_INVIS
    property); a hostile monster gets the item, and so does a peaceful
    one once the hero has the property."""
    w = make_world()
    mon = _mon("orc", difficulty=6)
    mon.mpeaceful = True
    assert muse.rnd_misc_item(w, SeqRng(1, 1), mon) == 0
    mon.mpeaceful = False
    assert muse.rnd_misc_item(w, SeqRng(1, 1, 1), mon) == int(ObjType.POT_INVISIBILITY)
    w2 = make_world(hero=make_hero(intrinsics={Prop.SEE_INVIS}))
    mon.mpeaceful = True
    assert muse.rnd_misc_item(w2, SeqRng(1, 1, 1), mon) == int(ObjType.POT_INVISIBILITY)


# ------------------------------------------------------------
# the two callers (makemon.c 570-571 / 826-829)
# ------------------------------------------------------------


def test_initweap_tail_adds_the_offensive_pick():
    """C: makemon.c 570-571 -- m_initweap's tail is
    ``if (m_lev > rn2(75)) mongets(rnd_offensive_item(mtmp))``.  A
    kobold's own switch arm is ONE rn2(4) dart roll (S_KOBOLD 1502-1503),
    so the whole stream is: rn2(4) 1 (no dart), rn2(75) 0 (the gate is
    TRUE), the picker's rn2(8) 2 -> POT_ACID (difficulty 1 gives the
    width 9 - 1 = 8), then mongets' own mksobj draws the potion's
    blessorcurse rn2(4) (preset 1).  The m_lev 0 twin is the gate-OFF
    control: the picker is not called (the empty tail after the gate die
    is the tripwire)."""
    mon = _mon("kobold", m_lev=10)
    w = make_world(monsters=[mon])
    makemon.initweap(w, SeqRng(1, 0, 2, 1), mon)
    assert int(ObjType.POT_ACID) in [it.otyp for it in mon.inventory]

    off = _mon("kobold", m_lev=0)
    w0 = make_world(monsters=[off])
    makemon.initweap(w0, SeqRng(1, 0), off)
    assert off.inventory == []


def test_initinv_tail_adds_the_two_muse_picks():
    """C: makemon.c 826-829 -- m_initinv's tail is the two gate rolls
    plus the pickers.  An orc has no m_initinv switch arm of its own
    (S_ORC is absent there) and is not the PM_SOLDIER early return, so
    the tail's stream is the whole call: rn2(50) 0 -> the defensive
    picker (orc difficulty 3 -> width 8, roll 3 -> POT_HEALING) + the
    potion's blessorcurse rn2(4) 1; rn2(100) 0 -> the misc picker
    (difficulty < 6: rn2(30) 1 no polymorph, rn2(40) 1 no amulet,
    rn2(3) 2 -> POT_GAIN_LEVEL) + its blessorcurse rn2(4) 1; then the
    likes_gold gate rn2(5) 1 -> no purse."""
    mon = _mon("orc", m_lev=10)
    w = make_world(monsters=[mon])
    makemon.initinv(w, SeqRng(0, 3, 1, 0, 1, 1, 2, 1, 1), mon)
    otypes = [it.otyp for it in mon.inventory]
    assert int(ObjType.POT_HEALING) in otypes
    assert int(ObjType.POT_GAIN_LEVEL) in otypes
