# Session log: `tests/test_vision.py` (verified, whole file)

Ground truth read: `src/vision.c` 24-70 (`circle_data[]` / `circle_start[]`),
104-110 (`get_viz_clear`), 121-142 (`vision_init`), 153-202 (`does_block`),
211-265 (`vision_reset`, the row scan and the left/right pointer rules),
512-857 (`vision_recalc`: 545-547 swallow/control-2, 548-583 the blind
branch, 589-626 underwater/pit/view_from, 631-698 xray + night vision,
702-703 `do_light_sources`, 728-837 the IN_SIGHT/COULD_SEE update loop and
the one-sided wall/door hack, 865-917 `block_point`/`unblock_point`/
`recalc_block_point`), 931-1148 (`dig_point`/`fill_point`, the pointer
invariants), 1162 (`is_clear`), 1405-1636 (the `_q1.._q4_path` quadrants
and `clear_path`), 1665-1985 (`right_side`/`left_side`), 2001-2091
(`view_from`), 2107-2148 (`do_clear_area`);
`include/vision.h` 10-12 (`COULD_SEE` / `IN_SIGHT` / `TEMP_LIT`), 28-29
(`cansee`/`couldsee`), 42-53 (`m_cansee`/`m_canseeu`), 71 (`MAX_RADIUS`
15); `include/rm.h` 60-127 (`levl_typ_types`, `IS_OBSTRUCTED` = `typ <
POOL`, `IS_DOOR`), 159-160 (`struct rm` + "what the hero thinks is
there"); `src/u_init.c` 1015-1021 (`u.nv_range = 1`, `u.xray_range = -1`);
`src/lock.c` 903-915 (the hero opens a door ->
`recalc_block_point`), 1033-1048 (closes -> `block_point`);
`src/monmove.c` 1523-1536 (`UnblockDoor` macro -> `recalc_block_point`);
`src/mkobj.c` 2346-2349 (`place_object` blocks a square that had no
boulder yet), 2522-2533 (`remove_object` -> `recalc_block_point`);
`src/display.c` 917-1096 (`newsym`: `if (cansee(x, y))` ... `show_mem:`).

`core/` in this review snapshot is `types.py` only, so no port behaviour
could be inspected; every change below is a docstring/comment change plus
one new test, all settled from C.

## What was actually wrong

1. **"C: the IN_SIGHT marking comes from light.c"** (the
   `test_can_see_matches_could_see_without_lighting` docstring) is not
   what C does.  `vision_recalc()` sets IN_SIGHT itself, in two places
   only: the night/xray-vision circles (670-698 -- and `u.nv_range`
   starts at **1**, u_init.c 1019, so a hero always sees his own square
   and the eight around it) and `(COULD_SEE) && (lev->lit ||
   TEMP_LIT)` (755-756, 786-787, after light.c's `do_light_sources()`
   set TEMP_LIT at 703).  light.c only supplies the TEMP_LIT bit.  The
   test itself (a PORT MODEL: no light state -> `can_see ==
   could_see`) was kept; the label changed from "STUB semantics" to
   "PORT MODEL" and the C rule is now spelled out with the two bits'
   separate meanings (vision.h 28-29).
2. **"the goblin at (7,3) sees the hero at (6,4)"** framed
   `m_cansee_u` as a raster cast by the monster.  C's `m_canseeu(m)` is
   `(!Invis || perceives(m)) && !Underwater && couldsee(m->mx, m->my)`
   (vision.h 45-53) -- the **hero's** could-see field read at the
   monster's square, with the header stating the equivalence as an
   assumption.  The assertions (diagonal single step = no intermediate
   square to check; (9,4) behind the wall at (7,4)) hold; only the
   wording was wrong.
3. **`test_blind_monster_cannot_see` had no docstring and pinned a port
   stand-in under C's names.**  C's `m_cansee()` is bare `clear_path()`
   and `m_canseeu()` never looks at `mcansee` -- the header says both
   "assume the monster is not blind", and each caller adds
   `mtmp->mcansee &&` itself (monmove.c 181, priest.c 206, vault.c 1286,
   shk.c 4975, mon.c 4185).  So a C blind monster still passes both
   macros; the port's fused helpers are the ones that answer no.  Now
   labelled PORT MODEL.
4. **`test_do_clear_area_non_hero_center_runs_view_from`'s expectation
   is one tile more than C's** and the docstring did not say so.  C's
   column 0 is not a square: `vision_reset()` starts the row scan at
   x = 1 with `block = TRUE` ("location (0,y) is always stone",
   228-232), so `viz_clear[0]` stays 0, `left_ptrs[0] = right_ptrs[0] =
   0`, and `view_from()` carries a `!scol` / `scol == COLNO-1` boundary
   hack (2037-2043).  Tracing C's `do_clear_area((0,0), range 2)` on an
   open map gives **seven** tiles -- (0,0),(1,0),(2,0) from the source
   row (the `is_clear(srow, scol)` test fails, so the "in stone" arm
   takes `right = right_ptrs[0][1]` and the range clips it to 2),
   (0,1),(1,1),(2,1) from `right_side` (column 0 reported by the
   "jump to the far side of a stone wall" arm, then the
   `left != start_col` raster test), and (1,2) from the recursion whose
   `lim_max` (= start_col + 1) stops it at column 1.  The port reports
   (0,2) as well because its map is a full rectangle of real tiles --
   and because this scenario cannot happen in C at all ((0,0) is not
   `isok()`), it is a port-only fixture.  Assertion kept, port model
   named.  The same port-vs-C note now sits in the module docstring,
   since it is the one systematic difference in this file
   (`test_algorithm_c_wall_with_gap` also sees its column 0).
5. **The boulder and door tests asserted correct rules with no source
   behind them.**  Both now carry the C mechanism: boulders are a
   per-square fact (`does_block` walks the object chain, 181-184) kept
   in step by `place_object` (mkobj.c 2346-2349, only when the square
   had no boulder yet) and `remove_object` (2522-2533, ->
   `recalc_block_point` -> `unblock_point`); a door blocks exactly while
   `doormask & (D_CLOSED|D_LOCKED|D_TRAPPED)` (167-168), maintained by
   `recalc_block_point` when it opens (lock.c 913-915) and `block_point`
   when it closes (lock.c 1041-1043).
6. **`do_clear_area` was described only as "circle offsets".**  It is
   two different machines (2107-2147): the hero-centered branch walks
   the `circle_data[]` box and keeps only `couldsee()` squares (clamping
   `min_x` to 1 and panicking outside `1..MAX_RADIUS`), everything else
   is forwarded to `view_from()` with the circle as `limits`.  Both
   tests now say which one they exercise; the radius-2 offsets (2,2,1)
   are cited to `circle_start[2] = 3` / `circle_data[3..5]`.

## What was added

* `test_door_sight_blocking_follows_the_doormask` -- one door state at a
  time through the same fixture: `D_NODOOR`, `D_BROKEN`, `D_ISOPEN` are
  see-through, `D_CLOSED`, `D_LOCKED`, `D_CLOSED|D_TRAPPED`,
  `D_LOCKED|D_TRAPPED` are not.  Only masks C really produces are used
  (a trapped door is always also closed/locked -- dosdoor, sp_lev.c
  1730-1735), and the old `_los_tiles`-style trap of inventing a state
  is avoided.  It is the one `does_block` arm the suite was missing
  apart from the terrain ones (below).

## What was checked and deliberately NOT changed

* **`_los_tiles` is a faithful transcription.**  Re-derived line by line
  against `_q1_path` 1419-1460 (up-right: `dy > dx` arm uses
  `err = 2dx - dy`, steps y every iteration and x when `err >= 0`;
  mirror arms for q2/q3/q4, 1466-1601) and against `clear_path`'s
  quadrant dispatch (1617-1631, including `col1 < col2 && row1 <= row2`
  -> q4 and the `row1 == row2 && col1 == col2 -> result = 1` shortcut
  at 1626-1627).  The `for (k = dy - 1; k; k--)` count is `dy - 1`
  strictly-between steps, and a zero-length line never enters either
  arm.  The docstring's corner-cut example ((0,0)->(7,2) never steps on
  (5,2)) also checks out: the raster is
  (1,0),(2,1),(3,1),(4,1),(5,1),(6,2).
