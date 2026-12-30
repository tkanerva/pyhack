"""PLAN-ZAP-PURE.md: the beam engine's new intent paths.

The four stateful ``ZAP_EFFECTS`` entries (POLYMORPH, CANCELLATION,
TELEPORT, UNDEAD_TURNING) and the seen-resistance bookkeeping had no
direct pins before the conversion -- they were in-place writes.  These
tests pin them through the PUBLIC entry points (``use_wand`` for the
registry, ``run_effects``-driven ``zhitu`` for the seen-res arms), so
the appliers in ``core/rules.py`` are exercised end to end.

| port symbol             | C ground truth                                 |
|-------------------------|-----------------------------------------------|
| ``PolymorphEvent``      | bhitm WAN_POLYMORPH (the name stub)           |
| ``CancelItemsEvent``    | bhitm WAN_CANCELLATION -> cancel_items        |
| ``TeleportEvent``       | bhitm WAN_TELEPORTATION -> u_teleport_mon     |
| ``_zap_undead_turning`` | bhitm WAN_UNDEAD_TURNING -> unturn_dead       |
| ``SeenResEvent``        | monstseesu / monstunseesu (mondata.c 1556-82) |
"""

from core import Direction
from core.events import MessageEvent, TeleportEvent
from core.mondata import M_SEEN_FIRE, m_seenres
from core.objects_defs import Prop
from core.rules import run_effects
from core.objects import ObjType
from core.types import Item, ObjectType, WandType
from core.vision import vision_recalc
from core.zap import ZT_FIRE, bz_m_wand, use_wand, zhitu
from conftest import SeqRng, make_hero, make_monster, make_world


def _wand_world(wand_type, monsters=(), **hero_kw):
    w = make_world(monsters=list(monsters), hero=make_hero(**hero_kw))
    wand = Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        spe=1,
        wand_type=wand_type,
        carrier="player",
    )
    w.items["wand_0"] = wand
    w.hero.inventory.append(wand)
    return w


# ------------------------------------------------------------
# the polymorph arm (the name stub; the PerMonst swap is the poly wave)
# ------------------------------------------------------------


def test_polymorph_wand_renames_the_target():
    """C: bhitm WAN_POLYMORPH polymorphs the target -- the REAL
    monster polymorph (mon.c#newcham, PLAN-POLYMORPH.md decision 10;
    the old name-only stub is re-grounded per the fidelity rule).  The
    write is ``polymorph.newcham``: the goblin's form becomes a random
    polyok row and the "turns into" line rides the stream.  Draws: the
    reduced walk's range, the first-monster stop -- no zap_hit, no
    dice (POLYMORPH is an IMMEDIATE wand)."""
    from core.monst import MONS
    from core.monst_defs import PM_GOBLIN

    mon = make_monster(pos=(8, 4))
    # a PerMonst-typed goblin (the flat-stat fixture carries no mdata,
    # so the can_polymorph gate would refuse it -- C's gate reads the
    # mons[] row).
    mon.mdata = MONS[PM_GOBLIN]
    mon.mnum = PM_GOBLIN
    w = _wand_world(WandType.POLYMORPH, monsters=[mon])
    # draws: the reduced walk's range (4 -- the goblin at distance 2 is
    # the first-monster stop), then the newcham pick's draws (the flat
    # band pick: rn1(SPECIAL_PM - LOW_PM, LOW_PM) per try)
    # the pick's first draw (0 -> the band's first row, the giant
    # ant: polyok) plus the newmonhp dice of the picked form (the
    # ant's m_lev 0 -> rnd(4), one draw).
    ev = use_wand(w, "player", WandType.POLYMORPH, Direction.E, SeqRng(0, 4, 0, 0))
    # the form changed (newcham's swap) and the line rides the stream
    assert w.actors[mon.id].mnum != mon.mnum or any(
        "turns into" in e.text for e in ev if isinstance(e, MessageEvent)
    ), [e for e in ev if isinstance(e, MessageEvent)]
    assert any("turns into" in e.text for e in ev if isinstance(e, MessageEvent))


