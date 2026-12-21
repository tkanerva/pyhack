"""Tests for the hacklib utility port (core.hacklib).

Ground truth: src/hacklib.c (the whole file -- it is the self-described
"assorted 'small' utility routines ... virtually independent of
NetHack", and the routine table in its header comment, lines 9-58,
lists every function with its signature) plus include/hacklib.h for the
prototypes.  Two families of name in this suite are NOT hacklib.c
functions in C:

- `makeplural` / `makesingular` live in src/objnam.c 2864-3051 /
  3065-3193, with the irregular table `one_off[]` at 2691-2716
  ("knife" -> "knives" is literally an entry there, 2702).
- the status queries at the bottom of the file do not exist in C at
  all: C reads the `struct monst` bitfields (`msleeping` / `mblinded` /
  `mconf` / `mtrapped`, include/monst.h 149-159) and the hero property
  macros (`Blind` / `Confusion` / `Hallucination`, include/youprop.h
  103 / 84 / 120) inline.  The port folds each one into a single
  counter on `Monster` (core/types.py) and answers `counter > 0`.

C idioms that now use stdlib/library code (digit -> str.isdigit, highc
-> str.upper, strncmpi -> str.lower comparisons, isqrt -> math.isqrt,
makeplural / makesingular / s_suffix / ing_suffix -> an inflect-backed
helper, see the core/hacklib_inflection.py split in the port) are
tested through that stand-in, so the suite covers only what the module
still implements itself: the NetHack-specific string manglers, the
geometry helpers behind the C macros, and the status queries.

This is infrastructure, not a game-rule module: the suite pins the
handful of behaviours the helpers really encode (the '@' letter quirk,
mungspaces stopping at the newline, visctrl's ^ / M- forms, the ordinal
suffix table, distmin/dist2/online2).  Keep it that way -- the rules
themselves belong to the suites of the systems that call these.
"""

from core import hacklib as h
from conftest import make_monster


def test_letter_includes_at():
    # C: hacklib.c 68-72
    #     return ('@' <= c && c <= 'Z') || ('a' <= c && c <= 'z');
    # i.e. TWO ranges, not one wide '@'..'z' span: '@' (0x40) is classed
    # as a letter on purpose (the comment at 66 says so), and the
    # '['..'`' block between 'Z' and 'a' is not.
    assert h.letter("@")
    assert h.letter("Z") and h.letter("z")
    assert not h.letter("[") and not h.letter("0")
    assert not h.letter("`")  # 0x60 -- the gap between 'Z' and 'a'


def test_mungspaces():
    # C: hacklib.c 141-160.  Tabs are turned into spaces (150-151), runs
    # of spaces collapse to one, the trailing space of a run is removed
    # by the `if (was_space && p2 > bp) p2--` fixup (156-157), and a '\n'
    # is treated as end-of-string, so everything after it is dropped
    # (148-149) -- mungspaces is NOT a whole-buffer cleaner.
    assert h.mungspaces("  a   b\tc  \n d") == "a b c"
    assert h.mungspaces("   ") == ""
    assert h.mungspaces("\n") == ""
    assert h.mungspaces("a\n b") == "a"  # stops at the newline


def test_visctrl():
    # C: hacklib.c 468-493.  A char with the high bit set (0200) gets the
    # "M-" prefix (477-480); the rest is then looked at as 7 bits:
    # c < 040 -> '^' + (c | 0100), c == 0177 -> '^?' (c & ~0100), else
    # the printable char itself.  C cycles five static return buffers
    # (VISCTRL_NBUF, just above); a str-returning port does not need to.
    assert h.visctrl("\x01") == "^A"
    assert h.visctrl("\x1f") == "^_"  # 037 | 0100 == 0137 == '_'
    assert h.visctrl("\x7f") == "^?"
    assert h.visctrl("A") == "A"  # printable: passed through
    assert h.visctrl("\x81") == "M-^A"  # 0201: high bit + 001
    assert h.visctrl("\xff") == "M-?"  # 0377: high bit + 0177


