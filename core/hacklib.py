"""Core text / geometry utilities (home of the hacklib.c port).

Policy (per the porting guidelines): where Python's stdlib does the
job, we use it instead of porting the C idiom.  The word
transformations are the exception: the `inflect` package was tried
and dropped (it lacks gerunds entirely, and the rest was just an
extra dependency), so they are now a direct port of the original
NetHack C (see ``hacklib_inflection.py``).

- C ``digit()``      -> ``str.isdigit()``
- C ``highc/lowc/
   lcase/ucase/
   strncmpi/
   str_start_is/
   str_end_is/
   trimspaces/
   onlyspace/
   tabexpand/
   copynchars/
   stripchars/
   stripdigits``     -> ``str`` methods / ``re`` / ``str.translate``
- C ``isqrt()``      -> ``math.isqrt``
- C ``makeplural`` /
   ``makesingular`` /
   ``s_suffix`` /
   ``ing_suffix`` /
   ``an`` /
   ``upstart`` /
   ``vtense``        -> direct port of the NetHack C in
   ``hacklib_inflection`` (no inflection library)

What remains in this module are the pieces that are genuinely
NetHack-specific or have no stdlib equivalent: the '@-is-a-letter'
rule, whitespace munging of input lines, control-character display,
word-boundary lookup, fuzzy name matching, ordinals, the small
geometry helpers (distmin / dist2 / online2), and the status query
functions (is_blind / is_confused / can_see / ...) -- the single home
for every "is this actor in status X?" question.
"""

from __future__ import annotations

from math import isqrt  # noqa: F401  (stdlib replacement for C isqrt)
from typing import Optional, Tuple

from .hacklib_inflection import (  # noqa: F401  (re-export; see the docstring)
    an,
    ing_suffix,
    makesingular,
    makeplural,
    s_suffix,
    upstart,
    vtense,
)
from .types import (
    Monster,
    you,
)

Pos = Tuple[int, int]


# ------------------------------------------------------------
# Characters
# ------------------------------------------------------------


def letter(c: str) -> bool:
    """NetHack letter test (C: letter): '@' through 'Z' and 'a' through
    'z'.  '@' counts as a letter because inventory letters range
    @..z -- keep this; str.isalpha() does NOT include '@'."""
    return "@" <= c <= "Z" or "a" <= c <= "z"


# ------------------------------------------------------------
# Input-line handling (no stdlib equivalent)
# ------------------------------------------------------------


def mungspaces(s: str) -> str:
    """C: mungspaces -- remove excess whitespace: collapse runs of
    spaces/tabs to a single space, treating a newline as end-of-string
    and dropping both the leading and the trailing space (the C code
    starts with was_space == TRUE, so leading blanks go too)."""
    out = []
    was_space = True
    for c in s:
        if c == "\n":
            break  # treat newline the same as end-of-string
        if c == "\t":
            c = " "
        if c != " " or not was_space:
            out.append(c)
        was_space = c == " "
    if was_space and out:
        out.pop()  # drop the trailing space
    return "".join(out)


def visctrl(c: str) -> str:
    """C: visctrl -- printable representation of a control character:
    ^A, ^?, M-^A, ....  M-DEL is shown as M-? (the common terminal
    convention, as in bash) rather than the C code's M-^?."""
    o = ord(c)
    out = ""
    if o & 0x80:
        out = "M-"
        o &= 0x7F
    if o < 0x20:
        return out + "^" + chr(o | 0x40)
    if o == 0x7F:
        return (out + "?") if out else "^?"
    return out + chr(o)


# ------------------------------------------------------------
# Name matching (no stdlib equivalent)
# ------------------------------------------------------------


def findword(word_list: str, word: str, ignorecase: bool = False) -> Optional[str]:
    """C: findword -- find an exact word in a space-separated list.

    Returns the word (as it appears in the list) or None.
    """
    for tok in word_list.split(" "):
        if not tok:
            continue
        if ignorecase:
            if tok.lower() == word.lower():
                return tok
        elif tok == word:
            return tok
    return None


def fuzzymatch(s1: str, s2: str, ignore_chars: str, caseblind: bool = False) -> bool:
    """C: fuzzymatch -- equal after dropping any characters in
    `ignore_chars`, optionally ignoring case.  Used to match player
    input against object/monster names."""
    i = j = 0
    n1, n2 = len(s1), len(s2)
    c1 = c2 = ""
    while True:
        while i < n1 and s1[i] in ignore_chars:
            i += 1
        while j < n2 and s2[j] in ignore_chars:
            j += 1
        c1 = s1[i] if i < n1 else ""
        c2 = s2[j] if j < n2 else ""
        if not c1 or not c2:
            break
        if caseblind:
            c1, c2 = c1.lower(), c2.lower()
        if c1 != c2:
            return False
        i += 1
        j += 1
    return not c1 and not c2


