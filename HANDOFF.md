# HANDOFF

## 1. Task & scope
Port NetHack (C, cloned at `../NetHack`) to pyhack, following the
PLAN-*.md specs and ARCHITECTURE.md's "Suggested next steps" queue.
**Everything in the port must hold true to the original C NetHack:
where C and a pinned test disagree, C wins and the test is re-grounded
(ever documented, never silently).**

This session landed **the keys wave, phase B** (`a` / `pick_lock`, C's
`src/lock.c`; PLAN-KICK.md §3): the locked door's QUIET way past --
ARCHITECTURE queue item 9's keys half.  **`core/lock.py`** is C's
`pick_lock` in C's order (C 5.0 has no `use_key` -- the key path IS
`pick_lock`, reached through doapply's lock-tool branch, apply.c
4286-4290), with the attempt as C's occupation (`picklock()`, the
`_meal` generator pattern): the door branch whole (the monster-in-the-
doorway refusal, the NODOOR / ISOPEN / BROKEN refusals, the credit
card's unlock-only refusal, the ynq, the chance table card 2*DEX /
pick 3*DEX / key 70+DEX), the container branch (the box under the
feet -- C's u_at arm via getdir's self, NHKF_GETDIR_SELF -- the verb
table, the broken / card refusals, card DEX / pick 4*DEX / key 75+DEX
with the cursed halving), `lock_action()` whole (C's "unlocking"+2 ==
"locking" as the [2:] slice), and the picklock occupation (the
moved-away / moved-box aborts, the per-tick doormask switch WITH its
lines, the 50-tick give-up, the `rn2(100) >= chance` "still busy"
draw, and the success: the trapped door springs -- the doors.py
`b_trapped` PORT MODEL's THIRD caller -- a locked door unlocks to
D_CLOSED, an unlocked one LOCKS (C locks as well as unlocks), a box
toggles `olocked`).  The key ring the plan asked for first was
already in the tree (C's shopkeeper carries a SKELETON_KEY,
makemon.c 703; the port's makemon gives it), and the PickLock skill /
strength rolls the plan named do not exist in this C either (the 5.0
tables read `ACURR(A_DEX)` + `Role_if(PM_ROGUE)` only -- a named skip).
**`ApplyCommand(item_id, dx, dy, confirm)`** + one `step` branch; the
console binds C's own `a` (`a<letter>`, or a bare `a` -> C's getobj
"use or apply", then the direction where `.` is C's getdir-self, then
C's ynq -- the console asks it, the DropCommand.force precedent; the
web port picks `a` up through the shared ladder but auto-answers the
ynq -- a documented front-end gap).  A non-lock tool is refused by the
ladder with C's own apply.c 4209 line.  Every named skip is in the
module docstring with its C span; the draws are duck-typed.  **Tests:**
`tests/test_lock.py` (30), the `a` rows in the keymap table (the kit
gains a skeleton key), the web key-table row.  **THE RUN AND THE
COMMIT LANDED** in the session after (the landing session had no
shell): the verification run is **1787 green** (1757 + 30, exactly the
predicted count), mypy clean over 128 files, flake8 / black clean --
with the one fidelity fix the run turned up: the broken-box refusal
printed the tool's bare name, but C (`ansimpleoname`, lock.c 507-508)
carries the article and the pinning test was right all along, so
`core/lock.py` now reads the port's `an(item.name)`: "You can't fix
its broken lock with a skeleton key."  Committed as **c61a394** (this
record-keeping follow-up lands on top).

**The session before that** landed **the kick wave, phase A** (`#kick`, C's
`src/dokick.c`; PLAN-KICK.md): the locked-door dead end (ARCHITECTURE
queue item 9 / PLAN-SEARCH §5.2) is closed.  `core/kick.py` is C's
`dokick` in C's branch order -- the door half whole (the `rnl(35) <
(STR+DEX+CON)/3` roll, the D_BROKEN crash-open, the trapped door --
the doors.py `b_trapped` PORT MODEL's second caller -- the STR > 18
shatter, "Thwack!!" / "Whammm!!"), `kick_nondoor`'s SDOOR / SCORR arms
(the uncover, with C's locked / trapped wording and the lock kept),
the reduced monster half (the **unconditional** rn2(4) block draw -- C's
leftmost `&&` term -- the block line, `kickdmg` as a DamageEvent
intent; the evasion half named: the port's monsters do not move on a
kick) and the reduced object half (the pit refusal with `find_trap`,
the boulder ouch, "Thump!" + the hurt foot, the one-off `splitobj`,
the `bhit(KICKED_WEAPON)` flight -- the walker's reserved call type --
the `thitmonst` hand-off, the throw landing chain, the sum(quan)
conserved).  `KickCommand` + one `step` branch through
`process_events`; the console binds `#kick` (C's own extended-command
spelling, the direction typed ahead `#kickl` or asked through
`ui/prompts`' DIRECTION question); the web port stays unbound (the
#pray / #talk precedent -- no extended-command syntax, and `k` is its
north key).  Every named skip is in the module docstring with its C
span; the draws are duck-typed (the demo cave's rng) and stay at C's
call sites even where the outcome is a named skip.  **1757 tests
green** (28 new + the keymap rows + the bhit walk test), mypy clean
(126 files), flake8 / black clean; the wave is **committed as
9053694** (this record-keeping follow-up lands on top).  Phase B
(`use_key` / `pick_lock` --
the key ring, the credit card, the PickLock skill) and phase C
(`findit()` / `mfind0()` / the autosearch intrinsic -- PLAN-SEARCH §5's
remainder, detect.c machinery) are not started.

**Two sessions before that** landed **the worldgen wave** (§5 item 0, the first step):
the four failing cavern tests were re-grounded against the C-faithful
`join_map_cleanup` under the fidelity rule. The rooms / monsters /
demo-kit assertions in `tests/test_worldgen_generators.py` became
mklev's (they were C's claims all along -- `fill_ordinary_room`,
mklev.c 974-1170); the cavern asserts its emptiness instead (no room
records, no room-filler monsters, no scattered kit), keeps every check
that is C's or the port's own playability, and a new
`test_a_bare_cavern_holds_no_room_records` pins the emptiness as C's
truth (mkmap.c 246-255) rather than leaving it accidental. No test
deleted, no assertion quietly dropped, and `core/mkmap.py` /
`core/worldgen.py` are untouched -- a C-faithful cavern is empty, and
that stays true. The doc debt this round owed went with it: CHANGES.md
now carries the test-fixing session's entry (Wave 13 and the session's
own) and done/README.md's baseline is current.

**Verification: complete.** mypy **clean** (no issues in 124 source
files, the edited test file included -- and the three `ui/web/tiles.py`
attr-defined errors §4 used to record did NOT reproduce, so that note
is dropped), flake8 **clean** on `tests/test_worldgen_generators.py`,
and the full suite **1729 passed, 0 failures** -- the predicted count
(exactly 1724 + the four re-grounded cavern tests + the one new pin)
confirmed by the run, §5 item 0's exit met. The wave is **committed as
0c7e69c** (this record-keeping follow-up lands on top).

