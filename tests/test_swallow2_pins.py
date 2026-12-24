"""Wave 252: the swallowed-hero interactions, part 2.

The pins for the three arms the wave landed:

- ``core.teleport.teleds``' was_swallowed head (teleport.c 488-504):
  the ``set_ustuck(0)`` release that clears ``u.uswallow`` /
  ``u.uswldtim`` / ``u.ustuck_mid``, the was_swallowed capture BEFORE
  the release, and the Punished ball re-activation (the swallowed hero
  re-places the pair through teleds' 527-528 placebc tail);
- ``core.adarms.corpse_chance``'s swallowed AT_BOOM arms (mon.c
  3214-3236, over the new ``World.suppress_boom`` containment flag):
  the hero branch ("There is an explosion in your stomach!" + the
  half-physical losehp) and the monster engulfer's branch ("an
  explosion." + the full tmp + the "seems to have indigestion."
  ladder);
- the death-hook CONTAINMENT (scrolls.monster_death_effects honours
  ``World.suppress_boom`` -- C's corpse_chance answers FALSE WITHOUT
  calling mon_explodes for a spore dying inside an engulfer).

C ground truth: mon.c 3184-3254 (corpse_chance), teleport.c 447-573
(teleds), uhitm.c 5063-5070 (the gulpum AD_DGST driver), uhitm.c
4541-4543 (the mhitm dgst gate), explode.c 1022-1071 (mon_explodes --
the die the swallowed arm spends).

Draw budgets: the swallowed AT_BOOM arm spends C's ``d(damn, damd)``
die (the spore's row is damn=4, damd=6 -> d(4, 6) -> FOUR presets, the
port's ``_dice`` draws ``randint(1, 6)`` per die).  The non-swallowed
AT_BOOM path stays DRAW-FREE (the blast rides the death hook's own
roll -- the standing reduction the spore pins ground), so its pin uses
an EMPTY SeqRng as the tripwire.
"""

from conftest import SeqRng, make_hero, make_monster, make_world

from core.adarms import corpse_chance
from core.events import DamageEvent, MessageEvent
from core.monst import MONS, PM_GAS_SPORE, PM_NAMES
from core.objects import O, ObjClass
from core.objects_defs import W_BALL, W_CHAIN
from core.teleport import TELEDS_TELEPORT, teleds
from core.types import DamageType, Item, ObjectType, you


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _spore(pos=(6, 4), hp=8, max_hp=8):
    return make_monster(
        "gas spore",
        pos=pos,
        hp=hp,
        max_hp=max_hp,
        ac=10,
        name="gas spore",
        mdata=MONS[PM_GAS_SPORE],
        m_lev=1,
    )


def _engulfer(pos=(8, 4), hp=20):
    """A monster with an AT_ENGL attack (the swallow holder): an ochre
    jelly (its row carries ``Attack(AT_ENGL, AD_ACID, 3, 6)`` -- C's
    engulfing jelly; the soldier ant has NO AT_ENGL).  The real table
    row rides ``mdata`` so ``attacktype(msw.mdata, AT_ENGL)`` reads it
    (the mswallower fallback's gate)."""
    ptr = MONS[PM_NAMES.index("ochre jelly")]
    assert ptr is not None
    return make_monster(
        "ochre jelly",
        pos=pos,
        hp=hp,
        max_hp=hp,
        ac=10,
        name="ochre jelly",
        mdata=ptr,
        mnum=ptr.pmidx,
    )


def _ball(item_id="ball_0", **kw):
    item = Item(
        id=item_id,
        otype=ObjectType.TOOL,
        name="heavy iron ball",
        otyp=int(O.HEAVY_IRON_BALL),
        oclass=int(ObjClass.BALL),
        owt=480,
    )
    item.owornmask = W_BALL
    for key, value in kw.items():
        setattr(item, key, value)
    return item


def _chain(item_id="chain_0", **kw):
    item = Item(
        id=item_id,
        otype=ObjectType.TOOL,
        name="iron chain",
        otyp=int(O.IRON_CHAIN),
        oclass=int(ObjClass.BALL),
        owt=120,
    )
    item.owornmask = W_CHAIN
    for key, value in kw.items():
        setattr(item, key, value)
    return item


# ------------------------------------------------------------
# teleds' was_swallowed head (teleport.c 488-504)
# ------------------------------------------------------------


def test_teleds_releases_a_swallowed_hero():
    """C 488-489: ``was_swallowed = u.uswallow; set_ustuck(0)`` -- the
    release clears u.ustuck / u.uswallow / u.uswldtim / u.ustuck_mid.
    A swallowed hero who teleports out is expelled (the state is gone;
    C's docrt / the expel display are display no-ops in the port)."""
    hero = make_hero(pos=(6, 4))
    w = make_world(hero=hero)
    hero.stuck = 0
    you(hero).ustuck = "swallower_0"
    you(hero).uswallow = True
    you(hero).uswldtim = 3
    you(hero).ustuck_mid = 1
    ev = teleds(w, SeqRng(), 2, 2, TELEDS_TELEPORT)
    assert hero.pos == (2, 2)
    assert you(hero).uswallow is False
    assert you(hero).uswldtim == 0
    assert you(hero).ustuck is None
    assert you(hero).ustuck_mid == 0
    assert "You materialize in a different location!" in _texts(ev)


