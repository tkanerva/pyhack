# HANDOFF lessons: Waves 187-195 (archived from HANDOFF.md, Wave 197)

These per-wave lesson blocks were compacted out of HANDOFF.md's §4 when
the file passed 1700 lines.  They stay here for the record; the wave
they describe is DONE and its own entry in CHANGES.md is authoritative.

**Wave 195 (pick_vibrasquare_location + the invocation-level makemaz arm) lessons**

- **C's do/while condition has the staircase test INSIDE it**
  (mkmaze.c 1081: `while ((stway = stairway_find_dir(TRUE)) && ...)`):
  with NO up staircase the loop exits after ONE draw (the first draw is
  the answer).  The port's `break` on `stway is None` comes AFTER the
  trycnt bump and BEFORE the validity test; the give-up bound is 1001
  candidates -> 2 * 1001 rn2 calls.
- **`invocation_lev` now takes C's d_level argument** (`dlev=None` =
  the hero's level, world.uz): makemaz asks about the level it is
  BUILDING (`DLevel(dnum=world.uz.dnum, dlevel=lev)`) while the hero
  may stand elsewhere.  hellfill's `_invocation_level(des)` keeps the
  default.
- **A Gehennom level-1 maze gets TWO up stairs** -- makemaz's own plus
  the branch staircase place_branch makes (the branch enters Gehennom
  downward, so its Gehennom end is an up stair).  The invocation level
  is NOT a branch end, so its pin is the "one up stair, no down stair"
  one.
- **An rn1-driven search needs a local `_Draws` stand-in** (rn2 pops a
  preset, rn1 = rn2(x) + y, `calls` counts them): conftest.SeqRng has no
  rn1, and the draw count is what catches the give-up bound.

**Wave 194 (juiblex + the swamp level_init) lessons**

- **`lvlfill_swamp`'s `c == 3` is ALWAYS true** on a fresh solid fill
  (the 2-step blocks never overlap -- a cell's three neighbours are
  never written before its own block) -> the `c == 3` -> `c >= 2`
  mutation is EQUIVALENT; mutate the `rn2(3)` switch arms instead.
- **C's swamp loop bounds clip via min():** `min(y_maze_max, ROWNO-2)`
  = 19 (y_maze_max is 20) -> the last y is 18.
- **`place:set(04,02)` is the argc==2 arm of `l_selection_setpoint`
  (nhlsel.c 171-176): a NEW selection + a `get_location_coord`
  setpoint** -> the port builds `Selection(w, h)` and does
  `cvt_to_abscoord` per point.  `place:rndcoord(1)` is the METHOD form
  -> `removeit=True`, and its Lua answer is FRAME-RELATIVE (413-421) ->
  `cvt_to_relcoord` before the des call.
- **`do_room_or_subroom` CLAMPS the room rectangle** (`hy >= ROWNO-1`
  -> `ROWNO-2`): juiblex's region (0,0,50,17) with the lair frame
  (15,3) lands as the room record (15,3,65,19), not ...20.
- **nhlib's `shuffle` is `core.nhlib.shuffle(rng, seq)`** (the Knuth
  downward loop with `math.random(i)` = `1 + rn2(i)`); do NOT reuse the
  port's `Rng.shuffle` (a different algorithm).
- **The `level_init` styles now live: solidfill / mines / mazegrid /
  maze / swamp** -- only `rogue` (and `none`) stay named phase-0 gaps.

**Wave 193 (baalz) lessons**

- **`des.frame` STAYS on the fragment after a `des.map` WITHOUT a
  contents callback** (C's `lspo_map` resets `reset_xystart_size()`
  only when `has_contents`, sp_lev.c 6318-6322).  baalz is the FIRST
  landed program that relies on it: `non_diggable(selection.area(...))`
  / `mazewalk(00,06)` / `stair(44,06)` / `door(00,06)` / the monster
  rows all read FRAGMENT coordinates -> (29,5) + (x,y).  Pin the frame
  itself (wrap `core.des.map_` and read `des.frame` right after).
