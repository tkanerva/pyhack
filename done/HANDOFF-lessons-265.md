# Wave 265 lesson block (archived by Wave 266)

The Wave-265 status block is summarized in CHANGES.md (that wave is
DONE -- the nine REVIEW findings fixed + the 20-pin
`tests/test_swallow265_pins.py`).  The lessons that still bind:

- **`mattacku`'s hit differential reads the ROW's `mlevel`, NOT the
  fixture's `m_lev`** (the purple worm's row carries mlevel 15 ->
  tmp = 30, which no rnd(20) can beat).  A gate pin that wants a
  small differential must `replace(row, mlevel=0)` -- the `Monster.m_lev`
  keyword is read by the kill-XP formula, not by mattacku.  This cost
  three pin iterations; the Tracer would have shown it in one run.
- **C 847-848's short-circuit is a DRAW fact**: the `u.uswallow`
  disjunct skips `rnd(20+i)` ENTIRELY (the digest turn draws no gate
  die).  A port that draws the gate unconditionally shifts every
  swallowed-hero stream by one draw -- the pins' empty-stream
  tripwires caught it.
- **The engulfer shares the hero's square** (C 1310-1312), so
  `monnear` is TRUE at distmin 0: `mattacku`'s `range2` and
  `gulpum`'s engulf_target gate both need the shared-square disjunct
  (the C 811-813 / monnear stand-ins).  Without them the swallowed
  digest turn never reaches the AT_ENGL arm (range2 true) and the
  hero-as-engulfer gate refuses its own square.
- **A mutation check is only as good as its pin set**: the double-apply
  restoration was caught by FIVE pins across both arms + the driver;
  the petrify subject swap by ONE (the tail arm); the AD_DREN polarity
  by TWO (both polarities pinned).  Pin BOTH sides of every lottery.
- **The scratch-probe pattern still pays**: three throwaway
  `tests/test_zz_scratch_w265c.py` runs (Tracer-style monkeypatched
  `_rnd` / `_dice` prints + state dumps) located the mlevel read, the
  short-circuit and the shared-square gate without reading a single
  callee.  The scratch file goes to `.trash` after.
- **An empty grep result is a fact after ONE query** (the standing
  rule): the Wave-264 post-mortem's repeated-`is_undead` loop did NOT
  recur this session -- every grep was issued once and read.