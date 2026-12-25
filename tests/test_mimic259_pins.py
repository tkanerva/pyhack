"""Wave 259 pins -- the mimic-reveal queue (the seemimic arms across
mthrowu / mhitm / kick / uhitm).

C ground truth:

- mthrowu.c 335 / 351 / 380-381 (ohitmon): ``ismimic`` gates the miss
  line; the damage arm's ``seemimic`` head un-mimics the target;
- mhitm.c 40-72 (pre_mm_attack): the per-attack un-hide / un-mimic
  head (hitmm 657, missmm 81); mhitm.c 746-748 (gazemm's own head);
  mhitm.c 208-215 (mdisplacem's seemimic arm + finish_meating);
- dokick.c 65-66 (kickdmg's seemimic) + 162-175 (kick_monster's
  reveal head: seemimic + the mundetected clear + the "is %s here."
  line);
- uhitm.c 6200-6276 (that_is_a_mimic) + 6281-6297
  (stumble_onto_mimic) + 254-266 (attack_checks' stumble head --
  the port's ``_hitum`` pre-roll position).

Draw budgets: every path below is DRAW-FREE except the kick pins'
encumbrance lottery (the ``_encumbrance_clumsy`` no-damage die --
preset 1 = a loss, the kick proceeds; the empty-SeqRng tripwire
guards the rest) and the mthrowu flight's own rolls (budgeted per
pin, the test_mthrowu discipline).
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core.events import MessageEvent
from core.kick import kick_monster
from core.mhitm import mattackm, mdisplacem
from core.monst import MONS, PM_NAMES
from core.monst_defs import MapAppearance
from core.rules import run_effects
from core.types import Monster
from core.uhitm import stumble_onto_mimic, that_is_a_mimic, uhitm


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """The Wave-258 ``_mon`` shape (a real PerMonst row)."""
    ptr = _row(kind)
    name = kw.pop("name", kind.capitalize())
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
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
    hv = w.vision
    for row in hv.could_see:
        for x in range(m.width):
            row[x] |= IN_SIGHT


def _disguised(kind: str, pos=(8, 4), ap=MapAppearance.M_AP_FURNITURE, **kw) -> Monster:
    """A disguised monster (the mimic's disguise state set)."""
    mon = _mon(kind, pos=pos, **kw)
    mon.m_ap_type = int(ap)
    mon.mappearance = 3
    return mon


def _drive(w, rng, gen):
    """Drive an effect-yielding producer (the run_effects shape)."""
    return run_effects(w, gen, rng)


def _drive_kick(w, rng, gen):
    """Drive a kick producer the way ``step`` does (the Wave-249
    discipline): the generator's RETURN value carries the non-yielded
    tail (the anger / reveal / kick lines), so the pump collects BOTH
    the applied batches AND the return value."""
    from core.rules import process_events

    out = gen
    collected = []
    try:
        batch = next(out)
        while True:
            collected += process_events(w, batch, rng)
            batch = out.send([])
    except StopIteration as stop:
        tail = list(stop.value or [])
        if tail:
            collected += process_events(w, tail, rng)
    return collected


# ------------------------------------------------------------
# mthrowu ohitmon (C mthrowu.c 335 / 351 / 380-381)
# ------------------------------------------------------------


def test_ohitmon_miss_line_is_gated_on_the_disguise():
    """C 351: a disguised target does NOT get the miss line (the
    missile still drops at its square).  The to-hit die (preset 20,
    above the band of 15) misses; the landing's mulch roll (0)
    leaves the dagger on the floor."""
    from core.mthrowu import ohitmon

    w = _world()
    goblin = _mon("goblin", pos=(6, 4), name="Goblin")
    w.actors[goblin.id] = goblin
    orc = _disguised("orc", pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    dagger = _dagger(w, goblin)
    # draws: ohitmon rnd(20) (20 = the miss), the landing's mulch rn2(3) (0)
    rng = SeqRng(20, 0)
    _res, ev = _drive(w, rng, ohitmon(w, orc, dagger, 3, goblin, rng))
    assert not any("misses" in t for t in _msgs(ev)), _msgs(ev)
    # the flight CONTINUES (a miss with range left returns 0 -- the
    # missile does not drop at the monster's square); the observable
    # is the silent miss, not the landing


def test_ohitmon_hit_unmimics_the_target():
    """C 380-381: the damage arm's seemimic head -- the disguise is
    cleared BEFORE the wake.  The to-hit die (10) hits; dmgval rnd(4)
    (3); the mulch roll (0)."""
    from core.mthrowu import ohitmon

    w = _world()
    goblin = _mon("goblin", pos=(6, 4), name="Goblin")
    w.actors[goblin.id] = goblin
    orc = _disguised("orc", pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    dagger = _dagger(w, goblin)
    rng = SeqRng(10, 3, 0)
    _res, ev = _drive(w, rng, ohitmon(w, orc, dagger, 3, goblin, rng))
    assert orc.m_ap_type == int(MapAppearance.M_AP_NOTHING)
    assert orc.mappearance == 0
    assert any("hits" in t for t in _msgs(ev)), _msgs(ev)


def _dagger(w, goblin):
    from core.objects_enum import ObjType
    from core.types import Item, ObjectType

    o = _OBJECTS_ROW(ObjType.DAGGER)
    dagger = Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name=o.name,
        otyp=ObjType.DAGGER.value,
        oclass=int(o.oclass),
        quan=1,
        owt=o.weight,
    )
    w.items[dagger.id] = dagger
    goblin.inventory.append(dagger)
    return dagger


def _OBJECTS_ROW(otyp):
    from core.objects import OBJECTS

    return OBJECTS[otyp.value]


# ------------------------------------------------------------
# mhitm pre_mm_attack / gazemm / mdisplacem
# ------------------------------------------------------------


def test_mattackm_hit_unmimics_a_disguised_defender():
    """C 657: hitmm's pre_mm_attack head -- a disguised defender is
    un-mimicked by the attack (the state clear is the observable)."""
    w = _world()
    attacker = _mon("orc", pos=(7, 4), name="Orc")
    defender = _disguised("goblin", pos=(8, 4), name="Goblin")
    w.actors[attacker.id] = attacker
    w.actors[defender.id] = defender
    _sight(w)
    # draws: the melee dieroll rnd(20) (0 = the hit), mdamagem's dmgval
    # die (0), the unconditional grow_up tail's victim die rnd(m_lev+1)
    # (0 -- the defender SURVIVES at 8 hp, so the AGR_DIED growth-death
    # arm is NOT taken and no further die is spent)
    rng = SeqRng(0, 0, 0)
    _res, ev = _drive(w, rng, mattackm(w, attacker, defender, rng))
    assert defender.m_ap_type == int(MapAppearance.M_AP_NOTHING)


def test_mattackm_miss_unmimics_a_disguised_defender():
    """C 81: missmm's pre_mm_attack head -- the miss ALSO un-mimics
    (the formerly concealed monster is now in action)."""
    w = _world()
    attacker = _mon("orc", pos=(7, 4), name="Orc")
    defender = _disguised("goblin", pos=(8, 4), name="Goblin")
    w.actors[attacker.id] = attacker
    w.actors[defender.id] = defender
    _sight(w)
    # draws: the melee dieroll rnd(20) (20 = the miss; the band is
    # find_mac + m_lev = 7 + 3 = 10, so 20 misses)
    rng = SeqRng(20)
    _res, ev = _drive(w, rng, mattackm(w, attacker, defender, rng))
    assert defender.m_ap_type == int(MapAppearance.M_AP_NOTHING)
    assert any("misses" in t for t in _msgs(ev)), _msgs(ev)


def test_mdisplacem_unmimics_and_ends_the_meal():
    """C 210-211 + 215: the displacement un-mimics the defender and
    ends its meal (finish_meating)."""
    w = _world()
    attacker = _mon("orc", pos=(7, 4), name="Orc")
    defender = _disguised("goblin", pos=(8, 4), name="Goblin", meating=3)
    w.actors[attacker.id] = attacker
    w.actors[defender.id] = defender
    _sight(w)
    # draws: the 1-in-7 failure coin rn2(7) (1 = not zero, the
    # displacement proceeds)
    rng = SeqRng(1)
    _res, ev = _drive(w, rng, mdisplacem(w, attacker, defender, False, rng))
    assert defender.m_ap_type == int(MapAppearance.M_AP_NOTHING)
    assert defender.meating == 0


def test_mdisplacem_unmimics_a_mimic_defender():
    """C 210-211 over a MIMIC defender: ``finish_meating``'s reset is
    gated on ``mlet != S_MIMIC`` (dogmove.py), so a mimic defender's
    disguise is cleared ONLY by the seemimic arm -- this is the pin
    that catches a neutered seemimic (the non-mimic defender above is
    MASKED: finish_meating clears its disguise too)."""
    w = _world()
    attacker = _mon("orc", pos=(7, 4), name="Orc")
    defender = _disguised(
        "small mimic", pos=(8, 4), name="Mimic", meating=3
    )  # an S_MIMIC row carries the disguise
    w.actors[attacker.id] = attacker
    w.actors[defender.id] = defender
    _sight(w)
    rng = SeqRng(1)  # the 1-in-7 failure coin (1 = proceed)
    _res, ev = _drive(w, rng, mdisplacem(w, attacker, defender, False, rng))
    assert defender.m_ap_type == int(MapAppearance.M_AP_NOTHING), _msgs(ev)
    assert defender.meating == 0


# ------------------------------------------------------------
# kick (C dokick.c 65-66 + 162-175)
# ------------------------------------------------------------


def test_kick_monster_reveals_a_disguised_target():
    """C 162-175: the reveal head -- a disguised target is un-mimicked
    and the "There is an Orc here." line rides (the port's can_see
    stand-in: the hero sees it, so the named arm reads)."""
    w = _world(hero=make_hero(pos=(6, 4)))
    orc = _disguised("orc", pos=(7, 4), name="Orc")
    w.actors[orc.id] = orc
    _sight(w)
    # draws: the encumbrance no-damage lottery (preset 1 = a loss, the
    # kick proceeds), kickdmg's rnd(2) (1), the block coin rn2(4)
    # (1 = no block)
    # draws: the encumbrance no-damage lottery (preset 1 = a loss, the
    # kick proceeds), kickdmg's rnd(2) (1), the exercise A_DEX gain
    # coin rn2(19) (0)
    rng = SeqRng(1, 1, 0)
    ev = _drive_kick(w, rng, kick_monster(w, orc, rng))
    assert orc.m_ap_type == int(MapAppearance.M_AP_NOTHING)
    assert orc.mundetected is False
    msgs = _msgs(ev)
    assert any("There is an Orc here." in t for t in msgs), msgs
    assert any("You kick the Orc." in t for t in msgs), msgs


def test_kick_monster_reveals_a_hidden_target():
    """C 164-175: a merely-hidden (mundetected) target is un-hidden
    and gets the same reveal line (no disguise to clear)."""
    w = _world(hero=make_hero(pos=(6, 4)))
    orc = _mon("orc", pos=(7, 4), name="Orc", mundetected=True)
    w.actors[orc.id] = orc
    _sight(w)
    # draws: the encumbrance no-damage lottery (preset 1 = a loss),
    # kickdmg's rnd(2) (1), the exercise A_DEX gain coin rn2(19) (0)
    rng = SeqRng(1, 1, 0)
    ev = _drive_kick(w, rng, kick_monster(w, orc, rng))
    assert orc.mundetected is False
    msgs = _msgs(ev)
    assert any("There is an Orc here." in t for t in msgs), msgs


def test_kickdmg_unmimics_a_disguised_target():
    """C 65-66: kickdmg's own seemimic head -- a direct kickdmg call
    on a disguised target clears the disguise (the kick_monster head
    is the command-level reveal; this is the damage-arm one)."""
    from core.kick import kickdmg

    w = _world(hero=make_hero(pos=(6, 4)))
    orc = _disguised("orc", pos=(7, 4), name="Orc")
    w.actors[orc.id] = orc
    _sight(w)
    # draws: kickdmg's rnd(2) (1), then the exercise A_DEX gain coin
    # rn2(19) (0)
    rng = SeqRng(1, 0)
    _res, ev = _drive(w, rng, kickdmg(w, orc, rng))
    assert orc.m_ap_type == int(MapAppearance.M_AP_NOTHING)


# ------------------------------------------------------------
# uhitm that_is_a_mimic / stumble_onto_mimic / the _hitum head
# ------------------------------------------------------------


def test_that_is_a_mimic_reveals_and_unmimics():
    """C 6200-6276: the reveal line ("Wait!  That's an Orc!") and the
    seemimic tail clear the disguise."""
    w = _world()
    orc = _disguised("orc", pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    _sight(w)
    ev = []
    that_is_a_mimic(w, orc, ev, reveal=True)
    assert _msgs(ev) == ["Wait!  That's an Orc!"], _msgs(ev)
    assert orc.m_ap_type == int(MapAppearance.M_AP_NOTHING)


def test_that_is_a_mimic_omit_wait_drops_the_prefix():
    """C's MIM_OMIT_WAIT: the "Wait!  " prefix is dropped."""
    w = _world()
    orc = _disguised("orc", pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    _sight(w)
    ev = []
    that_is_a_mimic(w, orc, ev, reveal=False, omit_wait=True)
    assert _msgs(ev) == ["That's an Orc!"], _msgs(ev)
    # reveal=False: the disguise STANDS
    assert orc.m_ap_type == int(MapAppearance.M_AP_FURNITURE)


def test_that_is_a_mimic_sleeping_object_shape():
    """C 6259-6264: a sleeping OBJECT-shaped MIMIC reads "a sleeping
    <name>" (the port's mfrozen stand-in is the stuck field).  The arm
    needs the S_MIMIC mlet, so the fixture is a real mimic disguised
    as an object."""
    w = _world()
    mimic = _disguised(
        "small mimic",
        pos=(8, 4),
        name="Mimic",
        ap=MapAppearance.M_AP_OBJECT,
        sleeping=2,
    )
    w.actors[mimic.id] = mimic
    _sight(w)
    ev = []
    that_is_a_mimic(w, mimic, ev, reveal=False)
    assert _msgs(ev) == ["Wait!  That's a sleeping Mimic!"], _msgs(ev)


def test_that_is_a_mimic_monster_shape():
    """C 6257-6258: an M_AP_MONSTER disguise reads an(mon.name)
    (C's x_monnam EXACT_NAME arm)."""
    w = _world()
    orc = _disguised("orc", pos=(8, 4), name="Orc", ap=MapAppearance.M_AP_MONSTER)
    w.actors[orc.id] = orc
    _sight(w)
    ev = []
    that_is_a_mimic(w, orc, ev, reveal=False)
    assert _msgs(ev) == ["Wait!  That's an Orc!"], _msgs(ev)


def test_stumble_onto_mimic_reveals_and_wakes():
    """C 6281-6297: the stumble reveals (seemimic), wakes the monster
    and -- for a sticking monster adjacent to the hero -- sticks it."""
    w = _world(hero=make_hero(pos=(7, 4)))
    # a jelle-ish stickier is not in the demo rows; use a generic
    # disguised monster (the stuck arm needs dmgtype(AD_STCK), so a
    # plain monster exercises the no-stuck path)
    orc = _disguised("orc", pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    _sight(w)
    ev = []
    stumble_onto_mimic(w, orc, ev)
    assert _msgs(ev) == ["Wait!  That's an Orc!"], _msgs(ev)
    assert orc.m_ap_type == int(MapAppearance.M_AP_NOTHING)
    # the wake rides the event list (the caller drives it)
    from core.events import StatusEvent

    assert any(
        isinstance(e, StatusEvent) and e.effect == "wake" and e.target == orc.id
        for e in ev
    ), ev


def test_uhitm_stumble_head_consumes_the_attack():
    """C 254-266: a disguised, un-sensed target is stumbled onto --
    the reveal consumes the attack (no to-hit roll, no weapon
    pipeline) and the monster is un-mimicked."""
    w = _world(hero=make_hero(pos=(7, 4)))
    orc = _disguised("orc", pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    # NO _sight: the hero does NOT see the square (the stumble head's
    # gate) -- the reveal happens
    rng = SeqRng()  # draw-free: the stumble consumes the attack
    ev = uhitm(w, orc.id, rng)
    msgs = _msgs(ev)
    assert any("Wait!  That's an Orc!" in t for t in msgs), msgs
    assert orc.m_ap_type == int(MapAppearance.M_AP_NOTHING)


def test_uhitm_seen_disguised_target_is_not_stumbled():
    """C 254-266's gate: a VISIBLE disguised target is NOT stumbled
    onto (the hero sees it, so the attack proceeds normally)."""
    w = _world(hero=make_hero(pos=(7, 4)))
    orc = _disguised("orc", pos=(8, 4), name="Orc")
    w.actors[orc.id] = orc
    _sight(w)
    # draws: the to-hit rnd(20) (20 = the miss, so the weapon pipeline
    # runs but nothing lands); the trailing preset is the Wave-273
    # passive live-half rn2(3) gate (C 789 runs passive() on a miss)
    rng = SeqRng(20, 3)
    uhitm(w, orc.id, rng)
    # the stumble head did NOT run (the disguise stands)
    assert orc.m_ap_type == int(MapAppearance.M_AP_FURNITURE)
