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

**THE IMMEDIATE TASK: none -- the review-fix wave LANDED.**
`PLAN-REVIEW-FIX.md` is executed (4 fidelity fixes + nits, 8 new
pins in `tests/test_engrave_command.py`, gates green; see the
session note below).  Resume the work order: **NEXT: phase D**
(spell.c's cast path + the 5.0 spells).

**THE WORK ORDER: PLAN-ITEMS** -- gap-matrix row 9 (Items & objects)
made DEEP (`PLAN-ITEMS.md`).  Landed so far: **Phase 0** (the ledger
truth + the `core/write.py` home), **Phase P** (the `getlin` TEXT
question), **Phase A** (the potion quaff ladder, portable half +
tails), **Phase B** (the dip / mix half), **Phase C** (the spellbook /
memory / menu half -- code, then its test wave: 40 new pins + the
`learn()` C-383 fidelity fix), **Phase I** (the discoveries listing --
`core/o_init.py`'s `discoveries_lines` + the sort / relic machinery,
15 new pins, the `disco-list` token retired, ONE new `sortloot` row
open), **Phase G** (the magic marker's write ladder -- `core/write.py`'s
`dowrite` + the MAGIC_MARKER apply arm, 22 pins, the `write-command`
token retired), **Phase F1** (the engrave gates + the small half --
11 gates ported into `core/engrave.py`, `read_engr_at` re-homed from
`core/pickup.py`, 22 pins, 12 ledger rows closed).  **Phase F2 LANDED**
(the engrave command: `doengrave` + `engrave` + the ctx helpers +
`EngraveCommand` + the `E` key, 20 pins).  **NEXT: phase D** (spell.c's
cast path + the 5.0 spells, M); then **E** (read.c `doread`, C read);
**H last** (needs PLAN-EQUIPMENT phase A).
PLAN-STATE stays the fallback; PLAN-EQUIPMENT is the companion plan
(only phase P shared).  The groups 3-8 queue is PARKED behind these.

**Phase status vs the plan's chain** (`0 -> P -> {A, C, F, G, I}`,
`A -> B`, `C -> D`, `C -> E`, H last): 0 LANDED, P LANDED, A LANDED,
B LANDED, C LANDED (code + tests), I LANDED, G LANDED, F1 LANDED,
F2 LANDED (the engrave command; `engrave` token retired).  Remaining:
D (the cast path + 5.0 spells), E (read.c doread + text tables), then
H1-H3 (zap.c) and J (closure sweep).

**Suite / ledger as of the review-fix wave:** 5581 passed / 64 skipped; ledger
pin **1808 rows / 448 tokens** (the `engrave` token's last 3 rows
CLOSED + 2 opened (unchanged by the review-fix wave): the doengrave altar / grave named skips at
engrave.c 1022 / 1030-1036 -- standing `prayer` / `grave` tokens);
mypy + pyflakes clean.

**SESSION NOTE (the review-fix wave -- LANDED and committed):**

`PLAN-REVIEW-FIX.md` §1-§7 executed in order: (1) the towel
`de.dengr` gate moved out of the `!Blind` branch (C 870 is
unconditional) -- pinned blind + sighted + MARK; (2) `_zappable`
now returns `(events, ok)` and prints C 2532's wrest line at C 798
-- and the review surfaced the inverted wrest lottery underneath
(the port refused on `not rn2(121)`, C refuses on a NONZERO roll;
only a 0 wrestles), pinned both sides + the C 1109 wand-to-dust
tail; (3) `BUFSZ = 256` (global.h:397) now backs the occupation's
`space_left` (C 1463) and the ported C 1184-1189 "no room" arm
(as the `elif` of the `c == 'n' || Blind` block) -- pinned at 255
and 254, plus the occupation's 255 truncation; (4) the thrice-
written getlin-cancel tail collapsed into `_getlin_cancel`.
Nits: `W_WEP` to the top-level import (`core.objects` re-exports
it), sync-hazard comment at `_engrave_type_for`, house-note at
`_mon_nam`, literate `!...literate++` split documented.  Mutation
checks killed the towel pin (blind DUST + MARK), the wrest pin,
and the occupation-room pin respectively.  Ledger untouched
(1808 rows / 448 tokens).  Gates: mypy clean, pyflakes clean,
black run, full suite **5581 passed / 64 skipped**.

