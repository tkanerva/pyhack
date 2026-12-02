# Session log: `tests/test_monst.py` (verified)

Ground truth read: `include/monsters.h` (the whole `MON()` row list, plus
every `#if 0` / `#ifdef` block: 6-16, 311-321, 367-377, 1365-1375,
1466-1482, 1815-1825, 2301-2312, 2870-2882, 3176-3186, 3491-3514,
3657-3668, 3800-3810, 3922-3925, and the rows 89-95, 126-133, 155-166,
178-186, 333-336, 591-614, 640-648, 727-733, 1269-1275, 1432-1443,
1518-1528, 1551-1565, 1583-1591, 1660-1667, 2167-2175, 2225-2232,
2281-2300, 2495-2505, 2553-2561, 2772-2780, 2807-2815, 2888-2896,
3177-3185, 3330-3334, 3345-3906); `src/monst.c` 17-61 (the `MON`,
`NAM`, `NAMS`, `LVL`, `SIZ`, `ATTK`, `A`, `NO_ATTK` macros and
`mons_init[]`); `include/permonst.h` (9-26, 40-48, 56-80);
`include/monflag.h` (whole file); `include/monattk.h` (whole file);
`include/defsym.h` 265-372; `include/sym.h` 12-28; `include/color.h`
17-32; `include/weight.h` 10-29; `include/mondata.h` 10, 108, 264-267;
`src/mondata.c` 88-124 (`defended`); `include/global.h` 430-438;
`include/objects.h` 489-554 (the dragon armour block);
`src/minion.c` 86-99; `dat/orcus.lua`.

## The one wrong assertion

* `test_flag_combinations`: `assert M.M1_NOLIMBS == (M.M1_NOEYES |
  M.M1_NOHANDS)` is **not C**.  monflag.h 97-99 defines
  `M1_NOEYES 0x1000`, `M1_NOHANDS 0x2000`, `M1_NOLIMBS 0x6000`, so
  `NOLIMBS` is `NOHANDS | 0x4000` (0x4000 is an unnamed spare bit) and
  `NOEYES|NOHANDS` is only `0x3000`.  A limbless monster therefore
  still has *eyes*: the garter snake row (monsters.h 2167-2175) spells
  out `M1_NOLIMBS` and carries no `M1_NOEYES` at all.  Replaced by the
  three C-true statements (`NOLIMBS & NOHANDS == NOHANDS`,
  `NOLIMBS != NOEYES|NOHANDS`, and the snake really has no NOEYES).

Every other assertion in the file holds against the C source; the rest
of this session is documentation and citations.

## Documentation added (assertions untouched)

* A module docstring naming the seven ground-truth headers and the
  build-configuration arithmetic that makes the PM indices what they
  are (`CHARON` never defined; `MAIL_STRUCTURES` always defined; nine
  `#if 0` rows; 394 `MON()` rows, 383 of them live).
* `test_table_shape`: how 383 decomposes (330 normal + worm tail + 52
  special) and why the count is a build fact rather than a taste.
* `test_pm_names_anchors`: the `monsters.h` line number of every anchor
  row, plus a new `PM_NAMES[NUMMONS - 1] == "apprentice"` tail check.
* `test_the_band_rows_are_the_c_ones`, `test_goblin_fields`,
  `test_cockatrice_petriphy_attacks`, `test_bat_is_fast`,
  `test_black_disintegration_breath`, `test_vampire_drains_life`,
  `test_skeleton_is_nogen_and_uses_a_weapon`,
  `test_flesh_golem_geno_is_bare_frequency`, `test_troll_regenerates`,
  `test_fire_elemental`, `test_ghost_is_unsolid_and_wallwalking`,
  `test_worm_tail_is_inert`, `test_special_pm_anchor`,
  `test_monsndx_and_monclass`, `test_monname`,
  `test_noattacks_flag_consistency`, `test_distance_attack_classification`,
  `test_constants_are_enums`, `test_flag_combinations`: row/line
  citations.
* `test_dragon_range`: promoted to a docstring, because the test name
  used to claim a C function that does not exist -- C has **no
  `is_dragon()`**; the rule is `defended()`'s literal
  `mndx >= PM_GRAY_DRAGON && mndx <= PM_YELLOW_DRAGON` (mondata.c 105).

## Reusable C facts

