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

**Wave 166 (PLAN-SPLEV PHASE 7, §6 ROW 10: the SOKOBAN levels): LANDED.**
The eight hand-ported `dat/soko*.lua` programs (`core/levels/soko11.py`
… `soko42.py`, registered under their dat STEMS `soko1-1` … `soko4-2`
-- the module names drop the hyphen; Python module names may not
contain one):

- every level: the solidfill shell + the MEASURED fragment (origins
  (27,3), (27,3), (31,5), (29,5), (25,5), (27,5), (33,5), (33,5) --
  the PORT's y_maze_max is 20 (the level_frame's (height-1) & ~1;
  C's maze bound is 19), so the xstart = 2 + ((78-2-wid)//2) and the
  ystart = 2 + ((20-2-hei)//2) BOTH compute EVEN -> the odd-bump ->
  ODD), the lit /
  non_diggable / non_passwall area, the boulders, the
  monster-generation exclusion, the trap row (rolling boulder +
  holes; soko4: pits), the random objects (`%` x4 + `=` + `/`);
- soko1-1 / soko1-2: the two giant mimics (the `appear_as` arm is
  the standing Wave-154 skip), the reward doors, the irregular lit
  zoo, and the percent(75/25) reward gate (bag of holding /
  amulet of reflection + the Elbereth engraving + the cursed
  scare-monster scroll on the picked square);
- soko2-x / soko3-x: the up / down stairs + the locked door(s);
- soko4-x: the `hardfloor` flag, the branch levregion at the
  up-stair square, the two scrolls of earth.
  **NO SKIP rows** (the ledger stays 1688 / 426; `achievement=1` is
  the LIVE kwarg -- minend1's shape).
- **The `_rel` lesson struck a THIRD time**: `Selection.rndcoord`
  yields ABSOLUTE points but `des.object(coord=)` ADDS the frame
  back -- convert the pick BACK through `cvt_to_relcoord` (the
  first draft double-added: the reward landed at (70,19); the pin
  caught it, the mutation check confirmed the fix -- the mutation
  FAILS both reward pins).
- Tests: NEW `tests/test_soko.py` -- 75 pins (parametrized over the
  eight levels); 2 mutation checks (the `cvt_to_relcoord` mutation
  FAILS two pins, the non_diggable mutation FAILS one -- both
  unmasked).  The byte-exact probe caught THREE mis-transcribed rows
  (soko1-1 / soko1-2 / soko4-1 -- the Wave-164 bug class).  Suite
  3383 -> **3458 green + 2 skipped**; mypy clean (255 files), flake8
  + black clean.

**Wave 165 (PLAN-SPLEV PHASE 7, §6 ROW 9: knox): LANDED.**  The hand
port of `dat/knox.lua` (`core/levels/knox.py`, registry import):

- the 76x20 fragment (origin **(3,1)** -- the medusa-1 shape: xstart
  = 2 -> EVEN -> the Wave-158 odd-bump -> 3; ystart = 1, MEASURED;
  the byte-exact probe PASSED first try), the whole-fragment
  non_diggable wall, the portal branch levregion + the two teleport
  regions (all FRAGMENT-RELATIVE -- no region_islev), the throne room
  + the three percent(50) gates (the throne variant, the entry secret
  door (47,09), the vault entrance (36,10)), the treasure vault (the
  `treasure_spot` iterate callback: 60 gold piles 600..900 + the 1/4
  spiked-pit / land-mine trap gate), the four corner-tower light
  regions, the irregular lit zoo + the arrival_room chamber + the two
  unlit wall strips, the irregular barracks, the eleven doors, the
  crowd (16 soldiers / lieutenant / stone giant / 4 'D' dragons / 4
  eels), and the twelve corner-room gems.  **NO SKIP rows** (knox
  needs no unported machinery -- the ledger stays 1688 / 426).
- **The `_rel` lesson struck again**: `Selection.iterate` yields
  ABSOLUTE points, C's callback is FRAGMENT-RELATIVE -- convert BACK
  through `cvt_to_relcoord` before the relative des call (the first
  draft double-added the frame; the test caught it, the mutation
  check confirmed the fix).
- Tests: NEW `tests/test_knox.py` -- 18 pins; 2 mutation checks (the
  `_area` frame-conversion mutation FAILS four pins, the
  `cvt_to_relcoord` mutation FAILS two -- both unmasked).  The
  gate-value rng stand-in (`_ForcedRng`) pins the percent / trap
  gates through GATE VALUES (the maker draws interleave).  Suite
  3365 -> **3383 green + 2 skipped**; mypy clean (246 files), flake8
  + black clean.

**Wave 164 (PLAN-SPLEV PHASE 7, §6 ROW 8: the castle): LANDED -- see
CHANGES.md.**
The hand port of `dat/castle.lua` (`core/levels/castle.py`) + the
`core.des.drawbridge` machinery (C: lspo_drawbridge 5729-5773 +
create_drawbridge, dbridge.c 234-283) + the `Tile.drawbridgemask`
field and the `DB_*` constants (rm.h 282-295):

- the drawbridge pair write: the bridge square (DRAWBRIDGE_UP /
  DRAWBRIDGE_DOWN) + the wall square one step in `dir` (a non-diggable
  DBWALL closed, or a D_NODOOR DOOR open), both squares' `horizontal`
  bits, the bridge square's `drawbridgemask` (the DB_* dir bits + the
  DB_LAVA bit on LAVAPOOL); C's `isok` / `IS_WALL` refusals raise
  ValueError with C's text; C's SpLev_Map write is `Des.splev_map`;
- the castle program: the 63x17 fragment (origin **(9,3)** MEASURED
  -- the probe caught a REAL bug: row 0 was 62 wide instead of 63, the
  WRONG-ROW-WIDTH bug class), the two shuffled registers (the
  storeroom classes `[ ) * %` + the court species `L N E H M O R T X
  Z`), the four `place` points + the `rndcoord(1)` pick (WITHOUT
  removing -- C's second argument is 0), the two teleport regions +
  the stair-up levregion (region_islev=1, the excludes converted
  through the frame), the fountain, the eighteen doors, THE
  DRAWBRIDGE, the four storerooms, the wand-of-wishing chest (locked,
  the contents callback + the Elbereth engraving + the cursed
  scare-monster scroll on the pick), the lord's chest, the five trap
  doors, the guards, the four 'D' dragons, the moat crowd, the
  27-monster throne-room court, and the two `des.mazewalk` calls (the
  standing phase-9 gap -- TWO new ledger rows, the `mazewalk` token is
  standing so tokens stay **426**: 1686 -> **1688** rows).

Tests: NEW `tests/test_castle.py` -- 13 pins; 1 mutation check.  Suite
3352 -> 3365 green + 2 skipped.

**Wave 163 (PLAN-SPLEV PHASE 7, §6 ROW 7: the Medusa hall levels,
`medusa-1 … medusa-4`): LANDED.**  Four hand-ported level programs
(one per dat/medusa-*.lua, the same `des` calls in the same order) +
the registry imports, and TWO `core/des.py` lspo_object fixes the row
surfaced:

- the **1-char `id` arm** (C: 3598-3604 / 3625-3631) -- a 1-char id
  IS the class glyph (id STRANGE_OBJECT, class = the glyph); the port
  read it through `find_objtype` before (medusa-2's `des.object("/")`
  wand and medusa-4's fourteen `des.monster("S")` guards needed it;
  the monster arm already had the shape);
- the **`contents` flag arm** (C: 3738-3742 / 3750-3755) -- ANY
  non-nil `contents` (a function OR the Lua's `contents = 0`
  "forces them to be empty") sets the container flag; only a FUNCTION
  is invoked.  The port gated both on callability, so `contents=0`
  statues were never emptied.

The fragments were verified BYTE-EXACT.  Origins: (3,1) for the 75x20
/ 76x20 fragments, (3,0) for the full-height 76x21 -- all MEASURED.
Tests: NEW `tests/test_medusa.py` -- 26 pins.  Suite 3327 -> 3352
green + 2 skipped.

**Wave 162 (PLAN-SPLEV PHASE 7, §6 ROW 6: the Mines' end levels,
`minend-1 … minend-3`): LANDED (commit 43d32bf).**  Three hand-ported
level programs (one per dat/minend-*.lua, the same `des` calls in the
same order) + the registry imports:

- **minend-1** (Mimic of the Mines): solidfill shell + the 75x18
  fragment (origin **(3,3)**, MEASURED -- the hand-derived "(5,3)" was
  wrong: 2 + ((78-2-75)//2) = 2 -> EVEN -> the odd-bump -> 3), the
  shuffled `place[]` mimic-niche block (four disguised mimics + the
  achievement luckstone), the entry chamber's `arrival_room`, unlit
  pockets, seven locked secret doors, the up stair, the whole-fragment
  non_diggable wall, the gnome court.
- **minend-2** (Gnome King's Wine Cellar): the 75x18 fragment, four
  `percent(50)` terrain-gate blocks, the central `teleport_region`
  (`region_islev=1` -- level coordinates, C converts neither corner),
  the fountain + unlit/lit sandwich, the Trespassers engravings, the
  booze cellar, the treasure chamber, six non_diggable runs, the gnome
  court.
- **minend-3** (Catacombs): the 76x17 TABLE-form fragment (`halign`
  "center" / `valign` "bottom"; origin (3,3), MEASURED), two
  non_diggable pockets, the unlit-then-lit sandwich, four closed doors,
  the up stair, forced wallification, the gem / scroll / spellbook
  tails, the M / ettin-mummy / V / Z / e crowd.  **`des.mazewalk` is
  the row's ONE named SKIP** (standing `mazewalk` token, the bigrm-10
  shape; the connectivity tail is incomplete until the phase-9
  corrmaze walker lands).

The fragment literals were verified BYTE-EXACT against the dat files.
Tests: NEW `tests/test_minend.py` -- 16 pins.  Suite 3311 -> 3327
green + 2 skipped.

**Waves 151-161 (PLAN-SPLEV PHASES 2-7: `core/selection.py`,
`core/mapfrag.py`, `core/des.py`, `core/splev.py`, and the `bigrm` /
`tut` / `oracle` / `minetn` level programs): LANDED -- see CHANGES.md's
per-wave entries.**  The level-program templates they left are
`core/levels/bigrm1.py` (fragment shape), `tut1.py` (engraving /
pinned-coordinate shape), `oracle.py` (subroom / contents-callback /
init-free shape), `minetn2.py` (room-stack shape) and `minend1.py`
(solidfill fragment shape); the shop stocking tail lives in
`core/des.py`'s `finalize_level`.  Waves 149 and earlier are in
CHANGES.md too.

**Known gap (NOT a ledger row -- pre-existing, no `needs` token fits):**
`doread`'s generic confused-reader line (C read.c 628-634, "Being
confused, you mispronounce the magic words...") is not printed by
`read_scroll` at all -- for ANY scroll.  Fixing it touches every
existing confused-scroll test's event list; it wants its own small wave
+ a new `needs` token (add it to `KNOWN_NEED_TOKENS` + the pinned
count).

**Now: 3458 green + 2 skipped; mypy clean (255 files); flake8 + black
clean; ledger 1688 rows / 426 tokens.**

## 3. Files to read first (for the next wave)

1. **The next wave is PLAN-SPLEV phase 7, §6 row 11 -- GEHENNOOM
   (`valley of the dead`, `sanctum`, ..., `tower1-3`).**  Read the
   gehennom dat files FIRST, then the templates: `core/levels/castle.py`
   (the drawbridge + the shuffled registers), `knox.py` (the iterate
   callback + the percent gates + the irregular rooms), `soko11.py`
   (the reward-tail / place-selection shape), `medusa1.py` (solidfill
   fragment), `oracle.py` (subroom / contents callback / init-free),
   `minetn2.py` (room stack).  `core/des.py` and `core/splev.py` are
   the machinery every program calls.  NOTE: Gehennom's lava /
   `icedpools`-style flags and the `Inhell` predicates are NOT ported
   (the makemon docstring's named gap) -- check what `core.des` /
   `core.makemon` do with the level flags before promising the row.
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
   either half).  Survey wordings: `named skip` / `dropped|STUB|needs` /
   `unported|deferred|reduces to|dead`.
4. **The mutation-check discipline (§4) applies to every new gate**:
   neuter it, run the keyword, restore, re-run.  Run the WHOLE new
   suite's keyword for the check, and finish with the no-paths
   whole-suite run before declaring the round green.  A masked mutation
   needs a STRENGTHENED pin.  Comments-only marking waves do no mutation
   check.
5. (Historical) The polymorph-adjacent templates of Waves 134-141
   (weight_cap / concealment / dogfood / re-read / gated-delegate
   shapes) were for the now-DONE polymorph queue -- see CHANGES.md if a
   future arm ever needs them.

## 4. Key discoveries (lessons that still bind)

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

**Level-program lessons (Waves 156-165 -- for the soko rows)**

- **MEASURE the fragment origin against the dat file EVERY time.**  A
  hand-derived origin was wrong in both rows (minetn-1's "(39,11)";
  minend-1's "(5,3)" measured (3,3)).  The `lspo_map` 6153-6235 arithmetic
  is C's: the ODD-BUMP applies to the COMPUTED start on BOTH axes
  (tut-2's 14x8 centres at (33,7), not (33,6); minend-1's ystart is 3),
  and the overflow/clamp arm runs AFTER the bump.  When a fragment is
  taller than the maze area, measure -- never derive.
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
- **`place:rndcoord(1)` (ONE argument) does NOT remove** (C's second
  argument is 0); `place:rndcoord(1, 1)` removes (medusa-3/-4).  The
  castle's wishing-chest pick is the no-remove shape.  A bare `Des`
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

**Tooling (this environment)**

- **Never re-issue an identical query** (even after a non-empty result
  you already saw); an empty grep result is a fact -- note the
  port-side source that answers and MOVE ON.  Batch import probes into
  one alternation grep.  Prefer whole-file `filesystem__read_text_file`
  for port-side modules under ~700 lines.
- `mypy_check__run_pytest`: omit `paths` (the runner sandbox root does
  not match the workspace); select with `keyword=` (a SUBSTRING match
  across the whole suite -- a throwaway diagnostic also matches, retire
  it before the final run).  Always finish with the no-paths whole-suite
  run (~15-20 s).  Failure output truncates the TAIL of a long assert:
  collect facts into a small scalar list, `assert not facts,
  str(facts)`, important facts first.  Keyword runs ~2.5 s.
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
- The workspace the tools see is `/Users/topik/llm_workspace` (NOT
  `/home/topi/...`); `simplegit__run_git_status` wants
  `project_root="pyhack"`.  No shell-execution tool: `tools/list_skips.py`
  cannot be run (the validator is `tests/test_skip_markers.py`,
  `keyword=skip_marker`) and `nethack_index/tools/generate_index.py`
  cannot be run (`INDEX.md` is stale).  No delete tool: move strays with
  `filesystem__move_file` to `/Users/topik/llm_workspace/.trash`.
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

## 5. Next steps

**THE NEXT WAVE IS PLAN-SPLEV PHASE 7, §6 ROW 11 -- GEHENNOOM.**

What the soko row leaves for the next round:

- **the module-name rule**: a dat stem with a hyphen (`soko1-1`,
  `medusa-1`) registers under its stem but the MODULE drops the
  hyphen (`soko11.py` / `medusa1.py`) -- the registry key is the
  dat stem, never the module name;
- **the `_rel` lesson, third occurrence**: `Selection.rndcoord`
  yields ABSOLUTE points; `des.object(coord=)` adds the frame back,
  so convert the pick BACK through `cvt_to_relcoord` before the
  call (`soko11.py`'s reward tail; knox's iterate + castle's
  rndcoord before it);
- **the ObjType member names are C's**: `O.SCR_EARTH` (not
  `SCROLL_OF_EARTH`); there is NO `MAGIC_CONTAINER` / `POTION` /
  `SCROLL` member -- the class bands are `objects_defs.ObjClass` +
  `OBJECTS[otyp].oclass` (the `test_soko._of_class` helper); a
  `"bag of holding"` pins through `item.name`;
- **the exclusion rectangles are ABSOLUTE** (C's lspo_exclusion runs
  the corners through get_location -- no region_islev); pin them
  frame-offset, not fragment-relative;
- **the '%' random-object draw is NOT class-gated** (a random object
  of the WHOLE table) -- pin the '=' / '/' draws (class-gated) and
  the counts loosely, never "four potions";
- **the byte-exact probe is load-bearing**: it caught three
  mis-transcribed rows this wave (soko1-1 / soko1-2 / soko4-1) --
  ALWAYS run the probe BEFORE the suite, and let its full fact dump
  (not a `[:6]` slice) name every bad row;
- the soko levels' `sokoban` flag is CARRIED (`Map.flags.sokoban_rules`
  + `Des.sokoban`) but its CONSUMERS (the boulder push rules,
  `In_sokoban`) are phase 8+ -- generation != play (PLAN-SPLEV §6
  row 10's own note); the standing `sokoban` SKIP tokens stay;
- ledger: 1688 rows / 426 tokens (soko added NONE).

Then the Quest (row 12).  The level-program
template is `core/levels/oracle.py` (subroom / contents-callback /
init-free) + `bigrm1.py` (fragment) + `tut1.py` (pinned coordinates) +
`minetn2.py` (room stack) + `medusa1.py` (solidfill fragment) +
`castle.py` (drawbridge + shuffled registers) + `knox.py` (iterate
callback + percent gates + irregular rooms) + `soko11.py` (the
reward tail / place selection): one module per dat/*.lua,
the same `des` calls in the same order, `@register("<name>")`,
Lua->Python notes in the module docstring.  See §4's level-program
lessons.

**After that (PLAN-SPLEV §6 rows 11-13, then phases 8-10):**

- row 11 Gehennom (`valley`, `sanctum`, ..., `tower1-3`); row 12 the
  Quest; row 13 the Planes (out of scope);
- phase 8 the dungeon topology (`World.level_plan` is the scaffold;
  which program for which level);
- phase 9 the fillers and mazes (`mazewalk` / the corrmaze walker).

**Then ARCHITECTURE.md's remaining items:** the endgame surface and
the gods (item 8); one home per C function (item 9: `core/weapon.py`'s
11 stubs whose implementations live in `core/mthrowu.py`; `core/worn.py`'s
16 `<Type>_on` / `<Type>_off` stubs); the ring / `#adjust` / loot-menu
residue (item 10).  The L3 trampoline (`mmove` / `_monster_turn` as
generators) stays deliberately deferred (PLAN-MHITM-PURE.md §6).

The still-open phase-0/4/5/6 gaps a level program can hit (named SKIPs):
the 80x21 `Map` + console viewport (the generators still build 40x20),
lighting, the full trap table; `lspo_trap`'s create_trap parameter set
(1812-1846); `lspo_map`'s in-room placement arm (6181-6188);
`level_init`'s non-mines styles (solidfill / maze / rogue / swamp /
mazegrid -- solidfill is LIVE as of Wave 156; the rest are the
phase-0/phase-9 gaps); `fixup_special`'s level-identity half (no `u.uz`
-- the water / air / medusa / quest / stronghold / baalz /
ransacked-mines arms are phase 8); `flip_level`'s `extras` half
(`#wizfliplevel` only) and its rolling-boulder launch / conjoined-pit
trap arms; the phase-5 monster arms (`create_monster` cannot honour
mk_roamer / mk_mplayer / christen_monst / appear_as / minvis / mfrozen /
the vampshifter newcham / In_mines re-roll) and object arms (oname /
achievement / begin_burn / bury_an_obj), plus the Medusa statue case
(no `u.uz`); and `mineralize` (mklev.c 1554 row).

**Housekeeping (every wave):**

- keep this file to these 5 sections; §2 carries the CURRENT wave (and
  at most the previous one) -- per-wave history goes to CHANGES.md;
- keep every PLAN status header and `done/README.md`'s tables in sync
  in the same commit; the per-wave definition of done is
  ARCHITECTURE.md's "Definition of done for a wave";
- `nethack_index/INDEX.md` is regenerated when the wave changed the
  pyhack tree (still open -- see §4's tooling note).
