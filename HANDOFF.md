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


**Wave 212 (THE REACHABLE RIDE + THE tele_restrict GATES): LANDED,
UNVERIFIED -- the pytest tool was DOWN this session.**  `#ride` now has
its UI binding: `ui/prompts.py`'s `#ride` DIRECTION question answers
with a `RideCommand` (the `#kick` spelling), `ui/console.py`'s
`#ride<dir>` and the web `EXTCMD` list reach it; `core.monmove.mmove`'s
tengu arm and `core.minion.demon_talk`'s "Good hunting" arm now call
`core.teleport.tele_restrict` (the gate's line rides the events);
`core.polymorph.newcham` calls `core.steed.poly_steed` when the
polymorphed monster is the hero's steed (C: mon.c 5527-5528).  Ledger:
4 rows CLOSED (monmove's docstring + code rows, minion's docstring row,
the stale core/teleport.py tele_restrict docstring row) -> 1838 ->
**1834 rows**, 430 tokens (no token moved).
`tests/test_steed.py` / `test_console.py` / `test_web.py` gained the
pins.  mypy / flake8 / black clean.  **THE SUITE HAS NOT BEEN RUN**:
`mypy_check__run_pytest` answered "XPC connection error: Connection
invalid ... container system start" on every call (both project_root
forms, with and without paths/keyword) -- RUN IT FIRST next session
(`mypy_check__run_pytest` with no paths) and fix anything it finds.

**Wave 211 (THE COORDINATE PROMPT -- `core/getpos.py`, the getpos.c
port): LANDED; the `getpos` token STILL STANDS (the prompt loop and the
six `needs getpos` caller rows).**  `core/getpos.py` (new): the data
model and the pure half -- the six `GLOC_*` classes + `GLOC_DESCR` /
`GLOC_FILTERTXT`, the three `GFILTER_*` filters, the five `GPCOORDS_*`
codes, the four look modes, the default key bindings (`PICK_KEYS` /
`GLOC_KEYS` / the `GETPOS_*_KEY` set), `xytodir` / `directionname`
(cmd.c 3855 / 4321), `dxdy_to_dist_descr`, `coord_desc`,
`truncate_to_map`, `cmp_coord_distu`, `gloc_filter_classify_glyph` +
the `gloc_filter_*` flood fill, `known_vibrating_square_at`,
`gather_locs_interesting` / `gather_locs`, `mapxy_valid`,
`getpos_getvalids_selection`, `getpos_sethilite` /
`getpos_toggle_hilite_state` and `getpos_refresh`.  `core/types.py`
gained `GetposState` (`World.getpos_state`); `core/glyph.py` gained
`glyph_to_cmap`, `glyph_is_monster` + the `GLYPH_MONSTER` sentinel and
the ten `is_cmap_*` predicates (sym.h 98-108, `MAXTCHARS` = 25);
`core/display.py` gained `glyph_at` (display.c 2519-2523).
Ledger: 5 rows opened (the prompt loop, 2 `menu`, 2 `map-display`) ->
1833 -> **1838 rows**, 430 tokens (no new token).
`tests/test_getpos.py`: 31 pins; 4 mutations, all CAUGHT.
**Suite: 4538 green + 64 skipped.**  mypy / flake8 / black clean.
NOW: group 4's file home is CLOSED; the queue head is the coordinate
question ITSELF (the prompt loop in `ui/prompts.py` + the six
`needs getpos` caller rows).

**Wave 210 (the status line -- `core/botl.py`) is in CHANGES.md
(Wave 210); group 3 is COMPLETE (Wave 210).**

**Waves 208-209 (the role system, the starting kit) are archived to
`done/HANDOFF-status-208-209.md`; their CHANGES.md entries stand.**

**(Waves 204-208 -- the hero teleport, the attribute system, the
exercise call sites, the role system -- are archived to
`done/HANDOFF-status-204-208.md`; their CHANGES.md entries stand.)**

**Wave 203 (the ball & chain -- `core/ball.py`) LANDED** (its status block archived to `done/HANDOFF-status-198-199.md`; the CHANGES.md entry and the §5 follow-ups stand).

**(Waves 198-199 -- `core/mcastu.py` and `core/were.py` -- are archived to
`done/HANDOFF-status-198-199.md`; their CHANGES.md entries stand.)**

**Waves 149-198 (PLAN-SPLEV phases 1-9 + the Quest's 65 programs and
their audits + the per-dungeon fillers + Vlad's Tower + the wizard
tower + the invocation level's vibrating square (195) +
`fixup_special`'s identity chain (196) + the medusa leaderboard
statues (197) + the monster spellcasting port (198)):** see
CHANGES.md's per-wave entries; the level-program templates they left
are in §3's file list.

## 3. Files to read first (for the next wave)

