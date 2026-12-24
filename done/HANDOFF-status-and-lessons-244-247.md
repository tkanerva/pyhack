# HANDOFF archive -- Waves 244-247 (status + lesson blocks)

Compacted out of HANDOFF.md at Wave 249 (the file had grown to
1294 lines).  Read CHANGES.md for the per-wave detail; these blocks
are the standing status / lesson text as it stood after Wave 248.

## Status blocks (archived from HANDOFF.md section 2)

**Wave 246 (the gold-stealing arm -- `_ad_sgld` + the NEW
`core/steal.py`'s `stealgold` / `somegold`) LANDED AND VERIFIED.**
The leprechaun is now a LIVE thief: ALL THREE C halves of
`mhitm_ad_sgld` (uhitm.c 2789-2855) are ported -- the uhitm hero-grabs
half (`findgold`, the `merge_choice` / `inv_cnt(FALSE) < invlet_basic`
room test, the knapsack-full `dropy` refusal, the ALWAYS `exercise(A_DEX,
TRUE)` and the zeroed damage), the mhitu half (hitmsg, the same-mlet
guard, the `!mcan` `stealgold`) and the mhitm half (damage zeroed
FIRST, the extract + `addinv(magr)`, the STRAT_WAITFORU clear, the
gv.vis "steals some gold from it." line, the `!tele_restrict` tail with
`M_ATTK_AGR_DONE` (hitflags ONLY -- the zeroed damage rides
`_mdamagem`'s zero-damage path), `rloc(RLOC_NOMSG)` and the "suddenly
disappears!" tail).  The NEW `core/steal.py`: `somegold` (the
six-bucket rn1 ladder, ONE draw per purse) + `stealgold` (steal.c
57-116, an event-returning function: the floor-pile arm -- the C `||`
short-circuit spends the `rn2(5)` ONLY with a purse and a non-bigger
pile -- or the proportional `somegold` arm, both with the
`!ygold || rn2(5)` rloc + `monflee` tail; the snatches line's
`(Levitation || Flying)` reads the HERO; the steed / slithy arms).
Named divergences: `mbodypart(FOOT)` -> "feet" (no port namer), the
"rear " strip dead with it, `disp.botl` dropped.  THE EXTRACT IDIOM
(both pack-pulling halves): `obj_extract_self` = `carrier = None` +
`pos = None` + the explicit `inventory.remove(item)` (C's minvent is a
linked list; the port's inventory IS the carrier list -- the pin caught
the missing remove).  ONE ledger row CLOSED (the sgld row); NO rows
opened: ledger **1734 -> 1733 rows, 415 tokens stand** (the
`mhitm-ad` token stays: dgst / sedu / ssex).  11 new pins
(`tests/test_sgld_pins.py`); FIVE mutation gates run, ALL caught (the
uhitm damage-zero, the mhitu mcan gate, the same-mlet guard, the
floor-pile arm, the `!ygold || rn2(5)` tail).  Suite **4914 passed, 64
skipped**; mypy / flake8 / black clean.

**Wave 245 (the brain-eating arm -- `_ad_drin` + the NEW
`core/eat.py`'s `eat_brains`) LANDED AND VERIFIED.**  The mind flayer
is now LETHAL (group 8's special-monster AI): ALL THREE C halves of
`mhitm_ad_drin` (uhitm.c 3167-3303) are ported -- the uhitm hero-eats
half (the `morehungry(-rnd(30))` + Int recovery + WIS exercise over
the new `eat_brains`), the mhitu half (the helmet `rn2(8)` block --
spent ONLY when a helm is worn; the Half-physical halving; the
DUNCE_CAP-gated `eat_brains` through a THROWAWAY scratch, C's
`(int *) 0` dmg_p; `adjattrib(A_INT, -rnd(2), FALSE)`; the two
`!rn2(5)` tails -- `losespells` is the standing `spells` row, the
port's `drain_weapon_skill` is live) and the mhitm half.  The NEW
`core/eat.py`'s `eat_brains` (eat.c 606-759) is an effect-yielding
generator producer: C's `rnd(10)` extra-damage draw is spent AT ENTRY
BEFORE every branch (every path pays it); the flesh-petrifies arm
(the hero petrifies through the Wave-244 `StatusEvent` "stone"
carrier; a monster attacker turns to stone + the AGR_DIED / MISS
re-reads); the pet-nutrition tail (`EdogEvent` hungrytime += rnd(60),
the confusion cleared).  `HitmonData.skipdrin` carries C's
`gs.skipdrin` and threads through `_melee_arm` / `_hitmm` /
`_mdamagem` as an explicit return value (no global state); the
mattackm loop gate (mhitm.c 387-388) is LIVE -- a flayer attacking a
headless monster speaks ONE line, not three.  TWO ledger rows CLOSED
(the drin row + the `mhitm.c 372` gs.skipdrin row -- the `mind-flayer`
token RETIRED in the same commit); FIVE opened (all standing tokens:
`mdefend` / `lifesaving` x2 / `resistances` / `spells`): ledger
**1731 -> 1734 rows, 416 -> 415 tokens**.  9 new pins; THREE mutation
gates run, ALL caught (the loop gate's FIRST run SURVIVED -- the new
one-line pin caught the re-run).  Suite **4903 passed, 64 skipped**;
mypy / flake8 / black clean.

**Wave 244 (the stoning arm's mhitu half + `do_stone_u` + the Stoned
state) LANDED AND VERIFIED.**  The cockatrice glare is LIVE: a
cockatrice hitting the hero can petrify him.  `Monster.stoned` +
`Monster.stoned_killer` + `hacklib.is_stoned` + `rules.apply_stoned`
(C's `make_stoned`, potion.c 222-240) + `rules._tick_stoned` (C's
`stoned_dialogue`, timeout.c 128-185, + the expiry arm 671-685: the
petrification ladder, the case-3 `nomul(-3)` occupation, the
`exercise(A_DEX, FALSE)` abuse draw and the expiry death with the
delayed killer's name, else "killed by petrification"); the step's
`was_asleep` gate reads `is_stoned`.  `do_stone_u` (uhitm.c
3923-3942) lives in `core/uhitm.py` (the gate `!Stoned &&
!Stone_resistance && !(poly_when_stoned && polymon(PM_STONE_GOLEM))`;
the killer name `pmname(mtmp->data, Mgender(mtmp))` -- the port reads
`Monster.female`; `the(...)` for a `G_UNIQ` non-pname).  The mhitu
half of `_ad_ston` (uhitm.c 4212-4253) is the `mdef.is_hero` branch:
the `hitmsg` line, the `!rn2(3)` hiss ladder (the cancelled-attacker
cough / the hallucination kiss / the "<mon>'s hissing!" line -- the
!Deaf gates are inert, no deaf state) and the `!rn2(10) || moonphase
== NEW_MOON` glare roll -- **C's `||` evaluates the rn2(10) draw
FIRST even on a new moon** (the new moon decides the OUTCOME, not
the draw; the first draft skipped the draw and the pin caught it).  A
successful glare sets `M_ATTK_HIT` + `done`.  ONE `mhitm-ad` row
CLOSED (the `do_stone_u` row); NO rows opened: ledger **1732 -> 1731
rows / 416 tokens stand** (5 `mhitm-ad` rows remain: sgld / drin /
dgst / sedu / ssex).  12 new pins; FOUR mutation gates run, ALL
caught (the step gate's FIRST run SURVIVED -- a new step pin was
added and the mutation re-run).  Suite **4894 passed, 64 skipped**;
mypy / flake8 / black clean.


### Wave 247 status (the digestion arm)

**Wave 247 (the digestion arm -- `_ad_dgst` + `corpse_chance` +
`_digestion_tail`) LANDED AND VERIFIED.**  The green-slime gulp and
friends are now LIVE: ALL THREE C halves of `mhitm_ad_dgst`
(uhitm.c 4491-4567) are ported -- the uhitm / mhitu halves zero the
damage; the mhitm half is the Rider-fatal head (the gv.vis-gated
belch / cough / vomit ladder, the `mondied` forced kill through
eat.py's `_forced_kill`, the lifesaved MISS return -- dead, the
`M_ATTK_AGR_DIED` + done), the Burrrrp! line (the `setvoice` /
deafness gates named skips), `wake_nearto_core(magr.pos, 4)` (C's
SQUARED distance), `mhm.damage = mdef.hp` (the FULL current hp), the
`mlifesaver` read (dead -- standing `lifesaving` token), the
`corpse_chance` gate over the NEW local `corpse_chance`
(mon.c 3184-3254, the non-swallowed half: the Vlad / LICH dust arm +
the swallowed AT_BOOM arms + LEVEL_SPECIFIC_NOCORPSE are named skips;
the AT_BOOM spore arm answers FALSE -- the explosion already rode
`apply_damage`'s death hook; the always-TRUE row
(bigmonst / lizard / golem / mplayer / rider / isshk) + the
`2 + ((geno & G_FREQ) < 2) + verysmall` lottery) and the pet-nutrition
chain (`mksobj(world, rng, CORPSE, init=False, subject=monsndx)` --
the NEW `subject` parameter on `mkobj.mksobj` / `_corpse_subject`,
C's `corpsenm != NON_PM` short-circuit; `set_corpsenm` +
`dog_nutrition` + the meating `(x+3)/4` reduction + `nutrit //= 2` +
the `EdogEvent(hungrytime += nutrit)`; the `mtame && !isminion &&
!(mvflags & G_NOCORPSE)` gate reads `world.mon_state.mvitals`).
**`_digestion_tail`** (mhitm.c 1096-1116, wired into
`core/mhitm._mdamagem`'s `if not mdef.alive:` branch): the cham
revert arm (named skip -- no `Monster.cham` field), the green-slime
forced `newcham(magr, PM_GREEN_SLIME, show_msg=True)`, the wraith
`grow_up(magr, None)` + the EARLY return ("dont grow up twice" --
the tail's `(tail, agr_died, early)` triple carries it), the nurse
`heal` (message=False), `mon_givit` (named skip -- prop-system).
The **UNCONDITIONAL `grow_up(magr, mdef)` tail** (C 1115-1116) now
runs on EVERY monster kill through `_mdamagem` -- the eaters gain
experience; FIVE existing kill pins were re-grounded (test_mhitm x4
+ test_kick x1: two extra draws each, `rnd(m_lev+1)` +
`rn2(max_increase)`).  THREE ledger rows CLOSED (the dgst row in
uhitm.py + the mhitm.c 1098-1116 row in BOTH docstring copies of
mhitm.py); SEVEN opened (six standing tokens + the NEW
`level-specific-nocorpse`): ledger **1733 -> 1737 rows, 415 -> 416
tokens**.  14 new pins (`tests/test_dgst_pins.py`); FIVE mutation
gates run, ALL caught (the Rider head, the full-hp damage, the
grow_up tail -- its FIRST run SURVIVED, the pin was strengthened to
an `max_hp == before + 1` state assertion with an `m_lev=5` orc
fixture, the wraith early return, the corpse lottery).  Suite
**4928 passed, 64 skipped**; mypy / flake8 / black clean.


## Lesson blocks (archived from HANDOFF.md section 4)

### Wave 247 (the digestion arm / corpse_chance / the grow_up tail)

**Wave 247 (the digestion arm / corpse_chance / the grow_up tail) lessons**

- **The unconditional `grow_up(magr, mdef)` tail (mhitm.c 1115-1116)
  runs on EVERY monster kill through `_mdamagem`** -- the eaters gain
  experience.  Every kill pin needs TWO extra draws
  (`rnd(victim m_lev + 1)` + `rn2(max_increase)` when the gain > 1);
  `makemon._rnd` is `_rn2 + 1` over the VERBATIM SeqRng preset (a
  C `rnd(8)=6` is preset 5).
- **A pin whose budget was too loose SURVIVED the mutation** (the
  grow_up-tail gate: the plain-kill pin asserted `max_hp >= before`,
  which a no-op grow_up also passes).  Strengthen it to a STATE
  assertion (`max_hp == before + 1`) AND give the eater a real
  `m_lev`: the fixture's `lev` keyword is the DUNGEON level, NOT the
  instance level -- `grow_up`'s threshold reads `m_lev` (default 0 ->
  threshold 4 -> the gain clamps to 0 and the pin reads no move).
- **The `_digestion_tail` returns a THREE-tuple `(tail, agr_died,
  early)`**: the `early` flag is the wraith arm's "dont grow up
  twice" signal -- C 1106-1107 RETURNS before the unconditional
  grow_up at 1116, so the caller must SKIP the tail when `early`.
- **C's `mksobj(CORPSE, FALSE, ...)` gender coin (mkobj.c 1216-1223)
  runs REGARDLESS of `init`** -- a victim whose row is neither male
  nor female spends its `rn2(2)` on the virtual corpse too.  The
  `subject=` parameter skips only the RANDOM-SUBJECT lottery (C's
  `corpsenm != NON_PM` short-circuit, mkobj.c 1204-1209).
- **`corpse_chance`'s AT_BOOM arm needs NO draw in the port**: the
  explosion already ran through `apply_damage`'s death hook
  (`scrolls.monster_death_effects` -- the same C funnel), so the arm
  answers FALSE without re-drawing.  The lottery's `tmp` is
  `2 + ((geno & G_FREQ) < 2) + verysmall` -- the goblin (geno freq
  2, MZ_SMALL) rolls ONE `rn2(2)`.
- **`dog_nutrition`'s meating write reads the EATER's row** (C's
  `mtmp->meating = 3 + (mons[corpsenm].cwt >> 6)` -- the VICTIM's
  cwt, the EATER's msize multiplier on the nutrit); the quartering
  `(x + 3) / 4` and the `nutrit > 1 -> //= 2` gates are C's own.
  The `EdogEvent` APPLIES silently (`apply_edog` returns []) -- pin
  the STATE (`mon.edog.hungrytime`), not the stream.
- **The port has no `cham` field, no `mcloned` field and no
  `brief_feeling` reader**: the `_digestion_tail`'s shapeshifter-
  revert arm, `corpse_chance`'s mcloned gate and the Rider arm's
  queasy You() are named skips / prose divergences (the ledger rows
  carry the first; the other two are docstring prose).


### Wave 245 (the brain-eating arm / eat_brains / skipdrin)

**Wave 245 (the brain-eating arm / eat_brains / skipdrin) lessons**

- **C's entry draw is spent BEFORE every branch -- the mindless /
  noncorporeal exits do NOT refund it** (eat.c 616's `rnd(10)` is
  drawn at function entry, before the `noncorporeal` / `mindless` /
  `is_rider` checks).  The pin's draw stream must budget it on EVERY
  path, including the MISS arms (the Wave-244 `||` lesson's sibling).
- **A C global that the port threads as a parameter must ride the
  PRODUCER's return value, not a fresh scratch**: `gs.skipdrin` is
  C's global; the port's `HitmonData.skipdrin` only reaches the
  mattackm loop gate (mhitm.c 387-388) because `_melee_arm` /
  `_hitmm` / `_mdamagem` return `(result, skipdrin)` tuples.  The
  first draft built a FRESH `HitmonData` inside the loop and the flag
  never reached the gate -- the mutation check (neutering the gate)
  SURVIVED the first run because no pin read it; the new one-line pin
  (`test_mattackm_flayer_headless_defender_speaks_one_line`) caught
  the re-run.  A loop-level gate needs a LOOP-level pin.
- **`eat_brains`'s success path must SET `hitflags = M_ATTK_HIT`**
  (C 616's `result = M_ATTK_HIT`): the mhitu call site's
  `M_ATTK_MISS` early-return check (C 3259) reads the result, and the
  port's throwaway-scratch gate reads `hitflags == 0` as MISS.  A
  producer that leaves its result field at the dataclass default
  silently reads as the MISS value.
- **The bare `_adtyping` driver does NOT apply `mhm.damage`**
  (production's `_mdamagem` does, C 1070-1073) -- the mhitu pins must
  budget the scratch value, not the defender's hp, and the mhitu
  driver's hero hp stays at max (the arm's `mdamageu` application is
  the standing `damageum` row -- the dice ride the scratch for the
  production apply).  Do NOT "fix" the driver by applying the damage
  (that double-applies the production path and breaks the drli /
  fire / tlpt pins).
- **A mutation that SURVIVES the first run is a pin gap** (the
  loop-gate case above): run the mutation, and when it survives ADD
  the pin before moving on.  The loop-gate mutation needed an
  11-draw budget so the mutated run COMPLETES and fails on the line
  count (a 5-draw budget fails with an IndexError instead -- weaker
  signal).


### Wave 244 (the stoning arm / do_stone_u / the Stoned state)

**Wave 244 (the stoning arm / do_stone_u / the Stoned state) lessons**

- **C's `||` evaluates BOTH sides' draws in order -- the left draw is
  spent even when the right disjunct would decide the outcome** (C
  4245's `!rn2(10) || flags.moonphase == NEW_MOON`: the rn2(10) is
  drawn FIRST even on a new moon; the new moon decides the OUTCOME,
  not the draw).  The first draft skipped the draw on a new moon and
  the new-moon pin (which budgets the glare roll and MISSES it) caught
  it.  Read a C `a || b` as "draw a, then decide" -- never as a
  short-circuit that skips a draw the pin's draw stream expects.
- **A frozen dataclass intent can carry a payload in a MISNAMED
  field**: the delayed-killer name rides `StatusEvent.message` (a str
  where the flag is a bool) via `object.__setattr__` -- the applier
  reads it back with `isinstance(e.message, str)`.  The carrier is
  DOCUMENTED at both sites (the producer + the router); a future wave
  that adds a real payload field to `StatusEvent` must re-check both.
- **A mutation that SURVIVES the first run is a pin gap, not a pass**
  (the step's `is_stoned` gate: no pin read the gate, so neutering it
  changed nothing; the new `test_step_stoned_hero_takes_no_action`
  pin caught the re-run).  Run the mutation, and when it survives ADD
  the pin before moving on.
- **The petrification ladder is keyed by `5 - Stoned`** (C 144's
  `SIZE(stoned_texts) - i`): the FIRST stoned turn (i == 5) speaks
  "You are slowing down.", the LAST (i == 1) "You are a statue.";
  the case switch reads the SAME `i` (case 3 = the `nomul(-3)`
  occupation turn).  The expiry death is the counter hitting 0 AFTER
  the dialogue (C's nh_timeout loop runs stoned_dialogue every turn
  while Stoned & TIMEOUT, then the 671-685 expiry arm kills).
- **`Monster` field additions must be registered in
  `tests/test_monster_shape.py`'s frozen lists IN THE SAME WAVE**
  (`SHARED_FIELDS` for the shared fields) -- the shape pin fails the
  suite otherwise (this wave: `stoned` / `stoned_killer`).
- **The port has no `Mgender` field and no deaf state**: `do_stone_u`
  reads `Monster.female` (the name only rides the death record) and
  the !Deaf gates around the cough / hiss lines are inert (the
  curs-arm reduction, Wave 240) -- no ledger rows opened.

