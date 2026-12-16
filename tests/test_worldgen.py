"""Tests for deterministic world construction.

PORT MODEL, mostly: `new_world(rng)` is pyhack's pinned demo level.  The
40x20 cave, its fifteen scattered walls, its ten traps, the hero's
(20, 10) spot and the nine Goblin / Orc / Bat actors are port constants,
NOT C rules.  C's level generation is `makelevel()` (rooms + corridors +
doors + special rooms, pinned in test_mklev.py) plus `makemon()`
(test_makemon.py) and `mkobj()` (test_mkobj.py), each rolling its own
dice; nothing below reproduces one of those rolls, so no assertion here
should be read as "C would do this".

What DOES come from C, and is cited where it is used:

- the permonst rows `mons[PM_HUMAN] / PM_GOBLIN / PM_HILL_ORC / PM_BAT`
  (include/monsters.h);
- `weight()` (mkobj.c 1903-1991) and its two C stamping points,
  `mksobj()` (1257) and `ini_inv_adjust_obj()` (u_init.c 1248);
- `find_ac()` (do_wear.c 2471-2525): `uac` is `mons[u.umonnum].ac` minus
  the ARM_BONUS of each worn piece, called once at birth (u_init.c 1413);
- the worn-slot bits `W_ARM` / `W_WEP` (prop.h 101 / 110);
- `skill_init()` (weapon.c 1738-1781) plus the role tables in u_init.c;
- `init_uhunger()` (eat.c 126-134) with `NOT_HUNGRY` (hack.h 564-572).
"""

import random

from core.items import wielded_of
from core.mkobj import weight
from core.monst import MONS, PM_BAT, PM_GOBLIN, PM_HILL_ORC, PM_HUMAN
from core.monst_defs import AT_NONE
from core.objects import ObjClass, ObjType, W_ARM, W_WEP
from core.weapon import P_SKILLED, Skill
from core.worn import uac, which_armor
from core.types import (
    HungerState,
    you,
)
from core.worldgen import (
    FLOOR_ARMOR,
    FLOOR_FOODS,
    FLOOR_SCROLLS,
    FLOOR_WEAPONS,
    HERO_BASE_AC,
    new_world,
)


def test_layout_counts():
    """The demo scene's shape: ten traps, the hero at (20, 10), nine
    non-hero actors of three kinds, everything standing on walkable
    ground.  Every number is a PORT constant -- C stocks a level from
    its own dice instead (`fill_ordinary_room`'s trap loop
    `while (!rn2(x) && ++trycnt < 1000)`, and one room in three gets a
    monster; facts pinned in test_mklev.py)."""
    w = new_world(random.Random(42))
    assert len(w.traps) == 10
    assert w.hero.pos == (20, 10)
    monsters = [m for m in w.actors.values() if not m.is_hero]
    assert len(monsters) == 9
    assert {m.name for m in monsters} == {"Goblin", "Orc", "Bat"}
    for m in w.actors.values():
        assert w.map.is_walkable(m.pos)


def test_hero_spot_is_never_a_wall():
    """The old game.py could place a random wall (or a trap, or a
    monster) on the hero's starting tile.

    This is the port's invariant; C's analogue is the placement order --
    `u_on_upstairs()` puts the hero on the up stairway after the level
    exists (stairs.c 125-133) and `mkstairs()` only stamps STAIRS on a
    ROOM / CORR / ICE square (mklev.c 2177-2200), so C's start square is
    walkable for the same reason."""
    for seed in range(20):
        w = new_world(random.Random(seed))
        assert w.map.is_walkable(w.hero.pos)
        assert not any(t.pos == w.hero.pos for t in w.traps.values())
        assert not any(m.pos == w.hero.pos for m in w.actors.values() if not m.is_hero)


# ------------------------------------------------------------
# demo combat wiring (PerMonst types + the starting short sword)
# ------------------------------------------------------------


