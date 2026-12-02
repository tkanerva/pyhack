# Session log: `tests/test_mkmap.py` (verified)

Ground truth read: `src/mkmap.c` in full -- `init_map` 23-34,
`init_fill` 36-51, `get_map` 54-60, `dirs[]` 62-65, `pass_one` 67-96,
`pass_two` 100-121, `pass_three` 123-144, `flood_fill_rm` 152-242,
`join_map_cleanup` 245-255, `join_map` 257-328, `finish_map` 330-363,
`remove_rooms` 378-409, `remove_room` 411-436, `litstate_rnd` 442-448,
`mkmap` 450-476; plus `src/sp_lev.c` `wallify_map` 2865-2892,
`dig_corridor` 2549-2664, `splev_initlev` 2982-3012, the
`des.level_init` defaults 3864-3881, and the irregular-room
`flood_fill_rm` caller 5685-5693; `src/mklev.c` `do_room_or_subroom`
230-301 and `add_room` 303-319; `src/mkroom.c` `somex`/`somey`
675-685, `somexy` 703-750; `include/global.h` COLNO 80 / ROWNO 21.

Four assertions were **wrong** (one of them a whole block about rooms), one
test had **no assertions at all**, one was **vacuous** once the room list
is empty, and several docstrings were wrong.  Everything below is now
C-true.

## Corrections made (assertions that were wrong)

* **A cavern level has NO rooms.**  `join_map` builds one `add_room(...)`
  record per flood-filled blob, but only as scaffolding for the corridor
  dig, and `join_map_cleanup` (mkmap.c 245-255) then resets
  `svn.nroom = 0`, wipes every `levl[].roomno` back to `NO_ROOM` and
  re-runs the `hx = -1` sentinel.  The old test asserted
  `assert m.rooms` + every room `irregular`/`OROOM` -- that pinned a
  state that only exists *inside* join_map.  It now asserts the opposite
  (`m.rooms == []`, every tile `roomno == NO_ROOM`).  Consequence for
  the whole level: `finish_map`'s `rlit` loop iterates 0 rooms,
  `level_finalize_topology`/`topologize` has nothing to stamp, and
  neither `fill_ordinary_room` nor `fill_special_room` ever stocks it --
  which is exactly why `dat/minefill.lua` places its monsters, objects
  and traps with `des.monster` / `des.object` / `des.trap` over the
  whole map instead.
* `test_every_room_of_a_cavern_is_joined` was therefore **vacuous** (the
  loop over `m.rooms` never ran once the room list is empty).  Renamed
  `test_every_blob_of_a_cavern_is_joined` and rewritten to the real
  invariant: the reachable set from any floor square covers **all**
  floor squares -- the cavern is one component.  That is C-true because
  `somexy` on an irregular room only answers a `!edge && roomno == idx`
  square (mkroom.c 709-725: 100 random tries, then an exhaustive scan),
  so both corridor endpoints are genuine blob floor, and `dig_corridor`
  walks 4-adjacently.
* `test_lit_cavern_lights_the_floor_and_the_rooms` -- the `rlit` half
  could not hold (no rooms to light).  Renamed to
  `test_lit_cavern_lights_the_floor`, keeps "every ROOM square is lit"
  and adds `m.rooms == []`.  `test_unlit_cavern_stays_dark` lost its
  (vacuous) `any(room.rlit)` line.
