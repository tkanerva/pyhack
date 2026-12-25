"""Wave-273 pins: the ``passive`` / ``passive_obj`` hero defences.

Ground truth (../NetHack): src/uhitm.c passive 5864-6120 + passive_obj
6126-6195, and the hitum call sites 787-789 (the first attack's
``passive(mon, uwep, mhit, malive, AT_WEAP, wep_was_destroyed)``) +
808-811 (the second attack's, only on a second hit).

The port's shape: ``_passive_events`` returns event INTENTS (the
producer pattern -- the caller flushes them through ``_apply_now``);
the damage rides typed ``DamageEvent`` intents (the Gulpmu precedent);
the petrification rides ``do_stone_u`` (the Wave-244 shape).  The
named skips are the module docstring's rows (paralysis / reflection /
ugolemeffects / monster-spawn / drain-item / mon-worn-gear /
done_in_by / luck).

Draw notes (the Wave-263 Tracer probes pinned the exact order): the
passive damage roll is C 5885-5890 -- ``damn`` dice of ``damd`` when
the attack names its own dice, else ``m_lev + 1`` dice of ``damd``
(the hand-built acid / magm rows KEEP the goblin's 1d4 slot dice; the
floating eye's 0/70 slot rolls d(3, 70) -- three draws; the yellow
mold's 0/4 rolls d(2, 4)).  The AD_ACID splash is ``rn2(2)`` then the
corrosion ``rn2(30)`` (the hero wears no armour -- the walk is empty)
then the weapon-side ``rn2(6)`` then the ``exercise(A_STR)`` ``rn2(2)``.
The live-monster half is ``rn2(3)``.  The pipeline is driven through
the real ``uhitm`` entry, so the to-hit d20, the ``exercise(A_DEX)``,
the dmgval die and the ``rn2(25)`` flee roll are in the budget ahead
of the passive draws.
"""

from dataclasses import replace

from core.events import MessageEvent
from core.monst import MONS
from core.monst_data import PM_NAMES
from core.monst_defs import AtkType, DmgType
from core.objects import ObjClass
from core.objects_enum import ObjType
from core.types import Item, Monster, ObjectType, you
from core.uhitm import uhitm
from core.vision import vision_recalc
from conftest import SeqRng, make_hero, make_world

# the PM anchors (the dogmove / monmove idiom: PM_NAMES.index)
PM_FLOATING_EYE = PM_NAMES.index("floating eye")
PM_GELATINOUS_CUBE = PM_NAMES.index("gelatinous cube")
PM_GOBLIN = PM_NAMES.index("goblin")
PM_RUST_MONSTER = PM_NAMES.index("rust monster")
PM_YELLOW_MOLD = PM_NAMES.index("yellow mold")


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
    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _dagger() -> Item:
    """A dagger with its REAL fine identity (otyp DAGGER: the
    erosion_matters / material predicates read the OBJECTS row)."""
    return Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=ObjType.DAGGER.value,
        oclass=ObjClass.WEAPON.value,
    )


def _setup(mon: Monster, wield=True, **hero_kw):
    hero = make_hero(**hero_kw)
    you(hero).ulevel, you(hero).ustr, you(hero).udex = 1, 12, 12
    weapon = _dagger() if wield else None
    if weapon is not None:
        weapon.owornmask = 0x00000100  # W_WEP
        hero.inventory.append(weapon)
    w = make_world(hero=hero)
    if weapon is not None:
        w.items[weapon.id] = weapon
    w.actors[mon.id] = mon
    _sight(w)
    return w, hero, weapon


def _text(applied):
    return [e.text for e in applied if isinstance(e, MessageEvent)]


def _hand_row(mon: Monster, adtyp: int) -> Monster:
    """The hand-built passive row (the dataclasses.replace recipe):
    the goblin's first attack slot becomes (AT_NONE, adtyp), KEEPING
    its 1d4 dice (C's passive scan reads the first AT_NONE slot)."""
    assert mon.mdata is not None
    row = replace(
        mon.mdata,
        mattk=(
            replace(
                mon.mdata.mattk[0],
                aatyp=AtkType.NONE,
                adtyp=DmgType(adtyp),
            ),
            *mon.mdata.mattk[1:],
        ),
    )
    return replace(mon, mdata=row)


