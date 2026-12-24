# Archived: the Wave 248 + 249 status blocks + lessons (Wave 250's compaction)

The Wave 248 (seduction-arm family) and Wave 249 (martial() family)
waves are DONE and verified -- read CHANGES.md for the per-wave
detail.  Archived from HANDOFF.md §2/§4.

## Wave 249 status block (archived)

**Wave 249 (the `martial()` family -- C dokick.c 7-10's three-term
macro, all nine LIVE sites in `core/kick.py`) LANDED AND VERIFIED.**
The Samurai / Monk unarmed bonus, the sasquatch `is_bigfoot` term and
kicking boots now all ride the kick: `kickdmg` is a GENERATOR (the
martial reel-back reads the world AFTER the damage lands -- the
DamageEvent batch is applied through `_apply_now` BEFORE the reel
reads `mon.alive`, C's DEADMONSTER-first `&&` order; then `goodpos`
+ pos move + `set_apparxy` + `mintrap` through `run_effects`), the
`martial_bonus(world) OR pmidx == _PM_SASQUATCH OR kicking boots`
helper `_martial` is wired into all nine sites (kickdmg's damage
bonus + `P_BARE_HANDED_COMBAT` skill pick + `use_skill` tail, the
c clumsy `goto doit` rescue, the block coin's
`rn2(martial() ? 5 : 3)` modulus, kick_dumb's success term, kick_door's
`+ ACURR(A_DEX)` -- the EFFECTIVE dex via `acurr`, the object's
`+ rnd(3)` range and the Thump `(!rn2(3) || martial())` rescue).  The
`dokick` monster branch now ALWAYS returns a generator (the test
pump idiom: `next` -> `process_events` -> `send` -> the StopIteration
tail).  Ledger: 18 rows CLOSED, 3 RE-TOKENISED (the 616 / 657 / 665
rows stay `martial`-tokenised inside the comes-loose /
container-impact skip branches): **1738 -> 1720 rows, 415 tokens
stand** (`martial` stays -- its 3 branch-duplicate rows).  16 new pins
(`tests/test_martial_pins.py`); TWO mutation gates run, ALL caught
(the whole `_martial` helper -> 8 failures; the reel gate -> 2).
Suite **4955 passed, 64 skipped**; mypy / flake8 / black clean.

## Wave 248 status block (archived)

**Wave 248 (the seduction-arm family -- `_ad_sedu` + `_ad_ssex` +
the NEW `core/traps.mselftouch`) LANDED AND VERIFIED.**  The seducer
family (wood / water nymphs) can now STEAL a carried item in
monster-vs-monster combat, and a stolen petrifying corpse can turn its
wielder to stone.  ALL THREE C halves of `mhitm_ad_sedu` (uhitm.c
4622-4748) are ported -- the uhitm / mhitu halves are the
`steal()`-machinery skips (`steal_it` / `steal()` unported; they only
zero the damage); the **mhitm half is FULLY LIVE**: the `magr->mcan`
return (BEFORE the `damage = 0` tail -- the rolled dice RIDE on a
cancelled attacker), the `mdef->minvent` scan (the first item,
NON-cursed if `magr->mtame`), the `x_monnam(mdef)` name snapshot, the
saddle-dismount arm (`current_steed is mdef && the stolen item is the
W_SADDLE` -> `dismount_steed(DISMOUNT_POLY)`), the three-write extract,
the `gv.vis` `doname` snapshot BEFORE the move, `addinv`, the "steals
%s from %s!" line, `possibly_unwield` (the NEW mthrowu port), the
STRAT_WAITFORU clear, `mselftouch` (the NEW traps port ->
`minstapetrify` -> the petrify death), the DEADMONSTER arm
(`M_ATTK_DEF_DIED | (grow_up ? 0 : AGR_DIED)` + done -- the port's
`grow_up` returns `(ptr, events)`, so C's ternary maps to
`ptr is None`), the S_NYMPH rloc tail and `damage = 0` LAST.
`_ad_ssex` (4750-4779) is PURE delegation to `_ad_sedu`; the mhitu
`SYSOPT_SEDUCE` arm is a named skip.  **Dispatch fixed**: `AD_SITM`
AND `AD_SEDU` BOTH dispatch to `_ad_sedu` (C's case fallthrough,
4798-4799 -- the port's old comment claiming AD_SITM was unmapped was
WRONG); `AD_SSEX` -> `_ad_ssex`.  The NEW `core/traps.mselftouch`
(trap.c 3916-3936): the wielded-CORPSE + `touch_petrifies` +
`!resists_ston(toucher)` gate, the cansee-gated touch line, then
`minstapetrify` + the life-saved `mwepgone` tail (C's second
`resists_ston` read in the tail is the SAME query as the head gate --
inert, documented).  The `mhitm-ad` token RETIRES (its last two rows
closed); ledger **1737 -> 1738 rows, 416 -> 415 tokens** (FOUR
`seduction` rows open in adarms.py: the uhitm / mhitu half skips, the
`steal.c 342-614` machinery row, the ssex SYSOPT_SEDUCE arm).  11 new
pins (`tests/test_sedu_pins.py`); the pins ARE the mutation gates
(mcan / cursed filter / nymph tail / petrify arm).  Suite **4939
passed, 64 skipped**; mypy / flake8 / black clean.

