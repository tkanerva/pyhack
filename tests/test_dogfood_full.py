"""Tests for the typed-food-rows wave: the FULL `dogfood` switch (src/
dog.c 999-1138) and the `same_race` port (src/mondata.c 771-871).

The Wave-73 `dogfood` was a documented reduction (the corpse / carrot /
pancake rows only).  This wave lands C's full per-otyp switch: the meat
rows, the EGG arm with the pyrolisk poison, the CORPSE arm's aged /
acidic / poisonous POISON arms + the vegan / humanoid-cannibal /
generic rows, the green-slime / garlic / tin / apple / carrot / banana
arms, the `> SLIME_MOLD` default with the starving ACCFOOD upgrade, the
ghoul arm (the aged-corpse DOGFOOD / stale-egg CADAVER rows), the
starving / mblind heads and the non-food default tail (the
strangulation-amulet / slow-digestion TABU, the silver / cube /
metallivorous arms, the ROCK -> UNDEF fallthrough).

Draw discipline: every dogfood call spends ONE obj_resists die (C's
`obj_resists(obj, 0, 95)` lottery, C 1008) EXCEPT a Rider corpse /
invocation tool (the mkobj TRUE arms, no lottery).  A preset of 99 does
NOT resist, so the food arms run.
"""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import dogmove, mondata
from core.monst import MONS, PM_NAMES
from core.objects import O
from core.types import Item, Monster


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    return make_monster(
        kind=kind,
        pos=pos,
        name=kind.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        lev=1,
        **kw,
    )


def _typed(w, i, otyp: int, pos, quan=1, corpsenm=None, age=0) -> Item:
    from core.mkobj import coarse_otype
    from core.objects import OBJECTS

    row = OBJECTS[otyp]
    it = Item(
        id=f"f_{i}",
        otype=coarse_otype(otyp),
        name=row.name if row.name is not None else f"object {i}",
        otyp=otyp,
        oclass=int(row.oclass),
        quan=quan,
        pos=pos,
        lev=1,
        dknown=True,
        corpsenm=corpsenm if corpsenm is not None else -1,
        age=age,
    )
    w.items[it.id] = it
    return it


def _world(monsters=(), items=(), hero=None, map_=None):
    w = make_world(
        map=map_ or make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
        items=items,
    )
    w.lev = 1
    return w


# ------------------------------------------------------------
# the per-otyp switch (C: dog.c 1058-1114)
# ------------------------------------------------------------


def test_meatball_is_dogfood_for_a_carnivore():
    """C 1059-1064: the meat rows are DOGFOOD for a carnivore, MANFOOD
    otherwise.  The dog row carries M1_CARNIVORE (monst_data 1316);
    the human row carries M1_OMNIVORE = CARNIVORE | HERBIVORE
    (monst_defs 475), so C's `carni ? DOGFOOD : MANFOOD` reads DOGFOOD
    for the human TOO (the standing omnivore lesson)."""
    w = _world()
    dog = _mon("dog", mtame=1)
    meatball = _typed(w, 1, int(O.MEATBALL), (8, 5))
    assert dogmove.dogfood(w, dog, meatball, SeqRng(99)) == dogmove.DOGFOOD
    # a non-carnivore / non-herbivore never reaches the meat arm (C
    # 1035's gate) -- the MANFOOD side is fixture-reachable only by a
    # row that carries NEITHER flag (none in the port); the human (an
    # omnivore) reads DOGFOOD through the carni disjunct
    human = _mon("human", mtame=1)
    assert dogmove.dogfood(w, human, meatball, SeqRng(99)) == dogmove.DOGFOOD


