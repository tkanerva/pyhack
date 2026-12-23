# HANDOFF archive -- Wave 242 (the slime arm / mhitm_ad_slim)

Compacted out of HANDOFF.md by Wave 243.  The wave is DONE and
verified -- read CHANGES.md's Wave 242 entry for the per-wave detail.

## Status (Wave 242)

**Wave 242 (the `slim` arm / `mhitm_ad_slim`) LANDED AND VERIFIED.**
`core/adarms.py`: `_ad_slim` (uhitm.c 3525-3600, the *mhitm* half)
+ the `AD_SLIM` dispatch entry.  C's order: `negated =
mhitm_mgc_atk_negated(magr, mdef, FALSE)` (3530 -- the negation
`rn2(10)` is ALWAYS spent); then `!rn2(4) && !slimeproof(pd)`
(3579 -- the gate roll is spent EVEN on a slimeproof defender);
C's `munslime(mdef, FALSE)` is a no-op in the port (no slime
state), so the forced `newcham(mdef, &mons[PM_GREEN_SLIME],
ncflags)` runs -- C's `gv.vis && canseemon(mdef)` NC_SHOW_MSG flag
rides the port's `can_see`-of-the-defender stand-in (the named
`vision` row) -- then the WAITFORU clear (3587), the death re-reads
(3592-3595: impossible here but C tests the world after the change,
so the arm YIELDS through `_apply_now` first), M_ATTK_HIT (3588)
and the zeroed damage (3596 -- the transformation ABSORBS the blow,
like the poly arm's).  C's uhitm / mhitu halves stay the standing
`hero-weapon` row.  ONE `mhitm-ad` row CLOSED (the slim row in
`core/uhitm.py`); TWO rows OPENED in `core/adarms.py`'s docstring
(both standing tokens: `hero-weapon` for the mhitu half 3553-3574,
`vision` for the canseemon half 3583): ledger **1732 -> 1733 rows /
416 tokens stand** (7 `mhitm-ad` rows remain: dren / sgld / drin /
do_stone_u / dgst / sedu / ssex).  6 new pins; FIVE mutation gates
run, ALL caught.  Suite **4876 passed, 64 skipped**; mypy / flake8 /
black clean.

## Lessons (Wave 242)

- **The slime gate roll is spent BEFORE the slimeproof test** (C
  3579's `!rn2(4) && !slimeproof(pd)` -- C evaluates left to right,
  so the `rn2(4)` is drawn even on a slimeproof defender): the
  slimeproof pin budgets `SeqRng(9, 0)` (the negation, the gate) and
  the mutation check confirmed the pin catches a neutered gate.
- **A newcham refusal (the rider gate, C 5302-5304) is BEFORE
  newmonhp**: the rider pin budgets ONLY the negation + the gate
  (no HP roll) -- but the arm STILL zeroes the damage and sets
  M_ATTK_HIT (C 3588/3596 run unconditionally inside the `rn2(4)`
  gate; C's own `if (newcham(...)) pd = mdef->data;` only guards
  the name refresh).  A refusal is NOT a no-op.
- **The green-slime HP budget is `d(6,8)`, not `rnd(4)`**: the form
  is a level-6 row, so `adj_lev` on a depth-1 world keeps 6 and
  `newmonhp` rolls N*d8 -- six presets (all 0 -> the all-ones
  boost makes 7), then the fraction recompute keeps the defender's
  current hp ratio.  Read the FORM row's mlevel before budgeting
  (the Wave-241 lesson said `rnd(4)` because the kobold is level 0).
- **The port's `slimeproof` is the row test** (green slime /
  flaming / noncorporeal -- `mlet == S_GHOST`); a WRAITH is NOT
  slimeproof in the port (S_WRAITH, not S_GHOST) -- the flaming
  sphere is the immune fixture.  Check the predicate's actual test
  before picking the fixture (the first draft's wraith pin drew a
  phantom HP roll and failed).
- **C's `mhitm_ad_slim` mhitm half never touches `done`**: unlike
  the poly arm, C sets `mhm->hitflags` + `mhm->damage = 0` but
  leaves `done` FALSE -- the death re-reads (3592-3595) feed the
  CALLER's death handling, not a done flag.  The port matches.
- **`MONS[PM_NAMES.index("green slime")]` is the PM-anchor recipe**
  (the standing lesson): there is no exported PM_GREEN_SLIME
  constant; monmove's polyfood arm (1319) is the precedent.