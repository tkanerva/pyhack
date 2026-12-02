# Session log: `tests/test_rnd.py` (verified)

Verified against `src/rnd.c` -- `rnglist[]`/`enum { CORE, DISP }` 18-29,
`whichrng` 31-40, `init_isaac64` 42-58, `RND` 60-64,
`rn2_on_display_rng` 69-73, `rn2` 94-107, `rnl` 111-151, `rnd` 154-165,
`rnd_on_display_rng` 167-171, `d` 174-188, `rne` 191-210, `rnz` 213-229,
`shuffle_int_array` 298-310; plus `options.c` 7182-7183 (`init_random`
for both streams) and `mklev.c` 1583-1584 / 1595-1596 (`reseed_random`
inside `mklev`).  The port's `core/rnd.py` is a `partial-subset` of the
file (the index maps rn2 / rnl / rnd / d / rne / rnz only -- nothing for
`rn2_on_display_rng`, `rnd_on_display_rng`, `set_random`,
`shuffle_int_array`), so the suite cannot cover those and does not try.

Several assertions were re-derived by hand and the arithmetic checked:

`rnl` (adjustment = `Luck`, scaled to `(abs+1)/3*sgn` **only** when
`x <= 15` -- 123-140; `i = RND(x)` 142; then
`if (adjustment && rn2(37+abs(adjustment)))` 143 shifts and clamps at
145-148):

| test | luck, x | adjustment | draws | answer |
|---|---|---|---|---|
| `no_luck_is_plain_rn2` | 0, 10 | 0 | 5 (gate skipped) | 5 |
| `good_luck_shifts_down` | 6, 10 | 2 | 5, 1 | 3 |
| `bad_luck_shifts_up_and_clamps` | -6, 10 | -2 | 9, 1 | 11 -> 9 |
| ditto, second case | -1, 10 | 0 | 4 (gate skipped) | 4 |
| `gated_by_second_roll` | 6, 10 | 2 | 5, 0 | 5 (unchanged) |
| `small_x_scales_luck_by_third` | 13, 5 | 4 | 0, 1 | -4 -> 0 |

All of those were already right.  The file's old docstrings were checked
for the two traps the handoff listed and both are now spelled out:
`if (adjustment && ...)` means a **0 gate draw = no adjustment** (not a
rare escape), and the `x <= 15` scaling is *not* a max() -- `x > 15`
uses the raw `Luck`.

Changes made:

* module docstring rewritten around the C spans, and the three port
  conventions stated (rnl takes `luck` as an argument where C reads the
  global; C's bad args are `impossible()` + a replacement return under
  `NH_DEVEL_STATUS != NH_STATUS_RELEASED`; the two rng contexts are
  separate *state*).
* `Scripted` docstring now says the presets are returned verbatim (no
  `% x`) and that an exhausted script raises `IndexError`.
* new `_rnl(s, x, luck)` helper: calls `Rng.rnl` and then asserts the
  script was fully consumed, so each test now pins the **draw count**
  as well as the value (a port that skips the gate roll, or draws it
  when `adjustment == 0`, no longer passes silently).
* **new** `test_rnl_wide_range_uses_raw_luck` -- the arm the file never
  exercised.  Pins the boundary `x == 15` (divided, adjustment 2 ->
  5 becomes 3) vs `x == 16` (raw, adjustment 6 -> 5 becomes -1 -> 0),
  and two values only the raw arm can produce: luck 20 with x 20
  answers 0 (a dividing port would answer 3) and luck -20 answers 19
  (a dividing port would answer 9).
* `test_rne_capped_at_five_for_low_level`: the comment quoted
  `max(5, 30//3)`; C's line is `utmp = (u.ulevel < 15) ? 5 : u.ulevel
  / 3` (196).  The script was shortened from 7 zeros to the 4 that
  actually get drawn (tmp 1 -> 5), with a comment saying why.
* **new** `test_rne_cap_lifts_at_ulevel_18`: the ternary's two arms
  coincide at 15..17 (15/3 == 5), so 18 is the first level with a cap
  above 5 (`rn2(4)` draws -> 6).  A port hard-coding 5 fails here.
* `test_rnz_scales_by_factor_near_one` renamed to
  `test_rnz_arms_are_asymmetric` and given a third case: with
  `tmp = 1999`, `rn2(2)` truthy gives `700*1999/1000 = 1399` while a
  falsy draw gives `700*1000/1999 = 350`.  Only `tmp == 1000` makes x a
  fixed point, so "scales by a factor near one" was the wrong framing.
  Each case also pins the draw order (`rn2(1000)`, `rne`, `rn2(2)`) via
  the leftover check.
* `test_real_rng_rejects_bad_args`: docstring now cites the C
  replacement values (0 / 1 / 1) and the guard `x == 0 && n != 0`; added
  `d(0, 5) == 0` next to `d(0, 0) == 0`.
* `test_real_rng_ranges_and_determinism` docstring cites the three
  documented ranges (93, 153, 173).
* `test_display_stream_is_separate_and_deterministic` docstring cites
  `rnglist[CORE]`/`rnglist[DISP]` and the two `init_random` calls; the
  final "must not be identical" assertion is now labelled as a *port*
  requirement (C gets it from two independent `sys_random_seed()`
  values, the port derives both streams from one seed).

Left unchanged (all correct against C): the whole `Real Rng` structural
set -- 500-draw determinism + `0 <= rn2(20) < 20`, `1 <= rnd(6) <= 6`,
`3 <= d(3,6) <= 18`, the shuffle/choice/randint duck-type checks, and
the display-stream determinism/independence pair.

Reusable facts:

* `rnl`'s scaling table (rnd.c 120-131): 11..13 -> 4, 8..10 -> 3,
  5..7 -> 2, 2..4 -> 1, -1..1 -> 0, -4..-2 -> -1, -7..-5 -> -2.
  The gate is `rn2(37 + abs(adjustment))`, so a *larger* |adjustment|
  makes the shift slightly less likely, and a 0 draw means "keep the
  raw roll".
* `rne`'s utmp is `(u.ulevel < 15) ? 5 : u.ulevel / 3` (196) and the
  loop is `while (tmp < utmp && !rn2(x)) tmp++` (198-199) -- the return
  is in 1..utmp and costs exactly `result - 1` draws.
* `rnz` multiplies tmp by `rne(4)`, so its factor spans 1..(1999*5)/1000.
  The two arms are `x*tmp/1000` (rn2(2) truthy) and `x*1000/tmp`.
* `d(n, x)` = `tmp = n; while (n--) tmp += RND(x);` -- n is the base and
  is consumed by the loop, so the answer is in `n..n*x` and `n == 0`
  returns 0 with zero draws.
* `rnd(x)` is `RND(x) + 1`, and `rnd_on_display_rng(x)` is
  `rn2_on_display_rng(x) + 1` (167-171) -- the display counterpart of
  `rnd`, which the port does not expose.
* `shuffle_int_array` (298-310) is C's own Fisher-Yates over an int
  array: `for (i = count-1; i > 0; i--) { iswap = rn2(i+1); if (iswap
  == i) continue; swap; }` -- note the early `continue` when the draw
  picks the same index, i.e. the swap is skipped but the draw still
  happens.