def test_pyrolisk_egg_poisons_a_non_fire_lover():
    """C 1065-1068: a pyrolisk egg is POISON unless the eater likes
    fire.  The dog is not fire-loving; the fire vortex IS -- but the
    vortex row carries NEITHER CARNIVORE nor HERBIVORE, so C 1035's
    gate fires FIRST and the egg is APPORT for it (the fire arm never
    runs; the POISON answer is pinned through the dog)."""
    w = _world()
    dog = _mon("dog", mtame=1)
    pyro_egg = _typed(w, 1, int(O.EGG), (8, 5), corpsenm=PM_NAMES.index("pyrolisk"))
    assert dogmove.dogfood(w, dog, pyro_egg, SeqRng(99)) == dogmove.POISON
    vortex = _mon("fire vortex", mtame=1)
    assert dogmove.dogfood(w, vortex, pyro_egg, SeqRng(99)) == dogmove.APPORT


def test_fresh_corpse_is_cadaever_for_a_carnivore():
    """C 1069-1089: a FRESH non-vegan non-cannibal corpse is CADAVER
    for a carnivore, MANFOOD otherwise (the Wave-73 stand-in's DOGFOOD
    was the reduction).  A vegan corpse is CADAVER for a herbivore."""
    w = _world()
    dog = _mon("dog", mtame=1)
    corpse = _typed(w, 1, int(O.CORPSE), (8, 5), corpsenm=PM_NAMES.index("goblin"))
    assert dogmove.dogfood(w, dog, corpse, SeqRng(99)) == dogmove.CADAVER
    # the human is an OMNIVORE (carni disjunct): CADAVER too (the
    # MANFOOD side needs a row with NEITHER flag -- none in the port)
    human = _mon("human", mtame=1)
    assert dogmove.dogfood(w, human, corpse, SeqRng(99)) == dogmove.CADAVER
    # a vegan corpse (the gelatinous cube row is S_BLOB, vegan): the
    # cube row ALSO carries M1_ACID, so C 1073's acidic arm fires FIRST
    # for a non-acid-resisting eater (POISON) -- the vegan arm is only
    # reachable for an acid-resistant eater.  Pin both facts:
    cube_corpse = _typed(
        w, 2, int(O.CORPSE), (8, 6), corpsenm=PM_NAMES.index("gelatinous cube")
    )
    human2 = _mon("human", mtame=1)
    assert dogmove.dogfood(w, human2, cube_corpse, SeqRng(99)) == dogmove.POISON
    # an acid-resistant eater that PASSES the C 1035 gate reaches the
    # vegan arm: the xorn row carries MR_ACID... but NOT a diet flag
    # (the gate fires first -- APPORT).  The green slime row carries
    # BOTH M1_ACID and M1_OMNIVORE: it resists acid AND passes the
    # gate, so it reads the vegan arm -- CADAVER (herbi)
    green = _mon("green slime", mtame=1)
    assert dogmove.dogfood(w, green, cube_corpse, SeqRng(99)) == dogmove.CADAVER


def test_aged_corpse_is_poison():
    """C 1070-1075: a corpse aged >= 50 turns (peek_at_iced_corpse_age
    + 50 <= svm.moves; the port reads Item.age, no ice) is POISON --
    UNLESS the species is a lizard / lichen (the fresh-meat exemption)
    or the eater is a fungus (the mlet test)."""
    w = _world()
    dog = _mon("dog", mtame=1)
    w.turn = 100
    old = _typed(w, 1, int(O.CORPSE), (8, 5), corpsenm=PM_NAMES.index("goblin"), age=0)
    # the fixture's age 0 at turn 100: 100 - 0 >= 50 -> POISON
    assert dogmove.dogfood(w, dog, old, SeqRng(99)) == dogmove.POISON
    # a young corpse (age 90 at turn 100: 10 turns old) is NOT aged
    young = _typed(
        w, 2, int(O.CORPSE), (8, 6), corpsenm=PM_NAMES.index("goblin"), age=90
    )
    assert dogmove.dogfood(w, dog, young, SeqRng(99)) == dogmove.CADAVER
    # the lizard exemption: an aged lizard corpse is NOT aged-poison
    lizard = _typed(
        w, 3, int(O.CORPSE), (8, 7), corpsenm=PM_NAMES.index("lizard"), age=0
    )
    assert dogmove.dogfood(w, dog, lizard, SeqRng(99)) != dogmove.POISON