**SESSION NOTE (the phase-F1 wave -- LANDED and committed):**

- `core/engrave.py` gained the gates + the small half:
  `can_reach_floor`, `cant_reach_floor`, `sengr_at`, `u_wipe_engr`,
  `engr_can_be_felt`, `freehand`, `stylus_ok`, `u_can_engrave`,
  `read_engr_at` (re-homed from `core/pickup.py`, which now
  delegates; its E_ENGRAVE / BURN arms carry C 339/345's real
  `!Blind || can_reach_floor` guard -- the previous draft's
  "C's TRUE here" comment was WRONG and is fixed + two-sidedly
  pinned), `see_engraving`, `feel_engraving`.  `core/throw.py`
  wires `u_wipe_engr(world, 2, rng)` after the zero-direction
  refusal (the dothrow.c 138 row).  `core/types.py` gained `is_ice`.
- `tests/test_engrave_gates.py` (22 pins).  The F1 wave was left
  uncommitted and test-red by the previous session; this session
  fixed its two failures: the bare `u = you(hero)` alias (the
  scanner needs `you(hero).field` spelled out -- and a plain local
  `stuck = you(hero).ustuck` is fine for the mypy-narrowed lookup)
  and the ledger pin (1821 -> 1809, tokens stay 449; the `engrave`
  token keeps its 3 F2 rows, so it does NOT retire yet).
- **Open verification items for F2** (from the previous session's
  notes):
  - RESOLVED this session: `read_engr_at`'s guard was unfaithful
    (the comment claimed "C's TRUE here"); the port now runs
    `can_reach_floor(world)` behind `not blind or ...` at C 339/345,
    pinned two-sided (blind+sensed on plain floor; blind+levitating
    NOT sensed).
  - When F2 closes the `engrave` token's last 3 rows: drop it from
    `KNOWN_NEED_TOKENS` and add it to `LANDED_SYSTEMS` in the SAME
    commit (the drift tripwire fails on either half).  Note
    `tools/list_skips.py` already lists `engrave` in
    `LANDED_SYSTEMS` while the comment says it stays in
    `KNOWN_NEED_TOKENS` -- the drift test passes today, but confirm
    the mechanics when the rows land.
- **TOOLING (this session):** `rename_file` WORKS for
  `.trash/...` targets (the earlier `NameError: shutil` is gone);
  the sandbox is project-root-bound so `../.trash` fails -- use
  `.trash/`.  `simplegrep__grep`'s `after` parameter re-returns the
  same span; use `rust__read_source_lines` with an explicit full
  span instead.
- **READ FIRST for the next wave (F2):** `PLAN-ITEMS.md` §5 phase F
  (the command half: `doengrave` 961-1285, `engrave` 1288-1515, the
  ctx helpers 545-931; the `E` key in both front-ends), the 3 SKIP
  rows at the top of `core/engrave.py`, `NetHack/src/engrave.c`
  spans via `nethack_index/symbols/*.json`, `core/commands.py` +
  `core/step.py` (the command plumbing -- the `E` arm), `ui/console.py`
  + `ui/web/server.py` (the front-end keys; the phase-G `dowrite`
  ladder is the TEXT-question precedent).  The prerequisites are all
  confirmed: `place.goodpos`, `props.has_property` +
  `Prop.LEVITATION/FLYING`, `rules.apply_blind`, `invent.useup`,
  `experience.more_experienced`, `mondata.nohands/cantwield`,
  `hacklib.mungspaces/is_blind`, `you(hero).uconduct.literate` +
  `world.conduct_log`, `ObjType.MAGIC_MARKER/TOWEL`,
  `weapon.is_blade/is_wet_towel/dry_a_towel`, `scrolls.wand_explode`.
  The WAN-sfx arm (`doengrave_sfx_item_WAN`) can stay a named skip.
  The `engrave` occupation (C 1288-1515) runs inside one call (the
  port has no occupation stack -- a documented divergence).

## 2R. SESSION NOTE (the F1/F2 review -- CLOSED by the review-fix wave)

The three commits `645b935` (F1), `14ae7b7` (F2), `ed4b5bd` (docs)
were reviewed line-by-line against `NetHack/src/engrave.c` and
`zap.c` 2527-2536.  `PLAN-REVIEW-FIX.md` carried the fix plan (4
fidelity bugs + 6 nits); the next session executed it -- see the
review-fix session note at the top of §2.  The wave's structure
was sound (the ctx collapse, the prompt-helper split, the
occupation-as-generator shape, the ledger mechanics).

