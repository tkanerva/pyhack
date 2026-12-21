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


**Wave 216 (THE COORDINATE QUESTION -- the getpos prompt loop): LANDED
AND VERIFIED.**  `core/getpos.py` gained the loop half: `GetposResult`
/ `GetposStep`, `getpos_begin` (getpos.c 841-854) and `getpos_key`
(859-1150) -- ESC's -1 / (-10,-10) marker, the four pick keys'
`LOOK_*` modes, the movement keys, the `G` / `g` run-rush prefix (8
squares or the moveskip walk), the `$` `#` `"` `!` `@` `*` toggles,
`?` / ^R redraw, the twelve `GLOC_KEYS` gather-list cycles, the
terrain-symbol walk, the unknown-direction line and the "Done." arm.
`ui/prompts.py` gained the `COORD` want (`CoordAsk`, `StillOpen`,
`_coord_prompt`, `_coord_answer`, `coordinate_question`, `Reply.coord`,
`coordinate`) and `ui/console.py`'s `_answer_key` now keeps the CASE
for a coordinate answer (m/M ... z/Z).  Ledger: the `getpos.c
770-1167` row CLOSED -> **1816 rows, 430 tokens** (the `getpos` token
still stands: the six caller rows).  **Suite 4581 passed, 64 skipped;
mypy clean; flake8 clean; two mutation checks.**  What is NEXT: the
six `needs getpos` caller rows (HANDOFF §5 item 2) -- the pre-ask
wiring.

**Wave 215 (the Wave-214 VERIFICATION FIX-FORWARD -- the pytest tool is
BACK): LANDED AND VERIFIED.**  The first whole-suite run since Wave 211
found 4 failures in the unverified Waves 213-214; all four were fixed
(CHANGES.md Wave 215): the des test's `_race_index` walked ROLES not
RACES; `Innate.ulevel` was renamed `level` (the bare-hero-access
scanner guards that FIELD NAME); `thitmonst`'s orc-vs-elf +1 now reads
the TARGET's row (C 2131-2133) not the hero's; the volley-line pins
carry C's `xname(obj)` name.  **THE SUITE IS GREEN: 4562 passed, 64
skipped; mypy 391 files clean; flake8 clean; black unchanged.  Waves
212, 213 AND 214 are VERIFIED.**

**Wave 214 (THE `roles` SWEEP, PART 1 -- the volley bonus): LANDED,
VERIFIED by the Wave-215 run.**
`core/throw.py` gained C's `multishot_class_bonus` (dothrow.c 38-83),
the whole weakmultishot term (Wizard / Cleric / Healer-off-the-knife /
Tourist-off-the-dart + DEX), the race-bow switch (193-214), the gnome
crossbow-strength threshold (230), the thitmonst orc-vs-elf +1
(2131-2133) and the elf / samurai bow training (2230-2237);
`core/mthrowu.py`'s `monmulti` the class + racial bonus (241-250);
`core/role.py` the `your_race` macro + `PM_NINJA`; `core/lock.py` the
Rogue chance bonus (634 / 637); `core/des.py` the create_monster
In_mines re-roll (sp_lev.c 1959-1961).  Ledger: 12 + 2 rows CLOSED ->
1831 -> **1817 rows**, 430 tokens (`roles` now has 13 rows).
**THE TEST RE-GROUNDING MATTERS:** the demo hero is a Wizard, and C's
Wizard weakmultishot term now suppresses the skill ladder -- the
`_skilled` helper in tests/test_throw.py sets the hero's role to a
non-weak role (Valkyrie); every other `roles` user is rogu/cleric-gated
so the Wizard demo is unchanged.  **RUN THE SUITE FIRST next session**
(`mypy_check__run_pytest`, no paths): Waves 212, 213 AND 214 are all
unverified.