def test_poisonous_corpse_poisons_a_non_resister():
    """C 1073-1074: a poisonous corpse (M1_POIS: the gnome zombie row
    carries it) is POISON for a non-poison-resisting eater.  The dog
    row carries NO poison resistance."""
    w = _world()
    dog = _mon("dog", mtame=1)
    corpse = _typed(
        w, 1, int(O.CORPSE), (8, 5), corpsenm=PM_NAMES.index("gnome zombie")
    )
    assert dogmove.dogfood(w, dog, corpse, SeqRng(99)) == dogmove.POISON


def test_humanoid_cannibal_corpse_is_tabu():
    """C 1082-1087: a humanoid pet refuses its own kind's corpse
    (TABU) unless starving AND carnivorous AND not an elf (the ACCFOOD
    upgrade).  The dog is not humanoid -> the generic CADAVER arm."""
    w = _world()
    human = _mon("human", mtame=1)
    corpse = _typed(w, 1, int(O.CORPSE), (8, 5), corpsenm=PM_NAMES.index("human"))
    # same_race(human, human) -> the cannibal arm -> TABU
    assert dogmove.dogfood(w, human, corpse, SeqRng(99)) == dogmove.TABU
    # a starving carnivorous humanoid eats it: the ACCFOOD upgrade
    starving = _mon("human", mtame=1, mhpmax_penalty=2)
    assert dogmove.dogfood(w, starving, corpse, SeqRng(99)) == dogmove.ACCFOOD
    # a NON-same-race humanoid corpse (the orc row is M2_ORC, the
    # human is M2_HUMAN): the generic arm
    orc = _mon("orc", mtame=1)
    assert dogmove.dogfood(w, orc, corpse, SeqRng(99)) == dogmove.CADAVER


def test_green_slime_and_garlic_and_tin_rows():
    """C 1090-1098: the green-slime glob is ACCFOOD for a slimeproof
    eater else POISON; the garlic clove is MANFOOD (ACCFOOD for a
    herbivore or a starving pet, TABU for the undead); the tin is
    ACCFOOD for a metallivore, MANFOOD otherwise."""
    w = _world()
    dog = _mon("dog", mtame=1)
    slime = _typed(w, 1, int(O.GLOB_OF_GREEN_SLIME), (8, 5))
    # the dog is not slimeproof and not starving: POISON
    assert dogmove.dogfood(w, dog, slime, SeqRng(99)) == dogmove.POISON
    # a slimeproof eater that PASSES the C 1035 gate: the fire vortex
    # row carries neither CARNIVORE nor HERBIVORE, so the gate fires
    # first (APPORT -- the slime arm never runs; the standing
    # no-omnivore-free-row lesson).  The green slime row itself is
    # M1_OMNIVORE: it reads the slime arm as ACCFOOD (slimeproof)
    green = _mon("green slime", mtame=1)
    assert dogmove.dogfood(w, green, slime, SeqRng(99)) == dogmove.ACCFOOD
    garlic = _typed(w, 2, int(O.CLOVE_OF_GARLIC), (8, 6))
    assert dogmove.dogfood(w, dog, garlic, SeqRng(99)) == dogmove.MANFOOD
    # the undead garlic arm is FIXTURE-UNREACHABLE in the port: C
    # 1035's carni/herbi gate runs BEFORE the garlic arm, and every
    # undead row in the port carries NEITHER diet flag (the standing
    # unrepresented-row rule -- the Wave-78 lesson's mirror), so an
    # undead eater always answers APPORT at the gate.  The gnome
    # zombie row (M2_UNDEAD | M1_POIS, no diet flag) pins that:
    zombie = _mon("gnome zombie", mtame=1)
    assert dogmove.dogfood(w, zombie, garlic, SeqRng(99)) == dogmove.APPORT
    tin = _typed(w, 3, int(O.TIN), (8, 7))
    assert dogmove.dogfood(w, dog, tin, SeqRng(99)) == dogmove.MANFOOD
    # the metallivorous tin arm: the rust monster row carries
    # M1_METALLIVORE but NO diet flag (C 1035's gate fires first --
    # APPORT).  The xorn row carries M1_METALLIVORE + no diet flag
    # either; the rock mole row likewise.  NO ported metallivorous row
    # carries a diet flag, so the ACCFOOD tin answer is
    # fixture-unreachable (the standing unrepresented-row rule) --
    # pinned through the gate instead:
    rust = _mon("rust monster", mtame=1)
    assert dogmove.dogfood(w, rust, tin, SeqRng(99)) == dogmove.APPORT


