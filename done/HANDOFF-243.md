# HANDOFF archive -- Wave 243 (the dren arm / mhitm_ad_dren)

Archived by Wave 244 (the stoning arm / do_stone_u / the Stoned
state).  The wave is DONE and verified -- read CHANGES.md for the
per-wave detail.

## Status (Wave 243)

`core/adarms.py`: `_ad_dren` (uhitm.c 2417-2442, the *mhitm* half)
+ its helper `_xdrainenergym` (mhitm.c 1459-1470) + the `AD_DREN`
dispatch entry.  C's order: `negated = mhitm_mgc_atk_negated(magr,
mdef, FALSE)` (2422 -- the negation `rn2(10)` is ALWAYS spent); then
`!negated && !rn2(4)` (2437 -- the gate roll is SPENT ONLY when the
attacker is NOT negated: C evaluates left to right and short-circuits,
UNLIKE the slim arm's always-spent gate); the gate runs
`xdrainenergym(mdef, gv.vis && canspotmon(mdef) && aatyp != AT_ENGL)`
(2438-2439).  The helper: while `mspec_used < 20` (the drain limit,
1463) and the defender carries a magic or breath attack
(`attacktype(pd, AT_MAGC) || attacktype(pd, AT_BREA)`, 1464-1465),
`mspec_used += d(2, 2)` (1466) and (when `givemsg`) the "<mon> seems
lethargic." line (1468, the port's `can_see` stand-in for C's
`gv.vis && canspotmon`).  The damage is ALWAYS zeroed (2440, even when
the drain fails or the attacker is negated).  C's uhitm (2424-2428) /
mhitu (2429-2434) halves stay the standing `hero-weapon` row; the
helper's Pw / spellbook side is the hero `energy` system (also
standing).  ONE `mhitm-ad` row CLOSED (the dren row in `core/uhitm.py`);
NO rows opened: ledger 1733 -> 1732 rows / 416 tokens stand.  6 new
pins; FIVE mutation gates run, ALL caught.  Suite 4882 passed, 64
skipped; mypy / flake8 / black clean.

## Lessons (Wave 243)

- **The dren gate roll is SPENT ONLY when the attacker is NOT
  negated** (C 2437's `!negated && !rn2(4)` -- C evaluates left to
  right and short-circuits, UNLIKE the slim arm's always-spent gate):
  the negated-attacker pin budgets an EMPTY `SeqRng` (the negation
  `rn2(10)` is the only draw; the `rn2(4)` is never drawn) and the
  mutation check (spending the roll always) is caught by that pin.
  Read the C arm's short-circuit order before budgeting the draws --
  the two arms (slim 3579 / dren 2437) have OPPOSITE gate-roll
  semantics.
- **A `d(2, 2)` dice budget needs 1-BASED presets**: `conftest.SeqRng`
  returns presets VERBATIM, so `SeqRng(9, 0, 0, 0)` feeds `_dice(rng,
  2, 2)` two presets of 0 -> the sum is 0, not 2.  Write `SeqRng(9, 0,
  1, 1)` (the two die presets are 1..2).  The house rule "a 1-based
  caller is fed the 1-based value" applies to EVERY dice roll, not
  just `rnd(n)`.
- **`xdrainenergym`'s gate is the DEFENDER's attack table, not the
  attacker's** (C 1464-1465: `attacktype(mon->data, AT_MAGC) ||
  attacktype(mon->data, AT_BREA)` -- the monster being drained must
  carry a magic or breath attack): the fixture is a kobold shaman (an
  AT_MAGC defender), and the non-magic pin (an orc) proves the gate.
  The port's `attacktype` is `core.mondata.attacktype` (the row's
  mattk scan).
- **The drain limit is `mspec_used < 20`** (C 1463): a defender at the
  limit is NOT drained again (the `d(2, 2)` draw is not spent) -- the
  limit pin budgets `SeqRng(9, 0)` (the negation, the gate) and the
  mutation check (limit 99) is caught.
- **The damage zeroing (C 2440) is UNCONDITIONAL**: it runs even when
  the drain fails, the defender is non-magic, the attacker is negated
  or the drain limit is hit -- all 6 pins assert `mhm.damage == 0` and
  the mutation check (dropping the zeroing) is caught by ALL of them.