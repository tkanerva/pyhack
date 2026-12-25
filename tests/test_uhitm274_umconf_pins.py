"""Wave-274 pins: the nohandglow / umconf melee-drain family.

Ground truth (../NetHack): src/uhitm.c hmon_hitmon's umconf arm
1911-1918 (``else if (u.umconf && hmd.hand_to_hand)`` -- nohandglow +
the ``!mon->mconf && !resist(mon, SPBOOK_CLASS, 0, NOTELL)`` confusion
half with its ``!mon->mstun && !helpless(mon) && canseemon(mon)`` line)
and nohandglow 6314-6337 (the ``!u.umconf || mon->mconf`` gate, the
umconf==1 / else message ladder, ``altfeedback = Blind || Invisible``,
``hcolor(NH_RED)``, ``u.umconf--``).

The port's shape: ``_nohandglow`` writes the message ladder and the
``u.umconf--`` direct write (the charge is the hero's own counter, the
scrolls.py writer's shape); ``_resists_spbook`` is C's
``resist(mon, SPBOOK_CLASS, 0, NOTELL)`` -- the SPBOOK_CLASS ``default:``
arm of zap.c 6114-6172 (``alev = u.ulevel``, ``dlev = clamp(m_lev,
1..50)``, ``rn2(100 + alev - dlev) < mr``; the scrolls.
_resists_magic_blast precedent, same C function).  The confusion rides
the silent ``StatusEvent(effect="confusion", duration=1,
message=False)`` (apply_confusion's >0 arm speaks nothing; C's own
"appears confused." line is the caller's, gated on can_see).  The
``!mon->mstun`` half is the sleep stand-in (no monster-stun field; the
mon-stun ledger row).

Draw notes: the mr lottery spends ONE ``rn2(100 + alev - dlev)`` draw
whenever the target carries a table row (the goblin's mr is 0, so the
draw is spent and the comparison fails -- the confusion lands).  The
pipeline is driven through the real ``_hmon_hitmon`` generator (the
test_uhitm272 ``_drive`` shape), so the to-hit / exercise / dmgval
draws are NOT in the budget.
"""

from core.events import MessageEvent, StatusEvent
from core.monst import MONS, PM_GOBLIN
from core.objects import ObjClass
from core.objects_enum import ObjType
from core.rules import run_effects
from core.types import Item, Monster, ObjectType, you
from core.uhitm import HMON_MELEE, HMON_THROWN, _hmon_hitmon
from conftest import make_hero, make_world


def _typed(pm: int, pos=(7, 4), hp=40, **kw) -> Monster:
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
        **kw,
    )


def _sight(w):
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _dagger() -> Item:
    """A dagger with its REAL fine identity (the test_uhitm273 shape)."""
    return Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=ObjType.DAGGER.value,
        oclass=ObjClass.WEAPON.value,
    )


def _setup(mon: Monster, umconf: int = 0, blind: int = 0, **hero_kw):
    hero = make_hero(**hero_kw)
    you(hero).ulevel, you(hero).ustr, you(hero).udex = 1, 12, 12
    you(hero).umconf = umconf
    hero.blind = blind
    weapon = _dagger()
    weapon.owornmask = 0x00000100  # W_WEP
    hero.inventory.append(weapon)
    w = make_world(hero=hero)
    w.items[weapon.id] = weapon
    w.actors[mon.id] = mon
    _sight(w)
    return w, hero, weapon


def _drive(w, hero, mon, obj, thrown, rng):
    """Run the real hmon_hitmon pipeline through the choke points (the
    test_uhitm272 _drive shape -- minus the to-hit roll)."""
    events = []
    gen = _hmon_hitmon(w, hero, mon, obj, thrown, 5, 0, rng, events)
    _value, applied = run_effects(w, gen, rng)
    return applied


class ZeroRng:
    """Answers every draw with 0 (the mr lottery's rn2 == 0 -> the
    comparison ``0 < mr`` fails for the goblin's mr 0, so the confusion
    lands; a preset rng would need the draw counted)."""

    def randint(self, a, b):
        return 0

    def rn2(self, x):
        return 0

    def choice(self, seq):
        return seq[0]


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# the drain ladder (C: uhitm.c 6314-6337)
# ------------------------------------------------------------


def test_umconf_one_drains_stop_glowing():
    """C 6325-6329: umconf == 1, not blind / invisible -> "Your hands
    stop glowing red." + ``u.umconf--`` (1 -> 0)."""
    g = _typed(PM_GOBLIN)
    w, hero, dagger = _setup(g, umconf=1)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    assert "Your hands stop glowing red." in _texts(ev)
    assert you(hero).umconf == 0


def test_umconf_high_drains_lessens():
    """C 6330-6334: umconf > 1 -> "Your hands no longer glow so
    brightly red." + the decrement (5 -> 4)."""
    g = _typed(PM_GOBLIN)
    w, hero, dagger = _setup(g, umconf=5)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    assert "Your hands no longer glow so brightly red." in _texts(ev)
    assert you(hero).umconf == 4


def test_umconf_blind_drains_stop_tingling():
    """C 6324 + 6326-6327: altfeedback (Blind) at umconf == 1 ->
    "Your hands stop tingling." (the red-glow word swaps)."""
    g = _typed(PM_GOBLIN)
    w, hero, dagger = _setup(g, umconf=1, blind=5)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    assert "Your hands stop tingling." in _texts(ev)
    assert you(hero).umconf == 0


