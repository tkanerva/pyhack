"""Object naming: the naming slice of src/objnam.c (PLAN-INVENT.md
phase C).

This module is the port of the naming slice the inventory needs
(PLAN-INVENT.md decision 9): objnam.c's other functions (the
hallucination names, xcalled's full form, the fruit machinery, oname,
the shop's paydoname, readobjnam's postparse / top-level parser, the whole
simple-name family) stay unported -- the full list is at the bottom.
H3b-1 lands readobjnam_init / preparse / parse_charges (objnam.c
3966-4271) below.

The two entry points callers want:

- ``xname(world, item)`` -- C's xname (objnam.c 574-578 -> the class
  switch of xname_flags 580-1029): the bare object name with the
  knowledge state (dknown / known), the plural and the in-use suffix,
  WITHOUT the article and the prefix words.
- ``doname(world, item)`` -- C's doname (1223-1767): the full
  one-line name -- the count ("3 arrows"), the article ("a cursed
  +2 greased long sword"), the worn / wielded tail.

The demo bargain (PLAN-INVENT.md decision 8): an Item whose ``otyp``
is 0 (every hand-built demo / test item) keeps its stored ``name`` --
the ``otyp == 0`` arms below are the second path, so the pinned
message tests stay pinned while every ``mksobj``-made item gets the
computed C name.

Pure functions: ``xname`` never draws from the rng and never writes
to the item or the object tables (PLAN-INVENT.md §6).  The C
plumbing is not ported: no obufs (fresh strings), no PREFIX /
strprepend (Python slicing), no bounds panics.

Not ported (named, per decision 9): minimal_xname / safe_typename /
distant_name (the end-of-game disclosure; ``simpleonames`` is the one
caller-side stand-in, uhitm.c 1976), the fruit machinery
(SLIME_MOLD; only the per-World current fruit id needed by
readobjnam_init), obj_is_pname / has_oname / the artifact name paths
(no artifact system), the price / unpaid columns (PLAN-SPECIAL-ROOMS),
the leash / candelabrum / candle / tin / glob special cases (those
items are not generated), the wizard-mode weight / gender disclosure,
the opoisoned / odiluted / olocked / otrapped / obroken arms (no
systems set those fields yet), vtense / otense / is_plural (the verb
agreement -- aobjnam / yobjnam / Tobjnam carry their verbs from the
caller's line template until then), CapitalMon (the generated
capitalized-monster list; ``the``'s stand-in is documented there).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional, Protocol

from .hacklib import mungspaces
from .hacklib_inflection import an, makeplural, s_suffix
from .mondata import type_is_pname
from .monst import (
    LOW_PM,
    MONS,
    NUMMONS,
    PM_ALIGNED_CLERIC,
    PM_HIGH_CLERIC,
    PM_LONG_WORM_TAIL,
    PM_WIZARD_OF_YENDOR,
    monname,
)
from .monst_defs import FEMALE, MALE, MGender, NEUTRAL, NON_PM
from .monst_data import PM_NAMES
from .objects import (
    DEF_OC_SYMS,
    OBJECTS,
    Material,
    ObjClass,
    ObjType,
)
from .types import Item, World

if TYPE_CHECKING:  # annotation only
    from .monst_defs import PerMonst

O = ObjType  # noqa: E741 -- short alias, the house convention

# C: the corpse gender lives in the overloaded spe field
# (mkobj.CORPSTAT_*; the same numbers, spelled out here so objnam
# imports no cycle).
CORPSTAT_MALE = 2
CORPSTAT_FEMALE = 1


def _pm(corpsenm: int) -> Optional["PerMonst"]:
    """The MONS row of a monster-bearing object's corpsenm, or None
    (C: ismnum)."""
    if LOW_PM <= corpsenm < NUMMONS:
        return MONS[corpsenm]
    return None


def _mgender(item: Item) -> MGender:
    """C: the corpse / statue gender from the overloaded spe field
    (do_name.c 1355-1358): CORPSTAT_MALE -> MALE, CORPSTAT_FEMALE ->
    FEMALE, everything else NEUTRAL."""
    cgend = item.spe & 0x03  # CORPSTAT_GENDER
    if cgend == CORPSTAT_MALE:
        return MALE
    if cgend == CORPSTAT_FEMALE:
        return FEMALE
    return NEUTRAL


# ------------------------------------------------------------
# just_an / an / the (C: objnam.c 2137-2269)
# ------------------------------------------------------------


def just_an(str_: str) -> str:
    """C: just_an (objnam.c 2137-2171) -- the bare article "", "a " or
    "an " for ``str_`` (the caller concatenates).  The port's
    ``hacklib_inflection.an`` IS C's just_an joined to the string, so
    the article half is the same rule read off it."""
    return an(str_)[: -len(str_)]


def An(str_: str) -> str:
    """C: An (objnam.c 2186-2193) -- an() with the first letter
    capitalised."""
    res = an(str_)
    return res[0].upper() + res[1:] if res else res


def the(str_: str) -> str:
    """C: the (objnam.c 2199-2260) -- prepend "the" unless the string
    is already a proper name.  Idempotent (a leading "The " is
    downcased, not doubled).

    C's proper-name test is: first letter capital AND not CapitalMon()
    AND not a named fruit.  CapitalMon (rumors.c 792) reads a
    generated capitalized-monster list pyhack has not ported; the
    stand-in keeps the one rule that matters here -- a capitalized
    name is treated as a proper name -- because every monster name
    that reaches ``the`` through the corpse / statue path has already
    been decided by ``the_unique_pm`` (which takes "the <unique>
    corpse" itself).  The named-fruit arm is dead (no fruit system).
    C's "capitalized adjective" arms (a lower-case last word, an
    apostrophe-bearing "Unique's corpse") are ported as-is."""
    if not str_:
        return "the []"  # C's impossible() fallback
    if str_.lower().startswith("the "):
        return str_[0].lower() + str_[1:]
    c0 = str_[0]
    if not ("A" <= c0 <= "Z"):
        return "the " + str_
    if "'" in str_:
        # C: "Unique's corpse" -- the apostrophe says proper name
        return str_
    # C's capitalized-adjective arm: the last space/hyphen word is
    # lower-case ("Silver Ring" -> "the Silver Ring").
    for sep in (" ", "-"):
        idx = str_.rfind(sep)
        if idx != -1 and idx + 1 < len(str_):
            nxt = str_[idx + 1]
            if not ("A" <= nxt <= "Z"):
                return "the " + str_
    return str_


def The(str_: str) -> str:
    """C: The (objnam.c 2262-2269) -- the() capitalised."""
    res = the(str_)
    return res[0].upper() + res[1:] if res else res


# ------------------------------------------------------------
# the unique monster / object tests (C: objnam.c 1105-1140)
# ------------------------------------------------------------


def the_unique_pm(ptr) -> bool:
    """C: the_unique_pm (objnam.c 1120-1140): should the monster type
    be prefixed with "the" (mostly the corpse / statue wording)?"""
    if type_is_pname(ptr):
        return False
    uniq = bool(ptr.geno & 0x1000)  # G_UNIQ
    if ptr.pmidx in (PM_HIGH_CLERIC, PM_LONG_WORM_TAIL):
        uniq = False
    if ptr.pmidx == PM_WIZARD_OF_YENDOR:
        uniq = True
    return uniq


def the_unique_obj(item: Item) -> bool:
    """C: the_unique_obj (objnam.c 1105-1117): a unique object the
    hero has seen gets "the" -- the fake amulet lies when unknown,
    the real one is unique once known."""
    if not item.dknown:
        return False
    if item.otyp == int(O.FAKE_AMULET_OF_YENDOR) and not item.known:
        return True  # C: lie
    row = OBJECTS[item.otyp]
    return bool(row.unique and (item.known or item.otyp == int(O.AMULET_OF_YENDOR)))


# ------------------------------------------------------------
# obj_pmname (C: do_name.c 1338-1377)
# ------------------------------------------------------------


def obj_pmname(item: Item) -> str:
    """C: obj_pmname (src/do_name.c 1338-1377): the monster name a
    corpse / statue / figurine carries, for its ``spe`` gender.  The
    aligned-cleric arm is C's comment-for-comment (PM_ALIGNED_CLERIC
    with a random gender reads as PM_CLERIC's name)."""
    # C looks PM_CLERIC up by enum name; pyhack's anchors stop short
    # of it, so the index comes from the recorded C ordering.
    pm_cleric = PM_NAMES.index("cleric")
    mndx = item.corpsenm
    if item.otyp in (int(O.CORPSE), int(O.STATUE), int(O.FIGURINE)):
        row = _pm(mndx)
        if row is not None:
            if mndx == PM_ALIGNED_CLERIC and (item.spe & 0x03) == 0:
                mndx = pm_cleric
            return monname(row, _mgender(item))
    return "two-legged glorkum-seeker"  # C's impossible() fallback