def test_apple_carrot_banana_rows():
    """C 1099-1108: the apple is DOGFOOD for a herbivore; the carrot is
    DOGFOOD for a herbivore OR a blind eater; the banana is DOGFOOD for
    a yeti-herbivore.  A plain carnivore gets MANFOOD (the
    typed-food-rows wave's re-ground of the Wave-73 stand-in)."""
    w = _world()
    dog = _mon("dog", mtame=1)
    apple = _typed(w, 1, int(O.APPLE), (8, 5))
    carrot = _typed(w, 2, int(O.CARROT), (8, 6))
    banana = _typed(w, 3, int(O.BANANA), (8, 7))
    assert dogmove.dogfood(w, dog, apple, SeqRng(99)) == dogmove.MANFOOD
    assert dogmove.dogfood(w, dog, carrot, SeqRng(99)) == dogmove.MANFOOD
    assert dogmove.dogfood(w, dog, banana, SeqRng(99)) == dogmove.MANFOOD
    # a BLIND carnivore eats the carrot as DOGFOOD (C 1041-1042)
    blind_dog = _mon("dog", mtame=1, blind=5)
    assert dogmove.dogfood(w, blind_dog, carrot, SeqRng(99)) == dogmove.DOGFOOD
    # a herbivore (the human row) eats all three
    human = _mon("human", mtame=1)
    assert dogmove.dogfood(w, human, apple, SeqRng(99)) == dogmove.DOGFOOD
    assert dogmove.dogfood(w, human, carrot, SeqRng(99)) == dogmove.DOGFOOD
    assert dogmove.dogfood(w, human, banana, SeqRng(99)) == dogmove.ACCFOOD


def test_starving_pet_upgrades_the_default_row():
    """C 1109-1113: the default arm -- a STARVING pet upgrades to
    ACCFOOD whatever the row.  The pancake (no switch arm in C) takes
    the default with the SLIME_MOLD split: the pancake is AFTER slime
    mold in C's objects.h order, so the carnivore side reads ACCFOOD
    for the dog; starving upgrades a herbivore's row to ACCFOOD too."""
    w = _world()
    dog = _mon("dog", mtame=1, mhpmax_penalty=2)
    pancake = _typed(w, 1, int(O.PANCAKE), (8, 5))
    assert dogmove.dogfood(w, dog, pancake, SeqRng(99)) == dogmove.ACCFOOD
    plain = _mon("dog", mtame=1)
    # the pancake is AFTER slime mold in C's objects.h order -> the
    # carnivore side of the default's split: ACCFOOD for the dog too
    # (the MANFOOD side needs a row with NEITHER flag)
    assert dogmove.dogfood(w, plain, pancake, SeqRng(99)) == dogmove.ACCFOOD
    human = _mon("human", mtame=1)
    assert dogmove.dogfood(w, human, pancake, SeqRng(99)) == dogmove.ACCFOOD


# ------------------------------------------------------------
# the ghoul arm (C: dog.c 1044-1056)
# ------------------------------------------------------------


