"""Initial character inventory and attributes (port of src/u_init.c).

The hero's starting kit: the thirteen roles' ``struct trobj`` item
tables (plus the optional extra-kit rows), the race substitutions
(``inv_subs``), the per-role skill tables (``struct def_skill``), and
the functions that turn them into an inventory (``u_init_role`` /
``u_init_race`` / ``ini_inv``), allocate the characteristics
(``u_init_inventory_attrs`` -> ``core.attrib.init_attr``) and run the
skill / discovery pass (``u_init_skills_discoveries``).

C provenance (src/u_init.c, 17 functions).  Ported here:
``knows_object`` 574-581, ``knows_class`` 585-629, ``u_init_role``
636-788, ``u_init_race`` 791-864, ``pauper_reinit`` 869-925,
``u_init_carry_attr_boost`` 928-940, ``skills_for_role`` 1039-1090,
``restricted_spell_discipline`` 1093-1105, ``trquan`` 1108-1114,
``ini_inv_mkobj_filter`` 1117-1177, ``ini_inv_obj_substitution``
1181-1203, ``ini_inv_adjust_obj`` 1207-1250, ``ini_inv_use_obj``
1253-1298, ``ini_inv`` 1300-1366, ``u_init_inventory_attrs``
1372-1393, ``u_init_skills_discoveries`` 1397-1414.

The tables are the C tables, row for row (the numbers in the comments
are C's own line numbers in src/u_init.c):

- the thirteen role kits 42-178 (ARCHAEOLOGIST .. WIZARD);
- the twelve optional extra rows 184-219 (HEALING_BOOK .. MONEY);
- INV_SUBS 225-255 -- the race-specific substitutions;
- the thirteen SKILL_* tables 257-572 -- ``struct def_skill`` rows,
  the role's skill maxima (``Skill.P_NONE`` terminator rows dropped:
  Python sequences know their length).

State: ``You.umoney0`` (C: u.umoney0, the starting-gold accumulator),
``You.uroleplay`` (C: struct u_roleplay -- the pauper / nudist /
blind conducts this file tests) and ``World.u_init`` (``UInitState``:
C's four ``gn.nocreate*`` slots).  The two ``World``/``You`` shapes
were added for this port -- C keeps them as globals.

The caller.  C's ``newgame`` (allmain.c 812 / 834 / 867) runs
``u_init_misc`` -> ``mklev`` -> ``u_init_inventory_attrs`` ->
``u_init_skills_discoveries``.  The port has no ``newgame`` yet and
``core.worldgen`` pins a hand-built demo kit (``_starting_kit``: short
sword / chain mail / leather cloak / gloves / ring of protection --
every earlier wave's tests depend on it), so ``u_init_inventory_attrs``
is NOT wired into the world factory yet: it is the entry point the
newgame wave calls, and ``tests/test_u_init.py`` drives it.

Ledger rows for what src/u_init.c still defers:

  SKIP: u_init.c 943-1036 — needs newgame — u_init_misc (the hero-state zeroing and the newgame-only fields: ublesscnt / ualignbase / nv_range / uhantedness / max_rank_sz)
  SKIP: u_init.c 746-752 — needs objname — the Samurai Japanese_item_name pre-discovery loop
  SKIP: u_init.c 1296-1297 — needs spells — initialspell(obj) (the starting spellbook is not memorised)
  (the ``discover`` wand-of-wishing kit reads core.options.get_option)

Documented divergences (not ledger rows):

- ``find_ac()`` (1413) is not called: the port's effective AC is
  computed on demand (``core.worn.uac``, PLAN-ARMOR.md decision 2), so
  there is no cached ``u.ac`` to write.
- ``gl.lastinvnr = 51`` (1375) is the C inventory-letter counter's
  reset; the port's letter allocator scans the pack (``assigninvlet``),
  so there is nothing to reset.
- ``adjabil(0, 1)`` (999) is ``u_init_misc``'s, i.e. the skipped row
  above.
- ``ini_inv``'s nudist arm advances the row without recomputing
  ``quan`` -- C's own ``trop++; continue;`` -- and the port keeps that
  shape (it is only reachable with the nudist conduct).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Sequence, Tuple

from .attrib import adjattrib, init_attr, vary_init_attr
from .invent import addinv, hidden_gold, inv_weight, useupall
from .mkobj import is_container, mkobj, mksobj, weight
from .o_init import discover_object
from .objects import (
    OBJECTS,
    P_NUM_SKILLS,
    ObjClass,
    ObjType,
    Prop,
    Skill,
)
from .monst_defs import A_CHAOTIC
from .role import (
    A_CON,
    A_STR,
    PM_ARCHEOLOGIST,
    PM_BARBARIAN,
    PM_CAVE_DWELLER,
    PM_CLERIC,
    PM_DWARF,
    PM_ELF,
    PM_GNOME,
    PM_HEALER,
    PM_HUMAN,
    PM_KNIGHT,
    PM_MONK,
    PM_ORC,
    PM_RANGER,
    PM_ROGUE,
    PM_SAMURAI,
    PM_TOURIST,
    PM_VALKYRIE,
    PM_WIZARD,
    RACES,
    ROLES,
    race_if,
    role_if,
)
from .spells import known_spells
from .types import Item, World, you
from .weapon import (
    P_BASIC,
    P_EXPERT,
    P_GRAND_MASTER,
    P_MASTER,
    P_SKILLED,
    P_UNSKILLED,
    DefSkill,
    bimanual,
    is_ammo,
    is_graystone,
    is_launcher,
    is_missile,
    is_pole,
    is_spear,
    is_weptool,
    skill_init,
)
from .wield import setuqwep, setuswapwep, setuwep, set_twoweap
from .worn import (
    is_boots,
    is_cloak,
    is_gloves,
    is_helmet,
    is_shirt,
    is_shield,
    is_suit,
    setworn,
    which_armor,
)
from .objects import W_ARMS, W_ARMH, W_ARMG, W_ARMU, W_ARMC, W_ARMF, W_ARM, W_QUIVER
from .objects import W_WEP, W_SWAPWEP

O = ObjType  # noqa: E741 -- the short alias the repo's tables use

# C: u_init.c 34-36 -- the "any object of the class" / "no enchantment"
# / "unspecified bless state" sentinels.  UNDEF_SPE is '\177' in C.
UNDEF_TYP = 0
UNDEF_SPE = 127
UNDEF_BLESS = 2

# C: include/spell.h 36 -- what a spell of level lvl costs to cast.
SPELL_LEV_PW = 5


# ------------------------------------------------------------
# The row types
# ------------------------------------------------------------


@dataclass(frozen=True)
class TrObj:
    """C: struct trobj (u_init.c 8-15) -- one starting-inventory row.

    ``trotyp`` is an ObjType (``UNDEF_TYP`` = any object of the
    class), ``trspe`` the enchantment (``UNDEF_SPE`` = leave it to
    mksobj), ``trclass`` the ObjClass, ``trquan_min`` / ``trquan_max``
    the quantity range and ``trbless`` the forced bless state
    (0 cursed, 1 blessed, ``UNDEF_BLESS`` = as generated).
    """

    trotyp: int
    trspe: int
    trclass: int
    trquan_min: int
    trquan_max: int
    trbless: int


@dataclass(frozen=True)
class InvSub:
    """C: struct inv_sub (u_init.c 223-225) -- one race substitution
    row: a hero of race ``race_pm`` who gets ``item_otyp`` gets
    ``subs_otyp`` instead."""

    race_pm: int
    item_otyp: int
    subs_otyp: int


@dataclass
class _ObjRef:
    """C: the local ``struct obj odummy`` of knows_class (588-596) --
    an object that exists only to carry an otyp through the is_*
    macros (a mutable stand-in, the weapon.ObjLike protocol's shape)."""

    otyp: int
    oclass: int
    spe: int = 0
    blessed: bool = False


# ------------------------------------------------------------
# The rng adapters (house rule: the duck-typed rngs expose randint)
# ------------------------------------------------------------


def _rn2(rng, n: int) -> int:
    """C: rn2(n)."""
    return rng.randint(0, n - 1)


def _rne(rng, x: int, ulevel: int = 1) -> int:
    """C: rne(x) (rnd.c 190-200) -- 1..max(u.ulevel/3, 5)."""
    utmp = 5 if ulevel < 15 else ulevel // 3
    tmp = 1
    while tmp < utmp and not _rn2(rng, x):
        tmp += 1
    return tmp


# ------------------------------------------------------------
# The tables (C: u_init.c 42-572)
# ------------------------------------------------------------

ARCHEOLOGIST: Tuple[TrObj, ...] = (
    TrObj(O.BULLWHIP.value, 2, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.LEATHER_JACKET.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.FEDORA.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.FOOD_RATION.value, 0, ObjClass.FOOD.value, 3, 3, 0),
    TrObj(O.PICK_AXE.value, UNDEF_SPE, ObjClass.TOOL.value, 1, 1, UNDEF_BLESS),
    TrObj(O.TINNING_KIT.value, UNDEF_SPE, ObjClass.TOOL.value, 1, 1, UNDEF_BLESS),
    TrObj(O.TOUCHSTONE.value, 0, ObjClass.GEM.value, 1, 1, 0),
    TrObj(O.SACK.value, 0, ObjClass.TOOL.value, 1, 1, 0),
)

BARBARIAN_0: Tuple[TrObj, ...] = (
    TrObj(O.TWO_HANDED_SWORD.value, 0, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.AXE.value, 0, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.RING_MAIL.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.FOOD_RATION.value, 0, ObjClass.FOOD.value, 1, 1, 0),
)

BARBARIAN_1: Tuple[TrObj, ...] = (
    TrObj(O.BATTLE_AXE.value, 0, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.SHORT_SWORD.value, 0, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.RING_MAIL.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.FOOD_RATION.value, 0, ObjClass.FOOD.value, 1, 1, 0),
)

CAVE_MAN: Tuple[TrObj, ...] = (
    TrObj(O.CLUB.value, 1, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.SLING.value, 2, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.FLINT.value, 0, ObjClass.GEM.value, 10, 20, UNDEF_BLESS),
    TrObj(O.ROCK.value, 0, ObjClass.GEM.value, 3, 3, 0),
    TrObj(O.LEATHER_ARMOR.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
)

HEALER: Tuple[TrObj, ...] = (
    TrObj(O.SCALPEL.value, 0, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.LEATHER_GLOVES.value, 1, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.STETHOSCOPE.value, 0, ObjClass.TOOL.value, 1, 1, 0),
    TrObj(O.POT_HEALING.value, 0, ObjClass.POTION.value, 4, 4, UNDEF_BLESS),
    TrObj(O.POT_EXTRA_HEALING.value, 0, ObjClass.POTION.value, 4, 4, UNDEF_BLESS),
    TrObj(O.WAN_SLEEP.value, UNDEF_SPE, ObjClass.WAND.value, 1, 1, UNDEF_BLESS),
    TrObj(O.SPE_HEALING.value, 0, ObjClass.SPBOOK.value, 1, 1, 1),
    TrObj(O.SPE_EXTRA_HEALING.value, 0, ObjClass.SPBOOK.value, 1, 1, 1),
    TrObj(O.SPE_STONE_TO_FLESH.value, 0, ObjClass.SPBOOK.value, 1, 1, 1),
    TrObj(O.APPLE.value, 0, ObjClass.FOOD.value, 5, 5, 0),
)

KNIGHT: Tuple[TrObj, ...] = (
    TrObj(O.LONG_SWORD.value, 1, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.LANCE.value, 1, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.RING_MAIL.value, 1, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.HELMET.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.SMALL_SHIELD.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.LEATHER_GLOVES.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.APPLE.value, 0, ObjClass.FOOD.value, 10, 10, 0),
    TrObj(O.CARROT.value, 0, ObjClass.FOOD.value, 10, 10, 0),
)

MONK: Tuple[TrObj, ...] = (
    TrObj(O.LEATHER_GLOVES.value, 2, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.ROBE.value, 1, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(UNDEF_TYP, UNDEF_SPE, ObjClass.SCROLL.value, 1, 1, UNDEF_BLESS),
    TrObj(O.POT_HEALING.value, 0, ObjClass.POTION.value, 3, 3, UNDEF_BLESS),
    TrObj(O.FOOD_RATION.value, 0, ObjClass.FOOD.value, 3, 3, 0),
    TrObj(O.APPLE.value, 0, ObjClass.FOOD.value, 5, 5, UNDEF_BLESS),
    TrObj(O.ORANGE.value, 0, ObjClass.FOOD.value, 5, 5, UNDEF_BLESS),
    TrObj(O.FORTUNE_COOKIE.value, 0, ObjClass.FOOD.value, 3, 3, UNDEF_BLESS),
)

PRIEST: Tuple[TrObj, ...] = (
    TrObj(O.MACE.value, 1, ObjClass.WEAPON.value, 1, 1, 1),
    TrObj(O.ROBE.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.SMALL_SHIELD.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.POT_WATER.value, 0, ObjClass.POTION.value, 4, 4, 1),
    TrObj(O.CLOVE_OF_GARLIC.value, 0, ObjClass.FOOD.value, 1, 1, 0),
    TrObj(O.SPRIG_OF_WOLFSBANE.value, 0, ObjClass.FOOD.value, 1, 1, 0),
    TrObj(UNDEF_TYP, UNDEF_SPE, ObjClass.SPBOOK.value, 2, 2, UNDEF_BLESS),
)

RANGER: Tuple[TrObj, ...] = (
    TrObj(O.DAGGER.value, 1, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.BOW.value, 1, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.ARROW.value, 2, ObjClass.WEAPON.value, 50, 59, UNDEF_BLESS),
    TrObj(O.ARROW.value, 0, ObjClass.WEAPON.value, 30, 39, UNDEF_BLESS),
    TrObj(O.CLOAK_OF_DISPLACEMENT.value, 2, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.CRAM_RATION.value, 0, ObjClass.FOOD.value, 4, 4, 0),
)

ROGUE: Tuple[TrObj, ...] = (
    TrObj(O.SHORT_SWORD.value, 0, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.DAGGER.value, 0, ObjClass.WEAPON.value, 6, 15, 0),
    TrObj(O.LEATHER_ARMOR.value, 1, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.POT_SICKNESS.value, 0, ObjClass.POTION.value, 1, 1, 0),
    TrObj(O.LOCK_PICK.value, 0, ObjClass.TOOL.value, 1, 1, 0),
    TrObj(O.SACK.value, 0, ObjClass.TOOL.value, 1, 1, 0),
)

SAMURAI: Tuple[TrObj, ...] = (
    TrObj(O.KATANA.value, 0, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.SHORT_SWORD.value, 0, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.YUMI.value, 0, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.YA.value, 0, ObjClass.WEAPON.value, 26, 45, UNDEF_BLESS),
    TrObj(O.SPLINT_MAIL.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
)

TOURIST: Tuple[TrObj, ...] = (
    TrObj(O.DART.value, 2, ObjClass.WEAPON.value, 21, 40, UNDEF_BLESS),
    TrObj(UNDEF_TYP, UNDEF_SPE, ObjClass.FOOD.value, 10, 10, 0),
    TrObj(O.POT_EXTRA_HEALING.value, 0, ObjClass.POTION.value, 2, 2, UNDEF_BLESS),
    TrObj(O.SCR_MAGIC_MAPPING.value, 0, ObjClass.SCROLL.value, 4, 4, UNDEF_BLESS),
    TrObj(O.HAWAIIAN_SHIRT.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.EXPENSIVE_CAMERA.value, UNDEF_SPE, ObjClass.TOOL.value, 1, 1, 0),
    TrObj(O.CREDIT_CARD.value, 0, ObjClass.TOOL.value, 1, 1, 0),
)

VALKYRIE: Tuple[TrObj, ...] = (
    TrObj(O.SPEAR.value, 1, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.DAGGER.value, 0, ObjClass.WEAPON.value, 1, 1, UNDEF_BLESS),
    TrObj(O.SMALL_SHIELD.value, 3, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS),
    TrObj(O.FOOD_RATION.value, 0, ObjClass.FOOD.value, 1, 1, 0),
)

WIZARD: Tuple[TrObj, ...] = (
    TrObj(O.QUARTERSTAFF.value, 1, ObjClass.WEAPON.value, 1, 1, 1),
    TrObj(
        O.CLOAK_OF_MAGIC_RESISTANCE.value, 0, ObjClass.ARMOR.value, 1, 1, UNDEF_BLESS
    ),
    TrObj(UNDEF_TYP, UNDEF_SPE, ObjClass.WAND.value, 1, 1, UNDEF_BLESS),
    TrObj(UNDEF_TYP, UNDEF_SPE, ObjClass.RING.value, 2, 2, UNDEF_BLESS),
    TrObj(UNDEF_TYP, UNDEF_SPE, ObjClass.POTION.value, 3, 3, UNDEF_BLESS),
    TrObj(UNDEF_TYP, UNDEF_SPE, ObjClass.SCROLL.value, 3, 3, UNDEF_BLESS),
    TrObj(O.SPE_FORCE_BOLT.value, 0, ObjClass.SPBOOK.value, 1, 1, 1),
    TrObj(UNDEF_TYP, UNDEF_SPE, ObjClass.SPBOOK.value, 1, 1, UNDEF_BLESS),
    TrObj(O.MAGIC_MARKER.value, 19, ObjClass.TOOL.value, 1, 1, 0),
)

HEALING_BOOK: Tuple[TrObj, ...] = (
    TrObj(O.SPE_HEALING.value, UNDEF_SPE, ObjClass.SPBOOK.value, 1, 1, 1),
)

PROTECTION_BOOK: Tuple[TrObj, ...] = (
    TrObj(O.SPE_PROTECTION.value, UNDEF_SPE, ObjClass.SPBOOK.value, 1, 1, 1),
)

CONFUSE_MONSTER_BOOK: Tuple[TrObj, ...] = (
    TrObj(O.SPE_CONFUSE_MONSTER.value, UNDEF_SPE, ObjClass.SPBOOK.value, 1, 1, 1),
)

TINOPENER: Tuple[TrObj, ...] = (
    TrObj(O.TIN_OPENER.value, 0, ObjClass.TOOL.value, 1, 1, 0),
)

MAGICMARKER: Tuple[TrObj, ...] = (
    TrObj(O.MAGIC_MARKER.value, 19, ObjClass.TOOL.value, 1, 1, 0),
)

LAMP: Tuple[TrObj, ...] = (TrObj(O.OIL_LAMP.value, 1, ObjClass.TOOL.value, 1, 1, 0),)

BLINDFOLD: Tuple[TrObj, ...] = (
    TrObj(O.BLINDFOLD.value, 0, ObjClass.TOOL.value, 1, 1, 0),
)

XTRA_FOOD: Tuple[TrObj, ...] = (
    TrObj(UNDEF_TYP, UNDEF_SPE, ObjClass.FOOD.value, 2, 2, 0),
)

LEASH: Tuple[TrObj, ...] = (TrObj(O.LEASH.value, 0, ObjClass.TOOL.value, 1, 1, 0),)

TOWEL: Tuple[TrObj, ...] = (TrObj(O.TOWEL.value, 0, ObjClass.TOOL.value, 1, 1, 0),)

WISHING: Tuple[TrObj, ...] = (
    TrObj(O.WAN_WISHING.value, 3, ObjClass.WAND.value, 1, 1, 0),
)

MONEY: Tuple[TrObj, ...] = (TrObj(O.GOLD_PIECE.value, 0, ObjClass.COIN.value, 1, 1, 0),)

# C: u_init.c 225-255 -- the race-based substitutions for initial
# inventory (the weaker cloak for elven rangers is intentional).
INV_SUBS: Tuple[InvSub, ...] = (
    InvSub(PM_ELF, O.DAGGER.value, O.ELVEN_DAGGER.value),
    InvSub(PM_ELF, O.SPEAR.value, O.ELVEN_SPEAR.value),
    InvSub(PM_ELF, O.SHORT_SWORD.value, O.ELVEN_SHORT_SWORD.value),
    InvSub(PM_ELF, O.BOW.value, O.ELVEN_BOW.value),
    InvSub(PM_ELF, O.ARROW.value, O.ELVEN_ARROW.value),
    InvSub(PM_ELF, O.HELMET.value, O.ELVEN_LEATHER_HELM.value),
    InvSub(PM_ELF, O.SMALL_SHIELD.value, O.ELVEN_SHIELD.value),
    InvSub(PM_ELF, O.CLOAK_OF_DISPLACEMENT.value, O.ELVEN_CLOAK.value),
    InvSub(PM_ELF, O.CRAM_RATION.value, O.LEMBAS_WAFER.value),
    InvSub(PM_ORC, O.DAGGER.value, O.ORCISH_DAGGER.value),
    InvSub(PM_ORC, O.SPEAR.value, O.ORCISH_SPEAR.value),
    InvSub(PM_ORC, O.SHORT_SWORD.value, O.ORCISH_SHORT_SWORD.value),
    InvSub(PM_ORC, O.BOW.value, O.ORCISH_BOW.value),
    InvSub(PM_ORC, O.ARROW.value, O.ORCISH_ARROW.value),
    InvSub(PM_ORC, O.HELMET.value, O.ORCISH_HELM.value),
    InvSub(PM_ORC, O.SMALL_SHIELD.value, O.ORCISH_SHIELD.value),
    InvSub(PM_ORC, O.RING_MAIL.value, O.ORCISH_RING_MAIL.value),
    InvSub(PM_ORC, O.CHAIN_MAIL.value, O.ORCISH_CHAIN_MAIL.value),
    InvSub(PM_ORC, O.CRAM_RATION.value, O.TRIPE_RATION.value),
    InvSub(PM_ORC, O.LEMBAS_WAFER.value, O.TRIPE_RATION.value),
    InvSub(PM_DWARF, O.SPEAR.value, O.DWARVISH_SPEAR.value),
    InvSub(PM_DWARF, O.SHORT_SWORD.value, O.DWARVISH_SHORT_SWORD.value),
    InvSub(PM_DWARF, O.HELMET.value, O.DWARVISH_IRON_HELM.value),
    InvSub(PM_DWARF, O.SMALL_SHIELD.value, O.DWARVISH_ROUNDSHIELD.value),
    InvSub(PM_DWARF, O.PICK_AXE.value, O.DWARVISH_MATTOCK.value),
    InvSub(PM_DWARF, O.LEMBAS_WAFER.value, O.CRAM_RATION.value),
    InvSub(PM_GNOME, O.BOW.value, O.CROSSBOW.value),
    InvSub(PM_GNOME, O.ARROW.value, O.CROSSBOW_BOLT.value),
)


# ------------------------------------------------------------
# The per-role skill tables (C: u_init.c 257-572)
# ------------------------------------------------------------

SKILL_A: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_BASIC),
    DefSkill(Skill.P_KNIFE, P_BASIC),
    DefSkill(Skill.P_PICK_AXE, P_EXPERT),
    DefSkill(Skill.P_SHORT_SWORD, P_BASIC),
    DefSkill(Skill.P_SABER, P_EXPERT),
    DefSkill(Skill.P_CLUB, P_SKILLED),
    DefSkill(Skill.P_QUARTERSTAFF, P_SKILLED),
    DefSkill(Skill.P_SLING, P_SKILLED),
    DefSkill(Skill.P_DART, P_BASIC),
    DefSkill(Skill.P_BOOMERANG, P_EXPERT),
    DefSkill(Skill.P_WHIP, P_EXPERT),
    DefSkill(Skill.P_UNICORN_HORN, P_SKILLED),
    DefSkill(Skill.P_ATTACK_SPELL, P_BASIC),
    DefSkill(Skill.P_HEALING_SPELL, P_BASIC),
    DefSkill(Skill.P_DIVINATION_SPELL, P_EXPERT),
    DefSkill(Skill.P_MATTER_SPELL, P_BASIC),
    DefSkill(Skill.P_RIDING, P_BASIC),
    DefSkill(Skill.P_TWO_WEAPON_COMBAT, P_BASIC),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_EXPERT),
)

SKILL_B: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_BASIC),
    DefSkill(Skill.P_AXE, P_EXPERT),
    DefSkill(Skill.P_PICK_AXE, P_SKILLED),
    DefSkill(Skill.P_SHORT_SWORD, P_EXPERT),
    DefSkill(Skill.P_BROAD_SWORD, P_SKILLED),
    DefSkill(Skill.P_LONG_SWORD, P_SKILLED),
    DefSkill(Skill.P_TWO_HANDED_SWORD, P_EXPERT),
    DefSkill(Skill.P_SABER, P_SKILLED),
    DefSkill(Skill.P_CLUB, P_SKILLED),
    DefSkill(Skill.P_MACE, P_SKILLED),
    DefSkill(Skill.P_MORNING_STAR, P_SKILLED),
    DefSkill(Skill.P_FLAIL, P_BASIC),
    DefSkill(Skill.P_HAMMER, P_EXPERT),
    DefSkill(Skill.P_QUARTERSTAFF, P_BASIC),
    DefSkill(Skill.P_SPEAR, P_SKILLED),
    DefSkill(Skill.P_TRIDENT, P_SKILLED),
    DefSkill(Skill.P_BOW, P_BASIC),
    DefSkill(Skill.P_ATTACK_SPELL, P_BASIC),
    DefSkill(Skill.P_ESCAPE_SPELL, P_BASIC),
    DefSkill(Skill.P_RIDING, P_BASIC),
    DefSkill(Skill.P_TWO_WEAPON_COMBAT, P_BASIC),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_MASTER),
)