1. **THE QUEST IS CLOSED (Wave 188 fixed its last defect); §6 row 11
   (Gehennom) IS COMPLETE (Wave 194, 14 of 14); `fixup_special`'s
   level-identity chain is LIVE and three of its six arms have landed
   (Wave 196: the stronghold graveyard, the baalz arm, the Mine Town
   `has_town`; Wave 197: the medusa level's scoreboard statues --
   `core.topten.py` + `mkobj.mk_tt_object` + `core.splev._medusa_statues`).
   THREE identity arms keep their SKIP rows: the ransacked Mines'
   `stolen_booty` (token `towns`), the quest cleric's graveyard flag
   (token `roles`), the water / air level's `setup_waterlevel` (token
   `sanctum-endgame`).**  PLAN-SPLEV phase 9 is COMPLETE (Wave 187);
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
      LAST THREE identity arms (the ransacked Mines' `stolen_booty` --
      the orc gang / `migr_booty_item` migration, token `towns`; the
      quest cleric's graveyard flag -- needs a role selection, token
      `roles`; the water / air level's `setup_waterlevel` -- token
      `sanctum-endgame`), the makemaz protofile registry, makemaz's
      production caller, `mkinvokearea`, or the phase-10 leftovers.

   Read first for (a): ARCHITECTURE.md 742-955 (the queue), and
   `core/priest.py` (`do_pray` / `do_offer`'s refusals; the STANDING
   `pray-system` token), `core/worn.py` / `core/weapon.py` (the stub
   lists in their docstrings), `core/rings.py` +
   `done/README.md`'s PLAN-RING row.  Read first for (d):
   `core/splev.py`'s `fixup_special` (the identity chain + the three
   remaining SKIP rows), `core/splev.py`'s `_medusa_statues` (the
   Wave-197 arm's shape), `core/topten.py`, `core/mkmaze.py`
   (`baalz_fixup` / `create_maze` / `makemaz` /
   `pick_vibrasquare_location`), `core/dungeon.py`'s predicates, and
   C's `mkmaze.c` 694-696 (`stolen_booty`, 798-870), `mklev.c`
   2413-2501 (`mkinvokearea`).  The SURVEYED standing skips that may
   surface: the `name=` personal object names (the standing `objname`
   token -- Wave 197 added a row for it at `topten.tt_oname`'s
   `oname` line), the `appear_as` arm (the standing mimic skip,
   des.py), the `christen_monst` monster `name=` arm (the standing
   mon-nam skip, des.py), and the makemaz protofile registry
   (`mkmaze.c 1129-1195 -- needs proto-registry`).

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

**Wave 212 (the reachable ride + the tele_restrict gates) lessons**