# ------------------------------------------------------------
# the type names (C: objnam.c 200-330; the per-game knowledge is
# core.o_init.ObjTables)
# ------------------------------------------------------------


def _nn(tables, otyp: int) -> bool:
    """C: the merged oc_name_known -- the per-game discovered set
    UNION the table's always-known bit (the OBJ_NAME macro's view)."""
    return otyp in tables.name_known or OBJECTS[otyp].name_known


def obj_typename(world: World, otyp: int) -> str:
    """C: obj_typename (objnam.c 200-293): the class-formatted type
    name -- "potion of healing", "ring of protection", "pair of
    boots", "0 stone" -- with the user-assigned name and the
    description parenthesised.  The Samurai name table (C 218-221) is
    named out: no Samurai role yet."""
    tables = world.obj_tables
    row = OBJECTS[otyp]
    nn = _nn(tables, otyp)
    dn = tables.descr[otyp]
    un = tables.uname.get(otyp)
    actualn = row.name if row.name is not None else "object?"
    ocls = int(row.oclass)

    if ocls == int(ObjClass.COIN):
        return actualn  # "gold piece"
    if ocls == int(ObjClass.AMULET):
        buf = actualn if nn else "amulet"
        if un:
            buf = _xcalled(buf, "", un)
        if dn is not None:
            buf += f" ({dn})"
        return buf
    if ocls in (
        int(ObjClass.POTION),
        int(ObjClass.SCROLL),
        int(ObjClass.WAND),
        int(ObjClass.SPBOOK),
        int(ObjClass.RING),
    ):
        if ocls == int(ObjClass.SPBOOK) and otyp == int(O.SPE_NOVEL):
            buf = "novel" if nn else "book"
            nn = False  # C 232: the novel never takes " of"
        else:
            buf = {
                int(ObjClass.POTION): "potion",
                int(ObjClass.SCROLL): "scroll",
                int(ObjClass.WAND): "wand",
                int(ObjClass.RING): "ring",
                int(ObjClass.SPBOOK): "spellbook",
            }[ocls]
        if nn:
            if row.unique:
                buf = actualn  # C 269: avoid "spellbook of Book..."
            else:
                buf += " of " + actualn
        if un:
            buf = _xcalled(buf, "", un)
        if dn is not None:
            buf += f" ({dn})"
        return buf
    # the ARMOR / default fallthrough (C 259-292)
    prefix = ""
    if row.subtyp in (3, 4):  # ARM_GLOVES / ARM_BOOTS: "pair of "
        prefix = "pair of "
    elif int(O.GRAY_DRAGON_SCALES) <= otyp <= int(O.YELLOW_DRAGON_SCALES):
        prefix = "set of "
    if nn:
        buf = prefix + actualn
        if _gemstone(otyp):
            buf += " stone"
        if un:
            buf = _xcalled(buf, "", un)
        if dn is not None:
            buf += f" ({dn})"
    else:
        buf = prefix + (dn if dn is not None else actualn)
        if ocls == int(ObjClass.GEM):
            buf += " stone" if row.material == Material.MINERAL else " gem"
        if un:
            buf = _xcalled(buf, "", un)
    return buf


def simple_typename(world: World, otyp: int) -> str:
    """C: simple_typename (objnam.c 297-308): obj_typename without the
    user-assigned name and without the appended description."""
    tables = world.obj_tables
    save = tables.uname.pop(otyp, None)
    try:
        buf = obj_typename(world, otyp)
    finally:
        if save is not None:
            tables.uname[otyp] = save
    cut = buf.find(" (")
    return buf[:cut] if cut != -1 else buf


def _xcalled(buf: str, dn: str, un: str) -> str:
    """C: xcalled (objnam.c 557-572), the slice the naming slice
    reaches: append `` called <un>``, keeping the description in the
    paren.  C's full form also prefers the description over the user
    name in some arms; the port keeps the one rendering."""
    if dn:
        return f"{buf} called {un} ({dn})"
    return f"{buf} called {un}"


def _gemstone(otyp: int) -> bool:
    """C: GemStone (objnam.c 108-114): a gem / rock that wants
    " stone" appended even when its name is known."""
    row = OBJECTS[otyp]
    return otyp == int(O.FLINT) or (
        row.material == Material.GEMSTONE
        and otyp
        not in (
            int(O.DILITHIUM_CRYSTAL),
            int(O.RUBY),
            int(O.DIAMOND),
            int(O.SAPPHIRE),
            int(O.BLACK_OPAL),
            int(O.EMERALD),
            int(O.OPAL),
        )
    )


