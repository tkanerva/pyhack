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

**Wave 265 (the REVIEW fix wave) LANDED.**  The uncommitted
`REVIEW.md` (an outside review of Wave 250's swallow system, 9
findings) was verified REAL against the C source (mhitu.c / uhitm.c /
mhitm.c) and every finding was FIXED + pinned in
`tests/test_swallow265_pins.py` (20 pins): the `gulpmu` double-apply
(the bare-DamageEvent-in-the-mswallower-window idiom), the
`touch_petrifies` subject swap (the hero's form petrifies, the
swallower resists), the `mattacku` AT_ENGL gate (C 844-871's
`uswallow || tmp > rnd(20+i)` with C's short-circuit -- no gate draw
while swallowed), the `hmonas`->`_hitum` graft doc line, both
fog-cloud subject fixes (gulpum reads the HERO's form, C 5108;
gulpmu's fog arm gains C 1447-1448's tmp = 0), the rider digest arm
(C 5037-5045: the HERO dies), the small arms (the AD_DREN
`rn2(4)`-truthy polarity, `expels`'s AD_ANY blast query, the AD_BLND
latch + flush-and-resume, the "You feel sick." line, the AD_DGST
totally-digest pair, the lifesave mswallower clear, the unsolid /
amorphous dismount verbs), `gulp_blnd_check`'s uswallow gate + TRUE
return, and the coverage gap (the 20-pin file).  Two companions
landed with the gate: `mattacku`'s `range2` honours C's `monnear` on
the SHARED square (the engulfer sits on the hero's square, C
1310-1312), and `gulpum`'s engulf_target gate skips the terrain walk
on the shared square (the C 811-813 disjunct).  Suite **5150 passed,
64 skipped**; mypy / flake8 / black clean.  Mutation checks: the
double-apply restoration CAUGHT (5 pins); the petrify subject swap
CAUGHT; the AD_DREN polarity CAUGHT (2 pins); the rider-arm
disablement CAUGHT; the gate removal CAUGHT (2 pins).  **No ledger
change** (1656 / 414 stands).  REVIEW.md is marked CLOSED at its
head.

**The Wave 264 status block is summarized in CHANGES.md** (that wave
is DONE -- the poisoned-throw pin, the 2-pin public-API proof).

**The Wave 263 status block is summarized in CHANGES.md** (that wave
is DONE -- the throw-driver recovery, the step.py double-apply fix
and the `_thitmonst` event merge are all landed and pinned).

**The Wave 261 status block is summarized in CHANGES.md** (that wave
is DONE -- read CHANGES.md for the per-wave detail; the opoisoned
cluster, the genesis roll and the 28 re-grounded pins are all
landed).