- **`mypy_check__run_pytest` can be DOWN for a whole session**: every
  call answered `Error: interrupted: "XPC connection error: Connection
  invalid" ... container system start` (an Apple-container problem, not
  the repo's).  The other tools (mypy, flake8, black, the Monty sandbox)
  worked.  What to do: keep working carefully, mypy + flake8 + black
  after every edit (they catch the name / signature / syntax classes),
  write the tests anyway, record the outage in §2 and §5, and HAVE THE
  NEXT SESSION RUN THE SUITE FIRST.
- **The ledger count can be re-derived without pytest**: read every
  `core/**/*.py` + `ui/**/*.py` + `main.py` with the Monty sandbox's
  `read_text`, apply `tools/list_skips.py`'s `MAYBE_RE` THEN its
  `MARKER_RE` (a `- SKIP:` bullet line is NOT a ledger row -- MAYBE_RE
  requires the line to START with `SKIP:`/`# SKIP:`), and count rows and
  tokens.  `list_files(dir)` is one level -> walk `core/levels` too.
  The pin to update is `tests/test_skip_markers.py`'s `assert
  len(skips) == N and len(tokens) == M` (and the `facts` string).
- **`ui/prompts.ask()` is the shared home for `#`-extended questions**:
  a new extended command (like `#ride`) goes in `prompts.ask` (returns
  the Question), `_direction_answer` (builds the Command), the console's
  `read_command` (`raw[:5] == "#name"` + `_ask`), `web/server.command_for_key`
  (returns None, with a comment) and `ui/web/game.js`'s `EXTCMD` array.
- **A steed hook in `newcham` is guarded by
  `you(world.hero).usteed == mon.id`** (`usteed` is an id, not a Monster)
  and sits AFTER the turn-into message (C prints 5481 then calls
  poly_steed at 5528) and BEFORE the `show_msg` short-circuit.
- **C's `tele_restrict` is a bool + a line**, so the port's gate is a
  `(restricted, events)` tuple: add its events, then skip the arm when
  restricted -- do not fold it into the `and` chain of the `if`
  (a short-circuit would drop the message).

**The Wave 211 lesson block is archived to `done/HANDOFF-lessons-211.md`** (Wave 212's compaction).

**The Wave 210 lesson block is archived to `done/HANDOFF-lessons-210.md`** (Wave 211's compaction).

**The Waves 208-209 lesson blocks are archived to
`done/HANDOFF-lessons-208-209.md`** -- the waves are DONE; read
CHANGES.md for the per-wave detail.

**Wave 203 (the ball & chain: core/ball.py + the punishment wiring)
lessons**

- **A module function whose name IS a `You` field trips the
  bare-access scanner** (`bc_order` is `You.bc_order` AND
  `core.ball.bc_order`): the scanner flags any `.bc_order` attribute
  not on a `you(...)` call, so a test must import the function under a
  local alias (`from core.ball import bc_order as pile_order`) and
  never call it as `ball.bc_order(w)`.
- **`dist2` / `distmin` take Pos tuples** -- `dist2((x, y), ballpos)`,
  never the four-int C shape.
- **C's `remove_object` leaves ox/oy readable after the unlink**; the
  port's where-state IS `Item.pos`, so `_remove_object()` RETURNS the
  old position (set_bc / move_bc / drop_ball read it back).
- **`bc_order`'s pile walk is newest-first**: C's level.objects[x][y] is
  a LIFO chain, the port's `World.items` is insertion-ordered, so the
  walk is `reversed(list(world.items.values()))` -- the same convention
  `core.display.object_at` reads the other way.
- **`inv_weight` is `weight - weight_cap`**: an encumbrance pin needs
  the pack ABOVE the cap (`2 * weight_cap` -> near_capacity 3), not at it.
- **drag_ball's first gate is the CHAIN's distance** (`dist2(dest,
  chain) <= 2` = "nothing moved"): a pin for the chain-only or the drag
  branch must offset the chain first, else every step takes the no-move
  arm (control 0, and the encumbrance refusal never fires).
- **`drop_ball`'s fallback wants `u.dx` / `u.dy`** (the hero's last move
  direction -- no port state): they are parameters; at (0, 0) the hero
  stays put rather than being moved onto the ball's square.

**Wave 202 (the riding system: core/steed.py + the #ride command)
lessons**

- **`u.usteed` is an id, and the steed IS a `World.actors` entry parked
  on the hero's square** (C removes the steed from `level.monsters` but
  keeps it in fmon).  Two consequences: `core.step`'s monster loop must
  skip it (mon.c 273-275), and every C `m_at(u.ux, u.uy)` test must
  filter the hero AND the steed out of `world.monster_at`.
- **`h = you(hero)` is NOT accepted by the bare-access scanner** (its
  alias detector looks for a NAME right before `you`, not `=`): write
  `you(hero).field` at every read (the hunger.py idiom).  And `mypy`
  will not narrow `you(hero).skills is not None` across two calls --
  bind `skills = you(hero).skills` first.
- **`landing_spot`'s `distance` is `dist2`** (C's `distu` == dist2):
  orthogonal is 1, diagonal is 2, so C's `distance == min_distance`
  tie-break only fires between orthogonals -- an all-zero
  `rn2(viable)` stream ends on S (6,5), not the last of the eight.
- **A masked mutation needs a stronger pin**: dropping `mlet in STEEDS`
  SURVIVED the first `can_saddle` pin (kobold is rejected by
  `humanoid`, giant ant by the size term); the pin that catches it is a
  big solid non-humanoid non-steed (giant spider, long worm).
- **C's `landing_spot` NODIAG gate is dead code** (`(j % 1) != 0` is
  always false); the port keeps the shape with a comment.
- **The port's rng adapters call `rng.randint(0, n - 1)`**, so a test
  stand-in needs `randint(a, b)` (not `rn2`); a queued v answers
  `rn2(n)` as v and `rnd(n)` as v + 1 (the worm `_Rng` shape, plus
  `randint`).
- **`_helpless(mon)` is `is_asleep(mon) or mon.stuck > 0`** (the
  mcanmove stand-in; C's mfrozen half stays the `frozen` token).
- **A dismount's landing_spot consumes rng draws BEFORE the damage
  roll** -- a dismount pin must not expect the first queued answer to
  be the losehp die (assert the range, or count the draws).

**Wave 200 (the minion system: core/minion.py + the mhitu summonmu arm)
lessons**

- **A ledger row written in BOTH the docstring list and a `# SKIP:`
  code comment DOUBLE-COUNTS** (the scanner counts occurrences, not
  spans).  List each row once (the module docstring) and write
  `# (ledger row) ...` at the code site.
- **`PM_NAMES` is case-sensitive and not always the obvious
  spelling** ("Angel", "Archon", "Juiblex", "Wizard of Yendor" are
  capitalised; "guard" / "air elemental" are not).  A wrong
  `PM_NAMES.index` raises at IMPORT time -- `core.types` is imported
  by conftest, so the whole suite dies.  `core.mondata._pm(name)` is
  the local anchor helper.
- **`makemon`'s `byyou` is `pos == hero.pos`**: passing the hero's
  square IS C's "near the hero" (enexto's ring walk), so the summon
  tests need a real map (a bare fixture world has no goodpos squares)
  and a seeded `Rng`, not a `SeqRng`.
- **`_ThenRng(rng, first)` (first draw forced, the rest seeded)** is
  the cheap way to pin a gate on top of a full makemon draw stream.
- **An Item's coarse `otype` is `core.types.ObjectType`** (the fine
  enum is `core.objects.ObjType`); `ObjClass.COIN` is the coin class.
