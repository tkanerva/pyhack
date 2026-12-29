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

**THE IMMEDIATE TASK: PLAN-EQUIPMENT phase B -- the 16
`<Type>_on` / `<Type>_off` side-effect stubs in `core/worn.py`.**
Phases 0 and A are DONE (commits `7b36add` phase 0, `3f43091` A1,
`63bcaa6` A2; ledger **1940 rows / 449 tokens**, suite **5706
passed / 64 skipped**).  Phase B is the prerequisite for PLAN-ITEMS
**phase H**, then **phase J**.  Ground truth read this session:
`NetHack/src/do_wear.c` 59-1534 (the toggles, the 16 stubs, the ring
tails, Blindf).  The phase is invisible in the demo until magic gear
is in play: every demo-gear arm is a bare `break` in C.

**PHASE B PLAN (grounded 2026-12-29; execute in two waves, one
commit each).**  Shared shape, binding for both waves:

- **Signatures.**  The stubs become
  `Boots_on(world, mon, item, rng) -> List[Event]` etc. (item =
  the just-donned / just-doffed piece; rng for the draws: FUMBLE
  `rnd(20)`, RESTFUL_SLEEP `rnd(98) + 2`).  `_type_on` / `_type_off`
  gain `rng` and dispatch on the slot mask: `W_ARMF` Boots,
  `W_ARMC` Cloak, `W_ARMH` Helmet, `W_ARMG` Gloves, `W_ARMS`
  Shield, `W_ARMU` Shirt, `W_ARM` Armor, `W_AMUL` Amulet
  (`W_TOOL` Blindf in B2).  C's `<Type>_off` calls `setworn`
  itself; the port's `dotakeoff` already cleared the slot before
  `_type_off` (the ring precedent) -- off-hooks run AFTER the
  clear and must not re-clear.  `dowear` / `dotakeoff` already run
  events through `process_events`, so hooks emit intents.
- **State changes go through the phase-A writers only**
  (`props.set_intrinsic` / `clear_intrinsic` / `set_timeout` /
  `add_timeout`; decision 2) -- never a raw `you(mon).intrinsics`
  write.  `oldprop` (C: `u.uprops[prop].extrinsic & ~WORN_<slot>`)
  is computed, not cached: new helper
  `_other_worn_prop(world, mon, item, prop)` -- True when some
  OTHER worn item (identity != item) carries `OBJECTS[otyp].oprop
  == prop`.  Timed-intrinsic checks read BOTH halves: `timeout_left`
  (phase-A map) and the legacy plain-int fields (`hfast`,
  `hlevitation`, `hinvis`, `hsee_invisible`) the potion arms write.
  Fumbling has no legacy field: timed half only, and
  `Prop.FUMBLING in you(mon).intrinsics` stands in for C's
  `HFumbling & ~TIMEOUT` (FROMOUTSIDE) -- document it.
  `Very_fast` = timed FAST (hfast / timer) while `has_property(FAST)`.
- **Discovery is a producer.**  C's `makeknown(otyp)` becomes a
  `DiscoveryEvent` (mirror `rings.learnring`); the unconditional
  `uarmX->known = 1` tails become the same event's enchantment
  reveal.  FIRST READ `core/events.py` (DiscoveryEvent fields) and
  `rules.apply_discovery` before writing -- if there is no plain
  item-`known` flag, add `mark_known_item` to the event rather than
  mutating `item.known` in a hook (`adj_abon`'s direct mutation is
  the one grandfathered exception).
- **Computed-not-cached props.**  Where the OBJECTS row's `oprop`
  already conveys the prop (verify per row next session), the C
  `E<Prop> |= WORN_<slot>` write is a no-op: the worn mask is the
  state.  This covers most dragon scales, the ALCHEMY_SMOCK acid
  half (`worn_properties` altprop), shields, amulets of ESP /
  life saving / regeneration / poison resistance / reflection.
  Only arms with a message, a timer, a discovery or a *non*-oprop
  effect do work.
