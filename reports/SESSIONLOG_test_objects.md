# Session log: `tests/test_objects.py` (verified)

Ground truth read: `include/objects.h` in full (all 1654 lines: the
`OBJECT`/`BITS` pass macros 31-70, `GENERIC` 72-103, the weapon macros
114-130 and rows 141-406, the armour macros 422-442 and rows 445-727,
`RING` 736-828, `AMULET` 831-876, the tool macros 880-897 and rows
899-1028, `FOOD` 1033-1118, `POTION` 1121-1179, `SCROLL` 1182-1266,
`SPELL` 1277-1442, `WAND` 1445-1505, `COIN` 1508-1513, `GEM`/`ROCK`
1516-1609, the misc rows 1617-1642 and the fencepost 1645-1649), plus
`include/objclass.h` 12-35 (material/armour enums), 47-112 (`struct
objclass`: the `BITS` expansion order, `a_ac`/`a_can`/`oc_level`
overloads), 130-149 (the defsym includes), 172-191 (`NUM_OBJECTS`,
`NUM_REAL_GEMS`, `NUM_GLASS_GEMS`, `MAXSPELL`, the `objects[]`
declaration), `include/skills.h` 13-67 (`enum p_skills`),
`include/prop.h` 15-91 (`enum prop_types`), `include/defsym.h`
404-484 (the OBJCLASS table and its five macro expansions, `OBJCLASS2`
included), `include/global.h` 432-438 (`MAIL_STRUCTURES` is
unconditional), `src/drawing.c` 24-29 (`def_oc_syms[0]` placeholder)
and `src/o_init.c` 151-235 (`init_objects`, i.e. how `bases[]` is
really built).

## The big finding: the table must include `SCR_MAIL`

The file pinned the C numbering *minus* the mail scroll.  That is not
what the C compiler produces:

* `global.h` 438 is `#define MAIL_STRUCTURES` with no `#if` around it
  ("so that the underlying structures are consistent, whether MAIL is
  defined or not"), so objects.h 1262-1264 *is* compiled.
* the scroll class is therefore **43** rows: 21 magic scrolls
  (1187-1228), the 20 `XTRA_SCROLL_LABEL` rows `SC01..SC20`
  (1236-1259), the mail scroll (1263) and blank paper (1265).
* C numbering: `SC20` 363, `SCR_MAIL` 364, `SCR_BLANK_PAPER` **365**,
  `SPE_DIG` **366**, `SPE_BLANK_PAPER` (LAST_SPELL) **407**,
  `SPE_BOOK_OF_THE_DEAD` 409, `WAN_LIGHT` **410**, `WAN3` 437,
  `GOLD_PIECE` **438**, `FIRST_REAL_GEM` **439**, `LAST_REAL_GEM`
  **460**, `LAST_GLASS_GEM` **469**, `ROCK` **474**, `BOULDER` **475**,
  `ACID_VENOM` **480**, `NUM_OBJECTS` **481**.  The old file had every
  one of those one lower (364, 365, 406, 408, 409, 436, 437, 438, 459,
  468, 473, 474, 479, 480).
* the ids that do not move: everything up to and including `SC20`
  (363) -- so all the weapon/armour/ring/amulet/tool/food/potion
  anchors (88, 89, 172, 173, 200, 201, 213, 214, 263, 264, 296, 322)
  were already right.

The file's docstring now says all of this up front (and why the ids
move by exactly one), `test_table_length` pins 481, and
`test_c_numbering` pins the three scroll rows that make the offset
visible (`SC20` / `SCR_MAIL` / `SCR_BLANK_PAPER`).  If the port's
`core/objects.py` is still 480 rows, this file now fails on
`NUM_OBJECTS == 481` and on `O.SCR_MAIL` -- deliberately: it is the
tripwire for a table that is not a transcription of `objects.h`.  No
other test in the repo depends on the absolute id (see
SESSIONLOG_test_o_init.md: the scroll shuffle range stops at the same
*number* either way).