# ------------------------------------------------------------
# the class predicates the switch reads (the worn.py / weapon.py
# originals; imported late to keep the import graph acyclic)
# ------------------------------------------------------------


def _is_boots(item: Item) -> bool:
    from .worn import is_boots

    return is_boots(item)


def _is_gloves(item: Item) -> bool:
    from .worn import is_gloves

    return is_gloves(item)


def _is_shield(item: Item) -> bool:
    from .worn import is_shield

    return is_shield(item)


def _weptool(item: Item) -> bool:
    from .weapon import is_weptool

    return is_weptool(item)


# ------------------------------------------------------------
# xname (C: objnam.c 574-578 -> xname_flags 580-1029)
# ------------------------------------------------------------


def xname(world: World, item: Item) -> str:
    """C: xname (objnam.c 574-578): the bare name -- the class switch,
    the knowledge state, the plural, the in-use suffix; no article,
    no count.  The demo items (``otyp == 0``) keep their stored name
    (decision 8)."""
    if item.otyp == 0:
        return _pluralize(item.name, item.quan != 1) + _worn_suffix(item)
    return _xname(world, item)


def _armor_name(tables, item: Item, nn: bool, dn: str, actualn: str, un) -> str:
    """The ARMOR arm's name body (C 738-743)."""
    if nn:
        return actualn
    if un:
        return _xcalled("", armor_simple_name(item), un)
    return dn


def armor_simple_name(item: Item) -> str:
    """C: armor_simple_name (objnam.c 5468-5502), the slice xcalled
    needs: the short class word ("pair of boots", "shield", ...)
    without the actual name."""
    row = OBJECTS[item.otyp]
    if row.subtyp in (3, 4):  # ARM_GLOVES / ARM_BOOTS
        return "pair of " + (row.name or "")
    if _is_shield(item):
        return "shield"
    return row.name or ""


def _pluralize(buf: str, pluralize: bool) -> str:
    return makeplural(buf) if pluralize else buf


def _xname(world: World, item: Item) -> str:
    """C: xname_flags (objnam.c 580-1029), the class switch (671-935)
    and the plural (951-959); the wizard-mode disclosure (961-996),
    the personal-name arms (998-1009) and the "the " strip (1011-1012)
    are named out above."""
    tables = world.obj_tables
    otyp = item.otyp
    row = OBJECTS[otyp]
    ocls = int(row.oclass)
    nn = _nn(tables, otyp)
    dn = tables.descr[otyp]
    un = tables.uname.get(otyp)
    actualn = row.name if row.name is not None else "object?"
    if dn is None:
        dn = actualn
    known = item.known
    dknown = item.dknown
    pluralize = item.quan != 1
    omndx = item.corpsenm

    if ocls == int(ObjClass.AMULET):
        if not dknown:
            buf = "amulet"
        elif otyp in (int(O.AMULET_OF_YENDOR), int(O.FAKE_AMULET_OF_YENDOR)):
            buf = actualn if known else dn
        elif nn:
            buf = actualn
        elif un:
            buf = _xcalled("", "amulet", un)
        else:
            buf = f"{dn} amulet"
        return _pluralize(buf, pluralize)  # C: the amulet arm returns
    if ocls in (int(ObjClass.TOOL), int(ObjClass.WEAPON), int(ObjClass.VENOM)):
        # C 685-718: the poisoned / lenses / wet-towel prefixes are
        # named out (no systems set those fields); the figurine arm
        # is live (corpsenm exists).
        buf = ""
        if not dknown:
            buf += dn
        elif nn:
            buf += actualn
        elif un:
            buf = _xcalled(buf, dn, un)
        else:
            buf += dn
        if otyp == int(O.FIGURINE) and _pm(omndx) is not None:
            pmname = obj_pmname(item)
            buf += f" of {just_an(pmname)}{pmname}"
        return _pluralize(buf, pluralize) + _worn_suffix(item)
    # C's switch order: amulet / tool+weapon+venom / food / armor ...
    if ocls == int(ObjClass.ARMOR):
        if int(O.GRAY_DRAGON_SCALES) <= otyp <= int(O.YELLOW_DRAGON_SCALES):
            buf = f"set of {actualn}"  # C 721-723
        elif _is_boots(item) or _is_gloves(item):
            buf = "pair of " + _armor_name(tables, item, nn, dn, actualn, un)
        else:
            buf = _armor_name(tables, item, nn, dn, actualn, un)
        return _pluralize(buf, pluralize) + _worn_suffix(item)
    if ocls == int(ObjClass.FOOD):
        # C 745-795: the slime-mold / partly-eaten / glob arms are
        # named out; the corpse detail lives in doname, not xname.
        buf = actualn
        if pluralize:
            # C 951-959 pluralises, but the food arm's plural is the
            # WHOLE name -- C's doname then REPLACES it for a corpse
            # (1509-1533), so the suffix never follows a plural food
            # in C either; the port keeps one tail for every class
            # and the difference is invisible (no food is ever worn).
            return makeplural(buf)
        return buf + _worn_suffix(item)
    if ocls in (int(ObjClass.COIN), int(ObjClass.CHAIN)):
        buf = actualn
    elif ocls == int(ObjClass.ROCK):
        if otyp == int(O.STATUE) and _pm(omndx) is not None:
            pmname = obj_pmname(item)
            ptr = _pm(omndx)
            assert ptr is not None  # the _pm test above
            art = (
                ""
                if type_is_pname(ptr)
                else ("the " if the_unique_pm(ptr) else just_an(pmname))
            )
            buf = f"{actualn} of {art}{pmname}"
        else:
            buf = actualn  # "boulder" or "statue"
    elif ocls == int(ObjClass.BALL):
        buf = f"{'very ' if item.owt > row.weight else ''}heavy iron ball"
    elif ocls == int(ObjClass.POTION):
        if nn or un or not dknown:
            buf = "potion"
            if not dknown:
                return _pluralize(buf, pluralize)
            if nn:
                buf += " of "
                if otyp == int(O.POT_WATER) and known and (item.blessed or item.cursed):
                    buf += "holy " if item.blessed else "unholy "
                buf += actualn
            else:
                buf = _xcalled(buf, "", un or "")
        else:
            buf = f"{dn} potion"
    elif ocls == int(ObjClass.SCROLL):
        buf = "scroll"
        if not dknown:
            return _pluralize(buf, pluralize)
        if nn:
            buf += " of " + actualn
        elif un:
            buf = _xcalled(buf, "", un)
        elif row.magic:
            buf += " labeled " + dn
        else:
            buf = f"{dn} scroll"
    elif ocls == int(ObjClass.WAND):
        if not dknown:
            buf = "wand"
        elif nn:
            buf = f"wand of {actualn}"
        elif un:
            buf = _xcalled(buf, "wand", un)
        else:
            buf = f"{dn} wand"
    elif ocls == int(ObjClass.SPBOOK):
        if otyp == int(O.SPE_NOVEL):
            if not dknown:
                buf = "book"
            elif nn:
                buf = actualn
            elif un:
                buf = _xcalled(buf, "novel", un)
            else:
                buf = f"{dn} book"
        elif not dknown:
            buf = "spellbook"
        elif nn:
            buf = (
                "" if otyp == int(O.SPE_BOOK_OF_THE_DEAD) else "spellbook of "
            ) + actualn
        elif un:
            buf = _xcalled(buf, "spellbook", un)
        else:
            buf = f"{dn} spellbook"
    elif ocls == int(ObjClass.RING):
        if not dknown:
            buf = "ring"
        elif nn:
            buf = f"ring of {actualn}"
        elif un:
            buf = _xcalled(buf, "ring", un)
        else:
            buf = f"{dn} ring"  # C 912: "engagement ring"
    elif ocls == int(ObjClass.GEM):
        rock = "stone" if row.material == Material.MINERAL else "gem"
        if not dknown:
            buf = rock
        elif not nn:
            buf = _xcalled(buf, rock, un) if un else f"{dn} {rock}"
        else:
            buf = actualn
            if _gemstone(otyp):
                buf += " stone"
    else:
        buf = f"glorkum {oclass_sym(ocls)} {otyp} {item.spe}"
    return _pluralize(buf, pluralize) + _worn_suffix(item)