- **Named SKIP rows, not fakes** for arms whose machinery does
  not exist yet: `see_monsters` (HELM_OF_CAUTION / HELM_OF_TELEPATHY
  / AMULET_OF_ESP off -- `display` token), `uchangealign`
  (HELM_OF_OPPOSITE_ALIGNMENT -- `alignment`), magical breathing
  (`breathing`), unchanging/slimed (`slimed`), change-sex
  (AMULET_OF_CHANGE -- `polymorph`), gold scales
  (`hallucination`), strangulation (no `Strangled` state --
  reuse an existing token if one fits, else `strangulation`).
  The port has no `float_up` / `float_down` / `spoteffects` /
  `float_vs_flight`: levitation / flying arms use the computed
  queries (`has_property(LEVITATION/FLYING)`, `Monst.is_flying`)
  and print C's "You suddenly start floating!" / "You descend to
  the floor." / "You are now in flight." only on a real transition.
  Check `attrib.acurr` next session for the worn-gear terms it
  already computes (gauntlets of power STR 125, dunce cap INT/WIS
  6 per `current_ability`'s docstring, DEX/BRILLIANCE spe,
  cornuthaum CHA +-1); extend it if a term is missing and pin via
  `current_ability`.  `adj_abon(world, mon, item, delta)` becomes
  the C `adjust_attrib` discovery half (delta != 0 -> discovery),
  keeping the existing DEX/BRILLIANCE `known` behaviour.