- **A new Monster field must be filed in the frozen MONSTER_FIELDS
  list of `tests/test_monster_shape.py`** (the emin / isminion pair
  landed there).

**The Waves 196-198 lesson blocks are archived to `done/HANDOFF-lessons-196-198.md`** (Wave 211's compaction).

**Waves 187-195 (the fillers / Val-strt / Vlad's Tower / fakewiz /
wizard tower / orcus-asmodeus / baalz / juiblex / the vibrating
square) lessons: archived to `done/HANDOFF-lessons-187-195.md`**
(Wave 197's compaction: the waves are DONE -- read CHANGES.md for
the per-wave detail).

**The Quest's level-program lessons (Waves 168-181, 185, 186):
archived to `done/HANDOFF-lessons-quest.md`** (the Quest IS
CLOSED -- Wave 188 fixed its last defect -- read CHANGES.md for
the per-wave detail).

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

**The level-program lessons (Waves 156-167): archived to
`done/HANDOFF-lessons-levels-156-167.md`** (Wave 202's compaction --
the waves are DONE; read CHANGES.md for the per-wave detail).

**Branch-stairs lessons (Wave 183)**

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

**Tooling notes (this environment, Waves 156-202) are archived to
`done/HANDOFF-tooling.md`** -- READ IT before your first tool call:
it is the field guide to the sandbox (the edit_file all-or-nothing
rule, the pytest lag, the list_files non-recursion, the truncation
limits, the mutation-check traps).

- **Wave 203 note: never regex-rewrite a CALL's arguments** -- a
  pattern like `\(X\[0\], X\[1\]\)` also eats the parentheses of a
  real call (`chain_in_middle(oldchain[0], oldchain[1])` became
  `chain_in_middleoldchain`); mypy caught it, but the structural
  fixes belong in edit_file.
- **Wave 203 note: `filesystem__edit_file`'s `dryRun: true`** shows the
  exact diff before anything is written -- use it when an edit's
  oldText is a big block.

**THE GROUPS 3-8 QUEUE (Wave 200; the user's directive: work the
PLAN-SKELETON groups 3-8 to C parity).**  Group 8's missing module
(Wave 198: `core/mcastu.py`), group 6's `core/were.py` (Wave 199),
group 7's `core/minion.py` (Wave 200), group 6's `core/worm.py`
(Wave 201), group 7's `core/steed.py` (Wave 202), group 5's
`core/ball.py` (Wave 203) and group 4's hero teleport half (Wave 204:
`core/teleport.py`) are DONE; the rest of the group-by-group
PLAN-SKELETON gap list, cheapest-first:

1. **Group 3 -- `core/attrib.py` DONE (Wave 205); the 26 `exercise`
   call-site rows DONE (Wave 206 lock / ball / steed / throw / zap +
   Wave 207 kick; the `exercise` token retired); `core/role.py` DONE
   (Wave 208: the role.c port -- the role / race / gender / align
   tables, the validators and parsers, the ok_* / pick_* / rand*
   choosers, the filter bookkeeping, the selection prompt text,
   plnamesuffix / role_init / hero_gods / Hello / Goodbye and the
   Role_if / Race_if macros); `core/u_init.py` DONE (Wave 209: the 13
   role trobj tables + INV_SUBS + the 13 skill tables, the 16
   inventory functions, `u_init_inventory_attrs` /
   `u_init_skills_discoveries`, `You.umoney0` / `You.uroleplay` /
   `World.u_init`) and `attrib`'s `init_attr` trio DONE (Wave 209).
   NEXT: `core/botl.py` (botl.c, 77 fn): the status-line data model.**  `core/botl.py` DONE
   (Wave 210: the field / condition tables, the rank / percentage /
   condition-name helpers, `botl_score`, `describe_level`,
   `do_statusline1` / `do_statusline2` -- now painted by
   `ui/console.py`; the windowport / hilite half is 13 ledger rows).
   **GROUP 3 IS COMPLETE.**
2. **Group 4's file home is CLOSED (Wave 211: `core/getpos.py`, the
   getpos.c DATA MODEL + the pure half) -- THE QUEUE HEAD IS NOW THE
   COORDINATE QUESTION ITSELF**: the prompt loop (getpos.c 770-1167,
   the `needs getpos` row in core/getpos.py) as a third `want` in
   `ui/prompts.py` beside ITEM / DIRECTION / THROW, plus the six
   `needs getpos` caller rows (core/scrolls.py's blessed explosion
   centre + stinking cloud, core/teleport.py's scrolltele +
   level_tele).  When the LAST `needs getpos` row closes the token
   retires: add it to `LANDED_SYSTEMS` AND drop it from
   `KNOWN_NEED_TOKENS` in the SAME commit.
