# Session log -- tests/test_mkobj.py

Ground truth read in full: `src/mkobj.c` (`mksobj` 1178-1259,
`mksobj_init` 868-1175, `mkobj` 269-301, `mkbox_cnts` 303-384,
`bless`/`unbless`/`curse`/`uncurse`/`blessorcurse`/`bcsign`
1758-1875, `weight` 1902-1991, `mkgold` 2017-2035, `mkcorpstat`
2081-2133, `place_object` 2319-2381, `add_to_container` 2690-2710),
`src/do.c` (`obj_no_longer_held` 890-920, `drop`/`dropx`/`dropz`
713-843, `canletgo` 664-711), `src/dothrow.c` (`throw_obj` 100-275,
`throwit` 1509-1904, `breaktest` 2640-2667), `src/invent.c`
(`mergable` 4431-4490, `merged` 814-856, `g_at` 1613-1623),
`src/hack.c` (`money_cnt` 4514-4522), `src/shk.c`
(`delete_contents` 1188-1196), `src/zap.c` (`obj_resists` 1472-1487),
`include/hack.h` (CORPSTAT_* 1204-1216), `include/obj.h`
(`Is_container`/`Has_contents` 334-344), `include/objects.h`
(WEAPON macro 114-119, strange object 78-80, GENERIC 86, worm tooth /
crysknife 228-233, corpse/egg 1050-1054, statue 1620-1622),
`include/rm.h` (`IS_SOFT` 140).

## Verified correct as-is (no change)

* the two weight() paths the suite pins: a stack is `wt * quan`
  (mkobj.c 1990), coins are `max((quan + 50) / 100, 1)` (1981-1984), so
  250 gp weigh 3 and 1 gp weighs 1.
* a container weighs `wt + sum(weight(contents))` (1926-1970);
  `add_to_container` deliberately does NOT update the container's owt
  (its own caveat at 2686-2688), and `weight()` recomputes from `cobj`
  every time, so the test's "add then re-weigh" is the C model.
* `mkgold`: an existing pile at the square is grown and returned, not
  replaced (`gold = g_at(x, y); gold->quan += amount;` 2020-2034);
  `gold_at` is C's `g_at` (invent.c 1613-1623), including the
  COIN_CLASS-only scan of the pile.
* `bcsign` = `!!blessed - !!cursed` (1871-1875); `bless`/`curse` clear
  the other bit (1759-1834) and both return early for COIN_CLASS;
  `blessorcurse` returns before any draw when the object is already
  marked (1858-1859) and never sets both bits.
* `rnd_class(first, last)` (objnam.c 5437-5453) can only answer inside
  `[first, last]` (prob-weighted walk, uniform `rn1` when every oc_prob
  is 0, and `first` itself when `first == last`), so the GEM
  `lo .. lo + 4` bound holds.
* `mkobj(POTION_CLASS)` can only return a POTION_CLASS object
  (285-300).
* the whole `obj_no_longer_held` block: call sites (place_object 2345,
  add_to_container 2698, throwit 1864 before place_object 1880, stackobj
  1894 after), the `!oerodeproof || !rn2(10)` die (911), the
  `oerodeproof = 0` write (916), the "one die for the whole stack"
  comment (907-909), the recursion into `cobj` (897-902) and the
  `OBJ_INVENT`/`OBJ_MINVENT` exemption (2697) with the
  container-in-container consequence (`where == OBJ_CONTAINED`).
* `mkbox_cnts`'s `n = rn2(n + 1)` (338) really does allow an empty
  chest, and children are always real objects with quan >= 1.
* `fill_ordinary_room` really is the source of a generated level's
  floor objects: gold `!rn2(3)` (986-987), statue `!rn2(20)` with
  `CORPSTAT_INIT` (1003-1006), random object `!rn2(3)` plus its
  `while (!rn2(5))` extras (1158-1169).

## Changes made

1. `test_mksobj_makes_every_object_in_the_table` -- docstring now says
   this is a *port* smoke test: C's `mksobj_init()` switches on the
   class and has no `ILLOBJ_CLASS` case, so `mksobj()` there panics on
   the two ILLOBJ_CLASS table slots (otyp 0 "strange object", otyp 1
   `GENERIC_ILLOBJ`).  Only `init = FALSE` makes
   `mksobj(STRANGE_OBJECT)` harmless.
2. `test_a_corpse_weighs_what_the_species_weighs` -- the row guard
   compared `corpsenm` with **NUM_OBJECTS** (the object table!) and
   silently skipped the assertion whenever the guard fell through.
   Now `0 <= corpsenm < len(MONS)` and asserted unconditionally, with
   the 1972-1978 / 1257 citations.
3. `test_a_contained_item_is_not_on_the_floor_and_not_carried` --
   removed a `place_object()` before `add_to_container()`.  C panics
   there ("add_to_container: obj where=%d, not free", 2695-2696): the
   object must still be OBJ_FREE.  The test's point (the three
   where-states) does not need it.
4. `test_hero_gold_sums_the_carried_piles` -> renamed
   `test_hero_gold_reads_the_carried_pile`.  C has no summing routine:
   `money_cnt()` returns the quan of the FIRST COIN_CLASS object
   (hack.c 4514-4522).  A single pile is the only honest fixture,
   because coins of the same kind always merge (mergable, invent.c
   4443-4445), so a pack can never hold two.