def test_findword():
    # C: hacklib.c 600-621.  `list` is a space-separated word list; the
    # match needs strncmp/strncmpi(p, word, wordlen) == 0 AND
    # p[wordlen] to be '\0' or ' ' -- so "or" does not match "orc", and
    # "orcs" does not match "orc" either.  C returns a POINTER into
    # `list` (hence the trailing spaces survive for C); the port returns
    # the matched word, which is the only difference here.
    assert h.findword("goblin orc", "orc") == "orc"
    assert h.findword("Goblin ORC", "orc", ignorecase=True) == "ORC"
    assert h.findword("goblin orc", "or") is None  # not a whole word
    assert h.findword("  orc  ", "orc") == "orc"  # C: pointer to "orc  "
    assert h.findword("orc", "orcs") is None


def test_fuzzymatch():
    # C: hacklib.c 784-808.  Both strings are walked, skipping every char
    # of `ignore_chars` (typically " "); a match needs BOTH to run out at
    # the same time (`return (!c1 && !c2)`), which is why "" vs "" is a
    # match but "a" vs "" is not.
    assert h.fuzzymatch("potion of healing", "potionofhealing", " ", False)
    assert h.fuzzymatch("Potion of Healing", "potion of healing", " ", True)
    assert not h.fuzzymatch("potion of healing", "potion of cure", " ", True)
    assert h.fuzzymatch("", "", " ", False)
    assert not h.fuzzymatch("a", "", " ", False)


def test_makeplural_makesingular():
    # C: src/objnam.c makeplural 2864-3051 / makesingular 3065-3193.
    # "knife" is an explicit one_off[] entry (2702); "box" ends in x so
    # the rule at 3029-3038 appends "es"; "potion" falls through to the
    # default "append an s" (3044-3045).  The port delegates the whole
    # of this -- including the compound ("potion of healing") and the
    # pronoun handling -- to an inflect-backed helper, so these three
    # words pin the joint answer rather than the C code path.
    assert h.makeplural("potion") == "potions"
    assert h.makeplural("knife") == "knives"
    assert h.makeplural("box") == "boxes"
    assert h.makesingular("potions") == "potion"
    assert h.makesingular("knives") == "knife"


def test_s_suffix():
    # C: hacklib.c 344-359.  Branch order: strcmpi(buf, "it") -> +"s"
    # ("it" -> "its"), strcmpi(buf, "you") -> +"r" ("you" -> "your"),
    # last char 's' -> +"'" (Xs -> Xs'), else +"'s".  The "it"/"you"
    # tests are case-insensitive, hence "IT" -> "ITs" (the suffix is
    # appended verbatim, the case is not readjusted).
    assert h.s_suffix("it") == "its"
    assert h.s_suffix("IT") == "ITs"
    assert h.s_suffix("you") == "your"
    # the generic rule; the port may reach it through inflect rather
    # than through the two strcmpi branches above
    assert h.s_suffix("goblin") == "goblin's"
    assert h.s_suffix("goblins") == "goblins'"


def test_ing_suffix():
    # C: hacklib.c 362-396.  A trailing " on" / " off" / " with" is
    # peeled off and re-attached after the "ing" (373-379); then, in this
    # order: "er" -> nothing added ("slither"), consonant-vowel-
    # consonant with vowel set "aeiouwy" -> double the last consonant
    # ("tip" -> "tipp"), "ie" -> "y" ("vie" -> "vy"), final 'e' dropped
    # ("grease" -> "greas").
    assert h.ing_suffix("tip") == "tipping"
    assert h.ing_suffix("run") == "running"
    assert h.ing_suffix("vie") == "vying"
    assert h.ing_suffix("grease") == "greasing"
    assert h.ing_suffix("slither") == "slithering"
    assert h.ing_suffix("eat") == "eating"  # two vowels: no doubling
    assert h.ing_suffix("jump on") == "jumping on"
    assert h.ing_suffix("climb off") == "climbing off"
    assert h.ing_suffix("walk with") == "walking with"


