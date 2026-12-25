# HANDOFF lesson block -- Wave 266 (archived by Wave 267)

**Wave 266 (the thrown-dagger pin) lessons**

- **The scratch-probe pattern paid again**: TWO throwaway runs
  (`tests/test_zz_scratch_w266{,b}.py`, the Wave-264 assert-message
  dump shape) measured both draw budgets (the throw: dieroll, weapon
  die, exercise -- the mulch arm draws NOTHING for a dagger; the
  melee swing: dieroll, weapon die, exercise, the maybe-flee rn2(25))
  before a single pin was written.  Both scratch files went to
  `.trash`.
- **A negative pin needs its OWN mutation check**: the +2 to-hit arm's
  removal (the `elif False and` neuter) is CAUGHT by the hit-line
  flip -- but the poison-gate conjunct's removal is MASKED and
  SEMANTICALLY EQUIVALENT (the `is_poisonable` band already
  excludes the dagger).  The house rule (record, do not chase) applies
  to MUTATIONS, not just gates.
- **The dagger's mulch arm is draw-free**: `should_mulch_missile`'s
  FALSE (a dagger is neither ammo nor missile, C 2038-2041) returns
  BEFORE the `rn2(chance)` -- a pin budget that assumes the mulch draw
  (as the arrow's did) is wrong for a dagger.  Read the callee's
  guard order before budgeting a throw pin.
- **A thrown non-ammo weapon routes to the MELEE damage arm** (the
  `hmon_hitmon_weapon` dispatch's ranged disjuncts are all
  ammo / weptool / polearm): dmgval reads the dagger's wsdam 1d4.
  The arrow pin's wielded-launcher arm bypassed this; the dagger pin
  proves it.

**The Wave 266 status (one line):** the thrown poisoned dagger never
poisons (C's gate needs `thrown == HMON_THROWN` AND
`is_ammo || is_missile`, uhitm.c 1048-1063 -- a dagger is neither)
plus the `throwing_weapon` +2 to-hit (dothrow.c 2242-2243, the dieroll
15 lands ON threshold 14 + 1); pinned in
`tests/test_daggerthrow266_pins.py` (2 pins, no code change, no
ledger change).  See CHANGES.md for the full entry.