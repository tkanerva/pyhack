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

**Wave 259 (the mimic-reveal queue -- the seemimic arms across
mthrowu / mhitm / kick / uhitm) LANDED AND VERIFIED.**

- **mthrowu.py `ohitmon`**: the `ismimic` head (C 335: `m_ap_type &&
  != M_AP_MONSTER`), the miss-line gate (C 351), the damage arm's
  `seemimic` before the wake (C 380-381).  The potion arm's
  C 362-363 head stays under the deferred potionhit row.
- **mhitm.py**: the new `_pre_mm_attack` (C 40-72 -- per-actor
  m_ap_type -> seemimic, elif mundetected -> the `reveal` StatusEvent;
  the display tail is the standing no-op), wired into `_hitmm` (C 657)
  and `_missmm` (C 81); `_gazemm`'s own C 746-748 head (the S_MIMIC +
  != M_AP_NOTHING gate); `mdisplacem`'s seemimic arm (C 210-211) +
  `finish_meating` (C 215 -- the STALE `meateating` row closed).  The
  mattackm head's C 327-351 mundetected clear STAYS (C keeps it;
  pre_mm_attack re-clears at the hitmm/missmm sites -- idempotent).
- **kick.py**: `kickdmg`'s C 65-66 seemimic; `kick_monster`'s C
  162-175 reveal head after setmangry (seemimic + mundetected clear +
  "There is an <name> here." / "There is something hidden here." --
  C's a_monnam reduces to `an(mon.name)`, the canspotmon gate to the
  port's `can_see`).  The reveal's map_invisible / newsym pair stays
  deferred (re-tokenised rows at 170-172), so `hidden-monster` does
  NOT retire (its glyph-bookkeeping rows stay open).
- **uhitm.py**: `that_is_a_mimic` (C 6200-6276 -- the documented
  name-arm reductions: Blind / minvis -> generic "a monster";
  M_AP_MONSTER -> `an(mon.name)`; a sleeping / stuck OBJECT- or
  FURNITURE-shaped S_MIMIC -> `an("sleeping <name>")`; else
  `an(mon.name)`; the `omit_wait` prefix drop; seemimic on reveal) +
  `stumble_onto_mimic` (C 6281-6297 -- the stuck arm
  `ustuck is None and not mflee and dmgtype(mdata, AD_STCK) and
  distmin <= 1` as the m_next2u stand-in -> steed.set_ustuck; the wake
  rides the `wake` StatusEvent); the `_hitum` pre-roll stumble head
  (C 254-266's shape; the sensemon / glyph / Protection terms are
  named skips; the gate reduces to `not can_see`).

Ledger **1665 rows / 414 tokens** (FIVE `mimic` + EIGHT
`hidden-monster` rows closed, ONE re-tokenised, ONE `meateating` row
closed -- `meateating` RETIRES into LANDED_SYSTEMS).  16 new pins
(`tests/test_mimic259_pins.py`); EIGHT mutation gates -- SEVEN caught,
ONE masked (the mdisplacem seemimic over a NON-mimic defender:
`finish_meating`'s reset clears the same field -- STRENGTHENED with a
mimic-defender pin, which catches it).  Suite **5095 passed, 64
skipped**; mypy / flake8 / black clean.

**The Wave 258 status + lesson blocks are archived to
`done/HANDOFF-lessons-258.md`** (Wave 259's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**The Wave 257 status + lesson blocks are archived below** (Wave 258's
compaction: that wave is DONE -- read CHANGES.md for the per-wave
detail).

**Wave 257 (the REVIEW.md fixes + the swallow token's retirement --
the surface maw arm, the gulpmm mswallower window) LANDED AND
VERIFIED.**  Step (a): the three REVIEW.md entries landed -- (1) the
`_ad_dgst_mhitm` pet-nutrition gate reads the EATER's `magr.isminion`
(C 4550), not the victim's M2_MINION row flag; (2) `_mdamagem`'s
unconditional `grow_up` tail now grows the `M_ATTK_AGR_DIED` bit on a
NULL return (C 1115-1116, the `_ad_sedu_mhitm` idiom); (3) the minors
-- the C 4542 `DEADMONSTER(magr)` re-read, the sgld message re-grounded
to `_monnam(mdef)` ("the Orc" -- C's `mon_nam` under the `canseemon`
gate is ARTICLE_THE and `do_it` needs `!canspotmon`, do_name.c
863/876; the previous session's "from it." note was WRONG, the
pin re-grounded), the two docstring fixes.  Step (b):
`surface()` (throw.py) gained the `(world, pos)` signature + the
swallowed-hero maw arm (dungeon.c 1766-1770: "maw" / "husk" /
"nonesuch" over `is_animal` / `digests` / `enfolds`); the five callers
threaded; the `dungeon.c 1766-1770 -- needs swallow` row CLOSED.  Step
(c): `_gulpmm` (mhitm.py) sets `world.mswallower` +
`world.suppress_boom` around the `_mdamagem` call (C 909-911, the
`uhitm._engulf_mhitm` precedent -- the swallowed AT_BOOM defender's
blast is CONTAINED), reset in a `finally`; C's position swap (894-907)
is a NAMED DIVERGENCE (display bookkeeping only); the
`mhitm.c 900-912 -- needs swallow` row CLOSED.  Step (d): the
`swallow` token RETIRED (its last two rows closed -- LANDED_SYSTEMS +
out of KNOWN_NEED_TOKENS in the same commit; the oracle test's
unlanded control moved to `mimic`).  Ledger **1691 rows / 415
tokens**.  11 new pins (`tests/test_swallow257_pins.py`); FIVE
mutation gates run, ALL caught.  Suite **5055 passed, 64 skipped**;
mypy / flake8 / black clean.  REVIEW.md emptied.

**The Wave 256 status + lesson blocks are archived to
`done/HANDOFF-lessons-256.md`** (Wave 257's compaction: that wave is
DONE -- read CHANGES.md for the per-wave detail).

**Wave 256 (the swallowed-hero interactions, part 6 -- the mbodypart
ladder, the litroom swallowed arms, monflee's ustuck release, dobuzz's
uswallow head) LANDED AND VERIFIED.**  Step (a): the stale
`read.c 1934-1935 -- needs swallow` rows retired (the arm has been
LIVE since Wave 251).  Step (b): `mbodypart` (polyself.c 1971-2140)
ported into `core/mondata.py` -- the `BodyPart` IntEnum, the 13
part-name tables, `_NOT_CLAWS`, the full special-case ladder; seven
PM anchors added to `mondata_data.py` (PM_AMOROUS_DEMON / JELLYFISH /
KRAKEN / MASTODON / MUMAK / SHARK / VROCK) + the import fix.  The
litroom swallowed arms went LIVE (read.c 2504-2567): the darkening
"even darker in here" line, the lighting `digests` / `is_whirly` /
glistens ladder over `mbodypart(ustuck, STOMACH)`, and C's `no_op`
head (the swallowed clear-area walk is SKIPPED).  Step (c):
`monflee`'s ustuck release (monmove.c 472-473 + release_hero
360-372) -- `world` / `rng` keyword params, the release head runs
BEFORE the flee gate and RETURNS a generator; `_release_hero`
(expels when swallowed / unstuck + "You get released!" when stuck);
callers threaded (monmove._flee_bystander, were.new_were,
steal.stealgold x2, uhitm._known_hitum + C 626's `!engulfing_u`
gate + C 630-632's second release, scrolls._monflee_untimed).  Step
(d): dobuzz's uswallow head (zap.c 4816-4834) -- the swallowed
hero's zap hits `u.ustuck` through ZAP_EFFECTS + the "rips into"
line; the `type < 0` breath no-op pinned.  Ledger **1693 rows /
416 tokens** (`gas-cloud` NEW; `swallow` keeps 2 rows -- the mhitm
`_gulpmm` swap, the throw.py surface maw arm).  22 new pins
(`tests/test_swallow256_pins.py`); SIX mutation gates run, ALL
caught.  Suite **5044 passed, 64 skipped**; mypy / flake8 / black
clean.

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

**Wave 259 (the mimic-reveal queue) lessons**

- **A mutation can be MASKED by a LATER call that clears the same
  field**: the mdisplacem seemimic pin SURVIVED its neuter because
  `finish_meating` (C 215, called right after) clears `m_ap_type` for a
  NON-mimic defender too.  The fix is a STRENGTHENED pin over a MIMIC
  defender (whose disguise `finish_meating`'s `mlet != S_MIMIC` gate
  leaves intact) -- not a fake fixture.  When two arms clear the same
  state, pin the arm through a fixture the OTHER arm cannot reach.
- **The mhitm purity gate (tests/test_mhitm_purity.py) forbids ANY
  Monster-field write in core/mhitm.py** -- the mundetected clear in
  `_pre_mm_attack` must ride the `reveal` StatusEvent (the rules choke
  point applies it), NOT the in-place write.  A direct write fails the
  gate's AST scan.
- **A kick producer's non-yielded tail rides its RETURN value** --
  `run_effects` collects only the YIELDED batches; the "You kick the
  X." / anger lines ride the StopIteration.value, so a kick pin must
  use the `_drive_kick` pump shape (the Wave-249 discipline: collect
  the applied batches AND the return value).
- **The sandbox's `read_text` can lag the workspace** (the Wave-238
  lesson, re-confirmed): a sandbox ledger recount read a STALE
  mhitm.py and disagreed with the tree's own gate by one row.  The
  TREE's gate (`test_skip_markers.py`'s `iter_markers`) is the
  authority -- when a sandbox recount and the gate disagree, trust the
  gate and re-count through it.