**Wave 213 (THE INNATE ABILITIES -- attrib.c's role/race tables +
`adjabil`): LANDED, VERIFIED (Wave 215).**  `core/attrib.py` gained the `Innate` row type, the 18 C
tables (attrib.c 23-105: `ARC_ABIL` .. `WIZ_ABIL` + `DWA_ABIL` ..
`HUM_ABIL`), `ROLE_ABILS` / `RACE_ABILS`, `role_abil` (788-815),
`check_innate_abil` (817-851) and `adjabil` (1005-1074: the level-up /
level-loss intrinsic grants, the "You feel <word>!" lines, the
"another row still grants it" test, the weapon-skill delta).
`core.experience.pluslvl` / `losexp` now CALL it (exper.c 356 / 230).
Ledger: 3 rows CLOSED (attrib.c 788-815, 817-851, 1005-1074) + 4
re-tokenised (`prop-system` x3 for innately / is_innate / from_what,
`map-display` for postadjabil) -> 1834 -> **1831 rows**, 430 tokens.
`tests/test_attrib.py` gained 12 pins (Wave 215 fixed one: the `Innate`
field is `level`, not `ulevel`).

**Wave 212 (the reachable ride + the tele_restrict gates) is in
CHANGES.md (Wave 212) -- VERIFIED by the Wave-215 whole-suite run; its
4 closed ledger rows stand.**

**Wave 211 (the coordinate prompt: `core/getpos.py`, the getpos.c
data model + pure half) is in CHANGES.md (Wave 211) -- its suite run
passed (4538 green); the `getpos` token STILL STANDS (the prompt loop
and the six `needs getpos` caller rows).**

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

**Wave 216 (the coordinate question) lessons**

- **C's `truncate_to_map` EATS the perpendicular step at the edge**
  (getpos.c 742-744: `dx += sgn(dx) * (ROWNO-1 - (cy+dy))`): a diagonal
  step into the last row lands on the SAME column.  Do not assume the
  x step survives.
- **The terrain-symbol walk's pass 1 includes the cursor square**
  (hi_x = cx on the cy row), so asking for the glyph you are standing
  on stays put -- it does NOT print "Can't find dungeon feature".
- **`CMAP_CHARS[34]` (S_grave) is `|` and `CMAP_CHARS[18]` (S_tree) is
  `#`** -- a wall-symbol test must pick a character that only stands
  for skipped cmaps (`-`: the wall pair plus a vodoor; `|` matches the
  grave, `#` the tree/bars).
- **A finish step must carry the pass's lines** (`_getpos_finish(...)`
  takes `lines`): the "Done." arm prints and ends in the same pass.
- **The getpos keys are case-sensitive** (`m`/`M` ... `z`/`Z`) while
  the console's `_answer_key` lowercases every ordinary answer: the
  console now passes `prompt.kind` and keeps the case for COORD.
- **The coordinate ladder never returns None for ESC**: C's getpos
  reads ESC itself (result -1, cc (-10,-10)) -- `answer()` dispatches
  COORD BEFORE the `CANCEL_KEYS -> None` (Never_mind) check.
