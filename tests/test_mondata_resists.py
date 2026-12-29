"""PLAN-EQUIPMENT phase A2: the monster resistance masks and the
C-signature resists_* queries.

C: monst.h 284-285 (``mon_resistancebits(mon)`` = ``mon->data
->mresists | mon->mextrinsics | mon->mintrinsics``) and monst.h
286-293 (the ``resists_fire(mon)`` / ``resists_cold(mon)`` /
... macros over Resists_Elem).  The port's queries take C's
``struct monst *mon`` signature, not the PerMonst row, and read the
row through ``mon.mdata`` -- so a flat-stat monster (mdata None)
answers False, and the phase-D masks (``Monster.mextrinsics`` /
``mintrinsics``, written by update_mon_extrinsics) feed the same bit
test.  The hero half stays ``core.props.has_property`` at the
``rules.resists`` choke point.
"""

from conftest import make_monster, make_world

from core import mondata
from core.monst import MONS
from core.monst_data import PM_NAMES


def _mon(kind: str, **kw):
    kw.setdefault("hp", 25)
    kw.setdefault("max_hp", 25)
    kw.setdefault("ac", 5)
    kw.setdefault("damage", 2)
    return make_monster(kind, pos=(8, 4), mdata=MONS[PM_NAMES.index(kind)], **kw)


def test_mon_resistancebits_is_the_row_when_masks_are_zero():
    """A bare monster reads its row only: mresists | 0 | 0."""
    fe = _mon("fire elemental")
    assert mondata.mon_resistancebits(fe) == int(fe.mdata.mresists)
    assert mondata.resists_fire(fe)
    assert not mondata.resists_cold(fe)


def test_mon_resistancebits_unions_the_instance_masks():
    """mextrinsics / mintrinsics OR into the row's mresists -- the
    monst.h 284-285 macro.  A goblin's row resists nothing; a
    mextrinsics FIRE bit makes it fire-resistant."""
    from core.monst_defs import MR

    goblin = _mon("goblin")
    assert not mondata.resists_fire(goblin)
    goblin.mextrinsics = int(MR.FIRE)
    assert mondata.mon_resistancebits(goblin) == int(MR.FIRE)
    assert mondata.resists_fire(goblin)
    goblin.mextrinsics = 0
    goblin.mintrinsics = int(MR.COLD)
    assert mondata.resists_cold(goblin)
    assert not mondata.resists_fire(goblin)


def test_resists_answers_false_without_a_row():
    """A flat-stat demo monster (mdata None) has no resistance to
    report -- the C signature move keeps the old row test's None
    shape at the mon_resistancebits head."""
    flat = make_monster("flatstat", pos=(8, 4), hp=25, max_hp=25, ac=5, damage=2)
    assert flat.mdata is None
    assert mondata.mon_resistancebits(flat) == 0
    assert not mondata.resists_fire(flat)
    assert not mondata.resists_magm(flat)


def test_resists_magm_reads_the_row_through_mdata():
    """resists_magm is the attack-type test (mondata.c 213-244), not
    a bit: the gray dragon (mresists 0) answers True through the
    Monster signature."""
    gray = _mon("gray dragon")
    assert gray.mdata.mresists == 0
    assert mondata.resists_magm(gray)
    assert not mondata.resists_magm(_mon("goblin"))


def test_rules_resists_uses_the_monster_signature():
    """The rules.resists choke point dispatches to the mondata
    queries with the Monster (not .mdata)."""
    from core.rules import DamageType, resists

    fe = _mon("fire elemental")
    assert resists(fe, DamageType.FIRE)
    assert not resists(fe, DamageType.COLD)
    w = make_world()
    assert w.hero is not None  # the hero half still reads props