## 2c. SESSION NOTE (phase F2 -- the engrave command -- LANDED)

The F2 wave was left UNCOMMITTED by the previous session (all 8 code
files + the CHANGES.md entry done, HANDOFF untouched).  This session
verified it end-to-end and landed it:

- **Code (verified, black-formatted, committed):** `core/engrave.py`
  gained the command half -- `_DoengraveCtx` (C struct 9-40),
  `_ctx_init` (545-581), `_sfx_item_wan` (583-744; the `zapnodir` +
  WAN_POLYMORPH random-text arms are named skips), `_wan_vanish`,
  `_zappable` (zap.c 2527-2536, WAND_WREST_CHANCE 121), `_sfx_item`
  (746-898), `_ctx_verb` (900-931), `_engrave_occupation` (the C
  occupation 1288-1515 as a generator), `doengrave` (961-1285), and the
  pure prompt helpers `engrave_prompt` / `engrave_add_question`.
  `EngraveCommand` in `core/commands.py`; the step arm (the doapply
  house shape -- ECMD_OK / ECMD_FAIL early-outs spend no turn); the `E`
  key in both front-ends (console `_engrave_confirm`, web
  `_engrave_yn_step` / `_engrave_text_step`).
- **Ledger:** 1809 -> 1808 rows / 449 -> 448 tokens.  The `engrave`
  token's last 3 rows CLOSED; it left `KNOWN_NEED_TOKENS` and its
  `LANDED_SYSTEMS` entry is now the oracle (same commit, both halves).
  2 NEW rows opened, both standing tokens: `prayer` / altar_wrath
  (engrave.c 1022) and `grave` / disturb_grave (1030-1036).
- **Tests:** `tests/test_engrave_command.py` (20 pins: the gates, the
  cancels, the bare finger / marker / wand-of-digging / dagger /
  diamond ladders, the refusals, the 'q' Never mind, the overwrite,
  the literate conduct, the mix-up lottery, the prompt helpers, the
  step-arm turn spending).
- **Gates:** mypy exit 0; pyflakes clean; black run; full suite
  **5573 passed / 64 skipped**.
- The previous session's leftover `.trash_f2_*.py` scratch files were
  already gone from the tree at session start (no recovery owed).

**READ FIRST for the next wave (phase D):** `PLAN-ITEMS.md` §5 phase D
-- spell.c's `percent_success` (2172-2292) lifted whole,
`spell_skilltype` (855-859) + `skill_based_spellbook_id` (863-906)
(the `You.skills` state exists -- `core/weapon.py`'s `skill_level`, so
this is a RE-GROUNDING wave: `test_spells.py`'s 100-sided boundary
pins move deliberately with C's span cited at each pin), the command
trio `docast` (819-829) / `rejectcasting` (686-708) / `dowizcast`
(786-815), and the 5.0 spells `cast_protection` (1103-1177),
`cast_chain_lightning` (1002-1100) + `propagate_chain_lightning`
(951-1000), `spell_backfire` (1180-1217).  The aimed spells
(`spell_aim_step` 1606-1615, `throwspell` 1654-1702, `tport_spell`
1706-1757, ...) are a SEPARATE new token `spell-targeting` -- they can
ride D or split; the plan lists them under phase D.  Then phase E
(read.c `doread` + the text tables -- the port's `read_scroll` is C's
`doread` fused with `seffects`; E splits them).

## 2a. SESSION NOTE (the REVIEW fix wave -- the rnl gate, the 'c' sort,
## the clobber pin, the nits -- LANDED)

The six review passes (HANDOFF-REVIEW.md, now CLOSED as a review) left
a fix queue; this wave executed it:

- **Recipe 1 -- the `rnl` gate inversion (FIXED).**  write.py's
  knowledge gate and Blind gate dropped the `not` (C write.c 319-321 /
  342 refuse on a TRUTHY rnl).  The three luck pins re-grounded to
  C's polarity with swept seeds (refusal: g2 @ uluck +10; override
  pass: luck0 @ uluck +10, rnl(15) = 0; blind fail: blind3_0 @
  uluck -5, rnl(3) = 2), the docstring drift corrected (uluck +10 ->
  adjustment **+3**, rnd.c's 8..10 band, not +4), and a new
  DIRECTION pin (`test_the_good_luck_override_passes_the_knowledge_
  gate`) whose death on the pre-fix code is the mutation tripwire.
- **Recipe 2 -- the 'c' sort (FIXED).**  o_init.py's class walk now
  sorts each class's block under 'c' (C 831-835's per-class
  `disco_output_sorted` flush); test_discoveries.py's 'c' pin
  re-grounded to the sorted-per-class order
  (`["  healing", "  protection", "  warning"]`) in the same wave.
