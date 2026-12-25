"""Wave-275 pins: the mhitm_ad_stun family (uhitm.c 4387-4422).

The three halves of C's ``mhitm_ad_stun``:

- the mhitm half (4410-4421): the stagger-verb ladder
  (``makeplural(stagger(pd, "stagger"))``, C 4415-4416) + the stun
  status + the plain damage -- pinned through the bare
  ``mhitm_adtyping`` dispatch (the test_adarms ``_adtyping`` shape);
- the mhitu half (4403-4409): ``!magr->mcan && !rn2(4)`` stuns the
  hero for the PRE-halving damage and halves the damage -- pinned
  through ``hitmu`` directly (the live hero path; C's order is the
  dice 1187 -> adtyping 1191 -> the AC adjustment 1208);
- the uhitm half (4394-4402) is DEAD in the port (the hero-attack
  side's ``damageum`` is a STUB) -- no pin.

Plus the passivemm AD_STUN arm (mhitm.c 1410-1418 -- the Wave-275
row close): a stunned aggressor wobbles on its own stagger verb and
loses no damage.

Draw note: the mhitu half adds ONE ``rn2(4)`` draw on the AD_STUN
live path ONLY (the disease-substitution stun of getmattk included).
The suite's AD_PHYS pins are unperturbed; the AD_STUN pins here budget
the draw.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import mhitm, rules
from core.adarms import HitmonData, mhitm_adtyping
from core.mhitu import hitmu
from core.events import DamageEvent, MessageEvent, StatusEvent
from core.monst import AD_PHYS, AD_STUN, Attack


def _row(kind: str):
    from core.monst import MONS, PM_NAMES

    return MONS[PM_NAMES.index(kind)]


def _mon(kind: str, pos=(8, 4), **kw):
    ptr = _row(kind)
    name = kw.pop("name", kind.capitalize())
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    if "max_hp" not in kw:
        kw["max_hp"] = kw["hp"]
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", f"{kind.replace(' ', '_')}_0")
    kw.setdefault("lev", 1)
    return make_monster(kind=kind, pos=pos, name=name, mdata=ptr, mnum=ptr.pmidx, **kw)


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(), hero=hero or make_hero(pos=(2, 2)), monsters=monsters
    )
    w.lev = 1
    return w


def _msgs(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _sight(w):
    from core.vision import IN_SIGHT, vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]
    for row in w.vision.could_see:
        for x in range(m.width):
            row[x] |= IN_SIGHT


# ------------------------------------------------------------
# the mhitm half -- the stagger-verb ladder (C 4410-4421)
# ------------------------------------------------------------


def test_ad_stun_mhitm_verb_ladder_floater():
    """C 4415-4416: the line's verb is ``makeplural(stagger(pd,
    "stagger"))`` -- a levitating defender (the floating eye: M1_FLY +
    the floater ladder first) wobbles.  Draw-free (the arm rolls
    nothing)."""
    w = _world(monsters=[_mon("floating eye", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["floating_eye_0"]
    _sight(w)
    mhm = HitmonData(damage=3)
    events: list = []

    def gen():
        yield from mhitm_adtyping(
            w, att, Attack(0, AD_STUN, 1, 6), att, mhm, SeqRng(), events
        )

    rules.run_effects(w, gen(), SeqRng())
    rules.process_events(w, events, SeqRng())
    msgs = _msgs(events)
    assert any("wobble" in m for m in msgs), msgs
    assert mhm.damage == 3  # the plain damage rides (C 4418)


def test_ad_stun_mhitm_default_verb_for_a_walker():
    """A non-categorised monster (the goblin) keeps the default verb
    ("staggers"); the stun status lands on the defender."""
    w = _world(monsters=[_mon("goblin", pos=(7, 4), hp=30, max_hp=30)])
    att = w.actors["goblin_0"]
    _sight(w)
    mhm = HitmonData(damage=3)
    events: list = []

    def gen():
        yield from mhitm_adtyping(
            w, att, Attack(0, AD_STUN, 1, 6), att, mhm, SeqRng(), events
        )

    rules.run_effects(w, gen(), SeqRng())
    rules.process_events(w, events, SeqRng())
    assert any("staggers for a moment." in m for m in _msgs(events))
    assert att.stunned == 1  # C 4417: mdef->mstun = 1


# ------------------------------------------------------------
# the mhitu half (C 4403-4409) through hitmu
# ------------------------------------------------------------


def test_hitmu_ad_stun_stuns_and_halves():
    """C 4406-4408: ``!mcan && !rn2(4)`` -- the hero is stunned for the
    PRE-halving damage (5) and takes HALF of it (2).  The dice are
    1d6 (the VERBATIM preset 5 -> 5); the gate rn2(4) preset 0 (the
    stun fires).  The hero's AC is positive, so no AC draw."""
    w = _world()
    mon = _mon("goblin", pos=(3, 2))
    mattk = Attack(0, AD_STUN, 1, 6)
    events, dmg = hitmu(w, mon.mdata, mon, w.hero, mattk, SeqRng(5, 0))
    assert dmg == 2  # C 4408: the halved damage
    st = [e for e in events if isinstance(e, StatusEvent) and e.effect == "stun"]
    assert len(st) == 1
    assert st[0].duration == 5  # C 4407: the PRE-halving damage
    rules.process_events(w, events, SeqRng(0))
    assert w.hero.stunned == 5


