# Session log: `tests/test_mklev.py` (verified)

Ground truth read: `src/mklev.c` -- `mkroom_cmp` 58-69, `sort_rooms`
209-228, `do_room_or_subroom` 230-301, `add_room` 303-319, `join`
438-518, `makecorridors` 521-552, `add_door` 573-612, `dosdoor`
614-676, `cardinal_nextto_room` 678-698, `place_niche` 700-725,
`makeniche` 739-799, `make_niches` 801-818, `makevtele` 820-824,
`clear_level_structures` 849-927, `fill_ordinary_room` 938-1171,
`makelevel` 1250-1432, `level_finalize_topology` 1546-1578, `topologize`
1599-1660, `bydoor`/`okdoor`/`maybe_sdoor`/`dodoor` 1753-1807,
`mktrap` 2039-2158, `mkstairs` 2162-2201, `generate_stairs_room_good`
2203-2219, `generate_stairs_find_room` 2221-2249, `generate_stairs`
2251-2286, `mkfount` 2288-2304, `find_okay_roompos` 2306-2318;
`src/sp_lev.c` `check_room` 1406-1479, `create_room` 1485-1661,
`dig_corridor` 2549-2664; `src/rect.c` `init_rect` 28-42, `get_rect_ind`
59-75, `get_rect` 81-97, `rnd_rect` 103-107, `intersect` 115-130,
`remove_rect` 146-154, `add_rect` 160-172, `split_rects` 181-217;
`src/mkroom.c` `isbig` 41-48, `do_mkroom` 51-92, `mkshop` 94-216,
`pick_room` 219-241, `mkzoo` 243-254, `has_dnstairs`/`has_upstairs`
645-673, `somex`/`somey` 675-685, `inside_room` 687-697, `somexy`
703-750, `somexyspace` 752-766, `invalid_shop_shape` 1060-1106;
`src/mkmap.c` `flood_fill_rm` 152-242; `src/makemon.c` the
MM_ASLEEP gate 1247-1248 and the in_mklev species sleep rules
1281-1390; `include/rm.h` 55-96 (the `levl_typ_types` values, STONE 0,
DOOR 23, CORR 24, ROOM 25, STAIRS 26), 233-239 (the D_* doormask bits),
307-308 (LA_UP 1 / LA_DOWN 2); `include/global.h` (`MAXNROFROOMS`).

Every remaining **assertion** holds against the C source.  One
assertion was wrong and was removed; five docstrings were wrong and were
rewritten; the rest of the work is citations + the two fixes below.

## Corrections made (assertion that was wrong)

* `test_the_generator_stocks_the_level` -- **`assert mon.sleeping, "C: a
  placed monster sleeps (MM_ASLEEP)"` was not C.**  `fill_ordinary_room`
  calls `makemon((struct permonst *) 0, pos.x, pos.y, MM_NOGRP)`
  (mklev.c 975) -- **no MM_ASLEEP bit at all**, and `makemon` only sets
  `msleeping` from that bit (1247-1248) or from a species rule
  (leprechaun 1327-1329; jabberwock / nymph `rn2(5) && !u.uhave.amulet`
  1330-1334; wumpus / long worm / giant eel / `is_ndemon()` at
  `gi.in_mklev && !u.uhave.amulet && rn2(5)` 1386-1390).  The "put a
  sleeping monster inside" comment above the call is stale.  The
  assertion was dropped; the docstring now spells out the real rule.
  (The two C-true invariants around it stayed: the square comes from
  `somexyspace()`, so it is walkable room floor.)
* same test, docstring: "C puts a sleeping monster in **two** rooms out
  of three" -- the gate is `(u.uhave.amulet || !rn2(3))`, i.e. **one**
  room in three (and always when the hero has the Amulet).  Rewritten,
  together with the trap loop it describes (`x = 8 - level_difficulty()/6`
  clamped to 2, `while (!rn2(x) && ++trycnt < 1000) mktrap(...)`).

## Strengthened (assertion was too narrow -- a real C case was missing)

* `test_makelevel_builds_rooms_and_corridors` -- the "room corner"
  assertion listed ROOM/FOUNTAIN/SINK/ALTAR/GRAVE but **not STAIRS**.
  `generate_stairs` picks its square with `somexyspace()` ->
  `somexy()` -> `somex()` / `somey()` (`rn1(croom->hx - croom->lx + 1,
  croom->lx)`, mkroom.c 675-685), so the down or up staircase can
  legitimately land on the room's `(lx, ly)` corner.  STAIRS added to
  the allowed set.

## Documentation only (assertions untouched)

* `test_blank_map_is_all_stone`: `zerorm` (clear_level_structures
  852-853) has `typ` 0 == STONE (rm.h 56); the same call empties
  `svn.nroom`, `gd.doorindex`, `svd.doors` and re-runs `init_rect()`.