def test_upstart_capitalises_the_first_character():
    # C: hacklib.c 114-119 -- *s = highc(*s); nothing else is touched.
    assert h.upstart("insect") == "Insect"
    assert h.upstart("Insect") == "Insect"
    assert h.upstart("") == ""


def test_highc_is_the_octal_mask_not_hex():
    # C highc() (hacklib.c 76-79) masks with ~040 -- OCTAL 40 == 0x20.
    # The pronoun arm of makeplural() (objnam.c: "He" -> "They") reads
    # it, so the wrong hex 0x40 would have shown up as "4hey".
    assert h.makeplural("He") == "They"
    assert h.makeplural("he") == "they"


def test_vtense_agrees_with_the_subject():
    # C: objnam.c 2592-2682.  A leading "a " / "an " is singular; the
    # head word before a compound marker ending in 's' (but not
    # '*us' / '*ss') or in eeth/feet/ia/ae is plural unless it is a
    # special_subjs[] entry (objnam.c 2579-2584); "they" / "you" take
    # the plural form; the singular verb gets the z/x/s/ch/sh/o "es"
    # rule, the consonant-y "ies" rule and the are/have irregulars.
    assert h.vtense(None, "appear") == "appears"
    assert h.vtense("an insect", "appear") == "appears"
    assert h.vtense("insects", "appear") == "appear"
    assert h.vtense("they", "appear") == "appear"
    assert h.vtense("you", "appear") == "appear"
    assert h.vtense("erinys", "appear") == "appears"  # special_subjs[]
    assert h.vtense("the erinys", "appear") == "appears"  # prefix + special
    assert h.vtense("a potion of healing", "appear") == "appears"
    assert h.vtense("potions of healing", "appear") == "appear"
    assert h.vtense("a box", "go") == "goes"  # the two-letter -o rule
    assert h.vtense("a dish", "crash") == "crashes"
    assert h.vtense("a fly", "carry") == "carries"
    assert h.vtense(None, "play") == "plays"  # vowel + y -> +s
    assert h.vtense(None, "are") == "is"
    assert h.vtense(None, "have") == "has"
    assert h.vtense(None, "ARE") == "IS"  # strcasecpy's case pattern


def test_ordin():
    # C: hacklib.c 624-631
    #     dd = n % 10;
    #     return (dd == 0 || dd > 3 || (n % 100) / 10 == 1) ? "th"
    #            : (dd == 1) ? "st" : (dd == 2) ? "nd" : "rd";
    # The `(n % 100) / 10 == 1` arm is the teens exception (11..13 are
    # "th" even though dd is 1..3), and it only looks at the tens digit,
    # so 111 is "th" too.  C's comment says the argument "should be
    # non-negative"; a negative n is not covered (C's % truncates toward
    # zero, Python's floors), so do not pin one.
    assert h.ordin(1) == "st"
    assert h.ordin(2) == "nd"
    assert h.ordin(3) == "rd"
    assert h.ordin(4) == "th"
    assert h.ordin(10) == "th"
    for n in (11, 12, 13, 111):
        assert h.ordin(n) == "th"
    assert h.ordin(21) == "st"
    assert h.ordin(100) == "th"
    assert h.ordin(101) == "st"
    assert h.ordin(0) == "th"


