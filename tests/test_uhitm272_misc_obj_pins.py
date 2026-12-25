"""Wave-272 pins: the five ``_hmon_hitmon_misc_obj`` per-object arms.

Ground truth (../NetHack): src/uhitm.c hmon_hitmon_misc_obj's
per-object arms -- the MIRROR shatter (1130-1141: ``breaktest`` ->
the bad-luck line, ``change_luck(-2)``, ``useup(obj)`` and the
nominal 1 damage under the arm's own hit line), the petrifying
CORPSE touch (1151-1176: ``touch_petrifies`` -> ``minstapetrify``,
the ``DEADMONSTER`` early return), the garlic arm (1259-1264:
undead target flees via ``monflee(d(2,4))``), the CREAM_PIE /
BLINDING_VENOM arm (1265-1318: wake, the blind lottery
``rnd(25) + 20``, ``setmangry``, ``useup``, dmg 0) and the ACID_VENOM
arm (1319-1340: the acid-resist shrug, else ``dmgval``).

The two fidelity fixes this wave made against the previous draft
(C wins): the mirror's ``useup`` (NOT ``useupall`` -- C 1134
decrements a stacked mirror) and the pie's stacked-melee
``An(singular(obj))`` article (C 1283-1284).

The camera (1142-1150) and egg (1186-1258) arms stay ledger rows
(the ``hero-weapon`` token).

Draw notes: the port's ``_rnd`` / ``_dice`` / ``dmgval`` read
``randint`` through the runtime rng, and the blind duration is ONE
``rnd(25)`` draw (``TracingRng`` records the (1, 25) width -- the
SeqRng returns the preset verbatim, so the WIDTH is the observable);
the ``setmangry`` peacefuls-respond walk adds NO draw for a
non-peaceful target's early return.  The pipeline is driven through
the real ``_hmon_hitmon`` generator (the test_poison260 ``_drive``
shape), so the ``exercise`` roll and the unconditional ``rn2(25)``
flee roll of the caller are NOT in the budget.
"""

from core.events import DamageEvent, MessageEvent, StatusEvent
from core.monst import MONS
from core.monst_defs import (
    PM_COCKATRICE,
    PM_GELATINOUS_CUBE,
    PM_GOBLIN,
    PM_HUMAN_ZOMBIE,
)
from core.objects_enum import ObjType
from core.rules import run_effects
from core.types import Item, Monster, ObjectType
from core.uhitm import HMON_MELEE, HMON_THROWN, _hmon_hitmon
from conftest import make_hero, make_world


class TracingRng:
    """The Wave-263 tracer: records every ``(a, b)`` draw width next to
    the verbatim preset (the blind lottery's width is the observable)."""

    def __init__(self, *values):
        self._values = list(values)
        self.calls: list = []

    def randint(self, a, b):
        self.calls.append((a, b))
        return self._values.pop(0) if self._values else 0

    def choice(self, seq):
        return self._values.pop(0)


def _typed(pm: int, pos=(7, 4), hp=40) -> Monster:
    """A monster wired to its species row (the test_uhitm _typed)."""
    data = MONS[pm]
    assert data is not None
    return Monster(
        id=f"mon_{pm}",
        name=data.pmnames[2],
        pos=pos,
        hp=hp,
        max_hp=hp,
        ac=data.ac,
        mdata=data,
    )


def _sight(w):
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _item(id_: str, otyp: ObjType, name: str, **kw) -> Item:
    """A hand-built item with its real fine identity (the test_poison260
    _arrow shape: the otyp picks the OBJECTS row, the oclass is the
    row's class -- the VENOM class for the venom rows)."""
    from core.objects import OBJECTS

    row = OBJECTS[otyp.value]
    return Item(
        id=id_,
        otype=ObjectType.FOOD,
        name=name,
        otyp=otyp.value,
        oclass=int(row.oclass),
        **kw,
    )


def _setup(obj, pm=PM_GOBLIN, hp=40):
    hero = make_hero()
    w = make_world(hero=hero)
    w.items[obj.id] = obj
    g = _typed(pm, hp=hp)
    w.actors[g.id] = g
    _sight(w)
    return w, hero, g


def _drive(w, hero, mon, obj, thrown, rng):
    """Run the real hmon_hitmon pipeline through the choke points (the
    test_poison260 _drive shape -- minus the to-hit roll)."""
    events = []
    gen = _hmon_hitmon(w, hero, mon, obj, thrown, 5, 0, rng, events)
    _value, applied = run_effects(w, gen, rng)
    return applied


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# the mirror (C: uhitm.c 1130-1141)
# ------------------------------------------------------------


