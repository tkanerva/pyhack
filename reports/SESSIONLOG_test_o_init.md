# Session log: `tests/test_o_init.py` (verified)

Ground truth read: `src/o_init.c` in full for the object-initialization
half -- `setgemprobs` 53-81, `randomize_gem_colors` 84-109, `shuffle`
112-148, `init_objects` 150-235, `init_oclass_probs` 239-265,
`obj_shuffle_range` 268-318, `shuffle_all` 321-347, `objdescr_is`
351-365, `oinit` 367-372, `observe_object` 441-451, `discover_object`
453-494, `undiscover_object` 497-523, `interesting_to_discover` 525-540,
`disco_typename` 660-689; plus `src/objnam.c` 201-293 (`obj_typename`,
the helper `disco_typename` wraps), `include/defsym.h` 466-485 (class
ids, MAXOCLASSES = 18), `include/objclass.h` 180, 190-191 (`OBJ_NAME` /
`OBJ_DESCR` index `obj_descr[]`, not `objects[]`), `include/global.h`
438 (`MAIL_STRUCTURES` is unconditional), and the `objects.h` rows the
walk visits: 72-111 (generics + FIRST_OBJECT), 831-875 (amulets),
1177-1178 (the potion of water), 1187-1265 (scrolls, the 20
`XTRA_SCROLL_LABEL` rows and the `#ifdef MAIL_STRUCTURES` mail scroll),
1277-1441 (spellbooks, blank paper, novel, Book of the Dead), 1445-1463
(wands), 1516-1590 (the 22 real gems + 9 glass), 1617-1642 (boulder,
statue, ball, chain, venoms), 1645-1649 (the fencepost row).

## The one wrong assertion

* `test_discovery_tracking` said "encounter-only discovery is not
  'known' and gets no disco slot", asserting
  `class_disco(ObjClass.POTION) == []`.  That is **not** C: the whole
  disco[] block of `discover_object` (o_init.c 463-493) is entered by
  `(!oc_name_known && mark_as_known) || (!oc_encountered &&
  mark_as_encountered)`, and the slot filling (472-475) is *inside* it,
  so `discover_object(POT_WATER, FALSE, TRUE, FALSE)` does write
  `disco[bases[POTION]] = POT_WATER`; only `oc_name_known` is left
  alone (480).  Fixed to `== [t3]`, with an added
  `assert interesting_to_discover(state, t3)` (that is the "*" case of
  536-539).  `POT_WATER` is the right probe because the potion of water
  is described ("clear", objects.h 1177) and therefore *not*
  pre-known -- `init_objects` 211-225 forces `oc_name_known = 0` for
  every row that has a description.

Nothing else in the file was wrong; everything else below is added
citations plus a few genuinely C-checkable strengthenings.

## Documentation / assertion changes

* `test_class_probability_totals_are_positive`: the old comment said the
  ILLOBJ total is 0 because "strange object + the generics, all
  probability 0".  The real reason in C is that the class walk starts at
  `first = MAXOCLASSES` (168), so `bases[ILLOBJ_CLASS]` never gets a
  range; the gap-filling loop (203-208) then copies `bases[WEAPON]`
  (= `FIRST_OBJECT` = 18) into it, making the range **empty**.  Either
  reading sums to 0, and `init_oclass_probs` exempts ILLOBJ from the
  `impossible()` repair unconditionally (253).  Comment rewritten to say
  both; assertion kept.  Also noted that no class 2..17 can hit the
  repair at all (iron ball/chain 1000 each, the venoms 500 each).
* `test_gem_probs_at_level_zero`: docstring now derives the numbers.
  **22** real gems exist in this tree (`GEM` rows 1526-1569, i.e.
  dilithium, diamond, ruby, jacinth, sapphire, black opal, emerald,
  turquoise, citrine, aquamarine, amber, topaz, jet, opal, chrysoberyl,
  garnet, amethyst, jasper, fluorite, obsidian, agate, jade;
  `MARKER(LAST_REAL_GEM, JADE)` at 1571).  At lev 0 the loop zeroes
  `9 - 0/3 = 9` rows (dilithium..citrine) and the remaining 13 get
  `(171 + k) / (22 - 9) = (171 + k) / 13` = eleven 13s, two 14s -- so
  the file's `(13, 14)`, `rest[0] == 13`, `rest[-1] == 14` were right.
  Added `assert len(rest) == 13`.