def oclass_sym(oclass: int) -> str:
    """C: def_oc_syms[oclass].sym -- the class glyph (the glorkum
    fallback names it)."""
    if 0 <= oclass < len(DEF_OC_SYMS):
        return DEF_OC_SYMS[oclass].sym
    return "?"


# ------------------------------------------------------------
# the worn / wielded suffix
# ------------------------------------------------------------


def _worn_suffix(item: Item) -> str:
    """C's in-use tail (doname_base's switch, objnam.c 1384-1656).
    C's per-slot handedness wordings ("(weapon in right hand)",
    "(tethered to your left hand)", the quiver's three variants)
    collapse to the handedness-free set core.invent.worn_suffix
    already pins -- the port has no left/right hand (PLAN-DROP.md
    phase C's simplification, documented there).  C's worn_suffix
    never reads the monster, so the None is inert."""
    from . import invent  # local: invent must not import this module

    return invent.worn_suffix(None, item)  # type: ignore[arg-type]


# ------------------------------------------------------------
# add_erosion_words (C: objnam.c 1142-1191)
# ------------------------------------------------------------


def add_erosion_words(item: Item) -> str:
    """C: add_erosion_words (objnam.c 1142-1191): the erosion prefix
    words -- "very rusty", "thoroughly burnt", "corroded", "rustproof"
    -- for the prefix doname assembles.  C appends into a char buffer
    after "a " / the count; the port returns the words.  C's ``rknown``
    gate on the proof word reads "always known" here (the
    identification system has not landed -- the same bargain
    PLAN-INVENT.md §7 strikes for bknown)."""
    from .worn import (
        is_corrodeable,
        is_crackable,
        is_damageable,
        is_flammable,
        is_rottable,
        is_rustprone,
    )

    iscrys = item.otyp == int(O.CRYSKNIFE)
    if not is_damageable(item) and not iscrys:
        return ""
    out = ""
    if item.oeroded and not iscrys:
        if item.oeroded == 2:
            out += "very "
        elif item.oeroded == 3:
            out += "thoroughly "
        out += (
            "rusty "
            if is_rustprone(item)
            else "cracked " if is_crackable(item) else "burnt "
        )
    if item.oeroded2 and not iscrys:
        if item.oeroded2 == 2:
            out += "very "
        elif item.oeroded2 == 3:
            out += "thoroughly "
        out += "corroded " if is_corrodeable(item) else "rotted "
    if item.oerodeproof:
        out += (
            "fixed "
            if iscrys
            else (
                "rustproof "
                if is_rustprone(item)
                else (
                    "corrodeproof "
                    if is_corrodeable(item)
                    else (
                        "fireproof "
                        if is_flammable(item)
                        else (
                            "tempered "
                            if is_crackable(item)
                            else "rotproof " if is_rottable(item) else ""
                        )
                    )
                )
            )
        )
    return out


# ------------------------------------------------------------
# corpse_xname (C: objnam.c 1847-1949) and cxname (1952-1958)
# ------------------------------------------------------------


def corpse_xname(
    item: Item, adjective: str = "", omit_corpse: bool = False, article: bool = True
) -> str:
    """C: corpse_xname (objnam.c 1847-1949) -- "a newt corpse", "the
    Medusa's cursed corpse" -- the monster name with the article, the
    adjective and the " corpse" suffix.  The CXN flags are reduced to
    the two the ported callers need: ``adjective`` is C's second
    argument (doname hands it the prefix it has assembled so far, so
    "2 uncursed " survives onto the corpse name), and ``omit_corpse``
    is CXN_NOCORPSE (doname's arm -- the suffix comes from xname's
    food name instead).  ``quan > 1`` pluralises the suffix and drops
    the article, C's own rule (1933-1936); an adjective that starts
    with a digit (a count) also drops it (C 1924-1925)."""
    # C's caller contract: doname's arm passes CXN_ARTICLE only for
    # quan==1 (cxarg, C 1513-1514); the direct callers (cxname) pass
    # CXN_NORMAL, where C's any_prefix flag is simply unset (1861).
    # The port's default carries the article for a single corpse --
    # the cxname rendering -- and doname opts out through `article`.
    any_prefix = article and item.quan == 1
    omndx = item.corpsenm
    row = _pm(omndx)
    if row is None:  # C: paranoia
        mnam = "thing"
        possessive = False
        no_prefix = False
        the_prefix = False
    else:
        mnam = monname(row, NEUTRAL)
        if the_unique_pm(row) or type_is_pname(row):
            mnam = s_suffix(mnam)
            possessive = True
            # don't precede a personal name with an article
            no_prefix = type_is_pname(row)
            # "the Oracle" -- a non-personal unique wants "the"
            the_prefix = the_unique_pm(row) and not no_prefix
        else:
            possessive = False
            no_prefix = False
            the_prefix = False
    if no_prefix:
        the_prefix = any_prefix = False

    nambuf = ""
    if the_prefix:
        nambuf += "the "
    if not adjective:
        nambuf += mnam
    else:
        # the adjective positioning depends on the name format
        if possessive:  # Medusa's cursed corpse
            nambuf = mungspaces(f"{nambuf}{mnam} {adjective}")
        else:  # cursed troll corpse
            nambuf = mungspaces(f"{nambuf}{adjective} {mnam}")
        if adjective[0].isdigit():
            any_prefix = False  # a count in the adjective: no article
    if not omit_corpse:
        nambuf += " corpse"
        if item.quan > 1:
            nambuf += "s"
            any_prefix = False  # avoid "a newt corpses"
    if any_prefix:
        return an(nambuf)
    return nambuf