SKILL_C: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_BASIC),
    DefSkill(Skill.P_KNIFE, P_SKILLED),
    DefSkill(Skill.P_AXE, P_SKILLED),
    DefSkill(Skill.P_PICK_AXE, P_BASIC),
    DefSkill(Skill.P_CLUB, P_EXPERT),
    DefSkill(Skill.P_MACE, P_EXPERT),
    DefSkill(Skill.P_MORNING_STAR, P_BASIC),
    DefSkill(Skill.P_FLAIL, P_SKILLED),
    DefSkill(Skill.P_HAMMER, P_SKILLED),
    DefSkill(Skill.P_QUARTERSTAFF, P_EXPERT),
    DefSkill(Skill.P_POLEARMS, P_SKILLED),
    DefSkill(Skill.P_SPEAR, P_EXPERT),
    DefSkill(Skill.P_TRIDENT, P_SKILLED),
    DefSkill(Skill.P_BOW, P_SKILLED),
    DefSkill(Skill.P_SLING, P_EXPERT),
    DefSkill(Skill.P_ATTACK_SPELL, P_BASIC),
    DefSkill(Skill.P_MATTER_SPELL, P_SKILLED),
    DefSkill(Skill.P_BOOMERANG, P_EXPERT),
    DefSkill(Skill.P_UNICORN_HORN, P_BASIC),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_MASTER),
)

