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


**Wave 210 (THE STATUS LINE -- `core/botl.py`, the botl.c port; the
`options` token still stands): LANDED.**  `core/botl.py` (new): the
tables (generated from the C source) -- `BlField` (BL_TITLE..BL_VERS,
MAXBLSTATS), `AnyType`, `BlCondition` (30 ids) + the `BL_MASK_*` bits,
`CONDITIONS` (30 rows), `CONDITION_ALIASES` (6 groups), `CONDTESTS`,
`BLSTATS` (the 27 `initblstats` rows), `FIELDIDS_ALIAS`,
`TERRAIN_DESCR` (47) -- and the pure helpers `get_strength_str`,
`xlev_to_rank` / `rank_to_xlev` / `rank_of` / `hero_rank` /
`max_rank_sz`, `percentage` / `exp_percentage`, `stat_cap_indx` /
`stat_hunger_indx`, `bl_idx_to_fldname` / `fldname_to_bl_indx`,
`repad_with_dashes`, `conditionbitmask2str` /
`match_str2conditionbitmask` / `str2conditionbitmask`,
`botl_score`, `describe_level`, plus the two tty status lines
**`do_statusline1`** / **`do_statusline2`** (C's COLNO reorder +
`mungspaces`, the condition texts worst-first, HD for a polymorphed
hero).  `core/dungeon.py` gained `is_knox` / `single_level_branch` /
`endgamelevelname` (the dungeon.c helpers `describe_level` reads).
**Wiring**: `ui/console.render` paints `do_statusline1` + 
`do_statusline2` instead of the demo's emoji line (two pins
re-grounded: test_console's Pw, test_encumbrance's burden word).
Ledger: 15 rows opened (10 `options` + 3 `menu` + `poison` + ONE NEW
token `version` for the showvers arm) -> 1818 -> **1833 rows**,
429 -> **430 tokens**.  `tests/test_botl.py`: 34 pins; 3 mutations, all
CAUGHT.  **Suite: 4507 green + 64 skipped.**  mypy / flake8 / black
clean.  NOW: group 3 is COMPLETE; the queue head is group 4's last
file, `core/getpos.py`.

**Wave 209 (THE STARTING KIT -- `core/u_init.py`, the u_init.c port;
the `roles` token still stands): LANDED.**  `core/u_init.py` (new):
the 13 role `TrObj` tables + the 12 optional rows, `INV_SUBS` and the
13 `DefSkill` tables (generated from the C source, row for row), and
the 16 inventory-side functions -- `knows_object` / `knows_class`,
`u_init_role` (all 13 arms, the optional-extra rn2 gates, the two
umoney0 writes), `u_init_race` (the elf instrument + the race
knowledge), `pauper_reinit`, `u_init_carry_attr_boost`,
`skills_for_role` / `restricted_spell_discipline` / `spell_skilltype`,
`trquan`, `ini_inv_mkobj_filter` (the nocreate re-roll loop + the
pancake), `ini_inv_obj_substitution`, `ini_inv_adjust_obj`,
`ini_inv_use_obj`, `ini_inv`, `u_init_inventory_attrs` (the role kit
+ `init_attr(75)` + `vary_init_attr` + the carry boost) and
`u_init_skills_discoveries` (`skill_init` with the role's table + the
"one spell means enough Pw" bump).  State: `You.umoney0`,
`You.uroleplay` (`RolePlay`: pauper / nudist / blind) and
`World.u_init` (`UInitState`: the four `gn.nocreate*` slots) -- both
filed in the two YOU_FIELDS tripwires.  `core/attrib.py` gained the
**`init_attr` trio** (`rnd_attr` / `init_attr_role_redist` /
`init_attr`, attrib.c 681-737) now that role.c's `attrbase` /
`attrdist` exist: THREE `roles` rows closed.  Ledger: 3 closed + 5
opened (4 standing tokens: `objname` / `opoisoned` / `spells` /
`options`; ONE NEW token `newgame` for `u_init_misc`) -> 1816 ->
**1818 rows**, 428 -> **429 tokens**.  `tests/test_u_init.py`: 33
pins; 2 mutations, both CAUGHT.  **Suite: 4473 green + 64 skipped.**
mypy / flake8 / black clean.  NOT wired: `core.worldgen._starting_kit`
is still the demo's pinned kit (short sword / chain mail / cloak /
gloves / ring -- every earlier wave's tests pin it); the caller is
C's `newgame` (allmain.c 812 / 834 / 867), which the port has not
ported yet.  See the queue below.