def cxname(item: Item) -> str:
    """C: cxname (objnam.c 1952-1958): xname with the corpse branch --
    a corpse takes corpse_xname (which supplies the article the bare
    xname never has).  The no-world demo fallback is the stored name;
    callers with a world and a corpse should use ``singular``."""
    if item.otyp == int(O.CORPSE):
        return corpse_xname(item)
    return item.name if item.otyp == 0 else _demo_xname_stored(item)


def _demo_xname_stored(item: Item) -> str:
    return _pluralize(item.name, item.quan != 1)


def simpleonames(item: Item) -> str:
    """C: simpleonames (objnam.c 2456-2471): ``minimal_xname`` plural
    when quan > 1 -- "scroll" / "scrolls".  The port's minimal stand-in
    is ``cxname`` (no user-supplied names exist to suppress, and the
    dknown / known state rides the item, so the short-class-word arm
    collapses); the plural is C's makeplural."""
    name = cxname(item)
    return makeplural(name) if item.quan != 1 else name


# ------------------------------------------------------------
# food_xname (C: src/eat.c 217-235) -- the eating lines' name
# ------------------------------------------------------------


def food_xname(world: Optional[World], item: Item, the_pfx: bool = False) -> str:
    """C: food_xname (src/eat.c 217-235) -- the name an eating line
    quotes: a corpse takes ``corpse_xname`` (CXN_SINGULAR, plus
    CXN_PFX_THE when ``the_pfx``; a personal name takes no "the"),
    everything else ``singular(otmp, xname)``; ``the_pfx`` then runs
    ``the()`` over the result (a no-op for a personal name).

    The decision-8 demo bargain (PLAN-INVENT.md): the otyp-0 hand-built
    items keep their stored name -- food_xname is eat.c's slice, and
    the bare-name fallback is this module's own convention."""
    if item.otyp == 0:
        result = _pluralize(item.name, False)
    elif item.otyp == int(O.CORPSE):
        result = corpse_xname(item, omit_corpse=False, article=True)
        pm = _pm(item.corpsenm)
        if pm is not None and type_is_pname(pm):
            the_pfx = False
    else:
        result = singular(world, item)
    if the_pfx:
        result = the(result)
    return result


# ------------------------------------------------------------
# singular (C: objnam.c 2119-2134)
# ------------------------------------------------------------


def singular(world: Optional[World], item: Item) -> str:
    """C: singular (objnam.c 2119-2134): the name as if quan were 1
    (C writes obj->quan and restores it; the port does the same
    swap, so the caller sees the original afterwards).  A corpse
    takes the cxname branch (C 2126-2127)."""
    save = item.quan
    item.quan = 1
    try:
        if item.otyp == int(O.CORPSE):
            return cxname(item)
        if world is not None and item.otyp != 0:
            return _xname(world, item)
        return _pluralize(item.name, False)
    finally:
        item.quan = save


# ------------------------------------------------------------
# doname (C: objnam.c 1223-1767)
# ------------------------------------------------------------


def doname(world: World, item: Item) -> str:
    """C: doname (objnam.c 1223-1767) -- the full one-line name: the
    count, the article, the prefix words (BUC, "greased", "partly
    eaten", the erosion words, the +N), the name itself, the in-use
    tail.  The demo items keep their stored name (decision 8)."""
    if item.otyp == 0:
        return _demo_doname(item)
    return _doname(world, item)


def _demo_doname(item: Item) -> str:
    """The decision-8 path: the count plus the stored name -- the
    rendering the pinned message tests already pin (``3 arrows``).

    NO worn tail: C's doname never carries one either -- doname_base
    ends with the bare ``bp`` (xname's output) and the in-use tail is
    a separate function C's message sites do not append (the prinv /
    xprname listing shows it, the sentences do not).  The port's
    sentence shapes ("You are now wearing the X.") carry the wearing
    in the sentence itself; a caller that wants the tail calls
    ``xname`` (or ``invent.worn_suffix``) directly."""
    name = item.name
    if item.quan != 1:
        name = f"{item.quan} {makeplural(name)}"
    return name