# ------------------------------------------------------------
# the AD_RUST arm: the rust monster's passive erosion (C 5958-5968)
# ------------------------------------------------------------


def test_rust_monster_erodes_the_hero_weapon():
    """C 5958-5966: the rust monster's first AT_NONE slot is
    (AD_RUST, 0, 0) -- on a weapon hit the attacking object takes the
    passive_obj erosion (the port's rust-prone iron dagger).

    Draws (the Tracer-verified order): d20 (5 -> hit), exercise
    rn2(19) (0), dmgval rnd (2), rn2(25) flee (1), the passive dice
    -- damn 0 / damd 0 -> NO draw -- then the rn2(3) live gate (3 ->
    the live half stays out; AD_RUST has no live arm anyway).
    """
    mon = _typed(PM_RUST_MONSTER)
    w, hero, weapon = _setup(mon)
    uhitm(w, mon.id, SeqRng(5, 0, 2, 1, 3))
    assert weapon is not None
    assert weapon.oeroded >= 1
    assert mon.hp < mon.max_hp


def test_rust_monster_mcan_gate_blocks_the_erosion():
    """C 5959: ``!mon->mcan`` -- a cancelled rust monster's passive
    does NOT erode the weapon (the gate is observable through the
    unchanged oeroded counter)."""
    mon = _typed(PM_RUST_MONSTER, mcan=True)
    w, hero, weapon = _setup(mon)
    uhitm(w, mon.id, SeqRng(5, 0, 2, 1, 3))
    assert weapon is not None
    assert weapon.oeroded == 0


# ------------------------------------------------------------
# the AD_ACID arm: the splash + corrosion (C 5906-5933)
# ------------------------------------------------------------


def test_acid_splash_line_and_damage():
    """C 5906-5933: the hand-built (AT_NONE, AD_ACID, 1, 4) row --
    the splash lottery ``rn2(2) == 0`` -> the line + the typed ACID
    DamageEvent + ``monstunseesu(M_SEEN_ACID)``; the corrosion
    ``rn2(30) == 0`` -> the erode_armor walk (empty: no worn armour);
    the weapon side's ``rn2(6) == 0`` -> the passive_obj CORRODE
    erosion; then the ``exercise(A_STR)`` abuse tick.

    Draws: d20 (5), exercise (0), dmgval (2), flee (1), the passive
    dice d(1, 4) (2 -> tmp 2), rn2(2) (0 -> splash), rn2(30) (0 ->
    corrode), rn2(6) (0 -> erode), the A_STR rn2(2) (0), the rn2(3)
    live gate (3 -> out; AD_ACID has no live arm).
    """
    mon = _hand_row(_typed(PM_GOBLIN), 8)  # AD_ACID
    w, hero, weapon = _setup(mon)
    applied = uhitm(w, mon.id, SeqRng(5, 0, 2, 1, 2, 0, 0, 0, 0, 3))
    lines = _text(applied)
    assert any("splashed by" in t for t in lines), lines
    assert hero.hp == 23  # 25 - 2 (the typed ACID intent applied)
    assert weapon is not None
    assert weapon.oeroded2 >= 1  # the passive_obj corrosion


# ------------------------------------------------------------
# the AD_STUN arm: the yellow mold's stun (C 6085-6088)
# ------------------------------------------------------------


def test_yellow_mold_stuns_the_hero():
    """C 6085-6088: the yellow mold's passive slot is
    (AT_NONE, AD_STUN, 0, 4) -- on a hit by a LIVE monster the
    ``!Stunned`` arm stuns the hero (make_stunned(tmp)).

    Draws (the Tracer-verified order): d20 (5), exercise (0), dmgval
    (2), flee (1), the passive dice d(2, 4) (3, 3 -> tmp 6), the
    rn2(3) live gate (0 -> the live half runs).
    """
    mon = _typed(PM_YELLOW_MOLD)
    w, hero, weapon = _setup(mon)
    applied = uhitm(w, mon.id, SeqRng(5, 0, 2, 1, 3, 3, 0))
    assert hero.stunned == 6
    assert any("stagger" in t for t in _text(applied))


# ------------------------------------------------------------
# the AD_PLYS arm: the cube's freeze line + exercise (C 6056-6063)
# ------------------------------------------------------------


