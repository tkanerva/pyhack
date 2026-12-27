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

**THE WORK ORDER AS OF TODAY: PLAN-ITEMS** -- gap-matrix row 9 (Items
& objects) made DEEP (`PLAN-ITEMS.md`; added by the user in `e00de1b`
together with `PLAN-EQUIPMENT.md`, row 10).  **Phase 0 LANDED** (the
ledger truth: the group's to-do list written as verified SKIP rows
across mkobj / o_init / spell / engrave / read / potion / zap, the new
`core/write.py` home, `core/objects.py`'s `objects_globals_init`
divergence, seven new tokens; pin 1708 -> 1805 rows / 436 -> 443;
suite 5370 passed / 64 skipped).  **PHASE P LANDED** (the `getlin` text question, S, no
dependencies; the shared prerequisite of PLAN-ITEMS phases
A / C / F / G and of PLAN-EQUIPMENT's phase P): `ui/prompts.py`'s
TEXT question kind (`text_question` / `_text_prompt` / `_text_answer`
+ `Reply.text` + the `text()` ladder helper); `core/teleport.py`'s
`teleport_control_prompt` + `lev_by_name` + `get_level`, the
`level_tele` controlled arm (CLOSES the `getlin` row; the token stays
-- scrolls.py's `do_stinking_cloud` still carries it) and `dotele`'s
`destination` / `trigger` params (the y_n row closes, the
`vault-teleport` row opens); `TeleportCommand.destination` /
`.trigger` + the step arm; both front-ends (console
`_teleport_command`; web `open_teleport_question` + the YN / TEXT
reply branches + game.js text input).  TWO BUGS the new web tests
caught and fixed: (1) the web YN branch read `trigger = outcome.command
is not None` (wrong for 'n' -- every answer triggered the trap); (2)
`step()`'s TeleportCommand arm did NOT pump `dotele`'s events through
`process_events`, so `level_tele_trap`'s `TrapDestroyedEvent` never
applied (the trap survived a triggered teleporter).  Both mutations
verified killed by `test_the_level_teleporter_trap_asks_trigger_it_
then_destroys_it`.  Ledger pin **1805 -> 1812 rows / 443 -> 448
tokens** (5 new tokens: `levname`, `branch-visited`, `branch-walk`,
`vault-teleport`, `visited-levels`); suite **5390 passed / 64
skipped**.  **PHASE A LANDED (the portable half)** (the potion quaff
ladder: C's `dodrink` -> `dopotion` -> `peffects` dispatch over the
`ObjType.POT_*` axis; the `PEFFECTS` table + 21 portable `peffect_*`
arms + `healup` + the `make_sick` / `make_slimed` / `make_vomiting` /
`make_deaf` / `make_glib` family + the five new `Monster` status
fields + the six new `You` intrinsic-timeout fields + the talk-guarded
`apply_*` upgrades; the un-ported tails -- enlightenment / speed /
levitation / oil / acid's petrification fix / gain_level's cursed arm
/ see_invisible's fruitname / restore_ability's trouble-count /
water's hliquid / invisibility's self-message -- stay NAMED SKIPs;
ledger 1812 -> 1837 rows / 448 -> 450 tokens, 2 new tokens
`enlightenment` + `attrib-exercise`; suite 5407 passed / 64 skipped;
`tests/test_peffects.py` 17 pins, three mutation checks killed).
After
A, the plan's own order: A's remaining tails + the `dopotion`
disclosure split, then C / F / G / I in parallel, B after A, D after
C, E after C, H last.  **PLAN-STATE stays the fallback**
(its own header: phase 0 the timer queue, or phase D the pickle save
first); PLAN-EQUIPMENT is the companion plan (shares only phase P).
The groups 3-8 queue below stays valid but is PARKED behind these.

**The prior work order (now the fallback queue): the groups 3-8
queue (PLAN-SKELETON)** -- PLAN-APPLY is COMPLETE (Wave 279).  All
six phases landed: A
(the hole machine), B (the `dig()` occupation + `use_pick_axe` /
`use_pick_axe2` wired into `doapply`), C (the dig tails:
`liquid_flow` / `dig_up_grave` / `mdig_tunnel` / `bury_an_obj` /
`bury_objs` / `unearth_objs` / `bury_you` heads), D (tin opener +
lighting), E (the rest of `doapply`: 22 message-head arms, the
saddle / crystal-ball delegations), F (the closure sweep:
`may_dig` + the monmove `mdig_tunnel` gate).  Suite **5286 passed,
64 skipped**; ledger **1701 rows / 432 tokens** (the `dig` token
down to its one `m_digweapon_check` row; new tokens `buried`,
`blindfold`, `whip`, `grapple`).  The work order is now the
§3/§5 groups 3-8 queue: the parked `hero-weapon` / `steed` /
`martial` follow-ups and the Dec-2026 survey residuals (getpos
window half, botl windowport/hilite, mcastu invisibility arms,
`zap_over_floor` water / ironbars halves).  **Wave 280 LANDED** (the
`steed` sweep): five `steed` rows closed (the `dobuzz` hero-square
intercept zap.c 4973-4975, the mhitm AT_ENGL steed block, the
taming (0, 0) square, the remove-curse saddle arm, the `can_carry`
stale row) + two re-tokenised (saddle glow -> `display`, saddle-
billing -> `shop-billing`); ledger **1701 -> 1696 rows / 432
tokens**; suite **5292 passed, 64 skipped**.  The `steed` token
keeps 8 rows: `domonnoise` (sounds.c), the VIASITTING / `dosit`
arm, the `potionhit` + `dz` throw arm, `gold_detect`'s steedgold
feeling, the `start_engulf` display half, the gallop context.

**Wave 281 LANDED** (the `steed` sweep, part 2): three rows closed
-- the gallop arm (mon.c 1148-1153, `mcalcmove`'s new `world`
parameter), the poly-trap verbbuf (trap.c 2462-2479: riding leads
the steed onto the trap), `gold_detect`'s steedgold ladder
(detect.c 351-400) -- and five re-tokenised (domonnoise ->
`setvoice`, throw's dz>0 potionhit -> `potions`, start/end_engulf
halves -> `display`, the VIASITTING half -> the new `sit` token);
the `steed` token RETIRED to LANDED_SYSTEMS; ledger **1696 -> 1694
rows / 432 -> 431 tokens**; suite **5301 passed, 64 skipped**.

**Wave 282 LANDED** (the `martial` rows): the comes-loose branch
(dokick.c 615-647) and the box arm (650-676) ported -- the
`!martial() && rn2(20) > ACURR(A_DEX)` fail test, the
`(!rn2(3) || martial())` return, `container_impact_dmg` (glass /
egg / mirror / hero's-egg luck arms), `breakchestlock`'s
!destroyit arm (new `Item.obroken`), the lock `!rn2(5) ||
(martial() && !rn2(2))` and lid `!rn2(3) || (martial() &&
!rn2(2))` bonuses; the `otrp` `chest_trap` trigger stays a named
skip (trap.c 6297).  `martial` + `comes-loose` + `container-impact`
retired; ledger **1694 -> 1694 rows / 431 -> 428 tokens**; suite
**5310 passed, 64 skipped**.  Draw-order fact: a martial hero's
`kick_range += _rnd(rng, 3)` (C 578-579) eats the FIRST preset
before any lock / lid / dex roll.

**Wave 283 LANDED** (the `potionhit` port): `potionhit` (potion.c
1625-1928) as an effect-yielding producer in `core/potions.py` +
`potionhit_events` driver + the POTHIT_* constants, with `healmon`
(mon.c 4605), `mcureblindness` (muse.c 2872), `sleep_monst` /
`paralyze_monst` (mhitm.c 1210-1246), `resist` (zap.c 6114),
`wakeup` (mon.c 4342), `killed` / `monkilled`, and the bottle-name
tables.  Wired into all six call sites (toss_up 1289, the steed
`dz` arm 1592-1596, `thitmonst` 2320, `m_throw`'s hero branch 698,
`ohitmon` 361, `thitu` 133 scatter) plus `_hmon_hitmon_potion`
(uhitm.c 1094, the stub).  Five new `Monster` fields (`mcanmove` /
`mfrozen` / `mconf` / `mblinded` / `mcansee`, monst.h 106-110).
Ledger **1694 -> 1716 rows / 428 -> 435 tokens** (6 `potions` rows
close; 22 open in potions.py; 7 new tokens: `acid`, `bhitm`,
`healmon`, `pestilence`, `potionbreathe`, `saddle-glow`, `sleep`);
suite **5318 passed, 64 skipped**.  C-reads caught en route:
`wakeup` touches ONLY `msleeping` (the freeze / confusion the
switch just set survive it); the SeqRng 0-based preset rule
(preset 24 -> `rnd(25)` = 25, not 26).  The groups 3-8 queue's
next picks are the Dec-2026 survey residuals (getpos window half,
botl windowport/hilite, mcastu invisibility arms, `zap_over_floor`
water / ironbars halves) and the `potionbreathe` vapour switch
(potion.c 1932-2118, the `potions` token's remaining rows).

**Wave 285 LANDED** (the `zap_over_floor` damage-type switch):
the terrain arms of `zap_over_floor` (zap.c 5176-5388) in
`core/zap.py` -- fire over ICE melts it (`melt_ice`), fire over a
POOL evaporates it (`rangemod -3`), fire over a FOUNTAIN makes
steam and dries it up (`rangemod -1`), cold over a POOL / LAVAPOOL
freezes it (the `chance = max(2, 5 + temperature * 10)` lavawall
gate), ZT_POISON_GAS places a 1x1 gas cloud on a `ZAP_POS` square
(`create_gas_cloud(x, y, 1, 8)`), and lightning / acid over
IRONBARS melt / corrode it (the lightning `rn2(10)` 9/10 pass
roll, the `W_NONDIGGABLE` arm, `rangemod -3`).  The tails stay
named skips: `melt-ice` (the `start_melt_ice_timeout` /
`obj_ice_effects` / `trap_ice_effects` / boulder / `minliquid`
machinery), `waterlevel` (`Is_waterlevel` is constant False in
the port, so only POOL is reachable) and `ironbars`
(`dissolve_bars`'s DOOR / CORR choice + the shop damage record).
The wave exposed a latent encoding bug: `ZapEffect` enum values
are declaration order, not C's ZT digits (the sleep wand is digit
3, not 6) -- `zap()` / `use_wand` now translate through
`_ZT_DIGIT` (zap.c 45-53; digits 0-7, 8 and 9 unassigned).
Ledger **1718 rows / 434 -> 436 tokens** (the two new tokens
`melt-ice` / `waterlevel` entered `KNOWN_NEED_TOKENS`); suite
**5338 passed, 64 skipped**.  TWO mutations CAUGHT (the
cold-freeze ICE write, the lightning `rn2(10)` pass roll).

**Wave 286 LANDED** (the hero displacement): `core.props
.hero_displaced` -- the HDisplaced || EDisplaced query
(youprop.h 202-204, the intrinsic / worn-Prop.DISPLACED halves,
exactly `hero_invis`'s shape) -- closed the `displaced` /
`displacement` tokens: set_apparxy's `notthere` term (monmove.c
2220, incl. the PM_DISPLACER_BEAST exception), the mcastu
`cursetxt` / `castmu` / `mcast_summon_mons` / `mcast_insects`
displaced-image message arms, and the priest / shopkeeper
`monnear` "displaced image doesn't fool" lines; the mfndpos
square redirect re-tokenised to `elbereth` with the onscary
gate.  Ledger **1718 -> 1713 rows / 436 -> 434 tokens**; suite
**5346 passed, 64 skipped**; 8 new pins; THREE mutations CAUGHT
(the `notthere` drop, the displacer-beast exception drop, the
castmu suffix drop).

**Wave 288 LANDED** (`core/options.py` -- the option table + rc
parser skeleton): `OptionsState` on `World.options`, a boolean
option table (autoquiver / fireassist / discover / autopickup /
pickup / pickup_thrown / pickup_stolen / mention_walls /
mention_decor / lit_corridor / mention_map), `set_option` /
`get_option`, the `paranoia[]` table + `parse_paranoia` (bare
reset, `+` / `-` augment, `!` / `no` negation, `none` / `all`)
and `parse_config`.  Three read-sites wired: `allow_category`'s
`ParanoidAutoAll` gate (pickup.c 527-529), `dofire`'s
`flags.autoquiver` gate (dothrow.c 511, default OFF -- two
pre-existing pins re-grounded), and botl's `weapon_status` /
`armor_status` (botl.c 481-615).  The `options` token RETIRED;
the botl hilite rows re-tokenised to `status-hilite` /
`status-updates`; new tokens `options-table` / `windowport`.
Ledger **1709 -> 1708 rows / 433 -> 436 tokens**; suite **5358
passed, 64 skipped**; THREE mutations CAUGHT (the dofire
autoquiver gate, the ParanoidAutoAll gate, the `2H-`
capitalisation).  The next pick is the `dohide` / `#monster`
writer for the `uundetected` state (polyself.c 1777) or the
`menu` machinery for the getpos `?` help / PICK_ONE rows.

**The Wave-288 review fix LANDED** (CHANGES.md carries the detail):
the two mypy errors in `parse_config` (the `n` name reused for a
str) and its dead `=` branch -- replaced by a `_split_value` that
splits on `:` OR `=`, as C does; `pickup_thrown` / `pickup_stolen`
defaults flipped to On (their `optlist.h` rows are `opt_out`, On);
`armor_status`'s hat-vs-helm answer now calls the ported
`core.worn.hard_helmet` (`helm_simple_name`, objnam.c 5547-5562)
instead of sniffing the item's name, and `_mc_augmented` reads the
two ring slots separately; `core/weapon.py`'s `_OC_NAMES`
(`weapon_descr`'s class-name fallback) was off by one -- no slot for
C's "random class" placeholder -- so FOOD read the POTION name and
`weapon_status`'s cream-pie arm could never fire (a wielded pie was
"Potion"); `World.options` is now `Optional[OptionsState]` through
the `TYPE_CHECKING` block (no `type: ignore`), and the stale
tut1 / types / options docstrings + three `options.c` SKIP spans are
corrected.  Ledger unchanged (**1709 rows / 436 tokens**); suite
**5359 -> 5368 passed, 64 skipped** (9 new pins); mypy clean;
flake8 / black clean.

**Wave 277 (PLAN-APPLY phase 0) LANDED.**  `core/apply.py`'s
`doapply` skeleton (the verified head: `nohands` + silent
`check_capacity`; the lock-tool route live; 38 named SKIP rows for
the unlanded classes), `You.digging` (C's `svc.context.digging`,
context.h 31-37), `is_pick_axe` (`is_pick || is_axe`) wired into
`core/dogmove`, eight new ledger tokens.  Suite **5243 passed, 64
skipped**; mypy / flake8 / black clean; ledger **1661 -> 1699 rows
/ 413 -> 421 tokens**.  10 new pins in
`tests/test_apply0_skeleton.py`; THREE mutations CAUGHT (the
default-arm message, the `is_axe` half, the `nohands` gate).
CHANGES.md's Wave-277 entry carries the detail, incl. the
`u.utool` correction and the "no stung / helpless arms in C's head"
verification.

**Wave 276 (the mounted kick) LANDED** (archived in CHANGES.md):
dokick.c 1273-1280, ledger 1664 -> 1661 rows / 413 tokens; suite
5233 passed, 64 skipped; TWO draw-stream fidelity fixes
(`steed.landing_spot`'s inverted tie-break coin, `kick._rnd`'s
off-by-one), 22 pins re-grounded.

**The Waves 268-275 status blocks are archived to
`done/HANDOFF-status-272-275.md`** (those waves are DONE -- read
CHANGES.md for the per-wave detail).

**The Waves 203-250 are DONE** -- their status + lesson blocks were
archived to `done/HANDOFF-status-*.md` / `done/HANDOFF-lessons-*.md`
(read CHANGES.md for the per-wave detail).  The standing facts they
carried (one line each): the hero-position memory (`Monster.mux` /
`muy` + `set_apparxy` + `should_see`), the mcastu invisibility arms,
`You.ux0` / `uy0` + the mthrowu URETREATING roll, the ball & chain,
the steed / minion / worm / were-creature / mcastu systems, `core/botl.py`
/ `core/attrib.py`, the item-destruction / disintegration waves, the
`mspeed` / `minvis` states, the hero-weapon damage pipeline (Wave
236), the mhitm arms (Waves 238-248), the `martial()` kick family
(Wave 249), the swallow system (Wave 250) and the swallowed-hero
interactions (Waves 251-256).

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

   **PHASE A OF PLAN-ITEMS LANDED (the portable half)** (see §2): the
   work order is now **PLAN-ITEMS phase A's remaining tails** -- the
   ten named skips in `core/potions.py` (the un-ported `peffect_*`
   arms' machinery: enlightenment / speed_up / float_up /
   burn_away_slime / fix_petrification / Can_rise_up / fruitname /
   unfixable_trouble_count / hliquid / self_invis_message) plus the
   `dopotion` disclosure split (the `potion_nothing` / `potion_unkn`
   feel line + the dknown `makeknown` / `trycall` ladder).  Then the
   plan's own order: C / F / G / I in parallel, B after A, D after C,
   E after C, H last.  PLAN-ITEMS.md's phase-A section is the spec
   (what landed is listed in its status header; the tails are the
   `core/potions.py` SKIP rows).

   a) ARCHITECTURE.md's items 8-10: the endgame surface and the gods
      (item 8: the Amulet, the planes, `src/pray.c` -- `#pray` /
      `#offer` still answer the misaligned-shrine refusal); one home
      per C function (item 9: `core/worn.py`'s 16 `<Type>_on` /
      `<Type>_off` stubs; `core/weapon.py` is down to 5 stubs -- Wave
      267 moved its 6 selection stubs out to `core/mthrowu.py`);
      the ring /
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

   **PLAN-APPLY IS COMPLETE (Wave 279)** -- all six phases landed
   (see `PLAN-APPLY.md`'s status header: phase 0 in Wave 277, A + D
   in Wave 278, B + C + E + F in Wave 279): `core/dig.py` (the hole
   machine, the `dig()` occupation / `use_pick_axe`, the bury /
   liquid_flow / mdig_tunnel tails) and `core/apply.py` (`doapply`'s
   class ladder, the tin / lighting arms, the 22 message-head arms),
   with the phase-F closure sweep (`may_dig` + monmove's
   `mdig_tunnel` gate).  What the plan leaves is named skips only,
   not lanes: the `dig` token's ONE row (`m_digweapon_check`,
   monmove.c 1992-1993) and `apply-branches`' nine `doapply` rows
   (the spanning head rows, retouch_object / do_break_wand /
   flip_through_book / flip_coin / cream-pie / royal-jelly, the
   pole route).  Waves 280-287 then worked the groups 3-8 queue
   (`steed`, `martial`, `potions`, `potionbreathe`, the
   `zap_over_floor` terrain arms, `displaced`, `hero-disguise` all
   retired).  **THE PICK IS NOW PLAN-STATE** (`PLAN-STATE.md`):
   PLAN-SKELETON gap-matrix row 18 -- the three group-18 files with
   no home (`timeout.c`, `light.c`, `bones.c`) -- plus the save
   subsystem (row 19) on the user's pickle directive.  The a)-d)
   candidates below and the rest of the groups 3-8 queue stay valid
   but are PARKED behind it.

   Read first for (a): ARCHITECTURE.md's "Suggested next steps"
   section (the queue -- cite the heading, not line numbers: the
   numbers rot every wave), and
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

**PLAN-ITEMS phase A lessons**

- **The `you(mon)`-alias scanner (`test_monster_shape.py`'s
  `test_no_bare_hero_field_access_anywhere`) does NOT accept
  `hero = you(actor)` then `hero.field`**: the scanner's alias arm
  checks the token BEFORE the `you(` call, so only a direct
  `you(actor).field` access passes.  Write the accessor at every read
  site (the existing code does; the phase-A arms had to be rewritten
  to match).
- **`apply_blind`'s 0-duration arm must CLEAR, not `max()`**: C's
  `set_itimeout(&HBlinded, 0)` zeroes the counter (the
  `make_blinded(0L, TRUE)` cure); the port's old `max(t.blind,
  duration)` never cleared.  The see-invisible potion's cure half and
  `healup`'s cureblind half both depend on the clear.
- **The C-fidelity re-ground of the blind line**: C's `make_blinded`
  prints "A cloud of darkness falls upon you." (potion.c 300-306),
  not the port's old "👁️ You are blinded!"; `test_crystal_ball.py`'s
  pin was re-grounded to C's line (the fidelity rule: C wins).
- **The empty `tests/test_zz_scratch_counts.py` leftover is still
  there** (the previous session's note): `rename_file` is broken in
  the sandbox (`shutil` missing), so the empty untracked file cannot
  be deleted or moved from inside; it needs hand-deletion.  It is
  empty, so it never gets committed.

**PLAN-ITEMS phase P lessons**

- **The web `Game.reply` YN branch must read the answer's FIELD, not
  the command's existence**: `prompts.answer` returns
  `TeleportCommand(trigger=False)` for `'n'` -- a non-None command --
  so `trigger = outcome.command is not None` made EVERY answer
  trigger the trap.  When a command carries a boolean answer, the
  front-end reads the boolean.
- **A step arm that adds a producer's events must pump them through
  `process_events`** (the producer pattern): `dotele`'s
  `TrapDestroyedEvent` (level_tele_trap's deltrap) is an INTENT -- the
  unpumped arm left the trap on the floor.  Every other producer arm
  in `step()` pumps; a new one must too.
- **A test that asserts only "the trap is gone" does not pin the
  trigger DIRECTION** (both arms destroy it under the bug); pin the
  axis under test -- 'n' leaves the trap, 'y' destroys it.  Both
  mutations were verified killed by re-introducing each bug.
- **`Monster` has no `.intrinsics`** -- the hero's intrinsics live in
  `core.types.you(mon).intrinsics` (the `You` record); tests that add
  a prop must go through `you()`.
- **The web front-end's ESC key is `prompts.CANCEL` ("Escape")**, not
  `""` -- the console's `input()` reads an empty line, the browser
  sends the key name; the test must send what game.js sends.

**Wave 277 (PLAN-APPLY phase 0) lessons**

- **A plan draft's C claims are hypotheses, verified SPAN BY SPAN**
  (Wave 277: the checklist's "nolimbs / stung / helpless arms" do
  not exist in C's `doapply` head; `u.utool` / `World.digting` do
  not exist anywhere -- the state is `svc.context.digging`,
  context.h 31-37).  Grep the whole clone for a named field before
  filing it.
- **The drift tripwire requires known == used tokens EXACTLY** --
  registering a token with no row fails it.  Phase 0 minted one
  SKIP row per new token, including the three standing-looking
  ones (`bell` / `stones` / `detect`) the skeleton's rows needed.
- **`edit_file` matches the FIRST occurrence** -- a restore edit
  aimed at the default-arm `return [], False` hit the guard's
  identical line instead; re-read the file before trusting a
  restore (the Wave-181 lesson, re-confirmed).

**Wave 276 (the mounted kick) lessons (archived in CHANGES.md)**

- The Tracer's draw list settles a preset budget in ONE run; the
  block coin is drawn UNCONDITIONALLY at its position (C's leftmost
  `&&` term).
- **`SeqRng` presets are 0-BASED** (rnd(2) = 2 is preset 1); a
  0-based adapter answering `randint(1, n)` is an off-by-one (the
  house rule is `_rnl(rng, n) + 1`).
- **C's `kick_steed` lottery reads the POST-decrement mtame** -- a
  1-tame steed always throws (no lottery draw); galloping needs
  mtame >= 2.
- **The yn answer of a two-keystroke command rides in the COMMAND
  field** (`KickCommand.confirm`); C's yn_function ESC is the
  DEFAULT 'y', NOT a cancel.

**The Waves 200-275 lesson blocks are archived to
`done/HANDOFF-lessons-*.md` / `done/HANDOFF-status-*.md`** (read
CHANGES.md for the per-wave detail).  The one-line summaries that
survived: the poison gate is inside the `thrown == HMON_THROWN` arm
(uhitm.c 1048-1063); the death hook fires BEFORE `corpse_chance` (the
contained blast rides `World.suppress_boom`); a jousting hit logs the
conduct ITSELF (uhitm.c 1550-1551) and REPLACES the ordinary hit line
(`hmd.hittxt`); a dead-pick survey is a wave-defining fact -- verify
a pick's CALLER is live before committing a wave to it; a resistance
can MASK a gate mutation twice over -- the mutation fixture must
differ on the ONE axis under test; C's `break` vs `return` inside a
hit arm is observable; a lone-item fixture MASKS useup-vs-useupall.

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

- **`rename_file` is BROKEN** (NameError: shutil not defined) and the
  sandbox's `os` is rooted at a different filesystem (PermissionError
  on every path) -- scratch / temp files CANNOT be moved or deleted
  from inside the sandbox.  Move them by hand to
  `/Users/topik/llm_workspace/.trash`.  **LEFTOVER: an empty
  `tests/test_zz_scratch_counts.py` (untracked) still needs
  hand-deletion** -- it is empty, so it will not be committed, but it
  shows in `git status` until removed.
- **Do NOT pair a file write with another tool call in the same
  block** (the post-mortem's rule, re-confirmed): the second call's
  markup leaks into the file as garbage.  One write per block.

- **`rust__read_source_lines` is the partial-read tool** (the
  `filesystem__read_file` head/tail is limited); give the FULL span
  with `context_before` / `context_after` to avoid repeat calls.
- **An identifier that does not exist is a fact after ONE empty
  grep; never re-issue with spelling variants** (the Wave-244
  post-mortem's rule, re-confirmed by Wave 256's "Demonlord" loop
  and by the survey-only round of Dec 2026, which burned its whole
  budget on ~40 repeat greps for `def resist` / `def
  (locomotion|stagger)`).  The facts that round established (do NOT
  re-query): `locomotion` / `stagger` did NOT exist in the port
  until Wave 270 (now they do, `core/mondata.py`); C's `resist()`
  exists in the port only as `rules.resists` (typed) and
  `mondata.resists_*` (bit tests).
- **Parallel tool calls with a file WRITE corrupt the write**: pairing
  `append_file` / `write_file` with another tool call in the same
  block leaked the second call's markup into the file as garbage.  Do
  NOT parallelise file writes -- one write per block.
- **`mypy_check__run_python`'s sandbox: `re` IS importable (the
  Wave-270 ledger recount used it), but `os` / `pathlib` / `glob` /
  `importlib` / `subprocess` are NOT** -- the file helpers are the
  injected `read_text` / `write_text` / `list_files` (workspace-
  relative; paths OUTSIDE the workspace are refused).  A scratch
  probe that needs the project's own modules must be a real test
  file (`tests/test_zz_scratch_*.py`, run with `paths=`, moved to
  `/Users/topik/llm_workspace/.trash` after).  A `Tracer` rng that
  logs every `(a, b, value)` draw is the cheapest draw-order / width
  probe (the Wave-263 pattern; Wave 270's
  `tests/test_uhitm270_towel_stagger_pins.py` keeps one as
  `TracingRng`).
- **`rename_file` IS BROKEN in this sandbox** (`NameError: name
  'shutil' is not defined` -- the helper imports shutil internally
  but the sandbox does not inject it), so a scratch file CANNOT be
  moved to `.trash`.  PLAN-ITEMS phase 0's scratch probe
  (`tests/test_zz_scratch_counts.py`) was EMPTIED instead and must
  be DELETED BY HAND (or by a session whose tooling can move files).
  Until then, do not rely on the "move scratch to .trash" rule.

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

0. **THE SUITE IS GREEN** -- PLAN-ITEMS phase 0 (the ledger truth: the
   group's to-do list as verified SKIP rows, the new `core/write.py`
   home, seven new tokens): **5370 passed, 64 skipped**; mypy /
   flake8 / black clean; the ledger pin is **1805 rows / 443
   tokens**.  (Before it: Wave 288 + the three review fixes.)  Call
   `mypy_check__run_pytest` (no paths) first as the cheap gate, then
   `mypy_check__run_mypy` -- a wave's "mypy clean" claim is only worth
   what the run says.  NOTE: `black --check` still FAILS on
   `core/potions.py` / `core/kick.py` / `core/uhitm.py` / `tests/
   test_zap.py` -- the Waves 282-285 formatting drift the review
   flagged as item 9 (deliberately not fixed in the review-fix
   commit); run black on a file the next time a wave touches it.
1. **Read first:** `done/HANDOFF-tooling.md`, this file's §4
   lessons (CHANGES.md's Wave-283 entry is the latest), and the
   queue in §3.
2. **THE NEXT PLAN: PLAN-ITEMS phase P** (`PLAN-ITEMS.md` -- the
   `getlin` text question: `ui/prompts.py`'s TEXT question kind +
   `text_question` + the console / web answer paths; S, no
   dependencies; the shared prerequisite of PLAN-ITEMS A / C / F / G
   and PLAN-EQUIPMENT P).  Phase 0 LANDED (the ledger truth; see §2
   and CHANGES.md).  PLAN-STATE (`PLAN-STATE.md`) is the fallback
   work order (its phase 0, the timer queue, or phase D, the pickle
   save, first).  The groups 3-8 queue below is PARKED behind both.  **THE GROUPS 3-8 QUEUE,
   cheapest-first** (PLAN-SKELETON).  PLAN-APPLY is COMPLETE, so the
   parked picks un-park: (a) the `hero-weapon` sub-arms (all parked
   -- dead callers `steal_it` / `hmonas`; EGG / EXPENSIVE_CAMERA
   entangled;
   cleave / 955-958 need artifacts; the potion arm landed with
   `potionhit`, Wave 283); (b) the `steed` token RETIRED (Wave 281);
   (c) the `martial` token RETIRED (Wave 282 -- comes-loose + box
   arm); (d) the `potionhit` port LANDED (Wave 283 -- the steed `dz`
   arm and the throw/mthrowu potion arms all live); (e) the
   Dec-2026 survey residuals: getpos window half (`?` help, PICK_ONE
   menu, auto_describe, hilite), botl windowport/hilite rows, mcastu
   invisibility arms (castmu 220-225, cursetxt 70-77 -- the Invis arms
   are live, Wave 234; the `Displaced` arms landed with the
   hero-displacement state, Wave 286; the `hero-disguise` arms wait
   on the `u.uundetected` / `is_obj_mappear` state); (f) the
   `potionbreathe` vapour switch LANDED (Wave 284 -- the `potions`
   token's remaining rows closed; the `potionbreathe` token retired;
   the zap.c 5928-5932 destroy arm is live in `destroy.py`).  (g)
   `zap_over_floor`'s damage-type switch LANDED (Wave 285 -- the
   fire / cold / poison-gas / lightning-acid terrain arms; the
   `melt-ice` / `waterlevel` / `ironbars` tails stay named skips).
   (h) the hero displacement LANDED (Wave 286 -- `core.props
   hero_displaced`; the `displaced` / `displacement` tokens retired).
   (i) the hero-disguise arms LANDED (Wave 287 -- `You.uundetected`
   + `core.glyph.is_obj_mappear`; the `hero-disguise` token retired).
   The Dec-2026 survey residuals are now only the window half:
   the getpos `?` help / PICK_ONE menu / auto_describe / hilite
   rows and the botl windowport / hilite rows -- both blocked on
   the `menu` / `options` machinery (`core/options.py` does not
   exist yet).  `core/options.py` LANDED (Wave 288) -- the `options`
   token retired; the `menu` rows still wait on the menu machinery
   itself.  The cheapest next pick is the `dohide` / `#monster`
   writer for the `uundetected` state (polyself.c 1777), or the
   `menu` widget for the getpos `?` help / PICK_ONE rows.
   The C survey had
   PARKED the rank-1 `theft_petrifies` (uhitm.c 2147-2165; its
   only caller `steal_it` + the fatal tail `instapetrify` unported)
   and the rank-2 `damageum` (4834-4884; its only caller `hmonas`
   unported) as DEAD CODE -- they stay parked until their callers
   land.
  
   Cheapest-first picks AFTER this wave:
  
   (a) THE ONE FAMILY OF THE `hero-weapon` LEDGER ROWS.  13 rows
       left, all in `core/uhitm.py`'s module docstring (the code
       sites carry `(ledger row)` comments -- NOT scanner-counted).
       ONE family per wave.  Ranked by player visibility and
       self-containedness -- BUT verify each pick's CALLER is live
       before committing (the Wave-269 lesson):
       1. `theft_petrifies` (2147-2165) -- PARKED (dead: caller
          `steal_it` + tail `instapetrify` unported).
       2. `damageum` (4834-4884) / `explum` (4890-4928) -- PARKED
          (dead: caller `hmonas` unported).
       3. `passive'` (5864-6120) / `passive_obj'` (6126-6195) -- LANDED
          (Wave 273).
       4. `nohandglow` (1911-1918) -- LANDED (Wave 274).
       5. The remaining sub-arms: the misc_obj block's TWO leftover
          arms -- the EGG arm (1186-1258; needs `stale_egg`, and the
          PM_PYROLISK explode tail is entangled) and the EXPENSIVE_
          CAMERA arm (1142-1150; needs `release_camera_demon`) --
          the 826-832 anger arm (needs priest / shk / guard), the
          955-958 gates (ART_CLEAVER needs artifacts), the cleave
          family (needs artifacts).
       6. The `stagger()` verb's call sites: mhitm.c 1415 LANDED
          (Wave 275, the passivemm arm), uhitm.c 4416 LANDED (Wave
          275, the `_ad_stun` mhitm half), uhitm.c 4398 DEAD (the
          uhitm half of `mhitm_ad_stun` -- `damageum` is a STUB).
          The ONE site left: **mhitu.c 2580** (passiveum's stagger
          arm -- fold it into the next wave that touches passiveum /
          the polymorph passive arms).
       7. **THE NEXT WAVE'S PICK**: the `hero-weapon` sub-arms are
          ALL parked (the survey verified every one: theft_petrifies /
          damageum / explum dead callers; EGG / CAMERA entangled; the
          anger arm needs angry_guards; cleave / 955-958 need
          artifacts; the potion arm needs a full `potionhit` port --
          a separate wave).  The cheapest LIVE next pick is therefore
          item 2(b)'s `steed` (22) / `martial` (21) follow-ups, or a
          fresh survey of the `swallow`-token rows (the
          swallowed-monster rows in mhitm.py).  Do NOT re-survey the
          parked hero-weapon arms -- the Dec-2026 survey + Wave 275
          verified every one (see CHANGES.md).
   (b) THE `steed` / `martial` follow-ups (PARKED behind PLAN-APPLY).
       Wave 276 closed the dokick steed query (3 rows); the `steed`
       token keeps 15 rows (the dogmove / monmove / zap / traps / tame
       / throw / scrolls / uhitm / mhitm / shk arms -- verify each
       with the ledger before picking).  The `martial` token's 3 rows
       all live inside the comes-loose / container-impact skip
       branches (the kick.py docstring) -- they land with those arms,
       not alone.
   (c) The swallow-adjacent rows (the `swallow` token retired at Wave
       257; what stands are the `swallowed-monster` rows -- mhitm.py's
       gulpmm shared-square death re-place and its twin).
   (d) (none -- PLAN-APPLY was the pick here and is COMPLETE, Wave
       279; the pick is the groups 3-8 queue, see §2 / the list
       above.)

   Run the standing gates (mypy -> pyflakes -> black -> pytest ->
   whole-suite, mutation-check every new pin, recount the ledger with
   the strict recursive-walk recipe IF a row moved), then update
   HANDOFF §2/§4/§5 and CHANGES.md, and commit.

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
   player are the `hero-weapon` rows' first family (item 2(a)) and the
   `steed` / `martial` follow-ups (item 2(b)).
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