def _doname(world: World, item: Item) -> str:
    """C: doname_base (objnam.c 1223-1761) -- the prefix assembly
    (1284-1301, 1320-1373), the class tail switch (1384-1557), the
    "a " -> "an " agreement (1696-1703).  The price / unpaid arms
    (1658-1694) are PLAN-SPECIAL-ROOMS; the candle / candelabrum /
    leash / tin arms are named out above."""
    row = OBJECTS[item.otyp]
    ocls = int(row.oclass)
    bp = _xname(world, item)
    known = item.known
    bknown = item.bknown

    prefix = ""
    if item.quan != 1:
        prefix = f"{item.quan} "
    elif ocls == int(ObjClass.FOOD) and item.otyp == int(O.CORPSE):
        pass  # C 1290-1293: skip the article for a single corpse
    elif the_unique_obj(item):
        if bp.lower().startswith("the "):
            bp = bp[4:]
        prefix = "the "
    else:
        prefix = "a "

    if bknown and ocls != int(ObjClass.COIN):
        # C 1320-1351 with implicit_uncursed at its DEFAULT (optlist.h
        # 412: default TRUE, opt_out): the blessed / cursed words print
        # for a bknown item, the implicit-uncursed word only when the
        # gate's own condition holds.  The yendor / cleric / SCR_MAIL
        # arms are named out (no amulet of yendor naming, no roles);
        # the FAKE_AMULET_OF_YENDOR arm is dead (no artifacts).  A
        # corpse DOES take the BUC word here -- the corpse arm below
        # then folds the whole prefix into the monster name (C's
        # Sprintf replacement, 1530).
        if item.cursed:
            prefix += "cursed "
        elif item.blessed:
            prefix += "blessed "
        elif (
            not known
            or not row.charged
            or ocls in (int(ObjClass.ARMOR), int(ObjClass.RING))
        ):
            prefix += "uncursed "

    if item.greased:
        prefix += "greased "

    if ocls in (int(ObjClass.WEAPON), int(ObjClass.VENOM)) or _weptool(item):
        # C 1420-1427 (the ARMOR fallthrough shares the arm): the
        # erosion words and the +N live in the prefix.
        prefix += add_erosion_words(item)
        if known:
            prefix += f"{item.spe:+d} "
    elif ocls in (int(ObjClass.BALL), int(ObjClass.CHAIN)):
        prefix += add_erosion_words(item)
    elif ocls == int(ObjClass.FOOD):
        if item.oeaten:
            prefix += "partly eaten "
        if item.otyp == int(O.CORPSE):
            # C 1509-1533: the prefix so far ("a " / the count / the
            # BUC words / "greased ") is dropped; corpse_xname takes
            # the BUC words + "greased" as its ADJECTIVE (so they
            # survive onto the monster name, C's own "cursed partly
            # eaten guardian naga hatchling [corpse]" shape) with
            # CXN_NOCORPSE (the suffix comes from xname's food name,
            # plural for quan > 1), and C REPLACES the prefix with
            # "<cxstr> " (the article rides the corpse name).
            # C's own shape: the article slot ("a " / the count) is
            # dropped (1285-1293), the BUC words + "greased" ride on
            # as the ADJECTIVE (C's header comment's "an uncursed
            # greased partly eaten guardian naga hatchling [corpse]"
            # -- the article is corpse_xname's an() at 1945), and C
            # REPLACES the prefix with "<cxstr> " (1530).
            adj = prefix[2:] if prefix.startswith("a ") else prefix
            prefix = (
                corpse_xname(item, adjective=adj, omit_corpse=True, article=True) + " "
            )
            bp = _xname(world, item)
        elif item.otyp == int(O.EGG):
            egg_ptr = _pm(item.corpsenm)
            if egg_ptr is not None:
                prefix += monname(egg_ptr, NEUTRAL) + " "
                if item.spe == 1:
                    bp += " (laid by you)"
        # MEAT_RING's goto-ring arm (C 1546-1548) is covered by the
        # ring branch of _xname's suffix already.

    # the "a " -> "an " article agreement (C 1696-1703)
    if prefix.startswith("a "):
        rest = prefix[2:]
        prefix = just_an(rest if rest else bp) + rest

    # NO worn tail (same rule as _demo_doname): C's doname_base ends
    # with the bare bp; the in-use tail belongs to xname / the prinv
    # listing, not to the sentence-shaped message sites
    return prefix + bp


def _ismnum(corpsenm: int) -> bool:
    return LOW_PM <= corpsenm < NUMMONS and MONS[corpsenm] is not None


# ------------------------------------------------------------
# currency (C: invent.c 1545-1554)
# ------------------------------------------------------------


def currency(amount: int) -> str:
    """C: currency (src/invent.c 1545-1554): "zorkmid" / "zorkmids".
    The hallucination roll is named out (no hallucination system)."""
    return "zorkmid" if amount == 1 else "zorkmids"


# ------------------------------------------------------------
# readobjnam input parsing (C: objnam.c 3962-4271, PLAN-ITEMS H3b-1)
# ------------------------------------------------------------


TIN_UNDEFINED = 0
TIN_EMPTY = 1
TIN_SPINACH = 2
RANDOM_TIN = -2
SPE_LIM = 99  # include/obj.h 49


class _PrefixRng(Protocol):
    """The two draws used by preparse (rn2 / rnd; RngLike also has d)."""

    def rn2(self, x: int) -> int: ...

    def rnd(self, x: int) -> int: ...


@dataclass
class ReadObjNameData:
    """C's ``struct _readobjnam_data`` (objnam.c 13-33), with Python strings.

    ``_text`` is C's mutable ``bp`` allocation and ``bp_idx`` its current
    pointer offset.  Keeping both is necessary: ``strsubst`` in preparse
    edits the allocation while ``bp`` still points into it.  ``remaining``
    exposes the current suffix; ``original`` is the input snapshot.
    ``ftype`` replaces C's ``svc.context.current_fruit`` read and lives
    on ``World`` (include/context.h 150).  The C pointer fields that only
    matter to later postparse stages are represented as optional strings
    rather than sentinel pointers.
    """

    original: str
    otmp: Optional[Item] = None
    bp_idx: int = 0
    oclass: int = 0
    un: Optional[str] = None
    dn: Optional[str] = None
    actualn: Optional[str] = None
    name: Optional[str] = None
    p_idx: Optional[int] = None
    cnt: int = 0
    spe: int = 0
    spesgn: int = 0
    typ: int = 0
    very: int = 0
    rechrg: int = 0
    blessed: int = 0
    uncursed: int = 0
    iscursed: int = 0
    ispoisoned: int = 0
    isgreased: int = 0
    eroded: int = 0
    eroded2: int = 0
    erodeproof: int = 0
    locked: int = 0
    unlocked: int = 0
    broken: int = 0
    real: int = 0
    fake: int = 0
    halfeaten: int = 0
    mntmp: int = NON_PM
    contents: int = TIN_UNDEFINED
    islit: int = 0
    unlabeled: int = 0
    ishistoric: int = 0
    isdiluted: int = 0
    trapped: int = 0
    doorless: int = 0
    open: int = 0
    closed: int = 0
    looted: int = 0
    tmp: int = 0
    tinv: int = 0
    tvariety: int = RANDOM_TIN
    mgend: int = -1
    wetness: int = 0
    gsize: int = 0
    ftype: int = 0
    zombify: bool = False
    globbuf: str = ""
    fruitbuf: str = ""
    _text: str = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._text = self.original

    @property
    def remaining(self) -> str:
        """C's ``d->bp`` suffix (not a copy of the whole input)."""
        bound = len(self._text)
        start = self.bp_idx
        return self._text[start:bound]

    def replace_from_bp(self, old: str, new: str = "") -> None:
        """C ``strsubst(d->bp, old, new)``: first case-sensitive occurrence."""
        at = self._text.find(old, self.bp_idx)
        if at >= 0:
            end = at + len(old)
            self._text = self._text[:at] + new + self._text[end:]


def readobjnam_init(text: str, world: World) -> ReadObjNameData:
    """C: readobjnam_init (objnam.c 3966-3995).

    This wave supplies the current fruit id explicitly.  The complete fruit
    table / option writer remains deferred; a demo world has C's initial
    ``slime mold`` fruit id 1.
    """
    return ReadObjNameData(original=text, ftype=world.current_fruit)