def test_mirror_shatters_bad_luck_and_nominal_damage():
    """C 1130-1141: the glass mirror shatters (breaktest: a TOOL of
    GLASS material outside GEM breaks on a 1-in-6 roll -- preset 0),
    the bad-luck line lands, ``change_luck(-2)`` runs, the mirror is
    ``useup``'d (C 1134: useup, NOT useupall -- the fidelity fix) and
    the hit is spoken by the arm's own line (hittxt) with a nominal 1
    damage -> hp 40 - 1 = 39.

    Draws: NONE in the arm (the breaktest lottery lives in the caller's
    throw machinery, not here).
    """
    mirror = _item("mir_0", ObjType.MIRROR, "mirror")
    w, hero, g = _setup(mirror)
    rng = TracingRng()
    ev = _drive(w, hero, g, mirror, HMON_MELEE, rng)
    texts = _texts(ev)
    # the port renders the stored name (the no-world cxname variant --
    # the documented divergence class)
    assert "You break mirror.  That's bad luck!" in texts
    # the arm's own hit line (hittxt suppresses the ordinary "You hit"
    # line -- the mirror is spoken by the shatter sentence), nominal 1
    # damage -> hp 40 - 1 = 39
    assert not any(t.startswith("⚔️ You hit") for t in texts)
    assert g.hp == 39
    # the mirror went away (useup on a lone item deletes it)
    assert mirror.id not in w.items
    # no draws in the arm
    assert rng.calls == []


def test_stacked_mirror_decrements_not_whole_stack():
    """The Wave-272 fidelity fix (C wins): C 1134 is ``useup(obj)`` --
    a STACKED mirror (quan 2) decrements to 1 and STAYS; the previous
    draft's ``useupall`` would have consumed the whole stack.  The
    mutation check for this fix needs the stacked fixture (a lone item
    masks useup vs useupall)."""
    mirror = _item("mir_1", ObjType.MIRROR, "mirror", quan=2)
    w, hero, g = _setup(mirror)
    _drive(w, hero, g, mirror, HMON_MELEE, TracingRng())
    # the stack decremented (C's useup) and survived
    assert mirror.quan == 1
    assert mirror.id in w.items
    assert g.hp == 39


# ------------------------------------------------------------
# the petrifying corpse (C: uhitm.c 1151-1176)
# ------------------------------------------------------------


def test_cockatrice_corpse_petrefies_the_target():
    """C 1151-1166: a cockatrice corpse's touch petrifies -- the arm's
    own hit line first (``corpse_xname``'s stored name), then
    ``minstapetrify(mon, TRUE)``: the slowing-down line (the -3
    intrinsic speed drop, no draw), "The goblin turns to stone." and
    the forced-kill DamageEvent (amount = hp); the DEADMONSTER read
    (C 1165-1166) then returns early -- NO damage recalc, NO ordinary
    hit line, NO flee roll.

    Draws: NONE.
    """
    corpse = _item(
        "corp_0", ObjType.CORPSE, "cockatrice corpse", corpsenm=PM_COCKATRICE
    )
    w, hero, g = _setup(corpse)
    rng = TracingRng()
    ev = _drive(w, hero, g, corpse, HMON_MELEE, rng)
    texts = _texts(ev)
    assert "You hit the goblin with a cockatrice corpse." in texts
    assert "The goblin is slowing down." in texts
    assert "The goblin turns to stone." in texts
    # the forced kill (minstapetrify's byplayer arm) and the death
    assert not g.alive
    kills = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(kills) == 1
    assert kills[0].amount == 40
    # no ordinary "You hit" line (hittxt) and no draws
    assert not any(t.startswith("⚔️ You hit") for t in texts)
    assert rng.calls == []


def test_non_petrifying_corpse_is_plain_blunt_damage():
    """C 1167-1176 (the non-touch_petrifies fall-through): the corpse
    hits for its monster's size + 1 -- a goblin corpse (msize SMALL)
    lands ``(size + 1) + 1`` nominal under the ordinary hit line, hp
    40 - 2 = 38.  No petrification, no draws."""
    corpse = _item("corp_1", ObjType.CORPSE, "goblin corpse", corpsenm=PM_GOBLIN)
    w, hero, g = _setup(corpse)
    rng = TracingRng()
    ev = _drive(w, hero, g, corpse, HMON_MELEE, rng)
    texts = _texts(ev)
    assert "⚔️ You hit the goblin." in texts
    assert g.hp == 38
    assert g.alive
    assert rng.calls == []