def test_demo_monsters_carry_their_permonst_types():
    """The demo's three kinds run monster->hero combat on the committed
    mhitu attack tables: each carries its PerMonst type, keeps the old
    per-instance hp, and its flat AC now mirrors the table's.

    The C rows (`LVL(level, speed, AC, MR, align)`) are
    `mons[PM_GOBLIN]` LVL(0, 6, 10, 0, -3) (monsters.h 727-733),
    `mons[PM_HILL_ORC]` LVL(2, 9, 10, 0, -4) (752-758) and
    `mons[PM_BAT]` LVL(0, 22, 8, 0, 0) (1269-1275) -- so the table's ac
    is 10 / 10 / 8.  The hp numbers below (8 / 15 / 4) are the demo's
    own: a monster's hit points are instance state that `makemon()`
    rolls, never a mons[] field."""
    w = new_world(random.Random(42))
    expected = {
        "Goblin": (PM_GOBLIN, 8),
        "Orc": (PM_HILL_ORC, 15),
        "Bat": (PM_BAT, 4),
    }
    for mid, mon in w.actors.items():
        if mon.is_hero:
            continue
        pm, hp = expected[mon.name]
        assert mon.mdata is MONS[pm], mid
        assert mon.hp == hp and mon.max_hp == hp, mid
        assert mon.ac == MONS[pm].ac, mid
    assert {mon.name for mon in w.actors.values() if not mon.is_hero} == {
        "Goblin",
        "Orc",
        "Bat",
    }


def test_hero_carries_the_human_permonst_type():
    """The hero's declared type is `MONS[PM_HUMAN]` -- PORT MODEL: C's
    hero is `gy.youmonst.data == &mons[u.umonnum]` (set_uasmon,
    polyself.c 40-43), and `u.umonnum` starts as the ROLE's monster
    (`u.umonnum = u.umonster = gu.urole.mnum`, u_init.c 991), not
    PM_HUMAN -- that row is G_NOGEN and exists "for corpses"
    (monsters.h 2598-2601).  Every human role row is ac 10 too
    (monsters.h 3345-3460), so the base AC asserted here is C's number
    either way, and the demo's flat `ac` / `damage` overrides stay.

    What the row is used for is what C reads a permonst for:
    `dmgval(otmp, &gy.youmonst)`, `bigmonst(&youmonst)` and
    `passiveum`'s scan.  PM_HUMAN's attack table is one AT_WEAP (1d6)
    followed by five NO_ATTK slots (monsters.h 2602-2603) and
    `passiveum` takes the FIRST slot whose aatyp is AT_NONE or AT_BOOM
    (mhitu.c 2448-2460), so a monster's hit draws nothing extra through
    it: damn == damd == 0 there.  The seeded game is pinned by
    test_step.py::test_same_seed_same_game."""
    w = new_world(random.Random(42))
    hero = w.hero
    assert hero.mdata is MONS[PM_HUMAN]
    assert hero.ac == HERO_BASE_AC and hero.damage == 2
    # PM_HUMAN is a real mons[] row, not the sparse table's None hole
    assert hero.mdata.pmnames[2] == "human"  # pmnames[NEUTRAL], monst.c 32
    assert hero.mdata.ac == 10  # C: mons[PM_HUMAN].ac, our AC 10 base
    # C's row shape: one weapon attack, every other slot a NO_ATTK hole
    # (AT_NONE = 0 with 0 dice, monattk.h 12 + monst.c 17), which is why
    # passiveum's first-AT_NONE scan lands on a 0-dice slot
    assert hero.mdata.mattk[0].aatyp != AT_NONE
    holes = [a for a in hero.mdata.mattk if a.aatyp == AT_NONE]
    assert len(holes) == len(hero.mdata.mattk) - 1
    slot = holes[0]
    assert (slot.damn, slot.damd) == (0, 0)


