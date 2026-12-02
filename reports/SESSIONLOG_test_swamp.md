# SESSIONLOG -- tests/test_swamp.py

## Scope

`tests/test_swamp.py` (6 tests) vs the C ground truth:

* `src/mkroom.c` `mkswamp()` **529-574** (read in full -- it is 45 lines),
  `nexttodoor()` **632-647**, `has_dnstairs()` 649-660 / `has_upstairs()`
  662-673 (read, not exercised here);
* the end-of-level counterpart `src/sp_lev.c` `fill_special_room()`
  **2731-2805** (read in full -- the SWAMP fact lives in its two
  switches, not in mkroom.c);
* `src/makemon.c` `rndmonst` / the NULL-`mdat` arm (1217-1232, 1650-1732)
  for the `mkclass()`-returned-NULL consequence;
* `include/monsters.h` for the two class runs: `S_FUNGUS` (lichen, brown
  / yellow / green / red mold, shrieker, violet fungus -- 1614-1680) and
  `S_EEL` (jellyfish, piranha, shark, giant eel, electric eel, kraken --
  3205-3251).

No assertion was *numerically* wrong this time either, but the module
docstring under-described three rules (the trap half of the square
filter, the "five attempts" wording was right but the door guard was
weaker than C's, and the eel count is level-wide), one test *name* made
a claim C does not make ("stays walkable" -- a pool is not walkable),
the exact pool count was never pinned (so a port applying only half the
gate would still pass), and the whole `rtype != OROOM` refusal arm was
untested.

## Corrections made (wrong / too-weak docstrings, names, assertions)

* **module docstring** rewritten around C's own order.  Added: the
  attempt loop's four-part refusal (`hx < 0 || rtype != OROOM ||
  has_upstairs || has_dnstairs`, 539-541); the **trap** half of the
  square filter (`!OBJ_AT && !MON_AT && !t_at && !nexttodoor`,
  552-553) which the old text listed as "OBJ/MON/door" only; the fact
  that `nexttodoor` is the 3x3 box *including the square itself* and
  counts a SDOOR (632-647); that the ODD sum is the wet one; that
  `eelct` is **level**-wide (one guaranteed eel per sweep, 557); the
  species odds from `rn2(5) ? GIANT_EEL : rn2(2) ? PIRANHA :
  ELECTRIC_EEL` (4/5, 1/10, 1/10, 559-563) and *why* the C comment
  rejects `mkclass(S_EEL, 0)` (that class also holds jellyfish, shark,
  kraken); the `mkclass(S_FUNGUS, 0) == NULL -> makemon(NULL)` quirk;
  and a separate **port notes** paragraph (C's `mkswamp(void)` takes no
  arguments; `mkswamp(world, map, [], [], rng, attempts)` is a port
  signature; `_mons()`'s `lev` filter is a port model because C keeps
  one monster list per level).
* `test_pools_land_only_on_checkerboard_squares_not_in_doorways` --
  **pinned the pool count**: the floor is 10x7 = 70 squares, i.e. 35
  odd / 35 even, and the only odd-sum square inside the door's 3x3 box
  is `(5, 4)` (5+4 = 9), so exactly **34** squares can become pools.
  That single number catches a port that applies the parity but not the
  door guard (35) or the guard but not the parity (0).  Also added a
  3x3 tile scan per pool square (no DOOR/SDOOR within one square), which
  restates the C guard without trusting the port's own `nexttodoor()`.
  Fixed the door comment: the door tile is untouched because it is on
  the **wall ring** (`ly-1`), outside the `lx..hx / ly..hy` box C scans,
  *and* because it is not `IS_ROOM` (549) -- the old "the pool ran past
  it" was neither reason.
* `test_pools_run_over_an_engraving` -- docstring now cites 554-556 and
  says what "run over" means: `del_engr_at` first, then `typ = POOL`.
* `test_eels_are_in_the_water` -- docstring now says eelct is
  level-wide and gives the species odds; **new assertion** that every
  eel's `mdata` is one of `MONS[PM_GIANT_EEL]`, `MONS[PM_PIRANHA]`,
  `MONS[PM_ELECTRIC_EEL]` (pins the "we might get kraken" comment;
  `core.monst` exports all three, as `test_monst.py` /
  `test_experience.py` already rely on).
* `test_fungus_are_on_the_dry_squares` -- docstring: the fungus arm is
  the **`else`** of the checkerboard, so it is only reached on EVEN-sum
  squares, and the square keeps its `IS_ROOM` terrain (a fountain or a
  stair square is `IS_ROOM` too).  New assertion `(x+y) % 2 == 0`.
* `test_the_swamp_is_stocked_inline_not_by_the_dispatcher` -- docstring
  now gives the **two independent** reasons, both verified in sp_lev.c:
  (a) `fill_special_room` returns at `rtype == OROOM || needfill ==
  FILL_NONE` (2746-2748) and mkswamp never writes `needfill`; (b) the
  `FILL_NORMAL` switch (2760-2777) has **no SWAMP case at all**, so even
  a FILL_NORMAL swamp would gain nothing -- SWAMP appears only in the
  trailing flag switch (`has_swamp = TRUE`, 2801-2803), which mkswamp
  has already done itself (572).  Added `len(w.actors)` before/after so
  "adds nothing" covers monsters and not only terrain.
* `test_the_room_stays_walkable_after_the_swamp` -- **renamed**
  `test_mkswamp_only_writes_pool_over_the_room_floor`.  A POOL is not
  walkable, so the old name asserted a C-falsehood; the real C rule is
  that the loop's only terrain write is `POOL` (556), so every floor-box
  square is still ROOM or POOL and the door on the wall ring is
  untouched.
* **new test** `test_a_non_ordinary_room_is_skipped_and_sets_no_flag` --
  the `rtype != OROOM` arm (539-541) plus the position of
  `flags.has_swamp = 1` *inside* the loop after the guard (572): a
  sweep that accepts no room floods nothing, sets no flag and leaves the
  refused room's type alone.  Built as a single ZOO room, so it is fully
  deterministic (no draw can rescue it).

## Reusable facts

* **FIVE ATTEMPTS, not five rooms** -- `rooms[rn2(svn.nroom)]` per
  iteration, so a room can be drawn twice (the repeat fails
  `rtype != OROOM`, being a SWAMP already).  "Up to five rooms" is the
  only correct summary.
* **`fill_special_room` has no stocking arm for SWAMP.**  The
  FILL_NORMAL switch handles VAULT (gold) and the `fill_zoo` family
  (COURT/ZOO/BEEHIVE/ANTHOLE/COCKNEST/LEPREHALL/MORGUE/BARRACKS) only;
  SWAMP/TEMPLE/Vault-flag/etc. live in the second, flag-only switch.
  So "a special room is stocked by fill_special_room" is false for the
  swamp in *both* senses.
* a `!rn2(4)` is 1-in-4 (not "3 of 4"), and `(sx + sy) % 2` is TRUE for
  the ODD sum -- the wet half.
* `mkclass(class, 0)` returning NULL (all rows genocided) flows into
  `makemon(NULL, x, y, flags)`, which makes a **random** monster, not
  nothing.  Worth remembering for every `makemon(mkclass(...))` site.
* `nexttodoor` accepts `IS_DOOR(typ) || typ == SDOOR` and includes
  dx = dy = 0 (already in KEY_DISCOVERIES; mkswamp is its only caller in
  this tree).
