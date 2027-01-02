"""Object naming: the naming slice of src/objnam.c (PLAN-INVENT.md
phase C).

This module is the port of the naming slice the inventory needs
(PLAN-INVENT.md decision 9): objnam.c's other functions (the
hallucination names, xcalled's full form, the complete fruit machinery, oname,
the shop's paydoname, and the whole simple-name family) stay unported -- the
full list is at the bottom.  H3b-1 lands
readobjnam_init / preparse / parse_charges (objnam.c 3966-4271).  H3b-2a lands
the object-name resolution primitives below: wishymatch (3271-3367),
rnd_otyp_by_namedesc (3488-3563), and the C o_ranges / spellings tables
(3369-3463).  H3b-2b lands postparse1 (4273-4697); H3b-2c lands postparse2/3
(4699-4933), including raw allocation identities across NUL writes and the glob
buffer switch.  H3b-3a lands the top-level readobjnam dispatcher and the
portable creation/fine-tuning arms (4943-5434); its remaining dependency arms
are named at their own sites.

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
from typing import TYPE_CHECKING, Callable, Dict, Optional, Protocol

from .hacklib import fuzzymatch, mungspaces
from .attrib import luck
from .hacklib_inflection import an, makesingular, makeplural, s_suffix
from .eat import tin_variety_txt
from .mondata import name_to_mon, name_to_mon_details, type_is_pname
from .monst import (
    LOW_PM,
    MONS,
    NUMMONS,
    PM_ALIGNED_CLERIC,
    S_PUDDING,
    PM_GRAY_DRAGON,
    PM_GRAY_OOZE,
    PM_HIGH_CLERIC,
    PM_YELLOW_DRAGON,
    PM_LONG_WORM_TAIL,
    PM_WIZARD_OF_YENDOR,
    monname,
)
from .monst_defs import FEMALE, MALE, MGender, NEUTRAL, NON_PM
from .monst_data import PM_NAMES
from .objects import (
    DEF_OC_SYMS,
    FIRST_GLASS_GEM,
    LAST_GLASS_GEM,
    LAST_REAL_GEM,
    def_char_to_objclass,
    GOLD_SYM,
    MAXOCLASSES,
    NUM_OBJECTS,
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
    are named out above.

    SKIP: objnam.c 660-661 -- needs artifacts -- find_artifact on a dknown artifact (the unseen-artifact discovery half of xname_flags; Item.oartifact is always 0)
    """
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
    leash / tin arms are named out above.

    SKIP: objnam.c 1006-1008 -- needs artifacts -- the downcased "The" on an artifact's personal name (the has_oname tail; Item.oartifact is always 0)
    """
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


def _c_string(raw: str, offset: int) -> str:
    """The visible C string at an offset in a raw allocation."""
    end = raw.find("\0", offset)
    if end < 0:
        end = len(raw)
    return raw[offset:end]


# The two raw allocations a ``_TextRef`` can name.  C's ``d->bp`` is a
# pointer that MOVES between them at the globbuf switch (objnam.c 4398);
# every other pointer field stays in the input allocation, because C
# sets them before the switch and the switch's own branch returns 1
# first (4402): ``d->p`` (4377), ``d->name`` / ``d->un`` / ``d->dn``
# (4287-4311), ``d->actualn`` (4401, 4753) and ``d->origbp``.
_INPUT = "input"
_GLOB = "glob"


@dataclass(frozen=True)
class _TextRef:
    """A C pointer as (allocation, byte offset).

    ``allocation`` is ``_INPUT`` or ``_GLOB``; ``_raw`` maps it to the
    live buffer (``_INPUT`` is ``_orig_text`` once the glob switch has
    happened, ``_text`` before it)."""

    buffer: str
    offset: int


# The C name-pointer fields ``bind_name`` accepts (they share C's
# ``char *`` type and all point into the input allocation).
_NAME_FIELDS = frozenset({"actualn", "dn", "un", "name"})


@dataclass
class ReadObjNameData:
    """C's ``struct _readobjnam_data`` with raw allocations and pointers.

    ``_text`` is the current input or glob allocation, including bytes after
    a NUL.  ``_orig_text`` is the input allocation after the glob switch.
    ``remaining`` and the name properties expose C strings, not whole raw
    buffers.  This distinction is required for ``named`` / ``called`` tails,
    ``p`` writes, and postparse3's pointer-identity comparisons.
    """

    original: str
    otmp: Optional[Item] = None
    bp_idx: int = 0
    oclass: int = 0
    un_ref: Optional[_TextRef] = None
    dn_ref: Optional[_TextRef] = None
    actualn_ref: Optional[_TextRef] = None
    name_ref: Optional[_TextRef] = None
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
    bp_is_globbuf: bool = False
    _text: str = field(init=False, repr=False)
    _orig_text: str = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._text = self.original + "\0"
        self._orig_text = self.original + "\0"

    def _raw(self, buffer: str) -> str:
        if buffer == _GLOB:
            return self._text if self.bp_is_globbuf else self.globbuf + "\0"
        return self._orig_text if self.bp_is_globbuf else self._text

    def _store(self, buffer: str, raw: str) -> None:
        if buffer == _GLOB:
            if self.bp_is_globbuf:
                self._text = raw
            self.globbuf = _c_string(raw, 0)
        elif self.bp_is_globbuf:
            self._orig_text = raw
        else:
            self._text = raw

    def _text_at(self, ref: Optional[_TextRef]) -> Optional[str]:
        if ref is None:
            return None
        return _c_string(self._raw(ref.buffer), ref.offset)

    def bind_name(self, field: str, ref: Optional[_TextRef]) -> None:
        """Bind one of C's name pointers (``actualn`` / ``dn`` / ``un`` /
        ``name``) to an allocation identity, or to None for C's NULL.

        The TEXT is never stored: the property reads it back out of the
        raw allocation through the ref, so a later write into that buffer
        is visible exactly as C's pointer read would see it -- which is
        what postparse3's ``d->dn != d->actualn`` / ``d->origbp !=
        d->actualn`` pointer comparisons (4785-4792) are about.

        These properties are therefore READ-ONLY.  The old write-only
        setters threw the assigned string away and silently rebound the
        field to the current ``bp``; that was right only where an explicit
        ``*_ref`` write followed, so a missed pairing was a silently wrong
        parse.  ``d.actualn = "x"`` now raises instead.
        """
        if field not in _NAME_FIELDS:
            raise ValueError(f"not a readobjnam name field: {field!r}")
        setattr(self, field + "_ref", ref)

    @property
    def actualn(self) -> Optional[str]:
        return self._text_at(self.actualn_ref)

    @property
    def dn(self) -> Optional[str]:
        return self._text_at(self.dn_ref)

    @property
    def un(self) -> Optional[str]:
        return self._text_at(self.un_ref)

    @property
    def name(self) -> Optional[str]:
        return self._text_at(self.name_ref)

    @property
    def bp_ref(self) -> _TextRef:
        return _TextRef(_GLOB if self.bp_is_globbuf else _INPUT, self.bp_idx)

    @property
    def origbp_ref(self) -> _TextRef:
        return _TextRef(_INPUT, 0)

    @property
    def p_ref(self) -> Optional[_TextRef]:
        """C's ``d->p``: a pointer into the INPUT allocation.

        It is never a pointer into the glob buffer: the glob branch sets
        ``d->p`` from the input (or NULL) and returns before C's
        ``d->p = eos(d->bp)`` at 4522 runs (4398 / 4402), and the
        postparse2 reads that follow only see the input allocation.  The
        old ``p_buffer`` field claimed to record which allocation ``p``
        was in, but was a constant ``"input"`` that nothing ever set --
        the switch is ``_raw``'s job (``_INPUT`` is ``_orig_text`` after
        the glob switch)."""
        if self.p_idx is None:
            return None
        return _TextRef(_INPUT, self.p_idx)

    @property
    def origbp_text(self) -> str:
        return self._text_at(self.origbp_ref) or ""

    @property
    def remaining(self) -> str:
        return self._text_at(self.bp_ref) or ""

    def write_at(self, ref: Optional[_TextRef], value: str) -> None:
        """Write at a C pointer, preserving bytes after the written NUL."""
        assert ref is not None
        raw = self._raw(ref.buffer)
        at = ref.offset
        if at >= len(raw):
            raw += "\0" * (at - len(raw) + 1)
        next_at = at + 1
        self._store(ref.buffer, raw[:at] + value + raw[next_at:])

    @staticmethod
    def _write_string(raw: str, at: int, value: str) -> str:
        """C strcpy semantics: write value plus NUL, retain later bytes."""
        end = at + len(value)
        if end >= len(raw):
            raw += "\0" * (end - len(raw) + 1)
        next_end = end + 1
        return raw[:at] + value + "\0" + raw[next_end:]

    def replace_bp(self, new: str) -> None:
        """C ``Strcpy(d->bp, new)`` with retained bytes after the new NUL."""
        buffer = _GLOB if self.bp_is_globbuf else _INPUT
        raw = self._raw(buffer)
        self._store(buffer, self._write_string(raw, self.bp_idx, new))

    def append_bp(self, suffix: str) -> None:
        """C ``Strcat(d->bp, suffix)`` at the current bp's eos."""
        buffer = _GLOB if self.bp_is_globbuf else _INPUT
        raw = self._raw(buffer)
        eos = raw.find("\0", self.bp_idx)
        if eos < 0:
            eos = len(raw)
        self._store(buffer, self._write_string(raw, eos, suffix))

    def replace_from_bp(self, old: str, new: str = "") -> None:
        """C ``strsubst(d->bp, old, new)``: first case-sensitive occurrence."""
        buffer = _GLOB if self.bp_is_globbuf else _INPUT
        raw = self._raw(buffer)
        current = _c_string(raw, self.bp_idx)
        at = current.find(old)
        if at < 0:
            return
        absolute = self.bp_idx + at
        old_end = absolute + len(old)
        eos = raw.find("\0", old_end)
        if eos < 0:
            eos = len(raw)
        tail = raw[old_end:eos]
        after_at = eos + 1
        after = raw[after_at:] if eos < len(raw) else ""
        self._store(buffer, raw[:absolute] + new + tail + "\0" + after)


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
    """C: readobjnam_parse_charges (objnam.c 4211-4271), raw buffers."""
    bp = d.remaining
    if len(bp) > 1:
        found = bp.rfind("(")
        if found >= 0:
            raw = d._raw(_INPUT)
            p = d.bp_idx + found
            idx = -1 if p > d.bp_idx and raw[p - 1] == " " else 0
            d.p_idx = p + idx
            d.write_at(d.p_ref, "\0")
            raw = d._raw(_INPUT)
            p += 1
            d.spe = _c_atoi(raw, p)
            d.rechrg = 0
            keep_trailing = True
            charge_end = p + 4
            if raw[p:charge_end].lower() == "lit)":
                d.islit = 1
                p += 3
            else:
                while p < len(raw) and "0" <= raw[p] <= "9":
                    p += 1
                if p < len(raw) and raw[p] == ":":
                    p += 1
                    d.rechrg = d.spe
                    d.spe = _c_atoi(raw, p)
                    while p < len(raw) and "0" <= raw[p] <= "9":
                        p += 1
                if p >= len(raw) or raw[p] != ")":
                    d.spe = d.rechrg = 0
                    keep_trailing = False
                else:
                    d.spesgn = 1
            if keep_trailing:
                pp = raw.find("\0", d.bp_idx)
                if pp < 0:
                    pp = len(raw)
                while True:
                    p += 1
                    if p >= len(raw):
                        raw += "\0"
                    value = raw[p]
                    if pp >= len(raw):
                        raw += "\0"
                    next_pp = pp + 1
                    raw = raw[:pp] + value + raw[next_pp:]
                    pp += 1
                    if value == "\0":
                        break
                d._text = raw
            d.p_idx = p
    if d.spe < 0:
        d.spesgn = -1
        d.spe = abs(d.spe)
    if d.spe > SPE_LIM:
        d.spe = SPE_LIM
    if d.rechrg < 0 or d.rechrg > 7:
        d.rechrg = 7

    # LANDED: objnam.c 4943-5434 -- readobjnam itself is below; the narrow
    # remaining dependencies are named at their own arms.