def test_every_demo_item_carries_its_weight():
    """C: `mksobj()` ends with `otmp->owt = weight(otmp)` (mkobj.c 1257),
    and the starting inventory is re-stamped by
    `ini_inv_adjust_obj()` once quan / spe / blessedness are fixed
    (u_init.c 1248); `weight()` (mkobj.c 1903-1991) is oc_weight x quan
    with a `(quan + 1) / 2` floor, so a real object never weighs 0
    (1990).  The demo's hand-built items get the same stamp in the
    genesis: `throwit`'s range reads it, so an unstamped 0 would be an
    infinite range (PLAN-THROW section 6)."""
    w = new_world(random.Random(42))
    assert w.items, "the demo kit is not empty"
    for item in w.items.values():
        assert item.owt == weight(w, item), item.id
        assert item.owt > 0, item.id
    # the demo's dagger is a 10-unit weapon, whatever its `quan`: C's
    # DAGGER row has oc_weight 10 (the `wt` argument of
    # WEAPON("dagger", ..., 30, 10, ...), objects.h 200-202)
    dagger = next(it for it in w.items.values() if it.name == "dagger")
    assert dagger.owt == 10


def test_hero_starts_with_a_wielded_short_sword():
    """The demo hero wields a +0, uncursed short sword and its three
    monster neighbours are bare-handed.

    C's slot bit for the wield is `W_WEP` (0x100, prop.h 110) and a
    short sword is a WEAPON_CLASS object (objects.h 244).  A role's
    starting short sword is `{ SHORT_SWORD, 0, WEAPON_CLASS, 1, 1,
    UNDEF_BLESS }` (the Rogue's kit, u_init.c 134): `trspe` 0 so spe 0
    (1233-1234), `obj->cursed = 0` is forced (1223) and blessedness is
    only set when the table says so (1243-1244) -- hence `spe == 0` and
    `not blessed` here.  The KIT itself (chain mail + leather cloak +
    gloves + a ring of protection) is no C role's ini_inv table: that is
    the port's demo, as are "the demo monsters go bare-handed" (C's
    goblin has AT_WEAP and M2_COLLECT, monsters.h 729-732, so a
    generated one may well carry a weapon)."""
    w = new_world(random.Random(42))
    hero = w.hero
    sword = w.items["sword_0"]
    assert sword.owornmask & W_WEP  # PLAN-DROP phase C: the bit is the wield
    assert sword.carrier == "player"
    assert sword in hero.inventory
    assert sword.name == "short sword"
    # fine identity: ObjLike-compatible for core.weapon
    assert sword.otyp == ObjType.SHORT_SWORD.value
    assert sword.oclass == ObjClass.WEAPON.value
    assert sword.spe == 0 and not sword.blessed
    assert wielded_of(w, hero.id) is sword
    # the demo monsters go bare-handed
    assert wielded_of(w, "goblin_0") is None
    assert wielded_of(w, "orc_0") is None
    assert wielded_of(w, "bat_0") is None


def test_hero_skills_and_fixed_abilities():
    """PORT MODEL, with C's mechanism quoted: `skill_init()` (weapon.c
    1738-1781) starts every skill at P_ISRESTRICTED, gives P_BASIC to
    every non-ammo weapon the hero is holding (1750-1761) and only then
    walks the role table to set `P_MAX_SKILL`; an entry still restricted
    becomes P_UNSKILLED (1773-1781).  So in C a level-1 hero is BASIC
    with the weapon in hand, and the role table's P_SKILLED is a
    *ceiling* (Skill_V / Skill_H / Skill_K give P_SHORT_SWORD that
    ceiling, u_init.c 529 / 330 / 351; the Rogue's Skill_R gives it
    P_EXPERT, 417).  The demo pins BOTH arrays to P_SKILLED -- its own
    model of "a skilled starting hero" (skill levels: P_UNSKILLED 1,
    P_BASIC 2, P_SKILLED 3, skills.h 90-104).

    `ulevel` 1 is C's (`u.ulevel = u.ulevelmax = 1` right after
    newhp/newpw, u_init.c 1000); the two 12s are the demo's fixed
    attributes -- C rolls them from the role/race min..max via
    init_attr(75) + vary_init_attr (u_init.c 1390-1391)."""
    w = new_world(random.Random(42))
    hero = w.hero
    assert (you(hero).ulevel, you(hero).ustr, you(hero).udex) == (1, 12, 12)
    assert you(hero).skills is not None
    # the demo hero starts skilled with its starting weapon
    assert you(hero).skills.skill[int(Skill.P_SHORT_SWORD)] == P_SKILLED
    assert you(hero).skills.max_skill[int(Skill.P_SHORT_SWORD)] == P_SKILLED


