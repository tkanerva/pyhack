"""PLAN-BREATH phase E -- the breath itself (`breamm` / `breamu`,
C mthrowu.c 1092-1150 / 1274-1278; the `AT_BREA` route in `mattacku`,
C mhitu.c 873-877; the `step` ranged-attack arm).

| port symbol          | C ground truth                              |
|----------------------|---------------------------------------------|
| `breamm` / `breamu`  | mthrowu.c 1092-1150 / 1274-1278            |
| `mattacku` AT_BREA   | mhitu.c 873-877 (the range2 gate)          |
| `step` PHASE FOUR    | monmove.c 962-973 (the ranged-attack arm)  |

The breath decision's order is C's exactly: `m_lined_up` -> `mcan`
(the cough) -> the seen-resistance short-circuit (returns M_ATTK_HIT
WITHOUT breathing -- §6's trap) -> `!mspec_used and rn2(3)` ->
`dobuzz(BZ_M_BREATH(...))` -> `mspec_used = 8 + rn2(18)` (+ `rnd(20)`
for sleep breath at the hero).  The beam's events go through
`process_events` INSIDE `breamm` (decision 5: the breath never rides
`mattacku`'s returned list -- `step` processes that one too).

Geometry: the hero is at (6, 4); the breather stands EAST at (9, 4)
(distance 3 -- straight line, clear path, within BOLT_LIM).  C's walk
steps from the NEXT square (4845), so (8, 4) and (7, 4) are empty and
the hero is the THIRD step.  The `m_lined_up` gate reads
`clear_path`, which needs the vision matrix: every test that expects
the breath to FIRE runs `vision_recalc` first (the test_breath0
pattern -- a bare `make_world` has viz_clear all-False and the gate
fails).

Every SeqRng below carries a comment PER DRAW POSITION (the §6 house
rule).  `SeqRng.rn2`/`randint(a, b)` return presets VERBATIM.
"""

from core.commands import WaitCommand
from core.events import DamageEvent, MessageEvent
from core.mhitu import mattacku
from core.monst import MONS, PM_GRAY_DRAGON
from core.mthrowu import breamu
from core.rules import run_effects
from core.step import step
from conftest import SeqRng, make_hero, make_monster, make_world


def _dragon(pos=(9, 4), **kw):
    """A gray dragon (C: PM_GRAY_DRAGON, monst_data.py -- its mattk
    row is Attack(AT_BREA, AD_MAGM, 4, 6) then the bite / claws).
    Built from the table row's own stats (no MONSTER_STATS kind)."""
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


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _drive(w, rng, gen):
    """Drive an effect-yielding producer (the mhitm generator protocol,
    PLAN-MHITM-PURE.md phase 4): returns (value, applied events)."""
    return run_effects(w, gen, rng)


# ------------------------------------------------------------
# breamm / breamu (C 1092-1150 / 1274-1278)
# ------------------------------------------------------------


def test_dragon_three_squares_away_breathes_fragments():
    """C 1117-1125: lined up, not cancelled, no seen resistance, the
    cooldown free and the rn2(3) NONZERO -> "The Gray dragon breathes
    fragments!" and the beam.  The draws, in C's order:

    - the breath gate `rn2(3)` (1117): preset 1 (nonzero -> may
      breathe);
    - the beam range `rn1(7,7)` = `7 + rnd(7)` (dobuzz 4837): preset 0
      -> range 7 (the hero is the THIRD step, well inside);
    - the hero square's `zap_hit` `rn2(20)` (4723): preset 1 -> the
      hero's uac 5, `3 - 1 = 2 < 5` -> HIT (a positive uac spends no
      `ac_value` draw);
    - `zhitu`'s magic-missile arm `d(4,6)` (4270): four dice, presets
      3,3,3,3 = 12;
    - the arm's `exercise(A_STR, FALSE)` (zap.c 4431, Wave 206): the
      `rn2(19)` preset 0 (0 > STR?  no -> the aexe counter stays put);
    - the cooldown gate `rn2(3)` (1131): preset 2 (nonzero -> set);
    - `8 + rn2(18)` (1132): preset 5 -> 13.

    The breath's events are APPLIED inside breamm (decision 5): the
    hero is at 25 - 12 = 13 hp, and the next turn's cooldown gate
    (mspec_used != 0) produces NO breath (the empty-SeqRng tripwire)."""
    w = make_world(hero=make_hero(hp=25))
    d = _dragon()
    w.actors[d.id] = d
    from core.vision import vision_recalc

    vision_recalc(w)  # the m_lined_up gate reads clear_path
    mattk = d.mdata.mattk[0]  # Attack(AT_BREA, AD_MAGM, 4, 6)
    rng = SeqRng(1, 0, 1, 3, 3, 3, 3, 0, 2, 5)
    result, ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 1  # M_ATTK_HIT
    assert w.hero.hp == 13  # 25 - 12
    assert d.mspec_used == 13  # 8 + 5
    # the driver applied the beam at the yield point: the breath's line
    # rides the applied stream now (phase 4; the old breamm dropped it)
    assert any("breathes" in t for t in _texts(ev))
    # the NEXT turn: the cooldown is not free -> M_ATTK_MISS and the
    # empty SeqRng is the tripwire (no draw on the gate)
    rng = SeqRng()
    result, _ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 0  # M_ATTK_MISS
    assert d.mspec_used == 13  # untouched