**The Wave 260 status + lesson blocks are archived to
`done/HANDOFF-lessons-260.md`** (Wave 261's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Wave 259 status + lesson blocks are archived to
`done/HANDOFF-lessons-259.md`** (Wave 260's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Wave 258 status + lesson blocks are archived to
`done/HANDOFF-lessons-258.md`** (Wave 259's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Wave 257 status + lesson blocks are archived to
`done/HANDOFF-lessons-257.md`** (Wave 260's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Wave 256 status + lesson blocks are archived to
`done/HANDOFF-lessons-256.md`** (Wave 257's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Wave 256 status block is summarized in CHANGES.md** (that wave
is DONE -- the mbodypart ladder, the litroom swallowed arms, monflee's
ustuck release and dobuzz's uswallow head are all landed and pinned).

**The Wave 255 status + lesson blocks are archived to
`done/HANDOFF-lessons-255.md`** (Wave 256's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Wave 254 status + lesson blocks are archived to
`done/HANDOFF-lessons-254.md`** (Wave 255's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Wave 253 status + lesson blocks are archived to
`done/HANDOFF-lessons-253.md`** (Wave 254's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Wave 252 status + lesson blocks are archived to
`done/HANDOFF-lessons-252.md`** (Wave 253's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Wave 251 status + lesson blocks are archived to
`done/HANDOFF-lessons-251.md`** (Wave 252's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Waves 203-250 are DONE** -- their status + lesson blocks were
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
(Wave 236), the mhitm elemental / slow / tlpt / curs arms (Waves
238-240) and the poly arm / mon_poly (Wave 241), the slim arm (Wave
242), the dren arm (Wave 243), the stoning arm's mhitu half +
`do_stone_u` + the Stoned state (Wave 244), the brain-eating arm
(Wave 245), the gold-stealing arm (Wave 246), the digestion arm (Wave
247) and the seduction-arm family (Wave 248), the `martial()` kick
family (Wave 249), the swallow system (Wave 250) and the
swallowed-hero interactions part 1 (Wave 251).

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
   started.  **THE NEXT WAVE IS NOT A CHOICE ANY MORE:** the user's
   Wave-200 directive made the PLAN-SKELETON groups 3-8 queue (§4's
   "THE GROUPS 3-8 QUEUE" block) the work order -- read THAT block
   first, not the (stale) a)-d) list below; the older candidates stay
   parked until the groups 3-8 queue is empty.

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

**Wave 265 (the REVIEW fix wave) lessons**

- **`mattacku`'s hit differential reads the ROW's `mlevel`, NOT the
  fixture's `m_lev`** (the purple worm's row carries mlevel 15 ->
  tmp = 30, which no rnd(20) can beat).  A gate pin that wants a
  small differential must `replace(row, mlevel=0)` -- the `Monster.m_lev`
  keyword is read by the kill-XP formula, not by mattacku.  This cost
  three pin iterations; the Tracer would have shown it in one run.
- **C 847-848's short-circuit is a DRAW fact**: the `u.uswallow`
  disjunct skips `rnd(20+i)` ENTIRELY (the digest turn draws no gate
  die).  A port that draws the gate unconditionally shifts every
  swallowed-hero stream by one draw -- the pins' empty-stream
  tripwires caught it.
- **The engulfer shares the hero's square** (C 1310-1312), so
  `monnear` is TRUE at distmin 0: `mattacku`'s `range2` and
  `gulpum`'s engulf_target gate both need the shared-square disjunct
  (the C 811-813 / monnear stand-ins).  Without them the swallowed
  digest turn never reaches the AT_ENGL arm (range2 true) and the
  hero-as-engulfer gate refuses its own square.
- **A mutation check is only as good as its pin set**: the double-apply
  restoration was caught by FIVE pins across both arms + the driver;
  the petrify subject swap by ONE (the tail arm); the AD_DREN polarity
  by TWO (both polarities pinned).  Pin BOTH sides of every lottery.
- **The scratch-probe pattern still pays**: three throwaway
  `tests/test_zz_scratch_w265c.py` runs (Tracer-style monkeypatched
  `_rnd` / `_dice` prints + state dumps) located the mlevel read, the
  short-circuit and the shared-square gate without reading a single
  callee.  The scratch file goes to `.trash` after.
- **An empty grep result is a fact after ONE query** (the standing
  rule): the Wave-264 post-mortem's repeated-`is_undead` loop did NOT
  recur this session -- every grep was issued once and read.

**Wave 264 (the poisoned-throw pin) lessons**

- **The draw order inside thitmonst's hit arm is C's line order**:
  hmon (the weapon die + the poison cluster) -> exercise(A_DEX)
  (C 2267) -> should_mulch_missile (C 2278).  A pin draft that
  budgeted the mulch draw before the exercise draw gets an IndexError
  AT THE MULCH SITE -- read the traceback's last frame (the standing
  Wave-241 note) and re-count C's draws from the source.
- **A thrown poisoned arrow WITH its launcher wielded takes the
  MELEE path's dmgval** (uhitm.c 1069-1092's dispatch: the ranged
  1d2 arm is for non-weapons / thrown WITHOUT the launcher) -- the
  measured rnd(6) (the arrow's wsdam) is the proof, not a 1d2.
- **The Tracer rng pays for itself again**: one run gave the exact
  draw order (and exposed the exercise/mulch swap) with zero
  callee-reading.  The scratch file goes to `.trash` after.
- **A branch-order swap of two arms that read the SAME draws is
  MASKED BY DESIGN** (the poison bonus-vs-deadly arm swap) -- record
  it as a fact; the polarity inversion (`elif not _rn2(rng, 10)`) is
  the mutation that IS catchable, and both pins caught it.

**Wave 263 (the throw-driver recovery) lessons**

- **A DRIVER's output is ALREADY APPLIED -- never wrap it in
  `process_events` again.**  The Wave-262 conversion made `dothrow` /
  `dofire` drivers that pump through `run_effects` themselves; step
  still wrapped them and every DamageEvent landed twice.  The rule:
  when a function becomes a driver, EVERY caller that used to feed it
  through a choke point must drop the choke point (the use_wand /
  uhitm precedent).  The tracer (a `Tracer` rng that logs every
  `(a, b, value)` draw) is the cheap way to find these: the log shows
  the exact draw order AND the applied hp.
- **A generator's RETURN value is invisible to the driver unless the
  driver merges it.**  `_thitmonst`'s vanish arm appends the wake +
  line to its scratch and RETURNS the pair; the pump replaced the
  yielded wake with `[]` and the returned half was dropped.  The fix:
  `return applied + list(_gen_ret[0]), _gen_ret[1]` -- the returned
  events ride the tail.  (The standing Wave-262 rule -- "yield every
  intent batch" -- is the better shape; the merge is the recovery for
  the arms that return instead.)
- **The woken-adjacent-monster pin shape**: when a thrown hit WAKES a
  target that is ALREADY adjacent (the hero threw from the next
  square), the monster phase runs mattacku (to-hit rnd(20+i) + the
  damage die) BEFORE the end-of-turn refill ration -- the presets are
  dieroll, damage die, exercise die, mattacku to-hit, mattacku damage,
  refill ration (SIX draws for the choke-point pin).
- **The volley's final damage amounts carry the hero's combat
  bonuses** (dbon(STR 12) + weapon_dam_bonus): a preset damage die of
  4 lands as 6.  Read the APPLIED amount, not the die.
- **The `alive_before` snapshot removal is MASKED in the single-monster
  fixture** (the goblin dies THIS shot, so the snapshot and the
  whole-world scan agree) -- a masked mutation needs a SECOND monster
  that was already dead before the volley; recorded as a fact, not
  chased (the abort's own removal IS caught).

**Wave 260 (the opoisoned cluster) lessons**

- **C's poison gate is inside the `thrown == HMON_THROWN` arm**
  (uhitm.c 1048-1063): a MELEE weapon hit never sets ispoisoned -- a
  hero swinging a poisoned dagger in melee does NOT poison.  The pins
  must drive `_hmon_hitmon` with `thrown=HMON_THROWN` (the private
  generator through `run_effects`); the public `uhitm()` entry always
  passes HMON_MELEE, so no public entry reaches the gate yet (the
  throwing-wave integration -- noted for the next wave).
- **A hand-built Item MUST set `owt`** (C's mksobj sets it; the
  default 0 makes the consume lottery's `nopoison = max(10 - owt//10,
  2)` read the wrong width and the poison draw mis-budget).  The
  arrow's table unit weight is 1 -> nopoison 10.
- **The `rn2(10)` poison fork is C's**: `else if (rn2(10)) dmg +=
  rnd(6); else poiskilled` -- the 9-in-10 bonus, the RARE 1-in-10
  deadly.  An inverted `elif not _rn2(...)` fires poiskilled 9-in-10
  (the wave's first draft had it; the pins caught it).  Read the C
  arm's polarity before writing a lottery.
- **A poison kill tops the damage up to the monster's hp** (the
  poiskilled arm's xkilled dies OUTRIGHT even when the weapon damage
  alone would not land) -- `amount = mon.hp` when poiskilled, and the
  death-hook draws (the kill-XP level-up's newpw) ride the driver's
  pump AFTER the producer's stream, so a kill pin's budget stops at
  the producer's last draw.
- **The mkobj genesis roll (C 886-887) is DEFERRED, not ported**: the
  1-in-100 `rn2(100)` re-shuffles every seeded world's stream (it
  broke 28 crowd-and-trap pins).  The deferral pin uses a CountingRng
  over a POISONABLE weapon (an arrow -- a dagger's positive subtyp is
  OUTSIDE the shuriken..bow band and short-circuits C's &&, so the
  roll is never spent on one) and asserts the draw count is the
  pre-deferral stream (the genesis roll would add one draw).
- **A mutation that is SEMANTICALLY EQUIVALENT is masked, not a pin
  gap**: removing the `thrown == HMON_THROWN` conjunct from the melee
  poison gate changes nothing, because `_hmon_hitmon_weapon` only
  routes ammo / missile to the melee path when `thrown == HMON_THROWN`
  -- record it as a fact (the house rule), do not chase a pin.
- **`is_poisonable`'s band is the shuriken..bow SKILL band** (the
  thrown / launched weapons): a dagger (positive subtyp) is NOT
  poisonable; an arrow / bolt / shuriken / dart is.  The genesis roll
  and the melee gate both read it.

**The Wave 258 lesson block is archived to
`done/HANDOFF-lessons-258.md`** (Wave 259's compaction).

**The Wave 257 lesson block is archived below** (Wave 258's
compaction).

**The Wave 256 lesson block is archived to
`done/HANDOFF-lessons-256.md`** (Wave 257's compaction: that wave is
DONE -- read CHANGES.md).

**The Wave 255 lesson block is archived to
`done/HANDOFF-lessons-255.md`** (Wave 256's compaction: that wave is
DONE -- read CHANGES.md).

**The Wave 252 death-hook lesson (the one that still binds) is
repeated here in one line**: the port's death hook fires BEFORE the
caller's `corpse_chance`, so a CONTAINED blast (a spore dying inside
an engulfer) rides `World.suppress_boom` -- the driver sets the flag
around the forced kill, the hook reads + clears it.  (`SeqRng.randint`
pops the preset VERBATIM -- read the rng class before budgeting; the
full Wave-252 block is in `done/HANDOFF-lessons-252.md`.)

**The Wave 248-249 lesson blocks are archived to
`done/HANDOFF-status-and-lessons-248-249.md`** (Wave 250's
compaction: those waves are DONE -- read CHANGES.md).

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

**The Wave 257 tooling notes are archived to
`done/HANDOFF-lessons-257.md`** (Wave 260's compaction).

- **`rust__read_source_lines` is the partial-read tool** (the
  `filesystem__read_file` head/tail is limited); give the FULL span
  with `context_before` / `context_after` to avoid repeat calls.
- **An identifier that does not exist is a fact after ONE empty
  grep; never re-issue with spelling variants** (the Wave-244
  post-mortem's rule, re-confirmed by Wave 256's "Demonlord" loop).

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

   **Wave 250 notes:** the `mypy_check__run_python` sandbox has NO
   `os` / `pathlib` / `glob` / `importlib` / `subprocess` -- the
   ledger recount is a plain `read_text` + `MAYBE_RE.match` loop over
   an explicit file list (the fastest shape; ~230 files is fine).
   `filesystem__move_file` CAN move a file out of the repo (to
   `/Users/topik/llm_workspace/.trash`) when the delete tool refuses
   (no confirmation possible); `mypy_check__run_python`'s
   `rename_file` cannot (path-outside-project-root refusal).  A
   `print()` inside a generator's arm is visible in the pytest
   "Captured stdout" section -- the reliable runtime-state probe
   (the debug-test pattern: `assert False, str(facts)`).  The
   mutation-check RESTORE must be verified with a read-back in the
   SAME script (a parallel restore can silently fail).

**Housekeeping (every wave):**

- keep this file to these 5 sections; §2 carries the CURRENT wave (and
  at most the previous one) -- per-wave history goes to CHANGES.md;
- keep every PLAN status header and `done/README.md`'s tables in sync
  in the same commit; the per-wave definition of done is
  ARCHITECTURE.md's "Definition of done for a wave";
- `nethack_index/INDEX.md` is regenerated when the wave changed the
  pyhack tree (still open -- see §4's tooling note);
- this file stays near 800 lines: EVERY past wave's status + lesson
  blocks live in `done/HANDOFF-*.md` (one file per compaction wave,
  listed in §2's archive pointers) -- the current + previous wave only
  stay here; Wave 264 compacted the Waves 256-263 blocks out.

0. **THE SUITE IS GREEN** -- Wave 265 landed the REVIEW fix wave
   (the nine swallow findings fixed + the 20-pin
   `tests/test_swallow265_pins.py`; no ledger change): **5150 passed,
   64 skipped**; mypy / flake8 / black clean; the ledger pin is
   **1656 rows / 414 tokens**.  Call `mypy_check__run_pytest` (no
   paths) first as the cheap gate.
1. **Read first:** `done/HANDOFF-tooling.md`, this file's §4
   lessons (Wave 265's block is the latest), and the queue in §3.
   Group 3 is COMPLETE; group 4 is DONE except its window half; the
   `roles` sweep, the `justpicked` state, the movement multiplier,
   the crystal-ball parity wave, the hero-invisibility state (Wave
   232), the hero-position memory (Wave 233), the mhitm elemental
   trio (Wave 238), the mhitm slow / tlpt pair + the "avoids harm."
   message (Wave 239), the curs arm (Wave 240), the poly arm /
   mon_poly (Wave 241), the slim arm (Wave 242), the dren arm
   (Wave 243), the stoning arm's mhitu half + `do_stone_u` + the
   Stoned state (Wave 244), the brain-eating arm (Wave 245), the
   gold-stealing arm (Wave 246), the digestion arm (Wave 247), the
   seduction-arm family (Wave 248), the `martial()` kick family
   (Wave 249), the swallow system (Wave 250), the swallowed-hero
   interactions parts 1-6 (Waves 251-256) are DONE.  **The `mhitm-ad`
   family is COMPLETE** (all 40 arms + the dispatch landed).
2. **THE NEXT PLAN (the §3 queue): the next playability pick.**
   Wave 265 CLOSED the REVIEW.md residue (all nine swallow findings
   fixed + pinned; the review is marked CLOSED).  Cheapest-first
   picks:

   (a) A thrown-DAGGER poison pin (the non-ammo side of the Wave-264
       wiring -- the dagger's `throwing_weapon` +2 to-hit and the same
       poison cluster; the fixture is Wave 264's minus the launcher and
       bow skill).  THE DAGGER IS NOT POISONABLE (the shuriken..bow
       skill band, the Wave-260 fact) -- the pin's premise is the
       melee-path poison gate NOT firing (C's `thrown == HMON_THROWN`
       conjunct, uhitm.c 1048-1063): a melee dagger swing never sets
       ispoisoned; prove the negative + the +2 to-hit.
   (b) THE `hero-weapon` STUBS (the weapon.py stubs whose
       implementations live in mthrowu.py; ARCHITECTURE.md item 9).
       Read `core/weapon.py`'s stub list docstring +
       `core/mthrowu.py` first; the wave shape is the ARCHITECTURE
       "one home per C function" item -- give each stub its real
       home, keep the stub as a delegator where a caller still reads
       it, and pin the moved behaviour.
   (c) THE `steed` (24) / `martial` (21) follow-ups (the ledger
       histogram rows named in §5 item 3).
   (d) The swallow system's remaining named skips (the `swallow` token's
       43 rows -- the leash arms, the snuff_lit loops, the
       swallowed(1) display; most need unported machinery).

   Run the standing gates (mypy -> pyflakes -> black -> pytest ->
   whole-suite, mutation-check every new pin, recount the ledger with
   the strict recursive-walk recipe), then update HANDOFF §2/§4/§5 and
   CHANGES.md, and commit.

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
   reel-back (Wave 249), the mimic disguise family landed (Wave 258
   -- set_mimic_sym / quickmimic / seemimic) and the mimic-reveal
   queue landed (Wave 259 -- the seemimic arms across mthrowu / mhitm
   / kick / uhitm, so a disguised monster is now un-mimicked by every
   attack / kick / stumble) -- the next most visible pieces for the
   player are the `hero-weapon` stubs and the `swallow` engulfer's
   remaining arms.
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
8. **Tooling notes:** the standing field guide is
   `done/HANDOFF-tooling.md` (READ IT before the first tool call).
   The per-wave addenda (Waves 230-255: the sandbox's missing
   modules -- no `os` / `glob` / `pathlib` / `importlib` /
   `subprocess` / imports at all; the `list_files` workspace-relative
   paths + the dot-guard; the read_text/write_text workspace-prefix
   rule; the pytest-runner lag; the strict ledger regexes; the
   mutation-restore read-back rule; the flat test-helper import rule;
   the black re-write rule) are archived in
   `done/HANDOFF-tooling-addenda-230-255.md` -- read it before a
   wave that touches the ledger or runs mutation checks.
   **Wave 264 note:** `mypy_check__run_python`'s sandbox has NO
   imports at all -- a scratch probe must be a real test file
   (`tests/test_zz_scratch_*.py`, run with `paths=`, moved to
   `/Users/topik/llm_workspace/.trash` after).  A Tracer rng that
   logs every `(a, b, value)` draw is the cheapest draw-order probe
   (the Wave-263 pattern, re-confirmed: one run exposed an
   exercise-vs-mulch draw-order error in a fresh pin draft).

**The pytest runner lag** recurred once (a just-edited test file
   ran as the old version): the standing rule held -- re-run once
   before debugging.

**Wave 263 tooling note -- the reusable TRACER rng.**  The cheapest
   draw-order / double-apply probe is a `Tracer` class injected as the
   rng: it logs every `(a, b, value)` (and `("rn2", n, value)`) draw
   into a list, and the test ends `assert False, f"log={rng.log}
   hp={...} msgs={...}"`.  One run shows the EXACT draw order AND the
   applied hp / messages -- enough to re-ground a pin or find a
   double-apply without reading a single callee.  (The scratch file
   goes to `.trash` after: `test_zz_scratch_w263{,b}.py`.)