def test_geometry():
    # sgn   -- hacklib.c 649-653: (n < 0) ? -1 : (n != 0)
    assert h.sgn(-5) == -1 and h.sgn(0) == 0 and h.sgn(3) == 1
    # distmin 656-669: the Chebyshev distance, max(|dx|, |dy|) -- "the
    # minimum number of moves" on the 8-way grid, i.e. king moves
    assert h.distmin((0, 0), (3, 4)) == 4
    assert h.distmin((0, 0), (0, 0)) == 0
    # dist2 672-678: the SQUARE of the Euclidean distance (no sqrt)
    assert h.dist2((0, 0), (3, 4)) == 25
    # online2 703-711: same row, same column, or a diagonal
    # (!dy || !dx || dy == dx || dy == -dx)
    assert h.online2((0, 0), (2, 2))
    assert h.online2((0, 0), (-3, 0))
    assert h.online2((1, 1), (1, 5))
    assert not h.online2((0, 0), (1, 2))
    # isqrt 681-700: the odd-subtraction integer sqrt (floor).  C needs
    # this because it cannot use floating point portably; the port may
    # simply call math.isqrt, hence the same floor answers.
    assert h.isqrt(0) == 0
    assert h.isqrt(15) == 3
    assert h.isqrt(16) == 4
    # swapbits 831-837: xor-swap of two bits; equal bits are a no-op
    assert h.swapbits(0b1001, 0, 3) == 0b1001  # both set: no change
    assert h.swapbits(0b0001, 0, 3) == 0b1000
    assert h.swapbits(0b1000, 0, 3) == 0b0001


# ------------------------------------------------------------
# Status queries
#
# Not hacklib.c at all -- see the module docstring.  The C state is a
# struct monst bitfield (monst.h 149-159), and the port keeps one
# counter per state on Monster; every query here is "counter > 0".
# ------------------------------------------------------------


def test_status_queries_false_on_a_fresh_actor():
    # A monster fresh out of makemon() starts awake, unstuck, unpoisoned,
    # unconfused, sighted and lucid: the new struct is cleared from
    # cg.zeromonst (makemon.c 1234-1235, "clear all entries in
    # structure") and 1296 only turns sight/movement on
    # (`mcansee = mcanmove = TRUE`).
    m = make_monster()
    assert not h.is_asleep(m)  # C: msleeping (monst.h 149)
    assert not h.is_stuck(m)  # C: mtrapped (monst.h 159)
    assert not h.is_poisoned(m)  # no C field; see below
    assert not h.is_confused(m)  # C: mconf (monst.h 157)
    assert not h.is_blind(m)  # C: mblinded (monst.h 151)
    assert not h.is_hallucinating(m)
    assert h.can_see(m)


def test_status_queries_true_while_the_counter_is_positive():
    # The port's model: any positive count means "in that state", and the
    # state ends when the countdown reaches 0 (C: mon.c 1201-1202 turns
    # `mcansee` back on the moment `--mblinded` hits 0).  `poisoned` is
    # the one countdown with no C counterpart -- C's poison is IMMEDIATE
    # damage (plus possible strength loss) gated on `resists_poison()`
    # (monst.h 288), never a lasting status -- so this assertion pins the
    # port's poison-over-time model (see test_rules.py / test_mhitu.py)
    # rather than a rule from the C source.
    m = make_monster(
        sleeping=3, stuck=10, poisoned=2, confused=20, blind=5, hallucinating=30
    )
    assert h.is_asleep(m)
    assert h.is_stuck(m)
    assert h.is_poisoned(m)
    assert h.is_confused(m)
    assert h.is_blind(m)
    assert h.is_hallucinating(m)
    assert not h.can_see(m)


def test_can_see_ignores_hallucination():
    # Hallucination distorts what is drawn, it does not remove sight:
    # C's `Hallucination` (youprop.h 120) only feeds the what_mon() /
    # what_obj() substitution (display.h 196-197), never cansee().
    #
    # `can_see(mon)` itself is the monster's own sight, i.e. C's
    # `!mblinded && mcansee` (insight.c 3326 prints ", blind" for
    # exactly that test); C also wants haseyes(mon->data), which the
    # port does not model.  A blinded monster has `mblinded` set AND
    # `mcansee` cleared (region.c 1146-1148) and the countdown restores
    # mcansee as it hits 0 (mon.c 1201-1202), so a positive counter is
    # the whole answer here.
    m = make_monster(hallucinating=10)
    assert h.is_hallucinating(m)
    assert h.can_see(m)
    m.blind = 1
    assert not h.can_see(m)