# ------------------------------------------------------------
# readobjnam postparse1 (C: objnam.c 4273-4697)
# ------------------------------------------------------------

_WRPS = (
    ("wand", int(ObjClass.WAND)),
    ("ring", int(ObjClass.RING)),
    ("potion", int(ObjClass.POTION)),
    ("scroll", int(ObjClass.SCROLL)),
    ("gem", int(ObjClass.GEM)),
    ("amulet", int(ObjClass.AMULET)),
    ("spellbook", int(ObjClass.SPBOOK)),
    ("spell book", int(ObjClass.SPBOOK)),
    ("weapon", int(ObjClass.WEAPON)),
    ("armor", int(ObjClass.ARMOR)),
    ("tool", int(ObjClass.TOOL)),
    ("food", int(ObjClass.FOOD)),
    ("comestible", int(ObjClass.FOOD)),
)


def _strcmpi(a: str, b: str) -> bool:
    """C strcmpi(a, b) == 0 (case-insensitive whole-string equality)."""
    return a.lower() == b.lower()


def _strncmpi(a: str, b: str, n: int) -> bool:
    """C !strncmpi(a, b, n): compare at most n characters."""
    return a[:n].lower() == b[:n].lower()


def _ends_ci(text: str, suffix: str) -> bool:
    """C BSTRCMPI(base, end-suffix, suffix): the suffix must be in bounds."""
    n_suffix = len(suffix)
    return len(text) >= n_suffix and _strcmpi(text[-n_suffix:], suffix)


def _replace_bp(d: ReadObjNameData, new: str) -> None:
    """C ``Strcpy(d->bp, new)`` with retained bytes after the old eos."""
    d.replace_bp(new)


def _replace_at(d: ReadObjNameData, at: int, new: str) -> None:
    """Write one character at an absolute offset in C's allocation."""
    buffer = _GLOB if d.bp_is_globbuf else _INPUT
    d.write_at(_TextRef(buffer, at), new)


def _remove_at(d: ReadObjNameData, at: int) -> None:
    """C's copy loop removing one character, retaining later NUL semantics."""
    buffer = _GLOB if d.bp_is_globbuf else _INPUT
    raw = d._raw(buffer)
    end = raw.find("\0", at)
    if end < 0:
        end = len(raw)
    next_at = at + 1
    d._store(buffer, raw[:at] + raw[next_at:end] + raw[end:])


def _mk_gold(world: World, rng: _PrefixRng, d: ReadObjNameData) -> None:
    """C's gold branch (objnam.c 4567-4579), including its two writes."""
    from .mkobj import mksobj, weight

    if d.cnt > 5000 and not world.wizard:
        d.cnt = 5000
    elif d.cnt < 1:
        d.cnt = 1
    item = mksobj(world, rng, int(O.GOLD_PIECE), False, False)
    item.quan = d.cnt
    item.owt = weight(world, item)
    d.otmp = item
    world.botl_refresh = True