def test_cancelled_dragon_coughs_and_returns_miss():
    """C 1099-1108: a cancelled breather COUGHS -- "The Gray dragon
    coughs." (the Deaf / canseemon arms are named skips, the line is
    always spoken) and returns M_ATTK_MISS (C 1108).  NO draw: the
    cough path is draw-free (the empty-SeqRng tripwire)."""
    w = make_world(hero=make_hero())
    d = _dragon(mcan=True)
    w.actors[d.id] = d
    mattk = d.mdata.mattk[0]
    # the cough line is a yielded intent the driver applies (phase 4);
    # the observable state is the return value + no beam + no cooldown
    rng = SeqRng()
    result, ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 0  # M_ATTK_MISS
    assert any("coughs" in t for t in _texts(ev))
    assert w.hero.hp == 25  # untouched
    assert d.mspec_used == 0  # no cooldown was set


def test_seen_resistance_short_circuits_without_breathing():
    """C 1113-1115: the dragon has SEEN the hero resist fragments
    (M_SEEN_MAGR) -- it does not waste the breath, but C returns
    M_ATTK_HIT (the §6 trap: a cancelled attack still counts as the
    monster's action).  NO draw (the empty-SeqRng tripwire): the
    short-circuit precedes the rn2(3)."""
    w = make_world(hero=make_hero())
    d = _dragon()
    d.seen_resistance = 0x0001  # M_SEEN_MAGR
    w.actors[d.id] = d
    mattk = d.mdata.mattk[0]
    rng = SeqRng()
    result, _ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 1  # M_ATTK_HIT
    assert w.hero.hp == 25  # untouched -- no beam
    assert d.mspec_used == 0  # no cooldown


def test_seen_refl_short_circuits_too():
    """C 1113-1115's second arm: the dragon has seen the hero REFLECT
    (M_SEEN_REFL) -- same short-circuit, same M_ATTK_HIT, no draw."""
    w = make_world(hero=make_hero())
    d = _dragon()
    d.seen_resistance = 0x0100  # M_SEEN_REFL
    w.actors[d.id] = d
    mattk = d.mdata.mattk[0]
    rng = SeqRng()
    result, _ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 1  # M_ATTK_HIT
    assert w.hero.hp == 25


def test_cooldown_roll_zero_is_a_miss_and_draws_nothing_else():
    """C 1117 + 1146-1147: the cooldown is free but the rn2(3) is
    ZERO -> M_ATTK_MISS, and NOTHING else draws (the tripwire: the
    preset list carries ONLY the gate die)."""
    w = make_world(hero=make_hero())
    d = _dragon()
    w.actors[d.id] = d
    mattk = d.mdata.mattk[0]
    rng = SeqRng(0)
    result, _ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 0  # M_ATTK_MISS
    assert w.hero.hp == 25
    assert d.mspec_used == 0


def test_sleep_breath_adds_rnd_20_for_a_non_resistant_hero():
    """C 1133-1134: a sleep breath at the hero adds rnd(20) to the
    cooldown UNLESS the hero has Sleep_resistance.  A gray dragon
    breathes fragments (not sleep), so this test drives a sleep
    flavour directly: AD_SLEE's breath, the hero NOT sleep-resistant
    -> mspec_used = 8 + rn2(18) + rnd(20).  Draws: the gate rn2(3)
    (2), the beam range (0 -> range 7), the zap_hit chance (1 = hit),
    the sleep StatusEvent (no draw -- the port's flat 25), the
    cooldown gate (2), 8 + rn2(18) (5), rnd(20) (7) -> total 8+5+7 =
    20."""
    from core.monst_defs import AD_SLEE, Attack, AtkType
    from core.vision import vision_recalc

    w = make_world(hero=make_hero())
    d = _dragon()
    w.actors[d.id] = d
    vision_recalc(w)
    mattk = Attack(AtkType.BREA, AD_SLEE, 4, 25)
    rng = SeqRng(2, 0, 1, 2, 5, 7)
    result, _ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 1
    assert d.mspec_used == 8 + 5 + 7  # 20
    assert w.hero.sleeping > 0  # the sleep breath landed


def test_sleep_breath_no_extra_for_a_resistant_hero():
    """C 1133's `!Sleep_resistance` arm: a sleep-resistant hero takes
    NO extra rnd(20) -- the cooldown stays 8 + rn2(18).  Draws: the
    gate rn2(3) (2), the beam range (0 -> range 7), the zap_hit chance
    (1 = hit); the sleep-resistant hero's zhitu sleep arm draws
    NOTHING (the resistance precedes the duration), then the cooldown
    gate (2) + 8 + rn2(18) (5) -> 13, NO rnd(20)."""
    from core.monst_defs import AD_SLEE, Attack, AtkType
    from core.objects_defs import Prop
    from core.vision import vision_recalc

    w = make_world(hero=make_hero(intrinsics={Prop.SLEEP_RES}))
    d = _dragon()
    w.actors[d.id] = d
    vision_recalc(w)
    mattk = Attack(AtkType.BREA, AD_SLEE, 4, 25)
    rng = SeqRng(2, 0, 1, 2, 5)
    result, _ev = _drive(w, rng, breamu(w, d, mattk, rng))
    assert result == 1
    assert d.mspec_used == 13  # 8 + 5, NO +rnd(20)
    assert w.hero.sleeping == 0  # sleep-resistant