**Wave 208 (THE ROLE SYSTEM -- `core/role.py`, the role.c port; the
`roles` token still stands): LANDED.**  `core/role.py` (new): the
four tables (`ROLES` 13 / `RACES` 5 / `GENDERS` 4 / `ALIGNS` 4) +
`validrole` / `validrace` / `validgend` / `validalign`, the `str2*`
parsers, `ok_role` / `ok_race` / `ok_gend` / `ok_align`, `pick_role`
/ `pick_race` / `pick_gend` / `pick_align`, `randrole` /
`randrole_filtered` / `randrace` / `randgend` / `randalign`,
`rigid_role_checks`, `setrolefilter` / `gotrolefilter` /
`rolefilterstring` / `clearrolefilter`, `promptsep`,
`role_gendercount` / `race_alignmentcount`,
`root_plselection_prompt` / `build_plselection_prompt`,
`plnamesuffix`, `role_init`, `hero_gods`, `Hello` / `Goodbye`,
`character_race`, `role_if` / `race_if`.  State: `World.hero_role` /
`hero_race` / `World.role_state` (`RoleState`: initrole / initrace /
initgend / initalign / pantheon, pl_character, the rfilter, the
role_pa slots).  Wiring: `worldgen._role_init_demo` (the fixed
Wizard / human / male / neutral selection, draw-free),
`experience.losexp` -> `Goodbye(world)`, `steed._role_if_knight` ->
`role_if(world, PM_KNIGHT)` (the steed.c 308-316 `roles` SKIP row
CLOSED).  Fixed a C-fidelity miss: `strstri` is case-blind, so the
`priest/priestess'` possessive fix must be too.  Ledger: 1 closed +
18 opened -> **1816 rows**, ONE new token `role-menu` -> **428
tokens**.  `tests/test_role.py`: 52 pins.  Suite: **4440 green + 64
skipped**; mypy / flake8 / black clean.  (The wave was an interrupted
round: the previous session died after writing the module with 25
lowercase `_pm` spellings -- an import-time crash -- and no tests;
this session finished it.)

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

**Wave 210 (the status line: core/botl.py) lessons**

- **C's `initblstats[]` array order is NOT the `BL_*` enum order**: the
  optional "version" row sits at array slot 23 (between condition 22
  and weapon 24) while its enum id is `BL_VERS` = 26 (weapon 23, armor
  24, terrain 25 -> slots 24 / 25 / 26).  `bl_idx_to_fldname(idx)`
  indexes the ARRAY (`initblstats[idx].fldname`), so 23 answers
  "version" and 25 answers "armor".  C is the ground truth -- keep the
  quirk, do not "fix" it.
- **The double spaces of the status line are C's `%-2d` / `%-2ld`**: 
  `describe_level(w)` (dflgs 0) is `"Dlvl:1 "` (already trailing), dflgs 1
  appends ANOTHER space (do_statusline2's argument), the gold field
  `"$:0 "` is left-justified 2, and the format's own separators add the
  rest.  The demo line is exactly
  `"Dlvl:1  $:0  HP:25(25) Pw:0(0) AC:5  Xp:1 T:0 "`.
- **do_statusline1's pad counts the two spaces already appended**: C
  computes `j = strlen(newbot1)` AFTER the `"  "`, so the visible gap
  between the rank and `"St:"` is `2 + (max_rank_sz + 15 - j)`.  A pin
  written as `name + " " * pad + "St:"` is off by two.
- **`fuzzymatch` drops the ignored chars, not the length**: "hit-points"
  matches `hitpoints` (HP), NOT `hitpoints-max`; the max row needs
  "hit-points-max".
- **`repad_with_dashes` walks in TWOS**: an odd trailing space stays a
  space ("abc   " -> "abc  -").
- **C's integer division truncates toward zero** (Python's `//` floors):
  `percentage(-1, 1000)` is 0 -> bumped to 1 by the non-zero rule, while
  `percentage(-5, 100)` is -5.  botl._cdiv is the shared helper.
- **`DLevel` is FROZEN**: a test that moves the hero writes `w.uz =
  DLevel(dnum, dlevel)`, not `w.uz.dlevel = n`.
- **`w.hero.you.ulevel` trips the bare-hero-field scanner** (the
  receiver is the NAME `you`, not a `you(...)` call): write
  `you(w.hero).ulevel` in tests too.