def test_ghoul_eats_aged_corpses_and_stale_eggs():
    """C 1047-1056: the ghoul arm -- an AGED corpse (age + 50 <=
    svm.moves, not a lizard / lichen) is DOGFOOD; a fresh one is
    ACCFOOD when starving and non-vegan else POISON.  A stale egg
    (> 2 * MAX_EGG_HATCH_TIME old) is CADAVER; a fresh egg is ACCFOOD
    when starving else POISON.  Any other food is TABU."""
    w = _world()
    ghoul = _mon("ghoul", mtame=1)
    w.turn = 100
    old = _typed(w, 1, int(O.CORPSE), (8, 5), corpsenm=PM_NAMES.index("goblin"), age=0)
    assert dogmove.dogfood(w, ghoul, old, SeqRng(99)) == dogmove.DOGFOOD
    fresh = _typed(
        w, 2, int(O.CORPSE), (8, 6), corpsenm=PM_NAMES.index("goblin"), age=95
    )
    # fresh + not starving -> POISON
    assert dogmove.dogfood(w, ghoul, fresh, SeqRng(99)) == dogmove.POISON
    # fresh + starving + non-vegan -> ACCFOOD
    starving = _mon("ghoul", mtame=1, mhpmax_penalty=2)
    assert dogmove.dogfood(w, starving, fresh, SeqRng(99)) == dogmove.ACCFOOD
    # a stale egg (age 0 at turn 500: 500 > 400) is CADAVER
    w.turn = 500
    stale = _typed(w, 3, int(O.EGG), (8, 7), corpsenm=PM_NAMES.index("goblin"), age=0)
    assert dogmove.dogfood(w, ghoul, stale, SeqRng(99)) == dogmove.CADAVER
    fresh_egg = _typed(
        w, 4, int(O.EGG), (8, 8), corpsenm=PM_NAMES.index("goblin"), age=450
    )
    assert dogmove.dogfood(w, ghoul, fresh_egg, SeqRng(99)) == dogmove.POISON
    # a non-corpse / non-egg food is TABU for a ghoul
    carrot = _typed(w, 5, int(O.CARROT), (8, 9))
    assert dogmove.dogfood(w, ghoul, carrot, SeqRng(99)) == dogmove.TABU


# ------------------------------------------------------------
# the non-food default tail (C: dog.c 1115-1137)
# ------------------------------------------------------------


def test_strangulation_amulet_and_slow_digestion_are_tabu():
    """C 1116-1118: the strangulation amulet and the ring of slow
    digestion are TABU (never carried)."""
    w = _world()
    dog = _mon("dog", mtame=1)
    amulet = _typed(w, 1, int(O.AMULET_OF_STRANGULATION), (8, 5))
    assert dogmove.dogfood(w, dog, amulet, SeqRng(99)) == dogmove.TABU
    ring = _typed(w, 2, int(O.RIN_SLOW_DIGESTION), (8, 6))
    assert dogmove.dogfood(w, dog, ring, SeqRng(99)) == dogmove.TABU


def test_metallivorous_pet_ranks_metal():
    """C 1123-1128: a metallivorous pet ranks a metallic item -- a
    NON-rustproof ferrous metal (rustprone, not oerodeproof) is
    DOGFOOD, the rest ACCFOOD.  The iron chain row is IRON material
    (rustprone); the heavy iron ball too.  A non-metallivore pet falls
    to the port's UNDEF tail (C's APPORT arm for BALL / CHAIN is the
    standing named skip -- the nofetch classes never reach dog_goal's
    goal arm anyway)."""
    w = _world()
    rust = _mon("rust monster", mtame=1)
    chain = _typed(w, 1, int(O.IRON_CHAIN), (8, 5))
    assert dogmove.dogfood(w, rust, chain, SeqRng(99)) == dogmove.DOGFOOD
    # the rust monster EXEMPT from the rustprone preference: a
    # rustproofed iron item is ACCFOOD for it, but the gate's
    # `is_rustprone || mptr != PM_RUST_MONSTER` still admits it
    chain.oerodeproof = True
    assert dogmove.dogfood(w, rust, chain, SeqRng(99)) == dogmove.ACCFOOD


