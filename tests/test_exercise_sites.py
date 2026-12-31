"""The potion.c exercise() call sites (the phase-A arms' attribute tails).

C ground truth: the `exercise(A_*)` statements inside `potion.c`, each
cited in the pin that covers it.  `core.attrib.exercise` (attrib.c
488-518) landed in Wave 205 and is wired from ~15 potion sites, but 11
sites were left out: their arms' docstrings said "the exercise tail is
the standing skip (no attribute-exercise system, PLAN-EXPERIENCE)" --
a reason that had been obsolete since Wave 205.  These pins close that
gap and pin the draws, because a dropped `exercise` shifts the quaff's
RNG stream exactly like any other missing draw.

The rules the pins enforce:

* an `exercise(A_X, TRUE)` arm raises `aexe` when the roll beats the
  ability (`rn2(19) > acurr`), an `exercise(A_X, FALSE)` arm lowers it
  by `rn2(2)` -- so a maximum-roll rng makes both moves observable;
* the arms that return BEFORE the exercise (C's "nothing detected"
  detectors) must spend no exercise draw at all;
* `make_sick`'s exercise rides C's ``if (Sick)`` gate, so the cure arm
  (healup / holy water) draws nothing.
"""

from core.attrib import A_CON, A_DEX, A_STR, A_WIS, aexe
from core.detect import do_mapping
from core.objects import ObjType
from core.objects_defs import ObjClass
from core.potions import dopotion
from core.rules import make_sick
from core.types import Item, ObjectType
from conftest import SeqRng, make_hero, make_world


def _world_with(otyp, hp=20, max_hp=25, blessed=False, cursed=False, **hero_kw):
    """A world whose hero carries one potion of the given otyp."""
    w = make_world(hero=make_hero(hp=hp, max_hp=max_hp, **hero_kw))
    pot = Item(
        id="pot_0",
        otype=ObjectType.POTION,
        name="potion",
        otyp=otyp,
        oclass=int(ObjClass.POTION),
        blessed=blessed,
        cursed=cursed,
        carrier="player",
    )
    w.items["pot_0"] = pot
    w.hero.inventory.append(pot)
    return w, pot


class _HighRng:
    """Every draw is its maximum: rn2(n) -> n - 1.

    ``exercise`` raises AEXE when ``rn2(19) > acurr(hero, i)`` and
    lowers it by ``rn2(2)`` -- the maximum roll makes a gain land
    against any ability (the hero's is 12) and an abuse cost 1.
    """

    def randint(self, lo, hi):
        return hi

    def choice(self, seq):
        return seq[-1]


class _TraceRng:
    """Records every rn2(n) bound; answers the minimum (0)."""

    def __init__(self):
        self.bounds = []

    def randint(self, lo, hi):
        self.bounds.append((lo, hi))
        return lo

    def choice(self, seq):
        return seq[0]


# ------------------------------------------------------------
# the healing family (C 1124 / 1135-1136 / 1156-1157)
# ------------------------------------------------------------


def test_healing_arm_exercises_constitution():
    """C 1124: peffect_healing's tail is exercise(A_CON, TRUE)."""
    w, pot = _world_with(int(ObjType.POT_HEALING))
    dopotion(w, w.hero, pot, _HighRng())
    assert aexe(w.hero, A_CON) == 1


def test_healing_arm_spends_the_exercise_roll_last():
    """C 1124 is the arm's last statement, so its rn2(19) is the whole
    quaff's last draw -- a dropped tail moves the stream."""
    w, pot = _world_with(int(ObjType.POT_HEALING))
    rng = _TraceRng()
    dopotion(w, w.hero, pot, rng)
    assert rng.bounds[-1] == (0, 18)


def test_extra_healing_arm_exercises_con_and_str():
    """C 1135-1136: exercise(A_CON, TRUE) + exercise(A_STR, TRUE)."""
    w, pot = _world_with(int(ObjType.POT_EXTRA_HEALING))
    dopotion(w, w.hero, pot, _HighRng())
    assert aexe(w.hero, A_CON) == 1
    assert aexe(w.hero, A_STR) == 1