3. **The deferred mcastu arms** (core/mcastu.py's own ledger rows):
   `mcast_insects` (`needs monster-spawn`), `mcast_weaken_you`
   (`needs attrib`), `mcast_disappear` / the message arms (`needs
   invisibility`), `mcast_summon_mons` (`needs summoning` -- NOTE:
   `nasty` (wizard.c 591+) is the unported half; `msummon` now
   exists), `mcast_paralyze` (`needs movement-multipliers`), the
   `aggravate` / `rndcurse` arms, and the `flashburn` /
   `destroy_items` / `mon_spell_hits_spot` tails (`needs
   item-destruction`).

**Wave 204 left these hero-teleport follow-ups** (cheap; the hero
teleport machinery now exists):

- **`tele_restrict` now EXISTS** (`core.teleport.tele_restrict` +
  `noteleport_level`, reading `Map.flags.noteleport`): the standing
  `needs noteleport` rows whose gate is exactly this function are now
  closable -- `monmove.py`'s tengu arm (monmove.c 1843-1844), and
  `minion.py`'s tele_restrict gate (minion.c 304-305).  The unicorn
  NOTONL arms and the stasis-field rows stay.
- **`trap->teledest` / `trap->once`**: the port's Trap carries neither
  -- `tele_trap` / `mtele_trap`'s fixed-destination and once-only
  vault arms are ledger rows (`teleport-traps` / `vaults`).  Adding
  the two fields (des's `lspo_trap` teledest param set) closes four
  rows at once.
- **`mlevel_tele_trap` (the monster level teleport, `migration`)** --
  the monster arm of `_level_teleporter_effect` / `_magic_portal_effect`
  waits on `migrate_to_level`.
- **`level_tele`'s heaven arms** (newlev < 0: the death / escape /
  lifesaving ladder) and its destination fixups (medusa find_hell,
  the Quest clamp, the uninvoked-Sanctum clamp, `get_level`) --
  ledger rows (`lifesaving` / `quests` / `sanctum-endgame`).
- **`dotele`'s spell arm** (C's `castit` -> `spelleffects(
  SPE_TELEPORT_AWAY)`; the new `spells` token) and its y/n prompts
  (`getobj-prompt`).
- **`teleds`'s remaining arms**: switch_terrain (`hero-terrain`),
  fill_pit (`boulders`), the vault guard (`vaults`), nomul(0)
  (`movement-multipliers`), swallowing / mimichide (`swallow` /
  `hiding`), update_player_regions (`region`).
- **`teleport_pet`'s leash arm** -- needs a `Monster.mleashed` field
  (the `leash` token); `u_teleport_mon`'s stasis gate (`noteleport`)
  and engulfing arm (`swallow`).
- **the `in_out_region` gates** of `teleok` / `drop_ball`: the
  `region` token.
- **`rules.teleport_to_floor` is now a misnomer** (it dispatches to
  `tele()` / `u_teleport_mon`): a rename (and its two callers'
  docstrings) is a cheap cleanup.

**Wave 203 left these ball & chain follow-ups** (cheap; the ball-chain
machinery now exists):

- the `needs punishment-ball` rows: `punish`'s `reuse_ball` arm
  (read.c 3023-3024 / 3043's dropy -- no caller passes a ball yet) and
  the `u.uswallow` deferral (read.c 3057);
- the `needs utrap-type` row: `seffect_remove_curse`'s buried-ball
  clasp tail (read.c 1601-1604, `buried_ball_to_freedom`);
- the `ball-chain` row still standing: litroom's Punished arms
  (read.c 2578-2617 -- the two `move_bc` calls are now available;
  the rogue-level loop / Sunsword spot-light half is the other half);
- `drop_ball`'s trap arms (ball.c 900-931) and the jerk-back hit
  (794-829, `needs hmon` / `region`): the `hmon(victim, uball,
  HMON_DRAGGED, dieroll)` call needs the extra-argument `hmon` the
  port's `uhitm` does not expose;
- `drag_ball`'s `cause_delay` `nomul(-2)` (hack.c 2984-2987) and the
  "cannot drag" `nomul(0)` (ball.c 784-785): both wait on the
  `movement-multipliers` token;
- `ballfall` / `drag_down` / `drop_ball`'s `Maybe_Half_Phys` and
  `drag_down`'s two `exercise(A_STR, FALSE)` calls: the `half-damage`
  and `exercise` tokens (the exercise half lands with group 3's
  `core/attrib.py`);
- the swallowed / hiding arms of `placebc_core`, `unplacebc_core`,
  `set_bc` and `move_bc` (`needs swallow` / `needs hiding`);
- `drop_ball`'s `spoteffects(TRUE)` and `in_out_region` gates (the
  `spot-effects` / `region` tokens) and the `drop_ball` caller in
  `dothrow.c 1896` (throwing the ball -- the throw wave's hook);
- `drag_down` / `ballfall`'s C callers are the FALLING arms of do.c's
  `goto_level` (1787-1817): the port's `goto_level` still prints only
  the plain "You descend the stairs." line, so both functions are
  pinned but not yet called from the stairs path;
- the hero-teleport half of `teleport.c` (group 4's next item) will
  want `drag_ball` + `unplacebc`/`placebc` (teleport.c 467-528).

**Wave 202 left these steed follow-ups** (cheap; the `needs steed`
ledger rows are now UNBLOCKED -- the state exists):

- the 19 `needs steed` rows (they stayed open: this wave wired only the
  two hooks C's core path has): `core.dogmove`'s four (`dogmove.c`
  497-498 / 966-967 / 1018-1023, `steal.c` 828-833); `core.monmove`'s
  three (`mon.c` 2036-2037 can_carry's steed arm x2, `mon.c` 1148-1153
  mcalcmove's gallop -- needs the hero's `ugallop`, so mcalcmove would
  take a world / hero argument); `core.zap`'s `zap.c` 4973-4975 (the
  steed takes the beam); `core.traps`' `trap.c` 2462-2479; `core.tame`'s
  `read.c` 1701; `core.throw`'s `dothrow.c` 1592-1596; `core.scrolls`'
  `read.c` 1581-1597 x2 + `detect.c` 351-400; `core.uhitm`'s joust
  (2097-2129) + the two engulf arms; `core.mhitm`'s `mhitm.c` 520-523;
  `core.shk`'s `shk.c` 4982; `core.kick`'s `dokick.c` 1273-1280 x3
  (`kick_steed` is live; the "Kick your steed?" y/n prompt needs a
  confirm parameter on `dokick` / the KickCommand).
- the `#ride` UI binding: `ui/console.py` + `ui/prompts.py` (a
  DIRECTION question -> `RideCommand(dx, dy)`), the C key is `#ride`
  (cmd.c 1840).
- `poly_steed`'s C caller: mon.c 5527-5528 (newcham's steed arm);
  `dismount_steed(DISMOUNT_GENERIC)` at mon.c 2805-2806 (the steed
  dies); `dismount_steed(DISMOUNT_POLY)` at dogmove.c 1489-1490.
- `dismount_steed(DISMOUNT_KNOCKED)`'s `knock_dir` (the knockback
  direction is a parameter today; joust / knockback is unported).
