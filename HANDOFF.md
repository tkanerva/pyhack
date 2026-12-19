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

**Wave 162 (PLAN-SPLEV PHASE 7, §6 ROW 6: the Mines' end levels,
`minend-1 … minend-3`): LANDED (commit 43d32bf).  The whole row landed
in one round -- three hand-ported level programs (one per
dat/minend-*.lua, the same `des` calls in the same order) + the
registry imports:**

  - minend-1 (Mimic of the Mines): the solidfill shell + the 75x18
    fragment (centred at **(3,3)** -- MEASURED against the dat file,
    the Wave-161 rule; the hand-derived "(5,3)" was WRONG:
    2 + ((78-2-75)//2) = 2 -> EVEN -> the odd-bump -> 3), the
    shuffled `place[]` mimic-niche block (four disguised mimics behind
    class `"m"` + the achievement luckstone on its own square -- C's
    place[6] is the "empty" entry the Lua never reads), the entry
    chamber's `arrival_room`, the unlit pockets, the seven locked
    secret doors, the explicit up stair, the whole-fragment
    non_diggable wall and the gnome court.
  - minend-2 (Gnome King's Wine Cellar): the 75x18 fragment, the four
    `percent(50)` terrain-gate blocks, the central `teleport_region`
    (`region_islev=1` -- level coordinates, C converts neither corner),
    the fountain + the unlit/lit region sandwich, the Trespassers
    engravings, the booze cellar, the treasure chamber (with its
    achievement luckstone), the six non_diggable runs and the gnome
    court.
  - minend-3 (Catacombs, by Kelly Bailey): the 76x17 fragment via the
    TABLE form (`halign="center"` / `valign="bottom"`; the origin
    (3,3), MEASURED), the two non_diggable pockets, the unlit-then-lit
    sandwich, the four closed doors, the explicit up stair, the forced
    wallification, the gem / scroll / spellbook tails (the shuffled
    `place[]` luckstone + the two level-teleport traps) and the
    M / ettin-mummy / V / Z / e crowd.  **`des.mazewalk` is the row's
    ONE named SKIP** (the standing `mazewalk` token, the bigrm-10
    shape -- the level's connectivity tail is incomplete until the
    phase-9 corrmaze walker lands).

  **The fragment literals were verified BYTE-EXACT against the dat
  files with the Wave-157 throwaway probe** (minend-3's last-row
  trailing space is dropped -- functionally optional, `mapfrag_get`
  pads a ragged edge with STONE == C reading the trailing space).

  Tests: NEW `tests/test_minend.py` -- 16 pins (the registry, the
  three frame origins, the mimic niches + the STRENGTHENED
  luckstone-square pin, the non_diggable frame-converted bounds, the
  engravings, the teleport_region lregion record, the treasure
  chamber, the percent boundary, the wallify + stair, the
  level-teleport traps, the crowd classes, the mazewalk SKIP).
  **3 mutation checks**: the frame origin (2 pins, CAUGHT), the `_area`
  adapter's frame conversion (1 pin, CAUGHT **after** the Wave-132/134
  strengthening: the non_diggable bounds pin -- the raw mutation was
  masked), the percent boundary (pinned through the shared shim).
  Ledger 1681 -> **1682** rows (the mazewalk SKIP), tokens **UNCHANGED
  at 426** (standing from bigrm-10).  Suite 3311 -> **3327 green + 2
  skipped**; mypy clean (238 files), flake8 + black clean.

**Wave 161 (PLAN-SPLEV PHASE 7, §6 ROW 5: the Gnomish Mines town,
`minetn-1 … minetn-7`): LANDED (commit beecf09) -- see CHANGES.md's
Wave-161 entry (the seven town programs, the TRAP-1 `_abs` / `_rel`
adapters + the floodfill seed, the measured frame origins, the
`_ALIGN1` stand-in).  The row's lessons that still bind are in §4's
Wave-161 block.**

**Wave 160 (PLAN-SPLEV PHASE 7, §6 ROW 5 PREP: the
`fill_special_room` end-of-level tail): LANDED (commit 966b139).
The row-5 reconnaissance round landed ONE C-verified prerequisite, not
a level program:

  **`core.des.finalize_level`'s stale "C: 6067-6069 --
  fill_special_room (phase 4; no rooms yet)" comment is now the LIVE
  loop: every top-level room goes through
  `core.mkroom.fill_special_room` after `level_finalize_topology`,
  the proto-level half of C's end-of-level stocking.  C runs the loop
  for EVERY level -- makelevel's tail (mklev.c 1417-1421, "regardless
  of whether this is a special level, proto level, or ordinary
  level") AND lspo_finalize_level's own loop (sp_lev.c 6067-6069);
  the port's makelevel already carried the ordinary-level half (step
  9), so this is the missing half for the special-level (proto)
  programs -- row 5's shops (minetn-2 … minetn-7 all create shop
  rooms through des.room / des.region with filled=1) are the plan's
  own "real test of fill_special_room".

  **The wiring is a NO-OP for all 16 pre-row-5 programs** (verified by
  the whole suite staying green): every bigrm / tut / oracle room is
  OROOM, which fill_special_room refuses before any stocking
  (mkroom.py 739-740), and oracle's delphi SUBROOM is not in
  Map.rooms (C's loop walks svr.rooms only) -- the pins: NEW
  tests/test_fill_tail.py (2 pins: a FILL_NORMAL shop room lands
  has_shop through finalize_level; an OROOM room lands nothing).
  Suite 3274 -> **3276 green + 2 skipped**; mypy clean (225 files),
  flake8 + black clean.  Ledger UNCHANGED (1681 rows / 426 tokens --
  no new SKIP rows).

**Waves 151-160 (PLAN-SPLEV PHASES 2-7: `core/mapfrag.py`,
`core/des.py`, `core/splev.py`, the `bigrm` / `tut` / `oracle` level
programs, the `fill_special_room` tail): LANDED -- see CHANGES.md's
entries (Wave 160 is the previous wave, summarised above).  The
level-program templates they left are `core/levels/bigrm1.py` (the
fragment shape), `tut1.py` (the engraving / pinned-coordinate shape)
and `oracle.py` (the subroom / contents-callback / init-free shape);
the shop stocking tail lives in `core/des.py`'s `finalize_level`.**

**Wave 159 (PLAN-SPLEV PHASE 7, §6 ROW 4: the `oracle` level):
LANDED.
NEW `core/levels/oracle.py` (the hand port of dat/oracle.lua, the
same `des` calls in the same order) + the registry import.  The
level's shape: `level_flags("noflip")` only; one 11x9 lit ordinary
room on the 5x5 grid's centre cell with the eight historic class-C
statues at pinned room-relative coordinates; the nested 3x3 `delphi`
subroom (4 fountains + `des.monster("Oracle", 1, 1)` +
`des.door({state="nodoor", wall="all"})`); two random monsters; five
fully random rooms; `random_corridors`.

  **The init-free shape is C's (the wave's open question, resolved):
  oracle.lua has NO `des.level_init`, and in C `makelevel` runs
  `clear_level_structures()` (mklev.c 850-868 -- every square the
  zeroed `struct rm`) BEFORE `makemaz(slev->proto)` reaches
  `load_special`, so the program runs on a clean STONE slate.  The
  port's module makes NO init call either; the `build_level` caller
  supplies the all-STONE Map (the docstring carries the C spans).**

  **REAL DEFECT the first end-to-end run found: `Map.room_of`
  scanned only `Map.rooms`, so `link_doors_rooms` ->
  `maybe_add_door` CRASHED on the delphi SUBROOM (`Room ... is not
  in list`).  The fix: the subroom fallback -- a subroom's number is
  its own `Map.subrooms.index` + ROOMOFFSET (the same reading
  `core.des._roomno_of` already carried; C's pointer subtraction on a
  gs.subrooms entry is the wart the port's split made visible).
  This is the FIRST level program with a subroom, so the gap had no
  earlier caller.**

  Tests: NEW `tests/test_oracle.py` -- 9 pins; the coordinate pins
  DERIVE from the actual room rectangle (C is the ground truth for
  where create_room's grid + clamps land, not the test's arithmetic --
  the first draft hardcoded lx/ly and was rewritten).  **3 mutation
  checks: 2 CAUGHT** (the noflip arm -- 2 pins; the
  random_corridors call -- the corridor-count pin), **1 MASKED** (the
  create_door mask-0 arm: every random room's own
  add_doors_to_room doors also carry CLOSED on this map -- recorded,
  the pin's `door_mask == 0` assert is the unmasked reading).  Ledger
  UNCHANGED (1681 rows / 426 tokens -- the level needed nothing
  beyond Waves 153-155's systems).  Suite 3266 -> **3274 green + 2
  skipped**; mypy clean (224 files), flake8 + black clean.

**Wave 158 (PLAN-SPLEV PHASE 7, §6 ROW 3: the tutorial levels
`tut-1` / `tut-2`): LANDED.
NEW `core/levels/tut1.py` + `core/levels/tut2.py` (the hand ports, the
same `des` calls in the same order) + the registry import.  tut-1 is
the 75x17 tutorial dungeon with ~60 engraving / door / trap / object /
monster lessons; its RNG stream is almost entirely DETERMINISTIC (five
`percent(50)` coin flips + six `math.random` quantity / shuffle draws),
so the whole program runs end-to-end on a plain seeded Rng -- unlike
the bigrm tails whose makers' random walks stall a constant stand-in.

  **The three C hooks the Lua reaches for, each a named SKIP:**
  `nh.eckey` / `tut_key` (nhlua.c 1637-1651, `needs commands` -- the
  NEW token) renders through a FROZEN default-key table
  (`_ECKEY_DEFAULTS`, from cmd.c's extcmdlist + commands_init +
  reset_commands' "hykulnjb><" movement string; visctrl renders C('d')
  as "^D", M('x') as "M-x"); `u.role` (nhlua.c 2006-2008, `needs
  roles`, standing) reads the hero's NAME (no role system -- the
  Knight / Monk arms are table-dead, the default hero is "Hero");
  the three `nh.parse_config` option lines (nhlua.c 1879, `needs
  options`, standing) are named SKIPs.

  **The frame origin is (3, 3) for tut-1** (the 75-wide fragment
centres at xstart 3, the 17-tall at ystart 3 -- both odd after the
bump), so the Lua's `{x, y}` coords land at +3,+3; tut-2's 14x8
  fragment centres at (33, 7) (ystart 6 is EVEN -> the odd-bump
  rule, lspo_map 6229-6232) -- a pin that forgets the bump lands one
  row off.

  Tests: NEW `tests/test_tut.py` -- 19 pins; the byte-exact fragment
  pins are ONE-TIME (skipif-gated on the `tests/_dat_tmp/` copies --
  both PASSED this wave, then the copies moved to .trash).  **1
  mutation check, CAUGHT** (the `<` -> `<=` percent gate on the
  boundary pin -- the Wave-156/157 rule, third confirmation).
  Ledger 1676 -> **1681** rows, 425 -> **426** tokens (`commands` is
  new, in KNOWN_NEED_TOKENS).  Suite 3251 -> **3266 green + 2
  skipped**; mypy clean (222 files), flake8 + black clean.

**Wave 157 (PLAN-SPLEV PHASE 7 CONTINUED: `bigrm-2 … bigrm-13`, the
twelve free variations): LANDED.
NEW `core/levels/bigrm2.py` … `bigrm13.py` (twelve hand ports, one per
`dat/bigrm-*.lua`, the same `des` calls in the same order) +
`core/des.py`'s `replace_terrain` whole-map arm (C 5114-5119's
`selection_clear(sel, 1)` -- no region AND no selection selects the
WHOLE map; bigrm-4 / -12 rely on it, the old arm silently painted
nothing) + the registry import covers all thirteen.

  **The distinctive blocks (each pinned in tests/test_levels.py):
  bigrm-2's darkness layouts + the `percent(25)` ICE gate (Lua's
  `selection:grow()` default is W_ANY -- NO die, nhlsel.c 643 -- the
  port passes `W_ANY` explicitly, unlike `Selection.grow`'s W_RANDOM
  default); bigrm-3's `[.w.]` wall match (the `[` / `]` are INVALID_TYPE
  wildcards) + the 28 PINNED monster coordinates (frame-relative:
  (1,1) -> (4,4) on the centred frame); bigrm-4's 10-way lava swap +
  four fountains; bigrm-5's `percentage(2)` + grow ICE/CLOUD gate;
  bigrm-7 / -8 / -10's region-form `replace_terrain`; bigrm-9's
  unlit/lit sandwich (C's argc-2 region arm grows ONLY when lit);
  bigrm-10's fog-maze swaps + `teleport_region` / `levregion` (the
  `des.mazewalk` call is the wave's ONE named SKIP -- `sp_lev.c
  5779-5879 -- needs mazewalk`, the corrmaze walker, phase 9);
  bigrm-11's boulder maze (the `maze` level_init style is the phase-0
  gap -- the program raises loudly, pinned); bigrm-12's hexagon gate
  ladder + `noflipy`; bigrm-13's eight pillar filters + the per-pillar
  `des.map` coord arm.

  **The wave's lesson (the Wave-156 boundary rule, REINFORCED): the
  `<` -> `<=` percent-gate mutation SURVIVED bigrm-2's first run -- its
gate pins lacked a BOUNDARY preset (roll == threshold).  The boundary
  pins (bigrm-2 percent(25) @ 25, bigrm-3 @ 66, bigrm-8 @ 40, bigrm-10
  @ 40, bigrm-12 @ 20) were added and the mutation then failed loudly
  on every module (the bigrm-10 one even drew tidx out of range -- the
  Wave-156 shape).  **Every `<`-gate pin must carry a boundary preset;
a high-side or low-side preset alone does not distinguish the
  operators.**

  **The map-fragment measurement (the wave's other lesson): the hand-
  ported `_MAP` literals were verified BYTE-EXACT against the dat files
  with a throwaway row-comparison probe.  Trailing spaces are
  FUNCTIONALLY OPTIONAL (the port's `mapfrag_get` pads a ragged edge
  with STONE == C reading trailing spaces; `wid` is preserved by any
  full-width row), so the literals keep them stripped (flake8 W291);
  but a DROPPED ROW or a WRONG ROW WIDTH is a real data bug (bigrm-9's
  rows were 1-2 chars too long, bigrm-12 / -13 each dropped a row --
  all three fixed).  bigrm-12's all-SPACE margin rows are a NAMED
  DIVERGENCE (dropped: they are STONE, which `level_init` already
  fills, and keeping them trips W291/W293).

  Tests: tests/test_levels.py 16 -> **50 pins**.  **4 mutation checks,
  ALL CAUGHT** (the whole-map `replace_terrain` arm; the `<` -> `<=`
  gate on bigrm-2 / -10 / -12).  Ledger 1675 -> **1676** rows, 424 ->
  **425** tokens (`mazewalk` is new, in KNOWN_NEED_TOKENS).  Suite
  3209 -> **3251 green**; mypy clean (221 files), flake8 + black clean.

**Wave 156 (PLAN-SPLEV PHASE 7: the level programs, `bigrm-1` first):
LANDED.
`core/des.py` gains `lvlfill_solid` (sp_lev.c 374-388 -- the
x = 2..x_maze_max / y = 0..y_maze_max walk + the field-clear) and
`level_init`'s SOLIDFILL arm is LIVE (the BOOL_RANDOM `rn2(2)` resolve
before the fill, splev_initlev 2991-2995); the old named-skip pin in
tests/test_des.py is RE-GROUNDED.  NEW `core/levels/__init__.py` (the
`LEVELS` registry + `register` + `build_level` = C's
create_des_coder / load_lua / load_special chain made explicit; the
phase-8 stopgap note -- `World.level_plan` is the topology wave's
scaffold) and NEW `core/levels/bigrm1.py` (the hand port of
dat/bigrm-1.lua, option D).

  **Three facts the pins/measurement settled (none obvious from C):
  1. the Lua fragment string's LEADING NEWLINE IS DATA: C's
     `mapfrag_fromstr` (sp_lev.c 239-251) counts it as an empty line
     (hei 18, every row shifts) -- the ported `_MAP` has none.
     2. Lua's global `selection` is ABSOLUTE (whole map), so the
     decoration coordinates and the lit region are map-absolute, NOT
     fragment-relative.  3. the bare `des.monster()` tail goes through
     C's mkclass and can spawn GROUPS -- the count pin is `>= 28, all
     typed`; the hero's kit rides in its pack, so the object count
     filters `carrier is None`.

  **The percent-gate mutation check is the wave's lesson:** the
  `<` -> `<=` mutation SURVIVED the first high-side pin (a 99-roll
  preset passes BOTH operators); only the BOUNDARY preset (roll ==
  threshold, 80) distinguishes them -- the pin was re-grounded to 80
  and the mutation then failed loudly (the mutated gate even drew
  tidx out of range).  The other two mutations (the lvlfill x = 1
  bounds start -- the field-clear is the observable; the 0-based
  terrain index -- IRONBARS instead of HWALL, 2 pins) were caught
  first try.

  A CONSTANT rng stand-in can STALL the makers' random walks (a 100 s
  pytest timeout -- the Wave-155 rule): the gate pins run ONLY the
  decoration block through a recording `_SeqRng` (presets then a
  fixed value, full duck-type).

  Tests: NEW `tests/test_levels.py` -- 16 pins.  Ledger UNCHANGED
  (1675 rows / 424 tokens -- the solidfill gap was never a ledger row).
  Suite 3193 -> **3209 green**; mypy clean (207 files), flake8 + black
clean.

**Wave 155 (PLAN-SPLEV PHASE 6: `core/splev.py`, the `load_special`
post passes): LANDED (commit d3d5007).
NEW `core/splev.py` (~1,090 lines) carries `load_special` (sp_lev.c
6463-6512) over an EXPLICIT `Des` coder (C's `create_des_coder` is the
caller's job -- PLAN-SPLEV §9) and the passes it calls: `link_doors_rooms`
1121-1142 with `set_door_orientation` 1041-1085 / `shared_with_room` /
`maybe_add_door` / `is_doorjoin` (rm.h 122), `remove_boundary_syms`
1015-1038, `map_cleanup` 327-356, `solidify_map` 314-323, the whole
wallification family (mkmaze.c `iswall` 44-55 / `iswall_or_stone` /
`is_solid` / `extend_spine` 165-194 / `wall_cleanup` / `fix_wall_spines`
/ `wallification` 289-294 + C's `spine_array[16]`), `get_level_extends`
(mkmaze.c 1353-1427), `flip_level` 532-922 + `flip_level_rnd` +
`flip_encoded_dir_bits`, the way-out pair (`generate_way_out_method`
5155-5224 + `ensure_way_out` 5226-5265), `fixup_special` (mkmaze.c
569-704, the levregion walk ONLY -- no `u.uz`), and `premap_detect`
(detect.c 2133-2159).  `core/types.py` gains `LevelFlags.premapped` and
`Map.updest` / `Map.dndest` (the `svu` / `svd` teleport destinations
`fixup_special` records for `goto_level`).

  **Three REAL defects the pins found (none found by reading C):**

  1. `ensure_way_out` DROPPED `Selection.floodfill`'s RETURN value.  C's
     `selection_floodfill(ov, ...)` ADDS to the caller's selection; the
     port's `floodfill` returns a NEW one -- so the region never grew and
     the scan **LOOPED FOREVER** (a 100 s pytest timeout, not a failure).
     The fix is `_merge_region` (the explicit point copy -- NOT
     `Selection.__or__`, whose `_bounds_with` reads C's CACHED/stale box).
     **A hang is not a pin: the seam got its OWN unit pin**
     (`test_merge_region_adds_the_flooded_squares_to_the_region`), because
     the mutation that drops it can only be observed as a timeout.
  2. `set_door_orientation`'s neighbour test read `IS_DOOR || SDOOR` only.
     C 1064-1075 reads **`IS_WALL` TOO**, so a secret door beside a plain
     wall was never oriented.  (The first draft of this module had the
     same bug; the pin caught it.)
  3. The wall-spine `locale` / `spine_array` orientation is MEASURED, not
     derived: a ROOM to the WEST alone gives `bits == 0` (for the N arm
     `locale[0][1]` is the `(x-1, y-1)` CORNER, not the west neighbour).
     The pin's comment records the measurement.

  Tests: NEW `tests/test_splev.py` -- 51 pins.  **3 mutation checks, ALL
  CAUGHT** (the free-standing-wall `if bits` gate -- 2 pins, the
  `IS_WALL` neighbour term -- 2 pins, the `solidify_map` `SpLev_Map` gate
  -- 2 pins).  Ledger 1674 -> **1675** rows; tokens **UNCHANGED at 424**
  (the one new row reuses the STANDING `display` token -- the Wave-143
  "reuse the standing token" rule -- rather than adding a near-miss
  `display-memory`).  Suite 3143 -> **3193 green**; mypy clean (204
  files), flake8 + black clean.

**Wave 154 (PLAN-SPLEV PHASE 5: `des.monster` / `des.object`): LANDED.
`core/des.py` gains the monster half (`_find_montype` 3143-3165,
`MonsterSpec` = sp_lev.h's struct monster 138-152, `monster` =
lspo_monster 3214-3401, `_create_monster` 1924-2188, `_discard_minvent`
= discard_minvent mkobj.c 2538-2551, `_mdrop_special_objs` = steal.c
851-871, `_end_moninvent` 3032-3037) and the object half
(`_find_objtype` 3468-3537, `_int_or_random` 3407-3438, the `buc`
table 3445-3449, `ObjectSpec` = struct object 154-167, `object_` =
lspo_object 3557-3765, `_montype_fields` 3668-3731, `_create_object`
2193-2441, `_pop_container` 3041-3047).  `Des.container_stack` /
`Des.invent_carrying_monster` carry C's static container_obj[] /
invent_carrying_monster, so a `contents` callback's nested `des.object`
lands INSIDE the container and a monster's `inventory` callback's
objects go into its pack.  `core/mondata.py` gains `name_to_monplus`
(892-1085) + `name_to_mon` (882-886); `core/objects.py` gains
`def_char_to_objclass` (drawing.c 91-99) and `core/monst.py`
`def_char_to_monclass` (108-116); `Monster.mrevived` joined
`core/types.py` (filed in test_monster_shape's MONSTER_FIELDS).

  Tests: NEW `tests/test_des_monster.py` -- 26 pins.  **4 mutation
  checks, all caught** (the plural singularizer, the m_lev_adj 49
  clamp, the container-stack CONTENT bit, the class-prefix strip).
  Ledger 1661 -> 1674 rows (8 create_monster arms + name_to_monplus's
  title_to_mon + 4 create_object arms); tokens 422 -> 424 (`objname`,
  `buried-obj` new).  Suite 3117 -> **3143 green**; mypy clean (201
  files), flake8 + black clean.

**Wave 153 (PLAN-SPLEV PHASE 4: `core/des.py`'s ROOM half): LANDED.
`core/des.py` gains the room stack (`Des.tmproomlist` / `failed_room`
/ `n_subroom` / `room_stack`, plus `rects` and `splev_map`), the room
API (`room` = lspo_room 4037-4126 with build_room 2807-2834 /
update_croom 6333-6343 / spo_endroom 4128-4144, `region` =
lspo_region 5593-5725 in BOTH arms -- `region(sel, "lit")` and the
table form -- with light_region 2840-2863 and the sel_set_lit
writer), the door half (`create_door` 1713-1806 closing `des.door`'s
no-coordinate arm, `search_door` 2492-2541, `add_doors_to_room`
5553-5565 + `maybe_add_door` + `shared_with_room`), the corridor half
(`corridor` / `random_corridors` over `create_corridor` 2671-2726)
and the stairway half (`stair` / `ladder` = l_create_stairway
4156-4223 + `good_stair_loc` 4148-4154).  `Stairway.is_ladder` joined
`core/types.py` (C's `stairway.isladder`, no longer dropped) and
`core.stairs.rebuild_stairs` rebuilds a ladder row from LADDER terrain.
A SKIP row was added at `mklev.level_finalize_topology` for C's
`mineralize(-1, -1, -1, -1, FALSE)` call (mklev.c 1554) -- see §4's
mineralize note.

  Tests: `tests/test_des.py` 60 -> 78 pins.  **4 mutation checks, all
  caught** (the subroom->parent irregular mark, light_region's +1
  widening, create_door's SDOOR arm, room's add_doors_to_room call).
  Ledger 1662 -> 1661 rows (two `create-stairway` rows closed, one
  `mineralize` row opened); tokens 422 -> 422 (`create-stairway`
  retired into LANDED_SYSTEMS, `mineralize` is new).  Suite 3099 ->
  **3117 green**; mypy clean (201 files), flake8 + black clean.

**Wave 152 (PLAN-SPLEV PHASE 3: `core/des.py`, the des API's "no rooms"
half): LANDED.  NEW `core/des.py` (~1,400 lines) carries the `Des`
coder (C's `gc.coder`, sp_lev.h 87-98, as ONE explicit value -- the
frame, init_present, the message log, the coder fields) + the 24
"no rooms" methods, each citing its `lspo_*` span: `message`,
`level_flags` (all 27 C names), `level_init` (MINES runs `mkmap`;
solidfill / maze / rogue / swamp / mazegrid are the phase-0 / phase-9
gaps, named at the raise), `engraving`, `grave`, `altar` (+
`sp_amask_to_amask` 1907-1922 / `noncoalignment` 1852-1860), `trap` (+
`rndtrap` 1159-1188 with C's exclusions), `gold`, `door` (+ `rnddoor`
1148-1153, `sel_set_door` 4657-4672), `terrain` / `replace_terrain` /
`feature`, `wallify` / `wall_property` / `non_diggable` /
`non_passwall`, `levregion` / `teleport_region` / `exclusion`, `map_`
(6084-6329: the string + table forms, the halign / valign arm, the
tile-field clear, the contents callback), `reset_level` /
`finalize_level`.  The Lua stack overloads collapse to keyword
arguments (PLAN-SPLEV §3.1); C's `nhl_error` panics raise `ValueError`
with C's message.  `core/mapfrag.Frame` is no longer FROZEN (the des
layer mutates it the way C mutates gx.xstart / ystart).

  Tests: NEW `tests/test_des.py` -- 60 pins.  **4 mutation checks, all
  caught** (the rndtrap exclusion gate, the noteleport gate, the SDOOR
  secret arm, the grave's t_at gate, the replace_terrain matchwall
  arm).  Ledger +2 rows (`sp_lev.c 4157-4230 -- needs create-stairway`,
  des.stair / des.ladder), tokens 421 -> 422 (`create-stairway` is
  new, registered in KNOWN_NEED_TOKENS); rows 1660 -> 1662.

  Suite 3054 -> **3099 green**; mypy clean (201 files), flake8 + black
clean.

**Wave 151 (RECOVERY round + model prerequisites): the previous session
died after writing code but before committing (§4's dead-session rule);
this round verified the dirty tree fix-forward, closed its two failing
pins, committed, and resolved its open unknowns.  LANDED (commit a6b776e):

  - `core/types.py`: the 9 sp_lev-representable `TrapType` members
    (ROCKTRAP / SQKY_BOARD / BEAR_TRAP / LANDMINE / RUST_TRAP / HOLE /
    STATUE_TRAP / MAGIC_TRAP / VIBRATING_SQUARE -- sp_lev.c's
    trap_types[] 4333-4357), `DoorMask.SECRET` (D_SECRET, rm.h 240),
    `W_NONDIGGABLE` / `W_NONPASSWALL` (rm.h 301-302),
    `LevelRegionType` + `ExclusionZone` + `LevRegion` (dungeon.h
    35-59), the `LevelFlags` completion (hardfloor / shortsighted /
    hero_memory / temperature / rndmongen / deathdrops / fumaroles /
    stormy / sokoban_rules), `Tile.wall_info`, `Map.exclusions` /
    `Map.lregions`;
  - `core/mklev.py`: `set_levltyp_lit` (mkmaze.c 124-145) with the
    SET_LIT tri-state (`_SET_LIT_RANDOM` / `_SET_LIT_NOCHANGE`);
  - `core/mkmap.py`: `remove_rooms` (379-401) + `remove_room`
    (412-436) replace the STUB (the partial-overlap no-op and the
    roomno restamp direction are named divergences);
  - `core/traps.py`: `TRAP_NAMES` completed with C's trap_types[] names
    (the every-trap-named shape tripwire demanded);
  - tests: the stale `remove_rooms` stub-pin re-grounded as two
    behaviour pins; three `set_levltyp_lit` pins + one mutation check
    (the IS_LAVA-forced-lit gate, caught).

  **The previous round's open unknown is RESOLVED: `rndmongen=True` /
  `deathdrops=True` are the C defaults** -- mklev.c 899-900 sets them
  to 1 on ORDINARY levels too (only tut-*.lua's "nomongen" /
  "nodeathdrops" clear them; sp_level_coder_init 6380-6381 is a second
  writer, not the only one).  Suite 3051 -> **3054 green**; mypy clean
  (199 files), flake8 + black clean.  Ledger UNCHANGED (the two new
  functions carry no SKIP rows; no token moved).

**Next:** PLAN-SPLEV PHASE 7's value-order table (§6): row 7 --
medusa (`dat/medusa.lua` + the medusa hall), then the Castle.
The minend row is DONE (Wave 162); what it leaves for the next round:

  - the fragment-shape template is now the SIMPLEST of the five:
    `minend1.py` / `minend2.py` / `minend3.py` are solidfill +
    `map_` + the tail (no rooms, no contents callbacks beyond the
    plain `build`); read `dat/medusa.lua` FIRST and measure its
    fragment origin against the dat file before writing anything
    (the Wave-161/162 rule -- the hand-derived origins were WRONG in
    both rows: minend-1's "(5,3)" measured (3,3)).
  - the TRAP-1 adapters are MODULE-PRIVATE: each minend module carries
    its own six-line `_area` (the minetn1 shapes); a medusa program
    that uses `selection:rndcoord` / `:floodfill` / `:area` copies the
    shape (they are not shared).
  - the class-glyph shapes are now proven for the monster glyphs
    "M" / "V" / "Z" / "e" (mkclass over S_MUMMY / S_VAMPIRE /
    S_ZOMBIE / S_EYE) and the object glyphs "*" (gem) / "(" (tool) /
    "?" (scroll) / "+" (spellbook) / "!" (potion) (the 1-char CLASS
    form, lspo_object 3598-3600 -- the port's `object_(des, class_=...)`).
  - the percent gate is pinned through the shared `minetn2._percent`
    shim (the boundary preset rule, Waves 156/157).
  - `des.mazewalk` is STILL the phase-9 gap (minend-3's named SKIP,
    the second reader of the standing token); the medusa hall may need
    it too -- check dat/medusa.lua.
  - ledger: 1682 rows / 426 tokens (the mazewalk row's second
    occurrence; the token count is the UNIQUE-token count, so a second
    row with a standing token does NOT move it).

  Then the Castle.  The template for a level program is
`core/levels/oracle.py` (the subroom / contents-callback / init-free
shape) + `bigrm1.py` (the fragment shape) + `tut1.py` (the engraving /
pinned-coordinate shape) + `minetn2.py` (the room-stack shape) +
`minend1.py` (the solidfill fragment shape): one module per dat/*.lua,
the same `des` calls in the same order, `@register("<name>")`, the
Lua->Python notes in the module docstring.  See §4's Wave-156..162
notes.

  **COMPACTION DEBT (the §2 house rule: over ~800 lines): the stale
  Wave 151-160 detail blocks below (and the Wave-150 tree state / old
  Phase-3 Next block further down) duplicate CHANGES.md's entries and
  should be collapsed to a pointer paragraph in the next docs round.**

**Post-wave (user request, not a feature wave):** reading a carried
SPELLBOOK now works -- `core/scrolls.read_book` is the collapsed
`study_book` / `learn()` (spell.c 468-620 / 356-463; doread's
SPBOOK_CLASS route, read.c 609-611): the spell joins the hero's
spell memory (`You.spells`, the new MAXSPELL(8) `SpellMem` slot
list -- filed in test_monster_shape's YOU_FIELDS + conftest's in
the same wave) and the book is NEVER used up; the path is DRAW-FREE
(read_ability 22 at the demo's INT 15 / level 1) so the empty-SeqRng
tripwire holds.  `read_scroll`'s not-found arm routes a carried BOOK
to it, so BOTH front-ends' read prompt (`r<letter>` / the web read
question -- read_ok offers scrolls AND spellbooks) needed NO change.
`core.spells.known_spells()` is the docast-side read the next 'Z'
memorised-spell-menu wave builds on.  The bare-access shape scanner
gained the import-line skip (a dotted `from .spells import` read as
a `.spells` field access).  9 new pins (tests/test_read_book.py),
one mutation check (4 caught).  3041 -> **3050 green**.

**Post-wave (user requests, not a feature wave):** the demo's
"all monsters cleared" victory arm is GONE from `step._finish` --
the ONLY victory is reaching the bottom level
(`stairs.goto_level`'s win); the three old pins were re-grounded as
its opposite (test_step / test_demo / test_kick).  The extended
commands now work in BOTH front-ends: `prompts.ask` owns `#loot` and
`#kick` (DIRECTION rows), the '#loot' use_container menu (l / o / i)
and its stash getobj are shared questions (`_loot_action_prompt` /
`_after_item`), and the web port binds `#pray` / `#offer` / `#talk`
as one-stroke commands and resolves the '#loot' ladder through
`Game.reply` / `Game.container_command`.  3041 green.

**Current tree state (Wave 150 -- PLAN-SPLEV PHASE 2 LANDED: the
map-fragment reader, the `char2typ` legend and the coordinate frame,
`core/mapfrag.py`; the ledger -1 row (1660), tokens unchanged (3038
green).**  The session executed §5's next-wave line / ARCHITECTURE.md
item 7's SECOND phase.  NEW `core/mapfrag.py` carries four pieces:

  - the legend (nhlua.c 334-403): `CHAR2TYP` (34 rows, C's order --
    the eleven `-` wall entries, the boundary hack `B`, the `w` / `x`
    match_maptyps wildcards), `splev_chr2typ` (first match, else
    INVALID_TYPE), `check_mapchr`, `splev_typ2chr` (first occurrence
    below MAX_TYPE, the `x` fallback);
  - the fragment (sp_lev.c 226-312): `MapFragment` (wid/hei/rows),
    `mapfrag_fromstr` (stripdigits + str_lines_maxlen + C's
    `hei > MAP_Y_LIM` off-by-one: 22 lines pass, 23 is None),
    `mapfrag_get` (the ragged right edge pads as STONE -- a documented
    divergence from C's raw-buffer read-across), `mapfrag_canmatch`
    (odd wid AND hei), `mapfrag_error` (C's three exact strings; a
    `w` centre IS usable -- TYP_CANNOT_MATCH refuses only MAX_TYPE /
    INVALID_TYPE), `mapfrag_match` (the centred test over
    `core.selection.match_maptyps`; a square outside the map reads as
    STONE);
  - the FRAME: `Frame` -- C's gx.xstart / ystart / xsize / ysize,
    x_maze_max / y_maze_max, gc.coder->croom, the is_ok_location_func
    hook and the sobj_at(BOULDER) hook as ONE explicit value
    (`level_frame` builds the reset_xystart_size frame) -- with
    `cvt_to_abscoord` / `cvt_to_relcoord`;
  - the location family: `is_ok_location` (the humidity flags),
    `pm_to_humidity` / `pm_good_location`, `get_unpacked_coord`
    (SP_COORD_PACK / SP_COORD_IS_RANDOM), `get_location` (the 100-try
    random walk -- 200 rn2 calls -- + the exhaustive fallback),
    `get_location_coord` (the NO_LOC_WARN double call), `get_room_loc`,
    `get_free_room_loc`.

`core/types.py` gained `TerrainType.INVALID_TYPE` (127, rm.h 109).
`core/selection.py`'s `Selection.match()` is LIVE: the phase-1 SKIP
row CLOSED, the ledger row count 1661 -> 1660, the token count
UNCHANGED (421 -- `special-levels` still lives in priest.py).  35 new
pins in the NEW tests/test_mapfrag.py + 2 in tests/test_selection.py
(replacing the skip pin); **7 mutation checks, all caught**.
Suite 3002 -> **3038 green**, mypy clean (198 files), flake8 + black
clean.

**Wave 149 (the previous wave -- PLAN-SPLEV PHASE 1: the selection
algebra, `core/selection.py`; the ledger +1 row, tokens unchanged
(3002 green).**  `core/selection.py` is `src/selvar.c` (the 26
functions -- the flat point bitmap with C's cached `bounds` /
`bounds_dirty` contract, the operator algebra, the filters, `rndcoord`
/ `grow` / `floodfill`, the shapes, `iterate` / `is_irregular` /
`size_description` / `force_newsyms` / `selection_from_mkroom`) WITH
the `nhlsel.c` wrappers folded in as the Python API (each wrapper's
clone-vs-mutate split kept).  `TerrainType.MAX_TYPE` (37) /
`MATCH_WALL` (38) joined `core/types.py`.  31 pins, 6 mutation checks
(5 caught, 1 masked -- the floodfill's `_isok` pair).

**Wave 148 and earlier (the genesis residue CLOSED at Wave 148 with
`mkobj_erosions`'s rust / rot / corrode half + `core.muse`; the
`m_dowear` / `grow_up` / groups / clone_mon / unmakemon waves before
it; the anger wiring at Wave 144): see CHANGES.md's entries.**

**Known gap (NOT a ledger row -- pre-existing, no `needs` token fits):**
`doread`'s generic confused-reader line (C read.c 628-634, "Being
confused, you mispronounce the magic words...") is not printed by
`read_scroll` at all -- for ANY scroll.  Fixing it touches every
existing confused-scroll test's exact event list; it should be its own
small wave with a new `needs` token (add it to `KNOWN_NEED_TOKENS` +
the pinned count).

**Next:** PLAN-SPLEV PHASE 3 -- `core/des.py` (the `Des` / `LevelCoder`
state of sp_lev.h 87-98 + the "no rooms" API: `level_init`,
`level_flags`, `message`, `reset_level`, `finalize_level`, `terrain`,
`replace_terrain`, `feature`, `door`, `stair`, `ladder`, `grave`,
`altar`, `trap`, `gold`, `engraving`, `mineralize`, `non_diggable`,
`non_passwall`, `wall_property`, `wallify`, `teleport_region` /
`levregion`, `exclusion`, `map`).  `core.mapfrag.Frame` is the coordinate
frame it threads (the open room + the map origin).  The phase-0 gaps
that still BLOCK a real level are the 80x21 `Map` + console viewport
(the generators build 40x20), lighting and the full trap table.  After
that PLAN-SPLEV phase 4 (rooms / corridors / regions), phase 5
(monsters / objects), the post passes (`core/splev.py`), the level
programs -- then the endgame surface and the gods (item 8), one home
per C function (item 9) and the ring / `#adjust` / loot-menu residue
(item 10).  The anger wiring is DONE (Wave 144).  The
remaining `poly` / `polymorph` token rows (fourteen + eight,
§5 item 1) close with the `cham` field / rock / hero-catch /
gremlin machinery waves -- NOT with the polymorph system.
Lessons that still bind for the feature waves: check the CURRENT ledger
rows BEFORE adding a row (Wave 109); a drafted row must be C-CHECKED
against the symbol index before writing (five consecutive waves lost
their draft to already-ported); the marker grammar's `cfile` is
`[A-Za-z0-9_]+\.c` ONLY (anchor a header-macro row at its nearest `.c`
call site); survey wordings `named skip` / `dropped|STUB|needs` /
`unported|deferred|reduces to|dead`; comments-only marking waves do NO
mutation check.  When a feature wave lands a system, add its entry to
`LANDED_SYSTEMS` in the same commit it deletes the markers it closes;
a new marker's token must be added to `KNOWN_NEED_TOKENS` (the drift
tripwire fails otherwise).

## 3. Files to read first (for the next wave)

0. The shape of a marking pass: one verified
   `SKIP: <c file> <span> — needs <machinery> — <what>` row per
   deferred branch, in the module / function docstring or as a
   `# SKIP:` comment at the code site; `tools/list_skips.py` prints
   the ledger, `tests/test_skip_markers.py` gates the grammar.
   **The grammar's `cfile` is `[A-Za-z0-9_]+\.c` ONLY (Wave 107):
   a `.h` file name, or a non-span token like `talk.c dotal`, makes
   the row MALFORMED and the gate fails -- anchor a header-macro row
   at its nearest `.c` call site and put the header span in the note
   (the m2-greedy row is the pattern).**  Check
   `nethack_index/symbols/<file>.json` for every callee BEFORE
   writing its row (the index's `span` arrays are exact; the module
   docstrings' spans are NOT -- Waves 105/106/107 each found a
   batch of one-line drifts).
1. The Wave-141 weight_cap Upolyd arms are the TEMPLATE for a PURE
   COMPUTE arm behind `rules.is_polymorphed`: no rng, no events -- the
   gate reads the computed form-row predicate and the arms read the
   form row's fields (`mlet` / `cwt` / `msize`), with C's redundant
   disjunct terms kept verbatim so the code and the C span read the
   same.  Its pins are the per-arm observable shapes (the nymph pin
   carries its OWN tripwire assert -- the neutered-chain answer); the
   size arm's zero-cwt row needs a `dataclasses.replace(cwt=0)`
   fixture (the table has no reachable zero-cwt row -- the same
   replace-the-frozen-row recipe as the Wave-134 doubled kick row).
   **The re-ground shape it adds: a fixture that hand-sets `mdata` on
   a human hero IS the Upolyd read (`rules.is_polymorphed` reads
   `mdata`, not a flag) -- every pre-Wave-141 pin that hand-set a form
   row to test a DIFFERENT arm now reads a FORM-SCALED value; check
   the old pins' constants (the rock-thrower boulder pin's -650 ->
   -762).**  The Wave-140 Upolyd-concealment arm (`m_lined_up`'s
   `rn2(25)` gate) is the TEMPLATE for a CONJUNCT-GATE arm whose C
   tail carries unported STATE: the ported conjunct reads the computed
   `rules.is_polymorphed`, the unported disjuncts (`u.uundetected` /
   `U_AP_TYPE`) reduce to FALSE behind a named token, and an OPTIONAL
   `rng` parameter carries the die -- a no-rng caller answers the arm
   FALSE (the no-die reading, named at the site).  Its pin is the
   short-circuit tripwire (a human hero + an EMPTY rng proves the die
   is spent only on the polymorphed hero) + a CONTROL run of the
   gate's OTHER side; the end-to-end pin needs the WIELDed-actor shape
   (a pack-only actor never reaches a post-wield gate -- the
   Wave-139 masked-pin rule, third confirmation).  The Wave-139
   dogfood polyfood MANFOOD arm (`dogfood`'s CORPSE `else if`) is the
   TEMPLATE for a RANK-arm that only makes an existing delegate
   REACHABLE: the gate reads the SAME predicate the delegate cham's on
   (`monmove._polyfood`), so the arm needs no new machinery -- and the
   fixture lesson is the row-priority trap (the genetic engineer
   carries M1_POIS: the eater's row needs MR_POISON or C 1073-1074's
   POISON arm answers first -- the `_pet_resisting_poison` helper).
   The Wave-138 RE-READ arm (`meatobj` / `meatcorpse`'s
   `original_ptr` + the `res == 2` early exit) is the TEMPLATE for
   the next per-module Upolyd arm that must observe a mid-call cham:
   save the row identity up front, re-read it after the call, return
   C's early-exit code; the `!ptr` half stays a named divergence
   unless the wave models forced-off-level.  Its pin is the ONLY-
   observable shape (the walk-on return value IS the assert).  And
   `monmove._m_consume_obj`'s polyfood / slimer newcham arm (the
   Wave-137 arm) remains the TEMPLATE for a GATED-DELEGATE arm:
   the `can_polymorph` gate (the traps.py §1.7 convention) answers
   C's silent refusals, the delegate (`newcham`)
   carries the C parameters (`mntmp` / NC_SHOW_MSG), and the
   observable of a NO_NC_FLAGS call is the WORLD (the Wave-135/136
   silent-intent lessons).  Its refusal pin is the DRAW-FREE-stream
   shape (the leftover-preset shape SURVIVED the neuter -- Wave 137's
   lesson).  `scrolls._seffect_genocide`'s Unchanging gate (the
   Wave-136 arm) is the SILENT-STATE-ARM template (`has_property`
   answers C's gate, the world write is the observable);
   `zap.zhitu`'s ZT_DEATH else-branch (the Wave-135 arm) is the
   MESSAGE-ARM template (the form-row scan answers C's `Upolyd &&`
   gate, C's own message string is the pin, the arm returns BEFORE
   the damage tail).  For a
   VOLLEY arm, `core/kick.py`'s `_poly_kick_monster` /
   `_poly_kick_roll_to_hit` add the generator protocol (the
   `mhitm._apply_now` / `rules.run_effects` pump).  `core/uhitm.py`'s
   module docstring is still the WHOLE-FILE marking template;
   `core/worn.py`'s is the ALL-STUB one.
2. The C clone is at `NetHack/src` RELATIVE TO THE WORKSPACE ROOT
   (`/Users/topik/llm_workspace/NetHack/src`) -- `rust__read_source_lines`
   takes workspace-relative paths and rejects `../NetHack/...`.  Never
   read a C file whole; the symbol spans are in
   `nethack_index/symbols/*.json`.
3. The mutation-check discipline (§4) applies to every new gate: neuter
   it, run the keyword, restore, re-run.  **A keyword filter can miss
   the pin that catches the mutation** -- run the WHOLE new suite's
   keyword for the check, and finish with the no-paths whole-suite run
   before declaring a round green.  **A dead-target / no-side-effect
   mutation needs a STRENGTHENED pin (Wave 134, Wave 132's rule):
   ask what the mutation makes UNOBSERVABLE and pin C's line that
   exposes it.**  (Comments-only marking waves do no mutation check.)
4. **PLAN-SPLEV phase 3 (`core/des.py`) reads:** `include/sp_lev.h`
   87-206 (the `sp_coder` state and the `monster` / `object` / `room` /
   `region` / `lev_init` parameter structs -- the API contract), and
   `src/sp_lev.c`'s `lspo_*` table (the 34 `des` methods: `splev_initlev`
   2982-3019, `lspo_map` 6084-6329, `lspo_terrain` / `lspo_feature` /
   `lspo_door` / `lspo_stair` ...).  `core/mapfrag.Frame` IS the
   coordinate frame the des layer threads (`cvt_to_abscoord`,
   `get_location_coord`, `is_ok_location`'s humidity flags, the
   `ok_func` hook for `good_stair_loc`); `core/selection.py` and
   `core/mapfrag.py` are the templates for the port shape: the C
   provenance table with spans at the top, the divergences listed, and
   the draw discipline pinned with SeqRng / an every-draw stand-in.
   The PLAN-SPLEV.md phase-0 prerequisites are still open (the 80x21
   `Map` + console viewport, lighting, the full trap table,
   `remove_rooms`) -- read §5's list before starting.

## 4. Key discoveries (lessons that still bind)

**House rules**

- **Verified tests are ground truth; a failing test is a core defect.**
  When a pinned test disagrees with a C-faithful core, C wins: the test
  is re-grounded, documented with the C span, never silently.
  **Wave 141's new shape: a fixture that hand-sets `mdata` on a human
  hero IS the Upolyd read** (`rules.is_polymorphed` reads the row
  identity, not a flag) -- a pin that hand-set a form row to test a
  DIFFERENT arm silently changed value when the arm under test landed
  (the rock-thrower boulder pin: the ettin row's cap is 762, not 650).
  When landing a form-row-reading arm, re-check every pre-existing pin
  that hand-sets `mdata`.
- **The 0-based `randint(0, n - 1)` convention is a house rule.**  For
  `core.rnd.Rng` it *is* C's `rn2(n)`; use the module's `_rn2()`
  adapter and grep for `randint(1,` as a bug class.  `conftest.SeqRng`
  returns presets verbatim and has no `rn1` / `shuffle` (write a local
  stand-in); an empty `SeqRng` is the tripwire for a draw-free path.
- **A test that only asserts "a hit happened" tests nothing** -- pin
  die boundaries; every latent fix needs a mutation check.
- **A masked gate is a fact, not a failure**: ask what the gate-OFF
  path does before writing a gate pin; a redundant gate's mutation is
  masked (record it).  **A masked MUTATION needs a STRENGTHENED pin
  (Waves 132 + 134): pin the C line that the mutation makes
  unobservable -- a dead target's extra attack draws nothing the pin
  can read, so the pin reads C's "You destroy it!" death arm instead.**
- **C's `rnl()` / `rn2()` cannot be called on the demo's rng**
  (`random.Random`): new code that can run on the demo map draws
  duck-typed through `randint(0, n - 1)` (`core.detect._rnl`,
  `core.throw._rnd`, `core.kick._rnl` precedent).
- **An empty grep result is a fact; never re-issue the same query.**
  There is no `is_hero()` function -- the hero is a `Monster` with the
  `is_hero` FIELD; the hp fields are `hp` / `max_hp`, the meal counter
  is `meating`.
- **Docs are not evidence -- grep the tree**; and a dead round's docs /
  prepared handoff are a hypothesis, not a fact (`git status` first).
- **A session can die after writing code but before committing**:
  recovery is verify (pytest / mypy / flake8 / black), read every diff,
  fix-forward, commit; trust the tree, not the docs.
- **Damage/state changes go through the producer→event pattern**:
  producers emit `DamageEvent` / `StatusEvent` / ... intents and
  `core.rules.process_events` / `run_effects` apply them; draws stay at
  C's call sites so the SeqRng suites count them.  **A PURE compute
  arm (Wave 141's weight_cap) is the exception: no rng, no events --
  the return value IS the observable.**
- **A generator producer's ENTIRE callee chain must be pure**; a
  generator that delegates to another generator must flush its scratch
  batch first (`yield from _apply_now(events)`), and every generator
  must flush BEFORE every `return`.  A test that re-applies a returned
  list with `process_events` double-applies -- re-ground it.
- **`world.monster_at` returns the HERO** (it scans `world.actors`;
  C's `m_at` never does) -- every C `m_at` call site must filter
  `is_hero`; it also filters by `lev` (`make_monster`'s default `lev`
  is 0 -- set `lev=1`, and note its id derives from the kind so two
  same-kind fixtures collide).
- **C's `an()` is a real function** (`core.hacklib_inflection.an`,
  objnam.c 2138) -- use it for articles, never a hand-written table.
- **`dataclasses.replace` on a `PerMonst` row** is the way to build a
  fixture with a custom attack table / flag bits / cwt (the dataclass
  is frozen) -- Wave 134 doubled the centaur's kick row that way for
  the volley pin; Wave 141 zeroed the human row's `cwt` for the
  size-arm pin (the minotaur has NO kick row -- check the row before
  anchoring an attack-type pin on a species name; the table has NO
  reachable zero-cwt row -- the zombie / placeholder rows are the only
  near-shapes).
- **Fixture facts:** `make_monster` needs a kind with a MONSTER_STATS
  row (or explicit hp / max_hp / ac); a hand-built item needs its real
  `occlass` and the coarse `ObjectType` for `otype` (fine identity via
  `core.objects`); a bare `make_world` has no vision matrix (run
  `vision_recalc`, then force `viz_clear` -- the `_fill_sight` helper
  in `tests/test_monmove.py` is the pattern; `tests/test_traps._seen`
  is the minimal shape).  `conftest.make_hero_poly(mnum=..., stuck=0)`
  is the polymorphed-hero fixture (the `stuck=0` keeps a SeqRng clean;
  the `mnum` / `mdata` pair is set by the fixture itself).
- **The port's `doname` ALWAYS carries the BUC word for a fresh object**
  ("an uncursed boulder") -- C's implicit-uncursed gate is unported;
  pin the port's rendering, not C's (a documented divergence).
- **A `SKIP:` marker must be ONE line and its `needs` field a SINGLE
  token** (`needs <token>`, no space; the note is the rest of the
  line) -- `tests/test_skip_markers.py` fails otherwise.  **Reuse the
  EXISTING token when one fits (Wave 134: `wake` not `wakeup`,
  `encumber-msg` not `near_capacity`) -- every new token moves the
  pinned count twice.**
- **Marking-pass lessons (batch 2):** the audit's site counts have
  under-counted every module so far -- verify every span against C
  before writing the row; a module's "named skip" prose bullet list
  usually folds whole arm chains into single bullets; when a batch
  marks a module, its "named skip" prose goes with it (the ledger is
  the record; the prose may point at it); comments-only waves do NO
  mutation check.
- **A module's docstring C spans are as stale as its prose (Wave 104):
  kick.py's STUBs block cited five spans that were ALL wrong (off by
  ~300 lines -- the docstring was written against an earlier C read)
  -- read the C symbol index
  (`nethack_index/symbols/<file>.json`) FIRST and re-derive every
  span from it; the index's `span` arrays are exact.**
- **`filesystem__edit_file` is ALL-OR-NOTHING (Wave 105): ONE edit
  whose oldText misses aborts the WHOLE list -- nothing is written,
  and the tool's error echoes the file's actual text at the closest
  lines.  Copy the missed line from that echo verbatim (the
  docstrings' line wrapping is the trap -- a bullet's continuation
  lines carry the indent, a function's do not), re-send the whole
  list, and verify with the next call's diff.  Never assume the
  earlier edits of an aborted call landed.**  Wave 134 added: the
  echo's line numbers belong to the file the EDIT targeted -- an edit
  list mixing two files fails wholesale on the first cross-file miss.
- **The marker grammar's `cfile` field is `.c`-only (Wave 107):
  `MARKER_RE` (tools/list_skips.py) matches `[A-Za-z0-9_]+\.c`, so a
  row anchored at a HEADER (`mondata.h 143`) or written without a
  numeric span (`talk.c dotal`) is malformed and
  `tests/test_skip_markers.py` fails the whole ledger -- anchor at the
  nearest `.c` call site and carry the header span in the note.  Run
  `keyword=skip_marker` right after the FIRST batch, not just at the
  end.**
- **A 5.9k-line C file cannot be read whole (Wave 107): shk.c is
  beyond the read-whole lesson's reach -- read it SPAN BY SPAN from
  the symbol index (one `rust__read_source_lines` call per cluster of
  functions, context_after sized to the next function's head).
  The index's spans are exact; the docstring's are not (ten stale
  spans this wave, all one-line drifts at the tails).**
- **`filesystem__edit_file` misses on CASE as often as on wrapping
  (Wave 106): two of three aborted batches were a lowercased first
  word ("the live subset" vs "The live subset") or a dropped
  backtick pair; the tool's echo shows the exact line -- copy it
  verbatim.  An edit whose oldText == newText is ALSO a miss (no-op
  edits abort the batch too -- drop them).**
- **A draw-stream shift EXPOSES pre-existing bugs in branches the old
  stream never reached (Wave 148): `mkbox_cnts`'s rock->gem and
  bag-of-holding loops rebuilt an object through `mksobj` where C
  mutates `otmp->otyp` IN PLACE, leaving the replaced object in
  `World.items` as a ghost (`test_zoo`'s barracks chest hit it the
  moment the new mkobj_erosions draws moved the stream).  The rule:
  when a wave changes a shared rng's consumption, run the WHOLE suite
  and treat a new failure as a real defect (the fix was
  `invent.delobj(world, otmp.id)` before the rebuild).**
- **The SeqRng WIDTH tripwire (Wave 148): conftest's `rn2(x)` answers
  `preset % x`, so a preset EQUAL to the switch's width wraps to 0 and
  answers the roll-0 row -- if the width were one wider the same preset
  would be a DIFFERENT row.  Every `rn2(N + predicates)` width that
  grows with difficulty got one such preset (muse's 8/9/11/13).**
- **A wiring pin must budget the DELEGATE's draws after the pick
  (Wave 148): `mongets(picker(...))` spends the picker's rn2 AND then
  mksobj's own (a potion's `blessorcurse` rn2(4) is the missing
  preset).  The two muse tails' pins list them; the `m_lev` 0 (or
  gate-roll-miss) twin is the gate-OFF control.**
- **muse.c's pickers read the ROW's `difficulty` (not `m_lev`) and a
  fixture can band-pin it through `dataclasses.replace(ptr,
  difficulty=N)` (Wave 148); `noncorporeal` in the port is
  `mlet == S_GHOST`, so it is MASKED inside rnd_offensive_item's
  SCR_EARTH arm (a ghost never passes the shared gate) -- recorded at
  the pin, like the WORM_TOOTH / UNICORN_HORN check (BONE is above
  WOOD in the material order, so `is_damageable` refuses them first).**

**Wave-161 level-program lessons (for the minend / medusa / castle
rows):**

- **A level program's POST-BUILD map is not the program's output:**
  `flip_level_rnd` (allow_flips default 3, and minetn-5 / -6 carry NO
  noflip flag) may mirror the level AFTER the program -- C does the
  same -- so a pin that reads post-build STAIR / ITEM positions is
  flip-dependent; and `fixup_special` CONSUMES `Map.lregions` (C's
  place_lregion is phase 8).  The PROGRAM-ONLY shape (run the module's
  `build(des)` directly, read the world before the post passes) is the
  pin for both (the Wave-159 room_of lesson, second confirmation).
- **The frame-origin bump rule applies to the COMPUTED start, and the
  overflow arm (6237-6248) runs AFTER the bump:** minetn-1's ystart is
  1 (2 + ((20-2-19)//2) = 1, ODD -- no bump; the reconnaissance's
  "(39,11)" was wrong), minetn-6's is 1 (valign="top"'s 3 overflows:
  3+20 > 21), minetn-5's is 0 (the 21-row fragment clamps).  When a
  fragment is TALLER than the maze area, measure the origin -- never
  derive it by hand.
- **C's Lua wrappers convert the selection coords; the port's
  Selection is absolute (TRAP 1, now with readers):** `_abs` /
  `_rel` / `_area` / `_line` / `_floodfill` / `_rnd` in minetn1.py
  are the adapters; a program that uses `selection:rndcoord` /
  `:floodfill` / `:area` reuses them.  The rndcoord pick is
  converted BACK through `cvt_to_relcoord` before `coord=` (C's
  wrapper returns frame-relative; des.monster's coord= adds the
  frame back).
- **A 1-char `des.object` id is the CLASS form** (lspo_object
  3598-3600: `class_=<glyph>`, id = STRANGE_OBJECT -- a random object
  of that class; the port's `object_(des, class_="=", ...)`), while a
  1-char `des.monster` id is `class_` through mkclass.  The object
  glyphs "=" (ring) / "(" (tool) resolve through DEF_OC_SYMS; the
  monster glyphs "G" / "f" / "n" through DEFCHARS.
- **`align[1]` is C's per-Lua-state shuffle (nhl_init, nhlua.c
  2354-2357) -- NOT reproducible from the game seed; the port's
  stand-in is the FIXED module constant `_ALIGN1 = "law"`** (a
  documented divergence; the altar's alignment is the only reader).
  The `monkfoodshop()` / `_percent` / `tail_rooms` shims live in
  minetn2.py and are import-ready.
- **A closure helper that needs the coder takes `des` as its FIRST
  parameter** (the minetn `_door_only(des, ...)` / `_lair(des, ...)`
  shape): a factory that captures a loop variable named `des` is an
  F821 the flake8 run catches only because the closure body runs
  later -- pass it explicitly.

**Wave-162 level-program lessons (for the medusa / castle rows):**

- **MEASURE the fragment origin against the dat file EVERY time** (the
  Wave-161 rule, second confirmation): minend-1's hand-derived
  "(5,3)" measured **(3,3)** -- 2 + ((78-2-75)//2) = 2 -> EVEN -> the
  odd-bump -> 3 (the hand-count of the fragment WIDTH was wrong: the
  dat rows are 75 wide, not 68).  The Wave-157 byte-exact probe
  (copy the dat files to `tests/_dat_tmp/`, compare the rows) caught
  it in one run; without it the frame pin would have been wrong.
- **The post-build map is NOT the program's output (the Wave-161
  rule, second confirmation):** minend-1's fragment lands at (3,3)
  with the border wall INTACT program-only, but the post-build map
  (through `load_special`'s passes) shows the outer wall eroded to
  STONE -- that is C's `wall_cleanup` ("change walls surrounded by
  rock to rock", mkmaze.c 198-225) running through
  `finalize_level`'s wallification tail, FAITHFUL to C (C's
  `is_solid` counts walls too).  A frame / fragment pin runs the
  PROGRAM directly (the program-only shape); a post-build pin reads
  the post passes' output.
- **A registry pin needs the module imported at the TEST file's top
  level:** `from core.levels import minend2` (the `@register` decorator
  runs at import).  A local import inside a helper only registers it
  when the helper RUNS -- the parametrized registry pin (which runs
  first, alphabetically) saw minend-2 missing (the stale-runner
  symptom's real cause this time: not staleness, import order).
- **A masked adapter mutation needs the Wave-132/134 strengthening
  (third confirmation):** the `_area` frame-conversion mutation
  SURVIVED every minend-1 pin (the unconverted (0,0)-(74,17)
  selection still covers the fragment's floor squares); only the
  non_diggable BOUNDS pin (the exact (min,max) x / y extent) exposed
  it.  Rule: when a gate / adapter's mutation is masked, pin the
  OBSERVABLE EXTENT (the bounds), not a presence check.

**Tooling (this environment)**

- **The degenerate repeat-query loop is real and costly (Wave 160):
  this round re-issued the SAME empty grep ("gnome king" in
  NetHack/src/mondata.c) a dozen+ times -- the §4 "an empty grep
  result is a fact" rule exists for exactly this, and the discipline
  broke under the pressure of a long reconnaissance.  The answer was
  on the PORT side the whole time (monst_data.py's MONS rows carry
  the _nams() triples; name_to_monplus reads pmnames).  Rule:
  when a C-side grep comes back empty, state the fact once, note the
  port-side source that already answers the question, and MOVE ON --
  never re-issue the query in any later batch either.

- `mypy_check__run_pytest`: omit `paths` (the runner's sandbox root
  does not match the workspace, so `paths=` usually reports "file or
  directory not found"); select with `keyword=` -- a SUBSTRING match
  across the whole suite (it also runs a throwaway diagnostic whose
  name matches -- retire it before the final run).  Always finish with
  the no-paths whole-suite run (~15-20 s); a keyword run hides fixture
  bugs.  Failure output truncates the TAIL of a long assert message:
  collect facts into a small scalar list, `assert not facts,
  str(facts)`, important facts first.
- `mypy_check__run_pyflakes` runs from the workspace root (no project
  config) and ignores E501 only: pass the CHANGED files.  It reports
  pre-existing E203 noise in `core/hacklib_inflection.py`,
  `core/isaac64.py`, `core/vision.py`, `tests/test_breatha.py` -- do
  not "fix" those (black would revert).  **It also catches an import
  that duplicates a module-level constant (Wave 141's F811: invent
  already defines `WT_HUMAN` locally -- import the OTHER symbols only).**
- `mypy_check__run_black` REFORMATS the files it is given: run flake8
  and the tests AFTER black.  **Wave 154: black formats a slice whose
  bound is a CALL as `x[len(p) :]` and the flake8 run then reports E203
  (only E501 is ignored) -- bind the bound to a name first
  (`n = len(p)` then `x[n:]`), never write the call inline.**
- `filesystem__edit_file`: exact match of the whole line(s) in oldText
  (copy the tool's "closest text" echo when it misses); ONE bad edit
  aborts the WHOLE list (nothing written -- re-send fixed); edits apply
  in order; an EMPTY oldText inserts at the TOP of the file; `\u2014`
  escapes work for the em dash; dryRun previews.
- `filesystem__read_file` cannot take `head` and `tail` together;
  `filesystem__append_file` can leak its own tool markup into the file
  -- avoid it, use edit_file / write_file, end files with a newline.
  **Wave 157: `append_file` with content "\n" STRIPS the newline** (the
  W292 "no newline at end of file" survives the append); `black` adds
  the trailing newline -- run black on a file that needs one.
- **The pytest sandbox CANNOT see the NetHack clone** (`/work` is the
  workspace root inside the runner and it is READ-ONLY for writes; the
  `NetHack/` tree is not mounted at all -- a probe that opens
  `../NetHack/dat/*.lua` gets FileNotFoundError).  To measure dat-file
  data (a map fragment's exact rows), COPY the files into
  `pyhack/tests/_dat_tmp/` first and read them relative to `__file__`;
  move them to `.trash` when done (`delete_directory` refuses a
  non-empty directory without confirmation -- move the files one by
  one, the empty dir can stay).  A probe whose assert message is huge
  gets TRUNCATED AT THE HEAD -- print the facts in the order that
  matters, or split the probe per file.
- The workspace the tools see is `/Users/topik/llm_workspace` (NOT
  `/home/topi/llm_workspace`, which a user prompt may quote -- every
  `filesystem__*` / `simplegit__*` / `simplegrep__*` call resolves
  against the former; `simplegit__run_git_status` wants
  `project_root="pyhack"`, absolute paths are rejected).
- No shell-execution tool: `tools/list_skips.py` cannot be run (the
  validator is `tests/test_skip_markers.py`, `keyword=skip_marker`),
  and `nethack_index/tools/generate_index.py` cannot be run either
  (INDEX.md is still the 2026-10-28 run -- run it on a writable
  checkout).  There is no delete tool: move strays with
  `filesystem__move_file` to `/Users/topik/llm_workspace/.trash`.
- **conftest's `SeqRng(*values)` takes VARIADIC presets and its
  `randint(a, b)` returns the preset VERBATIM (Wave 144's trap, twice
  bitten): `SeqRng([0, 0])` is ONE preset -- a list -- not two;
  write `SeqRng(0, 0)`.  A 1-based caller (`randint(1, 100)`) is fed
  the 1-based value; a 0-based `randint(0, n - 1)` caller is fed the
  0-based one.  The test_anger.py local SeqRng differs (list ctor +
  `% n` rn2) -- check which stand-in a file uses before presetting.**
- **The pytest runner's file view can lag the workspace for MINUTES
  (Wave 144): edits landed and were visible to `filesystem__*` and
  mypy while the runner executed old bytecode (the §4 disassembly
  lesson).  The runner is NOT permanently broken -- the full-suite run
  after the commit saw everything.  Order of operations that worked:
  write the code, verify with mypy / flake8 (they see the current
  tree), commit, then run the suite; a keyword run mid-session may
  show stale results for just-edited functions.**
- Counting markers without a shell: write a THROWAWAY
  `tests/test_zz_tmp_*.py` that imports `tools/list_skips.py` and
  `assert False` with the counts in the message, then move the file to
  `.trash` (a source line whose lstrip starts with `#` is a code-site
  marker; a docstring row does not; `tests/` is excluded from the
  ledger scan).
- `simplegrep__grep`: `max_matches` is a hard cap (pass an explicit
  40 / 60 / 120); no multiline regex (a `\n` in the pattern returns
  empty); it also matches inside `__pycache__/*.pyc`; it DOES work on
  the C clone (`/Users/topik/llm_workspace/NetHack/src`).  C macros
  live in `NetHack/include/*.h`, not in `src/`.
- `rust__read_source_lines` takes workspace-relative paths
  (`pyhack/...`, `NetHack/...`) with `context_before` /
  `context_after` up to 200 each -- **a value over 200 is an ERROR, not
  a clamp** (Wave 149); reading a ~800-line C file whole is three or
  four calls (`line=200` then `line=400` / `line=600` with 200/200
  around each).
- **The symbol JSON's grep LINE NUMBER is not the C line (Wave 150):**
  `simplegrep__grep` on `nethack_index/symbols/<file>.json` reports the
  JSON line; read the record's `span` array (`[first, last]`) for the
  real C span (a `pm_to_humidity` grep line 669 vs its span 1883-1899).
- `mypy_check__run_pytest` keyword runs are fast (~2.5 s) and the
  whole suite ~15 s; consecutive keyword runs + the final no-paths run
  stay cheap, so the mutation checks stay affordable.
- `mypy_check__run_black` reformats: it also touches the test file
  (line joins), so read its diff before the flake8 run.

- `simplegit__run_git_log` can go stale right after a commit; trust
  `.git/refs/heads/main` or `git show <sha>`.
- **Never re-issue an identical query, even after a non-empty result
  you have already seen (Wave-151 recovery round's tooling note, from
  the dead session): the previous round burned most of its budget on
  degenerate repeated import-probing greps.  Batch import-graph probes
  into ONE grep with an alternation of module names, or read the file's
  import block once.  And `filesystem__read_text_file` returned
  `core/mapfrag.py` whole in one call -- prefer whole-file reads for
  port-side modules under ~700 lines over span reads.**
- **The shape tripwires are load-bearing and fast: adding a field to
  `You` fails `test_monster_shape.py`'s YOU_FIELDS pin and the
  tokenizer's bare-access scan -- file the field in BOTH that list and
  conftest's `YOU_FIELDS` in the same wave.  The bare-access scan is
  stricter than it reads: every `.<FIELD>` of a You field must sit on a
  LITERAL `you(...)` call -- an alias like `u = you(mon)` then
  `u.uedibility` FAILS the scan; write `you(mon).uedibility` inline.
  `conftest.make_world` defaults a `You` extra onto a hand-built hero
  Monster.**
- The pytest runner can serve a STALE copy of a just-edited file; a
  `filesystem__move_file` rename forces a fresh load -- but the
  Wave-126/129 correction stands: the runner is NOT stale by default
  (it runs the CURRENT workspace files).  **Wave 134's correction:
  when a test result flips between runs with IDENTICAL inputs, the
  file on disk may be the version you EDITED but the run may still
  use the version you renamed -- settle it with a throwaway diagnostic
  that prints `inspect.getsource` of the live function, never with
  more assertion guesses.**
- **A `step()` test's rng stream is ORDER-FRAGILE (Wave 134, the
  wave's hardest debugging): the turn's per-turn upkeep (run_regions
  / tick_polymorph / tick_actor / regen_hp / tick_rings / tick_hunger)
  AND the monster turn's attack draws INTERLEAVE with the command's
  own draws, and the interleave depends on world state (the hero's
  hunger / hp / status counters decide which upkeep arms draw).  A
  SeqRng preset list guessed from the command alone is wrong more
  often than right.  The robust shape: an EVERY-DRAW stand-in (a
  class whose `randint(a, b)` returns a constant) + a CONTROL run of
  the same world through the producer directly -- the pin then tests
  the protocol (the pump carries the generator) and the applied world,
  not the stream arithmetic.  A `TraceRng` that records every
  `(a, b, value)` call settles the order in one run when the stream
  must be pinned exactly.**
- **A test rng stand-in that answers presets verbatim breaks the
  0-based house rule in BOTH directions (Wave 129): conftest's
  `SeqRng` answers `preset % x` for `rn2`, but its `randint(a, b)`
  returns the preset VERBATIM -- `rnd(x)` callers (`randint(1, x)`)
  must be fed C-shaped 1-based values (a d(1, 6) die of 5 is preset
  5), and `rn2(x)` callers (`randint(0, x - 1)`) are fed `preset % x`
  only through the `rn2` method.  Mix them up and the production
  code is never reached -- the failure looks "impossible".**
- **Flake8 is a test (Wave 129): F821 caught a missing import -- an
  untested arm's NameError is invisible to pytest.**  Run flake8 on
  every changed file BEFORE trusting "the suite is green".
- **The hero's hallucination state is the FIELD `hallucinating`
  (Wave 129), not `hallucination`.**  A fixture that sets a near-miss
  name sets a plain attribute and the gate reads FALSE silently.
- **Pinning an untested arm can expose DEAD production code (Wave 130):
  check which PORT field actually carries a C concept (the row identity
  is `mdata`, not `mnum`; `alive` is a FIELD, not `hp == 0`) before
  writing the pin.**
- **A masked mutation needs a STRENGTHENED pin, not a different
  mutation (Wave 132, REINFORCED by Wave 134 and TWICE by Wave 135):
  the trap monster arm's newcham-dropped mutation survived an
  `mnum`-only pin, the kick loop's death-break survived an hp-alive
  pin, and the death-ray arm's SeenResEvent mutation survived BOTH an
  event-list assert AND a seen-resistance assert.  The fix is the pin:
  assert the effect's OBSERVABLE (a C line the mutation would
  suppress).  **Wave 135's two masks, both reusable: (a) an EVENT-LIST
  assert on a SILENT intent is masked -- the driver applies the intent
  and `apply_seen_res` / `apply_unworn` / ... return NOTHING, so the
  observable is the WORLD WRITE, never the event list; (b) a world
  write through a `can_see`-gated writer loop is masked on a bare
  fixture -- `m_can_see_u` reads False without a vision matrix, so use
  the `test_monmove._fill_sight` recipe (`vision_recalc` + every
  square `viz_clear = True`) before asserting the write.**
- **A tracer must be returned from the top-level call too (Wave 129):
  a `sys.settrace(tracer)` whose tracer returns None for frames it
  does not special-case sees ONLY the module-level calls.**
- **A leftover-preset tripwire is NOT a tripwire (Wave 137):** a
  refusal pin whose rng carries an UNUSED leftover preset proves
  nothing -- the neuter mutation cham's, spends the preset and the pin
  still passes (it SURVIVED the first mutation check).  The shape that
  bites is the DRAW-FREE stream: preset EXACTLY the draws before the
  gate (the meatobj lottery) and NOTHING after it -- the neuter then
  raises IndexError on the gate's own draw.
- **The port's `pick_random_form` band walk reads polyok only, NOT
  the G_GENOD flag (Wave 137):** C's own pick walk (select_newcham_form
  / polyself's) skips genocided rows, so a C-side genocide STEERS the
  pick; the port's walk does not -- a partial-genocide fixture does
  not move the port's pick, and a refusal pin must genocide the WHOLE
  band (`range(0, SPECIAL_PM + 1)`).  The band floor is LOW_PM = 0
  (preset 0 lands row 0's first pickable row -- the giant ant; the
  ant is NOT a placeholder -- `is_placeholder` is the orc / giant /
  elf / human zombie-corpse set).
- **The map's `viz_clear` gates the DISPLAY, not `can_see`
  (Wave 137):** `vision.can_see` reads the hero's IN_SIGHT view
  array; a pin that needs `can_see == True` sets
  `w.vision.could_see[y][x] |= IN_SIGHT` after `vision_recalc`
  (test_meat's `_fill_sight` note records the shape -- the old
  "fill_sight = viz_clear" recipe never fed `can_see`).
- **The port's food-class rows carry no `otyp`
  (Wave 137):** `objects_defs._food` never sets one (C's
  GLOB_OF_GREEN_SLIME is a FOOD-class index), so
  `item.otyp == int(O.GLOB_OF_GREEN_SLIME)`-shaped arms are
  table-dead until the typed-foods wave -- check a food-arm pin's
  fixture against the OBJECTS row before debugging the arm.
- **A `SKIP:` row duplicated in a module docstring AND a function
  docstring closes as TWO ledger rows (Wave 137):** the ledger counts
  every `SKIP:` occurrence -- expect the row count to drop by the
  duplicate count, not by one (the pinned-count comment must say so,
  or the next wave mis-counts).  Wave 138's count: the `mon.c
  1636-1638` / `1717-1718` rows sat in the PROSE bullet list AND the
  function docstring AND at the code site (THREE occurrences each),
  and `monmove.c 1745` in the SKIP block AND at the code site (TWO):
  six rows from three C spans -- count occurrences, never C spans.
- **A ported arm can re-ground the previous wave's pins (Wave 138):
  the two Wave-137 cham pins asserted `res == 1` because the re-read
  arm was missing; when the arm landed, C's true answer on the SAME
  fixture was 2 -- the pins were re-grounded in the landing commit
  (the house rule: C wins, documented at the site, never silently).
  Before declaring a wave green, re-run the PREVIOUS wave's pins for
  the arm it touches -- a stale pin is a fact about the missing arm,
  not a defect of the new one.**  **Wave 141's instance: the
  rock-thrower boulder pin's hand-set ettin `mdata` became an Upolyd
  read the moment the weight_cap arms landed (-650 -> -762).**
- **A SURVIVING cham masks the death-break assert (Wave 139, the
  Wave-134/132 rule again): the dog cham pin's `not died` assert
  SURVIVED the arm-neuter mutation -- a neutered pet never cham's AND
  a cham that survives (the ant's m_lev-0 HP floor roll + the
  fraction cap) is silent on an out-of-sight fixture.  The fix: the
  in-sight recipe (`_fill_sight` + the IN_SIGHT bit) + C's NC_SHOW_MSG
  line assert ("turns into a giant ant!") -- the line is the only
  observable a SURVIVING cham produces.  And the row-priority trap:
  a polyfood fixture's eater must RESIST poison (the genetic engineer
  row carries M1_POIS) or C's earlier POISON arm answers first --
  the `_pet_resisting_poison` helper in tests/test_dogeat.py is the
  shape (the frozen row through `dataclasses.replace`, mnum / mdata
  set TOGETHER).**
- **A PACK-only actor never reaches a post-wield gate (Wave 140, the
   Wave-139 masked-pin rule, third confirmation): the thrwmu
   concealment pin's first shape carried the dagger in the goblin's
   PACK with no `weapon_check` set -- the wield gate (C 1184-1189,
   `mon_wield_item` -> select_rwep -> None -> return) fired BEFORE
   the lined_up gate, so the arm-neuter mutation SURVIVED.  The fix:
   the WIELDed shape (`equip(w, g, item, wield=True)` -- the Wave-74
   throw pin's fixture) + a CONTROL run of the gate's OTHER side (the
   preset that falls through the arm DOES throw -- the unmasked half).
   And the short-circuit pin's shape: a HUMAN hero + an EMPTY SeqRng
   proves the die is spent ONLY on the polymorphed hero (C's `&&`
   short-circuit) -- the tripwire costs nothing and pins the draw
   order's precondition.**
- **A pure compute arm's pin can carry its OWN tripwire (Wave 141):
   the nymph pin asserts `== MAX_CARR_CAP` AND `!= 268` (the
   neutered-chain answer) -- the second assert names the mutation the
   pin catches, so a future reader does not have to re-derive it.  And
   an arm the TABLE cannot shape (Wave 141: C 4319-4322's
   strong-human-weight ELSE -- every strongmonst row carries
   cwt > WT_HUMAN) gets a COMMENT at the pin block, not a pin and not
   a ledger row: the next wave reads it as a named divergence.
- **A plan's "this is the LAST row" premise is a hypothesis -- run the
   plan's own verify gate (Wave 142): the HANDOFF said the dogmove
   vampshifter rows were the last `poly` rows and that closing them
   would retire the token; the grep found FOURTEEN more `poly` rows +
   EIGHT `polymorph` rows still live (they wait for the `cham` field /
   rock / hero-catch / gremlin machinery, NOT for the polymorph
   system).  The `LANDED_SYSTEMS` step was correctly SKIPPED: a key
   whose token still has live rows is a false retirement (the oracle's
   own rule -- it errs toward false negatives), and the oracle-map test
   fails on a key with no rows.  Rule: before retiring a token, grep
   the token; when its last row closes, the LANDED_SYSTEMS entry + the
   KNOWN_NEED_TOKENS drop go in the SAME commit (the drift tripwire
   fails on either half).**
 - **The pytest runner CAN serve a stale copy of a just-edited file,
   and the usual remedies do NOT fix it (Wave 143): a rename of the
   source file, a rename of the test file, and moving the stale `.pyc`
   to `.trash` all failed -- the runner kept executing an OLDER
   version of `core/monmove.py` (its `inspect.getsource` showed a
   version that was never on disk).  The settle recipe that WORKED:
   a throwaway diagnostic that reads `inspect.getsource` of the live
   function AND compares it against a unique token string added to
   the file in the same edit -- when the token is absent from the
   runner's view, the run is stale; wait / re-run until it appears.
   The wave's lesson: when a gate's own terms all read TRUE but the
   function no-ops, suspect the runner's file view BEFORE the code --
   the disassembly (`dis.get_instructions`) of the live function is
   the definitive check.**
 - **`inspect.getsource` LIES about staleness; only the disassembly
   tells the truth (Wave 144, the rule above's hardening): the runner
   served stale BYTECODE for `core/kick.py`'s `ghitm` and
   `core/traps.py`'s `_trigger_trap` while `getsource` showed the
   CURRENT source (it re-reads the file; the code object is older).
   The definitive probe: put a marker line INSIDE the function and
   scan `dis.get_instructions(fn)` for it -- source-current +
   bytecode-stale is the shape.  Renames, black rewrites and the
   commit did NOT fix it within the session; the FULL-SUITE run after
   the commit picked up the current code (the suite went green).
   Recipe for the next wave: when a freshly-wired arm does not fire,
   run the disassembly probe FIRST (one throwaway diagnostic), and if
   stale, commit the work and re-verify with the whole suite -- do
   not burn turns on more renames.**
 - **The oracle map's retired-token shape (Wave 144): a token whose
   LAST row closed leaves `KNOWN_NEED_TOKENS` AND enters
   `LANDED_SYSTEMS` in the same commit -- so the map key then has NO
   rows by design, and `test_the_oracle_map_is_sound`'s old halves
   ("no rows = stale", "not known = typo") reject it.  The corrected
   reading: stale = a key with no rows whose token is STILL known;
   unknown = a key WITH rows whose token is NOT known.  When retiring
   a token, expect this test to need the correction -- it is the
   Wave-118 rule's own output, not a defect.**
 - **A wiring wave's site list is a hypothesis -- grep the token
   (Wave 144): §5's list missed the rules.py wake-choke-point row and
   the two scrolls.py explode rows; the `anger` token only retired
   when the grep found them (the explode rows re-tokened to
   `engulf` / `wake-nearby` -- their machinery's standing tokens).
   Same rule as Wave 142's `poly` finding, twice confirmed.**
 - **A producer that DISCARDS a delegate's events drops C's inlined
   pline stream (Wave 144): `maybe_tame` returned only the int, so
   setmangry's anger line never reached `seffect_taming`'s walk --
   the tuple return `(res, events)` is the shape when C's callee
   speaks inlined (C's maybe_tame plines ride the scroll's stream).
   Check a delegate's event output BEFORE wiring its caller.**
 - **A bare fixture always answers "in sight" (Wave 143): the port's
   `vision_recalc` lazily fills the WHOLE open map on the first
   `can_see` query (and a BLIND hero's could-see array is filled too
   -- C computes it so monsters can see you), so a mutation pin on a
   `can_see` gate needs the WALL-COLUMN fixture (a stone column
   spanning the map's whole height between hero and target -- a
   partial wall leaves a see-around path).  The pin asserts the gate's
   own answer FIRST (`assert not can_see(w, mon.pos)`), then the
   observable.**
 - **`make_monster`'s `mdata` is the ROW-or-None of the kind, and the
   flat-stat kinds carry NONE (Wave 143): a fixture that needs a
   row-reading gate (humanoid / mindless / mlevel) must set the REAL
   row (`MONS[PM_NAMES.index("orc")]`) -- the
   `make_monster(kind="orc").mdata` shape is None for the flat kinds.
   And the goblin row's mlevel is 0, the ORC row's is 1: the flee-arm
   gate `mlevel < rn2(10)` reads the ROW, not the fixture's id or
   name.  A same-species fixture needs hand-built distinct ids
   (`make_monster`'s id derives from the kind -- two bats collide).
   `peacefuls_respond` walks ALL other peacefuls INCLUDING the
   target's own row (C 4180 skips the target by IDENTITY -- a fixture
   that wants the target to stay peaceful must NOT pass it as the
   walk's `target`).**
 - **Reuse the STANDING token, not a near-miss (Wave 143, the
   Wave-134 rule again): the anger rows' quest arms wrote `needs
   quest` while the tree's standing token is `quests` (dogmove.c
   750, dothrow.c 2160-2206) -- the drift tripwire failed the whole
   ledger on the first run.  Grep the token BEFORE writing the row.**
- **An mlet-arm pair MASKS a growth-walk pin (Wave 145, the §4
   masked-mutation rule, fourth confirmation): `same_race`'s
   S_KOBOLD mlet arm (C 795-798) answers BEFORE the 843-857 growth
   walk, so a kobold/large-kobold pair pin SURVIVED the walk-neuter
   mutation.  The unmasked pair is kitten/housecat (both S_FELINE, no
   earlier mlet arm) -- the walk's own pin must be a pair whose mlet
   has NO arm above the walk.**
- **The port's rnd adapters are 0-BASED duck-types (Wave 145): core
   .makemon's `_rnd(rng, x)` is `_rn2(rng, x) + 1` (randint(1, x)
   answered VERBATIM by conftest.SeqRng), so a C `rnd(8)=5` is preset
   4 and a C `rnd(3)=3` is preset 2 -- the 0-based SeqRng lesson, the
   _rnd direction.  When a draw-count pin is off by exactly one, check
   the port's rnd adapter BEFORE suspecting the runner's bytecode (the
   Wave-144 disassembly probe settled this one: the test bytecode was
   current; the discrepancy was the adapter).**
- **A table resolved from PM_NAMES must use the table's NEUTRAL names,
   not the C enum's (Wave 145): the grownups[] rows carry C constants
   (PM_ORC_CAPTAIN / PM_ELF_NOBLE / PM_GNOME_LEADER / ...) whose
   pyhack NEUTRAL names differ ("orc-captain" / "elf-noble" /
   "gnome leader" / "dwarf leader" / "ogre leader" / "vampire leader"
   / "Wizard of Yendor").  Build the dict from the neutral names (the
   import-time `PM_NAMES.index` is the typo tripwire) and carry the
   C-constant comment on each row; a name that is not in PM_NAMES is
   a row the table does not carry (the kops -- drop the row, name the
   divergence, never silently skip).**
- **A gate's pin needs an UNCONDITIONAL call below it (Wave 147):
   `m_dowear`'s form gates (verysmall / nohands / is_animal /
   mindless) return before any category call, so the pin's fixture
   carries an AMULET -- the W_AMUL call is the one arm that runs for
   every monster, so the gate is the ONLY thing that can stop the
   amulet from being worn (the neutered-gate mutation then moves it).
   A suit-carrying fixture would have been masked by cantweararm.**
- **m_dowear fixture species (measured, Wave 147 -- reuse them):**
   a plain humanoid = soldier / watchman (msize 2, cantweararm
   False); the form gates = homunculus (verysmall, NOT an animal),
   white unicorn (nohands, not an animal), minotaur (is_animal, has
   hands); the mindless gate = human mummy (S_MUMMY, creation-only),
   skeleton (mindless, PM_SKELETON, creation-only -- its mlet is NOT
   S_MUMMY, so the pmidx check is what saves it), human zombie
   (mindless, neither -> never); the horned-form helmet gate = horned
   devil (the only horned species that reaches W_ARMH -- the
   minotaur is an animal and the unicorns have no hands); the size
   rule = hill giant (humanoid, MZ_HUGE); the racial exception =
   hobbit (MZ_SMALL -> cantweararm, PM_HOBBIT + elven armour
   allowed).  Table facts: HELMET / HELM_OF_OPPOSITE_ALIGNMENT are
   IRON (not flimsy), ELVEN_LEATHER_HELM / DUNCE_CAP are flimsy;
   HIGH_BOOTS a_ac 2 vs SPEED_BOOTS 1 (the extra_pref pin's own
   tripwire); BATTLE_AXE / TWO_HANDED_SWORD are bimanual, DAGGER is
   not; the plain suits are LEATHER_ARMOR 2 / CHAIN_MAIL 5 /
   PLATE_MAIL 7 / ELVEN_MITHRIL_COAT 5.**
- **Wave 148 fixture notes (muse / erosion -- reuse them):** the muse
  pickers' species: an orc (difficulty 3 -> the offensive width 8, the
  defensive width 8), a soldier (difficulty 8 -> the rn2(35) death
  wand + the offensive width 13), a kobold (difficulty 1, the one-draw
  S_KOBOLD m_initweap arm, M1_HUMANOID and NOT mindless), Pestilence
  (the only PM_PESTILENCE), a vampire (undead -> nonliving, not
  mindless), a freezing sphere (AT_EXPL but ALSO M1_MINDLESS: clear the
  bit through `dataclasses.replace` to isolate the term), a giant ant
  (M1_ANIMAL), a human zombie (M1_MINDLESS), the ghost (S_GHOST) and
  the Keystone Kop (S_KOP).  The difficulty band is pinned through
  `dataclasses.replace(ptr, difficulty=N)` (mnum unchanged).  The
  `initinv` tail pin uses an ORC: S_ORC has no m_initinv switch arm
  and is not the PM_SOLDIER early return, so the tail is the whole
  call.  Erosion fixtures: LEATHER_ARMOR (flammable + rottable),
  CHAIN_MAIL (rustprone + corrodeable), CRYSTAL_PLATE_MAIL (crackable
  only), HEAVY_IRON_BALL (the BALL class -- erosion_matters True),
  WORM_TOOTH / UNICORN_HORN (BONE -> is_damageable refuses them first:
  a MASKED gate).**

- **Wave 156 notes (core/levels / PLAN-SPLEV phase 7 -- reuse them):**
  **a Lua `[[...]]` fragment's LEADING NEWLINE IS DATA** -- C's
  `mapfrag_fromstr` counts it as an empty line (hei + 1, every row
  shifts by one), so a hand-ported `_MAP` must start on the `"""` line
  itself.  **Lua's global `selection` is ABSOLUTE** (a whole-map
  selection; `line` / `rect` / `fillrect` are clone methods on it), so
  a dat file's decoration coordinates are map coordinates, NOT
  fragment-relative -- the fragment's own origin (3, 3) on an 80x21
  map moves only the fragment, never the selection calls.  **The
  boundary-preset rule for `<` gates (the wave's mutation lesson):** a
  `<=` mutation SURVIVES any preset strictly inside the gate's side;
  the distinguishing preset is roll == threshold (C's `percent(80)`:
  preset 80).  Pin gates at their boundary, not at an extreme.  **A
  constant rng stand-in can STALL a level program's maker tail** (the
  100 s timeout -- mkclass / mkobj random walks): run the gated block
  ALONE through a recording stand-in (presets, then a fixed value,
  full duck-type rn2/rn1/rnd/d/randint) and leave the tail to a real
  seeded `Rng` end-to-end pin.  **A bare `des.monster()` may spawn a
  GROUP** (C's mkclass mcount): count pins are `>= N, all typed`.
  `build_level(world, map_, rng, name)` is the one-call entry (Des +
  program + load_special); `Des` has NO methods -- the level program
  calls the `core.des` module functions with `des` as the first
  argument (PLAN-SPLEV §3.1's interface is `build(des)`).

- **Wave 159 notes (core/levels oracle / PLAN-SPLEV phase 7 §6 row 4
  -- reuse them):**
  **A level program with NO `des.level_init` runs on C's
  `clear_level_structures` slate** (mklev.c 850-868: every square the
  zeroed `struct rm` = STONE / unlit / no rooms) -- the port's module
  makes NO init call; the `build_level` caller supplies the all-STONE
  Map (oracle.py's docstring carries the spans).  The first level
  program with a SUBROOM exposed the `Map.room_of` gap (it scanned
  only `Map.rooms`; `link_doors_rooms` -> `maybe_add_door` crashed on
  the delphi subroom) -- the fix is the `Map.subrooms.index` fallback
  in `room_of` (matching `core.des._roomno_of`).  **Check every
  `room_of` caller when a subroom first appears.**
  **The coordinate pins DERIVE from the actual room rectangle:**
  create_room's 5x5 grid + clamp arithmetic is C's, and the test must
  not re-derive it (the first draft hardcoded lx/ly and was rewritten;
  the room-rectangle-relative pins survive any future placement
  fix).  `Monster.name` is the capitalised neutral species name
  ("Oracle"); `Monster` has NO `kind` field (the hero is `is_hero`).
  **A masked mutation on a SHARED writer needs the per-square pin:**
  the create_door mask-0 mutation survived because the random rooms'
  own add_doors_to_room doors also carry CLOSED; the pin's
  `door_mask == 0` on the delphi ring square is the unmasked reading
  (recorded, not re-tried).

- **Wave 158 notes (core/levels tut-1 / tut-2 / PLAN-SPLEV phase 7
  §6 row 3 -- reuse them):**
  **A level program whose RNG stream is deterministic (tut-1: five
  percent(50) flips + six quantity / shuffle draws) runs END-TO-END on
  a plain seeded Rng** -- the Wave-156 constant-stand-in stall only
  bites the bigrm tails' mkclass / mkobj random walks.  The gate pins
  still use the recording stand-in (the boundary rule), but the shape
  pins are full `build_level` runs.
  **The lspo_map odd-bump rule (6229-6232) applies to ystart too:**
  tut-2's 14x8 fragment centres at (33, 7), NOT (33, 6) -- 2 +
  (y_maze_max - 2 - hei) // 2 = 6 is EVEN, so the bump moves it to 7;
  every absolute coordinate in the pins is +1 from the naive reading
  (the stair (2,2) lands at (35,9), not (35,8)).  tut-1's 75x17
  fragment lands at (3, 3) (both axes odd already).
  **`nh.eckey` (nhlua.c 1637-1651 -> cmd_from_ecname -> cmd_from_func
  + visctrl) is the binding-system read; the port's stand-in is a
  FROZEN table of the default bindings** (cmd.c's extcmdlist ef_key
  column + commands_init's bind_key calls + reset_commands' movement
  string "hykulnjb><").  visctrl renders a meta as "M-x" and a
  control as "^X" -- tut_key's Lua patterns (`^([A-Z])$` / `^M%-([A-Z])$`)
  only fire for those, and the port's defaults never do, so the
  Ctrl-/Alt- note arms are table-dead (named at the site).
  **`u.role` (nhlua.c 2006-2008) is `gu.urole.name.m`** -- the port
  has no role system; reading `world.hero.name` ("Hero") is the
  stand-in and the role gates are table-dead FALSE (named SKIP,
  `needs roles`).  **`u.uenmax` IS ported** (`you(hero).uenmax`, the
  You extra) -- the spellcasting energy gate is LIVE.
  **The ledger pin's baseline is the PREVIOUS pinned number, not the
  prose's:** Wave 157's CHANGES entry said 1676 but the test's pin
  comment trail had gone stale at 1674 -- when updating the pin, run
  the test FIRST to read the measured count, then set both numbers
  (the failure message prints them).
  **A byte-exact fragment pin needs the dat copies under
  `tests/_dat_tmp/` (the sandbox cannot see the NetHack clone) -- make
  it skipif-gated on the copies' existence** so the suite stays green
  after the copies move to .trash (the one-time verification is the
  wave's record, not a standing test).

- **Wave 157 notes (core/levels bigrm-2..13 / PLAN-SPLEV phase 7 --
  reuse them):**
  **The map-fragment measurement (the wave's hardest debugging):** a
  hand-ported `_MAP` must be verified BYTE-EXACT against the dat file
  with a throwaway row-comparison probe (read the dat's `[[...]]` body,
  split on "\n", drop the leading empty row, compare every row).  Three
  real data bugs hid in the first draft (bigrm-9's rows 1-2 chars too
  long, bigrm-12 / -13 each dropped a row).  **Trailing spaces are
  FUNCTIONALLY OPTIONAL** -- the port's `mapfrag_get` pads a ragged
  edge with STONE, the same as C reading trailing spaces, and `wid`
  (str_lines_maxlen) is preserved by any full-width row -- so keep them
  STRIPPED (flake8 W291 fires on trailing space INSIDE a string
  literal).  An all-SPACE row (bigrm-12's margins) is also droppable
  (it is STONE, which `level_init` already fills) -- a NAMED DIVERGENCE.
  **Lua's `selection:grow()` default is W_ANY (nhlsel.c 643's
  `luaL_checkoption(L, 2, "all", ...)`) -- NO die** -- unlike the port's
  `Selection.grow` default W_RANDOM (which draws random_wdir's rn2(4));
  a ported `sel:grow()` passes `W_ANY` explicitly.
  **`Selection.match` is an INSTANCE method** (`Selection(w, h).match(
  map, pattern)`), not a classmethod -- C's global `selection.match(...)`
  builds a whole-map selection from an empty base.  **The `[.w.]` match
  pattern's `[` / `]` are NOT in the legend (INVALID_TYPE), and
  `match_maptyps` answers TRUE for a non-concrete type -- the brackets
  are wildcards; the `.` (ROOM) / `w` (MATCH_WALL) do the real work.**
  **`des.monster({x=, y=})` coordinates are FRAME-RELATIVE** (C's
  get_location 1201-1269: x >= 0 is relative to the open room or the map
  origin) -- bigrm-3's (1, 1) lands at (4, 4) on the centred (3, 3)
  frame.  **`replace_terrain` with NO region AND NO selection selects
  the WHOLE map** (C 5114-5119's `selection_clear(sel, 1)`) -- the port
  grew the same arm; the old empty-selection arm silently painted
  nothing.  **The boundary-preset rule is now DOUBLY confirmed:** the
  `<` -> `<=` mutation SURVIVED a gate pin without a boundary preset
  (bigrm-2's first run); every `<`-gate pin carries roll == threshold.
  **A `SKIP:` marker's span must match the ledger comment's span** (the
  bigrm-10 mazewalk row: 5779-5879, not 5779-5900 -- the grammar
  parses either, but the two must agree or the count comment lies).

- **Wave 155 notes (core/splev.py / PLAN-SPLEV phase 6 -- reuse them):**
  **`Selection.floodfill` RETURNS a new selection; C's
  `selection_floodfill(ov, ...)` ADDS to the caller's.**  Any ported C
  walk that floods repeatedly (the way-out search, the region builders)
  must merge the result back or it silently does nothing -- and when the
  caller's loop is `while <something never becomes true>`, the symptom is
  a 100 s pytest TIMEOUT, not a failed assert.  A timeout in this repo
  means "an infinite loop", so the FIRST move is to find the loop, not to
  add pins.  The merge is `_merge_region` (the explicit point copy); do
  NOT reach for `Selection.__or__` -- its `_bounds_with` reads C's
  CACHED/stale `bounds` box, which is a different C-faithfulness question
  than accumulating a region.  **A mutation whose only observable is a
  hang needs a DIRECT unit pin on the seam** (the Wave-132/134
  "strengthened pin" rule's new shape).
  `set_door_orientation`'s C 1064-1075 neighbour test is
  `IS_WALL(typ) || IS_DOOR(typ) || typ == SDOOR` -- **IS_WALL is in it**;
  the out-of-bounds FALLBACK (1076-1083) is the only place `IS_DOORJOIN`
  (rm.h 122: `IS_OBSTRUCTED || IRONBARS`) appears.  Two different tests;
  conflating them silently mis-orients every secret door.
  `fix_wall_spines`'s `locale[3][3]` is indexed **`[column][row]`** and
  the four `extend_spine` arms read it in a way that is easy to get
  backwards: MEASURE the bits with a throwaway diagnostic (one call,
  four fixture shapes) instead of deriving them -- three consecutive
  wrong guesses cost more than the measurement.  `spine_array[0]` is
  VWALL but is NEVER written (C 284's `if (bits)` leaves a free-standing
  wall alone), so that gate's mutation rewrites a lone HWALL to VWALL and
  two pins catch it.
  `Stairway` is a FROZEN dataclass (C's `stairway` is a mutable list
  node): `flip_level` rebuilds `world.stairs` with `dataclasses.replace`
  rather than assigning `.pos` (mypy's `Property "pos" ... is read-only`
  is the tell).
  `Map.tiles` is `[y][x]`; a test that writes `m.tiles[4][2]` is setting
  (2, 4) -- the `_put(m, x, y, typ)` helper in test_splev.py is the shape.
  `conftest.make_map` builds an all-ROOM grid, so an all-STONE map needs
  `walls=[...]` over every square (`_stone_map`).
  `ensure_way_out`'s secret-door arm needs BOTH halves of C's test: the
  wall at `(x-1, y)` OUTSIDE the reachable region AND the far side
  `(x-2, y)` INSIDE it.  A pocket whose wall is not adjacent to reachable
  territory gets a TRAPDOOR, not a secret door -- fixture accordingly.
  `premap_detect` walks from **x = 1** (C's `isok`), so column 0 is never
  mapped; it calls `display.map_background` / `map_trap` for real (they
  exist) instead of hand-rolling the glyph.

- **Wave 154 notes (core/des.py's des.monster / des.object, PLAN-SPLEV
  phase 5 -- reuse them):** a test rng stand-in for anything that
  reaches makemon (or mksobj through it) needs `rn2`, `rn1`, `rnd`,
  `rne(x, y)` and `d(n, sides)` -- conftest's SeqRng has none of the
  last three (`AttributeError: 'SeqRng' object has no attribute 'd'`),
  so tests/test_des_monster.py's `_ZeroRng` is the shape (plus
  `randint`); a des.monster coordinate goes through the frame, so
  `x=3, y=2` lands at `(4, 2)` (xstart 1).  `name_to_monplus` returns
  `(mntmp, gender)` in C's shape; the gender is MGender (MALE 0 /
  FEMALE 1 / NEUTRAL 2), and C's "-1 = unspecified" sentinel is the
  literal `-1` in the port's check.  The alt-spelling table is resolved
  through PM_NAMES (the NEUTRAL names); the three human were-forms
  SHARE their neutral name with the animal form, so those rows use
  `PM_NAMES.index(name, 200)` (PM_HUMAN_WERERAT = 261 ...).  DEFCHARS
  maps `~` to S_WORM_TAIL and `!` to NO class: a negative
  `def_char_to_monclass` pin must use `!` (that one cost a run).
  `des.object`'s C key "class" is the Python keyword `class_` (both
  `monster` and `object_`); the object `id` is the OBJECTS name
  (`OBJECTS[i].name`), so the corpus's "wand of striking" works only
  through find_objtype's class-prefix strip (the name is "striking").
  The container stack is `Des.container_stack`: non-empty → the next
  object_ sets SP_OBJ_CONTENT, `contents=` sets SP_OBJ_CONTAINER, and
  the pop runs AFTER the callback (a nested object_ inside it lands in
  the container).  `Monster.mrevived` joined the Monster dataclass -- a
  new Monster field must be added to test_monster_shape.py's
  MONSTER_FIELDS in the same wave.

- **Wave 153 notes (core/des.py's ROOM half / PLAN-SPLEV phase 4 --
  reuse them):** `mineralize()` is C's mklev.c 1453-1545 -- the gold /
  gem seeding in the rock around the rooms plus kelp in the water,
  called by `level_finalize_topology` (mklev.c 1554) on EVERY level and
  exposed to Lua as `des.mineralize` (sp_lev.c 3949-3965).  NO shipped
  dat/*.lua calls `des.mineralize`, so the des method is NOT needed for
  the level programs (Wave 152's call to skip it was right); the
  mklev.c 1554 call IS a real gap -- the port's rock holds no gold --
  and now carries a `needs mineralize` ledger row.  The des room stack:
  `n_subroom` starts at 1 and `tmproomlist[0]` stays None (the whole
  level), so the OPEN room is `tmproomlist[n_subroom - 1]` == C's
  gc.coder->croom == the port's `frame.room` (mapfrag's cvt_to_abscoord
  reads it).  A room is ONLY open while its `contents` callback runs
  (C: l_push_mkroom_table + the Lua function): that is where a
  room-wall `des.door` (create_door) goes -- `des.door` with no
  coordinates outside a contents callback raises.  `create_door` writes
  the state mask VERBATIM (C: 1805) -- D_SECRET included; only
  sel_set_door strips it (4664-4668), so a secret wall door carries
  door_mask == DoorMask.SECRET.  Two port divergences to remember: the
  port's `do_room_or_subroom` resets needfill to FILL_NONE, so
  `des.region` writes needfill / needjoining AFTER add_room (C writes
  them before), and `core.mklev.topologize` numbers `Map.rooms` only
  (`map_.room_of` indexes rooms), so `build_room` skips C's topologize
  call for a SUBROOM (C's `(croom - svr.rooms)` on a gs.subrooms
  pointer is a C wart); `_roomno_of` answers a subroom's own index +
  ROOMOFFSET for the same reason.  Test fixture: an all-STONE map
  (`make_map(w, h, walls=[all squares])`) -- C's check_room wants bare
  rock around a room -- plus `_ZeroRng` (build_room draws `rn2(100)`
  for the chance roll, and a plain room draws nothing else when x/y/w/h
  are all explicit).  Note `conftest.py` lives at the pyhack ROOT (not
  in tests/): `make_map` / `make_world` / `SeqRng` are there, and
  `make_map` builds an all-ROOM grid (pass the STONE squares in
  `walls=[...]`).  `create_room` needs a `RectManager` and a depth:
  `Des.rects` is created on demand and depth is `world.lev`.
  `des.corridor`'s random arm hands `makecorridors` a fresh
  `list(range(len(map.rooms)))` smeq (the rooms carry no gs.smeq[]);
  with `depth` 1 `maybe_sdoor` short-circuits, so a two-door corridor
  pin needs no rng presets.  The `_isok` helper is C's isok (x >= 1 --
  column 0 is off limits); `des.stair` writes `Des.splev_map` (C's
  SpLev_Map) and deletes a trap on the square.  A ladder is a LADDER
  terrain tile + `Stairway(..., is_ladder=True)`; `rebuild_stairs`
  reads the terrain back.

- **Wave 152 notes (core/des.py / PLAN-SPLEV phase 3 -- reuse them):**
  the des layer's coordinate entry is ONE helper (`Des._loc`:
  pack-or-take the crd, `get_location_coord`, answer the ABSOLUTE
  pair) -- every lspo_* method routes through it, never through
  `cvt_to_abscoord` directly (C's get_location_coord is the entry the
  Lua layer calls).  `Frame` had to lose `frozen=True` for this: C
  mutates gx.xstart / ystart / xsize / ysize in lspo_map (6153-6235),
  so the port's frame is a mutable value, not a constant (the
  dataclass is the explicit-frame convention, not a C struct).  The
  Lua stack overloads (argc 1/2/3 + the table form) collapse to
  keyword arguments -- the x=/y=/coord= trio is `_xy_or_coord`, the
  (-1, -1) random arm is `SP_COORD_PACK_RANDOM(0)` (`Des._pack`).
  C's `nhl_error` panics raise `ValueError` with C's exact message
  (the test pins the string).  `rndtrap`'s draw is 1-BASED (C's
  `rnd(TRAPNUM - 1)`; the port's TrapType enum starts at 1, so
  `1 + rn2(n)` answers `TrapType(roll)` directly) -- the house
  0-based rule is for randint callers, and the mine fill's
  `init_fill` loop (draws until ~40% foreground) makes a CONSTANT
  stand-in an infinite loop: that one pin uses the real seeded
  `core.rnd.Rng` (the wiring pin, not the stream).  `reset_level`'s
  oinit half is a named skip (the port's `o_init.init_objects`
  needs the world's ObjTables, which the des layer does not own --
  phase 6's load_special wires it).  The SDOOR secret arm's mutation
  needed FOUR attempts to confirm (the runner's bytecode lag, the
  Wave-144 lesson) -- the pin itself was correct every time.

- **Wave 151 notes (des.py prerequisites / recovery round -- reuse
  them):** `core.des` may import mapfrag / selection / mklev / mkmap /
  mkobj / mkroom / traps / engrave / priest / monst_defs / types at
  MODULE level with no cycle (verified by the previous round's
  dependency check: mkroom -> priest -> ... never reaches des).  The
  `rndmongen` / `deathdrops` dataclass defaults are True (mklev.c
  899-900 -- ordinary levels set them too).  C's trap names for the
  sp_lev table are the SHORT forms ("falling rock" / "board" / "bear" /
  "land mine" / "rust" / "hole" / "statue" / "magic" / "vibrating
  square") -- they now live in traps.TRAP_NAMES; the every-trap-named
  shape tripwire (test_detect's `set(TRAP_NAMES) == set(TrapType)`) is
  the gate to satisfy whenever a TrapType member is added.  The
  `remove_room` restamp direction: the port stamps the moved room's
  tiles with the HOLE's number, which IS the moved room's new list
  index -- C-faithful for the list representation (named in the
  docstring).  `set_levltyp_lit`'s RANDOM arm raises on `rng=None`
  (named, table-dead) -- the empty-SeqRng tripwire shape.

- **Wave 150 notes (core.mapfrag / PLAN-SPLEV phase 2 -- reuse them):**
  `core/mapfrag.py` imports `match_maptyps` from `core.selection` at
  module level and `core.selection.match()` imports mapfrag INSIDE the
  method -- that one-direction module import is what avoids the cycle
  (do not hoist the local import).  The legend is C's FIRST-MATCH
  table: `-` appears 11 times (HWALL + the ten wall variants), `|` is
  VWALL, and `splev_typ2chr` is the first-occurrence inverse, so the
  wall family folds to `-` / HWALL (a `typ -> chr -> typ` round trip
  is NOT the identity for the other walls -- pin the many-to-one
  shape).  `x` (MAX_TYPE) is the only TYP_CANNOT_MATCH wildcard a
  `mapfrag_error` centre refuses besides an unknown char: a `w`
  (MATCH_WALL) centre is LEGAL.  `mapfrag_fromstr`'s height gate is
  C's off-by-one: `hei > MAP_Y_LIM` is tested BEFORE the increment, so
  22 lines parse and 23 is None.  The ragged-row rule is the port's
  divergence: C reads its raw buffer at `y*(wid+1)+x` and would read
  across the `\n`; the port pads with ' ' (STONE) -- the test names
  that divergence at the pin.  `is_ok_location` checks in C's ORDER:
  the `ok_func` hook first, then ANY_LOC (which must answer True even
  for an OUT-OF-MAP square -- the in-bounds guard comes after it),
  then the tile flags; the `sobj_at(BOULDER)` hook is
  `Frame.boulder_at` (None = no boulder, like `place._boulder_at`).
  The 100-try loop's draw count is a cheap exact pin: a counting
  zero-rng sees 200 `rn2` calls (100 attempts x 2 axes), and the
  random-with-no-NO_LOC_WARN tail leaves the LAST scanned square
  (= the frame's bottom-right corner), NOT the maze corner -- the
  maze-corner fallback only fires for a coordinate that is not isok.
  `get_room_loc` draws via `somexy` -> `somex`/`somey`, which use
  `rng.rn1` (conftest's `SeqRng` has no `rn1` -- a local `_Rng` with
  `rn2` + `rn1` is the stand-in the file defines).  `get_free_room_loc`
  retries `get_room_loc` with the CALLER's x, y (C's `try_x = *x`),
  not the converted pair.  C's `somex` is `rn1(width, lx)` = preset %
  width + lx (check the direction before presetting).

- **Wave 149 notes (core.selection / PLAN-SPLEV phase 1 -- reuse
  them):** a `Selection` takes its grid size (`Selection(wid, hei)`),
  never a global COLNO/ROWNO -- the caller passes `map.width` /
  `map.height`; `iterate()` walks x-outer/y-inner and SKIPS column 0
  (C's `isok`), while `numpoints()` counts its bounds box (a x=0
  point included) -- both are C's.  **`m.tiles` is `[y][x]`**: a test
  that writes `m.tiles[4][2]` is setting (2, 4) -- use the
  `_put(m, x, y, typ)` helper shape.  A `can_see`-gated display pin
  needs `vision_recalc(w)` first (the Wave-137 note again: a bare
  `make_world`'s `can_see` answers False).  `TerrainType` now carries
  MAX_TYPE (37) / MATCH_WALL (38); they are `is_room`-true by C's own
  range macros (only a real `Tile.typ` is ever a real type).  A
  gradient band's draw COUNT is data-dependent, so a SeqRng preset
  list is the wrong shape: an EVERY-DRAW stand-in is (ZeroRng = "no
  roll passes", MaxRng = "every roll passes to its top"); the same
  for randline (MidRng = `x // 2` keeps the walk inside the map).  A
  masked redundancy PAIR: the floodfill's two `_isok` tests (the push
  gate and the pop write) mask each other's neuter -- the live gate
  the seam pins bite is the `diagonals` arm.

## 5. Next steps

**THE POLYMORPH QUEUE IS DONE (Wave 142), the anger bookkeeping
LANDED (Wave 143), the anger WIRING IS DONE (Wave 144), the
GROWTH MACHINERY IS DONE (Wave 145 -- `grow_up` + the growth tables,
the `m_consume_obj` mlevelgain arm LIVE, the `growth_tables` token
entered `LANDED_SYSTEMS` with its ONE jelly row kept as a named
divergence) and THE GENESIS RESIDUE IS CLOSED (Waves 146-148);
**PLAN-SPLEV PHASES 1-6 ARE ALL LANDED (Waves 149-155):** the selection
algebra `core/selection.py`, the map-fragment reader / legend /
coordinate frame `core/mapfrag.py`, the "no rooms" des API + the room
half + monsters / objects (`core/des.py`), and the `load_special` post
passes (`core/splev.py`).

**THE NEXT WAVE IS PLAN-SPLEV PHASE 7 -- THE LEVEL PROGRAMS:** the
first real special level, expressed as direct `core.des` calls run
against `core.splev.load_special` (the port has no Lua; C's
`load_lua(name)` is exactly the half the caller owns -- see
`core/splev.py`'s module docstring).  Read PLAN-SPLEV.md §5's phase-7
list and the C corpus at `NetHack/win32/dat/*.lua` (or wherever the
clone keeps it) for the level shapes.  The recommended first target is
the simplest corpus level that exercises the whole stack: a room, a
door, a monster, an object, a stair -- so `link_doors_rooms`,
`remove_boundary_syms`, `map_cleanup`, `wallification`, `flip_level_rnd`
and `count_level_features` all run over a real layout.

The wiring the phase-7 wave inherits: `Des(world=..., map=..., rng=...)`
builds the coder (PLAN-SPLEV §9 -- the coder is an explicit value, so
`create_des_coder` is the caller's job), the `des.*` methods write it, and
`load_special(world, map, rng, des)` runs C's passes in C's order and
calls `finalize_level(des)` last.  `Des.splev_map` must carry every
square the program wrote (the maze walkers / `remove_boundary_syms` /
`solidify_map` read it); `des.level_flags` writes `premapped` /
`solidify` / `check_inaccessibles` / `allow_flips`.

The phase-0 gaps that still BLOCK a real level are the 80x21 `Map` +
console viewport (the generators build 40x20), lighting and the full
trap table.  The phase-5 leftovers (each named in a SKIP: row): the
monster arms `create_monster` cannot honour (mk_roamer / mk_mplayer /
christen_monst / appear_as / minvis / mfrozen / the vampshifter newcham /
In_mines re-roll) and the object arms (oname / achievement / begin_burn /
bury_an_obj), plus the Medusa statue case (no u.uz).  The phase-6
leftovers stay named: `fixup_special`'s level-identity half (no `u.uz` --
the water / air / medusa / quest / stronghold / baalz / ransacked-mines
arms are phase 8, the dungeon topology), `flip_level`'s `extras` half
(`#wizfliplevel` only) and its rolling-boulder launch / conjoined-pit
trap arms.  The phase-4 leftovers stay open: `lspo_trap`'s create_trap
parameter set (1812-1846), `lspo_map`'s in-room placement arm (6181-6188),
and `level_init`'s non-mines styles (solidfill / maze / rogue / swamp /
mazegrid -- the phase-0 / phase-9 gaps).  Then phase 8 (the dungeon
topology), phase 9 (the fillers and mazes).

**The old next-wave line (now DONE, Wave 155):** PLAN-SPLEV PHASE 6 --
`core/splev.py`, the `load_special` post passes (see §4's Wave-155
notes).

**The old next-wave line (now DONE, Wave 154):** PLAN-SPLEV PHASE 5 --
`core/des.py`'s `des.monster` / `des.object` (see §4's Wave-154
notes).

**The old next-wave line (now DONE, Wave 153):** PLAN-SPLEV PHASE 4 --
`core/des.py`'s ROOM methods (`room` / `corridor` /
`random_corridors` / `region` with type / `add_doors_to_room`,
`des.door`'s room-wall arm via create_door 1713-1806 + search_door
2492-2541, `l_create_stairway` 4157-4230) and the `Des` room stack
(tmproomlist / room_stack / failed_room / n_subroom / croom); see
§3/§4's Wave-153 notes.

**The old next-wave line (now DONE, Wave 152):** PLAN-SPLEV PHASE 3 --
`core/des.py`: the `Des` / `LevelCoder` state (sp_lev.h 87-98) and the
"no rooms" API (`level_init`, `level_flags`, `message`,
`reset_level`, `finalize_level`, `terrain`, `replace_terrain`,
`feature`, `door`, `stair`, `ladder`, `grave`, `altar`, `trap`,
`gold`, `engraving`, `mineralize`, `non_diggable`, `non_passwall`,
`wall_property`, `wallify`, `teleport_region` / `levregion`,
`exclusion`, `map`).

**THE OLD NEXT-WAVE LINE (now DONE, kept for the spans):** PLAN-SPLEV
PHASE 2 -- `core/mapfrag.py`: the
34-char `char2typ` legend (nhlua.c 337-392), `mapfrag_fromstr` /
`mapfrag_get` / `mapfrag_canmatch` / `mapfrag_error` / `mapfrag_match`
(sp_lev.c 226-312, over the `match_maptyps` that core.selection
already has), and the `get_location` family (the coordinate frame) --
which is also what closes `selection.match`'s one SKIP row.

The rest of the queue, in order (each item says what is done):

0. **THE ANGER WIRING WAVE -- DONE (Wave 144).**  The residue that
   stays: the `Trap.madeby_u` field exists but NO arming system
   writes it (the trap-arming wave lands it -- the C 3825-3826 gate
   reads FALSE until then); C's wakeup() ghod_hitsu / hot_pursuit
   arms (no temple / shop ownership yet); the explode survivor
   setmangry (the explode machinery wave, the re-tokened row).
1. **THE GENESIS RESIDUE -- DONE (Waves 145-148); ARCHITECTURE item 6
   is CLOSED.**  The rest of PLAN-MAKEMON phase F -- the groups
   (`m_initgrp` / `m_initsgrp` / `m_initlgrp`, makemon.c 78-145),
   `clone_mon` (makemon.c 836-944), `unmakemon` (1513-1539) LANDED
   with Wave 146; `m_dowear` (a monster's kit is carried, not worn --
   PLAN-ARMOR.md §5) LANDED with Wave 147 (worn.c 756-1002, the
   funnel's C 1445 call, 15 pins in tests/test_dowear.py); the last
   two pieces LANDED with Wave 148 -- the rust / rot / corrode half
   of `mkobj_erosions` (core.mkobj, both counter arms + C's gate) and
   the muse.c item pickers (`core.muse`: `rnd_offensive_item` /
   `rnd_defensive_item` / `rnd_misc_item`, the two initweap / initinv
   tails now LIVE calls; four new ledger rows, tokens unchanged).
   The `grow_up` half LANDED with Wave 145 (the growth tables +
   `makemon.grow_up` + the m_consume_obj mlevelgain arm); the jelly's
   dog.c 1029-1033 row stays a NAMED DIVERGENCE (C's dogfood() has no
   grow call -- the grow rides the dog_eat consume delegate); when it
   closes, the `growth_tables` token retires (the same-commit rule).
2. **THE REST OF THE QUEUE** (ARCHITECTURE.md items 7-10):
   PLAN-SPLEV.md phases 1-2 DONE (Wave 149 the selection algebra,
   `core/selection.py`; Wave 150 the map-fragment reader / legend /
   coordinate frame, `core/mapfrag.py`; phases 3-7 are the rest of item
   7: the `des` API, the post passes, the level programs), the
   endgame surface and the gods (item 8), one home per C function
   (item 9), the ring / `#adjust` / loot-menu residue (item 10).
   The L3 trampoline (`mmove` / `_monster_turn` as generators)
   stays deliberately deferred (PLAN-MHITM-PURE.md §6).  The
   candidate shortlist is `tools/list_skips.py --retired` (the
   histogram is in Wave 118's CHANGES entry).
1. **The remaining `poly` / `polymorph`-token rows -- CLOSED ONLY WITH
   THEIR OWN MACHINERY, NOT WITH THE POLYMORPH SYSTEM.**  Wave 142's
   verify gate (the grep `needs poly`) found the dogmove rows were NOT
   the last ones: FOURTEEN live `poly` rows -- mthrowu's `ucatchgem`
   rows x2 (the hero-catch machinery, mthrowu.c 505-529 / 689-693),
   monmove's `poly_when_stoned` head (mon.c 1438-1439), traps'
   `poly_when_stoned` arm (trap.c 3865-3868), stairs' `restore_cham`
   (restore.c 1256-1258, PLAN-CATCHUP §2), rules' `vamp_stone` head
   (mon.c 3300-3301), throw x3 (the stone_missile / passes_rocks +
   harmless + maybe_polyd terms, dothrow.c 1346-1347 / 1417-1418 /
   2092-2093), mhitm x6 (the AD_DGST / vampirshifter /
   poly_when_stoned rows, mhitm.c 224-227 / 875-890 / 1046-1049 /
   1098-1116) -- and EIGHT live `polymorph` rows -- kick x2 (the
   Upolyd kick loop's leftovers, dokick.c 183-223 / 927), scrolls x5
   (the gremlin-form lightdamage pair + do_hallu, read.c 1749-1756 /
   2620-2634 / 2939-2948), mhitu's passiveum row (mhitu.c
   2434-2613), uhitm's hmonas table (uhitm.c 5423-5860) -- plus zap's
   `ubreatheu` row (the `polyself` token).  They wait for the `cham`
   field / rock / hero-catch / gremlin machinery waves.  When a token's
   LAST row closes: add the token to `LANDED_SYSTEMS` AND drop it from
   `KNOWN_NEED_TOKENS` IN THE SAME COMMIT (the drift tripwire fails on
   either half), and update the pinned row count.  `LANDED_SYSTEMS` is
   keyed by TOKEN: a `polymorph` key retires the `polymorph` rows
   ONLY, a `poly` key the `poly` rows only -- and the oracle test FAILS
   on a key with no rows, so never add a key while rows still use the
   token (Wave 142's lesson: the plan said the dogmove closures were
   the last `poly` work; they were not -- the plan's premise lost to
   the grep, the house rule "a drafted claim must be verified").

**Wave-141 fixture notes (for the next polymorph-adjacent wave):**
the Upolyd weight_cap pins are `make_hero_poly`-shaped through the
`_poly_hero(mname, ustr=..., ucon=...)` helper in
`tests/test_encumbrance.py` (`PM_NAMES.index(name)` -> `mnum`,
`stuck=0`); the form rows used are "wood nymph" (S_NYMPH, cwt 600,
the MAX_CARR_CAP arm), "ettin" (cwt 1700 > WT_HUMAN -- the cwt arm's
ONLY reachable shape, strong OR not), and the human row through
`dataclasses.replace(cwt=0)` (the size arm -- no reachable zero-cwt
row exists).  The troll row (M2_STRONG, cwt 800) lands in C's ELSE
(raw cap) -- it is the row that PROVES the ELSE is table-unreachable.
A hand-set `mdata` on a human hero IS the Upolyd read -- never assume
a "human hero" pin is form-free once a form-row arm exists.

**Wave-140 fixture notes (for the next polymorph-adjacent wave):**
the concealment pin's hero is `make_hero_poly(pos=(6, 4), hp=100,
stuck=0)` (the `stuck=0` keeps the SeqRng clean -- the pit die is not
drawn on the thrwmu path); the polymorph on a make_hero hero can also
be set by hand (`w.hero.mdata = MONS[PM_NAMES.index("kobold")]` +
`mnum` TOGETHER -- the mnum / mdata pair rule).  The thrower is the
WIELDed goblin (`equip(w, g, _item(ObjType.DAGGER, quan=3),
wield=True)`); the stream after the concealment die is monmulti's
rnd(3) -> dmgval rnd(4) -> thitu rnd(20) -> the mulch roll rn2(3)
(the Wave-74 throw pin's preset shape).

**Wave-139 fixture notes (for the next polymorph-adjacent wave):**
the dogfood polyfood fixture is the DOG (mtame 2) eating a GENETIC
ENGINEER corpse through `dog_eat` -- the eater's row MUST carry
MR_POISON (the `_pet_resisting_poison` helper: the genetic engineer
row carries M1_POIS, so C 1073-1074's POISON arm fires FIRST
otherwise; the frozen row through `dataclasses.replace`, mnum / mdata
set TOGETHER).  The cham pin is the IN-SIGHT shape (`_fill_sight` +
the IN_SIGHT bit on the hero's view): the "turns into a giant ant!"
NC_SHOW_MSG line is the only observable a SURVIVING cham produces --
the pet SURVIVES (the ant's m_lev-0 HP floor roll + the fraction cap;
draws `SeqRng(99, 0, 1, 0, 1, 0, 1)` -- the lottery, the pick, the
newmonhp floor die's shape).  The refusal twin genocides the WHOLE
band (`range(0, 331)`) with the ONE-preset draw-free tripwire.

**Wave-138 fixture notes (for the next polymorph-adjacent wave):**
the cham re-read pin is the ONLY-observable shape: the Wave-137 cham
fixture (the cube + the genetic-engineer corpse at the cube's square,
`SeqRng(99, 0, 1)`) now returns 2 -- WITHOUT the re-read the walk-on
returns 1, so the return value alone is the tripwire.  On that bare
fixture the hero is NOT in sight (no vision matrix, no IN_SIGHT bit),
so the devour line is the "You hear a slurping sound." hear line --
the in-sight fixture (`_fill_sight` + the IN_SIGHT bit) is the OTHER
shape.  A refusal leaves `mdata` untouched, so the re-read is a no-op
and the refusal pin keeps its 1.

**Wave-137 fixture notes (for the next polymorph-adjacent wave):**
the polyfood fixture is the GELATINOUS CUBE devouring a GENETIC
ENGINEER corpse through `meatobj` (the port's table carries exactly
ONE AD_POLY row -- row 211; `meatcorpse`'s vegan gate skips the
M1_HUMANOID corpse first, C 1679).  The pick preset 0 lands the
giant ant (the band floor is row 0 -- `pick_random_form`'s walk starts
at LOW_PM = 0; the ant is NOT a placeholder -- `is_placeholder` is the
orc / giant / elf / human zombie-corpse set only).  The in-sight
observable is the hero's IN_SIGHT bit: `w.vision.could_see[y][x] |=
IN_SIGHT` (the map's `viz_clear` gates the DISPLAY, not `can_see` --
the test_meat `_fill_sight` note).  The refusal pin genocides the
WHOLE band (`range(0, 331)`) -- the port's pick walk reads polyok
only, NOT the G_GENOD flag (C's pick walk reads the flag), so a
partial genocide does not steer the port's pick.  A food-class item
carrying no `otyp` can never match `O.GLOB_OF_GREEN_SLIME` -- the
slimer / typed-foods gap.

**Wave-136 fixture notes (for the next polymorph-adjacent wave):**
the own-species genocide fixtures are
`make_world(hero=make_hero_poly(mnum=<the band's first genocidable's
pmidx>, hp=25, stuck=0), monsters=[...])` THEN `w.hero.mdata = cand`
(`World.hero` is a READ-ONLY property -- the hero goes through
`make_world(hero=...)`; `stuck=0` keeps the empty-SeqRng tripwire
intact).  The amulet wear recipe: an `Item` with the real otyp
(`O.AMULET_OF_UNCHANGING`, whose OBJECTS row oprop IS
`Prop.UNCHANGING`), `carrier` + pack + `owornmask = W_AMUL`
(conftest's `equip()` has NO amulet slot; `props.worn_properties`
reads the ITEM's mask).  `_genocidable_row(make_world())` probes the
band's first pick on a throwaway world (the scan is deterministic).

**Wave-135 fixture notes (for the next polymorph-adjacent wave):**
the form-immunity pin (`tests/test_breathc.py`'s water-demon test) is
the seen-res observable pattern: an observer `make_monster`, the
`_fill_sight` vision recipe, the bit PRE-SET on the observer, and the
assert is that the bit SURVIVES -- never that the event list lacks an
intent (the silent-intent mask, §4).  A form-row fixture is
`make_hero_poly(mnum=PM_NAMES.index("water demon"))` -- the demon / ghoul
rows need no `dataclasses.replace` overrides for predicate pins.

**Wave-134 fixture notes (for the next polymorph-adjacent wave):**
the form-row fixtures rebuild a `PerMonst` through
`dataclasses.replace` (the row is frozen; the `mnum` / `mdata` pair
must be set TOGETHER -- test_polymorph's module-docstring rule);
`tests/test_kick.py`'s `_poly_kick_hero` is the pattern (it passes
`stuck=0` to `make_hero_poly` -- the pit-timer die is not drawn on
the kick path, and a SeqRng stream would otherwise carry a phantom
preset).  The centaur family is the kick-form anchor (the plains
centaur's row: AT_WEAP + ONE AT_KICK 1d6; a TWO-kick volley pin
DOUBLES the kick row through `replace` -- the minotaur has claws /
butt, NO kick).  A `step()`-driven pin uses the every-draw stand-in
+ direct-control shape (§4's Wave-134 lesson), never a guessed
SeqRng stream.  `conftest.make_hero_poly`'s `stuck` parameter keeps
the death-suite default (10) intact.

**The `--retired` step is DONE (Wave 118), the marking pass is DONE
(Wave 117), the identification system part 1 is DONE (Wave 119), the
gold-detection scroll + the detection-map group are DONE (Wave 120),
the food-detection scroll is DONE (Wave 121), the all-class
`object_detect` core is DONE (Wave 122), the potion of seeing is DONE
(Wave 123), the appearance layer's `doname` BUC gate is DONE (Wave
124), `object_detect`'s detector-gated arms are DONE (Wave 125)
and the map-overlay display half (`do_mapping` / `show_map_spot` /
the magic-mapping scroll) is DONE (Wave 126 -- the `read.c
2102-2154` row is CLOSED), the crystal ball (`use_crystal_ball` /
`furniture_detect` / `monster_detect` / `crystal_ball_vision`) is
DONE (Wave 127), the `oc_charged` ring rungs are DONE (Wave 128), the
scroll of genocide + the scroll of amnesia are DONE (Wave 129), the
self-genocide arm's missing test is CLOSED (Wave 130), the stinking
cloud -- the LAST scroll STUB, on the port's first gas-cloud / region
machinery (`core.region`) -- is DONE (Wave 131: the scroll
`seffects()` queue is EMPTY), the polymorph system + its callers are
DONE (Waves 131-132), the monmove / meatobj re-read arms are DONE
(Wave 138 -- the `res == 2` early exits LANDED, the monmove.c 1745
row a VERIFIED-NO-OP), the `worn.can_wear` form checks are DONE (Wave
133), the polymorph kick-attack loop is DONE (Wave 134 -- the
`dokick.c 183-223` row is CLOSED), the death ray's form immunity is
DONE (Wave 135 -- the `zap.c 4507-4510` row is CLOSED), the
genocide scroll's Unchanging exemption is DONE (Wave 136 -- the
`read.c 2929-2931` row is CLOSED), the m_consume_obj polyfood /
slimer newcham arm is DONE (Wave 137), the dogfood polyfood MANFOOD
arm is DONE (Wave 139 -- the `dog.c 1076-1079` rows are CLOSED), the
m_lined_up Upolyd-concealment arm is DONE (Wave 140 -- the
`mthrowu.c 1385-1389` rows are CLOSED) and the weight_cap Upolyd arms
are DONE (Wave 141 -- the `hack.c 4313-4323` rows are CLOSED), the
dogmove vampshifter rows are CLOSED (Wave 142 -- the
`dogmove.c 811-820` + `dog.c 1093-1096` rows closed as NAMED
DIVERGENCES; the `poly` / `polymorph` tokens stay live through the
remaining machinery rows, item 1 above).
Stay on
the feature queue: the rest of ARCHITECTURE.md item 4's hand-offs are
THE next wave (the monster-AI residues first).  The candidate
shortlist is `tools/list_skips.py --retired` (the histogram is in
Wave 118's CHANGES entry).

1. **The scroll STUB queue is EMPTY (Wave 131)**: every ported
   `seffect_*` handler has landed.  The wave's named skips that a
   LATER wave may want to revisit: the region-rects / monster-list
   machinery, the `clear_regions`-on-level-change hook (World.regions
   is a World field today; a goto_level hook must clear it), the
   fog-cloud ttl arm, the towel halving, the `region_dialogue`
   per-turn lines, and the getpos prompt layer itself (the
   decision-5 collapse -- the hero's own square).  The potion of
   seeing's non-hero drinker arm reopens with a monster-AI quaff arm.
   The detector arms' dormant leftovers stay named skips.  The ring
   rung's own leftovers stay named skips (the `vtense` row, the
   `shop-billing` row, the EXCLUDE_SELECTABLE collapse).
2. **Then the rest of the queue**: the genesis residue,
   PLAN-SPLEV.md, the endgame surface and the gods, one home per C
   function, and the ring / `#adjust` / loot-menu residue.  The L3
   trampoline (`mmove` / `_monster_turn` as generators) stays
   deliberately deferred (PLAN-MHITM-PURE.md §6).

**The feature queue is ARCHITECTURE.md's "Suggested next steps"**:
the anger wiring is DONE (Wave 144); the next waves are the genesis
residue (item 6), PLAN-SPLEV.md (item 7), the endgame surface and the
gods (item 8), one home per C function (item 9) and the ring /
`#adjust` / loot-menu residue (item 10).
The L3 trampoline (`mmove` / `_monster_turn` as generators) stays
deliberately deferred (PLAN-MHITM-PURE.md §6).

**Housekeeping (every wave):**
- keep this file to these 5 sections; §2 carries the CURRENT wave (and
  at most the previous one) -- per-wave history goes to CHANGES.md;
- keep every PLAN status header and `done/README.md`'s tables in sync
  in the same commit; the per-wave definition of done is
  ARCHITECTURE.md's "Definition of done for a wave";
- `nethack_index/INDEX.md` is regenerated when the wave changed the
  pyhack tree (still open -- see §4's tooling note).