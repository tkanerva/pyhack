"""The player-class monsters (port of src/mplayer.c).

C provenance (all src/mplayer.c):

  mk_mplayer          117-317
  mk_mplayer_armor     94-115
  create_mplayers     326-353
  mplayer_talk        355-377

``mk_mplayer`` is the ``create_monster`` mk_mplayer arm (sp_lev.c
1985-1986): a ``des.monster`` row whose id is one of the thirteen player
types (PM_ARCHAEOLOGIST .. PM_WIZARD) builds a fully equipped
player-class monster instead of a plain mons[] one.  The Quest's knight
guards (dat/Kni-strt.lua) are the first level-program rows that hit
that arm -- until Wave 173 it raised (the standing skip).

The port takes the special=FALSE arm only.  C's ``if (!In_endgame(&u.uz))
special = FALSE;`` (129-130) makes every call outside the endgame
non-special, the level programs pass FALSE (sp_lev.c 1986), and the
port has no endgame level (no u.uz) -- so the special arm is dead here
and stays a named skip.

Named skips (ledger rows):

  SKIP: mplayer.c 137-304 — needs sanctum-endgame — the special (endgame) mplayer arm: the rn1(16,15) m_lev, get_mplname / christen_monst, the FAKE_AMULET_OF_YENDOR, the mk_artifact roll, the mk_mplayer_armor set (armour / cloak / helm / shield / gauntlets / boots + m_dowear), the gems, the gold and the random items

The is_art(otmp, ART_MAGICBANE) spe reset (273-274) has its own
ledger row at the code site (needs artifacts).

Named divergences (no ledger row):

  - mk_mplayer_armor (94-115) is the special arm's helper only, so it
    is not ported;
  - create_mplayers (326-353) has no caller (the endgame's summoner);
  - mplayer_talk (355-377) belongs to the conversation system.

The draws are C's, in C's order: the level / hit-point rolls, the five
default equipment picks (the ``!rn2(...)`` gates short-circuit their
``rnd_class`` draws), the per-role switch, the weapon block's four
rolls, then the three ``rnd(3)``-count item pickers.
"""

from __future__ import annotations

from typing import Any, Optional

from . import muse
from .invent import addinv
from .makemon import makemon, mongets, set_malign
from .mkobj import mksobj, rnd_class, weight
from .mondata import is_mplayer
from .monst import PM_NAMES
from .objects import OBJECTS, O
from .teleport import rloc
from .types import NO_MM_FLAGS, Map, Monster
from .weapon import is_spear, monmightthrowwep

# C: pm.h -- the thirteen player-type mons[] indices (the same range
# des.py's create_monster gate reads).
_PM_ARCHEOLOGIST = PM_NAMES.index("archeologist")
_PM_BARBARIAN = PM_NAMES.index("barbarian")
_PM_CAVE_DWELLER = PM_NAMES.index("cave dweller")
_PM_HEALER = PM_NAMES.index("healer")
_PM_KNIGHT = PM_NAMES.index("knight")
_PM_MONK = PM_NAMES.index("monk")
_PM_CLERIC = PM_NAMES.index("cleric")
_PM_RANGER = PM_NAMES.index("ranger")
_PM_ROGUE = PM_NAMES.index("rogue")
_PM_SAMURAI = PM_NAMES.index("samurai")
_PM_TOURIST = PM_NAMES.index("tourist")
_PM_VALKYRIE = PM_NAMES.index("valkyrie")
_PM_WIZARD = PM_NAMES.index("wizard")

# the sentinel C compares against: STRANGE_OBJECT is 0 (objects.h).
_STRANGE = int(O.STRANGE_OBJECT)