- `steed_vs_stealth` is a STUB (the `prop-system` row); the stealth
  messages after mount / dismount therefore cannot fire yet.

**Wave 201 left these worm follow-ups** (cheap, in the module's or the
caller's own ledger rows):

- **the `gn.notonhead` / `gb.bhitpos` rows are still standing**
  (`monmove.c 1794-1795 / 2097-2098 / 2111-2112` -- `needs worms`,
  now really `needs bhitpos`): a hit on a worm's TAIL square attacks
  the worm's head stats until the not-on-head state lands
  (`mhitm.c 603`, `mhitm.c 246-251`, `mhitm.c 246-251`'s tail
  re-place).
- **`cutworm`'s callers are still named skips**: `uhitm.c 642`
  (`hmon`'s slice-or-chop) and `dothrow.c 2265` (the thrown axe).
  `core.worm.cutworm` is live and tested but nobody calls it yet.
- **`wormhitu` is wired only for the ADJACENT head**
  (`core.step._monster_turn`'s `distmin == 1` head, C's PHASE FOUR);
  C's "the head is far but a tail segment is next to the hero" case
  needs the `status != MMOVE_DONE` gate the port's step does not
  model yet.
- **`makemon.c 1386-1390`'s mklev sleep arm is partial**: only the
  ndemon disjunct is ported; C's PM_WUMPUS / PM_LONG_WORM /
  PM_GIANT_EEL disjuncts and the `!u.uhave.amulet` gate are not (the
  `_class_fixups` comment says so).  Adding those draws shifts the
  Quest level pins -- re-ground them in the same wave.
- **`detect_wsegs` is a STUB** (`map-display`): the port's display has
  no `show_glyph` / detection-glyph API yet; `save_worm` / `rest_worm`
  (`save-format`) wait for the per-level round trip.

**Wave 200 left three next-step hooks in the minion system itself**
(cheap follow-ups, in the module's own ledger rows): `demon_talk`'s
C caller is monmove.c's dochug 802-825 (the demonic-blackmail arm --
the port's `core.step._monster_turn` has no MS_BRIBE arm yet);
`summon_minion`'s callers are pray.c's (group 15);
`gain_guardian_angel`'s is do.c 2059 (the Astral entry).  And
`makemon.c 1414-1428`'s default-emin arm (an angel / cleric created
without MM_EMIN becomes a minion) is still unported (a ledger row to
open when makemon.c is next swept).

**PLAN-SPLEV PHASE 9 IS COMPLETE (Wave 187); THE QUEST IS CLOSED (Wave
188); §6 ROW 11 (GEHENNOM) IS COMPLETE -- 14 OF 14 (Waves 167, 189-194:
`valley` + `sanctum` (167), `tower1` / `tower2` / `tower3` (189),
`fakewiz1` / `fakewiz2` (190), `wizard1` / `wizard2` / `wizard3`
(191), `orcus` / `asmodeus` (192), `baalz` (193), `juiblex` (194)).
Row 12 (the Quest) is COMPLETE and VERIFIED (landed Waves 168-181,
audited in Waves 185-186, its last defect fixed in Wave 188).
`level_init`'s styles: solidfill / mines / mazegrid / maze / swamp are
LIVE; only `rogue` (and `none`) stay named phase-0 gaps.

**Waves 196-197 landed `fixup_special`'s level-identity chain**: the
predicates (`core.dungeon.on_special_proto` + `is_medusa_level` /
`is_stronghold` / `is_baal_level`), the `gb.bughack` box
(`core.splev.BUGHACK`, read by `wall_cleanup` / `fix_wall_spines`),
`core.mkmaze.baalz_fixup`, the stronghold graveyard flag, the Mine Town
`has_town`, and (Wave 197) the medusa level's scoreboard statues
(`core.topten.py`'s `classmon` / `get_rnd_toptenentry` / `tt_oname` +
`World.toptens` + `core.mkobj.mk_tt_object` +
`core.splev._medusa_statues`; the `leaderboard` token retired).
What is STILL a named skip in `fixup_special`: the water / air level's
`setup_waterlevel` (`sanctum-endgame`), the quest cleric's graveyard
flag (`roles` -- needs a role selection), the ransacked Mines'
`stolen_booty` (`towns` -- the orc gang names, migr_booty_item's
migration, the orc captain + shiny_orc_stuff), and the
`place_lregion` / `place_branch` machinery of the LR_BRANCH /
LR_PORTAL / LR_UPSTAIR / LR_DOWNSTAIR arms (phase 8's branch stairs).

**THE NEXT WAVE IS NOT A CHOICE ANY MORE:** the user's Wave-200
directive made the PLAN-SKELETON groups 3-8 queue (§3's list
above) the work order.  The older candidates -- ARCHITECTURE.md
items 8-10 (the endgame surface + the gods; one home per C
function; the ring / `#adjust` / loot-menu residue), a Quest /
Gehennom fidelity sweep, the phase-10 leftovers (the makemaz
CALLER, the Planes) -- stay parked until the groups 3-8 queue is
empty.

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
`fixup_special`'s last three identity arms (Wave 196 landed the
stronghold / baalz / Mine Town arms and Wave 197 the medusa statues;
the water / air, quest-cleric and ransacked arms keep their SKIP
rows); `flip_level`'s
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
  pyhack tree (still open -- see §4's tooling note);
- this file is ~820 lines: Wave 197 archived the Waves 187-195 lesson
  blocks to `done/HANDOFF-lessons-187-195.md`; Wave 201's compaction
  archived the Quest's (Waves 168-181, 185, 186) to
  `done/HANDOFF-lessons-quest.md`; Wave 202's archived the Waves
  156-167 level-program block to
  `done/HANDOFF-lessons-levels-156-167.md`; Wave 203's archived the
  TOOLING block to `done/HANDOFF-tooling.md` (read it first); Wave
  209's compaction archived the Waves 204-208 status blocks to
  `done/HANDOFF-status-204-208.md` and their lesson blocks to
  `done/HANDOFF-lessons-204-207.md`; Wave 211's archived the Wave
  210 lessons to `done/HANDOFF-lessons-210.md` and the Waves
  196-198 lessons to `done/HANDOFF-lessons-196-198.md`; Wave 212's
  compaction archived the Wave 211 lessons to
  `done/HANDOFF-lessons-211.md`.
## 5. Next session -- start here

0. **RUN THE SUITE FIRST.**  Wave 212 landed WITHOUT a test run: the
   `mypy_check__run_pytest` tool was down for the whole session ("XPC
   connection error: Connection invalid ... container system start").
   Call it with no paths (`project_root="pyhack"`) before anything
   else.  If a Wave-212 assert fails, suspect the Wave-212 code:
   `ui/prompts.py`'s `#ride` rows (`ask` / `_direction_answer`), the
   console's `#ride` parse, `core/monmove.mmove`'s tengu gate,
   `core.minion.demon_talk`'s gate, `core.polymorph.newcham`'s steed
   arm, and the ledger pin in `tests/test_skip_markers.py` (now 1834
   rows / 430 tokens).
1. **Read first:** `done/HANDOFF-tooling.md` (the field guide), this
   file's §4 "Wave 212" lessons, and the queue in §3 ("THE GROUPS 3-8
   QUEUE").  Group 3 is COMPLETE; group 4's file home is CLOSED (Wave
   211: `core/getpos.py`); the head of the queue is the coordinate
   question ITSELF.  (Wave 212 closed two group-4/7 follow-ups: the
   `#ride` UI binding and the `tele_restrict` gates.)
2. **The wave to do: the coordinate question.**  `getpos`'s cursor
   loop as a third `want` in `ui/prompts.py` beside ITEM / DIRECTION /
   THROW, then the six `needs getpos` caller rows.
   - `core/getpos.py` already holds the whole data model the loop
     needs: `PICK_KEYS` + the `LOOK_*` modes, `GLOC_KEYS` (the twelve
     `m/M o/O d/D x/X a/A z/Z` keys), the `GETPOS_*_KEY` defaults,
     `MOVE_KEYS`, `truncate_to_map`, `gather_locs` /
     `gather_locs_interesting`, `mapxy_valid`,
     `getpos_toggle_hilite_state` / `getpos_refresh`, `coord_desc` /
     `dxdy_to_dist_descr`, `GLOC_DESCR` / `GLOC_FILTERTXT`,
     `GetposState` (the cursor square `getposx` / `getposy`).
   - C's loop is `getpos.c 770-1167`: ESC -> `result = -1`; the four
     pick keys (`PICK_KEYS` index -> `LOOK_TRADITIONAL` .. `VERBOSE`);
     a walk move -> `truncate_to_map`; run / rush (`8 * u.dx` or the
     moveskip walk); `?` help + redraw; `$` showvalid; `#`
     autodescribe; `"` limitview (cycle `GFILTER_*`, clear the cached
     gather lists); `!` menu; `*` moveskip; `@` self; the twelve
     `mMoOdDxX` next/previous keys (`gather_locs` + the per-class
     `gidx` cycling); the terrain-symbol walk (`matching[]`); the
     unknown-direction and the Done. / abort arms.
   - The lines C prints: `"(For instructions type a '%s')"`,
     `"Move cursor to %s:"` (the goal), `"Type a ... when you are at
     the right place."`, `"Automatic description %sis %s."`, the
     `view_filters[]` pair, `"Can't find dungeon feature '%c'."`,
     `"Unknown direction: '%s' (%s)."`, `"Done."` -- the port's ladder
     (`ui/prompts.py`'s `Question` / `reply` / `interview`) is where
     the two front-ends share them.
   - Callers to close (grep `needs getpos`): `core/scrolls.py`'s
     blessed explosion centre (read.c 1898-1906) and stinking cloud
     (read.c 3087-3102), its blessed controlled destination (read.c
     2026-2033); `core/teleport.py`'s scrolltele controlled destination
     (teleport.c 872-905) and level_tele's Teleport_control prompt
     (teleport.c 1190-1291).
   - **The token retire rule:** when the LAST `needs getpos` row
     closes, add `getpos` to `LANDED_SYSTEMS` AND drop it from
     `KNOWN_NEED_TOKENS` in the SAME commit (the drift tripwire fails
     on either half).
3. **Cheap closes now open** (the `roles` token still stands, but
   role.c exists): the remaining `needs roles` rows are unblocked --
   `core/attrib.py`'s role_abil / check_innate_abil / innately /
   is_innate / from_what / adjabil (attrib.c 788-1074: the intrinsic
   ability system), `core/throw.py`'s `multishot_class_bonus` rows
   (dothrow.c 38-83, 163-230), `core/mthrowu.py`'s 241-250,
   `core/lock.py`'s 634 Rogue bonus, `core/invent.py`'s three Cleric
   `bknown` rows, `core/des.py`'s In_mines your_race re-roll.  A
   "roles sweep" wave would close ~15 rows (a good half-session).
4. **The getpos follow-ups the data model left** (all ledger rows):
   `getpos_menu` (the PICK_ONE candidate menu -- no menu widget yet)
   and the `?` help window need the `menu` token's machinery;
   `auto_describe` needs `do_screen_description` (the pager's what-is),
   which the port does not have; `getpos_sethilite`'s selection /
   map_frame_color half is the window port's highlight.
5. **The botl follow-ups** (the windowport half, all ledger rows now):
   `weapon_status` / `armor_status` (botl.c 480-615) are the
   BL_WEAPON / BL_ARMOR strings the 5.0 windowport status shows and the
   tty line does not -- they need `weapon_descr` / the worn-slot scan
   and are cheap once a second status line is wanted; the `blstats`
   double buffer + the hilite parser wait for the `options` token
   (`core/options.py`, Wave 7 of PLAN-SKELETON).
6. **The u_init follow-up** (cheap when `newgame` exists): call
   `core.u_init.u_init_inventory_attrs` +
   `u_init_skills_discoveries` from the future `core/allmain.newgame`
   (allmain.c 812 / 834 / 867); then `core.worldgen._starting_kit`
   (the demo's pinned kit) becomes the explicit demo divergence.  The
   `newgame` ledger token is the marker.
7. **Tooling notes:** (Wave 212) `mypy_check__run_pytest` can be DOWN
   for a whole session -- an "XPC connection error: Connection invalid
   ... container system start" on EVERY call.  mypy / flake8 / black /
   the Monty sandbox still work; verify statically, write the tests, and
   flag the unverified wave in §2 so the next session runs the suite
   first.  `mypy_check__run_python` CAN read the C clone --
   `read_text("NetHack/src/getpos.c")` -- so a C span or table is read
   there rather than transcribed by hand.  The sandbox also has
   `write_text(rel_path, content)` (use it, not a parallel append_file)
   and `read_text` + `assert t.count(old) == 1` + `replace(old, new, 1)`
   is the safe way to edit this file and CHANGES.md; `list_files`
   returns ONE directory level.
