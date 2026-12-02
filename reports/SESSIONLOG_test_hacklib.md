# Session log: `tests/test_hacklib.py` (verified)

Ground truth: `src/hacklib.c` (all 1015 lines), `include/hacklib.h`,
`src/objnam.c` for the plural family, and `include/monst.h` /
`include/youprop.h` / `include/you.h` for the status queries.

Every assertion holds; only comments changed (plus one assertion).  The
reusable facts:

- `letter(c)` is `('@' <= c && c <= 'Z') || ('a' <= c && c <= 'z')`
  (hacklib.c 68-72) -- two ranges; `[`, `]`, `^`, `_` and the
  backtick are NOT letters.
- `mungspaces` turns tabs into spaces, collapses runs, strips the
  trailing space, and treats `'\n'` as end-of-string (148-149): the
  text after a newline is DROPPED, not munged.
- `visctrl`: high bit -> `M-` prefix, then `< 040` -> `'^' + (c|0100)`,
  `0177` -> `"^?"`, else the char.  Five static buffers in C.
- `findword(list, word, wordlen, ignorecase)` needs
  `p[wordlen] == '\0' || ' '` -- whole words only -- and returns a
  POINTER into `list` (so C's answer for `"  orc  "` is `"orc  "`).
- `ordin(n)`: `dd = n%10`; `th` if `dd == 0 || dd > 3 ||
  (n%100)/10 == 1`, else `st`/`nd`/`rd`.  111 -> "th", 101 -> "st".
  Negative n is explicitly out of scope in C (and Python's `%`
  differs), so don't pin it.
- `ing_suffix` order: peel a trailing " on"/" off"/" with" (373-379);
  then `"er"` -> nothing, CVC with vowel set `"aeiouwy"` -> double the
  last consonant, `"ie"` -> `y`, final `e` dropped; then append `ing`
  and re-attach the peeled phrase.
- `s_suffix` order: `it` -> `its`, `you` -> `your` (both
  case-insensitive strcmpi), last char `s` -> `'`, else `'s`.
- `fuzzymatch` matches only when BOTH strings are exhausted at the same
  time.
- `distmin` is Chebyshev (max of |dx|,|dy|), `dist2` is the SQUARE of
  the Euclidean distance, `online2` is `!dy || !dx || dy == dx ||
  dy == -dx`, `isqrt` is the odd-subtraction floor sqrt, `swapbits` is
  the xor-swap (equal bits -> no change).
- makeplural is `objnam.c` 2864-3051 / makesingular 3065-3193, driven
  by `one_off[]` (2691-2716: child, knife->knives, staff->staves,
  mouse->mice, ...), `as_is[]` (2718-2733: boots, gloves, fish,
  sheep, ...) and `singplur_compound()` (2811-2843: " of ",
  " named ", " called ", " above", ...).  test_hacklib pins only
  `potion`/`knife`/`box`, because the port delegates the family to
  inflect; the objnam/readobjnam suites must re-derive the
  NetHack-specific entries when they come up.