5. `test_a_statue_may_be_placed_by_the_generator` -- the comment said
   `fill_ordinary_room` passes `CORPSTAT_NONE`; it passes
   **CORPSTAT_INIT** (0x08, mklev.c 1004-1006), which masks to 0 in
   `spe` because `SPE_VAL` is 0x07 (mkobj.c 2101).  Same effect,
   wrong flag.
6. `test_a_thrown_crysknife_lands_as_a_worm_tooth` -- the "# re-stamped"
   comment on `owt` was wrong: `obj_no_longer_held` writes `otyp` and
   `oerodeproof` only and never re-weighs.  The assertion only holds
   because worm tooth and crysknife both weigh 20 (objects.h 228-233);
   the test now pins that equality explicitly.  Also reworded "the
   whole path draws nothing": the *reversion* draws nothing, but C's
   landing code would still run `breaktest()` -> `obj_resists()` on a
   non-soft square (dothrow.c 1836, zap.c 1483) and draw one rn2(100);
   the port does not model object breaking.
7. `test_a_proofed_stack_rolls_once_for_the_whole_stack` -- the `owt`
   assertion now compares against the CRYSKNIFE row (the value C
   actually leaves behind) with a comment.
8. `test_the_reverted_knife_merges_with_a_worm_tooth_pile` -- "mergable
   compares the name" was wrong: it requires `obj->otyp ==
   otmp->otyp` (invent.c 4439), i.e. it is the otyp retype that makes
   the merge possible.
9. Documentation-only additions: `test_the_class_tag_follows_the_otyp`
   (C files corpse/egg under FOOD_CLASS and statue under ROCK_CLASS --
   `otype` is the port's finer tag), `test_a_stack_weighs...` (1990),
   `test_mkgold_with_no_amount_rolls_one` (the real `mul` formula,
   minimum pile 2), `_blade` (owt note).

flake8 (E501 ignored) and black: clean.

## Reusable facts for later files

* `mksobj()` sets `quan = 1`, `oclass = objects[otyp].oc_class`,
  `where = OBJ_FREE`, `corpsenm = NON_PM`, then runs `mksobj_init`
  **only if `init`**, then a "regardless of init" switch that fixes
  corpse/statue/figurine corpsenm + gender `spe`, oil, leash, novel,
  and finally `otmp->owt = weight(otmp)` (1257) -- that last line is
  the single place a fresh object's weight is stamped.
* `mkcorpstat(objtype, mtmp, ptr, x, y, corpstatflags)`: `init =
  flags & CORPSTAT_INIT`; `(0,0)` means a random square via `rloco`;
  `otmp->spe = flags & CORPSTAT_SPE_VAL (7)` overwrites mksobj's gender
  roll; a non-NULL `ptr` overrides corpsenm **and** re-stamps owt
  (2124).  CORPSTAT_NONE 0 / FEMALE 1 / MALE 2 / NEUTER 3 /
  HISTORIC 4 / INIT 8 / BURIED 0x10 (hack.h 1205-1210);
  mksobj's statue gender is `is_neuter ? NEUTER : is_female ? FEMALE :
  is_male ? MALE : rn2(2) ? FEMALE : MALE` (1219-1222).
* `weight()` (1902-1991), in order: quan < 1 -> 0 + impossible;
  globby -> stored owt; container or statue -> `wt + cwt` (a statue of
  a real monster instead weighs `3*cwt/2`, floored at
  `(2*msize + 1) * 100`; BAG_OF_HOLDING scales cwt x2 / (x+3)/4 /
  (x+1)/2 by BUC); corpse -> `quan * cwt` (and `eaten_stat` if
  partly eaten); food with oeaten; coins `max((quan+50)/100, 1)`;
  HEAVY_IRON_BALL with owt != 0 -> owt; candelabrum -> + spe tallow
  candles; else `wt * quan` or `(quan + 1) >> 1`.
* `mkbox_cnts`: ICE_BOX 20, CHEST `olocked ? 7 : 5`, LARGE_BOX
  `olocked ? 5 : 3`, SACK/OILSKIN_SACK 0 while `moves <= 1 &&
  !in_mklev` else 1, BAG_OF_HOLDING 1, then `n = rn2(n + 1)`.  Coins
  in a box are `rnd(depth + 2) * rnd(75)`; a ROCK is retyped through
  `rnd_class(DILITHIUM_CRYSTAL, LOADSTONE)`; a mbag in a bag of holding
  becomes a SACK, a wand of cancellation becomes a random attack wand.
  `mksobj_init` locks a CHEST/LARGE_BOX 1 time in 5 and traps it 9
  times in 10 (1010-1014).
* `place_object` panics unless `where == OBJ_FREE`, calls
  `obj_no_longer_held` **before** inserting, puts non-boulders *under*
  the last consecutive boulder (otherwise at the head of the pile),
  and never re-weighs.
* `add_to_container` panics unless the object is OBJ_FREE, runs the
  held check only when the container is not OBJ_INVENT/OBJ_MINVENT,
  then tries `merged()` against every existing child (returning the
  survivor) before pushing the object on `cobj`.
* `delete_contents` (shk.c) extracts and `obfree`s each child, so a
  container's loot really leaves the world.
* `money_cnt` = first COIN_CLASS quan; `g_at` = first COIN_CLASS in a
  pile; coins never fail `mergable`.
* worm tooth and crysknife are both weight 20, cost 2 / 100
  (objects.h 228-233) -- so `obj_no_longer_held`'s failure to re-weigh
  is invisible in practice.