def readobjnam_postparse1(d: ReadObjNameData, world: World, rng) -> int:
    """C: readobjnam_postparse1 (objnam.c 4273-4697).

    Return C's stage result: 0 continue to postparse2, 1 go to srch,
    2 go to typfnd, 3 return d.otmp, 4 go to any, 5 go to wiztrap.
    The routine recognizes names and special object types; it does not
    perform the later postparse2/3 or the general item fine-tuning.
    """
    # named / called / labeled / labelled (4287-4311)
    bp = d.remaining
    at = _find_ci(bp, " named ")
    if at is not None:
        d.p_idx = d.bp_idx + at
        n_name = at + 7
        d.name_ref = _TextRef(_INPUT, d.bp_idx + n_name)
        d.write_at(d.p_ref, "\0")
        bp = d.remaining
    at = _find_ci(bp, " called ")
    if at is not None:
        d.p_idx = d.bp_idx + at
        n_called = at + 8
        d.un_ref = _TextRef(_INPUT, d.bp_idx + n_called)
        d.write_at(d.p_ref, "\0")
        bp = d.remaining
        for name, oclass, _lo, _hi in O_RANGES:
            if _strcmpi(bp, name):
                d.oclass = oclass
                return 1
    at = _find_ci(bp, " labeled ")
    if at is not None:
        d.p_idx = d.bp_idx + at
        n_label = at + 9
        d.dn_ref = _TextRef(_INPUT, d.bp_idx + n_label)
        d.write_at(d.p_ref, "\0")
        bp = d.remaining
    else:
        at = _find_ci(bp, " labelled ")
        if at is not None:
            d.p_idx = d.bp_idx + at
            n_labelled = at + 10
            d.dn_ref = _TextRef(_INPUT, d.bp_idx + n_labelled)
            d.write_at(d.p_ref, "\0")
            bp = d.remaining

    at = _find_ci(bp, " of spinach")
    if at is not None:
        d.p_idx = d.bp_idx + at
        d.write_at(d.p_ref, "\0")
        d.contents = TIN_SPINACH
        bp = d.remaining

    # The real/fake Amulet special case (4316-4343).  OBJ_DESCR is the
    # description of the real amulet, which is also the fake one's descr.
    amulet_descr = OBJECTS[int(O.AMULET_OF_YENDOR)].descr
    at = _find_ci(bp, amulet_descr or "")
    if at is not None and (at == 0 or bp[at - 1] == " "):
        s = bp
        for prefix, n in (("cheap ", 6), ("plastic ", 8), ("imitation ", 10)):
            if _strncmpi(s, prefix, n):
                d.fake = 1
                s = s[n:]
        d.real = 0 if d.fake else 1
        d.typ = int(O.FAKE_AMULET_OF_YENDOR if d.fake else O.AMULET_OF_YENDOR)
        return 2

    # pair / pairs / set / sets (4345-4369)
    if _strncmpi(bp, "pair of ", 8):
        d.bp_idx += 8
        d.cnt *= 2
    elif _strncmpi(bp, "pairs of ", 9):
        d.bp_idx += 9
        if d.cnt > 1:
            d.cnt *= 2
    elif _strncmpi(bp, "set of ", 7):
        d.bp_idx += 7
    elif _strncmpi(bp, "sets of ", 8):
        d.bp_idx += 8
    bp = d.remaining

    # Glob intercept (4371-4402).  Keep C's exact rn1(x,y) bound: rn2(x)+y,
    # where x is PM_BLACK_PUDDING-PM_GRAY_OOZE (not x+1).
    d.p_idx = None
    basic_glob = (
        _strcmpi(bp, "glob")
        or _ends_ci(bp, " glob")
        or _strcmpi(bp, "globs")
        or _ends_ci(bp, " globs")
    )
    glob_at = None if basic_glob else _find_ci(bp, "glob of ")
    if glob_at is None and not basic_glob:
        glob_at = _find_ci(bp, "globs of ")
    if basic_glob or glob_at is not None:
        # C sets p to NULL before the condition; a basic match short-circuits
        # before either glob-of search, whereas a glob-of match sets p.
        if basic_glob:
            d.p_idx = None
            monster_text = bp
        else:
            assert glob_at is not None
            d.p_idx = d.bp_idx + glob_at
            of = _find_ci(bp[glob_at:], " of ")
            assert of is not None
            n_glob = glob_at + of + 4
            monster_text = bp[n_glob:]
        d.mntmp, _gender = name_to_mon(monster_text)
        if d.mntmp == NON_PM:
            d.mntmp = (
                rng.rn2(PM_NAMES.index("black pudding") - PM_GRAY_OOZE) + PM_GRAY_OOZE
            )
        if d.cnt < 2 and _find_ci(bp, "globs") is not None:
            d.cnt = 2
        row = MONS[d.mntmp]
        assert row is not None
        d._orig_text = d._text
        d.globbuf = "glob of " + (row.pmnames[NEUTRAL] or "")
        d._text = d.globbuf + "\0"
        d.bp_idx = 0
        d.bp_is_globbuf = True
        d.mntmp = NON_PM
        d.oclass = int(ObjClass.FOOD)
        d.bind_name("actualn", _TextRef(_GLOB, 0))
        d.bind_name("dn", None)
        return 1

    # Corpse/tin recognition, with C's item-name exclusions (4403-4431).
    if all(
        _find_ci(bp, word) is None
        for word in ("wand ", "spellbook ", "gauntlets ", "gloves ", "finger ")
    ):
        tin_at = _find_ci(bp, "tin of ")
        if tin_at is not None:
            d.p_idx = d.bp_idx + tin_at
            n_tin = tin_at + 7
            monster_text = bp[n_tin:]
            if _strcmpi(monster_text, "spinach"):
                d.contents = TIN_SPINACH
                d.mntmp = NON_PM
            else:
                d.tmp, d.tinv = tin_variety_txt(monster_text)
                d.tvariety = d.tinv
                n_tmp = d.tmp
                d.mntmp, d.mgend = name_to_mon(monster_text[n_tmp:], d.mgend)
            d.typ = int(O.TIN)
            return 2
        of_at = _find_ci(bp, " of ")
        if of_at is not None:
            d.p_idx = d.bp_idx + of_at
            n_of = of_at + 4
            d.mntmp, d.mgend = name_to_mon(bp[n_of:], d.mgend)
            if d.mntmp >= LOW_PM:
                d.write_at(d.p_ref, "\0")
                bp = d.remaining

    # Monster prefix without "of" (4432-4467).
    excluded = (
        "samurai sword",
        "wizard lock",
        "death wand",
        "master key",
        "ninja-to",
        "magenta",
    )
    if all(not _strncmpi(bp, prefix, len(prefix)) for prefix in excluded):
        if d.mntmp < LOW_PM and len(bp) > 2:
            mntmp, d.mgend, rest = name_to_mon_details(bp, d.mgend)
            d.mntmp = mntmp
            if d.mntmp >= LOW_PM and rest is not None:
                rest_at = d.bp_idx + rest
                # C's remainder is relative to the original bp allocation.
                d.bp_idx = rest_at
                bp = d.remaining
                n_possessive = rest_at - 1
                if bp.startswith(" "):
                    d.bp_idx += 1
                elif _strncmpi(bp, "s ", 2) or (
                    rest_at > 0 and _strncmpi(d._text[n_possessive:], "s' ", 3)
                ):
                    d.bp_idx += 2
                elif _strncmpi(bp, "es ", 3) or _strncmpi(bp, "'s ", 3):
                    d.bp_idx += 3
                elif (
                    not d.remaining
                    and not d.actualn
                    and not d.dn
                    and not d.un
                    and not d.oclass
                ):
                    # C restores obp and clears mntmp when there is no referent.
                    d.bp_idx -= rest
                    d.mntmp = NON_PM
                bp = d.remaining

    # Singularization (4469-4489), with the two explicit C exceptions.
    bp = d.remaining
    if bp and not _strcmpi(bp, "tricks") and not _strcmpi(bp, "clothes"):
        singular = makesingular(bp)
        if singular != bp:
            if d.cnt == 1:
                d.cnt = 2
            _replace_bp(d, singular)
            bp = d.remaining

    # Alternate spellings and armour spelling (4491-4512).
    for spelling, otyp in ALT_SPELLINGS:
        if wishymatch(bp, spelling, True):
            d.typ = otyp
            return 2
    if _strncmpi(bp, "grey spell", 10):
        _replace_at(d, d.bp_idx + 2, "a")
        bp = d.remaining
    armour_at = _find_ci(bp, "armour")
    if armour_at is not None:
        # C skips past "armo" and copies the remainder beyond "u".
        u_at = d.bp_idx + armour_at + 4
        _remove_at(d, u_at)
        bp = d.remaining
        raw = d._raw(_INPUT)
        eos = raw.find("\0", d.bp_idx)
        d.p_idx = eos if eos >= 0 else len(raw)

    # Dragon scales (4514-4520), using C's contiguous dragon ids.
    if _strcmpi(bp, "scales") and PM_GRAY_DRAGON <= d.mntmp <= PM_YELLOW_DRAGON:
        d.typ = int(O.GRAY_DRAGON_SCALES) + d.mntmp - PM_GRAY_DRAGON
        d.mntmp = NON_PM
        return 2

    # C: d->p = eos(d->bp) at 4522.  Later stages use this pointer.
    d.p_idx = d.bp_idx + len(bp)

    # Holy/unholy water (4522-4535).
    if _ends_ci(bp, "holy water"):
        un_at = len(bp) - 12
        if un_at >= 0 and _strncmpi(bp[un_at:], "un", 2):
            d.iscursed, d.blessed, d.uncursed = 1, 0, 0
        else:
            d.blessed, d.iscursed, d.uncursed = 1, 0, 0
        d.typ = int(O.POT_WATER)
        return 2

    # Paperback / paperback book (4536-4547).
    if _strncmpi(bp, "paperback", 9):
        tail = bp[9:]
        if not tail or _strncmpi(tail, " book", 5):
            d.typ = int(O.SPE_NOVEL)
            return 2
        d.otmp = None
        return 3

    if d.unlabeled and _ends_ci(bp, "scroll"):
        d.typ = int(O.SCR_BLANK_PAPER)
        return 2
    if d.unlabeled and _ends_ci(bp, "spellbook"):
        d.typ = int(O.SPE_BLANK_PAPER)
        return 2
    if _ends_ci(bp, "orange") and d.mntmp == NON_PM:
        d.typ = int(O.ORANGE)
        return 2

    # Gold / money (4561-4580).
    if (
        _ends_ci(bp, "gold piece")
        or _ends_ci(bp, "zorkmid")
        or _strcmpi(bp, "gold")
        or _strcmpi(bp, "money")
        or _strcmpi(bp, "coin")
        or (bp and bp[0] == GOLD_SYM)
    ):
        _mk_gold(world, rng, d)
        return 3

    # Single-character object class code (4582-4587).
    if len(bp) == 1:
        oclass = def_char_to_objclass(bp[0])
        if (
            oclass < MAXOCLASSES
            and oclass > int(ObjClass.ILLOBJ)
            and (oclass != int(ObjClass.VENOM) or world.wizard)
        ):
            d.oclass = oclass
            return 4

    # Object-class words (4589-4654), in C's wrp/wrpsym order.
    if all(
        not _strncmpi(bp, prefix, len(prefix))
        for prefix in (
            "enchant ",
            "destroy ",
            "detect food",
            "food detection",
            "ring mail",
            "studded leather armor",
            "leather armor",
            "tooled horn",
            "food ration",
            "meat ring",
        )
    ):
        end = len(bp)
        for word, oclass in _WRPS:
            j = len(word)
            if _strncmpi(bp, word, j):
                d.oclass = oclass
                if oclass != int(ObjClass.AMULET):
                    d.bp_idx += j
                    bp = d.remaining
                    if _strncmpi(bp, " of ", 4):
                        d.bind_name("actualn", _TextRef(_INPUT, d.bp_idx + 4))
                else:
                    d.bind_name("actualn", d.bp_ref)
                return 1
            n_end = end - j
            if end >= j and _strcmpi(bp[n_end:], word):
                d.oclass = oclass
                if oclass != int(ObjClass.AMULET):
                    cut = end - j
                    d.p_idx = d.bp_idx + cut
                    d.write_at(d.p_ref, "\0")
                    if cut > 0 and d._text[d.bp_idx + cut - 1] == " ":
                        # C writes d->p[-1] = 0 but does NOT decrement d->p.
                        d.write_at(_TextRef(_INPUT, d.bp_idx + cut - 1), "\0")
                    bp = d.remaining
                else:
                    if _strncmpi(bp, "versus poison ", 14):
                        d.typ = int(O.AMULET_VERSUS_POISON)
                        return 2
                    length = end - j
                    if length > 0 and bp[length - 1] == " ":
                        length -= 1
                    amulet_name = bp[: min(length, 255)]
                    otyp = rnd_otyp_by_namedesc(world, amulet_name, oclass, 0, rng)
                    if otyp != int(O.STRANGE_OBJECT):
                        d.typ = otyp
                        return 2
                d.bind_name("actualn", d.bp_ref)
                d.bind_name("dn", d.bp_ref)
                return 1

    # Wizard-only armed trap objects (4656-4694).
    if world.wizard and (_strncmpi(bp, "bear", 4) or _strncmpi(bp, "land", 4)):
        beartrap = bp[0].lower() == "b"
        zp = 4
        if zp < len(bp) and bp[zp] == " ":
            zp += 1
        word = "trap" if beartrap else "mine"
        if _strncmpi(bp[zp:], word, 4):
            zp += 4
            tail = bp[zp:]
            if d.trapped == 2 or _strcmpi(tail, " object"):
                d.typ = int(O.BEARTRAP if beartrap else O.LAND_MINE)
                return 2
            if d.trapped == 1 or tail:
                # C's trapname(..., TRUE) uses defsyms' explanation.
                _replace_bp(d, "bear trap" if beartrap else "land mine")
                return 5
    return 0