* **The PM index anchors (default build).**  Class runs are in
  `defsym.h` order (ants, blobs, cockatrices, ...); the accumulated
  counts give giant ant 0, cockatrice 10, bat 126, gray dragon 143,
  yellow dragon 152, skeleton 248, ghost 287, mail daemon 314,
  djinni 315, long worm tail 330, apprentice 382, `NUMMONS` 383.
  What makes the numbers come out: the DOG block loses "Cerberus"
  (`#ifdef CHARON`, monsters.h 311-321), the EYE block loses
  "beholder" (`#if 0`, 367-377), the DRAGON block loses "baby
  shimmering dragon" (1365-1375) and "shimmering dragon" (1466-1482),
  the JABBERWOCK block loses "vorpal jabberwock" (1815-1825),
  S_VAMPIRE loses "vampire mage" (2301-2312), S_HUMAN loses
  "Earendil"/"Elwing" (3491-3514) and "High-elf" (3800-3810) and
  "Charon" (2870-2882), and the special tail loses "Goblin King"
  (3657-3668).  "mail daemon" (3176-3186) is IN because
  `MAIL_STRUCTURES` is unconditionally defined at global.h 438.
* **The ten adult dragons are contiguous and the shimmering dragon is
  absent from BOTH tables** (`#if 0` in monsters.h 1466-1482 *and* in
  objects.h 536-539), which is what makes `defended()`'s
  `GRAY_DRAGON_SCALES + (mndx - PM_GRAY_DRAGON)` (mondata.c 111) line
  up: gray, gold, silver, red, white, orange, black, blue, green,
  yellow.  The object table says so explicitly ("the order of the
  dragon scale mail and dragon scales is the same as order of dragons
  defined in monst.c", objects.h 493-495).
* **`M1_NOLIMBS` is 0x6000 = `M1_NOHANDS|0x4000`** (monflag.h 97-99).
  It does NOT contain `M1_NOEYES`.  The C "combined" masks that *are*
  exact sums: `M1_OMNIVORE = M1_CARNIVORE|M1_HERBIVORE` (116),
  `M3_COVETOUS = M3_WANTSALL` (164/168),
  `M3_WAITMASK = M3_WAITFORU|M3_CLOSE` (169).
* **Only three rows have no attacks at all** -- `A(NO_ATTK, ...)` six
  times: shrieker (1660), mail daemon (3177), long worm tail (3330).
  Everything else has at least one non-`NO_ATTK` slot, often an
  `AT_NONE` passive (`AD_PLYS` for the floating eye 335 and the
  gelatinous cube 157, `AD_COLD`/`AD_ACID` for blue/spotted jelly
  593/603, `AD_FIRE` for the fire elemental 1585).
* **Field widths.**  `struct attack` is four `uchar`s (permonst.h
  40-43), so a table `aatyp` is 0..255 (`AT_WEAP` 254, `AT_MAGC` 255)
  and a table `adtyp` is 0..253 `AD_CURS` (monattk.h 92).  `AT_ANY`
  and `AD_ANY` are -1 and only ever appear as wildcard arguments.
* **The accessors mirror C macros**, not functions:
  `monsndx(ptr) == ptr->pmidx` (mondata.h 10), `is_golem` is
  `mlet == S_GOLEM` (108), `monsym(ptr)` is
  `def_monsyms[(int) ptr->mlet].sym` (267) -- i.e. the `defch` helper
  -- and `pmname(ptr, g)` (264-265) answers `pmnames[g]` only for a
  non-NULL MALE/FEMALE slot, else `pmnames[NEUTRAL]`; that NEUTRAL
  index is 2 because `enum mgender { MALE, FEMALE, NEUTRAL }`
  (monflag.h 214), and a `NAM()` row (monst.c 32) leaves the first two
  slots NULL.
* `G_GENO` is 0x20, `G_NOCORPSE` 0x10, `G_SGROUP` 0x80, `G_NOGEN`
  0x200, `G_UNIQ` 0x1000 (monflag.h 194-201); `M1_FLY` is 1 (85).
* Colours: `CLR_BROWN` 3 (color.h 17), `CLR_GRAY` 7 (color.h 21).

## Not verifiable here

`core/` holds only `types.py`, so nothing runs.  The port-only facts
the file pins and that no C source can confirm: `SUBSET_PM`'s 76-row
depth band (and therefore which `MONS[i]` are `None`), `PM_NAMES`
being a tuple of NEUTRAL names, `PerMonst.pmnames` being a 3-tuple,
`Attack` being constructible positionally as `(aatyp, adtyp, damn,
damd)`, the `defch` / `monclass` / `monname` / `distance_atk_type`
names (`distance_atk_type` is C's `DISTANCE_ATTK_TYPE` macro), the
`is_dragon` helper (no C counterpart), and `monst._validate()`.