def test_umconf_blind_high_drains_lessens():
    """C 6331-6332: altfeedback (Blind) at umconf > 1 -> "The tingling
    in your hands lessens." (the tingle word)."""
    g = _typed(PM_GOBLIN)
    w, hero, dagger = _setup(g, umconf=3, blind=5)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    assert "The tingling in your hands lessens." in _texts(ev)
    assert you(hero).umconf == 2


def test_no_charge_is_a_noop():
    """C 6320: ``!u.umconf`` returns -- no message, no decrement (the
    gate the drain lives behind)."""
    g = _typed(PM_GOBLIN)
    w, hero, dagger = _setup(g, umconf=0)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    assert "stop glowing red." not in " ".join(_texts(ev))
    assert "lessens." not in " ".join(_texts(ev))
    assert you(hero).umconf == 0


def test_already_confused_target_is_a_noop():
    """C 6320: ``mon->mconf`` returns -- a charged hero hitting an
    ALREADY-confused target neither drains nor confuses (the gate the
    caller's confusion half re-tests)."""
    g = _typed(PM_GOBLIN, confused=5)
    w, hero, dagger = _setup(g, umconf=4)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    # no drain message, the charge is intact, and no NEW confusion line
    assert "stop glowing red." not in " ".join(_texts(ev))
    assert "appears confused." not in " ".join(_texts(ev))
    assert you(hero).umconf == 4


# ------------------------------------------------------------
# the confusion half (C: uhitm.c 1911-1918)
# ------------------------------------------------------------


def test_melee_hit_confuses_an_unconfused_target():
    """C 1911-1917: a charged hand-to-hand hit on an unconfused,
    mr-less target sets ``mconf = 1`` (the silent StatusEvent) and
    prints "The goblin appears confused." (can_see).  The mr lottery's
    rn2 == 0 < mr 0 fails, so the confusion lands."""
    g = _typed(PM_GOBLIN)
    w, hero, dagger = _setup(g, umconf=2)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    assert "The goblin appears confused." in _texts(ev)
    assert g.confused == 1
    # the drain ran too (the arm's first statement)
    assert you(hero).umconf == 1


def test_already_confused_target_gets_no_confusion_line():
    """C 1913: ``!mon->mconf`` gates the confusion -- an already
    confused target gets NO "appears confused." line (and the drain's
    own gate 6320 makes it a full no-op)."""
    g = _typed(PM_GOBLIN, confused=5)
    w, hero, dagger = _setup(g, umconf=2)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    assert "appears confused." not in " ".join(_texts(ev))
    assert g.confused == 5  # unchanged


def test_thrown_hit_does_not_drain():
    """C 1911: ``hmd.hand_to_hand`` is FALSE for a thrown hit -- a
    thrown dagger neither drains the charge nor confuses (the gate the
    arm lives behind)."""
    g = _typed(PM_GOBLIN)
    w, hero, dagger = _setup(g, umconf=3)
    ev = _drive(w, hero, g, dagger, HMON_THROWN, ZeroRng())
    assert "stop glowing red." not in " ".join(_texts(ev))
    assert "appears confused." not in " ".join(_texts(ev))
    assert you(hero).umconf == 3
    assert g.confused == 0


def test_mr_target_resists_the_confusion():
    """C 1913: ``!resist(mon, SPBOOK_CLASS, 0, NOTELL)`` -- a target
    whose mr beats the lottery is NOT confused (the drain still ran).
    The mr row's mr is set high enough that rn2(100 + alev - dlev) == 0
    < mr holds (mr 100 guarantees it for any alev / dlev)."""
    g = _typed(PM_GOBLIN)
    # rebuild the goblin's row with mr 100 (the lottery always resists)
    from dataclasses import replace

    g = replace(g, mdata=replace(g.mdata, mr=100))
    w, hero, dagger = _setup(g, umconf=2)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    # the drain ran (umconf 2 -> 1) but the confusion did NOT land
    assert you(hero).umconf == 1
    assert g.confused == 0
    assert "appears confused." not in " ".join(_texts(ev))


def test_sleeping_target_gets_no_confusion_line():
    """C 1915: ``!mon->mstun && !helpless(mon)`` -- the port's sleep
    stand-in carries the term (no monster-stun field): a sleeping
    target is confused SILENTLY (the status still lands)."""
    g = _typed(PM_GOBLIN, sleeping=3)
    w, hero, dagger = _setup(g, umconf=2)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    assert "appears confused." not in " ".join(_texts(ev))
    assert g.confused == 1  # the confusion still lands, silently


def test_confusion_is_a_status_event():
    """The confusion rides the typed StatusEvent (the apply_confusion
    choke point), not a raw field write -- the event stream carries it."""
    g = _typed(PM_GOBLIN)
    w, hero, dagger = _setup(g, umconf=2)
    ev = _drive(w, hero, g, dagger, HMON_MELEE, ZeroRng())
    conf = [e for e in ev if isinstance(e, StatusEvent) and e.effect == "confusion"]
    assert conf and conf[0].duration == 1
