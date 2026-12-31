"""Object table initialization and per-game object state (port of
src/o_init.c).

The static data lives in core.objects (frozen at import time, mirroring
the C `objects[]` initializer), including the per-class base indices
(BASES, C: svb.bases[] from init_objects()).  This module owns
everything the C code mutates in that array at runtime, gathered in one
per-game `ObjTables` state object (no globals, per the pyhack
architecture):

- `prob`            -- current oc_prob (setgemprobs() adjusts gems)
- `prob_totals`     -- C: go.oclass_prob_totals[]
- `name_known`      -- C: objects[i].oc_name_known (discovered)
- `encountered`     -- C: objects[i].oc_encountered
- `uname`           -- C: objects[i].oc_uname (player-assigned names)
- `disco`           -- C: svd.disco[] (discovery order per class)
- `descr/color/material` -- per-otype, after description shuffling
- `wand_nothing_dir` -- C: objects[WAN_NOTHING].oc_dir, randomized


PLAN-ITEMS phase I (the discoveries listing, o_init.c 552-1220)
landed: `discoveries_lines` (the ``\\`` / `#knownclass` render, the
invent.display_inventory pattern), the sort machinery
(`DISCO_ORDER_LET` / `DISCO_ORDERS_DESCR` / `disco_sort` /
`oclass_to_name` / `get_sortdisco`), the relic pseudo-class
(`UNIQ_OBJS` / `disco_fmt_uniq`) and the per-class gather.  The
windowport interactive half (choose_disco_sort's menu, the
#knownclass class-pick menu) is a NAMED DIVERGENCE: the front-end
sets the sort option / picks the class and the core renders.

  SKIP: o_init.c 566-591 -- needs sortloot -- sortloot_descr's loot-classification sort key (no loot_classify in the port; the 's' order falls back to discovery order)

  NAMED DIVERGENCE (no ledger row): shuffle_tiles (34-50) -- the
  tileset shuffle is ui/web/tiles.py's, not the core's.

Dropped (window port, not game logic): the rename_disco display
command, tile shuffling, and savefile I/O (savenames/restnames).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Set, Tuple

from .objects import (
    BASES,
    FIRST_OBJECT,
    IMMEDIATE,
    LAST_REAL_GEM,
    MAXOCLASSES,
    NODIR,
    NUM_OBJECTS,
    OBJECTS,
    ObjClass,
    ObjType,
)

O = ObjType  # noqa: E741 -- short alias for table lookups


# ------------------------------------------------------------
# Per-game state
# ------------------------------------------------------------


class ObjTables:
    """Mutable object state for one game (see module docstring)."""

    def __init__(self, rng):
        self.bases = list(BASES)
        self.prob = [o.prob for o in OBJECTS]
        self.prob_totals = [0] * MAXOCLASSES
        self.name_known: Set[int] = set()
        self.encountered: Set[int] = set()
        self.uname: Dict[int, str] = {}
        # C: obj_descr[].oc_name.  initoptions_finish renames SLIME_MOLD to
        # "fruit" so wishing for a real food does not bypass named fruits.
        self.names: List[Optional[str]] = [o.name for o in OBJECTS]
        self.names[int(O.SLIME_MOLD)] = "fruit"
        # discovery order, flat like C's svd.disco[]: within each class
        # range, non-None entries are the otyps in the order discovered
        self.disco: List[Optional[int]] = [None] * NUM_OBJECTS
        self.descr: List[Optional[str]] = [o.descr for o in OBJECTS]
        self.color: List[int] = [o.color for o in OBJECTS]
        self.material: List[int] = [int(o.material) for o in OBJECTS]
        self.wand_nothing_dir: int = NODIR
        # C: flags.discosort -- the discoveries-listing sort letter
        # ('o' / 's' / 'c' / 'a', o_init.c 594-599).  The port hangs
        # the option on the per-game state the listing reads (the
        # front-end sets it; C's choose_disco_sort menu is the named
        # divergence at the listing site).
        self.discosort: str = "o"
        init_objects(self, rng)

    # convenience: current description of an otyp (C: OBJ_DESCR)
    def descr_of(self, otyp: "ObjType | int") -> Optional[str]:
        if isinstance(otyp, ObjType):
            otyp = otyp.value
        return self.descr[otyp]


def _oclass_range(state: ObjTables, oclass: int) -> Tuple[int, int]:
    lo = state.bases[oclass]
    hi = state.bases[oclass + 1] - 1
    return lo, hi


# ------------------------------------------------------------
# Gem handling (C: setgemprobs, randomize_gem_colors)
# ------------------------------------------------------------


def setgemprobs(state: ObjTables, ledger_level: int = 0) -> None:
    """Level-dependent gem probabilities (C: setgemprobs).

    The most valuable gems stop appearing until the hero reaches a
    sufficient level: 9 - level/3 of the first gems get probability 0.
    """
    first = state.bases[int(ObjClass.GEM)]
    j = 0
    while j < 9 - ledger_level // 3:
        state.prob[first + j] = 0
        j += 1
    first += j
    if (
        first > LAST_REAL_GEM
        or int(OBJECTS[first].oclass) != int(ObjClass.GEM)
        or OBJECTS[first].name is None
    ):
        raise ValueError(
            f"Not enough gems? first={first} j={j} LAST_GEM={LAST_REAL_GEM}"
        )
    for idx in range(first, LAST_REAL_GEM + 1):
        state.prob[idx] = (171 + idx - first) // (LAST_REAL_GEM + 1 - first)
    # recompute GEM_CLASS total (including rocks/stones)
    lo, hi = _oclass_range(state, int(ObjClass.GEM))
    end = hi + 1
    state.prob_totals[int(ObjClass.GEM)] = sum(state.prob[lo:end])


def randomize_gem_colors(state: ObjTables, rng) -> None:
    """Some gems can appear with different colors (C:
    randomize_gem_colors)."""

    def copy_descr(dst: int, src: int) -> None:
        state.descr[dst] = state.descr[src]
        state.color[dst] = state.color[src]

    if rng.rn2(2):  # change turquoise from green to blue?
        copy_descr(O.TURQUOISE.value, O.SAPPHIRE.value)
    if rng.rn2(2):  # change aquamarine from green to blue?
        copy_descr(O.AQUAMARINE.value, O.SAPPHIRE.value)
    # change fluorite from violet?
    case = rng.rn2(4)
    if case == 1:  # blue
        copy_descr(O.FLUORITE.value, O.SAPPHIRE.value)
    elif case == 2:  # white
        copy_descr(O.FLUORITE.value, O.DIAMOND.value)
    elif case == 3:  # green
        copy_descr(O.FLUORITE.value, O.EMERALD.value)


# ------------------------------------------------------------
# Description shuffling (C: shuffle, obj_shuffle_range, shuffle_all)
# ------------------------------------------------------------


def obj_shuffle_range(state: ObjTables, otyp: "ObjType | int") -> Tuple[int, int]:
    """The range of objects that `otyp` shares descriptions with
    (C: obj_shuffle_range)."""
    if isinstance(otyp, ObjType):
        otyp = otyp.value
    ocls = int(OBJECTS[otyp].oclass)
    lo = hi = otyp

    if ocls == int(ObjClass.ARMOR):
        if O.HELMET.value <= otyp <= O.HELM_OF_TELEPATHY.value:
            lo, hi = O.HELMET.value, O.HELM_OF_TELEPATHY.value
        elif O.LEATHER_GLOVES.value <= otyp <= O.GAUNTLETS_OF_DEXTERITY.value:
            lo, hi = O.LEATHER_GLOVES.value, O.GAUNTLETS_OF_DEXTERITY.value
        elif O.CLOAK_OF_PROTECTION.value <= otyp <= O.CLOAK_OF_DISPLACEMENT.value:
            lo, hi = (O.CLOAK_OF_PROTECTION.value, O.CLOAK_OF_DISPLACEMENT.value)
        elif O.SPEED_BOOTS.value <= otyp <= O.LEVITATION_BOOTS.value:
            lo, hi = O.SPEED_BOOTS.value, O.LEVITATION_BOOTS.value
    elif ocls == int(ObjClass.POTION):
        # potion of water has the only fixed description
        lo, hi = state.bases[ocls], O.POT_WATER.value - 1
    elif ocls in (int(ObjClass.AMULET), int(ObjClass.SCROLL), int(ObjClass.SPBOOK)):
        # exclude non-magic types and unique ones
        lo = state.bases[ocls]
        i = lo
        while (
            int(OBJECTS[i].oclass) == ocls
            and not OBJECTS[i].unique
            and OBJECTS[i].magic
        ):
            i += 1
        hi = i - 1
    elif ocls in (int(ObjClass.RING), int(ObjClass.WAND), int(ObjClass.VENOM)):
        # entire class
        lo, hi = _oclass_range(state, ocls)

    if otyp < lo or otyp > hi:
        lo = hi = otyp
    return lo, hi


def shuffle(state: ObjTables, rng, o_low: int, o_high: int, domaterial: bool) -> None:
    """Shuffle descriptions on objects o_low..o_high (C: shuffle).

    Objects whose names are already known don't move; the descr/color
    (and optionally material) of the rest are permuted.
    """
    num_to_shuffle = sum(
        1 for j in range(o_low, o_high + 1) if j not in state.name_known
    )
    if num_to_shuffle < 2:
        return
    for j in range(o_low, o_high + 1):
        if j in state.name_known:
            continue
        i = j + rng.rn2(o_high - j + 1)
        while i in state.name_known:
            i = j + rng.rn2(o_high - j + 1)
        state.descr[j], state.descr[i] = state.descr[i], state.descr[j]
        state.color[j], state.color[i] = state.color[i], state.color[j]
        if domaterial:
            state.material[j], state.material[i] = state.material[i], state.material[j]


def shuffle_all(state: ObjTables, rng) -> None:
    """Randomize object descriptions (C: shuffle_all)."""
    # whole classes (obj_shuffle_range() handles their exceptions)
    for ocls in (
        int(ObjClass.AMULET),
        int(ObjClass.POTION),
        int(ObjClass.RING),
        int(ObjClass.SCROLL),
        int(ObjClass.SPBOOK),
        int(ObjClass.WAND),
        int(ObjClass.VENOM),
    ):
        lo, hi = obj_shuffle_range(state, state.bases[ocls])
        shuffle(state, rng, lo, hi, True)
    # sub-class type ranges (one representative from each group)
    for otyp in (O.HELMET, O.LEATHER_GLOVES, O.CLOAK_OF_PROTECTION, O.SPEED_BOOTS):
        lo, hi = obj_shuffle_range(state, otyp)
        shuffle(state, rng, lo, hi, False)


# ------------------------------------------------------------
# Class probability totals (C: init_oclass_probs)
# ------------------------------------------------------------


def init_oclass_probs(state: ObjTables) -> None:
    for oclass in range(MAXOCLASSES):
        lo, hi = _oclass_range(state, oclass)
        end = hi + 1
        total = sum(state.prob[lo:end])
        if (
            total <= 0
            and oclass != int(ObjClass.ILLOBJ)
            and state.bases[oclass] != state.bases[oclass + 1]
        ):
            raise ValueError(
                f"{'zero' if not total else 'negative'} "
                f"probability total for oclass {oclass}"
            )
            # C repairs by giving every member probability 1; we fail
            # loudly instead (a data error, not a game condition)
        state.prob_totals[oclass] = total


# ------------------------------------------------------------
# Full initialization (C: init_objects, oinit)
# ------------------------------------------------------------


def init_objects(state: ObjTables, rng) -> None:
    # slots [1..17] must be the generic class placeholders
    for i in range(1, MAXOCLASSES):
        if int(OBJECTS[i].oclass) != i:
            raise ValueError(
                f"init_objects: class for generic object #{i} doesn't "
                f"match ({OBJECTS[i].oclass})"
            )
    # check oc_name_known vs. presence of an alternate description
    # (C: no-description items must be pre-known, described items must
    # not be; a contradiction is a table error)
    for i in range(MAXOCLASSES, NUM_OBJECTS):
        nmkn = 1 if OBJECTS[i].name_known else 0
        if (OBJECTS[i].descr is None) ^ bool(nmkn):
            raise ValueError(
                f"obj #{i} name state contradicts its alternate "
                f"description (name_known={nmkn})"
            )
    # level-0 gem probabilities and gem color randomization
    setgemprobs(state)
    randomize_gem_colors(state, rng)
    # compute oclass probability totals
    init_oclass_probs(state)
    # shuffle descriptions
    shuffle_all(state, rng)
    # the wand of nothing can work either way (C does this last)
    state.wand_nothing_dir = NODIR if rng.rn2(2) else IMMEDIATE


def oinit(state: ObjTables, rng, ledger_level: int = 0) -> None:
    """Level-dependent initialization when entering a level (C: oinit)."""
    setgemprobs(state, ledger_level)


# ------------------------------------------------------------
# Discovery tracking (C: observe_object, discover_object,
# undiscover_object, interesting_to_discover)
# ------------------------------------------------------------


def discover_object(
    state: ObjTables,
    otyp: "ObjType | int",
    mark_as_known: bool,
    mark_as_encountered: bool,
    credit_hero: bool = False,
) -> bool:
    """Record a discovery; returns True if anything changed
    (C: discover_object).  `credit_hero` is the hook for
    exercise(A_WIS) -- callers decide what it means."""
    if isinstance(otyp, ObjType):
        otyp = otyp.value
    if otyp < FIRST_OBJECT:  # don't discover generic objects
        return False

    # C (o_init.c 463-493): the disco[] block is entered when EITHER the
    # name half or the encountered half is new -- only the name half
    # sets oc_name_known
    if (otyp not in state.name_known and mark_as_known) or (
        otyp not in state.encountered and mark_as_encountered
    ):
        # find the target slot (which may have been discovered earlier)
        # or the next open one within the class range
        ocls = int(OBJECTS[otyp].oclass)
        dindx = state.bases[ocls]
        while state.disco[dindx] is not None and state.disco[dindx] != otyp:
            dindx += 1
        state.disco[dindx] = otyp
        if mark_as_encountered:
            state.encountered.add(otyp)
        if mark_as_known:
            state.name_known.add(otyp)
        return True
    return False


def observe_object(state: ObjTables, otyp: "ObjType | int") -> bool:
    """An object is seen up close: mark dknown and encountered
    (C: observe_object)."""
    if isinstance(otyp, ObjType):
        otyp = otyp.value
    if otyp >= FIRST_OBJECT:
        return discover_object(state, otyp, False, True)
    return False


def undiscover_object(state: ObjTables, otyp: "ObjType | int") -> None:
    """Purge a discovery that is no longer known or encountered
    (C: undiscover_object)."""
    if isinstance(otyp, ObjType):
        otyp = otyp.value
    if otyp in state.name_known or otyp in state.encountered:
        return
    ocls = int(OBJECTS[otyp].oclass)
    found = False
    dindx = state.bases[ocls]
    while (
        dindx < NUM_OBJECTS
        and state.disco[dindx] is not None
        and int(OBJECTS[dindx].oclass) == ocls
    ):
        if found:
            state.disco[dindx - 1] = state.disco[dindx]
        elif state.disco[dindx] == otyp:
            found = True
        dindx += 1
    if found:
        state.disco[dindx - 1] = None
    else:
        raise ValueError("named object not in disco")


def interesting_to_discover(state: ObjTables, otyp: "ObjType | int") -> bool:
    """Should this type show in the discoveries list
    (C: interesting_to_discover)."""
    if isinstance(otyp, ObjType):
        otyp = otyp.value
    return otyp in state.uname or (
        (otyp in state.name_known or otyp in state.encountered)
        and state.descr[otyp] is not None
    )


def typename(state: ObjTables, otyp: "ObjType | int") -> str:
    """The name (if known, or user-assigned), else the current
    (possibly shuffled) description (C: obj_typename, simplified)."""
    if isinstance(otyp, ObjType):
        otyp = otyp.value
    if otyp in state.uname:
        return state.uname[otyp]
    if otyp in state.name_known or OBJECTS[otyp].name_known:
        return OBJECTS[otyp].name
    descr = state.descr[otyp]
    return descr if descr is not None else "strange object"


# ------------------------------------------------------------
# The discoveries listing (PLAN-ITEMS phase I; C: o_init.c 552-1220)
# ------------------------------------------------------------

# C: disco_order_let / disco_orders_descr (o_init.c 594-606) -- the
# four sort orders of the discoveries listing.  The letters are also
# flags.discosort's values (the port: core.options.OptionsState.
# discosort, default 'o' -- C's dodiscovered 775-776 repairs an unset
# or invalid value to 'o').  C's choose_disco_sort menu (610-657) is
# the windowport's interactive half; the port's front-end sets the
# option and the core renders (a NAMED DIVERGENCE, the module
# docstring).
DISCO_ORDER_LET = "osca"
DISCO_ORDERS_DESCR = (
    "by order of discovery within each class",
    "sortloot order (by class with some sub-class groupings)",
    "alphabetical within each class",
    "alphabetical across all classes",
)

# C: uniq_objs (o_init.c 543-549) -- the relics / invocation items the
# listing gathers into its own pseudo-class.  Order is C's: the Amulet
# first, then the three major-oracular items ("same order as major
# oracularity; alphabetical when fully IDed").
UNIQ_OBJS: Tuple["ObjType", ...] = (
    ObjType.AMULET_OF_YENDOR,
    ObjType.BELL_OF_OPENING,
    ObjType.SPE_BOOK_OF_THE_DEAD,
    ObjType.CANDELABRUM_OF_INVOCATION,
)


def disco_sort(sort: str) -> str:
    """C: dodiscovered 775-776's repair -- the current sort letter,
    defaulted to 'o' when unset or not one of DISCO_ORDER_LET.  The
    repaired value is not written back (C's flags.discosort
    assignment is the option store's business)."""
    if not sort or sort not in DISCO_ORDER_LET:
        return "o"
    return sort


def oclass_to_name(oclass: int) -> str:
    """C: oclass_to_name (o_init.c 876-885) -- the lower-cased
    let_to_name of a class (the per-class "haven't discovered any %s
    yet." line of doclassdisco 1106)."""
    from .invent import let_to_name  # local: invent owns the name

    return let_to_name(oclass, False, False).lower()


def _obj_known(state: ObjTables, otyp: int) -> bool:
    """C: objects[otyp].oc_name_known -- the runtime flag when the
    table's own name_known is not already true (C's obj_name_known
    macro reads the live objects[] row; discover_object sets it)."""
    row = OBJECTS[otyp]
    if row.name_known and not row.uses_known:
        return True
    return otyp in state.name_known


def _uniq_discovered(state: ObjTables, uidx: int) -> bool:
    """C: dodiscovered 803-804's unique-item gate -- the relic counts
    when its name is known, or when it has been ENCOUNTERED and is
    not the Amulet of Yendor (C's `uidx != AMULET_OF_YENDOR`
    disjunct: an encountered-but-unknown Amulet does not count)."""
    if _obj_known(state, uidx):
        return True
    return uidx in state.encountered and uidx != ObjType.AMULET_OF_YENDOR.value


def disco_fmt_uniq(state: ObjTables, uidx: int) -> str:
    """C: disco_fmt_uniq (o_init.c 724-737) -- one relic line: the
    known name or the current description, with C's " spellbook" tail
    for an encountered-but-unknown spellbook (the uniques section
    wants "papyrus spellbook" where the spellbooks class section
    shows "spellbook (papyrus)")."""
    row = OBJECTS[uidx]
    known = _obj_known(state, uidx)
    out = "  " + (row.name if known else (state.descr[uidx] or "strange object"))
    if not known and int(row.oclass) == int(ObjClass.SPBOOK):
        out += " spellbook"
    return out


def _disco_line(state: ObjTables, otyp: int) -> str:
    """One discovery line, C: dodiscovered 844-847 -- the `* ` / `  `
    prefix (known vs encountered-only) and the typename.  The
    lootsort arm's sortloot_descr key (566-591) is a named skip (no
    loot_classify in the port); the 's' order falls back to discovery
    order."""
    prefix = "  " if otyp in state.encountered else "* "
    return prefix + typename(state, otyp)


def _sort_lines(lines: List[str], sort: str) -> List[str]:
    """C: discovered_cmp (o_init.c 552-564) + disco_output_sorted's
    qsort (740-760): case-insensitive alphabetical, stable, IGNORING
    the `* ` / `  ` prefix (C compares s + 2).  Only the 'c' / 'a'
    orders sort; 'o' (and the 's' fallback) keeps discovery order."""
    if sort in ("c", "a"):
        lines.sort(key=lambda ln: ln[2:].casefold())
    return lines


def _class_otyps(state: ObjTables, oclass: int) -> List[int]:
    """The discovered, interesting otyps of one class in discovery
    order (C: dodiscovered 826-828's inner walk -- the svd.disco[]
    entries of the class range, filtered by interesting_to_discover;
    the class test is C's ``objects[i].oc_class == oclass``)."""
    out: List[int] = []
    for otyp in state.disco:
        if otyp is not None and int(OBJECTS[otyp].oclass) == oclass:
            if interesting_to_discover(state, otyp):
                out.append(otyp)
    return out


def discoveries_lines(world, lets: str = "") -> List[str]:
    """C: dodiscovered (o_init.c 763-873, the full ``\\`` listing) and
    doclassdisco's default arm (1079-1121, the per-class listing)
    through the port's render-only shape (the invent.display_inventory
    pattern): a pure function returning the lines a front-end prints.

    ``lets`` is C's class filter -- a string of class glyphs (the
    `)` `[` `"` `=` `(` refresh commands) or the pseudo-classes 'u'
    (relics; C's 'r' is the unseen synonym, doclassdisco 1047-1048);
    "" is the full listing.  The class order is C's flags.inv_order
    (the port: core.invent.INV_ORDER) with VENOM_CLASS appended
    (C 817-819: "several classes are omitted from packorder; one is
    of interest here").

    The empty arms are C's own: the full listing's
    "You haven't discovered anything yet..." (857) and the
    per-class "You haven't discovered any <class> yet." (1106).

    Divergences (all named at the sites):

    - the sortloot ('s') order: sortloot_descr (566-591) needs
      loot_classify, which the port does not have; the 's' order
      renders in discovery order instead (the module docstring's
      `sortloot` SKIP row).
    - the artifact pseudo-class (disp_artifact_discoveries, 813-814 /
      1064-1078): no artifact.c yet, so the count is always 0 and 'a'
      is not offered.
    - choose_disco_sort (610-657) and doclassdisco's class-pick menu
      (919-1039): the windowport's interactive half; the front-end
      sets the sort option / picks the class.
    - disco_typename's Samurai brackets (660-689): the role is not
      ported; the listing shows obj_typename as-is.
    - the BUFSZ truncation of disco_append_typename (693-721) and
      append_price_quote: Python strings do not truncate, and the
      shop price machinery is not ported."""
    from .invent import INV_ORDER, let_to_name

    state = world.obj_tables
    sort = disco_sort(state.discosort)
    lines: List[str] = []

    # the relics pseudo-class (C: dodiscovered 798-812; doclassdisco
    # 1047-1063's 'u' arm prints the same block under its header)
    uniq_ct = 0
    uniq_lines: List[str] = []
    for uidx in (int(o.value) for o in UNIQ_OBJS):
        if _uniq_discovered(state, uidx):
            uniq_ct += 1
            uniq_lines.append(disco_fmt_uniq(state, uidx))
    if lets:
        if "u" in lets or "r" in lets:
            lines.append("Unique items or Relics")
            if uniq_ct:
                lines.extend(uniq_lines)
            else:
                lines.append("You haven't discovered any unique items or relics yet.")
            return lines
        return _class_lines(world, lets, sort)

    lines.append("Discoveries, " + DISCO_ORDERS_DESCR[DISCO_ORDER_LET.index(sort)])
    lines.append("")
    if uniq_ct:
        lines.append("Unique items or Relics")
        lines.extend(uniq_lines)

    # the class walk (C: dodiscovered 816-855): inv_order + venom;
    # per class the discovered otyps, in the sort order
    classes = list(INV_ORDER)
    if int(ObjClass.VENOM) not in classes:
        classes.append(int(ObjClass.VENOM))
    alphabetized = sort in ("a", "c")
    alphabyclass = sort == "c"
    ct = uniq_ct  # C: ct starts at the pseudo-class counts (821)
    all_lines: List[str] = []
    for oclass in classes:
        otyps = _class_otyps(state, oclass)
        if not otyps:
            continue
        ct += len(otyps)
        if alphabetized and not alphabyclass:
            # 'a': one alphabetized list across all classes, no
            # per-class headers (C: 837's `!alphabetized || alphabyclass`)
            all_lines.extend(_disco_line(state, o) for o in otyps)
            continue
        if not lets:
            lines.append(let_to_name(oclass, False, False))
        class_lines = [_disco_line(state, o) for o in otyps]
        if alphabyclass:
            # 'c': C 831-835 flushes each class's SORTED block at the
            # class boundary (disco_output_sorted) -- the sort is per
            # class, the headers stay (C 837-842)
            _sort_lines(class_lines, sort)
        lines.extend(class_lines)
    if alphabetized and not alphabyclass:
        # C 859-866: the cross-class list normally needs no header,
        # but when relics (or artifacts -- the wait-for-artifact.c
        # divergence, so artifacts never raise it here) showed, C
        # prints "Discovered items" before the sorted lines
        if uniq_ct:
            lines.append("Discovered items")
        _sort_lines(all_lines, sort)
        lines.extend(all_lines)

    if not ct:
        return ["You haven't discovered anything yet..."]
    return lines


def _class_lines(world, lets: str, sort: str) -> List[str]:
    """C: doclassdisco's default arm (1079-1121) -- one class's
    discoveries under C's "Discovered <class> in <order>" header.
    ``lets`` is one class glyph (the front-end picked it from C's
    class-pick menu, the named divergence above)."""
    from .invent import let_to_name
    from .objects import def_char_to_objclass

    state = world.obj_tables
    oclass = def_char_to_objclass(lets[0])
    if oclass >= MAXOCLASSES:
        # C: impossible("doclassdisco: invalid object class '%s'")
        # (1082-1083); the port fails loudly like o_init's other
        # data-error guards
        raise ValueError(f"doclassdisco: invalid object class {lets[0]!r}")
    order = (
        "order of discovery"
        if sort == "o"
        else ("'sortloot' order" if sort == "s" else "alphabetical order")
    )
    lines = [f"Discovered {let_to_name(oclass, False, False)} in {order}"]
    otyps = _class_otyps(state, oclass)
    if not otyps:
        lines.append(f"You haven't discovered any {oclass_to_name(oclass)} yet.")
        return lines
    out = [_disco_line(state, o) for o in otyps]
    _sort_lines(out, sort)
    lines.extend(out)
    return lines


def get_sortdisco(state: ObjTables, cnf: bool = True) -> str:
    """C: get_sortdisco (o_init.c 1209-1220) -- the discoveries-sort
    option's answer: the letter (cnf True, C's "%c") or the full
    description (cnf False).  An unset / invalid sort repairs to 'o'
    (C's strchr / disco_order_let walk)."""
    sort = disco_sort(state.discosort)
    return sort if cnf else DISCO_ORDERS_DESCR[DISCO_ORDER_LET.index(sort)]