# ------------------------------------------------------------
# defence wiring (PLAN-ARMOR.md): base AC 10 + starting kit + floor
# armour
# ------------------------------------------------------------


def test_hero_defence_is_computed():
    """The hero starts with base AC 10 and wears chain mail: effective
    AC 5 (PLAN-ARMOR.md decision 2).

    C: `find_ac()` starts from `mons[u.umonnum].ac` (do_wear.c 2475) --
    the human row's 10 (monsters.h 2601) -- and subtracts ARM_BONUS of
    each worn piece (2478-2491), and chain mail's `a_c` is 5
    (objects.h 577-579), so a mail-clad hero has AC 5.  `u_init` calls
    find_ac() once at birth (u_init.c 1413).  HERO_BASE_AC is the port's
    name for that 10 (its MONS table carries the PM_HUMAN row, see
    test_hero_carries_the_human_permonst_type).

    The +1 ring of protection only counts while WORN: find_ac looks at
    `uleft` / `uright` (2492-2495), and this kit's ring sits in the
    pack, so the AC stays 5 and not 4.  Which slots the starting kit
    fills (mail worn, cloak / gloves / ring carried) and the a..e
    inventory order are the port's."""
    w = new_world(random.Random(42))
    hero = w.hero
    assert hero.ac == HERO_BASE_AC == 10  # the BASE (body) AC
    mail = which_armor(w, hero, W_ARM)  # W_ARM = body armor, prop.h 101
    assert mail is not None and mail.name == "chain mail"
    assert mail.owornmask == W_ARM
    assert uac(w, hero) == 5
    # the rest of the kit is carried, unworn
    by_name = {it.name: it for it in hero.inventory}
    assert by_name["leather cloak"].owornmask == 0
    assert by_name["leather gloves"].owornmask == 0
    ring = by_name["ring of protection (+1)"]
    assert ring.owornmask == 0 and ring.spe == 1
    # the inventory order is the UI's letter order:
    # a=sword b=mail c=cloak d=gloves e=ring
    assert [it.name for it in hero.inventory] == [
        "short sword",
        "chain mail",
        "leather cloak",
        "leather gloves",
        "ring of protection (+1)",
    ]


def test_floor_armour_lies_on_floor_tiles():
    """The demo floor armours sit on their fixed (port-chosen) positions
    (walkable, never the hero's tile) and are carried by nobody; the
    last one is the cursed piece (PLAN-ARMOR.md risk 3).

    `owornmask == 0` is C's state for a freshly created object: mksobj's
    struct is zeroed and `splitobj()` spells the rule out
    (`otmp->owornmask = 0L; /* new object isn't worn */`, mkobj.c 472)."""
    w = new_world(random.Random(42))
    for pos, name, otyp, cursed in FLOOR_ARMOR:
        assert pos != (20, 10)
        assert w.map.is_walkable(pos)
        items = w.items_at(pos)
        assert len(items) == 1, pos
        it = items[0]
        assert it.name == name and it.otyp == otyp.value
        assert it.cursed is cursed
        assert it.pos == pos and it.carrier is None
        assert it.owornmask == 0


