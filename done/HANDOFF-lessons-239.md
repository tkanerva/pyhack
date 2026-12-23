# HANDOFF lessons -- Wave 239 (the mhitm status pair + the negation message)

**Wave 239 (the mhitm status pair + the negation message) lessons**

- **C's `mhitm_mgc_atk_negated(magr, mdef, verbosely)` is a MESSAGE
  switch too** (74-99): the mcan arm (83-84) returns TRUE with NO
  message; a real negation speaks "avoids harm." when `verbosely`
  ("You avoid harm." for the hero defender, else `gv.vis &&
  canseemon(mdef)`) and returns TRUE.  The port's helper now takes
  `verbosely=False, events=None`; the five ported mhitm call sites C
  passes TRUE at are plys 3466 / drli 2496 / fire 2589 / cold 2666 /
  elec 2724 (the mhitu-branch TRUE calls -- ench 3613 / were 4281 --
  are the unported hero halves, NOT a gap).  `_ad_stck` 3310 and
  `_ad_drst` 3126 pass FALSE -- leave them.
- **The verbosely pin needs a magic-negation defender**: `armpro` is
  `magic_negation(mdef)` = the max `oc2` (a_can) of the worn armour
  slots.  With no armour armpro is 0 and `rn2(10) >= 0` is always true,
  so negation NEVER happens (the roll is still spent).  The fixture:
  a `Item(otype=ObjectType.ARMOR, otyp=int(ObjType.CLOAK_OF_MAGIC_RESISTANCE),
  oclass=int(ObjClass.ARMOR), owornmask=int(W_ARMC))` in
  `mon.inventory` gives a_can 1 -> `rn2(10) < 3` negates (preset 0).
- **`_ad_tlpt`'s rloc draws**: after the negation `rn2(10)`, `rloc`
  spends `rn2(width-1)+1` then `rn2(height)` per candidate (the
  default `make_map()` is 12x8, so presets `0,0` land (1,0));
  `rloc_to` mutates `mon.pos` directly, so the following `can_see`
  reads the NEW square (with `_sight(w)` forcing every square
  IN_SIGHT the "suddenly disappears!" line cannot fire).
- **C's `tele_restrict` returns (bool, events) in the port** -- append
  its events (the "mysterious force" line) before returning; and keep
  C's SHORT-CIRCUIT order: `magr.mcan` and `mhm.damage >= mdef.hp` are
  checked BEFORE `tele_restrict` (so a lethal blow spends no draw).
- **`_ad_slow`'s `defended(mdef, AD_SLOW)` check comes AFTER the
  negation roll** (C 3657 then 3659) -- so the roll is spent even when
  the defended() gate would return; the port's row is the `resistances`
  token.
- **`mon_adjust_speed(-1)` speaks its own line** ("The goblin seems to
  be moving slower.", worn._monnam capitalises) and the arm adds "the
  goblin slows down." (adarms._monnam) -- a pin asserts BOTH; it is
  silent when the monster is stuck / asleep / out of sight or
  `mmove == 0`, and when the speed did not change.
- **A `defended()` / `resistances` test is `resists_*`'s sibling**: the
  deferred rows use the standing token and ONE row per deferred gate
  (Wave 238 did the same at 2613 / 2616).