* `test_init_map_resets_every_square` -- **`init_map` does not clear
  `edge`**.  C (mkmap.c 23-34) rewrites exactly three fields of every
  square in columns 1..COLNO-1, rows 0..ROWNO-1: `roomno = NO_ROOM`,
  `typ = bg_typ`, `lit = FALSE`.  The old assertion
  `assert not tile.edge` pinned a fourth reset that does not exist
  (harmless in practice only because a fresh level's `edge` bits are
  already 0).  Replaced with the opposite, C-true statement: a stale
  `edge` survives `init_map` -- and with the second half of the same
  loop bound, **column 0 is never visited** (the same "column [0] is
  off limits" rule that `sp_lev.c`'s `reset_xystart_size` spells out),
  so a tile planted at (0,5) keeps its `typ` and `roomno`.
* `test_flood_fill_marks_a_shared_wall` -- **the test asserted
  nothing**, it only called `flood_fill_rm` twice on *one* region
  (both calls started at (2,5), and the second just re-stamped the same
  squares, so no `SHARED` square could ever appear).  Rewritten to the
  real C case: two irregular rooms whose floor rows are separated by a
  shared wall row (row 5 x 2..5, `HWALL` row 6 x 2..7, floor row 7
  x 2..7).  The first fill stamps the wall ring with `ROOMOFFSET`, the
  second finds it already claimed and sets **`SHARED`**
  (mkmap.c 186-191: `if (roomno == NO_ROOM) roomno = rmno; else if
  (roomno != rmno) roomno = SHARED;`), while each room's own floor keeps
  its own number.  `count` values 4 and 6 pin that walls are *not*
  counted in `n_loc_filled`.
* `test_pass_one_kills_a_lone_square_and_fills_a_gap` -- the added
  third assertion originally pointed at (14,5), which the test itself
  had just painted ROOM; it now pins the genuine `default` arm at
  (15,5) (background with exactly 3 foreground neighbours -> left
  alone, `case 3,4: break`).

## Strengthened (assertion was too weak to catch anything)

* `test_get_map_reads_outside_the_level_as_background` -- the three
  assertions queried a map that was **already** all-STONE, so they were
  true whether or not `get_map` bounds-checked.  The map is now all
  ROOM: the four out-of-box probes still have to answer `bg_typ`, and
  four in-box probes (including the inclusive corners `(1,0)`,
  `(WIDTH,*)`, `(*,HEIGHT-1)`) have to answer the real tile.
  `get_map` is `col <= 0 || row < 0 || col > WIDTH || row >= HEIGHT ->
  bg_typ`, so column 0 is out but column 1 is in.
* `test_walled_cavern_is_surrounded_by_walls` -- `walls > 0` only proved
  that *something* was walled.  Now it runs the same seed twice
  (`walled=False` / `walled=True`) and asserts (a) every square whose
  type differs is a STONE -> HWALL/VWALL conversion, i.e. `wallify_map`
  never touches the floor and never invents any other type, and (b)
  every ROOM square has floor or a wall (`is_wall()`) in all eight
  neighbours -- the cavern really is enclosed.
* `test_lit_cavern_lights_the_floor_and_the_rooms` -- `lit > 0` became
  "**every** ROOM square is lit".  C (finish_map 343-353) lights every
  `fg_typ` square, every passable `bg_typ` square, every wall when
  `walled`; the `rlit = 1` loop that follows runs over zero rooms.
* `test_unlit_cavern_stays_dark` -- unchanged assertion (`lit = 0` ->
  nothing lit); the docstring now says where that comes from
  (`litstate_rnd(0)` returns 0; the only squares finish_map lights
  unconditionally are LAVAPOOL, which the automaton never makes).
* `test_flood_fill_marks_the_walls_around_an_anyroom_fill` -- added
  "the ring is lit only when the fill is" (`if (lit) levl[ii][jj].lit =
  lit;` is inside the ring loop).
* `test_mkmap_builds_a_walkable_cavern` -- the `is_cavernous_lev`
  assertion only holds for `walled && join` (mkmap.c 470-473), so the
  call now passes `walled=True` explicitly instead of relying on the
  port's default keyword values.

## Documentation only (assertions untouched)

* `litstate_rnd`: `litstate < 0 -> rnd(1 + abs(depth(&u.uz))) < 11 &&
  rn2(77)`, i.e. 1 chance in 77 *and* only below depth 11; any other
  value is returned unchanged.  The short-circuit is real: `rnd` >= 11
  never draws the `rn2(77)`.
* `init_fill`: `limit = (WIDTH * HEIGHT * 2) / 5`, and `count` only
  increments on an actual bg -> fg conversion, so the fill lands on the
  limit **exactly** (40%); draws are `rn1(WIDTH - 1, 2)` for x
  (2..WIDTH) and `rnd(HEIGHT - 1)` for y.
* `pass_one`: `case 0,1,2 -> bg`, `case 5..8 -> fg`, `default` (3, 4)
  no-op; every neighbour is read through `get_map`, so out-of-box
  neighbours count as background (that is what erodes the CA's border).
  N_P1_ITER = 1, N_P2_ITER = 1, N_P3_ITER = 2 (`mkmap` 438-440).
* `flood_fill_rm`: C keeps the box in the globals
  `gm.min_rx/min_ry/max_rx/max_ry` and **every caller seeds them with
  the start square first** (join_map 270-272, sp_lev 5686-5687) -- which
  is why a fresh call answers the region's own box; `max_rx` is
  `nx - 1` ("nx is just past valid region"), `n_loc_filled` is never
  reset inside the function, and `lit` is passed straight through
  (join_map uses FALSE).
* `join_map`: rooms are `add_room(min_rx, min_ry, max_rx, max_ry, FALSE,
  OROOM, TRUE)` + `irregular = TRUE`; `special = TRUE` means
  `do_room_or_subroom` does **not** paint the wall ring or the floor at
  all (so `rlit` stays 0 and the records are pure bounding boxes), and
  `join_map_cleanup` deletes them again -- the room bookkeeping of a
  cavern is temporary.  A blob of `n_loc_filled <= 3` is erased back to
  `bg_typ` instead of becoming a room.  Corridors are dug with
  `ftyp = fg_typ` (ROOM), not CORR -- so a mkmap cavern has **no CORR
  and no doors at all** (`SCORR` needs `ftyp == CORR &&
  maybe_sdoor(100)`, dig_corridor 2597).  The join is a *chain*: every
  room is dug to the previous `croom`, so the level is one component.
* `finish_map`: the lava lighting and the `icedpool` stamping run even
  when `lit` is off; `mkmap` never makes lava, so an unlit cavern is
  completely dark.
* `remove_rooms`: **no caller in NetHack 5.0** (the old ASCII MAP
  overlay used it; the Lua loader calls `map_cleanup` + `wallification`
  instead), so the port's STUB is right and only its docstring needed
  fixing.  It works on the half-open region `lx <= x < hx`.

## Reusable facts (also in KEY_DISCOVERIES.md)

* mkmap's dimensions are compile-time: `WIDTH = COLNO - 2` (78),
  `HEIGHT = ROWNO - 1` (20); the working area of `get_map`/`pass_*` is
  x 1..WIDTH by y 0..HEIGHT-1, `init_map` covers x 1..COLNO-1,
  y 0..ROWNO-1, and `init_fill`/`join_map`/`pass_*` start at x 2 because
  column 1 is the wall/edge column.  A port must substitute the map's
  own size (`width - 2`, `height - 1`) -- on the 40x20 test map the fill
  limit is `38 * 19 * 2 / 5 = 288`.
* `wallify_map(x1,y1,x2,y2)` (sp_lev.c 2865): only STONE squares are
  rewritten, only when a ROOM (or CROSSWALL) square sits in their 3x3
  box, and only into HWALL (neighbour in another row) or VWALL (same
  row).  Corners are **not** assigned here -- the display's `wall_angle`
  derives them from `seenv`.
* the room-index invariant of join_map's rooms: `rmno = svn.nroom +
  ROOMOFFSET` *before* `add_room`, so `rmno - ROOMOFFSET` is the new
  room's index; `somexy` reads exactly that stamp to find blob floor.
  Both are gone after `join_map_cleanup` (roomno back to NO_ROOM, nroom
  back to 0), i.e. levl roomno is only meaningful inside join_map here.