Also documented: `objects[]` is declared `NUM_OBJECTS + 1` long
(objclass.h 187) only because objects.h 1645-1649 appends a "deadly
Array Terminator" fencepost in the INIT/DESCR passes.  The fencepost is
storage, not an object, so `len(OBJECTS) == NUM_OBJECTS == 481` and
nobody should "fix" the mismatch by appending a 482nd row.

## The second wrong assertion: the GENERIC slots are `nowish`, not `unique`

`GENERIC` (objects.h 72-75) passes `BITS(0, 0, 0, 0, 0, 0, 0, 1, 0, 0,
0, P_NONE, 0)`.  The `BITS` argument list is `(nmkn, mrg, uskn, ctnr,
mgc, chrg, uniq, nwsh, big, tuf, dir, sub, mtrl)` (42-43), so the
seventh argument -- `uniq` -- is **0** and the eighth -- `nwsh` -- is
**1**.  The class dummies at `objects[1..17]` are therefore
*not wishable* and *not unique*; the old `assert OBJECTS[i].unique` was
false.  Fixed to `assert not OBJECTS[i].unique` + `assert
OBJECTS[i].nowish`, with the citation.

## The third wrong assertion: `bases[ILLOBJ_CLASS]` is 18, not 0

`init_objects` (o_init.c 168-208) starts its class walk at
`first = MAXOCLASSES` (18), so it never sees the strange object or the
17 generic slots and `bases[ILLOBJ_CLASS]` stays 0; the **downward**
gap-fill loop (206-208) then copies `bases[WEAPON_CLASS]` into it.  So
`bases[ILLOBJ] == bases[WEAPON] == FIRST_OBJECT == 18`, the ILLOBJ
range (`bases[ILLOBJ] .. bases[WEAPON] - 1`) is EMPTY, and
`bases[RANDOM_CLASS]` gets the same 18.  The old
`assert BASES[ObjClass.ILLOBJ] == 0` described a range 0..17 that C
never has.  Fixed, with the derivation in the comment.

## Documentation / strengthening changes

* `test_derived_counts` (new): the four counts objclass.h 179-185
  derives from the `MARKER`s -- `NUM_REAL_GEMS` 22 (439..460),
  `NUM_GLASS_GEMS` 9 (461..469), `MAXSPELL` 42 (366..407),
  `LAST_AMULET - FIRST_AMULET + 1` 13 -- expressed through the
  constants the module already exports (no new imports were added, on
  purpose: an import that the port does not have would break the whole
  file at collection time).
* `test_class_bases`: added a loop asserting that each `BASES[cls]` for
  the 16 real classes really is the *first* row of that class
  (`OBJECTS[base].oclass == cls` and `OBJECTS[base - 1].oclass != cls`),
  which is the property `init_objects` panics over (179-185).  ILLOBJ
  is excluded -- that is exactly what the empty-range note above
  explains.  Also annotated why `BASES[ROCK]` is the *boulder*: the
  five gray stones (luckstone..rock, 1598-1607) are `GEM_CLASS` rows
  created by the `ROCK(...)` macro.
* `test_class_glyphs_match_defsym`: the `'\0'` in the old docstring was
  an actual NUL escape; rewritten as `'\\0'`.  Cited drawing.c 25 for
  slot 0, defsym.h 409-413 for the defchar enum and 446-448/479 for
  `GOLD_SYM` being the `OBJCLASS2` name of COIN's row (there is no
  `COIN_SYM`).  Added a comment that `class_glyph(99)` is a port-side
  range guard -- C just indexes a 18-element table.
* `test_weapon_rows`: cited skills.h for `P_BOW` 20, `P_SLING` 21,
  `P_DART` 23, `P_SHURIKEN` 24, and noted that a weapon's
  `oc_nutrition` is its weight (both macros pass `wt` into the `nut`
  slot) and that `PROJECTILE` sets `chrg`.
* `test_armor_rows`: cited prop.h 82/87 for PROTECTION 59 / FAST 64,
  noted that the ARMOR `blk` argument lands in `oc_big` (so plate mail
  is `big`), and why the dragon run is contiguous (the two shimmering
  rows are `#if 0`, objects.h 509-512 and 536-539 -- the same exclusion
  as `monsters.h`, see SESSIONLOG_test_monst.md).