* **`test_algorithm_c_wall_with_gap`'s 17 tiles are right**, including
  the four wall faces at x=2.  Traced through `view_from` (source row
  = `left_ptrs[2][0]..right_ptrs[2][0]` = 0..4), `right_side` down
  (0..2 per row, recursing with `deeper = good_row(nrow) && (!limits ||
  *limits >= *(limits+1))`, 1690) and `left_side` up; every rejected
  tile (3,1) / (3,3) is rejected by a q?-path stepping onto a wall.
* **`test_clear_path_trivial_cases`** -- same-square TRUE, adjacent
  TRUE, wall strictly between FALSE, wall at an endpoint TRUE, and
  symmetry all follow from `clear_path` + `is_clear`; `set_tile`'s
  implied table update is C's `block_point` (865-891) via
  `recalc_block_point` (910-917).
* **the door/boulder `could_see` of the blocked square itself** is
  correct C behaviour: a visible run starts at `left_ptrs[]`, i.e. at
  "the first blocked point" (`if (dig_left) dig_left--;`, 241-242), and
  `view_from` uses that pointer for its source row (2030-2031), so the
  wall/door/boulder face is could-see while the square behind it is not.
* **the blind-hero test** matches the blind branch exactly (548-583:
  `view_from` fills could-see, `goto skip` bypasses the IN_SIGHT loop, so
  `cansee()` is false even on the hero's own square, while
  `couldsee()` still holds the line of sight and `m_canseeu()` keeps
  working).  The memory fallback sentence now cites `newsym()`'s
  `if (cansee(x, y))` vs. its `show_mem:` arm (display.c 953,
  1094-1096) and `levl[].glyph` (rm.h 160) instead of asserting it
  loosely.
