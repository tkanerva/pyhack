# HANDOFF

## 1. Task & scope
Port NetHack (C, cloned at `../NetHack`) to pyhack, following the
PLAN-*.md specs and ARCHITECTURE.md's "Suggested next steps" queue.
**Everything in the port must hold true to the original C NetHack:
where C and a pinned test disagree, C wins and the test is re-grounded
(ever documented, never silently).**

Per-session history lives in CHANGES.md (one entry per wave) and
`done/`; this file only carries the current state and the lessons that
still bind.

## 2. Status

**Wave 196 (`fixup_special`'s LEVEL-IDENTITY ARMS -- `baalz_fixup` +
the `gb.bughack` box + the stronghold graveyard / Mine Town flags +
the `fix_wall_spines` locale fix): LANDED.**
`core/dungeon.py`'s `on_special_proto` + `is_medusa_level` /
`is_stronghold` / `is_baal_level` (C: the Lcheck macros, resolved
through `find_level`); `core/splev.py`'s `gb.bughack` pair (`BugHack` /
`BUGHACK`, C's decl.c 227-229 initial value) + `within_bounded_area`,
read by `wall_cleanup` (the box skip) and `fix_wall_spines` (`iswall`
inside); `fixup_special(world, map_, rng)`'s identity chain (the
stronghold graveyard, the baalz arm, the Mine Town `has_town`; four new
SKIP rows for the water / air, medusa, quest-cleric and ransacked
arms); `core/mkmaze.py`'s `baalz_fixup` (mkmaze.c 474-566 verbatim:
the inarea / delarea boxes, the POOL -> HWALL writes, the IRONBARS
eyes, the padded wallification, the two rear-leg corner fixups with
`m_at` + `rloc`, the reset); `LevelFlags.has_town` + `World.ransacked`.
**AND the C-fidelity fix: `fix_wall_spines`' `locale` is C's
`[column][row]`** (it had been built row-major since Wave 155; one pin
had measured the transposed answer and is re-grounded).
`tests/test_fixup_special.py`: 15 new pins (the predicates, the two
flags, the baalz delegation + the MEASURED baalz run, the synthetic
baalz_fixup incl. the corner arm / rloc / ironbars eyes, the two
bughack effects).  Suite: 4072 green + 64 skipped (was 4057 + 64);
5 mutations, 5 caught.  Ledger: +4 rows, +1 token (`leaderboard`).

**Wave 195 (THE INVOCATION LEVEL'S VIBRATING SQUARE --
`pick_vibrasquare_location` + makemaz's Invocation_lev arm): LANDED.**
`core/mkmaze.py`'s `pick_vibrasquare_location` (mkmaze.c 1041-1093: the
`rn1(67, 7)` / `rn1(11, 6)` margin draw, the 1000-try give-up, the
do/while's six disjuncts, the `map_.inv_pos` write) + `invocation_pos`
(hack.c 981-986) + makemaz's invocation arm (1211-1217),
`core/stairs.py`'s `stairway_find_dir`, `Map.inv_pos`, and
`core.dungeon.invocation_lev(world, dlev=None)`.  Suite: 4057 green +
64 skipped; 4 mutations, 4 caught.  **THE GEHENNOM ARC'S LAST NAMED
GAP CLOSED.**

**Waves 149-194 (PLAN-SPLEV phases 1-9 + the Quest's 65 programs and
their audits + the per-dungeon fillers + the Val-strt fix + Vlad's
Tower + the fake tower + the wizard tower + orcus / asmodeus + baalz +
the swamp lair `juiblex` = §6 row 11's 14 of 14):** see CHANGES.md's
per-wave entries; the level-program templates they left are in §3's
file list.

## 3. Files to read first (for the next wave)

1. **THE QUEST IS CLOSED (Wave 188 fixed its last defect); §6 row 11
   (Gehennom) IS COMPLETE (Wave 194, 14 of 14); its last named gap --
   the invocation level's vibrating square -- landed in Wave 195
   (`core.mkmaze.pick_vibrasquare_location` + makemaz's Invocation_lev
   arm + `Map.inv_pos`); and Wave 196 made `fixup_special`'s
   level-identity chain LIVE (`core.dungeon.on_special_proto` +
   `is_medusa_level` / `is_stronghold` / `is_baal_level`,
   `core.splev.BUGHACK`, `core.mkmaze.baalz_fixup`, the stronghold
   graveyard and the Mine Town `has_town`; four identity arms keep
   their SKIP rows).**  PLAN-SPLEV phase 9 is COMPLETE (Wave 187);
   phase 10 (Sokoban / Gehennom / the Quest / the Planes) is not
   started.  THE NEXT WAVE IS A CHOICE (ask, or take the first):

   a) ARCHITECTURE.md's items 8-10: the endgame surface and the gods
      (item 8: the Amulet, the planes, `src/pray.c` -- `#pray` /
      `#offer` still answer the misaligned-shrine refusal); one home
      per C function (item 9: `core/weapon.py`'s 11 stubs,
      `core/worn.py`'s 16 `<Type>_on` / `<Type>_off` stubs); the ring /
      `#adjust` / loot-menu residue (item 10);
   b) a further Quest / Gehennom fidelity sweep (cheap -- the Wave-186
      dat-audit probe is the reusable shape);
   c) PLAN-SKELETON.md -- the user deferred it until the Quest work is
      done; the Quest IS done (Wave 188 closed it), so it is live again
      for a user decision (the last session kept it deferred);
   d) the remaining named gaps a level program can hit: `fixup_special`'s
      LAST FOUR identity arms (the medusa leaderboard statues -- needs
      `mk_tt_object` + the scoreboard names, token `leaderboard`; the
      ransacked Mines' `stolen_booty` -- the orc gang, token `towns`;
      the quest cleric's graveyard flag -- token `roles`; the water /
      air level's `setup_waterlevel` -- token `sanctum-endgame`), the
      makemaz protofile registry, makemaz's production caller,
      `mkinvokearea`, or the phase-10 leftovers.

   Read first for (a): ARCHITECTURE.md 742-955 (the queue), and
   `core/priest.py` (`do_pray` / `do_offer`'s refusals; the STANDING
   `pray-system` token), `core/worn.py` / `core/weapon.py` (the stub
   lists in their docstrings), `core/rings.py` +
   `done/README.md`'s PLAN-RING row.  Read first for (d):
   `core/splev.py`'s `fixup_special` (the Wave-196 identity chain + its
   four remaining SKIP rows), `core/mkmaze.py` (`baalz_fixup` /
   `create_maze` / `makemaz` / `pick_vibrasquare_location`),
   `core/dungeon.py`'s predicates, `core/mkobj.py`'s `mkcorpstat`
   (the medusa arm's `mk_tt_object` shape), C's `mkmaze.c` 649-685
   (the medusa statues) and 694-696 (`stolen_booty`, 798-870), and
   `mklev.c` 2413-2501 (`mkinvokearea`).  The SURVEYED standing skips that may
   surface: the `name=` personal object names (the standing oname
   skip), the `appear_as` arm (the standing mimic skip, des.py), the
   `christen_monst` monster `name=` arm (the standing mon-nam skip,
   des.py), and the makemaz protofile registry (`mkmaze.c 1129-1195 --
   needs proto-registry`).

2. **The C clone is at `NetHack/src` relative to the workspace root**
   (`/Users/topik/llm_workspace/NetHack/src`); `rust__read_source_lines`
   takes workspace-relative paths and rejects `../NetHack/...`.  Never
   read a C file whole -- read it SPAN BY SPAN from
   `nethack_index/symbols/*.json` (the record's `span` array is exact;
   a grep line number is the JSON line, not the C line).  C macros live
   in `NetHack/include/*.h`.
3. **The marking-pass / skip ledger:** one verified
   `SKIP: <c file> <span> — needs <machinery> — <what>` row per deferred
   branch, in the module / function docstring or as a `# SKIP:` comment
   at the code site.  `tools/list_skips.py` prints the ledger;
   `tests/test_skip_markers.py` gates the grammar (one line, single
   token).  The grammar's `cfile` is `[A-Za-z0-9_]+\.c` ONLY -- anchor a
   header-macro row at its nearest `.c` call site and put the header
   span in the note.  Check the symbol index for every callee BEFORE
   writing its row (a drafted row must be C-CHECKED; the module
   docstrings' spans are NOT authoritative).  Check the CURRENT ledger
   rows before adding a row (Wave 109); reuse a STANDING token when one
   fits.  A new token goes in `KNOWN_NEED_TOKENS`; a token whose last
   row closes goes to `LANDED_SYSTEMS` (keyed by token) and out of
   `KNOWN_NEED_TOKENS` in the SAME commit (the drift tripwire fails on
   either half).  Survey wordings: `named skip` / `dropped|STUB|needs`
   / `unported|deferred|reduces to|dead`.
4. **The mutation-check discipline (§4) applies to every new gate**:
   neuter it, run the keyword, restore, re-run.  Run the WHOLE new
   suite's keyword for the check, and finish with the no-paths
   whole-suite run before declaring the round green.  A masked mutation
   needs a STRENGTHENED pin.  Comments-only marking waves do no mutation
   check.
5. (Historical) The polymorph-adjacent templates of Waves 134-141
   (weight_cap / concealment / dogfood / re-read / gated-delegate
   shapes) were for the now-DONE polymorph queue -- see CHANGES.md if a
   future wave ever needs them.

## 4. Key discoveries (lessons that still bind)

**Wave 196 (fixup_special's level-identity arms: baalz_fixup, the gb.bughack box, the locale fix) lessons**

- **C's `locale[3][3]` in `fix_wall_spines` is `[column][row]`**
  (mkmaze.c 266-275): the port had built it ROW-major since Wave 155
  while `extend_spine` read C's `[col][row]` indices, so every
  wallification read the wrong neighbours.  NO terrain-count pin saw
  it; the single `fix_wall_spines` unit test had "measured" the
  transposed answer.  When a C 2-D table is `[col][row]` and the Python
  is a list comprehension over rows, the transpose is one line away --
  re-read C's assignment order, and when a pin is "measured, not
  derived" make sure the MEASUREMENT is against C's reading.
- **C's `gb.bughack` initial value is `{COLNO, ROWNO, 0, 0}`** (decl.c
  227-229) -- a box whose low corner is PAST the map (so
  `within_bounded_area` fails on its first test), and the sentinel
  `delarea.x1 == COLNO` that says "no corner recorded yet".  Zeros
  would swallow the first pool.  The port's maps vary in size, so
  `baalz_fixup` re-seeds the delarea sentinel from the map's own
  COLNO / ROWNO at its head (documented at the site).
- **The rear-leg corner fixup does NOT fire on the real baalz level**
  (measured on the probe seed: the two delarea squares come out TLWALL
  with a TDWALL below and a TLWALL with a TUWALL above -- neither
  matches C 542-552).  It is only observable through a SYNTHETIC map:
  monkeypatch `core.splev.wallification` with a fake writing the shape
  C's condition expects (TLWALL over TUWALL / TRWALL over TDWALL) and
  pin the corner + the `rloc` (C's RLOC_NOMSG is the port's
  `msg=False`; `m_at` is `world.monster_at` + the hero filter).
- **`build_level(w, w.map, rng, "baalz")` MIRRORS the level** for the
  probe seed (`flip_level_rnd`'s two `rn2(2)` rolls) -- the end-to-end
  boxes become (5,6,50,16) / (12,8,12,14) instead of (30,6,75,16) /
  (68,8,68,14).  Pin the PROGRAM-ONLY shape (+ `fixup_special`) for the
  box arithmetic (the Wave-161 lesson, again).
- **`world.uz` is the identity, `world.lev` the level's records:**
  the topology predicates read `world.uz`; `world.monster_at` (the
  port's `m_at`) filters on `world.lev`.  A fixture that sets only
  `uz` sees NO monsters on the level.
- **The port's `m_at` returns the hero** (it scans world.actors) --
  every C `m_at` site filters `is_hero`; `baalz_fixup`'s two do.
- **A C `if/else if` chain over level identity must be kept as a
  chain:** `fixup_special`'s arms are exclusive (medusa / quest cleric
  / stronghold / baalz / ransacked); an `if`-per-arm rewrite would let
  two fire.  The port keeps C's order with the unported arms as
  `pass` + a SKIP row.
- **`fixup_special` now takes `rng`** (C reads `rnd()` in the medusa
  arm and `rloc` in the baalz arm): every caller passes it
  (`load_special`); the two old test call sites were updated.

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

**House rules**

- **Verified tests are ground truth; a failing test is a core defect.**
  When C and a pinned test disagree, C wins: the test is re-grounded and
  the C span documented at the site, never silently.
- **The 0-based `randint(0, n - 1)` convention is a house rule.**  For
  `core.rnd.Rng` it IS C's `rn2(n)`; use the module's `_rn2()` adapter
  and grep `randint(1,` as a bug class.  `conftest.SeqRng` returns
  presets verbatim and has no `rn1` / `shuffle` (write a local
  stand-in); an empty `SeqRng` is the tripwire for a draw-free path.
  **`SeqRng(*values)` is VARIADIC** -- write `SeqRng(0, 0)`, not
  `SeqRng([0, 0])`; a 1-based caller is fed the 1-based value, a
  0-based one the 0-based one.  `rn2(x)` answers `preset % x`, so a
  preset EQUAL to the switch's width wraps to 0.
- **A test that only asserts "a hit happened" tests nothing** -- pin
  die boundaries; every latent fix needs a mutation check.
- **A masked gate is a fact, not a failure** (record it).  **A masked
  MUTATION needs a STRENGTHENED pin**: ask what the mutation makes
  unobservable and pin the C line that exposes it.
- **C's `rnl()` / `rn2()` cannot be called on the demo's rng**
  (`random.Random`): new code that can run on the demo map draws
  duck-typed through `randint(0, n - 1)` (`core.detect._rnl`,
  `core.throw._rnd`, `core.kick._rnl` precedent).
- **An empty grep result is a fact; never re-issue the same query.**
  There is no `is_hero()` function -- the hero is a `Monster` with the
  `is_hero` FIELD; the hp fields are `hp` / `max_hp`, the meal counter
  is `meating`.
- **Docs are not evidence -- grep the tree.**  A dead round's docs are
  a hypothesis (`git status` first).  A session can die after writing
  code but before committing: recover by verify -> read the diff ->
  fix-forward -> commit; trust the tree, not the docs.
- **Damage/state changes go through the producer->event pattern**:
  producers emit `DamageEvent` / `StatusEvent` / ... and
  `core.rules.process_events` / `run_effects` apply them; draws stay at
  C's call sites.  **A PURE compute arm is the exception: no rng, no
  events -- the return value IS the observable.**
- **A generator producer's ENTIRE callee chain must be pure**; flush
  its scratch batch first (`yield from _apply_now(events)`) and BEFORE
  every `return`.  A test that re-applies a returned list with
  `process_events` double-applies.
- **`world.monster_at` returns the HERO** (it scans `world.actors`;
  C's `m_at` never does) -- every C `m_at` call site must filter
  `is_hero`; it filters by `lev` (`make_monster` default lev 0 -- set
  lev=1; its id derives from the kind, so two same-kind fixtures
  collide).
- **C's `an()` is a real function** (`core.hacklib_inflection.an`,
  objnam.c 2138) -- use it for articles.
- **`dataclasses.replace` on a `PerMonst` row** (frozen) is the fixture
  recipe for a custom attack table / flag bits / cwt / difficulty.  Set
  `mnum` / `mdata` TOGETHER; a hand-set `mdata` on a human hero IS the
  Upolyd read (`rules.is_polymorphed` reads the row identity, not a
  flag) -- re-check every pre-existing pin that hand-sets `mdata`.
- **Fixture facts:** `make_monster` needs a kind with a MONSTER_STATS
  row (or explicit hp / max_hp / ac); a hand-built item needs its real
  `occlass` and the coarse `ObjectType` for `otype` (fine identity via
  `core.objects`); a bare `make_world` has no vision matrix (run
  `vision_recalc`, then force `viz_clear` -- `tests/test_monmove.py`'s
  `_fill_sight`; `tests/test_traps._seen` is the minimal shape).  A
  `can_see` pin needs `vision_recalc` + the IN_SIGHT bit
  (`w.vision.could_see[y][x] |= IN_SIGHT`; `viz_clear` gates the
  DISPLAY only).  `conftest.make_hero_poly(mnum=..., stuck=0)` is the
  polymorphed-hero fixture.
- **The port's `doname` ALWAYS carries the BUC word** for a fresh
  object ("an uncursed boulder") -- pin the port's rendering, not C's (a
  documented divergence).
- **A `SKIP:` marker must be ONE line and its `needs` field a SINGLE
  token**; reuse the EXISTING token when one fits (every new token
  moves the pinned count twice).  One duplicated `SKIP:` occurrence is
  one ledger row -- count occurrences, not C spans.
- **A module's docstring C spans are as stale as its prose** -- read
  `nethack_index/symbols/<file>.json` FIRST and re-derive every span
  from its `span` array.
- **A 5.9k-line C file cannot be read whole** -- read it SPAN BY SPAN
  from the symbol index.
- **A draw-stream shift EXPOSES pre-existing bugs** in branches the old
  stream never reached: when a wave changes a shared rng's consumption,
  run the WHOLE suite and treat a new failure as a real defect.
- **A wiring pin must budget the DELEGATE's draws after the pick.**  A
  producer that DISCARDS a delegate's events drops C's inlined pline
  stream -- return `(res, events)` when C's callee speaks inlined.
- **A plan's premise is a hypothesis -- run the plan's own verify
  gate.**  Grep the token before declaring the last row closed.  When
  a token's LAST row closes: add it to `LANDED_SYSTEMS` AND drop it
  from `KNOWN_NEED_TOKENS` in the SAME commit; a `LANDED_SYSTEMS` key
  with live rows makes the oracle test fail.
- **A ported arm can re-ground the previous wave's pins** -- re-run
  the previous wave's pins for the arm it touches before declaring
  green.
- **`make_monster`'s `mdata` is the ROW-or-None of the kind** (flat-stat
  kinds carry None) -- set the real row for a row-reading gate.
- **A table resolved from PM_NAMES must use the table's NEUTRAL names**
  (the C enum constants differ).
- **The port's rnd adapters are 0-BASED duck-types** (`core.makemon._rnd`
  is `_rn2 + 1`) -- a C `rnd(8)=5` is preset 4.
- **A gate's pin needs an UNCONDITIONAL call below it** (else the pin is
  masked).