# ------------------------------------------------------------
# Word transformations
# ------------------------------------------------------------
#
# makeplural / makesingular / s_suffix / ing_suffix / an are imported
# from core.hacklib_inflection (a direct port of the original NetHack C:
# objnam.c + hacklib.c) and re-exported here so callers keep using
# core.hacklib exactly as before.


def ordin(n: int) -> str:
    """Ordinal suffix: 1st, 2nd, 3rd, 4th, 11th, 12th, 13th, 21st,
    101st, ... (C: ordin -- returns the suffix only)."""
    dd = n % 10
    if dd == 0 or dd > 3 or (n % 100) // 10 == 1:
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}[dd]


# ------------------------------------------------------------
# Geometry
# ------------------------------------------------------------


def sgn(n: int) -> int:
    """Sign of n: -1, 0, or 1 (C: sgn)."""
    return (n > 0) - (n < 0)


def distmin(a: Pos, b: Pos) -> int:
    """Minimum number of moves (king-moves) between two points:
    max(|dx|, |dy|) (C: distmin)."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def dist2(a: Pos, b: Pos) -> int:
    """Square of the Euclidean distance (C: dist2)."""
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return dx * dx + dy * dy


def online2(a: Pos, b: Pos) -> bool:
    """Are the two points on a straight line -- orthogonal or diagonal?
    (C: online2)"""
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return dy == 0 or dx == 0 or dy == dx or dy == -dx


def rounddiv(x: int, y: int) -> int:
    """Division rounding half up (C: rounddiv, src/hack.c) -- the C
    code's sign handling included, so negative operands round the C
    way (the eating meal math, PLAN-OCCUPATION.md, uses it)."""
    if y == 0:
        raise ZeroDivisionError("rounddiv: division by zero")
    sign = -1 if (x < 0) != (y < 0) else 1
    x, y = abs(x), abs(y)
    r = x // y
    if 2 * (x % y) >= y:
        r += 1
    return sign * r


def swapbits(val: int, bita: int, bitb: int) -> int:
    """Swap bit `bita` with bit `bitb` in val (C: swapbits)."""
    tmp = ((val >> bita) & 1) ^ ((val >> bitb) & 1)
    return val ^ ((tmp << bita) | (tmp << bitb))


# ------------------------------------------------------------
# Status queries (the single home for actor-state questions)
# ------------------------------------------------------------
#
# NetHack C answers "is the hero in status X?" by testing global
# variables through macros scattered all over the code base:
#
#     if (Blind) { ... }
#     if (Confusion) { ... }
#     if (Hallucination) { ... }
#
# This port keeps the state on the Monster itself (each status is a
# counter of turns remaining, see core.types.Monster) and forbids
# reading those counters directly: every status question goes through
# one of the functions below, and mutation stays in core.rules (the
# state-mutation choke points).  These functions only answer
# questions; they never change state.


def is_asleep(m: Monster) -> bool:
    """True while the actor is asleep (C: Sleeping)."""
    return m.sleeping > 0


def is_fainted(m: Monster) -> bool:
    """True while the actor is fainted from hunger (C: is_fainted,
    src/eat.c -- the FAINTED state; the port keeps the unconsciousness
    duration in the hero's ``You.fainted`` counter, the Deaf half of
    C's faint being dropped).  C's macro reads the hero's `u.fainted`
    only: a monster never faints, so a plain monster answers False."""
    if m.you is None:
        return False
    return you(m).fainted > 0


def is_stuck(m: Monster) -> bool:
    """True while the actor is stuck in a web / pit."""
    return m.stuck > 0


def is_stunned(m: Monster) -> bool:
    """True while the actor is stunned (C: HStun -- the timeout
    make_stunned, potion.c 106-131, sets; a stunned actor acts no
    command, C's nomul occupation)."""
    return m.stunned > 0


def is_stoned(m: Monster) -> bool:
    """True while the actor is petrifying (C: Stoned -- the timeout
    make_stoned, potion.c 222-240, sets; a stoned hero takes no action
    and dies when the counter runs out, timeout.c 671-685)."""
    return m.stoned > 0


def is_poisoned(m: Monster) -> bool:
    """True while the actor is poisoned (C: poisoned())."""
    return m.poisoned > 0


def is_confused(m: Monster) -> bool:
    """True while the actor is confused (C: Confusion)."""
    return m.confused > 0


def is_blind(m: Monster) -> bool:
    """True while the actor is blind (C: Blind)."""
    return m.blind > 0


def is_hallucinating(m: Monster) -> bool:
    """True while the actor is hallucinating (C: Hallucination)."""
    return m.hallucinating > 0


def can_see(m: Monster) -> bool:
    """True while the actor's vision is functional (C: !Blind).

    This answers "can this actor see AT ALL?" -- the line-of-sight
    questions ("can it see THAT tile?") live in core/vision.py:
    can_see()/could_see() for the hero, m_can_see()/m_can_see_u() for
    monsters.  Hallucination distorts what the actor sees but does not
    prevent seeing, so it deliberately does not affect this answer.
    """
    return not is_blind(m)