* **`do_clear_area` hero-centered radius-2 set (21 tiles)** and the
  radius-3 wall set are both right: `circle_data[]` radius 2 = 2,2,1 and
  radius 3 = 3,3,2,1, intersected with the hero's could-see field; the
  `assert not any(x == 3 ...)` is not vacuous -- (3,3),(3,4),(3,5) are
  inside the radius-3 circle and each is hidden by the wall at x=4.
* **`does_block` arms this suite does not reach** (recorded for a future
  pass, no assertions added because the port could only be guessed at):
  the terrain arms `IS_OBSTRUCTED` (STONE..SCORR, so TREE 13, SDOOR 14,
  SCORR 15 included), `CLOUD`, `IS_WATERWALL` (WATER 18), `LAVAWALL` 21
  and the `Underwater && is_moat` case (166-176); note POOL, MOAT and
  LAVAPOOL are **not** blocking; mimics that look like light blockers
  (186-189, needs `is_lightblocker_mappear` and `!minvis || See_invisible`);
  and `do_clear_area`'s return-2 gas-cloud / `override_vision` path
  (2123-2126).  The port already models the first family faithfully in
  `types.is_obstructed` (`typ < POOL`, types.py 384-387).
* the port's `Map.viz_clear` / `left_ptrs` / `right_ptrs` /
  `vision_initialized` are the port's copy of C's statics (types.py
  712-725); `viz_clear == 1` means "does not block", which is C's
  convention (it is only ever set in the open-run arm, 246, and by
  `dig_point`), so the exhaustive test's `not viz_clear` reading is
  right.