- **`Reply` gained a `coord` field** and `Answer` the `StillOpen` /
  `GetposResult` members; `coordinate(world, question, host)` is the
  `interview` of the loop (the console/web callers' shape).

**Wave 215 (the verification fix-forward) lessons**

- **The bare-hero-access scanner guards the NAME, not the receiver**:
  any `.ulevel` not sitting on a `you(...)` call is an offender, so a
  dataclass field that happens to share a `You` field's name trips it
  (`Innate.ulevel` -> `Innate.level`).  Name a new field something
  outside `YOU_FIELDS` rather than adding a scanner exception.
- **C's `thitmonst(mon, obj)` takes the TARGET as its first argument**
  and reads the HERO through `gy.youmonst`: the port's `thitmonst(world,
  mon, target, item, rng)` has them the other way round, so every C
  `mon->data` read there is `target.mdata` and every
  `gy.youmonst.data` read is `mon.mdata` (the orc-vs-elf +1 was written
  off the hero's row and never fired).
- **The volley line is C's `xname(obj)`** (dothrow.c 245-247): "You
  shoot 2 elven arrows.", "You throw 3 knives." -- a pin must assert
  the item's own name, not a bare "arrows".
- **`tests/test_des_monster.py`'s `_race_index` walks `RACES`** (the
  hero race index), not `ROLES` -- the Wave-214 re-roll pin called it
  with `PM_DWARF` and died in `StopIteration`.

**Wave 214 (the `roles` sweep, part 1) lessons**

- **The demo hero is a Wizard, and C's weakmultishot term is a ROLE
  read** (dothrow.c 170-172): landing `Role_if(PM_WIZARD)` in
  `_multishot` suppressed the skill ladder for EVERY existing volley
  pin.  The re-grounding is the `_skilled` helper in tests/test_throw.py
  setting `world.hero_role` to a role outside C's weakmultishot list
  (Valkyrie, also C's default 0 in `multishot_class_bonus`).  Before
  wiring any `Role_if(...)` on a shared demo path, ask what the demo
  hero (a Wizard) does.
- **`Role_if` / `Race_if` are `role_if(world, mnum)` / `race_if(world,
  mnum)`** (core.role); `your_race(ptr)` is now `your_race(world, ptr)`
  (the race record's `selfmask` against the row's `mflags2`; MH_* ARE
  the M2_* bits).  `ROLES[world.hero_role].mnum` is C's `Role_switch`.
- **The port's `oc_skill` is `OBJECTS[otyp].subtyp`** (negative for
  ammo: `-P_BOW` etc.); `weapon.weapon_type()` returns the positive
  skill.  C's `skill != P_KNIFE` / `skill != -P_DART` reads the RAW
  subtyp.
- **`is_ammo` is the `-P_CROSSBOW .. -P_BOW` subtyp band** (weapon.c):
  darts / shurikens are NOT ammo (they pass the non-ammo weapon gate),
  sling stones / gems are (`-P_SLING`, GEM_CLASS).
- **a thitmonst to-hit pin measures the SCORE, not a lucky die**:
  `_hit_boundary` in tests/test_throw.py sweeps die 1..20 and returns
  the largest die that lands the blow (C's `tmp >= dieroll`), so a
  +1 / +2 modifier is pinned without re-deriving the whole arithmetic.
  `_DieRng` answers the to-hit die first and then the LOW end of every
  later range.
- **SeqRng answers presets VERBATIM** (`rnd(1)` can answer 2): the
  gnome-threshold pin needs the extra-draw arm to consume a preset
  (`SeqRng(1, 2)`) or the count would not discriminate.


**Wave 213 (the innate abilities) lessons**

- **The port's property model has ONE intrinsic set** (`You.intrinsics`,
  a set of `Prop`, no FROM_* source bits): C's "does any INTRINSIC bit
  survive?" test (`adjabil` 1056) has to be re-read as "does another
  table row still grant the prop at the new level?" -- a plain
  `discard` would strip an elf monk's SLEEP_RES when level 4 is lost
  although the monk's level-1 row still grants it.
- **`world.hero_role` / `world.hero_race` are INDICES** into
  `core.role.ROLES` / `RACES`; C's `Role_switch` / `Race_switch` are the
  `mnum` (`ROLES[i].mnum`) -- the innate tables key on the mnum.
- **The innate tables live in `attrib.c` in NetHack 5.0** (not
  `role.c`): grep the C source before assuming a table's home.
- **`you(hero).skills` is None in the demo** (`u_init_skills_discoveries`
  is the `newgame` row): `adjabil`'s weapon-skill half must be guarded
  and is pinned through a hand-set `Skills()`.
- **The demo hero is Wizard / human**, whose innate tables have no
  level-1 row: wiring `adjabil` at pluslvl / losexp shifts no existing
  demo draw or message stream (the first Wizard ability is level 15).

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
2. **Group 4's file home is CLOSED (Wave 211: `core/getpos.py`) and
   its prompt loop IS LANDED (Wave 216: `getpos_begin` / `getpos_key`
   + the `COORD` want in `ui/prompts.py`).  THE QUEUE HEAD IS NOW THE
   SIX `needs getpos` CALLER ROWS (core/scrolls.py's blessed explosion
   centre + stinking cloud + blessed controlled destination,
   core/teleport.py's scrolltele + level_tele).  When the LAST `needs
   getpos` row closes the token retires: add it to `LANDED_SYSTEMS`
   AND drop it from `KNOWN_NEED_TOKENS` in the SAME commit (the
   level_tele row is really a getlin prompt and is re-tokenised).
3. **The deferred mcastu arms** (core/mcastu.py's own ledger rows):
   `mcast_insects` (`needs monster-spawn`), `mcast_weaken_you`
   (`needs attrib`), `mcast_disappear` / the message arms (`needs
   invisibility`), `mcast_summon_mons` (`needs summoning` -- NOTE:
   `nasty` (wizard.c 591+) is the unported half; `msummon` now
   exists), `mcast_paralyze` (`needs movement-multipliers`), the
   `aggravate` / `rndcurse` arms, and the `flashburn` /
   `destroy_items` / `mon_spell_hits_spot` tails (`needs
   item-destruction`).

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
  follow-up lists to `done/HANDOFF-followups-200-204.md`.

## 5. Next session -- start here

0. **The suite is GREEN** (Wave 216: **4581 passed, 64 skipped**;
   mypy 391 files clean; flake8 clean): Waves 212-216 are VERIFIED.
   Still call `mypy_check__run_pytest` (no paths) first as the cheap
   gate -- the ledger pin is now **1816 rows / 430 tokens**.  If the
   pytest tool is ever down again: one probe call is enough (the XPC
   error answers instantly); mypy / flake8 / black / the Monty sandbox
   still work.
1. **Read first:** `done/HANDOFF-tooling.md` (the field guide), this
   file's §4 lessons (Wave 216's block is the latest), and the queue in
   §3 ("THE GROUPS 3-8 QUEUE").  Group 3 is COMPLETE; group 4's file
   home is CLOSED (Wave 211: `core/getpos.py`) and its prompt loop IS
   LANDED (Wave 216: `core.getpos.getpos_key` / `getpos_begin`,
   `ui.prompts.COORD`); the queue head is now the six `needs getpos`
   caller rows (item 2 below).  (Waves 212-214 closed the `#ride` UI
   binding, the `tele_restrict` gates, attrib.c's innate abilities, the
   volley bonus + the lock Rogue bonus + the Mines re-roll; Wave 215
   verified them all.)
