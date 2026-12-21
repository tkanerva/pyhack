# HANDOFF lessons: the level-program block (Waves 156-167)

Archived from HANDOFF.md §4 (Wave 202's compaction -- the waves are DONE;
read CHANGES.md for the per-wave detail).

**Level-program lessons (Waves 156-167 -- for the soko / gehennom rows)**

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