def test_hitmu_ad_stun_no_stun_three_in_four():
    """C 4406: rn2(4) != 0 -- no stun, no halving; the full damage
    rides.  The dice 1d6 (preset 5); the gate preset 2."""
    w = _world()
    mon = _mon("goblin", pos=(3, 2))
    mattk = Attack(0, AD_STUN, 1, 6)
    events, dmg = hitmu(w, mon.mdata, mon, w.hero, mattk, SeqRng(5, 2))
    assert dmg == 5
    assert not any(isinstance(e, StatusEvent) and e.effect == "stun" for e in events)


def test_hitmu_ad_phys_no_stun_draw():
    """The AD_PHYS path draws NO stun gate (the draw is AD_STUN-only) --
    the single die is the whole stream."""
    w = _world()
    mon = _mon("goblin", pos=(3, 2))
    mattk = Attack(0, AD_PHYS, 1, 6)
    _events, dmg = hitmu(w, mon.mdata, mon, w.hero, mattk, SeqRng(5))
    assert dmg == 5


def test_hitmu_ad_stun_cancelled_attacker():
    """C 4406: ``magr->mcan`` -- no stun, no halving, and NO draw
    (C's && short-circuits)."""
    w = _world()
    mon = _mon("goblin", pos=(3, 2))
    mon.mcan = True
    mattk = Attack(0, AD_STUN, 1, 6)
    events, dmg = hitmu(w, mon.mdata, mon, w.hero, mattk, SeqRng(5))
    assert dmg == 5
    assert not any(isinstance(e, StatusEvent) and e.effect == "stun" for e in events)


# ------------------------------------------------------------
# the passivemm AD_STUN arm (mhitm.c 1410-1418, the Wave-275 row close)
# ------------------------------------------------------------


def test_passivemm_ad_stun_wobbles_and_keeps_damage():
    """C 1410-1418: the passive's AD_STUN arm stuns the aggressor
    (the port's stunned counter) and zeroes tmp.  The yellow mold's
    passive slot is AT_NONE/AD_STUN 0/4 (mlevel 1) -- the dice are
    d(mlevel+1=2, 4) (two draws), the rn2(3) gate preset 1 (NONZERO --
    the arms run)."""
    w = _world(monsters=[_mon("yellow mold", pos=(7, 4), hp=30, max_hp=30)])
    mold = w.actors["yellow_mold_0"]
    _sight(w)
    events: list = []

    def gen():
        yield from mhitm._passivemm(
            w, mold, mold, True, 0, None, SeqRng(2, 2, 1), events
        )

    # _passivemm FLUSHES its scratch (the list empties), so the lines
    # ride run_effects' applied stream
    _res, applied = rules.run_effects(w, gen(), SeqRng())
    rules.process_events(w, events, SeqRng())
    # the mold is a limbless FUNGUS -> the "pulsate" stagger verb; the
    # pin is the STUN WRITE + the no-damage
    assert mold.stunned == 1  # C 1412
    assert any("pulsate" in m for m in _msgs(applied)), _msgs(applied)
    assert not any(isinstance(e, DamageEvent) and e.amount > 0 for e in applied)


def test_passivemm_ad_stun_already_stunned_silent():
    """C 1411: ``!magr->mstun`` -- an already-stunned aggressor gets no
    second line (the stagger state latches)."""
    w = _world(monsters=[_mon("yellow mold", pos=(7, 4), hp=30, max_hp=30)])
    mold = w.actors["yellow_mold_0"]
    mold.stunned = 2
    _sight(w)
    events: list = []

    def gen():
        yield from mhitm._passivemm(
            w, mold, mold, True, 0, None, SeqRng(2, 2, 1), events
        )

    _res, applied = rules.run_effects(w, gen(), SeqRng())
    rules.process_events(w, events, SeqRng())
    assert not any("wobble" in m or "pulsate" in m for m in _msgs(applied))
    assert mold.stunned == 2  # untouched (apply_stun's max() keeps 2)