SKILL_H: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_SKILLED),
    DefSkill(Skill.P_KNIFE, P_EXPERT),
    DefSkill(Skill.P_SHORT_SWORD, P_SKILLED),
    DefSkill(Skill.P_SABER, P_BASIC),
    DefSkill(Skill.P_CLUB, P_SKILLED),
    DefSkill(Skill.P_MACE, P_BASIC),
    DefSkill(Skill.P_QUARTERSTAFF, P_EXPERT),
    DefSkill(Skill.P_POLEARMS, P_BASIC),
    DefSkill(Skill.P_SPEAR, P_BASIC),
    DefSkill(Skill.P_TRIDENT, P_BASIC),
    DefSkill(Skill.P_SLING, P_SKILLED),
    DefSkill(Skill.P_DART, P_EXPERT),
    DefSkill(Skill.P_SHURIKEN, P_SKILLED),
    DefSkill(Skill.P_UNICORN_HORN, P_EXPERT),
    DefSkill(Skill.P_HEALING_SPELL, P_EXPERT),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_BASIC),
)

SKILL_K: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_BASIC),
    DefSkill(Skill.P_KNIFE, P_BASIC),
    DefSkill(Skill.P_AXE, P_SKILLED),
    DefSkill(Skill.P_PICK_AXE, P_BASIC),
    DefSkill(Skill.P_SHORT_SWORD, P_SKILLED),
    DefSkill(Skill.P_BROAD_SWORD, P_SKILLED),
    DefSkill(Skill.P_LONG_SWORD, P_EXPERT),
    DefSkill(Skill.P_TWO_HANDED_SWORD, P_SKILLED),
    DefSkill(Skill.P_SABER, P_SKILLED),
    DefSkill(Skill.P_CLUB, P_BASIC),
    DefSkill(Skill.P_MACE, P_SKILLED),
    DefSkill(Skill.P_MORNING_STAR, P_SKILLED),
    DefSkill(Skill.P_FLAIL, P_BASIC),
    DefSkill(Skill.P_HAMMER, P_BASIC),
    DefSkill(Skill.P_POLEARMS, P_SKILLED),
    DefSkill(Skill.P_SPEAR, P_SKILLED),
    DefSkill(Skill.P_TRIDENT, P_BASIC),
    DefSkill(Skill.P_LANCE, P_EXPERT),
    DefSkill(Skill.P_BOW, P_BASIC),
    DefSkill(Skill.P_CROSSBOW, P_SKILLED),
    DefSkill(Skill.P_ATTACK_SPELL, P_SKILLED),
    DefSkill(Skill.P_HEALING_SPELL, P_SKILLED),
    DefSkill(Skill.P_CLERIC_SPELL, P_SKILLED),
    DefSkill(Skill.P_RIDING, P_EXPERT),
    DefSkill(Skill.P_TWO_WEAPON_COMBAT, P_SKILLED),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_EXPERT),
)