**Wave 276 tooling notes.**  (1) The Tracer's draw list settles a preset budget in ONE run per fixture shape; use it BEFORE writing a preset budget.  (2) `mypy_check__run_python`'s sandbox `read_text` / `write_text` are workspace-relative and the project files are under `pyhack/` -- pass `"pyhack/..."`.  (3) A scratch probe file must be a real test (`tests/test_zz_scratch_*.py`) and goes to `/Users/topik/llm_workspace/.trash` after (`filesystem__move_file`).

**Wave 277 tooling notes.**  (1) `rust__read_source_lines` is broken in this environment (it resolves a stale `/Users/topik/llama_ws` root) -- use `simplefile__read_file` with `line` / `context_before` / `context_after` for partial reads (C spans and JSON spans alike).  (2) `edit_file` matches the FIRST occurrence only: a mutation restore aimed at a duplicated line hit the wrong one; re-read the mutated region before trusting the restore.  (3) The ledger oracle's `facts` string is stale (pinned 1722 / 414); the `assert` below it is the verdict.

**Wave 283 tooling notes.**  (1) `edit_file`'s `edits` array is per-call: one call edits ONE file -- a second `oldText` aimed at another file fails the whole call with no edits applied.  (2) `append_file` appends at the END of the file -- CHANGES.md's newest-first convention means the entry lands at the bottom and must be moved to the top with `edit_file`.  (3) `rust__read_source_lines` worked this session (the stale-root note above is stale) -- the C spans read fine with `context_before` / `context_after`.