def test_full_healing_arm_exercises_str_and_con():
    """C 1156-1157: exercise(A_STR, TRUE) + exercise(A_CON, TRUE)."""
    w, pot = _world_with(int(ObjType.POT_FULL_HEALING))
    dopotion(w, w.hero, pot, _HighRng())
    assert aexe(w.hero, A_STR) == 1
    assert aexe(w.hero, A_CON) == 1


def test_healing_family_spends_two_exercise_rolls_for_the_double_arms():
    """The extra / full arms carry TWO exercise calls, so the quaff
    spends two rn2(19) draws (C 1135-1136 / 1156-1157)."""
    for otyp in (ObjType.POT_EXTRA_HEALING, ObjType.POT_FULL_HEALING):
        w, pot = _world_with(int(otyp))
        rng = _TraceRng()
        dopotion(w, w.hero, pot, rng)
        assert rng.bounds.count((0, 18)) == 2, otyp


# ------------------------------------------------------------
# the abuse arms (C 1004 / 786 / 896)
# ------------------------------------------------------------


def test_sickness_arm_abuses_constitution():
    """C 1004: peffect_sickness ends its non-Healer arm with
    exercise(A_CON, FALSE)."""
    w, pot = _world_with(int(ObjType.POT_SICKNESS), hp=20, max_hp=25)
    dopotion(w, w.hero, pot, _HighRng())
    assert aexe(w.hero, A_CON) == -1


def test_booze_arm_abuses_wisdom():
    """C 786: peffect_booze calls exercise(A_WIS, FALSE) after the
    hunger bump and before the cursed pass-out."""
    w, pot = _world_with(int(ObjType.POT_BOOZE))
    dopotion(w, w.hero, pot, _HighRng())
    assert aexe(w.hero, A_WIS) == -1


def test_paralysis_arm_abuses_dexterity():
    """C 896: peffect_paralysis's freeze arm ends with
    exercise(A_DEX, FALSE)."""
    w, pot = _world_with(int(ObjType.POT_PARALYSIS))
    dopotion(w, w.hero, pot, _HighRng())
    assert aexe(w.hero, A_DEX) == -1


def test_paralysis_free_action_arm_draws_no_exercise():
    """C 883-884: the Free_action arm returns before the nomul and its
    exercise -- the rn2(2) is the frozen arm's only."""
    from core.objects_defs import Prop
    from core.props import set_intrinsic

    w, pot = _world_with(int(ObjType.POT_PARALYSIS))
    set_intrinsic(w, w.hero, Prop.FREE_ACTION)
    rng = _TraceRng()
    dopotion(w, w.hero, pot, rng)
    assert (0, 1) not in rng.bounds
    assert aexe(w.hero, A_DEX) == 0


# ------------------------------------------------------------
# the exercise-gain arms (C 1256 / 950 / 959)
# ------------------------------------------------------------


def test_gain_energy_arm_exercises_wisdom():
    """C 1256: peffect_gain_energy's uen arithmetic ends with
    exercise(A_WIS, TRUE)."""
    w, pot = _world_with(int(ObjType.POT_GAIN_ENERGY))
    dopotion(w, w.hero, pot, _HighRng())
    assert aexe(w.hero, A_WIS) == 1


def test_monster_detection_exercises_wisdom_when_it_detects():
    """C 948-951: the exercise sits BETWEEN the two returns -- a
    detection that found something gets exercise(A_WIS, TRUE)."""
    w, pot = _world_with(int(ObjType.POT_MONSTER_DETECTION))
    w.actors["m0"] = make_hero(id="m0", name="a kobold", pos=(8, 4))
    w.actors["m0"].is_hero = False
    dopotion(w, w.hero, pot, _HighRng())
    assert aexe(w.hero, A_WIS) == 1


def test_monster_detection_nothing_detected_draws_no_exercise():
    """C 948-949: ``if (monster_detect(otmp, 0)) return 1;`` -- the
    "nothing detected" arm leaves before the exercise, so an empty
    level spends no rn2(19)."""
    w, pot = _world_with(int(ObjType.POT_MONSTER_DETECTION))
    rng = _TraceRng()
    dopotion(w, w.hero, pot, rng)
    assert (0, 18) not in rng.bounds
    assert aexe(w.hero, A_WIS) == 0


