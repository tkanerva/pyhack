"""Wave-271 pins: the Healer anatomy bonus and the mondead kill counter.

Ground truth (../NetHack): src/uhitm.c hmon_hitmon_weapon_melee 949-952
(``if (Role_if(PM_HEALER) && hmd->hand_to_hand && obj->oclass ==
WEAPON_CLASS && objects[obj->otyp].oc_skill == P_KNIFE) hmd->dmg +=
min(3, svm.mvitals[monsndx(mon->data)].died / 6);``) -- pure compute,
no draws, no message -- and its counter's writer src/mon.c 3139-3141
(mondead's head: ``mndx = monsndx(mtmp->data); if (svm.mvitals[mndx]
.died < 255) svm.mvitals[mndx].died++;`` -- EVERY monster death counts,
whatever killed it, capped at 255).

The port's counter is ``World.mon_state.mvitals[mndx].died``
(core.mondata.MonState); the writer is the monster-death arm of
``rules.apply_damage``; the reader is the 949-952 arm of
``uhitm._hmon_hitmon_weapon_melee`` (the knife skill via
``OBJECTS[otyp].subtyp``, the port's spelling of C's ``oc_skill``).

Draw notes: the bonus draws NOTHING, so the weapon-hit draw streams are
unchanged by the counter (d20, exercise rn2(19), dmgval's base die,
rn2(25) flee).
"""

from core.monst import MONS, PM_GOBLIN, PM_IRON_GOLEM
from core.objects import ObjClass, ObjType
from core.rules import apply_damage
from core.types import DamageType, Item, Monster, ObjectType, you
from core.uhitm import uhitm
from core.vision import vision_recalc
from conftest import SeqRng, make_hero, make_world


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
    """The test map's sight (the test_uhitm _sight pattern)."""
    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


def _knife() -> Item:
    """A knife (otyp KNIFE, WEAPON_CLASS, subtyp P_KNIFE, so the
    949-952 oclass + oc_skill gates both pass)."""
    return Item(
        id="knife_0",
        otype=ObjectType.WEAPON,
        name="knife",
        otyp=ObjType.KNIFE.value,
        oclass=ObjClass.WEAPON.value,
    )


def _dagger() -> Item:
    """A dagger (P_DAGGER skill): the oc_skill gate must refuse it."""
    return Item(
        id="dagger_0",
        otype=ObjectType.WEAPON,
        name="dagger",
        otyp=ObjType.DAGGER.value,
        oclass=ObjClass.WEAPON.value,
    )


def _hero_knife(knife: Item, role_mnum: int | None = None, **kw):
    """The demo hero WIELDING the weapon, optionally of a role
    (the test_martial_pins recipe: World.hero_role is the ROLES index
    of the role's mnum)."""
    hero = make_hero(**kw)
    you(hero).ulevel, you(hero).ustr, you(hero).udex = 1, 12, 12
    knife.owornmask = 0x00000100  # W_WEP
    hero.inventory.append(knife)
    w = make_world(hero=hero)
    w.items[knife.id] = knife
    if role_mnum is not None:
        from core.role import ROLES

        w.hero_role = [r.mnum for r in ROLES].index(role_mnum)
    return w, hero


def _world_with(hero, knife, mon):
    w = make_world(hero=hero)
    w.items[knife.id] = knife
    w.actors[mon.id] = mon
    _sight(w)
    return w


def _healer_world(weapon: Item, died: int, pm: int = PM_GOBLIN):
    """A Healer hero wielding `weapon` against a `pm` monster whose
    species kill counter is preset to `died`.  The role lands on the
    world the hit runs in (ONE world: _hero_knife's own world is
    discarded here -- a second make_world would reset hero_role)."""
    from core.role import PM_HEALER

    _w0, hero = _hero_knife(weapon, role_mnum=PM_HEALER)
    mon = _typed(pm)
    w = _world_with(hero, weapon, mon)
    from core.role import ROLES

    w.hero_role = [r.mnum for r in ROLES].index(PM_HEALER)
    w.mon_state.mvitals[monsndx_of(mon)].died = died
    return w, mon


def monsndx_of(mon: Monster) -> int:
    from core.monst import monsndx

    assert mon.mdata is not None
    return monsndx(mon.mdata)


# ------------------------------------------------------------
# the Healer anatomy bonus (C: uhitm.c 949-952)
# ------------------------------------------------------------


def test_healer_knife_bonus_capped_at_three():
    """C 952: ``min(3, died / 6)`` -- a Healer stabbing a goblin with
    18 dead goblins to its name gains the CAPPED +3 (36 would ask for
    6; the min clips at 3).

    Damage: the knife's dmgval base is its wsdam d1d3 (rnd(3), preset
    2 -> 2), +3 anatomy bonus -> 5; the recalc's weapon_dam_bonus for
    the unskilled P_KNIFE is -2 (the _WPN_DAM_BY_LEVEL default) -> 3;
    hp 40 - 3 = 37.  Draws (UNCHANGED by the pure-compute bonus): d20
    (5 -> hit), exercise rn2(19) (0), rnd(3) (2), rn2(25) flee (1).
    """
    w, mon = _healer_world(_knife(), died=18)
    uhitm(w, mon.id, SeqRng(5, 0, 2, 3, 1))
    assert mon.hp == 37