- **The byte-exact gate should compare WIDTHS too** for a padded
  fragment: `ljust(N)` keeps C's `str_lines_maxlen` wid (49 here);
  compare `len(lr) == len(pr)` as well as the rstrip compare.
- `des.door("locked", 00, 06)` with x=0 is a FRAGMENT coordinate (the
  port's bounds gate is `1 <= ax < width`, 29 passes).

**Wave 192 (orcus + asmodeus) lessons**

- **A ``des.map`` WITHOUT a contents callback leaves ``des.frame`` on
  the fragment** -- C's ``lspo_map`` resets ``reset_xystart_size()``
  ONLY for ``has_contents`` (sp_lev.c 6318-6322).  Every later des call
  on that level is therefore FRAGMENT-RELATIVE.  orcus / asmodeus both
  reset it (contents callbacks); **juiblex's three map fragments do
  NOT**: its ``place:set(04,02)`` / ``des.region({region={00,00,50,17}})``
  / ``des.feature`` run against the LAST fragment's frame (the 51x18
  ``center`` fragment -> xstart 15, ystart 3 by the odd-bump + the
  y-overflow arm).
- **``des.region(selection.area(...), "unlit")`` is C's argc-2 arm**
  (lspo_region 5623-5641): it writes ONLY the lit flags (NO room
  record) and does not grow (only ``"lit"`` grows).
- **``selection.area`` goes through ``get_location_coord``** -> the
  frame's xstart/ystart IS added; copy wizard1's per-file ``_area``
  helper (``Selection(...).area(ax1, ay1, ax2, ay2)`` after
  ``cvt_to_abscoord``).