**Wave B1 -- the core switch (do_wear.c 59-65, 105-1189, 1222-1458).**
`toggle_stealth` (105-140: `!oldprop && !intrinsic STEALTH &&
!blocked` -> discovery + "move very quietly." / "float
imperceptibly." when levitating or flying / "walk very quietly.";
off -> "Sure are noisy."; the riding / `x_monnam` arm is a named
skip), `toggle_displacement` (147-178: gate on
`!oldprop && !timed DISPLACED` and the see-self / telepathy /
detect-monsters conditions, then discovery + "You feel that
monsters have difficulty pinpointing your location." / "... no
longer"), the 16 stubs (Boots speed / water-walking bare /
fumble timer / levitation; Cloak stealth / displacement /
mummy-wrapping invisibility lines via `has_property(INVIS)` +
blind gate / invisibility cloak lines / oilskin line -- `Tobjnam`
"fit" renders as `f"{xname(world, item)} fits very tightly."` /
protection bare; Helmet fedora `change_luck` +-1 when
`role_if(PM_ARCHEOLOGIST)` (verify `attrib.change_luck` signature),
caution/telepathy bare, brilliance + dexterity `adj_abon`,
cornuthaum CHA +-1 (computed in acurr), dunce cap curse via
`mkobj.curse` + vibrate/glow line + "like sitting in a corner."
/ "giddy" by the INT comparison + Hallucination "My brain hurts!",
opposite-alignment falls through to the dunce-cap curse arm,
alignment change SKIP; Gloves fumble timer / power discovery /
dexterity `adj_abon` / off `encumber_msg` via `pickup.encumber_msg`
+ `wielding_corpse` guard (wielded CORPSE + no gloves + no
STONE_RES -> SKIP row, petrification machinery absent; the
`Glib` clear stays a skip until phase C); Shield / Shirt bare
+ `known` tail; Armor + `dragon_armor_handling` (797-884: blue
speed up / slow down messages only; every other colour is
oprop-derived or gold SKIP); `Amulet_on` / `Amulet_off`
(ESP bare on, see-monsters SKIP off; GUARDING discovery;
RESTFUL_SLEEP `add_timeout(SLEEPY, ...)` only when
`newnap > oldnap or oldnap == 0`, off clears only when no other
source; FLYING transition messages; CHANGE / STRANGULATION /
MAGICAL_BREATHING / UNCHANGING as SKIP rows above; LIFE_SAVING,
REGENERATION, POISON_RES, REFLECTION, YENDOR bare breaks),
`Armor_gone` (938-960 = Armor_off with `setnotworn` + dragon off,
no arti-light) and `Ring_gone` (1454-1458 = `rings.ring_off` via
carrier lookup, like `Ring_off`).  `accessory_or_armor_on`'s
uprops bookkeeping row (2208-2428) closes as a documented
computed-style no-op (decision 3); check whether `can_wear`
already applies `cantweararm` (2047-2056) -- if yes, close that
row too, if no, land it.  Check whether `_remove_destroyed`
should call the off-hooks (C `wornarm_destroyed`) -- stretch goal,
not a blocker.  Pins: new `tests/test_worn_side_effects.py`,
~35 pins built on `test_worn.py`'s `_item` / `_add` pattern
(copy the builder; do not import across test files), covering
each arm's message + prop/timer/known effect + the `oldprop`
gate (two sources of one prop: second don is silent).  Mutation
gates: `toggle_stealth`'s `!oldprop` guard; `Boots_on`'s fumble
`!oldprop` guard (or the `W_ARMF` dispatch -- flip one, kill a
pin); `Amulet_on` GUARDING discovery.  Ledger: B1 closes the
`prop-system` rows at worn.py 124-132, 135, 145-149 (14 rows,
minus any of 136 kept) and opens the named-skip rows above
(exact net in the commit's pin update).

**Wave B2 -- the blindfold slot + ring tails (do_wear.c 1460-1534,
1241-1452 tail).**  `Blindf_on` / `Blindf_off` over the `W_TOOL`
slot: `can_wear` + `_wear_mask` gain the eyewear branch (single
slot, "You are already wearing eyewear."), `_type_on` / `_type_off`
dispatch `W_TOOL`, `_on_msg` renders eyewear via `xname` (C
`prinv`).  Blindness in the port is the `Monster.blind` timer, not
gear-derived: add `props.is_blind(world, mon)` = `m.blind > 0 or
has_property(BLINDED)` and use it ONLY in Blindf (full `is_blind`
migration is later scope); messages "You can't see any more." /
"You can see!" / "You still cannot see." / "You can see again."
on transitions; LENSES (BLND_RES oprop) bare; the Eyes of the
Overworld artifact arm stays SKIP (`artifacts`).  `Blindf_on`
calls `setworn` itself like C (the one exception to the
after-setworn rule -- pin it).  `fingers_or_gloves` (59-65):
"gauntlets" when gloves are GAUNTLETS_* else "gloves" when
gloves worn, else "fingers".  Ring tails: `rings.ring_on` /
`ring_off` gain the `RIN_STEALTH` `toggle_stealth` call and the
`RIN_INVISIBILITY` / `RIN_SEE_INVISIBLE` message arms
("Suddenly you are transparent, but there!" / "Suddenly you
cannot see yourself." / "Your body seems to unfade completely.."
-- blind / oldprop gated, via `props`), closing row 133; the
levitation / warning / shape-changer arms stay SKIP rows in
`rings.py`'s docstring (already there).  Pins: ~10 in the same
new test file.  Ledger: closes 150 (blindfold), 145
(fingers_or_gloves, if not B1), 133; `blindfold` token retires
to `LANDED_SYSTEMS` if this is its last row (check the tree --
apply.c 4244-4258 is the other row; land that apply arm in B2
if it is a small `ApplyCommand` branch, else keep the row and
note why).

**Work order after phase B:**

1. **PLAN-ITEMS H1** (beam ends: `bhito` / `bhitpile` / `bhitm` /
   `boomhit` / `zhitm` / `weffects` / `dozap` / `zapnodir` /
   `backfire` / `zapyourself` / `zap_map` / `zap_updown` / `resist`
   / `adtyp_to_prop`) and **H2** (transforms, revival, terrain:
   `cancel_item` / `cancel_monst` / `drain_item` / `poly_obj` /
   `revive` / `melt_ice` + the timer half) and **H3** (the wish:
   `makewish` / `wishcmdassist` / `wish_history_*`,
   `spell_hit_bonus`).
2. **PLAN-EQUIPMENT phases C/D/E/F/G** (don/doff occupation,
   worn.c slot algebra + `update_mon_extrinsics`, `core/do_name.py`
   `x_monnam` one home, naming commands + generators,
   `core/artifact.py` + generated `artifact_data.py`) and
   **PLAN-ITEMS phase J** (the closure sweep).  PLAN-STATE stays
   the fallback; the groups 3-8 queue is PARKED behind these.

**Phase A results (landed).**  A1 (`3f43091`): `You.prop_timers`
+ the writers (`set_intrinsic` / `clear_intrinsic` /
`set_timeout` / `add_timeout` / `timeout_left` /
`tick_prop_timers`), `w_blocks` (the 3-case macro, evaluated in
`has_property` -- computed, not cached), the `artifact_properties`
hook (empty until G1), and the source query
(`innately` / `is_innate` / `from_what` / `what_blocks`,
attrib.c 853-1001; `innately` reads
`core.attrib.check_innate_abil` then the intrinsic set / form
read).  Ledger 1943 -> 1940 (the 3 attrib rows closed).  A2
(`63bcaa6`): `Monster.mintrinsics` / `mextrinsics` +
`mondata.mon_resistancebits`, and the 9 `resists_*` queries moved
to C's `Monster` signature -- 67 call sites over 14 modules.
Gotcha hit and fixed: the row-local guards (`if pd is not None and`)
must STAY on the row local for mypy narrowing; only the resists
argument becomes the Monster.  `rules.resists`'s dynamic dispatch
passes the Monster now.  Suite 5706 passed / 64 skipped.

**Phase 0 result (landed, `7b36add`).**  `core/do_name.py` (NEW
home, 50 rows: 24 `mon-nam` + 13 `name-command` + 13 `namegen`) and
`core/artifact.py` (NEW home, 74 rows: 72 `artifacts` + 2
`save-format`), plus 21 `do_wear.c` / `worn.c` residue rows in
`core/worn.py`.  Two new tokens (`name-command`, `namegen`).  Pin
1798 -> 1943 rows / 447 -> 449 tokens.  Row text was generated
from `nethack_index/symbols/*.json`, not typed -- spans cannot
drift.  `obj_pmname` is ported (`core/objnam.py`); the 6 name-buffer
functions are a Python-native divergence (no rows).

Do NOT redo the landed core.  `forget`'s meverseen walks stay a
named skip (no per-monster ever-seen flag); the `doread` pre-seffects
arms (365-577) stay a named skip under the `read-arms` token.

**PLAN-ITEMS LANDED so far: 0, P, A, B, C, I, G, F1, F2, D, D2,
E (core, E1 the genocide prompt, E2 the `create_particular`
family).**  Remaining: **H last** (needs PLAN-EQUIPMENT phase
A -- DONE), then **J** (the closure sweep).  PLAN-EQUIPMENT
landed: **0, A (A1 + A2)**; remaining: **B, C, D, E, F, G1-G3, H**.
PLAN-STATE stays the fallback.  The groups 3-8 queue is PARKED
behind these.

**E1 RESULT (landed).**
The design that falls out of the verified C spans + the landed
TEXT prompt:

- The front-ends already hold a whole conversation behind
  `prompts.text()` (console) / `Reply.text` (web) -- the dowrite /
  engrave precedent.  So the prompt does NOT need to be modelled
  inside `step()` or inside `_seffect_genocide`'s event stream: the
  front-ends open a TEXT question after getobj chooses a genocide
  scroll, and the typed line rides down as a NEW `ReadCommand.answer`
  field (the `coord` precedent).  The core keeps its pure signature:
  `_seffect_genocide(world, mon, item, rng, answer=None)`.
- `ReadCommand.answer` (new, default None).  `None` = no answer
  supplied -- the TODAY decision-5 collapse (band-scan pick /
  cursed `rndmonst`) is kept EXACTLY, so `tests/test_scroll.py`'s
  three genocide pins keep passing untouched.  A supplied `answer`
  runs the real `do_genocide(world, mon, item, rng, how, answer)`
  prompt ladder: empty / none / "?" / unknown / already-genocided /
  !G_GENO divine refusal / the REALLY + cursed `rndmonst` free pass /
  the 5-try refusal / the self-genocide arms (unchanging / polymorphed
  stay named).  A supplied answer that declines ("none" / ESC) is
  still a *spent* read (C's doread consumes the scroll either way);
  the None / empty answers of a *live* ladder loop are front-end
  business -- the core answers one line at a time, the loop lives in
  the front-end like dowrite's.
- `do_class_genocide` for blessed scrolls: same answer channel, class
  granularity (`name_to_monclass`, new -- C mondata.c 1090-1176, over
  the `def_monsyms` explain table which must be added to
  `monst_defs.py`; `DEFCHARS` gives the sym, the explain strings are
  new data).  The class arm wipes every G_GENO / own-role / own-race
  species of the class, prints one "Wiped out all %s." per species,
  and kills the hero only on an own-role / own-race species (C's
  `u.uhp = -1`, NOT the current plain-arm `genocidal confusion`
  string -- C's class death is `scroll of genocide`, KILLED_BY_AN).
- `do_genocide`'s `how` bits: `REALLY=1, PLAYER=2, ONTHRONE=4`
  (read.c 2823-2825).  The `seffect_genocide` dispatch computes
  `how = 1 if not cursed else 0`, plus PLAYER when the answer names
  the hero's own species (C 2905-2908 decides at selection time).
  The cursed "no free pass" arm uses C's `rndmonst()` when the ladder
  is exhausted or the answer declines (2878-2879 / 2849-2850).
  Alignment shifts (adjalign, 2909-2912) stay a named `alignment`
  row -- the port has no `u.ualign` writer; `hero_align` is a
  constant.
- Front-end wiring: console `_read_text_command` twin of
  `_read_coord_command` + web `open_read_text` twin of
  `open_read_coord`, both keyed off a new pure gate
  `scrolls.genocide_prompt(world, item)` returning the prompt line
  (class prompt for blessed, species prompt otherwise) or None.
  `ReadCommand` gains `answer`; `step()` passes it through.
- The `how == 3` (PLAYER, confused scroll) arm stays unreachable:
  C's seffects passes `(!scursed) | (2 * !!Confusion)`, and the port's
  `seffect_genocide` only sees `scroll.cursed` -- the confused scroll
  reads as a plain scroll.  Named skip (the Confusion half is the
  `read-arms` token family).
- The `Hallucination` name shuffle (2939-2948) and the vampshifted /
  rehumanize tails (2899-2901, 2991-2992) stay named skips
  (`polymorph` / `hallucination`); the `adjalign` arms stay
  `alignment`; the `update_inventory` (2995) stays `display`.
- **Wave 1 scope (this session):** `name_to_monclass` + `do_genocide`
  + `do_class_genocide` + `ReadCommand.answer` + front-ends + pins.
  The `create_particular` family is Wave 2 (its own commit):
  `create_particular_parse` (pure, over `name_to_mon` +
  `name_to_monclass`), `create_particular_creation` over `makemon` /
  `cant_revive` / `tamedog` / `steed.put_saddle_on_mon` (the
  `y_n` force prompt and the `flash_mon` / `newcham` tails stay
  named skips), and a `WizardCommand` that needs a wizard-mode flag
  the port does not have -- keep Wave 2's entry as the parse +
  creation helpers + a `MonsterCommand` gated on a `World.wizard`
  field (default False; the demo never sets it, the helpers are
  directly pinned).

## 2d. SESSION NOTE (phase E core -- LANDED)

- `core/scrolls.py`: `seffects(world, mon, item, rng, coord) ->
  (events, used_up)` is read.c 2194-2292's dispatch table (C's
  return value: 1 when the effect used the scroll up itself --
  fire 1866, identify 2071, gold/food failure arms -- 0 for the
  caller's useup); `doread` (330-648) is the entry point and
  `read_scroll = doread` keeps the pins' name.  The FIRE
  `run_effects` drive moved with its arm into `seffects`; the
  purity pin moved too.
- The text tables (88-312) sit at the top of `core/scrolls.py`:
  C's strings verbatim (71 shirt rows counted against the C
  source).  C's `o_id` hashes read `world.birth` as ubirthday and
  a stable hash of `Item.id` as o_id (no o_id field); erosion
  rides `engrave.wipeout_text`.
- `forget(world, howmuch, rng)` (1020-1041) wired into
  `seffect_amnesia` (1830-1848): punished `bc_felt` clear,
  `losespells` under ALL_SPELLS only (blessed keeps spells), then
  `drain_weapon_skill(rnd(howmuch ? 5 : 3))` -- the count die
  draws unconditionally, C's `rnd()` evaluated before the drain.
  The Maud ladder then the `exercise(A_WIS, FALSE)` tail (1847,
  every arm).  The two old amnesia pins were re-grounded with
  forget's count die first.  Lesson: a skills-None hero still
  draws the count die -- an unconditional-draw guard that skips
  on `skills is None` is a fidelity bug.
- `display_stinking_cloud_positions` (1088-1113) is the
  `cloud_target_set` on `World.getpos_state` (the
  `display_spell_target_positions` precedent); the `can_center_cloud`
  `dist2 < 32` cut is tighter than the 6-scan.
- `cant_revive` (3112-3135): the guard/cleric/angel -> zombie
  ladder (shopkeeper only when NOT reviving), worm tail -> worm,
  unique-corpse -> doppelganger (the `has_omonst` test is always
  False -- no Item omonst field).
- Verification: 20 new pins (`tests/test_read_phase_e.py`); two
  mutation checks killed their pins (shopkeeper `!revival` gate,
  blessed forget's ALL_SPELLS gate) and were restored by read-back;
  a first `forget` 5/3 mutation survived and produced the pin
  that exposed the unconditional-draw bug.  Ledger 1803 -> 1798
  rows / 448 -> 447 tokens (`book-text` / `cloud` retired,
  `read-arms` entered); `test_scroll_purity`'s fire-drive pin
  moved to `seffects`.


- `core/spells.py`: `spell_aim_step` (1606-1615, ZAP_POS or an
  open DOOR/SDOOR), `can_center_spell_location` (1618-1624),
  `display_spell_target_positions` (1626-1651) -- the highlight
  window as `World.getpos_state.spell_target_set` (the window layer
  draws it), `throwspell` (1654-1702) over `core/getpos.py` (the
  front-end COORD ask with `getpos_sethilite` installed; gates in
  C's order; the water gates collapse to the constant False), and
  `tport_spell` (1706-1757) over `You.spells` (the hideaway pair,
  the return value is the reverse operation).  `walk_path`
  (dothrow.c 656-735) landed in `core/throw.py` (Bresenham, fixed
  dominant-axis iteration).
- The skilled fireball arm (spelleffects 1421-1452): at P_SKILLED+
  `cast_spell` asks throwspell and bursts with `_fireball_burst`
  (C's explode walk: `rnd(8)+1` centres, offset `rnd(3)-2`, bounce
  back to the picked centre off-map / unseen / wall / swallowed);
  the unskilled arm keeps the demo's adjacent `_fireball`.
  `CastCommand.coord` carries the pick through `core/step.py`, the
  console's `_cast_coord_command` and the web's `open_cast_coord`
  (+ the `reply` COORD branch keyed on question key "Z").
  `spells.cast_coord_prompt` is the pure gate both front-ends ask.
  Cone-of-cold keeps its beam arm.
- Verification: **5639 passed / 64 skipped** (was 5617); mypy +
  pyflakes clean; black run; ledger **1804 -> 1803 rows / 449 ->
  448 tokens**, `spell-targeting` retired to LANDED_SYSTEMS.
  22 new pins (`tests/test_spells_targeting.py`).  Two mutation
  checks killed their pins (the ZAP_POS `>= POOL` boundary, the
  ADD arm's `known=KEEN`) and were reverted; a first mutation
  survived and produced a new POOL-boundary pin.
- **Open from phase D2:** the cone-of-cold explode radius (the
  fireball's own damage table, phase H scope); `spells` keeps 4
  rows (initialspell, losespells in uhitm, teleport-away arm,
  role.c oc_skill write); `dowizcast` stays a wizard-token skip.
  Phase E's `do_stinking_cloud` should reuse the
  `display_spell_target_positions` / `GetposState.spell_target_set`
  pattern.

## 3. How to work a wave (standing house rules)

1. **Plan first, then execute.**  Read the PLAN section + the C
   spans (verify line numbers against the clone) before writing
   code.
2. **C is ground truth.**  Where a pinned test disagrees, C wins
   and the test is re-grounded with C's span cited at the pin.
   Compute re-grounded numbers from the formula, not by observing
   the run.
3. **Gates before commit:** mypy -> pyflakes -> black -> pytest
   whole suite -> `test_skip_markers.py` alone.  Then CHANGES.md
   entry, PLAN header, HANDOFF update, commit.
4. **SKIP ledger:** a row closes only when the branch is ported;
   a retired token leaves `KNOWN_NEED_TOKENS` and enters
   `LANDED_SYSTEMS` in the same commit (drift tripwire).  The pin
   in `tests/test_skip_markers.py` moves in the same commit.
5. **Mutation check** every wave: flip one constant / operator,
   confirm a pin dies, restore + verify by read-back in the same
   script.
6. **Draw streams:** a `SeqRng` that runs dry raises `IndexError`
   AT the draw site -- the traceback's last frame names the roll
   the pin forgot to budget.  The beam walk bounces off the east
   edge and re-tests monsters -- budget a second chance draw.
7. **House gotchas:** `cast_spell`'s bare-access rule -- a
   `you(hero).field` read must sit on a literal `you(...)` call,
   never an alias (the shape scanner, `test_monster_shape.py`).
   New `You` fields must be filed in the frozen `YOU_FIELDS` list
   in `tests/test_monster_shape.py`.  `zap_hit`'s bonus is 0 on
   the hero square by C's own rule (zap.c 4976) -- only the monster
   squares get `spell_hit_bonus`.  `equip()` sets only W_WEP /
   W_QUIVER -- armor fixtures must set `owornmask` themselves.
   Adding a `SpellType` member needs `SPELL_LEVELS` + `SPELL_OTYP`
   rows (and the `test_spell_otyp` length pin moves).
   `is_metallic()` takes an ITEM (it reads `_row(item).material`),
   not an Object row -- use `_row(object_type(otyp))` on a row.
   `tile_at` is not assignable -- set `.typ` / `.door_mask` on the
   returned tile, or write `w.map.tiles[y][x]`.
   `viz_clear` is read at `vision_recalc`, not lazily: pins that
   need an unseen square must recalc after the sight change.
8. **Unfinished-session detection:** if the tree is dirty at
   session start, finish the missing things, note it in HANDOFF,
   and commit before starting new work.

## 4. Tooling notes
See TOOLING.md (the field guide) -- read it before the first
tool-heavy action.  In short: no shell; `mypy_check__run_python`
is the edit engine (read_text / assert count==1 / write_text, in
one script); `rust__read_source_lines` for C spans (max 200
context each way); the pytest runner can serve stale bytecode --
commit, then run, and re-run once before debugging a contradiction.