# ------------------------------------------------------------
# readobjnam object-name resolution (C: objnam.c 3271-3563)
# ------------------------------------------------------------


class _NamedDescRng(Protocol):
    def rn2(self, x: int) -> int: ...


def _find_ci(text: str, needle: str) -> Optional[int]:
    """C: strstri -- the first case-insensitive occurrence, or None."""
    if not needle:
        return 0
    at = text.lower().find(needle.lower())
    return at if at >= 0 else None


def _replace_first(text: str, old: str, new: str) -> str:
    """C: strsubst -- the first case-sensitive occurrence."""
    at = text.find(old)
    if at < 0:
        return text
    end = at + len(old)
    return text[:at] + new + text[end:]


def wishymatch(u_str: str, o_str: str, retry_inverted: bool) -> bool:
    """C: wishymatch (objnam.c 3271-3367).

    Spaces, hyphens, and case are ignored by fuzzymatch.  When retry_inverted
    is true, a single "foo of bar" side is converted to "bar foo".  The
    remaining special cases are C's exact spelling repairs, in their original
    order.  strsubst is case-sensitive; if it cannot change a case-only variant,
    Python returns false instead of recursing forever on the identical string.
    """
    if fuzzymatch(u_str, o_str, " -", True):
        return True

    if retry_inverted:
        u_of = _find_ci(u_str, " of ")
        o_of = _find_ci(o_str, " of ")
        if u_of is not None and o_of is None:
            u_of += 4
            buf = u_str[u_of:] + " " + u_str[: u_of - 4]
            if fuzzymatch(buf, o_str, " -", True):
                return True
        elif o_of is not None and u_of is None:
            o_of += 4
            buf = o_str[o_of:] + " " + o_str[: o_of - 4]
            if fuzzymatch(u_str, buf, " -", True):
                return True

    if o_str.startswith("dwarvish "):
        if _starts_at(u_str, "dwarven "):
            return fuzzymatch(u_str[8:], o_str[9:], " -", True)
    elif o_str.startswith("elven "):
        if _starts_at(u_str, "elvish "):
            return fuzzymatch(u_str[7:], o_str[6:], " -", True)
        if _starts_at(u_str, "elfin "):
            return fuzzymatch(u_str[6:], o_str[6:], " -", True)
    elif _find_ci(o_str, "helm") is not None and _find_ci(u_str, "helmet") is not None:
        buf = _replace_first(u_str, "helmet", "helm")
        if buf != u_str:
            return wishymatch(buf, o_str, True)
    elif (
        _find_ci(o_str, "gauntlets") is not None
        and _find_ci(u_str, "gloves") is not None
    ):
        buf = _replace_first(u_str, "gloves", "gauntlets")
        if buf != u_str:
            return wishymatch(buf, o_str, True)
    elif o_str.startswith("detect "):
        p = _find_ci(u_str, " detection")
        if p is not None and p + len(" detection") == len(u_str):
            head = u_str[:p]
            buf = "detect " + head
            if head.lower() == "monster":
                buf += "s"
            return fuzzymatch(buf, o_str, " -", True)
    elif _find_ci(o_str, " detection") is not None:
        if _starts_at(u_str, "detect "):
            detect_len = len("detect ")
            buf = makesingular(u_str[detect_len:]) + " detection"
            return fuzzymatch(buf, o_str, " -", True)
    elif _find_ci(o_str, "ability") is not None:
        p = _find_ci(u_str, "abilities")
        if p is not None and p + len("abilities") == len(u_str):
            buf = u_str[:p] + "ability"
            return fuzzymatch(buf, o_str, " -", True)
    elif o_str == "aluminum":
        if u_str.lower() == "aluminium":
            return fuzzymatch(u_str[9:], o_str[8:], " -", True)
    return False


