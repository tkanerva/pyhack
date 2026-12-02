# Session log: `tests/test_mkroom.py` (verified)

Ground truth read: `src/mkroom.c` -- `isbig` 41-48, `do_mkroom` 51-92,
`mkshop` 94-216 (the room loop 158-179 is the part that matters here),
`pick_room` 219-241, `mkzoo` 243-254, `mkswamp` 529-574 (its room pick is
a bare `rooms[rn2(nroom)]`, NOT `pick_room`), `shrine_pos` 576-605,
`mktemple` 607-629, `nexttodoor` 632-647, `has_dnstairs` 649-660,
`has_upstairs` 662-673, `somex`/`somey` 675-685, `inside_room` 686-697,
`somexy` 703-750, `somexyspace` 753-766, `search_special` 774-790,
`invalid_shop_shape` 1042-1106; plus `src/mklev.c` `do_room_or_subroom`
230-301, `add_room` 303-319, `pos_to_room` 1679-1691, `occupied`
1809-1815, `generate_stairs_find_room` 2223-2249, `generate_stairs`
2251-2286.

No assertion was *numerically* wrong this time, but one whole test name +
docstring was (nexttodoor), one docstring stated the opposite of the C
rule (a doorless room *can* be picked), one room was mislabelled, and
three tests were too weak to notice a wrong port.  Everything is now
C-true.

## Corrections made (wrong docstring / name / comment)

* `test_nexttodoor_looks_at_the_eight_neighbours` -- **not** eight
  neighbours.  `nexttodoor` (mkroom.c 638-645) loops `dx, dy = -1..1`,
  so it is the **3x3 box including the square itself** (`dx = dy = 0`),
  and it accepts `IS_DOOR(typ) || typ == SDOOR`.  Renamed
  `test_nexttodoor_looks_at_the_whole_3x3_box`; the two new assertions
  pin the centre square and the SDOOR arm (mkswamp's `!nexttodoor` test
  is what keeps pools away from secret doors).
* `test_pick_room_will_take_a_multi_door_room_occasionally` -- the
  docstring claimed "a room with no door at all never is [accepted]".
  False: the gate is `if (sroom->doorct == 1 || !rn2(5) || wizard)`.
  `doorct == 0` simply fails the `== 1` half and falls through to the
  same `!rn2(5)`, i.e. **a doorless room is picked 1 time in 5** (the
  `wizard` half needs a `doorct != 0` only in *mkshop*, not here).
* `test_pick_room_refuses_the_room_the_stairs_are_in` -- the docstring
  attributed the non-strict call to a shop.  The two callers are
  `mkzoo` (`pick_room(FALSE)`, mkroom.c 248) and `mktemple`
  (`pick_room(TRUE)`, 614); mkshop never uses `pick_room` at all (it
  walks `rooms[]` itself, 158-179, and refuses any stair room outright
  before demanding `doorct == 1`).
* `test_invalid_shop_shape_rejects_the_dead_end_square` -- the second
  room was called "a 2x3 room"; `add_room(m, 10, 4, 14, 6, ...)` is a
  **5x3** room (its west column, three squares, is what the door sees).
  The docstring now quotes C's own ASCII art (mkroom.c 1042-1049)
  instead of the invented `---`/`+..` sketch.
* `test_occupied_checks_traps_and_furniture_but_not_monsters` -- "items
  are the caller's job" understated it: `occupied()` never looks at
  monsters *or* objects (mklev.c 1812-1814); it is `t_at ||
  IS_FURNITURE || is_lava || is_pool || invocation_pos`, and mkswamp
  (mkroom.c 552) adds `!OBJ_AT && !MON_AT` on top.

## Strengthened (assertion too weak to catch a wrong port)

* `test_isbig_is_the_c_area_test` -- added the **boundary** room
  (`5x4 = 20`), because C is a strict `area > 20`; 16 and 30 alone
  cannot tell `>` from `>=`.  Also spells out the trailing
  `RoomType.OROOM, False` arguments.
* `test_somexy_for_an_irregular_room_uses_the_room_number` -- the old
  test marked a single `edge` square and drew 50 times, so a port that
  ignored `edge` still passed ~18% of the time.  Now **every** floor
  square is `edge` except (7, 6), so the 100 random tries must all miss
  and the **exhaustive bounding-box scan** (mkroom.c 718-723) has to
  produce (7, 6) -- a second C arm nothing pinned before.  Setting
  (7, 6) to `edge` as well then pins the `return FALSE` arm (port:
  `None`) when the box has no eligible square at all.
* `test_somexy_skips_subrooms` -- added the other half of the same C
  retry loop: `if (IS_WALL(levl[..].typ)) continue;`, so a picked
  square must be real ROOM terrain.