- **The demo world has NO dungeon topology** (`world.dungeons == []`):
  `depth(world, world.uz)` raises and `deepest_lev_reached` answers 0.
  botl's `_depth` / `_deepest_reached` fall back to the linear
  `world.lev` (core.teleport._depth's convention); a test that wants the
  real answer calls `init_dungeons(w, Rng(b"seed"))` first (the
  planes' depth_start is shifted so earth reads -1, astral -5).
- **options are keyword arguments, not globals**: the port has no
  option system (the `options` token), so `do_statusline1(showscore
  =False)` / `do_statusline2(showexp=False, showtime=True)` keep the
  two lines pure.

**Wave 209 (the starting kit: core/u_init.py + attrib's init_attr) lessons**

- **Generate the big C tables with the sandbox, never by hand**: the
  C source IS readable from `mypy_check__run_python`
  (`read_text("NetHack/src/u_init.c")` -- workspace-root relative), so
  the 26 trobj tables / INV_SUBS / 13 def_skill tables were parsed with
  a brace-matching script and WRITTEN into the module at an
  `# @@TABLES@@` marker.  Hand-typing 700 lines of table data across 13
  roles is how a transcription bug gets in.
- **The CamelCase -> UPPER_SNAKE conversion doubles underscores**
  (`Skill_A` -> `SKILL__A`): grep the emitted names against the
  references afterwards (mypy's "did you mean" catches it at once).
- **C's `{0,...}` terminator row is dropped in Python** (sequences
  know their length) -- but `UNDEF_TYP` (also 0) is a REAL trotyp and
  must not be rewritten into `O.UNDEF_TYP.value` by the generator.
- **A frozen dataclass does NOT satisfy `weapon.ObjLike`** (it wants
  settable `otyp` / `oclass` / `spe` / `blessed`): C's local
  `struct obj odummy` of `knows_class` is a plain (mutable) dataclass
  `_ObjRef` with those four fields.
- **`trquan` draws even for a quan of 1** (`1 + rn2(1)`): a SeqRng pin
  that reaches `ini_inv_adjust_obj` must budget that draw BEFORE the
  `rn2(4)` of the magic marker's `spe` bump.
- **`RACES` order is human / elf / dwarf / gnome / orc** (role.c): an
  orc fixture is `hero_race = 4`, not 3 (the gnome is the no-op arm).
- **`mksobj(..., init=False)` is the fixture's object builder** (no
  draws for a plain weapon); the full `mksobj(..., init=True)` path
  (mkobj_erosions) draws `rn2(100)` -- use a seeded `core.rnd.Rng` for
  an end-to-end kit pin, SeqRng only for the small unit gates.
- **A `SKIP:` row's token must already exist or be added in the same
  commit**: `newgame` (u_init_misc) is the new token; `objname` /
  `opoisoned` / `spells` / `options` were standing ones.

**Wave 208 (the role system: core/role.py) lessons**

- **`PM_NAMES`'s capitalisation, again**: the quest leaders / nemeses
  are capitalised ("Arch Priest", "Lord Carnarvon", "King Arthur",
  "Master of Thieves", ...); a lowercase `_pm("arch priest")` dies at
  IMPORT time (core.types imports core.role), killing the whole suite
  at conftest.  Resolve the names from PM_NAMES case-insensitively in
  one script, not by hand.
- **C's `strstri` is case-BLIND** (hacklib.c 740): the
  `priest/priestess'` possessive fix in build_plselection_prompt must
  be a case-insensitive match (`buf.lower().endswith(...)`) -- the
  role names are capitalised ("Priest/Priestess"), so the port's
  case-sensitive test could never fire.
- **`validalign` / `validgend` intersect the ROLE and the RACE masks**:
  elf allows only CHAOTIC, dwarf only LAWFUL, gnome only NEUTRAL, orc
  only CHAOTIC (RACES[i].allow carries the alignment bits).  So
  "elf + lawful" is impossible for EVERY role -- a pin premise that
  looks obvious and is wrong (the `_prefix_match` / `pick_*` drafts
  hit it).  A PICK_RIGID test needs a genuinely unique (race, gender,
  align) -- filter the other candidates out with `filter_roles`.
- **`randrace` divides a `rn2(n * 100)` by 100** (C's guard against
  bad rngs): a SeqRng preset for a 4-race role is 0..399, so preset
  250 is the FOURTH candidate (index 3), not index 2.
- **`str2gend` / `str2align` loop only ROLE_GENDERS / ROLE_ALIGNS
  rows** (C's own loops): "neuter" and "unaligned" never parse (the
  "group" / A_NONE rows are unreachable from the parsers).
- **The demo hero's role_init is draw-free** because every facet of
  the fixed Wizard / human / male / neutral selection is valid (and
  the Wizard has gods, so the pantheon loop does not draw): a
  `SeqRng()` (empty) is the tripwire for role_init's explicit path.
  The random path takes exactly THREE draws: randrole_filtered,
  randrace, randalign (the gender follows flags.female).
- **A prompt-pin needs the caller's state**: build_plselection_prompt
  reads `role_state.initrole` / initrace / initalign / initgend for its
  mutual-exclusion fallback (role.c 1623-1635); with an all-ROLE_NONE
  state and a complete argument tuple the four post-attribute slots are
  re-added after the prompt.

**The Waves 204-208 lesson blocks are archived to
`done/HANDOFF-lessons-204-207.md`** -- the waves are DONE; read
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
2. **Group 4's remaining file -- `core/getpos.py`** (22 fn -- the
   coordinate prompt; many `needs getpos` rows: the scrolls' blessed
   explosion centre, scrolltele's controlled destination, level_tele's
   getlin prompt).  THE QUEUE HEAD.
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
- this file is ~870 lines: Wave 197 archived the Waves 187-195 lesson
  blocks to `done/HANDOFF-lessons-187-195.md`; Wave 201's compaction
  archived the Quest's (Waves 168-181, 185, 186) to
  `done/HANDOFF-lessons-quest.md`; Wave 202's archived the Waves
  156-167 level-program block to
  `done/HANDOFF-lessons-levels-156-167.md`; Wave 203's archived the
  TOOLING block to `done/HANDOFF-tooling.md` (read it first); Wave
  209's compaction archived the Waves 204-208 status blocks to
  `done/HANDOFF-status-204-208.md` and their lesson blocks to
  `done/HANDOFF-lessons-204-207.md`.

## 5. Next session -- start here

1. **Read first:** `done/HANDOFF-tooling.md` (the field guide), this
   file's §4 "Wave 210" lessons, and the queue in §3 ("THE GROUPS 3-8
   QUEUE").  Group 3 is COMPLETE (Wave 210: botl.py); the head of the
   queue is group 4's last file.
2. **The wave to do:** `core/getpos.py` (getpos.c, 22 fn -- the
   coordinate prompt).  Read the C spans from
   `nethack_index/symbols/getpos.json` (walk `d["functions"]` for the
   `span` pair).  C's file splits in two: the PURE half
   (`dxdy_to_dist_descr` 556-589, `coord_desc` 594-635,
   `truncate_to_map` 728-748, `cmp_coord_distu` 311-329,
   `gather_locs_interesting` 437-507, `gather_locs` 512-554,
   `gloc_filter_classify_glyph` 340-361, `known_vibrating_square_at`
   421-433, `mapxy_valid` 93-99, the `gloc_descr` / `gloc_filtertxt`
   tables) and the PROMPT half (`getpos` 770-1167 -- a 398-line
   `readchar_poskey` command loop -- plus `getpos_menu`, `getpos_help`,
   `auto_describe`, `getpos_sethilite` and the hilite-state machinery).
   Port the pure half for real and model the prompt the way the port
   already models getobj / getdir: `ui/prompts.py`'s `Question` /
   `reply` ladder (a third `want` beside ITEM / DIRECTION / THROW -- it
   is a coordinate answer, so the front-ends get a movement-key cursor).
   The standing `needs getpos` ledger rows are its callers
   (`core/teleport.py`'s scrolltele/level_tele arm, `core/scrolls.py`'s
   blessed explosion centre + stinking cloud).
3. **Cheap closes now open** (the `roles` token still stands, but
   role.c exists): the remaining `needs roles` rows are unblocked --
   `core/attrib.py`'s role_abil / check_innate_abil / innately /
   is_innate / from_what / adjabil (attrib.c 788-1074: the intrinsic
   ability system), `core/throw.py`'s `multishot_class_bonus` rows
   (dothrow.c 38-83, 163-230), `core/mthrowu.py`'s 241-250,
   `core/lock.py`'s 634 Rogue bonus, `core/invent.py`'s three Cleric
   `bknown` rows, `core/des.py`'s In_mines your_race re-roll.  A
   "roles sweep" wave would close ~15 rows (a good half-session).
4. **The botl follow-ups** (the windowport half, all ledger rows now):
   `weapon_status` / `armor_status` (botl.c 480-615) are the
   BL_WEAPON / BL_ARMOR strings the 5.0 windowport status shows and the
   tty line does not -- they need `weapon_descr` / the worn-slot scan
   and are cheap once a second status line is wanted; the
   `blstats` double buffer + the hilite parser wait for the `options`
   token (`core/options.py`, Wave 7 of PLAN-SKELETON).
5. **The u_init follow-up** (cheap when `newgame` exists): call
   `core.u_init.u_init_inventory_attrs` +
   `u_init_skills_discoveries` from the future `core/allmain.newgame`
   (allmain.c 812 / 834 / 867); then `core.worldgen._starting_kit`
   (the demo's pinned kit) becomes the explicit demo divergence.  The
   `newgame` ledger token is the marker.
6. **Tooling notes:** `mypy_check__run_python` CAN read the C clone --
   `read_text("NetHack/src/botl.c")` -- so a big C table (the
   conditions / initblstats / terrain_descr rows this wave, the u_init
   trobj rows last wave) is parsed there and pasted into the module
   rather than transcribed by hand.  The sandbox also has
   `write_text(rel_path, content)` (use it, not a parallel
   append_file), and `list_files` returns ONE directory level.