- The polymorph queue's per-wave fixture notes (Waves 134-148) are
  historical -- see CHANGES.md.

**Level-program lessons (Waves 156-169 -- for the soko / gehennom / quest rows)**

- **The double-`level_init` lesson (Wave 168, CORRECTED in Wave 185):**
  the quest dat files call `des.level_init` TWICE -- a solidfill
  first, then the mines style (the upstream "kludge to init the level
  as a lit field" pattern, the Kni-strt shape).  C runs BOTH, and the
  first is NOT free: `splev_initlev` 2992-2993 resolves the omitted
  `lit` with `rn2(2)` (lspo_level_init 3870 defaults it to
  BOOL_RANDOM), so a port that DROPS the call loses one draw at the
  very start of the level and every seeded pin sits on the wrong
  stream.  Wave 168-184 dropped it as "the named divergence" -- Wave
  185 runs the call in all 24 affected files.  The SECOND (mines) is
  the observable shape (mkmap through `core.mkmap`) and overwrites the
  first fill.  ALSO: the init calls are per-FILE, never per-role --
  Mon-loca / Ran-loca have ONE solidfill and NO mines init at all
  (the Wave-174 port invented one for Mon-loca: a lava cavern around
  the fragment instead of rock), and the `_shape(des)` "map-only
  prefix" helpers can DOUBLE an init when `build()` also calls one
  (valgoal / valloca / ranstrt ran the mines init twice).
- **The class-glyph lesson (Wave 168):** C's `def_monsyms` maps `S` to
  the SNAKE class and `;` to the EEL class -- the port's DEFCHARS IS
  C's table (monst_defs.py 176-237), so the `des.monster("S")` /
  `des.monster(";")` rows are SNAKE / EEL, NOT the spider / snake a
  dat-file reader expects.  Pin the class rows through the mlet counts
  (`m.mdata.mlet == int(MonsterClass.X)`).
- **The quest leaders are NOT mk_mplayer (Wave 168):** Hippocrates /
  King Arthur / … are mons[] entries OUTSIDE the port's
  archeologist..wizard player-type range (des.py 2613), so they
  go through plain `des.monster` with the `inventory=` callback (the
  port's `invent_carrying_monster` arm, des.py 2522-2541).  A
  `des.monster({id="knight"})` / `"barbarian"` GUARD row IS in the
  range and goes through `core/mplayer.py`'s `mk_mplayer` (the Wave-173
  port) -- check each role's guard list.
- **The registry stem KEEPS the case (Wave 168):** the quest stems are
  capitalised (`Hea-strt`); C builds the level name from
  `gu.urole.filecode` + the level name (dungeon.c 1151-1152), so the
  registry key is the dat stem verbatim.  The module name drops the
  hyphen (the soko rule): heastrt.
- **The `makemon` kit drop is pre-existing (Wave 168):** a bare
  `makemon` of a species with a kit (the garter snake) drops the kit
  item ON THE FLOOR at the monster's square (the probe5 measurement) --
  a floor-item count pin must budget the kits (the siege crowd's
  per-monster drops), not just the program's own `des.object` calls.

- **MEASURE the fragment origin against the dat file EVERY time.**  A
  hand-derived origin was wrong in three rows now (minetn-1's "(39,11)";
  minend-1's "(5,3)" measured (3,3); valley/sanctum's "(3,3)"
  measured (3,1)).  The `lspo_map` 6153-6235 arithmetic
  is C's: the ODD-BUMP applies to the COMPUTED start on BOTH axes
  (tut-2's 14x8 centres at (33,7), not (33,6); minend-1's ystart is 3),
  and the overflow/clamp arm runs AFTER the bump.  When a fragment is
  taller than the maze area, measure -- never derive.
- **The Python-floor-division lesson (Wave 167):** a fragment TALLER
  than the maze area computes a NEGATIVE ystart -- `2 + ((20 - 2 -
  20) // 2)` is `2 + (-1)` = **1** in Python (floor division rounds
  toward -inf), which is ODD -> NO odd-bump.  The "bump the even"
  hand-derivation gives (3,3); the MEASURED origin is **(3,1)** -- the
  knox / medusa-1 shape.  The byte-exact probe PASSED, but the first
  test run derived (3,3) by hand anyway and 17 pins failed; the fix
  was to MEASURE every pin square through the probe's dump, not
  re-derive the arithmetic.  The frame is 76x20 (the Lua's `[[...]]`
  leading newline is dropped -- the Wave-156 rule, the knox shape).
- **The gate-terrain mapping (Wave 167):** valley's percent gates
  write '-' -> **HWALL** (not CORR), 'B' -> CROSSWALL, '|' -> VWALL
  (the mapfrag legend's first-match order); the all-false pins read
  the fragment's own terrain (ROOM / STONE).
- **The mk_roamer stand-in (Wave 167, sanctum):** a non-random
  `align=` monster hits the port's `_create_monster` RAISE (the
  standing skip, des.py 1983-1984) -- call `core.makemon.makemon`
  directly with C's roamer flags (`MmFlags.ADJACENTOK | EMIN | NOMSG`)
  + `mon_learns_traps(mon, ALL_TRAPS)` + `set_malign`, and set
  `mon.mpeaceful` from the Lua's `peaceful=`; the min_align / renegade
  / isminion fields stay unported (named at the site).
- **The pre-map call (Wave 167, sanctum):** a des call that runs
  BEFORE `des.map` (the Lua's own comment) uses ABSOLUTE map
  coordinates -- the port keeps C's order and the absolute numbers.
- **A level program's POST-BUILD map is not the program's output:**
  `flip_level_rnd` (allow_flips default 3) may mirror the level AFTER
  the program, and `fixup_special` CONSUMES `Map.lregions`.  Read the
  PROGRAM-ONLY shape (run `build(des)` directly) for frame / fragment
  pins; read the post-build passes for the passes' output (e.g.
  minend-1's border wall is INTACT program-only and eroded to STONE
  post-build by C's `wall_cleanup` -- faithful).
- **A hand-ported `_MAP` must be verified BYTE-EXACT against the dat
  file** (throwaway row-comparison probe on a copy under
  `tests/_dat_tmp/`).  Trailing spaces are FUNCTIONALLY OPTIONAL
  (`mapfrag_get` pads with STONE == C reading trailing space; keep them
  stripped for flake8 W291); a DROPPED ROW or WRONG ROW WIDTH is a real
  bug.  An all-SPACE row is a NAMED DIVERGENCE (dropped: it is STONE,
  which `level_init` fills).  A Lua `[[...]]` fragment's LEADING NEWLINE
  IS DATA (C's `mapfrag_fromstr` counts it as an empty line, hei + 1).
  A byte-exact fragment pin is skipif-gated on the `tests/_dat_tmp/`
  copies.
- **Lua's global `selection` is ABSOLUTE (whole map)** -- a dat file's
  decoration coords are map coordinates, NOT fragment-relative; the
  fragment's origin moves only the fragment.  The port's Selection is
  absolute with NO conversion, so C's Lua wrappers are module-private
  adapters: `_abs` / `_rel` / `_area` / `_line` / `_floodfill` / `_rnd`
  (copy the shape from `minetn1.py` / `minend*.py`; they are NOT
  shared).  The `rndcoord` pick is converted BACK through
  `cvt_to_relcoord` before `coord=` (des.monster's `coord=` adds the
  frame back).
- **`des.monster({x=, y=})` coordinates are FRAME-RELATIVE**; a 1-char
  `des.object` id is the CLASS form (`class_=<glyph>`, id
  STRANGE_OBJECT), and a 1-char `des.monster` id is `class_` through
  mkclass.  Object glyphs resolve through DEF_OC_SYMS, monster glyphs
  through DEFCHARS.  C's per-Lua-state `align[1]` shuffle is NOT
  seed-reproducible: the port's stand-in is the fixed `_ALIGN1 = "law"`
  (a documented divergence).  The `monkfoodshop()` / `_percent` /
  `tail_rooms` shims live in minetn2.py.
- **Boundary pins for `<` gates:** a `<=` mutation SURVIVES any preset
  strictly inside the gate's side; the distinguishing preset is
  roll == threshold (percent(80): preset 80).  Pin gates at their
  boundary.
- **A constant rng stand-in can STALL a level program's maker tail**
  (mkclass / mkobj random walks -> a 100 s timeout): run the gated block
  ALONE through a recording stand-in, leave the tail to a seeded `Rng`
  end-to-end pin.  A bare `des.monster()` may spawn a GROUP (count pins
  `>= N, all typed`).  `build_level(world, map_, rng, name)` is the
  one-call entry; `Des` has NO methods -- the program calls the
  `core.des` module functions with `des` as the first argument
  (`build(des)`).
- **A program with NO `des.level_init` runs on C's
  `clear_level_structures` slate** (all-STONE Map supplied by the
  caller).  The FIRST subroom exposed `Map.room_of` (it scanned only
  `Map.rooms`); the fix is the `Map.subrooms.index` fallback in
  `room_of` -- check every `room_of` caller when a subroom first
  appears.  **Coordinate pins DERIVE from the actual room rectangle**
  (do not re-derive create_room's grid arithmetic).
- **A registry pin needs the module imported at the TEST file's top
  level** (the `@register` decorator runs at import; a local import
  registers only when the helper runs).
- **A masked adapter mutation needs the OBSERVABLE EXTENT pinned** (the
  bounds), not a presence check (the `_area` frame-conversion mutation).
- `des.mazewalk` is the phase-9 gap (standing token, bigrm-10 +
  minend-3 + castle x2).  `Selection.grow()` default is W_ANY in Lua (NO
  die) -- pass `W_ANY` explicitly (the port's default is W_RANDOM).
  `Selection.match` is an INSTANCE method.  The `[` / `]` of a `[.w.]`
  match are wildcards (INVALID_TYPE).
- **`place:rndcoord(1)` IS a Lua METHOD call -> it REMOVES** (Wave
  171's correction of an earlier wrong note): C's
  `l_selection_rndcoord` reads the removeit flag from arg 2 and
  `place:rndcoord(1)` expands to `place.rndcoord(place, 1)`
  (nhlsel.c 407-412).  `place:rndcoord(1, 1)` is the same (the third
  arg is ignored); the DOT form `selection.rndcoord(place)` has no
  arg 2 -> no removal (soko11 / soko12); `:rndcoord(0)` -> none
  (minetn-1's near_temple).  castle.py now passes `removeit=True`
  (unobservable there: the selection is read once).  A bare `Des`
  (no `map_` yet) has the whole-level frame at (1,0) and `get_location`
  ADDS it to an explicit coordinate -- a direct `des.drawbridge(x=5,
  y=8)` on a bare Des lands on (6,8), not (5,8).
- **`Selection.iterate` yields ABSOLUTE points; C's iterate callback
  is FRAGMENT-RELATIVE** (C's des.gold x,y arm converts them again) --
  convert each absolute pick BACK through `cvt_to_relcoord` before the
  relative des call (the knox treasure vault; the `_rel` lesson, twice
  now -- castle's rndcoord + knox's iterate).
- **Pin percent / trap gates through GATE VALUES, not raw draws**
  (`tests/test_knox.py`'s `_ForcedRng`): the monster-creation draws
  interleave between the gates (the makemon walks), so a positional raw
  stream cannot be pinned; the stand-in pops the next preset on every
  width-100 / width-3 draw and passes everything else to the inner
  seeded Rng.  The boundary-preset rule still applies (a gate roll of
  1 never opens a `< 0` gate; 0 does).
- **The irregular-room flood ring**: C's `flood_fill_rm` anyroom wall
  ring (mkmap.c 180-195) marks the door / wall squares around a room
  with the room's roomno + the edge bit; a corridor adjacent to the
  ring keeps NO_ROOM -- MEASURE the pin squares, never derive them
  (the knox zoo's (08,10) corridor probe: the ring square is the DOOR
  at fragment (08,11), not the corridor).
- **A throne room's post-build tail plants a SECOND monarch**: C's
  `fill_special_room` COURT arm runs `mk_zoo_thronemon` whenever the
  maze-level IS_THRONE scan finds no pre-placed throne (mkroom.c
  290-303) -- knox's Croesus + a gnome/dwarf/elven/ogre ruler post-
  build.  Pin the PROGRAM-ONLY shape for the program's own monster.
- **A secret door's D_SECRET bit is STRIPPED before the tile write**
  (the port's `_set_door`, des.py 1124-1131, C's sel_set_door
  4657-4672): the tile carries SDOOR + a zero doormask -- the SDOOR
  terrain IS the secret; pin `typ == SDOOR`, not `door_mask & SECRET`.
- **A level program's `des.level_init` style may be a phase-9 gap**
  (castle's `mazegrid`): the program runs on C's
  `clear_level_structures` slate instead (the all-STONE Map the caller
  supplies -- the minetn-6 / no-init shape).  The `level_init` call is
  DROPPED with a comment naming the gap (do NOT call it -- it raises).
- `replace_terrain` with NO region AND NO selection selects the WHOLE
  map.  `Selection.floodfill` RETURNS a new selection (C ADDS to the
  caller's); merge with `_merge_region`, not `Selection.__or__`.  A
  hang is not a pin: a mutation whose only observable is a timeout needs
  a direct unit pin.
- `Map.tiles` is `[y][x]` (`_put(m, x, y, typ)` helper).  `conftest.make_map`
  builds an all-ROOM grid -> an all-STONE map needs `walls=[...]` over
  every square.  `Stairway` is a FROZEN dataclass: rebuild with
  `dataclasses.replace` (not `.pos =`).
- `set_door_orientation`'s neighbour test includes IS_WALL (IS_DOORJOIN is
  the fallback only).  `fix_wall_spines`'s `locale[3][3]` is
  `[column][row]` -- MEASURE the bits, do not derive them.
- `premap_detect` walks from x = 1.  `ensure_way_out`'s secret-door arm
  needs BOTH halves (wall outside the reachable region + far side
  inside).
- **The ledger pin's baseline is the PREVIOUS pinned number**: run the
  test first to read the measured count, then set both numbers.
- (Waves 149-155 notes: see CHANGES.md -- the selection algebra,
  `core/mapfrag.py`, `core/des.py`, `core/splev.py` per-wave detail.)

- **A dat `{class="D", peaceful=0}` row is NOT the same as a bare
  `des.monster("D")` (Wave 169):** C's table form defaults `peaceful`
  to BOOL_RANDOM, and an EXPLICIT 0 forces mpeaceful 0 + set_malign
  (sp_lev.c 2127-2131).  Wave 168's heastrt dropped the `peaceful=0`
  on the `D`/`S` siege rows and every pin passed anyway (the mlet
  count pin cannot see it) -- pin `mpeaceful` for the rows that carry
  it.  A 1-char STRING row (`des.monster(";")`) never has it.
- **A SPACE-PADDED fragment keeps its width (Wave 169):** Arc-goal's
  dat rows are all padded to 76 columns, so C's `str_lines_maxlen`
  reads wid 76 -- strip the padding and the fragment becomes 57 wide
  and centres at (11,1) instead of (3,1).  The port keeps the (indent,
  text) pairs and re-pads with `ljust(76)` (no trailing whitespace in
  the source, wid intact); the origin + width pins are the guard.
- **An all-SPACE fragment row is only droppable when it is TRAILING
  padding you replace with `ljust`** -- Arc-goal's first and last rows
  are the Lua's own padding and they ARE the fragment's height (20);
  dropping them would move ystart.
- **A role's `-fila` / `-filb` may carry NO `level_init` at all**
  (Arc's pair: six `des.room` blocks + `des.random_corridors` on C's
  empty slate) -- do not copy Hea's mines `level_init` there.
- **`align[1..3]` is the nhlib.lua SHUFFLED table** (nhlib.lua 24-25);
  a dat file that uses all three (Arc-loca, astral) still gets the
  three alignments -- the port's `_ALIGNS = ("law", "neutral",
  "chaos")` stand-in (the minetn2 `_ALIGN1` note).
- **A second round can die after a probe but before any code:** check
  `git status` for untracked `tests/test_zz_tmp_*` / `tests/_dat_tmp/`
  leftovers FIRST (the Wave-170 probe + the 27 Lua copies were the
  only trace of the dead round) and move them to `.trash`.

- **A `:rndcoord(1)` call in the dat files IS a method call -> it
  REMOVES the square** (Wave 171): C's `l_selection_rndcoord` reads the
  removeit flag from arg 2 and `place:rndcoord(1)` expands to
  `place.rndcoord(place, 1)` (nhlsel.c 407-412).  `:rndcoord(1, 1)` is
  the same; the DOT form `selection.rndcoord(place)` has no arg 2 ->
  no removal (soko11 / soko12); `:rndcoord(0)` -> none.  The pick is
  ABSOLUTE: convert back through `cvt_to_relcoord` before `coord=`.
- **A "distinct positions" pin does NOT catch the rndcoord removeit
  flag** (Wave 171): with removeit=False the duplicate picks are
  re-seated by `enexto` (the destination is occupied), so the twelve
  ogres still land on twelve distinct squares -- pin the EXACT seeded
  position list.  The same masking applies to a bare `des.monster()`
  at a taken square.
- **A `des.terrain({x,y}, ch)` right after a randline ending at the same
  square is MASKED** (Wave 171, Bar-strt): `selection_do_randline`
  itself ends with `setpoint(x2, y2, 1)` (selvar.c 682-723), so the
  pedestal row cannot change anything -- record the masked gate, do not
  "fix" it.
- **An explicit `peaceful=0` on an always-hostile species is MASKED**
  (Wave 171): `makemon`'s `peace_minded` answers False for the ogre /
  troll classes anyway, so dropping the `peaceful=0` on those rows
  changes nothing (unlike the Wave-168 `D` / `S` class rows, where the
  class contains peace-capable species).  Keep the `peaceful=0` in the
  call (it is C's field) and pin mpeaceful anyway -- but expect the
  mutation to survive.
- **A padded dat fragment needs `ljust(N)`** (Waves 169 / 171): a
  space-padded fragment's `wid` is the PADDED width (C's
  `str_lines_maxlen`); strip the trailing spaces into the source and
  re-pad in code, else the origin moves (Bar-loca: stripped max 74 -> a
  74-wide fragment centres at (4,1); Bar-goal's 68 -> (6,1)).

- **A mines `level_init` with NO `lit` is C's BOOL_RANDOM -> rn2(2)**
  (Wave 172): the port must NOT pass `lit=` then (Cav-fila / -filb);
  the Bar-fila pair pass `lit=0` because their dat files say so.
  Mutation: adding `lit=0` shifts the rng stream and moves the mkmap
  tiles (Cav-fila 441 -> 412 HWALL).
- **The `{class="h"}` / `{class="H"}` reads are the `class_=` kwarg**
  (NOT `id=`): 'h' is HUMANOID (8) and 'H' the GIANT (34) class in the
  port's DEFCHARS (def_char_to_monclass, monst.py 660-669).  The
  class-draw species is seed-dependent, so pin it through the mlet
  counts (Cav-loca HUMANOID 18 / GIANT 9; the fillers 6 / 1 and 6 / 2)
  plus the PLACED species' position list.
- **A coordinate-less `des.stair("dir")` is the port's (-1,-1) random
  arm** (get_location_coord with the `good_stair_loc` ROOM/CORR/ICE
  hook) -- the seeded answer can be pinned exactly (Cav-goal (24,7)).
- **`align="coaligned"` reads `world.hero_align`** (default A_NEUTRAL
  -> AM_NEUTRAL): the altar-mask pin is `align2amask(w.hero_align)`,
  not a literal (the cavstrt shrine altar).
- **The Knight guards went through mk_mplayer (Wave 173)** -- the
  player-type `des.monster({id="knight", peaceful=1})` rows (x4 in
  Kni-strt) are C's create_monster mk_mplayer arm (sp_lev.c 1985-1986)
  and now call `core/mplayer.py`'s `mk_mplayer` (the special=FALSE arm).
  Two order facts to remember: C's `mk_mplayer` sets `mpeaceful = 0`
  and re-runs `set_malign`, then create_monster's attribute block sets
  the row's own `peaceful=1` and re-runs `set_malign` again (so the
  guard IS peaceful); and `mk_mplayer` has its own `makemon` call, so
  the port's `_create_monster` must NOT also call makemon for that arm.
  The observable pins: the m_lev / hp pair (`rnd(16)` then
  `d(m_lev,10)+30`) and the equipment (the two `!rn2(2)` / `!rn2(8)`
  default picks, the PM_KNIGHT arm, the `rn2(4)` spe, the
  oerodeproof/greased pair, the three muse pickers).
- **Kni-strt also carries a Lua `for i = 1, 2 + nh.rn2(3)` warhorse
  loop** with `percent(50)` inside an `inventory=` callback (no
  `nh.rn2` stand-in -- draw `des.rng.rn2(3)`; `_percent` is
  minetn2.py's shape).  ONE SEED CAN MASK THE LOOP: seed `probe` rolls
  rn2(3) == 0, so `2 + rn2(3)` == a constant 2 and a mutation to a
  constant SURVIVES the single-seed pin -- hence
  `test_strt_warhorse_loop_draws_rn2` pins three seeds (b"probe" 2,
  b"c" 3, b"a" 4).
- **The mapfrag legend's `\\` is a THRONE** (Kni-strt's fragment row 7):
  a fragment '\' square writes TerrainType.THRONE (mapfrag.py 161) --
  do not read it as a corridor.
- **A `des.region({type="throne", filled=2})` row is 1 COURT room with
  needfill 2** (no irregular flood): the port's `add_room` + the
  `needfill` write.  The two `selection.area(...)` rows (lit / unlit)
  only write the lit flags (no room records).
- **`des.monster("abbot", 32, 07)` (the positional Lua form) has no
  port shape** -- `des.monster` is kwargs-only: write id= / x= / y=.
- **A `bg="P"` mines init gives POOL squares** (the mapfrag legend's
  'P'): the Kni-loca / -fila / -filb fills are POOL 809 / 999 around
  ROOM 847 / 658 and the 21 STONE squares of row 0 (no wallify()).
- **C's `selection.negate()` with NO ARGUMENT is NOT a flip** (Wave
  174): `l_selection_not`'s argc==0 arm (nhlsel.c 260-268) pushes a NEW
  selection and runs `selection_clear(sel, 1)` -- a WHOLE-MAP FILLED
  selection; the argc>0 arm (a receiver) is the flip.  The port's
  `Selection.negate` is the FLIP (C's argc>0 arm); a dat file's bare
  `selection.negate()` is the port's `clear(1)` on a fresh Selection
  (the monloca `_negated` shape).  The first Wave-174 port flipped a
  filled selection to EMPTY and every later walk read zero points.
- **`Selection.negate` (the flip) needs a forced bounds recalc**
  (Wave 174): C's `selection_not` (selvar.c 210-221) ends with
  `selection_getbounds`, which RECALCULATES when dirty; the port's
  setpoint cache only marks dirty on a 1->0 flip, so a negated FULL
  selection left the empty-sentinel bounds rect.  The fix: set
  `bounds_dirty = True` before `getbounds()` (the
  `test_negate_flips_every_point_of_a_clone` pin still passes).
- **A selection pick OUTSIDE the fragment takes C's get_location
  RANDOM arm** (Wave 174, Mon-loca): the negated-filter pick (1,18) is
  ABSOLUTE and falls outside the fragment (xstart 3); its
  `cvt_to_relcoord` pair (-2,18) carries a negative x, which C's
  `get_location` (1225-1256) reads as the random-location arm -- the
  faithful landing is the map corner (78,20) (MEASURED).  A negative
  relative coordinate is NOT an error; it is C's random draw.
- **The spinach tin's observable is `spe == 1`, NOT a corpsenm**
  (Wave 174): C's tin/spinach nonpmobj arm (sp_lev.c 3683-3688 via
  `_montype_fields`) sets `spe = 1` and leaves corpsenm NON_PM -- the
  first pin (corpsenm == PM_SPINACH_SCARE_MONSTER) was wrong AND the
  montype mutation survived it; the spe-1 pin catches the mutation.
- **A `region` row's `filled` is observable through `Room.needfill`**
  (Wave 174): the program-only shape keeps the room record, so pin
  `room.needfill == 0` for a NO-`filled` row (the Mon-strt temple) --
  the `filled=2` mutation survives a room-rectangle-only pin.
- **A `math.random(1, #place)` pick can MOVE between seeds because a
  preceding region row draws** (Wave 174, Mon-goal): the "unlit"
  region row's `litstate_rnd` draws rn2(2) BEFORE the pick (the port
  keeps C's order), so seed b"probe" picks place[0] and b"a" picks
  place[1] -- pin BOTH squares (the two-seed guard against the masked
  constant pick, the Wave-173 warhorse lesson).

- **A byte-identical fragment can still centre differently between
  harnesses** (Wave 175): Pri-strt's 76x20 fragment is byte-identical
  to Mon-strt's EXCEPT one character, and Wave 174 measured Mon-strt's
  origin at (1,1) while Wave 175's harness measured BOTH at (3,1) --
  the (1,1) reading was harness-dependent (a probe-harness difference,
  not a fragment difference).  MEASURE every origin through the SAME
  harness the pins use; never carry a previous wave's origin across
  harnesses.

- **C's `find_objtype` resolves an artefact's id through `OBJ_NAME`
  -- the onames[] table included** (sp_lev.c 3507-3513): the port's
  `_find_objtype` walks `OBJECTS[].name` / `.descr` only (no oname
  table -- the standing oname skip), and a base row whose name is None
  (a shuffled appearance) is unresolvable by id.  MEASURE whether the
  id resolves BEFORE building a workaround (Wave 175's first "the row
  has no name" reading was a REGEX MISCOUNT -- the row does carry its
  name and `id="helm of brilliance"` resolves cleanly to otyp 96).

- **A `buc=` on a random-class draw is MASKED** (Wave 175): the
  Mitre's `buc="blessed"` mutation survived because a random armor
  draw can land blessed anyway -- the pin needs the EXACT square + the
  otyp (the position-is-the-pin shape), not a type-only filter.

- **A level-flag mutation (`noflip`) is invisible to the program-only
  shape** (Wave 175): the flag writes `des.allow_flips`, consumed by
  the POST-build `flip_level_rnd` pass -- a program-only pin can never
  see it.  Record the masked mutation; do not "fix" it with a pin the
  shape cannot express.

- **A random trap / monster can share the pinned class** (Wave 175):
  the strt dart-trap pin must list the SEEDED dart positions (the four
  random traps rolled two more darts), and the goal's closing 'W' class
  draw landed on a wraith (10 wraiths, not 9) -- pin the exact seeded
  counts, not the program's row counts.

- **A dat file's door rows are NOT all door squares (Wave 176):**
  Rog-strt's 46 door rows become only **45 door squares** -- one
  coordinate falls off the map edge ((75,2) -> absolute (78,2), the
  76-wide fragment's own last column, clamped) and six land on
  squares that are NOT doors in the fragment (the dat's rows assume
  the pre-map state; C's sel_set_door just writes what it can).  A
  door-row-count pin therefore needs the MEASURED door-square count,
  not the row count.

- **A duplicate door row is UNOBSERVABLE (Wave 176, masked):** the
  dat's `des.door("closed", 23,14)` listed TWICE lands on one square
  -- dropping the duplicate changes nothing (idempotent), and the
  duplicate's square is one of the seven rows that never become door
  squares, so even the door-square-count pin cannot see it.  Keep
  the duplicate (C runs both rows) and record the masked mutation.

- **The nhlib `math.random(a, b)` shim is `nh.random(a, b + 1 - a)`
  (Wave 176):** the 2-arg form is `rn2(b+1-a) + a`, NOT a uniform
  [a,b] walk of a different width -- `math.random(4,7)` is
  `rn2(8)+4` (the port's `randint(0, 7) + 4`), `math.random(7,10)`
  is `rn2(4)+7`.  The 1-arg form is `1 + rn2(arg)`.  The nhlib
  `shuffle(list)` is the Knuth downward loop `for i = #list, 2, -1:
  j = math.random(i)` -> the port's `randint(2, i) - 1` draws (the
  port's `Rng.shuffle` is a DIFFERENT shuffle -- do not reuse it).
  The nhlib `d(dice, faces)` is `dice` draws of `randint(1, faces)`
  summed.

- **The Rogue's -loca / -goal carry NO second (mines) level_init
  (Wave 176):** the single solidfill IS the observable shape -- the
  double-init lesson applies per-file, never per-role; read each
  dat file's own init calls (the Hea / Mon / Pri -loca files DO carry
  the pair; the Rogue's do not).

- **`region_islev=1` keeps the region corners as LEVEL coordinates
  (Wave 176):** C's `l_get_lregion` (sp_lev.c 5437-5445) skips the
  `get_location` frame conversion for a flagged region (and forces
  `del_islev` when no exclude is given); the port's `des.levregion`
  already carries the flags -- pass them through verbatim.

- **The ice-pool dat shape (Wave 178, Val-strt):** C's bare
  `pools:set()` is `l_selection_setpoint`'s argc==0 arm (nhlsel.c
  167-196) -- a NEW selection with ONE RANDOM point (the (-1,-1) arm
  packs SP_COORD_PACK_RANDOM; get_location_coord draws a random ANY_LOC
  square).  The three `selection.grow(sel, dir)` picks are the FUNCTION
  form (l_selection_grow clones arg 1); an EMPTY selection's west /
  north grow adds NOTHING (the bounds sentinel answers the whole map,
  the neighbour scan finds no point) and the "random" grow draws
  random_wdir's rn2(4) BEFORE the (still empty) scan.  The "P" / "L"
  terrain writes that FOLLOW are UNOBSERVABLE when a solidfill
  `level_init` runs after them (the whole map is overwritten -- C's own
  order leaves the same nothing; the masked mutation recorded at the
  site).

- **The `-loca` / `-goal` / `-fila` / `-filb` files of the Valkyrie DO
  carry the double init (Wave 178):** the single-init lesson is
  per-FILE, never per-role (the Wave-176 rule, re-confirmed: the
  Rogue's -loca / -goal carry NO second init, the Valkyrie's all four
  do -- read each dat file's own init calls).

- **The `title_to_mon` fallback is ported (Wave 178):** C's
  `name_to_monplus` answers an unmatched string through the roles[]
  rank-title table (botl.c 367-399 + role.c 30-576, ported in
  `core/mondata.py` -- the SKIP mondata.c 1074-1075 closed).  C's
  FIXME 1073 kept: the title's gender does NOT propagate.  NOTE:
  "warrior" itself is NOT a title-only name -- C's mons[] row 381 IS
  "warrior" (monsters.h 3897, NAM -> pmnames[NEUTRAL]), so the
  pmnames[] prefix loop answers it FIRST and the title arm never runs
  (the port's PM_NAMES carries the same row).  A rank-title pin must
  use a title that is NOT a species name ("Digger" -> the
  archeologist).

- **A class-glyph row's SEEDED species can share the class with the
  named rows (Wave 178):** the `"a"` rows' draws landed on a soldier
  ant / giant ant / killer bee (ANT class, alongside the fire ants)
  and the `{class="H"}` rows on stone giants (GIANT class, alongside
  the fire giants); Lord Surtur is himself GIANT class, so a GIANT
  mlet count sees him too.  Pin the SEEDED name lists, not the row
  counts (the Wave-175 lesson, re-confirmed).

- **The `replace_terrain` clearing's seeded shape differs between
  seeds but can COINCIDE in count (Wave 178, Val-goal):** the
  region's LAVAPOOL squares each roll `rn2(100) < chance` -- the
  seeded clearing was 15 ROOM squares for BOTH seeds (a different
  square SET each).  A count-only pin cannot see a re-rolled set;
  pin the SET (the position list) for the boundary seeds.

- **The explicit `peaceful=0` on a fire-giant row is MASKED (Wave
  178):** the fire giant is peace-incapable, so dropping the field
  changes nothing (the Wave-171 / 177 lesson, now on the fire-giant
  rows -- keep the field, expect the mutation to survive).

- **The `halign="left"` TABLE-form map (Wave 179, Ran-strt):** C's
  SPLEV_LEFT arm (sp_lev.c 6204-6205) answers
  `splev_init_present ? 1 : 3` -- the flag is set by ANY level_init
  (3862), and the port's `map_` reads its OWN `des.init_present`
  (set by the mines init it keeps after the dropped solidfill) --
  either way xstart = 1 -> the ODD-BUMP does nothing.  valign="center"
  ystart = 2 + ((18 - 2 - 21) // 2) = 2 + (-3) = **-1** (PYTHON FLOOR
  DIVISION of the negative) -> ODD -> no bump; the y-start OVERFLOW
  arm (6237-6248: -1 + 21 > 21) moves ystart +2 -> **1**.  The
  MEASURED frame is **(3,0)** size **(76,21)** -- the port's table
  arm and C's differ by one on BOTH axes (the fragment's last column
  lands on the map's border column); the pin square arithmetic
  derives from the MEASURED frame, NEVER from the hand-derivation
  (the Wave-167 rule, re-confirmed -- the hand-derivation was wrong
  here too).

- **A pre-fragment `replace_terrain` scatter can be WHOLLY masked**
  (Wave 179, Ran-strt): the `chance=5` forest scatter's region
  corners convert through get_location (ANY_LOC -- every square
  passes on the solidfill), its walk rect is the frame-converted
  (1,0)..(77,20) and the fragment rectangle (76x21 at (3,0)) COVERS
  it -- the level carries ZERO tree squares and the `chance` mutation
  (5 -> 50) SURVIVES every pin (the rng draws still run; the pins
  keep them).  C's own order leaves the same nothing -- record the
  masked mutation (the Wave-178 "P"-ring lesson, now on the
  scatter shape).

- **A no-`peaceful`-field row's C-table-form default is BOOL_RANDOM
  (Wave 179, Ran-strt):** the eight positional hunter guards + Orion
  carry NO `peaceful=` field; C's table form rolls `rn2(2)` per row
  and the seeded rolls made ALL NINE PEACEFUL -- a blanket "all
  hostile" pin FAILED on them.  Pin the SEEDED peaceful states per
  name (the Wave-169 field lesson's mirror: the field's absence is
  ALSO observable).  The minotaur's explicit `peaceful=0` is MASKED
  (peace-incapable -- the Wave-171 / 177 lesson).

- **The 's' / 'C' class glyphs are the SPIDER class, NOT the snake /
  cockatrice (Wave 179, MEASURED):** C's `def_monsyms` maps 's' to
  the spider symbol (the Wave-168 lesson -- 'S' is the snake, ';'
  the eel); the port's DEFCHARS agrees ('s' and 'C' both answer
  SPIDER 19).  The SEEDED draws: Ran-loca's two 's' rows -> TWO CAVE
  SPIDERS; Ran-goal's two 'C' rows -> one cave spider + one PLAINS
  centaur, the 's' row -> a plains centaur; Ran-fila / -filb's 'C'
  rows -> SCORPIONS.  The scorpion species IS the SPIDER class, so a
  SPIDER mlet count sees every scorpion too -- pin the SEEDED name
  lists (the Wave-175 / 178 lesson, re-confirmed).

- **A `ljust`-padded fragment's ROW mutation is caught ONLY by the
  byte-exact gate (Wave 179):** a one-space row-width change
  (55 -> 54 on a 55-wide row) is INVISIBLE in-game (the origin comes
  from the longest row, unchanged; the square reads STONE either
  way) -- the `tests/_dat_tmp/` byte-exact gate is the load-bearing
  pin for the padded fragments (the Wave-169 rule's mutation proof).
  And MEASURE the padded width: the hand-derived "54 wide" reading
  of Ran-loca was WRONG (the dat rows are 55); the probe's
  frame.size (55,20) corrected it before any pin was written.

- **The kit-drop floor count (Wave 179, Ran-loca):** eight random
  object rows produced FOURTEEN floor items -- the centaur / wumpus /
  bat makemon kit drops land on the floor (the Wave-168 lesson);
  the count pin must budget them.

- **The branch pairing rides the branch's OWN direction, and EVERY
  staircase in that direction carries it (Wave 183):** the port's
  `rebuild_stairs` cannot tell the branch stair from the regular one
  on the tile alone (C's records know), so the tolev branch pairing
  matches the staircase DIRECTION against the branch's (C 1737-1738:
  `goes_up = end1_up` on end1, `!end1_up` on end2) -- every staircase
  in that direction gets the pairing (the named divergence at the
  site).  The first draft paired by LEVEL (every stair on a branch-end
  level led to the other end) and the pin caught it; the direction
  match is the C-faithful stand-in.

- **`correct_branch_type`'s NO_END arms are DIRECTION-selected
  (Wave 183):** C 445-448 reads `TBR_NO_UP: up ? BR_NO_END1 :
  BR_NO_END2` and `TBR_NO_DOWN: up ? BR_NO_END2 : BR_NO_END1` -- the
  first draft had the two arms MIRRORED (the docstring said so too);
  the C read corrected it and the mutation check (the mirror) is
  caught by the four-type pin.  Never write a direction-selected code
  from intuition -- read the C arm.

- **A fragment's WIDTH is load-bearing (Wave 185):** one stray `|` on
  Mon-strt's row 15 made the fragment 77 wide, `mapfrag_fromstr`'s
  `wid` became 77 and C's centring (`2 + ((78 - 2 - 77) / 2)` = 2, the
  odd bump -> 3) sat TWO COLUMNS RIGHT of the port's floor-division
  answer (1) -- every absolute coordinate on the level moved.  A
  fragment character is never cosmetic; the byte-exact
  `tests/_dat_tmp/` gate is the only pin that sees it.
- **A SKIPPED guard is no guard (Wave 185):** the `test_fragment_byte_exact`
  pins are skipif-gated on the `tests/_dat_tmp/` copies; the copies
  were absent from Wave 175 on, so the gate had been SKIPPING -- which
  is exactly how the 77-wide Mon-strt slipped in.  Copy the dat files
  back and RUN them before trusting a role wave.  The copies are NOT
  committed (the Wave-157 rule -- the repo does not carry the dat
  files): restore them, run, then move them to `.trash/_dat_tmp_wNNN/`
  and record BOTH suite numbers (with and without the copies).
- **A `(name, n)` tuple means COUNT, not an enumerated index (Wave
  185):** `healoca._MONSTERS` had been written as `("rabid rat", 1),
  ("rabid rat", 2) ... ("rabid rat", 8)` -- an enumeration read as
  counts, so the level spawned 1+2+...+8 = 36 rabid rats for the dat's
  8.  A per-name count audit against the dat (expand the dats' `for`
  loops) is the check; every role's tuple must be
  `(name, COUNT)`.
- **C's `/` truncates, Python's `//` floors (Wave 185):** `lspo_map`'s
  centring (`sp_lev.c 6208-6225`) uses C division; the two agree for a
  fragment that fits, and diverge for one wider than `x_maze_max - 2`
  (a negative numerator).  `core.des._cdiv` now answers C's value in
  every centring arm.
- **A class draw can FAIL TO PLACE (Wave 185):** `des.monster` with a
  random coordinate runs `get_location_coord` + an `enexto` when the
  square is occupied; if `enexto` finds nothing, C's `makemon` answers
  NULL for an occupied square without MM_ADJACENTOK (makemon.c
  1193-1200) and NO monster is created.  A seeded count pin must
  allow for it (Pri-goal's second 'Z' row, Val-loca's 17th fire ant).
- **The `_shape(des)` "map-only prefix" helper is a PROBE shape, not a
  build step (Wave 185):** calling it from `build()` in addition to
  the build's own `level_init` doubles the init (valgoal / valloca /
  ranstrt ran the mines init twice; valstrt ran the solidfill twice,
  wiping the terrain writes the dat makes after its init).

- **The dat-vs-port audit probe (Wave 186) is the reusable shape:**
  three Counter comparisons over all 65 quest programs against their
  `tests/_dat_tmp/*.lua` copies (restored for the run): (a) the
  des-call COUNT per function (for-loops with numeric bounds expanded),
  (b) the IDENTIFIER per call (monster id / object id / trap type /
  door state / stair dir), (c) the PINNED COORDINATE per call (the
  dat's positional `des.door("locked",18,09)` = state + two ints; the
  table `x=`/`y=` or `coord={x,y}`).  Port-side: wrap the `core.des`
  attributes and record `id` / `class_` / `type` / `state` / `dir` and
  `x`/`y`/`coord`; the level programs look `D.<fn>` up at call time, so
  the monkeypatch sticks.  The `if percent(...)` gates, the `rndcoord`
  / `place[idx]` picks and the `_roamer_cleric` stand-in are the ONLY
  expected noise -- everything else is a transcription bug (three
  were).  `level_flags` strings compare cleanly the same way.
- **`des.trap("bear")` with NO coordinate is NOT a bare `des.trap()`**
  (Wave 186, Ran-strt): C's lspo_trap keeps the TYPE on the
  random-location arm; the port had called three bare traps.
- **A 1-char `des.object("*", 25, 05)` row carries a COORDINATE too**
  (Wave 186, Sam-loca): the class-glyph port had dropped the x,y and
  the thirty-two objects went to random squares.  The class rows are
  pinned squares in the dat -- a count-only pin cannot see it.
- **A quest `des.monster` count can be TRANSPOSED** (Wave 186,
  Rog-goal): 17 leprechauns for the dat's 16 AND 7 guardian nagas for
  its 8 (plus 14 random objects for 13).  Re-read every dat row count;
  the pinned seed usually exposes it (`len(_mons(w))` happened to stay
  39, so the per-name pins are the guard).
- **The `dat/Tou-loca.lua` line 166 ends with `end=`** in the real
  NetHack data (a typo upstream) -- the port reads it as `end`.  Not a
  port bug; do not "fix" the dat.

**Tooling (this environment)**

- **`black` RE-WRAPS long lines**, so an exact-match edit prepared
  before a black run can miss afterwards (Wave 196: a mutation
  restore's `assert t.count(old) == 1` answered 0 because black had
  split `loc_f = iswall if ... else iswall_or_stone` over three lines).
  Re-read the region after black before an exact-match edit; the
  count-assert is what turns the miss into a named failure instead of a
  silent no-op.


- **The flake8 tool is `mypy_check__run_pyflakes`** -- there is no `mypy_check__run_flake8` (a call to it answers "Unknown tool").  It takes `paths` (workspace-relative).
- **`mypy_check__run_python`'s `write_text` is LIVE immediately**, even when a later line of the SAME script raises (a NameError at the trailing print still left the writes in place) -- re-read to confirm rather than re-running the write.
- **`mypy_check__run_python` reads and writes workspace files**
  (`read_text(rel)` / `write_text(rel, s)`, workspace-relative paths):
  the cheapest way to do a LARGE block replacement in HANDOFF.md / a
  docstring -- slice by `t.index(anchor)` and write back, no fragile
  long `oldText`.  There is no top-level `write_text` TOOL (calling it
  as a tool fails with `KeyError('write_text')`).
- **A `filesystem__edit_file` miss whose "closest text" looks IDENTICAL is a
  one-character transcription slip** (Wave 195: the file's
  `core/mkmaze.makemaz` was in the oldText as `core.mkmaze.makemaz`).  For
  HANDOFF / doc edits use `mypy_check__run_python` + `assert t.count(old) == 1`
  + `t.replace(old, new, 1)` + `write_text`: the assert names the broken
  edit before anything is written (a list of edits that fails writes
  NOTHING, so nothing is half-applied).
- **`filesystem__read_text_file` TRUNCATES at ~14k characters** (the
  1400-line HANDOFF.md came back cut off, "This is all you will get"):
  for a big file use `mypy_check__run_python`'s `read_text` + slice
  (print `f"{i+1}: {line}"` for the range you need) -- Wave 188 did
  that for HANDOFF §2-§5 and the C dat files.
- **`mypy_check__run_pytest`'s `keyword=` is a pytest -k EXPRESSION**
  (`keyword="quest_val or fill_levels"` works -- Wave 188 chained two
  suites in one mutation run).
- **`filesystem__edit_file` survives `\u2014` escapes** (a JSON edit
  can carry an em dash as `\u2014`; the written text is the character).
- `filesystem__edit_file`: the `dryRun` parameter PREVIEWS and writes
  NOTHING -- a printed diff is not a write (Wave 169 lost two edits
  that way: the diff looked applied and the file was unchanged; mypy
  caught it).  Omit `dryRun` (or pass false) on every real edit, and
  re-read the file when a later edit says "could not find exact
  match".
- **Never re-issue an identical query** (even after a non-empty result
  you already saw); an empty grep result is a fact -- note the
  port-side source that answers and MOVE ON.  Batch import probes into
  one alternation grep.  Prefer whole-file `filesystem__read_text_file`
  for port-side modules under ~700 lines.
- `mypy_check__run_pytest`: omit `paths` (the runner sandbox root does
  not match the workspace); select with `keyword=` (a SUBSTRING match
  across the whole suite -- a throwaway diagnostic also matches, retire
  it before the final run).  Always finish with the no-paths whole-suite
  run (~15-20 s).  A long failure message is cut at the HEAD: the
  runner shows the LAST ~8000 chars ("... showing the last 8000")
  -- so put the facts you need LAST, or collect them into a small
  scalar list and `assert not facts, str(facts)` (Wave 191 lost a
  probe's terrain/monster lines that way).  Keyword runs ~2.5 s.
- `mypy_check__run_pyflakes`: runs from the workspace root (no project
  config), ignores E501 only -- pass the CHANGED files.  Pre-existing
  E203 noise in `core/hacklib_inflection.py`, `core/isaac64.py`,
  `core/vision.py`, `tests/test_breatha.py` -- do not "fix" (black
  reverts).  It also catches F811 duplicate imports.
- `mypy_check__run_black` REFORMATS the files it is given: run flake8
  and the tests AFTER black.  Black formats a slice whose bound is a
  CALL as `x[len(p) :]` -> flake8 E203 (only E501 is ignored) -- bind
  the bound to a name first (`n = len(p)` then `x[n:]`).
- `filesystem__edit_file`: exact match of the whole line(s) in oldText
  (copy the tool's "closest text" echo verbatim when it misses); ONE
  bad edit aborts the WHOLE list (nothing written -- re-send fixed);
  edits apply in order; an EMPTY oldText inserts at the TOP; `\u2014`
  escapes work; dryRun previews.  It misses on CASE / wrapping as
  often as anything; oldText == newText is also a miss; a list mixing
  two files fails wholesale.
- `filesystem__read_file` cannot take `head` and `tail` together;
  `filesystem__append_file` can leak tool markup -- avoid it (use
  edit_file / write_file); end files with a newline (a `"\n"` append
  strips it; black adds one).
- **The pytest sandbox CANNOT see the NetHack clone** (`/work` is the
  read-only workspace root inside the runner; `NetHack/` is not
  mounted).  To measure dat-file data, COPY files into
  `pyhack/tests/_dat_tmp/` and read relative to `__file__`; move them to
  `.trash` when done.  A probe's assert message is truncated at the
  HEAD -- print facts in order.
- **The Monty sandbox's `rename_file` is BROKEN** (Wave 187): it raises
  `NameError: name 'shutil' is not defined`.  Use the
  `filesystem__move_file` tool for a whole directory (below), and
  `read_text` / `write_text` (workspace-relative) to copy files in.
- **`filesystem__move_file` moves a DIRECTORY too** (Wave 186): the
  whole 83-file `tests/_dat_tmp/` goes to `.trash/_dat_tmp_wNNN/` in ONE
  call (no 83 move calls, no leftover empty dir); restore it the same
  way.  `filesystem__delete_file` refuses (no interactive confirmation).
- The workspace the tools see is `/Users/topik/llm_workspace` (NOT
  `/home/topi/...`); `simplegit__run_git_status` wants
  `project_root="pyhack"`.  No shell-execution tool: `tools/list_skips.py`
  cannot be run (the validator is `tests/test_skip_markers.py`,
  `keyword=skip_marker`) and `nethack_index/tools/generate_index.py`
  cannot be run (`INDEX.md` is stale).  No delete tool: move strays with
  `filesystem__move_file` to `/Users/topik/llm_workspace/.trash`;
  `filesystem__delete_directory` cannot get the interactive
  confirmation, so an empty `tests/_dat_tmp/` dir is left behind
  after the dat copies are moved (git ignores it; harmless).
- `simplegrep__grep`: `max_matches` is a hard cap (pass an explicit
  40 / 60 / 120); no multiline regex; matches inside `__pycache__/*.pyc`;
  works on the C clone.  C macros live in `NetHack/include/*.h`, not
  `src/`.
- `rust__read_source_lines`: workspace-relative paths with
  `context_before` / `context_after` up to 200 each (over 200 is an
  ERROR, not a clamp).
- `simplegit__run_git_log` can go stale right after a commit; trust
  `.git/refs/heads/main` or `git show <sha>`.
- **The pytest runner's file view can lag the workspace for minutes** (a
  just-edited file executes as old bytecode; `inspect.getsource` lies --
  only `dis.get_instructions` tells the truth).  Recipe: write the code,
  verify with mypy / flake8, commit, then run the suite.  Wave 166 saw
  it again: a freshly-added module ran as STALE bytecode (the registry
  pin failed although the import list carried it) -- when a run
  contradicts the tree, RE-RUN before debugging.
- **The shape tripwires are load-bearing**: adding a field to `You`
  fails `test_monster_shape.py`'s YOU_FIELDS pin and the bare-access
  scan -- file it in BOTH that list and conftest's YOU_FIELDS.  Every
  `.<FIELD>` of a You field must sit on a LITERAL `you(...)` call
  (`you(mon).uedibility`, never an alias).  A new `Monster` field goes in
  MONSTER_FIELDS.
- **A `step()` test's rng stream is ORDER-FRAGILE** (per-turn upkeep +
  monster-turn draws interleave with the command's own): use an
  EVERY-DRAW stand-in + a CONTROL run, or a `TraceRng` that records
  every `(a, b, value)`.  A leftover-preset tripwire is NOT a tripwire
  -- the shape that bites is the DRAW-FREE stream.
- **Flake8 is a test** (F821 caught a missing import).  Run it on every
  changed file BEFORE trusting "the suite is green".
- Counting markers without a shell: a THROWAWAY `tests/test_zz_tmp_*.py`
  that imports `tools/list_skips.py` and `assert False` with the counts
  in the message, then move it to `.trash`.
- **Wave 174's probe lesson:** when a pin fails in a way that
  contradicts the code you just read, suspect YOUR OWN ASSUMPTIONS
  before the sandbox -- the Wave-174 round spent a dozen probe runs on
  a `selection.negate()` that was never a flip (C's no-arg arm is a
  whole-map `clear(1)`); the dis / bounds / map dumps were all
  correct, the MODEL was wrong.  A probe that builds the world TWICE
  in one test (the `_build` helper + a manual `Des`) compares two
  DIFFERENT rng streams -- keep a probe to ONE build, and replay the
  program's exact call sequence when you need its intermediate state
  (a `des._dbg`-style hook on the module, removed before the commit).
- **The Wave-175 row-index lesson:** counting table rows with a source
  regex (a `\n    _name(` pattern) MISCOUNTS -- the Wave-175 round read the
  helm-of-brilliance otyp as 97 (a regex over objects_data.py) and
  built a whole "unresolvable id" workaround on it; the DIRECT walk of
  `OBJECTS` answered 96 and the id resolved cleanly.  NEVER derive a
  table index from a source regex -- walk the table at runtime.
- **The pytest runner SWALLOWS `print()` output** (Wave 180): a probe
  that `print`s its dump shows NOTHING in the runner's report -- the
  working probe shape is `assert False, "\n".join(facts)` (the facts
  ride the failure message).  One probe test per level (the runner
  shows the FIRST failure only), keyword-run each.

- **The sandbox's `list_files` / `read_text` read the WORKSPACE
  ROOT, not the project (Wave 183):** `read_text("nethack_index/
  symbols/dungeon.json")` works; `read_text("pyhack/...")` is the
  project-relative form; `../nethack_index/...` is REFUSED ("path
  outside project root").  The symbol index JSONs are `{"functions":
  [{name, span, ...}]}` -- walk `d["functions"]` for a name -> span
  lookup (the cheapest C-span source; grep line numbers are the JSON
  line, not the C line).

- **`filesystem__edit_file` MANGLED a fragment row TWICE in a row
  (Wave 180):** an edit whose oldText / newText differ only in a
  backslash-escape (`r"..."` prefixing) dropped the row's trailing
  characters and a follow-up fix dropped the NEXT row's too.  When a
  fragment row must change, do the whole `_MAP_ROWS` block through
  `mypy_check__run_python` (slice by `t.index("_MAP_ROWS = (")`,
  rewrite the rows, write back) and re-verify EVERY row's width +
  byte-comparison against the `tests/_dat_tmp/` copy in the SAME
  call.  The raw-string form (`r"..."`) is the W605 fix for a
  backslash-in-fragment row (Tou-strt's `\`, Tou-loca's `\.`).

- **A sandbox edit is live immediately** (Wave-175): the
  "stale bytecode" lag did NOT reproduce -- an edited module ran its
  new code on the next pytest run (verified with
  `inspect.getsource`).  When a probe contradicts an edit, re-run
  ONCE, then suspect the model (the Wave-174 rule), not the sandbox.

- **A mutation-check RESTORE can silently fail (Wave 181):** a
  two-edit restore call (restore edit A + apply mutation edit B) left
  edit B APPLIED and edit A's restore LOOKED applied in the diff --
  the next full-suite run showed the mutation's failures.  After
  EVERY mutation restore, re-read the mutated line (`rust__read_source_lines`)
  before trusting the restore; a failed restore shows up as a
  full-suite failure that looks like a NEW bug.

- **`filesystem__edit_file` aborts the WHOLE list on one bad edit
  (re-confirmed Wave 181):** a multi-edit call where one oldText
  missed wrote NOTHING (the tool's echo showed the closest text);
  re-send with the echo's exact text.  The same call's earlier
  edits are NOT applied -- re-check the file state after any miss.

- **The 1-char `des.object` id is the `id=` STRING, NOT the `class_`
  kwarg** (Wave 177): the dat's `des.object("*")` / `"{"` / `"["` /
  `")"` / `"("` rows pass the glyph as C's `id` string; C's
  `find_objtype` answers STRANGE_OBJECT for a class-glyph id (the
  class hint is the separate `class` table key), so the port passes
  `id=ch` -- the class-glyph `class_=` kwarg is a DIFFERENT path
  (`_find_objtype(id, class_)` resolves the glyph through
  `def_char_to_objclass`; the Wave-177 first port used it and the
  seeded draws came out identical, so the fact is recorded, not a
  measured divergence).  The MONSTER side is the opposite: the 1-char
  `des.monster("d")` STRING row IS the `class_=` form (mkclass) --
  'd' is the DOG class (S_DOG, NOT the Dragon class; the Wave-168
  class-glyph lesson): the seeded draws land on jackals / a little
  dog / a fox.

- **A closed door square carries NO observable bit** (Wave 177,
  masked): `des.door("closed", x, y)` on a square that is NOT a door
  in the fragment writes nothing measurable -- the closed-door mask
  is 0, so the door-square-count pin cannot see a dropped closed-door
  row (the samfilb pair).  A LOCKED door row IS visible (the LOCKED
  bit); the closed-door pins are the square's door TYPE only when the
  square already is a door.

- **A random-object row's ORDER is unobservable, its COUNT is not**
  (Wave 177, masked): every random draw's `get_location` walks the
  same open squares, so a re-ORDERED row leaves the seeded square SET
  unchanged (the position-list pin IS the set pin); a DROPPED row
  moves the floor-item count (the count pin catches it).  Record the
  masked order fact; do not "fix" it with an order-sensitive pin.

- **The explicit `peaceful=0` on a PLAYER-TYPE (mk_mplayer) row is
  MASKED** (Wave 177): `mk_mplayer` sets `mpeaceful = 0` itself and
  the row's species (ninja / samurai) are always-hostile, so dropping
  the field changes nothing (the Wave-171 masked lesson, now on the
  mk_mplayer arm).  Keep the field (C's) and expect the mutation to
  survive.

- **The `ljust` space-padded fragment's origin is MEASURED, never
  derived from the stripped width** (Wave 177): the Sam-goal (52-wide)
  and Sam-filb (60-wide) fragments centre at (15,1) / (11,3) through
  the PADDED width; a stripped-width derivation moves the origin (the
  Wave-169 rule, now with the measured pairs).  The FIRST all-space
  row IS the fragment's height (the Wave-169 rule) -- keep it as an
  empty string that `ljust` re-pads.

- **The `historic=1` statue's observable is `spe == 4`
  (CORPSTAT_HISTORIC) (Wave 180):** C's lspo_object statue block
  (3715-3725) ORs the historic / male / female bits into `lflags` and
  writes `spe = lflags` when non-zero; the port's `_montype_fields`
  carries the same arms -- pin the spe (the historic-drop mutation is
  caught by the spe-4 pin).  The `contents=0` field sets the
  SP_OBJ_CONTAINER flag (the statues are created EMPTY -- C 3738-3742).

- **`keep_default_invent=false` WITHOUT an inventory callback is
  OBSERVABLE: the monster spawns KIT-LESS (Wave 180):** C 3374-3375
  sets `has_invent = NO_INVENT` and create_monster's tail (2177-2183)
  runs `mdrop_special_objs` + `discard_minvent` -- the species' kit
  (makemon's `m_initweap` / `m_initinv`) is thrown away.  The
  observables: the monster's EMPTY inventory + the floor-item count
  (the kit does NOT drop).  The `male=` / `female=` fields ride C's
  3350-3357 override arm (an explicit gender beats the random
  species draw; a one-gender species keeps its own).

- **A `type="ordinary"` region row creates NO room record (Wave
  180):** C's lspo_region `room_not_needed` arm (5662-5676 -- OROOM
  + no irregular + no arrival_room) runs `light_region` ONLY.  The
  FILLED rows (morgue / shop / barracks / zoo / temple) DO create
  records (`Room.needfill`); pin the room-list dict for the filled
  rows and the LIT count for the ordinary ones.

- **The percent-gate threshold mutation can be MASKED by the probe
  seed (Wave 180):** the Tou-loca `percent(10)` -> 11 and the
  Tou-fila first `percent(50)` -> 49 mutations BOTH SURVIVED -- the
  seed's draws sit exactly 1 away from the thresholds (a 9 or 10 for
  the 10-gate; a 49 or 50 for the 50-gate), so a ±1 threshold change
  flips nothing.  The boundary-preset lesson (§4) applies to the PIN
  side; for the MUTATION side a single-seed pin cannot see a ±1
  threshold -- record the masked mutation (the gate VALUES are pinned
  through the code itself, the Wave-173 warhorse shape would need a
  3-seed pin if the gate ever matters).

- **The seeded class draw can land on ANOTHER named row's species
  (Wave 180):** Tou-loca's sixteen giant-spider rows + the two `s`
  class rows landed on SEVENTEEN giant spiders + one cave spider --
  a class-row draw is INDISTINGUISHABLE from a named row's draw; the
  count pin (17) IS the pin, and the mlet-count list must budget the
  giant spiders too.  Same for the Tou-fila `C` row -> a CENTAUR-class
  plains centaur (the mlet pin sees CENTAUR, not SPIDER).

- **The succubus / incubus species' NEUTRAL name is "amorous demon"
  (Wave 180):** the dat's `des.monster("succubus", x, y)` rows pin
  through `m.name == "amorous demon"` (the port's PM_NAMES neutral
  table -- the C enum constants differ, the §4 neutral-names rule).

- **The '}' mapfrag glyph is the MOAT terrain, NOT a wall (Wave 181,
  MEASURED):** C's nhlua.c legend maps '}' to the moat type (the
  port's CHAR2TYP `("}", TerrainType.MOAT)`, mapfrag.py 163) -- the
  first-match order makes '-' the HWALL family and '}' its own type.
  A dat file's '}' field (Wiz-loca's keep walls) is therefore MOAT
  squares, and a `replace_terrain` `fromterrain="}"` gate matches
  them.  Read the legend (`CHAR2TYP`) before naming a glyph's
  terrain -- the Wave-167 gate-terrain lesson's mirror.

- **A 76x21 fragment's MEASURED origin is (3,0), NOT the derived
  (3,1) (Wave 181, Wiz-loca):** the hand derivation (the ystart = 0
  EVEN -> the odd-bump -> 1) was WRONG again -- the port centres a
  21-tall fragment at ystart 0 (the frame's own clamp / the
  Wave-167 floor-division arm).  The measure-never-derive rule
  stands: MEASURE every origin through the probe, never derive it
  (the rule has now caught THREE hand-derivations).

- **An irregular ordinary region row CREATES a room record (Wave
  181):** C's lspo_region `irregular=1` arm runs `flood_fill_rm` +
  `add_room` (the port's `region` irregular branch) -- the room
  record IS observable (the room-list pin).  This is the MIRROR of
  the Wave-180 room_not_needed lesson: `type="ordinary"` WITHOUT
  irregular is light-only; WITH irregular=1 it is a room.  The
  contents callbacks run with the room OPEN (C's gc.coder->croom).

- **A quest leader's monster square can move OFF its object square
  (Wave 181, Wiz-strt):** Neferet's `coord=(23,5)` landed at absolute
  (26,6) while her treasure chest at fragment (24,5) stayed at
  (27,6) -- C's `enexto` moved the monster one square when the
  requested square was taken / unsuitable.  Pin the monster's SEEDED
  square and the object's square SEPARATELY (never assume they
  coincide -- the Wave-180 Twoflower chest DID coincide; the fact is
  seed- and square-dependent).

- **The class-glyph rows' SEEDED species share the class with the
  named rows AND with each other (Wave 181):** the 'B' rows (the BAT
  class) landed on bat / giant bat / vampire bat -- the vampire bat
  is ITSELF BAT class, so the mlet count sees the seven named
  vampire-bat rows too (19 BAT-class monsters on Wiz-loca's probe
  seed, not 12); the 'i' rows (the IMP class) landed on homunculus /
  imp / manes / tengu (the port's IMP block, monst_data.py 414-419);
  the 'W' rows (the WRAITH class) landed on barrow wight + raven.
  Pin the SEEDED name lists with the class-sharing budget (the
  Wave-175 / 178 / 180 lessons, re-confirmed three times).

- **A no-`peaceful`-field row's seeded roll can be PEACEFUL (Wave
  181, Wiz-strt's apprentices):** the eight apprentice guards carry
  NO `peaceful=` field; C's table form rolls `rn2(2)` per row and
  the probe seed's rolls made ALL EIGHT PEACEFUL (the Wave-179
  field-absence lesson, re-confirmed).  Pin the SEEDED peaceful
  states, never a blanket "all hostile".

- **The `asleep=1` field is observable through `mon.sleeping`
  (Wave 181, Wiz-goal's captives):** C's lspo_monster attribute
  block sets the sleeping flag; the port's `monster(asleep=1)` ->
  `mon.sleeping = 1` (des.py 2632-2633).  The `asleep` drop mutation
  is CAUGHT by the sleeping pin (the field is NOT masked on these
  rows -- unlike the peaceful=0-on-hostile-species case).

- **The replace_terrain chance-gate mutation is MASKED when the
  probe seed's draws sit far from the threshold (Wave 181):** the
  Wiz-loca third gate's `chance=2` -> 20 mutation SURVIVED every
  pin -- the seed's rolls on the 104 '}' squares all sat >= 20 (the
  Wave-180 boundary lesson, the mutation side).  The STRENGTHENED
  pin (the MOAT-count 138 + the keep-rectangle survivors 101) DOES
  catch it on re-measure -- but a single-seed pin cannot see a
  ±threshold change whose draws are interior; record the masked
  mutation (the 3-seed pin shape would need a boundary seed).

- **The topology's branch end1 / end2 placement runs AFTER the
  placement walk (Wave 182):** C's `add_branch` is reached through
  `init_dungeon_set_depth` (the depth computation's caller, dungeon.c
  966), which runs after `init_dungeon_dungeons`' num_dunlevs roll and
  after the placement walk -- the branch records' end1 / end2 are
  complete before the depth computation and the fixup.  The port keeps
  ONE pass (the module's step 5b); do NOT "fix" it by moving the
  branch records earlier (the chainlevel reads would then see the
  unplaced protos).

- **A collision scan whose seed never collides is MASKED (Wave 182):**
  `parent_dlevel`'s branch-collision do-while (dungeon.c 426-434)
  survived dropping the whole scan -- the probe seed's branch bases
  (Mines 3, Sokoban 7, Quest 13, Ludios 18, Gehennom 27, planes 1,
  Vlad 9) never land on each other, so the scan's first pick is always
  clean.  A boundary seed (two branches sharing a base) would catch
  it; record the masked mutation, do not build a synthetic-collision
  pin (the C data has no such case).

- **A clamp on a field no data record exercises is MASKED (Wave 182):**
  `_read_entry`'s positive clamp (C 952-953) survived -- every data
  record's entry is either 0, negative, or within its depth.  Same
  shape: the mutation is unobservable in the DATA, not in the code.

- **The maze walkers' `flags = 0` half is unobservable (Wave 184):**
  C's `walkfrom` / `mazewalk` write `levl[x][y].flags = 0` alongside
  the typ; the port's `Tile` has NO generic `flags` field (C's rm.flags
  is the altarmask / wall_info overload, split into `Tile.altarmask` /
  `Tile.wallprop`), so the maze walkers carry the typ write only (the
  named divergence at `core.mkmaze._write`).  C's `okay()` only admits
  a move into a STONE square, so a carved square is never re-admitted
  -- the IS_DOOR guard is belt-and-braces, NOT a loop terminator.
- **`fill_empty_maze` reads the GLOBAL `gx.x_maze_max` / `gy.y_maze_max`
  (decl.c 840/853: `(COLNO-1) & ~1` / `(ROWNO-1) & ~1`), NOT the des
  frame's maze bounds (Wave 184):** `lspo_map`'s fragment placement does
  NOT touch the globals, so on a small test map the frame's bounds make
  `mapfact` huge and the stock loops run forever (the port's first draft
  hung on exactly that).  The port reads `(map_.width - 1) & ~1` /
  `(map_.height - 1) & ~1` -- the C truth.
- **`maze1xy` on an all-STONE map ALWAYS gives up (Wave 184):** C's
  `is_ok_location(x, y, DRY)` needs `space_pos(typ)` (typ > DOOR), and
  STONE is NOT space_pos -- so a solid level's stock picker exhausts its
  2000 tries and answers the LAST draw (an even square is possible).
  A `maze1xy` pin must CARVE ROOM squares first (the real mazewalk
  callers run on a carved level); a humidity=0 pin on a solid map tests
  the give-up path, not the picker.
- **A loose "corridor near the start" pin MASKS the mazewalk parity
  bump (Wave 184):** walkfrom from an odd/odd start reaches only
  odd/odd cells (2-square steps), so the parity-bump WRITE square
  (odd/even, e.g. (35,8) for a west walk from (36,8)) is written ONLY
  by the bump -- pin THAT square's terrain to catch the bump's
  direction.  The first draft's `any(|rx-35|<=4 ...)` corridor pin
  SURVIVED the x-bump direction flip.
- **The `fill_empty_maze` threshold pin needs a seed ABOVE BOTH
  thresholds (Wave 184):** the C gate is `mapcount > mapcountmax//10`
  (140 on an 80x21 map); a `//2` mutation threshold is 702 -- a seed
  between them (e.g. mapcount 644) survives the mutation.  Unmark a
  region large enough to sit above BOTH (the port's pin unmarks y<=12,
  mapcount 988).
- **The topology is rng-parameterised, never a global (Wave 182):**
  `init_dungeons(world, rng)` takes C's global seed as a parameter;
  every draw (chance gates, num_dunlevs rolls, placement picks, the
  branch walk) rides it in C's order.  The module docstring carries
  the draw-order notes -- keep them when adding a draw.

- **The demo / mklev worlds keep the linear behaviour on purpose
  (Wave 182):** dnum 0 IS The Dungeons of Doom; `depth` /
  `level_difficulty` reduce to `world.lev`; `world.uz` tracks
  `world.lev` (goto_level keeps the pair in step).  A world that ran
  `init_dungeons` reads the topology; a world that did not keeps the
  old answer -- the two shapes coexist by design (`rules.
  level_difficulty` delegates on `world.dungeons`).

## 5. Next steps

**PLAN-SPLEV PHASE 9 IS COMPLETE (Wave 187); THE QUEST IS CLOSED (Wave
188); §6 ROW 11 (GEHENNOM) IS COMPLETE -- 14 OF 14 (Waves 167, 189-194:
`valley` + `sanctum` (167), `tower1` / `tower2` / `tower3` (189),
`fakewiz1` / `fakewiz2` (190), `wizard1` / `wizard2` / `wizard3`
(191), `orcus` / `asmodeus` (192), `baalz` (193), `juiblex` (194)).
Row 12 (the Quest) is COMPLETE and VERIFIED (landed Waves 168-181,
audited in Waves 185-186, its last defect fixed in Wave 188).
`level_init`'s styles: solidfill / mines / mazegrid / maze / swamp are
LIVE; only `rogue` (and `none`) stay named phase-0 gaps.

**Wave 196 landed `fixup_special`'s level-identity chain:** the
predicates (`core.dungeon.on_special_proto` + `is_medusa_level` /
`is_stronghold` / `is_baal_level`), the `gb.bughack` box
(`core.splev.BUGHACK`, read by `wall_cleanup` / `fix_wall_spines`),
`core.mkmaze.baalz_fixup`, the stronghold graveyard flag and the Mine
Town `has_town`.  What is STILL a named skip in `fixup_special`: the
water / air level's `setup_waterlevel` (`sanctum-endgame`), the medusa
leaderboard statues (`leaderboard` -- needs `mk_tt_object`'s
`tt_oname` scoreboard pin + the three statue draws), the quest
cleric's graveyard flag (`roles`), the ransacked Mines'
`stolen_booty` (`towns` -- the orc gang names, migr_booty_item's
migration, the orc captain + shiny_orc_stuff), and the
`place_lregion` / `place_branch` machinery of the LR_BRANCH /
LR_PORTAL / LR_UPSTAIR / LR_DOWNSTAIR arms (phase 8's branch stairs).

**THE NEXT WAVE IS A CHOICE (§3.1):** (a) ARCHITECTURE.md's items 8-10
(the endgame surface + the gods; one home per C function; the ring /
`#adjust` / loot-menu residue); (b) a further Quest / Gehennom
fidelity sweep (cheap -- the Wave-186 dat-audit probe is the reusable
shape); (c) PLAN-SKELETON.md (the user deferred it; it is live again
for a user decision -- the last nine rounds kept it deferred); (d) the
remaining named gaps a level program can hit: `fixup_special`'s LAST
FOUR identity arms (the medusa leaderboard statues -- the closest: it
needs `mk_tt_object` / `tt_oname` + the three statue draws; the
ransacked Mines' `stolen_booty`; the quest cleric's graveyard flag;
the water / air level), the `makemaz` protofile registry,
`mkinvokearea`, or the phase-10 leftovers (the makemaz CALLER, the
Planes).

**Still open in PLAN-SPLEV:** §6 row 13 the Planes (out of scope);
phase 10 (Sokoban / Gehennom / the Quest / the Planes); the makemaz
protofile registry (its named skip, `mkmaze.c 1129-1195 -- needs
proto-registry`) rides the proto-level dispatch work; and makemaz still
has NO production caller -- `core.worldgen.generate_level` does not run
it for a mazelike level yet (the phase-10 wiring).

**Then ARCHITECTURE.md's remaining items:** the endgame surface and
the gods (item 8); one home per C function (item 9: `core/weapon.py`'s
11 stubs whose implementations live in `core/mthrowu.py`;
`core/worn.py`'s 16 `<Type>_on` / `<Type>_off` stubs); the ring /
`#adjust` / loot-menu residue (item 10).  The L3 trampoline (`mmove`
/ `_monster_turn` as generators) stays deliberately deferred
(PLAN-MHITM-PURE.md §6).

The still-open phase-0/4/5/6 gaps a level program can hit (named
SKIPs): the 80x21 `Map` + console viewport (the generators still build
40x20), lighting, the full trap table; `lspo_trap`'s create_trap
parameter set (1812-1846); `lspo_map`'s in-room placement arm
(6181-6188); `level_init`'s non-mines styles (solidfill / maze /
rogue / swamp / mazegrid -- solidfill is LIVE as of Wave 156, maze /
mazegrid Wave 184, swamp Wave 194; rogue / none stay named);
`fixup_special`'s last four identity arms (Wave 196 landed the
stronghold / baalz / Mine Town arms; the water / air, medusa,
quest-cleric and ransacked arms keep their SKIP rows); `flip_level`'s
`extras` half (`#wizfliplevel` only) and its
rolling-boulder launch / conjoined-pit trap arms; the phase-5 monster
arms (`create_monster` cannot honour mk_roamer / christen_monst /
appear_as / minvis / mfrozen / the vampshifter newcham / In_mines
re-roll) and object arms (oname / achievement / begin_burn /
bury_an_obj); and `mineralize` (mklev.c 1554 row).  THE VIBRATING SQUARE LANDED (Wave
195): `core.dungeon.invocation_lev` + core.mkmaze's
pick_vibrasquare_location / invocation_pos / `Map.inv_pos` + makemaz's
invocation arm (the down staircase replaced by the VIBRATING_SQUARE
trap).  What stays unported around it: `mkinvokearea` (mklev.c
2413-2501 -- the invocation-area carve, and its `do_invoke` caller does
not exist yet) and `occupied`'s invocation-position disjunct (no World
in the signature).

**Housekeeping (every wave):**

- keep this file to these 5 sections; §2 carries the CURRENT wave (and
  at most the previous one) -- per-wave history goes to CHANGES.md;
- keep every PLAN status header and `done/README.md`'s tables in sync
  in the same commit; the per-wave definition of done is
  ARCHITECTURE.md's "Definition of done for a wave";
- `nethack_index/INDEX.md` is regenerated when the wave changed the
  pyhack tree (still open -- see §4's tooling note).