## Wave 249 lessons (archived)

- **A sasquatch-form hero's MONSTER kick never reaches `kickdmg`**:
  C 183's `Upolyd && attacktype(gy.youmonst.data, AT_KICK)` diverts
  to the poly-kick volley FIRST (the port's `_poly_kick_monster`,
  Wave 134) -- and the sasquatch row carries AT_KICK 1d8.  The
  `is_bigfoot` martial term is therefore only observable through the
  DOOR / dumb / object paths (which dispatch before the interception).
  The pin runs the door path; a monster-kick pin for a kick-attack
  form tests the volley, not `martial()`.
- **A flat-stat goblin fixture has NO block draw** (`mon.mdata is
  None` -> the block check is skipped): a pin that budgets a block
  coin die for one runs its stream into the NEXT draw (the reel die)
  and silently changes the outcome.  Count the fixture's `mdata`
  before budgeting.
- **`_kick_door`'s entry `exercise(A_DEX, TRUE)` draws BEFORE the
  `rnl(35)`** (C 926): a door pin's first preset is the exercise die,
  not the break roll.  The crash-open arm ALSO draws its
  `exercise(A_STR, TRUE)` (C 948) -- budget it too.
- **A Tile object is MUTATED by the kick** (the door becomes BROKEN):
  a test that reuses ONE tile dict across two worlds gets a broken
  doorway in the second.  Build fresh tiles per row (the
  `_locked_door()` factory shape).
- **The generator-pump test idiom** (the `_kick` helper in
  test_kick.py / test_martial_pins.py): `next` -> `process_events`
  -> `send([])` in a loop, then the `StopIteration.value` tail
  through `process_events` (the generator's RETURN value is C's
  stream tail -- the anger / block lines).
- **`martial_bonus` reads the ROLE (`world.hero_role`), not the form
  row** -- a documented divergence at `_martial` (C's first term
  reads `gy.youmonst.data`, so a polymorphed Samurai would count).
  The sasquatch term reads the row (`mdata.pmidx`); the boots term
  reads the W_ARMF slot.
- **A kick that KILLS its target cannot reel** (the DEADMONSTER-first
  `&&` order): keep the bonus die at 0 when pinning the reel, or the
  goblin dies and `mon.alive` fails the gate.

## Wave 248 lessons (archived)

- **The DEADMONSTER arm RETURNS before the `damage = 0` tail** (C
  4729-4735 returns; 4746 is after the `if (obj)` block): the rolled
  dice RIDE on the dead path.  Pin `damage == 5` (the input), NOT 0.
  (`done` makes `_mdamagem` return the hitflags without applying, so
  the value is moot -- but the pin must read the real shape.)
- **The petrify pin needs a TINY defender**: `apply_monstone`'s
  statue-vs-rock gate reads `msize > MZ_TINY`; a SMALL / HUMAN row
  takes the STATUE path, which runs `rndmonnum` (~300 `rn2` draws over
  the species table) + the novel lottery -- unpinable with a SeqRng.
  A TINY row (`replace(row, msize=MSize.TINY)`) takes the ROCK path
  (ONE `rn1(6,6)` draw).  Build a `FixedRng` (randint / rn1 / rn2 / rne
  / choice, one preset value) for the draw-fragile paths.
- **The wielded corpse must SURVIVE the theft**: the minvent scan
  takes the FIRST item, so the defender's pack must carry a SEPARATE
  stealable item FIRST and the petrifying corpse SECOND (wielded,
  `owornmask=W_WEP`).  If the corpse is first, it is stolen and
  `mselftouch` reads `MON_WEP` -> None -> no petrify.
- **C's `resists_ston(mon)` in `mselftouch` reads the TOUCHER's row,
  not the corpse's** (trap.c 3924) -- and the second read in the
  life-saved tail (3933) is the SAME query with nothing between, so it
  is inert (documented, not ported).
- **The `mhitm-ad` family is COMPLETE** (Wave 248 closed sedu / ssex,
  the last two rows; the token retired out of KNOWN_NEED_TOKENS).
  The dispatch fallthrough (AD_SITM AND AD_SEDU -> sedu, C 4798-4799)
  was a REAL bug in the port's old comment -- C dispatches both; the
  unmapped-type tripwire had to be re-grounded (AD_SITM -> AD_MAGM).
- **A non-nymph attacker isolates the theft** (no S_NYMPH rloc tail ->
  no draws): use a goblin thief for the plain-steal / cursed-filter /
  ssex / sitm pins; reserve the wood nymph for the rloc-tail pin (it
  needs 2 draws per rloc candidate).