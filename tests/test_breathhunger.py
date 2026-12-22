"""Wave 94 -- SKIP_AUDIT §1 #4: the `breamm` pet-hunger arm (C:
mthrowu.c 1138-1144).

    /* If this is a pet, it'll get hungry. Minions and
     * spell beings won't hunger */
    if (mtmp->mtame && !mtmp->isminion) {
        struct edog *dog = EDOG(mtmp);

        /* Hunger effects will catch up next move */
        if (dog->hungrytime >= 10)
            dog->hungrytime -= 10;
    }

C's shape the port keeps:

- the arm is a SIBLING of the cooldown block (1138 sits OUTSIDE the
  1131-1134 block, inside the BZ_VALID_ADTYP arm), so it runs on BOTH
  target shapes -- a hero-target and a monster-target breath alike --
  and AFTER the cooldown intents (C's order: cooldown, then hunger);
- the gate is `>= 10` with the `-= 10` INSIDE: a hungrytime below 10
  is left ALONE (the audit table's "floored at 10" shorthand means the
  same end state -- a clamp to 10 would be a different mutation);
- the write rides the `EdogEvent` intent (the Wave-88 hunger intent,
  applied by `core.rules.apply_edog` -- the applier asserts the pet
  extra: C's EDOG cannot be NULL for a tame monster);
- the isminion half is the port's always-false (no minion state).

The arm is DRAW-FREE (C's `EDOG` read is a pointer chase; the two
lotteries belong to the cooldown block above), so every pinned
`SeqRng` budget stays byte-identical -- the wave's reachability proof:
no walk stream moves.

Geometry (the test_breathe.py pattern): the hero is at (6, 4); the
breather stands EAST at (9, 4) (distance 3, straight line, within
BOLT_LIM); `vision_recalc` first (the `m_lined_up` gate reads
`clear_path`).  The gray dragon row's mattk[0] is
Attack(AT_BREA, AD_MAGM, 4, 6) -- AD_MAGM needs no `rn2` roll in
`get_atkdam_type` (only AD_RBRE rolls).
"""

from core.events import EdogEvent
from core.mthrowu import M_ATTK_HIT, breamm, breamu
from core.monst import MONS, PM_GRAY_DRAGON
from core.rules import run_effects
from conftest import SeqRng, make_hero, make_monster, make_world


def _dragon(pos=(9, 4), **kw):
    """A gray dragon (the test_breathe.py helper's shape)."""
    data = MONS[PM_GRAY_DRAGON]
    assert data is not None
    defaults = dict(
        name="Gray dragon",
        hp=15 * 3,
        max_hp=15 * 3,
        ac=data.ac,
        damage=4,
        mdata=data,
    )
    defaults.update(kw)
    return make_monster("gray dragon", pos=pos, **defaults)


def _drive(w, rng, gen):
    return run_effects(w, gen, rng)


def test_pet_dragon_breath_hunger_clock_drops_by_ten():
    """C 1138-1144 hero-target shape: a TAME breather that breathes
    loses 10 from its hunger clock (hungrytime 1050 -> 1040).  The
    draws, in C's order (the test_breathe.py three-squares-away pin's
    budget):

    - the breath gate `rn2(3)` (1117): preset 1 (nonzero -> may
      breathe);
    - the beam range `rn1(7,7)` (dobuzz 4837): preset 0 -> range 7;
    - the hero square's `zap_hit` `rn2(20)` (4723): preset 1 -> HIT;
    - `zhitu`'s magic-missile arm `d(4,6)` (4270): 3,3,3,3 = 12;
    - the cooldown gate `rn2(3)` (1131): preset 2 -> set;
    - `8 + rn2(18)` (1132): preset 5 -> 13.

    The hunger arm draws NOTHING (the empty budget is its tripwire)
    and the EdogEvent intent lands AFTER the cooldown write."""
    w = make_world(hero=make_hero(hp=25))
    d = _dragon(mtame=True, hungrytime=1050)
    w.actors[d.id] = d
    from core.vision import vision_recalc

    vision_recalc(w)
    mattk = d.mdata.mattk[0]
    rng = SeqRng(1, 0, 1, 3, 3, 3, 3, 0, 2, 5)
    result, ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 1  # M_ATTK_HIT
    assert w.hero.hp == 13  # 25 - 12
    assert d.mspec_used == 13  # the cooldown still applies
    assert d.edog is not None and d.edog.hungrytime == 1040  # 1050 - 10
    # the intent rides the stream BEFORE the driver applies it (the
    # driver consumes the batches), so the applied stream carries the
    # APPLIED write, not the intent: the pin is the clock itself.
    assert not [e for e in ev if isinstance(e, EdogEvent)]


def test_pet_dragon_below_ten_hungrytime_is_left_alone():
    """C 1142's `>= 10` gate: a hungrytime below 10 is NOT decremented
    (and NOT clamped to 10 -- C's `-= 10` sits inside the gate).  The
    boundary-adjacent row: hungrytime 9 stays 9.  Same draw budget as
    the drop pin (the arm is draw-free)."""
    w = make_world(hero=make_hero(hp=25))
    d = _dragon(mtame=True, hungrytime=9)
    w.actors[d.id] = d
    from core.vision import vision_recalc

    vision_recalc(w)
    mattk = d.mdata.mattk[0]
    rng = SeqRng(1, 0, 1, 3, 3, 3, 3, 0, 2, 5)
    result, ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 1
    assert d.edog is not None and d.edog.hungrytime == 9  # untouched
    assert not [e for e in ev if isinstance(e, EdogEvent)]