def _role_equipment(world, rng, pmidx: int, equip: "list[int]") -> None:
    """C: mplayer.c 159-254 -- the per-role overrides of the five default
    equipment picks (weapon / armor / cloak / helm / shield, in that
    order in ``equip``).  Every draw is C's own (``rn2(2)`` / ``rn2(4)``
    gates short-circuit their inner draws)."""
    weapon, armor, cloak, helm, shield = equip
    if pmidx == _PM_ARCHEOLOGIST:
        if rng.rn2(2):
            weapon = int(O.BULLWHIP)
    elif pmidx == _PM_BARBARIAN:
        if rng.rn2(2):
            weapon = int(O.TWO_HANDED_SWORD) if rng.rn2(2) else int(O.BATTLE_AXE)
            shield = _STRANGE
        if rng.rn2(2):
            armor = rnd_class(world, rng, int(O.PLATE_MAIL), int(O.CHAIN_MAIL))
        if helm == int(O.HELM_OF_BRILLIANCE):
            helm = _STRANGE
    elif pmidx == _PM_CAVE_DWELLER:
        if rng.rn2(4):
            weapon = int(O.MACE)
        elif rng.rn2(2):
            weapon = int(O.CLUB)
        if helm == int(O.HELM_OF_BRILLIANCE):
            helm = _STRANGE
    elif pmidx == _PM_HEALER:
        if rng.rn2(4):
            weapon = int(O.QUARTERSTAFF)
        elif rng.rn2(2):
            weapon = int(O.UNICORN_HORN) if rng.rn2(2) else int(O.SCALPEL)
        if rng.rn2(4):
            helm = int(O.HELM_OF_BRILLIANCE) if rng.rn2(2) else int(O.HELM_OF_TELEPATHY)
        if rng.rn2(2):
            shield = _STRANGE
    elif pmidx == _PM_KNIGHT:
        if rng.rn2(4):
            weapon = int(O.LONG_SWORD)
        if rng.rn2(2):
            armor = rnd_class(world, rng, int(O.PLATE_MAIL), int(O.CHAIN_MAIL))
    elif pmidx == _PM_MONK:
        weapon = int(O.SHURIKEN) if not rng.rn2(3) else _STRANGE
        armor = _STRANGE
        cloak = int(O.ROBE)
        if rng.rn2(2):
            shield = _STRANGE
    elif pmidx == _PM_CLERIC:
        if rng.rn2(2):
            weapon = int(O.MACE)
        if rng.rn2(2):
            armor = rnd_class(world, rng, int(O.PLATE_MAIL), int(O.CHAIN_MAIL))
        if rng.rn2(4):
            cloak = int(O.ROBE)
        if rng.rn2(4):
            helm = int(O.HELM_OF_BRILLIANCE) if rng.rn2(2) else int(O.HELM_OF_TELEPATHY)
        if rng.rn2(2):
            shield = _STRANGE
    elif pmidx == _PM_RANGER:
        if rng.rn2(2):
            weapon = int(O.ELVEN_DAGGER)
    elif pmidx == _PM_ROGUE:
        if rng.rn2(2):
            weapon = int(O.SHORT_SWORD) if rng.rn2(2) else int(O.ORCISH_DAGGER)
    elif pmidx == _PM_SAMURAI:
        if rng.rn2(2):
            weapon = int(O.KATANA)
    elif pmidx == _PM_TOURIST:
        pass  # C: "Defaults are just fine"
    elif pmidx == _PM_VALKYRIE:
        if rng.rn2(2):
            weapon = int(O.WAR_HAMMER)
        if rng.rn2(2):
            armor = rnd_class(world, rng, int(O.PLATE_MAIL), int(O.CHAIN_MAIL))
    elif pmidx == _PM_WIZARD:
        if rng.rn2(4):
            weapon = int(O.QUARTERSTAFF) if rng.rn2(2) else int(O.ATHAME)
        if rng.rn2(2):
            armor = (
                int(O.BLACK_DRAGON_SCALE_MAIL)
                if rng.rn2(2)
                else int(O.SILVER_DRAGON_SCALE_MAIL)
            )
            cloak = int(O.CLOAK_OF_MAGIC_RESISTANCE)
        if rng.rn2(4):
            helm = int(O.HELM_OF_BRILLIANCE)
        shield = _STRANGE
    equip[:] = [weapon, armor, cloak, helm, shield]