def test_polymorph_refusal_on_a_placeholder():
    """The ``can_polymorph`` gate (C's polyok + placeholder + genocided
    gate, PLAN-POLYMORPH.md decision 7 -- the old demon/golem
    placeholder is GONE, C wins: a golem IS a poly target) says no for
    the long worm tail (PM_LONG_WORM_TAIL, a placeholder row) and
    writes the refusal line."""
    from core.monst import MONS
    from core.monst_defs import PM_LONG_WORM_TAIL

    mon = make_monster(pos=(8, 4))
    mon.mdata = MONS[PM_LONG_WORM_TAIL]
    mon.mnum = PM_LONG_WORM_TAIL
    w = _wand_world(WandType.POLYMORPH, monsters=[mon])
    ev = use_wand(w, "player", WandType.POLYMORPH, Direction.E, SeqRng(0, 2))
    assert w.actors[mon.id].mnum == PM_LONG_WORM_TAIL  # untouched
    assert any(
        "cannot be polymorphed" in e.text for e in ev if isinstance(e, MessageEvent)
    )


# ------------------------------------------------------------
# the cancellation arm
# ------------------------------------------------------------


def test_cancellation_wand_cancels_the_monster():
    """C: bhitm WAN_CANCELLATION -> cancel_monst (zap.c 335-340,
    H2a): the resist arm (no draw for a dataless monster), the mcan
    write, and NOTHING to the pack -- C's bhitm call (339) passes
    ``self_cancel=FALSE``.  The effect is the ``CancelMonstEvent``
    intent through ``rules.apply_cancel_monst``.  Draws (in order):
    the ``weffects`` A_WIS exercise, the ``_zap_beam`` range (rn1(8,
    6)); the resist lottery draws ONLY for a monster with mdata
    (``resist()``'s mdata-None early return)."""
    mon = make_monster(pos=(8, 4))
    # The hero's wand needs the FINE otyp (C's objects table marks
    # cancellation IMMEDIATE): the fixture's otyp-less wand reads as
    # NODIR and weffects dispatches it to the zapnodir arm (a silent
    # no-op) -- the scratch probe found this.  The monster carries a
    # packed wand: C's bhitm cancel arm (339) passes self_cancel=FALSE,
    # so the pack is NOT cancelled -- the wand survives with its
    # charge (the pin trips if the applier flips that flag).
    w = _wand_world(WandType.CANCELLATION, monsters=[mon])
    w.hero.inventory[0].otyp = int(ObjType.WAN_CANCELLATION)
    packed = Item(id="mwand", otype=ObjectType.WAND, name="wand", spe=5, carrier=mon.id)
    mon.inventory.append(packed)
    w.items["mwand"] = packed
    # Draws: the A_WIS exercise (0), the range (2 -> 6+2 = 8); the
    # goblin fixture carries no mdata, so cancel_monst's resist arm
    # answers False with NO draw (resist()'s mdata-None early return).
    use_wand(w, "player", WandType.CANCELLATION, Direction.E, SeqRng(0, 2))
    assert mon.mcan is True  # the monster arm (C 3211: mdef->mcan = 1)
    assert packed.spe == 5  # self_cancel=FALSE: the pack survives


# ------------------------------------------------------------
# the teleport arm -- the move happens EXACTLY ONCE
# ------------------------------------------------------------


def test_teleport_wand_moves_the_target_once():
    """C: bhitm WAN_TELEPORTATION -> u_teleport_mon.  The move is the
    ``TeleportEvent`` intent (``rules.apply_teleport`` ->
    ``teleport_to_floor``).  The pre-wave bug this ends: the effect
    returned ``teleport_to_floor``'s list and the closing
    ``process_events`` applied its StatusEvent("teleport") a SECOND
    time -- the target moved twice (two ``choice`` draws).  The
    single-preset ``SeqRng`` is the tripwire: a second draw would
    IndexError.  ``SeqRng.choice`` returns the preset VERBATIM, so the
    destination is the preset tile (3, 3)."""
    mon = make_monster(pos=(8, 4))
    w = _wand_world(WandType.TELEPORTATION, monsters=[mon])
    # Wave 204: u_teleport_mon -> rloc -- the reduced walk's range, then
    # rloc's rnd(COLNO - 1) / rn2(ROWNO) pair (presets 2, 1 -> (3, 1)).
    # A second move would spend a second pair (the SeqRng tripwire).
    use_wand(w, "player", WandType.TELEPORTATION, Direction.E, SeqRng(0, 4, 2, 1))
    assert w.actors[mon.id].pos == (3, 1)  # moved exactly once


# ------------------------------------------------------------
# the undead-turning arm
# ------------------------------------------------------------


