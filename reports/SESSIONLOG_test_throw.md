# SESSIONLOG -- tests/test_throw.py

## Scope

`tests/test_throw.py` (25 tests) vs the C ground truth:

* `src/dothrow.c` read in the regions that matter: `throw_obj`
  **85-293** (refusal order, multishot, split, `freeinv`), `ok_to_throw`
  **295-313**, `throw_ok` **315-348**, `hitfloor` **603-647**,
  `toss_up` **1251-1425**, `throwing_weapon` **1428-1438**, `throwit`
  **1509-1905** (range arithmetic 1614-1700, the landing 1836-1904),
  `omon_adj` **1967-2003**, `tmiss` **2005-2022**, `thitmonst`
  **2060-2362** (the to-hit 2092-2250 and the hit/miss arms);
* `src/do.c` `canletgo` **663-710** (both refusal texts);
* `src/zap.c` `bhit` **3841-4153** (where a missile stops), `exclam`
  /`hit`/`miss` **3560-3590**;
* `src/weapon.c` `hitval` **149-187**, `dmgval` **211-356**,
  `weapon_descr` **86-142**, `weapon_type` **1517-1529**,
  `weapon_hit_bonus` **1545-1615**;
* `src/uhitm.c` `hmon_hitmon_weapon[_ranged/_melee]` **884-1092**,
  `hmon_hitmon_msg_hit` **1636-1660**;
* `src/mthrowu.c` `thitu` **72-125** and the monster-throw caller
  **695-742**; `src/worn.c` `find_mac` **716-736**;
* `include/objects.h` DAGGER **200-202**, leather armor **595-597**,
  boulder/heavy iron ball **1617-1627**; `include/monsters.h` goblin
  **727-733**; `include/hack.h` `ARM_BONUS` **1543-1545**;
  `include/rm.h` `ZAP_POS` **127**; `include/mondata.h` `bigmonst`
  **12**; `include/monflag.h` `MZ_*` **179-180**;
  `src/rnd.c` `RND`/`rn2`/`rnd` **60-64, 93-107, 153-165**;
  `src/u_init.c` `Skill_A` **257-258**.

The to-hit arithmetic the suite centres on is **right**: 17 for the
one-square sleeping-goblin fixture, `rnd(20)` inclusive, and the
leather-armour shift 17 -> 15.  What needed fixing was one wrong
number, one *vacuous* range assertion, one message that C does not
say, two tests whose docstrings had the merge direction backwards, and
a handful of C citations (wrong function, wrong file, imprecise
"no draw" claims).

## Corrections made