def test_plain_non_food_is_undef():
    """C 1129-1136: the port's tail -- a plain non-food item is UNDEF
    (the port's UNDEF tail; C's APPORT arm for BALL / CHAIN is the
    standing named skip -- the nofetch classes never reach dog_goal's
    goal arm anyway).  The cursed / ROCK cases stay UNDEF too."""
    w = _world()
    dog = _mon("dog", mtame=1)
    dagger = _typed(w, 1, int(O.DAGGER), (8, 5))
    assert dogmove.dogfood(w, dog, dagger, SeqRng(99)) == dogmove.UNDEF
    dagger.cursed = True
    assert dogmove.dogfood(w, dog, dagger, SeqRng(99)) == dogmove.UNDEF


# ------------------------------------------------------------
# same_race (C: mondata.c 771-871)
# ------------------------------------------------------------


def test_same_race_player_races():
    """C 777-787: the player races match by their own predicates --
    human vs human TRUE, human vs orc FALSE, elf vs elf TRUE."""
    human = _row("human")
    orc = _row("orc")
    elf = _row("elf")
    assert mondata.same_race(human, human)
    assert not mondata.same_race(human, orc)
    assert mondata.same_race(elf, elf)


def test_same_race_undead_arms():
    """C 826-840: the undead arms -- a zombie matches a zombie (the
    S_ZOMBIE mlet arm is per-MLET, not per-base -- C's own "less
    precise" reading); a living monster does NOT match its zombie
    form (the player-race head fires first and the zombie row carries
    no M2_HUMAN)."""
    kobold = _row("kobold")
    kobold_zombie = _row("kobold zombie")
    assert mondata.same_race(kobold, kobold_zombie)  # the S_KOBOLD group
    human = _row("human")
    human_zombie = _row("human zombie")
    # C 777-787: the player-race head fires FIRST -- the human zombie
    # row carries NO M2_HUMAN (C's own row), so same_race(human,
    # human_zombie) is FALSE
    assert not mondata.same_race(human, human_zombie)
    # two zombies of different bases DO match: C 826-828's S_ZOMBIE
    # mlet arm is per-MLET, not per-base
    gnome_zombie = _row("gnome zombie")
    assert mondata.same_race(human_zombie, gnome_zombie)
    # a vampire matches a vampire (the S_VAMPIRE mlet arm)
    vampire = _row("vampire")
    assert mondata.same_race(vampire, vampire)


def test_same_race_growth_pairs_are_explicit():
    """C 859-866: the gargoyle / bee / long-worm pairs are explicit
    arms (the port skips the growth-table walk, so these carry the
    pair tests): gargoyle vs winged gargoyle TRUE, killer bee vs queen
    bee TRUE, long worm vs baby long worm TRUE."""
    gargoyle = _row("gargoyle")
    winged = _row("winged gargoyle")
    assert mondata.same_race(gargoyle, winged)
    bee = _row("killer bee")
    queen = _row("queen bee")
    assert mondata.same_race(bee, queen)
    worm = _row("long worm")
    baby = _row("baby long worm")
    assert mondata.same_race(worm, baby)


def test_same_race_different_species_is_false():
    """C 869-870: different species do not match -- dog vs cat, human
    vs elf."""
    dog = _row("dog")
    cat = _row("housecat")
    assert not mondata.same_race(dog, cat)
    # NOTE: goblin vs orc is TRUE in C -- both rows carry S_ORC (the
    # orc mlet is the species group, C 786-787); the dog-vs-cat and
    # human-vs-elf pairs below are the FALSE cases
    human = _row("human")
    elf = _row("elf")
    assert not mondata.same_race(human, elf)