def test_object_detection_exercises_wisdom_when_it_detects():
    """C 957-960: peffect_object_detection's exercise rides the
    detected arm (the hero's own square holds an object)."""
    from core.objects import ObjType as _ObjType

    w, pot = _world_with(int(ObjType.POT_OBJECT_DETECTION))
    floor = Item(
        id="obj_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=int(_ObjType.DAGGER),
        oclass=int(ObjClass.WEAPON),
        pos=w.hero.pos,
    )
    w.items[floor.id] = floor
    dopotion(w, w.hero, pot, _HighRng())
    assert aexe(w.hero, A_WIS) == 1


def test_object_detection_nothing_detected_draws_no_exercise():
    """C 957-958: the nothing-detected arm returns before the
    exercise -- an empty level spends no rn2(19)."""
    w, pot = _world_with(int(ObjType.POT_OBJECT_DETECTION))
    rng = _TraceRng()
    dopotion(w, w.hero, pot, rng)
    assert (0, 18) not in rng.bounds
    assert aexe(w.hero, A_WIS) == 0


# ------------------------------------------------------------
# do_mapping (C detect.c 1443) and make_sick (C potion.c 179-180)
# ------------------------------------------------------------


def test_do_mapping_exercises_wisdom():
    """C detect.c 1443: do_mapping's last statement is
    exercise(A_WIS, TRUE) -- after the display tail the port skips."""
    w = make_world()
    events = do_mapping(w, _HighRng())
    assert aexe(w.hero, A_WIS) == 1
    assert events == []  # A_WIS's exercise has no encumber_msg tail


def test_make_sick_abuses_constitution_while_the_hero_is_sick():
    """C 179-180: ``if (Sick) exercise(A_CON, FALSE)`` -- the still-
    sick arm only."""
    w = make_world()
    events = make_sick(w, w.hero.id, 10, rng=_HighRng())
    assert w.hero.sick == 10
    assert aexe(w.hero, A_CON) == -1
    # the exercise rides the message, so the events still are C's line
    assert [getattr(e, "text", "") for e in events] == ["You feel deathly sick."]


def test_make_sick_cure_arm_draws_no_exercise():
    """C 179: the exercise is inside ``if (Sick)``, so a cure (xtime 0)
    leaves Sick at 0 and spends no draw -- the reason the port's cure
    callers (healup / holy water) pass no rng."""
    w = make_world()
    w.hero.sick = 5
    rng = _TraceRng()
    make_sick(w, w.hero.id, 0, rng=rng)
    assert w.hero.sick == 0
    assert rng.bounds == []
    assert aexe(w.hero, A_CON) == 0


def test_healup_cure_sick_arm_passes_no_rng():
    """healup's ``make_sick(0L, 0, TRUE, SICK_ALL)`` (potion.c 1457) is
    a cure, so it must not reach the exercise's draw."""
    from core.rules import healup

    w = make_world()
    w.hero.sick = 5
    healup(w, w.hero.id, 10, curesick=True)
    assert w.hero.sick == 0
    assert aexe(w.hero, A_CON) == 0


def test_the_legacy_quaff_ladder_exercises_like_peffect_healing():
    """The port's reduced quaff() ladder's HEALING arm is the same C arm
    (potion.c 1118-1125), so both dispatchers exercise A_CON."""
    from core.potions import quaff
    from core.types import PotionType

    w, pot = _world_with(int(ObjType.POT_HEALING))
    pot.potion_type = PotionType.HEALING  # the port-only PotionType ladder
    quaff(w, "player", pot.id, _HighRng())
    assert aexe(w.hero, A_CON) == 1


def test_exercise_sites_stay_inside_the_same_quaff_stream():
    """A quaff that never exercised would leave the hero's AEXE at 0
    with an untouched rng -- the two pins above and below them make a
    dropped tail loud from both directions (SeqRng answers the rn2(19)
    with 0, so the roll loses to the ability and AEXE stays 0)."""
    w, pot = _world_with(int(ObjType.POT_HEALING))
    dopotion(w, w.hero, pot, SeqRng(0, 0, 0, 0, 0, 0, 0))
    assert aexe(w.hero, A_CON) == 0
