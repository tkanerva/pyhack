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

**Wave 249 (the `martial()` family -- C dokick.c 7-10's three-term
macro, all nine LIVE sites in `core/kick.py`) LANDED AND VERIFIED.**
The Samurai / Monk unarmed bonus, the sasquatch `is_bigfoot` term and
kicking boots now all ride the kick: `kickdmg` is a GENERATOR (the
martial reel-back reads the world AFTER the damage lands -- the
DamageEvent batch is applied through `_apply_now` BEFORE the reel
reads `mon.alive`, C's DEADMONSTER-first `&&` order; then `goodpos`
+ pos move + `set_apparxy` + `mintrap` through `run_effects`), the
`martial_bonus(world) OR pmidx == _PM_SASQUATCH OR kicking boots`
helper `_martial` is wired into all nine sites (kickdmg's damage
bonus + `P_BARE_HANDED_COMBAT` skill pick + `use_skill` tail, the
c clumsy `goto doit` rescue, the block coin's
`rn2(martial() ? 5 : 3)` modulus, kick_dumb's success term, kick_door's
`+ ACURR(A_DEX)` -- the EFFECTIVE dex via `acurr`, the object's
`+ rnd(3)` range and the Thump `(!rn2(3) || martial())` rescue).  The
`dokick` monster branch now ALWAYS returns a generator (the test
pump idiom: `next` -> `process_events` -> `send` -> the StopIteration
tail).  Ledger: 18 rows CLOSED, 3 RE-TOKENISED (the 616 / 657 / 665
rows stay `martial`-tokenised inside the comes-loose /
container-impact skip branches): **1738 -> 1720 rows, 415 tokens
stand** (`martial` stays -- its 3 branch-duplicate rows).  16 new pins
(`tests/test_martial_pins.py`); TWO mutation gates run, ALL caught
(the whole `_martial` helper -> 8 failures; the reel gate -> 2).
Suite **4955 passed, 64 skipped**; mypy / flake8 / black clean.

**Wave 248 (the seduction-arm family -- `_ad_sedu` + `_ad_ssex` +
the NEW `core/traps.mselftouch`) LANDED AND VERIFIED.**  The seducer
family (wood / water nymphs) can now STEAL a carried item in
monster-vs-monster combat, and a stolen petrifying corpse can turn its
wielder to stone.  ALL THREE C halves of `mhitm_ad_sedu` (uhitm.c
4622-4748) are ported -- the uhitm / mhitu halves are the
`steal()`-machinery skips (`steal_it` / `steal()` unported; they only
zero the damage); the **mhitm half is FULLY LIVE**: the `magr->mcan`
return (BEFORE the `damage = 0` tail -- the rolled dice RIDE on a
cancelled attacker), the `mdef->minvent` scan (the first item,
NON-cursed if `magr->mtame`), the `x_monnam(mdef)` name snapshot, the
saddle-dismount arm (`current_steed is mdef && the stolen item is the
W_SADDLE` -> `dismount_steed(DISMOUNT_POLY)`), the three-write extract,
the `gv.vis` `doname` snapshot BEFORE the move, `addinv`, the "steals
%s from %s!" line, `possibly_unwield` (the NEW mthrowu port), the
STRAT_WAITFORU clear, `mselftouch` (the NEW traps port ->
`minstapetrify` -> the petrify death), the DEADMONSTER arm
(`M_ATTK_DEF_DIED | (grow_up ? 0 : AGR_DIED)` + done -- the port's
`grow_up` returns `(ptr, events)`, so C's ternary maps to
`ptr is None`), the S_NYMPH rloc tail and `damage = 0` LAST.
`_ad_ssex` (4750-4779) is PURE delegation to `_ad_sedu`; the mhitu
`SYSOPT_SEDUCE` arm is a named skip.  **Dispatch fixed**: `AD_SITM`
AND `AD_SEDU` BOTH dispatch to `_ad_sedu` (C's case fallthrough,
4798-4799 -- the port's old comment claiming AD_SITM was unmapped was
WRONG); `AD_SSEX` -> `_ad_ssex`.  The NEW `core/traps.mselftouch`
(trap.c 3916-3936): the wielded-CORPSE + `touch_petrifies` +
`!resists_ston(toucher)` gate, the cansee-gated touch line, then
`minstapetrify` + the life-saved `mwepgone` tail (C's second
`resists_ston` read in the tail is the SAME query as the head gate --
inert, documented).  The `mhitm-ad` token RETIRES (its last two rows
closed); ledger **1737 -> 1738 rows, 416 -> 415 tokens** (FOUR
`seduction` rows open in adarms.py: the uhitm / mhitu half skips, the
`steal.c 342-614` machinery row, the ssex SYSOPT_SEDUCE arm).  11 new
pins (`tests/test_sedu_pins.py`); the pins ARE the mutation gates
(mcan / cursed filter / nymph tail / petrify arm).  Suite **4939
passed, 64 skipped**; mypy / flake8 / black clean.

**The Waves 244-247 status + lesson blocks are archived to
`done/HANDOFF-status-and-lessons-244-247.md`** (Wave 249's
compaction: those waves are DONE -- read CHANGES.md for the
per-wave detail).

**Waves 203-242 are DONE** -- their status + lesson blocks were
archived to `done/HANDOFF-status-*.md` / `done/HANDOFF-lessons-*.md`
(read CHANGES.md for the per-wave detail).  The standing facts they
carried: the hero-position memory (`Monster.mux` / `muy` +
`set_apparxy` + `should_see`), the mcastu invisibility message arms
(`_invis_misdirected`), `You.ux0` / `uy0` + the mthrowu URETREATING
roll, `use_crystal_ball`'s detect.c 1205-1368 shape,
`core.props.hero_invis` / `vision.m_can_see_u`, the ball & chain, the
steed, the minion, the worm, the were-creature and the mcastu systems,
the `getpos` token retired (its window half is the `menu` /
`map-display` rows), `core/botl.py` / `core/attrib.py`, the mcastu
arms, the item-destruction and disintegration waves, the `mspeed` /
`minvis` states and the `nomul` home, the hero-weapon damage pipeline
(Wave 236), the mhitm elemental / slow / tlpt / curs arms
(Waves 238-240) and the poly arm / mon_poly (Wave 241).

## 3. Files to read first (for the next wave)