- **A ``des.door("nodoor", x, y)`` row still writes a DOOR tile with
  mask 0** (C's sel_set_door writes the terrain).
- **A ``"sanctum"`` altar outside a TEMPLE room gets NO AM_SHRINE /
  AM_SANCTUM bit** (create_altar 2477 returns early) -- pin altarmask
  0; the port's named shrine skip is a no-op here.
- **``fill_empty_maze`` (the stocked mazewalk) inflates the counts:**
  probe-seed orcus = 21 traps (8 dat + 13 fill) / 57 monsters (31 dat
  + 26 fill) / 114 floor objects; asmodeus = 19 traps / 15 monsters.
  Pin the MEASURED totals (a dat-row count would fail).
- **The protected selection ORs overlap:** asmo1 (15..35) and asmo2
  (35..67) share column 35 (rows 9..13) -> 405 + 252 + 165 - 5 = 817.
- **``TrapType`` is not orderable** (``sorted`` raises TypeError) --
  count through a list + ``.count``.
- **The cheap measurement shape for a new level program:** a
  throwaway ``tests/test_zz_tmp_probe.py`` with ``assert False,
  "\n".join(facts)`` (facts LAST -- the runner cuts the message's
  HEAD), run with ``keyword=``; wrap ``core.des.map_`` to record the
  returned selection's bbox (the origin pin) and ``nhlib.hell_tweaks``
  to record the protected selection's numpoints.

**Wave 191 (the wizard tower) lessons**

- **`des.door({ state="secret", wall=w })` keeps the D_SECRET bit in
  the mask:** C's create_door writes `levl[x][y].doormask = dd->mask`
  (sp_lev.c 1805) with mask = D_SECRET (32) -- UNLIKE the sel_set_door
  path (the Wave-167 rule), which strips the SECRET bit (mask 0).
  Pin `DoorMask.SECRET` for a create_door secret door.
- **The wizard fragments' `x` column is MAX_TYPE -> SKIPPED by
  `map_`:** `map_sel` = 29*13 - 13 = 364 -> the protected capture is
  769 = 405 + 364 (the same `bounds2` 1275 as fakewiz).
- the moat-ring bbox measures the origin: wizard1 (38,7)-(44,13),
  wizard3 (33,9)-(39,15) -> both (25, 5) (xstart 2 + (78-2-29)/2 = 25;
  ystart 4 -> the odd-bump -> 5).
- the wizard3 `percent(50)` arrival-chamber gate FAILED on the
  `probe` seed -> the secret door sits on the room's NORTH wall
  (45,10), not the west.
- `des.ladder(dir=, x=, y=)` writes LADDER terrain + a ladder
  stairway (des.py 1228-1232) -- pin `s.is_ladder` + `s.up`.
- **the Gehennom dat set is 14 files** (valley, sanctum, juiblex,
  orcus, asmodeus, baalz, wizard1-3, fakewiz1-2, tower1-3) -- the
  earlier §2/§5 "13" count read one low (corrected in Wave 191).

**Wave 190 (the fakewiz pair) lessons**

- **`hell_tweaks` needs the dungeon topology:** it reads `u.depth`
  (`core.dungeon.depth` -> `world.dungeons[...]`); a bare `make_world`
  world raises IndexError.  Use the Wave-187 shape:
  `init_dungeons(w, RND.Rng(seed))` then `w.uz = DLevel(dnum=<the
  Gehennom dnum>, dlevel=3)`.
- **`LevRegion.rtype` is an INT, not the enum** (`LevelRegionType(r.rtype)`
  to compare).  And the lregion ORDER is the Lua's call order:
  `stair-up` -> LR_UPSTAIR = 1, `stair-down` -> LR_DOWNSTAIR = 0,
  branch, tele, portal.
- **A masked `protected`-area mutation needs a CAPTURE pin:** the
  terrain-count pins cannot see a wrong `hell_tweaks` argument when
  the seed's pools never land on the difference.  Wrap
  `core.nhlib.hell_tweaks` with `monkeypatch`, record
  `sel.numpoints()` + `sel.getpoint(x, y)`, and pin the MEASURED
  number (fakewiz: 486 = 1680 - 1275 + 81; the `| map_sel` mutation
  leaves 405).
- the mazegrid `match("-")` bounds -> `fillrect` is the Wave-187
  `_hell2` shape (whole-level frame, `cvt_to_abscoord`).

**Wave 189 (Vlad's Tower) lessons**

- **`D.map_(des, _MAP, halign=..., valign=...)` is NOT the table form:**
  the positional STRING arm wins and the kwargs are IGNORED (the port
  sets `lr = tb = SPLEV_CENTER`) -- a 15-wide half-left fragment landed
  at xstart 33 instead of 17 (the Wave-189 first draft; the MEASURED
  frame caught it).  Use `map=_MAP` for the table form.
- **MEASURED origins:** half-left + center is (17, 5) for a 15-wide
  11-tall fragment AND for a 19-wide 13-tall one (xstart 16 -> the
  odd-bump -> 17; ystart 4 -> the odd-bump -> 5).
- **`nh.is_genocided(name)`** (nhlua.c 962-980) is name_to_mon then
  `world.mon_state.mvitals[i].mvflags & G_GENOD` (the helper is
  `core/levels/tower1._is_genocided`).
- **`waiting=1` sets STRAT_WAITFORU** (des.py 2697-2699); a `&` demon
  (Vlad) carries it too from makemon's own strategy
  (STRAT_APPEARMSG | STRAT_WAITFORU) -- a WAITFORU pin must budget it.
- **`des.monster({ x=, y= })` with NO id is a RANDOM species** (C
  leaves id and class at NON_PM -> makemon(None)).
- the mapfrag legend's `\` is THRONE (tower1 row 5) and `S` is SDOOR
  (after sel_set_door's SECRET strip the door_mask is 0) -- the tower1
  fragment uses both.
- **`TrapType` is NOT orderable** -- sort a trap pin by `pos`
  (`sorted((t.trap_type, t.pos))` raises TypeError).

**Wave 188 (the Val-strt fix) lessons**

- **`pools:set()` in a dat file is C's argc==1 setpoint arm** (nhlsel.c
  167-196): the method form of `selection.set(pools)` -- it packs the
  (-1,-1) RANDOM coordinate (SP_COORD_PACK_RANDOM) and draws a random
  ANY_LOC square (two rn2 draws through get_location_coord:
  x = 1 + rn2(79), y = rn2(21) on the whole-level frame).  ALWAYS pass
  `des._pack(-1, -1)` (sp_coord_pack_random) for a random coordinate;
  a bare `des._loc(-1, -1, ANY_LOC)` packs `sp_coord_pack(-1, -1)` =
  the (255,255) coordinate -- a no-op setpoint (the Wave-187 bug).
  `core.nhlib.random_square(des)` IS that random point (public now).
- **`selection.grow(selection.set(selection.new()), dir)` is NOT a
  grow from an empty selection:** the arg is a FRESH ONE-POINT
  selection (one random square) -- the grow adds that point + its
  neighbour.  `core.nhlib.set_new_grow(des, dir)` (public now -- the
  same helper `hell_tweaks` uses).  Wave 178's "an empty selection's
  west / north grow adds nothing" reading was true of the PORT's
  `empty` stand-in only, never of C.
- **A "no-op by construction" reading of a Lua block is a
  hypothesis:** after Wave 187 corrected the setpoint arm, the
  Val-strt block's "the grows add nothing" conclusion was wrong too
  (the same lesson, one call deeper).  Re-measure a block after any
  correction to a helper it calls.
- **The `probe` seed's Val-strt pool shape** (the re-grounded pin):
  15 LAVAPOOL squares (the position list), a 103-square POOL ring and
  1232 ICE squares (was 0 / 0 / 1350); the lit count moved 1520 ->
  1521 (the extra draws shift the stream for everything after).

**Wave 187 (the fillers) lessons**

- **`selection.set(selection.new())` is NOT an empty selection** --
  the argc==1 arm of `l_selection_setpoint` (nhlsel.c 167-196) packs
  the (-1,-1) RANDOM coordinate and draws a square (two rn2 draws
  through get_location_coord).  (The valstrt leak it found is FIXED --
  Wave 188 above.)
- **`selection.negate()` with NO argument** is the argc==0 arm of
  `l_selection_not` (nhlsel.c 265-268): a NEW ALL-ONES selection (the
  whole map) -- `core.nhlib.whole_map`.
- **The frame rule, three ways:** C's `rndcoord` answer is
  FRAME-RELATIVE (the wrapper subtracts xstart) but the port's is
  ABSOLUTE; `randline`'s coordinates go back through get_location_coord
  (so the port's absolute pair passes straight through);
  `sel:iterate()` hands the callback a FRAME-RELATIVE pair while the
  port's iterate yields ABSOLUTE -- convert back with `cvt_to_relcoord`
  before a des call (now also in `hell_tweaks`' boulders loop).
  `selection.area` / `fillrect` / `rect` convert EVERY corner through
  get_location_coord -> FRAGMENT-RELATIVE (`_area(des, ...)`); in
  hellfill variant 2 the whole-level frame's xstart = 1 IS added to the
  bounds' absolute lx (C's shift, keep it).
- **`des.level_init`'s `deadends` field is NEGATED** into create_maze's
  rmdeadends (C `lspo_level_init` 3875: `rm_deadends =
  !get_table_boolean_opt(L, "deadends", TRUE)`); the default is
  rm_deadends FALSE.
- **`makemaz`'s create_maze gate** is C 1200-1204:
  `if (!Invocation_lev && rn2(2)) create_maze(-1,-1,!rn2(5)); else
  create_maze(1, 1, FALSE)` -- the rn2(2) draw and the `!` were both
  missing in the Wave-184 port.
- **A mines fill with `walled and joined` CLEARS is_maze_lev** and sets
  is_cavernous_lev (mkmap.c 481-484): a "mazelevel" flag set BEFORE the
  mines init is gone afterwards.  C's `lvlfill_solid(filling, 0)` that
  splev_initlev runs first is overwritten by `init_map(bg_typ)` two
  lines later -- a no-op.
- **Lua's `for i = 1, math.random(a, b)` evaluates the bound ONCE** (the
  port: `for _ in range(rng.randint(a, b))`); `math.random(n)` (1 arg)
  is `1 + rn2(n)` (`rng.rnd(n)`); the 0-based `math.random(0, n)` is
  `rn2(n + 1)`.
- **A Lua `and` short-circuits**: `wallterrain[1] == "F" and
  percent(80)` draws nothing when the first half is false (then the
  `elseif`'s percent(25) DOES draw) -- Python's `if ... elif` is the
  same shape.