SKILL_MON: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_QUARTERSTAFF, P_BASIC),
    DefSkill(Skill.P_SPEAR, P_BASIC),
    DefSkill(Skill.P_CROSSBOW, P_BASIC),
    DefSkill(Skill.P_SHURIKEN, P_BASIC),
    DefSkill(Skill.P_ATTACK_SPELL, P_BASIC),
    DefSkill(Skill.P_HEALING_SPELL, P_EXPERT),
    DefSkill(Skill.P_DIVINATION_SPELL, P_BASIC),
    DefSkill(Skill.P_ENCHANTMENT_SPELL, P_BASIC),
    DefSkill(Skill.P_CLERIC_SPELL, P_SKILLED),
    DefSkill(Skill.P_ESCAPE_SPELL, P_SKILLED),
    DefSkill(Skill.P_MATTER_SPELL, P_BASIC),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_GRAND_MASTER),
)

SKILL_P: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_CLUB, P_EXPERT),
    DefSkill(Skill.P_MACE, P_EXPERT),
    DefSkill(Skill.P_MORNING_STAR, P_EXPERT),
    DefSkill(Skill.P_FLAIL, P_EXPERT),
    DefSkill(Skill.P_HAMMER, P_EXPERT),
    DefSkill(Skill.P_QUARTERSTAFF, P_EXPERT),
    DefSkill(Skill.P_POLEARMS, P_SKILLED),
    DefSkill(Skill.P_SPEAR, P_SKILLED),
    DefSkill(Skill.P_TRIDENT, P_SKILLED),
    DefSkill(Skill.P_LANCE, P_BASIC),
    DefSkill(Skill.P_BOW, P_BASIC),
    DefSkill(Skill.P_SLING, P_BASIC),
    DefSkill(Skill.P_CROSSBOW, P_BASIC),
    DefSkill(Skill.P_DART, P_BASIC),
    DefSkill(Skill.P_SHURIKEN, P_BASIC),
    DefSkill(Skill.P_BOOMERANG, P_BASIC),
    DefSkill(Skill.P_UNICORN_HORN, P_SKILLED),
    DefSkill(Skill.P_HEALING_SPELL, P_EXPERT),
    DefSkill(Skill.P_DIVINATION_SPELL, P_EXPERT),
    DefSkill(Skill.P_CLERIC_SPELL, P_EXPERT),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_BASIC),
)

SKILL_R: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_EXPERT),
    DefSkill(Skill.P_KNIFE, P_EXPERT),
    DefSkill(Skill.P_SHORT_SWORD, P_EXPERT),
    DefSkill(Skill.P_BROAD_SWORD, P_SKILLED),
    DefSkill(Skill.P_LONG_SWORD, P_SKILLED),
    DefSkill(Skill.P_TWO_HANDED_SWORD, P_BASIC),
    DefSkill(Skill.P_SABER, P_SKILLED),
    DefSkill(Skill.P_CLUB, P_SKILLED),
    DefSkill(Skill.P_MACE, P_SKILLED),
    DefSkill(Skill.P_MORNING_STAR, P_BASIC),
    DefSkill(Skill.P_FLAIL, P_BASIC),
    DefSkill(Skill.P_HAMMER, P_BASIC),
    DefSkill(Skill.P_POLEARMS, P_BASIC),
    DefSkill(Skill.P_SPEAR, P_BASIC),
    DefSkill(Skill.P_CROSSBOW, P_EXPERT),
    DefSkill(Skill.P_DART, P_EXPERT),
    DefSkill(Skill.P_SHURIKEN, P_SKILLED),
    DefSkill(Skill.P_DIVINATION_SPELL, P_SKILLED),
    DefSkill(Skill.P_ESCAPE_SPELL, P_SKILLED),
    DefSkill(Skill.P_MATTER_SPELL, P_SKILLED),
    DefSkill(Skill.P_RIDING, P_BASIC),
    DefSkill(Skill.P_TWO_WEAPON_COMBAT, P_EXPERT),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_EXPERT),
)

SKILL_RAN: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_EXPERT),
    DefSkill(Skill.P_KNIFE, P_SKILLED),
    DefSkill(Skill.P_AXE, P_SKILLED),
    DefSkill(Skill.P_PICK_AXE, P_BASIC),
    DefSkill(Skill.P_SHORT_SWORD, P_BASIC),
    DefSkill(Skill.P_MORNING_STAR, P_BASIC),
    DefSkill(Skill.P_FLAIL, P_SKILLED),
    DefSkill(Skill.P_HAMMER, P_BASIC),
    DefSkill(Skill.P_QUARTERSTAFF, P_BASIC),
    DefSkill(Skill.P_POLEARMS, P_SKILLED),
    DefSkill(Skill.P_SPEAR, P_EXPERT),
    DefSkill(Skill.P_TRIDENT, P_BASIC),
    DefSkill(Skill.P_BOW, P_EXPERT),
    DefSkill(Skill.P_SLING, P_EXPERT),
    DefSkill(Skill.P_CROSSBOW, P_EXPERT),
    DefSkill(Skill.P_DART, P_EXPERT),
    DefSkill(Skill.P_SHURIKEN, P_SKILLED),
    DefSkill(Skill.P_BOOMERANG, P_EXPERT),
    DefSkill(Skill.P_WHIP, P_BASIC),
    DefSkill(Skill.P_HEALING_SPELL, P_BASIC),
    DefSkill(Skill.P_DIVINATION_SPELL, P_EXPERT),
    DefSkill(Skill.P_ESCAPE_SPELL, P_BASIC),
    DefSkill(Skill.P_RIDING, P_BASIC),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_BASIC),
)