# C o_range rows: name, object class, first otyp, last otyp.
O_RANGES = (
    ("bag", int(ObjClass.TOOL), int(O.SACK), int(O.BAG_OF_TRICKS)),
    ("lamp", int(ObjClass.TOOL), int(O.OIL_LAMP), int(O.MAGIC_LAMP)),
    ("candle", int(ObjClass.TOOL), int(O.TALLOW_CANDLE), int(O.WAX_CANDLE)),
    ("horn", int(ObjClass.TOOL), int(O.TOOLED_HORN), int(O.HORN_OF_PLENTY)),
    ("shield", int(ObjClass.ARMOR), int(O.SMALL_SHIELD), int(O.SHIELD_OF_REFLECTION)),
    ("hat", int(ObjClass.ARMOR), int(O.FEDORA), int(O.DUNCE_CAP)),
    ("helm", int(ObjClass.ARMOR), int(O.ELVEN_LEATHER_HELM), int(O.HELM_OF_TELEPATHY)),
    (
        "gloves",
        int(ObjClass.ARMOR),
        int(O.LEATHER_GLOVES),
        int(O.GAUNTLETS_OF_DEXTERITY),
    ),
    (
        "gauntlets",
        int(ObjClass.ARMOR),
        int(O.LEATHER_GLOVES),
        int(O.GAUNTLETS_OF_DEXTERITY),
    ),
    ("boots", int(ObjClass.ARMOR), int(O.LOW_BOOTS), int(O.LEVITATION_BOOTS)),
    ("shoes", int(ObjClass.ARMOR), int(O.LOW_BOOTS), int(O.IRON_SHOES)),
    ("cloak", int(ObjClass.ARMOR), int(O.MUMMY_WRAPPING), int(O.CLOAK_OF_DISPLACEMENT)),
    ("shirt", int(ObjClass.ARMOR), int(O.HAWAIIAN_SHIRT), int(O.T_SHIRT)),
    (
        "dragon scales",
        int(ObjClass.ARMOR),
        int(O.GRAY_DRAGON_SCALES),
        int(O.YELLOW_DRAGON_SCALES),
    ),
    (
        "dragon scale mail",
        int(ObjClass.ARMOR),
        int(O.GRAY_DRAGON_SCALE_MAIL),
        int(O.YELLOW_DRAGON_SCALE_MAIL),
    ),
    ("sword", int(ObjClass.WEAPON), int(O.SHORT_SWORD), int(O.KATANA)),
    ("venom", int(ObjClass.VENOM), int(O.BLINDING_VENOM), int(O.ACID_VENOM)),
    ("gray stone", int(ObjClass.GEM), int(O.LUCKSTONE), int(O.FLINT)),
    ("grey stone", int(ObjClass.GEM), int(O.LUCKSTONE), int(O.FLINT)),
)


# C alt_spellings rows: accepted spelling, canonical otyp.
ALT_SPELLINGS = (
    ("pickax", int(O.PICK_AXE)),
    ("whip", int(O.BULLWHIP)),
    ("saber", int(O.SILVER_SABER)),
    ("silver sabre", int(O.SILVER_SABER)),
    ("smooth shield", int(O.SHIELD_OF_REFLECTION)),
    ("grey dragon scale mail", int(O.GRAY_DRAGON_SCALE_MAIL)),
    ("grey dragon scales", int(O.GRAY_DRAGON_SCALES)),
    ("iron ball", int(O.HEAVY_IRON_BALL)),
    ("lantern", int(O.BRASS_LANTERN)),
    ("mattock", int(O.DWARVISH_MATTOCK)),
    ("amulet of poison resistance", int(O.AMULET_VERSUS_POISON)),
    ("amulet of protection", int(O.AMULET_OF_GUARDING)),
    ("amulet of telepathy", int(O.AMULET_OF_ESP)),
    ("helm of esp", int(O.HELM_OF_TELEPATHY)),
    ("gauntlets of ogre power", int(O.GAUNTLETS_OF_POWER)),
    ("gauntlets of giant strength", int(O.GAUNTLETS_OF_POWER)),
    ("elven chain mail", int(O.ELVEN_MITHRIL_COAT)),
    ("silver shield", int(O.SHIELD_OF_REFLECTION)),
    ("potion of sleep", int(O.POT_SLEEPING)),
    ("scroll of recharging", int(O.SCR_CHARGING)),
    ("scroll of identification", int(O.SCR_IDENTIFY)),
    ("spellbook of identification", int(O.SPE_IDENTIFY)),
    ("recharging", int(O.SCR_CHARGING)),
    ("stone", int(O.ROCK)),
    ("camera", int(O.EXPENSIVE_CAMERA)),
    ("tee shirt", int(O.T_SHIRT)),
    ("can", int(O.TIN)),
    ("can opener", int(O.TIN_OPENER)),
    ("kelp", int(O.KELP_FROND)),
    ("eucalyptus", int(O.EUCALYPTUS_LEAF)),
    ("lembas", int(O.LEMBAS_WAFER)),
    ("tripe", int(O.TRIPE_RATION)),
    ("cookie", int(O.FORTUNE_COOKIE)),
    ("pie", int(O.CREAM_PIE)),
    ("huge meatball", int(O.ENORMOUS_MEATBALL)),
    ("huge chunk of meat", int(O.ENORMOUS_MEATBALL)),
    ("marker", int(O.MAGIC_MARKER)),
    ("hook", int(O.GRAPPLING_HOOK)),
    ("grappling iron", int(O.GRAPPLING_HOOK)),
    ("grapnel", int(O.GRAPPLING_HOOK)),
    ("grapple", int(O.GRAPPLING_HOOK)),
    ("protection from shape shifters", int(O.RIN_PROTECTION_FROM_SHAPE_CHAN)),
    ("accuracy", int(O.RIN_INCREASE_ACCURACY)),
    ("ring of constitution", int(O.RIN_GAIN_CONSTITUTION)),
    ("ring of strength", int(O.RIN_GAIN_STRENGTH)),
    ("ring of damage", int(O.RIN_INCREASE_DAMAGE)),
    ("box", int(O.LARGE_BOX)),
    ("luck stone", int(O.LUCKSTONE)),
    ("load stone", int(O.LOADSTONE)),
    ("touch stone", int(O.TOUCHSTONE)),
    ("flintstone", int(O.FLINT)),
)


def rnd_otyp_by_namedesc(
    world: World,
    name: Optional[str],
    oclass: int,
    xtra_prob: int,
    rng: _NamedDescRng,
) -> int:
    """C: rnd_otyp_by_namedesc (objnam.c 3488-3563).

    Candidate order is objects[] order.  Live probabilities, shuffled
    descriptions, class bases, and player-assigned names come from
    world.obj_tables (C's svb / svd state).  The single rn2 draw is bounded by
    the sum of each candidate's live probability plus xtra_prob; selection then
    subtracts those weights in candidate order, exactly as C does.
    """
    if not name:
        return int(O.STRANGE_OBJECT)

    check_of = _find_ci(name, " of ") is None
    minglob = int(O.GLOB_OF_GRAY_OOZE)
    maxglob = int(O.GLOB_OF_BLACK_PUDDING)
    state = world.obj_tables
    if oclass:
        lo = state.bases[oclass]
        hi = state.bases[oclass + 1] - 1
    else:
        lo = MAXOCLASSES
        hi = NUM_OBJECTS - 1

    validobjs: list[int] = []
    maxprob = 0
    for i in range(lo, hi + 1):
        zn = state.names[i]
        if not zn:
            continue
        matched = wishymatch(name, zn, True)
        if (
            not matched
            and check_of
            and i != int(O.BELL_OF_OPENING)
            and not (minglob <= i <= maxglob)
        ):
            of = _find_ci(zn, " of ")
            if of is not None:
                of += 4
                if wishymatch(name, zn[of:], False):
                    matched = True
        if not matched:
            descr = state.descr[i]
            if descr is not None:
                matched = wishymatch(name, descr, False)
                if not matched and check_of:
                    of = _find_ci(descr, " of ")
                    if of is not None:
                        of += 4
                        if wishymatch(name, descr[of:], False):
                            matched = True
        if not matched:
            uname = state.uname.get(i)
            if uname is not None and wishymatch(name, uname, False):
                matched = True
        if matched:
            validobjs.append(i)
            maxprob += state.prob[i] + xtra_prob

    if validobjs and maxprob:
        prob = rng.rn2(maxprob)
        # C's for-loop leaves i == n-1 when no subtraction is negative;
        # Python's for variable must not be reused as that final index.
        index = len(validobjs) - 1
        for candidate in range(len(validobjs) - 1):
            prob -= state.prob[validobjs[candidate]] + xtra_prob
            if prob < 0:
                index = candidate
                break
        return validobjs[index]
    return int(O.STRANGE_OBJECT)