def mk_mplayer(
    world: Any,
    rng: Any,
    ptr: Any,
    x: int,
    y: int,
    map_: Optional[Map] = None,
    lev: Optional[int] = None,
    in_mklev: bool = True,
) -> Optional[Monster]:
    """C: mplayer.c#mk_mplayer (117-317) -- a player-class monster.

    Returns None when ``ptr`` is not a player type (C's early
    ``if (!is_mplayer(ptr)) return NULL``) or when makemon found no
    square.  ``map_`` / ``lev`` / ``in_mklev`` are C's implicit level
    context (the port's makemon arguments).
    """
    if not is_mplayer(ptr):
        return None

    # C: 126-127 -- "insurance": a monster already on the square is
    # teleported away (RLOC_ERR | RLOC_NOMSG; the port's rloc takes
    # msg=False).  The events are level-generation noise, dropped.
    other = world.monster_at_lev(lev, (x, y))
    if other is not None:
        rloc(world, other, rng, msg=False)

    # C: 129-130 -- `if (!In_endgame(&u.uz)) special = FALSE;` -- the
    # port never has the endgame, so `special` is always FALSE (the
    # named skip below).

    mon = makemon(
        world,
        rng,
        ptr,
        (x, y),
        NO_MM_FLAGS,
        map_=map_,
        lev=lev,
        in_mklev=in_mklev,
    )
    if mon is None:
        return None

    # C: 137-139 -- the instance level and the hit points (the special
    # arm's rn1(16, 15) / 30 + rnd(30) is the named skip).
    mon.m_lev = rng.rnd(16)
    mon.hp = mon.max_hp = rng.d(mon.m_lev, 10) + 30
    # C: 146-147
    mon.mpeaceful = False
    set_malign(world, mon)

    # C: 149-157 -- the default equipment picks
    weapon = (
        int(O.LONG_SWORD)
        if not rng.rn2(2)
        else rnd_class(world, rng, int(O.SPEAR), int(O.BULLWHIP))
    )
    armor = rnd_class(
        world, rng, int(O.GRAY_DRAGON_SCALE_MAIL), int(O.YELLOW_DRAGON_SCALE_MAIL)
    )
    cloak = (
        _STRANGE
        if not rng.rn2(8)
        else rnd_class(world, rng, int(O.OILSKIN_CLOAK), int(O.CLOAK_OF_DISPLACEMENT))
    )
    helm = (
        _STRANGE
        if not rng.rn2(8)
        else rnd_class(world, rng, int(O.ELVEN_LEATHER_HELM), int(O.HELM_OF_TELEPATHY))
    )
    shield = (
        _STRANGE
        if not rng.rn2(8)
        else rnd_class(world, rng, int(O.ELVEN_SHIELD), int(O.SHIELD_OF_REFLECTION))
    )

    # C: 159-254 -- the per-role switch
    equip = [weapon, armor, cloak, helm, shield]
    _role_equipment(world, rng, ptr.pmidx, equip)
    weapon = equip[0]

    # C: 256-276 -- the weapon
    if weapon != _STRANGE:
        otmp = mksobj(world, rng, weapon, init=True, artif=False)
        otmp.oeroded = otmp.oeroded2 = 0
        otmp.spe = rng.rn2(4)  # special: rn1(5, 4)
        if not rng.rn2(3):
            otmp.oerodeproof = True
        elif not rng.rn2(2):
            otmp.greased = True
        # C: 264-266 -- `if (special && rn2(2)) otmp = mk_artifact(...)`
        # (the named skip: no special arm, no artifacts)
        # C: 267-270 -- usually increase the stack size of a stackable
        # weapon
        if OBJECTS[otmp.otyp].merge and not otmp.oartifact and monmightthrowwep(otmp):
            otmp.quan += rng.rn2(4 if is_spear(otmp) else 8)
        otmp.owt = weight(world, otmp)
        # SKIP: mplayer.c 273-274 — needs artifacts — the is_art(otmp, ART_MAGICBANE) spe reset (no artifacts in the port: the test reads FALSE)
        # C: 275 -- mpickobj(mtmp, otmp)
        addinv(world, mon.id, otmp)

    # C: 278-304 -- the special arm's armour / gems / gold / items (the
    # named skip).

    # C: 305-313 -- the three rnd(3)-count item pickers
    quan = rng.rnd(3)
    while quan:
        quan -= 1
        mongets(world, rng, mon, muse.rnd_offensive_item(world, rng, mon))
    quan = rng.rnd(3)
    while quan:
        quan -= 1
        mongets(world, rng, mon, muse.rnd_defensive_item(world, rng, mon))
    quan = rng.rnd(3)
    while quan:
        quan -= 1
        mongets(world, rng, mon, muse.rnd_misc_item(world, rng, mon))

    return mon


__all__ = ["mk_mplayer"]