* `test_sort_rooms_...`: `mkroom_cmp` compares **only `lx`** (59-69);
  the renumbering walks `roomnoidx` (217-227) and skips roomno 0/SHARED
  (`rno >= ROOMOFFSET && rno < MAXNROFROOMS + 1`).
* `test_topologize_...`: interior loop first, then the two edge loops
  (1634-1651); C calls it from `level_finalize_topology()` (1565-1572),
  i.e. **after** `fill_ordinary_room`, so furniture and stairs keep their
  roomno.
* `test_check_room_refuses_a_taken_spot`: the answer is FALSE *either*
  way -- `!rn2(3)` returns FALSE at once (1455-1456) and the other 2/3
  shrinks the box (`goto chk`, 1459-1467) until `hix <= *lowx` (1432).
  Worth knowing: it is **not** "any non-STONE square fails the test".
* `test_check_room_accepts_free_rock`: C's argument order is
  `(lowx, ddx, lowy, ddy, vault)`; the port returns the resulting
  `(lowx, lowy, ddx, ddy)`.  ddx/ddy are the *deltas* to hix/hiy (C's
  `create_room` passes `w - 1`-style values through them, 1570/1574).
* `test_dig_corridor_connects_two_points`: the old comment ("C digs an L
  and turns whenever the two axis distances balance") was wrong -- C
  digs 4-adjacently, converts STONE -> CORR (or SCORR via
  `maybe_sdoor(100)`, which needs depth > 2) counting each square in
  `*npoints`, and turns on `!rn2(dix - diy + 1)` (2617-2621) or when the
  next square is already dug, so the run wanders.  `npoints == len(seen)`
  in practice (every converted square is reachable and no square is
  converted twice), which is why the lenient `>= len(seen) - 1` holds.
* `test_doors_carry_a_valid_state`: full `dosdoor` probability tree --
  DOOR: 2/3 D_NODOOR (D_ISOPEN if a shop door), else 1/5 D_ISOPEN,
  1/6-of-the-rest D_LOCKED, else D_CLOSED, then `| D_TRAPPED` only when
  not open, not a shop and `level_difficulty() >= 5 && !rn2(25)`
  (623-633); rogue level forces D_NODOOR (647-648); SDOOR: D_LOCKED when
  `shdoor || !rn2(5)` else D_CLOSED, `| D_TRAPPED` at
  `difficulty >= 4 && !rn2(20)` (665-672).  D_BROKEN is never written,
  and D_TRAPPED never stands alone -- exactly the six masks the test
  allows.
* `test_every_room_is_reachable_...` / `..._entered_through_a_door`:
  the vault is created **after** `makecorridors()` (makelevel 1313 vs
  1319-1345), which is *why* it has no door and no corridor; the way in
  is `makevtele()` (820-824, `makeniche(TELEP_TRAP)`, `!rn2(3)` and only
  when teleport works) or the Knox portal.  `make_niches` skips it too
  (`aroom->rtype != OROOM -> continue`, 750-751).
* `test_stairs_stand_on_free_room_floor`: `somexyspace()` only answers
  `isok() && !occupied() && typ in {ROOM, CORR, ICE}`, so the second
  stair can never overwrite the first (which is why "exactly one up and
  one down" is safe even when both land in the same room, phase 0 of
  `generate_stairs_find_room`).
* `_reachable()`: `flood_fill_rm` (mkmap.c 201-236) does reach diagonal
  neighbours, so the 8-connected flood matches C's own notion.
* `test_makelevel_builds_...` / `test_mkshop_...` / `test_mkzoo_...`:
  port-scope notes added -- `do_mkroom` is a stub, so only OROOM/VAULT
  rooms exist here; `mkshop`'s walk also skips rooms holding a stair and
  rooms whose door has no free inside square (`invalid_shop_shape`), and
  lights an unlit room before stocking; `mkzoo` = `pick_room(FALSE)` +
  `rtype`/`FILL_NORMAL`.

## Reusable facts (also in KEY_DISCOVERIES.md)

* `mkstairs`/`generate_stairs` ordering: **down first** unless
  `Is_botlevel()` (dunlev == dunlevs_in_dungeon), **up second** unless
  `u.uz.dlevel == 1`.
* `maybe_sdoor(chance)` = `depth > 2 && !rn2(max(2, chance))`; `dodoor`
  uses 8, `dig_corridor` 100.
* `rect.c`'s `split_rects` margin thresholds depend on `COLNO`/`ROWNO`
  (`old_r.hx < COLNO - 1 ? 2*XLIM : XLIM+1`, and `+4`), and its four
  piece tests are strict `>`; on a 40x20 port map vs C's 80x21 the
  bottom/right pieces differ in one off-by-one case (10,5,20,10 carve
  gives C a `ly = 12` rect and the port none) -- the test's assertions
  hold under both.