def _starts_at(text: str, prefix: str) -> bool:
    """C ``!strncmpi(text, prefix, strlen(prefix))``."""
    return text[: len(prefix)].lower() == prefix.lower()


def _digit_end(text: str, at: int) -> int:
    """C's ``while (digit(*p)) p++`` pointer walk (ASCII digits only)."""
    end = at
    while end < len(text) and "0" <= text[end] <= "9":
        end += 1
    return end


def _c_atoi(text: str, at: int) -> int:
    """C ``atoi`` at ``at``: whitespace, an optional sign, then digits."""
    i = at
    while i < len(text) and text[i] in " \t\n\r\v\f":
        i += 1
    sign = 1
    if i < len(text) and text[i] in "+-":
        sign = -1 if text[i] == "-" else 1
        i += 1
    end = _digit_end(text, i)
    return sign * int(text[i:end]) if end > i else 0


def _skip_spaces(text: str, at: int) -> int:
    while at < len(text) and text[at] == " ":
        at += 1
    return at


def _corpse_prefix_length(text: str) -> int:
    """C's corpse/statue/figurine ``of [a|an|the] `` prefix length."""
    if _starts_at(text, "corpse ") or _starts_at(text, "statue "):
        length = 7
    elif _starts_at(text, "figurine "):
        length = 9
    else:
        return 0
    length += 3  # "of "
    at = length - 3
    if not _starts_at(text[at:], "of "):
        return 0
    rest = text[length:]
    if _starts_at(rest, "a "):
        length += 2
    elif _starts_at(rest, "an "):
        length += 3
    elif _starts_at(rest, "the "):
        length += 4
    return length


def readobjnam_preparse(d: ReadObjNameData, world: World, rng: _PrefixRng) -> bool:
    """C: readobjnam_preparse (objnam.c 3999-4209).

    Returns C's ``res``: true for an initially empty input.  C sets
    ``res = 0`` on every nonempty iteration, so even a qualifier-only
    nonempty input returns false after its qualifiers are consumed.
    Wizard-only states are gated on ``world.wizard`` exactly where C reads
    ``wizard``.
    """
    res = True
    save_bp: Optional[int] = None

    while True:
        bp = d.remaining
        if not bp:
            break
        res = False
        consumed = 0

        if _starts_at(bp, "an "):
            consumed = 3
            d.cnt = 1
        elif _starts_at(bp, "a "):
            consumed = 2
            d.cnt = 1
        elif _starts_at(bp, "the "):
            consumed = 4
        elif not d.cnt and "0" <= bp[0] <= "9" and bp != "0":
            d.cnt = _c_atoi(bp, 0)
            # C advances d->bp through the digits and spaces itself; l stays
            # zero, so do not also add a second offset at the loop tail.
            d.bp_idx += _skip_spaces(bp, _digit_end(bp, 0))
            continue
        elif bp[0] in "+-":
            d.spesgn = 1 if bp[0] == "+" else -1
            # C increments bp for the sign, then atoi and the digit walk
            # start at that new pointer.  The final generic bp += l also
            # consumes the prefix's trailing spaces.
            d.spe = _c_atoi(bp, 1)
            d.bp_idx += 1 + _skip_spaces(bp[1:], _digit_end(bp[1:], 0))
            consumed = 0
        elif _starts_at(bp, "blessed ") or _starts_at(bp, "holy "):
            consumed = 8 if _starts_at(bp, "blessed ") else 5
            d.blessed, d.uncursed, d.iscursed = 1, 0, 0
        elif _starts_at(bp, "cursed ") or _starts_at(bp, "unholy "):
            consumed = 7
            d.iscursed, d.blessed, d.uncursed = 1, 0, 0
        elif _starts_at(bp, "uncursed "):
            consumed = 9
            d.uncursed, d.blessed, d.iscursed = 1, 0, 0
        elif _starts_at(bp, "rustproof "):
            consumed = 10
            d.erodeproof = 1
        elif _starts_at(bp, "erodeproof "):
            consumed = 11
            d.erodeproof = 1
        elif _starts_at(bp, "corrodeproof "):
            consumed = 13
            d.erodeproof = 1
        elif _starts_at(bp, "fixed "):
            consumed = 6
            d.erodeproof = 1
        elif _starts_at(bp, "fireproof "):
            consumed = 10
            d.erodeproof = 1
        elif _starts_at(bp, "rotproof "):
            consumed = 9
            d.erodeproof = 1
        elif _starts_at(bp, "tempered "):
            consumed = 9
            d.erodeproof = 1
        elif _starts_at(bp, "crackproof "):
            consumed = 11
            d.erodeproof = 1
        elif _starts_at(bp, "lit "):
            consumed = 4
            d.islit = 1
        elif _starts_at(bp, "burning "):
            consumed = 8
            d.islit = 1
        elif _starts_at(bp, "unlit "):
            consumed = 6
            d.islit = 0
        elif _starts_at(bp, "extinguished "):
            consumed = 13
            d.islit = 0
        elif _starts_at(bp, "moist ") or _starts_at(bp, "wet "):
            if _starts_at(bp, "wet "):
                consumed = 4
                d.wetness = 3 + rng.rn2(3)
            else:
                consumed = 6
                d.wetness = rng.rnd(2)
        elif _starts_at(bp, "unlabeled "):
            consumed = 10
            d.unlabeled = 1
        elif _starts_at(bp, "unlabelled "):
            consumed = 11
            d.unlabeled = 1
        elif _starts_at(bp, "blank "):
            consumed = 6
            d.unlabeled = 1
        elif _starts_at(bp, "poisoned "):
            consumed = 9
            d.ispoisoned = 1
        elif _starts_at(bp, "trapped "):
            consumed = 8
            d.trapped = 1 if world.wizard else 0
        elif _starts_at(bp, "untrapped "):
            consumed = 10
            d.trapped = 2
        elif _starts_at(bp, "locked "):
            consumed = 7
            d.locked, d.closed = 1, 1
            d.unlocked = d.broken = d.open = d.doorless = 0
        elif _starts_at(bp, "unlocked "):
            consumed = 9
            d.unlocked, d.closed = 1, 1
            d.locked = d.broken = d.open = d.doorless = 0
        elif _starts_at(bp, "broken "):
            consumed = 7
            d.broken = 1
            d.locked = d.unlocked = d.open = d.closed = d.doorless = 0
        elif _starts_at(bp, "open "):
            consumed = 5
            d.open = 1
            d.closed = d.locked = d.broken = d.doorless = 0
        elif _starts_at(bp, "closed "):
            consumed = 7
            d.closed = 1
            d.open = d.locked = d.broken = d.doorless = 0
        elif _starts_at(bp, "doorless "):
            consumed = 9
            d.doorless = 1
            d.open = d.closed = d.locked = d.unlocked = d.broken = 0
        elif _starts_at(bp, "looted ") or _starts_at(bp, "disturbed "):
            consumed = 7 if _starts_at(bp, "looted ") else 10
            d.looted = 1
        elif _starts_at(bp, "greased "):
            consumed = 8
            d.isgreased = 1
        elif _starts_at(bp, "zombifying "):
            consumed = 11
            d.zombify = True
        elif _starts_at(bp, "very "):
            consumed = 5
            d.very = 1
        elif _starts_at(bp, "thoroughly "):
            consumed = 11
            d.very = 2
        elif _starts_at(bp, "rusty "):
            consumed = 6
            d.eroded, d.very = 1 + d.very, 0
        elif _starts_at(bp, "rusted "):
            consumed = 7
            d.eroded, d.very = 1 + d.very, 0
        elif _starts_at(bp, "burnt "):
            consumed = 6
            d.eroded, d.very = 1 + d.very, 0
        elif _starts_at(bp, "burned "):
            consumed = 7
            d.eroded, d.very = 1 + d.very, 0
        elif _starts_at(bp, "cracked "):
            consumed = 8
            d.eroded, d.very = 1 + d.very, 0
        elif _starts_at(bp, "corroded "):
            consumed = 9
            d.eroded2, d.very = 1 + d.very, 0
        elif _starts_at(bp, "rotted "):
            consumed = 7
            d.eroded2, d.very = 1 + d.very, 0
        elif _starts_at(bp, "partly eaten "):
            consumed = 13
            d.halfeaten = 1
        elif _starts_at(bp, "partially eaten "):
            consumed = 16
            d.halfeaten = 1
        elif _starts_at(bp, "historic "):
            consumed = 9
            d.ishistoric = 1
        elif _starts_at(bp, "diluted "):
            consumed = 8
            d.isdiluted = 1
        elif _starts_at(bp, "empty "):
            consumed = 6
            d.contents = TIN_EMPTY
        elif _starts_at(bp, "small "):
            consumed = 6
            rest = bp[consumed:]
            if not _starts_at(rest, "glob") and " glob" not in rest.lower():
                break
            d.gsize = 1
        elif _starts_at(bp, "medium "):
            consumed = 7
            d.gsize = 2
        elif _starts_at(bp, "large "):
            consumed = 6
            rest = bp[consumed:]
            if not _starts_at(rest, "glob") and " glob" not in rest.lower():
                break
            d.gsize = 3 if d.very != 1 else 4
        elif _starts_at(bp, "real "):
            consumed = 5
            d.real = 1
        elif _starts_at(bp, "fake "):
            consumed = 5
            d.fake, d.real = 1, 0
        elif _starts_at(bp, "female "):
            consumed = 7
            d.mgend = FEMALE
            if save_bp is not None:
                d.replace_from_bp("female ")
                consumed = 0
        elif _starts_at(bp, "male "):
            consumed = 5
            d.mgend = MALE
            if save_bp is not None:
                d.replace_from_bp("male ")
                consumed = 0
        elif _starts_at(bp, "neuter "):
            consumed = 7
            d.mgend = NEUTRAL
            if save_bp is not None:
                d.replace_from_bp("neuter ")
                consumed = 0
        elif _corpse_prefix_length(bp):
            save_bp = d.bp_idx
            consumed = _corpse_prefix_length(bp)
        else:
            break
        d.bp_idx += consumed

    if save_bp is not None:
        d.bp_idx = save_bp
    return res