* **module docstring** -- (a) `thitu` does not read `bigmonst`; the
  `bigmonst(gy.youmonst.data)` point is in `m_throw`'s hit-value
  computation (mthrowu.c 735) and is only *input* to `thitu`
  (`rnd(20)` compared against `u.uac + tlev`, 106).  (b) new section
  listing the two strings the suite pins that are the PORT's:
  "You throw the dagger." (a single throw is silent in C -- the count
  line at 243-248 needs `multishot > 1 || shotlimit > 0`) and
  "The dagger hits the Goblin for 3 damage." (C's `hit(...,
  exclam(dmg))` carries no number and uses "." for dmg <= 4).
* `test_dmgval_reads_the_heros_permonst_type` -- the comment said the
  goblin changes "the size bonus"; both rows are BELOW `MZ_LARGE`
  (human is `MZ_HUMAN == MZ_MEDIUM`, goblin `MZ_SMALL`), so the two
  calls take the *same* `oc_wsdam` arm.  Only a LARGE defender would
  switch to `oc_wldam`.
* `test_the_range_shrinks_with_the_objects_weight` -- the boulder line
  now says what C does with the number: `range = urange - owt / 40`
  computes 1 for a boulder and `throwit` then OVERRIDES it with
  `range = 20` (1662-1663); a non-rock-thrower never gets that far
  (127-132).  Replaced the made-up ball weight 200 with the table's
  **480**, so the /100 arm pins 6 - 4 = 2 and the /40 arm 6 - 12 -> 1.
* `test_an_unstamped_weight_would_be_an_infinite_range` **renamed**
  `..._would_give_the_full_strength_range`: `owt == 0` does not give an
  infinite range, it gives `urange` (6 here) because the subtraction is
  all the weight does.
* `test_the_by_hand_arrow_halves_the_range_and_says_so` -- the
  assertion was **vacuous**: with the wall at (10, 4) *both* a halved
  (3) and a full (6) flight stop on (9, 4), because `bhit` backs off one
  square from a non-`ZAP_POS` tile (zap.c 4090-4093).  Map widened to
  16, wall moved to x = 13, so the halved arrow lands on (9, 4) and an
  unhalved one on (12, 4).  Docstring now also derives the message
  (`an(skill_name(weapon_type(obj)))` = "a bow", `weapon_descr(arrow)`
  = "arrow").
* `test_a_miss_lands_on_the_target_and_wakes_it` -- **wrong to-hit
  number**: this goblin is at (8, 4), i.e. `distmin == 2`, so the
  distance term is `3 - 2` and the total is **16**, not the fixture's
  17.  Added C's `tmiss` citation for the 1/3 wake.
* `test_the_landing_merges_into_a_floor_pile` -- the docstring had the
  merge backwards ("a floor pile absorbs the missile").  `throwit` ends
  `place_object(obj, bhitpos); stackobj(obj);` and `stackobj` passes
  the newcomer FIRST, so the **missile** is the survivor and the pile's
  o_id is the one that goes.
* `test_the_dz_landings_are_the_throwers_own_square` -- "with C's own
  line, no draw, no damage" was two-thirds wrong for the UP arm:
  `toss_up` is reached through `rn2(5) && !Underwater` (1591) and then
  does `dmgval` damage to the hero (1349-1423).  Down IS draw-free C
  (`hitfloor` for a non-`breaktest` object).  Both are now labelled.
* `test_ok_to_throw_reads_the_heros_type` -- **assertion changed**:
  C is `You_cant("throw or shoot without hands.")` (305-307) and
  `You_cant` is literally `"You can't "` (pline.c 402-411), so the
  message is "You can't throw or shoot without hands.", not "You
  cannot ...".  (`test_stairs.py` already pins the same "can't" for
  `You_cant("go up here.")`.)  The notake arm above it is a plain
  `You(...)`: "You are physically incapable of throwing or shooting
  anything."
* `_basic_skill` -- precise citation: P_BASIC for a dagger comes from
  the role skill tables (`Skill_A` = archeologist, u_init.c 257-258);
  `weapon_hit_bonus` scores P_BASIC 0 and **both** P_UNSKILLED and
  P_ISRESTRICTED -4 (weapon.c 1564-1570).
* `test_the_volley_name_carries_the_ordinal` -- the gate is
  `m_shot.n > 1 && m_shot.o == obj->otyp` (a volley AND the same row),
  with `ordin()` of the current index.
* `test_the_refusals_run_in_c_order...` -- added the turn-cost
  asymmetry C really has: canletgo and the self check `res =
  ECMD_OK` (119, 135), the too-heavy arm `res = ECMD_TIME` (130).
* `test_a_forced_hit_emits_the_tables_wsdam` -- named C's die
  (`rnd(oc_wsdam)` = rnd(4), 1..4, `+ spe` 0) and replaced the vague
  "apply_damage does not [wake]" with the real reason: `hmon_hitmon`
  clears `msleeping` only for CREAM_PIE / BLINDING_VENOM (uhitm.c
  1265-1267), so an ordinary weapon hit leaves the target asleep.
* `test_a_stack_splits_and_one_flies` -- added that C's multishot block
  is entered for ANY `quan > 1` and spends an `rnd()` on `rnd(1)`
  even when the volley comes out one, so the empty SeqRng there is a
  PORT fact.
* `test_omon_adj_reads_the_target_and_the_object` -- docstring now
  names C's fields: `!mon->mcanmove || !mon->data->mmove` (1980) and
  the un-freeze gate `mon_notices && mon->data->mmove && !rn2(10)`
  clearing `mcanmove` + `mfrozen` (1982-1985).  The port's single
  `Monster.stuck` counter is its spelling of that pair.

## Verified correct (no change)

* the thrown to-hit formula and its numbers: `-1 + Luck + find_mac
  + uhitinc + ulevel` (2092-2093), the dex ladder (`>= 14` adds
  `dex - 14`, 2094-2101), `disttmp = 3 - distmin` clamped at -4
  (2107-2110), `omon_adj` (2130), the orc/elf bonus (2131-2133), then
  the weapon arm's `throwing_weapon(obj) -> +2` (2242) and
  `weapon_hit_bonus` (2248).  The fixture's total really is 17 and
  `if (tmp >= dieroll)` (2251) really is `rnd(20) <= tmp`.
* `find_mac`'s gear half: `base -= ARM_BONUS(obj)` over worn items
  (worn.c 723-731), `ARM_BONUS = a_ac + spe - min(erosion, a_ac)`
  (hack.h 1543-1545); leather armor's `a_ac` is `10 - 8 = 2`
  (objects.h 595-597), so 17 -> 15 and the 15/16 pair is the boundary.
* the dagger's numbers: weight 10, `oc_wsdam` 4, `oc_hitbon` 2
  (objects.h 200-202); `throwing_weapon` is true for it (is_blade,
  not a sword, `oc_dir & PIERCE`, dothrow.c 1434-1435).
* `throw_ok`'s ladder and order (322, 325, 330, 333, 336, 341, 344).
* `mshot_xname`'s "the 2nd arrow" and the bare xname otherwise.
* the three refusal texts ("You cannot throw something you are
  wearing." / "... welded to your hand." / "You cannot throw an object
  at yourself.") and "It's too heavy." -- all exact, including the
  too-heavy-before-self order (127 < 133).
* "The dagger misses the Goblin." and "The dagger hits the floor." and
  "The rock hits the ceiling, then falls back on top of your head."
* the wall-vs-sink asymmetry: `!ZAP_POS(typ) || closed_door` backs off
  one square (4090-4093) while a sink / water wall / iron bar breaks
  *after* the step, so the object lands ON it (3909-3912, 4106-4107).
* `omon_adj`'s object arms (ball `obj != uball` +2, boulder +6,
  otherwise `hitval` for weapon/weptool/gem) and the `(bonus, events)`
  shape of the port's return.

## Reusable facts

* **the thrown to-hit is INCLUSIVE, the melee one is not.**
  `thitmonst` hits on `if (tmp >= dieroll)` (dothrow.c 2251, also 2293
  and 2307) where `dieroll = rnd(20)` (2208), while `uhitm.c` hits on
  `rnd(20) < tmp` (780-781).  A threshold of 17 therefore means "17
  hits, 18 misses" for a throw and "16 hits, 17 misses" in melee.
* **a missile's landing is `place_object` + `stackobj(obj)`** (1880,
  1894) -- so on a square that already has a pile the *thrown object*
  survives and the pile is freed (the `merged()` first-argument rule
  from `SESSIONLOG_test_stacking.md`).
* **ammo thrown without its launcher is weak twice over**: the range
  halves (`range /= 2`, 1644) *and* the hit is `tmp -= 4` (2218-2219)
  and the damage is `rnd(2)` rather than `dmgval`
  (`hmon_hitmon_weapon_ranged`, uhitm.c 884-895).
* `urange` is `ACURRSTR / 2` (1618) -- crossbows use a flat 18/2 -- and
  the later overrides are `BOULDER -> 20`, Mjollnir `(range+1)/2`,
  `Underwater -> 1`, ammo+launcher `range++` (BOLT_LIM for a crossbow).
* **`rn2(1)` and `rnd(1)` DO consume a random number in this tree**:
  `RND(x)` is `isaac64_next_uint64(...) % x` with no shortcut for
  x == 1 (rnd.c 60-64), and `rnd` is `RND(x) + 1` (155-165).  So a
  "this path draws nothing" claim needs the *callers* checked, not just
  the die sizes -- `throw_obj`'s multishot block draws on every
  `quan > 1` throw.
* C's thrown-hit line is `hit(mshot_xname(obj), mon, exclam(dmg))`
  (uhitm.c 1646-1647) -> "The dagger hits the goblin" with `.` up to
  damage 4; the missile miss line is `miss(missile, mon)` (zap.c
  3584-3590).  Neither carries a number.
* a weapon hit does **not** wake a sleeping monster: the only
  `msleeping = 0` inside `hmon_hitmon` is the cream pie / blinding
  venom arm (uhitm.c 1265-1267).  A miss does, 1 time in 3
  (`tmiss` 2020-2021).