def test_healer_knife_bonus_one():
    """C 952's integer division: 6 dead -> 6 // 6 = 1."""
    w, mon = _healer_world(_knife(), died=6)
    uhitm(w, mon.id, SeqRng(5, 0, 2, 3, 1))
    # 2 + 1 - 2 = 1 -> hp 39
    assert mon.hp == 39


def test_healer_knife_bonus_zero_below_six():
    """5 dead -> 5 // 6 = 0 (the ladder's bottom rung)."""
    w, mon = _healer_world(_knife(), died=5)
    uhitm(w, mon.id, SeqRng(5, 0, 3, 3, 1))
    assert mon.hp == 39


def test_anatomy_bonus_needs_the_healer_role():
    """C 949's Role_if(PM_HEALER) gate: a non-Healer with 60 dead
    goblins gains NOTHING."""
    from core.role import PM_SAMURAI, ROLES

    knife = _knife()
    _w0, hero = _hero_knife(knife, role_mnum=PM_SAMURAI)
    mon = _typed(PM_GOBLIN)
    w = _world_with(hero, knife, mon)
    w.hero_role = [r.mnum for r in ROLES].index(PM_SAMURAI)
    w.mon_state.mvitals[monsndx_of(mon)].died = 60
    uhitm(w, mon.id, SeqRng(5, 0, 3, 3, 1))
    assert mon.hp == 39


def test_anatomy_bonus_needs_the_knife_skill():
    """C 951's ``oc_skill == P_KNIFE`` gate: a Healer with a DAGGER
    (P_DAGGER) and 60 dead goblins gains NOTHING."""
    from core.role import PM_HEALER, ROLES

    dagger = _dagger()
    _w0, hero = _hero_knife(dagger, role_mnum=PM_HEALER)
    mon = _typed(PM_GOBLIN)
    w = _world_with(hero, dagger, mon)
    w.hero_role = [r.mnum for r in ROLES].index(PM_HEALER)
    w.mon_state.mvitals[monsndx_of(mon)].died = 60
    # the dagger's base is d1d4 (rnd(4), preset 3 -> 3); the gate
    # refuses the bonus; the recalc's P_DAGGER -2 floors to 1 -> hp 39
    uhitm(w, mon.id, SeqRng(5, 0, 3, 3, 1))
    assert mon.hp == 39


# ------------------------------------------------------------
# the counter writer (C: mon.c 3139-3141, mondead's head)
# ------------------------------------------------------------


def test_monster_death_increments_the_species_kill_counter():
    """C 3139-3141: EVERY monster death bumps ``mvitals[mndx].died``
    by one, whatever killed it (here: a trap, source "trap" -- not the
    hero).  The end-to-end: the counter feeds the Healer bonus."""
    w = make_world()
    g = _typed(PM_GOBLIN, hp=5)
    w.actors[g.id] = g
    before = w.mon_state.mvitals[monsndx_of(g)].died
    apply_damage(w, g.id, 5, DamageType.MELEE, source="trap")
    assert not g.alive
    assert w.mon_state.mvitals[monsndx_of(g)].died == before + 1
    # and the counter is the Healer bonus' observable: 6 dead goblins
    # -> +1 damage on the next stab
    knife = _knife()
    from core.role import PM_HEALER, ROLES

    _w1, hero = _hero_knife(knife, role_mnum=PM_HEALER)
    mon = _typed(PM_GOBLIN)
    w2 = _world_with(hero, knife, mon)
    w2.hero_role = [r.mnum for r in ROLES].index(PM_HEALER)
    w2.mon_state.mvitals[monsndx_of(mon)].died = 12
    uhitm(w2, mon.id, SeqRng(5, 0, 2, 3, 1))
    # 12 // 6 = 2 -> 2 + 2 - 2 = 2 -> hp 38
    assert mon.hp == 38


def test_species_kill_counter_caps_at_255():
    """C 3140's guard ``if (died < 255)``: the counter saturates at
    255 -- one more death changes nothing."""
    w = make_world()
    g = _typed(PM_GOBLIN, hp=5)
    w.actors[g.id] = g
    w.mon_state.mvitals[monsndx_of(g)].died = 255
    apply_damage(w, g.id, 5, DamageType.MELEE, source="trap")
    assert w.mon_state.mvitals[monsndx_of(g)].died == 255


def test_hero_death_does_not_touch_the_counter():
    """The counter is per-SPECIES (monsndx of the dead monster); a hero
    death is not a monster death -- no index, no bump."""
    hero = make_hero()
    w = make_world(hero=hero)
    hp_before = w.mon_state.mvitals[monsndx_of(_typed(PM_GOBLIN))].died
    apply_damage(w, hero.id, 999, DamageType.MELEE, source="trap")
    assert w.mon_state.mvitals[monsndx_of(_typed(PM_GOBLIN))].died == hp_before


def test_counter_counts_iron_golems_separately():
    """The counter is PER-SPECIES: an iron golem death bumps the golem's
    row, never the goblin's."""
    w = make_world()
    g = _typed(PM_IRON_GOLEM, hp=99)
    g2 = _typed(PM_GOBLIN, hp=5)
    # distinct ids for distinct kinds
    g2.id = "mon_goblin_2"
    w.actors[g.id] = g
    w.actors[g2.id] = g2
    apply_damage(w, g.id, 99, DamageType.MELEE, source="trap")
    assert w.mon_state.mvitals[monsndx_of(g)].died == 1
    assert w.mon_state.mvitals[monsndx_of(g2)].died == 0