SKILL_S: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_BASIC),
    DefSkill(Skill.P_KNIFE, P_SKILLED),
    DefSkill(Skill.P_SHORT_SWORD, P_EXPERT),
    DefSkill(Skill.P_BROAD_SWORD, P_SKILLED),
    DefSkill(Skill.P_LONG_SWORD, P_EXPERT),
    DefSkill(Skill.P_TWO_HANDED_SWORD, P_EXPERT),
    DefSkill(Skill.P_SABER, P_BASIC),
    DefSkill(Skill.P_FLAIL, P_SKILLED),
    DefSkill(Skill.P_QUARTERSTAFF, P_BASIC),
    DefSkill(Skill.P_POLEARMS, P_SKILLED),
    DefSkill(Skill.P_SPEAR, P_SKILLED),
    DefSkill(Skill.P_LANCE, P_SKILLED),
    DefSkill(Skill.P_BOW, P_EXPERT),
    DefSkill(Skill.P_SHURIKEN, P_EXPERT),
    DefSkill(Skill.P_ATTACK_SPELL, P_BASIC),
    DefSkill(Skill.P_DIVINATION_SPELL, P_BASIC),
    DefSkill(Skill.P_CLERIC_SPELL, P_SKILLED),
    DefSkill(Skill.P_RIDING, P_SKILLED),
    DefSkill(Skill.P_TWO_WEAPON_COMBAT, P_EXPERT),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_MASTER),
)

SKILL_T: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_EXPERT),
    DefSkill(Skill.P_KNIFE, P_SKILLED),
    DefSkill(Skill.P_AXE, P_BASIC),
    DefSkill(Skill.P_PICK_AXE, P_BASIC),
    DefSkill(Skill.P_SHORT_SWORD, P_EXPERT),
    DefSkill(Skill.P_BROAD_SWORD, P_BASIC),
    DefSkill(Skill.P_LONG_SWORD, P_BASIC),
    DefSkill(Skill.P_TWO_HANDED_SWORD, P_BASIC),
    DefSkill(Skill.P_SABER, P_SKILLED),
    DefSkill(Skill.P_MACE, P_BASIC),
    DefSkill(Skill.P_MORNING_STAR, P_BASIC),
    DefSkill(Skill.P_FLAIL, P_BASIC),
    DefSkill(Skill.P_HAMMER, P_BASIC),
    DefSkill(Skill.P_QUARTERSTAFF, P_BASIC),
    DefSkill(Skill.P_POLEARMS, P_BASIC),
    DefSkill(Skill.P_SPEAR, P_BASIC),
    DefSkill(Skill.P_TRIDENT, P_BASIC),
    DefSkill(Skill.P_LANCE, P_BASIC),
    DefSkill(Skill.P_BOW, P_BASIC),
    DefSkill(Skill.P_SLING, P_BASIC),
    DefSkill(Skill.P_CROSSBOW, P_BASIC),
    DefSkill(Skill.P_DART, P_EXPERT),
    DefSkill(Skill.P_SHURIKEN, P_BASIC),
    DefSkill(Skill.P_BOOMERANG, P_BASIC),
    DefSkill(Skill.P_WHIP, P_BASIC),
    DefSkill(Skill.P_UNICORN_HORN, P_SKILLED),
    DefSkill(Skill.P_DIVINATION_SPELL, P_BASIC),
    DefSkill(Skill.P_ENCHANTMENT_SPELL, P_BASIC),
    DefSkill(Skill.P_ESCAPE_SPELL, P_SKILLED),
    DefSkill(Skill.P_RIDING, P_BASIC),
    DefSkill(Skill.P_TWO_WEAPON_COMBAT, P_SKILLED),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_SKILLED),
)

SKILL_V: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_EXPERT),
    DefSkill(Skill.P_AXE, P_EXPERT),
    DefSkill(Skill.P_PICK_AXE, P_SKILLED),
    DefSkill(Skill.P_SHORT_SWORD, P_SKILLED),
    DefSkill(Skill.P_BROAD_SWORD, P_SKILLED),
    DefSkill(Skill.P_LONG_SWORD, P_EXPERT),
    DefSkill(Skill.P_TWO_HANDED_SWORD, P_EXPERT),
    DefSkill(Skill.P_SABER, P_BASIC),
    DefSkill(Skill.P_HAMMER, P_EXPERT),
    DefSkill(Skill.P_QUARTERSTAFF, P_BASIC),
    DefSkill(Skill.P_POLEARMS, P_SKILLED),
    DefSkill(Skill.P_SPEAR, P_EXPERT),
    DefSkill(Skill.P_TRIDENT, P_BASIC),
    DefSkill(Skill.P_LANCE, P_SKILLED),
    DefSkill(Skill.P_SLING, P_BASIC),
    DefSkill(Skill.P_ATTACK_SPELL, P_BASIC),
    DefSkill(Skill.P_ESCAPE_SPELL, P_BASIC),
    DefSkill(Skill.P_RIDING, P_SKILLED),
    DefSkill(Skill.P_TWO_WEAPON_COMBAT, P_SKILLED),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_EXPERT),
)

SKILL_W: Tuple[DefSkill, ...] = (
    DefSkill(Skill.P_DAGGER, P_EXPERT),
    DefSkill(Skill.P_KNIFE, P_SKILLED),
    DefSkill(Skill.P_AXE, P_SKILLED),
    DefSkill(Skill.P_SHORT_SWORD, P_BASIC),
    DefSkill(Skill.P_CLUB, P_SKILLED),
    DefSkill(Skill.P_MACE, P_BASIC),
    DefSkill(Skill.P_QUARTERSTAFF, P_EXPERT),
    DefSkill(Skill.P_POLEARMS, P_SKILLED),
    DefSkill(Skill.P_SPEAR, P_BASIC),
    DefSkill(Skill.P_TRIDENT, P_BASIC),
    DefSkill(Skill.P_SLING, P_SKILLED),
    DefSkill(Skill.P_DART, P_EXPERT),
    DefSkill(Skill.P_SHURIKEN, P_BASIC),
    DefSkill(Skill.P_ATTACK_SPELL, P_EXPERT),
    DefSkill(Skill.P_HEALING_SPELL, P_SKILLED),
    DefSkill(Skill.P_DIVINATION_SPELL, P_EXPERT),
    DefSkill(Skill.P_ENCHANTMENT_SPELL, P_SKILLED),
    DefSkill(Skill.P_CLERIC_SPELL, P_SKILLED),
    DefSkill(Skill.P_ESCAPE_SPELL, P_EXPERT),
    DefSkill(Skill.P_MATTER_SPELL, P_EXPERT),
    DefSkill(Skill.P_RIDING, P_BASIC),
    DefSkill(Skill.P_BARE_HANDED_COMBAT, P_BASIC),
)

# C: skills_for_role's switch (u_init.c 1044-1087) -- the role's PM
# number to its def_skill table.
_SKILL_TABLES: dict = {
    PM_ARCHEOLOGIST: SKILL_A,
    PM_BARBARIAN: SKILL_B,
    PM_CAVE_DWELLER: SKILL_C,
    PM_HEALER: SKILL_H,
    PM_KNIGHT: SKILL_K,
    PM_MONK: SKILL_MON,
    PM_CLERIC: SKILL_P,
    PM_RANGER: SKILL_RAN,
    PM_ROGUE: SKILL_R,
    PM_SAMURAI: SKILL_S,
    PM_TOURIST: SKILL_T,
    PM_VALKYRIE: SKILL_V,
    PM_WIZARD: SKILL_W,
}


# ------------------------------------------------------------
# Discovery (C: u_init.c 574-629)
# ------------------------------------------------------------


def knows_object(world: World, obj: int, override_pauper: bool) -> None:
    """C: knows_object (574-581) -- mark an object type as known
    without having encountered it (``discover_object``'s
    mark_as_known half)."""
    if you(world.hero).uroleplay.pauper and not override_pauper:
        return
    discover_object(world.obj_tables, obj, True, False, False)


def knows_class(world: World, sym: int) -> None:
    """C: knows_class (585-629) -- pre-discover every non-magical
    object of a class, with the three "looks like a magic one"
    exceptions and the role filters on the weapons."""
    if you(world.hero).uroleplay.pauper:
        return

    bases = world.obj_tables.bases
    for ct in range(bases[sym], bases[sym + 1]):
        # not flagged as magic but shouldn't be pre-discovered (small
        # shields look the same as two types of magical shield;
        # cornuthaum / dunce cap look the same as each other)
        if ct in (int(O.CORNUTHAUM), int(O.DUNCE_CAP), int(O.SMALL_SHIELD)):
            continue
        if sym == int(ObjClass.WEAPON):
            odummy = _ObjRef(otyp=ct, oclass=sym)
            # arbitrary: only knights and samurai recognize polearms
            if not (
                role_if(world, PM_KNIGHT) or role_if(world, PM_SAMURAI)
            ) and is_pole(odummy):
                continue
            # rangers know all launchers, ammo and spears regardless of
            # race/species, but not other weapons
            if role_if(world, PM_RANGER) and not (
                is_launcher(odummy) or is_ammo(odummy) or is_spear(odummy)
            ):
                continue
            # rogues know daggers, regardless of racial variations
            if role_if(world, PM_ROGUE) and OBJECTS[ct].subtyp != int(Skill.P_DAGGER):
                continue

        if OBJECTS[ct].oclass == sym and not OBJECTS[ct].magic:
            knows_object(world, ct, False)