def test_floor_scrolls_lie_on_floor_tiles():
    """The demo floor scrolls (the read.c port) sit on their fixed
    (port-chosen) positions (walkable, never the hero's tile), are
    carried by nobody, and carry their fine identity + effect tag."""
    w = new_world(random.Random(42))
    for pos, name, otyp, stype in FLOOR_SCROLLS:
        assert pos != (20, 10)
        assert w.map.is_walkable(pos)
        items = w.items_at(pos)
        assert len(items) == 1, pos
        it = items[0]
        assert it.name == name and it.otyp == otyp.value
        assert it.oclass == ObjClass.SCROLL.value
        assert it.scroll_type is stype
        assert it.pos == pos and it.carrier is None


def test_floor_weapons_lie_on_floor_tiles():
    """The demo floor weapons sit on their fixed (port-chosen) positions
    (walkable, never the hero's tile), are carried by nobody, and carry
    their fine identity."""
    w = new_world(random.Random(42))
    for pos, name, otyp in FLOOR_WEAPONS:
        assert pos != (20, 10)
        assert w.map.is_walkable(pos)
        items = w.items_at(pos)
        assert len(items) == 1, pos
        it = items[0]
        assert it.name == name and it.otyp == otyp.value
        assert it.oclass == ObjClass.WEAPON.value
        assert it.pos == pos and it.carrier is None


def test_floor_foods_lie_on_floor_tiles():
    """The demo floor foods (the hunger port) sit on their fixed
    (port-chosen) positions (walkable, never the hero's tile), are
    carried by nobody, and carry their fine identity; the hero starts at
    the C init value: `init_uhunger()` sets `u.uhunger = 900` and
    `u.uhs = NOT_HUNGRY` (eat.c 129-130), which is 1 in
    `enum hunger_state_types` (hack.h 564-572)."""
    w = new_world(random.Random(42))
    for pos, name, otyp in FLOOR_FOODS:
        assert pos != (20, 10)
        assert w.map.is_walkable(pos)
        items = w.items_at(pos)
        assert len(items) == 1, pos
        it = items[0]
        assert it.name == name and it.otyp == otyp.value
        assert it.oclass == ObjClass.FOOD.value
        assert it.pos == pos and it.carrier is None
    assert you(w.hero).uhunger == 900
    assert you(w.hero).uhs == HungerState.NOT_HUNGRY


def test_new_world_makes_no_new_rng_draws():
    """The demo-combat wiring must not add a single rng draw beyond
    the one newpw draw of init_energy (worldgen docstring): the
    whole draw sequence stays exactly as pinned below."""

    class CountingRng:
        """Wraps an rng and records the kind of every call, in order."""

        def __init__(self, rng):
            self._r = rng
            self.calls = []

        def randint(self, a, b):
            self.calls.append("randint")
            return self._r.randint(a, b)

        def choice(self, seq):
            self.calls.append("choice")
            return self._r.choice(seq)

        def shuffle(self, seq):
            self.calls.append("shuffle")
            self._r.shuffle(seq)

    rng = CountingRng(random.Random(42))
    new_world(rng)
    # the draw sequence: 15 walls x (x, y) randint, the init_energy
    # newpw draw (the ONE draw the spell-power wiring adds), the
    # trap-tile shuffle, the 10 trap-kind draws, the spawn shuffle --
    # nothing else.
    #
    # C's side of the one newpw draw: `u.uen = u.uenmax = u.uenpeak =
    # newpw()` (u_init.c 997), and at `u.ulevel == 0` newpw() adds
    # `rnd(role.enadv.inrnd)` if that is non-zero and
    # `rnd(race.enadv.inrnd)` if that is non-zero (exper.c 49-54).  A
    # human's race half is 0 (`{1, 0, 2, 0, 2, 0}`, role.c 601), so a
    # caster role costs exactly one draw.  The 15 walls, the 10 traps
    # and the two shuffles are the port's own scene.
    assert rng.calls == ["randint"] * 31 + ["shuffle"] + ["choice"] * 10 + ["shuffle"]