def test_gelatinous_cube_freeze_line():
    """C 6056-6063: the gelatinous cube's first AT_NONE slot is
    (AD_PLYS, 1, 4) -- the port's no-paralysis shape keeps the
    "You are frozen by ..." line + the ``exercise(A_DEX)`` abuse tick
    (the nomul / multi_reason halves are the named skips).

    Draws: d20 (5), exercise (0), dmgval (2), flee (1), the passive
    dice d(1, 4) (2), the rn2(3) live gate (0 -> the live half), the
    freeze arm's exercise rn2(19) (18).
    """
    mon = _typed(PM_GELATINOUS_CUBE)
    w, hero, weapon = _setup(mon)
    applied = uhitm(w, mon.id, SeqRng(5, 0, 2, 1, 2, 0, 18))
    lines = _text(applied)
    assert any("frozen by" in t for t in lines), lines


# ------------------------------------------------------------
# the AD_PLYS floating-eye arm: the blind-monster line (C 6048-6053)
# ------------------------------------------------------------


def test_floating_eye_blind_arm_line():
    """C 6048-6053: a BLIND floating eye's gaze passive says
    "<mon> cannot defend itself." (the port has no Adjmonnam -- the
    plain name carries the line) and spends the rn2(500) luck draw.

    Draws: d20 (5), exercise (0), dmgval (2), flee (1), the passive
    dice d(3, 70) (10, 20, 0 -> tmp 30), the rn2(3) live gate (0),
    the rn2(500) luck draw (0).
    """
    mon = _typed(PM_FLOATING_EYE)
    mon.blind = True
    w, hero, weapon = _setup(mon)
    applied = uhitm(w, mon.id, SeqRng(5, 0, 2, 1, 10, 20, 0, 0, 0))
    lines = _text(applied)
    assert any("cannot defend itself" in t for t in lines), lines


# ------------------------------------------------------------
# the AD_MAGM arm: the magic missiles (C 5980-5991)
# ------------------------------------------------------------


def test_magic_missiles_hit_without_antimagic():
    """C 5980-5991: the hand-built (AT_NONE, AD_MAGM, 1, 4) row --
    the Antimagic shieldeff arm is a named skip, so the magic-missile
    damage ALWAYS lands (the typed MAGIC_MISSILE intent + the line).

    Draws: d20 (5), exercise (0), dmgval (2), flee (1), the passive
    dice d(1, 4) (4 -> tmp 4), the rn2(3) live gate (0; AD_MAGM has
    no live arm).
    """
    mon = _hand_row(_typed(PM_GOBLIN), 1)  # AD_MAGM
    w, hero, weapon = _setup(mon)
    applied = uhitm(w, mon.id, SeqRng(5, 0, 2, 1, 4, 0))
    lines = _text(applied)
    assert any("magic missiles" in t for t in lines), lines
    assert hero.hp == 21  # 25 - 4


# ------------------------------------------------------------
# the wiring: the first-attack call site (C 787-789)
# ------------------------------------------------------------


def test_passive_fires_on_the_first_attack_hit():
    """The wiring pin: the first attack's hit routes through
    ``_passive_events`` (the C 789 call site) -- the rust monster's
    erosion lands on the wielded weapon."""
    mon = _typed(PM_RUST_MONSTER)
    w, hero, weapon = _setup(mon)
    uhitm(w, mon.id, SeqRng(5, 0, 2, 1, 3))
    assert weapon is not None
    assert weapon.oeroded >= 1


def test_passive_needs_a_hit():
    """C 5959's ``mhitb`` gate: a MISS fires no passive erosion (the
    d20 miss spends the missum line only -- the Tracer showed the
    passive draws never happen on a miss)."""
    mon = _typed(PM_RUST_MONSTER)
    w, hero, weapon = _setup(mon)
    applied = uhitm(w, mon.id, SeqRng(20, 0))
    assert weapon is not None
    assert weapon.oeroded == 0
    assert any("miss" in t for t in _text(applied))


def test_passive_no_mdata_no_draw():
    """The port's ``mdat is None`` guard: a flat-stat monster (no
    species row) has no passive attack -- no draws, no effects."""
    mon = Monster(id="flat", name="flat", pos=(7, 4), hp=10, max_hp=10, ac=5)
    w, hero, weapon = _setup(mon)
    uhitm(w, mon.id, SeqRng(5))
    assert weapon is not None
    assert weapon.oeroded == 0