def test_stone_resistant_target_shrugs_the_corpse():
    """C 1162-1163's negative gate: a stone-resistant target -- the
    ``minstapetrify`` early return no-ops (no stone line, no kill),
    and the arm falls through with dmg 1 under the arm's own hit line
    (hittxt is set at C 1154 BEFORE the gate).  The mutation check for
    the ``resists_ston`` gate needs this fixture: with the gate
    neutered, the petrified-kill path would run ``minstapetrify``'s
    forced kill (hp -> 0) and the DEADMONSTER early return would skip
    the damage -- the pin's hp 39 (the pipeline floor of dmg 1) and
    the alive flag expose it.

    The fixture is a stone-resistant, MELEE-vulnerable zombie (the
    gelatinous cube would MASK the mutation: its MR_STONE also makes
    ``apply_damage``'s resists() eat the MELEE damage -- a masked
    mutation is a fact, recorded here).
    """
    import dataclasses

    from core.monst_defs import MR, PM_KOBOLD_ZOMBIE

    corpse = _item(
        "corp_2", ObjType.CORPSE, "cockatrice corpse", corpsenm=PM_COCKATRICE
    )
    hero = make_hero()
    w = make_world(hero=hero)
    w.items[corpse.id] = corpse
    row = MONS[PM_KOBOLD_ZOMBIE]
    assert row is not None
    resistant = dataclasses.replace(row, mresists=row.mresists | MR.STONE)
    g = Monster(
        id="mon_stone",
        name=resistant.pmnames[2],
        pos=(7, 4),
        hp=40,
        max_hp=40,
        ac=resistant.ac,
        mdata=resistant,
    )
    w.actors[g.id] = g
    _sight(w)
    rng = TracingRng()
    ev = _drive(w, hero, g, corpse, HMON_MELEE, rng)
    texts = _texts(ev)
    # no petrification at all
    assert not any("stone" in t for t in texts)
    assert g.alive
    # the arm's own hit line (hittxt is set before the gate) + the
    # nominal 1 damage -> hp 39 (NOT the forced kill's 40)
    assert "You hit the kobold zombie with a cockatrice corpse." in texts
    assert g.hp == 39


# ------------------------------------------------------------
# the garlic (C: uhitm.c 1259-1264)
# ------------------------------------------------------------


def test_garlic_undead_flees():
    """C 1259-1264: an undead target smells the garlic and flees --
    ``monflee(d(2,4))``'s TWO 1d4 draws (both preset 0 -> fleetime 0,
    so mfleetim zeroes) set ``mflee``; the hit is the nominal 1
    damage (hp 40 - 1 = 39).

    Draws: two ``(1, 4)`` widths (d(2,4)).
    """
    garlic = _item("gar_0", ObjType.CLOVE_OF_GARLIC, "clove of garlic")
    w, hero, g = _setup(garlic, pm=PM_HUMAN_ZOMBIE)
    rng = TracingRng(0, 0)
    _drive(w, hero, g, garlic, HMON_MELEE, rng)
    assert rng.calls == [(1, 4), (1, 4)]
    assert g.mflee == 1
    assert g.hp == 39


def test_garlic_living_target_is_unaffected():
    """C 1259-1264's negative gate: a living (non-undead) target does
    NOT flee -- no draws, no mflee, the nominal 1 damage."""
    garlic = _item("gar_1", ObjType.CLOVE_OF_GARLIC, "clove of garlic")
    w, hero, g = _setup(garlic)
    rng = TracingRng()
    _drive(w, hero, g, garlic, HMON_MELEE, rng)
    assert rng.calls == []
    assert g.mflee == 0
    assert g.hp == 39


# ------------------------------------------------------------
# the cream pie / blinding venom (C: uhitm.c 1265-1318)
# ------------------------------------------------------------