# ------------------------------------------------------------
# the mattacku AT_BREA route (C 873-877)
# ------------------------------------------------------------


def test_mattacku_routes_at_brea_to_breamu_at_range():
    """C: mattacku 873-877: AT_BREA at range2 routes to breamu; at
    melee it is skipped (C: breath is a RANGE attack -- the port's
    range2 gate sends the melee dragon's bite through instead).  The
    dragon at distance 3: the breath's draws run inside breamm (the
    beam's events are applied there, decision 5), so mattacku's
    returned list carries ONLY the melee attacks -- and the bite arm
    at range2 is skipped (no draw).  The breath's own to-hit is the
    beam's zap_hit, not mattacku's rnd(20 + i).

    Draws (inside breamm): the gate rn2(3) (1), the beam range (0 ->
    7), the zap_hit chance (1 = hit), d(4,6) (3,3,3,3 = 12), the
    cooldown gate (2), 8 + rn2(18) (5)."""
    from core.vision import vision_recalc

    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    d = _dragon(pos=(9, 4))
    w.actors[d.id] = d
    vision_recalc(w)
    rng = SeqRng(1, 0, 1, 3, 3, 3, 3, 0, 2, 5)
    _value, ev = _drive(w, rng, mattacku(w, d.id, rng))
    # phase 4: mattacku `yield from`s the breamu generator, so the
    # breath's applied DamageEvent now rides the returned stream
    assert any(isinstance(e, DamageEvent) for e in ev)
    assert w.hero.hp == 88  # 100 - 12
    assert d.mspec_used == 13


def test_mattacku_adjacent_dragon_does_not_breathe():
    """C 874: `if (range2)` -- a dragon ADJACENT to the hero does not
    breathe (it melees).  At distance 1 the breath is skipped and the
    melee arms run: the dragon's row is BREA / BITE 3d8 / CLAW 1d4 /
    CLAW 1d4.  The band is tmp = ac_value(uac) + 10 + mdat.mlevel:
    the hero's computed AC is 5 (ac_value draws NOTHING for a positive
    AC), the dragon's mlevel is 9, so tmp = 5 + 10 + 9 = 24.  Each
    melee arm rolls rnd(20 + i) and hits when tmp > j.  Presets: the
    BITE die 20 (24 > 20 -> HIT) + 3d8 (1,2,3 = 6); the first CLAW die
    20 (HIT) + 1d4 (2); the second CLAW die 20 (HIT) + 1d4 (3).  NO
    breath line, NO beam -- three melee hits, 6 + 2 + 3 = 11."""
    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    d = _dragon(pos=(5, 4))  # adjacent -> NOT range2
    w.actors[d.id] = d
    # per attack: rnd(20+i) then the damage dice
    rng = SeqRng(20, 1, 2, 3, 20, 2, 20, 3)
    _value, ev = _drive(w, rng, mattacku(w, d.id, rng))
    assert not any("breathes" in t for t in _texts(ev))
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert sum(e.amount for e in dmg) == 11  # 6 + 2 + 3


# ------------------------------------------------------------
# the step ranged-attack arm (C monmove.c 962-973)
# ------------------------------------------------------------


def test_step_dragon_at_range_attacks_instead_of_walking():
    """C: monmove.c's PHASE FOUR -- a monster that can see the hero
    and has a ranged attack attacks INSTEAD of walking into melee
    every turn.  A dragon 5 squares away (straight line, clear path):
    the breath fires (the draws run inside breamm) and the monster
    does NOT move.  The hero takes the beam; the dragon's position is
    unchanged.

    Draws (inside breamm): the gate rn2(3) (1), the beam range (0 ->
    7), the zap_hit chance (1 = hit), d(4,6) (3,3,3,3 = 12), the
    cooldown gate (2), 8 + rn2(18) (5)."""
    from core.vision import vision_recalc

    w = make_world(hero=make_hero(pos=(6, 4), hp=100))
    d = _dragon(pos=(11, 4))  # distance 5, straight line
    w.actors[d.id] = d
    vision_recalc(w)  # the dragon must SEE the hero (m_can_see_u)
    # the breath's nine draws, then the dragon's end-of-turn movement
    # ration (Wave 63: its speed-9 row rounds on one rn2(12) draw)
    step(w, WaitCommand(), SeqRng(1, 0, 1, 3, 3, 3, 3, 0, 2, 5, 0))
    assert w.hero.hp == 88  # 100 - 12
    assert d.pos == (11, 4)  # the dragon did NOT walk closer
    assert d.mspec_used == 13