* `test_gem_probs_at_high_level`: docstring records that the `lev` C
  uses is `ledger_no()` clamped to `maxledgerno()` (58-60) and that the
  clamp cannot change the answer for lev 27..30 (`9 - lev/3 <= 0`, so no
  row is suppressed and the divisor stays 22).  `prob[first] == 7`
  (= 171 // 22) was already right.
* `test_oinit_uses_current_ledger_level`: strengthened from "> 0" to the
  exact `== 7`, and it now calls `oinit` a second time with
  `ledger_level=0` and asserts the first gem is back to 0 -- otherwise a
  port that ignores the argument and always uses level 0 passes.
* `test_init_is_deterministic`, `test_wand_nothing_dir`: comments added
  (the one-stream argument; and an honest note that
  `rn2(2) ? NODIR : IMMEDIATE`, o_init.c 234, has only two possible
  outcomes, so that test is a smoke test for the field).
* `test_randomize_gem_colors`: documented the three independent rolls
  and, importantly, that `COPY_OBJ_DESCR` (87-88) copies
  `oc_descr_idx` **and** `oc_color`.  Added color assertions
  (`color[TURQUOISE] == color[SAPPHIRE]` etc., representation-agnostic)
  and a third scenario with `rn2(4) == 0` (fluorite keeps "violet",
  the `case 0: break;` at 96-97).
* `test_shuffle_permutes_unknown_descriptions`: docstring now admits
  that multiset preservation is only a *necessary* condition -- a no-op
  shuffle satisfies it.
* **New `test_shuffle_moves_descriptions`**: pins the real permutation.
  Over the two unknown rows `RIN_PROTECTION` ("black onyx") and
  `RIN_REGENERATION` ("moonstone") the C loop (125-147) draws
  `i = j + rn2(o_high - j + 1)` twice -- `rn2(2)` then `rn2(1)` -- so
  `ScriptedRng(1, 0)` must exchange the pair.  The two descriptions are
  provably distinct (all 28 ring stones are unique, and `shuffle` is a
  swap permutation, so it cannot create a duplicate).
* `test_known_objects_do_not_move`: comment now names both skip points
  (counting loop 119-121, swapping loop 126-127, and the retry loop
  128-130 which refuses a known `i`).
* `test_obj_shuffle_ranges`: added the two arms that were missing
  (`CLOAK_OF_PROTECTION..CLOAK_OF_DISPLACEMENT`,
  `LEATHER_GLOVES..GAUNTLETS_OF_DEXTERITY`), the third whole-class arm
  (VENOM) and the POTION arm (`POT_HEALING` -> `bases[POTION]`
  .. `POT_WATER - 1`), each with the C citation.  Documented *why* the
  scroll range ends where it does (see the mail-scroll note below) and
  that the POTION arm is not magic-scanned at all -- non-magic potions
  (sickness, fruit juice, acid, oil) are inside the range.
* `test_generic_objects_cannot_be_discovered`: documents
  `FIRST_OBJECT = LAST_GENERIC + 1 = 18` (objects.h 107-108) and the
  `Hallucination` half of `observe_object`'s guard (447).
* `test_uname_wins_in_typename`: docstring now says what C actually
  does -- `obj_typename` *layers* the three parts
  (`"potion of healing called slime (purple-red)"`, objnam.c 281-292) --
  and that the port's flat helper returns only the most specific label,
  which is the precedence the test pins.
* `test_base_class_order`: added `seen == set(range(2, MAXOCLASSES))`,
  i.e. every real class really owns rows, so the gap-filling loop has
  nothing to fill in 2..17.

## Reusable C facts (now in KEY_DISCOVERIES.md)

* **22 real gems, `LAST_REAL_GEM == JADE`**, and the gem budget is a
  constant 171: `setgemprobs` zeroes `9 - lev/3` leading rows (at least
  0, never more than 9 for lev >= 0) and spreads `(171 + k) / (LAST_REAL_GEM
  + 1 - first)` over the rest, then recomputes the GEM class total
  **including the glass** (77-80).  So the per-gem probability *rises*
  with depth (13/14 at lev 0, 7/8 at lev >= 27) instead of falling.
* `randomize_gem_colors` is exactly three rolls in the order
  turquoise (`rn2(2)`), aquamarine (`rn2(2)`), fluorite (`rn2(4)`);
  each "yes" copies sapphire (blue) except fluorite's cases 2 and 3,
  which copy diamond (white) and emerald (green).
* `shuffle(o_low, o_high, domaterial)` returns without drawing when
  fewer than 2 rows are unknown; otherwise it is a *partial* Fisher-Yates
  that can also pick `i < j` (it retries only on a *known* `i`), and it
  swaps `oc_descr_idx`, `oc_tough`, `oc_color` and (when domaterial)
  `oc_material` -- which is why the port must carry `descr`, `color`
  and `material` through the same permutation.
* `obj_shuffle_range` arms: ARMOR's four literal sub-ranges; POTION is
  `bases[POTION] .. POT_WATER - 1` with **no** magic scan (the potion of
  water is the last potion, objects.h 1177); AMULET/SCROLL/SPBOOK scan
  forward to the first row that is `oc_unique || !oc_magic`;
  RING/WAND/VENOM are the whole class; anything else (and anything the
  scan pushes out of range) answers `(otyp, otyp)` (315-316).
* `discover_object` writes the flat `disco[]` slot for a *newly
  encountered* type even when `mark_as_known` is FALSE; `undiscover_object`
  only acts when the type is neither known nor encountered, and it
  shifts the rest of the class's slots down one.
* `interesting_to_discover(i)` = `oc_uname || ((oc_name_known ||
  oc_encountered) && OBJ_DESCR)`, so a pre-known *undescribed* object
  (a weapon, "rock", a boulder) is **not** interesting.

## Port-vs-C discrepancy found (hand this to the `test_objects.py` session)

`tests/test_objects.py` pins `NUM_OBJECTS == 480`, `SCR_BLANK_PAPER ==
364`, `SPE_DIG == 365`.  C in this tree should be one bigger: the scroll
class has **43** rows -- 21 magic scrolls (objects.h 1187-1228), the 20
`SC01..SC20` extra labels (1236-1259), `SCR_MAIL` (1263, inside
`#ifdef MAIL_STRUCTURES`, which global.h 438 defines unconditionally)
and `SCR_BLANK_PAPER` (1265) -- so in C blank paper is 365, `SPE_DIG`
366, and `NUM_OBJECTS` 481.  The port's 42-row scroll class means the
**mail scroll row is missing from `core/objects.py`**, and every id from
blank paper onward is one lower than C's.

Nothing in `test_o_init.py` had to change because of it: the scroll
shuffle range stops at the first non-magic scroll, which is C's
`SCR_MAIL - 1` = `SC20` = port's `SCR_BLANK_PAPER - 1` (the same
number, 363), and the test says so in a comment.  But `test_objects.py`
is where this has to be decided (add the mail row and re-number, or
document the omission).