* `test_occupied_...` -- added a POOL and a LAVAPOOL square.  They are
  **two separate clauses** (`is_pool` stops at DRAWBRIDGE_UP, so
  LAVAPOOL is not a pool), which the old test never exercised.

## Documentation only (assertions untouched)

* `inside_room` (686-697): rectangular = `lx-1 .. hx+1 && ly-1 ..
  hy+1` (the wall ring counts); irregular = `!edge && roomno == (croom
  - svr.rooms) + ROOMOFFSET` (inside only).
* `somex`/`somey` (675-685) are `rn1(hx - lx + 1, lx)` / `rn1(hy - ly
  + 1, ly)` -- an inclusive draw over the floor rectangle.
* `somexy` (703-750) has three arms: irregular (see above), a room with
  `!nsubrooms` (**no terrain check at all** -- C's own 699-702 comment
  warns it can answer a wall square), and the subroom arm (retry while
  `IS_WALL` or `inside_room(subroom)`, up to 100 tries, then FALSE).
* `somexyspace` (753-766) = `somexy && isok && !occupied && typ in
  {ROOM, CORR, ICE}`, `while (trycnt++ < 100 && !okay)` -> up to 101
  draws, never an early give-up.
* `has_dnstairs`/`has_upstairs` (649-673) walk `gs.stairs` and ask
  `inside_room(sroom, stway->sx, stway->sy)`; the direction is the
  record's `up` field, never the terrain.
* `search_special` (774-790): `svr.rooms[]` then `gs.subrooms[]`, in
  order, first hit wins; the hit test is ANY_TYPE (-1: `rtype !=
  OROOM`), ANY_SHOP (-2: `rtype >= SHOPBASE`), or plain `rtype == type`.
* `pick_room` (219-241): random start in `rooms[]`, `nroom` steps with
  a wrap, skip `hx < 0` (return NULL) / `rtype != OROOM`; `!strict`
  skips `has_upstairs || (has_dnstairs && rn2(3))` while `strict` skips
  either stair; then `doorct == 1 || !rn2(5) || wizard`.
* `shrine_pos` (576-605): `lx + (hx-lx)/2`, `ly + (hy-ly)/2`, each with
  an extra `+1` only when that delta is ODD **and** `rn2(2)`; the
  fallback to `somexyspace` fires when `roomno != this room` or the
  terrain is not ROOM/ICE/CLOUD.  The 7x5 room in the test has even
  deltas, so C draws nothing there.
* `invalid_shop_shape` (1059-1106): reads only the room's **first**
  door (`svd.doors[sroom->fdoor]`), counts ROOM squares in the door's
  3x3 clipped to the room box (`insidect < 1` -> `impossible()` + TRUE);
  `insidect == 1` recounts the 3x3 around that lone square, skipping
  it, and answers TRUE when exactly one ROOM neighbour is left.
* `test_invalid_shop_shape_needs_a_door` pins a **port convention**, not
  a C question: mkshop only calls the function for `doorct == 1` (or a
  wizard's `doorct != 0`), and C would read `svd.doors[fdoor]` of some
  other room.  The docstring now says so instead of implying C answers
  False.
* `room_of_stair`: C has no such function.  `pos_to_room` (mklev.c
  1679-1691) is the primitive (`inside_room` over `rooms[]`, NULL if
  none) and the stair square comes from the `gs.stairs` record; the
  port bundles the two into one helper.
* `do_mkroom` (51-92) dispatch and `mkzoo` (243-254) =
  `pick_room(FALSE)` + `rtype = type` + `needfill = FILL_NORMAL`
  (nothing is stocked there; `fill_special_room` does it at the end of
  makelevel, which is why tests/test_zoo.py owns the stocking).

## Reusable facts (also in KEY_DISCOVERIES.md)

* `isbig` = `(hx-lx+1)*(hy-ly+1) > 20` -- strict, floor rectangle only;
  it is mkshop's "big rooms cannot be wand/book shops" gate.
* `mkshop` and `pick_room` are **different** room pickers.  mkshop
  walks `rooms[]` from index 0 and demands `rtype == OROOM`, no stair,
  `doorct == 1` (wizard: `doorct != 0` with SHOPTYPE set) and a
  non-dead-end shape; `pick_room` starts at a random room, accepts
  `doorct != 1`, and is only used by mkzoo (FALSE) and mktemple (TRUE).
  mkswamp picks `rooms[rn2(nroom)]` directly.
* `inside_room` is *ring-inclusive* for rectangles; every "is the stair
  in this room" / "is this square the subroom's" question therefore
  covers the wall ring too.
* `somexy` on an irregular room is the only place `levl[].roomno`
  matters to these primitives, and its fallback is a full bounding-box
  scan, so an irregular room with one eligible square always answers it
  (never FALSE unless the box is empty of eligible squares).
* `nexttodoor` includes the square it is asked about (dx = dy = 0).