- **Recipe 3 -- the clobber pin (REWRITTEN).**  The doubled-prefix
  "scrollscroll of fire" never stripped (the no-match arm only); the
  pin now writes SCR_FIRE by its REAL name ("scroll fire" strips to
  "fire"), so the C 161-163 save arm fires, the C 182 clobber guard
  skips SCR_EARTH's known uname (no deferral draw), and C 202
  PROCEEDS (deferred = SCR_FIRE, an unknown scroll by name -> the
  knowledge gate's rnl(15) draw, good luck passes it).  The docstring
  now tells the truth about C (the old one claimed C refuses -- C
  162 sets real AND deferred together).
- **The nits batch (DONE).**  write.py: the fanfic draws go through a
  local `_rn2(rng, 3)`; the literate conduct line logs `an(typeword)`
  ("a scroll", C 246-247) + a pin; the other three novel-lottery
  combinations pinned; test_write.py's local `_Seq` replaced with the
  variadic `conftest.SeqRng` (the second `_Seq` the uncommitted
  diff had added is gone with the rewrite).
- **Gates:** full suite **5531 passed / 64 skipped** (33 s); mypy
  exit 0; pyflakes clean on the four changed files; black run after
  flake8 (two E203 slice-bound sites bound to names per the standing
  rule).  No SKIP: rows opened or closed (no ledger edit needed).
- **Still open from the review:** the `\` command binding for
  `discoveries_lines` (landed but unreachable -- schedule it, don't
  let it ride); REVIEW.md's stale CLOSED header over the wave-250
  swallow body (finding 5 -- not urgent, no one is touching
  mhitu/uhitm files); the four untracked leftovers (`.probe_a`,
  `.sandbox_probe`, `core/o_init.py.new`,
  `tests/test_zz_scratch_corder.py`) still need the manual shell
  `mv` to the workspace `.trash`.




- `core/o_init.py` gained the discoveries listing as a PURE formatter
  (`discoveries_lines`, the invent.display_inventory pattern), the
  sort machinery (`DISCO_ORDER_LET` / `disco_sort` / `_sort_lines` /
  `oclass_to_name` / `get_sortdisco`), the relic half (`UNIQ_OBJS` /
  `_uniq_discovered` / `disco_fmt_uniq`) and `ObjTables.discosort`
  (the port's flags.discosort, default 'o').  No new command class
  yet -- the plan called for a render, and the front-end binding can
  ride the next wave (phase G's `write` command touches the same
  command surface).
- The sortloot ('s') order is a NAMED SKIP: `sortloot_descr`
  (o_init.c 566-591) needs `loot_classify`, which the port lacks;
  the 's' order renders in discovery order.  ONE new ledger row
  (`sortloot` token); the six `disco-list` rows closed and the token
  retired in the same commit.
- `tests/test_discoveries.py` (15 pins).  The mutation check caught
  a MASKED sort pin (the discovery order had been accidentally
  alphabetical) -- strengthened to a non-alphabetical discovery
  order, then the mutation died.  House lesson: when a sort pin uses
  items whose discovery order already matches the sorted order, the
  mutation is masked by construction.
- READ FIRST for the next wave: `PLAN-ITEMS.md` §5 (phase G:
  write.c's `dowrite` 13-418 + the `write` command; phase F:
  engrave.c 51-64 / 187-406 / 473-931 / 961-1763 / 1786-1790),
  `core/write.py` (phase 0's home -- G fills it), `core/engrave.py`
  + `core/scrolls.py`'s engrave section (F), the C spans via
  `nethack_index/symbols/*.json`.
- **TOOLING NOTE (for the next session):** the sandbox's
  `rename_file` is BROKEN this session (`NameError: shutil` -- the
  host function's own import is missing), and there is no delete.
  The empty draft `core/o_init.py.new` (overwritten to zero bytes,
  NOT committed) is still in the tree; the next session should move
  it to `/Users/topik/llm_workspace/.trash` by hand (shell) and
  delete it.  `rust__read_source_lines` works for partial reads of
  workspace files; the C clone reads fine at `NetHack/src/...`.
- **Suggested pick for the next session: phase G (M effort)** --
  `dowrite` (write.c 13-418): the "What type of scroll...?" TEXT
  question (phase P landed), the scroll-type ladder, the inscription
  write.  Phase F (engrave, M) is the biggest of the three -- save
  it for a full wave.

**The prior work order (the fallback queue): the groups 3-8 queue
(PLAN-SKELETON)** -- PLAN-APPLY is COMPLETE (Wave 279).  The queue's
residuals are the Dec-2026 survey residuals (getpos window half, botl
windowport/hilite, mcastu invisibility arms, `zap_over_floor` water /
ironbars halves) and the `steed` / `martial` follow-ups.  Waves
280-288 history is archived to `done/HANDOFF-status-280-288.md`.

## 2b. SESSION NOTE (phase G -- `dowrite` -- LANDED)

- `core/write.py` filled (the phase-0 home): `cost` (write.c 13-57),
  `write_ok` (60-70), `write_prompt` (103-105/126), `new_book_description`
  (394-418), `dowrite` (73-385) in C's exact order.  Three named
  skips opened: check_unpaid (`shop-billing`), svp.plname (`plname`),
  hold_another_object (`hold-another-object`).
- The MAGIC_MARKER apply arm (apply.c 4362-4364) routes through
  `core/apply.py` -> `write.dowrite`; `ApplyCommand` gained
  `paper_id` / `write_text`; `core/step.py` passes them; the console
  (`ui/console.py::_apply_confirm`) and web (`ui/web/server.py`)
  ladders ask the write-on question then the TEXT question.
- `tests/test_write.py` (22 pins: the wave's 17 + 5 follow-up luck /
  blind gates).  Mutation checks killed: the blank check, the
  dry-marker gate, the knowledge gate, the Blind gate.
- **House lessons (this wave):** the match range is the PAPER's class
  (novel / Book-of-the-Dead need a blank SPELLBOOK); `useup` deletes
  the item from `world.items`; the draw order is actualcost(265)
  THEN exercise(267); `SeqRng` has no `rnl`, so luck pins use
  `core.rnd.Rng`.  Luck direction (FIXED in the fix wave, see the
  session note below): C write.c 313-321 / 342 refuse when `rnl` is
  TRUTHY (`&& rnl(...)`, `Blind && rnl(3)`); the port had the gates
  inverted (`and not rng.rnl(...)`) and the fix wave dropped the
  `not` at both sites (write.py's knowledge + Blind gates) and
  re-grounded the pins to C's polarity -- good luck (uluck +10 ->
  adjustment +3 per rnd.c's 8..10 band) now biases rnl toward the
  override PASSING; the by-descr
  match reads the LIVE `tables.descr` (the description shuffle moves
  labels -- SCR_FIRE is "ZLORFIK" in a fresh world, not the static
  "ANDOVA BEGARIN"), so pins read the descr from the table.
- **TOOLING NOTE:** `rename_file` is still broken (`NameError:
  shutil`); the empty `core/o_init.py.new` leftover still needs
  manual shell removal (move to `/Users/topik/llm_workspace/.trash`).
  Do NOT pair `write_text` with other tool calls in one block (the
  second call's markup leaks into the file).
- **READ FIRST for the next wave (phase F):** `PLAN-ITEMS.md` §5
  (phase F spec: engrave.c 51-64 / 187-406 / 473-931 / 961-1763 /
  1786-1790 -- `doengrave` + the context helpers + the `E` command),
  `core/engrave.py` (the existing wipeout_text / wipe_engr_at home),
  `core/scrolls.py`'s engrave section, `NetHack/src/engrave.c` spans
  via `nethack_index/symbols/*.json`.

## 3. Files to read first (for the next wave)

1. **`PLAN-ITEMS.md` §5** -- the phase specs (F2 LANDED -- engrave.c's
   `doengrave` / `engrave` / the ctx helpers / the `E` command are in
   `core/engrave.py`; NEXT: D -- spell.c's cast path, then E: read.c's
   doread + text tables).  §6's dependency graph and §7's per-wave
   gates bind.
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
   writing its row.  Check the CURRENT ledger rows before adding a row;
   reuse a STANDING token when one fits.  A new token goes in
   `KNOWN_NEED_TOKENS`; a token whose last row closes goes to
   `LANDED_SYSTEMS` (keyed by token) and out of `KNOWN_NEED_TOKENS` in
   the SAME commit (the drift tripwire fails on either half).
4. **The mutation-check discipline (§4) applies to every new gate**:
   neuter it, run the keyword, restore, re-run.  Run the WHOLE new
   suite's keyword for the check, and finish with the no-paths
   whole-suite run before declaring the round green.  A masked mutation
   needs a STRENGTHENED pin.

## 4. Key discoveries (lessons that still bind)

**PLAN-ITEMS phase C lessons (this wave)**

- **C's `learn()` exercises A_WIS UNCONDITIONALLY at 383** -- the port
  had it inside the new-spell arm only.  Verified against
  `NetHack/src/spell.c`: 383 is before the memory-scan branch, 412 is
  inside the refresh arm.  When a C draw looks arm-local, check whether
  it sits above the branch.
- **`SeqRng` has no `rnd` method** -- draw-heavy paths (`mkundead` /
  `makemon`) need the seeded `core.rnd.Rng` (`Rng(b"seed")`), not
  `SeqRng`; assert structure, not exact event lists, on those.
- **`nomul_zero` emits a `StatusEvent("wake")`** -- teleport event
  lists include it between the two messages.
- **`delobj` does NOT clear `item.carrier`** -- pin absence from
  `world.items` / the pack, not the carrier field.
- **Blessed-deadbook pacify needs an explicit `vision_recalc(w)`**
  before `can_see` works in tests.
- **`make_monster` needs `hp`/`max_hp`/`ac` for kinds absent from
  `MONSTER_STATS`** (e.g. a ghost: `mdata=MONS[PM_GHOST]`).

**PLAN-ITEMS phase A lessons**

- **The `you(mon)`-alias scanner does NOT accept `hero = you(actor)`
  then `hero.field`** -- only a direct `you(actor).field` access
  passes; write the accessor at every read site.
- **`apply_blind`'s 0-duration arm must CLEAR, not `max()`** (C's
  `set_itimeout(&HBlinded, 0)` zeroes the counter); same SET semantics
  for `apply_stoned`.
- **The `_PotionNothing` marker is PRIVATE to `core/potions.py`** --
  never let it escape into `process_events`' fallback.
- **The `dopotion` disclosure split rides the `_learnscrolltyp`
  precedent** (DiscoveryEvent + `more_experienced(world, 0, 10)`).

**PLAN-ITEMS phase P lessons**

- **The web `Game.reply` YN branch must read the answer's FIELD, not
  the command's existence** (`'n'` returns a non-None command with
  `trigger=False`).
- **A step arm that adds a producer's events must pump them through
  `process_events`** (the producer pattern).
- **A test that asserts only "the trap is gone" does not pin the
  trigger DIRECTION** -- pin the axis under test.
- **`Monster` has no `.intrinsics`** -- the hero's live in
  `core.types.you(mon).intrinsics`.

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
  MUTATION needs a STRENGTHENED pin**.
- **C's `rnl()` / `rn2()` cannot be called on the demo's rng**
  (`random.Random`): new code that can run on the demo map draws
  duck-typed through `randint(0, n - 1)`.
- **An empty grep result is a fact; re-issuing the same query with
  CHANGED parameters is still re-issuing** (Wave 244's post-mortem).
  There is no `is_hero()` function -- the hero is a `Monster` with the
  `is_hero` FIELD; the hp fields are `hp` / `max_hp`.
- **Docs are not evidence -- grep the tree.**  A session can die after
  writing code but before committing: recover by verify -> read the
  diff -> fix-forward -> commit; trust the tree, not the docs.
- **Damage/state changes go through the producer->event pattern**;
  draws stay at C's call sites.  **A PURE compute arm is the
  exception: no rng, no events -- the return value IS the observable.**
- **`world.monster_at` returns the HERO** -- every C `m_at` call site
  must filter `is_hero`; it filters by `lev` (`make_monster` default
  lev 0 -- set lev=1).
- **C's `an()` is a real function** (`core.hacklib_inflection.an`) --
  use it for articles.
- **`dataclasses.replace` on a `PerMonst` row** (frozen) is the fixture
  recipe for a custom attack table / flag bits / cwt / difficulty.
  Set `mnum` / `mdata` TOGETHER.
- **Fixture facts:** `make_monster` needs a kind with a MONSTER_STATS
  row (or explicit hp / max_hp / ac); a hand-built item needs its real
  `occlass` and the coarse `ObjectType` for `otype`; a bare
  `make_world` has no vision matrix (run `vision_recalc`, then force
  `viz_clear`).  A `can_see` pin needs `vision_recalc` + the IN_SIGHT
  bit.
- **A `SKIP:` marker must be ONE line and its `needs` field a SINGLE
  token**; reuse the EXISTING token when one fits.  One duplicated
  `SKIP:` occurrence is one ledger row.
- **A module's docstring C spans are as stale as its prose** -- read
  `nethack_index/symbols/<file>.json` FIRST.
- **A draw-stream shift EXPOSES pre-existing bugs**: when a wave
  changes a shared rng's consumption, run the WHOLE suite.
- **A wiring pin must budget the DELEGATE's draws after the pick.**
- **A plan's premise is a hypothesis -- run the plan's own verify
  gate.**  When a token's LAST row closes: add it to `LANDED_SYSTEMS`
  AND drop it from `KNOWN_NEED_TOKENS` in the SAME commit.
- **A ported arm can re-ground the previous wave's pins** -- re-run the
  previous wave's pins for the arm it touches before declaring green.
- **`make_monster`'s `mdata` is the ROW-or-None of the kind** -- set
  the real row for a row-reading gate.
- **A table resolved from PM_NAMES must use the table's NEUTRAL names.**
- **The port's rnd adapters are 0-BASED duck-types** -- a C `rnd(8)=5`
  is preset 4.
- **A gate's pin needs an UNCONDITIONAL call below it** (else the pin
  is masked).

**Tooling notes (this environment)**

- **Do NOT pair a file write with another tool call in the same
  block** -- the second call's markup leaks into the file as garbage.
  One write per block.
- **`mypy_check__run_python`'s sandbox: `re` IS importable; `os` /
  `pathlib` / `glob` / `importlib` / `subprocess` are NOT** -- the file
  helpers are the injected `read_text` / `write_text` / `list_files`
  (workspace-relative; pass `"pyhack/..."`).  A scratch probe that
  needs the project's modules must be a real test file
  (`tests/test_zz_scratch_*.py`, run with `paths=`, moved to
  `/Users/topik/llm_workspace/.trash` by hand afterwards --
  `rename_file` is BROKEN: NameError shutil).
- **`rust__read_source_lines` works** (the stale-root note is stale);
  give the FULL span with `context_before` / `context_after`.
- **`edit_file` matches the FIRST occurrence** -- re-read the file
  before trusting a restore.
- **A Tracer rng that logs every `(a, b, value)` draw is the cheapest
  draw-order / width probe** -- one run settles a preset budget.
- **The pytest runner lag** recurs (a just-edited test file ran as the
  old version): re-run once before debugging.
- **After any `tests/test_skip_markers.py` edit, run that test alone
  before committing** (its ~1200-line comment history makes botched
  multi-step edits drop the assert silently).
- **`mypy_check__run_black` exists** -- run it on files a wave
  touches; `core/kick.py` / `core/uhitm.py` / `tests/test_zap.py`
  carry known formatting drift (review item 9).

**Archive pointers** (read before a wave that needs them):
`done/HANDOFF-tooling.md` (the standing field guide),
`done/HANDOFF-tooling-addenda-230-255.md`,
`done/HANDOFF-status-280-288.md` (waves 280-288),
`done/HANDOFF-lessons-*.md` (per-era lesson blocks),
`done/README.md` (the plan history tables).

**Housekeeping (every wave):**

- keep this file to these 4 sections; §2 carries the CURRENT wave (and
  at most the previous one) -- per-wave history goes to CHANGES.md;
- keep every PLAN status header and `done/README.md`'s tables in sync
  in the same commit; the per-wave definition of done is
  ARCHITECTURE.md's "Definition of done for a wave";
- `nethack_index/INDEX.md` is regenerated when the wave changed the
  pyhack tree;
- this file stays near 800 lines: EVERY past wave's status + lesson
  blocks live in `done/HANDOFF-*.md`.