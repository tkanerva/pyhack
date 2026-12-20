# HANDOFF lessons: the Quest (Waves 168-181, 185, 186) (archived from HANDOFF.md, after Wave 197)

These Quest level-program lesson blocks were compacted out of
HANDOFF.md's §4 now that the Quest is CLOSED (Wave 188 fixed its last
defect; the Waves 185-186 dat audits closed the count / identifier /
pinned-coordinate checks).  They stay here for the record; the waves
they describe are DONE and their own entries in CHANGES.md are
authoritative.

The three blocks are in HANDOFF §4's original order (they were written
in as the waves landed): the Wave-168 Healer lessons, then the
Waves 169-179 + 185-186 block, then the Waves 177-181 block that sat
after the tooling section.  The two Wave-183 branch-stairs notes that
sat among the Quest bullets are NOT Quest lessons and stayed in
HANDOFF §4.

**Wave 168 (the Healer role -- the Quest's first level program) lessons**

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

**The Quest level programs (Waves 169-179) + the dat audits (Waves 185-186) lessons**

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

**The late Quest roles (Waves 177-181) lessons**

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