* `test_ring_rows`: documented that the `RING` macro feeds its `spec`
  flag to BOTH `oc_uses_known` and `oc_charged` (736-740).
* `test_scroll_rows`: added the SCROLL macro facts (PAPER = 5, weight
  5, nutrition 6), the extra-label facts (`name is None`, `prob == 0`,
  **`magic`** -- which is why `obj_shuffle_range`'s "first non-magic
  scroll" scan runs past them, o_init.c 268-318), and the mail row as
  that scan's stop row (`not magic`, descr "stamped", prob 0), plus
  blank paper's cost 60.
* `test_spellbook_rows`: the "LEATHER pages" claim only holds for two
  books: `#define PAPER LEATHER` (1292) sits above `dig` and is
  `#undef`ed right after `magic missile` (1299).  Added
  `SPE_MAGIC_MISSILE` (LEATHER 7) and `SPE_FIREBALL` (PAPER 5) so the
  boundary is pinned.
* `test_c_numbering`: every class range now carries its row count, so
  the numbers can be re-derived without re-reading `objects.h`
  (weapons 71, armour 84, rings 28, amulets 13, tools 50, food 33,
  potions 26, scrolls 43, SPBOOK class 44, wands 25 + 3 labels, gems
  31, gray stones 5, misc 5).
* `test_coin_gem_rows`: dropped the duplicated `assert not glass.tough`
  and cited the GEM macro for `-P_SLING`.
* `test_amulets`/`test_wand_rows`/`test_misc_rows`: unchanged numbers;
  only the comments grew (the fake Amulet comes *before* the real one
  on purpose, 861-864; WAND's first argument is the description, which
  is why `WAN1..3` have `name is None`).

## Reusable C facts (also folded into KEY_DISCOVERIES.md)

* The `BITS` argument order is `(nmkn, mrg, uskn, ctnr, mgc, chrg,
  uniq, nwsh, big, tuf, dir, sub, mtrl)`; `uniq` is the **7th** and
  `nwsh` the **8th**.  Read macro calls with that order in hand before
  claiming a row is unique.
* `NUM_OBJECTS` 481, `MAXOCLASSES` 18, `FIRST_OBJECT` 18,
  `NUM_REAL_GEMS` 22, `NUM_GLASS_GEMS` 9, `MAXSPELL` 42.
* Row counts per class (this tree): weapons 18-88, armour 89-172,
  rings 173-200, amulets 201-213, tools 214-263, food 264-296,
  potions 297-322, scrolls 323-365, spellbooks 366-409, wands 410-437,
  coin 438, gems 439-469, gray stones 470-474, boulder/statue 475-476,
  ball 477, chain 478, venoms 479-480.
* `a_ac` is `10 - ac` and `a_can` is the ARMOR `can` argument;
  `oc_level` is the SPELL `level`; `oc_hitbon` is `oc_oc1`.
* Materials: NO_MATERIAL 0, LIQUID 1, WAX 2, VEGGY 3, FLESH 4, PAPER 5,
  CLOTH 6, LEATHER 7, WOOD 8, BONE 9, DRAGON_HIDE 10, IRON 11, METAL 12,
  COPPER 13, SILVER 14, GOLD 15, PLATINUM 16, MITHRIL 17, PLASTIC 18,
  GLASS 19, GEMSTONE 20, MINERAL 21.
* Armour categories: ARM_SUIT 0, ARM_SHIELD 1, ARM_HELM 2, ARM_GLOVES 3,
  ARM_BOOTS 4, ARM_CLOAK 5, ARM_SHIRT 6.
* Properties used by the table: FIRE_RES 1, CONFUSION 14, ADORNED 39,
  FLYING 49, PROTECTION 59, FAST 64 (`enum prop_types`, prop.h 15-91).
* Skills used as `oc_subtyp`: P_NONE 0, P_BOW 20, P_SLING 21,
  P_CROSSBOW 22, P_DART 23, P_SHURIKEN 24, P_UNICORN_HORN 27.