**Three sessions back** landed **the test-fixing session**: with the
test suite verified against C (fixed against `../NetHack` in
fafe462/564d1ad) as ground truth, the failing tests were treated as
`core/*.py` defects and fixed one module at a time. 54 failing tests
became sixteen core fixes (the ledger is §2). The session also recovered
an interrupted one's tree and committed it, including the web port's
atlas files, which had been untracked and lost with the first recovery.
**1724 tests green; the four worldgen failures were known, documented,
and deliberately left -- for the worldgen wave, which the session since
landed (§2 below).**

**An earlier session** landed the search command
(`PLAN-SEARCH.md`, the `src/detect.c` port) and the dungeon depth that
makes it matter. The question that opened it was "how would one
implement Search?": some mklev caves could not be completed, because
the ported level generator hides doors (`mklev.maybe_sdoor` from depth
3 on) and corridor steps (`dig_corridor`'s SCORR) and the port had no
`s` key. The second half of the question -- "max_depth 3 is too little
to experiment with" -- was the same bug seen from the other side: three
levels is one deeper than the first depth that can hide anything, so
the generator's depth rules could never fire at all.

**The session before that** landed PLAN-THROW phase B (the handoff
before that one's next step): `core/throw.py`, the hero's `t` -- the
single-shot path of `src/dothrow.c` -- plus the keymap commit the plan
names (§3.8): `t` is C's throw key, talk moves to `#talk`. That session
opened by recovering an interrupted one: the phase B work was fully
written on disk and green but uncommitted (and `PLAN-THROW.md`'s header
already claimed it landed), so it verified the work (pytest / mypy /
flake8), committed it, and synced the docs.

**Earlier rounds of the throw wave:** the round-4 review fix
(`obj_no_longer_held`: C's `src/do.c` 890-920 did not exist in any call
path; this session implemented it, its two C call sites, the `rng`
plumbing the proofed knife's roll needs, and ten mutation-checked tests)
and the round-3 review fix (the review of `b3f94bc` found one real
behavioural defect -- `thitmonst`'s to-hit was missing C's
`find_mac(mon)` term, worth +10 against a bare goblin -- and one place
where the tests asserted only "a hit happened"; both fixed).

**Wave 11** put one question module for both front-ends: C's two
prompts (`getobj()` / `getdir()`) moved to `ui/prompts.py`, grew the
ladder itself (`reply` / `interview` / `nothing_to_ask` and one set of
C's lines), and `ui/console.py` runs it through a `Host` -- so the
console's two-keystroke commands are C's questions too, and a refusal
is written once. See CHANGES.md "Wave 11".

## 2. Status

**Done (this session -- the keys wave, PLAN-KICK.md phase B; the run
and the commit landed in the session after, c61a394):**

- **`core/lock.py`** -- C's `pick_lock` (src/lock.c) in C's order, the
  attempt as C's occupation (`picklock()` as a generator, the `_meal`
  pattern): the door branch whole, the container branch (C's u_at arm
  via getdir's self), `lock_action()` whole (the "+2" trick as the
  [2:] slice), the 50-tick give-up, the `rn2(100) >= chance` draw, and
  the success state changes (the trapped door springs -- the
  `b_trapped` PORT MODEL's third caller; locked -> D_CLOSED; unlocked
  -> D_LOCKED; a box toggles `olocked`).  The named skips (the resume
  branch, the magic-key arms, the autounlock machinery + `autokey()`,
  doapply()'s other branches, the swallow / pit / mimic / lava / blind
  arms, `lknown` / `tknown`, `chest_trap`, the shop billing,
  `exercise()`, the Role_if(PM_ROGUE) bonuses) are all in the module
  docstring with their C spans.
- **`ApplyCommand(item_id, dx, dy, confirm)`** + one `step` branch;
  `a` in the console (C's own apply key: `a<letter>`, a bare `a` asks
  C's getobj "use or apply", the direction follows -- `.` is C's
  getdir-self -- and C's ynq is asked by the console through
  `core.lock.apply_question`, the DropCommand.force precedent).  The
  web port picks `a` up through the shared ladder (the questions are
  C's) but has no yes/no prompt, so it auto-answers the ynq --
  documented.  `main.py`'s help and the README carry the key.
- **Tests:** `tests/test_lock.py` (30), the `a` rows in the keymap
  table test (the kit gains a skeleton key; the lone-`a`-is-a-wait row
  is C's apply now), the web key-table row (`a` joined the ladder).
  **1757 -> 1787 green -- VERIFIED and COMMITTED as c61a394**: pytest
  1787 passed / 0 failures, mypy clean (128 files), flake8 / black
  clean; the one fix the run turned up is the broken-box refusal's
  article (C's `ansimpleoname`, lock.c 507-508 -- the port's
  `an(item.name)`), in `core/lock.py`.
- **Docs:** PLAN-KICK.md (phase B landed, the status header),
  CHANGES.md (Wave 15), ARCHITECTURE.md queue item 9 (both halves
  closed; phase C is the detect wave's), done/README.md's baseline
  line, README.md's keymap + the locked-door paragraph.

**Done (the session before that -- the kick wave, PLAN-KICK.md phase A):**

- **`core/kick.py`** -- C's `dokick` (src/dokick.c), a producer: the
  damage out as DamageEvent intents, step through
  `rules.process_events` (the dothrow pattern).  The door half is
  whole; `kick_nondoor` covers the SDOOR / SCORR arms (the wave's
  point: a locked secret door is UNCOVERED, then kicked again as a
  DOOR square), the altar / fountain arms, iron bars, the staircase /
  stone-wall arms and kick_dumb (the throne / grave / tree / sink arms
  are named skips resolving as kick_ouch -- their C outcomes need
  unported systems); the monster and object halves are reduced with
  every skip named in the module docstring with its C span.  Two house
  rules of the wave: the draws are duck-typed (`_rnl` / `_rnd`
  through `randint`, as `core.detect._rnl` -- the demo cave can kick),
  and a named skip's draw stays at C's call site (kick_ouch's
  wounded-legs roll is drawn; the wound is not ported).
- **`KickCommand(dx, dy)`** + one `step` branch; `#kick` in the
  console (C's own spelling; `#kickl` types the direction ahead, a
  bare `#kick` asks the DIRECTION question -- the `#kick` key in
  `ui/prompts._direction_answer`); `main.py`'s help and the README.
  The web port is unbound by design (the #pray / #offer / #talk
  precedent).
- **`bhit(KICKED_WEAPON)`** -- the walker's reserved call type is
  ported (the walk is the thrown weapon's; C's per-square difference
  is the fhito / fhitm callbacks, which the port does not have).
- **Tests:** `tests/test_kick.py` (28), the `#kick` keymap rows,
  the bhit walk test (the unported-list parametrize loses
  KICKED_WEAPON).  **1729 -> 1757 green**, mypy clean (126 files),
  flake8 / black clean.  Committed as **9053694**.
- **Docs:** PLAN-KICK.md (the spec: phase A landed, phases B/C
  scoped), CHANGES.md (Wave 14), ARCHITECTURE.md queue item 9 (the
  kick half closed; the keys half remains), done/README.md's baseline
  line, README.md's keymap.

**Done (the session before that -- the worldgen wave):**

- **The re-grounding** (`tests/test_worldgen_generators.py`, the only
  code file touched): the four failing tests
  (`test_the_demo_entry_point_builds_and_steps_every_generator`,
  `test_generated_world_is_playable[cavern]`,
  `test_generated_worlds_hold_monsters[cavern]`,
  `test_generated_world_carries_the_demo_kit[cavern]`) now branch on
  the generator -- mklev keeps every assertion it had; cavern asserts
  its emptiness (no room records / no monsters / no floor kit), each
  docstring carrying the C span (mkmap.c 246-255) and the PLAN-SPLEV
  hand-off (`des.monster` / `des.trap` / `des.object`). The
  legal-squares half of the kit test and every playability /
  determinism / random-walk check still run for both generators.
- **The new pin:** `test_a_bare_cavern_holds_no_room_records` -- three
  seeds, `Map.rooms == []` and every tile's `roomno == NO_ROOM`, i.e.
  both of `join_map_cleanup`'s effects asserted directly at the
  `new_world` level (`test_mkmap.py` already pins them at the `mkmap()`
  level; this is the worldgen-level pin §5 item 0 asked for).
- **Untouched, deliberately:** `core/mkmap.py`, `core/worldgen.py`,
  every other test. No test deleted, no assertion quietly dropped; the
  cavern is not stocked to keep the old assertions alive.
- **Docs:** CHANGES.md (Wave 13 + the test-fixing session's missing
  entry, with the C spans), done/README.md (the baseline line -- the
  1724 the test-fixing session never recorded, and the expected 1729 --
  and the PLAN-MKLEV / worldgen row).
- **Verification: complete -- the suite is green.** mypy clean
  (124 files; the §4 `ui/web/tiles.py` quirk did not reproduce -- that
  note is dropped), flake8 clean on the touched test file, and **pytest:
  1729 passed, 0 failures** -- the four cavern failures are gone and
  the new pin passes, §5 item 0's exit met.  The four files are
  committed as **0c7e69c**.

**Done (the test-fixing session -- the session before this one):**

- **The working model:** the verified tests are the ground truth (fixed
  against `../NetHack` in fafe462/564d1ad); a failing test means the
  `core/*.py` code is wrong, not the test. The only test edits were
  where C itself changed a pinned value (`tests/test_o_init.py`'s range
  assertion, now `SCR_MAIL.value - 1`, the first non-magic scroll).
- **The sixteen fixes**, in the order they were worked:
  1. `core/calendar.py::_lt` built `tm_yday` out of `timetuple()`;
     now computed from the datetime (`(now - datetime(year,1,1)).days`).
  2. `core/worn.py::_rn2` used a 1-based adapter (`randint(1, n) - 1`)
     where the house convention (and the 0-based `SeqRng` presets) is
     `randint(0, n - 1)`; fixed.
  3. `core/hunger.py`: all the 0-based rn2 draws were wrong (the
     `_rn2` adapter is used now), `Slow_digestion` is read as an
     intrinsic-or-worn property (it was intrinsics-only, so a worn ring
     suppressed nothing), and the ordinary decrement is suppressed by it
     (C: `!Slow_digestion` in the `(!Unaware || !rn2(10))` compound).
     The two occupation tests went green via the choke draw fix.
  4. `core/mhitu.py::_rn2` -- the same 1-based adapter defect as worn;
     fixed.
  5. `core/mkmap.py::join_map_cleanup()` is now C's (mkmap.c 246-255)
     -- the scaffolding records go back to NO_ROOM and are dropped,
     leaving a cavern with **no room records** (nothing stocks one room
     by room; the C mines filler uses `des.monster` / `des.trap`).
     `init_map` no longer clears `edge` (the vartest seeds it
     elsewhere). **This is the one fix that deliberately breaks four
     pinned worldgen tests** -- see §5.0; under the fidelity rule the
     tests are what gets re-grounded.
  6. `core/mkroom.py::occupied` did not test lava; C's mklev.c
     `#occupied` is `t_at || IS_FURNITURE || is_lava || is_pool ||
     invocation_pos` (the invocation half stays a named skip).
  7. `core/monst_defs.py::M1.NOLIMBS` was `NOEYES | NOHANDS` (0x3000);
     C's `M1_NOLIMBS` is `0x00006000` (monflag.h 99: NOHANDS|0x4000
     (spare)), not NOEYES.
  8. `core/o_init.py::discover_object` only set `oc_encountered`
     separately and only ran the `disco[]` block on a new name; C
     (o_init.c 463-493) enters the block when EITHER half is new.
  9. `core/objects.py`: `SCR_MAIL` is back in the table (C's
     MAIL_STRUCTURES row, objects.h 1262-1265, 0-prob, 0-cost,
     non-magic, fixed description), the generic placeholders are not
     `unique` (C's `GENERIC()` is `nwsh`=1, uniq=0) and the ILLOBJ base
     fills forward from the WEAPON base (the C `bases[illobj] = 0` gap
     -- `o_init.c` 168-208), matching the C fill-forward pass.
  10. `tests/test_occupation.py` (2) -- green via the hunger choke draw
      fix (no edit).
  11. `core/potions.py` + `core/rules.py`: the healing potion is now
      C's `peffect_healing` -- `8 + d(4 + 2*bcsign, 4)` with
      `nxtra = !cursed ? 1 : 0` -- and `heal()` raises the maximum on
      overflow (`healup`'s `u.uhpmax += nxtra`, potion.c 1427-1458)
      instead of capping at the old maximum.
  12. `core/props.py::worn_properties` now follows C's `setworn`
      (worn.c 93-128): the `W_SWAPWEP`/`W_QUIVER` slots are skipped
      whole, the `W_WEP` slot grants only for a weapon or weapon-tool
      (so a potion in the hand conveys nothing), and the alchemy smock's
      altprop gives it poison AND acid resistance.
  13. `core/scrolls.py`: every rn2 draw is a 0-based `_rn2()` now (some
      armor's 1/4 swap, the enchant-weapon spe>=9 rule, the soft +/-5
      evaporate, the elven/high-spe vibration, the armor evaporation,
      the !rn2(spe) +1, the vibration clue and the `(s*s <= 1)`
      moment/while test), the hands twitch/itch verb follows the sign of
      `s`, and `_seffect_enchant_weapon` reads `s` the way C reads it.
  14. `core/step.py`: a wear refusal is C's ECMD_OK (do_wear.c
      2225-2226) -- `step()` checks `can_wear()` up front and returns
      the refusal message before any upkeep / monster turn / clock can
      run.
  15. `core/throw.py`: `ok_to_throw` says C's
      `You_cant("throw or shoot without hands.")` -- "You can't throw
      or shoot without hands."
  16. `core/worn.py::can_wear`: the suit branch tests the cloak first
      (do_wear.c 2178-2188), so a suit over a cloak is the "armor over
      a cloak" line, not the "some armor" arm.
- **The recovered tree, committed:** the working tree (calendar /
  hunger / mhitu / mkmap / mkroom / monst_defs / o_init / objects /
  potions / props / scrolls / rules / types / worn + the
  `tests/test_o_init.py` edit), the three follow-up fixes (step /
  throw / worn), the HANDOFF update, and the web port's atlas files
  (`ui/web/tiles.py` / `ui/web/tile_data.py`, which had been untracked
  and lost with the first recovery) -- the 54 web tests are back in the
  suite (`tests/test_web.py` restored from the setaside move; one stale
  assertion updated in it: a wear refusal is ECMD_OK, no turn spent --
  the earlier ECMD_OK fix the web test predates).
- **Baseline: 1724 tests green.** mypy still reports 3 attr-defined
  errors on `ui/web/tiles.py` / `tile_data.py` -- a tooling quirk of
  the sandbox checkout, not a tree problem (§4): flake8 is clean on
  every touched file and the web suite runs green.
- **Not done / skipped, deliberately: the four worldgen failures.** The
  C-faithful cavern breaks four pinned tests that assert a generated
  cavern has rooms / monsters / the floor kit
  (`tests/test_worldgen_generators.py`). Under the fidelity rule a
  cavern legitimately has no rooms, and C's cavern stocking is the
  `des.monster` / `des.trap` special-level machinery (PLAN-SPLEV), not
  this generator. The reconciliation wave is §5.0.

**Done (the search + depth wave -- PLAN-SEARCH.md):**

- **`core/detect.py`** -- C's search: `dosearch()` (the command, `s`),
  `dosearch0(aflag)` (the 3x3 ring in C's x-outer / y-inner draw
  order) and `find_trap()`.  `SDOOR` -> `DOOR` through the existing
  `mklev.cvt_sdoor_to_door` (so a found door keeps `D_TRAPPED` and
  `D_LOCKED`), `SCORR` -> `CORR`, each at 1 chance in `7 - fund` per
  square, and the trap half at 1 in 8.  `fund` is the lens bonus (+2,
  not while blind), capped at 5; the artifact half is a named STUB.
  Every other STUB is named in the module docstring with its reason
  (`mfind0`, `u.uswallow`, `feel_location`, `exercise(A_WIS)`,
  `nomul(0)`, `cmd_safety_prevention`, the statue trap).
- **`core.traps.trapname()` + `TRAP_NAMES`** (C: trap.c, the defsym.h
  `explanation` column; a test asserts the table covers every
  `TrapType`) and **`core.hacklib_inflection.an()`** (C: objnam.c's
  `just_an` article pick, re-exported through `core.hacklib`) -- the
  two pieces C's `You("find %s.", an(trapname(...)))` is built from,
  in the modules that own them in C.
- **`SearchCommand`** + one `step` branch + the `s` key in
  `ui/console.read_command` and `ui/web.server.command_for_key`.  It
  asks nothing first (C's dosearch reads no getobj / getdir), so it
  never touches `ui/prompts.py`; it costs a turn (C's ECMD_TIME).
- **A 20-level dungeon**: `core.worldgen.DEFAULT_DEPTH`,
  `new_world(levels=DEFAULT_DEPTH)`, and `--depth N` in both
  front-ends through one parser (`main.depth_arg`, which
  `ui.web.server.parse_args` calls).  Level 1 is untouched -- no
  generator reads a level's depth except when building it -- so every
  pinned demo expectation still holds.
- **Tests:** the new `tests/test_detect.py` (29 cases), the two keymap
  tables, the `--depth` parser, and a generate-every-level guard over
  all three generators.  **1679 -> 1713 tests green**, mypy clean
  (125 files), flake8 / black clean on every touched file.
- **Docs:** `CHANGES.md` (Wave 12), `PLAN-SEARCH.md`, `README.md`,
  `ARCHITECTURE.md` (queue item 9 = the locked-door follow-up),
  `main.py`'s help and the web port's banner.

**Done (the shared question ladder, Wave 11):**

- **`ui/web/prompts.py` -> `ui/prompts.py`** (a pure module, and
  `ui.web` imports the console, so keeping it there would have been a
  cycle).  `ui/web/prompts.py` remains as the one-line bridge
  (`from ..prompts import *`), `ui/__init__.py` imports `prompts`
  explicitly, and `tests/test_prompts.py` is its own suite now.
- **The ladder is data, not a loop per front-end:** `reply()` is one key
  at the open question (the question still open / closed, the command,
  and C's lines), `interview()` loops it for a front-end that can block
  (`Host`: `ask` -> one key, `tell` -> one line), `nothing_to_ask()` is
  the empty-pack rule, and `NEVER_MIND` / `NOTHING_CARRIED` /
  `NO_SUCH_OBJECT` / `STRANGE_DIRECTION` / `silly_thing()` are the only
  copies of C's lines.  `ui/web/server.py`'s `Game.reply` is now
  `prompts.reply` plus the log, and `ui/console.py` supplies
  `_Console` (the `Host`): `input()`, `print`, the message log, and the
  terminal's wire format (an arrow's escape sequence becomes the getdir
  key it means; an empty line is ESC).
- **`read_command(world, prompt, log)`** -- the new `log` is where the
  console keeps those refusal lines, so `render()` shows them instead
  of the next screen clear wiping them (`main.py` passes its log).
- **The console's keymap is C's:** a direction is a getdir keystroke
  (`h j k l y u b n`, arrows included; `n` is south-east), the throw's
  third axis is `<` / `>`, `c` opens getdir (so `ck` closes to the
  north and the old `c<n/s/e/w>` is gone), a non-direction is C's
  "What a strange direction!" instead of the east default, and
  `q<letter>` on a non-potion is a `QuaffCommand` the core refuses.
  What stays the console's: the lone `w` / `Q`, and the drop family's
  `d3<letter>` / `D,` grammar (a count cannot be clicked, so the web
  has the question only) -- both routes now ask the corpse paranoia.

**Done (the round-4 review fix -- `obj_no_longer_held`):**

- **`core.mkobj.obj_no_longer_held(world, item, rng=None)`** — the C
  function whole except its billing: recurse into a container's
  contents, then the one switch arm (a `CRYSKNIFE` becomes a
  `WORM_TOOTH`; an `oerodeproof` one only on a die of 0, and the flag
  clears).  The retype moves `otyp` **and** `name` (the name is what
  `invent.mergable` compares), re-stamps `owt`, keeps the coarse
  `otype` and `spe`.  `costly_alteration(obj, COST_DEGRD)` is a named
  skip.  C's call from `throwit`'s landing (dothrow.c 1864) is
  covered by the port's single `place_object` call — the retype is
  idempotent, so one call gives C's answer.
- **The two ported call sites**, in C's order: `place_object` (its
  first act, mkobj.c 2345 — so the drop, the throw landing and every
  generator path get it structurally) and `add_to_container` under
  C's guard `container.carrier is None` (mkobj.c 2697: a container in
  a pack keeps its contents held).
- **The `rng` plumbing**: `place_object` / `add_to_container` /
  `dropx` / `dropy` / `dropz` / `can_twoweapon` / `drop_uswapwep` /
  `_throwit_dz` gained it (defaults keep the hand-built test kits
  compiling; every shipping caller passes its own).  Only a proofed
  knife draws (`randint`, the runtime duck-type — `random.Random` has
  no `rn2`), so `SeqRng()` empty stays a tripwire.
- **Tests** — `tests/test_mkobj.py`, the new section: throw, drop,
  floor container, the recursion (drop a carried sack), the guard both
  ways, a bag-inside-a-backpack (C compares `where`, not "is it in a
  pack"), the proofed 0/1 boundary pair with `oerodeproof` cleared,
  one die for a proofed stack, the retype-before-`stackobj` merge, and
  "everything else untouched".  Every case was mutation-checked (the
  call commented out, the guard inverted, the roll inverted, the
  recursion removed) and each fails the case that pins it.
- **Docs**: `done/PLAN-DROP.md`'s row (it claimed `wield.uwepgone`
  covered this function; a different function), `PLAN-THROW.md` §2.3 +
  the baseline line, `CHANGES.md`.

**Done (the round-3 review fixes):**

- **`thitmonst` reads `find_mac(mon)`** (C 2092, `src/worn.c`
  717-736).  New `worn.find_mac(world, mon)` — the monster-side twin
  of `uac` (C find_ac): the PerMonst ROW's `ac` minus the `ac_bonus`
  gear sum (worn armour's `ARM_BONUS` + the amulet of guarding's 2),
  clamped to `±AC_MAX`.  Monsters wear nothing until `m_dowear` lands,
  so today it is the row value; the gear half is real for the day it
  does.  `core.throw` uses it in the to-hit base, matching the port's
  melee (`uhitm._weapon_attack` reads `mdata.ac`).  The skip list in
  `core/throw.py` is corrected: `find_mac` is no longer a named skip,
  `check_caitiff` (2210) is.
- **The to-hit arithmetic is pinned at the die boundary.**
  `tests/test_throw.py::test_the_to_hit_die_boundary_pins_the_arithmetic`
  — the sleeping-goblin fixture's to-hit is 17, so a die of 17 hits
  and an 18 misses (any positive to-hit hits, which is why the old
  `SeqRng(1, …)` could not see the bug).
  `::test_the_targets_armour_moves_the_to_hit_boundary` puts leather
  armour on the target (find_mac 8) and the boundary moves to 15 / 16
  — that is find_mac's gear half pinned too.
  `tests/test_worn.py::test_find_mac_reads_the_row_and_the_worn_armour`
  covers the function itself (row base, armour, amulet, the flat-stat
  fallback, the clamp).
- **Doc corrections:** the phase B spec and the handoff claimed the
  dagger took C 2244's −2 "not meant to be thrown" penalty; a dagger
  pierces, so `throwing_weapon()` is true and C 2242's +2 applies (the
  code always did this — only the prose was wrong, and the old test
  could not tell).  `PLAN-THROW.md` §4 phase B item 5 and §4 of this
  file are corrected, and the plan's header records the new baseline.

**Done (PLAN-THROW phase B, commit b3f94bc):**

- **`core/throw.py` (phase B):** `dothrow` (351-376) → `ok_to_throw`
  (296-313, the notake / nohands refusals — the hero is a human so
  neither arm fires; the `check_capacity()` refusal is a *named* skip,
  §5.14) → `throw_ok` (316-348, the getobj filter as a pure
  "suggest" / "downplay" verdict) → `throw_obj` (86-293, the
  single-shot half: the refusals in C's order — canletgo (the drop
  wave's gate, welded already inside), "It's too heavy" (boulder
  without `throws_rocks`), "at yourself", the wet towel — the
  multishot block (C 171-260) is phase C's, the count is 1; the slot
  clear runs in C's order, in-pack, before the `freeinv`, and only on
  the unsplit item) → `throwit` (1510-1905, the `dz == 0` flight: the
  range from strength and weight, `bhit`, the landing
  `flooreffects` → `place_object` → `stackobj` — `stackobj`'s second
  caller — plus the minimal `dz != 0` landings until phase E) →
  `throwit_mon_hit` (1482-1507) → `thitmonst` (2066-2362, the weapon
  / ammo / `HEAVY_IRON_BALL` / `BOULDER` branches — the egg / pie /
  venom / potion arms take C's final else until E/F) → `tmiss`
  (2006-2023, the miss line + the 1/3 wake) → `omon_adj`
  (1968-2003, size / sleep / immobilized / object, the 1/10 un-freeze
  under C's guards).  **`thitmonst` has no `hmon` to call** (`uhitm`'s
  `hmon_hitmon` is a raising stub): it EMITS its `DamageEvent` /
  `StatusEvent` intents and `step` runs them through
  `rules.process_events` (the uhitm / mhitu producer pattern, never a
  direct hp write).  The phase-0 needs list and every named skip (each
  with its C span) are in the module docstring.
- **`ThrowCommand(item_id, dx, dy, dz)`** + one `step` branch (the
  hero phase, through `process_events`).  The console: `t<letter>`
  then the direction prompt (`u` / `d` for the third axis; `>` / `<`
  stay the stairs; an unknown answer is the east default), a bare `t`
  asks which item first (C's getobj half), a cancelled prompt is a
  wait (C: ECMD_CANCEL).  The §3.8 keymap commit moved with it: `t` →
  throw **and** talk → `#talk` (`ui/console.py`, `main.py`'s help,
  `README.md`, and both bindings pinned in the keymap table test).
- **Two status effects** in `rules._apply_status_event`: `"wake"`
  (tmiss's wake — the sleep counter clears; C's anger / mavenge
  bookkeeping is a named skip) and `"unstick"` (omon_adj's 1/10
  un-freeze — the stuck counter clears).  The draws stay at C's call
  sites (the SeqRng suites count them); the state change rides the
  choke point.
- **Tests:** the phase B section of `tests/test_throw.py` — the demo
  dagger east to the wall (out of the pack, `world.turn` +1, "You
  throw the dagger.", draw-free — an empty `SeqRng` is the tripwire);
  the `SeqRng`-forced hit emits the table's `wsdam` as a `DamageEvent`
  (the to-hit arithmetic spelled out in the docstring, including the
  two terms the plan's own numbers forgot — see §4); the choke-point
  apply; the miss ("The dagger misses the Goblin.", the landing **on
  the target's square**) + the wake as a `StatusEvent`; throwing the
  wielded weapon (the hand empty, no "(wielded)" tail); the wall
  adjacent (the own square); the refusals in C's order (too-heavy
  before self, C 127 < 133); the split / merge landing exits; the
  by-hand arrow (halved range + the C line); the `dz` landings; the
  `omon_adj` / `throw_ok` / `ok_to_throw` arms.  **1555 → 1570 tests
  green**, mypy clean over 114 files, flake8 / black clean on the
  touched files.
- **Docs in the same commit:** CHANGES.md ("Wave 7a (PLAN-THROW phase
  B)"), PLAN-THROW.md (the status header, the phase B ✅ marks, the
  "beyond it" correction), done/README.md (the PLAN-THROW row, the
  order item and the baseline line).

**Not done:** the worldgen wave (§5.0), PLAN-THROW phases C–H (the
volley / `f` + quiver / up-down / breakage / monsters that throw /
spit + gold + tether), the rest of Wave 6 (PLAN-INVENT C→E →
PLAN-PICKUP) and PLAN-BREATH.  Phase C is writable today —
`splitobj`, the merge rules, `stackobj` and `freeinv` are all in the
tree, and `dothrow` already receives the `shotlimit` value (the
console's `3t` prefix is what phase C wires).

## 3. Files to read first (for the worldgen wave -- LANDED, kept for
   the record; see §2 for what changed)

**The wave has landed:** the tests are re-grounded (the cavern's
emptiness pinned as C's truth) and the docs are synced -- except the
run and the commit, which are owed (§5 item 0's tail).  The notes below
describe the state that made the wave necessary; they still read true
of the tree.

1. `core/mkmap.py` -- `join_map_cleanup()` (the fix that broke the
   four tests) is C's verbatim (mkmap.c 246-255): the cavern's
   temporary rooms are thrown away and every `roomno` wiped.  It stays.
   The module docstring already says why: a cavern has no rooms, so
   nothing stocks it room by room (C's mines / cavern stocking is
   `des.monster` / `des.trap` -- special-level machinery, PLAN-SPLEV).
2. `tests/test_worldgen_generators.py` -- the four failures, all in
   the cavern parametrization (now re-grounded):
   `test_the_demo_entry_point_builds_and_steps_every_generator`
   (asserts `w.map.rooms` for every generated generator),
   `test_generated_world_is_playable[cavern]` (same `rooms` assert),
   `test_generated_worlds_hold_monsters[cavern]` (counts monsters the
   room filler placed) and
   `test_generated_world_carries_the_demo_kit[cavern]` (the port's own
   floor-kit scene, laid via the room machinery).
3. `core/worldgen.py` -- where the demo floor kit
   (`demo_floor_items`) and the generated-level population hook in,
   and what reads `Map.rooms` on the cavern path.

**The decision the wave makes, under the fidelity rule:** C's cavern
has no rooms and no room-by-room stocking, so the tests are what get
re-grounded, not the generator.  Concretely: the rooms / monsters /
demo-kit assertions become MKLEV's (they were never C claims -- the
test module's own docstring says the generated-side expectations are
the port's scene), the cavern keeps every check that is C's or the
port's own playability (walkable hero, staircases, determinism, legal
item squares, the random-walk smoke), and the cavern's emptiness is
*pinned as C's truth* rather than left accidental -- e.g. a test that a
bare cavern carries no room records, with the stocking named as
PLAN-SPLEV's `des` work.  Do NOT stock the cavern with rooms or a
room-filler to keep the old assertions alive; do NOT delete any test.
Record the re-grounding in CHANGES.md with the C spans, and update
`done/README.md`'s baseline line and the worldgen row in the same
commit.

## 3b. Files to read first (for the locked-door wave -- phase A LANDED;
   what remains is phase B, the keys)

**Phase A has landed** (§2): `#kick` / `core/kick.py` closes the
locked-door dead end.  What remains of the wave is **phase B**
(`use_key` / `pick_lock`, PLAN-KICK.md §3): the key ring, the credit
card and the PickLock skill first -- lock.c's inventory, which the
shop's locked door motivates.  The notes below still read true of the
tree, and `core/kick.py` now stands where `core/doors.py`'s `b_trapped`
STUB wanted a second caller.

1. `core/detect.py` + `PLAN-SEARCH.md` — what the search does and
   leaves undone (the `D_LOCKED` answer).
2. `core/doors.py` — `open_door` / `close_door`; C's `dokick`
   (`src/dokick.c`) is the sibling of the two, and its `b_trapped`
   call is the module's existing STUB.
3. `core/door`-side data: `DoorMask` in `core/types.py`
   (`CLOSED` / `LOCKED` / `TRAPPED` / `BROKEN`) and
   `mklev.dosdoor`'s lottery, which decides what a generated door is.
4. `ui/prompts.py` — `#kick` needs a `getdir`, so it is the first new
   command in a while that goes through the shared ladder (`ask()`
   returns a `Question`, the front-ends only bind the key).

## 3c. Files to read first (for phase C)
1. `core/throw.py` — `throw_obj` is where the multishot block (C
  171-260) lands in place of the fixed count of 1, with the
  `shotlimit` clamp and the "You shoot N X." line; `throwit`'s
  landing chain is what each shot of the volley re-uses.
2. `PLAN-THROW.md` §4 phase C (the `multishot_class_bonus` role
  table at dothrow.c 38-83, the skill switch via
  `weapon.uwep_skill_type` + `Skills`, the ammo / launcher / race /
  crossbow-strength rules, the `rnd(multishot)` draw, the
  `shotlimit` clamp, the volley loop with the projected-hp abort
  and `endmultishot`) and §5.12 (the `m_shot` global becomes a
  `Volley` value) + §6 "The volley outlives the target" (the `mhitu`
  `hero_hp` projected-hp trick — damage is applied by
  `process_events` after the producer returns, so a naive loop
  over-shoots a dead target).
3. `core/weapon.py` — `Skills` / `P_SKILL` / `weapon_type` /
  `uwep_skill_type` / `weapon_hit_bonus` are the skill-switch
  inputs; `multishot_class_bonus` does not exist yet (phase C
  creates it, C span 38-83).
4. `core/drop.py`'s `D` batch loop — the snapshot pattern the volley
  loop should follow (a snapshot of (item id, count) pairs; a split /
  merge inside the loop cannot invalidate the entries behind it).
5. `tests/test_stacking.py` + the phase B section of
  `tests/test_throw.py` — the split / merge landing exits are pinned;
  phase C adds the `sum(quan)` conservation invariant (pack + floor).

## 4. Key discoveries
- **The 0-based `randint(0, n - 1)` convention is a house rule, and
  three modules had silently violated it.**  `worn._rn2` and
  `mhitu._rn2` both used a 1-based adapter (`randint(1, n) - 1`), and
  `hunger.py` / `scrolls.py` had 1-based draws throughout.  The house
  convention (and the `SeqRng` presets the suites count) is 0-based:
  `randint(0, n - 1)`, which for `core.rnd.Rng` *is* C's `rn2(n)`.
  Any new draw code should use the module's `_rn2()` adapter, and a
  reviewer should grep for `randint(1,` as a bug class, not a one-off.
- **Verified tests are ground truth; a failing test is a core defect.**
  The suite was fixed against `../NetHack` (fafe462/564d1ad); when a
  verified test failed, the fix went into `core/*.py`, never into the
  test.  The only test edits were where C itself moved a pinned value
  (`test_o_init.py`'s range bound).  The corollary from this session:
  four tests that were NEVER C-verified (the cavern worldgen pins) are
  the port's scene, and when they disagree with a C-faithful core, the
  tests are re-grounded -- see §3.
- **A C-faithful cavern is empty, and that is correct.**
  `join_map_cleanup` (mkmap.c 246-255) discards the scaffolding rooms
  and wipes every `roomno`; C stocks caverns through the special-level
  `des.monster` / `des.trap` machinery, which pyhack does not have
  until PLAN-SPLEV.  The four failing worldgen tests predate the fix
  and assert a room-stocked cavern; under the fidelity rule they are
  what changes (§5.0).  Do not "restore" the old behaviour.
- ~~**The 3 mypy attr-defined errors on `ui/web/tiles.py` /
  `tile_data.py` are a sandbox tooling quirk, not a tree problem.**~~
  **Resolved and dropped:** the worldgen wave's mypy run is clean over
  all 124 source files (the errors did not reproduce against the files
  as checked in, exactly as this note predicted).
- **C's `rnl()` cannot be called on the demo cave's rng.**  Every
  search draws (`rnl(7 - fund)` per secret square, `rnl(8)` per trap),
  and the pinned demo world runs on `random.Random` -- which has no
  `rnl`, no `rn2`, nothing of C's family.  `core.doors.open_door` gets
  away with `rng.rnl(20, 0)` because a door only exists on a generated
  level, whose rng is `core.rnd.Rng`; the search does not (the demo
  cave has ten traps to find).  `_detect._rnl()` therefore draws
  through the duck-typed vocabulary -- `rng.randint(0, n - 1)`, which
  for `Rng` *is* `rn2(n)`, so a generated level's draws are C's.  Any
  new command that can run on the demo map has the same constraint.
- **`an()` is a real function, not a prefix.**  C's `just_an()`
  (objnam.c 2138) has the no-article names (`"the ..."`, `"molten
  lava"`, `"iron bars"`, `"ice"`), the single-letter branch, the
  "sounds like a consonant" exceptions (`a one-eyed`, `a unicorn`,
  `a useful`) and the `x` rule.  Porting it whole cost 20 lines and
  settled "a pit" / "an arrow trap" / "a trap door" in one place
  instead of a hand-written table; it also turned up a C quirk worth
  not "fixing": the `x` rule looks only at the next letter, so C
  prints **"an xylophone"**.  No trap name starts with an `x`, and
  the port matches C.
- **Search on the demo cave reveals that `findit()` is the noisy
  one.**  `dosearch0` prints *nothing* when the ring holds nothing;
  "You don't find anything." belongs to `findit()` (the wand of
  secret door detection / `^E` path, detect.c 1791-1898), which is a
  different function and still unported.  So a quiet `s` is correct,
  not a missing message.
- **A raised depth default is a one-line change with a wide blast
  radius, and it survived because level 1 is depth-independent.**  No
  generator reads a level's depth except the one it is building, so
  `new_world()` at depth 3 and at depth 20 produce the *same* level 1
  -- the only test fallout was two "Level 1 of 3" strings.  What
  *does* move is anything reading `max_lev`: the shop roll's
  `depth < max_lev - 5` cap (dead at 3, live at 20) and the staircase
  placement.  `tests/test_worldgen_generators.py` now generates every
  level of the default dungeon for all three generators, which is the
  guard that keeps the special rooms / staircases honest at depth.
- **A locked secret door is the remaining dead end.**  `dosdoor`
  makes 1 SDOOR in 5 `D_LOCKED` (and every shop's door locked), and
  `cvt_sdoor_to_door` keeps the lock (C: `if (!(newmask & D_LOCKED))
  newmask |= D_CLOSED;`).  `core.doors.open_door` answers "This door
  is locked." and the port has no kick and no keys, so a found-but-
  locked door still seals the room.  Filed as ARCHITECTURE.md queue
  item 9 / PLAN-SEARCH.md §5 -- it is a `lock.c` wave, not a
  `detect.c` one.
- **`obj_no_longer_held` did not exist, and a plan row said it did.**
  `done/PLAN-DROP.md:36` mapped `do.c` 892-920 to "`wield.uwepgone` &
  co." — a different function (`wield.c` 877-890, emptying `W_WEP`).
  The real one is the crysknife reversion plus a recursion into a
  container's contents.  It was unreachable from a keypress (both
  knife rows have `prob = 0`; the scroll's worm-tooth <-> crysknife
  arm is a named skip), which is why a green suite hid it.  Docs are
  not evidence — grep the tree.
- **A latent-fidelity fix needs a test that fails without it.**  Each
  new case was mutation-checked: commenting out the `place_object`
  call failed 6 of the 10, inverting the guard failed 3, inverting the
  roll and deleting the recursion failed 3 more.  A test written after
  the code that never saw a failure proves nothing (`SeqRng(1, 3)`
  from the round-3 lesson).
- **Only a *proofed* knife draws, so the four probes must run on an
  empty `SeqRng`.**  C's `!obj->oerodeproof || !rn2(10)` short-circuits:
  a normal crysknife costs no draw, which is why an empty `SeqRng` is
  the right tripwire for the throw / drop paths and `SeqRng(0)` /
  `SeqRng(1)` is the right pair for the proofed one.
- **The retype must land before `stackobj`.**  `invent.mergable`
  compares `Item.name`, so a knife that kept the name "crysknife"
  would refuse to join a worm tooth pile; C gets the order right
  because its `obj_no_longer_held` (1864) precedes its `stackobj`
  (1894), and the port gets it right because the call is inside
  `place_object`.  That merge is the observable proof of the ordering.
- **A session once wrote all of phase B and then died before
  committing** — the work was on disk (untracked `core/throw.py`,
  modified step / console / rules / commands / tests / docs), green at
  1570, and `PLAN-THROW.md`'s header already claimed "phase B landed"
  although no commit existed.  The recovery was: run the suite, run
  mypy / flake8, read every diff, commit.  Trust the tree, not the
  docs — here the docs were ahead of the git state.  (The dead
  session's `tests/_debug_throw.py.bak` has since been removed --
  verified gone from the tree; a future recovery should check for
  strays the same way.)
- **The plan's own to-hit arithmetic was wrong about one term — and
  the missing `find_mac` term was the real bug.**  The phase B spec
  said a dagger took C 2244's −2 ("not meant to be thrown: a dagger is
  not in `weapon.throwing_weapon`'s set").  That is false —
  `throwing_weapon()` is C's `is_blade && !is_sword && PIERCE`, and a
  dagger pierces (the same file's own
  `test_the_demo_dagger_is_a_throwing_weapon` asserted it all along),
  so the code's +2 (C 2242) was right and only the prose was wrong.
  What the code *did* lack was `find_mac(mon)`, filed as a named skip
  ("no monster armor") because the reviewer of record read it as
  dependent on worn armour.  Its base is `mon->data->ac` — the PerMonst
  row every ported monster has — so it was readable all along and
  worth +10 against a bare goblin (row ac 10).  A thrown dagger hit
  ~35 % of the time instead of C's ~85 %, and disagreed with the
  port's own melee.  The `Skills()` default of `P_ISRESTRICTED` (−4)
  was the genuine second term; the tests set `P_BASIC` (the C
  fresh-hero state) so the arithmetic is C's.
- **A test that only asserts "a hit" tests nothing about the
  arithmetic.**  `SeqRng.randint` returns presets verbatim, so
  `SeqRng(1, 3)` made the die 1 — and every positive to-hit hits a 1.
  3, 7 and 17 were indistinguishable, which is exactly how the missing
  `find_mac` survived a green suite.  The fix is the boundary pair
  (17 hits / 18 misses) plus the armour-shifted pair (15 / 16): they
  fail if any term moves.
- **The welded refusal message is C's — the "weldmsg" note was a false
  alarm.**  C's throw path refuses a welded weapon inside `canletgo`
  (do.c 672-684: "You cannot %s %s welded to your %s.") — the exact
  line the port prints — and C's comment there says "no weldmsg()".
  `throw_obj`'s later `welded` / `weldmsg` arm (dothrow.c 150-154) is
  unreachable once `canletgo` has refused.  Nothing to fix; do not
  "correct" the message to weldmsg's "Your weapon is welded to your
  hand!" — that is a DIFFERENT call site.
- **The miss lands ON the target's square, not "beyond it."**  The
  plan's phase B item 5 said the missile lands beyond the target;
  C's `bhit` and the walker both stop the missile ON the monster's
  square and the landing uses `gb.bhitpos`.  The test pins the
  target's square; the plan's wording is corrected in its test item.
- **The wake and the un-freeze are new `StatusEvent` effects, not
  direct counter writes.**  `"wake"` (tmiss's 1/3) and `"unstick"`
  (omon_adj's 1/10) are applied in `rules._apply_status_event`; the
  draw stays at C's call site (the SeqRng suites count it) and the
  counter clear goes through the choke point — the same shape the
  ring wave used for its discovery events.
- **`shotlimit` is a value, not a prefix, in the core.**  `dothrow`
  takes it as a parameter (decision 12 / §5.15 — the C global
  becomes a value); phase B's only use is the "You throw 1 X." line
  for a prefixed throw.  Phase C adds the console's count-prefix
  parse and the clamp.

## 5. Next steps
0. ~~**The worldgen wave**~~ -- **DONE, verified and committed**
   (this session; §2): the four cavern tests are re-grounded, the
   emptiness is pinned (`test_a_bare_cavern_holds_no_room_records`),
   the CHANGES.md entry (Wave 13 + the test-fixing session's) and
   done/README.md's baseline and worldgen row are updated, and no
   generator / test was deleted.  Verification: mypy clean (124
   files), flake8 clean, **pytest 1729 passed / 0 failures** (the exit
   condition).  Committed as **0c7e69c**.
0b. ~~**The verification run + commit of the keys wave**~~ -- **DONE**
   (the session after the landing session): pytest **1787 passed /
   0 failures** (the predicted count, exactly), mypy clean over **128
   files** (one more than the 127 estimate -- `core/lock.py` and
   `tests/test_lock.py` both landed), flake8 / black clean.  The one
   red the run found was a real fidelity defect in `core/lock.py` --
   the broken-box refusal printed the tool's bare name; C
   (`ansimpleoname`, lock.c 507-508) carries the article, and the
   pinning test was right all along -- fixed with the port's `an()`,
   under the fidelity rule (C wins; the test was already grounded).
   Committed as **c61a394** (the §5 item 0 tail pattern; the strays
   check per §4 found one untracked note file, `ADDITIONAL_INFO.md`,
   deliberately left out of the wave commit).
1. ~~**`lock.c`'s kick and keys**~~ -- **phases A and B landed**
   (PLAN-KICK.md): `#kick` / `core/kick.py` (phase A, wave 14) closes
   the locked-door dead end (queue item 9, PLAN-SEARCH.md §5.2), and
   `a` / `core/lock.py` (phase B, wave 15 -- this session, run owed per
   item 0b) is the quiet way past: C 5.0 has no `use_key`, the key path
   IS `pick_lock` (doapply's lock-tool branch), the door and chest
   branches with the picklock occupation, and the key ring was already
   in the tree (the shopkeeper's makemon kit).  What remains of the
   item is **phase C** (PLAN-KICK.md §4) only -- the detect.c remainder
   PLAN-SEARCH §5 lists with it: `findit()`, `mfind0()` and the
   autosearch intrinsic (`dosearch0(1)`; the `aflag` parameter is
   already there, gated on `mfind0` per PLAN-SEARCH.md D1) -- which
   belongs to the detect follow-on wave, not to dokick.
2. **PLAN-THROW phase C** (the volley, still in `core/throw.py`):
   `multishot_class_bonus` (dothrow.c 38-83), the skill / role / race
   / crossbow-strength rules, the `rnd(multishot)` draw, the
   `shotlimit` clamp + the console's `3t` prefix, the "You shoot 3
   arrows." line, and the volley loop -- one `splitobj` per shot,
   `freeinv`, `throwit`, the projected-hp abort through
   `endmultishot`.  Exit per the plan: one command, N projectiles,
   one turn; a `sum(quan)` invariant over pack + floor.
   `place_object` / `add_to_container` now take an optional `rng` (the
   proofed-knife roll); a new floor writer must pass one, exactly like
   a new `setu*` writer must go through `wield`.
3. **Then D–H** (`f` + quiver / up-down / breakage / monsters /
   spit + gold + tether).  G is the risky one: `mattacku`'s `range2`
   gate lands *before* the first ranged call site, and the pinned
   demo must draw exactly what it drew (a goblin with an empty pack
   must `thrwmu` → `None` with zero draws).
4. **Then Wave 6's rest** (PLAN-INVENT C→E → PLAN-PICKUP): `objnam`
   (C) is what the pickup / drop / throw / shop messages wait for,
   and it is what deletes the `mshot_xname` note; encumbrance (D) is
   what PLAN-HUNGER's ticker and PLAN-THROW §5.14 wait for.
5. **Then PLAN-BREATH** (`dobuzz`) -- its `stop_occupation` and
   `conftest.equip` prerequisites are in, `core/bhit.py` is the walker
   its beams will migrate onto (PLAN-THROW phase I), and its
   `zap_hit(find_mac(mon), …)` gate is already ported as
   `worn.find_mac`.
6. Small items that can interleave: the 17 `read.c` `seffects()`
   STUBs, the full `mmove()` (monsters still cannot open doors),
   PLAN-MAKEMON phase F's monster groups, `m_dowear` (which is also
   what makes `worn.find_mac`'s gear half live), and the three
   pre-existing E704s in `core/weapon.py`.
7. Doc debt -- **partly carried by the worldgen wave**: CHANGES.md now
   has the test-fixing session's entry and Wave 13's, and
   `done/README.md`'s baseline is current (the cavern-divergence note
   went with them).  What is left: rerun
   `nethack_index/tools/generate_index.py` (INDEX.md still lists
   makemon.c / mkobj.c / mkroom.c / shknam.c as unported); refresh the
   stale status headers of `PLAN-ARMOR.md`, `PLAN-EXPERIENCE.md` and
   `PLAN-INVENT.md`.
8. Keep this file updated per the 5 sections; keep every PLAN status
   header and `done/README.md`'s tables in sync in the same commit.