# ------------------------------------------------------------
# readobjnam postparse2 / postparse3 (C: objnam.c 4699-4933)
# ------------------------------------------------------------


JAPANESE_ITEMS = (
    (int(O.SHORT_SWORD), "wakizashi"),
    (int(O.BROADSWORD), "ninja-to"),
    (int(O.FLAIL), "nunchaku"),
    (int(O.GLAIVE), "naginata"),
    (int(O.LOCK_PICK), "osaku"),
    (int(O.WOODEN_HARP), "koto"),
    (int(O.MAGIC_HARP), "magic koto"),
    (int(O.KNIFE), "shito"),
    (int(O.PLATE_MAIL), "tanko"),
    (int(O.HELMET), "kabuto"),
    (int(O.LEATHER_GLOVES), "yugake"),
    (int(O.FOOD_RATION), "gunyoki"),
    (int(O.POT_BOOZE), "sake"),
)


def _refs_equal(a: Optional[_TextRef], b: Optional[_TextRef]) -> bool:
    """C pointer equality, including NULL == NULL."""
    if a is None or b is None:
        return a is b
    return a.buffer == b.buffer and a.offset == b.offset


def readobjnam_postparse2(d: ReadObjNameData, world: World, rng) -> int:
    """C: readobjnam_postparse2 (objnam.c 4699-4758)."""
    bp = d.remaining
    for name, _oclass, lo, hi in O_RANGES:
        if _strcmpi(bp, name):
            from .mkobj import rnd_class

            d.typ = rnd_class(world, rng, lo, hi)
            return 2

    p = d.p_ref
    stone = (
        p is not None
        and p.offset >= d.bp_idx + 6
        and _strcmpi(_c_string(d._raw(p.buffer), p.offset - 6), " stone")
    )
    gem = (
        p is not None
        and p.offset >= d.bp_idx + 4
        and _strcmpi(_c_string(d._raw(p.buffer), p.offset - 4), " gem")
    )
    if stone or gem:
        assert p is not None
        suffix = " gem" if gem else " stone"
        cut = p.offset - len(suffix)
        d.write_at(_TextRef(p.buffer, cut), "\0")
        d.oclass = int(ObjClass.GEM)
        d.bind_name("actualn", d.bp_ref)
        d.bind_name("dn", d.bp_ref)
        return 1

    if _strcmpi(bp, "looking glass"):
        pass  # avoid the false "* glass" hit
    elif (
        p is not None
        and p.offset >= d.bp_idx + 6
        and _strcmpi(_c_string(d._raw(p.buffer), p.offset - 6), " glass")
    ) or _strcmpi(bp, "glass"):
        s = bp
        if d.broken or _find_ci(s, "broken") is not None:
            d.otmp = None
            return 3
        if _strncmpi(s, "worthless ", 10):
            s = s[10:]
        if _strncmpi(s, "piece of ", 9):
            s = s[9:]
        if _strncmpi(s, "colored ", 8):
            s = s[8:]
        elif _strncmpi(s, "coloured ", 9):
            s = s[9:]
        if _strcmpi(s, "glass"):
            d.typ = FIRST_GLASS_GEM + rng.rn2(LAST_GLASS_GEM - FIRST_GLASS_GEM + 1)
            if int(OBJECTS[d.typ].oclass) == int(ObjClass.GEM):
                return 2
            d.typ = 0  # C's punt if the object table was changed
        else:
            _replace_bp(d, "worthless piece of " + s)
            bp = d.remaining

    d.bind_name("actualn", d.bp_ref)
    if d.dn is None:
        d.bind_name("dn", d.bp_ref)
    return 0


def _fruit_prefix(text: str) -> tuple[str, int, int, int, int, int]:
    """C's fruitbuf qualifier walk (objnam.c 4848-4873)."""
    fp = text
    cntf = 0
    blessedf = 0
    iscursedf = 0
    uncursedf = 0
    halfeatenf = 0
    while fp:
        if _starts_at(fp, "an "):
            cntf = 1
            length = 3
        elif _starts_at(fp, "a "):
            cntf = 1
            length = 2
        elif not cntf and "0" <= fp[0] <= "9":
            cntf = _c_atoi(fp, 0)
            digit_end = _skip_spaces(fp, _digit_end(fp, 0))
            fp = fp[digit_end:]
            continue
        elif _starts_at(fp, "blessed "):
            blessedf = 1
            length = 8
        elif _starts_at(fp, "cursed "):
            iscursedf = 1
            length = 7
        elif _starts_at(fp, "uncursed "):
            uncursedf = 1
            length = 9
        elif _starts_at(fp, "partly eaten "):
            halfeatenf = 1
            length = 13
        elif _starts_at(fp, "partially eaten "):
            halfeatenf = 1
            length = 16
        else:
            break
        fp = fp[length:]
    return fp, cntf, blessedf, iscursedf, uncursedf, halfeatenf


def readobjnam_postparse3(d: ReadObjNameData, world: World, rng) -> int:
    """C: readobjnam_postparse3 (objnam.c 4760-4933)."""
    if d.oclass == 0 and d.actualn is not None:
        first = world.obj_tables.bases[int(ObjClass.GEM)]
        for i in range(first, LAST_REAL_GEM + 1):
            zn = world.obj_tables.names[i]
            if zn is not None and _strcmpi(d.actualn, zn):
                d.typ = i
                return 2
        if _strcmpi(d.actualn, "tin"):
            d.typ = int(O.TIN)
            return 2

    strange = int(O.STRANGE_OBJECT)
    typ = rnd_otyp_by_namedesc(world, d.actualn, d.oclass, 1, rng)
    if typ != strange:
        d.typ = typ
        return 2
    if not _refs_equal(d.dn_ref, d.actualn_ref):
        typ = rnd_otyp_by_namedesc(world, d.dn, d.oclass, 1, rng)
        if typ != strange:
            d.typ = typ
            return 2
    typ = rnd_otyp_by_namedesc(world, d.un, d.oclass, 1, rng)
    if typ != strange:
        d.typ = typ
        return 2
    if not _refs_equal(d.origbp_ref, d.actualn_ref):
        typ = rnd_otyp_by_namedesc(world, d.origbp_text, d.oclass, 1, rng)
        if typ != strange:
            d.typ = typ
            return 2
    d.typ = 0

    if d.actualn is not None:
        for otyp, name in JAPANESE_ITEMS:
            if _strcmpi(d.actualn, name):
                d.typ = otyp
                return 2

    bp = d.remaining
    if d.oclass == int(ObjClass.ARMOR) and _find_ci(bp, "mail") is None:
        d.append_bp(" mail")
        return 6

    if _strcmpi(bp, "spinach"):
        d.contents = TIN_SPINACH
        d.typ = int(O.TIN)
        return 2

    fp, cntf, blessedf, iscursedf, uncursedf, halfeatenf = _fruit_prefix(d.fruitbuf)
    for fruit in world.fruits:
        ftyp = 0
        if fp == fruit.fname:
            ftyp = 1
        elif fp == makesingular(fruit.fname):
            ftyp = 2
        elif fp == makeplural(fruit.fname):
            ftyp = 3
        if ftyp:
            d.typ = int(O.SLIME_MOLD)
            d.blessed = blessedf
            d.iscursed = iscursedf
            d.uncursed = uncursedf
            d.halfeaten = halfeatenf
            if ftyp == 2 and not cntf:
                cntf = 1
            elif ftyp == 3 and not cntf:
                cntf = 2
            d.cnt = cntf
            d.ftype = fruit.fid
            return 2

    # SKIP: objnam.c 4906-4915 -- needs artifacts -- artifact_name lookup by actual name
    # SKIP: options.c 8208-8324 -- needs objname -- fruitadd custom fruit allocation (the default fruit list is live)

    if d.oclass and not d.typ:
        for spelling, otyp in ALT_SPELLINGS:
            if int(OBJECTS[otyp].oclass) == d.oclass and wishymatch(
                d.remaining, spelling, True
            ):
                d.typ = otyp
                return 2
    return 0