- **`an()` carries the article**: never wrap an already-articled string
  in `an()` ("There an an Orc here.").  C's `There("is %s here.",
  a_monnam(mon))` reduces to `f"There is {an(mon.name)} here."`.
- **The `meateating` token retired** (mdisplacem's C 215
  finish_meating call closed its last row); `hidden-monster` and
  `mimic` stay alive (their display / glyph rows remain).

**The Wave 258 lesson block is archived to
`done/HANDOFF-lessons-258.md`** (Wave 259's compaction).

**The Wave 257 lesson block is archived below** (Wave 258's
compaction).

**Wave 257 (the REVIEW.md fixes + the swallow token's retirement)
lessons**

- **A `mon_nam` / `Monnam` call site's rendering depends on the
  VISIBILITY gate around it**: C's `mon_nam(mdef)` under a
  `canseemon(mdef)` gate (uhitm.c 2842-2844) is ARTICLE_THE and
  `do_it` needs `!canspotmon` (do_name.c 863/876) -- so the line can
  NEVER answer "it"; the port's rendering is `_monnam(mdef)` ("the
  <name>").  A previous session's note claimed "from it." -- WRONG;
  the pin was re-grounded to "from the Orc."  Read the gate, not the
  macro name, before re-grounding a name pin.
- **The unconditional `grow_up` tail's NULL is the AGR_DIED arm**
  (mhitm.c 1115-1116): every monster kill through `_mdamagem` feeds
  the eater experience, and a NULL return (the G_GENOD growth death,
  the flat-stat no-row reduction, the dead-eater arm) grows the
  `M_ATTK_AGR_DIED` bit -- the `_ad_sedu_mhitm` idiom
  (`if _ptr is None: agr_died |= ...`).  The draw stream EXPOSES it:
  a spore killed inside an engulfer now spends the grow_up victim-arm
  die (the pin's SeqRng budget grew by one).
- **A signature change to a shared primitive re-grounds EVERY direct
  call site, tests included**: `surface(typ)` -> `surface(world, pos)`
  (the maw arm reads the hero's square) touched five core callers AND
  the test_throw terrain pin (which called `surface(TerrainType...)`
  directly -- re-grounded to the `(world, pos)` shape).  Grep the
  whole tree (core + tests) before renaming a helper's signature.
- **Retiring a token re-grounds the oracle test's synthetic fixtures**:
  the `swallow` token entered LANDED_SYSTEMS, so
  `test_retired_finds_the_rows_whose_machinery_landed`'s "not landed"
  control token had to move off it (to `mimic`) -- the same-commit
  rule's third touchpoint (the map, the tuple, the test fixtures).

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

**Wave 257 tooling notes** (the field guide continues):

- **`filesystem__edit_file` is ALL-OR-NOTHING across the whole
  `edits` list**: when one edit's `oldText` does not match, NONE of
  the edits are written -- and the error's "closest text" shows the
  file's CURRENT line numbers (after the edits already applied in a
  PREVIOUS call).  Copy the `oldText` from the error's closest-text
  dump, not from memory; a line that wraps mid-token (``you(...`` /
  `you(...)`) must be copied character-exact.
- **Do NOT pair `filesystem__append_file` / `edit_file` / `write_file`
  with another tool call in the same block** -- the second call's
  markup leaks into the file as garbage (the ADDITIONAL_INFO rule).
  File writes go ALONE.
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
- this file is ~900 lines: Wave 255 archived the Wave 254 lesson block to `done/HANDOFF-lessons-254.md` (the current + previous wave rule); Wave 253 archived the Wave 252 lesson block to `done/HANDOFF-lessons-252.md` (the current + previous wave rule); Wave 252 archived the Wave 251 lesson block to `done/HANDOFF-lessons-251.md` and the Wave 250 lesson block to `done/HANDOFF-lessons-250.md`; Wave 250 archived the Waves 248-249 status + lesson blocks to `done/HANDOFF-status-and-lessons-248-249.md`; Wave 243 archived the Wave 242 lesson block to `done/HANDOFF-242.md`; Wave 242 archived the Wave 241 status + lesson blocks to `done/HANDOFF-241.md`; Wave 241 archived the Wave 239 status block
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

0. **THE SUITE IS GREEN** -- Wave 256 landed the mbodypart ladder,
   the litroom swallowed arms, monflee's ustuck release and dobuzz's
   uswallow head (part 6 of the swallowed-hero interactions) and ran
   the whole suite: **5044 passed, 64 skipped**; mypy / flake8 /
   black clean; the ledger pin is **1693 rows / 416 tokens**.  Call
   `mypy_check__run_pytest` (no paths) first as the cheap gate.
1. **Read first:** `done/HANDOFF-tooling.md`, this file's §4
   lessons (Wave 256's block is the latest), and the queue in §3.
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
2. **THE WAVE 259 PLAN (the §3 queue): the next playability pick.**
   Wave 258 landed the mimic disguise family (the `mimic` token's
   genesis half: set_mimic_sym / quickmimic / finish_meating /
   seemimic / the deadmimic tail / the search gate).  The remaining
    `mimic` rows (18 live) are the REVEAL / interaction arms -- the
   des.py appear_as arm, the mhitm / uhitm / kick reveal arms, the
   mthrowu miss-line gate, the lock.py door-mimic arm, the shk
   sensemon disjunct.  Cheapest-first picks from §5 item 3's
   histogram:

   (a) THE `mimic` REVEAL ARMS (the most visible monster behaviour
       left): `seemimic` now EXISTS (monmove.py) -- the wave wires its
       call sites: the mhitm pre_mm_attack / gazemm heads (mhitm.c
       40-72 / 746-747), the uhitm that_is_a_mimic / stumble_onto arms
       (uhitm.c 6200-6297), the mthrowu miss-line gate (mthrowu.c
       351 / 380-381), the kick reveal arms (dokick.c 65-66 /
       164-175).  Each is a seemimic call gated on the disguise state
       the wave just landed.
   (b) THE `hero-weapon` STUBS (28 rows -- the weapon.py stubs whose
       implementations live in mthrowu.py; ARCHITECTURE.md item 9).
   (c) THE `steed` (24) / `martial` (21) follow-ups.

   Ask the user or take the mimic reveal queue (a) -- it is the direct
   continuation of Wave 258 and the most visible.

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
   **Wave 252 note:** `mypy_check__run_python`'s `read_text` / `write_text`
are WORKSPACE-relative -- a project file is `pyhack/done/x.md`, NOT
`done/x.md` (a project-relative path silently writes OUTSIDE the repo,
at the workspace root).  Always prefix project files with `pyhack/`.
   **Wave 253 notes:** the ledger recount's RECURSIVE walk (a stack of
   `list_files` dirs over `pyhack/core` + `pyhack/ui` + `pyhack/main.py`)
   is the recipe that matches the pin exactly (231 files, 1708 / 415);
   a flat walk misses `core/levels`.  A mutation gate whose two arms
   answer the same state on the same tile is MASKED -- strengthen the
   pin by making the mutant DIVERGE (move the object off the hero's
   square; make the hero invisible so the mutant must draw).  The
   `mypy_check__run_python` sandbox has no `importlib` -- load
   `tools/list_skips.py` by re-implementing its regexes inline (the
   Wave-253 recount shape) or run the real gate with `keyword=`.
   **Wave 255 notes:** the sandbox's recursive `list_files` walk must
   SKIP non-.py entries whose name contains a dot (a stylesheet /
   data file raises "Not a directory" when pushed on the stack) --
   the guard is `"." not in name`.  A ledger recount that disagrees
   with the hand arithmetic is the TREE's truth: re-count by token
   (the per-token row lists) before editing the pin -- this wave's
   7 closed rows were 5 C spans x (docstring + code-site), and the
   `swallow` token kept 11 live rows (the mhitm / monmove / scrolls /
   zap / throw-surface arms), so the token count STANDS at 415.
   `mypy_check__run_black` reformats the test file too -- re-run
   `run_pyflakes` on it after (the standing rule).

**The pytest runner lag** recurred once (a just-edited test file
   ran as the old version): the standing rule held -- re-run once
   before debugging.