def readobjnam_parse_charges(d: ReadObjNameData) -> None:
    """C: readobjnam_parse_charges (objnam.c 4211-4271).

    A valid final parenthesized charge suffix is removed from ``bp`` and
    any text after it is appended.  Malformed parentheses instead discard
    the suffix.  ``spe`` is normalized to C's positive ``SPE_LIM`` range and
    ``rechrg`` to 0..7.
    """
    bp = d.remaining
    p = bp.rfind("(") if len(bp) > 1 else -1
    if p >= 0:
        d.p_idx = d.bp_idx + p
        cut = d.bp_idx + p
        if cut > d.bp_idx and d._text[cut - 1] == " ":
            cut -= 1
        # idx only chooses where the terminating NUL is written; C still
        # increments the original '(' pointer to the character after it.
        charge_start = d.bp_idx + p + 1
        charge = d._text[charge_start:]
        prefix_end = cut
        d._text = d._text[:prefix_end]
        d.p_idx = charge_start
        keep_trailing = True
        if _starts_at(charge, "lit)"):
            d.islit = 1
            charge_at = 4  # C: d->p += 4 - 1, then ++d->p before tail copy
        else:
            d.spe = _c_atoi(charge, 0)
            charge_at = _digit_end(charge, 0)
            if charge_at < len(charge) and charge[charge_at] == ":":
                d.rechrg = d.spe
                charge_at += 1
                d.spe = _c_atoi(charge, charge_at)
                charge_at = _digit_end(charge, charge_at)
            if charge_at >= len(charge) or charge[charge_at] != ")":
                d.spe = d.rechrg = 0
                keep_trailing = False
            else:
                d.spesgn = 1
                charge_at += 1  # C advances p past ')' before copying tail
        if keep_trailing:
            d._text += charge[charge_at:]
            d.p_idx = len(d._text)
        else:
            d.p_idx = charge_start + charge_at
    if d.spe < 0:
        d.spesgn = -1
        d.spe = abs(d.spe)
    if d.spe > SPE_LIM:
        d.spe = SPE_LIM
    if d.rechrg < 0 or d.rechrg > 7:
        d.rechrg = 7

    # SKIP: objnam.c 4273-4933 -- needs objname -- readobjnam_postparse1/2/3
    # (the object / monster / fruit / terrain recognition ladder; H3b-2)
    # SKIP: objnam.c 4943-5434 -- needs objname -- readobjnam itself (the
    # top-level parse, random fallback, creation and special-object tails)


__all__ = [
    "An",
    "The",
    "add_erosion_words",
    "armor_simple_name",
    "corpse_xname",
    "currency",
    "cxname",
    "food_xname",
    "doname",
    "just_an",
    "obj_pmname",
    "obj_typename",
    "oclass_sym",
    "simple_typename",
    "singular",
    "the",
    "the_unique_obj",
    "the_unique_pm",
    "xname",
    "ReadObjNameData",
    "readobjnam_init",
    "readobjnam_preparse",
    "readobjnam_parse_charges",
]
