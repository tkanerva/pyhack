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

**Wave 227 (the `mspeed` consumer + the `nomul` home -- the review's
Steps 1-3): LANDED AND VERIFIED.**  `core.monmove.mcalcmove` reads
`Monster.mspeed` now (mon.c 1138-1146: MSLOW's `(2*m+1)//3` /
`4 + m//3`, MFAST's `(4*m+2)//3`, the adjustment BEFORE the
`m_moving` rounding) -- the Wave-221 state has its consumer.
`core/hack.py` (NEW) is the `hack.c` home: `nomul_zero(world)` (hack.c
4161-4173), with C's `if (gm.multi < nval) return;` guard read through
the port's asleep / fainted / paralysed trio; wired at every `nomul(0)`
site (mthrowu x4, ball, zap x2, teleport; mcastu's two already did it).
The sweep debt: `minstapetrify` runs `mon_adjust_speed(mon, -3)` +
the Monnam stone line, `searches_for_item` the invisibility / speed
arms, `demon_talk` the `is_dprince && minvis` reveal, `_buzz_hero`'s
docstring is true again.  The pythonic pass: `mon_adjust_speed`,
`mcast_spell`, `spell_would_be_useless` and `castmu`'s adtyp switch
are `match` statements; the dead `obj` / `via_lightning` parameters
are gone; `worn._monnam` frames the speed lines ("The goblin is
slowing down." -- the review's message bug).  Ledger: **1793 -> 1776
rows, 427 -> 425 tokens** (`mspeed` + `minvis+mspeed` retired;
`movement-multipliers` keeps ONE row: hack.c 2984-2987's `nomul(-2)`
needs the `gm.multi` counter).  Suite **4736 passed, 64 skipped** (14
new pins + 2 re-grounded to C's guard); mypy / flake8 / black clean;
five mutation checks all caught.

**Wave 226 (the minvis rows Wave 221 unblocked -- the `invisibility`
sweep) is DONE -- its CHANGES.md entry stands** (Ledger 1797 -> 1793
rows, the `invisibility` token keeps its 8; suite 4722 green; its
`des` / `shk` / `mhitm` / `worn` arms are live).

**Wave 225 (the Wave-220 review fidelity fix -- `mcastu.nasty`'s
`msummon(NULL)` + the `trylimit` off-by-one): LANDED AND VERIFIED.**
`nasty`'s hell arm calls `msummon(world, None, rng)` -- C wizard.c 609
is ALWAYS a NULL summoner (`msummon((struct monst *) 0)`), and the
caster's id had been passed instead (no ordinary AT_MAGC caster's
ladder matches: the 1-in-10 Gehennom arm did nothing).
`_caster_pick(world, difcap, s_cls, rng)` is C's `trylimit = 10 + 1;
do { if (!--trylimit) goto nextj; ... }` do-while as a 10-iteration
loop (the port's countdown spent 11 picks per j); it returns None for
C's `goto nextj`.  `pick_nasty`'s juvenile test is the
`endswith((" hatchling", " pup", " cub"))` ladder, the two `.mondata`
imports are merged, and `MAXNASTIES` / `has_aggravatables` /
`aggravate` / `rndcurse` are in `__all__`.  Ledger unchanged: **1797
rows / 427 tokens**.  Suite **4717 passed, 64 skipped** (2 new pins +
4 re-grounded in `tests/test_mcastu.py`); mypy / flake8 / black clean;
four mutation checks all caught.

**Wave 224 (the disintegration halves) is DONE -- its CHANGES.md entry
stands (Ledger 1799 -> 1797 rows, 426 -> 427 tokens, the NEW token
`kill-bookkeeping`; suite 4715 green).**

**Wave 223 (the item-destruction wave -- `core/destroy.py`) is DONE
-- its CHANGES.md entry stands (Ledger 1806 -> 1799 rows, 426 tokens;
suite 4707 green).**  What stays `item-destruction`: throw.py 275
(`container_impact_dmg`, its own wave) and scrolls.py's explode.c
590-683 hero arm (option-system token).

**Wave 222 (the deferred mcastu tails: `nomul(0)`,
`mon_spell_hits_spot`, `flashburn`) and Wave 221 (the `minvis` /
`mspeed` state: `_mcast_disappear` / HASTE_SELF / `_mcast_paralyze`)
are DONE -- their CHANGES.md entries stand; the standing ledger
facts are in the table below (`flashburn` retired to LANDED_SYSTEMS).**

**Waves 218-220 (the deferred mcastu arms: `mcast_insects`, `aggravate` + `rndcurse`, `mcast_summon_mons` + `nasty()` / `pick_nasty()`) are archived to `done/HANDOFF-status-218-220.md`; their CHANGES.md entries stand.**

**Wave 217 (the getpos pre-ask wiring) and Wave 216 (the getpos prompt
loop) are in CHANGES.md -- VERIFIED; their closed ledger rows stand
(`getpos` retired to LANDED_SYSTEMS, `getlin` the new token).**

**Waves 213-215 are archived to `done/HANDOFF-status-213-215.md`**;
their CHANGES.md entries stand.

**Wave 212 (the reachable ride + the tele_restrict gates) is in
CHANGES.md (Wave 212) -- VERIFIED by the Wave-215 whole-suite run; its
4 closed ledger rows stand.**

**Wave 211 (the coordinate prompt: `core/getpos.py`, the getpos.c
data model + pure half) is in CHANGES.md (Wave 211) -- its suite run
passed (4538 green); Waves 216-217 closed the rest of the `getpos`
token (the prompt loop, then the six caller rows).**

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

**Wave 227 (the `mspeed` consumer + the `nomul` home) lessons**

- **C's `nomul(0)` has a GUARD: `if (gm.multi < nval) return;`
  (hack.c 4163-4164).**  For `nval == 0` that is `gm.multi < 0` -- a
  SLEEPING hero is not woken.  Wave 222's `_nomul_zero` docstring
  claimed the guard "never fires for nomul(0)" and two of its pins
  asserted the opposite of C; the port's three `gm.multi < 0`
  stand-ins are asleep / fainted / paralysed (the step's `was_asleep`
  trio), so the guard is modelled there and the pins were re-grounded.
  The sleep-breath pin (test_breathe) was the tripwire that caught it.
- **`u.usleep` is NOT the sleep duration** (`fall_asleep` sets it to
  `svm.moves`, timeout.c 972; `unconscious()` reads it beside
  `gm.multi < 0`).  The port fuses both into `Monster.sleeping`, so
  `nomul`'s `u.usleep = 0` is a no-op for an awake hero -- a
  documented divergence, not a ledger row.
- **A `match` on module-level int constants is a CAPTURE PATTERN**
  (`case ZT_FIRE:` binds the name).  The mcastu switches match on the
  enum members (`case MCastSpell.DEATH_TOUCH:` / `case DmgType.FIRE:`)
  -- dotted value patterns.  The ZT_* #defines stay an if/elif ladder
  for that reason.
- **A monster fixture's `name` is PascalCase and hides a missing
  `Monnam` article.**  The conftest `make_monster(kind=...)` capitalises
  the name, so a substring pin ("moving faster") passed while the text
  read "goblin is suddenly moving faster" (C: "The goblin is ...").
  Set `mon.name = "goblin"` and assert the whole sentence.
- **A ledger row's C SPAN can be wrong even when its prose is right**:
  mthrowu's `gm.multi` nomul(0) was cited as 642-643 (that is
  `gm.mesg_given = 0`); the call is 688-689.  ball's refusal row said
  784-785 (the is_pool test) for the 779 nomul.  Re-read the span
  before closing a row.
- **`movement-multipliers` is really TWO things**: the `nomul(0)`
  cancel (no `gm.multi` state needed -- wake + occupation stop) and
  the NEGATIVE multiplier (`nomul(-2)` / `nomul(-dmg)`).  Only the
  latter needs the counter; the token now keeps exactly one row
  (hack.c 2984-2987).
- **`mcalcmove`'s mspeed arm lands BEFORE the `m_moving` rounding**
  (mon.c 1138-1146 then 1155-1166): a hasted goblin's 8 becomes 0 or
  12, never 8.  A pin on the raw arm passes `m_moving=False` (draw-free).

**Wave 226 (the minvis rows Wave 221 unblocked) lessons**

- **A state wave retires the ledger rows that said "no <field>"** --
  Wave 221 added `Monster.minvis` / `perminvis`, but six `invisibility`
  rows (des / worn x2 / shk / mhitm / minion) still read "no minvis
  field".  Sweep the token's rows after a state wave, not just the
  arms the wave itself names.
- **`w_blocks(obj, W_ARMC) == INVIS` reduces to `otyp == MUMMY_WRAPPING`**
  (the macro's only W_ARMC branch) -- the gate needs no w_blocks port.
- **`perceives(ptr)` is `M1_SEE_INVIS`** (`core.mondata.perceives`) --
  a defender whose row carries the bit sees an invisible aggressor.
- **The mcastu `invisibility` message arms are NOT gated on
  invisibility alone**: every C disjunct also reads `mtmp->mux != u.ux`
  (or `!u_at(mux, muy)`) -- the monster's remembered hero square, the
  `hero-position-memory` stand-in -- and `u.uundetected` /
  `is_obj_mappear` are `hero-disguise`.  They stay open.
- **The Archon resists fire (MR_FIRE)** -- a pyrolisk's fire gaze
  does nothing to it; the seeing-defender pin uses the Angel
  (M1_SEE_INVIS, no MR_FIRE).

**Wave 225 (the Wave-220 review fidelity fix) lessons**

- **`msummon((struct monst *) 0)` is a NULL summoner, not "the caster"**
  (wizard.c 609: "summons like WoY").  Passing the caster's id selects
  the CASTER's minion ladder, which for an ordinary AT_MAGC caster
  (shaman / lich / vampire) matches NO branch and returns empty -- and
  a pin that only asserts "the census did not change" hides it.
- **C's `trylimit = 10 + 1; do { if (!--trylimit) goto nextj; ... }` is a
  decrement-THEN-test do-while: 10 picks, not 11.**  The Python
  test-then-decrement spelling is off by one exactly when the
  rejection chain runs long.  A `for _ in range(10)` loop is both
  shorter and right; `None` is the `goto nextj`.
- **A SeqRng of EXACTLY N presets is the tripwire for an extra draw** --
  the `_caster_pick` pin (ten Aleax rolls against an S_DEMON caster)
  fails loudly on the 11th (pop from empty).
- **`_caster_pick` returns the PM index, not the NASTIES slot** --
  `pick_nasty` answers a PM index (Aleax = 122) though its ROLL_FROM
  preset is the NASTIES slot (40).
- **A zero-stream nasty pick can be DEMOTED by difcap** (cockatrice ->
  chickatrice via `big_to_little`), so "every summoned monster is in
  NASTIES" is NOT a valid assertion for the nasty path.
- **A gate pin on top of a seeded stream needs a delegating wrapper**:
  `_GateRng` intercepts only `randint` (the `_rn2` adapter) and
  `__getattr__`-delegates rn1/rn2/d to the wrapped `Rng` -- the hell
  arm's msummon runs makemon's full draw stream (`rn1(5, 4)` and up),
  which a SeqRng cannot serve.

**Wave 224 (the disintegration halves: `destroy.disintegrate_mon` + the
`zhitu` / `_zap_disintegrate` gear arms) lessons**

- **C's `oresist_disintegration` macro is a SHORT-CIRCUIT `||` chain**
  (zap.c 4752-4754): the DISINT_RES row answers BEFORE
  `obj_resists(obj, 5, 50)` (no draw), while the artifact and amulet
  gates answer AFTER it (their `rn2(100)` is already spent).  A gate
  moved across the roll shifts every later item's preset -- the
  draw-order pin is a trailing item with a preset that only the
  correct order leaves standing.
- **`disintegrate_arm(atmp)`'s `atmp` is a FILTER on C's cascade order**
  (`maybe_destroy_armor`'s `!atmp || atmp == armor`), not a direct
  slot write: `zhitu`'s four TARGETED calls (4492 / 4497-4498 /
  4504-4506) still walk cloak -> suit -> ... -> shield and destroy the
  first piece that IS `atmp` -- which is how C keeps the breath's
  cascade (shield, else suit + cloak, else cloak + shirt) while the
  scroll keeps its own.
- **C's zhitm RETURNS the otmp and dobuzz's tail (4952-4957) speaks
  the line**: the registry dispatch has no out-param, so the line +
  `m_useup` are folded into the arm -- for the SUIT as well as the
  shield (the suit arm is the easy one to leave silent; C prints the
  same "%s %s is disintegrated!" for both).
- **A monster's `find_mac` goes NEGATIVE when it wears a suit** -- the
  same `ac_value` `-rnd` draw trap the hero's `uac` had: raise the
  victim fixture's `ac` (15 for the mithril coat) or the to-hit spends
  a draw nobody budgeted.
- **The port's `dobuzz` appends its `_hit_line` after EVERY hit**;
  C prints the hit line only in the non-fatal else arm (4949-4950), so
  a fatal disintegration reads both "is disintegrated!" and the hits
  line (recorded at `_zap_disintegrate`'s docstring).
- **`UnwornEvent` is no longer emitted by `zap.py`** (Wave 224 routes
  the hero's disintegration through `worn.disintegrate_arm`, which
  removes the item inline via `invent.delobj`); the class and its
  applier stay (PLAN-ZAP-PURE's table records it).

**Wave 223 (the item-destruction wave: `core/destroy.py`) lessons**

- **AD_* numbers are MAGM=1, FIRE=2, COLD=3, SLEE=4, DISN=5,
  ELEC=6, DRST=7, ACID=8** (`core.monst_defs.DmgType`) -- a
  hand-typed mapping guessed FIRE=3 / COLD=2 / ELEC=5 and the
  first mypy-clean draft silently destroyed the wrong classes.
  Read the enum, never guess.
- **`worn.burnarmor`'s C boolean is "torso tier exits TRUE, even
  gearless"** (trap.c 124-138 falls through to `return TRUE`
  regardless of whether a piece was worn).  The port's old
  "non-empty events" reading would have gated `destroy_items`
  off exactly when C runs it.  The return became `(events,
  hit)`; every call site unpacks it.
- **`spec.range > 0` skips the `rn1(7, 7)` range draw** (dobuzz's
  fixture override) -- a pin that caps the range must not budget
  a range preset; the same trap bit the lightning pin (the
  `rnd(10)` preset is 1-based: `_rnd` = `rn2 + 1`, so preset 4
  is dmg 5).
- **A `BurnArmorEvent` applied by the driver consumes the rng
  BEFORE the generator resumes** -- the scroll-fire `FireRng`
  needed a FOURTH scripted value (damage, destroy remainder,
  burnarmor's torso case, resist lottery), not three.
- **The `SKIP:` ledger counts OCCURRENCES**: a deferred-half row
  written in a docstring AND as a code comment is TWO rows
  (destroy.py has 6, not 4).  Count them with grep, not memory.
- **`RIN_FIRE_RESISTANCE` is not `oc_charged`** (charged=0);
  `RIN_ADORNMENT` is.  The chargeit pin needs a charged row.
- **The `chargeit` gate is `rn2(3)` NONZERO** (C 5882) -- preset
  0 falls through to destruction, preset 1 charges.
- **C's `yname` / `Yname2` 1-of-1 form is the bare name** (no
  "One of" prefix when `cnt == 1 && quan == 1`); the port's
  `invent.doname` matches that shape.
- **`SeqRng.rn2(x)` returns `preset % x`** -- a preset of 5 for
  `_rn2(7)` is 5 (not 0); the recharge destruction lottery
  `spe > _rn2(7)` needs a preset ABOVE the spe to spin safely.
- **The `maybe_destroy_item` `useup` loop must break when the
  item leaves `world.items`** (quan hit 0 mid-loop) -- C
  re-reads `obj->quan` the same way, but the port's `useup`
  deletes the Item object.

**Wave 222 (the deferred mcastu tails: `nomul(0)`, `mon_spell_hits_spot`, `flashburn`) lessons**

- **`SeqRng.randint` returns presets VERBATIM (no `% n`)** -- a
  `rn2(26)` preset of 1 is truthy and a preset of 0 is falsy, so a
  gate draw and the `cnt`-collapse draw after it are indistinguishable
  to a `SeqRng` stream: the BURN `magical && !rn2(2)` gate's mutation
  is MASKED (a non-zero preset fails the gate AND zeroes the collapse
  draw in the mutant, so both versions agree).  Record it; do not
  force a seeded `Rng` to catch it.
- **castmu's initial damage dice come BEFORE the switch** (mcastu.c
  240-245, then the AD_MAGM re-roll at 290, then `mon_spell_hits_spot`
  at 294) -- a `SeqRng` stream for the MAGM arm needs fumble + initial
  `d(6, 6)` + re-roll `d(6, 6)` + spot `d(6, 6)` + the wipe walk, in
  that order; the first draft fed the walk into the initial dice and
  the `use_rubout` draws became 1..4 (rubout branch, index out of
  range on a verbatim preset).
- **`burnarmor` loops until something is affected** (worn.c's
  `_ERODE_WALK_ROLLS` cap, 5): a preset 0 with no worn gear re-rolls,
  so a pillar pin needs a terminating stream (preset 1 hits the
  torso tier and always exits).
- **A `LANDED_SYSTEMS` key can coexist with a live row** (the
  `growth_tables` precedent): `engrave` got a key for the wipe while
  throw.py's `u_wipe_engr` row keeps the token in
  `KNOWN_NEED_TOKENS` -- but a DUPLICATE dict key is an F601, so
  merge into the one entry, don't add a second.
- **`nomul(0)`'s observable halves are the wake + the occupation
  stop** (hack.c 4161-4173): `u.usleep = 0` is the hero's `sleeping`
  counter (`StatusEvent("wake")` through the rules choke point) and
  `end_running(TRUE)` is `stop_occupation`; the `gm.multi` /
  `multi_reason` half has no port state and is a documented
  divergence, not a ledger row.  The `if (gm.multi < nval) return`
  guard never fires for `nomul(0)`.

**Wave 221 (mcast_disappear / HASTE_SELF / mcast_paralyze -- the
`minvis` / `mspeed` state) lessons**

- **C's `+1` speed step goes slow -> NORMAL, not fast** (worn.c 502-507:
  `if (permspeed == MSLOW) permspeed = 0; else permspeed = MFAST`), and
  the message still says "suddenly moving faster" (the `adjust > 0`
  disjunct) -- a pin that expects the message to match the direction
  fails; pin the STATE, and pin the "much" branch only through the
  worn-speed-boots override (old 1 + new 2 == 3).
- **The `nomul` tail of `mcast_paralyze` rides `Monster.stunned`**:
  C's `nomul(-dmg)` occupation is the step's `was_asleep` gate, so
  `apply_stun(world, hero.id, dmg)` IS the paralysis -- the row
  re-opened narrowed to 764-766 (only `multi_reason` /
  `nomovemsg` stay).  `mcast_spell`'s dispatch takes `dmg = yield
  from _mcast_paralyze(...)` (the generator RETURNS C's dmg).
- **`Object`'s property field is `oproperty`** (objects_defs.py 404:
  o-p-r-o-p) -- an early draft wrote `oproperty` and mypy caught it;
  the character-level rule plus a byte-exact `read_text` check is
  the reliable spelling check before writing a field access.
- **A token is retired only when its LAST row closes** -- `invisibility`
  and `mspeed` still have rows in monmove / traps / worn / minion /
  shk / des / mhitm, so Wave 221 retires nothing; the pin moved by
  arithmetic (1814 - 6 + 1 = 1809), verified by `test_skip_markers`.

**Wave 220 (mcast_summon_mons + nasty / pick_nasty) lessons**

- **The census-delta return is a masked gate in the seeded run**:
  `nasty`'s `count = monster_census(world) - census` survived
  dropping -- the seeded summon's head count (3) equals its census
  delta (no group spawn).  A pin that only asserts `count == len(new
  actors)` cannot catch it; record it as masked, do not force a
  group-spawn seed.
- **The sleeping / mpeaceful / mtame trio + `set_malign` on a direct
  pick are masked, and they touch only the `makemon`-returned head**
  (as in C): `makemon` itself calls `set_malign` (makemon.py 1144)
  and its own MM_ANGRY handling leaves the head hostile / awake /
  untamed; group members makemon spawns internally keep their own
  state (a leocrotta group member had `malign == 0` despite the
  second `set_malign` call).  Do not pin `malign != 0` on all
  summoned monsters.
- **`MONS[i]` is typed `PerMonst | None`** -- guard with an `assert`
  at the first deref (mypy), and use the literal neutral index `2`
  for `pmnames[NEUTRAL]` (the `NEUTRAL` constant is not exported
  from `core.monst`).
- **A mutation restore can silently fail in a parallel call**: the
  `mspec_used` restore raced a `run_black` and never landed; the
  next suite run showed the mutation's failure.  Restore and verify
  with a read-back (`assert t.count(...) == 1`) in the SAME script,
  never in parallel with another tool call.
- **`init_dungeons(world, Rng(seed))` + `world.uz = DLevel(dnum, 1)`**
  is the cheap Gehennom fixture (test_dungeon.py's `_topo` /
  `_dnum` shape) -- `in_hell(world)` then reads the topology.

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
  follow-up lists to `done/HANDOFF-followups-200-204.md`.

## 5. Next session -- start here

0. **The suite is GREEN** (Wave 227: **4736 passed, 64 skipped**;
   mypy clean; flake8 clean; black re-checked).  Call
   `mypy_check__run_pytest` (no paths) first as the cheap gate --
   the ledger pin is now **1776 rows / 425 tokens** (Wave 227: 17
   closed; `mspeed` + `minvis+mspeed` retired).
1. **Read first:** `done/HANDOFF-tooling.md`, this file's §4
   lessons (Wave 227's block is the latest), and the queue in §3.
   Group 3 is COMPLETE; group 4 is DONE except its window half;
   the deferred mcastu arms are DONE except the `invisibility`
   message arms (castmu 220-225, cursetxt 70-77) -- which are NOT
   an invisibility job: they need `hero-position-memory` (mux/muy)
   / `hero-disguise` (Wave 226's finding).
2. **The wave to do (pick one, cheapest first):**
   - **(a) the rest of the `roles` sweep** (13 rows, item 3
     below) -- the Cleric `bknown` block, the `shk.c` charisma
     arm, the quest graveyard flag, the `dungeon.c` x-prefix
     quest substitution.
   - **(b) the remaining `invisibility` rows** -- `worn.c 994-1001`
     (the "Suddenly you cannot see" tail: needs `sawmon` +
     `makeknown`), the hero-Invis shk / monmove rows (Wave 227
     closed the minion one).
   - **(c) the getpos / botl / u_init follow-ups** (items 4-6).
   - **(d) the `gm.multi` counter** (the `movement-multipliers`
     token's LAST row: hack.c 2984-2987's `nomul(-2)` ball-drag
     delay).  The port reads the negative multiplier as the
     `stunned` counter today; a real `You.multi` would let the
     drag delay and `mcast_paralyze`'s `nomul(-dmg)` stop
     borrowing it.
3. **The rest of the `roles` sweep is still open** (13 rows; Wave
   214 closed the volley bonus, the lock Rogue bonus and the
   Mines re-roll): `core/invent.py`'s Cleric `bknown` block (8
   rows: the docstring + code-comment pairs for invent.c
   4478-4479, 3600-3601, pickup.c 538-539, plus the
   `roles+justpicked` tally_BUCX row at 3640-3643, which also
   needs the pickup_prev counter), `core/shk.py`'s DUNCE_CAP /
   tourist-shirt / shirtless x4/3 (shk.c 2969-2973 -- needs the
   worn-slot scan for uarmh / uarmu / uarm / uarmc AND the
   charisma table next to it), `core/splev.py`'s In_quest
   graveyard flag (mkmaze.c 686-688), `core/dungeon.py`'s x-
   prefix quest substitution (dungeon.c 1147-1152 -- the quest
   proto filecode rewrite), `core/types.py`'s count_buc Cleric
   comment and `core/levels/tut1.py`'s nhlua u.role read.  NOTE:
   the demo hero is a Wizard, so the Cleric-gated arms are all
   inert for the demo; a `roles` pin has to set the role
   explicitly.  The three attrib rows Wave 213 re-tokenised now
   wait on `prop-system` (the FROM_* source bits) and
   `map-display` (see_monsters).
4. **The getpos follow-ups the data model left** (all ledger
   rows): `getpos_menu` (the PICK_ONE candidate menu -- no menu
   widget yet) and the `?` help window need the `menu` token's
   machinery; `auto_describe` needs `do_screen_description` (the
   pager's what-is), which the port does not have;
   `getpos_sethilite`'s selection / map_frame_color half is the
   window port's highlight.
5. **The botl follow-ups** (the windowport half, all ledger rows
   now): `weapon_status` / `armor_status` (botl.c 480-615) are
   the BL_WEAPON / BL_ARMOR strings the 5.0 windowport status
   shows and the tty line does not -- they need `weapon_descr`
   / the worn-slot scan and are cheap once a second status line
   is wanted; the `blstats` double buffer + the hilite parser
   wait for the `options` token (`core/options.py`, Wave 7 of
   PLAN-SKELETON).
6. **The u_init follow-up** (cheap when `newgame` exists): call
   `core.u_init.u_init_inventory_attrs` +
   `u_init_skills_discoveries` from the future `core/allmain.newgame`
   (allmain.c 812 / 834 / 867); then `core.worldgen._starting_kit`
   (the demo's pinned kit) becomes the explicit demo divergence.
   The `newgame` ledger token is the marker.
7. **Tooling notes:** the pytest tool is BACK (Wave 216+); the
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
