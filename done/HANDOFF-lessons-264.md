# Wave 264 lesson block (archived by Wave 265's compaction)

**Wave 264 (the poisoned-throw pin) lessons**

- **The draw order inside thitmonst's hit arm is C's line order**:
  hmon (the weapon die + the poison cluster) -> exercise(A_DEX)
  (C 2267) -> should_mulch_missile (C 2278).  A pin draft that
  budgeted the mulch draw before the exercise draw gets an IndexError
  AT THE MULCH SITE -- read the traceback's last frame (the standing
  Wave-241 note) and re-count C's draws from the source.
- **A thrown poisoned arrow WITH its launcher wielded takes the
  MELEE path's dmgval** (uhitm.c 1069-1092's dispatch: the ranged
  1d2 arm is for non-weapons / thrown WITHOUT the launcher) -- the
  measured rnd(6) (the arrow's wsdam) is the proof, not a 1d2.
- **The Tracer rng pays for itself again**: one run gave the exact
  draw order (and exposed the exercise/mulch swap) with zero
  callee-reading.  The scratch file goes to `.trash` after.
- **A branch-order swap of two arms that read the SAME draws is
  MASKED BY DESIGN** (the poison bonus-vs-deadly arm swap) -- record
  it as a fact; the polarity inversion (`elif not _rn2(rng, 10)`) is
  the mutation that IS catchable, and both pins caught it.

**Wave 264's wave summary** (the full block) lives in CHANGES.md --
read it if a future wave needs the poisoned-throw pin's shape.