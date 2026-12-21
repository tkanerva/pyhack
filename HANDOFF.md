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


**Wave 202 (THE RIDING SYSTEM -- `core/steed.py`, the steed.c port +
the #ride command + the step wiring): LANDED.**  `core/steed.py` (NEW):
the 15 steed.c functions -- `rider_cant_reach` 16-20, `can_saddle`
25-33, `use_saddle` 35-139, `put_saddle_on_mon` 141-163, `can_ride`
168-174, `doride` 177-193, `mount_steed` 196-383, `exercise_steed`
386-398, `kick_steed` 401-450, `landing_spot` 459-572, `dismount_steed`
575-822, `maybewakesteed` 826-848, `poly_steed` 851-873, `stucksteed`
877-895, `place_monster` 897-943 -- plus `steed_vs_stealth` (polyself.c
156-164, a STUB) and `current_steed` (C's `u.usteed`).  State:
`You.usteed` / `You.urideturns` / `You.ugallop` (YOU_FIELDS + conftest).
Wiring: `core.commands.RideCommand` + `core.step`'s dispatch arm
(`doride`), `core.step._do_move`'s steed-follow + `exercise_steed`
(hack.c 2879-2884) and the monster-loop steed skip (mon.c 273-275).
`tests/test_steed.py`: 43 pins; 2 mutations -- one SURVIVED (the
`mlet in STEEDS` term is masked by the humanoid / size terms) -> a
STRENGTHENED pin (giant spider / long worm), then caught; the second
caught.  Ledger: 18 rows OPENED (all standing tokens) -> rows 1743 ->
1761, tokens 427.  Suite: 4236 -> 4279 green + 64 skipped.

**Wave 201 (THE LONG-WORM SYSTEM -- `core/worm.py`, the worm.c port +
the monmove / makemon / rules wiring): LANDED.**  `core/worm.py`
(NEW): the 28 worm.c functions -- `get_wormno` 95-106, `initworm`
119-137, `toss_wsegs` 145-167, `_shrink_worm` 174-186, `worm_move`
195-278 (the grow clock + the segment-count `whplimit` HP model),
`worm_nomove` 287-297, `wormgone` 307-332, `wormhitu` 343-362 (a
GENERATOR over `mattacku`), `cutworm` 372-477 (the +10 blade roll, the
split, `clone_mon`, the two message arms), `see_wsegs` 486-495,
`detect_wsegs` 502-519 (documented STUB), `place_wsegs` 614-635,
`remove_worm` 713-726, `place_worm_tail_randomly` 737-792, `size_wseg`
/ `count_wsegs` 826-846, `_create_worm_tail` 851-875, `worm_known`
882-893, `worm_cross` 897-942, `wseg_at` 945-965, the two
`flip_worm_segs_*` 967-987, `redraw_worm` 989-998, plus
`rnd_nextto_goodpos` (trap.c 4950-4975) and `worm_at` (the port's
`m_at` of a tail square).  State: `Wseg` + `WormTail` + `World.worms`
(the 32-slot registry) + `Monster.wormno` (MONSTER_FIELDS tripwire);
`World.monster_at_lev` falls through to `worm_at`, so a tail square
answers with the worm.  Wiring: `core.makemon.makemon`'s PM_LONG_WORM
arm (makemon.c 1405-1409, `MM_NOTAIL` suppresses the tail) +
`unmakemon`'s `wormgone`; `core.monmove.mmove`'s `wormno` goto
not_special head (1771-1772), `worm_move` (2059-2060) and `worm_nomove`
(2072-2073); `_mm_aggression`'s purple-worm-vs-shrieker pair (mon.c
2445-2447, the first ALLOW_TM producer) + the mfndpos tame-defender
gate (mon.c 2310-2314) + `ALLOW_TM` in `ALLOW_ALL`;
`_mm_displacement`'s worm arm (mon.c 2472); `core.rules`'s death choke
point (`wormgone`, C's m_detach 2791-2792); `core.step._monster_turn`'s
`wormhitu` after the adjacent attack (C: monmove.c 974-977).
`tests/test_worm.py`: 35 pins.  Ledger: 8 rows CLOSED / 5 OPENED (all
standing tokens) -> rows 1746 -> 1743, tokens 427.  Suite: 4201 ->
4236 green + 64 skipped.  Five level-gen pins re-grounded (C wins):
`test_gehennom_orcus_asmodeus.py` x2, `test_gehennom_wizard.py` x2,
`test_medusa_statues.py`'s medusa2 arm.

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

**Wave 198 (monster spellcasting: core/mcastu.py) lessons**

- **`rn2(m_lev)` needs `ml != 0`** (castmu 152's `&& ml`): the
  `rn2(0)` shape is undefined and unguarded (C's own contract).
- **`spell_would_be_useless`'s MCF_SIGHT gate is the HERO's view of the
  caster's square** (C's `couldsee(mx, my)`): a bare fixture world has
  no sight, so every sight-gated spell answers "useless" until
  `vision_recalc` + the all-clear `viz_clear` (the `_fill_sight`
  shape in tests/test_monmove.py).
- **`monstseesu` skips a monster whose `lev != world.lev`**: a
  `make_monster` fixture defaults `lev` to 0 -- pass `lev=1` for any
  test asserting the seen-resistance observable.
- **`CooldownEvent` / `SeenResEvent` have NO event-stream observable**
  (their appliers return `[]`): assert the world fields
  (`mon.mspec_used`, `mon.seen_resistance`).
- **A directed spell needs a nonzero dmg** (mcast_spell 808-811's
  impossible guard): a `mcast_spell` test must pass `dmg > 0` or the
  call is a no-op.
- **`castmu` vs `buzzmu` is the `range2` gate**: adjacent -> castmu,
  distant -> buzzmu; a wiring test puts the monster NEXT to the hero.
- **A new hero-field read in a test must use `you(w.hero)`** (the
  `test_monster_shape` bare-access tripwire).

**Wave 197 (the medusa level's leaderboard statues: `core.topten.py` +
`mkobj.mk_tt_object` + the `fixup_special` medusa arm) lessons**

- **C's `while (++tryct2 < 100 && ...)` increments IN the condition**:
  `tryct2 = 0` then the test sees 1..99, so the body runs at most **99**
  times.  The Python `while tryct2 < 100: ...; tryct2 += 1` is one
  iteration too many; write the increment first (the pin is 99).
- **An empty scoreboard IS the port's normal path**: there is no record
  file, so `tt_oname` answers NULL and `mk_tt_object` spends C's
  `rn1(PM_WIZARD - PM_ARCHEOLOGIST + 1, PM_ARCHEOLOGIST)` (width 13,
  base 331 -- the archeologist).  Model the scoreboard as DATA
  (`World.toptens`, empty by default) so the readers stay live code:
  the tests drive both halves (empty -> the fallback; a record -> the
  role/gender write).
- **`goodpos(x, y, NULL, 0)` tests the TERRAIN only** (C's `if (mtmp)`
  guards the monster / object tests): medusa-3's arm stacks THREE
  statues on one square (54,17) on the probe seed, and medusa-1's
  trailing pair lands on a square that already holds a statue.  Pin the
  MEASURED list, never "one statue per square".
- **`svr.rooms[0]` is the FIRST room the dat DEFINES**: medusa-1's is
  the arrival room (38,10)-(44,11); medusa-2's is the irregular
  leaderboard-statue region (64,4)-(75,17), most of which is not
  accessible -- the goodpos gate skips BOTH loop tries there and only
  the trailing pair lands (the measured `goodpos` skip).
- **The medusa dats place their own statues** (a dozen of them): diff
  `world.items` before / after `fixup_special` to see the ARM's own
  (the Wave-196 baalz lesson shape).  `new` dict-order is creation
  order, which makes the measured list pinnable.
- **A `set_corpsenm` test stand-in that WRITES the corpsenm ends a
  reroll loop after one iteration** -- the 99-try pin needs a no-op
  recorder; the fake `rndmonnum` + no-op `set_corpsenm` pair is the
  shape.
- **`classmon` compares with C's `strncmp(plch, filecode, ROLESZ)`**
  (`ROLESZ = 3`, topten.c 36): `plch[:3] == code` (a prefix match --
  "Arcxyz" answers the archeologist) and a column shorter than 3 never
  matches.  The `"E"` 3.2.x record and the `impossible()` fallback
  (PM_HUMAN_MUMMY) are the two non-table arms.
- **`mksobj`'s "regardless of !init" switch is what gives an
  uninitialised statue its subject and gender** (C 1212-1229): the
  `mk_tt_object` statue is built with `init = FALSE` (no books) and
  still carries a `corpsenm` -- the `rn1` fallback only OVERWRITES it.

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

**Tooling (this environment)**

- **`black` RE-WRAPS long lines**, so an exact-match edit prepared
  before a black run can miss afterwards (Wave 196: a mutation
  restore's `assert t.count(old) == 1` answered 0 because black had
  split `loc_f = iswall if ... else iswall_or_stone` over three lines).
  Re-read the region after black before an exact-match edit; the
  count-assert is what turns the miss into a named failure instead of a
  silent no-op.


- **`mypy_check__run_python`'s `list_files(rel)` is NOT recursive** (it returns only the
  top-level entries of the directory) and `os` / pathlib are disabled in the sandbox:
  for a repo-wide "which files mention X" walk use `simplegrep__grep` (it takes a path
  and returns line numbers), not a Python loop.
- **A huge pytest `assert False, facts` message is cut from the HEAD**, not the tail
  (the runner keeps the LAST ~8k chars): print the summary lines LAST, and keep a
  recording-rng log SHORT (`log[:14]` + a count) -- a full draw log buries the facts.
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

**Tooling notes (Wave 201):**

- `mypy_check__run_python`'s `list_files(rel_dir)` returns BASENAMES
  only (no paths) and the sandbox cannot run project code: use
  `read_text("pyhack/<dir>/<name>.py")` for files and pytest for
  anything that must EXECUTE the port.
- The pytest tool truncates its report at ~8000 chars: to read a
  measured value (the level-pin re-grounding workflow), write a scratch
  `tests/test_zz_scratch.py` with ONE `assert False, repr(value)` per
  test function and run it with `paths=` -- then move the file to
  `/Users/topik/llm_workspace/.trash/` (there is no delete tool).
- `filesystem__edit_file` is all-or-nothing: if one edit in the list
  misses, NOTHING is written (re-read the closest lines the error
  quotes and retry).
- `simplegit__run_git_diff(project_root, path)` on one file is the cheap
  way to count the ledger rows a wave closed (count the removed
  `SKIP:` lines -- a row can sit in a docstring AND as a `# SKIP:`
  comment, and both are counted by the scanner).
- The full suite is ~30 s; run it before each commit, and remember the
  `test_skip_markers.py` row/token pin is a manual edit in the same
  commit (`rows=NNNN (pinned NNNN)`).

## 5. Next steps

**THE GROUPS 3-8 QUEUE (Wave 200; the user's directive: work the
PLAN-SKELETON groups 3-8 to C parity).**  Group 8's missing module
(Wave 198: `core/mcastu.py`), group 6's `core/were.py` (Wave 199),
group 7's `core/minion.py` (Wave 200), group 6's `core/worm.py`
(Wave 201) and group 7's `core/steed.py` (Wave 202) are DONE; the rest
of the group-by-group PLAN-SKELETON gap list, cheapest-first:

1. **Group 5 -- `ball.c` (21 fn) + `explode.c` residue**: the
   punishment ball / chain (`needs ball-chain` / `punishment-ball`);
   `explode_fire` / `explode_monster` / `mon_explodes` already live in
   `core/scrolls.py`.
2. **Group 4 -- the hero teleport half of `teleport.c`** (`tele` /
   `dotele` / `level_tele`; `core/teleport.py` is the monster
   `rloc` / `mnexto` subset) and `core/getpos.py` (22 fn -- the
   coordinate prompt; many `needs getpos` rows).
3. **Group 3 -- `core/attrib.py` (34 fn) / `u_init.c` (17) /
   `botl.c` (77)**: the attribute-exercise system (23 `needs
   exercise` rows + the `needs attrib` rows from Waves 198-201);
   `experience.newhp` is already there.  `botl.c` is the status-line
   data model (the console draws it today).
4. **The deferred mcastu arms** (core/mcastu.py's own ledger rows):
   `mcast_insects` (`needs monster-spawn`), `mcast_weaken_you`
   (`needs attrib`), `mcast_disappear` / the message arms (`needs
   invisibility`), `mcast_summon_mons` (`needs summoning` -- NOTE:
   `nasty` (wizard.c 591+) is the unported half; `msummon` now
   exists), `mcast_paralyze` (`needs movement-multipliers`), the
   `aggravate` / `rndcurse` arms, and the `flashburn` /
   `destroy_items` / `mon_spell_hits_spot` tails (`needs
   item-destruction`).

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

**THE NEXT WAVE IS A CHOICE (§3.1):** (a) ARCHITECTURE.md's items 8-10
(the endgame surface + the gods; one home per C function; the ring /
`#adjust` / loot-menu residue); (b) a further Quest / Gehennom
fidelity sweep (cheap -- the Wave-186 dat-audit probe is the reusable
shape); (c) PLAN-SKELETON.md (the user deferred it; it is live again
for a user decision -- the last nine rounds kept it deferred); (d) the
remaining named gaps a level program can hit: `fixup_special`'s LAST
THREE identity arms (the ransacked Mines' `stolen_booty`; the quest
cleric's graveyard flag; the water / air level), the `makemaz`
protofile registry, `mkinvokearea`, or the phase-10 leftovers (the
makemaz CALLER, the Planes).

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
- this file is ~900 lines: Wave 197 archived the Waves 187-195 lesson
  blocks to `done/HANDOFF-lessons-187-195.md`; this session's
  compaction archived the Quest's (Waves 168-181, 185, 186) to
  `done/HANDOFF-lessons-quest.md`.  The next compaction candidates
  are the Waves 156-167 level-program block (§4) and the tooling
  block.