def test_cream_pie_blinds_and_goes():
    """C 1265-1318: a stacked melee pie (quan 2) splats -- the target
    is woken, the pie "splashes over the goblin's face" (the haseyes
    FACE suffix; the stacked-melee ``An(singular)`` article arm, C
    1283-1284), ``setmangry`` runs (a non-peaceful goblin returns
    early -- no walk draws), the blind lottery ``rnd(25) + 20`` is ONE
    ``(1, 25)``-width draw (preset 0 -> 20), the StatusEvent carries
    it, the pie is ``useup``'d and the final damage is 0 (hp stays
    40).

    Draws: ONE ``(1, 25)`` (the blindinc roll).
    """
    pie = _item("pie_0", ObjType.CREAM_PIE, "cream pie", quan=2)
    w, hero, g = _setup(pie)
    rng = TracingRng(0)
    ev = _drive(w, hero, g, pie, HMON_MELEE, rng)
    texts = _texts(ev)
    assert "a cream pie splashes over the goblin's face!" in texts
    assert rng.calls == [(1, 25)]
    st = [e for e in ev if isinstance(e, StatusEvent) and e.effect == "blind"]
    assert len(st) == 1
    assert st[0].duration == 20
    assert g.hp == 40
    # C 1305-1310: a melee (not thrown) useup DECREMENT -- the stack
    # keeps one pie (quan 2 -> 1); the whole-stack obfree is C's
    # THROWN shape, and this fixture is melee
    assert pie.quan == 1
    assert pie.id in w.items


def test_blinding_venom_blinds():
    """C 1265-1318's venom half (thrown): "The venom blinds the
    goblin!" (the port drops C's " further" tail -- equivalent under
    the outer ``!is_blind`` gate), one ``(1, 25)`` blind roll, the
    venom goes, dmg 0."""
    venom = _item("bv_0", ObjType.BLINDING_VENOM, "blinding venom")
    w, hero, g = _setup(venom)
    rng = TracingRng(3)
    ev = _drive(w, hero, g, venom, HMON_THROWN, rng)
    texts = _texts(ev)
    assert "The venom blinds the goblin!" in texts
    assert rng.calls == [(1, 25)]
    st = [e for e in ev if isinstance(e, StatusEvent) and e.effect == "blind"]
    assert st and st[0].duration == 23  # rnd(25) preset 3 + 20
    assert g.hp == 40
    assert venom.id not in w.items


# ------------------------------------------------------------
# the acid venom (C: uhitm.c 1319-1340)
# ------------------------------------------------------------


def test_acid_venom_burns_non_resistant():
    """C 1319-1340: a goblin does not resist acid -- "Your venom burns
    the goblin!" and ``dmgval``: the acid venom's wsdam 6 die PLUS its
    ``_DMG_EXTRA_SMALL`` rnd(6) extra (the port's table mirrors C's
    per-type extra-damage note) -- TWO ``(1, 6)`` draws, both preset 0
    -> dmg 0.  The arm's ``get_dmg_bonus = FALSE`` kills the
    pipeline's nominal-1 lift, so dmg 0 lands NO DamageEvent (hp stays
    40); the venom goes (C 1330-1331: the THROWN obfree path -- the
    port's useup on a lone item IS the whole useupall / delobj shape).

    Draws: TWO ``(1, 6)`` widths (dmgval's wsdam roll and its rnd(6)
    extra -- both preset 0).
    """
    venom = _item("av_0", ObjType.ACID_VENOM, "acid venom")
    w, hero, g = _setup(venom)
    rng = TracingRng(0, 0)
    ev = _drive(w, hero, g, venom, HMON_THROWN, rng)
    texts = _texts(ev)
    assert "Your venom burns the goblin!" in texts
    # TWO (1, 6): dmgval's wsdam 6 roll + its rnd(6) extra (preset 0
    # -> 0 each); the arm's get_dmg_bonus = FALSE kills the pipeline's
    # nominal-1 lift, so dmg 0 lands NO DamageEvent (hp stays 40)
    assert rng.calls == [(1, 6), (1, 6)]
    assert g.hp == 40
    # C 1330-1331: a THROWN venom takes the obfree path (the port's
    # useup on a lone item IS the whole useupall / delobj shape)
    assert venom.id not in w.items


def test_acid_venom_harmless_to_resistant():
    """C 1319-1340's resist arm: the acid-resistant gelatinous cube
    shrugs the venom off -- "harmlessly.", NO dmgval draw, the venom
    goes, dmg 0 -> the pipeline floor lifts it to 1 -> hp 39."""
    venom = _item("av_1", ObjType.ACID_VENOM, "acid venom")
    w, hero, g = _setup(venom, pm=PM_GELATINOUS_CUBE)
    rng = TracingRng()
    ev = _drive(w, hero, g, venom, HMON_THROWN, rng)
    texts = _texts(ev)
    assert "Your venom hits the gelatinous cube harmlessly." in texts
    # dmgval never ran (no draw) and the nominal-1 lift is dead ->
    # dmg 0, no DamageEvent, hp stays 40
    assert rng.calls == []
    assert g.hp == 40
    assert venom.id not in w.items
