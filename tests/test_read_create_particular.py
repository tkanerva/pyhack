"""PLAN-ITEMS phase E wave E2 pins: the create_particular family
(read.c 3137-3409) -- the parse, the creation loop, and the
cant_revive substitution.

C ground truth: src/read.c.  Wizard-only: the entry point
(create_particular's 5-try getlin ladder) stays a named `wizard`
row until a wizard mode exists; the parse + creation helpers are
pinned directly.
"""

from core.monst import PM_NAMES
from core.monst_defs import (
    FEMALE,
    MALE,
    MAXMCLASSES,
    MGender,
    PM_GIANT_ANT,
    PM_LONG_WORM,
    PM_SHOPKEEPER,
    PM_STALKER,
    S_KOBOLD,
)
from core.scrolls import (
    cant_revive,
    create_particular_creation,
    create_particular_parse,
)
from conftest import make_world


class _PickRng:
    """All-zero C-shaped stream (test_scroll.py's precedent): rn2
    answers 0, rnd / rn1 / d / randint ride the same stream."""

    def _draw(self, x):
        return 0 % x if x else 0

    def rn2(self, x):
        return self._draw(x)

    def rnd(self, x):
        return self._draw(x) + 1

    def rn1(self, x, y):
        return self._draw(x) + y

    def d(self, n, x):
        return n + sum(self._draw(x) for _ in range(n))

    def randint(self, a, b):
        return a + self._draw(b - a + 1)

    def choice(self, seq):
        return seq[0]


def _parse(world, string_):
    return create_particular_parse(world, world.hero, string_)


# ------------------------------------------------------------
# create_particular_parse (read.c 3137-3250)
# ------------------------------------------------------------


def test_parse_quantity_and_multi_default():
    """C 3146 / 3156-3161: the quantity is a leading digit run, else
    1 + gm.multi (only when multi > 0)."""
    w = make_world()
    data, _ = _parse(w, "giant ant")
    assert data.quan == 1
    data, _ = _parse(w, "3 giant ants")
    assert data.quan == 3
    w.multi = 2
    data, _ = _parse(w, "giant ant")
    assert data.quan == 3


def test_parse_quan_limit_cap():
    """C 3163-3167: a quantity above QUAN_LIMIT (ROWNO * (COLNO - 1)
    -- the demo map's 8 * 11 = 88) caps to QUAN_LIMIT minus the
    census (0 on a fresh world)."""
    w = make_world()
    data, _ = _parse(w, "999999 giant ant")
    assert data.quan == 88


def test_parse_keywords_blanking():
    """C 3170-3195: saddled / sleeping / invisible / hidden /
    female-then-male keywords blank out case-insensitively, so the
    remaining name still resolves; the flags ride the data."""
    w = make_world()
    data, _ = _parse(w, "tame sleeping invisible hidden female goblin")
    assert data is not None
    assert data.which == PM_NAMES.index("goblin")
    assert data.fem == FEMALE
    assert (data.maketame, data.sleeping, data.invisible, data.hidden) == (
        True,
        True,
        True,
        True,
    )
    data, _ = _parse(w, "SADDLED dragon")
    assert data.saddled and data.monclass == 30  # the dragon class


def test_parse_gender_conflict_recorded():
    """C 3221-3226: an explicit gender term against a gendered name
    records the conflict in genderconf (the creation loop then lets
    the explicit term win); a matching gender records nothing."""
    w = make_world()
    data, _ = _parse(w, "male cavewoman")
    assert (data.which, data.fem, data.genderconf) == (333, MALE, FEMALE)
    data, _ = _parse(w, "female cavewoman")
    assert (data.fem, data.genderconf) == (FEMALE, -1)
    data, _ = _parse(w, "goblin")
    assert data.fem == MGender.NEUTRAL