1. **THE QUEST IS CLOSED (Wave 188 fixed its last defect); §6 row 11
   (Gehennom) IS COMPLETE (Wave 194, 14 of 14); `fixup_special`'s
   level-identity chain is LIVE and three of its six arms have landed
   (Wave 196: the stronghold graveyard, the baalz arm, the Mine Town
   `has_town`; Wave 197: the medusa level's scoreboard statues --
   `core.topten.py` + `mkobj.mk_tt_object` + `core.splev._medusa_statues`).
   TWO identity arms keep their SKIP rows: the ransacked Mines'
   `stolen_booty` (token `towns`) and the water / air level's
   `setup_waterlevel` (token `sanctum-endgame`); the quest cleric's
   graveyard flag landed in Wave 228 (`role_if(world, PM_CLERIC) &&
   in_quest`).**  PLAN-SPLEV phase 9 is COMPLETE (Wave 187);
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
      LAST TWO identity arms (the ransacked Mines' `stolen_booty` --
      the orc gang / `migr_booty_item` migration, token `towns`; the
      water / air level's `setup_waterlevel` -- token `sanctum-endgame`),
      the makemaz protofile registry, makemaz's production caller,
      `mkinvokearea`, or the phase-10 leftovers.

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

**Wave 249 (the `martial()` family / the kickdmg generator) lessons**

- **A sasquatch-form hero's MONSTER kick never reaches `kickdmg`**:
  C 183's `Upolyd && attacktype(gy.youmonst.data, AT_KICK)` diverts
  to the poly-kick volley FIRST (the port's `_poly_kick_monster`,
  Wave 134) -- and the sasquatch row carries AT_KICK 1d8.  The
  `is_bigfoot` martial term is therefore only observable through the
  DOOR / dumb / object paths (which dispatch before the interception).
  The pin runs the door path; a monster-kick pin for a kick-attack
  form tests the volley, not `martial()`.
- **A flat-stat goblin fixture has NO block draw** (`mon.mdata is
  None` -> the block check is skipped): a pin that budgets a block
  coin die for one runs its stream into the NEXT draw (the reel die)
  and silently changes the outcome.  Count the fixture's `mdata`
  before budgeting.
- **`_kick_door`'s entry `exercise(A_DEX, TRUE)` draws BEFORE the
  `rnl(35)`** (C 926): a door pin's first preset is the exercise die,
  not the break roll.  The crash-open arm ALSO draws its
  `exercise(A_STR, TRUE)` (C 948) -- budget it too.
- **A Tile object is MUTATED by the kick** (the door becomes
  BROKEN): a test that reuses ONE tile dict across two worlds gets a
  broken doorway in the second.  Build fresh tiles per row (the
  `_locked_door()` factory shape).
- **The generator-pump test idiom** (the `_kick` helper in
  test_kick.py / test_martial_pins.py): `next` -> `process_events`
  -> `send([])` in a loop, then the `StopIteration.value` tail
  through `process_events` (the generator's RETURN value is C's
  stream tail -- the anger / block lines).
- **`martial_bonus` reads the ROLE (`world.hero_role`), not the form
  row** -- a documented divergence at `_martial` (C's first term
  reads `gy.youmonst.data`, so a polymorphed Samurai would count).
  The sasquatch term reads the row (`mdata.pmidx`); the boots term
  reads the W_ARMF slot.
- **A kick that KILLS its target cannot reel** (the DEADMONSTER-first
  `&&` order): keep the bonus die at 0 when pinning the reel, or the
  goblin dies and `mon.alive` fails the gate.

**The Waves 244-247 lesson blocks are archived to
`done/HANDOFF-status-and-lessons-244-247.md`**.

**Wave 248 (the seduction-arm family / mselftouch / the mhitm-ad
completion) lessons**

- **The DEADMONSTER arm RETURNS before the `damage = 0` tail** (C
  4729-4735 returns; 4746 is after the `if (obj)` block): the rolled
  dice RIDE on the dead path.  Pin `damage == 5` (the input), NOT 0.
  (`done` makes `_mdamagem` return the hitflags without applying, so
  the value is moot -- but the pin must read the real shape.)
- **The petrify pin needs a TINY defender**: `apply_monstone`'s
  statue-vs-rock gate reads `msize > MZ_TINY`; a SMALL / HUMAN row
  takes the STATUE path, which runs `rndmonnum` (~300 `rn2` draws over
  the species table) + the novel lottery -- unpinable with a SeqRng.
  A TINY row (`replace(row, msize=MSize.TINY)`) takes the ROCK path
  (ONE `rn1(6,6)` draw).  Build a `FixedRng` (randint / rn1 / rn2 / rne
  / choice, one preset value) for the draw-fragile paths.
- **The wielded corpse must SURVIVE the theft**: the minvent scan
  takes the FIRST item, so the defender's pack must carry a SEPARATE
  stealable item FIRST and the petrifying corpse SECOND (wielded,
  `owornmask=W_WEP`).  If the corpse is first, it is stolen and
  `mselftouch` reads `MON_WEP` -> None -> no petrify.
- **C's `resists_ston(mon)` in `mselftouch` reads the TOUCHER's row,
  not the corpse's** (trap.c 3924) -- and the second read in the
  life-saved tail (3933) is the SAME query with nothing between, so it
  is inert (documented, not ported).
- **The `mhitm-ad` family is COMPLETE** (Wave 248 closed sedu / ssex,
  the last two rows; the token retired out of KNOWN_NEED_TOKENS).
  The dispatch fallthrough (AD_SITM AND AD_SEDU -> sedu, C 4798-4799)
  was a REAL bug in the port's old comment -- C dispatches both; the
  unmapped-type tripwire had to be re-grounded (AD_SITM -> AD_MAGM).
- **A non-nymph attacker isolates the theft** (no S_NYMPH rloc tail ->
  no draws): use a goblin thief for the plain-steal / cursed-filter /
  ssex / sitm pins; reserve the wood nymph for the rloc-tail pin (it
  needs 2 draws per rloc candidate).

**The Wave 246 lesson block is archived to
`done/HANDOFF-lessons-246.md`** (Wave 247's compaction: the wave is
DONE and verified -- read CHANGES.md).

**The Wave 243 lesson block is archived to `done/HANDOFF-243.md`**
(Wave 244's compaction: the wave is DONE and verified -- read
CHANGES.md).

**The Wave 241 lesson block is archived to
`done/HANDOFF-241.md`** (Wave 242's compaction: the wave is DONE
and verified -- read CHANGES.md).

**The Wave 240 lesson block is archived to
`done/HANDOFF-lessons-240.md`** (Wave 241's compaction: the wave is
DONE and verified -- read CHANGES.md).

**The Wave 239 lesson block is archived to
`done/HANDOFF-lessons-239.md`** (Wave 240's compaction: the wave is
DONE and verified -- read CHANGES.md).

**The Wave 236 lesson block is archived to
`done/HANDOFF-lessons-236.md`** (Wave 238's compaction: the wave is DONE -- read
CHANGES.md).  **The Wave 237/238 lesson blocks are archived to
`done/HANDOFF-lessons-237-238.md`** (Wave 239's compaction).

**The Waves 233-235 lesson blocks are archived to
`done/HANDOFF-status-and-lessons-233-235.md`** (Wave 236's
compaction: those waves are DONE -- read CHANGES.md).

**The Waves 227-228 lesson blocks are archived to
`done/HANDOFF-lessons-227-228.md`** (Wave 229's compaction: those waves
are DONE -- read CHANGES.md).

**The Wave 221-226 lesson blocks are archived to
`done/HANDOFF-lessons-221-226.md`** (Wave 228's compaction: those waves
are DONE -- read CHANGES.md).

**The Wave 220 lesson block is archived to `done/HANDOFF-lessons-220.md`** (Wave 234's compaction: the wave is DONE -- read CHANGES.md).

**The Waves 218-219 lesson blocks are archived to
`done/HANDOFF-lessons-218-219.md`** (Wave 220's compaction: the
waves are DONE -- read CHANGES.md).

**The Wave 217 lesson block is archived to `done/HANDOFF-lessons-217.md`**
(Wave 219's compaction: the wave is DONE -- read CHANGES.md).

**The Waves 213-216 lesson blocks are archived to `done/HANDOFF-lessons-213-216.md`** (Wave 217's compaction).

**The Wave 212 lesson block is archived to `done/HANDOFF-lessons-212.md`** (Wave 213's compaction: the pytest outage, the ledger-count recipe, the `#`-extended-question shape, the newcham steed hook, the `tele_restrict` tuple).

**The Wave 210 lesson block is archived to `done/HANDOFF-lessons-210.md`** (Wave 211's compaction).

**The Waves 208-209 lesson blocks are archived to
`done/HANDOFF-lessons-208-209.md`** -- the waves are DONE; read
CHANGES.md for the per-wave detail.

**The Waves 200, 202 and 203 lesson blocks are archived to
`done/HANDOFF-lessons-200-203.md`** (Wave 238's compaction: the waves are
DONE -- read CHANGES.md).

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
- **An empty grep result is a fact; re-issuing the same query with
  CHANGED parameters (`after`, `max_matches`, path variants) is still
  re-issuing** (Wave 244's post-mortem: two sessions burned their whole
  tool budget in this loop).  There is no `is_hero()` function -- the hero is a `Monster` with the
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
   **GROUP 3 IS COMPLETE** -- and Wave 213 closed attrib.c's last
   `roles` rows (the innate-ability tables + `role_abil` /
   `check_innate_abil` / `adjabil`, wired into `pluslvl` / `losexp`).
2. **Group 4 is DONE -- `core/getpos.py` (Wave 211 the data model),
   the prompt loop (Wave 216: `getpos_begin` / `getpos_key` + the
   `COORD` want in `ui/prompts.py`) and the PRE-ASK WIRING (Wave 217:
   `scroll_coord_prompt` / `scrolltele_prompt`, `ReadCommand.coord`,
   the console `_read_coord_command` + the web `Game.open_read_coord`).
   The five last `getpos` rows CLOSED and `getpos` RETIRED to
   LANDED_SYSTEMS; the sixth (level_tele's text prompt) was
   re-tokenised to a NEW token `getlin` (the port has no text-input
   prompt want yet).  What stays in `core/getpos.py` is the window
   half (the `?` help, the PICK_ONE menu, auto_describe, the hilite
   selection: `menu` / `map-display` rows).
3. **The deferred mcastu arms** (core/mcastu.py's own ledger rows):
   the `nomul(0)` rows (castmu 207, buzzmu 1001), buzzmu's
   `canseemon` gate (1002), the `flashburn` / `mon_spell_hits_spot`
   tails, the `burn_away_slime` rows and the `destroy_items` /
   `ignite_items` pack-burn tails are DONE (Wave 222: `_nomul_zero`,
   `zap.mon_spell_hits_spot`, `zap.flashburn`,
   `engrave.wipe_engr_at` / `wipeout_text`; Wave 223:
   `core.destroy` wired into castmu 265, `_mcast_fire_pillar`
   557-561 and `_mcast_lightning` 589).  What stays is the
   `invisibility` message arms (castmu 220-225, cursetxt 70-77)
   and the `zap_over_floor` terrain halves (mcastu.c 280 / 294,
   re-tokenised to `water`; 594 to `ironbars`).  DONE: `mcast_insects`
   (218), `aggravate` + `rndcurse` (219), `mcast_summon_mons` +
   `nasty()` / `pick_nasty()` (220), `mcast_disappear` / HASTE_SELF /
   `mcast_paralyze` + the `minvis` / `mspeed` state (221), the
   `nomul(0)` / `mon_spell_hits_spot` / `flashburn` tails (222),
   the item-destruction wave (223) and the disintegration halves
   (224: `destroy.disintegrate_mon`, `zhitu`'s `disintegrate_arm`
   wiring, `_zap_disintegrate`'s monster gear arms).

**The Wave 200-204 follow-up lists are archived to
`done/HANDOFF-followups-200-204.md`** (Wave 213's compaction) -- the
hero-teleport (204), ball & chain (203), steed (202), worm (201) and
minion (200) hooks; read it before taking any of them.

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
- this file is ~800 lines: Wave 243 archived the Wave 242 lesson block to `done/HANDOFF-242.md`; Wave 242 archived the Wave 241 status + lesson blocks to `done/HANDOFF-241.md`; Wave 241 archived the Wave 239 status block
  to `done/HANDOFF-status-239.md`, the Wave 240 status block to
  `done/HANDOFF-status-240.md` and the Wave 240 lessons to
  `done/HANDOFF-lessons-240.md`.  Wave 197 archived the Waves 187-195 lesson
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
  `done/HANDOFF-lessons-211.md`; Wave 213's archived the Wave 212
  lessons to `done/HANDOFF-lessons-212.md` and the Waves 200-204
  follow-up lists to `done/HANDOFF-followups-200-204.md`; Wave 229's
  archived the Waves 227-228 status + lesson blocks to
  `done/HANDOFF-status-227-228.md` / `done/HANDOFF-lessons-227-228.md`;
  Wave 232's compaction archived the Wave 230 status + lessons (and the
  Wave 229 lessons) to `done/HANDOFF-status-and-lessons-230.md` (the
  file was 886 lines -- the lesson blocks stay in §4 only for the
  current and previous waves); Wave 233's compaction archived the
  Waves 231-232 status + lesson blocks to
  `done/HANDOFF-status-and-lessons-231-232.md`; Wave 234's compaction
  archived the Wave 220 lesson block to `done/HANDOFF-lessons-220.md`;
  Wave 239's compaction archived the Wave 237/238 lesson blocks to
  `done/HANDOFF-lessons-237-238.md` and the Wave 236/237 status blocks
  to `done/HANDOFF-status-236-237.md`.

## 5. Next session -- start here

0. **THE SUITE IS GREEN** -- Wave 249 landed the `martial()` family
   (the three-term macro's nine LIVE sites in `core/kick.py`;
   `kickdmg` is now a GENERATOR) and ran the whole suite: **4955
   passed, 64 skipped**; mypy / flake8 / black clean; the ledger pin
   is **1720 rows / 415 tokens** (18 rows closed, the `martial` token
   STAYS with its 3 branch-duplicate rows).  Call
   `mypy_check__run_pytest` (no paths) first as the cheap gate.
1. **Read first:** `done/HANDOFF-tooling.md`, this file's §4
   lessons (Wave 248's block is the latest), and the queue in §3.
   Group 3 is COMPLETE; group 4 is DONE except its window half; the
   `roles` sweep, the `justpicked` state, the movement multiplier,
   the crystal-ball parity wave, the hero-invisibility state (Wave
   232), the hero-position memory (Wave 233), the mhitm elemental
   trio (Wave 238), the mhitm slow / tlpt pair + the "avoids harm."
   message (Wave 239), the curs arm (Wave 240), the poly arm /
   mon_poly (Wave 241), the slim arm (Wave 242), the dren arm
   (Wave 243), the stoning arm's mhitu half + `do_stone_u` + the
   Stoned state (Wave 244), the brain-eating arm (Wave 245), the
   gold-stealing arm (Wave 246), the digestion arm (Wave 247) and
   the seduction-arm family (Wave 248) and the `martial()` kick family (Wave 249) are DONE.  **The `mhitm-ad` family is now COMPLETE** (all 40 arms + the dispatch landed).
2. **THE WAVE 248 RECORD (LANDED -- kept for the next session's
   reference; the plan below is now HISTORY).**  The seduction-arm
   family (`_ad_sedu` + `_ad_ssex`, uhitm.c 4622-4779) -- the LAST
   TWO `mhitm-ad` rows.  The session verified the C spans and found
   THREE CORRECTIONS to the earlier draft (the previous_result.md
   plan was partly wrong; this block supersedes it):

   **C side (read this session, uhitm.c 4622-4832):**
   - `mhitm_ad_sedu` (4622-4748) has THREE halves.  The **uhitm**
     half (4629-4632) is `steal_it(mdef, mattk)` + `damage = 0`
     (`steal_it` is a port STUB, uhitm.py:1297 -- named skip).
     The **mhitu** half (4633-4693) is the `steal()`-machinery
     ladder (animal hitmsg / the seduce-brag arm / the mcan
     seduce-fail arm / the `steal(magr, buf)` switch) -- `steal()`
     is steal.c 342-614, NOT ported (named skip).
     The **mhitm** half (4694-4747) is FULLY PORTABLE and is the
     wave: `magr->mcan` return -> scan `mdef->minvent` (first item,
     non-cursed if `magr->mtame`) -> the `x_monnam(mdef, ARTICLE_THE`
     ... SUPPRESS_SADDLE)` name snapshot -> the `u.usteed == mdef &&
     obj == which_armor(mdef, W_SADDLE)` saddle-dismount arm
     (`dismount_steed(DISMOUNT_POLY)`) -> `extract_from_minvent` ->
     the `gv.vis` `doname(obj)` snapshot -> `add_to_minv(magr)` ->
     the `gv.vis && canseemon(mdef)` "steals %s from %s!" line ->
     `possibly_unwield(mdef, FALSE)` -> `mdef->mstrategy &=
     ~STRAT_WAITFORU` -> `mselftouch(mdef, NULL, FALSE)` ->
     `DEADMONSTER(mdef)` -> `DEF_DIED | (grow_up(magr,mdef) ? 0 :
     AGR_DIED)` + done -> the `S_NYMPH && !tele_restrict` rloc tail
     with `couldspot` -> `damage = 0` LAST.
   - `mhitm_ad_ssex` (4750-4779) is PURE DELEGATION to `_ad_sedu`
     in all three branches; the only divergence is the mhitu
     `SYSOPT_SEDUCE` arm (4761-4769) -- the port has no sysopt
     machinery, so that arm is a named skip (reuse the standing
     `seduction` token).
   - **C's `mhitm_adtyping` (4797-4799) dispatches `AD_SITM` AND
     `AD_SEDU` both to `mhitm_ad_sedu`** (case fallthrough), and
     `AD_SSEX` to `mhitm_ad_ssex` (4797).  The port's dispatch
     comment (adarms.py:2343) wrongly claims AD_SITM is not
     dispatched -- fix it.
   - `mselftouch` (trap.c 3916-3936) does NOT exist in the port
     (zero hits) -- port it into `core/traps.py` next to
     `minstapetrify` (a generator; `yield from minstapetrify(...)`).
     Its corpse name via `corpse_xname` (the CXN_PFX_THE flag has
     no port equivalent -- the port's `corpse_xname` defaults to the
     article; document the divergence).
   - `possibly_unwield` (weapon.c 746-795) and `mwepgone`
     (weapon.c 938-946) are RAISING STUBS in weapon.py
     (1523-1538) -- but they ALREADY have ledger rows in
     `core/mthrowu.py:89-90` (token `unwield-states`, the "mon.c
     wave") and `setmnotwielded` is ALREADY PORTED in mthrowu.py:334
     (rides `wield.setuwep`).  So: port `possibly_unwield` +
     `mwepgone` into **mthrowu.py** (next to `setmnotwielded` /
     `mon_wielded` / `mwelded`), NOT weapon.py; the weapon.py stubs
     stay (they are the legacy MonLike protocol surface) but the
     real implementations live with their callers.  `possibly_unwield`
     arm 3 (the `!AT_WEAP` drop ladder, weapon.c 761-777) needs
     `distant_name` / `bypass_obj` -- neither exists in the port
     (zero hits) -- so that arm is a NAMED SKIP; arms 1 (no weapon
     -> return) and 2 (stolen weapon -> clear W_WEP +
     `weapon_check = NEED_WEAPON`) are live.  `mwepgone` is fully
     live (setmnotwielded + NEED_WEAPON).  CLOSE the mthrowu.py:89-90
     rows in the same wave.

   **The wave's steps (ALL EXECUTED -- Wave 248 landed):**
   1. `core/traps.py`: port `mselftouch(world, mon, arg, byplayer,
      rng)` (generator) after `minstapetrify`.  **DONE** -- the port
      reads the TOUCHER's `resists_ston` (C's `resists_ston(mon)` is
      the toucher's row, not the corpse's); the life-saved tail's
      second `resists_ston` read is inert (same query, nothing
      between).
   2. `core/mthrowu.py`: port `possibly_unwield(world, mon,
      polyspot, rng)` + `mwepgone(world, mon)` next to
      `setmnotwielded`; add them to `__all__`; CLOSE the
      weapon.c 938 / 747 rows (docstring lines 89-90) -- replace
      with a note that the arms landed (arm 3 stays a row: `SKIP:
      weapon.c 761-777 -- needs unwield-states -- possibly_unwield'
      !AT_WEAP drop arm` -- SAME token, so the token count does not
      change; net rows -1).  **DONE** (the prior session's checkpoint
      commit; mypy / flake8 / black clean).
   3. `core/adarms.py`: `_ad_sedu` (the `_ad_dgst` / `_ad_sgld`
      `_adtyping` template: three `_ad_sedu_{uhitm,mhitu,mhitm}`
      halves) + `_ad_ssex` (delegation).  The mhitm half fully live
      (the three-write extract idiom, the saddle-dismount arm, the
      steal line, `_waitforu_clear`, `yield from` mselftouch, the
      `grow_up` DEADMONSTER arm -- the port's `grow_up` returns
      `(Optional[PerMonst], events)`, so C's `grow_up(...) ? 0 :
      AGR_DIED` maps to `ptr is None`; the S_NYMPH rloc tail, 2 draws
      per candidate; `damage = 0` LAST).  The uhitm half =
      `damage = 0` + the `steal_it` named skip.  The mhitu half =
      `damage = 0` + the `steal()` named skip.  `_ad_ssex`
      delegates; the SYSOPT_SEDUCE arm a named skip.  Dispatch
      `AD_SEDU` / `AD_SITM` -> `_ad_sedu` and `AD_SSEX` ->
      `_ad_ssex` in `mhitm_adtyping` (and fix the stale comment at
      2343).
   4. Ledger (`core/uhitm.py`): CLOSE the sedu row (134) -- narrow
      it to the deferred halves; CLOSE the ssex row (135) entirely.
      Open the `steal.c 342-614` row.  `mhitm-ad` retires -> token
      count 416 -> 415.  **DONE** -- the two uhitm.py rows CLOSED
      entirely (the deferred halves became FOUR `seduction` rows in
      adarms.py instead of a narrowed uhitm row: the uhitm half's
      `steal_it`, the mhitu half's `steal()` ladder, the `steal.c
      342-614` machinery row and the ssex SYSOPT_SEDUCE arm); the
      `mhitm-ad` token left KNOWN_NEED_TOKENS.  STRICT recount:
      **1738 rows / 415 tokens** (the pin in test_skip_markers.py).
   5. Pins (`tests/test_sedu_pins.py`, the `_adtyping` driver +
      `_adtyping_hero`): the steal line + carrier move +
      `damage == 0`; the tame-cursed filter; the `mcan` return; the
      empty-inventory plain path; the mselftouch petrify ->
      `DEF_DIED`; the nymph rloc tail; the ssex delegation; the
      saddle-dismount arm.  **DONE** -- 11 pins, ALL passing.  Two
      lessons for the next session: (a) the DEADMONSTER arm RETURNS
      before the `damage = 0` tail, so the rolled dice RIDE on the
      dead path (pin `damage == 5`, not 0); (b) the petrify pin needs
      a TINY defender (the rock path in `apply_monstone` -- the statue
      path runs `rndmonnum`, ~300 draws) AND a SEPARATE stealable item
      FIRST in the pack (the wielded corpse must SURVIVE the theft so
      `mselftouch` reads it through `MON_WEP`).  The pins ARE the
      mutation gates (mcan / cursed filter / nymph tail / petrify
      arm) -- no separate mutation tests needed.
   6. Re-ground `tests/test_adarms.py::test_adtyping_leaves_unmapped_
      types_plain` (AD_SITM -> AD_MAGM).  **DONE**.

   The `_adtyping` test-driver idiom (tests/test_sgld_pins.py + the
   Wave-247 tests/test_dgst_pins.py shape) is the template --
   remember the ALWAYS-spent negation roll, the C `||` draw order
   (Wave 244), the ENTRY-draw order (Wave 245), the THREE-write
   extract idiom + the rloc two-draw budget (Wave 246), the
   unconditional grow_up tail's two-draw budget on every kill pin
   (Wave 247) and §4's Wave 247 block.  Alternatives (only if the
   wave hits a wall): (a)/(b)/(c)/(d) below.
2b. **THE WAVE 250 IS THE `swallow` SYSTEM (the plan below is the
work order; the previous 2b queue is HISTORY -- (a) martial DONE at
Wave 249, (c) hero-weapon, (d) mimic, (e) hero-disguise stay queued
after it).**  Scope (C spans read and verified this session):

   - **The state (types.py `You`):** `ustuck: Optional[str]` (C's
     `u.ustuck`, the swallower monster's id), `uswallow: bool` (C's
     `u.uswallow`), `uswldtim: int` (C's `u.uswldtim`),
     `mswallower: Optional[str]` (C's `gm.mswallower` -- the display
     scratch; the port keeps it on World instead per the all-state-in-
     World rule).  File them in tests/test_monster_shape.py's YOU_FIELDS
     (+ conftest YOU_FIELDS if it carries one -- CHECK both).
   - **core/monst.py (the state primitives):** `set_ustuck(world, mon)`
     (mon.c 3425-3442: the botl flag, the ustuck_mid clear, the
     !ustuck -> uswallow/uswldtim clear) and `unstuck(world, mon)`
     (mon.c 3444-3474: set_ustuck(0) first, the swallowed arm -- mswallower
     clear, hero position back to the swallower's square, the ball&chain
     placebc, vision_recalc, then the `!mspec_used && (AD_STCK ||
     AT_ENGL || AT_HUGS)` -> `mspec_used = rnd(2)` tail).  `expels`
     (mhitu.c 263-306) lives in mhitu.py next to gulpmu: the message
     ladder, unstuck, mnexto(RLOC_NOMSG), the dist>1 "Brrooaa..." line.
     `engulf_target` (mhitm.c 806-845) lives in mhitm.py next to
     failed_grab -- the size / mtrapped / obstructed-square gates (the
     port's hero position = hero.pos; the IRONBARS arms are terrain-
     typed named skips if the Map has no ironbars check).
   - **core/mhitu.py:** `gulpmu` as an EFFECT-YIELDING GENERATOR
     (mhitu.c 1288-1587) -- the swallow-you arm (engulf_target, the pit
     + boulder gate, failed_grab, unplacebc, the move onto the hero's
     square (the port has no monsters grid: place_monster IS the pos
     write), set_ustuck, the steed dismount arm (DISMOUNT_ENGULFED) or
     the swallow-you line, stop_occupation, the utrap release, the
     leashed arms (named skip -- no leash), the touch_petrifies hero
     arm (move attacker back, minstapetrify, placebc, set_ustuck(0),
     the MISS / AGR_DIED answer), then `uswallow = 1`, the uswldtim
     computation (AD_DGST: acurr(A_CON) + 10 - uac + rn2(20), /m_lev,
     +3, floor 2; else rnd(m_lev + 5) -- C reads `10 / 2`), the
     swallowed(1) display (named skip -- no display), the snuff_lit
     loops (named skip -- no lit objects); then the per-attack arm:
     the `mtmp != u.ustuck` return, the ball&chain limbo relocation,
     the uswldtim decrement, the AD_DGST / AD_PHYS / AD_ACID / AD_BLND /
     AD_ELEC / AD_COLD / AD_FIRE / AD_DISE / AD_DREN / default switch
     (the lines + exercise + monstseesu/monstunseesu + golem/hero-
     golo meffects arms), the physical-damage AC reduction + floor 1,
     `mdamageu(mtmp, tmp)` (the port's raw-damage entry -- see below),
     and the tail: the petrifies-hero expel arm, the
     `!uswldtim || MZ_HUGE` regurgitate arm (the expels call).  Return
     M_ATTK_HIT.  `gulp_blnd_check` (mhitu.c 1272-1285) is a small
     generator on the same module.  **Wire the dispatch** (mhitu.c
     845-857): in `mattacku`'s AT_ENGL arm -- `if not range2 and
     (hero.you.uswallow or (not mon.mspec_used and tmp > rnd(20 + i)))`
     -> `yield from gulpmu(...)` / else missmu; AND the loop head's
     `(u.uswallow && mattk->aatyp != AT_ENGL) -> continue` (C 787-791).
   - **core/mhitu.py `mdamageu`** (mhitu.c 1901-1927): the hero's raw-
     damage entry the C ledger row at line 131 names -- the port's
     shaped subset: apply_damage(hero, dmg, MELEE-ish typed, source=
     swallower) with C's AD_* status arms where cheap (the row closes;
     mcastu's `_spell_damage` stand-in keeps its own docstring row).
     Actually check the row text first -- if it demands the full AD_*
     ladder, narrow it to gulpmu's needs and keep the rest a row.
   - **core/uhitm.py:** `gulpum` as an EFFECT-YIELDING GENERATOR
     (uhitm.c 4957-5195) + `start_engulf` / `end_engulf` (4930-4955:
     the port's messages only -- the tmp_at display is a named skip).
     The hero-swallow-the-monster arm: engulf_target gate, the hunger
     >= 1500 + !uswallow head, the snuff loops (named skip), the
     vampshifter revert (named skip -- no cham field, reuse the
     standing `polymorph` token if one fits else `swallow`), the
     fatal_gulp petrify head (the instapetrify arm -- the port has
     apply_stoned for the hero via StatusEvent("stoned")? CHECK: C's
     instapetrify(kbuf) petrifies the HERO; the port's Wave-244
     `do_stone_u` + Stoned state exists -- reuse it), the AD_DGST arm
     (the is_rider fatal-gulp done(DIED) arm, the mlifesaver read
     (named skip -- standing lifesaving token), newuhs, the forced
     kill of mdef (the port's `_forced_kill` shape via apply_damage),
     the corpse_chance read (adarms.corpse_chance -- its swallowed
     arms stay rows), the nutrition, the "You totally digest" nomul(-tmp)
     + multi_reason + nomovemsg + the gc.corpsenm_digested /
     afternmv writes (named skips), the green-slime make_slimed (named
     skip -- the slime state) vs exercise(A_CON), and the AD_PHYS /
     AD_ACID / AD_BLND / AD_ELEC / AD_COLD / AD_FIRE / AD_DREN arms
     (the mondamagem-style typed damage + the golemeffects), then
     `mdef.hp -= dam` + DEADMONSTER -> killed + the expel-verb line +
     the Slow_digestion/animal taste line.  Return the M_ATTK bits.
     **Wire the dispatch**: find where the hero's AT_ENGL attack form
     lands in `_hitum` (uhitm.py 1174+) -- C's uhitm.c ~1900s hitum
     switch; if the hero's attack switch does not dispatch AT_ENGL
     yet, add the arm (C: `case AT_ENGL: sum = gulpum(mdef, mattk)`
     -- verify the C span in uhitm.c's hitum before wiring).
   - **The ledger:** close the `swallow` rows that land
     (mhitu.py 120 expels / 127 gulp_blnd_check / 128 gulpmu / 714 the
     dispatch arm / 131 mdamageu-if-shaped; uhitm.py 143 gulpum) and
     OPEN the rows for what stays (the display arms, the leash, the
     lit-object snuff, the vampshifter, make_slimed, the
     corpsenm_digested/afternmv).  Recount rows/tokens STRICTLY
     (the sandbox loop) and update the test_skip_markers.py pin.
   - **Pins (tests/test_swallow_pins.py):** the swallow-you sequence
     (a purple worm / soldier ant AT_ENGL: the hero ends uswallow,
     ustuck == the worm, the position unchanged, the line), the
     digestion timer draw, the per-turn damage arm (uswldtim countdown,
     the totally-digests death at 0), the expels tail (the hero lands
     next to the swallower, ustuck cleared), the hero's gulpum AD_DGST
     kill (the monster dies, the nomul digest delay), the
     touch_petrifies hero arm, the failed_grab unsolid refusal, the
     engulf_target size gate.  Mutation-check at least two gates
     (neuter the AT_ENGL dispatch; neuter the expels tail).
   - **Suite gate:** mypy / flake8 / black / full pytest, then the
     ledger recount, then HANDOFF §2/§4/§5 update + CHANGES.md +
     commit.

3. **The group 5-8 tokens with the most rows** (a ledger histogram
   over `core/` + `core/levels/` + `ui/` + `ui/web` + `main.py`,
   Wave 243's scan, 1732 rows / 416 tokens): `shop-billing` 46,
   `artifacts` 44, `swallow` 43, `display` 43,
   `menu` 32, `levitation` 32, `deafness` 32, `vision` 31, `mimic`
   28, `hero-weapon` 28, `steed` 24, `martial` 21, `water` 20,
   `prop-system` 19, `scroll-discovery` 19, `poly` 18, `leash` 17,
   `feel-map` 17, `options` 16, `containers` 16, `sokoban` 15,
   `ironbars` 14.  **`mhitm-ad` is GONE** (Wave 248 closed the last
   two rows, sedu / ssex, and retired the token -- the mhitm-ad
   family is COMPLETE).
   THE PLAYABILITY QUEUE: the hero's melee damage pipeline is C's now
   (Wave 236), monsters now hurt each other with typed damage (Wave
   237), green slimes now melt their victims into puddings (Wave
   242), magic-using monsters now go lethargic when drained (Wave
   243), the cockatrice glare petrifies the hero (Wave 244), mind
   flayers now eat brains (Wave 245), leprechauns now steal gold
   (Wave 246), monsters now digest their kills (gaining levels /
   turning into slimes; Wave 247) and seducers now steal carried
   items + petrify their victims (Wave 248) and the Samurai / Monk /
   sasquatch / kicking-boots kick bonus is LIVE with the martial
   reel-back (Wave 249) -- the next most visible pieces for the player
   are `swallow` (the engulfer), `mimic` (the mimics that disguise
   themselves) and the `hero-weapon` stubs.
4. **The `roles` sweep is CLOSED** (Wave 228 closed its last 13
   rows and retired the token): the Cleric `bknown` block
   (`count_buc` / `tally_bucx` / `allow_category`), `get_cost`'s
   DUNCE_CAP / tourist-shirt / shirtless x4/3 and its charisma
   ladder (the `charisma` token retired with it),
   `fixup_special`'s quest graveyard flag, the x- quest-proto
   rewrite and `tut-1`'s `u.role` are live.  The three attrib rows
   Wave 213 re-tokenised still wait on `prop-system` (the FROM_*
   source bits) and `map-display` (see_monsters).
5. **The getpos follow-ups the data model left** (all ledger
   rows): `getpos_menu` (the PICK_ONE candidate menu -- no menu
   widget yet) and the `?` help window need the `menu` token's
   machinery; `auto_describe` needs `do_screen_description` (the
   pager's what-is), which the port does not have;
   `getpos_sethilite`'s selection / map_frame_color half is the
   window port's highlight.
6. **The botl follow-ups** (the windowport half, all ledger rows
   now): `weapon_status` / `armor_status` (botl.c 480-615) are
   the BL_WEAPON / BL_ARMOR strings the 5.0 windowport status
   shows and the tty line does not -- they need `weapon_descr`
   / the worn-slot scan and are cheap once a second status line
   is wanted; the `blstats` double buffer + the hilite parser
   wait for the `options` token (`core/options.py`, Wave 7 of
   PLAN-SKELETON).
7. **The u_init follow-up** (cheap when `newgame` exists): call
   `core.u_init.u_init_inventory_attrs` +
   `u_init_skills_discoveries` from the future `core/allmain.newgame`
   (allmain.c 812 / 834 / 867); then `core.worldgen._starting_kit`
   (the demo's pinned kit) becomes the explicit demo divergence.
   The `newgame` ledger token is the marker.
8. **Tooling notes:** the pytest tool is BACK (Wave 216+); the
   flake8 tool is `mypy_check__run_pyflakes` (no `run_flake8`);
   `mypy_check__run_python`'s `read_text` / `write_text` is the
   clean way to do a surgical string edit (assert
   `t.count(old) == 1` then `replace`); `mypy_check__run_black`
   really REWRITES the files it is given -- re-run `run_pyflakes`
   and the file's tests after it.  **The pytest runner's file
   view can lag the workspace for minutes** (a just-edited file
   executes as old bytecode -- when a run contradicts the tree,
   RE-RUN once before debugging).  The ledger pin is a manual
   edit in `tests/test_skip_markers.py` (count `SKIP:`
   OCCURRENCES deleted, not sources: a docstring row plus its
   `# SKIP:` code comment is TWO).  `simplegit__run_git_diff`
   wants the path RELATIVE to project_root (`core/zap.py`, not
   `pyhack/core/zap.py`).  A mutation-check RESTORE can silently
   fail in a parallel call -- restore and verify with a read-back
   in the SAME script, never in parallel with another tool call.
   **Wave 230 notes:** `mypy_check__run_python` has NO `glob` (nor
   `os` / `pathlib`) -- to scan the ledger across `core/*.py`,
   enumerate the module names explicitly (a plain string list; the
   dir listing is `filesystem__list_directory`), read each with
   `read_text` and apply the `SKIP:` regex; grouping by the
   cfile->group table from PLAN-SKELETON §3 gives the per-group
   histogram in ONE call (the fastest way to pick the next wave).
   `filesystem__edit_file` silently ACCEPTS a no-op edit
   (`oldText == newText`) inside a multi-edit call -- never use it
   as a read-back check; use `mypy_check__run_python`'s
   `read_text(...).count(...)`.  A mutation that SURVIVES is a pin
   gap, not a tool failure: this wave's `if drag.cause_delay:`
   mutant needed a new pin (the nothing-moved drag) to catch.
   The ledger pin is `tests/test_skip_markers.py:631`.
   **Wave 247 notes:** the unconditional `grow_up` tail (C 1115-1116)
   runs on EVERY kill through `_mdamagem`, so EVERY existing kill pin
   needs two extra draws (`rnd(victim m_lev + 1)` + `rn2(max_increase`
   when > 1)); a pin whose budget was too loose SURVIVED the mutation
   -- strengthen it to a STATE assertion (`max_hp == before + 1`), not
   just the budget, and give the eater a real `m_lev` (the fixture's
   `lev` keyword is the DUNGEON level, not the instance level --
   `grow_up`'s threshold reads `m_lev`, default 0 -> threshold 4 ->
   the gain clamps to 0).  The `_digestion_tail` returns a THREE-tuple
   `(tail, agr_died, early)` -- the `early` flag is the wraith arm's
   "dont grow up twice" signal (C 1106-1107 RETURNS before the
   unconditional grow_up).  The dgst virtual corpse's `mksobj`
   gender coin (C mkobj.c 1216-1223) runs REGARDLESS of `init` --
   a neutral-gender victim spends its `rn2(2)`.
   **Wave 248 notes:** the DEADMONSTER arm RETURNS before the
   `damage = 0` tail (the rolled dice ride on the dead path -- pin the
   input value, not 0).  The petrify pin needs a TINY defender (the
   rock path in `apply_monstone`; the statue path runs `rndmonnum`,
   ~300 draws) AND a SEPARATE stealable item FIRST in the pack (the
   wielded corpse must survive the theft so `mselftouch` reads it
   through `MON_WEP`).  Build a `FixedRng` (randint / rn1 / rn2 / rne
   / choice) for the draw-fragile paths -- `SeqRng` lacks `rn1` / `rne`
   and the statue / rock paths need them.  A non-nymph attacker
   isolates the theft (no S_NYMPH rloc tail -> no draws).
   **Wave 231 notes:** the ledger histogram MUST include
   `core/levels/*.py` (~110 modules, 8 rows) plus `ui/console.py`,
   `ui/prompts.py` and `main.py`, or the row count is 8 short and the
   token count is off by the levels' 3 (this session's first scan
   said 1745/416 instead of 1753/417).  `simplegrep__grep` also
   matches `__pycache__/*.pyc` (the binary matches are noise -- use
   `mypy_check__run_python`'s `read_text` loop for scanning `core/`).
   `mypy_check__run_pytest`'s `keyword` filter is the cheap way to
   run one gate's tests during a mutation check.  `filesystem__edit_file`
   needs the FULL old text; for a long block rewrite,
   `mypy_check__run_python` with `t.index(start) / t.index(end)` and
   a slice replace is steadier than a giant oldText.
   **Wave 233/235 notes:** a `SKIP:` row is only COUNTED when the marker
   STARTS the line (after the indent and an optional `# `):
   `iter_markers`'s MAYBE_RE is `^\s*(?:#\s*)?SKIP:`.  A scan with a
   looser regex over-counts by ~4 rows -- compute the ledger pin from
   the strict shape.  A mutation RESTORE that searches a generic line
   (`    return True`) can match a dozen sites and the
   `assert t.count(old) == 1` guard refuses -- scope the replacement by
   slicing the function first (`i = t.index("def f"); j = t.index("def g", i)`).
   `mypy_check__run_python` code is parsed by a restricted interpreter:
   keep apostrophes out of single-quoted strings (write the docstring
   text without `'`) or the whole snippet fails to PARSE.
   **Wave 236 notes:** the ledger histogram must also include
   `ui/web/*.py` (this session's first scan was one token short until
   it did).  `mypy_check__run_python` has no `subprocess` / `json` is
   fine but the git tools live in `simplegit__*`.  A wholesale module
   rewrite is steadier as ONE `write_text` of the assembled text than
   a chain of `edit_file` calls; write the parts to
   `core/<mod>.py.part<N>` and merge in one `read_text`/`write_text`
   pass (drop the parts into `/Users/topik/llm_workspace/.trash`
   afterwards).  When a draw-stream change re-grounds a suite, run the
   file's tests, read the failing SeqRng index from the traceback, and
   count C's draws from the source -- the new sequence is usually the
   old one plus the new `exercise` / flee draw.
   **Wave 237 notes:** `mypy_check__run_python` also has NO
   `importlib` -- to inspect a module's data (e.g. a token tuple) use
   `read_text` + a string scan, or run the real gate with the
   `keyword` filter.  A ledger recount must use the STRICT marker
   grammar (`tools/list_skips.py`'s MARKER_RE, both dash spellings)
   over `core/**` + `ui/**` + `main.py` -- a looser regex over-counts.
   `filesystem__read_file` cannot take `head` AND `tail` together;
   use `simplegrep__grep` with before/after context for mid-file
   spans.
   **Wave 238 note:** `mypy_check__run_pytest` was DOWN the whole
   session ("XPC connection error: Connection invalid") while
   `run_mypy`, `run_pyflakes`, `run_black` and `run_python` all
   worked -- so a session can still verify statically: the ledger
   recount runs in the sandbox (`read_text` over a list built by
   walking `list_files`, with the strict MAYBE_RE / MARKER_RE), and
   `run_black` on the changed files doubles as the formatting gate
   (re-run `run_pyflakes` after it).  `mypy_check__run_python`'s
   `list_files` wants the WORKSPACE-relative path
   (`pyhack/core`, not `core`) and returns names only (no
   recursion).
   **Wave 239 notes:** `mypy_check__run_pytest` was DOWN again (the
   same XPC error) -- the session was static-only (mypy + flake8 +
   black + a sandbox ledger recount) and the mutation checks could NOT
   run, so they are owed by the next session.  A sandbox loop that
   `read_text`s ~230 modules and regexes every line hits `Monty
   RuntimeError: suspension limit 1000 exceeded` -- the ledger recount
   (a plain `MAYBE_RE.match` per line, ~229 files) does NOT; but a
   nested per-line `re.search` over all modules does.  Use
   `simplegrep__grep` for cross-module identifier scans instead.
   `filesystem__read_text_file`'s `head=N` re-reads a file from line 1
   (calling `head=470` then `head=721` reads the file TWICE) -- use
   `rust__read_source_lines` with `context_before`/`context_after` for a
   mid-file span and read a doc file once.
   **Wave 245 notes:** the bare `_adtyping` test driver does NOT apply
   `mhm.damage` (production's `_mdamagem` does) -- do not "fix" it by
   applying the damage (that double-applies and breaks the drli /
   fire / tlpt pins); pin the scratch value instead.  A C global
   threaded as a parameter (`gs.skipdrin`) must ride the PRODUCER's
   return tuple (`(result, skipdrin)`), not a fresh scratch -- and a
   loop-level gate needs a LOOP-level pin (the first mutation run
   survived with no pin reading it).  A ledger recount MUST use the
   strict MARKER_RE (the `SEP` regex accepts BOTH the em dash and the
   ASCII `--`; a looser regex over-counts) -- the sandbox recount
   (1734 / 415) matched the pin exactly.  `mypy_check__run_python`'s
   `list_files` wants the WORKSPACE-relative path (`pyhack/core`, not
   `core`) and returns names only (no recursion).
   **Wave 241 notes:** the pytest tool is UP and the whole suite runs in
   ~30 s -- the mutation-check loop (neuter -> keyword-run -> restore ->
   re-run) is cheap again.  A `SeqRng` that runs dry mid-arm raises
   `IndexError: pop from empty list` AT THE DRAW SITE -- read the
   traceback's last frame to find WHICH roll the pin forgot to budget
   (this wave: the negation `rn2(10)` before the gate, and `newmonhp`'s
   HP roll after the form pick).  `filesystem__edit_file`'s oldText must
   match the file's WRAPPING exactly -- when it misses, copy the
   closest-lines echo verbatim or split into smaller edits.
   **Wave 249 notes:** a `from tests.test_kick import X` in a test
   makes mypy resolve `test_kick` under TWO module names
   ("Source file found twice under different module names") and the
   whole `run_mypy` gate fails with exit 2 -- import test helpers
   FLAT (`from test_kick import X`, the conftest shape).  A stale
   `.mypy_cache` does NOT cause this error (the cache was cleared and
   it persisted) -- it is the package-import shape, always.
   `mypy_check__run_python`'s `next()` over a `list` works but the
   sandbox rejects some builtin shapes -- use explicit `for` loops
   when locating line indices.  `run_black` REWRITES files: re-run
   `run_pyflakes` + the file's tests after it (the standing rule), and
   re-run `run_mypy` before committing when black touched a file
   AFTER the mypy run.
   **The pytest runner lag** recurred once (a just-edited test file
   ran as the old version): the standing rule held -- re-run once
   before debugging.