# ------------------------------------------------------------
# readobjnam top-level (C: objnam.c 4943-5434)
# ------------------------------------------------------------

WT_IRON_BALL_INCR = 160
WRPSYM = tuple(oclass for _word, oclass in _WRPS)


def _hero_luck(world: World) -> int:
    hero = world.hero_or_none
    return 0 if hero is None else luck(hero)


def _is_candle(item: Item) -> bool:
    return item.otyp in (int(O.TALLOW_CANDLE), int(O.WAX_CANDLE))


def _is_box(item: Item) -> bool:
    return item.otyp in (int(O.LARGE_BOX), int(O.CHEST))


def rnd_otyp_by_wpnskill(world: World, rng, skill: int) -> int:
    """C: rnd_otyp_by_wpnskill (objnam.c 3465-3486), using live svb.bases."""
    candidates = [
        i
        for i in range(world.obj_tables.bases[int(ObjClass.WEAPON)], NUM_OBJECTS)
        if int(OBJECTS[i].oclass) == int(ObjClass.WEAPON)
        and OBJECTS[i].subtyp == int(skill)
    ]
    if not candidates:
        return int(O.STRANGE_OBJECT)
    return candidates[rng.rn2(len(candidates))]


def _wizterrainwish(d: ReadObjNameData, world: World) -> Optional[Item]:
    # SKIP: objnam.c 3587-3950 -- needs terrain-wishes -- wizterrainwish (trap/furniture topology creation)
    return None


def _create_wished_object(
    world: World,
    rng,
    d: ReadObjNameData,
    glob_weight_override: Optional[bool] = None,
) -> Optional[Item]:
    """The typfnd/any creation and fine-tuning half of readobjnam.

    ``glob_weight_override`` is the answer to C's wizard-only y_n prompt:
    True means override the weight limit, False/None means do not.  Non-wizard
    and Wizkit wishes do not use this prompt (C objnam.c 5097-5100).
    """
    from .mkobj import curse, delete_contents, mkobj, mksobj, rnd_class, weight
    from .weapon import is_ammo, is_missile, is_poisonable, is_weptool, permapoisoned
    from .worn import (
        erosion_matters,
        is_crackable,
        is_corrodeable,
        is_damageable,
        is_flammable,
        is_rottable,
        is_rustprone,
    )

    if d.typ and not world.wizard:
        if d.typ == int(O.AMULET_OF_YENDOR):
            d.typ = int(O.FAKE_AMULET_OF_YENDOR)
        elif d.typ == int(O.CANDELABRUM_OF_INVOCATION):
            d.typ = rnd_class(world, rng, int(O.TALLOW_CANDLE), int(O.WAX_CANDLE))
        elif d.typ == int(O.BELL_OF_OPENING):
            d.typ = int(O.BELL)
        elif d.typ == int(O.SPE_BOOK_OF_THE_DEAD):
            d.typ = int(O.SPE_BLANK_PAPER)
        elif d.typ == int(O.MAGIC_LAMP):
            d.typ = int(O.OIL_LAMP)
        elif OBJECTS[d.typ].nowish:
            return None

    # C 5061-5067: a requested pudding corpse becomes its corresponding glob.
    pudding = (
        MONS[d.mntmp]
        if d.typ == int(O.CORPSE) and LOW_PM <= d.mntmp < NUMMONS
        else None
    )
    if pudding is not None and pudding.mlet == S_PUDDING:
        d.typ = int(O.GLOB_OF_GRAY_OOZE) + d.mntmp - PM_GRAY_OOZE
        d.mntmp = NON_PM

    item = (
        mksobj(world, rng, d.typ, True, False)
        if d.typ
        else mkobj(world, rng, d.oclass, False, True)
    )
    # Keep C's explicit init argument clear: mksobj(typ, TRUE, FALSE) for
    # a specific type, and mkobj(oclass, FALSE) (whose mksobj call initializes)
    # for a random class.  The Python mkobj's init argument is C's internal
    # mksobj initializer flag, not a wish-level switch.
    d.otmp = item
    d.typ = item.otyp
    d.oclass = item.oclass

    if item.globby:
        item.quan = 1
        item.owt = weight(world, item)
        if d.gsize > 1:
            item.owt += (5 + (d.gsize - 2) * 10) * item.owt
        if d.cnt > 1:
            allowed = min(rng.rn2(5) + 2, 6 - d.gsize)
            override = bool(glob_weight_override) if world.wizard else False
            if d.cnt > allowed and (
                not world.wizard or world.wizkit_wishing or not override
            ):
                d.cnt = allowed
            # SKIP: objnam.c 5097-5100 -- needs wish-prompt -- the ordinary
            # wizard y_n question; callers can supply glob_weight_override.
            item.owt *= d.cnt
        d.cnt = 0
    elif (
        d.cnt > 0
        and OBJECTS[d.typ].merge
        and (
            world.wizard
            or d.cnt < rng.rnd(6)
            or (d.cnt <= 7 and _is_candle(item))
            or (
                d.cnt <= 20
                and (
                    d.typ in (int(O.ROCK), int(O.FLINT))
                    or is_missile(item)
                    or (d.oclass == int(ObjClass.WEAPON) and is_ammo(item))
                )
            )
        )
    ):
        item.quan = d.cnt

    if d.islit and d.typ in (
        int(O.OIL_LAMP),
        int(O.MAGIC_LAMP),
        int(O.BRASS_LANTERN),
        int(O.TALLOW_CANDLE),
        int(O.WAX_CANDLE),
        int(O.POT_OIL),
    ):
        # C: 5120-5126 -- make the wished item a viable light source
        # before the caller's use, then release it (PLAN-LIGHT E1).
        # `obj_extract_self` here is only the floor half: the item
        # stays in world.items with pos=None for the caller to
        # carry (clearing pos, like mkobj's floor writer would
        # reverse); delobj would destroy it and stop its timer.
        from .mkobj import place_object
        from .timeout import begin_burn

        place_object(world, item, world.hero.pos, world.lev, rng=rng)
        begin_burn(world, item, False)
        item.pos = None

    if d.spesgn == 0:
        d.spe = item.spe
    elif not world.wizard:
        if (
            d.oclass in (int(ObjClass.ARMOR), int(ObjClass.WEAPON))
            or is_weptool(item)
            or (d.oclass == int(ObjClass.RING) and OBJECTS[d.typ].charged)
        ):
            if d.spe > rng.rnd(5) and d.spe > item.spe:
                d.spe = 0
            if d.spe > 2 and _hero_luck(world) < 0:
                d.spesgn = -1
        else:
            if d.oclass == int(ObjClass.WAND) or d.typ == int(O.CRYSTAL_BALL):
                if d.spe > 1 and d.spesgn == -1:
                    d.spe = 1
            elif d.spe > 0 and d.spesgn == -1:
                d.spe = 0
            if d.spe > item.spe:
                d.spe = item.spe

    if d.spesgn == -1:
        d.spe = -d.spe

    if d.typ == int(O.TIN):
        item.spe = 0
        if d.contents == TIN_EMPTY:
            item.corpsenm = NON_PM
        elif d.contents == TIN_SPINACH:
            item.corpsenm = NON_PM
            item.spe = 1
    elif d.typ == int(O.TOWEL):
        if d.wetness:
            item.spe = d.wetness
    elif d.typ == int(O.SLIME_MOLD):
        item.spe = d.ftype
    elif d.typ in (
        int(O.SKELETON_KEY),
        int(O.CHEST),
        int(O.LARGE_BOX),
        int(O.HEAVY_IRON_BALL),
        int(O.IRON_CHAIN),
    ):
        pass
    elif d.typ in (int(O.STATUE), int(O.FIGURINE), int(O.CORPSE)):
        # SKIP: objnam.c 5181-5201 -- needs monster-gender -- corpse/statue/figurine gender and historic spe
        pass
    elif d.typ == int(O.SCR_MAIL):
        item.spe = 1
    elif d.typ in (int(O.ACID_VENOM), int(O.BLINDING_VENOM)):
        item.spe = 1
    elif d.typ == int(O.WAN_WISHING) and not world.wizard:
        item.spe = -1 if rng.rn2(10) else 0
    else:
        item.spe = d.spe

    # SKIP: objnam.c 5225-5287 -- needs monster-state -- corpsenm/dragon-mail/tin/egg/figurine/statue tuning

    if d.iscursed:
        curse(item)
    elif d.uncursed:
        item.blessed = False
        item.cursed = _hero_luck(world) < 0 and not world.wizard
    elif d.blessed:
        item.blessed = _hero_luck(world) >= 0 or world.wizard
        item.cursed = _hero_luck(world) < 0 and not world.wizard
    elif d.spesgn < 0:
        curse(item)

    if erosion_matters(item):
        item.oeroded = item.oeroded2 = 0
        if d.eroded and (
            is_flammable(item) or is_rustprone(item) or is_crackable(item)
        ):
            item.oeroded = d.eroded
        if d.eroded2 and (is_corrodeable(item) or is_rottable(item)):
            item.oeroded2 = d.eroded2
        if d.erodeproof and (is_damageable(item) or item.otyp == int(O.CRYSKNIFE)):
            item.oerodeproof = _hero_luck(world) >= 0 or world.wizard

    if d.oclass == int(ObjClass.WAND):
        if item.otyp == int(O.WAN_WISHING) and not world.wizard:
            d.rechrg = 1
        item.recharged = d.rechrg

    if d.ispoisoned:
        if is_poisonable(item):
            item.opoisoned = _hero_luck(world) >= 0
        elif d.oclass == int(ObjClass.FOOD):
            item.age = 1

    if d.trapped and (_is_box(item) or d.typ == int(O.TIN)):
        item.otrapped = d.trapped == 1

    if d.contents == TIN_EMPTY:
        if item.otyp in (int(O.BAG_OF_TRICKS), int(O.HORN_OF_PLENTY)):
            if item.spe > 0:
                item.spe = 0
        elif item.contents:
            delete_contents(world, item)
            item.owt = weight(world, item)

    if _is_box(item):
        if d.locked:
            item.olocked, item.obroken = True, False
        elif d.unlocked:
            item.olocked, item.obroken = False, False
        elif d.broken:
            item.olocked, item.obroken = False, True
        if item.obroken:
            item.otrapped = False

    if d.isgreased:
        item.greased = True
    if d.isdiluted and item.oclass == int(ObjClass.POTION):
        item.odiluted = item.otyp != int(O.POT_WATER)

    if item.otyp == int(O.TIN) and d.tvariety >= 0 and (rng.rn2(4) or world.wizard):
        # SKIP: eat.c 1465-1491 -- needs tin-variety -- set_tin_variety (healthy/random variety selection)
        pass

    if d.name is not None:
        # SKIP: objnam.c 5380-5400 -- needs objname -- artifact_name/novel lookup/oname personal naming
        pass

    if permapoisoned(item):
        item.opoisoned = True

    # SKIP: objnam.c 5405-5415 -- needs artifacts -- quest artifact wish disappearance
    # SKIP: objnam.c 5417-5428 -- needs eating -- partly eaten food nutrition and consume_oeaten

    item.owt = weight(world, item)
    if d.very and item.otyp == int(O.HEAVY_IRON_BALL):
        item.owt += WT_IRON_BALL_INCR
    return item