2. **The wave to do: the six `needs getpos` caller rows.**  The loop
   IS LANDED (Wave 216: `core.getpos.getpos_key` / `getpos_begin`,
   `ui.prompts.COORD` + `coordinate_question` / `coordinate`).  What is
   left is the pre-ask wiring: the blessed scroll of fire's explosion
   centre (read.c 1898-1906), the stinking cloud (read.c 3087-3102),
   the blessed scroll of teleportation's controlled destination
   (read.c 2026-2033 -> teleport.c 872-905) -- each currently a
   decision-5 collapse to the hero's own square -- and the
   `level_tele` row (teleport.c 1190-1291), which is really a **getlin**
   text prompt and needs its own token, NOT this loop.
   - The shape (the Wave-213 scout's design, still valid): the core
     effects are generators, so the UI pre-asks AFTER the item is
     chosen (the `#loot` / "Unlock it?" precedent) and hands the result
     down as a new optional parameter (`target` / a `GetposResult`) on
     `ReadCommand`, `read_scroll`, the `_seffect_*` arms, `explode_fire`
     and `scrolltele`; default None keeps every existing call/test on
     today's collapse.
   - The pre-ask gate must be a PURE helper the UI can call (e.g.
     `scrolls.scroll_coord_prompt(world, item) -> Optional[str]` giving
     C's "Where do you want to center the explosion?" line) so both
     front-ends ask the same question; the console's `read_command`
     then runs `prompts.coordinate(...)` and passes the result in.
   - `teleport.scrolltele` needs the Teleport_control / blessed /
     `!Stunned` gate (and C's "Where do %s want to be teleported?"
     line with the steed name).
   - **The token retire rule:** when the LAST `needs getpos` row
     closes, add `getpos` to `LANDED_SYSTEMS` AND drop it from
     `KNOWN_NEED_TOKENS` in the SAME commit (the drift tripwire fails
     on either half).  (The `level_tele` getlin row is re-tokenised to
     a NEW token instead -- e.g. `getlin`.)
   - The getpos follow-ups stay: `getpos_menu` (the PICK_ONE menu -- no
     menu widget), the `?` help window, `auto_describe` (`do_screen_
     description`).
3. **The rest of the `roles` sweep is still open** (13 rows; Wave 214
   closed the volley bonus, the lock Rogue bonus and the Mines
   re-roll): `core/invent.py`'s Cleric `bknown` block (8 rows: the
   docstring + code-comment pairs for invent.c 4478-4479, 3600-3601,
   pickup.c 538-539, plus the `roles+justpicked` tally_BUCX row at
   3640-3643, which also needs the pickup_prev counter), `core/shk.py`'s
   DUNCE_CAP / tourist-shirt / shirtless x4/3 (shk.c 2969-2973 -- needs
   the worn-slot scan for uarmh / uarmu / uarm / uarmc AND the
   charisma table next to it), `core/splev.py`'s In_quest graveyard
   flag (mkmaze.c 686-688), `core/dungeon.py`'s x- prefix quest
   substitution (dungeon.c 1147-1152 -- the quest proto filecode
   rewrite), `core/types.py`'s count_buc Cleric comment and
   `core/levels/tut1.py`'s nhlua u.role read.  NOTE: the demo hero is a
   Wizard, so the Cleric-gated arms are all inert for the demo; a
   `roles` pin has to set the role explicitly.  The three attrib rows
   Wave 213 re-tokenised now wait on `prop-system` (the FROM_* source
   bits) and `map-display` (see_monsters).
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
7. **Tooling notes:** (Wave 213) the flake8 tool is named
   `mypy_check__run_pyflakes` (there is no `run_flake8`); it and
   `run_mypy` / `run_black` work while pytest is down.  (Wave 212)
   `mypy_check__run_pytest` can be DOWN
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
   returns ONE directory level.  (Wave 214) the pytest outage is now
   THREE sessions running (Waves 212-214 all landed unverified) -- the
   tool answers the XPC error instantly, so one probe call is enough:
   do not burn calls retrying it with other project_root / paths
   spellings.  Workflow without it: read the C span, edit via the
   sandbox script, then mypy (391 files) + `run_pyflakes` (changed
   files) + `run_black` (it reformats: re-check flake8 after), update
   the ledger pin in `tests/test_skip_markers.py` by ARITHMETIC from the
   rows you removed/added (count `SKIP:` occurrences you delete, not
   sources: a docstring row plus its `# SKIP:` code comment is TWO),
   and commit with the unverified flag in the message.
   (Wave 216) **the pytest tool is BACK** (one probe answered; the
   whole suite runs in ~30 s).  `mypy_check__run_python`'s
   `read_text`/`write_text` is the clean way to do a surgical string
   edit (assert `t.count(old) == 1` then `replace`): it works for
   HANDOFF.md / CHANGES.md too, where a long `edit_file` oldText is easy
   to mistype -- and for the mutation checks (mutate -> `run_pytest`
   -k -> restore).  `mypy_check__run_black` really REWRITES the files
   it is given: re-run `run_pyflakes` and the file's tests after it.
   Parser-jolting note: a `filesystem__edit_file` oldText that spans a
   numbered list item can silently eat its first line -- re-read the
   region after any multi-line list edit.