def test_teleds_not_swallowed_keeps_the_state_clear():
    """C: a hero who is NOT swallowed still runs set_ustuck(0) (the
    reset_utrap + the stuck clear); the was_swallowed capture is False
    and the Punished arm (498-504) does not fire."""
    hero = make_hero(pos=(6, 4))
    w = make_world(hero=hero)
    hero.stuck = 5
    you(hero).ustuck = None
    you(hero).uswallow = False
    ev = teleds(w, SeqRng(), 2, 2, TELEDS_TELEPORT)
    assert hero.pos == (2, 2)
    assert hero.stuck == 0  # C 487: reset_utrap(FALSE)
    assert you(hero).uswallow is False
    assert "You materialize in a different location!" in _texts(ev)


def test_teleds_swallowed_punished_hero_replaces_the_pair():
    """C 498-504: a PUNISHED swallowed hero re-activates the chain
    (``ball_active = TRUE; ball_still_in_range = allow_drag = FALSE``),
    so the 527-528 placebc tail puts the pair back on the map under the
    hero's NEW square.  The mutation this catches: dropping the
    ``was_swallowed and punished`` arm leaves the pair off the map."""
    hero = make_hero(pos=(6, 4))
    w = make_world(hero=hero)
    hero.stuck = 0
    you(hero).ustuck = "swallower_0"
    you(hero).uswallow = True
    you(hero).uswldtim = 3
    b = _ball()
    c = _chain()
    w.items[b.id] = b
    w.items[c.id] = c
    you(hero).uball = b.id
    you(hero).uchain = c.id
    # the pair is OFF the map while swallowed (C's unplacebc state)
    b.pos = None
    c.pos = None
    b.carrier = None
    c.carrier = None
    teleds(w, SeqRng(), 2, 2, TELEDS_TELEPORT)
    # the 527-528 tail placed the pair under the hero's new square
    assert b.pos == (2, 2)
    assert c.pos == (2, 2)


# ------------------------------------------------------------
# corpse_chance's swallowed AT_BOOM arms (mon.c 3214-3236)
# ------------------------------------------------------------


def test_corpse_chance_swallowed_hero_spore_stomach_explosion():
    """C 3217-3222: a gas spore dying inside the HERO's gullet is
    contained -- "There is an explosion in your stomach!" and
    ``losehp(Maybe_Half_Phys(tmp))``.  The die is C's ``d(4, 6)``
    (damn=4, damd=6 -> four randint(1, 6) draws); the port's
    Maybe_Half_Phys life-tube halving is the standing named skip, so
    the amount is the plain half-up of tmp (the spore's blast is
    AD_PHYS -> the port's MELEE stand-in).

    SeqRng(2, 2, 2, 2): d(4, 6) = 2 + 2 + 2 + 2 = 8 (the port's
    ``_dice`` pops the presets VERBATIM per die); half-up = 4."""
    hero = make_hero(pos=(6, 4), hp=25)
    w = make_world(hero=hero)
    spore = _spore()
    w.actors[spore.id] = spore
    chance, ev = corpse_chance(w, spore, hero, SeqRng(2, 2, 2, 2), was_swallowed=True)
    assert chance is False
    assert "There is an explosion in your stomach!" in _texts(ev)
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1
    assert dmg[0].target == hero.id
    assert dmg[0].amount == 4  # d(4, 6) = 8, half-up
    assert "explosion" in dmg[0].source  # C's svk.killer.name


def test_corpse_chance_swallowed_monster_engulfer_indigestion():
    """C 3223-3234: a spore dying inside a MONSTER engulfer is also
    contained -- the hero hears "an explosion." (You_hear), the
    engulfer takes the FULL tmp (``magr->mhp -= tmp``) and, if it
    survives and is seen, "seems to have indigestion.".

    SeqRng(2, 2, 2, 2): d(4, 6) = 8 -> the engulfer takes 8."""
    hero = make_hero(pos=(6, 4), hp=25)
    w = make_world(hero=hero)
    engulfer = _engulfer()
    w.actors[engulfer.id] = engulfer
    spore = _spore(pos=(8, 4))
    w.actors[spore.id] = spore
    # C's canseemon(magr) gates the "indigestion." line -- the bare
    # test world sees nothing until a vision recalc runs (the
    # test_scroll._seen shape)
    from core.vision import vision_recalc

    vision_recalc(w)
    chance, ev = corpse_chance(
        w, spore, engulfer, SeqRng(2, 2, 2, 2), was_swallowed=True
    )
    assert chance is False
    assert "You hear an explosion." in _texts(ev)
    dmg = [e for e in ev if isinstance(e, DamageEvent)]
    assert len(dmg) == 1
    assert dmg[0].target == engulfer.id
    assert dmg[0].amount == 8  # the FULL tmp (C's mhp -= tmp)
    # C 3231-3233: pline_mon(magr, "%s seems to have indigestion.",
    # Monnam(magr)) -- the port's Monnam reads "the <name>"
    assert "the ochre jelly seems to have indigestion." in _texts(ev)