# C's switch ladder (objnam.c 4970-5001).  The three postparse switches
# share cases 1-5; they differ only in what an unlisted code falls
# through to (postparse1 -> retry, postparse2 -> srch, postparse3 ->
# wiztrap) and in postparse3's ``case 6``, the one back-edge.
_POSTPARSE_NEXT = {1: "srch", 2: "typfnd", 4: "any", 5: "wiztrap"}
_POSTPARSE_FALLTHROUGH = {"post1": "retry", "retry": "srch", "srch": "wiztrap"}
_POSTPARSE_DONE = 3  # C: ``case 3: return d.otmp``
_POSTPARSE: Dict[str, Callable[..., int]] = {
    "post1": readobjnam_postparse1,
    "retry": readobjnam_postparse2,
    "srch": readobjnam_postparse3,
}


def _stage_after(stage: str, result: int) -> Optional[str]:
    """Where C's ``switch (readobjnam_postparseN(&d))`` sends control.

    ``stage`` names the switch that just ran; the answer is the next
    label, or None for C's ``case 3: return d.otmp``.  A code the switch
    does not list hits C's ``default: case 0: break;`` -- the label
    directly below it.
    """
    if result == _POSTPARSE_DONE:
        return None
    if result == 6 and stage == "srch":
        return "retry"
    return _POSTPARSE_NEXT.get(result, _POSTPARSE_FALLTHROUGH[stage])


def readobjnam(
    text: Optional[str],
    world: World,
    rng,
    no_wish: Optional[Item] = None,
    glob_weight_override: Optional[bool] = None,
) -> Optional[Item]:
    """C: readobjnam (objnam.c 4943-5434), with explicit label dispatch.

    ``text=None`` is C's NULL request: choose a random object class.  The
    ``no_wish`` object is returned for nothing/nil/none.  A failed match or a
    refused non-wishable object returns None.  The returned item is free,
    not placed or added to inventory.
    """
    if text is None:
        d = ReadObjNameData(original="", ftype=world.current_fruit)
        stage = "any"
    else:
        text = mungspaces(text)
        if _strcmpi(text, "nothing") or _strcmpi(text, "nil") or _strcmpi(text, "none"):
            return no_wish
        d = readobjnam_init(text, world)
        d.fruitbuf = text
        if readobjnam_preparse(d, world, rng):
            stage = "any"
        else:
            if not d.cnt:
                d.cnt = 1
            readobjnam_parse_charges(d)
            stage = "post1"

    # C's labels are a control-flow chain, not a loop over stage names:
    # the three ``switch (readobjnam_postparseN(&d))`` blocks (4970-5001)
    # share their case table and differ only in the fall-through of an
    # unmatched code, so the ladder lives in ``_stage_after`` rather than
    # in three copies of the same six-arm if-chain.
    while True:
        if stage in _POSTPARSE:
            result = _POSTPARSE[stage](d, world, rng)
            nxt = _stage_after(stage, result)
            if nxt is None:
                return d.otmp
            if nxt == stage:
                # C's ``case 1: goto srch`` from postparse3's own switch is a
                # back-edge to the switch that just ran.  C never takes it
                # (postparse3 has no ``return 1``), so the same stage twice
                # would be an endless loop rather than a retry.
                raise AssertionError(
                    f"readobjnam_postparse3 returned 1 to {stage!r}: that is "
                    "C's self-loop and can never terminate"
                )
            stage = nxt
            continue

        if stage == "wiztrap":
            if world.wizard and not world.wizkit_wishing and not d.oclass:
                terrain = _wizterrainwish(d, world)
                if terrain is not None:
                    return terrain
            if not d.oclass and not d.typ:
                from .objects import Skill

                if _strncmpi(d.remaining, "polearm", 7):
                    d.typ = rnd_otyp_by_wpnskill(world, rng, int(Skill.P_POLEARMS))
                    stage = "typfnd"
                    continue
                if _strncmpi(d.remaining, "hammer", 6):
                    d.typ = rnd_otyp_by_wpnskill(world, rng, int(Skill.P_HAMMER))
                    stage = "typfnd"
                    continue
            if not d.oclass:
                return None
            stage = "any"
            continue

        if stage == "any":
            if not d.oclass:
                d.oclass = WRPSYM[rng.rn2(len(WRPSYM))]
            stage = "typfnd"
            continue

        if stage == "typfnd":
            if d.typ:
                d.oclass = int(OBJECTS[d.typ].oclass)
            return _create_wished_object(
                world, rng, d, glob_weight_override=glob_weight_override
            )

        raise AssertionError(f"unknown readobjnam stage: {stage}")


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
    "readobjnam_postparse1",
    "readobjnam_postparse2",
    "readobjnam_postparse3",
    "readobjnam",
    "rnd_otyp_by_wpnskill",
    "JAPANESE_ITEMS",
    "wishymatch",
    "rnd_otyp_by_namedesc",
    "O_RANGES",
    "ALT_SPELLINGS",
]