# ------------------------------------------------------------
# The role kit (C: u_init.c 636-788)
# ------------------------------------------------------------


def _dealloc_obj(world: World, obj: Item) -> None:
    """C: dealloc_obj (mkobj.c) -- drop an object that was never
    placed.  The port's item registry is World.items; the object is
    unlinked from it (a freshly mksobj'd / mkobj'd item is ``pos``-less
    and carrier-less, so there is nothing else to undo)."""
    world.items.pop(obj.id, None)


def u_init_role(world: World, rng) -> None:
    """C: u_init_role (636-788) -- the role's starting inventory.

    The C switch is on ``Role_switch`` (the hero's role PM number);
    every arm is ``ini_inv`` of the role table, the optional extras
    with their rn2 gates, the knows_object / knows_class calls and the
    two starting-gold writes (``u.umoney0``)."""
    hero = world.hero
    which = ROLES[world.hero_role].mnum
    state = world.u_init

    if which == PM_ARCHEOLOGIST:
        ini_inv(world, rng, ARCHEOLOGIST)
        if not _rn2(rng, 10):
            ini_inv(world, rng, TINOPENER)
        elif not _rn2(rng, 4):
            ini_inv(world, rng, LAMP)
        elif not _rn2(rng, 5):
            ini_inv(world, rng, MAGICMARKER)
        knows_object(world, int(O.SACK), False)
        # FALSE: don't override pauper here, but TOUCHSTONE will be
        # made known in pauper_reinit()
        knows_object(world, int(O.TOUCHSTONE), False)

    elif which == PM_BARBARIAN:
        # rn2(100) > 50 necessary for some choices because some random
        # number generators are bad enough to seriously skew the
        # results if we use rn2(2)
        if _rn2(rng, 100) >= 50:
            ini_inv(world, rng, BARBARIAN_0)
        else:
            ini_inv(world, rng, BARBARIAN_1)
        if not _rn2(rng, 6):
            ini_inv(world, rng, LAMP)
        knows_class(world, int(ObjClass.WEAPON))  # excluding polearms
        knows_class(world, int(ObjClass.ARMOR))

    elif which == PM_CAVE_DWELLER:
        ini_inv(world, rng, CAVE_MAN)

    elif which == PM_HEALER:
        you(hero).umoney0 = _rn2(rng, 1000) + 1001  # C: rn1(1000, 1001)
        ini_inv(world, rng, HEALER)
        if not _rn2(rng, 25):
            ini_inv(world, rng, LAMP)
        knows_object(world, int(O.POT_FULL_HEALING), False)

    elif which == PM_KNIGHT:
        ini_inv(world, rng, KNIGHT)
        knows_class(world, int(ObjClass.WEAPON))  # all weapons
        knows_class(world, int(ObjClass.ARMOR))
        # give knights chess-like mobility--idea from wooledge@..cwru.edu
        # (C: HJumping |= FROMOUTSIDE -- the port's intrinsic set)
        you(hero).intrinsics.add(Prop.JUMPING)

    elif which == PM_MONK:
        ini_inv(world, rng, MONK)
        m_spell = (HEALING_BOOK, PROTECTION_BOOK, CONFUSE_MONSTER_BOOK)
        ini_inv(world, rng, m_spell[_rn2(rng, 90) // 30])  # [0..2]
        if not _rn2(rng, 4):
            ini_inv(world, rng, MAGICMARKER)
        elif not _rn2(rng, 10):
            ini_inv(world, rng, LAMP)
        knows_class(world, int(ObjClass.ARMOR))
        # sufficiently martial-arts oriented item to ignore language issue
        knows_object(world, int(O.SHURIKEN), False)

    elif which == PM_CLERIC:  # priest/priestess
        ini_inv(world, rng, PRIEST)
        if not _rn2(rng, 5):
            ini_inv(world, rng, MAGICMARKER)
        elif not _rn2(rng, 10):
            ini_inv(world, rng, LAMP)
        knows_object(world, int(O.POT_WATER), True)  # override pauper

    elif which == PM_RANGER:
        ini_inv(world, rng, RANGER)
        knows_class(world, int(ObjClass.WEAPON))  # bows, arrows, spears only

    elif which == PM_ROGUE:
        you(hero).umoney0 = 0
        ini_inv(world, rng, ROGUE)
        if not _rn2(rng, 5):
            ini_inv(world, rng, BLINDFOLD)
        knows_object(world, int(O.SACK), False)
        knows_class(world, int(ObjClass.WEAPON))  # daggers only

    elif which == PM_SAMURAI:
        ini_inv(world, rng, SAMURAI)
        if not _rn2(rng, 5):
            ini_inv(world, rng, BLINDFOLD)
        knows_class(world, int(ObjClass.WEAPON))  # all weapons
        knows_class(world, int(ObjClass.ARMOR))
        # in order to assist non-Japanese speakers, pre-discover items
        # that switch to Japanese names when playing as a Samurai --
        # the Japanese_item_name() loop is the ledger row above
        # (u_init.c 746-752).

    elif which == PM_TOURIST:
        you(hero).umoney0 = _rn2(rng, 1000) + 1  # C: rnd(1000)
        ini_inv(world, rng, TOURIST)
        if not _rn2(rng, 25):
            ini_inv(world, rng, TINOPENER)
        elif not _rn2(rng, 25):
            ini_inv(world, rng, LEASH)
        elif not _rn2(rng, 25):
            ini_inv(world, rng, TOWEL)
        elif not _rn2(rng, 20):
            ini_inv(world, rng, MAGICMARKER)

    elif which == PM_VALKYRIE:
        ini_inv(world, rng, VALKYRIE)
        if not _rn2(rng, 6):
            ini_inv(world, rng, LAMP)
        knows_class(world, int(ObjClass.WEAPON))  # excludes polearms
        knows_class(world, int(ObjClass.ARMOR))

    elif which == PM_WIZARD:
        ini_inv(world, rng, WIZARD)
        if not _rn2(rng, 5):
            ini_inv(world, rng, BLINDFOLD)

    # the default arm of C's switch is impossible(): no role, no kit

    state.nocreate = int(O.STRANGE_OBJECT)
    state.nocreate2 = int(O.STRANGE_OBJECT)
    state.nocreate3 = int(O.STRANGE_OBJECT)
    state.nocreate4 = int(O.STRANGE_OBJECT)


# ------------------------------------------------------------
# The race kit (C: u_init.c 791-864)
# ------------------------------------------------------------


def u_init_race(world: World, rng) -> None:
    """C: u_init_race (791-864) -- the race's extras: the elf
    instrument, the orc's extra food and the race's known objects."""
    which = RACES[world.hero_race].mnum

    if which == PM_HUMAN:
        pass  # nothing special

    elif which == PM_ELF:
        # Elves are people of music and song, or they are warriors.
        # Non-warriors get an instrument; the trotyp table is the
        # non-magic instruments only.
        if role_if(world, PM_CLERIC) or role_if(world, PM_WIZARD):
            trotyp = (
                int(O.WOODEN_FLUTE),
                int(O.TOOLED_HORN),
                int(O.WOODEN_HARP),
                int(O.BELL),
                int(O.BUGLE),
                int(O.LEATHER_DRUM),
            )
            instrument = (
                TrObj(trotyp[_rn2(rng, len(trotyp))], 0, int(ObjClass.TOOL), 1, 1, 0),
            )
            ini_inv(world, rng, instrument)
        # Elves can recognize all elvish objects
        for otyp in (
            O.ELVEN_SHORT_SWORD,
            O.ELVEN_ARROW,
            O.ELVEN_BOW,
            O.ELVEN_SPEAR,
            O.ELVEN_DAGGER,
            O.ELVEN_BROADSWORD,
            O.ELVEN_MITHRIL_COAT,
            O.ELVEN_LEATHER_HELM,
            O.ELVEN_SHIELD,
            O.ELVEN_BOOTS,
            O.ELVEN_CLOAK,
        ):
            knows_object(world, int(otyp), False)

    elif which == PM_DWARF:
        # Dwarves can recognize all dwarvish objects
        for otyp in (
            O.DWARVISH_SPEAR,
            O.DWARVISH_SHORT_SWORD,
            O.DWARVISH_MATTOCK,
            O.DWARVISH_IRON_HELM,
            O.DWARVISH_MITHRIL_COAT,
            O.DWARVISH_CLOAK,
            O.DWARVISH_ROUNDSHIELD,
        ):
            knows_object(world, int(otyp), False)

    elif which == PM_GNOME:
        pass

    elif which == PM_ORC:
        # compensate for generally inferior equipment
        if not role_if(world, PM_WIZARD):
            ini_inv(world, rng, XTRA_FOOD)
        # Orcs can recognize all orcish objects
        for otyp in (
            O.ORCISH_SHORT_SWORD,
            O.ORCISH_ARROW,
            O.ORCISH_BOW,
            O.ORCISH_SPEAR,
            O.ORCISH_DAGGER,
            O.ORCISH_CHAIN_MAIL,
            O.ORCISH_RING_MAIL,
            O.ORCISH_HELM,
            O.ORCISH_SHIELD,
            O.URUK_HAI_SHIELD,
            O.ORCISH_CLOAK,
        ):
            knows_object(world, int(otyp), False)


# ------------------------------------------------------------
# The pauper conduct (C: u_init.c 869-925)
# ------------------------------------------------------------


def pauper_reinit(world: World) -> None:
    """C: pauper_reinit (869-925) -- for the 'pauper' ('unprepared')
    conduct: take away any skills better than unskilled (and refund
    the slots) and pre-discover the role's key item."""
    if not you(world.hero).uroleplay.pauper:
        return

    which = ROLES[world.hero_role].mnum
    skills = you(world.hero).skills
    if skills is not None:
        for skill in range(P_NUM_SKILLS):
            if skills.skill[skill] > P_UNSKILLED:
                skills.skill[skill] = P_UNSKILLED
                skills.advance[skill] = 0
        # pauper has lost out on initial skills, but provide some
        # unspent skill credits to make up for that
        skills.weapon_slots = 2

    preknown = int(O.STRANGE_OBJECT)
    if which == PM_HEALER:
        preknown = int(O.SPE_HEALING)
    elif which in (PM_CLERIC, PM_KNIGHT, PM_MONK):
        preknown = int(O.SPE_PROTECTION)
    elif which == PM_WIZARD:
        preknown = int(O.SPE_FORCE_BOLT)
    elif which == PM_ARCHEOLOGIST:
        preknown = int(O.TOUCHSTONE)
    elif which == PM_CAVE_DWELLER:
        preknown = int(O.FLINT)
    elif which in (PM_ROGUE, PM_TOURIST):
        preknown = int(O.SACK)
    elif which == PM_SAMURAI:
        # food ration isn't interesting to discover, but put "gunyoki"
        # into the discoveries list for players who might not recognize
        # what it is
        preknown = int(O.FOOD_RATION)
    # PM_BARBARIAN / PM_RANGER / PM_VALKYRIE: nothing
    if preknown != int(O.STRANGE_OBJECT):
        knows_object(world, preknown, True)


# ------------------------------------------------------------
# The carry-weight boost (C: u_init.c 928-940)
# ------------------------------------------------------------


def u_init_carry_attr_boost(world: World, rng) -> List:
    """C: u_init_carry_attr_boost (928-940) -- boost STR and CON
    until the hero can carry what it was given (especially for
    Tourists).  Returns the events adjattrib produced."""
    events: List = []
    while inv_weight(world.hero) > 0:
        changed, ev = adjattrib(world, A_STR, 1, 1, rng)
        events += ev
        if changed:
            continue
        changed, ev = adjattrib(world, A_CON, 1, 1, rng)
        events += ev
        if changed:
            continue
        # only get here when didn't boost strength or constitution
        break
    return events


# ------------------------------------------------------------
# The skill tables (C: u_init.c 1039-1105)
# ------------------------------------------------------------


def skills_for_role(world: World) -> Tuple[DefSkill, ...]:
    """C: skills_for_role (1039-1090) -- the role's ``def_skill``
    table (the skill maxima ``skill_init`` reads)."""
    which = ROLES[world.hero_role].mnum
    table = _SKILL_TABLES.get(which)
    if table is None:
        raise ValueError(f"No skills found for role {which}")
    return table


def restricted_spell_discipline(world: World, otyp: int) -> bool:
    """C: restricted_spell_discipline (1093-1105) -- True when the
    spell's skill category is not in the role's table at all (the
    hero can never learn it)."""
    this_skill = spell_skilltype(otyp)
    for ds in skills_for_role(world):
        if ds.skill == this_skill:
            return False
    return True


def spell_skilltype(otyp: int) -> int:
    """C: spell_skilltype (spell.c 856-859) -- the spell's skill
    category (``objects[otyp].oc_skill``)."""
    return OBJECTS[otyp].subtyp


# ------------------------------------------------------------
# The inventory builder (C: u_init.c 1108-1366)
# ------------------------------------------------------------


def trquan(rng, trop: TrObj) -> int:
    """C: trquan (1108-1114) -- the quantity a trobj row rolls."""
    if not trop.trquan_min:
        return 1
    return trop.trquan_min + _rn2(rng, trop.trquan_max - trop.trquan_min + 1)


def ini_inv_mkobj_filter(
    world: World, rng, oclass: int, got_level1_spellbook: bool
) -> Item:
    """C: ini_inv_mkobj_filter (1117-1177) -- a random object of
    ``oclass``, re-rolled while it is a too-powerful or useless one.

    After 1000 re-rolls it gives up and hands out the pancake (C's
    own joke arm)."""
    state = world.u_init
    obj = mkobj(world, rng, oclass, False)
    otyp = obj.otyp
    trycnt = 0

    while (
        otyp == int(O.WAN_WISHING)
        or otyp == state.nocreate
        or otyp == state.nocreate2
        or otyp == state.nocreate3
        or otyp == state.nocreate4
        or otyp == int(O.RIN_LEVITATION)
        # 'useless' items
        or otyp == int(O.POT_HALLUCINATION)
        or otyp == int(O.POT_ACID)
        or otyp == int(O.SCR_AMNESIA)
        or otyp == int(O.SCR_FIRE)
        or otyp == int(O.SCR_BLANK_PAPER)
        or otyp == int(O.SPE_BLANK_PAPER)
        or otyp == int(O.RIN_AGGRAVATE_MONSTER)
        or otyp == int(O.RIN_HUNGER)
        or otyp == int(O.WAN_NOTHING)
        # orcs start with poison resistance
        or (otyp == int(O.RIN_POISON_RESISTANCE) and race_if(world, PM_ORC))
        # Monks don't use weapons
        or (otyp == int(O.SCR_ENCHANT_WEAPON) and role_if(world, PM_MONK))
        # wizard patch -- they already have one
        or (otyp == int(O.SPE_FORCE_BOLT) and role_if(world, PM_WIZARD))
        # powerful spells are either useless to low level players or
        # unbalancing; also spells in restricted skill categories
        or (
            obj.oclass == int(ObjClass.SPBOOK)
            and (
                OBJECTS[otyp].spell_level > (3 if got_level1_spellbook else 1)
                or restricted_spell_discipline(world, otyp)
            )
        )
        or otyp == int(O.SPE_NOVEL)
    ):
        _dealloc_obj(world, obj)
        trycnt += 1
        if trycnt > 1000:
            # This lonely pancake's potential will never be realized...
            obj = mksobj(world, rng, int(O.PANCAKE), True, False)
            break
        obj = mkobj(world, rng, oclass, False)
        otyp = obj.otyp
    return obj


def ini_inv_obj_substitution(world: World, trop: TrObj, obj: Item) -> int:
    """C: ini_inv_obj_substitution (1181-1203) -- the race-specific
    substitution (an elf's dagger is an elven dagger).  Returns the
    (possibly new) otyp."""
    if RACES[world.hero_race].mnum != PM_HUMAN:
        for sub in INV_SUBS:
            if sub.race_pm == RACES[world.hero_race].mnum and obj.otyp == sub.item_otyp:
                obj.otyp = sub.subs_otyp
                break
    return obj.otyp


def ini_inv_adjust_obj(world: World, rng, trop: TrObj, obj: Item) -> bool:
    """C: ini_inv_adjust_obj (1207-1250) -- the post-creation fixups:
    the quantity, the knowledge bits, the bless state, the
    enchantment and the weight.  Returns C's ``stop`` (True = one item
    only, the weapon / tool arm)."""
    stop = False
    if trop.trclass == int(ObjClass.COIN):
        # no "blessed" or "identified" money
        obj.quan = you(world.hero).umoney0
    else:
        if OBJECTS[obj.otyp].uses_known:
            obj.known = True
        # not observe_object during startup, that's handled later
        obj.dknown = True
        obj.bknown = True
        obj.rknown = True
        if is_container(obj) or obj.otyp == int(O.STATUE):
            obj.cknown = True
            obj.lknown = True
            obj.otrapped = False
        obj.cursed = False
        # C u_init.c 1224-1225: a non-chaotic hero's kit starts clean
        if obj.opoisoned and world.hero_align != A_CHAOTIC:
            obj.opoisoned = False
        if obj.oclass in (int(ObjClass.WEAPON), int(ObjClass.TOOL)):
            obj.quan = trquan(rng, trop)
            stop = True
        elif (
            obj.oclass == int(ObjClass.GEM)
            and is_graystone(obj)
            and obj.otyp != int(O.FLINT)
        ):
            obj.quan = 1
        if trop.trspe != UNDEF_SPE:
            obj.spe = trop.trspe
            if trop.trotyp == int(O.MAGIC_MARKER) and obj.spe < 96:
                obj.spe += _rn2(rng, 4)
        else:
            # Don't start with +0 or negative rings
            if (
                OBJECTS[obj.otyp].oclass == int(ObjClass.RING)
                and OBJECTS[obj.otyp].charged
                and obj.spe <= 0
            ):
                obj.spe = _rne(rng, 3)
        if trop.trbless != UNDEF_BLESS:
            obj.blessed = bool(trop.trbless)
    # defined after setting otyp+quan + blessedness
    obj.owt = weight(world, obj)
    return stop


def ini_inv_use_obj(world: World, obj: Item) -> None:
    """C: ini_inv_use_obj (1253-1298) -- wear it, wield it, learn it:
    the "the hero has it in hand" half of the starting kit."""
    hero = world.hero

    # Make the type known if necessary
    if OBJECTS[obj.otyp].descr is not None and obj.known:
        discover_object(world.obj_tables, obj.otyp, True, True, False)
    if obj.otyp == int(O.OIL_LAMP):
        discover_object(world.obj_tables, int(O.POT_OIL), True, True, False)

    if obj.oclass == int(ObjClass.ARMOR):
        if (
            is_shield(obj)
            and which_armor(world, hero, W_ARMS) is None
            and not (
                which_armor(world, hero, W_WEP) is not None
                and bimanual(which_armor(world, hero, W_WEP))
            )
        ):
            # make sure we aren't two-weaponing (academic; no one
            # starts that way)
            set_twoweap(world, hero, False)
            setworn(hero, obj, W_ARMS)
        elif is_helmet(obj) and which_armor(world, hero, W_ARMH) is None:
            setworn(hero, obj, W_ARMH)
        elif is_gloves(obj) and which_armor(world, hero, W_ARMG) is None:
            setworn(hero, obj, W_ARMG)
        elif is_shirt(obj) and which_armor(world, hero, W_ARMU) is None:
            setworn(hero, obj, W_ARMU)
        elif is_cloak(obj) and which_armor(world, hero, W_ARMC) is None:
            setworn(hero, obj, W_ARMC)
        elif is_boots(obj) and which_armor(world, hero, W_ARMF) is None:
            setworn(hero, obj, W_ARMF)
        elif is_suit(obj) and which_armor(world, hero, W_ARM) is None:
            setworn(hero, obj, W_ARM)

    if (
        obj.oclass == int(ObjClass.WEAPON)
        or is_weptool(obj)
        or obj.otyp in (int(O.TIN_OPENER), int(O.FLINT), int(O.ROCK))
    ):
        if is_ammo(obj) or is_missile(obj):
            if which_armor(world, hero, W_QUIVER) is None:
                setuqwep(world, hero, obj)
        elif which_armor(world, hero, W_WEP) is None and (
            which_armor(world, hero, W_ARMS) is None or not bimanual(obj)
        ):
            setuwep(world, hero, obj)
        elif which_armor(world, hero, W_SWAPWEP) is None:
            setuswapwep(world, hero, obj)

    # C: if (obj->oclass == SPBOOK_CLASS && obj->otyp != SPE_BLANK_PAPER)
    # initialspell(obj) -- the ledger row above (no spell memorisation).


def ini_inv(world: World, rng, table: Sequence[TrObj]) -> None:
    """C: ini_inv (1300-1366) -- build one trobj table into the
    hero's pack (mksobj / mkobj, the race substitution, the adjust
    pass, addinv) and the ``nocreate`` bookkeeping."""
    hero = world.hero
    state = world.u_init
    got_sp1 = False  # got a level 1 spellbook?

    if you(hero).uroleplay.pauper:  # pauper gets no items
        return

    index = 0
    quan = trquan(rng, table[0])
    while index < len(table):
        trop = table[index]
        otyp = trop.trotyp
        if otyp != UNDEF_TYP:
            obj = mksobj(world, rng, otyp, True, False)
        else:  # UNDEF_TYP: a random object of the class
            obj = ini_inv_mkobj_filter(world, rng, trop.trclass, got_sp1)
            otyp = obj.otyp
            # Heavily relies on the facts that 1) we create wands
            # before rings, that 2) we create rings before spellbooks,
            # and that 3) not more than 1 object of a particular symbol
            # is to be prohibited.
            if otyp in (
                int(O.WAN_POLYMORPH),
                int(O.RIN_POLYMORPH),
                int(O.POT_POLYMORPH),
            ):
                state.nocreate = int(O.RIN_POLYMORPH_CONTROL)
            elif otyp == int(O.RIN_POLYMORPH_CONTROL):
                state.nocreate = int(O.RIN_POLYMORPH)
                state.nocreate2 = int(O.SPE_POLYMORPH)
                state.nocreate3 = int(O.POT_POLYMORPH)
            # Don't have 2 of the same ring or spellbook
            if obj.oclass in (int(ObjClass.RING), int(ObjClass.SPBOOK)):
                state.nocreate4 = otyp

        otyp = ini_inv_obj_substitution(world, trop, obj)

        # nudist gets no armor
        if you(hero).uroleplay.nudist and obj.oclass == int(ObjClass.ARMOR):
            _dealloc_obj(world, obj)
            index += 1
            continue  # C: trop++; continue; (quan is not recomputed)

        if ini_inv_adjust_obj(world, rng, trop, obj):
            quan = 1
        obj = addinv(world, hero.id, obj)

        # First spellbook should be level 1 - did we get it?
        if obj.oclass == int(ObjClass.SPBOOK) and OBJECTS[obj.otyp].spell_level == 1:
            got_sp1 = True

        quan -= 1
        if quan:
            continue  # make a similar object
        index += 1
        if index < len(table):
            quan = trquan(rng, table[index])


# ------------------------------------------------------------
# The entry points (C: u_init.c 1372-1414)
# ------------------------------------------------------------


def u_init_inventory_attrs(world: World, rng) -> List:
    """C: u_init_inventory_attrs (1372-1393) -- (re)build the hero's
    starting inventory and attributes.  C's own comment: "this
    function can be run multiple times and will overwrite the effects
    of previous runs"."""
    hero = world.hero
    events: List = []

    for item in list(hero.inventory):
        useupall(world, hero.id, item)

    you(hero).umoney0 = 0
    u_init_role(world, rng)
    u_init_race(world, rng)

    # C: if (discover) ini_inv(Wishing) -- flags.explore, read
    # through core.options (the wizard-mode discover-everything flag)
    from .options import get_option

    if get_option(world, "discover"):
        ini_inv(world, rng, WISHING)
    if you(hero).umoney0:
        ini_inv(world, rng, MONEY)
    you(hero).umoney0 = you(hero).umoney0 + hidden_gold(world, hero, True)

    init_attr(world, rng, 75)  # init attribute values
    events += vary_init_attr(world, rng)  # minor variation to attrs
    events += u_init_carry_attr_boost(world, rng)
    return events


def u_init_skills_discoveries(world: World, rng) -> None:
    """C: u_init_skills_discoveries (1397-1414) -- the side effects of
    the starting inventory (worn / wielded / discovered), the role's
    skill table, the pauper re-init and the "at least one spell
    means enough Pw" bump."""
    hero = world.hero

    for item in list(hero.inventory):
        ini_inv_use_obj(world, item)

    role = ROLES[world.hero_role]
    held = tuple(item.otyp for item in hero.inventory)
    skills = you(hero).skills
    if skills is None:
        raise ValueError("u_init_skills_discoveries: the hero has no skill table")
    skill_init(
        skills,
        skills_for_role(world),
        held=held,
        role=role.name.m.lower(),
        spell_skill=spell_skilltype(role.spelspec),
    )

    if you(hero).uroleplay.pauper:
        pauper_reinit(world)

    # If we have at least one spell, force starting Pw to be enough,
    # so hero can cast the level 1 spell they should have
    if known_spells(world) and you(hero).uenmax < SPELL_LEV_PW * 1:
        you(hero).uen = SPELL_LEV_PW * 1
        you(hero).uenmax = SPELL_LEV_PW * 1
        you(hero).uenpeak = SPELL_LEV_PW * 1
        you(hero).ueninc[you(hero).ulevel] = SPELL_LEV_PW * 1

    # C: find_ac() -- the port's AC is computed on demand
    # (core.worn.uac); there is no cached u.ac to write.