def test_pet_dragon_at_ten_boundary_drops_to_zero():
    """C 1142's `>= 10` BOUNDARY gate (the Wave-93 fixture lesson):
    hungrytime EXACTLY 10 passes the gate and drops to 0 -- a `>` gate
    would leave it at 10 and this pin is the one that turns red."""
    w = make_world(hero=make_hero(hp=25))
    d = _dragon(mtame=True, hungrytime=10)
    w.actors[d.id] = d
    from core.vision import vision_recalc

    vision_recalc(w)
    mattk = d.mdata.mattk[0]
    rng = SeqRng(1, 0, 1, 3, 3, 3, 3, 0, 2, 5)
    result, _ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 1
    assert d.edog is not None and d.edog.hungrytime == 0  # 10 - 10


def test_wild_dragon_breath_no_hunger_arm():
    """C 1138's `mtmp->mtame` gate: a NON-pet breather with an edog
    extra (the fixture carries one -- the gate, not the extra, is the
    test) keeps its hungrytime.  Same draw budget."""
    w = make_world(hero=make_hero(hp=25))
    # the pet-field keyword builds the Edog even without mtame (the
    # conftest routing); the gate -- not the extra -- is the test
    d = _dragon(hungrytime=1050)
    assert d.edog is not None and d.edog.hungrytime == 1050
    w.actors[d.id] = d
    from core.vision import vision_recalc

    vision_recalc(w)
    mattk = d.mdata.mattk[0]
    rng = SeqRng(1, 0, 1, 3, 3, 3, 3, 0, 2, 5)
    result, ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 1
    assert d.edog.hungrytime == 1050  # untouched
    assert not [e for e in ev if isinstance(e, EdogEvent)]


def test_pet_dragon_cooldown_locked_still_hungers():
    """C's arm shape: 1138 is a SIBLING of the cooldown block, so a
    breath that passes the gate (1117) but FAILS the cooldown roll
    (1131) still runs the hunger arm -- the cooldown stays 0 AND the
    clock drops.  Draws: gate 1, range 0, zap_hit 1, d(4,6) 3,3,3,3,
    cooldown gate 0 (zero -> no set).  The hunger arm draws nothing."""
    w = make_world(hero=make_hero(hp=25))
    d = _dragon(mtame=True, hungrytime=1050)
    w.actors[d.id] = d
    from core.vision import vision_recalc

    vision_recalc(w)
    mattk = d.mdata.mattk[0]
    rng = SeqRng(1, 0, 1, 3, 3, 3, 3, 0, 0)
    result, _ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 1  # M_ATTK_HIT -- the breath flew
    assert d.mspec_used == 0  # the cooldown roll failed: no set
    assert d.edog is not None and d.edog.hungrytime == 1040


def test_pet_dragon_monster_target_breath_hungers_too():
    """C 1138's shape on the monster-target arm (Wave 64): the
    cooldown's `!utarget` short-circuit (1131) does NOT gate the
    hunger arm -- a pet breather at ANOTHER monster also loses 10.
    The red naga row's mattk[0] is the bite, [1] the breath; driven
    through the direct breamm call with a monster target."""
    from core.monst_defs import AD_FIRE
    from core.vision import vision_recalc

    w = make_world(hero=make_hero(hp=25))
    d = _dragon(mtame=True, hungrytime=1050)
    w.actors[d.id] = d
    # the target: a goblin TWO squares east (11, 4) -- inside the
    # default 12-wide map (a (12, 4) target is OUT of bounds and the
    # beam never reaches it: it bounces and hits the DRAGON on the way
    # home instead).  The goblin kind carries a POSITIVE instance ac
    # (the conftest row, ac=7; find_mac reads the instance when there
    # is no mdata), so zap_hit spends NO ac_value draw -- the
    # PLAN-ARMOR determinism note
    g = make_monster("goblin", pos=(11, 4), hp=20, max_hp=20)
    w.actors[g.id] = g

    vision_recalc(w)

    # a synthetic fire breath (the dragon's row is AD_MAGM; the arm is
    # type-agnostic -- AD_FIRE keeps the beam damage away from the
    # hunger question)
    class _MAttk:
        aatyp = 0
        adtyp = AD_FIRE
        damn = 0

    mattk = _MAttk()
    # draws, in C's order: the gate rn2(3) = 1 (may breathe), the beam
    # range rn1(7,7) = 0 -> range 7; the walk (10,4) empty, then the
    # goblin at (11,4): zap_hit's rn2(20) = 1 -> `3 - 1 = 2 < 7` ->
    # HIT (the positive ac spends no ac_value draw); the fire effect
    # d(0,6) = ZERO dice (damn 0 -> roll(6, 0) is empty -- C's d(0,6)
    # is 0 too); the Wave-223 fire tail: burnarmor's ``rn2(5)`` preset
    # 1 (torso tier, TRUE on the gearless goblin) and the two
    # ``!rn2(3)`` gates preset 1 each; range -2 -> 3; the walk home:
    # (10,4) empty, then the
    # DRAGON at (9,4) -- dobuzz has NO caster skip (only the hero
    # square does), so the dragon is zap_hit AGAIN: rn2(20) = 1, and
    # its ac -1 DOES draw (`3 - 1 = 2 < ac_value(-1) = 1` -> MISS, the
    # effect never fires -- the miss line is draw-free); range -2 ->
    # 1; (8,4) empty, the loop ends.  The cooldown SHORT-CIRCUITS
    # (!utarget -- no draws)
    rng = SeqRng(1, 0, 1, 1, 1, 1, 1, 1, 1, 1)
    result, ev = _drive(w, rng, breamm(w, d, mattk, rng, mtarg=g))
    assert result == M_ATTK_HIT  # C 1149's tail return
    assert g.hp == 20  # damn 0 -> the fire effect is d(0,6) = 0
    assert d.mspec_used == 0  # the !utarget short-circuit
    assert d.edog is not None and d.edog.hungrytime == 1040