def test_corpse_chance_mswallower_fallback_fills_in_magr():
    """C 3194-3195: ``if (!magr && gm.mswallower && attacktype(...,
    AT_ENGL)) magr = gm.mswallower, was_swallowed = TRUE`` -- the
    caller passes NO killer and the mswallower global fills it in.  The
    engulfer is the mswallower here, so its indigestion arm fires."""
    hero = make_hero(pos=(6, 4), hp=25)
    w = make_world(hero=hero)
    engulfer = _engulfer()
    w.actors[engulfer.id] = engulfer
    spore = _spore()
    w.actors[spore.id] = spore
    w.mswallower = engulfer.id
    from core.vision import vision_recalc

    vision_recalc(w)
    chance, ev = corpse_chance(w, spore, None, SeqRng(2, 2, 2, 2))
    assert chance is False
    assert "You hear an explosion." in _texts(ev)
    assert "the ochre jelly seems to have indigestion." in _texts(ev)


def test_corpse_chance_non_swallowed_spore_is_draw_free_false():
    """C 3238-3239 (the non-swallowed arm): the blast rides the death
    hook, so corpse_chance itself answers FALSE WITHOUT spending the
    die (the standing draw-free reduction the spore pins ground).  An
    EMPTY SeqRng is the tripwire: a draw on this path would exhaust it."""
    hero = make_hero(pos=(6, 4), hp=25)
    w = make_world(hero=hero)
    spore = _spore()
    w.actors[spore.id] = spore
    chance, ev = corpse_chance(w, spore, None, SeqRng())
    assert chance is False
    assert ev == []


def test_corpse_chance_lottery_unchanged_for_a_plain_monster():
    """The non-AT_BOOM lottery (C 3249-3253) is unchanged: the goblin's
    ``rn2(tmp)`` is the only draw.  The goblin's geno is G_GENO | 2 ->
    (geno & G_FREQ) = 2, NOT < 2; not verysmall -> tmp = 2.  Preset 0
    answers True, preset 1 False (rn2 answers preset % 2)."""
    hero = make_hero(pos=(6, 4), hp=25)
    w = make_world(hero=hero)
    ptr = MONS[PM_NAMES.index("goblin")]
    assert ptr is not None
    gob = make_monster(
        "goblin",
        pos=(8, 4),
        hp=8,
        max_hp=8,
        ac=10,
        mdata=ptr,
        mnum=ptr.pmidx,
    )
    w.actors[gob.id] = gob
    chance, _e = corpse_chance(w, gob, None, SeqRng(0))
    assert chance is True
    chance, _e = corpse_chance(w, gob, None, SeqRng(2))
    assert chance is False


# ------------------------------------------------------------
# the death-hook containment (scrolls.monster_death_effects)
# ------------------------------------------------------------


def test_suppress_boom_flag_suppresses_the_death_hook():
    """C 3214-3236: a spore dying inside an engulfer is CONTAINED --
    corpse_chance answers FALSE WITHOUT calling mon_explodes.  The
    port's death hook (rules.apply_damage -> scrolls.
    monster_death_effects) fires BEFORE the caller's corpse_chance, so
    World.suppress_boom rides the window and the hook honours it (reads
    + clears the flag): NO "Boom!" line and NO blast damage."""
    from core.rules import apply_damage

    hero = make_hero(pos=(6, 4), hp=25)
    w = make_world(hero=hero)
    spore = _spore(pos=(7, 4))  # adjacent to the hero
    w.actors[spore.id] = spore
    w.suppress_boom = True
    ev = apply_damage(
        w,
        spore.id,
        999,
        DamageType.MELEE,
        "player",
        message=False,
        rng=SeqRng(2, 2, 2, 2),
    )
    assert "Boom!" not in _texts(ev)
    assert hero.hp == 25  # contained -- no blast damage
    assert w.suppress_boom is False  # the hook cleared the flag


def test_without_suppress_boom_the_spore_explodes():
    """The control: with the flag CLEAR the same spore death explodes
    (the standing death-hook behaviour -- the "Boom!" line and the
    adjacent hero's caught-in damage).  The blast walk spends one
    ``resist()`` lottery die per LIVE monster on a blast square; the
    hero is not a monster, so the only draw is the die itself."""
    from core.rules import apply_damage

    hero = make_hero(pos=(6, 4), hp=25)
    w = make_world(hero=hero)
    spore = _spore(pos=(7, 4))
    w.actors[spore.id] = spore
    ev = apply_damage(
        w,
        spore.id,
        999,
        DamageType.MELEE,
        "player",
        message=False,
        rng=SeqRng(2, 2, 2, 2),
    )
    assert "Boom!" in _texts(ev)
    assert hero.hp < 25  # the blast caught the adjacent hero