def test_undead_turning_wand_hurts_the_undead_only():
    """C: bhitm WAN_UNDEAD_TURNING (zap.c 243-262): unturn_dead runs
    FIRST (the carried corpse / egg revival -- empty pack, no draws),
    then the undead arm's rnd(8) rides resist(NOTELL).  The LIVING
    get NO line at all (C prints nothing for a non-undead target) and
    no damage; the old port model's "is unaffected." / "is turned and
    flees!" lines were re-grounded away (the flee call is the named
    skip `SKIP: zap.c 259`).  Draws: the walk's range pair, then the
    rnd(8) -- the resist lottery draws nothing for a dataless monster
    (the flat-stat demo pattern, resist's own guard)."""
    undead = make_monster(pos=(8, 4), is_undead=True, hp=8, max_hp=8)
    w = _wand_world(WandType.UNDEAD_TURNING, monsters=[undead])
    ev = use_wand(w, "player", WandType.UNDEAD_TURNING, Direction.E, SeqRng(0, 2, 5))
    assert w.actors[undead.id].hp == 3  # 8 - rnd(8)=5
    assert not any(
        "turned and flees" in e.text for e in ev if isinstance(e, MessageEvent)
    )

    living = make_monster(pos=(8, 4), hp=8, max_hp=8)
    w2 = _wand_world(WandType.UNDEAD_TURNING, monsters=[living])
    ev2 = use_wand(w2, "player", WandType.UNDEAD_TURNING, Direction.E, SeqRng(0, 2))
    assert w2.actors[living.id].hp == 8  # untouched
    assert not any("unaffected" in e.text for e in ev2 if isinstance(e, MessageEvent))


# ------------------------------------------------------------
# the seen-resistance bookkeeping (monstseesu / monstunseesu)
# ------------------------------------------------------------


def test_zhitu_fire_arm_teaches_a_seeing_monster():
    """C: zhitu's fire arm's seen-resistance bookkeeping -- the
    ``monstseesu(M_SEEN_FIRE)`` learn arm (the dragon that LEARNED the
    hero's fire resistance) and the ``monstunseesu`` forget arm.  Both
    writes are the ``SeenResEvent`` intent (``rules.apply_seen_res``):
    a monster that can see the hero carries the mask after a driven
    ``zhitu`` at a resistant hero, and the forget arm leaves it clear.
    Draws: the fire arm's d(nd,6) -- one die, preset 4 (the resist
    check does NOT precede the roll in C, 4436), then the Wave-223
    fire tail: burnarmor's ``rn2(5)`` preset 1 (torso tier, TRUE) and
    the two ``!rn2(3)`` gates preset 1 each."""
    # the LEARN arm: a fire-resistant hero + a seeing monster
    w = make_world(hero=make_hero(hp=50, intrinsics={Prop.FIRE_RES}))
    mon = make_monster(pos=(8, 4), sleeping=10)
    w.actors[mon.id] = mon
    vision_recalc(w)  # the could-see matrix m_can_see_u reads
    _value, _ev = run_effects(
        w, zhitu(w, bz_m_wand(ZT_FIRE), 1, None, SeqRng(4, 1, 1, 1)), SeqRng()
    )
    assert m_seenres(mon, M_SEEN_FIRE)  # monstseesu wrote through the intent

    # the FORGET arm: a FRESH monster in the same world shape, a hero
    # WITHOUT the resistance (the learn-arm monster must not leak into
    # the second world)
    mon2 = make_monster(pos=(8, 4), sleeping=10)
    w2 = make_world(monsters=[mon2])
    _value, _ev2 = run_effects(
        w2, zhitu(w2, bz_m_wand(ZT_FIRE), 1, None, SeqRng(4, 1, 1, 1)), SeqRng()
    )
    assert not m_seenres(mon2, M_SEEN_FIRE)  # monstunseesu left it clear


def test_teleport_intent_moves_once_at_the_applier():
    """The applier-level pin of the single-move rule: a driven
    ``TeleportEvent`` moves the target once (C: u_teleport_mon -> rloc;
    Wave 204 -- the pre-wave applier was the port's floor-tile pick, and
    the old double-apply moved the target twice)."""
    mon = make_monster(pos=(8, 4))
    w = make_world(monsters=[mon])

    class _DestRng:
        """An rng answering rloc's rnd(COLNO - 1) / rn2(ROWNO) pair
        with 0 (x = 0 + 1 = 1, y = 0 -> the pinned tile (1, 0))."""

        def randint(self, a, b):
            return 0

    def _gen():
        yield [TeleportEvent(target=mon.id, rng=_DestRng())]

    _value, ev = run_effects(w, _gen(), SeqRng())
    assert w.actors[mon.id].pos == (1, 0)
