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

**Wave 237 (the monster-vs-monster attack-type family: core/adarms.py)
LANDED AND VERIFIED.**  The `mhitm-ad` family (uhitm.c 2280-4832) is
ported: `HitmonData` + `mhitm_adtyping` (the adtyp switch) +
`mgc_atk_negated` + 25 arms (phys / stck / wrap / plys / slee / conf /
halu / stun / rust / corr / dcay / acid / dise / pest / famn / samu /
heal / were / legs / ston / blnd / drst / drli / deth / ench).  New
`DrainLifeEvent` + `rules.apply_drain_life` (C 2501-2512); `_mdamagem`
drives the dispatch and honours `mhm.done` / `damage <= 0`.  The 15
arms needing missing machinery keep `mhitm-ad` SKIP rows (dren / fire /
cold / elec / sgld / tlpt / curs / drin / slim / slow / poly /
do_stone_u / dgst / sedu / ssex); the `adtyp-arms` token retired.
Suite **4827 passed, 64 skipped**; ledger **1730 rows / 415 tokens**;
four mutation checks, all caught.  Per-wave detail: CHANGES.md.

**Wave 236 (the hero-weapon damage pipeline: hitum -> known_hitum ->
hmon -> hmon_hitmon): DONE** (see CHANGES.md).  `core/uhitm.py` is now C's
hero attack pipeline as an effect-yielding producer (the mhitm / mhitu
idiom): `core.rules.run_effects` pumps every intent batch through
`process_events` before the generator resumes.  `_hitum` (uhitm.c
757-815) rolls the PORT MODEL threshold (`known_hitum` + the new
`_weapon_hit_bonus`, applied bare-handed too), exercises A_DEX on a hit
and runs the two-weapon / `double_punch` second attack; `_known_hitum`
(586-646) resolves the miss (`_missum`, 5197-5214) or the hit
(`_hmon` -> `_hmon_hitmon`, 1753-1935) with C's `rn2(25)` below-half
flee roll, the unchanged-hp miss and the worm-tail cut; the family is
in: `hmon_hitmon_barehands` (837-882), `_weapon_melee` (933-1067, the
Rogue backstab `rnd(u.ulevel)` + the silver gate), `_weapon_ranged`
(884-917), `_weapon` (1069-1092), `_do_hit` (1386-1433),
`_dmg_recalc` (1435-1507: `dbon` + `weapon_dam_bonus` + `use_skill`),
`_stagger` (1569-1585), `_msg_hit` / `_msg_silver` / `_msg_lightobj`
(1636-1730, C's verb switch + `exclam`), `_misc_obj`'s weight arm
(1341-1382); `backstabbable` re-grounded to C's shape (920-931),
`shade_aware` (1991-2011) and `double_punch` (735-754) implemented.
`core/step.py` calls `uhitm` directly (it is already applied).
Wording: the port's emoji prefix with C's sentence ("You hit the
goblin." / "!", "You miss the goblin.").  Ledger **1749 -> 1758 rows,
416 tokens stand** (17 closed, 26 sub-arm rows opened).  Suite **4808
passed, 64 skipped** (5 new pins); mypy / flake8 / black clean; five
mutation checks, all caught.

**Waves 233-235 are DONE** -- their status + lesson blocks were
archived to `done/HANDOFF-status-and-lessons-233-235.md` (Wave 236's
compaction).  The standing facts they carried: the hero-position
memory (`Monster.mux` / `muy` + `set_apparxy` + `should_see`), the
mcastu invisibility message arms (`_invis_misdirected`), and
`You.ux0` / `uy0` + the mthrowu URETREATING roll.

**Waves 231-232 are DONE** -- their status blocks were archived to
`done/HANDOFF-status-and-lessons-231-232.md` (Wave 233's compaction).
The standing facts they carried: `use_crystal_ball` is C's detect.c
1205-1368 shape (plus the rnd(oops) gate and the crystal_ball_vision
tail fixes); `core.props.hero_invis` is C's Invis; `vision.m_can_see_u`
is C's `m_canseeu`.

**Wave 230's status block and its lesson block are archived to
`done/HANDOFF-status-and-lessons-230.md`** (Wave 232's compaction:
the wave is DONE -- read CHANGES.md).

**Wave 229 (the just-picked state) is DONE** -- CHANGES.md's entry
stands (1760 rows, 4756 green).  **Waves 227-228 are DONE** too -- their
status blocks were archived to `done/HANDOFF-status-227-228.md`.

**Waves 203-226 are DONE -- their CHANGES.md entries stand**; the
status paragraphs were archived to `done/HANDOFF-status-203-226.md`
(Wave 228's compaction).  The standing facts they carried: the ball &
chain, the steed, the minion, the worm, the were-creature and the
mcastu systems landed; the `getpos` token retired (its window half is
the `menu` / `map-display` rows); `core/botl.py` and `core/attrib.py`
landed; the mcastu arms, the item-destruction and disintegration
waves, the `mspeed` / `minvis` states and the `nomul` home are in the
tree; the `invisibility` token keeps 7 rows (the hero-Invis ones and
the mcastu message arms).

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

**Wave 237 (the mhitm-ad family) lessons**

- **The bare-dispatch test driver must FLUSH the scratch list**:
  `mhitm_adtyping`'s plain arms append intents to the caller's scratch
  `events` and never yield (only the kill / state-read-back arms
  `yield from _apply_now(events)`).  In production `_mdamagem` flushes
  the same list; a bare test generator that drives the dispatch WITHOUT
  flushing sees an empty applied stream and the world is untouched.
  The fix: after driving, `applied += rules.process_events(w, events,
  rng)` (or make the test generator flush).  A test that calls the
  dispatch and asserts on `mhm` / the scratch list must also EXHAUST
  the generator (`list(mhitm_adtyping(...))`) -- calling a generator
  function runs NOTHING until driven.
- **C's `mhitm_mgc_atk_negated` draw order (74-99)**: the mcan test
  (83-84) comes FIRST and returns WITHOUT the roll; the
  `rn2(10) >= 3 * armpro` negation roll is spent only for a non-
  cancelled attacker.  And C 2495's `&&` order in the drli arm is the
  negation call inside the condition -- the rn2(3) gate is evaluated
  FIRST (short-circuit), so a failed gate spends NO negation roll.
- **A level-0 monster drained by AD_DRLI dies outright (C 2509-2510)**:
  the "loses hp + max_hp" pin needs `m_lev >= 1`; the level-0 arm has
  its own pin.  `Monster.m_lev` defaults to 0 in fixtures.
- **The statue-making arms spend a rndmonnum reservoir**: any pin that
  reaches `apply_monstone` (the MonsterStoneEvent) needs the
  `_StatRng` shape (presets ride `randint`; the `rn2(n) = 0` reservoir
  tail) -- a bare SeqRng dies with IndexError mid-statue.
- **The ported AD_SAMU zeroes the damage (C 4585-4587)** -- the
  covetous wizard's AT_CLAW now does NOTHING to its target; the old
  "AD_SAMU is a named skip, the damage rides" premise is false.
- **A stoning touch returns `M_ATTK_DEF_DIED` (bit 4), NOT
  `M_ATTK_HIT`** -- the arm sets the hitflags C sets (3972-3974).
- **`_ad_phys`'s wielded-weapon `dmgval` die lands ON TOP of the
  rolled attack dice** -- every armed-monster pin's draw budget grows
  by one `rnd(6)` (the silver-sear and dagger-boundary pins).

**Wave 236 (the hero-weapon damage pipeline) lessons**

- **The hero attack is now an effect-yielding producer, and the
  CALLER changes with it**: `uhitm(world, mon_id, rng)` drives
  `_hitum` through `core.rules.run_effects` itself and returns the
  APPLIED event list -- a caller that still wraps it in
  `process_events` DOUBLE-APPLIES the DamageEvent.  `core/step.py` was
  the only production caller.
- **The C draw order of a hero hit** (each test's SeqRng depends on
  it): `double_punch`'s `rn2(5)` (only when no weapon) -> the d20 ->
  `exercise(A_DEX)`'s `rn2(19)` (on a hit) -> the damage die
  (`dmgval`'s rnd(6) or the bare-hand rnd(2)) -> the Rogue backstab
  `rnd(ulevel)` -> `hmon_hitmon_stagger`'s `rnd(100)` (unarmed and
  dmg > 1) -> `known_hitum`'s `rn2(25)` flee roll (only if the target
  survives).  A killing blow spends no flee roll.
- **C's `mon->mhp -= hmd.dmg` happens AFTER the hit message is
  decided but BEFORE killed()**: in the port the message batch is
  emitted first and the DamageEvent intent second, so
  "You hit the goblin." lands before the choke point's "dies" line.
- **`weapon_hit_bonus(NULL)` is NOT zero**: an unskilled bare-hand hero
  gets +1 (weapon.c 1595-1614), so the bare-hand threshold is
  `20 - AC + 1 + abon` (12 against the goblin), not `20 - AC`.
  `_weapon_hit_bonus` now runs for bare hands too.
- **The skill damage bonus is real**: `weapon_dam_bonus` adds +1 at
  P_SKILLED (and +2 at P_EXPERT), and `dbon` adds the strength term --
  the old demo dealt the bare `dmgval` die, so the pinned amounts rose
  by 1 (and test_rings' STR 17 hero by 2: `dbon(17) == 1`).
- **The message wording moved to C's**: `You hit the goblin.` /
  `!` (C's `exclam`: `.` up to 4 damage, `!` above) with the port's
  emoji prefix, the verb switch (bash / lash / smite / hit) and
  `You miss the goblin.` / `You miss it.` -- the `can_see` gate means
  a bare fixture (no `vision_recalc`) reads "it": the tests use the
  `_sight` helper (the test_mhitm / test_monmove `_fill_sight` shape).
- **`backstabbable` was a PORT MODEL that disagreed with C**: C's
  test (920-931) is `!amorphous && !is_whirly && !noncorporeal &&
  mlet not BLOB/EYE/FUNGUS && canseemon && (mflee || helpless)` -- a
  fleeing bat or ogre IS backstabbable, a standing goblin is NOT.
  It now takes the optional `world` (the canseemon read).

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
- this file is ~700 lines: Wave 197 archived the Waves 187-195 lesson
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
  archived the Wave 220 lesson block to `done/HANDOFF-lessons-220.md`.

## 5. Next session -- start here

0. **The suite is GREEN** (Wave 237: **4827 passed, 64 skipped**;
   mypy clean; flake8 clean; black re-checked).  Call
   `mypy_check__run_pytest` (no paths) first as the cheap gate --
   the ledger pin is now **1730 rows / 415 tokens**.
1. **Read first:** `done/HANDOFF-tooling.md`, this file's §4
   lessons (Wave 236's block is the latest), and the queue in §3.
   Group 3 is COMPLETE; group 4 is DONE except its window half;
   the `roles` sweep, the `justpicked` state, the movement
   multiplier, the crystal-ball parity wave, the hero-invisibility
   state (Wave 232) and the hero-position memory (Wave 233) are DONE.
2. **The wave to do (pick one, cheapest first):**
   - **(a) the rest of `hero-weapon`** (Wave 236 landed the melee /
     bare-hand damage pipeline; 26 rows stand): the `hero-weapon`
     sub-arm rows inside the ported functions (the Healer bonus, the
     shatter arm, the ammo race bonus, the poison gate, the first-hit
     bookkeeping), plus the STUBs: `hmon_hitmon_misc_obj`'s
     per-object-type arms (1118-1383), `hmon_hitmon_potion`
     (1094-1116), `hitum_cleave` (650-731), `passive` (5864-6120) /
     `passive_obj` (6126-6195), `damageum` (4834-4884) / `explum`
     (4890-4928), `theft_petrifies` / `mhitm_really_poison`.
   - **(b) the 15 deferred `mhitm-ad` arms** (Wave 237 landed 25 of
     40; the rows stand in `core/uhitm.py`): dren (the energy system)
     / slim / poly / ssex / sedu / curs / tlpt / sgld / dgst / fire /
     cold / elec / drin / slow / do_stone_u.  The fire / cold / elec
     trio is the most visible for playability (the breath attacks);
     each needs `core.destroy` / `golemeffects` / the steal machinery.
     The `_adtyping` test-driver idiom (tests/test_adarms.py) is the
     template -- remember the FLUSH fix and the `_StatRng` reservoir.
   - **(c) the getpos / botl / u_init follow-ups** (items 4-6).
   - **(d) the `hero-disguise` state** (C's `u.uundetected` /
     `is_obj_mappear` / `Displaced`): it is now the token behind the
     mcastu cursetxt / castmu arms (Wave 234), the monmove 1869-1870
     disjuncts, mthrowu.c 1386-1387, and `mon.c 2273-2280`'s
     Displaced hero-image square.  ONE state would close ~6 rows.
   - the `invisibility` token carries ONE row now: worn.c 994-1001
     (the `sawmon ^ canseemon` "Suddenly you cannot see <mon>" tail --
     needs a saw-before snapshot and the hero's See_invisible).
3. **The group 5-8 tokens with the most rows** (a ledger histogram
   over `core/` + `core/levels/` + `ui/` + `ui/web` + `main.py`,
   Wave 237's scan, 1730 rows / 415 tokens): `shop-billing` 46,
   `artifacts` 44, `swallow` 43, `display` 41,
   `menu` 32, `levitation` 32, `deafness` 31, `vision` 30, `mimic`
   28, `hero-weapon` 26, `steed` 24, `martial` 21, `water` 20,
   `prop-system` 19, `scroll-discovery` 19, `poly` 18, `leash` 17,
   `options` 16, `containers` 16, `mhitm-ad` 15, `sokoban` 15,
   `ironbars` 14.
   THE PLAYABILITY QUEUE: the hero's melee damage pipeline is C's now
   (Wave 236) and monsters now hurt each other with typed damage
   (Wave 237) -- the next most visible pieces for the player are
   `mimic` (the mimics that disguise themselves), `swallow` (the
   engulfer) and `martial` (the Samurai / Monk unarmed bonus).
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
