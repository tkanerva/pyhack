# HANDOFF lessons -- Wave 250 (the swallow system / the gulpum generator)

Archived from HANDOFF.md §4 at Wave 252's compaction (the wave is DONE
and verified -- read CHANGES.md for the per-wave detail).

**Wave 250 (the swallow system / the gulpum generator) lessons**

- **A polymorphed hero's `exercise()` draws NOTHING** (attrib.py's
  `is_polymorphed and i != A_WIS` early return): every pin budget for
  a poly'd hero drops the exercise die.  The budget rule: d20 ->
  entry die -> the arm draws ONLY.
- **`newuhs` short-circuits its faint roll when `uhs <= WEAK`** (the
  `int(you(mon).uhs) <= int(HungerState.WEAK) or ...` disjunct): a
  hero already at WEAK / FAINTING faints DRAW-FREE.  Budget the
  faint roll ONLY for a hero whose `uhs` starts above WEAK.
- **The damage rides the INTENT, never a direct `apply_damage` +
  yield**: `apply_damage` RETURNS a `DamageEvent`; yielding that
  returned event through `_apply_now` makes the driver's
  `process_events` pump re-apply it (the hit lands TWICE).  The
  `_ad_curs` / `_ad_tlpt` idiom: append a fresh `DamageEvent` to the
  scratch batch and `yield from _apply_now(events)`.
- **C's `engulf_target` size gate refuses a defender SMALLER than
  the non-whirly aggressor** (mhitm.c 815-817:
  `pd->msize >= MZ_HUGE || (pa->msize < pd->msize && !whirly)`) --
  the pins must pair an EQUAL-or-LARGER target with the hero form
  (the purple worm's MZ_GIGANTIC refuses every human-sized prey; the
  orc-sized hero + orc-sized target is the pin shape).
- **The purple worm's only AT_ENGL attack is AD_DGST**
  (monst_data.py:115): `attacktype_fordmg(..., AT_ENGL, AD_ANY)`
  always picks it -- the AD_PHYS / ACID / ... pins hand-build the
  attack table (`replace(row, mattk=(Attack(...),))`).
- **The orc's corpse lottery is `rn2(3)`** (geno 608 & G_FREQ 7 = 0
  -> tmp = 2 + 1 + 0): preset 0 -> a corpse drops; preset 1 -> no
  corpse.  The nutrition delta is `(cnutrit + 1) // 2` (the orc's
  cnutrit is 150 -> +75).
- **The zombie / mummy sickness tail's `rn2(5)` fires on NON-ZERO**
  (C's truthiness): the pin's preset must be >= 1, and the
  `rnd(8)` damage is the SeqRng preset VERBATIM (the stand-in pops).
- **The hero-kill path has NO grow_up draws** (the unconditional
  grow_up tail is `_mdamagem`'s -- monster-vs-monster only); the
  hero's forced kill (`xkilled`) does not run it.
- **The shade / failed_grab break arms RETURN** (C's `break` at
  uhitm.c 5794 exits hitum): the message IS the whole attack -- the
  weapon pipeline must NOT run after them.