def test_parse_class_and_special_adjustments():
    """C 3230-3248: a bare class letter names the class (which resets
    to the hero's mnum), 'I' maps to the stalker, '~' to the long
    worm, and an unknown answer answers None."""
    w = make_world()
    data, _ = _parse(w, "k")
    assert (data.monclass, data.which) == (S_KOBOLD, -1)
    data, _ = _parse(w, "I")
    assert (data.which, data.monclass) == (PM_STALKER, MAXMCLASSES)
    data, _ = _parse(w, "~")
    assert (data.which, data.monclass) == (PM_LONG_WORM, MAXMCLASSES)
    data, _ = _parse(w, "zzz")
    assert data is None
    data, _ = _parse(w, "*")
    assert data is None  # not wizard mode


def test_parse_wizard_random():
    """C 3209-3211: `*` / `random` is a wizard-mode answer."""
    w = make_world()
    w.wizard = True
    data, _ = _parse(w, "*")
    assert data.randmonst
    data, _ = _parse(w, "random")
    assert data.randmonst


def test_parse_disposition_prefix():
    """C 3198-3207: the leading tame / peaceful / hostile prefix
    sets the disposition and is consumed before the name."""
    w = make_world()
    data, _ = _parse(w, "peaceful dragon")
    assert data.makepeaceful and data.monclass == 30
    data, _ = _parse(w, "hostile orc")
    assert data.makehostile and data.which == PM_NAMES.index("orc")


# ------------------------------------------------------------
# create_particular_creation (read.c 3252-3358)
# ------------------------------------------------------------


def test_creation_makes_the_named_species():
    """C 3316: makemon at the hero's square for each quantity."""
    w = make_world()
    data, _ = _parse(w, "2 giant ants")
    made, _ = create_particular_creation(w, w.hero, data, _PickRng())
    assert made
    assert len([a for a in w.actors.values() if not a.is_hero]) == 2
    assert all(
        a.mdata.pmidx == PM_GIANT_ANT for a in w.actors.values() if not a.is_hero
    )


def test_creation_tame_sleeping_and_peaceful_arms():
    """C 3325-3343: tame goes through tamedog, peaceful sets
    mpeaceful, and sleeping sets msleeping."""
    w = make_world()
    data, _ = _parse(w, "tame goblin")
    create_particular_creation(w, w.hero, data, _PickRng())
    goblin = next(a for a in w.actors.values() if a.name == "goblin")
    assert goblin.mtame > 0 and goblin.mpeaceful and goblin.edog is not None
    data, _ = _parse(w, "sleeping goblin")
    create_particular_creation(w, w.hero, data, _PickRng())
    assert any(a.name == "goblin" and a.sleeping == 1 for a in w.actors.values())
    data, _ = _parse(w, "peaceful dragon")
    create_particular_creation(w, w.hero, data, _PickRng())
    # mkclass's all-zero stream answers the class's weakest species
    # (gray dragon); the peaceful arm sets mpeaceful on it.
    assert any(
        a.mdata is not None
        and a.mdata.pmidx == PM_NAMES.index("gray dragon")
        and a.mpeaceful
        for a in w.actors.values()
    )


def test_creation_cant_revive_substitutes_a_shopkeeper():
    """C 3263-3273: cant_revive turns a shopkeeper into a human
    zombie (the default, force=False); force=True keeps the
    shopkeeper."""
    w = make_world()
    data, _ = _parse(w, "shopkeeper")
    assert data.which == PM_SHOPKEEPER
    create_particular_creation(w, w.hero, data, _PickRng())
    assert any(
        a.mdata is not None and a.mdata.pmidx == PM_NAMES.index("human zombie")
        for a in w.actors.values()
        if not a.is_hero
    )
    w2 = make_world()
    data2, _ = _parse(w2, "shopkeeper")
    create_particular_creation(w2, w2.hero, data2, _PickRng(), force=True)
    assert any(
        a.mdata is not None and a.mdata.pmidx == PM_SHOPKEEPER
        for a in w2.actors.values()
        if not a.is_hero
    )


def test_cant_revive_stays_the_revival_ladder():
    """C 3112-3135 (the E-core port, pinned here for the creation
    call site): a guard becomes a human zombie."""
    from core.minion import PM_GUARD
    from core.monst_defs import PM_HUMAN_ZOMBIE

    assert cant_revive(PM_GUARD, False, None) == (PM_HUMAN_ZOMBIE, True)
